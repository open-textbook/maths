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
    from open_textbook import otkd
    from open_textbook.otkd.errors import SolverError
    from open_textbook.otkd.solvers.least_squares import least_squares
    from open_textbook.otkd.solvers.newton import newton
    from open_textbook.otkd.solvers.svd import diagnose
    from open_textbook.otkd.solvers.system import System, left_null, rank_and_null

    import learn

    return (
        SolverError,
        System,
        alt,
        diagnose,
        learn,
        least_squares,
        left_null,
        math,
        mo,
        newton,
        np,
        otkd,
        pl,
        rank_and_null,
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # S04 — The redundancy was ours

            otkd's two-leg corner has one equation more than it needs. This notebook finds which
            one, with the singular value decomposition of the corner's Jacobian, and asks whose
            fault the spare equation is. It runs three of otkd's corners side by side:
            `double-wishbone` (the upper arm on a hinge), `double-wishbone-two-leg` (the hinge
            replaced by two ball joints) and `double-wishbone-ubj` (the hinge corner with a bush
            at the upper ball joint). Then it drives the hinge corner to a pose where a singular
            value really does fall to zero, and watches Newton there.

            Book: `books/maths-applied`, Chapter 1, §1.4 *The redundancy was ours* (the
            Walkthrough and the Deeper page *What a singular value is telling you*). Design:
            `solvers/otkd/docs/problem-mapping.md` §4.1, §6 and §8. Every solver number here is
            otkd's own, run live and cached.
            """),
            learn.question(
                "The two-leg corner has 22 equations for 21 unknowns. Which equation is the spare "
                "one, how does the solver know, and is the spare equation a fact about the "
                "suspension or about how we wrote it down?"
            ),
            learn.objectives(
                [
                    "say which null space of a Jacobian holds the free motions and which the "
                    "spare rows, and count each from $m$, $n$ and the rank",
                    "say why a list of singular values can hide a redundancy, or show a zero "
                    "that is not one",
                    "judge a rank decision by the gap around the tolerance",
                    "name the redundant rows with `diagnose`, and choose which one to drop",
                    "read `System.classify` and predict its verdict for a corner",
                    "recognise a toggle from $\\sigma_{\\min}$, the condition number and Newton's "
                    "step count, and say why Newton slows there",
                ],
                before="M02 (Newton, multiple roots), M03 (condition number, least squares, the "
                "SVD and rank), M08 §1–2 (the corner as a square and as a redundant system).",
            ),
        ]
    )


@app.cell
def _(learn):
    same_q = learn.Question(
        prompt="Try first: the two-leg corner holds the upper arm with two ball joints instead of "
        "a hinge, and has one row more than unknowns. Solve it and the hinge corner at the same "
        "lower-arm angle (0.1 rad). Compared with the hinge corner's, its pose is",
        options={
            "slightly different: the extra row over-constrains the arm, and least squares splits "
            "the difference": (
                "That would leave a residual floor. The least-squares residual reaches round-off, "
                "so every row holds exactly, and the poses match to the solvers' tolerance."
            ),
            "the same, to the solvers' tolerance: the two models describe one motion": (
                "Two ball joints on a rigid arm allow exactly the rotation a hinge allows. The "
                "spare row restates the arm's rigidity, which the model already says once."
            ),
            "visibly different: two ball joints let the arm move in a way a hinge does not": (
                "Pinning two points of a rigid body leaves only rotation about the line through "
                "them, which is what a hinge is. The motions coincide."
            ),
        },
        answer="the same, to the solvers' tolerance: the two models describe one motion",
        revisit="s04 §3",
    )
    same_pred = learn.predict(same_q)
    same_pred
    return same_pred, same_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s04"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s04"), warm.value)


@app.cell
def _(System, np):
    def frame(problem, g, theta):
        return System(problem, g, problem.theta_for({"lca-drive": theta}))

    def residuals(history):
        return [float(np.max(np.abs(r))) for _, r in history]

    def summary(report):
        problem = report.problem
        system = frame(problem, problem.numbers(), 0.0)
        q0 = problem.q0()
        return {
            "n": problem.n, "names": [r.name for r in problem.rows], "groups": [r.group for r in problem.rows],
            "J": problem.jacobian(q0, system.g, system.theta), "constrained": list(system.constrained),
            "class": system.classify(), "rank": report.rank, "mobility": report.mobility,
            "redundancy": report.redundancy, "actuators": report.actuators,
            "points": {k: [float(x) for x in v] for k, v in problem.world_points(q0).items()},
        }

    return frame, residuals, summary


@app.cell
def _(SolverError, frame, newton, np, residuals):
    def bracket(problem, g, step=0.05):
        q, theta = problem.q0(), 0.0
        while True:
            try:
                q_next, _, _ = newton(frame(problem, g, theta + step), q, max_steps=10)
            except SolverError:
                return theta, theta + step, q
            q, theta = q_next, theta + step

    def sigma2(problem, g, theta, q):
        system = frame(problem, g, theta)
        q, _, _ = newton(system, q, max_steps=10)
        return float(np.linalg.svd(system.jacobian(q), compute_uv=False)[-1] ** 2), q

    def guarded(problem, g, last, guess, q):
        while guess - last > 1e-12:
            try:
                return (guess, *sigma2(problem, g, guess, q))
            except SolverError:
                guess = 0.5 * (last + guess)
        return None

    def secant_fold(problem, g, t1, t2, q):
        f1, q = sigma2(problem, g, t1, q)
        f2, q = sigma2(problem, g, t2, q)
        for _ in range(60):
            found = None if f1 == f2 else guarded(problem, g, t2, t2 + f2 * (t2 - t1) / (f1 - f2), q)
            if found is None:
                return t2, q
            t1, f1, (t2, f2, q) = t2, f2, found
        return t2, q

    def approach(problem, g, fold, q_start, exponents):
        rows = []
        for k in exponents:
            system = frame(problem, g, fold - 10.0**-k)
            q, steps, history = newton(system, q_start)
            s = np.linalg.svd(system.jacobian(q), compute_uv=False)
            rows.append({"k": float(k), "steps": steps, "smin": float(s[-1]), "smax": float(s[0]),
                         "history": residuals(history)})
        return rows

    return approach, bracket, secant_fold


@app.cell
def _(SolverError, frame, newton, np, residuals):
    def at_fold(problem, g, fold, q):
        system = frame(problem, g, fold)
        u, s, vt = np.linalg.svd(system.jacobian(q))
        p, moved = problem.world_points(q), problem.world_points(q + 1e-7 * vt[-1])
        spin = np.cross(p["ubj"] - p["lbj"], p["tro"] - p["lbj"])
        rod = p["tro"] - p["tri"]
        try:
            newton(frame(problem, g, fold + 1e-3), q, max_steps=20)
            beyond = "converged"
        except SolverError as error:
            beyond = str(error)
        return {
            "left": u[:, -1], "right": vt[-1], "s": s, "residual": residuals([(q, system.residual(q))])[0],
            "cos": float(spin @ rod / np.linalg.norm(spin) / np.linalg.norm(rod)), "beyond": beyond,
            "speed": {k: float(np.linalg.norm(moved[k] - p[k]) / 1e-7) for k in ("lbj", "ubj", "tro", "wc")},
        }

    return (at_fold,)


@app.cell
def _(
    System,
    approach,
    at_fold,
    bracket,
    frame,
    least_squares,
    newton,
    np,
    otkd,
    residuals,
    secant_fold,
    summary,
):
    def hinge_case(path):
        report = otkd.check(otkd.load(path))
        problem = report.problem
        g = problem.numbers()
        lo, hi, q = bracket(problem, g)
        fold, q_fold = secant_fold(problem, g, lo - 0.05, lo, q)
        q_far, _, _ = newton(frame(problem, g, fold - 0.05), q)
        q_drive, _, _ = newton(frame(problem, g, 0.1), problem.q0())
        return summary(report) | {
            "fold": fold, "bracket": (lo, hi), "q_drive": q_drive, "at_fold": at_fold(problem, g, fold, q_fold),
            "approach": approach(problem, g, fold, q_far, np.arange(1.0, 9.5, 0.5)),
        }

    def two_leg_case(path, drop):
        report = otkd.check(otkd.load(path))
        problem = report.problem
        system = frame(problem, problem.numbers(), 0.1)
        q, _, steps, cost = least_squares(system, problem.q0())
        q_sq, _, _ = newton(System(problem, system.g, system.theta, drop=(drop,)), problem.q0())
        return summary(report) | {"q_lsq": q, "q_sq": q_sq, "J_lsq": system.jacobian(q), "cost": cost,
                                  "lsq": residuals(steps)}

    def bushed_case(path):
        report = otkd.check(otkd.load(path))
        problem = report.problem
        g = problem.numbers()
        soft = [i for i, name in enumerate(problem.number_names) if name.startswith("compliance.")]
        rigid = g.copy()
        rigid[soft] = 0.0
        return summary(report) | {
            "rigid_class": System(problem, rigid, problem.theta0()).classify(),
            "compliance": {problem.number_names[i]: float(g[i]) for i in soft},
        }

    return bushed_case, hinge_case, two_leg_case


@app.cell
def _(bushed_case, hinge_case, learn, mo, two_leg_case):
    with mo.persistent_cache(name="s04_otkd"):
        hinge = hinge_case(learn.corner.example("double-wishbone"))
        two_leg = two_leg_case(learn.corner.example("double-wishbone-two-leg"), "uca-front.ty")
        bushed = bushed_case(learn.corner.example("double-wishbone-ubj"))
    return bushed, hinge, two_leg


@app.cell
def _(bushed, hinge, two_leg):
    CORNERS = {"double-wishbone": hinge, "double-wishbone-two-leg": two_leg, "double-wishbone-ubj": bushed}
    return (CORNERS,)


@app.cell
def _(CORNERS, learn, mo):
    pick = mo.ui.dropdown(list(CORNERS), value="double-wishbone-two-leg", label="corner")
    mo.vstack(
        [
            mo.md(
                """
                ## 1. Three corners, counted
                """
            ),
            learn.setting(
                "Given a corner model (its moving bodies $\\mathcal B$, its joints and one position "
                "actuator), find the number of unknowns $n$, the rows "
                "$\\Phi : \\mathbb{R}^n \\times \\mathbb{R}^p \\times \\mathbb{R} \\to \\mathbb{R}^m$, "
                "and the partition of the row indices into hard, driver, norm and spring rows.",
                ("\\mathcal{B}", "\\{\\mathrm{lca}, \\mathrm{uca}, \\mathrm{up}\\}",
                 "the moving bodies: lower arm, upper arm, upright"),
                ("q", "\\mathbb{R}^{n}", "the unknowns: per body a position (m) and a unit quaternion "
                 "(dimensionless)"),
                ("n", "\\mathbb{N}", "the number of unknowns, seven per moving body"),
                ("g", "\\mathbb{R}^{p}", "the data: geometry numbers, points in m, compliances in m/N"),
                ("\\theta", "\\mathbb{R}", "the drive: the lower arm's angle about its hinge, rad"),
                ("\\Phi", "\\mathbb{R}^{n} \\times \\mathbb{R}^{p} \\times \\mathbb{R} \\to \\mathbb{R}^{m}",
                 "the rows $\\Phi(q, g, \\theta)$; each in m (translations, lengths), rad (the driver) "
                 "or dimensionless (rotations, norms); a pose solves the model when $\\Phi = 0$"),
                ("m", "\\mathbb{N}", "the number of rows"),
                ("H, D, N, S", "\\subseteq \\{1, \\dots, m\\}",
                 "index sets of hard, driver, norm and spring rows; disjoint, with union "
                 "$\\{1, \\dots, m\\}$"),
                connects=r"Each of the three corner models assigns seven coordinates per moving body in $\mathcal{B}$ "
                r"to form the unknown pose vector $q \in \mathbb{R}^n$. Given the geometry data $g \in \mathbb{R}^p$ "
                r"and the lower-arm drive angle $\theta \in \mathbb{R}$, the constraint map $\Phi(q, g, \theta)$ "
                r"produces $m$ scalar residuals in mixed units, and an assembled pose satisfies $\Phi = 0$. "
                r"Partitioning $\{1, \dots, m\}$ into the disjoint index sets $H$, $D$, $N$, and $S$ separates rigid "
                r"joints, the actuator, quaternion norms, and compliant springs before any linear algebra is run.",
                notes={
                    r"$q \in \mathbb{R}^n$ and $\mathcal{B}$": r"Each moving body in "
                    r"$\mathcal{B} = \{\mathrm{lca}, \mathrm{uca}, \mathrm{up}\}$ contributes three world-frame "
                    r"position coordinates (m) and a dimensionless four-component unit quaternion, giving "
                    r"$n = 3 \times 7 = 21$ unknowns for every corner. The ground is fixed and excluded from "
                    r"$\mathcal{B}$.",
                    r"Data $g$ vs drive $\theta$": r"The parameter vector $g \in \mathbb{R}^p$ holds fixed corner "
                    r"geometry (hardpoints in m, site frames, and any bush compliances in m/N), whereas "
                    r"$\theta \in \mathbb{R}$ is the single kinematic input setting the lower arm's hinge angle in rad.",
                    r"Mixed row units of $\Phi$": r"Entries of $\Phi(q, g, \theta) \in \mathbb{R}^m$ carry each row's "
                    r"own physical unit: translations and lengths in metres, the driver in radians, and orientation "
                    r"and quaternion-norm rows dimensionless.",
                    r"Row groups $H, D, N, S$": r"The four sets form a disjoint partition of $\{1, \dots, m\}$ into "
                    r"hard joints ($H$), the driver ($D$), quaternion norms ($N$), and spring rows ($S$). Their counts "
                    r"show how many equations of each kind exist, not yet whether those rows are independent.",
                },
            ),
            mo.md(r"""
            Each corner has three moving bodies: the lower arm `lca`, the upper arm `uca` and the
            upright `up`. otkd gives each body seven pose coordinates, a position and a unit
            quaternion, so every corner has $n = 3 \times 7 = 21$ unknowns $q$. Each joint
            contributes rows: a revolute locks five of a body's six relative freedoms (`tx ty tz rx
            ry`, leaving `rz`), a spherical locks the three translations, a distance joint one
            length. One **driver** row sets the lower arm's angle, and one **norm** row per body
            keeps its quaternion of unit length. A **spring** row is a joint direction that
            deflects under load instead of holding exactly.

            The three corners differ in one joint each. Pick one and read its rows; the counts for
            all three are below it.
            """),
            pick,
        ]
    )
    return (pick,)


@app.cell
def _(CORNERS, learn, mo, pick):
    _c = CORNERS[pick.value]
    _joints = {}
    for _name, _group in zip(_c["names"], _c["groups"]):
        _joint, _dof = _name.split(".", 1)
        _joints.setdefault((_joint, _group), []).append(_dof)
    _rows = "\n".join(f"| `{j}` | {g} | {' '.join(d)} | {len(d)} |" for (j, g), d in _joints.items())
    _count = "\n".join(
        f"| `{name}` | {c['n']} | {len(c['names'])} | "
        + " | ".join(str(c["groups"].count(g)) for g in ("hard", "driver", "norm", "spring"))
        + " |"
        for name, c in CORNERS.items()
    )
    mo.vstack(
        [
            mo.md(
                f"""
| joint or body | group | rows | count |
|---|---|---|---|
{_rows}

| corner | unknowns $n$ | rows | hard | driver | norm | spring |
|---|---|---|---|---|---|---|
{_count}

Counting says the two-leg corner has one row more than unknowns, and nothing else: not which
row, nor whether the other 21 are independent. The bushed corner has as many rows as the hinge
corner, but three of them are springs. The two-leg corner's joints:
"""
            ),
            learn.source_file(
                "solvers/otkd/examples/double-wishbone-two-leg/topology.yaml", language="yaml", start=23, end=30
            ),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(
                """
                ## 2. Singular values, and the two null spaces
                """
            ),
            learn.setting(
                "Given a corner, a set of its rows $R$ and the design pose $q_0$, let "
                "$J = \\partial \\Phi_R / \\partial q\\,(q_0) \\in \\mathbb{R}^{m \\times n}$. Find its "
                "singular values, its numerical rank $r$ at a tolerance $\\mathrm{rtol}$, bases of "
                "$\\ker J$ and $\\ker J^{\\mathsf T}$, and the range of $\\mathrm{rtol}$ over which $r$ "
                "does not change.",
                ("R", "\\subseteq \\{1, \\dots, \\lvert\\Phi\\rvert\\}",
                 "the rows kept: joint and norm rows $H \\cup N \\cup S$ (as `check` takes them), or "
                 "the equation rows, all but deflecting springs (as `classify` takes them)"),
                ("m, n", "\\mathbb{N}", "$m = \\lvert R \\rvert$ rows kept; $n = 21$ unknowns"),
                ("q_0", "\\mathbb{R}^{n}", "the design pose: zero positions (m), identity quaternions"),
                ("J", "\\mathbb{R}^{m \\times n}", "the Jacobian of the kept rows at $q_0$; entry "
                 "$(i, k)$ in row $i$'s unit per unit of $q_k$"),
                ("U, V", "O(m), \\; O(n)", "orthogonal matrices of left vectors "
                 "$u_i \\in \\mathbb{R}^m$ (over rows) and right vectors $v_i \\in \\mathbb{R}^n$ (over unknowns)"),
                ("\\sigma_i", "\\mathbb{R}_{\\ge 0}", "the singular values, $i = 1, \\dots, \\min(m, n)$, "
                 "descending; $J v_i = \\sigma_i u_i$"),
                ("\\mathrm{rtol}", "(0, 1)", "the relative rank tolerance, dimensionless; otkd uses "
                 "$10^{-10}$"),
                ("r", "\\{0, \\dots, \\min(m, n)\\}", "the numerical rank: the number of "
                 "$\\sigma_i > \\mathrm{rtol}\\,\\sigma_1$"),
                ("\\ker J", "\\subseteq \\mathbb{R}^{n}", "right null space: motions $\\delta q$ with "
                 "$J\\,\\delta q = 0$"),
                ("\\ker J^{\\mathsf T}", "\\subseteq \\mathbb{R}^{m}", "left null space: row weights $u$ "
                 "with $u^{\\mathsf T} J = 0$"),
                connects=r"Selecting a row subset $R$ of $\Phi$ and linearising at the design pose $q_0$ yields the "
                r"$m \times n$ Jacobian $J = \partial \Phi_R / \partial q\,(q_0)$, which maps small pose changes "
                r"$\delta q \in \mathbb{R}^n$ to first-order residual changes $J\,\delta q \in \mathbb{R}^m$. "
                r"Factorising $J = U \Sigma V^{\mathsf T}$ produces orthogonal bases $U \in O(m)$ over rows and "
                r"$V \in O(n)$ over unknowns, linked by the descending singular values "
                r"$\sigma_1 \ge \dots \ge \sigma_{\min(m, n)} \ge 0$ via $J v_i = \sigma_i u_i$. Comparing each "
                r"$\sigma_i$ against $\mathrm{rtol}\,\sigma_1$ determines the numerical rank $r$ and separates active "
                r"directions from the two null spaces $\ker J$ and $\ker J^{\mathsf T}$.",
                notes={
                    r"Row subset $R$ (`check` vs `classify`)": r"The row count $m = \lvert R \rvert$ depends on which "
                    r"rows are selected: `check` keeps $H \cup N \cup S$ (excluding the driver $D$), whereas "
                    r"`classify` keeps all rows except deflecting springs (including $D$).",
                    r"Jacobian $J$ and mixed units": r"Each entry $J_{ik} = \partial \Phi_i / \partial q_k$ at $q_0$ "
                    r"carries row $i$'s unit divided by unknown $k$'s unit, so the singular values $\sigma_i$ inherit "
                    r"that mixed-unit scaling rather than a single physical unit.",
                    r"$U \in O(m)$ vs $V \in O(n)$": r"Both matrices are square and orthogonal "
                    r"($U^{\mathsf T} U = I_m$, $V^{\mathsf T} V = I_n$), but they live in different spaces: columns "
                    r"$u_i$ of $U$ weight rows in $\mathbb{R}^m$, while columns $v_i$ of $V$ describe pose motions in "
                    r"$\mathbb{R}^n$.",
                    r"$\ker J$ vs $\ker J^{\mathsf T}$": r"Do not swap the two null spaces. The right null space "
                    r"$\ker J \subseteq \mathbb{R}^n$ holds infinitesimal motions $\delta q$ with $J\,\delta q = 0$; "
                    r"the left null space $\ker J^{\mathsf T} \subseteq \mathbb{R}^m$ holds row weights $u$ with "
                    r"$u^{\mathsf T} J = 0$.",
                    r"$\mathrm{rtol}$ and numerical rank $r$": r"Because floating-point round-off turns exact zeros "
                    r"into tiny positive numbers, numerical rank counts singular values satisfying "
                    r"$\sigma_i > \mathrm{rtol}\,\sigma_1$. Scaling by $\sigma_1$ keeps $\mathrm{rtol} \in (0, 1)$ "
                    r"dimensionless; otkd defaults to $10^{-10}$.",
                },
            ),
            mo.md(r"""
    Linearise the rows about a pose: a small motion $\delta q$ changes the rows by
    $J\,\delta q$, with $J$ the $m \times n$ Jacobian. Every matrix factors as

    $$
    J = U \Sigma V^{\mathsf T}, \qquad J v_i = \sigma_i u_i, \qquad J^{\mathsf T} u_i = \sigma_i v_i,
    $$

    with $U$ ($m \times m$) and $V$ ($n \times n$) orthogonal and $\sigma_1 \ge \sigma_2 \ge
    \dots \ge 0$ on the diagonal of $\Sigma$. There are $\min(m, n)$ singular values. The two
    sets of vectors answer two different questions.

    - A **right** vector with $J v = 0$ is a motion of the unknowns that changes no row to
      first order: a motion the joints allow.
    - A **left** vector with $u^{\mathsf T} J = 0$ is a weighted sum of rows whose gradient is
      identically zero: a combination of equations that constrains nothing, a dependence among
      rows.

    $V$ lives in the space of unknowns, $U$ in the space of equations. A redundancy is an
    equation too many, so it is a left vector.
    """),
        ]
    )


@app.cell
def _(learn):
    nulls_q = learn.Question(
        prompt="`otkd check` ranks the two-leg corner's joint and norm rows, leaving the driver "
        "out: a $21 \\times 21$ matrix of rank 20. Its SVD shows exactly one zero singular value. "
        "That zero belongs to",
        options={
            "only the spare row: a zero singular value is a dependence among rows": (
                "A zero $\\sigma_i$ comes with both $u_i$ and $v_i$. For a square matrix of rank "
                "20 the one zero has a left vector (the spare row) and a right one (a motion)."
            ),
            "both a free motion and the spare row": (
                "Square, rank 20: $n - r = 1$ right null vector, the wheel's travel, and "
                "$m - r = 1$ left null vector, the spare row. One zero carries both."
            ),
            "only the free motion: a zero singular value is a motion": (
                "That forgets the left vector. Rank 20 with 21 rows leaves $m - r = 1$ "
                "combination of rows that says nothing, as well as the motion."
            ),
        },
        answer="both a free motion and the spare row",
        revisit="s04 §2",
    )
    nulls_pred = learn.predict(nulls_q)
    nulls_pred
    return nulls_pred, nulls_q


@app.cell
def _(CORNERS, np, rank_and_null):
    def matrices(c):
        constraint = [i for i, g in enumerate(c["groups"]) if g in ("hard", "norm", "spring")]
        return {"joint and norm rows (check)": c["J"][constraint], "equation rows (classify)": c["J"][c["constrained"]]}

    def counted(name, label, A):
        r, right, s = rank_and_null(A)
        m, n = A.shape
        return {
            "corner": name, "matrix": label, "m x n": f"{m} x {n}", "rank r": r, "values listed": len(s),
            "zeros shown": len(s) - r, "mobility n - r": n - r, "redundancy m - r": m - r,
            "smallest σ": f"{s[-1]:.1e}", "_s": s, "_right": right,
        }

    SPECTRA = [counted(name, label, A) for name, c in CORNERS.items() for label, A in matrices(c).items()]
    RTOL = 1e-10
    _two = [x for x in SPECTRA if x["corner"].endswith("two-leg") and x["matrix"].startswith("joint")][0]
    TWO_GAP = float(np.log10(_two["_s"][_two["rank r"] - 1] / _two["_s"][_two["rank r"]]))
    return RTOL, SPECTRA, TWO_GAP


@app.cell
def _(RTOL, SPECTRA, alt, learn, mo, np, nulls_pred, nulls_q, pl):
    _cols = [k for k in SPECTRA[0] if not k.startswith("_")]
    _table = "\n".join(
        ["| " + " | ".join(_cols) + " |", "|" + "---|" * len(_cols)]
        + ["| " + " | ".join(str(x[k]) for k in _cols) + " |" for x in SPECTRA]
    )
    _short = {"double-wishbone": "hinge", "double-wishbone-two-leg": "two-leg", "double-wishbone-ubj": "bushed"}
    _points = pl.DataFrame(
        [
            {"corner": _short[x["corner"]], "matrix": x["matrix"], "i": i + 1, "σ": float(max(v, 1e-18))}
            for x in SPECTRA for i, v in enumerate(x["_s"])
        ]
    )
    _rule = pl.DataFrame({"σ": [RTOL * float(np.max([x["_s"][0] for x in SPECTRA]))]})

    def _panel(label):
        dots = alt.Chart(_points.filter(pl.col("matrix") == label)).mark_point(opacity=0.8).encode(
            x=alt.X("i:Q", title="singular value number", axis=alt.Axis(tickMinStep=1, format="d")),
            y=alt.Y("σ:Q", scale=alt.Scale(type="log", domain=[1e-18, 10]), title=label,
                    axis=alt.Axis(format=".0e")),
            color=alt.Color("corner:N"), shape=alt.Shape("corner:N"),
        )
        rule = alt.Chart(_rule).mark_rule(strokeDash=[4, 4], color="#9c9c9c").encode(y="σ:Q")
        return learn.style(dots + rule, width=250, height=220)

    _chart = mo.hstack([_panel(label) for label in dict.fromkeys(_points["matrix"].to_list())])
    _hinge = [x for x in SPECTRA if x["corner"] == "double-wishbone" and x["matrix"].startswith("joint")][0]
    _v = _hinge["_right"][:, 0]
    _bodies = ", ".join(f"`{b}` {np.linalg.norm(_v[7 * i : 7 * i + 7]):.2f}" for i, b in enumerate(("lca", "uca", "up")))
    learn.reveal(
        nulls_q,
        nulls_pred.value,
        mo.vstack(
            [
                mo.md(r"""
                **Counting.** If $r$ singular values are non-zero, the last $n - r$ columns of
                $V$ span the right null space and the last $m - r$ columns of $U$ the left one.
                The list holds $\min(m, n)$ values, so it shows $\min(m, n) - r$ zeros. For a
                constraint matrix:

                $$
                \text{mobility} = n - r, \qquad \text{redundancy} = m - r, \qquad
                \text{zeros shown} = \min(m, n) - r .
                $$

                The zeros shown equal the redundancy only when $m \le n$, and the mobility only
                when $n \le m$.
                """),
                mo.md(_table),
                _chart,
                mo.md(
                    f"""
The dashed line is otkd's tolerance, $10^{{-10}}\\sigma_1$. Every value is plotted, an exact zero
clipped to 1e-18; the hinge and bushed `check` matrices are the same matrix, so their points
coincide. Read the table across: the hinge's {_hinge["m x n"]} joint and norm rows have rank
{_hinge["rank r"]}, one free motion and no zero singular value at all. The two-leg's 22 equation
rows have one spare row and also no zero. Only the two-leg's square joint and norm matrix shows a
zero, and that zero is the travel and the spare row at once.

The hinge's free motion, split by body (norm of each body's seven entries of $v$): {_bodies}.
Every body moves: it is the wheel's travel.
"""
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    rtol_exp = mo.ui.slider(-18, 0, value=-10, step=0.5, label="log10 of the rank tolerance (otkd: -10)")
    mo.vstack(
        [
            mo.md(r"""
            **Rank is a decision.** In floating point an exact zero computes as round-off, about
            $10^{-17}$ here, so rank means "singular values above $\text{rtol}\cdot\sigma_1$". The
            decision is trustworthy only if nothing changes when the tolerance moves: the
            tolerance must sit in a **gap** between the last value kept, $\sigma_r$, and the first
            discarded, $\sigma_{r+1}$. Move it and watch which verdicts survive.
            """),
            learn.figure("nb-s04-svd", height="540px"),
            rtol_exp,
        ]
    )
    return (rtol_exp,)


@app.cell
def _(RTOL, SPECTRA, TWO_GAP, mo, rtol_exp):
    _tol = 10.0**rtol_exp.value

    def _rank(s, tol):
        return int((s > tol * s[0]).sum())

    def _window(s, r):
        low = s[r] / s[0] if r < len(s) else 0.0
        return f"{low:.1e} to {s[r - 1] / s[0]:.1e}" if low else f"0 to {s[r - 1] / s[0]:.1e}"

    _tops = [x["_s"][_rank(x["_s"], RTOL) - 1] / x["_s"][0] for x in SPECTRA]
    _lines = "\n".join(
        f"| `{x['corner']}` | {x['matrix']} | {_rank(x['_s'], RTOL)} | {_rank(x['_s'], _tol)} | "
        f"{_window(x['_s'], _rank(x['_s'], RTOL))} |"
        for x in SPECTRA
    )
    mo.md(
        f"""
| corner | matrix | rank at 1e-10 | rank at 1e{rtol_exp.value:g} | tolerances giving the same rank |
|---|---|---|---|---|
{_lines}

A rank changes only once the tolerance leaves its window. Most windows run from 0 (no value to
discard) up to $\\sigma_r/\\sigma_1$, between {min(_tops):.1e} and {max(_tops):.1e} here: any
tolerance below that agrees. The
two-leg's square joint and norm matrix has a real gap, about {TWO_GAP:.0f} decades between
$\\sigma_{{20}}$ and $\\sigma_{{21}}$, and otkd's 1e-10 sits in the middle of it. Above {max(_tops):.0e}
every verdict collapses: the tolerance is then discarding genuine stiffness of the linkage.
"""
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Counting the zeros in a list of singular values and calling that the redundancy.",
                "The book's three-row planar model shows a zero because it is $3 \\times 2$ and its "
                "zero comes from $JJ^{\\mathsf T}$; otkd's $22 \\times 21$ two-leg matrix has a spare "
                "row and no zero, and its $21 \\times 21$ joint and norm matrix has a zero that is "
                "the travel as much as the spare row. A list of $\\min(m, n)$ values cannot show "
                "$m - r$ when $m > n$.",
                "compute $m - r$ and $n - r$ from the rank, and read which rows or which motion "
                "from the left or right vectors beyond the rank.",
            ),
            learn.breaks(learn.bank.breaks("s04", 2)),
        ]
    )


@app.cell
def _(alt, learn, left_null, mo, np, pl, two_leg):
    _r, _U, _s = left_null(two_leg["J_lsq"])
    _u = _U[:, 0] * np.sign(_U[np.argmax(np.abs(_U[:, 0])), 0])
    LEFT = dict(zip(two_leg["names"], _u))
    _support = {k: w for k, w in LEFT.items() if abs(w) > 1e-10}
    _r0, _U0, _ = left_null(two_leg["J"])
    _same = float(np.max(np.abs(np.abs(_U0[:, 0]) - np.abs(_u))))
    _p = two_leg["points"]
    _axis = (np.array(_p["ucar"]) - np.array(_p["ucaf"])) / np.linalg.norm(np.array(_p["ucar"]) - np.array(_p["ucaf"]))
    _bars = alt.Chart(pl.DataFrame({"row": list(_support), "weight": list(_support.values())})).mark_bar().encode(
        x=alt.X("weight:Q", title="weight in the left null vector u"), y=alt.Y("row:N", sort=None, title=None)
    )
    mo.vstack(
        [
            mo.md(
                """
                ## 3. Naming the spare row
                """
            ),
            learn.setting(
                "Given the two-leg corner's rows $\\Phi(\\cdot, \\theta) : \\mathbb{R}^{21} \\to "
                "\\mathbb{R}^{22}$ at $\\theta = 0.1$ rad and their least-squares solution $q^\\star$, "
                "let $J = \\partial\\Phi/\\partial q\\,(q^\\star)$. Find a unit $u \\in \\ker J^{\\mathsf T}$ "
                "and the rows it names; for each row $i$, the rank and condition number of $J_{(i)}$; "
                "and how $q^\\star$ compares with the square solution $q_{\\mathrm{sq}}$ and with the "
                "hinge corner's solution $q_{\\mathrm{hinge}}$.",
                ("\\theta", "\\mathbb{R}", "the drive, 0.1 rad"),
                ("q^\\star", "\\mathbb{R}^{21}", "least-squares solution: minimises "
                 "$\\tfrac12 \\lVert \\Phi(q, \\theta) \\rVert^2$ (m and dimensionless)"),
                ("J", "\\mathbb{R}^{22 \\times 21}", "the Jacobian of all 22 rows at $q^\\star$"),
                ("j_i", "\\mathbb{R}^{21}", "row $i$ of $J$, as a column; $i \\in \\{1, \\dots, 22\\}$"),
                ("u", "\\mathbb{R}^{22}", "a left null vector, $\\lVert u \\rVert = 1$, sign fixed so its "
                 "largest entry is positive; weights, dimensionless"),
                ("I", "\\subseteq \\{1, \\dots, 22\\}", "the rows named: $\\lvert u_i \\rvert > 10^{-10}$, "
                 "the tolerance `diagnose` uses"),
                ("J_{(i)}", "\\mathbb{R}^{21 \\times 21}", "$J$ with row $i$ deleted"),
                ("\\kappa", "[1, \\infty]", "condition number $\\sigma_1/\\sigma_{r}$, dimensionless"),
                ("a", "\\mathbb{R}^{3}", "unit vector of the upper arm's axis, from `ucaf` to `ucar`"),
                ("q_{\\mathrm{sq}}", "\\mathbb{R}^{21}", "Newton's solution with `uca-front.ty` dropped"),
                ("q_{\\mathrm{hinge}}", "\\mathbb{R}^{21}", "Newton's solution of the hinge corner at the "
                 "same $\\theta$"),
                connects=r"At drive $\theta = 0.1$ rad, solving the two-leg corner's 22 rows by least squares gives a "
                r"pose $q^\star \in \mathbb{R}^{21}$ and the $22 \times 21$ Jacobian $J$ with rows $j_i^{\mathsf T}$. "
                r"A unit left null vector $u \in \ker J^{\mathsf T}$ picks out the index set $I$ of rows with "
                r"$\lvert u_i \rvert > 10^{-10}$, whose weights we read against the upper arm's axis $a$. Deleting a "
                r"single row $i$ leaves a square $21 \times 21$ Jacobian $J_{(i)}$ with condition number $\kappa$, and "
                r"solving the reduced square system by Newton gives $q_{\mathrm{sq}}$ to compare with $q^\star$ and "
                r"with the hinge corner's pose $q_{\mathrm{hinge}}$.",
                notes={
                    r"$q^\star$, $q_{\mathrm{sq}}$, and $q_{\mathrm{hinge}}$": r"All three are 21-coordinate poses at "
                    r"the same drive $\theta = 0.1$ rad, obtained by three routes: least squares on all 22 two-leg "
                    r"rows ($q^\star$), Newton on the 21 two-leg rows after dropping `uca-front.ty` ($q_{\mathrm{sq}}$), "
                    r"and Newton on the 21-row hinge corner ($q_{\mathrm{hinge}}$).",
                    r"Row vector $j_i$ vs matrix $J$": r"Each $j_i \in \mathbb{R}^{21}$ is row $i$ of "
                    r"$J \in \mathbb{R}^{22 \times 21}$ written as a column, so row $i$ is $j_i^{\mathsf T}$. The "
                    r"left-null equation $u^{\mathsf T} J = 0$ then reads $\sum_{i=1}^{22} u_i j_i^{\mathsf T} = 0$.",
                    r"Sign of $u$ and named rows $I$": r"A unit left null vector is defined only up to an overall sign "
                    r"$\pm 1$; choosing its largest-magnitude entry to be positive fixes the plot. The support set "
                    r"$I = \{i : \lvert u_i \rvert > 10^{-10}\}$ uses `diagnose`'s cutoff to ignore round-off weights.",
                    r"$J_{(i)}$ and $\kappa$": r"Deleting row $i$ from $J$ produces the square $21 \times 21$ matrix "
                    r"$J_{(i)}$, with subscript $(i)$ marking the omitted row. Its dimensionless condition number "
                    r"$\kappa = \sigma_1 / \sigma_r$ uses the retained singular values (all 21 when $J_{(i)}$ has "
                    r"full rank) to measure sensitivity of the square step.",
                    r"Upper-arm axis $a$": r"The dimensionless unit vector $a \in \mathbb{R}^3$ points from front "
                    r"pivot `ucaf` to rear pivot `ucar` in world coordinates at the design geometry, giving the "
                    r"direction joining the upper arm's two spherical joints.",
                },
            ),
            mo.md(
                rf"""
Solve the two-leg corner by least squares at a lower-arm angle of 0.1 rad and take the SVD of all
{len(two_leg["names"])} rows at the answer. The rank is {_r}, so there is {len(two_leg["names"]) - _r}
left null vector $u$. Its non-zero weights (above 1e-10, the tolerance `diagnose` uses to name rows):
"""
            ),
            learn.style(_bars, width=420, height=150),
            mo.md(
                rf"""
$\|u^{{\mathsf T}} J\|_\infty$ = {np.max(np.abs(_u @ two_leg["J_lsq"])):.1e}: a combination of five
rows that is zero, which you can check by hand. At the design pose the same vector comes back to
{_same:.0e}, so the dependence does not depend on the pose.

**Why these five.** Each ball joint pins one point of the upper arm, three rows each. Two pinned
points of a rigid body are a fixed distance apart, and the arm's unit-quaternion row `uca.unit`
already says the arm is rigid. So the component of the two pins *along the line joining them*
restates a length the model knows. That line is the arm's axis, from `ucaf` to `ucar`:
$a = ({_axis[0]:.4f}, {_axis[1]:.4f}, {_axis[2]:.4f})$. The weights follow it: the `tz` to `ty` ratio
is {LEFT["uca-front.tz"] / LEFT["uca-front.ty"]:.4f} and the axis's $z$ to $y$ ratio is
{_axis[2] / _axis[1]:.4f}. Front and rear carry opposite signs because it is their *difference*
that measures the distance between the pins; each pin's `ty` and `tz` weights are in the ratio
of $a_y$ to $a_z$.
"""
            ),
        ]
    )
    return (LEFT,)


@app.cell
def _(learn):
    drop_q = learn.Question(
        prompt="Any one of the five named rows can be dropped to make the system square, and the "
        "answer is the same. Drop `uca-front.tz` (weight about 0.035) instead of `uca-front.ty` "
        "(about 0.70). The condition number of the square system that remains is",
        options={
            "about the same: the same answer means the same conditioning": (
                "The answer is the same in exact arithmetic, but the matrices differ. What "
                "remains after dropping `tz` still holds most of the dependence."
            ),
            "about ten times larger": (
                "Dropping a row with a small weight leaves the strongly dependent rows behind, "
                "nearly, not exactly, dependent: the bound below forces a small $\\sigma_{\\min}$."
            ),
            "infinite: dropping tz removes a real constraint": (
                "Every row in the support of $u$ is replaceable: dropping it gives rank 21. Only "
                "rows outside the support carry a constraint nothing else states."
            ),
        },
        answer="about ten times larger",
        revisit="s04 §3",
    )
    drop_pred = learn.predict(drop_q)
    drop_pred
    return drop_pred, drop_q


@app.cell
def _(LEFT, drop_pred, drop_q, learn, mo, np, two_leg):
    _J = two_leg["J_lsq"]
    _names = two_leg["names"]

    def _after(i):
        s = np.linalg.svd(np.delete(_J, i, axis=0), compute_uv=False)
        r = int((s > 1e-10 * s[0]).sum())
        u = abs(LEFT[_names[i]])
        bound = u * np.linalg.norm(_J[i]) / np.sqrt(1 - u**2)
        return r, s[0] / s[r - 1], s[-1], bound

    DROPS = {name: _after(i) for i, name in enumerate(_names)}
    _support = [n for n in _names if abs(LEFT[n]) > 1e-10]
    _lines = "\n".join(
        f"| `{n}` | {abs(LEFT[n]):.3f} | {DROPS[n][0]} | {DROPS[n][1]:.1f} | {DROPS[n][2]:.2e} | {DROPS[n][3]:.2e} |"
        for n in sorted(_support, key=lambda n: -abs(LEFT[n]))
    )
    _under = sum(1 for n in _names if n not in _support and DROPS[n][0] < two_leg["n"])
    _shown = learn.reveal(
        drop_q,
        drop_pred.value,
        mo.md(
            rf"""
**Why.** Write $j_i^{{\mathsf T}}$ for row $i$ of $J$. Since $\sum_k u_k j_k^{{\mathsf T}} = 0$, deleting
row $i$ leaves $u'$ (that is, $u$ without entry $i$, of length $\sqrt{{1 - u_i^2}}$) with
$u'^{{\mathsf T}} J' = -u_i\, j_i^{{\mathsf T}}$. For the square $J'$ that gives

$$
\sigma_{{\min}}(J') \le \frac{{|u_i|\,\|j_i\|}}{{\sqrt{{1 - u_i^2}}}} .
$$

A row that hardly takes part in the dependence leaves the others almost dependent.

| row dropped | weight $\lvert u_i \rvert$ | rank after | condition $\sigma_1/\sigma_{{21}}$ | $\sigma_{{\min}}$ after | bound |
|---|---|---|---|---|---|
{_lines}

Dropping either `tz` row multiplies the condition number by
{DROPS["uca-front.tz"][1] / DROPS["uca-front.ty"][1]:.1f}. Dropping any one of the other
{len(_names) - len(_support)} rows instead leaves rank {two_leg["n"] - 1} in {_under} of {len(_names) - len(_support)} cases: a real constraint removed, an under-determined model that otkd
refuses. "Which member is removed is arbitrary" (the comment in `study-square.yaml`) holds for
the answer, not for the conditioning: drop the row with the largest weight.
"""
        ),
    )
    _shown
    return (DROPS,)


@app.cell
def _(hinge, learn, mo, np, same_pred, same_q, two_leg):
    _sq = float(np.max(np.abs(two_leg["q_sq"] - two_leg["q_lsq"])))
    _hinge = float(np.max(np.abs(two_leg["q_lsq"] - hinge["q_drive"])))
    mo.vstack(
        [
            mo.md(
                "**Drop it, and compare.** `study-square.yaml` drops `uca-front.ty`; otkd then "
                "classifies the 21 remaining rows as square and solves them by Newton."
            ),
            learn.source_file(
                "solvers/otkd/examples/double-wishbone-two-leg/study-square.yaml", language="yaml", start=1, end=9
            ),
            learn.reveal(
                same_q,
                same_pred.value,
                mo.md(
                    f"""
At 0.1 rad, all 21 pose coordinates:

| comparison | largest difference |
|---|---|
| two-leg, least squares on 22 rows, against two-leg, Newton with `uca-front.ty` dropped | {_sq:.1e} |
| two-leg, least squares, against the hinge corner, Newton | {_hinge:.1e} |

The least-squares residual history is {", ".join(f"{x:.1e}" for x in two_leg["lsq"])}, final
cost {two_leg["cost"]:.1e}: every row holds to round-off, so the spare row agrees with the rest.
(The cost is evidence that the rows are consistent, not that the answer is right; the
comparison is.) And the two-leg corner is the hinge corner to the solvers' tolerance: two pinned
points on a rigid arm allow exactly a hinge's rotation. **The redundancy was ours**: the
mechanism has none; the equations restate the arm's length once more than needed.
"""
                ),
            ),
        ]
    )


@app.cell
def _(diagnose, learn, mo):
    mo.vstack(
        [
            learn.source(
                diagnose,
                note="`diagnose` is this section in one function: one SVD, one tolerance for the "
                "rank and for naming rows, and names rather than indices.",
            ),
            learn.breaks(learn.bank.breaks("s04", 3)),
        ]
    )


@app.cell
def _(System, learn, mo, rank_and_null):
    soft_switch = mo.ui.switch(label="set the bush's three compliances to zero")
    mo.vstack(
        [
            mo.md(
                """
                ## 4. Choosing the solve: `System.classify`
                """
            ),
            learn.setting(
                "Given a corner's rows $\\Phi$, its compliances $c$ and the design pose $q_0$, find the "
                "class $\\operatorname{classify} \\in \\{\\text{square}, \\text{redundant}, \\text{under}, "
                "\\text{equilibrium}\\}$ from the deflecting springs $S_c$ and the rank $r$ of $J_E$.",
                ("n", "\\mathbb{N}", "the number of unknowns, 21"),
                ("q_0", "\\mathbb{R}^{n}", "the design pose, where `classify` looks"),
                ("c", "\\mathbb{R}_{\\ge 0}^{\\lvert S \\rvert}", "compliance of each spring row, m/N; "
                 "the bushed corner's three are those of `uca-up` in $x, y, z$"),
                ("S_c", "\\subseteq S", "deflecting springs: spring rows with $c_i > 0$"),
                ("E", "\\subseteq \\{1, \\dots, \\lvert \\Phi \\rvert\\}", "the equation rows: every "
                 "row not in $S_c$, the driver included"),
                ("J_E", "\\mathbb{R}^{\\lvert E \\rvert \\times n}", "the Jacobian of the equation rows at $q_0$"),
                ("r", "\\{0, \\dots, n\\}", "the rank of $J_E$ at $\\mathrm{rtol} = 10^{-10}$"),
                connects=r"At the design pose $q_0$, `System.classify` first reads the compliance vector $c$ on the "
                r"spring rows $S$ to find the deflecting springs $S_c = \{i \in S : c_i > 0\}$ and excludes them from "
                r"the equation rows $E$. It then builds the Jacobian $J_E \in \mathbb{R}^{\lvert E \rvert \times n}$ "
                r"of those equation rows (driver included) and computes its numerical rank $r$ at "
                r"$\mathrm{rtol} = 10^{-10}$. Together, $S_c$, $\lvert E \rvert$, $r$, and $n$ assign the corner to "
                r"one of four solver classes: `equilibrium`, `under`, `square`, or `redundant`.",
                notes={
                    r"Compliance $c$ and deflecting springs $S_c$": r"Each compliance $c_i \ge 0$ is in m/N (deflection "
                    r"per unit force, the reciprocal of stiffness). Rows with $c_i > 0$ belong to $S_c$ and deflect "
                    r"under load; setting $c_i = 0$ removes a row from $S_c$ so it acts as a rigid equation again.",
                    r"Equation rows $E$ vs `check` rows": r"Whereas `otkd check` in §2 drops the driver $D$ and keeps "
                    r"all springs, `classify` drops only the deflecting springs $S_c$ and keeps the driver inside $E$, "
                    r"so $\lvert E \rvert = \lvert \Phi \rvert - \lvert S_c \rvert$.",
                    r"$J_E$ and rank $r$ at $q_0$": r"The Jacobian $J_E$ has shape $\lvert E \rvert \times n$ with "
                    r"$n = 21$, evaluated once at the design pose $q_0$; its rank $r \le \min(\lvert E \rvert, n)$ is "
                    r"computed at otkd's relative tolerance $\mathrm{rtol} = 10^{-10}$.",
                    r"Single-pose scope at $q_0$": r"Because `classify` evaluates $J_E$ only at $q_0$, its verdict "
                    r"reflects the design pose alone and cannot detect a rank drop that arises elsewhere in a sweep.",
                },
            ),
            mo.md(r"""
            M03 §6 showed this function on a toy matrix. It runs once, at the design pose $q_0$,
            on the **equation rows**: every row except a spring that deflects. A spring with zero
            compliance is a rigid row again. Then: any deflecting spring means `equilibrium`
            (minimise the energy subject to the rest); otherwise rank below $n$ is `under` and
            refused, rows equal to rank is `square` (Newton), and more rows than rank is
            `redundant` (least squares, then `diagnose`).
            """),
            learn.source(System.classify, rank_and_null),
            soft_switch,
        ]
    )
    return (soft_switch,)


@app.cell
def _(CORNERS, bushed, hinge, learn, mo, np, rank_and_null, soft_switch):
    _solver = {"square": "Newton", "redundant": "least squares, then diagnose", "under": "refuse",
               "equilibrium": "minimise the energy subject to the rigid rows"}

    def _row(name, c):
        springs = sum(1 for g in c["groups"] if g == "spring")
        rigid = soft_switch.value and springs
        rows = list(range(len(c["names"]))) if rigid else c["constrained"]
        r, _, _ = rank_and_null(c["J"][rows])
        verdict = c.get("rigid_class") if rigid else c["class"]
        return f"| `{name}` | {0 if rigid else springs} | {len(rows)} | {r} | {c['n']} | **{verdict}** | {_solver[verdict]} |"

    _same = float(np.max(np.abs(bushed["J"] - hinge["J"])))
    _soft = ", ".join(f"`{k}` {v:.0e} m/N" for k, v in bushed["compliance"].items())
    mo.vstack(
        [
            mo.md(
                """
| corner | deflecting springs | equation rows | rank | $n$ | `classify` | solver |
|---|---|---|---|---|---|---|
"""
                + "\n".join(_row(n, c) for n, c in CORNERS.items())
                + f"""

**What the bush changes.** The bushed corner's 21 rows are the hinge corner's 21 rows: the two
Jacobians at $q_0$ differ by {"exactly 0" if _same == 0 else f"{_same:.1e}"}. A bush changes no equation, only the role of three of
them ({_soft}). Taken out of the equation rows, they leave 18 rows of rank 18, three short of
$n$: by the rank test alone the corner is under-determined, with three free motions, the bush's
translations. `classify` asks about springs *before* it asks about rank, because those motions
are closed by the energy, not by an equation. Turn the switch: with zero compliance the springs
are rigid rows again and the verdict is the hinge corner's.

`classify` looks once, at $q_0$. Nothing in it can see a pose elsewhere in the sweep where the
square system loses rank. That is the next section.
"""
            ),
            learn.breaks(learn.bank.breaks("s04", 4)),
        ]
    )


@app.cell
def _(hinge, learn, mo):
    _lo, _hi = hinge["bracket"]
    _heading = mo.md(
        """
        ## 5. A toggle: where a singular value falls to zero
        """
    )
    _setting = learn.setting(
        "Given the hinge corner's square rows $\\Phi(\\cdot, \\theta) : \\mathbb{R}^{21} \\to "
        "\\mathbb{R}^{21}$, let $\\theta^*$ be the largest drive for which $\\Phi(q, \\theta) = 0$ has a "
        "solution reached continuously from $q_0$. For $\\delta = \\theta^* - \\theta \\in "
        "[10^{-9}, 10^{-1}]$ rad, find $\\sigma_{\\min}$ and $\\kappa$ of $J$ at the solution $q(\\theta)$, "
        "and the residual history of Newton started from $q(\\theta^* - 0.05)$; and at $\\theta^*$, "
        "the singular vectors of $\\sigma_{\\min}$.",
        ("\\theta, \\theta^*", "\\mathbb{R}", "the drive and its largest feasible value, rad"),
        ("\\delta", "(0, \\infty)", "distance to the fold, $\\theta^* - \\theta$, rad"),
        ("q(\\theta)", "\\mathbb{R}^{21}", "the solution followed continuously from $q_0$"),
        ("J", "\\mathbb{R}^{21 \\times 21}", "$\\partial \\Phi / \\partial q$ at $q(\\theta)$, all 21 rows "
         "including the driver"),
        ("\\sigma_1, \\sigma_{\\min}", "\\mathbb{R}_{\\ge 0}", "the largest and smallest singular values of $J$"),
        ("\\kappa", "[1, \\infty]", "condition number $\\sigma_1 / \\sigma_{\\min}$, dimensionless"),
        ("s", "\\mathbb{R}", "arc length along the solution curve $(q(s), \\theta(s))$, mixed units"),
        ("c", "\\mathbb{R}", "a constant of the curve near the fold"),
        ("q_k", "\\mathbb{R}^{21}", "Newton's iterate at step $k \\in \\mathbb{N}$"),
        ("\\lVert \\Phi(q_k) \\rVert_\\infty", "\\mathbb{R}_{\\ge 0}", "the residual Newton reports, in row units"),
        ("u, v", "\\mathbb{R}^{21}", "left and right singular vectors of $\\sigma_{\\min}$ at $\\theta^*$"),
        ("\\epsilon", "\\mathbb{R}", "machine epsilon, about 2.2e-16"),
        connects=r"As the drive $\theta$ approaches the fold limit $\theta^*$ from below with gap "
        r"$\delta = \theta^* - \theta > 0$, following the continuous solution branch $q(\theta)$ (parametrised along "
        r"the curve by arc length $s$, with local curve constant $c$) gives a $21 \times 21$ Jacobian $J$ whose "
        r"extreme singular values $\sigma_1, \sigma_{\min}$ set $\kappa = \sigma_1 / \sigma_{\min}$ and limit pose "
        r"accuracy relative to $\epsilon$. Starting Newton from $q(\theta^* - 0.05)$ generates iterates $q_k$ tracked "
        r"by the max-norm residual $\lVert \Phi(q_k) \rVert_\infty$, while at $\theta^*$ itself the singular vectors "
        r"$u, v$ of $\sigma_{\min}$ reveal the critical row dependence and free motion.",
        notes={
            r"$\theta^*$ and $\delta = \theta^* - \theta$": r"Here $\theta^*$ (rad) is the largest drive angle reached "
            r"continuously from $q_0$ on this assembly branch; past $\theta^*$ no nearby solution exists. The positive "
            r"distance $\delta \in [10^{-9}, 10^{-1}]$ rad measures how close $\theta$ sits below that fold.",
            r"$J$, $\sigma_1$, $\sigma_{\min}$, and $\kappa$": r"With the driver included, the hinge corner's Jacobian "
            r"$J = \partial \Phi / \partial q$ at $q(\theta)$ is square ($21 \times 21$) with singular values "
            r"$\sigma_1 \ge \dots \ge \sigma_{21} = \sigma_{\min} \ge 0$. The dimensionless ratio "
            r"$\kappa = \sigma_1 / \sigma_{\min} \in [1, \infty]$ grows without bound as $\sigma_{\min} \to 0$.",
            r"Arc length $s$ and curve constant $c$": r"Near $\theta^*$, parametrising the solution locus "
            r"$(q(s), \theta(s))$ by arc length $s$ stays smooth where the curve turns back in $\theta$, and $c$ is a "
            r"local geometry constant of that turn. Because $q$ and $\theta$ carry mixed units, $s$ has mixed units too.",
            r"Iterates $q_k$, $\lVert \Phi(q_k) \rVert_\infty$, and $\epsilon$": r"Every Newton run starts from the "
            r"same pose $q(\theta^* - 0.05)$ and tracks the largest absolute row entry $\lVert \Phi(q_k) \rVert_\infty$ "
            r"across all 21 rows (in their own units); machine epsilon $\epsilon \approx 2.2 \times 10^{-16}$ sets the "
            r"round-off scale against which $\kappa \epsilon$ bounds pose accuracy.",
            r"Singular vectors $u, v$ at $\theta^*$": r"At the fold, $u \in \mathbb{R}^{21}$ (left) and "
            r"$v \in \mathbb{R}^{21}$ (right) are the unit singular vectors paired with $\sigma_{\min}$: as in §2, "
            r"$v$ describes an infinitesimal pose motion and $u$ weights the 21 rows, driver included.",
        },
    )
    _body = mo.md(
        rf"""
Drive the hinge corner's lower arm well past its travel (the study sweeps ±0.1 rad). Stepping
the angle by 0.05 rad and starting each Newton solve from the last pose, otkd's Newton
converges at {_lo:.2f} rad and fails at {_hi:.2f} rad. Somewhere between lies the largest
angle $\theta^*$ at which the corner can be assembled at all. Call the distance to it
$\delta = \theta^* - \theta$. At $\theta^*$ the square $21 \times 21$ Jacobian is singular:
the solution curve turns back, and the driver row, which sets the angle, stops being
independent of the joints.
"""
    )
    mo.vstack([_heading, _setting, _body])


@app.cell
def _(learn):
    fold_q = learn.Question(
        prompt="As $\\delta \\to 0$, the smallest singular value of the square Jacobian falls like",
        options={
            "delta": (
                "It is linear in the distance $s$ along the solution curve, not in $\\delta$. At a "
                "fold the angle changes only to second order in $s$: $\\delta \\approx c s^2$."
            ),
            "the square root of delta": (
                "$\\delta \\approx c s^2$ at the turning point and $\\sigma_{\\min}$ is linear in "
                "$s$, so $\\sigma_{\\min} \\propto \\sqrt\\delta$: slope 1/2 on log–log axes."
            ),
            "delta squared": (
                "That would make $\\sigma_{\\min}$ vanish faster than $\\delta$. It tracks the "
                "distance along the curve, which shrinks more slowly than $\\delta$."
            ),
        },
        answer="the square root of delta",
        revisit="s04 §5",
    )
    fold_pred = learn.predict(fold_q)
    fold_pred
    return fold_pred, fold_q


@app.cell
def _(alt, fold_pred, fold_q, hinge, learn, math, mo, np, pl):
    _a = hinge["approach"]
    _delta = np.array([10.0 ** -x["k"] for x in _a])
    _smin = np.array([x["smin"] for x in _a])
    _cond = np.array([x["smax"] / x["smin"] for x in _a])
    SLOPE = float(np.polyfit(np.log10(_delta), np.log10(_smin), 1)[0])
    _long = pl.DataFrame(
        {"δ": np.concatenate([_delta, _delta]), "value": np.concatenate([_smin, _cond]),
         "quantity": ["smallest singular value"] * len(_a) + ["condition number"] * len(_a)}
    )
    _chart = alt.Chart(_long).mark_line(point=True).encode(
        x=alt.X("δ:Q", scale=alt.Scale(type="log", reverse=True), title="δ = θ* − θ (rad)"),
        y=alt.Y("value:Q", scale=alt.Scale(type="log"), title=None, axis=alt.Axis(format=".0e")),
        color="quantity:N",
    )
    learn.reveal(
        fold_q,
        fold_pred.value,
        mo.vstack(
            [
                learn.style(_chart, height=240),
                mo.md(
                    rf"""
$\theta^* = {hinge["fold"]:.10f}$ rad, about {math.degrees(hinge["fold"]):.1f}°, found by the secant
method on $\sigma_{{\min}}^2(\theta)$, which is nearly linear in $\theta$ for exactly this reason.
The fitted slope of $\log\sigma_{{\min}}$ against $\log\delta$ is **{SLOPE:.3f}**; the
condition number rises with slope $-1/2$, from {_cond[0]:.0f} at $\delta$ = 1e-1 to
{_cond[-1]:.1e} at $\delta$ = 1e-9.

**Why one half.** Along the solution curve $q(s)$, parametrised by arc length, the rows
$\Phi(q(s), \theta(s)) = 0$ hold identically. At the fold $\theta$ is at a maximum, so
$\theta^* - \theta \approx c\,s^2$, while $\sigma_{{\min}}(J(q(s)))$, a smooth function crossing
zero, is linear in $s$. Eliminate $s$: $\sigma_{{\min}} \propto \sqrt\delta$, and
$\kappa = \sigma_1/\sigma_{{\min}} \propto \delta^{{-1/2}}$. M03 §3's bound then says a round-off
residual buys a pose accurate only to about $\kappa\epsilon$: about
{_cond[-1] * np.finfo(float).eps:.0e} at $\delta$ = 1e-9.
"""
                ),
            ]
        ),
    )
    return (SLOPE,)


@app.cell
def _(mo):
    delta_exp = mo.ui.slider(-9, -1, value=-6, step=0.5, label="log10 of δ, the distance to the fold (rad)")
    mo.vstack(
        [
            mo.md(r"""
            **Newton on the way in.** Each solve starts from the pose at $\theta^* - 0.05$, as a
            sweep frame would, and runs otkd's own `newton`. Move $\delta$ towards the fold.
            """),
            delta_exp,
        ]
    )
    return (delta_exp,)


@app.cell
def _(alt, delta_exp, hinge, learn, mo, np, pl):
    _pick = [x for x in hinge["approach"] if abs(x["k"] + delta_exp.value) < 1e-9][0]
    _far = hinge["approach"][0]
    _hist = pl.DataFrame(
        [{"step": i, "residual": max(v, 1e-17), "δ": f"1e-{x['k']:g}"} for x in (_far, _pick) for i, v in enumerate(x["history"])]
    )
    _h = np.array(_pick["history"])
    _ratios = _h[1:] / _h[:-1]
    _delta = 10.0 ** delta_exp.value
    _slow = _ratios[(_h[1:] > 10 * _delta) & (_h[1:] < 1e-4)]
    _last = np.array(hinge["approach"][-1]["history"])
    _last_slow = (_last[1:] / _last[:-1])[(_last[1:] > 1e-8) & (_last[1:] < 1e-4)]
    _chart = alt.Chart(_hist).mark_line(point=True).encode(
        x=alt.X("step:Q", title="Newton step", axis=alt.Axis(tickMinStep=1, format="d")),
        y=alt.Y("residual:Q", scale=alt.Scale(type="log"), title="max |Φ|", axis=alt.Axis(format=".0e")),
        color="δ:N",
    )
    mo.vstack(
        [
            learn.style(_chart, height=230),
            mo.md(
                f"""
At $\\delta$ = 1e{delta_exp.value:+.1f}: **{_pick["steps"]} steps** (against {_far["steps"]} at 1e-1),
$\\sigma_{{\\min}}$ = {_pick["smin"]:.2e}, condition number {_pick["smax"] / _pick["smin"]:.2e}.
Residual ratios step to step: {", ".join(f"{x:.2f}" for x in _ratios)}.
{"While the residual lies between 10δ and 1e-4 the median ratio is **" + f"{np.median(_slow):.2f}" + "**." if len(_slow) else "No step has a residual between 10δ and 1e-4 at this distance."}
At $\\delta$ = 1e-9 that median is {np.median(_last_slow):.2f}.

This is M02 §4's multiple root in 21 dimensions. Near the fold the root is nearly double, the
residual behaves like the square of the pose error, and Newton removes only half the error per
step: a residual ratio near 1/4, while the residual is still large next to $\\delta$. The quadratic finish returns only once the error is smaller than
the distance to the other branch, which shrinks like $\\sqrt\\delta$. So the slow phase lengthens
as the fold nears: {hinge["approach"][0]["steps"]} steps at 1e-1, {hinge["approach"][-1]["steps"]} at 1e-9.
"""
            ),
        ]
    )


@app.cell
def _(hinge, learn, mo, np):
    _f = hinge["at_fold"]
    _v = _f["right"]
    _bodies = ", ".join(f"`{b}` {np.linalg.norm(_v[7 * i : 7 * i + 7]):.1e}" for i, b in enumerate(("lca", "uca", "up")))
    _speed = ", ".join(f"`{k}` {v:.1e}" for k, v in _f["speed"].items())
    _dense = int(np.sum(np.abs(_f["left"]) > 1e-10))
    _driver = abs(_f["left"][hinge["names"].index("lca-ground.rz")])
    _s0 = np.linalg.svd(hinge["J"], compute_uv=False)
    mo.vstack(
        [
            mo.md(
                rf"""
**What is singular at the fold.** At $\theta^*$, Newton's residual is {_f["residual"]:.1e} and
$\sigma_{{\min}}$ = {_f["s"][-1]:.1e} against $\sigma_1$ = {_f["s"][0]:.2f}.

- *The right vector, a motion the rows allow.* Split by body: {_bodies}. Only the upright moves.
  Rates at which its points move along it: {_speed}. The two ball joints stay put and the
  tie-rod end moves: the upright spins about the line through its ball joints, the steering
  axis. That spin is the freedom the tie rod controls, and here the tie rod has lost its grip:
  the cosine between the tie rod and the velocity of its outer end is {_f["cos"]:.1e}, so a small
  spin does not change the tie rod's length to first order.
- *The left vector, a dependence among the rows.* It has weight above 1e-10 on {_dense} of the
  {len(_f["left"])} rows; the driver row's weight is {_driver:.2f}. Yet the rows are consistent: Newton reached
  {_f["residual"]:.0e}. A dense left vector is not by itself a conflict; the residual decides.
- *Past the fold.* At $\theta^* + 10^{{-3}}$ otkd's Newton, capped at 20 steps, raises: "{_f["beyond"]}". No pose
  satisfies the rows; the residual stalls at a floor, the signature of an inconsistent system.

None of this shows at $q_0$, where `classify` looked: the condition number there is
{_s0[0] / _s0[-1]:.1f}. The fold sits about {np.degrees(hinge["fold"]):.0f}° from it, far outside the
study's ±0.1 rad, which is why the corner is safe to sweep. A study that drove further would
see Newton's step count climb first.
"""
            ),
            learn.watch_out(
                "Reading a converged Newton solve near a toggle as an accurate pose.",
                "The residual reaches round-off at every $\\delta$ here, but the pose is only as "
                "good as $\\kappa\\epsilon$, and $\\kappa$ grows like $\\delta^{-1/2}$. A residual "
                "of 1e-16 at $\\kappa$ = 1e6 is a pose good to about ten digits, not sixteen.",
                "report $\\sigma_{\\min}/\\sigma_1$ with every frame, and treat a climbing Newton "
                "step count as a warning that a fold is near.",
            ),
            learn.breaks(learn.bank.breaks("s04", 5)),
        ]
    )


@app.cell
def _(LEFT, learn, mo, np, two_leg):
    _j = float(np.linalg.norm(two_leg["J_lsq"][two_leg["names"].index("uca-front.tz")]))
    PRACTICE_A = (abs(LEFT["uca-front.tz"]), _j)
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** Bound $\\sigma_{\\min}$ of the square system left "
        f"when `uca-front.tz` is dropped. Its weight is $|u_i|$ = {PRACTICE_A[0]:.4f} and its row "
        f"has $\\|j_i\\|$ = {PRACTICE_A[1]:.4f}. The bound is "
        "$|u_i|\\,\\|j_i\\| / \\sqrt{1 - u_i^2} = \\;?$ Enter it.",
        step=0.0001,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return PRACTICE_A, faded_a


@app.cell
def _(DROPS, PRACTICE_A, faded_a, hinge, learn, np):
    _u, _j = PRACTICE_A
    _bound = _u * _j / np.sqrt(1 - _u**2)
    _measured = DROPS["uca-front.tz"][2]
    _hinge = np.linalg.svd(hinge["J"], compute_uv=False)[-1]
    learn.check(
        faded_a.value,
        answer=_u * _j / np.sqrt(1 - _u**2),
        tolerance=0.0005,
        worked=f"${_u:.4f} \\times {_j:.4f} / \\sqrt{{1 - {_u:.4f}^2}} = {_u * _j / np.sqrt(1 - _u**2):.4f}$. "
        f"The measured $\\sigma_{{\\min}}$ after the drop is {_measured:.4f}, {_bound / _measured:.1f} times "
        f"below the bound, and {_hinge / _measured:.1f} times below the hinge corner's smallest value, "
        f"{_hinge:.4f}. The bound is loose; the small weight is what it captures.",
    )


@app.cell
def _(hinge, learn, mo):
    PRACTICE_B = {x["k"]: x["smin"] for x in hinge["approach"]}
    faded_b = learn.numeric(
        "**Practice B (with a hint).** At $\\delta$ = 1e-4 the hinge corner's smallest singular "
        f"value is {PRACTICE_B[4.0]:.3e}. Predict it at $\\delta$ = 1e-8. Enter "
        "$\\sigma_{\\min} \\times 10^6$.",
        step=0.01,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "$\\sigma_{\\min} \\propto \\sqrt\\delta$ near a fold.",
                "$\\delta$ falls by $10^4$, so $\\sigma_{\\min}$ falls by $\\sqrt{10^4} = 100$.",
            ),
        ]
    )
    return PRACTICE_B, faded_b


@app.cell
def _(PRACTICE_B, faded_b, learn):
    learn.check(
        faded_b.value,
        answer=PRACTICE_B[4.0] / 100 * 1e6,
        tolerance=0.2,
        worked=f"{PRACTICE_B[4.0]:.3e} / 100 = {PRACTICE_B[4.0] / 100:.3e}, so enter "
        f"{PRACTICE_B[4.0] / 100 * 1e6:.2f}. otkd measures {PRACTICE_B[8.0]:.3e} at $\\delta$ = 1e-8.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** On the fold itself the root is exactly double. From a pose "
        "error of 1e-3, how many Newton steps until the error is below 1e-9?",
        step=1,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn, math):
    learn.check(
        faded_c.value,
        answer=math.ceil(math.log2(1e-3 / 1e-9)),
        tolerance=0.5,
        worked="At a double root each step halves the error (M02 §4), so $n$ steps give a factor "
        "$2^n$. $2^n \\ge 10^6$ needs $n \\ge \\log_2 10^6 \\approx 19.9$: **20 steps**, against about "
        "three for a simple root from the same start.",
    )


@app.cell
def _(learn, mo):
    MIXED = [
        learn.Question(
            prompt="Which method, and why? A sweep's Newton step count climbs from 4 to 15 near "
            "the end of the travel, and in the middle steps the residual falls by about 4 each time.",
            options={
                "Switch to least squares: the model has become redundant": (
                    "The rows are still consistent and square. The slowdown is a near-singular "
                    "Jacobian at one pose, not a spare row; least squares has the same singularity."
                ),
                "Keep Newton, and watch the smallest singular value: a fold is near": (
                    "A residual ratio of 1/4 is a double root (M02 §4). Track $\\sigma_{\\min}$ "
                    "against the drive; past the fold there is no assembly at all."
                ),
                "Tighten the tolerance: the solver is short of precision": (
                    "It converges, just slowly. Precision is not the limit; the conditioning is "
                    "(M03 §3), and no residual tolerance beats $\\kappa\\epsilon$."
                ),
            },
            answer="Keep Newton, and watch the smallest singular value: a fold is near",
            revisit="s04 §5",
        ),
        learn.Question(
            prompt="Which method, and why? A model has 24 rows, 21 unknowns and rank 21, and "
            "least squares reaches a residual of 1e-16.",
            options={
                "Accept the answer: a zero residual proves it": (
                    "Zero cost says the rows agree, not that they are the rows you meant. Three "
                    "rows are spare; know which before trusting the model."
                ),
                "Run Newton on all 24 rows": (
                    "Newton needs a square Jacobian; $24 \\times 21$ has no inverse. That is why "
                    "otkd calls least squares for this class (M03 §5)."
                ),
                "Diagnose: read the left null space, drop the largest-weight rows, rerun Newton": (
                    "$m - r = 3$ spare rows, named by the SVD (M03 §6, this notebook §3). "
                    "The square Newton answer matching least squares is the evidence."
                ),
            },
            answer="Diagnose: read the left null space, drop the largest-weight rows, rerun Newton",
            revisit="s04 §3",
        ),
        learn.Question(
            prompt="Which method, and why? Three joint rows become springs; the remaining rigid "
            "rows have rank $n - 3$, and the corner carries a load.",
            options={
                "Minimise the energy subject to the rigid rows": (
                    "The springs' energy closes the three free motions: a constrained "
                    "minimisation, whose Newton matrix is the KKT saddle point (M04, M08 §3)."
                ),
                "Refuse it: rank below n is under-determined": (
                    "Only if nothing else closes the motions. Here the energy does, which is why "
                    "`classify` tests for springs before rank."
                ),
                "Least squares on all rows, springs included": (
                    "That treats a spring as an equation to satisfy, which makes it rigid: the "
                    "answer is the unloaded hinge corner, not the loaded bushed one."
                ),
            },
            answer="Minimise the energy subject to the rigid rows",
            revisit="s04 §4",
        ),
    ]
    mixed = learn.quiz(MIXED, label="Check choices")
    mo.vstack([mo.md("## Mixed practice"), mixed])
    return MIXED, mixed


@app.cell
def _(MIXED, learn, mixed):
    learn.feedback(MIXED, mixed.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("s04"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(DROPS, PRACTICE_A, PRACTICE_B, final, learn, math, mo, np):
    _u, _j = PRACTICE_A
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s04"), final.value),
            learn.takeaways(
                [
                    "Right null space: motions the rows allow, dimension $n - r$. Left null "
                    "space: dependences among rows, dimension $m - r$.",
                    "A list of $\\min(m, n)$ singular values shows $\\min(m, n) - r$ zeros, which "
                    "can hide a redundancy or show a mobility. Count from the rank.",
                    "A rank is a decision with a tolerance; trust it when the tolerance sits in a "
                    "wide gap.",
                    "The left null vector names the spare rows; drop the one with the largest "
                    "weight, and compare the square Newton answer with least squares.",
                    "The two-leg corner's spare row was ours: it restates the arm's rigidity, and "
                    "the pose is the hinge corner's.",
                    "`classify` looks once, at $q_0$. A toggle elsewhere shows as $\\sigma_{\\min} "
                    "\\propto \\sqrt\\delta$, linear Newton, and a pose good only to $\\kappa\\epsilon$.",
                ]
            ),
            learn.connection(
                "Think of a model of your own with more equations than it needs, or a sweep that "
                "slowed near the end of its range. Which null space would have told you, and what "
                "would you have dropped?"
            ),
            learn.answers(
                {
                    "Practice A": f"{_u * _j / np.sqrt(1 - _u**2):.4f} (measured "
                    f"$\\sigma_{{\\min}}$ {DROPS['uca-front.tz'][2]:.4f}).",
                    "Practice B": f"{PRACTICE_B[4.0] / 100 * 1e6:.2f}, against the measured "
                    f"{PRACTICE_B[8.0] * 1e6:.2f}.",
                    "Practice C": f"{math.ceil(math.log2(1e-3 / 1e-9))} steps.",
                    "Mixed practice": "keep Newton and watch the fold; diagnose and drop; minimise "
                    "the energy subject to the rigid rows.",
                }
            ),
            learn.derivations(learn.bank.derived("s04")),
        ]
    )


if __name__ == "__main__":
    app.run()
