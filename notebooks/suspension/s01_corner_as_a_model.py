import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import math

    import altair as alt
    import marimo as mo
    import numpy as np
    import polars as pl
    import sympy as sp
    from open_textbook import otkd
    from open_textbook.otkd.cli.main import _latex_names as latex_names
    from open_textbook.otkd.problem.compile import _key as key_of
    from open_textbook.otkd.solvers.system import System

    import learn

    return System, alt, key_of, latex_names, learn, math, mo, np, otkd, pl, sp


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # S01 — The corner as a model

            A wheel moves 40 mm up and 40 mm down. How far does its camber change, and what is
            the simplest model that answers to a tenth of a degree? Before any of that can be
            computed, the mechanism has to become equations: bodies with unknown poses, joints
            that each lock some of the six ways two bodies can move apart, and a count that says
            whether the equations pin the mechanism down to exactly the one motion the question
            drives. This notebook builds that translation with `solvers/otkd`, the package the
            chapter's numbers come from, and runs its `check` and `compile` on the real corner.

            M08 §1–§2 used the same corner to choose a solver. This notebook stays one step
            earlier: what the rows *are*, where they come from, and how to count them.

            Book pages: *Chapter 1: Suspension kinematics* and *1.1 The question* (with its
            *Going deeper* page, *The four models, side by side*) in `books/maths-applied`.
            Design record: `solvers/otkd/docs/config-layer.md` §1–§5 and §9,
            `problem-mapping.md` §2–§4, `entry-points.md` §4.
            """),
            learn.question(
                "How does a suspension corner become a set of equations a solver can be trusted "
                "with, and how do you know there are the right number of them?"
            ),
            learn.objectives(
                [
                    "name the corner's parts, and define camber and toe from the axle vector, "
                    "signs included",
                    "say what each of otkd's four input files holds, and why the topology has no numbers",
                    "write a joint as six components, each locked, free or compliant, and read a "
                    "constraint kind as a named bundle of modes",
                    "count the unknowns (position and unit quaternion per moving body) and say why "
                    "each body needs a norm row",
                    "name every row type (hard, driver, norm, axial, plane, spring) and its expression",
                    "compute mobility as $n - \\text{rank}$, say when Grübler's count disagrees, and "
                    "say why otkd chooses its solver from the rank",
                ],
                before="M03 (rank and the SVD) and M08 §1–§2; vectors, rotation matrices, and "
                "what a Jacobian is.",
            ),
        ]
    )


@app.cell
def _(learn):
    first_q = learn.Question(
        prompt="Try first: replace the upper wishbone's hinge with two ball joints, one at the end of "
        "each leg. The model then has 21 unknowns (three moving bodies, seven numbers each) and 21 "
        "constraint rows (18 from the joints, 3 that fix each quaternion's length). Grübler's count, "
        "unknowns minus rows, gives mobility 0. Is the mechanism locked?",
        options={
            "Yes: rows equal unknowns, so it is held rigid": (
                "That is the count, and it assumes every row is independent. Counting cannot see "
                "a row that repeats the others; only the rank can."
            ),
            "No: it gains a freedom, since two ball joints are looser than a hinge": (
                "Two ball joints on one rigid body allow only the rotation about the line "
                "through them, which is what the hinge on that line allowed. The freedom is "
                "unchanged; the row count is not."
            ),
            "No: it still has one freedom, and one of the 21 rows says nothing new": (
                "The rank of the 21 rows is 20. Two ball joints pin two points of the upper arm, "
                "which leaves it free to turn about the line through them: exactly the hinge. Six "
                "rows say what five said before, so mobility is $21 - 20 = 1$."
            ),
        },
        answer="No: it still has one freedom, and one of the 21 rows says nothing new",
        revisit="s01 §5",
    )
    first_pred = learn.predict(first_q)
    first_pred
    return first_pred, first_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s01"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s01"), warm.value)


@app.cell
def _(latex_names, np, otkd, sp):
    POSE = ("px", "py", "pz", "qw", "qx", "qy", "qz")

    def joints_of(model):
        resolved = model.resolve()
        out = []
        for name in resolved.joint_order:
            joint = resolved.joints[name]
            locked = [c for c in joint.components if joint.modes[c] == "locked"]
            out.append({"joint": name, "kind": joint.kind_name, "a": joint.a, "b": joint.b, "locked": locked})
        return out

    def case(path):
        model = otkd.load(path)
        report = otkd.check(model)
        problem = report.problem
        return {
            "n": problem.n, "rank": report.rank, "redundancy": report.redundancy,
            "mobility": report.mobility, "actuators": report.actuators,
            "rows": [(row.name, row.group, row.unit, value) for row, value in report.rows],
            "singular": np.asarray(report.singular_values),
            "jacobian": problem.jacobian(problem.q0(), problem.numbers(), problem.theta0()),
            "unknowns": [f"{body}.{c}" for body in problem.moving for c in POSE],
            "joints": joints_of(model),
            "bodies": {name: list(spec.points) for name, spec in model.topology.bodies.items()},
        }

    def equations(path, shown):
        problem = otkd.compile(otkd.load(path))
        names = latex_names(problem)
        pairs = list(zip(problem.rows, problem._exprs))
        tex = {row.name: sp.latex(expr.xreplace(names)) for row, expr in pairs if row.name in shown}
        ops = {row.name: int(sp.count_ops(expr)) for row, expr in pairs}
        return tex, ops

    def library(path):
        kinds = otkd.load(path).kinds
        return {
            name: {"family": k.family, "modes": dict(k.modes), "locked": [c for c, m in k.modes.items() if m == "locked"]}
            for name, k in kinds.items()
        }

    return case, equations, library


@app.cell
def _(key_of, np, otkd):
    def split(path, point, moved):
        model = otkd.load(path)
        points = {**model.geometry.points, point: moved}
        other = model.with_geometry(model.geometry.model_copy(update={"points": points}))
        first, second = otkd.compile(model), otkd.compile(other)
        changed = np.nonzero(first.numbers() != second.numbers())[0]
        return {
            "names": first.number_names,
            "changed": [first.number_names[i] for i in changed],
            "same_key": key_of(model) == key_of(other),
            "same_rows": first._exprs is second._exprs,
        }

    return (split,)


@app.cell
def _(case, equations, learn, library, mo, split):
    with mo.persistent_cache(name="s01_otkd"):
        hinge = case(learn.corner.example("double-wishbone"))
        two_leg = case(learn.corner.example("double-wishbone-two-leg"))
        row_tex, row_ops = equations(
            learn.corner.example("double-wishbone"),
            ["lca-ground.tx", "lca-ground.rx", "lca-ground.rz", "tie-rod.length", "up.unit"],
        )
        kinds = library(learn.corner.example("double-wishbone"))
        files = split(learn.corner.example("double-wishbone"), "lbj", [0.725, 0.010, 0.150])
    return files, hinge, kinds, row_ops, row_tex, two_leg


@app.cell
def _(learn):
    payload = learn.corner.payload("double-wishbone")
    frames = payload["sweep"]["frames"]
    rest = frames[payload["meta"]["representative_frame"]]
    return frames, rest


@app.cell
def _(frames, hinge, learn, mo, np, rest):
    _role = {
        "ground": "the car's body, fixed: the frame everything is measured in",
        "lca": "lower wishbone (A-arm)",
        "uca": "upper wishbone",
        "up": "upright, with the hub and the wheel bolted to it",
    }
    _parts = ("\n" + " " * 4).join(
        f"| `{b}` | {_role[b]} | {', '.join(f'`{p}`' for p in pts) or '(none: its joints are shared sites)'} |"
        for b, pts in hinge["bodies"].items()
    )
    _wc, _wco = np.array(rest["points"]["wc"]), np.array(rest["points"]["wco"])
    _n = (_wco - _wc) / np.linalg.norm(_wco - _wc)
    _travel = [1000 * (f["points"]["wc"][2] - rest["points"]["wc"][2]) for f in (frames[0], frames[-1])]
    mo.vstack(
        [
            mo.md(r"""
            ## 1. The question, the parts, and the two angles
            """),
            learn.setting(
                "Given the corner's design points $P_k$ ($k \\in \\mathcal{K}$) and a drive "
                "$\\theta \\in \\Theta$, find for each $\\theta$ the wheel-centre travel $\\Delta z(\\theta)$, "
                "the axle's outboard unit vector $n(\\theta)$, and from it the camber $\\gamma(\\theta)$ and "
                "the toe $\\tau(\\theta)$; then find the simplest model whose $\\gamma$ is within $\\varepsilon$ "
                "of the truth over all of $\\Theta$.",
                ("\\mathcal{K}", "\\text{finite set}", "point names: `lcaf`, `lcar`, `ucaf`, `ucar`, `tri`, `lbj`, `ubj`, `wc`, `wco`, `tro`"),
                ("P_k", "\\mathbb{R}^3", "design position of point $k$; $x$ outboard, $y$ forward, $z$ up; m"),
                ("\\theta", "\\Theta = [-0.10,\\ 0.10]", "the drive (data): lower-arm rotation about its hinge from design, rad"),
                ("w_c(\\theta),\\ w_{co}(\\theta)", "\\mathbb{R}^3", "wheel centre, and a point on the axle outboard of it, m"),
                ("n(\\theta)", "S^2 \\subset \\mathbb{R}^3", "axle unit vector $(w_{co} - w_c) / \\lVert w_{co} - w_c \\rVert$, dimensionless"),
                ("\\gamma(\\theta)", "(-90°,\\ 90°)", "camber $\\arcsin(-n_z)$, deg; positive when the top of the wheel leans out"),
                ("\\psi(\\theta)", "(-180°,\\ 180°]", "plan-view heading $\\operatorname{atan2}(n_y, n_x)$ of the axle, deg"),
                ("\\tau(\\theta)", "(-180°,\\ 180°]", "toe: $\\psi(\\theta) - \\psi(0)$, deg; positive for toe-in"),
                ("\\Delta z(\\theta)", "\\mathbb{R}", "wheel-centre height change from design, mm"),
                ("\\varepsilon", "\\mathbb{R}_{>0}", "the question's tolerance on camber: 0.1°"),
                connects=(
                    r"The design points $P_k$ ($k \in \mathcal{K}$, in metres) fix the corner's geometry at rest, "
                    r"and driving the lower arm to angle $\theta \in \Theta$ (rad) moves the upright and hence the "
                    r"two axle points $w_c(\theta)$ and $w_{co}(\theta)$ in $\mathbb{R}^3$. "
                    r"From $w_c(\theta)$ alone we read the wheel-centre travel $\Delta z(\theta)$ (converted from "
                    r"metres to millimetres), while normalising $w_{co}(\theta) - w_c(\theta)$ produces the "
                    r"dimensionless axle unit vector $n(\theta) \in S^2$. "
                    r"Its vertical component $n_z$ gives camber $\gamma(\theta) = \arcsin(-n_z)$, and its "
                    r"horizontal components $(n_x, n_y)$ give heading $\psi(\theta)$ and toe "
                    r"$\tau(\theta) = \psi(\theta) - \psi(0)$, both in degrees; candidate models are judged by "
                    r"whether their camber curve stays within $\varepsilon = 0.1°$ of the full model across $\Theta$."
                ),
                notes={
                    r"$P_k$ — design coordinates and axis convention": (
                        r"All design points $P_k \in \mathbb{R}^3$ live in one right-hand world frame in metres: "
                        r"$x$ outboard, $y$ forward, $z$ up. Because the signs of camber and toe depend on $x$ "
                        r"pointing outboard, mirroring to a left-hand corner flips the sign conventions."
                    ),
                    r"$\theta \in \Theta$ — driven input, not wheel height": (
                        r"The sweep prescribes the lower arm's hinge rotation $\theta$ in radians over "
                        r"$[-0.10,\ 0.10]$, rather than prescribing wheel height directly. The vertical "
                        r"wheel-centre travel $\Delta z(\theta) = 1000\,(w_{c,z}(\theta) - P_{\mathrm{wc},z})$ is "
                        r"an output in millimetres, not the independent variable."
                    ),
                    r"$n(\theta) \in S^2$ — outboard axle unit vector": (
                        r"Defined as $(w_{co} - w_c)/\lVert w_{co} - w_c \rVert$, $n(\theta)$ lies on the unit "
                        r"sphere $S^2 \subset \mathbb{R}^3$ and is dimensionless, so its direction does not depend "
                        r"on how far outboard $w_{co}$ sits from $w_c$. The wheel plane is perpendicular to "
                        r"$n(\theta)$, so tilting the wheel tilts $n(\theta)$ by the same angle."
                    ),
                    r"$\gamma(\theta)$ — camber and its minus sign": (
                        r"Camber $\gamma = \arcsin(-n_z)$ is positive when the top of the wheel leans outboard, "
                        r"which dips the outboard end of the axle downward ($n_z < 0$) and explains the minus sign "
                        r"inside $\arcsin$. It is reported in degrees and judged against the tolerance "
                        r"$\varepsilon = 0.1°$."
                    ),
                    r"$\psi(\theta)$ and $\tau(\theta)$ — heading versus toe": (
                        r"$\psi(\theta) = \operatorname{atan2}(n_y, n_x)$ is the absolute plan-view direction of "
                        r"the axle, whereas toe $\tau(\theta) = \psi(\theta) - \psi(0)$ is its change relative to "
                        r"the design pose $\theta = 0$. On this right-hand corner ($x$ outboard, $y$ forward), "
                        r"positive $n_y$ swings the outboard axle end forward and turns the front of the wheel "
                        r"inboard (toe-in)."
                    ),
                },
            ),
            mo.md(rf"""

    **The question.** The chapter's problem has two halves. *How far does camber change over
    ±40 mm of travel* needs a model that turns travel into an angle. *What is the simplest
    model that answers to 0.1°* needs a way to compare models, by the size of what each one
    leaves out against the tolerance. Both halves start from the same object.

    **The parts.** A double-wishbone corner: two wishbones, each hinged to the body at two
    pivots and joined to the upright by a ball joint; an upright carrying the hub, so upright and
    wheel turn together; a tie rod from the steering rack to an arm on the upright, which stops
    the upright turning about the line through its ball joints. In otkd's example these are
    four bodies, and each owns the geometry points it carries:

    | body | part | points it owns |
    |---|---|---|
    {_parts}

    `lcaf`, `lcar` and `ucaf`, `ucar` are the front and rear pivots of each wishbone; `lbj`,
    `ubj` the ball joints; `tri`, `tro` the tie rod's inner and outer ends; `wc` the wheel centre
    and `wco` a point {np.linalg.norm(_wco - _wc):.3f} m outboard on the axle. The tie rod is not a
    body at all: §3 says why.

    **Axes.** $x$ lateral (positive outboard), $y$ forward, $z$ up, metres: a right-hand corner.

    **The two angles.** Both come from the axle's outboard unit vector
    $n = (w_{{co}} - w_c)/|w_{{co}} - w_c|$. The wheel's plane is perpendicular to $n$.

    - **Camber** is the wheel plane's tilt from vertical in the front view, positive when the
      top of the wheel leans *out*. Tipping the top out dips the axle's outboard end, so
      $n_z < 0$, and $\text{{camber}} = \arcsin(-n_z)$.
    - **Toe** is the change of the axle's plan-view heading $\psi = \operatorname{{atan2}}(n_y, n_x)$
      from design, positive for toe-in. A positive $n_y$ points the outboard end forward, which
      turns the front of the wheel inboard: toe-in on a right-hand corner.

    At the design pose $n = ({_n[0]:.0f}, {_n[1]:.0f}, {_n[2]:.0f})$, so this illustrative geometry
    starts at zero camber and zero toe.

    **What the study drives.** Not the wheel: the lower arm's angle about its hinge, from
    −0.10 to +0.10 rad in {len(frames)} steps. That moves the wheel centre from
    {_travel[0]:+.1f} mm to {_travel[1]:+.1f} mm, the chapter's ±40 mm with a little to spare.
    Choosing the input is part of the model; otkd's `ride-height` example drives the road instead.
    """),
        ]
    )


@app.cell
def _(learn, mo):
    camber_q = learn.Question(
        prompt="Over that sweep, about ±42 mm of wheel-centre travel, how much does the camber change "
        "from one end to the other?",
        options={
            "about 0.2 degrees": (
                "That is the size of the question's tolerance, not of the effect. If the effect were "
                "that small, no model would be worth building."
            ),
            "about 2 degrees": (
                "The arms are of unequal length and not parallel, so the upright tilts as it rises: "
                "a couple of degrees over the travel, about twenty times the tolerance."
            ),
            "about 10 degrees": (
                "A wheel leaning that far would be visible from across the road. A double wishbone "
                "is laid out to keep the wheel nearly upright; it tilts, but by degrees, not tens."
            ),
        },
        answer="about 2 degrees",
        revisit="s01 §1",
    )
    camber_pred = learn.predict(camber_q)
    drive = mo.ui.slider(-0.1, 0.1, value=0.0, step=0.0025, label="lower-arm angle (rad)", show_value=True)
    camber_pred
    return camber_pred, camber_q, drive


@app.cell
def _(np):
    def front_view(frame, radius):
        pts = {k: np.array([v[0], v[2]]) for k, v in frame["points"].items()}
        axle = (pts["wco"] - pts["wc"]) / np.linalg.norm(pts["wco"] - pts["wc"])
        up = np.array([-axle[1], axle[0]])
        segments = {
            "lower wishbone": ((pts["lcaf"] + pts["lcar"]) / 2, pts["lbj"], "linkage"),
            "upper wishbone": ((pts["ucaf"] + pts["ucar"]) / 2, pts["ubj"], "linkage"),
            "upright": (pts["lbj"], pts["ubj"], "linkage"),
            "tie rod": (pts["tri"], pts["tro"], "linkage"),
            "axle": (pts["wc"], pts["wco"], "axle"),
            "wheel plane": (pts["wc"] - radius * up, pts["wc"] + radius * up, "wheel"),
        }
        return [
            {"part": part, "group": group, "end": k, "x": float(p[0]), "z": float(p[1])}
            for part, (a, b, group) in segments.items()
            for k, p in enumerate((a, b))
        ]

    return (front_view,)


@app.cell
def _(alt, camber_pred, camber_q, drive, frames, front_view, learn, mo, pl, rest):
    _k = round((drive.value + 0.1) / 0.0025)
    _f = frames[_k]
    _seg = pl.DataFrame(front_view(_f, 0.2))
    _chart = (
        alt.Chart(_seg)
        .mark_line(point=True)
        .encode(
            x=alt.X("x:Q", scale=alt.Scale(domain=[0.2, 1.0]), title="x, outboard (m)"),
            y=alt.Y("z:Q", scale=alt.Scale(domain=[0.05, 0.6]), title="z, up (m)"),
            color=alt.Color("group:N", sort=["linkage", "axle", "wheel"]),
            detail="part:N",
            order="end:Q",
        )
    )
    _camber = [f["camber"] for f in frames]
    _toe = [f["toe"] for f in frames]
    _travel = 1000 * (_f["points"]["wc"][2] - rest["points"]["wc"][2])
    mo.vstack(
        [
            learn.reveal(
                camber_q,
                camber_pred.value,
                mo.vstack(
                    [
                        drive,
                        learn.style(_chart, width=480, height=330),
                        mo.md(
                            f"At {drive.value:+.4f} rad the wheel centre has moved {_travel:+.1f} mm; camber "
                            f"{_f['camber']:+.3f}°, toe {_f['toe']:+.3f}°.\n\n"
                            f"Over the whole sweep camber runs from {_camber[0]:+.3f}° (full droop) to "
                            f"{_camber[-1]:+.3f}° (full bump): a change of {max(_camber) - min(_camber):.2f}°, "
                            f"{(max(_camber) - min(_camber)) / 0.1:.0f} times the 0.1° tolerance. The wheel "
                            f"leans in at the top as it rises. Toe moves too, from {_toe[0]:+.3f}° to "
                            f"{_toe[-1]:+.3f}° (bump steer), which a front view cannot see. These are otkd's "
                            "committed results for this example (the book's payload); the rest of the notebook "
                            "is about the equations that produce them."
                        ),
                    ]
                ),
            ),
            learn.figure("nb-s01-corner", height="520px"),
        ]
    )


@app.cell
def _(files, learn, mo):
    _groups = {}
    for _name in files["names"]:
        _groups[_name.split(".")[0]] = _groups.get(_name.split(".")[0], 0) + 1
    mo.vstack(
        [
            mo.md(r"""
            ## 2. Three files and a library
            """),
            learn.setting(
                "Given a topology $\\mathcal{T}$, a kind library $\\mathcal{L}$, a geometry $g$ and a study "
                "$\\sigma$, find the compiled problem: the rows $\\Phi(q; g, \\theta)$ and their Jacobian "
                "$J = \\partial \\Phi / \\partial q$ as functions of $(q, g, \\theta)$, derived from "
                "$(\\mathcal{T}, \\mathcal{L})$ alone, so that a new $g$ needs no new derivation.",
                ("\\mathcal{T}", "\\text{topology}", "bodies, sites, joints with their kinds, actuators; no numbers"),
                ("\\mathcal{L}", "\\text{kind library}", "`constraints.yaml`: each kind's family and component modes"),
                ("g", "\\mathbb{R}^{n_g}", "geometry numbers: point coordinates (m), site-frame entries (dimensionless), lengths (m), compliances (m/N or rad/(N·m))"),
                ("n_g", "\\mathbb{N}", "how many geometry numbers $\\mathcal{T}$ asks for"),
                ("\\sigma", "\\text{study}", "drivers and their laws, loads, dropped rows, swept numbers"),
                ("q", "\\mathbb{R}^{n}", "the unknowns: every moving body's pose (§4)"),
                ("\\theta", "\\mathbb{R}^{a}", "drive values, one per actuator; rad or m"),
                ("\\Phi", "\\mathbb{R}^{n} \\times \\mathbb{R}^{n_g} \\times \\mathbb{R}^{a} \\to \\mathbb{R}^{r}", "the $r$ rows; each carries its own unit (m, rad or none)"),
                ("J", "\\mathbb{R}^{r \\times n}", "$\\partial \\Phi / \\partial q$, derived symbolically"),
                ("\\kappa", "(\\mathcal{T}, \\mathcal{L}) \\mapsto \\text{string}", "the compile cache key"),
                connects=(
                    r"`otkd` splits a model into symbolic structure and numerical data: the topology $\mathcal{T}$ "
                    r"and the kind library $\mathcal{L}$ determine the cache key $\kappa(\mathcal{T}, \mathcal{L})$ "
                    r"and generate the symbolic residual map $\Phi(q; g, \theta)$ and its Jacobian "
                    r"$J = \partial \Phi / \partial q$ once. "
                    r"The geometry vector $g \in \mathbb{R}^{n_g}$ supplies the design numbers (coordinates, site "
                    r"frames, lengths and compliances), while the study $\sigma$ supplies the drive values "
                    r"$\theta \in \mathbb{R}^a$ and any loads or dropped rows. "
                    r"Evaluating $\Phi$ and $J$ at a candidate pose $q \in \mathbb{R}^n$ plugs $(q, g, \theta)$ "
                    r"into those compiled expressions without re-deriving them when $g$ changes."
                ),
                notes={
                    r"$\mathcal{T}$ and $\mathcal{L}$ — structure without numbers": (
                        r"$\mathcal{T}$ (`topology.yaml`) names bodies, sites, joints and actuators, while "
                        r"$\mathcal{L}$ (`constraints.yaml`) defines what each joint kind means as component modes. "
                        r"Neither file holds coordinates or lengths, so one symbolic derivation serves every "
                        r"geometry sharing that layout."
                    ),
                    r"$g \in \mathbb{R}^{n_g}$ — packed geometry parameters": (
                        r"All numerical entries from `geometry.yaml` — point coordinates (m), site-frame matrix "
                        r"entries (dimensionless), axial lengths (m) and spring compliances (m/N or rad/(N·m)) — "
                        r"are packed into one vector of length $n_g$. Do not confuse $g$ with the unknown pose $q$: "
                        r"$g$ is fixed during a solve and varies only across design variants."
                    ),
                    r"$\Phi(q; g, \theta)$ and $J$ — compiled residual map and Jacobian": (
                        r"$\Phi$ maps unknowns $q \in \mathbb{R}^n$, geometry $g \in \mathbb{R}^{n_g}$ and drives "
                        r"$\theta \in \mathbb{R}^a$ to $r$ scalar residuals whose units vary by row (metres, "
                        r"radians or dimensionless). Its Jacobian $J = \partial \Phi / \partial q \in "
                        r"\mathbb{R}^{r \times n}$ is differentiated symbolically with respect to $q$ only, treating "
                        r"$g$ and $\theta$ as parameters."
                    ),
                    r"$\theta \in \mathbb{R}^a$ and $\sigma$ — the study's prescribed inputs": (
                        r"$\sigma$ (`study.yaml`) states the question being asked — which actuators are driven, "
                        r"which rows are dropped and which parameters are swept — and $\theta$ holds the $a$ scalar "
                        r"drive values (radians for rotational actuators, metres for translational ones). Changing "
                        r"$\sigma$ changes the question without altering the mechanism's geometry $g$."
                    ),
                    r"$\kappa(\mathcal{T}, \mathcal{L})$ — compile cache key": (
                        r"$\kappa$ is a string computed solely from topology $\mathcal{T}$ and kind library "
                        r"$\mathcal{L}$, never from $g$. Two geometries with the same $\kappa$ reuse the exact same "
                        r"compiled $\Phi$ and $J$ expressions."
                    ),
                },
            ),
            mo.md(rf"""

    otkd owns no model. It reads four files:

    | file | answers | numbers? |
    |---|---|---|
    | `topology.yaml` | which bodies, joined by which kinds of joint, at which sites; where the actuators are | none |
    | `geometry.yaml` | every coordinate, direction, length, compliance and mass | all |
    | `study.yaml` | which actuators are driven and how, loads, dropped rows, swept numbers | the question's own |
    | `constraints.yaml` | what `spherical`, `revolute`, `distance` … *mean* | none |

    **The topology holds no numbers** because it is the part that must not change when a design
    study loops over geometries. The same topology with a second geometry is a second design;
    with a second study it is a second question.

    The split is what makes the derivation reusable. `compile` turns the topology and the kinds
    into symbolic rows and their Jacobian, with every geometry number left as a symbol: for this
    corner {len(files["names"])} of them ({", ".join(f"{v} `{k}`" for k, v in _groups.items())}
    entries: point coordinates, the nine entries of each frame joint's site axes, and the tie
    rod's length). The compiled functions take $(q, g, \theta)$: pose, geometry, drive.

    **Checked here.** Moving the lower ball joint 5 mm outboard changes exactly
    {", ".join(f"`{c}`" for c in files["changed"])} in $g$. The compile cache key (topology plus
    kinds) is {"unchanged" if files["same_key"] else "changed"}, and the second `compile`
    {"returned the very same row expressions, not a re-derivation" if files["same_rows"] else "derived the rows again"}.
    The derivation is the slow part (tens of seconds for this corner), so it is done once per topology.
    """),
        ]
    )


@app.cell
def _(key_of, learn, mo):
    mo.vstack(
        [
            learn.source_file("solvers/otkd/examples/double-wishbone/topology.yaml", language="yaml"),
            learn.source_file("solvers/otkd/examples/double-wishbone/study.yaml", language="yaml"),
            learn.source_file("solvers/otkd/examples/double-wishbone/geometry.yaml", language="yaml"),
            learn.source(key_of, note="The compile cache key: topology and kinds, never geometry."),
        ]
    )


@app.cell
def _(hinge, kinds, learn, mo):
    _kind_rows = ("\n" + " " * 4).join(
        f"| `{name}` | {k['family']} | {', '.join(k['locked']) or '—'} | "
        f"{', '.join(c for c, m in k['modes'].items() if m == 'free') or '—'} | "
        f"{', '.join(c for c, m in k['modes'].items() if m == 'spring') or '—'} | {len(k['locked'])} |"
        for name, k in kinds.items()
    )
    _joint_rows = ("\n" + " " * 4).join(
        f"| `{j['joint']}` | `{j['kind']}` | `{j['a']}` → `{j['b']}` | "
        + ", ".join("`" + j["joint"] + "." + c + "`" for c in j["locked"])
        + " |"
        for j in hinge["joints"]
    )
    _hard = sum(len(j["locked"]) for j in hinge["joints"])
    _rev, _sph = len(kinds["revolute"]["locked"]), len(kinds["spherical"]["locked"])
    _rod_body = 6 * 4 - (2 * _rev + 4 * _sph)
    mo.vstack(
        [
            mo.md(r"""
            ## 3. Bodies, sites, and a joint as six components
            """),
            learn.setting(
                "Given bodies $A \\ne B$ with poses $(p_A, R_A)$ and $(p_B, R_B)$, a site with origin $o$ and "
                "frame $C$, and a kind $\\mu$ assigning each component $i \\in \\mathcal{C}$ a mode, find the "
                "scalar rows the joint contributes: $d_i = 0$ or $V_i = 0$ for each locked $i$, nothing for "
                "a free $i$, and a potential term $\\tfrac12 g_i^2 / c_i$ for a spring $i$.",
                ("\\mathcal{B}", "\\text{finite set}", "bodies: one fixed (`ground`), the rest moving"),
                ("A, B", "\\mathcal{B},\\ A \\ne B", "the bodies a joint connects, in the order `a → b`"),
                ("p_A, p_B", "\\mathbb{R}^3", "body positions, m"),
                ("R_A, R_B", "SO(3)", "body rotations, dimensionless"),
                ("q_A, q_B", "S^3 \\subset \\mathbb{R}^4", "the bodies' unit quaternions (§4)"),
                ("o", "\\mathbb{R}^3", "site origin, world coordinates at design, m"),
                ("C", "SO(3)", "site frame: columns are the site's $x, y, z$ in world; $z$ is the joint axis"),
                ("x_A, x_B", "\\mathbb{R}^3", "the site as carried by each body, $p + R o$, m"),
                ("d", "\\mathbb{R}^3", "relative translation $C^{\\mathsf T} R_A^{\\mathsf T} (x_B - x_A)$, components $t_x, t_y, t_z$, m"),
                ("\\phi,\\ u", "\\mathbb{R} \\times S^2", "angle (rad) and unit axis of the relative rotation of $B$ from $A$"),
                ("V", "\\mathbb{R}^3", "vector part of $q_A^{-1} q_B$ in the site frame, components $r_x, r_y, r_z$, dimensionless"),
                ("\\mathcal{C}", "\\{t_x, t_y, t_z, r_x, r_y, r_z\\}", "components of the `frame` family; `axial` has $\\{\\text{length}\\}$, `plane` has $\\{\\text{gap}\\}$"),
                ("\\mu", "\\mathcal{C} \\to \\{\\text{locked}, \\text{free}, \\text{spring}\\}", "a kind: the mode of each component"),
                ("g_i", "\\mathbb{R}", "the residual of component $i$ ($d_i$, $V_i$, or a length or gap error); m or none"),
                ("c_i", "\\mathbb{R}_{\\ge 0}", "compliance of a spring component, m/N or rad/(N·m)"),
                ("L", "\\mathbb{R}_{>0}", "a `distance` joint's length, m"),
                connects=(
                    r"For two bodies $A, B \in \mathcal{B}$ sharing a site $(o, C)$ at design, their poses "
                    r"$(p_A, R_A)$ and $(p_B, R_B)$ carry the common origin $o$ to $x_A$ and $x_B$ in world "
                    r"coordinates, and projecting $x_B - x_A$ back through $R_A^{\mathsf T}$ and $C^{\mathsf T}$ "
                    r"yields the three translation residuals $d = (t_x, t_y, t_z)$ in metres. "
                    r"In parallel, the relative quaternion $q_A^{-1} q_B$ projected into the site frame $C$ yields "
                    r"the three dimensionless rotation residuals $V = (r_x, r_y, r_z)$. "
                    r"The joint's kind $\mu$ maps each component $i \in \mathcal{C}$ to its role: a hard row "
                    r"$g_i = 0$ if `locked`, nothing if `free`, or a potential term $\tfrac12 g_i^2 / c_i$ if "
                    r"`spring`; `axial` and `plane` families instead supply one scalar residual (`length` using "
                    r"$L$, or `gap`)."
                ),
                notes={
                    r"$o$ and $C \in SO(3)$ — site origin and frame": (
                        r"$o \in \mathbb{R}^3$ is the site's world position at design (m), and the columns of "
                        r"$C \in SO(3)$ are the site's local $x, y, z$ unit axes in world coordinates. By "
                        r"convention the third column (site $z$) is the joint axis, so a revolute joint frees $r_z$ "
                        r"and a prismatic joint frees $t_z$."
                    ),
                    r"$x_A, x_B$ and $d \in \mathbb{R}^3$ — relative site translation": (
                        r"Because every body frame coincides with the world frame at design, body $A$ carries $o$ "
                        r"to $x_A = p_A + R_A o$, and similarly $x_B = p_B + R_B o$. Multiplying $x_B - x_A$ by "
                        r"$C^{\mathsf T} R_A^{\mathsf T}$ expresses the separation in $A$'s moving copy of the site "
                        r"frame, giving the components $(t_x, t_y, t_z)$ in metres."
                    ),
                    r"$q_A, q_B$ and $V \in \mathbb{R}^3$ — quaternion rotation residual": (
                        r"$q_A, q_B \in S^3$ encode the same orientations as $R_A, R_B \in SO(3)$, and "
                        r"$q_A^{-1} q_B$ is the relative rotation of $B$ from $A$ by angle $\phi$ about unit axis "
                        r"$u \in S^2$. Its vector part in the site frame, "
                        r"$V = C^{\mathsf T} \operatorname{vec}(q_A^{-1} q_B) = \sin(\phi/2)\, C^{\mathsf T} u$, "
                        r"is dimensionless and polynomial in the unknowns, avoiding trigonometric singularities at "
                        r"$\phi = 0$."
                    ),
                    r"$\mathcal{C}$ and $\mu$ — component set and kind map": (
                        r"For `frame` joints $\mathcal{C} = \{t_x, t_y, t_z, r_x, r_y, r_z\}$, while `axial` has "
                        r"$\{\text{length}\}$ and `plane` has $\{\text{gap}\}$. A kind $\mu$ assigns every "
                        r"component in $\mathcal{C}$ one of `locked`, `free` or `spring` with no implicit defaults, "
                        r"and the body ordering `a → b` sets the sign of $d$ and $V$."
                    ),
                    r"$g_i$ and $c_i$ — generic residual and spring compliance": (
                        r"$g_i \in \mathbb{R}$ stands for whichever scalar component residual applies ($d_i$, "
                        r"$V_i$, length error or plane gap), in metres or dimensionless. Compliance $c_i \ge 0$ is "
                        r"the inverse of stiffness (m/N or rad/(N·m)), so a smaller $c_i$ is stiffer and $c_i = 0$ "
                        r"is the rigid limit; do not confuse $g_i$ here with the geometry vector $g$ of §2."
                    ),
                    r"$L \in \mathbb{R}_{>0}$ — distance-joint length": (
                        r"An `axial` `distance` joint writes one scalar row $\lVert x_B - x_A \rVert - L = 0$ in "
                        r"metres between a point on $A$ and a point on $B$, without introducing an intermediate "
                        r"rigid body."
                    ),
                },
            ),
            mo.md(rf"""

    **A site** is a named point with axes: an origin $o$ and a frame $C$ (columns: the site's
    $x, y, z$ in world). Every body's local frame *is* the world frame at the design pose, so a
    joint's site is one point that both bodies share at design, and geometry is written once,
    in world coordinates, as CAD exports it.

    **A joint between bodies $A$ and $B$ at a site** compares where each body puts that site.
    With poses $(p_A, R_A)$ and $(p_B, R_B)$:

    $$
    x_A = p_A + R_A o,\qquad x_B = p_B + R_B o,\qquad
    d = C^{{\mathsf T}} R_A^{{\mathsf T}} (x_B - x_A).
    $$

    $d$ is $B$'s displacement from $A$ at the site, in $A$'s copy of the site frame: three
    components $t_x, t_y, t_z$. For the relative rotation, take the quaternion $q_A^{{-1}} q_B$. A
    rotation by $\phi$ about a unit axis $u$ is the quaternion
    $(\cos\tfrac\phi2,\ \sin\tfrac\phi2\, u)$, so the vector part in the site frame is

    $$
    V = C^{{\mathsf T}} \operatorname{{vec}}(q_A^{{-1}} q_B) = \sin\tfrac\phi2\; C^{{\mathsf T}} u,
    $$

    three more components $r_x, r_y, r_z$. $d = 0$ and $V = 0$ mean the two copies of the site
    coincide and are aligned. $V$ is a polynomial in the unknowns (no $\arctan$, no $\log$), smooth
    through $\phi = 0$.

    **Each component has a mode.** `locked` writes the row $d_i = 0$ or $V_i = 0$. `free` writes
    nothing: it is a coordinate the mechanism may use, and an actuator may prescribe.
    `spring` keeps the same expression $g_i(q)$ but puts $\tfrac12 g_i^2 / c_i$ into a potential
    instead of setting $g_i = 0$ (compliance $c_i$, so $c = 0$ is the rigid row). The site's $z$ is
    the axis: a revolute frees $r_z$, a prismatic frees $t_z$.

    **A constraint kind is a named bundle of modes**, read from `examples/constraints.yaml`; the
    package itself knows no kind by name. The library this corner uses:

    | kind | family | locked | free | spring | hard rows |
    |---|---|---|---|---|---|
    {_kind_rows}

    The `axial` and `plane` families have one component each: `length`, the distance between a
    point on $A$ and a point on $B$, and `gap`, a point's signed height above a plane.

    **The corner's joints**, and the rows each writes:

    | joint | kind | bodies | rows |
    |---|---|---|---|
    {_joint_rows}

    {_hard} hard rows in all.

    **An actuator** names one *free* component of one frame joint: `lca-drive` acts on
    `lca-ground.rz`, the lower arm's hinge angle. A rotational actuator needs exactly one free
    rotation on its joint, because "the angle" is not a single coordinate of a joint free about
    two axes.

    **Why the tie rod is a distance, not a body.** A rod with a ball joint at each end can spin
    about its own axis, and nothing resists it. As a fifth body it would add 6 freedoms and 6 rows,
    and the count becomes $6 \times 4 - (2 \times {_rev} + 4 \times {_sph}) = {_rod_body}$: the
    wheel's travel plus that idle spin, which no actuator drives, so `check` would refuse the
    model. The `distance` row, $|x_B - x_A| - L = 0$, says only what the rod does: it keeps two
    points a fixed distance apart.
    """),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.source_file(
                "solvers/otkd/examples/constraints.yaml", language="yaml", start=30, end=77,
                note="The kind library the examples share. Every component must be listed: omission is an error, not a default.",
            ),
            learn.breaks(learn.bank.breaks("s01", 3)),
        ]
    )


@app.cell
def _(hinge, learn, mo):
    _check = ("\n" + " " * 4).join(
        f"| `{name}` | {group} | {unit or '—'} | {value:+.1e} |" for name, group, unit, value in hinge["rows"]
    )
    _per_body = hinge["n"] // len([b for b in hinge["unknowns"] if b.endswith(".px")])
    mo.vstack(
        [
            mo.md(r"""
            ## 4. Unknowns and rows
            """),
            learn.setting(
                "Given the moving bodies $\\mathcal{M}$ and the corner's joints and actuator, find the unknown "
                "vector $q$ and the row map $\\Phi$ (hard, driver, norm and spring rows) such that "
                "$\\Phi(q_0; g, 0) = 0$ at the design pose; then ask which rows $q$ needs for every "
                "solution to be a rigid pose of each body.",
                ("\\mathcal{M}", "\\subset \\mathcal{B}", "the moving bodies: `lca`, `uca`, `up`"),
                ("p_b", "\\mathbb{R}^3", "position of body $b \\in \\mathcal{M}$, m"),
                ("q_b = (q_w, v)", "\\mathbb{R}^4", "quaternion of body $b$, $v = (q_x, q_y, q_z)$; a rotation only when $\\lVert q_b \\rVert = 1$"),
                ("R(q_b)", "\\mathbb{R}^{3 \\times 3}", "$(q_w^2 - \\lVert v \\rVert^2) I + 2 v v^{\\mathsf T} + 2 q_w [v]_\\times$"),
                ("q", "\\mathbb{R}^{n},\\ n = 7 \\lvert \\mathcal{M} \\rvert", "the unknowns: $(p_b, q_b)$ for each moving body"),
                ("q_0", "\\mathbb{R}^{n}", "design pose: $p_b = 0$, $q_b = (1, 0, 0, 0)$"),
                ("g", "\\mathbb{R}^{n_g}", "geometry numbers (§2), held fixed here"),
                ("\\theta", "\\mathbb{R}", "the drive: lower-arm hinge angle, rad"),
                ("\\Phi", "\\mathbb{R}^{n} \\to \\mathbb{R}^{r}", "rows in otkd's order: joint rows, drivers, norms; m, rad or none"),
                ("J", "\\mathbb{R}^{r \\times n}", "$\\partial \\Phi / \\partial q$ at $q_0$"),
                ("J_c", "\\mathbb{R}^{r_c \\times n}", "the hard and norm rows of $J$, driver left out"),
                ("L", "\\mathbb{R}_{>0}", "tie-rod length, m"),
                ("\\Pi", "\\mathbb{R}^{n} \\to \\mathbb{R}", "potential of the spring terms and loads, J"),
                connects=(
                    r"Each moving body $b \in \mathcal{M}$ contributes seven unknowns $(p_b, q_b) \in "
                    r"\mathbb{R}^3 \times \mathbb{R}^4$, stacked into $q \in \mathbb{R}^n$ with "
                    r"$n = 7 \lvert \mathcal{M} \rvert$ and known design pose $q_0$. "
                    r"With geometry $g$ fixed and drive $\theta$ applied, $\Phi(q; g, \theta)$ collects every "
                    r"non-spring scalar equation in order — joint hard rows (including axial length $L$), driver "
                    r"rows and one norm row per moving body — while any `spring` components and external loads "
                    r"enter the potential $\Pi(q)$ in joules. "
                    r"Differentiating $\Phi$ at $q_0$ gives the full Jacobian $J \in \mathbb{R}^{r \times n}$, and "
                    r"leaving out the driver rows gives the constraint Jacobian $J_c \in \mathbb{R}^{r_c \times n}$."
                ),
                notes={
                    r"$q_b = (q_w, v)$ versus $q$ — body quaternion and stacked pose": (
                        r"Do not confuse a single body's four-number quaternion $q_b = (q_w, q_x, q_y, q_z) \in "
                        r"\mathbb{R}^4$ with the full unknown vector $q \in \mathbb{R}^n$ stacking $(p_b, q_b)$ "
                        r"over all moving bodies $b \in \mathcal{M}$. At the design pose $q_0$, every body has "
                        r"$p_b = 0$ and $q_b = (1, 0, 0, 0)$ because every body frame matches the world frame at "
                        r"rest."
                    ),
                    r"$R(q_b)$ — polynomial rotation formula": (
                        r"$R(q_b) = (q_w^2 - \lVert v \rVert^2) I + 2 v v^{\mathsf T} + 2 q_w [v]_\times$ maps "
                        r"$q_b \in \mathbb{R}^4$ to a $3 \times 3$ matrix using polynomials only, so its "
                        r"derivatives are smooth everywhere, including at $v = 0$. It represents a proper rotation "
                        r"in $SO(3)$ only when $\lVert q_b \rVert = 1$; $[v]_\times$ is the $3 \times 3$ "
                        r"skew-symmetric cross-product matrix of $v$."
                    ),
                    r"$\Phi$ — row groups and mixed units": (
                        r"$\Phi$ orders its $r$ scalar rows as hard joint rows (m, or dimensionless for $V_i$), "
                        r"then actuator driver rows (rad or m), then one norm row $\lVert q_b \rVert^2 - 1 = 0$ "
                        r"(dimensionless) per moving body. Because rows carry different physical units, residuals "
                        r"and tolerances must be read with each row's unit in mind."
                    ),
                    r"$J$ versus $J_c$ — full Jacobian and constraint Jacobian": (
                        r"$J = \partial \Phi / \partial q \in \mathbb{R}^{r \times n}$ includes the driver rows, "
                        r"whereas $J_c \in \mathbb{R}^{r_c \times n}$ keeps only the hard joint rows and the body "
                        r"norm rows. Omitting the drivers from $J_c$ isolates the freedoms of the unactuated "
                        r"mechanism."
                    ),
                    r"$\Pi(q)$ — elastic and load potential": (
                        r"$\Pi(q) = \tfrac12 \sum g_i(q)^2 / c_i - \sum F \cdot x(q)$ has units of joules (N·m) "
                        r"and enters the solve only when the model has `spring` components or external loads; a "
                        r"purely rigid kinematic model solves $\Phi = 0$ without $\Pi$."
                    ),
                },
            ),
            mo.md(rf"""

    **Unknowns.** Each moving body has a position $p$ and a unit quaternion
    $q = (q_w, q_x, q_y, q_z)$: {_per_body} numbers. The corner has
    {len(hinge["unknowns"]) // _per_body} moving bodies, so $n = {hinge["n"]}$. The design pose is
    exact and known: $p = 0$, $q = (1, 0, 0, 0)$ for every body, because every body's frame is the
    world frame at design.

    **Why a quaternion.** A rotation vector $\omega$ (angle times axis) has three numbers, but
    $R = \exp([\omega]_\times)$ has a derivative of the form $0/0$ at $\omega = 0$, and $\omega = 0$
    is the design pose every model is assembled, checked and first solved at. The quaternion's
    rotation matrix

    $$
    R(q) = (q_w^2 - |v|^2)\, I + 2\, v v^{{\mathsf T}} + 2\, q_w [v]_\times, \qquad v = (q_x, q_y, q_z),
    $$

    is a polynomial, so every row and its Jacobian are exact everywhere. The cost is a fourth
    number for three rotations, and one more row per body, the **norm row**
    $q_w^2 + q_x^2 + q_y^2 + q_z^2 - 1 = 0$. Whether the joints would pin the fourth number
    without it is the prediction below.

    **Rows**, one scalar equation each, named `<joint>.<component>`:

    | group | from | expression | unit |
    |---|---|---|---|
    | hard | a `locked` frame component | $d_i$ or $V_i$ | m, or none |
    | hard (axial) | a `distance` joint | $\lvert x_B - x_A \rvert - L$ | m |
    | hard (plane) | a `plane-gap` joint | $n \cdot (x_B - x_A) - g$ | m |
    | driver | a `position` actuator | $2 \operatorname{{atan2}}(V_i, w) - \theta$, or $d_i - \theta$ | rad or m |
    | norm | each moving body | $\lvert q \rvert^2 - 1$ | none |
    | spring | a `spring` component | the same $g_i(q)$, entering $\Pi = \tfrac12 \sum g_i^2 / c_i - \sum F \cdot x$ | m, or none |

    The driver reads the signed angle about the site axis: near design $2\operatorname{{atan2}}(V_z, w)
    \approx 2 V_z = 2\sin\tfrac\theta2 \approx \theta$. It is the only trigonometry in the model.

    **`check` on the corner** evaluates every row at the design pose (each must be zero to
    $10^{{-9}}$, or the model is not assembled):

    | row | group | unit | design residual |
    |---|---|---|---|
    {_check}
    """),
        ]
    )


@app.cell
def _(mo, row_ops, row_tex):
    _shown = ["lca-ground.tx", "lca-ground.rx", "uca-ground.tx", "lca-up.tx", "tie-rod.length", "lca-ground.rz", "up.unit"]
    _ops = ("\n" + " " * 12).join(f"| `{name}` | {row_ops[name]} |" for name in _shown)
    _cli = "\n".join(
        f"{name.replace('.', chr(92) + ',')} &: {row_tex[name]} = 0" for name in ("lca-ground.tx", "tie-rod.length")
    )
    mo.vstack(
        [
            mo.md(rf"""
            **The rows themselves**, from `otkd.compile` in the names `otkd compile --format latex`
            prints ($P$ a design point, $C$ a site-frame entry, $p, q$ the unknowns, $\theta$ the drive).
            The hinge's locked rotation about its site $x$, the driver, and a norm row:

            $$\texttt{{lca-ground.rx}}:\quad {row_tex["lca-ground.rx"]} = 0$$

            $$\texttt{{lca-ground.rz}}:\quad {row_tex["lca-ground.rz"]} = 0$$

            $$\texttt{{up.unit}}:\quad {row_tex["up.unit"]} = 0$$

            The ground side has $q_w = 1$, $v = 0$, so $V$ for a hinge to ground is $C^{{\mathsf T}} v_{{\text{{lca}}}}$,
            linear. A translation row between two *moving* bodies multiplies two rotation matrices
            and is expanded in full, which is why otkd derives rows and never asks for them by hand.
            Operation counts of the expanded expressions:

            | row | operations |
            |---|---|
            {_ops}
            """),
            mo.accordion(
                {
                    "compile --format latex: lca-ground.tx and tie-rod.length": mo.md(
                        f"```text\n{_cli}\n```"
                    )
                }
            ),
        ]
    )


@app.cell
def _(alt, hinge, learn, mo, np, pl):
    _J = np.asarray(hinge["jacobian"])
    _names = [r[0] for r in hinge["rows"]]
    _cells = pl.DataFrame(
        [
            {"row": _names[i], "unknown": hinge["unknowns"][j], "|J|": float(abs(_J[i, j]))}
            for i in range(_J.shape[0])
            for j in range(_J.shape[1])
            if abs(_J[i, j]) > 1e-12
        ]
    )
    _chart = (
        alt.Chart(_cells)
        .mark_rect()
        .encode(
            x=alt.X("unknown:N", sort=hinge["unknowns"], title=None, axis=alt.Axis(labelAngle=-60)),
            y=alt.Y("row:N", sort=_names, title=None),
            color=alt.Color("|J|:Q", scale=alt.Scale(scheme="blues"), title="|J|"),
            tooltip=["row", "unknown", alt.Tooltip("|J|:Q", format=".3f")],
        )
    )
    mo.vstack(
        [
            mo.md(
                f"**The Jacobian at the design pose**, {_J.shape[0]} rows by {_J.shape[1]} unknowns, "
                f"{len(_cells)} non-zero entries. Each joint's rows touch only the bodies it joins; "
                "rows to ground touch one body. The norm rows touch only $q_w$, with entry 2: at "
                "$q = (1, 0, 0, 0)$ the derivative of $|q|^2 - 1$ is $2q$."
            ),
            learn.style(_chart, width=520, height=420),
        ]
    )


@app.cell
def _(learn):
    norm_q = learn.Question(
        prompt="Delete the upright's norm row `up.unit` and keep every other constraint row. The mobility "
        "(unknowns minus the rank of the constraint rows) becomes",
        options={
            "1: the joints already fix the upright's orientation, so the row was spare": (
                "The joints fix where the upright's points go, but not how long its quaternion is. "
                "Without the row the rank falls by one."
            ),
            "2: the quaternion's length becomes a free direction": (
                "$R(q)$ is $|q|^2$ times a rotation, so a longer $q$ scales the upright about the "
                "origin; the arms can swing to absorb it. One more freedom, rank 19."
            ),
            "0: the model has one row fewer, so nothing can move": (
                "Removing a row can only lower the rank, so mobility can only rise. Fewer rows "
                "never lock a mechanism."
            ),
        },
        answer="2: the quaternion's length becomes a free direction",
        revisit="s01 §4",
    )
    norm_pred = learn.predict(norm_q)
    norm_pred
    return norm_pred, norm_q


@app.cell
def _(hinge, learn, mo, norm_pred, norm_q, np):
    _J = np.asarray(hinge["jacobian"])
    _names = [r[0] for r in hinge["rows"]]
    _cons = [i for i, r in enumerate(hinge["rows"]) if r[1] in ("hard", "norm")]

    def _rank(rows):
        _s = np.linalg.svd(_J[rows], compute_uv=False)
        return int((_s > 1e-10 * _s[0]).sum())

    _drops = {b: _rank([i for i in _cons if _names[i] != f"{b}.unit"]) for b in ("lca", "uca", "up")}
    _base = np.linalg.svd(_J[_cons])[2][-1]
    _keep = [i for i in _cons if _names[i] != "up.unit"]
    _null = np.linalg.svd(_J[_keep])[2][-2:].T
    _extra = np.linalg.svd(_null - np.outer(_base, _base @ _null))[0][:, 0]
    _top = np.argsort(-np.abs(_extra))[:3]
    _table = ("\n" + " " * 8).join(f"| `{b}.unit` | {r} | {hinge['n'] - r} |" for b, r in _drops.items())
    learn.reveal(
        norm_q,
        norm_pred.value,
        mo.md(rf"""
        All {len(_cons)} constraint rows: rank {_rank(_cons)}, mobility {hinge["n"] - _rank(_cons)}. Drop one
        norm row at a time:

        | dropped | rank | mobility |
        |---|---|---|
        {_table}

        The new free direction (the part of the null space not already there) has its largest
        entries at {", ".join(f"`{hinge['unknowns'][i]}` ({_extra[i]:+.2f})" for i in _top)}: the
        upright's quaternion grows while the body shifts and the arms swing. Because $R(q)$ is
        homogeneous of degree 2, a non-unit $q$ gives $|q|^2$ times a rotation: a scaling of the
        upright's points about the world origin. The joint rows fix where three of those points go,
        not the length of $q$, and to first order a scaled, shifted upright with the arms swung to
        match satisfies them all. The rank finds that without anyone having to see it.
        """),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s01", 4))


@app.cell
def _(hinge, learn, mo):
    _hard = sum(1 for r in hinge["rows"] if r[1] == "hard")
    _norm = sum(1 for r in hinge["rows"] if r[1] == "norm")
    mo.vstack(
        [
            mo.md(r"""
            ## 5. Counting: Grübler against the rank
            """),
            learn.setting(
                "Given a model's unknowns $q \\in \\mathbb{R}^n$, its constraint rows (hard and norm) with "
                "Jacobian $J_c$ at the design pose $q_0$, its driver rows and its $a$ position actuators, "
                "find the mobility $M = \\dim \\ker J_c$ and the redundancy $\\rho$, compare $M$ with "
                "Grübler's count, and decide the solver class.",
                ("N", "\\mathbb{N}", "bodies, the fixed one included"),
                ("c_j", "\\mathbb{N}", "constraints joint $j$ imposes: its locked components"),
                ("M_{\\text{count}}", "\\mathbb{Z}", "Grübler's count $6(N - 1) - \\sum_j c_j$"),
                ("n", "\\mathbb{N}", "unknowns, $7(N - 1)$"),
                ("r_c", "\\mathbb{N}", "hard plus norm rows"),
                ("J_c", "\\mathbb{R}^{r_c \\times n}", "Jacobian of the hard and norm rows at $q_0$, rows in m or none"),
                ("J", "\\mathbb{R}^{r \\times n}", "Jacobian of every non-spring row, driver included"),
                ("\\sigma_1 \\ge \\sigma_2 \\ge \\dots", "\\mathbb{R}_{\\ge 0}", "singular values of $J_c$"),
                ("\\operatorname{rank}", "\\mathbb{R}^{r \\times n} \\to \\mathbb{N}", "number of $\\sigma_i > 10^{-10} \\sigma_1$"),
                ("M", "\\mathbb{N}", "mobility $n - \\operatorname{rank} J_c$"),
                ("\\rho", "\\mathbb{N}", "redundancy: rows of $J$ minus $\\operatorname{rank} J$"),
                ("a", "\\mathbb{N}", "position actuators; `check` requires $M = a$"),
                connects=(
                    r"From the model's $N$ bodies (including `ground`) and its joint constraint counts $c_j$, "
                    r"Grübler's formula produces the integer count $M_{\text{count}} = 6(N - 1) - \sum_j c_j$, "
                    r"which in `otkd`'s coordinates equals $n - r_c$ because each moving body adds $7$ unknowns "
                    r"and $1$ norm row. "
                    r"To test linear independence at the design pose $q_0$, `otkd` takes the SVD of the constraint "
                    r"Jacobian $J_c \in \mathbb{R}^{r_c \times n}$, counts its singular values above "
                    r"$10^{-10} \sigma_1$ to get $\operatorname{rank} J_c$, and defines the true mobility "
                    r"$M = n - \operatorname{rank} J_c$, which `check` compares against the actuator count $a$. "
                    r"Including the driver rows gives the full Jacobian $J \in \mathbb{R}^{r \times n}$, whose "
                    r"excess of rows over rank is the redundancy $\rho$; together, $\operatorname{rank} J$, "
                    r"$\rho$ and the presence of springs determine the solver class."
                ),
                notes={
                    r"$N$, $n$ and $r_c$ — translating bodies into matrix dimensions": (
                        r"$N$ counts all bodies including the fixed `ground`, so there are $N - 1$ moving bodies "
                        r"and $n = 7(N - 1)$ scalar unknowns. $r_c$ counts every hard joint row plus the $N - 1$ "
                        r"quaternion norm rows, excluding driver rows, so "
                        r"$n - r_c = 6(N - 1) - \sum_j c_j = M_{\text{count}}$."
                    ),
                    r"$M_{\text{count}}$ versus $M$ — combinatorial count versus rank mobility": (
                        r"$M_{\text{count}} \in \mathbb{Z}$ depends only on how many bodies and locked components "
                        r"are listed (and can be zero or negative), whereas $M = n - \operatorname{rank} J_c \in "
                        r"\mathbb{N}$ measures the dimension of the first-order free-motion space $\ker J_c$ at "
                        r"$q_0$. Because $\operatorname{rank} J_c \le r_c$, $M_{\text{count}}$ never exceeds $M$."
                    ),
                    r"$\sigma_i$ and $\operatorname{rank}$ — SVD tolerance": (
                        r"The singular values $\sigma_1 \ge \sigma_2 \ge \dots \ge 0$ of $J_c$ (or $J$) are "
                        r"ordered largest to smallest, and $\operatorname{rank}$ counts those strictly larger than "
                        r"$10^{-10} \sigma_1$. Comparing the smallest kept singular value with $10^{-10} \sigma_1$ "
                        r"shows whether the rank decision sits cleanly away from round-off."
                    ),
                    r"$J_c$ versus $J$, and $\rho$ — redundancy with drivers included": (
                        r"$J_c$ omits the driver rows so $M = n - \operatorname{rank} J_c$ counts the unactuated "
                        r"freedoms, while $J$ includes the $a$ driver rows so $\rho = r - \operatorname{rank} J$ "
                        r"counts how many equations in the full system are linearly dependent on the rest. A square "
                        r"system has $\rho = 0$ and $\operatorname{rank} J = n$; $\rho > 0$ with "
                        r"$\operatorname{rank} J = n$ is redundant."
                    ),
                    r"$a$ — position actuators and the `check` gate": (
                        r"$a \in \mathbb{N}$ is the number of prescribed position drivers in the study. "
                        r"`otkd.check` requires $M = a$ so that the drivers supply exactly the freedoms the "
                        r"mechanism possesses."
                    ),
                },
            ),
            mo.md(rf"""

    **The count.** Grübler's (Kutzbach's) formula for a spatial mechanism of $N$ bodies, one fixed,
    gives each moving body 6 freedoms and subtracts the constraints $c_j$ each joint imposes:

    $$
    M_{{\text{{count}}}} = 6(N - 1) - \sum_j c_j.
    $$

    In otkd's terms each moving body has 7 unknowns and 1 norm row, which is the same 6, so the
    count is $n$ minus the hard and norm rows. For the corner: ${hinge["n"]} - ({_hard} + {_norm}) =
    {hinge["n"] - _hard - _norm}$.

    **The rank.** Write $J_c$ for the Jacobian of the hard and norm rows at the design pose (the
    driver row left out). Its null space is the set of first-order motions the joints allow, so

    $$
    \text{{mobility}} = n - \operatorname{{rank}} J_c,\qquad
    \text{{redundancy}} = (\text{{rows with the driver}}) - \operatorname{{rank}}(\text{{those rows}}).
    $$

    Since a rank never exceeds the row count, $n - \operatorname{{rank}} J_c \ge n - \text{{rows}}$: the
    count is a **lower bound** on the mobility, equal to it exactly when the rows are
    independent. otkd computes the rank from the SVD with a relative tolerance of $10^{{-10}}$, at
    no cost, because the Jacobian is already symbolic. The corner's {len(hinge["singular"])} singular
    values of $J_c$ run from {hinge["singular"][0]:.3f} down to {hinge["singular"][-1]:.4f}: the
    smallest is {hinge["singular"][-1] / hinge["singular"][0]:.1e} of the largest, nowhere near the
    tolerance, so the rank is unambiguous. `check` then requires mobility to equal the number of
    position actuators: {hinge["mobility"]} against {hinge["actuators"]} here.

    Your prediction at the top is answered here.
    """),
        ]
    )


@app.cell
def _(first_pred, first_q, hinge, learn, mo, two_leg):
    def _line(label, c):
        cons = sum(1 for r in c["rows"] if r[1] in ("hard", "norm"))
        return f"| {label} | {c['n']} | {cons} | {c['n'] - cons} | {c['rank']} | {c['mobility']} | {c['redundancy']} |"

    learn.reveal(
        first_q,
        first_pred.value,
        mo.md(f"""
        From `otkd.check` on both models:

        | model | $n$ | constraint rows | count | rank of $J_c$ | mobility | redundancy |
        |---|---|---|---|---|---|---|
        {_line("double-wishbone (hinge)", hinge)}
        {_line("double-wishbone-two-leg", two_leg)}

        The two-leg model's count says 0 and its rank says {two_leg["mobility"]}. A count would reject
        the model the chapter exists to explain; the rank reports the truth, one freedom and one
        spare row. M08 §2 finds which row with the left null space of the SVD.
        """),
    )


@app.cell
def _(kinds):
    def kind_options(joint):
        base = set(joint["locked"])
        family = kinds[joint["kind"]]["family"]
        fits = [n for n, k in kinds.items() if k["family"] == family and k["locked"] and set(k["locked"]) <= base]
        return fits + ["(none)"]

    return (kind_options,)


@app.cell
def _(mo):
    pick_model = mo.ui.radio(
        {"one hinge per arm (double-wishbone)": "hinge", "upper arm as two legs (double-wishbone-two-leg)": "two_leg"},
        value="one hinge per arm (double-wishbone)",
        label="model",
    )
    return (pick_model,)


@app.cell
def _(hinge, kind_options, mo, pick_model, two_leg):
    pick_case = {"hinge": hinge, "two_leg": two_leg}[pick_model.value]
    pick_kinds = mo.ui.dictionary(
        {j["joint"]: mo.ui.dropdown(kind_options(j), value=j["kind"], label=j["joint"]) for j in pick_case["joints"]}
    )
    return pick_case, pick_kinds


@app.cell
def _(np):
    def count(case, picks, kinds):
        names = [r[0] for r in case["rows"]]
        hard = [f"{j['joint']}.{c}" for j in case["joints"] if picks[j["joint"]] in kinds for c in kinds[picks[j["joint"]]]["locked"]]
        norm = [r[0] for r in case["rows"] if r[1] == "norm"]
        driver = [r[0] for r in case["rows"] if r[1] == "driver"]
        jac = np.asarray(case["jacobian"])

        def rank(rows):
            s = np.linalg.svd(jac[[names.index(x) for x in rows]], compute_uv=False)
            return int((s > 1e-10 * s[0]).sum())

        n, rank_c, rank_all = case["n"], rank(hard + norm), rank(hard + norm + driver)
        return {
            "n": n, "rows": len(hard) + len(norm), "count": n - len(hard) - len(norm), "rank": rank_c,
            "mobility": n - rank_c, "redundancy": len(hard) + len(norm) + len(driver) - rank_all, "rank_all": rank_all,
        }

    def verdict(c, picks, kinds):
        kind = kinds.get(picks["lca-ground"])
        if kind is None:
            return "refused at load: the actuator's joint is gone"
        free = [r for r in ("rx", "ry", "rz") if kind["modes"][r] == "free"]
        if free != ["rz"]:
            return f"refused at load: the actuator needs rz to be the only free rotation of lca-ground (free: {', '.join(free)})"
        if c["mobility"] != 1:
            return f"refused by check: mobility {c['mobility']} against 1 position actuator"
        if c["rank_all"] < c["n"]:
            return "under-determined: refused"
        return "square: Newton" if c["redundancy"] == 0 else "redundant: least squares, then the SVD names the spare row"

    return count, verdict


@app.cell
def _(count, kinds, mo, pick_case, pick_kinds, pick_model, verdict):
    _c = count(pick_case, pick_kinds.value, kinds)
    mo.vstack(
        [
            mo.md(
                "**Change a joint's kind and recount.** Each joint offers the library's kinds of the same "
                "family that lock a subset of what it locks now, so every row needed is already in the "
                "compiled Jacobian; `(none)` deletes the joint. The rank is recomputed live from otkd's "
                "design Jacobian; the verdict applies otkd's rules (config-layer §9, rules 6–7, and "
                "problem-mapping §4.1) without re-running `check`. Try the two-leg model with `uca-rear` "
                "deleted: the count and the rank agree again, because the spare row went with it; then "
                "make the hinge model's lower joint `spherical` and see the actuator refused."
            ),
            pick_model,
            pick_kinds.hstack(wrap=True, justify="start", gap=1.5),
            mo.md(f"""
            | unknowns $n$ | constraint rows | count $n -$ rows | rank of $J_c$ | mobility | redundancy |
            |---|---|---|---|---|---|
            | {_c["n"]} | {_c["rows"]} | {_c["count"]} | {_c["rank"]} | {_c["mobility"]} | {_c["redundancy"]} |

            **otkd:** {verdict(_c, pick_kinds.value, kinds)}.
            """),
        ]
    )


@app.cell
def _(System, learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            **The solver follows from the rank, never from a flag.** At the design pose, with the
            driver row included:

            | condition | class | solve |
            |---|---|---|
            | any `spring` row | equilibrium | constrained minimisation of $\Pi$ (M08 §3) |
            | $\operatorname{rank} < n$ | under | refused |
            | rows $=$ rank $= n$ | square | Newton (M08 §1) |
            | rows $>$ rank $= n$ | redundant | least squares, then the SVD diagnosis (M08 §2) |

            There is no `solver:` key. A model that asks for least squares but is not redundant should
            not be trusted, and one that is redundant and asks for Newton cannot be: its Newton step
            has no unique solution. A study can only *remove* rows (`drop:`), and dropping an
            independent one is refused as under-determined.
            """),
            learn.source(System.classify, note="The classification, at the design pose."),
            learn.watch_out(
                "Reading the mobility off a count of rows against unknowns.",
                "The count $n - \\text{rows}$ is only a lower bound. The two-leg corner has as many "
                "constraint rows as unknowns and still moves, because two ball joints on one arm write "
                "six rows of which five are independent. Mobility is $n - \\operatorname{rank} J_c$; the "
                "gap between the two numbers is the redundancy.",
                "compute both; if the count and $n - \\operatorname{rank}$ differ, some rows are "
                "dependent, and the left null space of $J$ names them.",
            ),
            learn.breaks(learn.bank.breaks("s01", 5)),
        ]
    )


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** A MacPherson corner has three moving bodies: a lower "
        "arm (revolute to the body), an upright (ball joint to the arm), and the strut's piston rod "
        "(ball joint to the body at the top mount, cylindrical joint sliding in the upright's tube). "
        "A distance row is the tie rod. Unknowns $n = 7 \\times 3 = 21$; norm rows $3$; hard rows "
        "$5 + 3 + 3 + \\;? + 1$. Enter Grübler's count $n - \\text{hard} - \\text{norm}$.",
        step=1,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, kinds, learn):
    _rows = [len(kinds[k]["locked"]) for k in ("revolute", "spherical", "spherical", "cylindrical", "distance")]
    learn.check(
        faded_a.value,
        answer=21 - sum(_rows) - 3,
        tolerance=0.1,
        worked=f"A cylindrical joint locks {_rows[3]} components ($t_x, t_y, r_x, r_y$), so the hard rows are "
        f"{' + '.join(map(str, _rows))} = {sum(_rows)}, and the count is $21 - {sum(_rows)} - 3 = "
        f"{21 - sum(_rows) - 3}$. The second freedom is the piston rod spinning about its own axis "
        "inside the tube: a ball joint at the top and a cylindrical joint below leave that spin free. "
        "The rank can only raise the count, so `check` would see at least 2 against one actuator. "
        "Real models lock that spin, or treat the strut as a slider row, like the tie rod.",
    )


@app.cell
def _(frames, learn, mo):
    _wc, _wco = frames[0]["points"]["wc"], frames[0]["points"]["wco"]
    faded_b = learn.numeric(
        "**Practice B (with a hint).** At full droop otkd's payload puts the wheel centre at "
        f"$w_c = ({_wc[0]:.6f}, {_wc[1]:.6f}, {_wc[2]:.6f})$ and the outboard axle point at "
        f"$w_{{co}} = ({_wco[0]:.6f}, {_wco[1]:.6f}, {_wco[2]:.6f})$. Enter the camber in degrees.",
        step=0.001,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "Form $n = (w_{co} - w_c) / |w_{co} - w_c|$; only $n_z$ matters for camber.",
                "camber $= \\arcsin(-n_z)$, converted to degrees. The outboard end dips, so expect a positive answer.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, frames, learn, math, np):
    _d = np.array(frames[0]["points"]["wco"]) - np.array(frames[0]["points"]["wc"])
    _n = _d / np.linalg.norm(_d)
    _camber = math.degrees(math.asin(-_n[2]))
    learn.check(
        faded_b.value,
        answer=_camber,
        tolerance=0.01,
        worked=f"$w_{{co}} - w_c = ({_d[0]:.6f}, {_d[1]:.6f}, {_d[2]:.6f})$, length {np.linalg.norm(_d):.6f}, "
        f"so $n_z = {_n[2]:.5f}$ and camber $= \\arcsin({-_n[2]:.5f}) = {_camber:.4f}°$. The payload's own "
        f"camber for this frame is {frames[0]['camber']:.4f}°; the {abs(_camber - frames[0]['camber']):.4f}° "
        "between them is the rounding of the exported points to a micrometre.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** The lower arm has turned 0.1 rad about its hinge. Enter the "
        "vector-part component $V_z$ that the hinge's rows see.",
        step=0.0001,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn, math):
    learn.check(
        faded_c.value,
        answer=math.sin(0.1 / 2),
        tolerance=0.0002,
        worked=f"$V = \\sin\\tfrac\\theta2\\, u$ in the site frame, with $u = (0, 0, 1)$ for a hinge about its "
        f"site $z$: $V_z = \\sin 0.05 = {math.sin(0.05):.5f}$, and $w = \\cos 0.05$. The driver row reads "
        f"$2\\operatorname{{atan2}}(V_z, w) = 0.1$ exactly; the small-angle reading $2V_z$ would give "
        f"{2 * math.sin(0.05):.5f}.",
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="The two-leg corner with all 22 rows kept, solved across the sweep. Which method, and why?",
            options={
                "Newton on all 22 rows": (
                    "The Jacobian is $22 \\times 21$: Newton's step $J\\Delta q = -r$ is over-determined "
                    "and has no exact solution in general (M02, M03)."
                ),
                "An implicit time stepper": (
                    "Nothing here moves in time; each frame is a static root problem (M06). A stepper "
                    "answers a different question."
                ),
                "Least squares, then the SVD to name the spare row": (
                    "Rows exceed rank, and rank equals $n$: consistent but redundant. Gauss–Newton "
                    "finds the exact pose; the left null space names the row (M03, M08 §2)."
                ),
            },
            answer="Least squares, then the SVD to name the spare row",
            revisit="m08 §2",
        ),
        learn.Question(
            prompt="Before solving anything, you must know whether a new topology moves with exactly one "
            "freedom. Which method, and why?",
            options={
                "The rank of the design Jacobian from its SVD, with a relative tolerance": (
                    "Mobility is $n - \\operatorname{rank} J_c$, and the singular values show how "
                    "safely the rank can be read (M03)."
                ),
                "Grübler's count of rows against unknowns": (
                    "A lower bound only: it misses every dependent row, as the two-leg corner shows."
                ),
                "Run Newton and see whether it converges": (
                    "A least-squares Newton step can converge on an under-determined system to one of "
                    "infinitely many poses. Convergence is not a count."
                ),
            },
            answer="The rank of the design Jacobian from its SVD, with a relative tolerance",
            revisit="s01 §5",
        ),
        learn.Question(
            prompt="The upper ball joint becomes `bushed`, and the wheel centre carries 3500 N. Which method, "
            "and why?",
            options={
                "Rigid Newton, then add each bush's deflection as compliance times force": (
                    "otkd rejects this: the deflection changes the load path, so the rigid reaction is "
                    "the wrong force (problem-mapping §5)."
                ),
                "Power iteration on the stiffness matrix": (
                    "That finds a dominant eigenvalue (M05), a frequency or a stiffness mode, not the "
                    "pose under a load."
                ),
                "Stationarity of the potential under the hard rows: a KKT system": (
                    "A spring component enters $\\Pi$, the hard rows stay constraints, and the "
                    "equilibrium is a saddle point in $(q, \\lambda)$ (M04, M08 §3)."
                ),
            },
            answer="Stationarity of the potential under the hard rows: a KKT system",
            revisit="m08 §3",
        ),
        learn.Question(
            prompt="The quarter car's body-bounce and wheel-hop frequencies. Which method, and why?",
            options={
                "The symmetric generalised eigenproblem for stiffness and mass": (
                    "$Kx = \\omega^2 M x$ with $K$ symmetric and $M$ positive definite: real "
                    "frequencies and orthogonal modes (M05)."
                ),
                "Monte Carlo over random road inputs": (
                    "That estimates statistics of a response (M07). Natural frequencies are a property "
                    "of the matrices, with no randomness in them."
                ),
                "A least-squares fit to a simulated time history": (
                    "Possible but indirect, and it inherits the stepper's error. The frequencies are "
                    "available exactly from the model."
                ),
            },
            answer="The symmetric generalised eigenproblem for stiffness and mass",
            revisit="m05 §6",
        ),
    ]
    mixed_form = learn.quiz(mixed, confidence=False)
    mo.vstack([mo.md("## Mixed practice: which method, and why?"), mixed_form])
    return mixed, mixed_form


@app.cell
def _(learn, mixed, mixed_form):
    learn.feedback(mixed, mixed_form.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("s01"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s01"), final.value),
            learn.takeaways(
                [
                    "Camber is $\\arcsin(-n_z)$ for the axle's outboard unit vector: positive when the "
                    "top of the wheel leans out. Toe is the change of the axle's heading, positive in.",
                    "Topology says what is joined to what and holds no numbers; geometry holds every "
                    "number; the study is the question; the kinds are a library. One derivation per topology.",
                    "A joint is six components in its site frame, each locked (a row), free (nothing) or "
                    "spring (a potential term). A kind is a named bundle of those modes.",
                    "Each moving body is seven unknowns, position and unit quaternion, and one norm row; "
                    "without it the quaternion's length is a free direction.",
                    "Mobility is $n - \\operatorname{rank} J_c$; Grübler's count is a lower bound that "
                    "misses dependent rows. otkd picks its solver from the rank, never from a flag.",
                ]
            ),
            learn.connection(
                "Pick a mechanism you know (a bicycle's rear suspension, a folding chair, a desk lamp). "
                "Name its bodies and joints, write each joint as locked and free components, and count. "
                "Where might the count and the rank disagree?"
            ),
            learn.answers(
                {
                    "Practice A": "4 rows for the cylindrical joint, 16 hard rows, count $21 - 16 - 3 = 2$: "
                    "the travel plus the piston rod's spin.",
                    "Practice B": "about $+0.899°$, top of the wheel out at full droop.",
                    "Practice C": "$V_z = \\sin 0.05 \\approx 0.04998$.",
                    "Mixed practice": "least squares and the SVD; the rank from the SVD; the KKT "
                    "system; the generalised eigenproblem.",
                }
            ),
            learn.derivations(learn.bank.derived("s01")),
        ]
    )


if __name__ == "__main__":
    app.run()
