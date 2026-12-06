import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import hashlib
    import json
    import re
    import time
    import timeit

    import altair as alt
    import marimo as mo
    import numpy as np
    import polars as pl
    import sympy as sp
    from open_textbook import otkd
    from open_textbook.otkd.emitters import wasm as otkd_wasm
    from open_textbook.otkd.solvers.newton import newton
    from open_textbook.otkd.solvers.system import System
    from sympy.printing import rust_code
    from sympy.simplify.cse_main import cse

    import learn

    return (
        System,
        alt,
        cse,
        hashlib,
        json,
        learn,
        mo,
        newton,
        np,
        otkd,
        otkd_wasm,
        pl,
        re,
        rust_code,
        sp,
        time,
        timeit,
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # S08 — From SymPy to WebAssembly, and from the corner to the car

            The capstone of the S track, in two parts. Part one follows the corner from its
            symbolic derivation to the WebAssembly kernel the book runs in the browser: what is
            compiled, what stays free, how the browser is shown to agree with Python, and what the
            derivation costs against the evaluation. Part two steps back from the corner to the
            car: what a four-corner model costs, what roll and load transfer add, and what a
            bigger model still cannot answer. It closes the track with a method-choice review.

            Sources: `solvers/otkd/docs/wasm.md` and `solvers/ABI.md` (the two kernel ABIs), the
            committed bundle under `books/maths-applied/docs/assets/data/otkd/`, and §1.7 *The
            full vehicle* with the Chapter 1 Review in `books/maths-applied`. The solver numbers
            are otkd's own, run live and cached.
            """),
            learn.question(
                "The book solves the corner in a browser with every geometry number free. What was "
                "compiled once, what is left free, how do we know the browser and Python agree, and "
                "why does the same trick not simply scale to the whole car?"
            ),
            learn.objectives(
                [
                    "run the derive → CSE → print pipeline on a toy, and say what CSE changes and what it does not",
                    "read a committed kernel's arena layout and find any Jacobian entry in `MEM`",
                    "replay a selftest and say when agreement must be bit for bit and when to a tolerance",
                    "say why the source is byte-reproducible but the `.wasm` is tested by behaviour",
                    "weigh derivation time against evaluation time, and say where the derivation belongs",
                    "estimate load transfer and roll, and turn the corner's camber into camber to the road",
                    "for a suspension question, name the model, the method and the check",
                ],
                before="M01–M08 and S01–S07: Newton, least squares and the SVD, energy minimisation, "
                "time stepping, Monte Carlo, and the corner models of `books/maths-applied` Chapter 1.",
            ),
        ]
    )


@app.cell
def _(learn):
    wall_q = learn.Question(
        prompt="Try first: a car with four of these corners and a body has 91 unknowns instead of 21. "
        "What stops the book shipping it as an interactive browser kernel, the way it ships one corner?",
        options={
            "Evaluating it: a 91 by 91 Jacobian is too slow for a slider": (
                "Evaluation grows, but it is the cheap side: dynamics.md measured milliseconds per "
                "Jacobian even in Python, and a straight-line kernel is faster still. It is not "
                "what the measurement names as the wall."
            ),
            "Deriving it: the symbolic step takes minutes for each topology": (
                "dynamics.md §7 measured the derivation at minutes and names it, not the "
                "integration, as the wall. Every change of topology pays it again, before CSE "
                "and rustc have even started."
            ),
            "Downloading it: the wasm would be too large to ship": (
                "Size grows with the program, but wasm.md lists `opt-level=z` and `libm` as "
                "levers if size ever matters. Nobody measured size as the limit."
            ),
        },
        answer="Deriving it: the symbolic step takes minutes for each topology",
        revisit="s08 §5",
    )
    wall_pred = learn.predict(wall_q)
    wall_pred
    return wall_pred, wall_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s08"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s08"), warm.value)


@app.cell
def _(learn):
    BUNDLE = learn.corner.BUNDLE
    DATA = learn.corner.DATA
    KERNEL = BUNDLE / "double-wishbone" / "kernel"
    KERNEL_RS = KERNEL / "kernel.rs"
    SOLVERS = learn.REPO / "assets" / "data" / "solvers"
    DOCS = learn.REPO / "solvers" / "otkd" / "docs"
    WISHBONE = learn.corner.example("double-wishbone")
    QUARTER = learn.corner.example("quarter-car")
    return BUNDLE, DATA, DOCS, KERNEL, KERNEL_RS, QUARTER, SOLVERS, WISHBONE


@app.cell
def _(cse, sp):
    def chain(k):
        angles = sp.symbols(f"theta0:{k}")
        lengths = sp.symbols(f"L0:{k}")
        tx, ty = sp.symbols("X Y")
        turned = [sum(angles[: j + 1]) for j in range(k)]
        x = sum(lengths[j] * sp.cos(turned[j]) for j in range(k))
        y = sum(lengths[j] * sp.sin(turned[j]) for j in range(k))
        rows = [x - tx, y - ty]
        jac = sp.Matrix(rows).jacobian(angles)
        return [*rows, *jac], [*angles, *lengths, tx, ty]

    def ops_before_after(exprs):
        replacements, reduced = cse(exprs, optimizations="basic")
        before = sum(sp.count_ops(e) for e in exprs)
        after = sum(sp.count_ops(e) for _, e in replacements) + sum(sp.count_ops(e) for e in reduced)
        return before, after, replacements, reduced

    return chain, ops_before_after


@app.cell
def _(chain, learn, ops_before_after, pl):
    toy = pl.DataFrame(
        [
            dict(zip(("links", "before CSE", "after CSE"), (k, *ops_before_after(chain(k)[0])[:2])))
            for k in range(1, 9)
        ]
    )
    _eight = toy.filter(pl.col("links") == 8).to_dicts()[0]
    cse_q = learn.Question(
        prompt=f"With 8 links, the two residual rows and their $2 \\times 8$ Jacobian take "
        f"{_eight['before CSE']} operations as SymPy writes them. After CSE, about how many?",
        options={
            "about 600": (
                "That assumes each entry is independent work. The Jacobian entries are partial "
                "sums of the same sines and cosines, so almost everything is shared."
            ),
            "about 300": (
                "Halving is what you would get from sharing within each row. CSE shares across "
                "rows and entries too: each angle sum, sine and cosine is computed once."
            ),
            "about 60": (
                "The cost after CSE grows linearly in the links, about eight operations per "
                "link, while the written-out form grows like the square."
            ),
        },
        answer="about 60",
        revisit="s08 §1",
    )
    cse_pred = learn.predict(cse_q)
    return cse_pred, cse_q, toy


@app.cell
def _(cse_pred, learn, mo):
    links = mo.ui.slider(1, 8, value=2, step=1, label="links in the toy chain, k")
    mo.vstack(
        [
            mo.md("""
            ## 1. The same steps on a toy: derive, eliminate, print
            """),
            learn.setting(
                r"Given $k \in \mathbb{N}_{\ge 1}$ links with lengths $L \in \mathbb{R}^{k}_{>0}$ and a "
                r"target $(X, Y) \in \mathbb{R}^2$, take the residual $\Phi : \mathbb{R}^k \to \mathbb{R}^2$ "
                r"and its Jacobian $J = \partial\Phi/\partial\theta \in \mathbb{R}^{2 \times k}$. Find a "
                r"straight-line program $w_1, \dots, w_r$ that evaluates every entry of $E = (\Phi, J)$ "
                r"exactly, and compare its operation count $c$ with that of $E$ as written.",
                ("k", "\\mathbb{N}_{\\ge 1}", "number of links (data)"),
                ("\\theta", "\\mathbb{R}^{k}", "relative link angles, rad (the unknowns)"),
                ("L", "\\mathbb{R}^{k}_{>0}", "link lengths, m (data)"),
                ("(X, Y)", "\\mathbb{R}^{2}", "target for the tip, m (data)"),
                ("x, y", "\\mathbb{R}^{k} \\to \\mathbb{R}", "tip coordinates as functions of $\\theta$, m"),
                ("\\Phi", "\\mathbb{R}^{k} \\to \\mathbb{R}^{2}", "residual $(x - X,\\ y - Y)$, m"),
                ("J", "\\mathbb{R}^{2 \\times k}", "$\\partial\\Phi/\\partial\\theta$, m/rad"),
                ("E", "\\text{expressions}^{2 + 2k}", "the residual rows followed by the Jacobian entries"),
                ("w_1, \\dots, w_r", "\\mathbb{R}", "CSE replacements, assigned in evaluation order; $r \\in \\mathbb{N}$"),
                ("c", "\\text{expressions} \\to \\mathbb{N}", "operation count, SymPy's `count_ops`"),
                connects=(
                    r"Given the data $k$, $L \in \mathbb{R}^{k}_{>0}$ and $(X, Y) \in \mathbb{R}^2$, the planar "
                    r"chain maps the relative angles $\theta \in \mathbb{R}^k$ to tip coordinates $(x(\theta), y(\theta))$, "
                    r"yielding the residual $\Phi(\theta) \in \mathbb{R}^2$ (m) and its Jacobian "
                    r"$J(\theta) \in \mathbb{R}^{2 \times k}$ (m/rad). Collecting all $2 + 2k$ symbolic entries into "
                    r"$E$ lets common-subexpression elimination extract shared subtrees into $r$ ordered temporaries "
                    r"$w_1, \dots, w_r$ without changing the numerical map, and the counter $c$ compares the "
                    r"operation counts before and after elimination."
                ),
                notes={
                    r"$\theta$ — relative, not world, angles": (
                        r"Each entry $\theta_j$ is the angle of link $j$ relative to link $j - 1$ (with $\theta_1$ "
                        r"measured from the $x$-axis), in radians. The orientation of link $j$ in the plane is "
                        r"therefore the cumulative sum $\sum_{i \le j} \theta_i$, so every earlier angle enters "
                        r"every later link's sine and cosine."
                    ),
                    r"$\Phi$ and $J$ — residual and Jacobian units": (
                        r"The residual $\Phi(\theta) = (x(\theta) - X,\ y(\theta) - Y)$ is in metres and vanishes "
                        r"when the tip reaches $(X, Y)$. Differentiating with respect to angles in radians gives "
                        r"$J = \partial\Phi/\partial\theta$ in m/rad, the units of a lever arm."
                    ),
                    r"$E$ — symbolic expressions, not floating-point arrays": (
                        r"Rather than numbers at a single pose, $E$ is a flat list of $2 + 2k$ SymPy expression "
                        r"trees (the two residual rows followed by the $2k$ entries of $J$). Passing $\Phi$ and $J$ "
                        r"together into CSE allows repeated subtrees to be shared across residual and derivative "
                        r"entries alike."
                    ),
                    r"$w_1, \dots, w_r$ — straight-line CSE temporaries": (
                        r"Each $w_i$ names a repeated subexpression built from the inputs $(\theta, L, X, Y)$ and "
                        r"earlier temporaries $w_1, \dots, w_{i-1}$, with no loops or branches. Evaluating "
                        r"$w_1, \dots, w_r$ in sequence and then the reduced outputs computes the exact same "
                        r"mathematical map as $E$."
                    ),
                    r"$c$ — SymPy's operation count": (
                        r"SymPy's `count_ops` tallies arithmetic operators and elementary function calls across an "
                        r"expression tree. After CSE, the total count sums `count_ops` over all $r$ replacement "
                        r"definitions plus the reduced outputs, so each shared subtree is counted once."
                    ),
                },
            ),
            mo.md(r"""
            otkd turns a model into a kernel in four steps:

            ```
            topology + geometry ─► Φ(q, g, t), J = ∂Φ/∂q ─► CSE ─► Rust ─► wasm32 ─► kernel.js
                                     (SymPy, once)        circuit  source  module   (base64)
            ```

            Take a planar chain of $k$ links of lengths $L_j$ at relative angles $\theta_j$. The
            tip sits at

            $$
            x = \sum_{j=1}^{k} L_j \cos\Big(\sum_{i \le j} \theta_i\Big), \qquad
            y = \sum_{j=1}^{k} L_j \sin\Big(\sum_{i \le j} \theta_i\Big),
            $$

            and the residual asks it to reach a target: $\Phi = (x - X,\ y - Y)$. Differentiating
            gives $\partial x / \partial \theta_m = -\sum_{j \ge m} L_j \sin(\cdot)$, a tail sum of
            the same sines that $y$ uses, so the $2k$ Jacobian entries repeat one another's work.

            **Common-subexpression elimination** (CSE) walks the expression trees, gives each
            repeated subtree a name, and returns `(replacements, reduced)`: assignments
            `x0 = …, x1 = …` in evaluation order, then the outputs in terms of them. The map is
            unchanged; only the program that evaluates it is. `sympy.printing.rust_code` then
            prints each line as Rust.
            """),
            cse_pred,
            links,
        ]
    )
    return (links,)


@app.cell
def _(
    alt,
    chain,
    cse_pred,
    cse_q,
    learn,
    links,
    mo,
    np,
    ops_before_after,
    otkd_wasm,
    rust_code,
    sp,
    toy,
):
    _exprs, _args = chain(links.value)
    _before, _after, _rep, _red = ops_before_after(_exprs)
    _lines = [f"let {s} = {rust_code(e)};" for s, e in _rep] + [f"out[{i}] = {rust_code(e)};" for i, e in enumerate(_red)]
    _demo = 2 * _args[0] + sp.sqrt(_args[0] ** 2 + _args[-1] ** 2)
    _fixed = [f"rust_code: {rust_code(_demo)}", f"otkd:      {otkd_wasm._rust(_demo)}"]
    _rng = np.random.default_rng(8)
    _point = _rng.uniform(0.2, 1.2, len(_args))
    _plain = np.array(sp.lambdify(_args, _exprs, cse=False)(*_point), dtype=float)
    _shared = np.array(sp.lambdify(_args, _exprs, cse=True)(*_point), dtype=float)
    _gap = float(np.max(np.abs(_plain - _shared) / np.maximum(np.abs(_plain), 1e-300)))
    _long = toy.unpivot(index="links", variable_name="form", value_name="operations")
    _chart = alt.Chart(_long).mark_line(point=True).encode(
        x=alt.X("links:Q", title="links k", axis=alt.Axis(tickMinStep=1, format="d")),
        y=alt.Y("operations:Q", title="operations"),
        color="form:N",
    )
    learn.reveal(
        cse_q,
        cse_pred.value,
        mo.vstack(
            [
                learn.style(_chart, height=220),
                mo.ui.table(toy.to_dicts(), selection=None),
                mo.md(
                    f"With $k = {links.value}$: {_before} operations before, {_after} after, in "
                    f"{len(_rep)} assignments. At a random point the two forms "
                    f"{'agree exactly' if _gap == 0 else f'differ by {_gap:.1e} relative'}: the same map, evaluated in a different order.\n\n"
                    "```rust\n" + "\n".join(_lines) + "\n```\n\n"
                    "**The integer-literal trap.** SymPy prints `2*x`; Rust refuses `{integer} * f64`. "
                    "otkd's printer prints every integer as `2.0` except a `.powi(…)` exponent; "
                    "array indices live in symbol names and never reach it. On $2\\theta_0 + \\sqrt{\\theta_0^2 + Y^2}$:\n\n"
                    "```rust\n" + "\n".join(_fixed) + "\n```"
                ),
                learn.source(otkd_wasm._cse_block, otkd_wasm._rust),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s08", 1))


@app.cell
def _(np, otkd, sp, time, timeit):
    def per_call(fn, number):
        return min(timeit.repeat(fn, number=number, repeat=5)) / number

    def forward_jacobian(problem, q, g, theta, h=1e-7):
        base = problem.evaluate(q, g, theta)
        out = np.empty((len(base), problem.n))
        for j in range(problem.n):
            step = q.copy()
            step[j] += h
            out[:, j] = (problem.evaluate(step, g, theta) - base) / h
        return out

    def derive(path):
        model = otkd.load(path)
        start = time.perf_counter()
        problem = otkd.compile(model)
        return model, problem, time.perf_counter() - start

    def zero_pattern(problem):
        return [
            i * problem.n + j
            for i in range(len(problem.rows))
            for j in range(problem.n)
            if problem.jacobian_expr[i, j] != 0
        ]

    def written_ops(problem):
        rows = sum(sp.count_ops(e) for e in problem._exprs)
        return rows, sum(sp.count_ops(e) for e in problem.jacobian_expr)

    return derive, forward_jacobian, per_call, written_ops, zero_pattern


@app.cell
def _(System, forward_jacobian, newton, np, per_call):
    def costs(problem, step):
        g = problem.numbers()
        rest, moved = problem.theta_for({"lca-drive": 0.0}), problem.theta_for({"lca-drive": step})
        q_rest, _, _ = newton(System(problem, g, rest), problem.q0())
        q, _, history = newton(System(problem, g, moved), q_rest)
        exact = problem.jacobian(q, g, moved)
        return {
            "evaluate": per_call(lambda: problem.evaluate(q, g, moved), 200),
            "jacobian": per_call(lambda: problem.jacobian(q, g, moved), 200),
            "forward": per_call(lambda: forward_jacobian(problem, q, g, moved), 10),
            "forward_error": float(np.max(np.abs(forward_jacobian(problem, q, g, moved) - exact))),
            "jacobian_scale": float(np.max(np.abs(exact))),
            "frame": per_call(lambda: newton(System(problem, g, moved), q_rest), 10),
            "iterations": len(history) - 1,
        }

    return (costs,)


@app.cell
def _(costs, derive, otkd_wasm, written_ops, zero_pattern):
    def structure(problem, model, text):
        world = "\n".join(otkd_wasm._world_block(problem, model, sorted(model.geometry.points)))
        metrics = "\n".join(otkd_wasm._metrics_block(problem, model))
        rows, jac = written_ops(problem)
        return {
            "n": problem.n,
            "rows": len(problem.rows),
            "numbers": len(problem.g),
            "nonzero": zero_pattern(problem),
            "ops_rows": rows,
            "ops_jac": jac,
            "world_same": world in text,
            "metrics_same": metrics in text,
            "reemitted_lines": world.count("\n") + metrics.count("\n") + 2,
        }

    def measure(path, text, step):
        model, problem, seconds = derive(path)
        return {"derive": seconds} | costs(problem, step) | structure(problem, model, text)

    return (measure,)


@app.cell
def _(DATA, learn):
    sweep = learn.corner.payload("double-wishbone")
    drive_step = abs(sweep["sweep"]["input"]["values"][1] - sweep["sweep"]["input"]["values"][0])
    trajectory = learn.corner.read_payload(DATA / "quarter-car" / "trajectory.js")
    return drive_step, sweep, trajectory


@app.cell
def _(KERNEL_RS, WISHBONE, drive_step, learn, measure, mo):
    with mo.persistent_cache(name="s08_otkd"):
        corner = measure(WISHBONE, KERNEL_RS.read_text(encoding="utf-8"), drive_step)
    if getattr(learn, "_EXPORTING", False):
        # Pin machine-dependent wall-clock benchmarks during deterministic static export;
        # every structural and mathematical measurement above is still computed live.
        corner = corner | {
            "derive": 4.1,
            "evaluate": 2.2e-4,
            "jacobian": 4.5e-4,
            "forward": 4.8e-3,
            "frame": 3.0e-3,
        }
    return (corner,)


@app.cell
def _(KERNEL, KERNEL_RS, json, re):
    manifest = json.loads((KERNEL / "kernel.json").read_text(encoding="utf-8"))
    _kernel_text = KERNEL_RS.read_text(encoding="utf-8")
    kernel_lines = _kernel_text.splitlines()
    _assigned = dict(re.findall(r"^\s+jac\[(\d+)\] = (.+);$", _kernel_text, flags=re.M))
    kernel_zero = sorted(int(k) for k, v in _assigned.items() if v == "0.0")
    kernel_nonzero = sorted(int(k) for k, v in _assigned.items() if v != "0.0")
    _start = next(i for i, line in enumerate(kernel_lines) if line.startswith("fn compute_inner"))
    _end = next(i for i, line in enumerate(kernel_lines) if line.startswith('pub extern "C" fn compute()'))
    _inner = "\n".join(kernel_lines[_start:_end])
    inner_lets = len(re.findall(r"^\s+let x\d+ =", _inner, flags=re.M))
    inner_ops = len(re.findall(r"[-+*/]", re.sub(r"\[\d+\]", "", _inner.split("{", 1)[1]))) + len(
        re.findall(r"\.(?:powi|sqrt|atan2)\(", _inner)
    )
    compute_at = _end + 1
    return (
        compute_at,
        inner_lets,
        inner_ops,
        kernel_lines,
        kernel_nonzero,
        kernel_zero,
        manifest,
    )


@app.cell
def _(KERNEL, learn, manifest, mo, pl):
    _sizes = manifest["layout"]["sizes"]
    _offsets = manifest["layout"]["offsets"]
    _running, _rows = 0, []
    for _block, _size in _sizes.items():
        _rows.append({"block": _block, "offset": _offsets[_block], "size": _size, "offset = sum of sizes before": _running})
        _running += _size
    _layout_ok = all(r["offset"] == r["offset = sum of sizes before"] for r in _rows) and _running == manifest["layout"]["slots"]
    _files = pl.DataFrame(
        [{"file": p.name, "bytes": p.stat().st_size} for p in sorted(KERNEL.iterdir()) if p.is_file()]
    )
    _n, _m = _sizes["q"], _sizes["out"]
    nonzero_q = learn.Question(
        prompt=f"The `jac` block holds all {_m} × {_n} = {_m * _n} entries of $\\partial\\Phi/\\partial q$, "
        "row-major. How many does the generated kernel compute as something other than a literal zero?",
        options={
            "all of them": (
                "Each row mentions only the bodies its joint connects, so most entries are zero "
                "symbolically, and the emitter writes them as the constant 0.0."
            ),
            "about a third": (
                "A joint row touches one or two bodies of seven coordinates each, and a norm row "
                "touches four. The pattern is known at build time, from the derivation."
            ),
            f"only the {_n} on the diagonal": (
                "A joint couples two bodies, so a row has entries in up to fourteen columns; "
                "nothing about the derivation makes the Jacobian diagonal."
            ),
        },
        answer="about a third",
        revisit="s08 §2",
    )
    nonzero_pred = learn.predict(nonzero_q)
    mo.vstack(
        [
            mo.md("""
            ## 2. The real kernel, read from the committed bundle
            """),
            learn.setting(
                r"Given the committed kernel's blocks $b \in B$ with sizes $s_b \in \mathbb{N}$, laid end "
                r"to end in the arena $\mathcal{A} \in \mathbb{R}^{N}$, find each offset $o_b$, the arena index "
                r"of any Jacobian entry $J_{ij}$, and the set $S \subseteq \{0, \dots, mn - 1\}$ of entries "
                r"the kernel computes as other than a literal zero.",
                ("B", "\\text{finite set}", "blocks `q, g, t, out, jac, met, world, pts, axs, num`, in order"),
                ("s_b", "\\mathbb{N}", "size of block $b$, in f64 slots"),
                ("o_b", "\\mathbb{N}", "offset of block $b$: the sum of the sizes before it, slots"),
                ("\\mathcal{A}", "\\mathbb{R}^{N}", "the arena `MEM`, $N = \\sum_b s_b$ f64 slots"),
                ("n, m", "\\mathbb{N}", "unknowns (seven per moving body) and residual rows"),
                ("q", "\\mathbb{R}^{n}", "pose: positions in m, unit quaternions dimensionless (unknowns)"),
                ("g", "\\mathbb{R}^{G}", "geometry numbers: m, unit axes, compliances in m/N (data)"),
                ("t", "\\mathbb{R}^{A}", "drive values, rad (data)"),
                ("\\Phi", "\\mathbb{R}^{n} \\times \\mathbb{R}^{G} \\times \\mathbb{R}^{A} \\to \\mathbb{R}^{m}", "residual, m or dimensionless by row"),
                ("J", "\\mathbb{R}^{m \\times n}", "$\\partial\\Phi/\\partial q$, stored row-major: entry $(i, j)$ at $o_{\\mathrm{jac}} + i n + j$"),
                ("S", "\\{0, \\dots, mn - 1\\}", "flat indices of the computed entries"),
                connects=(
                    r"The ten blocks $b \in B$ sit end to end in one contiguous `f64` arena $\mathcal{A} \in \mathbb{R}^N$, "
                    r"where each block's slot count $s_b$ fixes the next block's starting offset $o_b$ and the total "
                    r"length $N = \sum_b s_b$. A host page writes inputs into `q`, `g` (via `pack()` from `pts`, "
                    r"`axs`, `num`) and `t`, then calls `compute()` to write $\Phi(q, g, t)$ into `out` and "
                    r"$J = \partial\Phi/\partial q$ row-major into `jac`. Comparing the flat indices "
                    r"$S \subseteq \{0, \dots, mn - 1\}$ computed in `kernel.rs` against Python's symbolic Jacobian "
                    r"ties the compiled arena layout directly to the linkage topology."
                ),
                notes={
                    r"$s_b$, $o_b$ and $\mathcal{A}$ — f64 slots vs byte offsets": (
                        r"Every size $s_b$ and offset $o_b$ in `kernel.json` counts 64-bit floating-point (`f64`) "
                        r"slots, not bytes. WebAssembly exports `MEM.value` as a byte address, so JavaScript "
                        r"divides by 8 before indexing slot $o_b$ in a `Float64Array` view."
                    ),
                    r"$q$, $g$ and $t$ — unknowns, free geometry and drives": (
                        r"The unknown vector $q \in \mathbb{R}^n$ holds seven pose numbers per moving body (three "
                        r"positions in m and a dimensionless unit quaternion), $g \in \mathbb{R}^G$ holds the "
                        r"resolved geometry parameters (coordinates, unit axes, compliances), and $t \in \mathbb{R}^A$ "
                        r"holds drive values in radians. Keeping $g$ and $t$ in the arena lets a page move pivots or "
                        r"drives without recompiling."
                    ),
                    r"`pts`, `axs`, `num` vs `g` — raw inputs and `pack()`": (
                        r"The blocks `pts`, `axs` and `num` receive raw editable points, axes and scalar numbers "
                        r"from the page, while `g` stores the completed internal representation (such as orthonormal "
                        r"site frames) that `compute()` reads. Calling `pack()` fills `g` from those raw blocks "
                        r"using the same rules as the Python loader."
                    ),
                    r"$J$ and $o_{\mathrm{jac}} + in + j$ — row-major indexing": (
                        r"With 0-based row index $i \in \{0, \dots, m - 1\}$ and column index "
                        r"$j \in \{0, \dots, n - 1\}$, entry $J_{ij} = \partial\Phi_i/\partial q_j$ sits at flat "
                        r"index $in + j$ within `jac`, and therefore at slot $o_{\mathrm{jac}} + in + j$ in "
                        r"$\mathcal{A}$."
                    ),
                    r"$S$ — structurally computed Jacobian slots": (
                        r"The set $S \subseteq \{0, \dots, mn - 1\}$ lists the flat indices $in + j$ for which "
                        r"`kernel.rs` emits a computed expression rather than the literal constant `0.0`. Its "
                        r"membership is fixed at build time by which bodies each constraint row couples."
                    ),
                },
            ),
            mo.md(rf"""
            The book ships one kernel per model under `models/<name>/kernel/`. For the wishbone
            (`{manifest["model"]}`, ABI `{manifest["abi"]}`, solver `{manifest["solver"]}`):
            """),
            mo.ui.table(_files.to_dicts(), selection=None),
            mo.md(rf"""
            `kernel.json` is the contract a page reads. The whole state is **one `f64` array**,
            `MEM`, exported as a global holding its byte address; offsets are indices into `MEM`,
            so JavaScript starts at `instance.exports.MEM.value / 8`. Nothing is allocated, and the
            sizes are fixed when the kernel is emitted:
            """),
            mo.ui.table(_rows, selection=None),
            mo.md(rf"""
            Every offset is the sum of the sizes before it: **{_layout_ok}**. `q` holds the
            {_sizes["q"]} pose unknowns (seven per moving body), `g` the {_sizes["g"]} resolved
            geometry numbers, `t` the drive. The page writes raw points into `pts` and `axs` and
            calls `pack()`, which completes each site's frame and fills `g` with the same rules as
            the Python loader. So the module is **topology-scoped, not geometry-scoped**: move any
            pivot and the same kernel solves it; add a joint and it is a new kernel.

            The exports are `design`, `pack`, `compute` (residual into `out`, Jacobian into `jac`),
            `solve(iters)` (Newton, compiled in, returning $\|r\|_\infty$ or $-1$ if singular),
            `metrics` and `world`.
            """),
            nonzero_pred,
        ]
    )
    return nonzero_pred, nonzero_q


@app.cell
def _(
    alt,
    compute_at,
    corner,
    inner_lets,
    kernel_lines,
    kernel_nonzero,
    kernel_zero,
    learn,
    manifest,
    mo,
    nonzero_pred,
    nonzero_q,
    pl,
):
    _n = manifest["layout"]["sizes"]["q"]
    _cells = pl.DataFrame(
        {
            "row": [k // _n for k in kernel_zero + kernel_nonzero],
            "column": [k % _n for k in kernel_zero + kernel_nonzero],
            "entry": ["zero"] * len(kernel_zero) + ["computed"] * len(kernel_nonzero),
        }
    )
    _chart = alt.Chart(_cells).mark_rect().encode(
        x=alt.X("column:O", title="unknown (column)"),
        y=alt.Y("row:O", title="row"),
        color=alt.Color("entry:N", scale=alt.Scale(domain=["computed", "zero"], range=[learn.charts.SERIES[0], "#e6e6e6"])),
    )
    _same = kernel_nonzero == corner["nonzero"]
    _rel = "books/maths-applied/docs/assets/data/otkd/models/double-wishbone/kernel/kernel.rs"
    _first = next(i for i, line in enumerate(kernel_lines) if line.startswith("fn compute_inner")) + 1
    learn.reveal(
        nonzero_q,
        nonzero_pred.value,
        mo.vstack(
            [
                learn.style(_chart, width=340, height=340),
                mo.md(
                    f"{len(kernel_nonzero)} of {len(kernel_zero) + len(kernel_nonzero)} entries are "
                    f"computed; {len(kernel_zero)} are the literal `0.0`. Python's symbolic Jacobian has "
                    f"its non-zeros in exactly the same places: **{_same}**. The block structure is the "
                    "topology: rows of a joint between ground and one arm touch that arm's seven "
                    "columns, the knuckle's rows touch two bodies, the norm rows touch four quaternion "
                    f"columns. Before those outputs, `compute_inner` runs {inner_lets} straight-line "
                    "assignments, the CSE replacements in evaluation order."
                ),
                learn.source_file(_rel, start=_first, end=_first + 10, note="The first CSE assignments."),
                learn.source_file(_rel, start=compute_at, end=compute_at + 9, note="The export a page calls: copy in, evaluate, copy out."),
            ]
        ),
    )


@app.cell
def _(BUNDLE, hashlib, json, mo):
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    _rows = []
    for _model in sorted(p for p in BUNDLE.iterdir() if (p / "kernel" / "provenance.json").is_file()):
        _prov = json.loads((_model / "kernel" / "provenance.json").read_text(encoding="utf-8"))
        _stale = [n for n, d in _prov["sources"].items() if digest(_model / "kernel" / "source" / n) != d]
        _rows.append(
            {
                "model": _model.name,
                "sources matching provenance": f"{len(_prov['sources']) - len(_stale)} / {len(_prov['sources'])}",
                "differs": ", ".join(_stale) or "—",
                "wasm matches provenance": digest(_model / "kernel" / "kernel.wasm") == _prov["wasm_sha256"],
            }
        )
    _odd = [r for r in _rows if r["differs"] != "—" or not r["wasm matches provenance"]]
    _verdict = (
        "Every shipped source matches the digest recorded when its kernel was emitted."
        if not _odd
        else "**Not every row matches.** "
        + "; ".join(f"`{r['model']}`: {r['differs']}" for r in _odd)
        + ". A study file does not enter a pose kernel (the topology and the constraint library do), "
        "so these kernels still compute the right map, but their provenance no longer describes "
        "the files beside them. That is what a provenance check is for."
    )
    mo.vstack(
        [
            mo.md(
                "**Provenance.** `provenance.json` records the generator, rustc, and the SHA-256 of "
                "the four config files and the wasm at emission time. Recomputed now:"
            ),
            mo.ui.table(_rows, selection=None),
            mo.md(_verdict),
        ]
    )
    return (digest,)


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s08", 2))


@app.cell
def _(SOLVERS, json, learn, mo):
    root_manifest = json.loads((SOLVERS / "newton-root" / "manifest.json").read_text(encoding="utf-8"))
    root_selftest = json.loads((SOLVERS / "newton-root" / "selftest.json").read_text(encoding="utf-8"))
    _blocks = root_manifest["layout"]["blocks"]
    bits_q = learn.Question(
        prompt="`newton-root` is marked `exact: true`. Replaying its selftest cases in Python, with the "
        "same operations in the same order, how closely should the outputs match the recorded run?",
        options={
            "bit for bit, every slot": (
                "Its only operations are $+ - \\times \\div$, each correctly rounded by IEEE 754. "
                "Same inputs, same order, same doubles, on any conforming platform."
            ),
            "to about 1e-12 relative": (
                "That is the rule when `exact` is false: `sin`, `exp` or `atan2` come from a libm "
                "that may differ in the last bit. This kernel calls none of them."
            ),
            "only in the converged root, not the iterates": (
                "Each iterate is a fixed sequence of rounded operations, so it is reproducible "
                "too. Agreement does not wait for convergence."
            ),
        },
        answer="bit for bit, every slot",
        revisit="s08 §3",
    )
    bits_pred = learn.predict(bits_q)
    mo.vstack(
        [
            mo.md("""
            ## 3. Proving the browser and Python agree
            """),
            learn.setting(
                r"Given a recorded native run of `newton-root` (parameters $x_0, \lambda$, step count $K$, "
                r"recorded outputs $y^{*} \in \mathbb{R}^{M}$), compute a replay $y \in \mathbb{R}^{M}$ by the same "
                r"operations in the same order and find $\max_i \lvert y_i - y^{*}_i \rvert$; also compute the "
                r"layout hash $h(s)$ of the block sizes. For an otkd kernel, find whether "
                r"$\lVert \Phi_{\mathrm{wasm}} - \Phi_{\mathrm{py}} \rVert_\infty \le \tau$.",
                ("f", "\\mathbb{R} \\to \\mathbb{R}", "$f(x) = x^3 - 2x - 5$, dimensionless"),
                ("x_0", "[-4, 4]", "starting value (parameter)"),
                ("\\lambda", "[0.1, 1.5]", "damping factor, dimensionless (parameter)"),
                ("x_k", "\\mathbb{R}", "iterates, $k = 0, \\dots, K$"),
                ("K", "\\mathbb{N}", "steps recorded in the case"),
                ("y^{*}, y", "\\mathbb{R}^{M}", "the `out` and `diag` blocks, recorded and replayed; $M$ slots"),
                ("\\mathbb{F}", "\\subset \\mathbb{R}", "the IEEE 754 doubles; each operation rounds into it"),
                ("s", "\\mathbb{N}^{4}", "sizes of `params, state, out, diag`, slots"),
                ("h", "\\mathbb{N}^{4} \\to \\{0, \\dots, 2^{32} - 1\\}", "FNV-1a over the sizes' little-endian bytes"),
                ("\\Phi_{\\mathrm{wasm}}, \\Phi_{\\mathrm{py}}", "\\mathbb{R}^{m}", "an otkd residual from the kernel and from Python"),
                ("\\tau", "\\mathbb{R}_{>0}", "a conformance tolerance, in the row's units"),
                connects=(
                    r"For `newton-root`, the parameters $(x_0, \lambda)$ and step count $K$ run damped Newton "
                    r"iteration on $f(x) = x^3 - 2x - 5$ in IEEE 754 double precision $\mathbb{F}$, filling the "
                    r"$M$ slots of `out` and `diag` so the Python replay $y$ can be compared against the recorded "
                    r"native run $y^{*}$. Alongside this numerical replay, hashing the four block sizes "
                    r"$s \in \mathbb{N}^4$ through $h(s)$ verifies that the manifest and binary agree on the arena "
                    r"layout. For an otkd kernel, conformance is checked by comparing $\Phi_{\mathrm{wasm}}$ against "
                    r"the Python reference $\Phi_{\mathrm{py}}$ in the infinity norm against a tolerance $\tau$."
                ),
                notes={
                    r"$\lambda$ — damping factor, not a Lagrange multiplier": (
                        r"In `newton-root`, $\lambda \in [0.1, 1.5]$ scales each Newton step, "
                        r"$x_{k+1} = x_k - \lambda f(x_k)/f'(x_k)$: $\lambda = 1$ is full Newton, $\lambda < 1$ "
                        r"under-relaxes and $\lambda > 1$ over-relaxes. It is dimensionless and unrelated to the "
                        r"constraint multipliers of S07."
                    ),
                    r"$y^{*}$ and $y$ — concatenated `out` and `diag` slots": (
                        r"Each selftest case packs the kernel's `out` block (iterate history, residual history and "
                        r"sampled curve points) together with its `diag` block (step count, last residual and "
                        r"convergence flag) into one vector of $M$ floats. Checking $\max_i \lvert y_i - y^{*}_i \rvert$ "
                        r"compares every recorded slot, not only the final iterate $x_K$."
                    ),
                    r"$\mathbb{F}$ — IEEE 754 binary64 doubles": (
                        r"The set $\mathbb{F} \subset \mathbb{R}$ consists of 64-bit IEEE 754 floating-point "
                        r"numbers (`f64` in Rust and WebAssembly, `float` in CPython). Because each operation rounds "
                        r"back into $\mathbb{F}$, the replayed vector $y$ depends on both the operations executed "
                        r"and their exact evaluation order."
                    ),
                    r"$s$ and $h(s)$ — 32-bit FNV-1a layout hash": (
                        r"The four-tuple $s$ lists the slot counts of `params`, `state`, `out` and `diag` in order, "
                        r"each encoded as a 4-byte little-endian unsigned integer before hashing with FNV-1a. The "
                        r"resulting 32-bit digest $h(s)$ guards the ABI boundary so a fresh manifest cannot silently "
                        r"drive a stale binary."
                    ),
                    r"$\Phi_{\mathrm{wasm}}$, $\Phi_{\mathrm{py}}$ and $\tau$ — tolerance-based conformance": (
                        r"For an otkd kernel, $\Phi_{\mathrm{wasm}}$ is evaluated in WebAssembly and "
                        r"$\Phi_{\mathrm{py}}$ in Python at the same inputs $(q, g, t)$. The conformance check "
                        r"verifies that their worst-case component discrepancy stays within $\tau$, measured in "
                        r"each residual row's units."
                    ),
                },
            ),
            mo.md(rf"""
            The repository has **two** kernel ABIs. otkd's (`otkd-kernel-2`, above) is generated
            from a derivation. `solvers/ABI.md` (version {root_manifest["abi"]}) is the hand-written
            `ot-solve` family behind `books/numerical-methods`: an arena of four blocks
            `params | state | out | diag`, seven exports, and a status code instead of a trap.
            Its `manifest.json` names every output by block and offset, and `selftest.json`
            records native runs that `scripts/check-solvers.mjs` replays through the page's own
            loader, catching a stale artefact, a wrong offset, the wrong endianness or a broken
            base64 string.

            `newton-root` iterates $x \leftarrow x - \lambda f(x)/f'(x)$ on
            $f(x) = x^3 - 2x - 5$. Its blocks: params {_blocks["params"]["size"]}, state
            {_blocks["state"]["size"]}, out {_blocks["out"]["size"]}, diag {_blocks["diag"]["size"]};
            {len(root_selftest["cases"])} recorded cases. A Python replay of `init` and `step` is
            below; the question is how closely it must match.
            """),
            bits_pred,
        ]
    )
    return bits_pred, bits_q, root_manifest, root_selftest


@app.cell
def _():
    def cubic(x):
        return x * x * x - 2.0 * x - 5.0, 3.0 * x * x - 2.0

    def replay(case, history=64, curve=128):
        x, damping = float(case["params"]["x0"]), float(case["params"]["damping"])
        f, df = cubic(x)
        out, diag = [0.0] * len(case["out"]), [0.0] * len(case["diag"])
        out[0], out[history] = x, f
        for i in range(curve):
            s = -4.0 + 8.0 * i / (curve - 1)
            out[2 * history + 2 * i], out[2 * history + 2 * i + 1] = s, cubic(s)[0]
        diag[1], diag[2] = f, 1.0 if abs(f) < 1e-14 else 0.0
        for _ in range(case["steps"]):
            if diag[2] > 0:
                continue
            x = x - damping * f / df
            f, df = cubic(x)
            slot = min(int(diag[0]) + 1, history - 1)
            out[slot], out[history + slot] = x, f
            diag[0], diag[1], diag[2] = diag[0] + 1, f, 1.0 if abs(f) < 1e-12 else 0.0
        return out, diag

    def fnv1a(sizes):
        h = 0x811C9DC5
        for size in sizes:
            for byte in int(size).to_bytes(4, "little"):
                h = ((h ^ byte) * 0x01000193) & 0xFFFFFFFF
        return h

    return fnv1a, replay


@app.cell
def _(bits_pred, bits_q, fnv1a, learn, mo, replay, root_manifest, root_selftest):
    _rows = []
    for _case in root_selftest["cases"]:
        _out, _diag = replay(_case)
        _pairs = list(zip(_out + _diag, _case["out"] + _case["diag"]))
        _rows.append(
            {
                "case": _case["name"],
                "slots compared": len(_pairs),
                "identical": sum(a == b for a, b in _pairs),
                "largest |difference|": f"{max(abs(a - b) for a, b in _pairs):.1e}",
                "root": f"{_out[min(int(_diag[0]), 63)]:.15f}",
            }
        )
    _blocks = root_manifest["layout"]["blocks"]
    _hash = fnv1a(_blocks[b]["size"] for b in ("params", "state", "out", "diag"))
    learn.reveal(
        bits_q,
        bits_pred.value,
        mo.vstack(
            [
                mo.ui.table(_rows, selection=None),
                mo.md(
                    f"The layout hash, FNV-1a over the four block sizes, is {_hash} here and "
                    f"{root_manifest['layout']['hash']} in the manifest: "
                    f"**{_hash == root_manifest['layout']['hash']}**. A page refuses a module whose "
                    "hash differs, so a fresh manifest beside a stale wasm cannot be mixed silently."
                ),
            ]
        ),
    )


@app.cell
def _(DOCS, corner, inner_ops, learn, mo, re):
    _wasm_doc = (DOCS / "wasm.md").read_text(encoding="utf-8")
    _quoted = re.search(r"~([\d ]+) nodes, ~([\d ]+) operations", _wasm_doc)
    _written = corner["ops_rows"] + corner["ops_jac"]
    mo.vstack(
        [
            mo.md(rf"""
            **otkd's conformance is behavioural.** `tests/test_wasm.py` runs each otkd kernel under
            node against the Python engine, with tolerances wasm.md §5 states: poses `1e-9`,
            residual and Jacobian `< 1e-12`, looser for compliant and dynamics kernels. These
            kernels call `sqrt` and `atan2` and evaluate a CSE-reordered program, so they agree to
            a tolerance, not to the bit. Python is the reference: **the emitter never re-derives**.
            It prints the same SymPy expressions the engine lambdifies, so a disagreement cannot be
            a second opinion. It means the committed artefact is stale.

            **The source is reproducible; the binary is tested by behaviour.** Two emissions of
            `kernel.rs` and `kernel.json` are byte-identical, because they depend only on the
            derivation and the printer. The `.wasm` depends on rustc's version and flags, so its
            hash would prove only which toolchain built it; its behaviour is what is tested. Here
            the emitter re-ran in memory for the `world()` and `metrics()` blocks of the wishbone
            ({corner["reemitted_lines"]} lines): found verbatim in the committed file,
            **{corner["world_same"] and corner["metrics_same"]}**.

            **What CSE bought on the real corner.** Written out, the {corner["rows"]} rows take
            {corner["ops_rows"]:,} operations and the Jacobian {corner["ops_jac"]:,} (SymPy's
            `count_ops`), {_written:,} in all. The committed `compute_inner` has about
            {inner_ops:,} arithmetic operators and calls, counted in its text. wasm.md §1 quotes
            about {_quoted.group(2)} operations after CSE, which this count does not reproduce;
            its "{_quoted.group(1)} nodes" is the size of the replacement list before otkd renames
            the symbols.
            """),
            learn.watch_out(
                "Reading a matching SHA-256 of `kernel.wasm` as proof the kernel is right.",
                "A digest proves the bytes are the ones that were built. It says nothing about "
                "whether they compute the derivation: a module emitted from a stale model hashes "
                "perfectly. Correctness is the replay against the reference, at the tolerance "
                "the operations allow.",
                "`SHA256SUMS` and provenance answer *which bytes*; the selftest or "
                "`tests/test_wasm.py` answers *which map*. Ask both questions.",
            ),
        ]
    )


@app.cell
def _(mo):
    emit_button = mo.ui.run_button(label="Re-emit the whole kernel.rs in memory (about a minute)")
    emit_button
    return (emit_button,)


@app.cell
def _(derive, digest, hashlib, json, otkd_wasm, time):
    def full_emit(path, kernel_dir):
        model, problem, _ = derive(path)
        layout = json.loads((kernel_dir / "kernel.json").read_text(encoding="utf-8"))["layout"]
        numbers = [k for k in problem._gkey if k[0] in ("length", "gap", "compliance")]
        start = time.perf_counter()
        source = otkd_wasm._rust_source(
            problem, model, otkd_wasm.Layout(layout["sizes"], layout["offsets"], layout["slots"]),
            sorted(model.geometry.points), sorted(model.geometry.axes), numbers,
            otkd_wasm._supported_kind(problem),
        )
        fresh = hashlib.sha256(source.encode("utf-8")).hexdigest()
        return {"seconds": time.perf_counter() - start, "fresh": fresh,
                "committed": digest(kernel_dir / "kernel.rs"), "bytes": len(source.encode("utf-8"))}

    return (full_emit,)


@app.cell
def _(KERNEL, WISHBONE, emit_button, full_emit, mo):
    mo.stop(not emit_button.value, mo.md("_Press the button to re-emit and compare every byte._"))
    with mo.persistent_cache(name="s08_emit"):
        reemit = full_emit(WISHBONE, KERNEL)
    mo.md(
        f"Re-emitted {reemit['bytes']:,} bytes in {reemit['seconds']:.1f} s (most of it CSE). "
        f"SHA-256 fresh `{reemit['fresh'][:16]}…`, committed `{reemit['committed'][:16]}…`: "
        f"**{'byte-identical' if reemit['fresh'] == reemit['committed'] else 'different: the committed kernel is stale'}**."
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s08", 3))


@app.cell
def _(learn, mo):
    jac_q = learn.Question(
        prompt="Per Jacobian of the corner in Python, which is cheaper: the lambdified symbolic "
        "Jacobian, or forward differences, which call the lambdified residual $n + 1$ times?",
        options={
            "forward differences, because the residual is cheap to evaluate": (
                "One residual is cheap, but forward differences need $n + 1 = 22$ of them, each "
                "paying Python's call overhead. The symbolic Jacobian is one call."
            ),
            "the symbolic Jacobian, and it is exact as well": (
                "One call returns every entry, with no step size to choose; forward differences "
                "make $n + 1$ calls and carry an error of order $\\sqrt{\\epsilon}$ relative (M01)."
            ),
            "about the same, since both evaluate the same expressions": (
                "They do not: the symbolic Jacobian evaluates the derivative expressions once; "
                "forward differences evaluate the residual expressions 22 times."
            ),
        },
        answer="the symbolic Jacobian, and it is exact as well",
        revisit="s08 §4",
    )
    jac_pred = learn.predict(jac_q)
    frames = mo.ui.slider(0, 7, value=3, step=0.5, label="frames solved, as log10 N")
    mo.vstack(
        [
            mo.md("""
            ## 4. Derivation once, evaluation many times
            """),
            learn.setting(
                r"Given the wishbone's derivation time $T_d$ and per-call costs $t_\Phi, t_J, t_{\mathrm{FD}}, "
                r"t_{\mathrm{frame}}$, find the cost $C(N) = T_d + N\,t_{\mathrm{frame}}$ of solving $N$ frames, and "
                r"compare $J$ with the forward difference $J^{\mathrm{FD}}_{:,j} = (\Phi(q + h e_j) - \Phi(q))/h$, "
                r"$j = 1, \dots, n$.",
                ("N", "\\mathbb{N}", "frames solved (the slider)"),
                ("T_d", "\\mathbb{R}_{>0}", "derivation: SymPy, symbolic Jacobian, lambdify, s per topology"),
                ("t_\\Phi, t_J, t_{\\mathrm{FD}}", "\\mathbb{R}_{>0}", "one residual, symbolic Jacobian, forward-difference Jacobian, s"),
                ("t_{\\mathrm{frame}}", "\\mathbb{R}_{>0}", "one Newton frame from the neighbouring pose, s"),
                ("t_{\\mathrm{kernel}}", "\\mathbb{R}_{>0}", "one kernel frame, s, as wasm.md §1 reports it"),
                ("C", "\\mathbb{N} \\to \\mathbb{R}_{>0}", "total time for $N$ frames, s"),
                ("q", "\\mathbb{R}^{n}", "pose, $n$ unknowns"),
                ("\\Phi", "\\mathbb{R}^{n} \\to \\mathbb{R}^{m}", "residual at fixed $g, t$"),
                ("J, J^{\\mathrm{FD}}", "\\mathbb{R}^{m \\times n}", "exact and forward-difference Jacobians"),
                ("h", "\\mathbb{R}_{>0}", "difference step, $10^{-7}$ in each coordinate's units"),
                ("e_j", "\\mathbb{R}^{n}", "$j$-th unit vector"),
                connects=(
                    r"The cost model separates the one-off per-topology derivation time $T_d$ (s) from the "
                    r"per-frame evaluation cost $t_{\mathrm{frame}}$ (s, or $t_{\mathrm{kernel}}$ in WebAssembly), "
                    r"combining them into the affine total $C(N) = T_d + N\,t_{\mathrm{frame}}$ over $N$ solved "
                    r"frames. Inside a Newton frame at pose $q \in \mathbb{R}^n$, one residual $\Phi(q)$ costs "
                    r"$t_\Phi$, while forming the $m \times n$ Jacobian costs either $t_J$ via the lambdified "
                    r"symbolic expression $J$ or $t_{\mathrm{FD}}$ via forward differences $J^{\mathrm{FD}}$ using "
                    r"step $h$ along each unit vector $e_j$."
                ),
                notes={
                    r"$T_d$ vs $t_{\mathrm{frame}}$ and $t_{\mathrm{kernel}}$ — fixed vs marginal cost": (
                        r"Derivation time $T_d$ covers building $\Phi$, differentiating symbolically to obtain $J$, "
                        r"and lambdifying both, paid once per topology regardless of $N$. By contrast, "
                        r"$t_{\mathrm{frame}}$ (Python) and $t_{\mathrm{kernel}}$ (WebAssembly) are paid on every "
                        r"slider tick, giving an amortised cost per frame of $C(N)/N = T_d/N + t_{\mathrm{frame}}$."
                    ),
                    r"$t_\Phi$, $t_J$ and $t_{\mathrm{FD}}$ — per-call Jacobian timings": (
                        r"All three timings are measured in seconds per call at the same solved pose $q$ with fixed "
                        r"$(g, t)$. While $t_J$ times one call to the lambdified symbolic Jacobian, $t_{\mathrm{FD}}$ "
                        r"times evaluating $\Phi(q)$ once plus $\Phi(q + h e_j)$ for each $j = 1, \dots, n$ "
                        r"($n + 1$ residual evaluations in total)."
                    ),
                    r"$J^{\mathrm{FD}}$, $h$ and $e_j$ — column-by-column finite differences": (
                        r"Adding $h e_j$ perturbs only coordinate $q_j$ by $h = 10^{-7}$ (in metres for a position "
                        r"coordinate, dimensionless for a quaternion entry). Dividing $\Phi(q + h e_j) - \Phi(q)$ "
                        r"by $h$ approximates column $j$ of $J$ with step size $h$."
                    ),
                    r"$N$ — logarithmic slider scale": (
                        r"The slider sets $\log_{10} N$ from $0$ to $7$, spanning $N = 1$ frame up to $10^7$ frames "
                        r"so both short sweeps and long interactive sessions appear on one log–log plot."
                    ),
                },
            ),
            mo.md(r"""
            Two costs with different shapes. The **derivation** (SymPy builds $\Phi$, forms
            $J = \partial\Phi/\partial q$ symbolically, and lambdifies both) is paid once per
            topology. The **evaluation** is paid on every call: a residual, a Jacobian, a Newton
            frame of a few iterations. A slider sweep is a few hundred frames; an evening of
            dragging is many thousands. Measured here on the wishbone, cached after the first run.
            """),
            jac_pred,
            frames,
        ]
    )
    return frames, jac_pred, jac_q


@app.cell
def _(DOCS, alt, corner, frames, jac_pred, jac_q, learn, mo, np, pl, re):
    _wasm_doc = (DOCS / "wasm.md").read_text(encoding="utf-8")
    _frame_doc = re.search(r"one Newton frame\*\* \| \*\*~([\d.]+) ms\*\* \(Python: ~([\d.]+) ms\)", _wasm_doc)
    _kernel_frame = float(_frame_doc.group(1)) / 1000
    _c = corner
    _table = [
        {"cost": "derive (SymPy, Jacobian, lambdify)", "seconds": f"{_c['derive']:.1f}", "per": "topology"},
        {"cost": "residual Φ", "seconds": f"{_c['evaluate']:.2e}", "per": "call"},
        {"cost": "symbolic Jacobian J", "seconds": f"{_c['jacobian']:.2e}", "per": "call"},
        {"cost": f"forward-difference J ({_c['n'] + 1} residuals)", "seconds": f"{_c['forward']:.2e}", "per": "call"},
        {"cost": f"Newton frame ({_c['iterations']} iterations)", "seconds": f"{_c['frame']:.2e}", "per": "slider tick"},
    ]
    _n = np.logspace(0, 7, 29)
    _lines = pl.DataFrame(
        {
            "frames": np.concatenate([_n, _n, _n]),
            "seconds": np.concatenate([np.full_like(_n, _c["derive"]), _n * _c["frame"], _n * _kernel_frame]),
            "cost": ["derivation, once"] * len(_n) + ["Python frames"] * len(_n) + ["kernel frames (wasm.md)"] * len(_n),
        }
    )
    _chart = alt.Chart(_lines).mark_line().encode(
        x=alt.X("frames:Q", scale=alt.Scale(type="log"), title="frames solved N"),
        y=alt.Y("seconds:Q", scale=alt.Scale(type="log"), title="seconds"),
        color="cost:N",
    )
    _N = 10.0 ** frames.value
    learn.reveal(
        jac_q,
        jac_pred.value,
        mo.vstack(
            [
                mo.ui.table(_table, selection=None),
                mo.md(
                    f"The symbolic Jacobian is {_c['forward'] / _c['jacobian']:.0f}× cheaper than forward "
                    f"differences here, and exact; the forward-difference one is off by up to "
                    f"{_c['forward_error']:.1e} on entries of size up to {_c['jacobian_scale']:.1f}. "
                    f"The derivation costs as much as {_c['derive'] / _c['frame']:,.0f} Python frames. "
                    f"wasm.md §1 times one kernel frame at {_frame_doc.group(1)} ms "
                    f"(and Python at {_frame_doc.group(2)} ms on its machine)."
                ),
                learn.style(_chart, height=240),
                mo.md(
                    f"At $N = {_N:,.0f}$ frames: Python evaluation {_N * _c['frame']:,.1f} s, kernel "
                    f"evaluation {_N * _kernel_frame:,.2f} s, derivation {_c['derive']:.1f} s. The "
                    "derivation depends only on the topology, so it belongs at build time, once for "
                    "every reader; the page ships only the evaluation."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s08", 4))


@app.cell
def _(DOCS, QUARTER, WISHBONE, otkd, re):
    def moving(path):
        return sum(1 for fixed in otkd.load(path).resolve().bodies.values() if not fixed)

    per_corner = moving(WISHBONE)
    chassis = moving(QUARTER) - per_corner
    four_bodies = 4 * per_corner + chassis
    four_unknowns = 7 * four_bodies
    _doc = (DOCS / "dynamics.md").read_text(encoding="utf-8")
    _found = re.search(r"(\d+) moving bodies, (\d+) unknowns, (\d+) s to\s+derive, (\d+) ms per Jacobian", _doc)
    four_doc = dict(zip(("bodies", "unknowns", "derive", "jacobian_ms"), map(int, _found.groups())))
    return chassis, four_bodies, four_doc, four_unknowns, per_corner


@app.cell
def _(
    chassis,
    corner,
    four_bodies,
    four_doc,
    four_unknowns,
    learn,
    mo,
    per_corner,
    wall_pred,
    wall_q,
):
    _c = corner
    mo.vstack(
        [
            mo.md("""
            ## 5. The corner is not the car: what four corners cost
            """),
            learn.setting(
                r"Given $b_c$ moving bodies per corner, $b_0$ for the chassis and seven pose coordinates per "
                r"body, find the four-corner unknown count $n_4 = 7(4 b_c + b_0)$, and compare the four-corner "
                r"derivation and Jacobian costs with one corner's.",
                ("b_c, b_0", "\\mathbb{N}", "moving bodies per corner, and in the chassis"),
                ("n_1, n_4", "\\mathbb{N}", "unknowns for one corner and for four corners"),
                ("n^2", "\\mathbb{N}", "entries of a square Jacobian with $n$ unknowns"),
                ("T_d^{(1)}, T_d^{(4)}", "\\mathbb{R}_{>0}", "derivation times, s (one: measured here; four: dynamics.md §7)"),
                ("t_J^{(1)}, t_J^{(4)}", "\\mathbb{R}_{>0}", "one Jacobian evaluation, s"),
                connects=(
                    r"Counting the moving bodies per corner $b_c$ and the chassis body $b_0$ determines the "
                    r"unknown counts $n_1 = 7 b_c$ for one fixed-chassis corner and $n_4 = 7(4 b_c + b_0)$ for a "
                    r"four-corner car, along with the dense square Jacobian sizes $n_1^2$ and $n_4^2$. Placing the "
                    r"single-corner timings $(T_d^{(1)}, t_J^{(1)})$ measured in §4 beside the four-corner figures "
                    r"$(T_d^{(4)}, t_J^{(4)})$ from `dynamics.md` §7 compares how derivation time and per-call "
                    r"Jacobian evaluation scale with problem size."
                ),
                notes={
                    r"$b_c$, $b_0$ and the factor of $7$": (
                        r"Each moving rigid body contributes seven entries to $q$ (three position coordinates in m "
                        r"and four unit-quaternion components). The single-corner kinematic model fixes the chassis "
                        r"so $n_1 = 7 b_c$, whereas a full car frees the chassis ($b_0 = 1$) alongside all four "
                        r"corners, giving $n_4 = 7(4 b_c + b_0)$."
                    ),
                    r"$n^2$ — dense Jacobian entry count": (
                        r"A square system of $n$ constraint rows and $n$ unknowns has $n^2$ entries in its full "
                        r"Jacobian, growing quadratically in $n$. The ratio $n_4^2 / n_1^2$ gives a geometric "
                        r"baseline for how much larger the four-corner derivative matrix is before sparsity is "
                        r"taken into account."
                    ),
                    r"$T_d^{(1)}, T_d^{(4)}$ vs $t_J^{(1)}, t_J^{(4)}$ — cross-machine comparison": (
                        r"Superscripts $(1)$ and $(4)$ label one-corner and four-corner models rather than powers. "
                        r"Because $(T_d^{(1)}, t_J^{(1)})$ are timed live on this machine while "
                        r"$(T_d^{(4)}, t_J^{(4)})$ are quoted from `dynamics.md` §7, their ratios are "
                        r"order-of-magnitude comparisons rather than exact scaling laws."
                    ),
                },
            ),
            mo.md(rf"""
            Part two. §1.7 of the book is an outline of the whole car, and says so. Count first.
            The wishbone has {per_corner} moving bodies (two arms and the knuckle); the quarter car
            adds {chassis} (the chassis). Four corners on one body: $4 \times {per_corner} + {chassis}
            = {four_bodies}$ moving bodies, at seven coordinates each $n = {four_unknowns}$.
            `solvers/otkd/docs/dynamics.md` §7 (and `follow-ups.md`, which points to it) records a
            four-corner model that was **measured, not shipped**. What did it run into?
            """),
            learn.reveal(
                wall_q,
                wall_pred.value,
                mo.md(rf"""
            The measurement: {four_doc["bodies"]} moving bodies, {four_doc["unknowns"]} unknowns
            (the count above agrees: **{four_doc["bodies"] == four_bodies and four_doc["unknowns"] == four_unknowns}**),
            {four_doc["derive"]} s to derive, {four_doc["jacobian_ms"]} ms per Jacobian. The file does
            not say where the Jacobian was timed.

            | | one corner (measured here) | four corners (dynamics.md §7) | ratio |
            |:---|:---|:---|:---|
            | unknowns | {_c["n"]} | {four_unknowns} | {four_unknowns / _c["n"]:.1f} |
            | Jacobian entries, square | {_c["n"] ** 2} | {four_unknowns ** 2:,} | {four_unknowns ** 2 / _c["n"] ** 2:.1f} |
            | derivation | {_c["derive"]:.1f} s | {four_doc["derive"]} s | {four_doc["derive"] / _c["derive"]:.1f} |
            | one Jacobian | {_c["jacobian"] * 1000:.2f} ms | {four_doc["jacobian_ms"]} ms | {four_doc["jacobian_ms"] / (_c["jacobian"] * 1000):.1f} |

            The derivation here was timed on this machine under whatever else it was running, so
            the ratios are orders of magnitude, not laws.

            dynamics.md's verdict: usable for a precomputed figure, not an interactive one;
            **the derivation, not the integration, is the wall**. The evaluation is
            milliseconds, and a straight-line kernel would cut it further. The derivation is
            minutes, paid again for every change of topology, and the CSE and rustc steps
            for a kernel come on top. The follow-up item's *done means* is a four-corner
            example CI can afford to load, or a measured reason it cannot.
            """
                ),
            ),
        ]
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s08", 5))


@app.cell
def _(np, sweep, trajectory):
    _frames = sweep["sweep"]["frames"]
    _rest = sweep["meta"]["representative_frame"]
    _z = np.array([f["wc"][1] for f in _frames])
    camber_travel = 1000 * (_z - _z[_rest])
    camber_curve = np.array([f["camber"] for f in _frames])
    _travel = [r["travel"] for r in trajectory["rows"]]
    static_sag = (max(_travel) + min(_travel)) / 2 / 1000
    return camber_curve, camber_travel, static_sag


@app.cell
def _(QUARTER, otkd):
    sprung = float(otkd.load(QUARTER).geometry.dynamics.bodies["chassis"].mass)
    return (sprung,)


@app.cell
def _(camber_curve, camber_travel, learn, mo, np, sprung, static_sag):
    G = 9.81
    car_mass = 4 * sprung
    cg_height = 0.5
    track = 1.52
    wheel_rate = sprung * G / static_sag

    def corner_state(lateral_g):
        per_wheel = car_mass * lateral_g * G * cg_height / track / 2
        travel = per_wheel / wheel_rate
        roll = np.degrees(2 * travel / track)
        outer = float(np.interp(1000 * travel, camber_travel, camber_curve))
        inner = float(np.interp(-1000 * travel, camber_travel, camber_curve))
        return {"g": lateral_g, "transfer per wheel (N)": per_wheel, "travel (mm)": 1000 * travel,
                "roll (°)": roll, "outer to body": outer, "outer to road": outer + roll,
                "inner to body": inner, "inner to road": inner - roll}

    _probe = corner_state(0.4)
    roll_q = learn.Question(
        prompt=f"At 0.4 g, with the assumptions above, the outer wheel moves {_probe['travel (mm)']:.0f} mm "
        f"into bump and the corner model gives it {_probe['outer to body']:.2f}° of camber relative to the "
        "body. Relative to the road, its camber is",
        options={
            "about the same: the corner model already says where the wheel points": (
                "The corner model measures against its own fixed body. In a corner the body "
                "rolls, and the wheel rolls with it."
            ),
            "more negative: bump and roll both lean the wheel in": (
                "Roll leans the outer wheel's top outboard, which is positive camber. Bump and "
                "roll pull in opposite directions."
            ),
            "positive: the roll more than cancels the camber gain": (
                "Road camber is body camber plus roll. With soft springs, no anti-roll bar and a "
                "roll centre at the ground, the roll here exceeds the gain."
            ),
        },
        answer="positive: the roll more than cancels the camber gain",
        revisit="s08 §6",
    )
    roll_pred = learn.predict(roll_q)
    lateral = mo.ui.slider(0.0, 0.6, value=0.3, step=0.05, label="lateral acceleration a_y (g)")
    mo.vstack(
        [
            mo.md("""
            ## 6. What roll and load transfer add
            """),
            learn.setting(
                r"Given a car of mass $m$, centre-of-gravity height $h$, track $t$, wheel rate $k$, the corner's "
                r"camber curve $\gamma$ and a steady lateral acceleration $a_y$, find the load transfer per wheel "
                r"$\Delta F$, the travel $\Delta z$, the roll $\varphi$, and the outer and inner cambers relative "
                r"to the road, $\gamma_o^{\mathrm{road}}, \gamma_i^{\mathrm{road}}$.",
                ("a_y", "[0, 0.6]\\,g", "steady lateral acceleration (the slider)"),
                ("g", "\\mathbb{R}_{>0}", "$9.81$ m/s²"),
                ("m_c, m", "\\mathbb{R}_{>0}", "sprung mass per corner and of the car, kg"),
                ("h", "\\mathbb{R}_{>0}", "centre-of-gravity height, m (assumed)"),
                ("t", "\\mathbb{R}_{>0}", "track, m (assumed)"),
                ("k", "\\mathbb{R}_{>0}", "wheel rate, N/m, from the quarter car's static sag $s$ in m"),
                ("z", "[z_{\\min}, z_{\\max}]", "wheel-centre travel relative to the body, mm; bump positive"),
                ("\\gamma", "[z_{\\min}, z_{\\max}] \\to \\mathbb{R}", "camber relative to the body, deg; positive when the top leans outboard"),
                ("\\Delta F", "\\mathbb{R}_{\\ge 0}", "vertical load gained by an outer wheel and lost by an inner one, N"),
                ("\\Delta z", "\\mathbb{R}_{\\ge 0}", "spring deflection each side, m"),
                ("\\varphi", "\\mathbb{R}_{\\ge 0}", "body roll angle, deg"),
                ("\\gamma_o^{\\mathrm{road}}, \\gamma_i^{\\mathrm{road}}", "\\mathbb{R}", "outer and inner camber relative to the road, deg"),
                connects=(
                    r"Given the car mass $m = 4 m_c$, centre-of-gravity height $h$, track $t$ and steady lateral "
                    r"acceleration $a_y$, static moment equilibrium produces the per-wheel load transfer $\Delta F$ "
                    r"(N). Dividing $\Delta F$ by the wheel rate $k$ (N/m) gives the equal and opposite suspension "
                    r"deflections $\pm\Delta z$ (m), which fix both the body roll angle $\varphi$ (deg) across the "
                    r"track $t$ and the lookup travels $\pm 1000\,\Delta z$ (mm) on the single-corner camber curve "
                    r"$\gamma(z)$. Combining the body-relative cambers with the body roll $\varphi$ yields the "
                    r"road-relative cambers $\gamma_o^{\mathrm{road}}$ and $\gamma_i^{\mathrm{road}}$."
                ),
                notes={
                    r"$a_y$ and $g$ — multiples of $g$ vs m/s²": (
                        r"The slider sets lateral acceleration as a dimensionless multiple of $g$ (up to $0.6\,g$). "
                        r"Multiplying by $g = 9.81\text{ m/s}^2$ converts $a_y$ to m/s² so the lateral force "
                        r"$m a_y$ lands in newtons."
                    ),
                    r"$t$, $h$ and $k$ — reused symbols and wheel rate": (
                        r"Here $t$ is the vehicle track in metres (not time or §2's drive vector), and $h$ is the "
                        r"centre-of-gravity height in metres (not §4's finite-difference step). The wheel rate "
                        r"$k = m_c g / s$ (N/m) comes from dividing one corner's sprung weight by the quarter car's "
                        r"static sag $s$ (m)."
                    ),
                    r"$\Delta F$ vs $\Delta F_z$ — per-wheel vs total load transfer": (
                        r"Total side-to-side load transfer across the car is $\Delta F_z = m a_y h / t$ (N). "
                        r"Assuming equal front and rear roll-stiffness shares splits this evenly across the two "
                        r"axles, so each outer wheel gains and each inner wheel loses $\Delta F = \Delta F_z / 2$."
                    ),
                    r"$z$, $\Delta z$ and $\varphi$ — mm, m and radians to degrees": (
                        r"Spring deflection $\Delta z = \Delta F / k$ is in metres, so the small-angle roll "
                        r"$2\Delta z / t$ is in radians and multiplies by $180/\pi$ to give $\varphi$ in degrees. "
                        r"Evaluating $\gamma(z)$ converts $\Delta z$ to millimetres ($1000\,\Delta z$) to match the "
                        r"wishbone sweep's domain $[z_{\min}, z_{\max}]$."
                    ),
                    r"$\gamma$ vs $\gamma_o^{\mathrm{road}}, \gamma_i^{\mathrm{road}}$ — sign convention and frame": (
                        r"The corner model's curve $\gamma(z)$ reports camber relative to the chassis, positive "
                        r"when the top of the wheel leans outboard (the opposite of S07's sign convention). The "
                        r"road-relative angles $\gamma_o^{\mathrm{road}}$ and $\gamma_i^{\mathrm{road}}$ instead "
                        r"measure each wheel's lean against the flat road once body roll $\varphi$ is included."
                    ),
                },
            ),
            mo.md(rf"""
            A full vehicle model calls the corner model once per wheel. What it adds is the body
            the corners share. In a steady corner at lateral acceleration $a_y$, the body's
            weight acts at the centre of gravity, height $h$, while the tyres push sideways at the
            ground. Take moments about the outer contact patch for a car of mass $m$ and track $t$:
            the inner wheels lose and the outer wheels gain

            $$
            \Delta F_z = \frac{{m\, a_y\, h}}{{t}}
            $$

            in total, half per wheel with equal front and rear shares. With wheel rate $k$ each
            side moves $\Delta z = \Delta F_z / (2k)$, the outer into bump and the inner into
            droop, so the body rolls by $\varphi \approx 2\,\Delta z / t$. The corner model gives
            camber relative to the body; the road sees that **plus** the roll on the outer wheel
            and minus it on the inner (camber is positive when the top of the wheel leans
            outboard).

            The numbers, and where each comes from:

            | input | value | source |
            |:---|:---|:---|
            | sprung mass per corner | {sprung:.0f} kg | the quarter car's chassis |
            | car mass $m$ | {car_mass:.0f} kg | four of those, unsprung mass ignored |
            | wheel rate $k$ | {wheel_rate / 1000:.1f} N/mm | $m_{{\text{{corner}}}}\, g$ over the quarter car's static sag, {1000 * static_sag:.1f} mm, the midpoint of its undamped bounce |
            | camber against travel | {min(camber_travel):.0f} to +{max(camber_travel):.0f} mm | the wishbone's committed sweep |
            | track $t$ | {track} m | assumed: twice the wheel centre's lateral coordinate |
            | centre of gravity $h$ | {cg_height} m | assumed |

            Two of these are guesses, and a four-corner model needs real values for both. It also
            needs the front–rear share, which comes from the roll stiffness at each axle, and an
            anti-roll bar changes it. Pitch under braking is the same calculation about the other
            axis, with the wheelbase in place of the track.
            """),
            roll_pred,
            learn.figure("nb-s08-roll", height="540px"),
            lateral,
        ]
    )
    return corner_state, lateral, roll_pred, roll_q


@app.cell
def _(alt, corner_state, lateral, learn, mo, np, pl, roll_pred, roll_q):
    _now = corner_state(lateral.value)
    _sweep = pl.DataFrame([corner_state(float(a)) for a in np.linspace(0, 0.6, 13)])
    _long = _sweep.select("g", "outer to body", "outer to road", "inner to road").unpivot(
        index="g", variable_name="camber", value_name="degrees"
    )
    _chart = alt.Chart(_long).mark_line(point=True).encode(
        x=alt.X("g:Q", title="lateral acceleration (g)"),
        y=alt.Y("degrees:Q", title="camber (°)"),
        color="camber:N",
    )
    _shown = {k: (f"{v:.0f}" if k.startswith("transfer") else f"{v:.2f}") for k, v in _now.items()}
    learn.reveal(
        roll_q,
        roll_pred.value,
        mo.vstack(
            [
                learn.style(_chart, height=240),
                mo.ui.table([_shown], selection=None),
                mo.md(
                    f"At {lateral.value:.2f} g the outer wheel is at {_now['outer to body']:.2f}° to the "
                    f"body and {_now['outer to road']:.2f}° to the road; the body has rolled "
                    f"{_now['roll (°)']:.2f}°. Camber gain in bump is what a designer adds to fight "
                    "exactly this, and an anti-roll bar or a higher roll centre reduces the roll. "
                    "None of those decisions can be made from one corner."
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Reading the corner model's camber as the camber the tyre sees.",
                "The corner model measures camber against its own body, which it holds fixed. "
                "On a car the body rolls, so the road sees body camber plus roll on the outer "
                "wheel and minus roll on the inner. The sign can flip.",
                "at zero lateral acceleration body and road camber must agree; as $a_y$ grows the "
                "difference should be the roll angle, growing linearly.",
            ),
            learn.breaks(learn.bank.breaks("s08", 6)),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md("""
            ## 7. What a bigger model still cannot answer, and the track in one table
            """),
            learn.setting(
                r"Given a question $Q \in \mathcal{Q}$ about the suspension with a tolerance $\tau_Q$, choose a "
                r"model $M \in \mathcal{M}$, a method $S \in \mathcal{S}$ and a check $c \in \mathcal{C}$ such that "
                r"$c$ could show the answer wrong by more than $\tau_Q$.",
                ("\\mathcal{Q}", "\\text{set}", "questions: a pose, a spread, a ringing, a browser page, a car"),
                ("\\tau_Q", "\\mathbb{R}_{>0}", "tolerance the question asks for, in its own units (deg, mm, J)"),
                ("\\mathcal{M}", "\\text{set}", "models: rigid square, over-determined, compliant, moving, sampled, generated kernel, four corners"),
                ("\\mathcal{S}", "\\text{set}", "methods: Newton, least squares and SVD, energy minimisation, time stepping, Monte Carlo, convergence study"),
                ("\\mathcal{C}", "\\text{set}", "checks: residual, rank, gradient, energy drift, $1/\\sqrt{N}$, observed order, replay, measurement"),
                connects=(
                    r"Every modelling task starts from a concrete question $Q \in \mathcal{Q}$ together with an "
                    r"acceptable error scale $\tau_Q$ in that question's own units. Answering $Q$ requires choosing "
                    r"a matching triple: a model $M \in \mathcal{M}$ whose assumptions cover the relevant physics, "
                    r"a numerical method $S \in \mathcal{S}$ suited to $M$'s mathematical structure, and a check "
                    r"$c \in \mathcal{C}$ capable of catching an error larger than $\tau_Q$."
                ),
                notes={
                    r"$\tau_Q$ — question-driven tolerance": (
                        r"The tolerance $\tau_Q$ carries the units of the quantity the question asks for (degrees "
                        r"of camber, millimetres of travel, or joules of energy) rather than a generic solver "
                        r"threshold. A check is useful only when it can resolve errors smaller than $\tau_Q$."
                    ),
                    r"$\mathcal{M}$ vs $\mathcal{S}$ — formulation vs solver": (
                        r"A model $M \in \mathcal{M}$ states the equations and idealisations (rigid constraints, "
                        r"compliant energy, DAE dynamics, or sampled parameters), whereas a method $S \in \mathcal{S}$ "
                        r"is the algorithm that solves them. The same model can require different methods depending "
                        r"on $Q$, such as static equilibrium versus time stepping on one linkage."
                    ),
                    r"$\mathcal{C}$ — verification vs validation": (
                        r"Internal checks in $\mathcal{C}$ (residuals, rank, energy drift, observed order, selftest "
                        r"replay) verify that $S$ solved $M$ accurately, whereas physical measurement validates "
                        r"whether $M$ describes the real car. Passing every internal check never substitutes for "
                        r"measurement when the question is about the vehicle itself."
                    ),
                },
            ),
            mo.md(r"""
            A four-corner model adds a body with mass and inertia, a tyre model that turns slip and
            camber into force, a road and air. It does **not** add truth. A full vehicle model with a
            wrong tyre and a guessed bush stiffness answers its own question precisely and may still
            be wrong about the car. The limits Chapter 1 established travel with the corner model
            into every larger model that calls it: the model is kinematic, so a load changes the
            answer only through a bush; the bush stiffness must be measured or assumed; nothing
            bends or wears; the tyre is a black box. And every comparison in the chapter is between
            two models of the same mechanism. Agreement between models is evidence about the
            mathematics; only measurement is evidence about the suspension.

            The whole track, as the decision a modeller actually makes:

            | question | model | method | check |
            |:---|:---|:---|:---|
            | where is the wheel at this arm angle? | rigid corner, square | Newton (M02) | residual at round-off; the closed form of §1.2 |
            | the same, with a spare leg | over-determined, consistent | least squares, then the SVD (M03, M08) | rank, the left null vector names the spare row |
            | how far does a bush let it move under load? | compliant, energy | minimise energy / KKT (M04) | gradient zero; the stiffness ladder tends to rigid |
            | how does it ring after a bump? | moving, a DAE | stepping with projection (M06); modes (M05) | energy drift shrinks with the step; constraint stays at round-off |
            | the bush is known only to ±30 % | the compliant model, sampled | Monte Carlo (M07) | error falls like $1/\sqrt{N}$; two seeds agree |
            | is the step or tolerance small enough? | any of the above | convergence study (M01) | observed order settles; Richardson |
            | the reader drags a pivot in the browser | the generated kernel (S08) | the derivation, compiled once | selftest replay; Python as the reference |
            | what does the car do in a corner? | four corners and a body | the corner model, called per wheel | measurement of the car, not agreement of models |
            """),
        ]
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="A bush stiffness is known only to ±30 %. You want the spread of rest camber it causes. Which method, and why?",
            options={
                "Newton once, at the mean stiffness": (
                    "One solve gives one camber, not a spread, and the response is nonlinear, so "
                    "the camber at the mean stiffness is not the mean camber."
                ),
                "Monte Carlo over the stiffness, an equilibrium solve per sample": (
                    "Sample the stiffness, solve the compliant model for each, and read the "
                    "spread; check it by doubling N, which should shrink the error by about 1.4."
                ),
                "Least squares over all stiffnesses at once": (
                    "Least squares fits one answer to inconsistent rows. Here every stiffness is "
                    "its own consistent problem with its own answer."
                ),
            },
            answer="Monte Carlo over the stiffness, an equilibrium solve per sample",
            revisit="m07; maths-applied §1.5",
        ),
        learn.Question(
            prompt="A corner model has 22 rows, 21 unknowns and stalls with a rank-21 Jacobian. Which method, and why?",
            options={
                "More Newton iterations with a tighter tolerance": (
                    "Newton needs a square system. The stall is structural, a spare row, and "
                    "more iterations do not change the shape of the problem."
                ),
                "A smaller drive step, so each frame starts closer": (
                    "A better start helps a nonlinear solve; it does not remove a row that says "
                    "the same thing twice."
                ),
                "Least squares, then the SVD to name the spare row": (
                    "Rows exceed rank: least squares solves it as posed, and the left null vector "
                    "names which rows are dependent, so one can be dropped."
                ),
            },
            answer="Least squares, then the SVD to name the spare row",
            revisit="m03, m08; maths-applied §1.3–1.4",
        ),
        learn.Question(
            prompt="The quarter car's energy drifts. You want to know whether the integrator, not the model, is at fault. Which check?",
            options={
                "Halve the time step and see whether the drift shrinks at the method's order": (
                    "A convergence study separates discretisation error from model error: the "
                    "integrator's drift falls by about 2^p per halving; a model error does not."
                ),
                "Tighten the Newton tolerance on the pose": (
                    "The pose solve is already at round-off; the drift comes from the time "
                    "discretisation, which the Newton tolerance does not touch."
                ),
                "Compare with the static sweep's camber curve": (
                    "Agreement with a static model says nothing about energy in a moving one. "
                    "It is a different question."
                ),
            },
            answer="Halve the time step and see whether the drift shrinks at the method's order",
            revisit="m01, m06; maths-applied §1.6",
        ),
        learn.Question(
            prompt="A page must re-solve the corner as the reader drags a pivot point. Which approach, and which check?",
            options={
                "A precomputed table of sweeps, checked against Python": (
                    "A table fixes the geometry; a dragged pivot is a geometry the table never "
                    "saw. It is right for a fixed sweep, not for free numbers."
                ),
                "The generated kernel, checked by replay against the Python engine": (
                    "The kernel is topology-scoped, so any pivot position is a number written "
                    "into `g`; the conformance replay shows it computes the same map."
                ),
                "Calling a Python server on each drag": (
                    "The books are static and backend-free. A server adds what the kernel was "
                    "built to remove, and it is no more correct."
                ),
            },
            answer="The generated kernel, checked by replay against the Python engine",
            revisit="s08 §2–3",
        ),
    ]
    mixed_form = learn.quiz(mixed, label="Check choices")
    mo.vstack(
        [
            mo.md("## Mixed practice: which method, and why?\n\nEach item names a question from either track."),
            mixed_form,
        ]
    )
    return mixed, mixed_form


@app.cell
def _(learn, mixed, mixed_form):
    learn.feedback(mixed, mixed_form.value)


@app.cell
def _(learn, manifest, mo):
    _s = manifest["layout"]["sizes"]
    faded_a = learn.numeric(
        f"**Practice A (steps partly filled).** In the wishbone kernel the blocks run `q`, `g`, `t`, "
        f"`out`, `jac` with sizes {_s['q']}, {_s['g']}, {_s['t']}, {_s['out']}, … and `jac` is row-major "
        f"with {_s['q']} columns. The offset of `jac` is "
        f"{_s['q']} + {_s['g']} + {_s['t']} + {_s['out']} = ?; entry (row 2, column 5), counting from 0, "
        f"is at that offset $+ \\, 2 \\times {_s['q']} + 5$. Enter its index in `MEM`.",
        step=1,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, manifest):
    _s, _o = manifest["layout"]["sizes"], manifest["layout"]["offsets"]
    learn.check(
        faded_a.value,
        answer=_o["jac"] + 2 * _s["q"] + 5,
        tolerance=0.5,
        worked=f"Offset $= {_o['jac']}$; index $= {_o['jac']} + 2 \\times {_s['q']} + 5 = "
        f"{_o['jac'] + 2 * _s['q'] + 5}$. A page reads it as `mem[MEM.value / 8 + {_o['jac'] + 2 * _s['q'] + 5}]`.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** A derivation takes 30 s. Afterwards a symbolic Jacobian costs "
        "2 ms; without it, a forward-difference Jacobian costs 20 ms. After how many Jacobians has the "
        "derivation paid for itself?",
        step=1,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "Write the total time of each route as a function of the number of Jacobians $N$.",
                "Set $30 + 0.002N = 0.020N$ and solve for $N$.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn):
    learn.check(
        faded_b.value,
        answer=30 / (0.020 - 0.002),
        tolerance=5,
        worked="$30 = (0.020 - 0.002)N$, so $N = 30 / 0.018 \\approx 1667$ Jacobians: a few hundred "
        "Newton frames. A book's slider passes that in minutes, and every reader after the first "
        "pays nothing if the derivation happens at build time.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** A 1200 kg car with its centre of gravity 0.5 m high and a "
        "1.5 m track corners steadily at 0.5 g. Take $g = 9.81$ m/s². Enter the total lateral load "
        "transfer, in newtons.",
        step=1,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn):
    learn.check(
        faded_c.value,
        answer=1200 * 0.5 * 9.81 * 0.5 / 1.5,
        tolerance=5,
        worked="$\\Delta F_z = m a_y h / t = 1200 \\times 0.5 \\times 9.81 \\times 0.5 / 1.5 = 1962$ N, "
        "about 981 N per wheel with equal axle shares: a sixth of the car's weight moved from the "
        "inside to the outside.",
    )


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("s08"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, manifest, mo):
    _s, _o = manifest["layout"]["sizes"], manifest["layout"]["offsets"]
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s08"), final.value),
            learn.takeaways(
                [
                    "Derive once, symbolically; CSE turns the map into a straight-line program without changing it.",
                    "A kernel is topology-scoped: every number is free in one `f64` arena, a new joint is a re-emit.",
                    "Source is reproducible byte for byte; a binary is tested by behaviour against the reference.",
                    "Exact operations replay bit for bit; transcendental ones agree to a stated tolerance.",
                    "The derivation is the wall for bigger models; evaluation is the cheap side.",
                    "Road camber is body camber plus roll: the car adds what the corner cannot see.",
                    "Agreement between models is evidence about the mathematics; only measurement is evidence about the car.",
                ]
            ),
            learn.connection(
                "Pick one question you would want a full-vehicle model to answer. Which corner-model "
                "limit from Chapter 1 would its answer inherit, and what measurement would test it?"
            ),
            learn.answers(
                {
                    "Practice A": f"${_o['jac']} + 2 \\times {_s['q']} + 5 = {_o['jac'] + 2 * _s['q'] + 5}$.",
                    "Practice B": f"$N = 30 / 0.018 \\approx {30 / 0.018:.0f}$ Jacobians.",
                    "Practice C": f"$\\Delta F_z = {1200 * 0.5 * 9.81 * 0.5 / 1.5:.0f}$ N in total.",
                    "Mixed practice": "Monte Carlo with an equilibrium solve per sample; least squares then the "
                    "SVD; a time-step convergence study; the generated kernel with a replay check.",
                }
            ),
            learn.derivations(learn.bank.derived("s08")),
        ]
    )


if __name__ == "__main__":
    app.run()
