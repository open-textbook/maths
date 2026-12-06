"""Generate a Rust/WASM kernel from the same derivation.

Nothing here re-derives anything. It takes the compiled `Problem`, runs common-subexpression
elimination over the residual and the Jacobian, and prints the resulting straight-line program
as Rust. The Rust is an *artefact* of the derivation, exactly as `out.js` is an artefact of a
sweep: if the two ever disagree, the derivation is right and the artefact is stale.

The module is deliberately small and fixed-size: one static `f64` buffer, no allocator, no
libc, no `wasm-bindgen`. See docs/wasm.md.
"""

from __future__ import annotations

import base64
import hashlib
import itertools
import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import sympy as sp
from sympy.printing.rust import RustCodePrinter
from sympy.simplify.cse_main import cse

from ..config.model import Model
from ..problem.compile import Problem

TARGET = "wasm32-unknown-unknown"

#: The rustc invocation. The cache key includes it as well as the generated source, so a
#: change to the flags is a different key without bumping anything.
BUILD_FLAGS = (
    "-O", "-C", "panic=abort", "-C", "strip=symbols",
    "-C", "lto=fat", "-C", "codegen-units=1",
)

@dataclass(frozen=True)
class Layout:
    sizes: dict[str, int]
    offsets: dict[str, int]
    total: int

    def as_dict(self) -> dict:
        return {"sizes": self.sizes, "offsets": self.offsets, "slots": self.total}


def emit_wasm(model: Model, out_dir: str | Path, *, build: bool = True) -> dict:
    """Write the kernel and everything needed to audit it; build and inline if asked.

    The output is a *vendor bundle*: `kernel.js` is all a page imports, `kernel.json` describes
    the ABI, and `provenance.json` plus `source/` record exactly which four files produced it.
    """
    problem = Problem(model)
    kind = _supported_kind(problem)
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    points = sorted(model.geometry.points)
    axes = sorted(model.geometry.axes)
    numbers = [key for key in problem._gkey if key[0] in ("length", "gap", "compliance")]

    sizes = {
            "q": problem.n,
            "g": len(problem.g),
            "t": len(problem.drives),
            "out": len(problem.rows),
            "jac": problem.n * len(problem.rows),
            "met": 10,
            "world": 3 * len(points),
            "pts": 3 * len(points),
            "axs": 3 * len(axes),
            "num": len(numbers),
    }
    study = model.study
    if kind == "dynamics":
        assert study is not None and study.steps is not None
        sizes["v"] = problem.n
        sizes["acc"] = problem.n
        sizes["traj"] = study.steps * problem.n
        sizes["trajv"] = study.steps * problem.n
    if kind in ("dynamics", "equilibrium"):
        assert study is not None
        sizes["ld"] = 3 * len(study.loads)
    offsets = dict(zip(sizes, itertools.accumulate(sizes.values(), initial=0)))
    layout = Layout(sizes=sizes, offsets=offsets, total=sum(sizes.values()))

    source = _rust_source(problem, model, layout, points, axes, numbers, kind)
    (target / "kernel.rs").write_text(source)

    wasm_path = None
    note = ""
    if build:
        wasm_path, note = _build(target)

    manifest = {
        "model": model.topology.id,
        "abi": "otkd-kernel-2",
        "solver": kind,
        "layout": layout.as_dict(),
        "metrics": ["camber", "toe", "track", "contact", "ic", "rc"],
        "points": points,
        "axes": axes,
        "numbers": [_number_descriptor(key) for key in numbers],
        # The design values for those slots, so a page does not have to reconstruct them.
        # `null` means "derive it": a missing tie-rod length defaults to the design separation.
        "default_numbers": _default_numbers(problem, numbers),
        # The model's own design geometry, so a page can set it once and then change one number.
        # Without this a parameter figure has to reconstruct the model's points — including the
        # ones only a dynamics model has — from somewhere that is not the kernel.
        "default_geometry": {
            "points": {name: [float(v) for v in problem.resolved.points[name]] for name in points},
            "axes": {
                name: [float(v) / float(sum(c * c for c in model.geometry.axes[name]) ** 0.5)
                       for v in model.geometry.axes[name]]
                for name in axes
            },
            "numbers": _default_numbers(problem, numbers),
        },
        "rows": [{"name": row.name, "unit": row.unit, "group": row.group} for row in problem.rows],
        "drive": [drive.actuator for drive in problem.drives],
        **(
            {
                "integration": {
                    "duration": study.duration,
                    "steps": study.steps,
                    "dt": (study.duration or 0.0) / (study.steps - 1),
                }
            }
            if kind == "dynamics"
            else {}
        ),
        # A load's direction belongs to the model; its magnitude is a number a page may change,
        # so it has a slot and a default.
        **(
            {"loads": [{"site": load.site, "force": [float(v) for v in load.force]} for load in study.loads]}
            if "ld" in sizes
            else {}
        ),
        "wasm": wasm_path.name if wasm_path else None,
        "note": note,
    }
    (target / "kernel.json").write_text(json.dumps(manifest, indent=2) + "\n")

    module = ""
    if wasm_path is not None:
        module = base64.b64encode(wasm_path.read_bytes()).decode("ascii")
    (target / "kernel.js").write_text(_js_glue(manifest, module))
    _write_provenance(target, model, layout, wasm_path)
    copy_sources(target, model)
    return {"dir": str(target), "wasm": str(wasm_path) if wasm_path else None, "note": note}


def _supported_kind(problem: Problem) -> str:
    """The solver the kernel will carry, or refuse.

    Four are compiled: damped Newton for a square system, Levenberg–Marquardt for a redundant
    one, the constrained equilibrium for a compliant one, and a trajectory for a dynamics study.
    See docs/wasm.md §7.
    """
    from ..solvers.system import System

    if problem.model.study is not None and problem.model.study.analysis == "dynamics":
        # A trajectory is a different program from the three pose solvers, and it is generated
        # only for a study that asks for one: the buffers it needs are `steps × n` numbers.
        return "dynamics"
    kind = System(problem, problem.numbers(), problem.theta0()).classify()
    if kind in ("square", "redundant", "equilibrium"):
        return kind
    raise ValueError("the WASM kernel cannot solve this model: it is under-determined")


#: The config files a model is built from, in the order a bundle lists them.
SOURCE_KEYS = ("topology", "geometry", "study", "constraints")


def sources(model: Model) -> dict[str, str]:
    """The four config files, by name, with the digest of their bytes.

    The library is the one a consumer cannot infer: it lives outside the model directory, so a
    release that changed what `spring` means would change the model without changing a model file.
    """
    digests = {}
    for key in SOURCE_KEYS:
        path = model.files.get(key)
        if path and Path(path).exists():
            digests[Path(path).name] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return digests


def copy_sources(target: Path, model: Model) -> dict[str, str]:
    """Copy the four config files into `target/source/` and return their digests.

    An artefact with no inputs cannot be audited. For a dynamics model the sources are the *whole*
    of its provenance — it ships no payload and no kernel — which is why this is not the kernel's
    private business.
    """
    source = target / "source"
    source.mkdir(parents=True, exist_ok=True)
    for key in SOURCE_KEYS:
        path = model.files.get(key)
        if path and Path(path).exists():
            shutil.copy(path, source / Path(path).name)
    return sources(model)


def _write_provenance(target: Path, model: Model, layout: Layout, wasm_path: Path | None) -> None:
    from .. import __version__

    rustc = shutil.which("rustc")
    version = subprocess.run([rustc, "--version"], capture_output=True, text=True).stdout.strip() if rustc else ""
    sources_ = sources(model)
    provenance = {
        "model": model.topology.id,
        "generator": f"otkd {__version__}",
        "rustc": version,
        "target": TARGET,
        "abi": "otkd-kernel-2",
        "layout": layout.as_dict(),
        "sources": sources_,
        "wasm_sha256": hashlib.sha256(wasm_path.read_bytes()).hexdigest() if wasm_path else None,
    }
    (target / "provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n")


# -- Rust source -----------------------------------------------------------------------


def _runtime(name: str) -> str:
    return resources.files(__package__).joinpath("runtime", f"{name}.rs").read_text(encoding="utf-8")


def _rust_source(problem: Problem, model: Model, layout: Layout, points, axes, numbers, kind: str) -> str:
    size = layout.sizes
    lines: list[str] = [
        "// Generated by otkd from the model's own derivation. Do not edit by hand.",
        f"// model: {model.topology.id}",
        "#![allow(clippy::all)]",
        "",
        f"const N: usize = {problem.n};",
        f"const M: usize = {len(problem.rows)};",
        f"const G: usize = {size['g']};",
        f"const A: usize = {size['t']};",
        f"const P: usize = {len(points)};",
        "",
        *(f"const O_{key.upper()}: usize = {offset};" for key, offset in layout.offsets.items()),
        f"const TOTAL: usize = {layout.total};",
        "",
        _runtime("common"),
    ]

    # Every entry, including the zeros: a design pose is a whole pose, and a page that integrates
    # and then re-designs must not start from wherever the last run stopped.
    lines += ["#[no_mangle]", "pub extern \"C\" fn design() {", "    unsafe {"]
    lines += [f"        MEM[O_Q + {i}] = {value:.17e};" for i, value in enumerate(problem.q0())]
    lines += ["    }", "}", ""]

    lines += _pack_block(problem, model, points, axes, numbers)

    cse_lines, out_lines = _cse_block(problem, problem.n, len(problem.rows))
    lines += [
        "#[inline]",
        "fn compute_inner(q: &[f64; N], g: &[f64; G], t: &[f64; A], out: &mut [f64; M], jac: &mut [f64; N*M]) {",
        *cse_lines,
        *out_lines,
        "}",
        "",
        '#[no_mangle]',
        'pub extern "C" fn compute() {',
        '    let q: [f64; N] = read(O_Q);',
        '    let g: [f64; G] = read(O_G);',
        '    let t: [f64; A] = read(O_T);',
        '    let mut out = [0.0f64; M];',
        '    let mut jac = [0.0f64; N*M];',
        '    compute_inner(&q, &g, &t, &mut out, &mut jac);',
        '    write(O_OUT, &out);',
        '    write(O_JAC, &jac);',
        '}',
        "",
        "#[no_mangle]",
        "pub extern \"C\" fn world() {",
        "    let q: [f64; N] = read(O_Q);",
        "    let g: [f64; G] = read(O_G);",
        *_world_block(problem, model, points),
        "}",
        "",
    ]
    lines += _metrics_block(problem, model)

    if kind == "square":
        lines.append(_runtime("newton"))
    elif kind == "redundant":
        lines.append(_runtime("least_squares"))
    elif kind == "equilibrium":
        lines += _equilibrium_solver(problem, model)
    else:
        lines += _dynamics_solver(problem, model)
    return "\n".join(lines)


def _pack_block(problem: Problem, model: Model, points, axes, numbers) -> list[str]:
    """Raw geometry to the `g` vector; 1 for a degenerate site frame, 2 for an unusable number.

    A number is unusable when it is not finite after defaulting, or when it is a compliance that
    is not positive: `c = 0` is the rigid row, which changes the problem family, and a kernel's
    family is fixed when it is emitted.
    """
    lines = [
        "/// Build the derived geometry vector from the raw points, axes and numbers.",
        "#[no_mangle]", "pub extern \"C\" fn pack() -> i32 {", "    unsafe {",
        "        let mem = &*core::ptr::addr_of!(MEM);",
        *_site_frames(problem, model, axes),
    ]
    for k, key in enumerate(problem._gkey):
        lines.append(f"        MEM[O_G + {k}] = {_g_expression(key, problem, model, points, axes, numbers)};")
    for key in numbers:
        k = problem._gkey.index(key)
        value = f"MEM[O_G + {k}]"
        usable = f"{value} > 0.0 && {value}.is_finite()" if key[0] == "compliance" else f"{value}.is_finite()"
        lines.append(f"        if !({usable}) {{ return 2; }}")
    lines += ["        0", "    }", "}", ""]
    return lines


def _site_frames(problem: Problem, model: Model, axes: list[str]) -> list[str]:
    lines = []
    for index, (site, _matrix) in enumerate(sorted(problem._site_c.items())):
        declaration = model.topology.sites[site]
        names = {"x": declaration.x, "y": declaration.y, "z": declaration.z}
        args = []
        for component in ("x", "y"):
            name = names[component]
            args.append(
                f"Some([{_axis_expr(axes, name, 0)}, {_axis_expr(axes, name, 1)}, {_axis_expr(axes, name, 2)}])"
                if name
                else "None"
            )
        z_name = names["z"]
        z = [f"{_axis_expr(axes, z_name, k)}" for k in range(3)] if z_name else ["0.0", "0.0", "1.0"]
        lines.append(
            f"        let f{index} = match frame([{z[0]}, {z[1]}, {z[2]}], {args[0]}, {args[1]}) "
            f"{{ Some(v) => v, None => return 1 }};"
        )
    return lines


def _axis_expr(axes: list[str], name: str | None, k: int) -> str:
    if name is None:
        return ["0.0", "0.0", "1.0"][k]
    return f"MEM[O_AXS + {3 * axes.index(name) + k}]"


def _g_expression(key, problem, model, points, axes, numbers) -> str:
    kind = key[0]
    if kind == "point":
        return f"MEM[O_PTS + {3 * points.index(key[1]) + key[2]}]"
    if kind == "site":
        index = list(sorted(problem._site_c)).index(key[1])
        return f"f{index}[{key[2]}]"
    slot = numbers.index(key)
    if kind in ("gap", "compliance"):
        return f"MEM[O_NUM + {slot}]"
    # length: a NaN slot means "the design separation"
    joint = problem.resolved.joints[key[1]]
    a = points.index(model.topology.sites[joint.from_].origin)
    b = points.index(model.topology.sites[joint.to].origin)
    return (
        f"if MEM[O_NUM + {slot}].is_nan() "
        f"{{ norm3(sub3(point(mem, {b}), point(mem, {a}))) }} else {{ MEM[O_NUM + {slot}] }}"
    )


@dataclass(frozen=True)
class _Rows:
    """Which rows are constrained and which are springs, and where each spring's compliance is."""

    constrained: list[int]
    springs: list[int]
    compliance: list[int]


def _rows(problem: Problem) -> _Rows:
    springs = [i for i, row in enumerate(problem.rows) if row.group == "spring"]
    compliance = []
    for index in springs:
        joint, component = problem.rows[index].name.split(".", 1)
        compliance.append(problem._gkey.index(("compliance", joint, component, 0)))
    return _Rows(
        constrained=[i for i, row in enumerate(problem.rows) if row.group != "spring"],
        springs=springs,
        compliance=compliance,
    )


def _loads(problem: Problem, model: Model) -> list[tuple[str, str]]:
    """The body and point each study load acts at; its force is a run-time slot."""
    out = []
    for load in model.study.loads if model.study else []:
        if load.law.kind != "constant":
            raise ValueError("the kernel takes constant loads only")
        origin = problem.topology.sites[load.site].origin
        out.append((problem.resolved.point_body[origin], origin))
    return out


def _const(name: str, values, kind: str = "usize") -> str:
    text = ", ".join(str(v) if kind == "usize" else f"{float(v):.17e}" for v in values)
    return f"const {name}: [{kind}; {len(values)}] = [{text}];"


def _shared_consts(problem: Problem, rows: _Rows, loads: list) -> list[str]:
    return [
        f"const R: usize = {len(rows.constrained)};",
        f"const S: usize = {len(rows.springs)};",
        f"const LD: usize = {3 * len(loads)};",
        _const("CONSTRAINED", rows.constrained),
        _const("SPRING_ROWS", rows.springs),
        _const("SPRING_C", rows.compliance),
        "",
    ]


def _applied_block(problem: Problem, loads: list[tuple[str, str]]) -> list[str]:
    """`Σ J_pᵀ F` over the study's loads: the generalised force, with each `F` read from `ld`."""
    mapping = _symbol_map(problem)
    n = problem.n
    lines = [
        "/// The study's loads as a generalised force: each point Jacobian, transposed, times its load.",
        "#[inline]",
        "fn applied(q: &[f64; N], g: &[f64; G], ld: &[f64; LD]) -> [f64; N] {",
        "    let mut out = [0.0f64; N];",
    ]
    for index, (body, point) in enumerate(loads):
        p_, r_ = problem._pose[body]
        jac = (p_ + r_ * problem._point_sym[point]).jacobian(problem.q)
        lines.append("    let jx = [")
        for k in range(3):
            lines.append("        [" + ", ".join(_rust(jac[k, j].xreplace(mapping)) for j in range(n)) + "],")
        lines.append("    ];")
        lines.append(
            f"    for k in 0..3 {{ for j in 0..N {{ out[j] += jx[k][j] * ld[{3 * index} + k]; }} }}"
        )
    lines += ["    out", "}", ""]
    return lines


def _equilibrium_solver(problem: Problem, model: Model) -> list[str]:
    """Newton on the KKT system, for a compliant model.

    The equilibrium is the saddle point of `Π` subject to the constrained rows, so this generates
    the system `[∇Π − Φᵀλ ; Φ] = 0` in `(q, λ)`: square, smooth, and needing no null-space basis.
    `λ` comes out as the reaction in every constrained row, which is the number a suspension
    engineer wants.

    There is no null-space projection: with several compliant components at one joint the free
    space is multi-dimensional, and an SVD basis that rotates with `q` makes the residual
    non-smooth.

    The Jacobian is differentiated numerically, as in Python.
    """
    rows = _rows(problem)
    if not rows.springs:
        raise ValueError("an equilibrium kernel needs at least one compliant component")
    free = problem.n - len(rows.constrained)
    if free < 1:
        raise ValueError(f"an equilibrium kernel needs at least one free direction; this model has {free}")
    loads = _loads(problem, model)
    forces = [load.force for load in model.study.loads] if model.study else []
    force_scale = max(1.0, sum(sum(abs(v) for v in force) for force in forces))
    return [
        *_shared_consts(problem, rows, loads),
        f"const FORCE_SCALE: f64 = {force_scale:.17e};",
        "",
        *_applied_block(problem, loads),
        _runtime("equilibrium"),
    ]


def _dynamics_solver(problem: Problem, model: Model) -> list[str]:
    """RK4 with projection: the same equations the Python engine solves, as Rust.

    `M q̈ + C = f − Φᵀλ` with `Φ q̈ = γ`, solved as one saddle-point system; `C` differentiated per
    body. After every accepted step the state is projected back onto `Φ = 0` and `Φ_q q̇ = 0`: RK4
    drifts off a rigid link by `O(h⁴)` a step, and a trajectory that leaves the mechanism is not a
    trajectory of the mechanism.

    The pose solve is generated too, because a page places the mechanism by driving it: Newton
    when the rows are square, Levenberg–Marquardt otherwise.
    """
    from ..problem.dynamics import _centre_of_mass

    dynamics = model.geometry.dynamics
    if dynamics is None:
        raise ValueError("a dynamics kernel needs a `dynamics:` block")
    study = model.study
    assert study is not None and study.duration is not None and study.steps is not None
    rows = _rows(problem)
    if not rows.constrained:
        raise ValueError("a dynamics kernel needs at least one constrained row")

    starts, masses, inertias, coms = [], [], [], []
    for body in problem.moving:
        numbers = dynamics.bodies.get(body)
        if numbers is None:
            raise ValueError(f"body {body!r} has no mass, so the model has no dynamics")
        starts.append(problem._qstart[body])
        masses.append(float(numbers.mass))
        inertias.append([float(v) for v in numbers.inertia])
        coms.append([float(v) for v in _centre_of_mass(problem, numbers)])
    dampings = []
    for index in rows.springs:
        joint, component = problem.rows[index].name.split(".", 1)
        declared = model.geometry.joints.get(joint)
        dampings.append(float(declared.damping.get(component, 0.0)) if declared else 0.0)

    def nested(name: str, width: int, values: list[list[float]]) -> str:
        rows_ = ", ".join("[" + ", ".join(f"{v:.17e}" for v in row) + "]" for row in values)
        return f"const {name}: [[f64; {width}]; NB] = [{rows_}];"

    loads = _loads(problem, model)
    pose = "newton" if len(problem.rows) == problem.n else "least_squares"
    return [
        f"const NB: usize = {len(starts)};",
        *_shared_consts(problem, rows, loads),
        f"const DT: f64 = {study.duration / (study.steps - 1):.17e};",
        f"const ALLOC: usize = {study.steps};",
        _const("BODY_START", starts),
        _const("BODY_MASS", masses, "f64"),
        nested("BODY_INERTIA", 6, inertias),
        nested("BODY_COM", 3, coms),
        _const("GRAVITY", [float(v) for v in dynamics.gravity], "f64"),
        _const("SPRING_DAMPING", dampings, "f64"),
        "",
        *_applied_block(problem, loads),
        _runtime(pose),
        _runtime("dynamics"),
    ]


def _metrics_block(problem: Problem, model: Model) -> list[str]:
    """The quantities a figure draws, computed in the kernel from the same construction Python uses.

    These are formulas, not derivations: camber and toe from the axle, the contact patch, the
    front-view instant centre through the foot of the perpendicular, and the roll centre on the
    line from the patch. `tests/test_wasm.py` requires them to agree with `analysis/outputs.py`
    to 1e-9, which is what keeps two implementations honest.
    """
    from ..analysis import outputs

    structure = outputs._front_view(problem)
    lbj = ubj = None
    foot_lower = foot_upper = None
    if structure is not None:
        lbj, foot_lower, ubj, foot_upper = structure
    reference = outputs.make_reference(problem)
    axle_a, axle_b = problem.resolved.axle
    mapping = _symbol_map(problem)

    def point_expressions(name: str) -> list[str]:
        body = problem.resolved.point_body[name]
        p, rotation = problem._pose[body]
        world = p + rotation * problem._point_sym[name]
        return [_rust(world[i].xreplace(mapping)) for i in range(3)]

    def constant(value: float) -> str:
        return f"{float(value):.17e}"

    radius = float(reference.tyre_radius)
    heading = float(reference.heading)
    contact_x0 = float(reference.contact[0])

    lines = [
        "/// Camber, toe, track, contact patch, instant centre and roll centre at the current pose.",
        "/// Parallel or degenerate lines report NaN, which the glue turns into null.",
        "#[no_mangle]",
        'pub extern "C" fn metrics() {',
        "    let q: [f64; N] = read(O_Q);",
        "    let g: [f64; G] = read(O_G);",
    ]
    for name in dict.fromkeys([axle_a, axle_b, *([lbj, ubj] if lbj else [])]):
        values = point_expressions(name)
        lines.append(f"    let p_{_ident(name)} = [{values[0]}, {values[1]}, {values[2]}];")

    lines += [
        f"    let axle = sub3(p_{_ident(axle_b)}, p_{_ident(axle_a)});",
        "    let an = norm3(axle);",
        "    let n = [axle[0] / an, axle[1] / an, axle[2] / an];",
        f"    let centre = [(p_{_ident(axle_a)}[0] + p_{_ident(axle_b)}[0]) * 0.5,",
        f"                  (p_{_ident(axle_a)}[1] + p_{_ident(axle_b)}[1]) * 0.5,",
        f"                  (p_{_ident(axle_a)}[2] + p_{_ident(axle_b)}[2]) * 0.5];",
    ]

    road = problem.resolved.road
    if road is None:
        lines += [
            "    // the lowest point of the wheel disc: down, projected into the wheel plane",
            "    let in_plane = [n[2] * n[0], n[2] * n[1], n[2] * n[2] - 1.0];",
            "    let scale = norm3(in_plane);",
            "    let contact3 = [centre[0] + " + constant(radius) + " * in_plane[0] / scale,",
            "                    centre[1] + " + constant(radius) + " * in_plane[1] / scale,",
            "                    centre[2] + " + constant(radius) + " * in_plane[2] / scale];",
        ]
    else:
        plane = next(j for j in problem.resolved.joints.values() if j.family == "plane" and j.a == road)
        p_road, rotation_road = problem._pose[road]
        normal = (rotation_road * problem._site_c[plane.from_] * sp.Matrix([0, 0, 1])).xreplace(mapping)
        origin = problem._point_sym[problem.topology.sites[plane.from_].origin]
        patch = (p_road + rotation_road * origin).xreplace(mapping)
        lines += [
            "    let road_n = [%s, %s, %s];" % tuple(_rust(normal[i]) for i in range(3)),
            "    let patch = [%s, %s, %s];" % tuple(_rust(patch[i]) for i in range(3)),
            "    let rn = norm3(road_n);",
            "    let road_n = [road_n[0] / rn, road_n[1] / rn, road_n[2] / rn];",
            "    let gap = dot3(road_n, sub3(centre, patch));",
            "    let contact3 = [centre[0] - gap * road_n[0],",
            "                    centre[1] - gap * road_n[1],",
            "                    centre[2] - gap * road_n[2]];",
        ]

    lines += [
        "    let contact = [contact3[0], contact3[2]];",
        "    let camber = (-n[2]).asin().to_degrees();",
        f"    let mut toe = n[1].atan2(n[0]).to_degrees() - {constant(math.degrees(heading))};",
        "    if toe > 180.0 { toe -= 360.0; } else if toe < -180.0 { toe += 360.0; }",
        f"    let track = contact[0] - {constant(contact_x0)};",
    ]
    if structure is None:
        # No rigid front view to construct: the upper joint is compliant, so the arm's hinge line
        # does not locate a ball joint and the instant centre is undefined rather than wrong.
        # NaN is the honest value, and the glue turns it into null the way Python's outputs do.
        lines += [
            "    let ic = [f64::NAN, f64::NAN];",
            "    let rc = [f64::NAN, f64::NAN];",
        ]
    else:
        lines += [
        f"    let foot_l = [{constant(foot_lower[0])}, {constant(foot_lower[1])}, {constant(foot_lower[2])}];",
        f"    let foot_u = [{constant(foot_upper[0])}, {constant(foot_upper[1])}, {constant(foot_upper[2])}];",
        f"    let d_l = sub3(foot_l, p_{_ident(lbj)});",
        f"    let d_u = sub3(foot_u, p_{_ident(ubj)});",
        f"    let ic = intersect2([p_{_ident(lbj)}[0], p_{_ident(lbj)}[2]], [d_l[0], d_l[2]],",
        f"                        [p_{_ident(ubj)}[0], p_{_ident(ubj)}[2]], [d_u[0], d_u[2]]);",
        "    let rc = if (ic[0] - contact[0]).abs() < 1e-12 {",
        "        [f64::NAN, f64::NAN]",
        "    } else {",
        "        let t = (0.0 - contact[0]) / (ic[0] - contact[0]);",
        "        [0.0, contact[1] + t * (ic[1] - contact[1])]",
        "    };",
        ]
    lines += [
        "    unsafe {",
        "        MEM[O_MET + 0] = camber;",
        "        MEM[O_MET + 1] = toe;",
        "        MEM[O_MET + 2] = track;",
        "        MEM[O_MET + 3] = contact[0];",
        "        MEM[O_MET + 4] = contact[1];",
        "        MEM[O_MET + 5] = ic[0];",
        "        MEM[O_MET + 6] = ic[1];",
        "        MEM[O_MET + 7] = rc[0];",
        "        MEM[O_MET + 8] = rc[1];",
        "        MEM[O_MET + 9] = 0.0;",
        "    }",
        "}",
        "",
    ]
    return lines


def _ident(name: str) -> str:
    return name.replace("-", "_").replace(".", "_")


def _symbol_map(problem: Problem) -> dict:
    mapping = {}
    for i, symbol in enumerate(problem.q):
        mapping[symbol] = sp.Symbol(f"q[{i}]")
    for i, symbol in enumerate(problem.g):
        mapping[symbol] = sp.Symbol(f"g[{i}]")
    for i, drive in enumerate(problem.drives):
        mapping[drive.theta] = sp.Symbol(f"t[{i}]")
    return mapping


def _cse_block(problem: Problem, n: int, rows: int) -> tuple[list[str], list[str]]:
    mapping = _symbol_map(problem)
    # Row-major: jac[row*N + col]. The two-leg model has more rows than unknowns, so the
    # iteration order matters and the square case must use the same layout.
    flat = [problem.jacobian_expr[i, j] for i in range(rows) for j in range(n)]
    exprs = [expression.xreplace(mapping) for expression in [*problem._exprs, *flat]]
    replacements, reduced = cse(exprs, optimizations="basic")
    body = [f"    let {symbol} = {_rust(expression)};" for symbol, expression in replacements]
    out = [f"    out[{i}] = {_rust(reduced[i])};" for i in range(rows)]
    out += [f"    jac[{k}] = {_rust(reduced[rows + k])};" for k in range(n * rows)]
    return body, out


def _world_block(problem: Problem, model: Model, points: list[str]) -> list[str]:
    mapping = _symbol_map(problem)
    exprs = []
    for point in points:
        body = problem.resolved.point_body[point]
        p, rotation = problem._pose[body]
        world = p + rotation * problem._point_sym[point]
        exprs.extend(world[i].xreplace(mapping) for i in range(3))
    replacements, reduced = cse(exprs, optimizations="basic")
    lines = [f"    let {symbol} = {_rust(expression)};" for symbol, expression in replacements]
    lines += [f"    unsafe {{ MEM[O_WORLD + {i}] = {_rust(reduced[i])}; }}" for i in range(len(exprs))]
    return lines


def _default_numbers(problem: Problem, numbers: list[tuple]) -> list:
    resolved = problem.resolved
    values: list = []
    for key in numbers:
        if key[0] == "length":
            values.append(resolved.length.get(key[1]))
        elif key[0] == "gap":
            values.append(resolved.gap.get(key[1]))
        else:
            values.append(resolved.compliance.get((key[1], key[2])))
    return values


def _number_descriptor(key: tuple) -> dict:
    if key[0] == "compliance":
        return {"kind": "compliance", "joint": key[1], "component": key[2]}
    return {"kind": key[0], "joint": key[1]}


# -- Rust text -------------------------------------------------------------------------


class _Printer(RustCodePrinter):
    """sympy's Rust printer with every integer literal an `f64`, except a `powi` exponent.

    sympy prints `2*x`, which is a type error in Rust: integer literals are not coerced to `f64`.
    """

    def _print_Integer(self, expr, _type=False):
        return f"{int(expr)}.0_f64" if _type else f"{int(expr)}.0"

    def _print_Pow(self, expr):
        if expr.exp.is_Integer and expr.exp not in (1, -1):
            return f"{self._print_caller_var(expr.base)}.powi({int(expr.exp)})"
        return super()._print_Pow(expr)


def _rust(expression) -> str:
    return _Printer().doprint(expression)


# -- building and glue -----------------------------------------------------------------


def _build(target: Path) -> tuple[Path | None, str]:
    rustc = shutil.which("rustc")
    if rustc is None:
        return None, "rustc not found: kernel.rs written, kernel.wasm not built"
    command = [
        rustc, "--target", TARGET, "--crate-type", "cdylib", "--edition", "2021",
        *BUILD_FLAGS, "kernel.rs", "-o", "kernel.wasm",
    ]
    result = subprocess.run(command, cwd=target, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        return None, f"rustc failed ({TARGET}): " + " / ".join(detail[:3])
    return target / "kernel.wasm", ""


LOADS_GLUE = """
/** Set the applied loads, three numbers per load: x, y, z in newtons. */
export function setLoads(values) {
  const mem = memory();
  values.forEach((value, i) => { mem[at('ld') + i] = value; });
}

"""

DYNAMICS_GLUE = """
/** Set the velocity state, one number per pose unknown. */
export function setVelocity(values) {
  const mem = memory();
  values.forEach((value, i) => { mem[at('v') + i] = value; });
}

/** The velocity state. */
export function velocity() {
  return Array.from(memory().subarray(at('v'), at('v') + S.q));
}

/** The acceleration at the current state, and its largest component. */
export function accelerations() {
  const residual = instance.exports.accelerations();
  return { residual, acceleration: Array.from(memory().subarray(at('acc'), at('acc') + S.q)) };
}

/** Integrate from the current state. Returns the worst constraint violation. */
export function integrate(steps) {
  return instance.exports.integrate(steps ?? manifest.integration.steps);
}

function perStep(key, steps) {
  const mem = memory();
  const count = steps ?? manifest.integration.steps;
  return Array.from({ length: count }, (_, k) => Array.from(mem.subarray(at(key) + k * S.q, at(key) + (k + 1) * S.q)));
}

/** The poses the last integration wrote, one per step. */
export const trajectory = (steps) => perStep('traj', steps);

/** The velocities the last integration wrote, one per step. */
export const velocities = (steps) => perStep('trajv', steps);

"""


def _js_glue(manifest: dict, module_b64: str) -> str:
    layout = manifest["layout"]
    # The dynamics helpers read buffers only a dynamics kernel has, so they are emitted only for
    # one: a kinematic module asked for `at('v')` would read someone else's memory.
    dynamics = manifest.get("solver") == "dynamics"
    loads = "ld" in layout["sizes"]
    dynamics_glue = DYNAMICS_GLUE if dynamics else ""
    loads_glue = LOADS_GLUE if loads else ""
    dynamics_api = (
        "  setVelocity, velocity, accelerations, integrate, trajectory, velocities,\n"
        if dynamics
        else ""
    )
    loads_api = "  setLoads,\n" if loads else ""
    return f"""// Generated by otkd. Do not edit by hand.
// model: {manifest['model']}
//
// A fixed-size kernel: {layout['slots']} f64 slots, no allocator, no imports. Write the raw
// geometry into the input blocks, call pack(), then solve() as often as you like.
export const manifest = {json.dumps(manifest, indent=2)};

const BASE64 = "{module_b64}";

let instance = null;
let view = null;
/** First f64 index of the module's static buffer; the offsets are relative to it. */
let base = 0;

const O = manifest.layout.offsets;
const S = manifest.layout.sizes;
const at = (key) => base + O[key];

function memory() {{
  if (view === null || view.buffer !== instance.exports.memory.buffer) {{
    view = new Float64Array(instance.exports.memory.buffer);
  }}
  return view;
}}

/** Instantiate the module. Call once; the returned promise is cached. */
export async function ready() {{
  if (instance) return api;
  const binary = Uint8Array.from(atob(BASE64), (c) => c.charCodeAt(0));
  const {{ instance: created }} = await WebAssembly.instantiate(binary, {{}});
  instance = created;
  base = created.exports.MEM.value / 8;
  return api;
}}

/** Reset the pose to the design position. */
export function design() {{
  instance.exports.design();
}}

/**
 * Write raw geometry and derive everything else inside the kernel.
 * `geometry` is {{ points: {{name: [x,y,z]}}, axes: {{name: [x,y,z]}}, numbers: [..] }}; anything
 * left out is the model's own value from `manifest.default_geometry`, and a `null` length is
 * the design separation.
 * Returns the kernel's status: 0 ok, 1 a degenerate axis frame, 2 a number that is not finite
 * or a compliance that is not positive.
 */
export function setGeometry(geometry) {{
  const mem = memory();
  const fallback = manifest.default_geometry;
  const points = {{ ...fallback.points, ...geometry.points }};
  const axes = {{ ...fallback.axes, ...geometry.axes }};
  const numbers = geometry.numbers ?? fallback.numbers;
  manifest.points.forEach((name, i) => mem.set(points[name], at('pts') + 3 * i));
  manifest.axes.forEach((name, i) => mem.set(axes[name], at('axs') + 3 * i));
  fallback.numbers.forEach((value, i) => {{
    mem[at('num') + i] = (i < numbers.length ? numbers[i] : value) ?? NaN;
  }});
  const status = instance.exports.pack();
  // A kernel with a load buffer starts from the model's own loads, so a page that changes nothing
  // gets the model; `setLoads` is the override, not a requirement.
  if (manifest.layout.sizes.ld) {{
    (manifest.loads ?? []).forEach((load, l) => load.force.forEach((value, k) => {{
      mem[at('ld') + 3 * l + k] = value;
    }}));
  }}
  return status;
}}

/** Set the driven coordinate(s). */
export function setDrive(value) {{
  const mem = memory();
  if (Array.isArray(value)) value.forEach((v, i) => {{ mem[at('t') + i] = v; }});
  else mem[at('t')] = value;
}}

{loads_glue}/** Solve from the current pose. Returns the residual norm (negative on failure). */
export function solve(iterations = 40) {{
  return instance.exports.solve(iterations);
}}

/** The solved pose, {{S['q']}} numbers. */
export function pose() {{
  return Array.from(memory().subarray(at('q'), at('q') + S.q));
}}

/** The residual and Jacobian at the current pose. */
export function evaluate() {{
  instance.exports.compute();
  const mem = memory();
  return {{
    rows: Array.from(mem.subarray(at('out'), at('out') + S.out)),
    jac: Array.from(mem.subarray(at('jac'), at('jac') + S.jac)),
  }};
}}

/**
 * The quantities a figure draws, at the current pose. `ic` and `rc` are null when the lines
 * are parallel — the kernel reports NaN and this turns it into null.
 */
export function metrics() {{
  instance.exports.metrics();
  const mem = memory();
  const m = Array.from(mem.subarray(at('met'), at('met') + S.met));
  const pair = (x, y) => (Number.isFinite(x) && Number.isFinite(y) ? [x, y] : null);
  return {{
    camber: m[0],
    toe: m[1],
    track: m[2],
    contact: pair(m[3], m[4]),
    ic: pair(m[5], m[6]),
    rc: pair(m[7], m[8]),
  }};
}}

/** World positions of every geometry point, in `manifest.points` order, [x, y, z] each. */
export function world() {{
  instance.exports.world();
  const mem = memory();
  const out = {{}};
  manifest.points.forEach((name, i) => {{
    out[name] = Array.from(mem.subarray(at('world') + 3 * i, at('world') + 3 * i + 3));
  }});
  return out;
}}

/** Pack, solve one frame, return the pose, points and a status. One call per interaction. */
export async function frame(geometry, drive) {{
  await ready();
  const status = setGeometry(geometry);
  design();
  setDrive(drive);
  const residual = solve();
  return {{ status, residual, q: pose(), points: world(), metrics: metrics() }};
}}

{dynamics_glue}const api = {{
  manifest, ready, design, setGeometry, setDrive, solve, pose, evaluate, metrics, world, frame,
  {loads_api}{dynamics_api}}};
export default api;
"""
