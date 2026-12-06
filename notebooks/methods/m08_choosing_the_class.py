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
    import scipy.linalg as sla
    from open_textbook import otkd
    from open_textbook.otkd.solvers.equilibrium import equilibrium
    from open_textbook.otkd.solvers.least_squares import least_squares
    from open_textbook.otkd.solvers.newton import newton
    from open_textbook.otkd.solvers.svd import diagnose
    from open_textbook.otkd.solvers.system import System

    import learn

    return (
        System,
        alt,
        diagnose,
        equilibrium,
        learn,
        least_squares,
        math,
        mo,
        newton,
        np,
        otkd,
        pl,
        sla,
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # M08 — Choosing the class: one suspension corner, five ways

            The class of a problem is not printed on the mechanism. It is a property of how the
            model was written down, and the method follows from the class. This notebook takes one
            suspension corner from `solvers/otkd` and poses it five ways: a square nonlinear system,
            an over-determined one, a rank-deficient one, a compliant one and a moving one. Then it
            reads the symptoms of a wrong solve, and the evidence that an answer is right.

            Book pages: *The class is a choice you make*, *The same corner, five ways*, *Saddle
            point*, *When it goes wrong* and *Knowing the answer is right* in
            `books/numerical-methods`. The solver numbers are otkd's own, run live and cached.
            """),
            learn.question(
                "The same corner, the same parts. What decides whether you solve it with Newton, "
                "least squares, a KKT system or a time stepper, and how do you know the answer is right?"
            ),
            learn.objectives(
                [
                    "classify a model from its rows, unknowns and rank, and name the solve that follows",
                    "find a redundant row with the SVD, and say why it is not a zero singular value",
                    "write a compliant joint as a KKT saddle point, and trade it against a penalty",
                    "say why a stiff tyre spring sets an explicit time step, and what replacing it "
                    "with a constraint buys",
                    "read a residual history as a diagnosis: linear, oscillating, stalled, singular",
                    "check an answer with a bound, a second method, a limit case and a conserved quantity",
                ],
                before="M01–M07: order, Newton, linear systems and the SVD, optimisation and KKT, "
                "eigenvalues and modes, equation classes and implicit steps, Monte Carlo.",
            ),
        ]
    )


@app.cell
def _(learn):
    first_q = learn.Question(
        prompt="Try first: the two-leg corner has 22 rows and 21 unknowns, and one row is redundant. "
        "Its Jacobian is a $22 \\times 21$ matrix. How many of its singular values are zero?",
        options={
            "One: the redundant row": (
                "A $22 \\times 21$ matrix has only $\\min(22, 21) = 21$ singular values, and with rank "
                "21 none is zero. The redundancy lives in the 22nd column of $U$, the left null space."
            ),
            "None": (
                "Rank 21 with 21 singular values leaves no zero. The spare row shows as a vector "
                "$u$ with $u^{\\mathsf T} J = 0$: a combination of rows, not a singular value."
            ),
            "Two: one for the spare row, one for the free motion": (
                "The free motion is closed by the driver row, so the right null space is empty too. "
                "Neither shows as a zero singular value of the full Jacobian."
            ),
        },
        answer="None",
        revisit="m08 §2",
    )
    first_pred = learn.predict(first_q)
    first_pred
    return first_pred, first_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("m08"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("m08"), warm.value)


@app.cell
def _(learn):
    DATA = learn.corner.DATA
    EXAMPLES = learn.corner.EXAMPLES
    read_payload = learn.corner.read_payload
    return DATA, EXAMPLES, read_payload


@app.cell
def _(System, diagnose, least_squares, newton, np, otkd):
    def residuals(steps):
        return [float(np.max(np.abs(r))) for _, r in steps]

    def frame(path, drive):
        report = otkd.check(otkd.load(path))
        problem = report.problem
        system = System(problem, problem.numbers(), problem.theta_for({"lca-drive": drive}))
        return report, problem, system

    def counts(report):
        return {
            "n": report.problem.n,
            "rows": len(report.rows),
            "rank": report.rank,
            "redundancy": report.redundancy,
            "mobility": report.mobility,
            "actuators": report.actuators,
        }

    def square_case(path, drive):
        report, problem, system = frame(path, drive)
        q, _, steps = newton(system, problem.q0())
        points = {k: list(v) for k, v in report.model.geometry.points.items()}
        cond = float(np.linalg.cond(system.jacobian(q)))
        return counts(report) | {"newton": residuals(steps), "cond": cond, "points": points}

    def redundant_case(path, drive, drop):
        report, problem, system = frame(path, drive)
        q, nfev, steps, cost = least_squares(system, problem.q0())
        found = diagnose(system, q)
        q_sq, _, _ = newton(System(problem, system.g, system.theta, drop=(drop,)), problem.q0())
        return counts(report) | {
            "lsq": residuals(steps), "cost": cost, "nfev": nfev, "rank_all": found.rank,
            "singular": found.singular_values, "null": found.null_space[:, 0],
            "dependent": list(found.dependent_rows), "condition": found.condition,
            "jacobian": system.jacobian(q), "names": [problem.rows[i].name for i in system.rows],
            "agree": float(np.max(np.abs(q_sq - q))),
        }

    return frame, redundant_case, square_case


@app.cell
def _(System, equilibrium, frame, np, otkd):
    def load_case(problem, study):
        sites = problem.topology.sites
        origin = [sites[load.site].origin for load in study.loads]
        return [
            (problem.resolved.point_body[o], o, np.asarray(load.force, dtype=float))
            for o, load in zip(origin, study.loads)
        ]

    def compliant_case(path, compliances):
        report, problem, system = frame(path, 0.0)
        q0, loads = problem.q0(), load_case(problem, report.model.study)
        spring = problem.row_index["tie-rod.length"]
        index = problem.number_names.index("compliance.tie-rod.length")
        ladder = []
        for c in compliances:
            g = system.g.copy()
            g[index] = c
            q, _, _ = equilibrium(System(problem, g, system.theta), q0, loads)
            ladder.append((c, float(problem.evaluate(q, g, system.theta)[spring])))
        a = problem.jacobian(q0, system.g, system.theta)[spring]
        forces = [list(force) for _, _, force in loads]
        return {"B": system.jacobian(q0), "a": a, "c": float(system.g[index]), "ladder": ladder, "loads": forces}

    def masses(path):
        bodies = otkd.load(path).geometry.dynamics.bodies
        return {name: float(body.mass) for name, body in bodies.items()}

    return compliant_case, masses


@app.cell
def _(EXAMPLES, compliant_case, masses, mo, redundant_case, square_case):
    with mo.persistent_cache(name="m08_otkd"):
        square = square_case(EXAMPLES / "double-wishbone", 0.1)
        two_leg = redundant_case(EXAMPLES / "double-wishbone-two-leg", 0.1, "uca-front.ty")
        compliant = compliant_case(EXAMPLES / "double-wishbone-compliant", [1e-5, 1e-6, 1e-7, 1e-8, 1e-9])
        car_mass = masses(EXAMPLES / "quarter-car")
    return car_mass, compliant, square, two_leg


@app.cell
def _(DATA, read_payload):
    rigid_payload = read_payload(DATA / "otkd" / "models" / "double-wishbone" / "out.js")
    bushed_payload = read_payload(DATA / "otkd" / "models" / "double-wishbone-ubj" / "out.js")
    bounce_payload = read_payload(DATA / "quarter-car" / "trajectory.js")
    return bounce_payload, bushed_payload, rigid_payload


@app.cell
def _(np):
    def circles(p, centres, radii):
        return np.array([np.sum((p - c) ** 2) - r**2 for c, r in zip(centres, radii)])

    def circles_jacobian(p, centres):
        return np.array([2 * (p - c) for c in centres])

    def newton_path(start, centres, radii, jac=None, steps=12):
        p, out = np.array(start, dtype=float), []
        for _ in range(steps):
            r = circles(p, centres, radii)
            out.append(float(np.max(np.abs(r))))
            used = jac(p, np.array(start)) if jac else circles_jacobian(p, centres)
            p = p - np.linalg.lstsq(used, r, rcond=None)[0]
        return p, out

    return circles_jacobian, newton_path


@app.cell
def _(learn, mo, square):
    plane_start = mo.ui.slider(0.0, 0.8, value=0.6, step=0.02, label="starting height of the guess, z0 (m)")
    _s = square
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Where is the wheel: a square system, and Newton
            """),
            learn.setting(
                r"Given the corner's rows $r(\cdot\,; \theta) : \mathbb{R}^n \to \mathbb{R}^m$ at a "
                r"driver angle $\theta$, find the pose $q \in \mathbb{R}^n$ with $r(q; \theta) = 0$. "
                r"In the plane, given two circles, find the upper ball joint $p \in \mathbb{R}^2$ "
                r"with $F(p) = 0$, and say which of its roots Newton returns from $p_0$.",
                (r"q", r"\mathbb{R}^n", "the unknowns: seven pose coordinates per moving body, a position (m) and a unit quaternion"),
                (r"n,\ m", r"\mathbb{N}", "the numbers of unknowns and rows, as otkd's `check` reports them"),
                (r"\theta", r"\mathbb{R}", "the driver: the lower arm's angle (rad), 0.1 here"),
                (r"r", r"\mathbb{R}^n \to \mathbb{R}^m", "the rows: joint constraints, one driver row and one norm per quaternion"),
                (r"J", r"\mathbb{R}^{m \times n}", "the Jacobian $\\partial r/\\partial q$"),
                (r"\text{mobility},\ \text{redundancy}", r"\mathbb{N}", "$n$ minus the rank of the constraint rows; rows minus rank"),
                (r"q_k,\ \Delta q", r"\mathbb{R}^n", "Newton's iterates and step, $J(q_k)\\,\\Delta q = -r(q_k)$"),
                (r"e_k", r"[0, \infty)", "the error $\\lVert q_k - q^* \\rVert$ at a root $q^*$"),
                (r"p = (x, z)", r"\mathbb{R}^2", "the upper ball joint in front view (m)"),
                (r"c_1,\ c_2", r"\mathbb{R}^2", "the circles' centres: the upper arm's hinge axis and the lower ball joint (m)"),
                (r"\rho_1,\ \rho_2", r"(0, \infty)", "their radii (m): the upper arm, and the upright between the ball joints"),
                (r"F", r"\mathbb{R}^2 \to \mathbb{R}^2", "the two rules $F_i(p) = \\lVert p - c_i \\rVert^2 - \\rho_i^2$ (m²)"),
                (r"p_0", r"\mathbb{R}^2", "the starting guess $(0.55, z_0)$, with $z_0$ on the slider"),
                connects=r"Fixing the driver angle $\theta$ defines the 3-D residual map $r(\cdot\,; \theta) : \mathbb{R}^n \to \mathbb{R}^m$, whose Jacobian $J = \partial r/\partial q$ determines $\text{mobility}$ and $\text{redundancy}$. When $m = n$ and $J$ has full rank, Newton linearises $r(q_k + \Delta q) \approx 0$ into $J(q_k)\,\Delta q = -r(q_k)$ to reduce the error $e_k = \lVert q_k - q^* \rVert$. In the 2-D front-view slice, the same iteration maps the upper ball joint $p = (x, z)$ through the two circle equations $F(p) = 0$ set by centres $c_1, c_2$ and radii $\rho_1, \rho_2$, starting from $p_0$.",
                notes={
                    r"$q$ and the quaternion norms": (
                        r"Each moving body carries $7$ coordinates: $3$ for position (m) and $4$ for a unit "
                        r"quaternion describing orientation. Because a quaternion has one extra component, "
                        r"$r$ includes one unit-norm row per moving body alongside the joint rows and the "
                        r"driver row."
                    ),
                    r"$\text{mobility}$ versus $\text{redundancy}$": (
                        r"$\text{mobility}$ is $n$ minus the rank of the constraint rows alone (the free "
                        r"motions before the driver acts). $\text{redundancy}$ is total rows minus the rank "
                        r"of all rows (spare equations); zero redundancy with $m = n$ makes the system square."
                    ),
                    r"$r$ (3-D) versus $F$ (2-D)": (
                        r"$r : \mathbb{R}^n \to \mathbb{R}^m$ is otkd's full 3-D corner system at angle "
                        r"$\theta$, whereas $F : \mathbb{R}^2 \to \mathbb{R}^2$ isolates the upper ball joint "
                        r"$p = (x, z)$ as the intersection of two circles in front view. Writing "
                        r"$F_i(p) = \lVert p - c_i \rVert^2 - \rho_i^2$ avoids square roots and gives "
                        r"residual units of $\text{m}^2$."
                    ),
                    r"$p_0$ and multiple roots": (
                        r"Two intersecting circles generically meet at two distinct points, both solving "
                        r"$F(p) = 0$ to round-off. Which assembly Newton reaches depends on the starting "
                        r"guess $p_0 = (0.55, z_0)$, not on the size of the residual."
                    ),
                },
            ),
            mo.md(rf"""
            Fix the lower arm's angle. The upper ball joint must then sit on a circle about the
            upper arm's hinge, and at a fixed distance from the lower ball joint. Two rules, two
            unknowns: a root problem. otkd writes the same corner in three dimensions: seven pose
            coordinates per moving body (a position and a unit quaternion), so $n = {_s["n"]}$
            unknowns, and {_s["rows"]} rows (the joints, one driver row that sets the arm angle, and
            three quaternion norms). Its `check` reports:

            | unknowns | rows | rank of the constraint rows | mobility $n - \text{{rank}}$ | actuators | redundancy |
            |---|---|---|---|---|---|
            | {_s["n"]} | {_s["rows"]} | {_s["rank"]} | {_s["mobility"]} | {_s["actuators"]} | {_s["redundancy"]} |

            The constraint rows leave one free motion, the actuator's driver row closes it, and no
            row is spare. Rows equal rank equal $n$: **square**, so otkd calls Newton. That choice is
            made from the rank of the symbolic Jacobian, never from a flag.

            Newton replaces $r(q + \Delta q) = 0$ by its linearisation $r(q) + J\,\Delta q = 0$ and
            solves $J\,\Delta q = -r$. Near a simple root the error obeys
            $e_{{k+1}} \approx C e_k^2$, so the number of correct digits roughly doubles each step.

            **Two circles meet twice.** In the plane, the upper ball joint is the intersection of
            those two circles, with centres and radii taken from otkd's design geometry. Both
            intersections are real assemblies of the same parts. Move the starting guess and watch
            which one Newton returns.
            """),
            plane_start,
        ]
    )
    return (plane_start,)


@app.cell
def _(mo, newton_path, np, plane_start, square):
    _pts = {k: np.array([v[0], v[2]]) for k, v in square["points"].items()}
    plane_c1 = (_pts["ucaf"] + _pts["ucar"]) / 2
    plane_c2 = _pts["lbj"]
    plane_r = [float(np.linalg.norm(_pts["ubj"] - plane_c1)), float(np.linalg.norm(_pts["ubj"] - plane_c2))]
    _end, _hist = newton_path([0.55, plane_start.value], [plane_c1, plane_c2], plane_r)
    _design = bool(np.linalg.norm(_end - _pts["ubj"]) < 1e-9)
    _steps = sum(1 for r in _hist if r > 1e-14)
    mo.md(
        rf"""
        Hinge centre $({plane_c1[0]:.3f}, {plane_c1[1]:.3f})$, radius {plane_r[0]:.4f} m; lower ball
        joint $({plane_c2[0]:.3f}, {plane_c2[1]:.3f})$, radius {plane_r[1]:.4f} m. From
        $(0.55, {plane_start.value:.2f})$ Newton reaches $({_end[0]:.4f}, {_end[1]:.4f})$ in
        {_steps} steps: **{"the design assembly" if _design else "the other assembly"}**. The
        residual at either answer is at round-off, so the residual cannot tell you which one you
        have; only the pose, compared with the last frame, can.
        """
    )
    return plane_c1, plane_c2, plane_r


@app.cell
def _(alt, learn, math, mo, newton, pl, square):
    _r = square["newton"]
    _digits = [-math.log10(x) for x in _r]
    _table = pl.DataFrame(
        {
            "step": list(range(len(_r))),
            "residual": _r,
            "correct digits": _digits,
            "ratio to previous": [None] + [b / a for a, b in zip(_digits, _digits[1:])],
        }
    )
    _shown = [
        {"step": row["step"], "residual": f"{row['residual']:.2e}", "correct digits": f"{row['correct digits']:.1f}",
         "ratio to previous": "" if row["ratio to previous"] is None else f"{row['ratio to previous']:.2f}"}
        for row in _table.to_dicts()
    ]
    _chart = (
        alt.Chart(_table)
        .mark_line(point=True)
        .encode(
            x=alt.X("step:Q", title="Newton step", axis=alt.Axis(tickMinStep=1, format="d")),
            y=alt.Y("residual:Q", scale=alt.Scale(type="log"), title="max |r|"),
        )
    )
    mo.vstack(
        [
            mo.md(
                "**The corner itself.** otkd's Newton, driven from the design pose to a lower-arm "
                "angle of 0.1 rad. Correct digits are $-\\log_{10}$ of the residual; their ratio "
                "step to step tends to the order. The last step is capped by round-off."
            ),
            learn.style(_chart, height=220),
            mo.ui.table(_shown, selection=None),
            mo.md(f"Condition number of $J$ at the answer: {square['cond']:.1f}."),
            learn.source(newton),
        ]
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m08", 1))


@app.cell
def _(learn, mo, two_leg):
    drop_row = mo.ui.dropdown(two_leg["names"], value="uca-front.ty", label="drop this row")
    _t = two_leg
    mo.vstack(
        [
            mo.md(r"""
            ## 2. A spare row: least squares, and the SVD that names it
            """),
            learn.setting(
                r"Given the two-leg corner's rows $r : \mathbb{R}^n \to \mathbb{R}^m$ with $m > n$, "
                r"find $q \in \mathbb{R}^n$ minimising $\phi(q) = \tfrac12 \lVert r(q) \rVert^2$, and "
                r"find which rows are dependent: the vectors $u \in \mathbb{R}^m$ with "
                r"$u^{\mathsf T} J = 0$.",
                (r"q", r"\mathbb{R}^n", "the unknowns, as in §1: a position (m) and a unit quaternion per moving body"),
                (r"n,\ m", r"\mathbb{N}", "the numbers of unknowns and rows"),
                (r"r", r"\mathbb{R}^n \to \mathbb{R}^m", "§1's rows, with the upper hinge replaced by a front and a rear ball joint"),
                (r"\phi", r"\mathbb{R}^n \to [0, \infty)", "the least-squares cost"),
                (r"J", r"\mathbb{R}^{m \times n}", "the Jacobian $\\partial r/\\partial q$ at the answer"),
                (r"\Delta q", r"\mathbb{R}^n", "the Gauss–Newton step, $J^{\\mathsf T} J\\,\\Delta q = -J^{\\mathsf T} r$"),
                (r"U,\ \Sigma,\ V", r"\mathbb{R}^{m \times m},\ \mathbb{R}^{m \times n},\ \mathbb{R}^{n \times n}", "the SVD $J = U \\Sigma V^{\\mathsf T}$: $U$, $V$ orthogonal, $\\Sigma$ diagonal with the singular values $\\sigma_i \\ge 0$"),
                (r"\ker J", r"\subseteq \mathbb{R}^n", "the right null space: motions the rows allow"),
                (r"u \in \ker J^{\mathsf T}", r"\subseteq \mathbb{R}^m", "the left null space: weights under which a sum of rows vanishes identically"),
                (r"\text{redundancy}", r"\mathbb{N}", "rows minus the rank of all rows"),
                (r"J_{-i}", r"\mathbb{R}^{(m-1) \times n}", "$J$ with row $i$ dropped (the dropdown)"),
                connects=r"Replacing the upper hinge with two ball joints adds rows so $m > n$; instead of solving $r(q) = 0$ directly, least squares minimises the scalar cost $\phi(q) = \tfrac12\lVert r(q)\rVert^2$ with Gauss–Newton steps $\Delta q$ built from $J = \partial r/\partial q$. At the solution, the SVD $J = U\Sigma V^{\mathsf T}$ separates $\ker J$ (allowed motions in $\mathbb{R}^n$) from $\ker J^{\mathsf T}$ (row dependencies in $\mathbb{R}^m$, counted by $\text{redundancy}$). Deleting row $i$ forms $J_{-i}$ so you can test which single row can be dropped without losing rank.",
                notes={
                    r"$\phi$ and the Gauss–Newton step $\Delta q$": (
                        r"Minimising $\phi(q) = \tfrac12\lVert r(q)\rVert^2$ turns an over-determined system "
                        r"into an unconstrained optimisation problem. Linearising "
                        r"$r(q + \Delta q) \approx r(q) + J\,\Delta q$ yields the normal equations "
                        r"$J^{\mathsf T} J\,\Delta q = -J^{\mathsf T} r$, which remain $n \times n$ even "
                        r"though $J$ is $m \times n$."
                    ),
                    r"$U$, $\Sigma$ and $V$": (
                        r"In the full SVD $J = U\Sigma V^{\mathsf T}$, $U \in \mathbb{R}^{m \times m}$ and "
                        r"$V \in \mathbb{R}^{n \times n}$ are orthogonal, while $\Sigma \in \mathbb{R}^{m \times n}$ "
                        r"is rectangular with the non-negative singular values $\sigma_i$ on its main "
                        r"diagonal. Columns of $V$ span the pose space $\mathbb{R}^n$, and columns of $U$ "
                        r"span the row space $\mathbb{R}^m$."
                    ),
                    r"$\ker J$ versus $\ker J^{\mathsf T}$": (
                        r"A vector $v \in \ker J \subseteq \mathbb{R}^n$ satisfies $J v = 0$ and represents "
                        r"an infinitesimal motion permitted by all rows (the right null space). A vector "
                        r"$u \in \ker J^{\mathsf T} \subseteq \mathbb{R}^m$ satisfies $u^{\mathsf T} J = 0$ "
                        r"and gives weights for a linear combination of rows that vanishes identically (the "
                        r"left null space)."
                    ),
                    r"$J_{-i}$": (
                        r"$J_{-i} \in \mathbb{R}^{(m-1) \times n}$ is $J$ with row $i$ removed. Checking the "
                        r"rank of $J_{-i}$ across candidate rows distinguishes a redundant row from an "
                        r"independent constraint."
                    ),
                },
            ),
            mo.md(rf"""
            Replace the upper arm's hinge by two ball joints, a front leg and a rear leg. A body
            held at two points can still turn about the line through them, so the second leg adds
            rows but no new restriction: {_t["rows"]} rows, $n = {_t["n"]}$ unknowns. All rows
            together have rank {_t["rank_all"]}, so redundancy is
            {_t["rows"]} − {_t["rank_all"]} = {_t["rows"] - _t["rank_all"]}; the constraint rows have
            rank {_t["rank"]}, so the mobility is still {_t["mobility"]}. Rows exceed rank, and rank
            equals $n$: **redundant**, so otkd calls least squares and then diagnoses.

            **Least squares** minimises $\tfrac12\|r(q)\|^2$. Its Gauss–Newton step solves
            $J\,\Delta q \approx -r$ in the least-squares sense, $J^{{\mathsf T}} J\,\Delta q = -J^{{\mathsf T}} r$.
            Because the spare row agrees with the others, the minimum is an exact solution: the
            residual history is {", ".join(f"{x:.1e}" for x in _t["lsq"][:5])}, the same digits as
            Newton in §1. The final cost is {_t["cost"]:.1e}. That says the rows are consistent, not
            that the answer is right.

            **The SVD** writes $J = U \Sigma V^{{\mathsf T}}$. Columns of $V$ with $\sigma = 0$ are
            motions the rows allow (the right null space). Columns of $U$ beyond the rank satisfy
            $u^{{\mathsf T}} J = 0$: a weighted sum of rows that vanishes identically, which is what a
            dependence among rows *is* (the left null space). Your prediction at the top is answered
            here.
            """),
        ]
    )
    return (drop_row,)


@app.cell
def _(alt, first_pred, first_q, learn, mo, np, pl, two_leg):
    _s = np.asarray(two_leg["singular"])
    _sv = pl.DataFrame({"index": list(range(1, len(_s) + 1)), "singular value": _s})
    _w = np.asarray(two_leg["null"])
    _bars = pl.DataFrame({"row": two_leg["names"], "weight": _w}).filter(pl.col("weight").abs() > 1e-10)
    _left = alt.Chart(_sv).mark_point(filled=True).encode(
        x=alt.X("index:Q", title="singular value number"),
        y=alt.Y("singular value:Q", scale=alt.Scale(type="log"), title="σ"),
    )
    _right = alt.Chart(_bars).mark_bar().encode(
        x=alt.X("weight:Q", title="weight in the left null vector"), y=alt.Y("row:N", sort=None, title=None)
    )
    learn.reveal(
        first_q,
        first_pred.value,
        mo.vstack(
            [
                mo.hstack([learn.style(_left, width=260, height=220), learn.style(_right, width=220, height=220)]),
                mo.md(
                    f"{len(_s)} singular values, the smallest {_s.min():.3f}: none is zero, and the "
                    f"condition number is {two_leg['condition']:.1f}. The redundancy is the one left "
                    f"null vector, supported on {', '.join(f'`{r}`' for r in two_leg['dependent'])}. "
                    "Between them, the two legs' $y$ and $z$ rows and the upper arm's quaternion norm "
                    "say one thing twice: the arm is held at two points on its own axis."
                ),
            ]
        ),
    )


@app.cell
def _(drop_row, learn, mo, np, two_leg):
    _J = np.asarray(two_leg["jacobian"])
    _keep = [i for i, name in enumerate(two_leg["names"]) if name != drop_row.value]
    _s = np.linalg.svd(_J[_keep], compute_uv=False)
    _rank = int((_s > 1e-10 * _s[0]).sum())
    _verdict = (
        "square again: Newton, and the same answer"
        if _rank == two_leg["n"]
        else "under-determined: you removed a constraint, not a redundancy, and otkd refuses it"
    )
    mo.vstack(
        [
            mo.md("**Which row is the spare one?** Drop one row and look at what is left."),
            drop_row,
            mo.md(
                f"Without `{drop_row.value}`: rank {_rank} of $n = {two_leg['n']}$, condition "
                f"{(_s[0] / _s[_rank - 1]):.1f}. **{_verdict}.** otkd's `study-square.yaml` drops "
                f"`uca-front.ty`, and Newton on that square system matches least squares to "
                f"{two_leg['agree']:.1e} in every pose coordinate."
            ),
            learn.watch_out(
                "Looking for the redundant row among the singular values of the full Jacobian.",
                "A tall $m \\times n$ matrix has only $n$ singular values. With rank $n$ none is zero, "
                "however many rows are spare; the redundancy is $m - \\text{rank}$ and lives in the "
                "left null space. A zero singular value of the *square* system is a different fault: "
                "a lost constraint or a toggle.",
                "redundancy $=$ rows $-$ rank; read which rows from the left null vectors, then drop "
                "one and confirm the rank stays $n$.",
            ),
        ]
    )


@app.cell
def _(diagnose, learn):
    learn.source(diagnose, note="otkd's diagnosis: one SVD, one tolerance for the rank and for naming rows.")


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m08", 2))


@app.cell
def _(compliant, learn, mo, np):
    _K = np.array([[1.0, 1.0], [1.0, 0.0]])
    toy_kkt = np.linalg.solve(_K, [2.0, 1.0])
    _down, _side = compliant["loads"][0][2], compliant["loads"][1][0]
    mo.vstack(
        [
            mo.md(r"""
            ## 3. A compliant joint: constrained minimisation and the KKT saddle point
            """),
            learn.setting(
                r"Given the tie rod's compliance $c > 0$ and the loads $F$, find the pose "
                r"$q \in \mathbb{R}^n$ minimising the energy $\Pi(q)$ subject to the rigid rows "
                r"$\Phi(q) = 0$; equivalently, find $(q, \lambda) \in \mathbb{R}^n \times \mathbb{R}^m$ "
                r"with $\nabla \Pi(q) + B^{\mathsf T} \lambda = 0$ and $\Phi(q) = 0$.",
                (r"q", r"\mathbb{R}^n", "the unknowns: a position (m) and a unit quaternion per moving body"),
                (r"\Phi", r"\mathbb{R}^n \to \mathbb{R}^m", "the rigid rows: joints, quaternion norms and the driver"),
                (r"g", r"\mathbb{R}^n \to \mathbb{R}", "the tie rod's extension (m)"),
                (r"c", r"(0, \infty)", "its compliance (m/N); the stiffness is $1/c$"),
                (r"F,\ x(q)", r"\mathbb{R}^3 \text{ per load}", "the loads (N) and the positions of the points they act at (m); $F \\cdot x$ is their work (J)"),
                (r"\Pi", r"\mathbb{R}^n \to \mathbb{R}", "the energy $g^2/(2c) - F \\cdot x$ (J)"),
                (r"\lambda", r"\mathbb{R}^m", "the multipliers: the reaction in each rigid row"),
                (r"L", r"\mathbb{R}^n \times \mathbb{R}^m \to \mathbb{R}", "the Lagrangian $\\Pi + \\lambda^{\\mathsf T} \\Phi$"),
                (r"H", r"\mathbb{R}^{n \times n}", "the Hessian $\\nabla_q^2 L$"),
                (r"B", r"\mathbb{R}^{m \times n}", "the rigid rows' Jacobian $\\Phi_q$"),
                (r"a", r"\mathbb{R}^n", "the tie-rod row $\\nabla g$"),
                (r"z", r"\ker B \subseteq \mathbb{R}^n", "a unit vector along the free motion"),
                (r"K", r"\mathbb{R}^{(n+m) \times (n+m)}", "the KKT matrix, the Newton matrix of the stationarity equations"),
                (r"k", r"(0, \infty)", "the penalty stiffness that replaces the multipliers (the slider)"),
                (r"k_{\text{bush}}", r"(0, \infty)", "the stiffness of each bush component at the upper ball joint, swept in otkd's `double-wishbone-ubj` payload (MN/m)"),
                (r"\kappa", r"[1, \infty)", "a condition number"),
                (r"x,\ \lambda", r"\mathbb{R}", "in the book's smallest case only: minimise $\\tfrac12 x^2 - 2x$ subject to $x = 1$"),
                connects=r"Turning the tie rod into a spring of compliance $c$ combines its extension $g(q)$ and the external work $F \cdot x(q)$ into the potential energy $\Pi(q) = g(q)^2/(2c) - F \cdot x(q)$ (J), minimised subject to the rigid rows $\Phi(q) = 0$. Pairing $\Pi$ with multipliers $\lambda$ in the Lagrangian $L = \Pi + \lambda^{\mathsf T}\Phi$ gives stationarity equations whose Newton matrix is the KKT matrix $K$, assembled from $H = \nabla_q^2 L$ and $B = \Phi_q$ (with tie-rod gradient $a = \nabla g$ and free-motion vector $z \in \ker B$). Replacing $\lambda$ by a penalty stiffness $k$ (or physical bush stiffness $k_{\text{bush}}$) gives an unconstrained formulation whose condition number $\kappa$ can be compared against $K$.",
                notes={
                    r"$c$ versus $k$ and $k_{\text{bush}}$": (
                        r"Compliance $c$ has units $\text{m/N}$, the reciprocal of stiffness $1/c$ "
                        r"($\text{N/m}$), and belongs to the physical tie-rod spring. By contrast, $k$ is a "
                        r"numerical penalty stiffness placed on the rigid rows $\Phi$, while $k_{\text{bush}}$ "
                        r"($\text{MN/m}$) is the physical bush stiffness swept in otkd's `double-wishbone-ubj` "
                        r"payload."
                    ),
                    r"$\lambda$ and its sign": (
                        r"Each entry of $\lambda \in \mathbb{R}^m$ is the Lagrange multiplier enforcing one "
                        r"row of $\Phi(q) = 0$, carrying units of generalised reaction force (energy per unit "
                        r"of that constraint row). Note that otkd's solver uses the opposite sign convention "
                        r"for $\lambda$ from $L = \Pi + \lambda^{\mathsf T}\Phi$."
                    ),
                    r"$H$, $B$, $a$ and $z$": (
                        r"$B = \Phi_q \in \mathbb{R}^{m \times n}$ linearises the rigid rows, while "
                        r"$a = \nabla g \in \mathbb{R}^n$ is the tie-rod gradient (giving $a a^{\mathsf T}/c$ "
                        r"as the Gauss–Newton part of $H$). A unit vector $z \in \ker B$ satisfies $B z = 0$, "
                        r"pointing along the single free motion left by the rigid rows."
                    ),
                    r"$K$ and $\kappa$": (
                        r"$K \in \mathbb{R}^{(n+m) \times (n+m)}$ packs $H$, $B$, $B^{\mathsf T}$ and an "
                        r"$m \times m$ zero block into the Newton matrix for $(q, \lambda)$. The condition "
                        r"number $\kappa \ge 1$ tracks linear-solve sensitivity, allowing a direct comparison "
                        r"between $K$ and the penalised Hessian $H + k B^{\mathsf T} B$."
                    ),
                    r"$(x, \lambda)$ in the scalar example": (
                        r"In the book's smallest case only, $x \in \mathbb{R}$ is a single scalar unknown "
                        r"(not a 3-D load application point $x(q) \in \mathbb{R}^3$) and $\lambda \in \mathbb{R}$ "
                        r"is the single multiplier enforcing $x = 1$."
                    ),
                },
            ),
            mo.md(rf"""
    Make the tie rod's length a spring of compliance $c = 10^{{{round(np.log10(compliant["c"]))}}}$
    m/N and load the wheel centre with {_down:.0f} N in $z$ and {_side:.0f} N in $x$ (the study
    file's loads). Now nothing
    prescribes the free motion; the energy does. The equilibrium minimises

    $$
    \Pi(q) = \frac{{g(q)^2}}{{2c}} - F \cdot x(q) \quad \text{{subject to}} \quad \Phi(q) = 0,
    $$

    where $g$ is the tie rod's extension and $\Phi$ the {compliant["B"].shape[0]} rigid rows (16
    joint rows, 3 norms, the driver). With $L = \Pi + \lambda^{{\mathsf T}}\Phi$, stationarity is
    $\nabla\Pi + \Phi_q^{{\mathsf T}}\lambda = 0$ and $\Phi = 0$; its Newton matrix is the **KKT**
    matrix

    $$
    K = \begin{{bmatrix}} H & B^{{\mathsf T}} \\ B & 0 \end{{bmatrix}},
    \qquad H = \nabla^2 L, \quad B = \Phi_q .
    $$

    $\lambda$ is the reaction in every rigid row: the force comes out as part of the answer (otkd
    uses the opposite sign for $\lambda$). The book's smallest case: minimise
    $\tfrac12 x^2 - 2x$ subject to $x = 1$ gives $K = \begin{{bmatrix}} 1 & 1 \\ 1 & 0 \end{{bmatrix}}$,
    solved by $x = {toy_kkt[0]:.0f}$, $\lambda = {toy_kkt[1]:.0f}$.
    """),
        ]
    )
    return


@app.cell
def _(learn):
    inertia_q = learn.Question(
        prompt="The compliant corner's KKT matrix is $41 \\times 41$: 21 unknowns and 20 rigid rows. "
        "How many of its eigenvalues are negative?",
        options={
            "20, one per rigid row": (
                "With $B$ of full row rank and $H$ positive on the null space of $B$, the inertia is "
                "$(n, m, 0) = (21, 20, 0)$. Each constraint contributes one negative direction."
            ),
            "None: it comes from minimising an energy": (
                "The energy's Hessian $H$ is positive where it matters, but the zero block makes the "
                "whole matrix indefinite. Minimising with constraints is a saddle in $(q, \\lambda)$."
            ),
            "1, for the one free motion": (
                "The free motion is the one direction where $H$ must be positive. The negative "
                "eigenvalues come from the constraints, one each."
            ),
        },
        answer="20, one per rigid row",
        revisit="m08 §3",
    )
    inertia_pred = learn.predict(inertia_q)
    inertia_pred
    return inertia_pred, inertia_q


@app.cell
def _(compliant, inertia_pred, inertia_q, learn, mo, np):
    _B, _a, _c = np.asarray(compliant["B"]), np.asarray(compliant["a"]), compliant["c"]
    kkt_H = np.outer(_a, _a) / _c
    kkt_K = np.block([[kkt_H, _B.T], [_B, np.zeros((_B.shape[0], _B.shape[0]))]])
    _e = np.linalg.eigvalsh(kkt_K)
    _tol = 1e-9 * np.abs(_e).max()
    _null = np.linalg.svd(_B)[2][-1]
    _toy = np.linalg.eigvalsh(np.array([[1.0, 1.0], [1.0, 0.0]]))
    learn.reveal(
        inertia_q,
        inertia_pred.value,
        mo.md(
            f"The book's smallest case first: its $K$ has eigenvalues {_toy[0]:.3f} and "
            f"{_toy[1]:.3f}, one of each sign. The solution is a minimum in $x$ and a maximum in "
            "$\\lambda$, a **saddle point**.\n\n"
            f"Built from otkd's Jacobian at the design pose, with $H = a a^{{\\mathsf T}}/c$ (the "
            f"Gauss–Newton part of the spring's Hessian; $a$ is the tie-rod row): "
            f"**{int((_e > _tol).sum())} positive, {int((_e < -_tol).sum())} negative, "
            f"{int((np.abs(_e) <= _tol).sum())} zero**. $H$ alone has rank 1, yet $K$ is "
            f"nonsingular, because $H$ is positive on the one free motion: "
            f"$z^{{\\mathsf T}} H z$ is {(_null @ kkt_H @ _null):.3g} for the unit null vector $z$ of $B$. "
            "Cholesky and conjugate gradients need positive definiteness, so the solve is a "
            "symmetric indefinite factorisation, MINRES, or (in otkd) least squares on the KKT residual."
        ),
    )
    return kkt_H, kkt_K


@app.cell
def _(mo):
    penalty_k = mo.ui.slider(4, 12, value=8, step=0.5, label="log10 k, the penalty stiffness on the rigid rows")
    mo.vstack(
        [
            mo.md(r"""
            **The other way to write it.** Drop the multipliers and replace every rigid row by a
            stiff spring: minimise $\Pi(q) + \tfrac{k}{2}\|\Phi(q)\|^2$ with no constraint at all. The
            Hessian becomes $H + k B^{\mathsf T} B$: symmetric, positive definite, Cholesky-ready.
            The price is in two places. The rows are now met only to about force $/\,k$, and,
            once $k$ is above the spring's own $1/c$, the stiff directions grow with $k$ while the
            free motion does not, so the condition number grows like $k$. Move $k$.
            """),
            penalty_k,
        ]
    )
    return (penalty_k,)


@app.cell
def _(alt, compliant, kkt_H, kkt_K, learn, mo, np, penalty_k, pl):
    _B = np.asarray(compliant["B"])
    _ks = 10.0 ** np.arange(4, 12.01, 0.5)
    _cond = [float(np.linalg.cond(kkt_H + k * _B.T @ _B)) for k in _ks]
    _curve = pl.DataFrame({"k": _ks, "condition": _cond})
    _now = pl.DataFrame({"k": [10.0**penalty_k.value]})
    _chart = alt.Chart(_curve).mark_line(point=True).encode(
        x=alt.X("k:Q", scale=alt.Scale(type="log"), title="penalty stiffness k"),
        y=alt.Y("condition:Q", scale=alt.Scale(type="log"), title="cond(H + k BᵀB)"),
    ) + alt.Chart(_now).mark_rule(strokeDash=[4, 4]).encode(x="k:Q")
    _here = float(np.linalg.cond(kkt_H + 10.0**penalty_k.value * _B.T @ _B))
    _kkt = float(np.linalg.cond(kkt_K))
    _cross = next((k for k, c in zip(_ks, _cond) if k > 1 / compliant["c"] and c > _kkt), None)
    mo.vstack(
        [
            learn.style(_chart, height=220),
            mo.md(
                f"At $k = 10^{{{penalty_k.value:g}}}$ the penalised Hessian's condition number is "
                f"{_here:.2e}. The KKT matrix's is {_kkt:.2e} at every $k$, because it has no $k$. "
                "That number is not small: it mixes the spring's $1/c$ with rows of order 1, and "
                "scaling the blocks would bring it down. What matters is that it does not grow, "
                f"while the penalty's passes it near $k = 10^{{{round(np.log10(_cross))}}}$ and keeps climbing. Below "
                "$1/c$ the penalty is not yet the rigid model at all: the curve's left arm is the "
                "rigid rows being softer than the spring."
            ),
        ]
    )


@app.cell
def _(bushed_payload, mo):
    _rest = [f for f in bushed_payload["sweep"]["frames"] if f["theta"] == 0.0]
    _d = [abs(f["camber"]) for f in _rest]
    _ladder = [
        {"bush stiffness (MN/m)": f"{1e-6 / f['axis'][0]:g}", "|camber difference from rigid| at rest (deg)": f"{d:.4f}"}
        for f, d in zip(_rest, _d)
    ]
    mo.vstack(
        [
            mo.md(
                "**The bushed corner in the book is this penalty, made physical.** The upper ball "
                "joint becomes a bush (three compliant components), and otkd's committed "
                "`double-wishbone-ubj` payload sweeps its stiffness. At rest the bushed camber "
                "differs from the rigid one by:"
            ),
            mo.ui.table(_ladder, selection=None),
            mo.md(
                "Each tenfold stiffness divides the difference by "
                + ", ".join(f"{a / b:.2f}" for a, b in zip(_d, _d[1:]))
                + ": first order in the compliance, the $1/k$ of the penalty. The book's 1.8 MN/m "
                "is the stiffness at which that difference is a tenth of a degree."
            ),
        ]
    )


@app.cell
def _(equilibrium, learn):
    learn.source(equilibrium, note="otkd solves the KKT residual in $(q, \\lambda)$, scaled by the load.")


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m08", 3))


@app.cell
def _(bounce_payload, car_mass, learn, mo, np):
    _rows = bounce_payload["rows"]
    _t = np.array([r["t"] for r in _rows])
    _travel = np.array([r["travel"] for r in _rows])
    _late = _t > 0.1
    _returns = [i for i in range(1, len(_t) - 1) if _late[i] and _travel[i] <= _travel[i - 1] and _travel[i] <= _travel[i + 1]]
    bounce_period = float(_t[_returns[0]])
    _meta = bounce_payload["meta"]
    bounce_step = _meta["duration"] / (_meta["steps"] - 1)
    unsprung = car_mass["lca"] + car_mass["uca"] + car_mass["up"]
    mo.vstack(
        [
            mo.md(r"""
            ## 4. A moving corner: time stepping, stiffness and modes
            """),
            learn.setting(
                r"Given the mass matrix $M$, the applied forces $f$, the rows $\Phi$ and a start "
                r"$(q_0, \dot q_0)$, find $q : [0, T] \to \mathbb{R}^n$ and "
                r"$\lambda : [0, T] \to \mathbb{R}^m$ with $M \ddot q = f - \Phi_q^{\mathsf T} \lambda$ "
                r"and $\Phi(q(t)) = 0$ for all $t$. For the two-mass sketch, given "
                r"$m_s, m_u, k_s, k_t$, find the largest step $h$ at which RK4 on $\dot y = A y$ "
                r"stays bounded.",
                (r"t,\ T", r"[0, T],\ (0, \infty)", "time and the run's duration (s)"),
                (r"q", r"[0, T] \to \mathbb{R}^n", "the pose coordinates: a position (m) and a unit quaternion per moving body"),
                (r"M", r"\mathbb{R}^{n \times n}", "otkd's mass matrix (kg, and kg m² for rotations)"),
                (r"f", r"\mathbb{R}^n", "the applied forces (N, and N m for moments)"),
                (r"\Phi,\ \Phi_q", r"\mathbb{R}^n \to \mathbb{R}^m,\ \mathbb{R}^{m \times n}", "the rows, including the tyre's contact plane, and their Jacobian"),
                (r"\lambda", r"[0, T] \to \mathbb{R}^m", "the multipliers: the constraint forces"),
                (r"\gamma", r"\mathbb{R}^m", "the right side of $\\Phi_q \\ddot q = \\gamma$, from differentiating $\\Phi = 0$ twice"),
                (r"h", r"(0, \infty)", "the time step (s; the slider is in ms)"),
                (r"m_s,\ m_u", r"(0, \infty)", "the sketch's chassis and unsprung masses (kg), from otkd"),
                (r"k_s,\ k_t", r"(0, \infty)", "the wheel rate, 25 kN/m, and the tyre rate on the slider (N/m)"),
                (r"M,\ K", r"\mathbb{R}^{2 \times 2}", "in the sketch only: $\\operatorname{diag}(m_s, m_u)$ (kg) and the stiffness matrix of $k_s$ and $k_t$ (N/m)"),
                (r"y", r"\mathbb{R}^4", "the sketch's state: chassis and wheel displacements (m) and velocities (m/s)"),
                (r"A", r"\mathbb{R}^{4 \times 4}", "the first-order system matrix, $\\dot y = A y$"),
                (r"\omega_j,\ v_j", r"(0, \infty),\ \mathbb{R}^2", "the modes: $K v_j = \\omega_j^2 M v_j$ (rad/s); $\\omega_{\\max}$ is the largest"),
                (r"\mu", r"\mathbb{C}", "an eigenvalue of $A$"),
                (r"R", r"\mathbb{C} \to \mathbb{C}", "RK4's stability function: one step multiplies a mode by $R(h\\mu)$"),
                (r"\nu", r"\mathbb{R}", "a real argument, $R(i\\nu)$ on the imaginary axis"),
                connects=r"In otkd's moving corner, mass $M$, applied forces $f$ and constraints $\Phi(q) = 0$ couple into $M\ddot q = f - \Phi_q^{\mathsf T}\lambda$ over $t \in [0, T]$; differentiating $\Phi = 0$ twice gives $\Phi_q\ddot q = \gamma$ so each RK4 stage solves a linear system for $(\ddot q, \lambda)$. In the two-mass sketch, chassis and unsprung masses $(m_s, m_u)$ and spring rates $(k_s, k_t)$ build $2 \times 2$ matrices $M, K$ (with modes $\omega_j, v_j$) and the first-order system $\dot y = A y$ (with eigenvalues $\mu$). Stepping with RK4 at step $h$ scales each eigenmode by $R(h\mu)$, evaluated along the imaginary axis as $R(i\nu)$ to test boundedness.",
                notes={
                    r"$M$ and $K$: full corner versus sketch": (
                        r"In the full DAE, $M \in \mathbb{R}^{n \times n}$ is otkd's mass matrix (kg for "
                        r"translations, $\text{kg m}^2$ for rotations). In the two-mass sketch only, "
                        r"$M = \operatorname{diag}(m_s, m_u) \in \mathbb{R}^{2 \times 2}$ and "
                        r"$K \in \mathbb{R}^{2 \times 2}$ are the 2-DOF mass and stiffness matrices (not "
                        r"§3's KKT matrix)."
                    ),
                    r"$\gamma$ in $\Phi_q \ddot q = \gamma$": (
                        r"Differentiating $\Phi(q(t)) = 0$ once gives $\Phi_q \dot q = 0$, and differentiating "
                        r"again gives $\Phi_q \ddot q + (\Phi_q \dot q)_q \dot q = 0$. The vector "
                        r"$\gamma = -(\Phi_q \dot q)_q \dot q \in \mathbb{R}^m$ collects those "
                        r"velocity-dependent terms on the right-hand side."
                    ),
                    r"$y$ and $A$": (
                        r"Stacking the chassis and wheel displacements (m) above their velocities (m/s) forms "
                        r"the state vector $y \in \mathbb{R}^4$. Writing the second-order sketch in "
                        r"first-order form $\dot y = A y$ builds the $4 \times 4$ matrix $A$ with "
                        r"$-M^{-1}K$ in its lower-left block and $I_2$ in its upper-right block."
                    ),
                    r"$\omega_j$ versus $\mu$ and $\nu$": (
                        r"Each generalised eigenpair $K v_j = \omega_j^2 M v_j$ gives a real angular "
                        r"frequency $\omega_j > 0$ (rad/s) and mode shape $v_j \in \mathbb{R}^2$. For an "
                        r"undamped sketch the eigenvalues $\mu \in \mathbb{C}$ of $A$ are purely imaginary, "
                        r"and $\nu \in \mathbb{R}$ is the dimensionless argument when evaluating $R(i\nu)$."
                    ),
                    r"$h$ (s versus ms) and $R$": (
                        r"The time step $h$ enters $R(h\mu)$ in seconds so $h\mu$ is dimensionless, while "
                        r"the interactive slider displays $h$ in milliseconds. $R(z)$ is RK4's degree-4 "
                        r"polynomial stability function approximating $e^z$."
                    ),
                },
            ),
            mo.md(rf"""
    Give the corner mass and release it. The equations become
    $M\ddot q = f - \Phi_q^{{\mathsf T}}\lambda$ with $\Phi(q) = 0$: a differential-algebraic
    system, because the constraints have no time derivative of their own. otkd differentiates
    $\Phi = 0$ twice, $\Phi_q \ddot q = \gamma$, and solves the saddle-point system for
    $(\ddot q, \lambda)$ at every stage of a classical RK4 step, then projects back onto the
    constraint. The class of each step is §3's; the class of the run is an initial-value problem.

    The committed quarter-car run (`books/maths-applied`, {_meta["steps"]} output steps over
    {_meta["duration"]:.1f} s): the wheel travels from 0 to {_travel.max():.1f} mm and back, and
    first returns at $t = {bounce_period:.3f}$ s, about {1 / bounce_period:.1f} Hz. With no damper
    it repeats. Energy drift over the run: {_meta["energy_drift"]:.1e} of the start; largest
    constraint violation: {_meta["constraint_max"]:.1e}.

    **In that model the tyre is a hard row**, a plane the wheel cannot leave. Write it instead as
    a spring and the class changes again: a second mode appears, the wheel hopping on the tyre.
    A two-mass sketch shows what it costs. The masses are otkd's: {car_mass["chassis"]:.0f} kg of
    chassis, and {unsprung:.1f} kg of arms and upright lumped at the wheel. The wheel rate
    $k_s = 25$ kN/m and the tyre rate $k_t$ are chosen for the sketch, not taken from otkd. The
    modes solve $K v = \omega^2 M v$ (M05), and RK4 applied to $\dot y = A y$ multiplies each
    mode by $R(h\mu)$ with $R(z) = 1 + z + z^2/2 + z^3/6 + z^4/24$. For an undamped mode
    $\mu = i\omega$ and $|R(i\nu)|^2 = 1 - \nu^6/72 + \nu^8/576$, which stays at or below 1 only
    while $\nu^2 \le 8$: **stable for $h\omega \le 2\sqrt2$**, for every mode at once.
    """),
        ]
    )
    return bounce_step, unsprung


@app.cell
def _(math, np, sla):
    def car_matrices(ms, mu, ks, kt):
        return np.diag([ms, mu]), np.array([[ks, -ks], [-ks, ks + kt]])

    def first_order(M, K):
        return np.block([[np.zeros((2, 2)), np.eye(2)], [-np.linalg.solve(M, K), np.zeros((2, 2))]])

    def rk4_step(A, h):
        return sum(np.linalg.matrix_power(h * A, k) / math.factorial(k) for k in range(5))

    def car_energy(y, M, K):
        return 0.5 * y[2:] @ M @ y[2:] + 0.5 * y[:2] @ K @ y[:2]

    def omegas(M, K):
        return np.sqrt(sla.eigh(K, M, eigvals_only=True))

    return car_energy, car_matrices, first_order, omegas, rk4_step


@app.cell
def _(learn, mo):
    tyre = mo.ui.slider(5, 8, value=5.3, step=0.1, label="log10 k_t, tyre rate (N/m)")
    step_ms = mo.ui.slider(1, 40, value=10, step=1, label="RK4 step h (ms)")
    mo.vstack([learn.figure("nb-m08-stiff", height="520px"), tyre, step_ms])
    return step_ms, tyre


@app.cell
def _(learn):
    stiff_q = learn.Question(
        prompt="Make the tyre ten times stiffer. The largest step at which RK4 stays stable",
        options={
            "does not change: the body bounce sets it": (
                "The bounce barely moves; the hop speeds up. Stability is set by the fastest mode, "
                "whichever you care about."
            ),
            "shrinks about tenfold": (
                "The step limit is $2\\sqrt2/\\omega_{\\max}$, and $\\omega$ goes like the square root "
                "of the stiffness, not the stiffness."
            ),
            "shrinks about threefold, the square root of 10": (
                "The hop frequency is close to $\\sqrt{(k_s + k_t)/m_u}$, so ten times $k_t$ gives "
                "about $\\sqrt{10} \\approx 3.2$ times $\\omega_{\\max}$ and a step that much smaller."
            ),
        },
        answer="shrinks about threefold, the square root of 10",
        revisit="m08 §4",
    )
    stiff_pred = learn.predict(stiff_q)
    stiff_pred
    return stiff_pred, stiff_q


@app.cell
def _(
    alt,
    bounce_step,
    car_energy,
    car_mass,
    car_matrices,
    first_order,
    learn,
    mo,
    np,
    omegas,
    pl,
    rk4_step,
    step_ms,
    stiff_pred,
    stiff_q,
    tyre,
    unsprung,
):
    _M, _K = car_matrices(car_mass["chassis"], unsprung, 25e3, 10.0**tyre.value)
    _w = omegas(_M, _K)
    _w10 = omegas(*car_matrices(car_mass["chassis"], unsprung, 25e3, 10.0 ** (tyre.value + 1)))
    _limit, _limit10 = 2 * np.sqrt(2) / _w[-1], 2 * np.sqrt(2) / _w10[-1]
    _h = step_ms.value / 1000
    _S = rk4_step(first_order(_M, _K), _h)
    _y, _rows = np.array([0.0, 0.02, 0.0, 0.0]), []
    _e0 = car_energy(_y, _M, _K)
    for _n in range(int(2.0 / _h) + 1):
        _rows.append({"t": _n * _h, "energy ratio": float(car_energy(_y, _M, _K) / _e0)})
        if _rows[-1]["energy ratio"] > 1e30:
            break
        _y = _S @ _y
    _chart = alt.Chart(pl.DataFrame(_rows)).mark_line().encode(
        x=alt.X("t:Q", title="t (s)"),
        y=alt.Y("energy ratio:Q", scale=alt.Scale(type="log"), title="E(t) / E(0)"),
    )
    learn.reveal(
        stiff_q,
        stiff_pred.value,
        mo.vstack(
            [
                mo.md(
                    f"| | bounce | hop | ratio |\n|---|---|---|---|\n"
                    f"| frequency (Hz) | {_w[0] / (2 * np.pi):.2f} | {_w[1] / (2 * np.pi):.1f} | "
                    f"{_w[1] / _w[0]:.1f} |\n\n"
                    f"Largest stable RK4 step: **{1000 * _limit:.2f} ms**; with the tyre ten times "
                    f"stiffer, {1000 * _limit10:.2f} ms, smaller by {_limit / _limit10:.2f}. Accuracy "
                    f"for the bounce alone would allow far more. At your $h = {step_ms.value}$ ms, "
                    f"$h\\omega_{{\\max}} = {_h * _w[-1]:.2f}$ against the limit 2.83: "
                    f"**{'stable' if _h * _w[-1] <= 2 * np.sqrt(2) else 'unstable'}**."
                ),
                learn.style(_chart, height=200),
                mo.md(
                    "The wheel starts 20 mm displaced. Below the limit RK4 loses energy slowly; "
                    "above it the hop mode grows by a fixed factor every step. As $k_t \\to \\infty$ "
                    "the hop frequency goes with it and the explicit step goes to zero. otkd's "
                    "rigid tyre is that limit taken exactly: the stiff mode is replaced by a "
                    f"constraint and a multiplier, and a {1000 * bounce_step:.0f} ms RK4 step only "
                    "has the bounce to resolve. The other cure keeps the spring and goes implicit (M06)."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m08", 4))


@app.cell
def _(learn, mo):
    fault = mo.ui.dropdown(
        [
            "Jacobian frozen at the start",
            "Jacobian missing its factor 2",
            "third rule 1 mm out",
            "arms in line (a toggle)",
        ],
        value="Jacobian frozen at the start",
        label="fault",
    )
    mo.vstack(
        [
            mo.md(r"""
            ## 5. Symptoms, and the diagnosis they point to
            """),
            learn.setting(
                r"Given rules $F : \mathbb{R}^2 \to \mathbb{R}^\ell$ and the start $p_0$, find "
                r"$p^* \in \mathbb{R}^2$ with $F(p^*) = 0$, or the least-squares compromise when "
                r"$\ell = 3$, by $p_{k+1} = p_k - \tilde J_k^{+} F(p_k)$. Then, from the residual "
                r"history $(\eta_k)$ alone, find which fault was introduced.",
                (r"p", r"\mathbb{R}^2", "the upper ball joint in front view (m), as in §1"),
                (r"c_i,\ \rho_i", r"\mathbb{R}^2,\ (0, \infty)", "§1's centres and radii (m); a third rule $c_3$, $\\rho_3$ comes from otkd's point `tri`"),
                (r"\ell", r"\{2, 3\}", "the number of rules"),
                (r"F", r"\mathbb{R}^2 \to \mathbb{R}^\ell", "$F_i(p) = \\lVert p - c_i \\rVert^2 - \\rho_i^2$ (m²)"),
                (r"J_F", r"\mathbb{R}^2 \to \mathbb{R}^{\ell \times 2}", "the true Jacobian, with rows $2(p - c_i)^{\\mathsf T}$"),
                (r"\tilde J_k", r"\mathbb{R}^{\ell \times 2}", "the matrix the iteration uses at step $k$: $J_F(p_k)$ when healthy, otherwise the fault's"),
                (r"A^{+}", r"\mathbb{R}^{2 \times \ell}", "the pseudo-inverse of $A$: the least-squares solve"),
                (r"p_k", r"\mathbb{R}^2", "the iterates, from $p_0 = (0.60, 0.60)$"),
                (r"\eta_k", r"[0, \infty)", "the residual $\\max_i \\lvert F_i(p_k) \\rvert$ (m²); the readout is the ratio $\\eta_{k+1}/\\eta_k$"),
                (r"\text{faults}", r"\text{one at a time}", "$\\tilde J_k = J_F(p_0)$; $\\tilde J_k = \\tfrac12 J_F(p_k)$; $\\rho_3$ 1 mm too long; $c_2$ moved to put the two arms in line"),
                connects=r"The $\ell$ circle rules $F : \mathbb{R}^2 \to \mathbb{R}^\ell$ ($\ell = 2$ for the baseline corner, $\ell = 3$ when adding the third centre `tri`) have true Jacobian $J_F(p)$. Starting at $p_0 = (0.60, 0.60)$, each step advances $p_{k+1} = p_k - \tilde J_k^{+} F(p_k)$ using the possibly faulted matrix $\tilde J_k$ and its pseudo-inverse $A^{+}$. Recording the max-norm residual $\eta_k = \max_i \lvert F_i(p_k) \rvert$ and its step-to-step ratios $\eta_{k+1}/\eta_k$ produces a trace from which the active fault can be diagnosed.",
                notes={
                    r"$J_F$ versus $\tilde J_k$": (
                        r"$J_F(p) \in \mathbb{R}^{\ell \times 2}$ is the exact Jacobian of $F$ at $p$, with "
                        r"rows $2(p - c_i)^{\mathsf T}$. $\tilde J_k$ is the matrix actually used at step "
                        r"$k$: it equals $J_F(p_k)$ in the healthy run and carries a single deliberate defect "
                        r"otherwise."
                    ),
                    r"$A^{+}$ (the pseudo-inverse)": (
                        r"When $\ell = 2$ and $\tilde J_k$ is nonsingular, $\tilde J_k^{+} = \tilde J_k^{-1}$ "
                        r"gives the ordinary Newton step. When $\ell = 3$ (over-determined) or $\tilde J_k$ "
                        r"loses rank, $A^{+}$ computes the minimum-norm least-squares step (`np.linalg.lstsq`)."
                    ),
                    r"$\eta_k$ and the ratio $\eta_{k+1}/\eta_k$": (
                        r"$\eta_k = \max_i \lvert F_i(p_k) \rvert$ has units of $\text{m}^2$ because each "
                        r"$F_i$ compares squared distances. The dimensionless ratio $\eta_{k+1}/\eta_k$ "
                        r"measures how the residual changes from one iteration to the next."
                    ),
                    r"The four faults": (
                        r"Each fault alters one ingredient at a time: freezing $\tilde J_k = J_F(p_0)$, "
                        r"dropping the factor of $2$ so $\tilde J_k = \tfrac12 J_F(p_k)$, adding an "
                        r"inconsistent third rule ($\ell = 3$ with $\rho_3$ lengthened by $1$ mm), or moving "
                        r"$c_2$ so the two circles are tangent (arms in line, a toggle)."
                    ),
                },
            ),
            mo.md(r"""
            A wrong solve has a shape, and the residual history is where it shows. The two-circle
            corner from §1, started from $(0.60, 0.60)$, with one fault at a time. Pick a
            fault, and predict first.
            """),
            fault,
        ]
    )
    return (fault,)


@app.cell
def _(learn):
    stale_q = learn.Question(
        prompt="Newton on the two circles, but the Jacobian is computed once at the starting guess "
        "and reused. How does the residual fall?",
        options={
            "quadratically, as before: the Jacobian only sets the direction": (
                "Quadratic convergence needs the Jacobian at the current iterate. A frozen one is "
                "the chord method, and its error falls by a roughly constant factor."
            ),
            "by a roughly constant factor each step": (
                "The chord method converges linearly, at a rate set by how far $J(q_0)$ is from "
                "$J(q^*)$. Close to the root it is cheap and slow; far away it may not converge."
            ),
            "it does not fall at all": (
                "Near the root a frozen Jacobian is still a good approximation, so the residual "
                "falls; it just stops squaring."
            ),
        },
        answer="by a roughly constant factor each step",
        revisit="m08 §5",
    )
    stale_pred = learn.predict(stale_q)
    stale_pred
    return stale_pred, stale_q


@app.cell
def _(
    alt,
    circles_jacobian,
    fault,
    learn,
    mo,
    newton_path,
    np,
    pl,
    plane_c1,
    plane_c2,
    plane_r,
    square,
    stale_pred,
    stale_q,
):
    _pts = {k: np.array([v[0], v[2]]) for k, v in square["points"].items()}
    _c, _r, _start = [plane_c1, plane_c2], plane_r, [0.60, 0.60]
    _u = (plane_c2 - plane_c1) / np.linalg.norm(plane_c2 - plane_c1)
    _c3 = _pts["tri"]
    _runs = {
        "healthy": newton_path(_start, _c, _r)[1],
        "Jacobian frozen at the start": newton_path(_start, _c, _r, jac=lambda p, p0: circles_jacobian(p0, _c))[1],
        "Jacobian missing its factor 2": newton_path(_start, _c, _r, jac=lambda p, p0: circles_jacobian(p, _c) / 2)[1],
        "third rule 1 mm out": newton_path(
            _start, _c + [_c3], _r + [float(np.linalg.norm(_pts["ubj"] - _c3)) + 0.001]
        )[1],
        "arms in line (a toggle)": newton_path(_start, [plane_c1, plane_c1 + sum(_r) * _u], _r)[1],
    }
    _long = pl.DataFrame(
        [
            {"step": k, "residual": max(v, 1e-17), "fault": name,
             "shown": name if name in ("healthy", fault.value) else "other"}
            for name, run in _runs.items()
            for k, v in enumerate(run)
        ]
    )
    _chart = alt.Chart(_long).mark_line(point=True).encode(
        x=alt.X("step:Q", title="iteration"),
        y=alt.Y("residual:Q", scale=alt.Scale(type="log"), title="max |r| (m²)"),
        color=alt.Color(
            "shown:N",
            scale=alt.Scale(domain=["healthy", fault.value, "other"], range=[learn.charts.SERIES[0], learn.charts.SERIES[1], learn.charts.MUTED]),
        ),
        detail="fault:N",
    )
    _sel = _runs[fault.value]
    _ratios = [b / a for a, b in zip(_sel[1:6], _sel[2:7])]
    learn.reveal(
        stale_q,
        stale_pred.value,
        mo.vstack(
            [
                learn.style(_chart, height=240),
                mo.md(
                    f"**{fault.value}**: successive residual ratios "
                    + ", ".join(f"{x:.2g}" for x in _ratios)
                    + ". A constant ratio well below 1 is linear convergence (the frozen Jacobian; "
                    "the toggle, where the double root makes the ratio 1/4 in the residual). A ratio "
                    "of 1 with alternating values is an overshoot. A ratio of 1 at a fixed level is a "
                    "floor: least squares has found the best compromise between rules that disagree."
                ),
                mo.md(
                    r"""
                    **Symptoms, and the first suspect for each.** The same reading extends past
                    the residual to the rank, the time step and the energy.

                    | what you see | first suspect | first check |
                    |---|---|---|
                    | the residual falls by a fixed factor per step | an approximate or stale Jacobian; a singular one at the root | the Jacobian against finite differences; rank at the answer |
                    | the residual alternates and never settles | a step too large: a Jacobian wrong by a factor, or a fold | the Jacobian by differences; damping or a line search |
                    | the residual stalls at a floor | inconsistent rows, or the wrong model | the residual row by row; the SVD's dependent rows |
                    | the rank drops | a redundant row (left null space) or a lost constraint or toggle (right null space) | which side of the SVD the zero is on |
                    | the time step collapses, or the run blows up | a stiff mode and an explicit method | the eigenvalues; an implicit method or a constraint |
                    | energy grows with no source | a non-conservative scheme or a missing term | halve $h$: the drift must fall at the method's order |
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m08", 5))


@app.cell
def _(learn, mo):
    coupling = mo.ui.slider(0, 8, value=3, step=0.5, label="log10 a, the off-diagonal entry")
    mo.vstack(
        [
            mo.md(r"""
            ## 6. Is the answer right?
            """),
            learn.setting(
                r"Given $A \in \mathbb{R}^{2 \times 2}$, $b \in \mathbb{R}^2$ and a computed "
                r"$\hat x$, bound the relative error $\lVert \hat x - x \rVert / \lVert x \rVert$ by "
                r"quantities known without $x$. Then, for the corner's own solves, find evidence "
                r"that a computed answer is right when no exact solution is available.",
                (r"a", r"[1, 10^8]", "the off-diagonal entry ($\\log_{10} a$ on the slider)"),
                (r"A", r"\mathbb{R}^{2 \times 2}", "the matrix with rows $(1, a)$ and $(0, 1)$"),
                (r"b", r"\mathbb{R}^2", "the right side $(a, 1)$; its second entry is perturbed by $10^{-10}$ before the solve"),
                (r"x,\ \hat x", r"\mathbb{R}^2", "the exact solution $(0, 1)$ and the computed one"),
                (r"r", r"\mathbb{R}^2", "the residual $b - A\\hat x$, against the unperturbed $b$"),
                (r"\lVert \cdot \rVert", r"\mathbb{R}^2 \to [0, \infty)", "a vector norm and the matrix norm it induces"),
                (r"\kappa(A)", r"[1, \infty)", "the condition number $\\lVert A \\rVert\\,\\lVert A^{-1} \\rVert$; the table uses the $\\infty$-norm"),
                (r"J,\ \kappa(J)", r"\mathbb{R}^{m \times n},\ [1, \infty)", "§1's Jacobian at the answer and its condition number"),
                (r"c,\ g,\ g/c", r"(0, \infty),\ \mathbb{R},\ \mathbb{R}", "§3's tie-rod compliance (m/N), extension (m) and force (N)"),
                (r"h", r"(0, \infty)", "the RK4 step on §4's sketch (s)"),
                (r"E", r"[0, T] \to [0, \infty)", "the sketch's energy (J), conserved by the exact motion"),
                (r"\text{order}", r"\mathbb{R}", "$\\log_2$ of the ratio of successive errors as $h$ halves"),
                connects=r"For the $2 \times 2$ linear system $Ax = b$ parameterised by $a$, perturbing $b_2$ by $10^{-10}$ gives a computed vector $\hat x$ whose residual $r = b - A\hat x$ and condition number $\kappa(A) = \lVert A \rVert\,\lVert A^{-1} \rVert$ bound the unknown relative error $\lVert \hat x - x \rVert / \lVert x \rVert$ without needing $x$. The same verification discipline extends to the corner's own solves: pairing §1's residual with $\kappa(J)$, checking §3's tie-rod force $g/c$ as compliance $c \to 0$, and tracking §4's conserved energy $E$ and empirical $\text{order}$ as RK4's step $h$ halves.",
                notes={
                    r"$r$ versus $\hat x - x$": (
                        r"The residual $r = b - A\hat x$ measures how well $\hat x$ satisfies the equation "
                        r"(always computable), whereas $\hat x - x$ measures how close $\hat x$ is to the "
                        r"exact solution (unknown in practice). They are linked by $x - \hat x = A^{-1} r$, "
                        r"which is where $\kappa(A)$ enters."
                    ),
                    r"$\lVert \cdot \rVert$ and $\kappa(A)$": (
                        r"The error bound holds for any vector norm paired with its induced matrix norm "
                        r"$\lVert A \rVert = \max_{v \ne 0} \lVert A v \rVert / \lVert v \rVert$. The "
                        r"interactive table uses the $\infty$-norm (maximum absolute entry for vectors, "
                        r"maximum absolute row sum for matrices), giving "
                        r"$\kappa_\infty(A) = \lVert A \rVert_\infty \lVert A^{-1} \rVert_\infty \ge 1$."
                    ),
                    r"$c$, $g$ and $g/c$": (
                        r"In §3's compliant corner, as tie-rod compliance $c \to 0$ ($\text{m/N}$), the "
                        r"extension $g$ (m) shrinks towards zero while their ratio $g/c$ (N) is the elastic "
                        r"tie-rod force approaching the rigid reaction."
                    ),
                    r"$E$ and $\text{order}$": (
                        r"Along the exact undamped motion of §4's sketch, mechanical energy $E(t)$ (J) is "
                        r"constant, so $\lvert E(T)/E(0) - 1 \rvert$ checks accuracy without a reference "
                        r"solution. Halving $h$ computes the empirical "
                        r"$\text{order} = \log_2(\text{error}_h / \text{error}_{h/2})$ separately for "
                        r"position and for energy."
                    ),
                },
            ),
            mo.md(r"""
            A residual measures the equation; an error measures the answer. For $Ax = b$ with
            computed $\hat x$ and residual $r = b - A\hat x$, $x - \hat x = A^{-1} r$, so

            $$
            \frac{\|\hat x - x\|}{\|x\|} \le \kappa(A)\, \frac{\|r\|}{\|b\|}.
            $$

            The book's check: $A = \begin{bmatrix} 1 & a \\ 0 & 1 \end{bmatrix}$, $b = (a, 1)$, exact
            $x = (0, 1)$, and $b_2$ perturbed by $10^{-10}$. Move $a$.
            """),
            coupling,
        ]
    )
    return (coupling,)


@app.cell
def _(coupling, mo, np):
    _a = 10.0**coupling.value
    _A = np.array([[1.0, _a], [0.0, 1.0]])
    _b = np.array([_a, 1.0])
    _x = np.array([0.0, 1.0])
    _xh = np.linalg.solve(_A, _b + np.array([0.0, 1e-10]))
    _kappa = np.linalg.norm(_A, np.inf) * np.linalg.norm(np.linalg.inv(_A), np.inf)
    _res = np.linalg.norm(_b - _A @ _xh) / np.linalg.norm(_b)
    _err = np.linalg.norm(_xh - _x) / np.linalg.norm(_x)
    mo.md(
        f"""
        | $\\kappa_\\infty(A)$ | relative residual | relative error | bound $\\kappa \\cdot$ residual |
        |---|---|---|---|
        | {_kappa:.1e} | {_res:.1e} | {_err:.1e} | {_kappa * _res:.1e} |

        The residual shrinks as $a$ grows while the error does not: at large $\\kappa$ a tiny
        residual certifies nothing until the conditioning is multiplied in.
        """
    )


@app.cell
def _(
    bounce_payload,
    car_energy,
    car_mass,
    car_matrices,
    compliant,
    first_order,
    math,
    mo,
    np,
    rigid_payload,
    rk4_step,
    sla,
    square,
    two_leg,
    unsprung,
):
    _ladder = compliant["ladder"]
    _force = [g / c for c, g in _ladder]
    _limit = [
        {
            "compliance (m/N)": f"{c:.0e}",
            "tie-rod extension (m)": f"{g:.3e}",
            "tie-rod force g/c (N)": f"{f:.4f}",
            "change from previous (N)": "" if k == 0 else f"{f - _force[k - 1]:+.4f}",
        }
        for k, ((c, g), f) in enumerate(zip(_ladder, _force))
    ]
    _M, _K = car_matrices(car_mass["chassis"], unsprung, 25e3, 2e5)
    _A, _y0 = first_order(_M, _K), np.array([0.0, 0.02, 0.0, 0.0])
    _exact = sla.expm(_A) @ _y0
    _hs = [0.008, 0.004, 0.002, 0.001]
    _runs = [np.linalg.matrix_power(rk4_step(_A, h), round(1 / h)) @ _y0 for h in _hs]
    _pos = [float(np.max(np.abs(y[:2] - _exact[:2]))) for y in _runs]
    _en = [abs(car_energy(y, _M, _K) / car_energy(_y0, _M, _K) - 1) for y in _runs]
    _orders = [
        {
            "h (ms)": f"{1000 * h:g}",
            "position error": f"{_pos[k]:.2e}",
            "order": "" if k == 0 else f"{math.log2(_pos[k - 1] / _pos[k]):.2f}",
            "energy error": f"{_en[k]:.2e}",
            "energy order": "" if k == 0 else f"{math.log2(_en[k - 1] / _en[k]):.2f}",
        }
        for k, h in enumerate(_hs)
    ]
    mo.vstack(
        [
            mo.md(
                f"""
                **Four checks on the corner**, none of which needs the exact answer.

                **1. The residual, with the conditioning.** §1's Newton ends at
                {square["newton"][-1]:.1e} with $\\kappa(J) = {square["cond"]:.0f}$: an error estimate
                near {square["newton"][-1] * square["cond"]:.0e} in coordinates of order 1.

                **2. A second, independent method.** otkd's closed-form two-circle camber against
                the Newton sweep: largest difference {rigid_payload["agreement"]["max_abs_diff"]:.0e}
                degrees over {len(rigid_payload["agreement"]["numeric"])} frames. Least squares on the
                two-leg model against Newton with the spare row dropped: {two_leg["agree"]:.1e}. Two
                runs of the same code would not count: they share their mistakes.

                **3. A limit case that returns a trusted model.** Stiffen the compliant tie rod
                towards rigid (otkd's equilibrium solver, at rest, under the study's loads). The
                extension goes to zero and the force converges, each decade changing it about ten
                times less than the last: first order in $c$, the §3 penalty again.
                """
            ),
            mo.ui.table(_limit, selection=None),
            mo.md(
                f"""
                **4. A conserved quantity, and a convergence table.** With no damper the energy is
                conserved, so its drift is a check with no reference solution: the committed
                quarter-car run drifts by {bounce_payload["meta"]["energy_drift"]:.1e}. On the §4 sketch (tyre $2 \\times 10^5$ N/m,
                one second, against the exact solution from the matrix exponential), halving $h$:
                """
            ),
            mo.ui.table(_orders, selection=None),
            mo.md(
                "The position settles at order 4, RK4's order. The energy error settles near 5, one "
                "higher: per step $1 - |R(i h\\omega)|^2 = (h\\omega)^6/72 + \\dots$, and $1/h$ steps "
                "give $h^5$. A convergence table checks the order *of the quantity you measure*."
            ),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Taking 'the solver converged' as 'the answer is right'.",
                "Convergence says the iteration reached a point where its own residual is small. It "
                "says nothing about conditioning, about which of two assemblies it found, or about "
                "whether the rows are the model you meant. Verification (the equations are solved "
                "right) and validation (they are the right equations) are separate questions.",
                "residual times condition number; an independent second method; a limit case; a "
                "conserved quantity; and the pose against the previous frame.",
            ),
            learn.breaks(learn.bank.breaks("m08", 6)),
        ]
    )


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** Replace the constraint $x = 1$ in "
        "$\\min \\tfrac12 x^2 - 2x$ by a spring of stiffness $k$. Stationarity of "
        "$\\tfrac12 x^2 - 2x + \\tfrac{k}{2}(x-1)^2$ gives $x_k = (2+k)/(1+k)$, so the constraint "
        "error is $x_k - 1 = 1/(1+k)$. For an error of at most $10^{-3}$: $1 + k \\ge \\;?$ "
        "Enter the smallest $k$.",
        step=1,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn):
    learn.check(
        faded_a.value,
        answer=1 / 1e-3 - 1,
        tolerance=1,
        worked="$1/(1+k) \\le 10^{-3} \\Rightarrow 1 + k \\ge 1000 \\Rightarrow k \\ge 999$. The "
        "penalty force $k(x_k - 1) = k/(1+k)$ is then $0.999$, against the KKT multiplier "
        "$\\lambda = 1$ that the saddle-point solve gives exactly.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** A wheel of 17 kg on a tyre of $2 \\times 10^5$ N/m and a "
        "suspension of $2.5 \\times 10^4$ N/m. Estimate the largest stable RK4 step, in "
        "milliseconds, from the wheel alone.",
        step=0.1,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "Treat the body as fixed: the wheel sits between two springs in parallel, so "
                "$\\omega \\approx \\sqrt{(k_s + k_t)/m_u}$.",
                "RK4 on an undamped mode is stable for $h\\omega \\le 2\\sqrt 2$.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn, math):
    learn.check(
        faded_b.value,
        answer=1000 * 2 * math.sqrt(2) / math.sqrt((2.5e4 + 2e5) / 17),
        tolerance=0.3,
        worked=f"$\\omega \\approx \\sqrt{{2.25 \\times 10^5 / 17}} = {math.sqrt(2.25e5 / 17):.1f}$ "
        f"rad/s, so $h \\le 2\\sqrt2/\\omega = {1000 * 2 * math.sqrt(2) / math.sqrt(2.25e5 / 17):.1f}$ "
        "ms. The coupled two-mass value in §4 is within a few per cent: the body barely moves "
        "in the hop mode.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** A solve reports a relative residual of $10^{-14}$, and the "
        "matrix has $\\kappa = 10^8$. Enter $\\log_{10}$ of the bound on the relative error.",
        step=0.1,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn, math):
    learn.check(
        faded_c.value,
        answer=math.log10(1e8 * 1e-14),
        tolerance=0.1,
        worked="$\\kappa \\cdot \\|r\\|/\\|b\\| = 10^8 \\times 10^{-14} = 10^{-6}$, so $-6$: six "
        "digits you may trust, not fourteen.",
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="A four-bar linkage's output angle at a given crank angle. Which class, and which method?",
            options={
                "A square nonlinear system: Newton, from the last solved position": (
                    "Two loop-closure rules, two unknown angles, full rank away from a toggle. "
                    "Seeding from the last frame keeps the same assembly (M02)."
                ),
                "Least squares, because a mechanism always has spare rules": (
                    "A planar four-bar written with two loop equations has none spare. Least "
                    "squares on a square system works but hides a singular Jacobian."
                ),
                "An eigenvalue problem, because the linkage moves": (
                    "Nothing is asked about frequencies. A position at one crank angle is a root."
                ),
            },
            answer="A square nonlinear system: Newton, from the last solved position",
            revisit="M02",
        ),
        learn.Question(
            prompt="Fit a three-parameter tyre curve to 200 measured points. Which class, and which method?",
            options={
                "Newton on the 200 equations": (
                    "Two hundred equations in three unknowns have no exact solution with real "
                    "data: the system is inconsistent, and Newton needs a square one."
                ),
                "Over-determined and inconsistent: least squares, and read the residual": (
                    "The residual floor is the measurement noise and the model error; it is the "
                    "answer, not a fault (M03)."
                ),
                "Constrained minimisation with a KKT system": (
                    "There is no constraint to price. Least squares is already an unconstrained "
                    "minimisation."
                ),
            },
            answer="Over-determined and inconsistent: least squares, and read the residual",
            revisit="M03",
        ),
        learn.Question(
            prompt="A heat equation in a damper's oil, with a fine mesh. Which class, and which method?",
            options={
                "A stiff initial-value problem: an implicit time stepper": (
                    "The fastest diffusion mode scales like $1/\\Delta x^2$; an explicit step "
                    "would be set by it, not by the accuracy you need (M06)."
                ),
                "An eigenvalue problem for the decay rates, and nothing else": (
                    "The rates describe it, but the question is the temperature over time: an "
                    "initial-value problem."
                ),
                "Explicit RK4, because it is fourth order": (
                    "Order does not buy stability: on a stiff problem RK4's step collapses to the "
                    "fastest mode."
                ),
            },
            answer="A stiff initial-value problem: an implicit time stepper",
            revisit="M06",
        ),
        learn.Question(
            prompt="The body-bounce and wheel-hop frequencies of a quarter car. Which class, and which method?",
            options={
                "Time stepping, then read the period off the trace": (
                    "That works for one mode and needs a long run; the frequencies are a property "
                    "of the linearised system, not of one trajectory."
                ),
                "A root problem: find where the motion stops": (
                    "An undamped motion never stops. Frequencies are eigenvalues, not roots."
                ),
                "A generalised eigenvalue problem, K v = w^2 M v": (
                    "Linearise about the rest position, then the modes are the eigenpairs of "
                    "$(K, M)$ (M05). §4 did exactly this."
                ),
            },
            answer="A generalised eigenvalue problem, K v = w^2 M v",
            revisit="M05",
        ),
        learn.Question(
            prompt="A new integrator's order, with no exact solution available. What do you compute?",
            options={
                "The final residual, at one step size": (
                    "A residual at one step says nothing about how the error scales with $h$."
                ),
                "Runs at h, h/2 and h/4, and the observed order from successive differences": (
                    "Richardson's ratio gives the order with no exact answer (M01), and §6's table "
                    "is the same check against an exact one."
                ),
                "The energy at the end, compared with the start": (
                    "Energy drift is a good check, but its order can differ from the solution's: "
                    "§6 found 5 against 4."
                ),
            },
            answer="Runs at h, h/2 and h/4, and the observed order from successive differences",
            revisit="M01",
        ),
        learn.Question(
            prompt="How far the camber at rest spreads when every pivot is placed to within 0.5 mm. "
            "Which class, and which method?",
            options={
                "Least squares on the pivot tolerances": (
                    "Nothing is being fitted. The tolerances are inputs with a distribution, and "
                    "the answer is a distribution of the output."
                ),
                "Averaging: sample the pivots, solve each corner, report the spread with an error bar": (
                    "A spread over uncertain inputs is an average; Monte Carlo's error falls like "
                    "$1/\\sqrt N$ whatever the dimension (M07). Each sample is still a §1 Newton solve."
                ),
                "Newton once, at the worst-case pivots": (
                    "A worst case is a bound, not a spread, and with several pivots the worst "
                    "combination is itself an optimisation."
                ),
            },
            answer="Averaging: sample the pivots, solve each corner, report the spread with an error bar",
            revisit="M07",
        ),
    ]
    mixed_form = learn.quiz(mixed, label="Check choices")
    mo.vstack(
        [
            mo.md(
                "## Mixed practice: which class, which method, and why?\n\n"
                "Name the class before you pick an option."
            ),
            mixed_form,
        ]
    )
    return mixed, mixed_form


@app.cell
def _(learn, mixed, mixed_form):
    learn.feedback(mixed, mixed_form.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("m08"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, math, mo):
    _h = 1000 * 2 * math.sqrt(2) / math.sqrt((2.5e4 + 2e5) / 17)
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("m08"), final.value),
            learn.takeaways(
                [
                    "The class is a property of how the model is written: rows, unknowns and rank "
                    "decide it, and the solve follows.",
                    "Square and full rank: Newton. Rows above rank, rank $n$: least squares, then "
                    "the left null space names the spare rows.",
                    "A constraint with a price is a KKT saddle point, indefinite with one negative "
                    "eigenvalue per row; a penalty is definite, approximate to $1/k$ and "
                    "conditioned like $k$.",
                    "An explicit step is set by the fastest mode; a stiff spring can be replaced by "
                    "a constraint, or kept and stepped implicitly.",
                    "Read the residual history: linear, alternating, a floor, a rank drop. Then "
                    "check the answer with $\\kappa \\cdot$ residual, a second method, a limit case "
                    "and a conserved quantity.",
                ]
            ),
            learn.connection(
                "Pick a model you work with. Write down its class as you posed it, one other way "
                "you could have posed it, and which check would tell you the two agree."
            ),
            learn.answers(
                {
                    "Practice A": "$k \\ge 999$.",
                    "Practice B": f"about {_h:.1f} ms, from $\\omega \\approx {math.sqrt(2.25e5 / 17):.0f}$ rad/s.",
                    "Practice C": "$-6$.",
                    "Mixed practice": "Newton; least squares; implicit time stepping; a generalised "
                    "eigenproblem; a convergence table from three runs; Monte Carlo with an error bar.",
                }
            ),
            learn.derivations(learn.bank.derived("m08")),
        ]
    )


if __name__ == "__main__":
    app.run()
