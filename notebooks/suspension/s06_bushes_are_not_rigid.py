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
    from open_textbook.otkd.analysis.outputs import compute, make_reference
    from open_textbook.otkd.errors import SolverError
    from open_textbook.otkd.solvers.equilibrium import equilibrium
    from open_textbook.otkd.solvers.newton import newton
    from open_textbook.otkd.solvers.system import System
    from scipy.optimize import least_squares

    import learn

    return (
        SolverError,
        System,
        alt,
        compute,
        equilibrium,
        learn,
        least_squares,
        make_reference,
        math,
        mo,
        newton,
        np,
        otkd,
        pl,
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # S06 — Bushes are not rigid

            A car's joints are rubber bushes, so under load a joint gives a little and the wheel
            sits somewhere the rigid linkage did not put it. With no mass and no time, where it
            sits is an **equilibrium**: the pose that minimises stored energy minus the work of
            the load, subject to the joints that stay rigid. That is a constrained minimisation,
            its stationarity is a KKT system, and the multipliers it returns are the forces in
            the joints. This notebook runs otkd's own equilibrium solver on the bushed corner
            and asks what the bush does to the chapter's answer.

            Book: `books/maths-applied`, Chapter 1, §1.5 *Bushes are not rigid* (Walkthrough, and
            Deeper: *Why equilibrium is not a simulation*). Design: `solvers/otkd/docs/problem-mapping.md`
            §5 and `config-layer.md` §3. The solver runs live here, cached after the first run.
            """),
            learn.question(
                "Put a bush of 1 MN/m (1 kN/mm) at the upper ball joint and load the wheel centre "
                "as a front wheel is loaded braking in a corner. How much camber does the bush add, "
                "and does stiffening it always bring the answer back to the rigid model?"
            ),
            learn.objectives(
                [
                    r"write a bushed corner as a constrained minimum, its stationarity as a KKT "
                    r"system in $(q, \lambda)$, and say why that system is a saddle point",
                    r"read the joint reactions and the tie-rod force off $\lambda$, with units and "
                    r"sign, and check them with a force balance",
                    "answer the chapter's camber question with a bush, and attach a tolerance to "
                    "the right quantity",
                    "measure the order of the stiff limit, and find where rounding ends it (the V) "
                    "from the conditioning of the KKT matrix",
                    "decide from the rigid multipliers which components deserve compliance, and why "
                    "a bush's radial and axial rates matter differently",
                ],
                before="M01 (order and the round-off V), M04 §6 and M08 §3 (the KKT saddle point), "
                "and the rigid double wishbone.",
            ),
        ]
    )


@app.cell
def _(learn):
    bush_q = learn.Question(
        prompt="Try first: with a 1 MN/m bush at the upper ball joint and the study's loads "
        "(3.5 kN down and 1.8 kN outboard at the wheel centre), the camber at rest moves away from "
        "the rigid value by about",
        options={
            "2 degrees": (
                "That would need the top of the upright to move about 13 mm sideways. A 1 kN/mm "
                "bush carrying about 1.2 kN moves about 1.2 mm."
            ),
            "0.2 degrees": (
                "The bush carries about 1.2 kN sideways and deflects about 1.2 mm; over the 0.37 m "
                "between the ball joints that is about 0.003 rad."
            ),
            "0.002 degrees": (
                "That is the 100 MN/m bush. The shift is first order in the compliance, so a "
                "hundred times stiffer gives a hundred times less."
            ),
        },
        answer="0.2 degrees",
        revisit="s06 §2",
    )
    bush_pred = learn.predict(bush_q)
    bush_pred
    return bush_pred, bush_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s06"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s06"), warm.value)


@app.cell
def _(System, make_reference, np, otkd):
    def corner(path):
        model = otkd.load(path)
        problem = otkd.compile(model)
        sites = problem.topology.sites
        loads = [
            (problem.resolved.point_body[sites[load.site].origin], sites[load.site].origin,
             np.asarray(load.force, dtype=float))
            for load in model.study.loads
        ]
        return problem, loads, make_reference(problem)

    def at(problem, **compliance):
        g = problem.numbers()
        for component, c in compliance.items():
            g[problem.number_names.index(f"compliance.uca-up.{component}")] = c
        return System(problem, g, problem.theta_for({"lca-drive": 0.0}))

    def totals(loads):
        force = np.sum([f for *_, f in loads], axis=0)
        return force, max(1.0, float(sum(np.linalg.norm(f) for *_, f in loads)))

    def wheel_jacobian(problem, q, g):
        point_jac, _ = problem.point_derivatives("up", "wc")
        return np.asarray(point_jac(*q, *g), dtype=float).reshape(3, problem.n)

    def kkt_residual(system, force, scale):
        problem, n = system.problem, system.problem.n

        def residual(x):
            q, lam = x[:n], x[n:]
            grad = problem.gradient(q, system.g, system.theta, system.springs)
            grad = grad - wheel_jacobian(problem, q, system.g).T @ force
            return np.concatenate([(grad - system.jacobian(q).T @ lam) / scale, system.residual(q)])

        return residual

    return at, corner, kkt_residual, totals, wheel_jacobian


@app.cell
def _(
    SolverError,
    at,
    compute,
    corner,
    equilibrium,
    kkt_residual,
    least_squares,
    newton,
    np,
    totals,
    wheel_jacobian,
):
    def rung(system, loads, seed):
        force, scale = totals(loads)
        residual, n = kkt_residual(system, force, scale), system.problem.n
        try:
            q, _, _ = equilibrium(system, system.problem.q0(), loads)
        except SolverError as err:
            fit = least_squares(residual, seed, method="trf", x_scale="jac", xtol=1e-12,
                                ftol=1e-12, gtol=1e-12, max_nfev=1000)
            return fit.x, str(err)
        grad = scale * residual(np.concatenate([q, np.zeros(len(system.constrained))]))[:n]
        lam = np.linalg.lstsq(system.jacobian(q).T, grad, rcond=None)[0]
        return np.concatenate([q, lam]), ""

    def rigid_facts(problem, force, ref):
        system = at(problem, tx=0.0, ty=0.0, tz=0.0)
        q, _, _ = newton(system, problem.q0())
        B, Jx = system.jacobian(q), wheel_jacobian(problem, q, system.g)
        lam = np.linalg.solve(B.T, -Jx.T @ force)

        def stationarity(p):
            return -wheel_jacobian(problem, p, system.g).T @ force - system.jacobian(p).T @ lam

        h0 = np.array([(stationarity(q + 1e-6 * e) - stationarity(q - 1e-6 * e)) / 2e-6 for e in np.eye(problem.n)]).T
        rows = [problem.rows[i] for i in system.constrained]
        out = compute(problem, q, ref)
        return {
            "q": q, "B": B, "Jx": Jx, "lam": lam, "H0": (h0 + h0.T) / 2, "n": problem.n,
            "names": [r.name for r in rows], "units": [r.unit for r in rows], "groups": [r.group for r in rows],
            "up": [[str(s) for s in problem.q].index(f"q_up_{k}") for k in range(3)],
            "points": {k: v.tolist() for k, v in problem.world_points(q).items()},
            "camber": out.camber, "toe": out.toe,
        }

    def extrapolate(q_rigid, x, ratio):
        x = np.array(x)
        x[: len(q_rigid)] = q_rigid + ratio * (x[: len(q_rigid)] - q_rigid)
        return x

    def ladder(problem, loads, ref, rigid, rungs):
        force, scale = totals(loads)
        rows, n = [], problem.n
        springs = [problem.row_index[f"uca-up.t{a}"] for a in "xyz"]
        for c in rungs:
            system = at(problem, tx=c, ty=c, tz=c)
            x, refused = rung(system, loads, extrapolate(rigid["q"], rows[-1]["x"], c / rows[-1]["c"]) if rows else None)
            q = x[:n]
            g = problem.evaluate(q, system.g, system.theta)[springs]
            out = compute(problem, q, ref)
            rows.append({
                "c": c, "refused": refused, "x": x.tolist(), "pose": float(np.max(np.abs(q - rigid["q"]))),
                "force": (g / c).tolist(), "force_error": float(np.max(np.abs(g / c + rigid["lam"][springs]))),
                "stationarity": float(np.max(np.abs(kkt_residual(system, force, scale)(x)[:n]))),
                "camber": out.camber, "toe": out.toe,
            })
        return rows

    return ladder, rigid_facts, rung


@app.cell
def _(at, compute, corner, kkt_residual, ladder, np, rigid_facts, rung, totals):
    def residual_condition(problem, loads, c, x):
        force, scale = totals(loads)
        residual, x = kkt_residual(at(problem, tx=c, ty=c, tz=c), force, scale), np.asarray(x)
        J = np.array([(residual(x + 1e-7 * e) - residual(x - 1e-7 * e)) / 2e-7 for e in np.eye(len(x))]).T
        unscaled = np.vstack([J[: problem.n] * scale, J[problem.n :]])
        return float(np.linalg.cond(J)), float(np.linalg.cond(unscaled))

    def components(problem, loads, ref, cases):
        out = {}
        for label, compliance in cases.items():
            x, refused = rung(at(problem, **compliance), loads, None)
            result = compute(problem, x[: problem.n], ref)
            out[label] = {"camber": result.camber, "toe": result.toe, "refused": refused}
        return out

    def study(path, rungs, cases):
        problem, loads, ref = corner(path)
        force, scale = totals(loads)
        rigid = rigid_facts(problem, force, ref)
        steps = ladder(problem, loads, ref, rigid, rungs)
        probe = min(steps, key=lambda s: abs(np.log10(s["c"]) + 8))
        return rigid | {
            "F": force, "scale": scale, "ladder": steps, "probe": probe["c"],
            "trf_condition": residual_condition(problem, loads, probe["c"], probe["x"]),
            "components": components(problem, loads, ref, cases),
        }

    def kkt_matrices(facts, springs, c):
        names, B, H0 = facts["names"], np.asarray(facts["B"]), np.asarray(facts["H0"])
        s = [names.index(r) for r in springs]
        r = [i for i in range(len(names)) if i not in s]
        A, Bm, m, k = B[s], B[r], len(r), len(s)
        K = np.block([[H0 + A.T @ A / c, Bm.T], [Bm, np.zeros((m, m))]])
        R = np.block([
            [H0, A.T, Bm.T], [A, -c * np.eye(k), np.zeros((k, m))], [Bm, np.zeros((m, k)), np.zeros((m, m))],
        ])
        return K, R

    def inertia(K):
        e = np.linalg.eigvalsh(K)
        tol = 1e-12 * np.abs(e).max()
        return int((e > tol).sum()), int((e < -tol).sum()), int((np.abs(e) <= tol).sum())

    return inertia, kkt_matrices, study


@app.cell
def _(learn, mo, study):
    with mo.persistent_cache(name="s06_otkd"):
        ubj = study(
            learn.corner.example("double-wishbone-ubj"),
            [10.0**-k for k in range(5, 17)],
            {
                "x only": {"tx": 1e-6, "ty": 0.0, "tz": 0.0},
                "y only": {"tx": 0.0, "ty": 1e-6, "tz": 0.0},
                "z only": {"tx": 0.0, "ty": 0.0, "tz": 1e-6},
                "y five times softer": {"tx": 1e-6, "ty": 5e-6, "tz": 1e-6},
            },
        )
    return (ubj,)


@app.cell
def _(learn):
    bushed_pl = learn.corner.payload("double-wishbone-ubj")
    rigid_pl = learn.corner.payload("double-wishbone")
    tie_pl = learn.corner.payload("double-wishbone-compliant")
    return bushed_pl, rigid_pl, tie_pl


@app.cell
def _(learn, mo, ubj):
    springs_pick = mo.ui.radio(
        ["none (the rigid corner)", "tx only", "tx, ty and tz (the bush)"],
        value="tx, ty and tz (the bush)",
        label="components of the upper ball joint that are springs",
    )
    _groups = ubj["groups"]
    _count = {k: _groups.count(k) for k in ("hard", "driver", "norm", "spring")}
    mo.vstack(
        [
            mo.md(
                """
            ## 1. One word changes: a bush as a potential
            """
            ),
            learn.setting(
                r"Given rigid rows $\Phi: \mathbb{R}^{n} \to \mathbb{R}^{m}$, spring components "
                r"$g_i: \mathbb{R}^{n} \to \mathbb{R}$ with compliances $c_i > 0$ ($i = 1, \dots, s$) "
                r"and a load $F \in \mathbb{R}^{3}$ at the wheel centre, find $q^* \in \mathbb{R}^{n}$ "
                r"that minimises $\Pi$ subject to $\Phi(q) = 0$, and $\lambda^* \in \mathbb{R}^{m}$ "
                r"with $\nabla\Pi(q^*) - \Phi_q(q^*)^{\mathsf T}\lambda^* = 0$.",
                ("n", r"\mathbb{N}", "pose coordinates, seven per moving body"),
                ("q", r"\mathbb{R}^{n}", "the pose (unknown): each body's position (m) and unit quaternion"),
                ("m", r"\mathbb{N}", "number of rigid rows"),
                (r"\Phi", r"\mathbb{R}^{n} \to \mathbb{R}^{m}", "rigid rows: joints and tie rod (m, or "
                 r"$\sin(\theta/2)$ components), the driver (rad), quaternion norms"),
                ("s", r"\mathbb{N}", "number of spring components: 0, 1 or 3 here"),
                ("g_i", r"\mathbb{R}^{n} \to \mathbb{R}", "deflection of spring component $i$ (m)"),
                ("c_i", r"(0, \infty)", "compliance of component $i$ (m/N); its rate is $1/c_i$ (N/m)"),
                ("F", r"\mathbb{R}^{3}", "load at the wheel centre (N), data"),
                ("x", r"\mathbb{R}^{n} \to \mathbb{R}^{3}", "wheel-centre position (m)"),
                (r"\Pi", r"\mathbb{R}^{n} \to \mathbb{R}", "potential: spring energy minus the load's work (J)"),
                (r"\lambda", r"\mathbb{R}^{m}", "multipliers, one per rigid row (unknown, with $q$)"),
                ("L", r"\mathbb{R}^{n} \times \mathbb{R}^{m} \to \mathbb{R}", r"Lagrangian $\Pi - \lambda^{\mathsf T}\Phi$ (J)"),
                ("B", r"\mathbb{R}^{m \times n}", r"constraint Jacobian $\Phi_q$"),
                ("a_i", r"\mathbb{R}^{n}", r"gradient $\nabla g_i$ of a spring's deflection"),
                ("H_0", r"\mathbb{R}^{n \times n}", "curvature of the load and the rigid rows, symmetric (J per unit of $q$ squared)"),
                ("K", r"\mathbb{R}^{(n+m) \times (n+m)}", "KKT matrix: symmetric, indefinite"),
                ("r", r"\mathbb{R}^{n+m} \to \mathbb{R}^{n+m}", r"KKT residual otkd minimises, stationarity divided by $F_{\mathrm{ref}}$"),
                (r"F_{\mathrm{ref}}", r"(0, \infty)", r"load scale $\max(1, \sum \lVert F \rVert)$ (N)"),
                connects=(
                    r"Replacing $s$ locked joint components with springs moves those rows $g_i$ "
                    r"out of the rigid constraints $\Phi: \mathbb{R}^n \to \mathbb{R}^m$ and into "
                    r"the stored-energy potential $\Pi(q) = \sum_i g_i(q)^2/(2 c_i) - F \cdot x(q)$, "
                    r"where the load $F \in \mathbb{R}^3$ does work on the wheel centre $x(q)$. "
                    r"Introducing multipliers $\lambda \in \mathbb{R}^m$ forms the Lagrangian "
                    r"$L(q, \lambda) = \Pi(q) - \lambda^{\mathsf T}\Phi(q)$, whose stationarity "
                    r"equations $\nabla\Pi(q) - B^{\mathsf T}\lambda = 0$ and $\Phi(q) = 0$ "
                    r"define the $(n + m)$-dimensional KKT residual $r$ (with stationarity scaled "
                    r"by $F_{\mathrm{ref}}$). Differentiating once more assembles the symmetric "
                    r"indefinite KKT matrix $K$ from the constraint Jacobian $B$, the spring "
                    r"gradients $a_i$, the compliances $c_i$, and the curvature $H_0$."
                ),
                notes={
                    r"$\Phi$ and $B$ — rigid rows and their Jacobian": (
                        r"$\Phi: \mathbb{R}^n \to \mathbb{R}^m$ collects every row that stays "
                        r"locked: the remaining hard joint and tie-rod constraints, the driver "
                        r"row (rad), and the 3 unit-quaternion norms. Its Jacobian "
                        r"$B = \Phi_q \in \mathbb{R}^{m \times n}$ has one row per rigid "
                        r"constraint and one column per pose coordinate."
                    ),
                    r"$g_i$, $c_i$, and $a_i$ — compliance versus stiffness": (
                        r"Each compliant component has deflection $g_i(q)$ (m) and compliance "
                        r"$c_i > 0$ (m/N), the reciprocal of stiffness $k_i = 1/c_i$ (N/m); "
                        r"storing $c_i$ lets $c_i = 0$ recover the rigid row. Its gradient "
                        r"$a_i = \nabla g_i \in \mathbb{R}^n$ enters the energy gradient as "
                        r"$(g_i/c_i)a_i$ and the Hessian as $a_i a_i^{\mathsf T}/c_i$."
                    ),
                    r"$\Pi$ and $L$ — potential energy and Lagrangian": (
                        r"Both have units of joules (N·m): $\Pi$ subtracts the load's work "
                        r"$F \cdot x(q)$ from the quadratic spring energy so equilibrium is a "
                        r"constrained minimum. The Lagrangian $L = \Pi - \lambda^{\mathsf T}\Phi$ "
                        r"brings in the rigid constraints with a minus sign, matching otkd's "
                        r"convention."
                    ),
                    r"$\lambda$ — multipliers and mixed units": (
                        r"One unknown per rigid row, solved jointly with $q \in \mathbb{R}^n$. "
                        r"Each $\lambda_j$ has units of joules divided by the units of row "
                        r"$\Phi_j$: newtons for a row in metres, newton-metres for a row in "
                        r"radians, and dimensionless for a quaternion norm."
                    ),
                    r"$H_0$ and $K$ — the KKT saddle-point matrix": (
                        r"$K \in \mathbb{R}^{(n+m) \times (n+m)}$ has blocks "
                        r"$H = H_0 + \sum_i a_i a_i^{\mathsf T}/c_i$ and $B$, where $H_0$ gathers "
                        r"the second derivatives of $-F \cdot x(q)$ and "
                        r"$-\lambda^{\mathsf T}\Phi(q)$. Because of the zero bottom-right block, "
                        r"$K$ is symmetric but indefinite: a minimum in $q$ and a maximum in "
                        r"$\lambda$."
                    ),
                    r"$r$ and $F_{\mathrm{ref}}$ — otkd's scaled KKT residual": (
                        r"otkd passes $r: \mathbb{R}^{n+m} \to \mathbb{R}^{n+m}$ to SciPy's "
                        r"`least_squares` (`trf`), dividing the $n$ stationarity equations by "
                        r"$F_{\mathrm{ref}} = \max(1, \sum \lVert F \rVert)$ (N) so their scale "
                        r"matches the unscaled rigid rows $\Phi(q)$."
                    ),
                },
            ),
            mo.md(rf"""
            The rigid corner has three moving bodies, seven pose coordinates each (a position and
            a unit quaternion): $n = {ubj["n"]}$ unknowns, and {len(_groups)} rows that Newton
            solves. In `double-wishbone-ubj` the upper ball joint's three translations change mode
            from `locked` to `spring`, and nothing else in the model changes:
            """),
            learn.source_file(
                "solvers/otkd/examples/double-wishbone-ubj/topology.yaml", language="yaml", start=28, end=31,
            ),
            mo.md(rf"""
            A spring component is not a row $g_i = 0$. It is free but resisted: it stores
            $\tfrac12 g_i^2 / c_i$, where $g_i$ is its deflection and $c_i$ its **compliance** in
            m/N (the rate is $1/c_i$). The load $F$ at the wheel centre $x$ does work $F \cdot x$
            as the wheel moves. With no mass there is no time, and the pose minimises the
            potential

            $$
            \Pi(q) = \sum_i \frac{{g_i(q)^2}}{{2 c_i}} - F \cdot x(q)
            \quad \text{{subject to}} \quad \Phi(q) = 0 ,
            $$

            where $\Phi$ is the $m = {len(_groups) - _count["spring"]}$ rows that stay rigid:
            {_count["hard"]} hard rows (the joints and the tie rod), {_count["driver"]} driver row
            (the lower arm's angle, held at its design value) and {_count["norm"]} quaternion
            norms. The minus sign matters: a force does work when its point moves its way, so the
            energy falls and the equilibrium is a minimum.

            Add a multiplier per rigid row. otkd's Lagrangian is $L = \Pi - \lambda^{{\mathsf T}}\Phi$,
            and making it stationary in $q$ and in $\lambda$ gives

            $$
            \nabla \Pi(q) - \Phi_q(q)^{{\mathsf T}} \lambda = 0, \qquad \Phi(q) = 0 :
            $$

            $n + m$ equations in $n + m$ unknowns, no null-space basis needed. Write
            $a_i = \nabla g_i$ and $B = \Phi_q$. Differentiating once more, and flipping the sign
            of $\lambda$ to make it symmetric, the Newton matrix is the **KKT matrix**

            $$
            K = \begin{{bmatrix}} H & B^{{\mathsf T}} \\ B & 0 \end{{bmatrix}}, \qquad
            H = H_0 + \sum_i \frac{{a_i a_i^{{\mathsf T}}}}{{c_i}} ,
            $$

            where $H_0$ collects the curvature of the load and of the rigid rows, terms of the
            size of the load. If $B$ has full row rank and $H$ is positive on the null space of
            $B$, $K$ has $n$ positive and $m$ negative eigenvalues: a **saddle point**, a minimum
            in $q$ and a maximum in $\lambda$. Cholesky and conjugate gradients need positive
            definiteness, so otkd does neither. It hands the residual to SciPy's `least_squares`
            (`trf`), which minimises $\tfrac12\|r\|^2$; the Gauss–Newton matrix $J^{{\mathsf T}}J$
            of that is positive semidefinite whatever the signs in $J$, and the KKT point is where
            the minimum is zero. Pick which components are springs; the matrices are built at the
            rigid answer with $c = 10^{{-6}}$ m/N.
            """),
            springs_pick,
        ]
    )
    return (springs_pick,)


@app.cell
def _(inertia, kkt_matrices, mo, np, springs_pick, ubj):
    _pick = {
        "none (the rigid corner)": [],
        "tx only": ["uca-up.tx"],
        "tx, ty and tz (the bush)": ["uca-up.tx", "uca-up.ty", "uca-up.tz"],
    }[springs_pick.value]
    _n, _m = ubj["n"], len(ubj["names"]) - len(_pick)
    _K, _ = kkt_matrices(ubj, _pick, 1e-6)
    _pos, _neg, _zero = inertia(_K)
    _row = (
        f"| {len(_pick)} | {_m} | {_n - _m} | square: `newton` on the {_n} rows, then "
        f"$\\lambda$ from one solve with $B^{{\\mathsf T}}$ | — | — | {np.linalg.cond(np.asarray(ubj['B'])):.0f} |"
        if not _pick
        else f"| {len(_pick)} | {_m} | {_n - _m} | equilibrium: `equilibrium` on the KKT residual | "
        f"{_n + _m} | {_pos} / {_neg} / {_zero} | {np.linalg.cond(_K):.2e} |"
    )
    mo.vstack(
        [
            mo.md(
                "| springs | rigid rows $m$ | free directions $n - m$ | otkd's class and solver | "
                "size of $K$ | eigenvalues + / − / 0 | condition number |\n|---|---|---|---|---|---|---|\n"
                + _row
                + "\n\nA spring frees a coordinate and adds an equilibrium condition, so the bushed "
                "model is the same size as its rigid twin; what changes is the class. With no "
                "spring the condition number is that of the square Jacobian $B$. Each spring "
                "removes one rigid row, and with it one negative eigenvalue of $K$: the inertia "
                "stays $(n, m, 0)$."
            ),
        ]
    )


@app.cell
def _(equilibrium, learn, mo):
    mo.vstack(
        [
            learn.source(
                equilibrium,
                note="otkd's equilibrium: the KKT residual in $(q, \\lambda)$, stationarity scaled "
                "by the load, solved by `trf` with a finite-difference Jacobian. Converged means "
                "rigid rows below $10^{-12}$ and stationarity below $10^{-9}$.",
            ),
            learn.breaks(learn.bank.breaks("s06", 1)),
        ]
    )


@app.cell
def _(bushed_pl, learn, mo, ubj):
    _rungs = sorted({f["axis"][0] for f in bushed_pl["sweep"]["frames"]}, reverse=True)
    stiffness_pick = mo.ui.dropdown(
        {f"{1e-6 / c:g} MN/m": c for c in _rungs}, value=f"{1e-6 / _rungs[1]:g} MN/m", label="bush stiffness"
    )
    _head = mo.md(
        """
        ## 2. The chapter's question, with a bush
        """
    )
    _setting = learn.setting(
        r"Given the bushed corner of §1 under the study load $F$, the lower-arm angle "
        r"$\theta \in \Theta$, a bush compliance $c > 0$ shared by its three components and a "
        r"tolerance $\tau$, find the camber shift $\Delta\gamma_c(\theta) = \gamma_c(\theta) - "
        r"\gamma_0(\theta)$ at rest and the change over the travel $\delta_c$, and the stiffness "
        r"$1/c$ at which each differs from the rigid model by $\tau$.",
        (r"\Theta", r"[-0.1, 0.1]", "the travel: lower-arm angles (rad), the driver's input"),
        (r"\theta", r"\Theta", r"lower-arm angle (rad); at rest $\theta = 0$"),
        ("c", r"(0, \infty)", "bush compliance in each of $x, y, z$ (m/N)"),
        ("k", r"(0, \infty)", "bush stiffness $1/c$ (N/m, quoted in MN/m)"),
        ("F", r"\mathbb{R}^{3}", "load at the wheel centre (N), from the study file"),
        ("u", r"\mathbb{R}^{3}", "bush deflection $(g_x, g_y, g_z)$ (m)"),
        (r"\gamma_c", r"\Theta \to \mathbb{R}", "camber of the bushed corner (deg), positive with the top outboard"),
        (r"\gamma_0", r"\Theta \to \mathbb{R}", "camber of the rigid corner (deg)"),
        (r"\Delta\gamma_c", r"\Theta \to \mathbb{R}", "camber shift from the rigid model (deg)"),
        (r"\delta_c", r"\mathbb{R}", r"change over the travel, $\gamma_c(-0.1) - \gamma_c(0.1)$ (deg)"),
        (r"\tau", r"(0, \infty)", "tolerance, a tenth of a degree (deg)"),
        connects=(
            r"For a fixed study load $F \in \mathbb{R}^3$ and a uniform bush compliance $c > 0$ "
            r"(stiffness $k = 1/c$), solving the §1 equilibrium at every lower-arm angle "
            r"$\theta \in \Theta = [-0.1, 0.1]$ rad yields a bush deflection $u \in \mathbb{R}^3$ "
            r"and a bushed camber curve $\gamma_c(\theta)$. Comparing $\gamma_c$ against the rigid "
            r"baseline $\gamma_0$ produces two distinct measures: the pointwise shift "
            r"$\Delta\gamma_c(\theta) = \gamma_c(\theta) - \gamma_0(\theta)$ (evaluated at rest, "
            r"$\theta = 0$) and the total change over the travel "
            r"$\delta_c = \gamma_c(-0.1) - \gamma_c(0.1)$. Testing both measures against the "
            r"tolerance $\tau = 0.1^\circ$ determines the stiffness $k$ needed for each question."
        ),
        notes={
            r"$c$ and $k$ — compliance and stiffness units": (
                r"otkd parametrises each bush component by compliance $c$ in m/N, whereas "
                r"engineers usually quote stiffness $k = 1/c$ in MN/m (so "
                r"$1\ \text{MN/m} = 10^6\ \text{N/m} = 1\ \text{kN/mm}$ corresponds to "
                r"$c = 10^{-6}$ m/N). Here all three components $x, y, z$ of the upper ball joint "
                r"share one value $c$."
            ),
            r"$u$ — bush deflection vector": (
                r"The triple $(g_x, g_y, g_z) \in \mathbb{R}^3$ of translational deflections at "
                r"the upper ball joint (m; tables report $\lVert u \rVert$ in mm). At $c = 0$ "
                r"(rigid), $u = 0$ identically."
            ),
            r"$\gamma_c$ and $\gamma_0$ — bushed versus rigid camber": (
                r"Both map $\theta \in [-0.1, 0.1]$ rad to wheel camber in degrees, positive when "
                r"the top of the wheel leans outboard. $\gamma_0$ is the $c = 0$ rigid sweep; "
                r"$\gamma_c$ is the equilibrium sweep under the study load $F$ at compliance $c$."
            ),
            r"$\Delta\gamma_c$ versus $\delta_c$ — two different camber quantities": (
                r"$\Delta\gamma_c(\theta) = \gamma_c(\theta) - \gamma_0(\theta)$ compares the "
                r"bushed and rigid models at the same angle $\theta$ (e.g. at rest, "
                r"$\theta = 0$). By contrast, $\delta_c = \gamma_c(-0.1) - \gamma_c(0.1)$ measures "
                r"the curve's span from droop to bump, so comparing $\delta_c$ with $\delta_0$ "
                r"isolates how the bush changes the slope rather than the offset."
            ),
            r"$\tau$ — tolerance": (
                r"The target accuracy $\tau = 0.1^\circ$ from the chapter question. Attaching "
                r"$\tau$ to $\lvert \Delta\gamma_c(0) \rvert$ versus "
                r"$\lvert \delta_c - \delta_0 \rvert$ can require different minimum stiffnesses "
                r"$k$."
            ),
        },
    )
    _rest = mo.md(rf"""
    The chapter asks how far the camber moves, and how little model answers it to a tenth of a
    degree. Load the corner as the study file does: {-ubj['F'][2]:.0f} N down and
    {ubj['F'][0]:.0f} N outboard at the wheel centre, the lower arm held at its design angle,
    and solve the bushed corner with $c = 10^{{-6}}$ m/N in each of the three components. otkd
    measures camber from the axle direction, positive when the top of the wheel leans
    outboard; the rigid corner's camber at rest is {ubj['camber'] + 0.0:.1f}°. Your prediction at
    the top is answered here.
    """)
    mo.vstack([_head, _setting, _rest])
    return (stiffness_pick,)


@app.cell
def _(
    alt,
    bush_pred,
    bush_q,
    bushed_pl,
    learn,
    math,
    mo,
    pl,
    rigid_pl,
    stiffness_pick,
    ubj,
):
    _live = min(ubj["ladder"], key=lambda s: abs(math.log10(s["c"]) + 6))
    _defl = [1e3 * _live["c"] * f for f in _live["force"]]
    _frames = bushed_pl["sweep"]["frames"]
    _rigid = {f["theta"]: f["camber"] for f in rigid_pl["sweep"]["frames"]}
    _rigid_change = _rigid[-0.1] - _rigid[0.1]
    _rows = []
    for _c in sorted({f["axis"][0] for f in _frames}, reverse=True):
        _by = {f["theta"]: f for f in _frames if f["axis"][0] == _c}
        _change = _by[-0.1]["camber"] - _by[0.1]["camber"]
        _rows.append({
            "stiffness (MN/m)": f"{1e-6 / _c:g}",
            "deflection (mm)": f"{1e3 * math.hypot(*_by[0.0]['springs'].values()):.3f}",
            "shift at rest (deg)": f"{_by[0.0]['camber'] - _rigid[0.0]:.4f}",
            "change over travel (deg)": f"{_change:.4f}",
            "minus rigid change (deg)": f"{_change - _rigid_change:+.4f}",
        })
    _shift_1 = next(f["camber"] for f in _frames if f["axis"][0] == 1e-6 and f["theta"] == 0.0)
    _curves = pl.DataFrame(
        [{"theta": f["theta"], "camber": f["camber"], "model": "rigid"} for f in rigid_pl["sweep"]["frames"]]
        + [{"theta": f["theta"], "camber": f["camber"], "model": f"bush, {stiffness_pick.selected_key}"}
           for f in _frames if f["axis"][0] == stiffness_pick.value]
    )
    _chart = alt.Chart(_curves).mark_line().encode(
        x=alt.X("theta:Q", title="lower-arm angle θ (rad)"),
        y=alt.Y("camber:Q", title="camber (deg)"),
        color="model:N",
        strokeDash="model:N",
    )
    learn.reveal(
        bush_q,
        bush_pred.value,
        mo.vstack(
            [
                mo.md(
                    f"otkd's equilibrium, run here: camber at rest **{_live['camber']:+.4f}°** and toe "
                    f"{_live['toe']:+.4f}°. The bush deflects {_defl[0]:+.3f} mm in $x$, "
                    f"{_defl[1]:+.3f} mm in $y$ and {_defl[2]:+.3f} mm in $z$: the top of the upright "
                    f"is pushed outboard, and the wheel leans with it. The committed export "
                    f"(`double-wishbone-ubj`) gives {_shift_1:+.4f}° at the same rung, so the live "
                    "solve and the book's numbers agree. The export sweeps four stiffnesses over "
                    "the travel, θ from −0.1 to 0.1 rad:"
                ),
                mo.ui.table(_rows, selection=None),
                stiffness_pick,
                learn.style(_chart, height=240),
                mo.md(
                    f"""
                    **The bush moves the curve more than it tilts it.** The load is constant, so the
                    deflection is nearly constant, and the camber changes by about the same amount
                    at every θ. At 1 MN/m the shift at rest is {_shift_1:.3f}°, but the change over
                    the travel differs from the rigid {_rigid_change:.3f}° by
                    {float(_rows[1]['minus rigid change (deg)']):+.3f}°.

                    So a tenth of a degree gives two answers. **Of the camber at rest**: the shift is
                    first order in $c = 1/k$, so it reaches 0.1° at
                    $k = {_shift_1:.4f} / 0.1 \\times 1$ MN/m $= {_shift_1 / 0.1:.2f}$ MN/m.
                    **Of the change over the travel**: even the softest rung, 0.2 MN/m, is inside
                    it ({float(_rows[0]['minus rigid change (deg)']):+.3f}°). Which stiffness
                    the model needs depends on which quantity the tolerance is on. The book's §1.5
                    ladder quotes the same magnitudes at rest.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s06", 2))


@app.cell
def _(learn, mo):
    tie_q = learn.Question(
        prompt="In the rigid corner under the study's loads, the tie rod's force (its multiplier) is about",
        options={
            "2 kN": (
                "That is the size of the loads themselves. The ball joints take them; the tie rod "
                "only stops the upright turning about the line through the ball joints."
            ),
            "20 N": (
                "The ball-joint forces pass through the steering axis, so only the tie rod resists a "
                "moment about it. The load's moment about that axis is small, because the wheel "
                "centre sits close to it."
            ),
            "500 N": (
                "That would make the tie rod a main load path. Statics does not share the load out "
                "evenly: the moment about the steering axis decides the tie rod's part."
            ),
        },
        answer="20 N",
        revisit="s06 §3",
    )
    tie_pred = learn.predict(tie_q)
    mo.vstack(
        [
            mo.md(
                """
                ## 3. What the multipliers mean
                """
            ),
            learn.setting(
                r"Given the rigid corner (every compliance zero, so $m = n$) at the pose the driver "
                r"fixes, its Jacobian $B$, the wheel-centre Jacobian $J_x$ and a load $F$, find "
                r"$\lambda \in \mathbb{R}^{n}$ with $B^{\mathsf T}\lambda = -J_x^{\mathsf T}F$, and for each "
                r"joint $j$ the force $f_j = (B_{R_j}^{\mathsf T}\lambda_{R_j})_U$ it puts on the upright.",
                ("n", r"\mathbb{N}", "pose coordinates and, here, rows (21)"),
                ("B", r"\mathbb{R}^{n \times n}", r"Jacobian of all rows at the rigid pose, $\Phi_q$"),
                ("J_x", r"\mathbb{R}^{3 \times n}", r"wheel-centre Jacobian $\partial x / \partial q$"),
                ("F", r"\mathbb{R}^{3}", "load at the wheel centre (N); $F_x$ and $F_z$ are the sliders"),
                (r"\lambda", r"\mathbb{R}^{n}", "multipliers: N for a row in metres, N·m for one in radians"),
                ("g_i, c_i", r"\mathbb{R}, (0, \infty)", "a spring row's deflection (m) and compliance (m/N), for comparison"),
                ("R_j", r"\subset \{1, \dots, n\}", "the rows of joint $j$"),
                ("U", r"\subset \{1, \dots, n\}", "the upright's three position coordinates"),
                ("f_j", r"\mathbb{R}^{3}", "force of joint $j$ on the upright (N)"),
                ("p_k", r"\mathbb{R}^{3}", "a named point at the rigid pose: lbj, ubj, wc, tri, tro (m)"),
                ("e", r"S^{2}", "unit vector of the steering axis, lbj to ubj"),
                ("M_e", r"\mathbb{R}", "moment of the load about the steering axis (N·m)"),
                (r"\ell", r"\mathbb{R}", "moment about that axis of a unit push along the tie rod (m)"),
                connects=(
                    r"Setting every compliance to zero turns the corner back into the square rigid "
                    r"system ($m = n = 21$), where the driver locks the pose and the Jacobian $B$ "
                    r"is independent of the load $F$. Stationarity of the Lagrangian then reduces "
                    r"to the single linear system $B^{\mathsf T}\lambda = -J_x^{\mathsf T}F$, "
                    r"mapping the wheel-centre load $F \in \mathbb{R}^3$ linearly through "
                    r"$J_x^{\mathsf T}$ to the multiplier vector $\lambda \in \mathbb{R}^{21}$. "
                    r"Extracting each joint $j$'s rows $R_j$ on the upright's position coordinates "
                    r"$U$ gives its physical force $f_j = (B_{R_j}^{\mathsf T}\lambda_{R_j})_U$ on "
                    r"the upright, which can be checked independently against the steering-axis "
                    r"moment balance using $e$, $M_e$, and $\ell$."
                ),
                notes={
                    r"$B$ and $J_x$ — how the load enters stationarity": (
                        r"$B = \Phi_q \in \mathbb{R}^{21 \times 21}$ is the full square constraint "
                        r"Jacobian at the rigid pose, and $J_x = \partial x/\partial q \in "
                        r"\mathbb{R}^{3 \times 21}$ maps pose variations to wheel-centre "
                        r"displacement. The virtual work of $F$ is $F^{\mathsf T} J_x\,\delta q$, "
                        r"so $-J_x^{\mathsf T} F \in \mathbb{R}^{21}$ is the generalised-force "
                        r"vector on the right-hand side of $B^{\mathsf T}\lambda = -J_x^{\mathsf T}F$."
                    ),
                    r"$\lambda$ and $(g_i, c_i)$ — sign and units of multipliers": (
                        r"Comparing a spring's energy gradient $(g_i/c_i)\nabla g_i$ against a "
                        r"rigid row's contribution $-\lambda_i \nabla\Phi_i$ shows that "
                        r"$-\lambda_i$ is row $i$'s tension. Each entry carries units of joules "
                        r"per unit of its row: newtons for a row in metres, newton-metres for a "
                        r"row in radians, and no physical force for quaternion-norm rows."
                    ),
                    r"$R_j$, $U$, and $f_j$ — projecting multipliers onto the upright": (
                        r"$R_j \subset \{1, \dots, 21\}$ selects the rows belonging to joint $j$ "
                        r"(`lca-up`, `uca-up`, or `tie-rod`), and $U \subset \{1, \dots, 21\}$ "
                        r"selects the upright's three translation coordinates. Restricting "
                        r"$B^{\mathsf T}\lambda$ to those indices gives $f_j \in \mathbb{R}^3$, "
                        r"the force (N) that joint $j$ exerts on the upright."
                    ),
                    r"$p_k$ and $e$ — named points and the steering axis": (
                        r"$p_k \in \mathbb{R}^3$ (m) denotes the world coordinates of `lbj`, "
                        r"`ubj`, `wc`, `tri`, or `tro` at the rigid pose. The dimensionless unit "
                        r"vector $e = (p_{\text{ubj}} - p_{\text{lbj}})/\lVert p_{\text{ubj}} - "
                        r"p_{\text{lbj}} \rVert \in S^2$ defines the steering (kingpin) axis "
                        r"through both ball joints."
                    ),
                    r"$M_e$ and $\ell$ — moment balance about the steering axis": (
                        r"$M_e = ((p_{\text{wc}} - p_{\text{lbj}}) \times F) \cdot e$ (N·m) is "
                        r"the moment of the load $F$ about the steering axis $e$. $\ell$ (m) is "
                        r"the moment about $e$ produced by a unit push along the tie rod from "
                        r"`tri` to `tro`, so static moment balance about $e$ determines the "
                        r"tie-rod force as $-M_e / \ell$."
                    ),
                },
            ),
            mo.md(r"""
            Set every compliance to zero: the bush rows become rigid rows, and the corner is the
            square rigid model again, with one multiplier per row. What is a multiplier? Compare
            a spring row with a rigid one in the stationarity condition. A spring row
            contributes $(g_i/c_i)\,a_i$ to $\nabla\Pi$: its tension $g_i/c_i$ times the
            direction in which it stretches. A rigid row contributes $-\lambda_i a_i$ instead.
            So **$-\lambda_i$ is the tension of row $i$**: the force the row must carry to keep
            $g_i = 0$. Its unit is the unit of energy over the unit of the row: newtons for a
            row in metres, newton-metres for a row in radians.

            Because the driver row fixes the pose, $B$ does not depend on the load, and in the
            rigid corner $B^{\mathsf T}\lambda = \nabla\Pi = -J_x^{\mathsf T}F$ is one linear
            solve: the reactions are linear in the load. The tie rod is the row that stops the
            wheel steering.
            """),
            tie_pred,
        ]
    )
    return tie_pred, tie_q


@app.cell
def _(learn, mo):
    load_x = mo.ui.slider(-3000, 3000, value=1800, step=100, show_value=True, label="sideways load F_x at the wheel centre (N)")
    load_z = mo.ui.slider(-7000, 0, value=-3500, step=100, show_value=True, label="vertical load F_z at the wheel centre (N)")
    learn.figure("nb-s06-bush", height="560px")
    return load_x, load_z


@app.cell
def _(learn, load_x, load_z, mo, np, tie_pred, tie_q, ubj):
    _B, _Jx, _names, _up = np.asarray(ubj["B"]), np.asarray(ubj["Jx"]), ubj["names"], ubj["up"]
    _p = {k: np.asarray(v) for k, v in ubj["points"].items()}

    def _reactions(force):
        lam = np.linalg.solve(_B.T, -_Jx.T @ force)
        table = {}
        for joint, label in (("lca-up", "lower ball joint"), ("uca-up", "upper ball joint"), ("tie-rod", "tie rod")):
            rows = [i for i, name in enumerate(_names) if name.startswith(joint + ".")]
            table[label] = _B[rows][:, _up].T @ lam[rows]
        return lam, table | {"load at the wheel centre": _Jx[:, _up].T @ force}

    def _table(table):
        lines = [f"| {k} | {v[0]:.1f} | {v[1]:.1f} | {v[2]:.1f} |" for k, v in table.items()]
        total = sum(table.values())
        return "| force on the upright | x (N) | y (N) | z (N) |\n|---|---|---|---|\n" + "\n".join(lines) + (
            f"\n| **sum** | {total[0]:.1e} | {total[1]:.1e} | {total[2]:.1e} |"
        )

    _lam, _at_study = _reactions(np.asarray(ubj["F"]))
    _tie = _lam[_names.index("tie-rod.length")]
    _axis = (_p["ubj"] - _p["lbj"]) / np.linalg.norm(_p["ubj"] - _p["lbj"])
    _push = (_p["tro"] - _p["tri"]) / np.linalg.norm(_p["tro"] - _p["tri"])
    _moment = float(np.cross(_p["wc"] - _p["lbj"], np.asarray(ubj["F"])) @ _axis)
    _lever = float(np.cross(_p["tro"] - _p["lbj"], _push) @ _axis)
    _drive = _lam[_names.index("lca-ground.rz")]
    _lam_now, _now = _reactions(np.array([load_x.value, 0.0, load_z.value]))
    learn.reveal(
        tie_q,
        tie_pred.value,
        mo.vstack(
            [
                mo.md(
                    f"The tie rod's multiplier is **{_tie:.2f}** (row in metres, so newtons): "
                    f"{abs(_tie):.1f} N of {'compression' if _tie > 0 else 'tension'}. Below, each "
                    "joint's force on the upright is that joint's rows of $B^{\\mathsf T}\\lambda$, in "
                    "the upright's position coordinates. Together with the load they balance:"
                ),
                mo.md(_table(_at_study)),
                mo.md(
                    f"""
                    **A second method for the tie rod.** A ball joint carries no moment, and its
                    force passes through its own centre, so neither ball joint has a moment about
                    the steering axis through them. Only the tie rod does. The load's moment about
                    that axis is {_moment:.3f} N·m, and a unit push along the tie rod has a lever of
                    {_lever:.4f} m about it, so the tie rod pushes with {-_moment / _lever:.3f} N:
                    the multiplier, to {abs(-_moment / _lever - _tie):.0e} N.

                    The driver's multiplier is {_drive:.0f} (row in radians, so N·m): the torque
                    the actuator holds at the lower arm's hinge. In a car the spring and damper
                    provide it.

                    **Move the load.** The reactions are linear in it; at zero load every
                    multiplier is zero, and a bush with no force through it has no deflection.
                    """
                ),
                load_x,
                load_z,
                mo.md(_table(_now) + f"\n\nTie-rod multiplier at this load: {_lam_now[_names.index('tie-rod.length')]:.2f}."),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Reading every multiplier as a force in newtons.",
                "A multiplier is a force *per unit of its row*. A row in metres gives newtons and "
                "the driver's row in radians gives newton-metres. The hinges' rotation rows are "
                "$\\sin(\\theta/2)$ components, so the moment they carry is about $\\lambda/2$. The "
                "three quaternion-norm rows hold $|q| = 1$; their multipliers are no force at all. "
                "Rescale a row by $s$ and its multiplier scales by $1/s$; the physics does not.",
                "a force balance on one body: the load plus the reactions read from $\\lambda$ sum to "
                "zero, as in the table above.",
            ),
            learn.breaks(learn.bank.breaks("s06", 3)),
        ]
    )


@app.cell
def _(learn, mo):
    ladder_q = learn.Question(
        prompt="Stiffen the bush by decades, $c = 10^{-5}$ down to $10^{-16}$ m/N, and compare each "
        "rung with the rigid answer. Which goes wrong first?",
        options={
            "the pose: the solver can no longer place the wheel": (
                "The pose error keeps falling tenfold per decade down to the stiffest rungs. "
                "Placing the wheel is a well-posed question at every $c$."
            ),
            "neither: compliance is stored, so the stiff limit stays well conditioned": (
                "Storing $c$ makes $c = 0$ the rigid row exactly. For small $c > 0$ the residual "
                "still divides by $c$, and the Newton matrix's condition number grows like $1/c$."
            ),
            "the bush force: it is a deflection near rounding divided by a tiny c": (
                "$g$ is known to about $\\epsilon$ times a length, and $g/c$ multiplies that error "
                "by $1/c$. The pose converges; the force turns round in a V."
            ),
        },
        answer="the bush force: it is a deflection near rounding divided by a tiny c",
        revisit="s06 §4",
    )
    ladder_pred = learn.predict(ladder_q)
    mo.vstack(
        [
            mo.md(
                """
                ## 4. The stiffness ladder, and where it stops
                """
            ),
            learn.setting(
                r"Given the rigid answer $(q^0, \lambda^0)$ and the ladder $\mathcal{C}$ of bush "
                r"compliances, compute for each $c \in \mathcal{C}$ the bushed equilibrium $(q_c, \lambda_c)$ "
                r"and the errors $e_q(c)$ and $e_f(c)$, and find how each depends on $c$.",
                (r"\mathcal{C}", r"\{10^{-5}, 10^{-6}, \dots, 10^{-16}\}", "the rungs, one per decade (m/N)"),
                ("c", r"\mathcal{C}", "compliance of each of the three bush components (m/N)"),
                ("q^0, q_c", r"\mathbb{R}^{n}", "rigid and bushed poses (m, and quaternion components)"),
                (r"\lambda^0", r"\mathbb{R}^{n}", "rigid multipliers; $-\\lambda^0_i$ is row $i$'s tension (N)"),
                ("S", r"\subset \{1, \dots, n\}", "the three bush rows"),
                ("g_i", r"\mathbb{R}^{n} \to \mathbb{R}", "deflection of bush row $i$ (m)"),
                ("e_q", r"\mathcal{C} \to [0, \infty)", r"pose error $\max_j \lvert q_{c,j} - q^0_j \rvert$"),
                ("e_f", r"\mathcal{C} \to [0, \infty)", r"force error $\max_{i \in S} \lvert g_i(q_c)/c + \lambda^0_i \rvert$ (N)"),
                ("p", r"\mathbb{R}", r"observed order per decade, $\log_{10}(e(10c)/e(c))$"),
                (r"\epsilon", r"\mathbb{R}", r"machine epsilon, $2^{-52}$"),
                ("K(c)", r"\mathbb{R}^{39 \times 39}", "§1's KKT matrix with $H = H_0 + A^{\\mathsf T}A/c$"),
                ("A", r"\mathbb{R}^{3 \times n}", "the bush rows of the Jacobian; $B$ the 18 rigid ones"),
                ("R(c)", r"\mathbb{R}^{42 \times 42}", "the same system with the spring force as an unknown"),
                (r"\kappa", r"[1, \infty]", "2-norm condition number"),
                (r"F_{\mathrm{ref}}", r"(0, \infty)", "otkd's load scale (N); converged means stationarity below $10^{-9}$ of it"),
                connects=(
                    r"Stepping compliance $c$ down through the decade ladder "
                    r"$\mathcal{C} = \{10^{-5}, \dots, 10^{-16}\}$ m/N produces a sequence of "
                    r"bushed equilibria $(q_c, \lambda_c)$ that approach the rigid reference "
                    r"$(q^0, \lambda^0)$ at $c = 0$. At each rung, the pose discrepancy $e_q(c)$ "
                    r"and the bush-force discrepancy $e_f(c)$ (comparing $g_i(q_c)/c$ against "
                    r"$-\lambda_i^0$ over the three bush rows $S$) are measured alongside their "
                    r"per-decade convergence order $p$ and machine epsilon $\epsilon$. Tracking "
                    r"the 2-norm condition number $\kappa$ of both otkd's eliminated KKT matrix "
                    r"$K(c)$ and the force-unknown formulation $R(c)$ links the ladder's accuracy "
                    r"and otkd's stationarity test (scaled by $F_{\mathrm{ref}}$) to "
                    r"linear-algebra conditioning."
                ),
                notes={
                    r"$(q^0, \lambda^0)$ versus $q_c$ — rigid limit and bushed rung": (
                        r"$(q^0, \lambda^0)$ is the exact $c = 0$ rigid solution from §3, where "
                        r"all 21 rows are hard constraints. For each $c \in \mathcal{C}$, "
                        r"$q_c \in \mathbb{R}^{21}$ is the bushed equilibrium solved with "
                        r"$c_x = c_y = c_z = c$ on the three upper-ball-joint rows $S$."
                    ),
                    r"$e_q(c)$ versus $e_f(c)$ — pose error and force error": (
                        r"$e_q(c) = \max_j \lvert q_{c,j} - q_j^0 \rvert$ measures the maximum "
                        r"coordinate gap in pose space (mixed metres and quaternion components). "
                        r"$e_f(c) = \max_{i \in S} \lvert g_i(q_c)/c + \lambda_i^0 \rvert$ (N) "
                        r"compares each bush component's spring tension $g_i(q_c)/c$ with the "
                        r"rigid tension $-\lambda_i^0$."
                    ),
                    r"$p$ — observed order per decade": (
                        r"Computed between consecutive rungs separated by a factor of 10 in "
                        r"compliance as $\log_{10}(e(10c)/e(c))$ (dimensionless). A value near "
                        r"$1$ indicates that the error falls tenfold for each decade reduction "
                        r"in $c$."
                    ),
                    r"$A$ and $B$ — splitting the Jacobian": (
                        r"The $21 \times 21$ rigid Jacobian splits into $A \in \mathbb{R}^{3 \times 21}$ "
                        r"for the three bush rows $S$ and $B \in \mathbb{R}^{18 \times 21}$ for "
                        r"the remaining 18 rigid rows. Both blocks are evaluated at the rigid "
                        r"pose to inspect conditioning across $\mathcal{C}$."
                    ),
                    r"$K(c)$ versus $R(c)$ — eliminated versus force-unknown KKT": (
                        r"$K(c) \in \mathbb{R}^{39 \times 39}$ eliminates the spring forces "
                        r"analytically into $H = H_0 + A^{\mathsf T}A/c$, matching the equations "
                        r"otkd solves in $(q, \lambda)$. $R(c) \in \mathbb{R}^{42 \times 42}$ "
                        r"keeps the three bush forces $f \in \mathbb{R}^3$ as explicit unknowns "
                        r"with the extra rows $A\,\delta q - c\,\delta f = 0$."
                    ),
                    r"$\kappa$ and $F_{\mathrm{ref}}$ — conditioning and stopping scale": (
                        r"$\kappa(M) = \sigma_{\max}(M)/\sigma_{\min}(M) \in [1, \infty]$ is the "
                        r"dimensionless 2-norm condition number of a matrix. otkd accepts a rung "
                        r"when the rigid rows are below $10^{-12}$ and the stationarity residual "
                        r"divided by $F_{\mathrm{ref}}$ (N) is below $10^{-9}$."
                    ),
                },
            ),
            mo.md(r"""
            The rigid corner is the bushed one at $c = 0$. A program cannot reach a limit, only
            approach it, so the evidence is a ladder: one rung per decade of $c$, all three
            components together, each rung solved by otkd's `equilibrium` from the design pose.
            Where otkd refuses a rung, the same residual is solved by `trf` from the previous
            rung's answer, with no convergence test, to see what the refusal is protecting.

            Two errors against the rigid answer: the **pose error**
            $\max_j |q_j - q_j^{\text{rigid}}|$, and the **force error**
            $\max_i |g_i/c + \lambda_i^{\text{rigid}}|$ in newtons, since by §3 a spring's tension
            $g_i/c$ should tend to $-\lambda_i$.
            """),
            ladder_pred,
        ]
    )
    return ladder_pred, ladder_q


@app.cell
def _(mo, ubj):
    rung_pick = mo.ui.slider(
        steps=sorted(s["c"] for s in ubj["ladder"]), value=ubj["ladder"][3]["c"], show_value=True,
        label="rung: compliance c (m/N)",
    )
    return (rung_pick,)


@app.cell
def _(
    alt,
    kkt_matrices,
    ladder_pred,
    ladder_q,
    learn,
    math,
    mo,
    np,
    pl,
    rung_pick,
    ubj,
):
    _steps = ubj["ladder"]
    _bush = ["uca-up.tx", "uca-up.ty", "uca-up.tz"]
    _rows, _long = [], []
    for _k, _s in enumerate(_steps):
        _K, _R = kkt_matrices(ubj, _bush, _s["c"])
        _prev = _steps[_k - 1] if _k else None
        _rows.append({
            "c (m/N)": f"{_s['c']:.0e}",
            "solved by": "continuation" if _s["refused"] else "otkd",
            "pose error": f"{_s['pose']:.2e}",
            "order": f"{math.log10(_prev['pose'] / _s['pose']):.2f}" if _prev else "",
            "force error (N)": f"{_s['force_error']:.2e}",
            "force order": f"{math.log10(_prev['force_error'] / _s['force_error']):.2f}" if _prev else "",
            "stationarity": f"{_s['stationarity']:.1e}",
            "cond K": f"{np.linalg.cond(_K):.1e}",
            "cond, regularised": f"{np.linalg.cond(_R):.1e}",
        })
        for _what, _v in (("pose error", _s["pose"]), ("force error (N)", _s["force_error"])):
            _long.append({"c": _s["c"], "error": _v, "quantity": _what,
                          "solved by": "continuation" if _s["refused"] else "otkd"})
    _frame = pl.DataFrame(_long)
    _rule = alt.Chart(pl.DataFrame({"c": [rung_pick.value]})).mark_rule(strokeDash=[4, 4]).encode(x="c:Q")

    def _panel(quantity):
        return learn.style(
            alt.Chart(_frame.filter(pl.col("quantity") == quantity)).mark_line(point=True).encode(
                x=alt.X("c:Q", scale=alt.Scale(type="log", reverse=True), title="compliance c (m/N)"),
                y=alt.Y("error:Q", scale=alt.Scale(type="log"), title=quantity),
                shape="solved by:N",
            ) + _rule,
            width=270,
            height=230,
        )

    _stiff = [s for s in _steps if not s["refused"] and 1e-9 <= s["c"] <= 1e-6]
    _soft = [s for s in _steps if 1e-14 <= s["c"] <= 1e-12]
    _C = float(np.median([s["force_error"] / s["c"] for s in _stiff]))
    _D = float(np.median([s["force_error"] * s["c"] for s in _soft]))
    _best = min(_steps, key=lambda s: s["force_error"])
    _first_refused = next(s for s in _steps if s["refused"])
    _tol = 1e-9 * ubj["scale"]
    _trf, _trf_unscaled = ubj["trf_condition"]
    _Kp, _ = kkt_matrices(ubj, _bush, ubj["probe"])
    _here = min(zip(_rows, _steps), key=lambda rs: abs(math.log10(rs[1]["c"] / rung_pick.value)))[0]
    _orders = [math.log10(a["pose"] / b["pose"]) for a, b in zip(_steps, _steps[1:]) if b["c"] >= 1e-10]
    _over = next(s for s in _steps if s["stationarity"] > 1e-9)
    _slope = float(np.median([s["pose"] / s["c"] for s in _stiff]))
    _short = [s for s in _steps if abs(math.log10(s["pose"] / (_slope * s["c"]))) > math.log10(2)]
    _last = _steps[-1]
    _pose_line = (
        f"The pose has no $1/c$ in it: at {_last['c']:.0e} its error is {_last['pose']:.1e}, "
        f"{_last['pose'] / (_slope * _last['c']):.2f} times the stiff rungs' slope times $c$."
        + (
            " The continuation at " + ", ".join(f"{s['c']:.0e} (pose error {s['pose']:.1e})" for s in _short)
            + " stops short of its answer: a failure of that solve, not of the model."
            if _short else ""
        )
    )
    if _over["c"] == _first_refused["c"]:
        _refusal = (f"The first rung where it exceeds $10^{{-9}}$ and the first rung otkd refuses are both "
                    f"{_over['c']:.0e}: past that point no solve meets the tolerance.")
    else:
        _refusal = (
            f"otkd first refuses at {_first_refused['c']:.0e}, where the continuation, started from the "
            f"neighbouring rung's answer, reaches {_first_refused['stationarity']:.1e}: otkd, started "
            f"from the design pose, stops on its step tolerance first. From {_over['c']:.0e} even the "
            "continuation does not meet the tolerance."
        )
    learn.reveal(
        ladder_q,
        ladder_pred.value,
        mo.vstack(
            [
                mo.hstack([_panel("pose error"), _panel("force error (N)")]),
                rung_pick,
                mo.md(
                    f"At $c$ = {_here['c (m/N)']}: pose error {_here['pose error']}, force error "
                    f"{_here['force error (N)']} N, solved by {_here['solved by']}, scaled stationarity "
                    f"{_here['stationarity']}, condition number of $K$ {_here['cond K']}."
                ),
                mo.ui.table(_rows, selection=None, page_size=12),
                mo.md(
                    f"""
                    **The rate.** Expand about the rigid answer: $q(c) = q^{{\\text{{rigid}}}} + c\\,q' + O(c^2)$
                    and $g/c = -\\lambda^{{\\text{{rigid}}}} + O(c)$. Both errors are first order: the
                    pose's observed order per decade (M01's, with a decade as the step) is between
                    {min(_orders):.3f} and {max(_orders):.3f} down to $10^{{-10}}$. On the stiff rungs
                    the force error is $C c$ with $C$ = {_C:.2e} N per m/N.

                    **The V.** The deflection $g$ is a difference of coordinates of order a few
                    tenths of a metre, so it is known only to about $\\epsilon$ times that length,
                    whatever the solver does. Dividing by $c$ turns that into a force error $D/c$.
                    The soft rungs give $D$ = {_D:.1e} m, which is machine epsilon times
                    {_D / 2.220446049250313e-16:.2f} m. The total is M01's V,

                    $$
                    E(c) \\approx C c + \\frac{{D}}{{c}}, \\qquad c^* = \\sqrt{{D / C}} ,
                    $$

                    which puts the bottom at $c^*$ = {math.sqrt(_D / _C):.1e} m/N; the ladder's
                    smallest force error is at {_best['c']:.0e}. {_pose_line}

                    **Where otkd stops.** otkd's convergence test asks for stationarity below
                    $10^{{-9}}$ of $F_{{\\text{{ref}}}}$ = {ubj['scale']:.0f} N, that is {_tol:.1e} N. The
                    stationarity column is the best the residual reaches, and it grows as $c$ shrinks.
                    {_refusal} otkd's message: "{_first_refused['refused'].rstrip('.')}". Within a decade of the
                    floor the starting point decides; beyond it the force is heading up the V.

                    **The conditioning.** That growth is the KKT matrix's. With $H = H_0 + A^{{\\mathsf T}}A/c$
                    its condition number grows like $1/c$ (the `cond K` column). That is the matrix
                    `trf` differentiates: at $c$ = {ubj['probe']:.0e}, a finite-difference Jacobian of
                    otkd's residual has condition number {_trf_unscaled:.2e} with the stationarity rows
                    unscaled, against {np.linalg.cond(_Kp):.2e} for $K$ built here; otkd's scaling by
                    $F_{{\\text{{ref}}}}$ brings it to {_trf:.1e}, the same $1/c$ growth from a lower start.
                    Storing compliance makes $c = 0$ the rigid row exactly; it does not help small
                    $c > 0$, because the residual forms $g/c$ (otkd's design note now says so). Make the spring force $f$ an unknown
                    with the row $g - c f = 0$ and the Newton matrix becomes
                    $\\begin{{bmatrix}} H_0 & A^{{\\mathsf T}} & B^{{\\mathsf T}} \\\\ A & -cI & 0 \\\\ B & 0 & 0 \\end{{bmatrix}}$,
                    whose condition number (`cond, regularised`) does not grow at all: M04 §6's $-1/k$
                    in the corner. That is a design option, not what otkd does.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo, ubj):
    _late = ubj["ladder"][-3]
    _best = min(ubj["ladder"], key=lambda s: s["force_error"])
    mo.vstack(
        [
            learn.source_file(
                "solvers/otkd/tests/test_stiffness_limit.py", language="python", start=18, end=28,
                note="otkd's own limit test, on the tie-rod model: camber deviation falls monotonically "
                "over three rungs. It asserts the direction, not the order, and it stops at "
                "$10^{-6}$, far above the V.",
            ),
            learn.watch_out(
                "Trusting the force from the stiffest run because its pose converged.",
                f"At $c$ = {_late['c']:.0e} the pose error is {_late['pose']:.1e}, still first order, "
                f"but the force error is {_late['force_error']:.1e} N, against {_best['force_error']:.1e} N "
                f"at {_best['c']:.0e}. Right displacements, wrong forces: the force carries a $1/c$ "
                "the pose does not.",
                "plot the force error, not only the pose error, against $c$, and report the force "
                "from the bottom of the V; or read it off the rigid multiplier, which has no $1/c$.",
            ),
            learn.breaks(learn.bank.breaks("s06", 4)),
        ]
    )


@app.cell
def _(learn, mo):
    axial_q = learn.Question(
        prompt="The bush's pin runs fore and aft ($y$), as a wishbone pivot's does, so $x$ and $z$ "
        "are radial and $y$ is axial. Make the axial compliance five times the radial "
        "($c_y = 5 \\times 10^{-6}$, $c_x = c_z = 10^{-6}$ m/N). The camber shift at rest",
        options={
            "rises about five times": (
                "Five times would follow if the camber saw the axial rate. It sees the $x$ "
                "deflection, which is radial here."
            ),
            "falls, because the softer axis takes load off the radial ones": (
                "The load path barely moves: the $y$ row carries about 100 N either way, so the $x$ "
                "deflection and the camber hardly change."
            ),
            "barely changes": (
                "The camber shift is the $x$ deflection over the height between the ball joints. "
                "A softer $y$ changes a deflection that hardly tilts the wheel and carries little load."
            ),
        },
        answer="barely changes",
        revisit="s06 §5",
    )
    axial_pred = learn.predict(axial_q)
    mo.vstack(
        [
            mo.md(
                """
                ## 5. Which components deserve compliance, and radial against axial
                """
            ),
            learn.setting(
                r"Given the bushed corner at rest under the study load, with per-component "
                r"compliances $c = (c_x, c_y, c_z) \in [0, \infty)^3$ built from a radial compliance "
                r"$c_r$, a pin direction $a$ and a ratio $\rho$ ($c_a = \rho c_r$, the other two $c_r$), "
                r"find the camber and toe shifts $\Delta\gamma(c)$ and $\Delta\psi(c)$, and which "
                r"components' compliance moves them.",
                ("c_r", r"(0, \infty)", "radial compliance, $10^{-6}$ m/N"),
                ("a", r"\{x, y, z\}", "the pin's direction, the bush's axial direction"),
                (r"\rho", r"[1, 10]", "axial over radial compliance, dimensionless"),
                ("c_a", r"(0, \infty)", r"axial compliance $\rho c_r$ (m/N)"),
                (r"\lambda^0_i", r"\mathbb{R}", "rigid multiplier of bush row $i$; $f_i = -\\lambda^0_i$ its tension (N)"),
                ("g_i", r"\mathbb{R}", "deflection of bush component $i$ at the answer (m)"),
                (r"\Delta\gamma", r"[0, \infty)^3 \to \mathbb{R}", "camber shift from the rigid corner at rest (deg)"),
                (r"\Delta\psi", r"[0, \infty)^3 \to \mathbb{R}", "toe shift from the rigid corner at rest (deg)"),
                ("c_t", r"(0, \infty)", "the tie rod's compliance in the compliant example (m/N)"),
                connects=(
                    r"An anisotropic bush is specified by a radial compliance $c_r$, a pin axis "
                    r"$a \in \{x, y, z\}$, and an axial-to-radial ratio $\rho \in [1, 10]$, which "
                    r"together assign $c_a = \rho c_r$ along direction $a$ and $c_r$ along the "
                    r"other two directions to form $c = (c_x, c_y, c_z) \in [0, \infty)^3$. Under "
                    r"the rest load, each component's rigid tension $f_i = -\lambda_i^0$ from §3 "
                    r"pairs with its compliance $c_i$ to drive its deflection $g_i$ and the "
                    r"resulting camber and toe shifts $\Delta\gamma(c)$ and $\Delta\psi(c)$. "
                    r"Comparing those directional and single-component shifts against the "
                    r"compliant tie-rod example (compliance $c_t$) shows how joint load and bush "
                    r"orientation jointly govern which compliances move each wheel angle."
                ),
                notes={
                    r"$c_r$, $\rho$, and $c_a$ — building the compliance triple": (
                        r"A bush sleeve is stiffer radially (across the pin, compliance "
                        r"$c_r = 10^{-6}$ m/N) than axially (along the pin, compliance "
                        r"$c_a = \rho c_r$ with $\rho \in [1, 10]$ dimensionless). Choosing the "
                        r"pin axis $a \in \{x, y, z\}$ puts $c_a$ on coordinate $a$ and $c_r$ on "
                        r"the other two."
                    ),
                    r"$\lambda_i^0$ and $g_i$ — rigid tension versus compliant deflection": (
                        r"$\lambda_i^0$ is the rigid multiplier of bush row $i$ from §3, so "
                        r"$f_i = -\lambda_i^0$ (N) is the tension that component carries at "
                        r"$c = 0$. At non-zero compliance $c_i$ (m/N), the equilibrium deflection "
                        r"$g_i$ (m) responds to both the component's compliance and the load it "
                        r"carries."
                    ),
                    r"$\Delta\gamma$ and $\Delta\psi$ — camber and toe shifts at rest": (
                        r"Maps from the compliance triple $c = (c_x, c_y, c_z) \in [0, \infty)^3$ "
                        r"to the change in rest camber and rest toe (degrees) relative to the "
                        r"rigid corner ($c = (0, 0, 0)$). Setting two components to zero isolates "
                        r"one component's contribution at a time."
                    ),
                    r"$c_t$ — tie-rod compliance": (
                        r"The scalar compliance (m/N) assigned to `tie-rod.length` in the "
                        r"separate `double-wishbone-compliant` example, where the upper ball "
                        r"joint stays rigid and only the tie rod is softened."
                    ),
                },
            ),
            mo.md(r"""
            A bush is a rubber sleeve between a pin and an eye. Pushed across the pin (radially)
            the rubber is squeezed; pushed along it (axially) the rubber is sheared, and the axial
            rate is usually the lower. otkd gives the joint one compliance per component, in the
            joint's site frame (here the world axes at the design pose), so a bush with a pin
            along $y$ has a radial compliance in $x$ and $z$ and an axial one in $y$.
            """),
            axial_pred,
        ]
    )
    return axial_pred, axial_q


@app.cell
def _(mo):
    axis_pick = mo.ui.dropdown(["x", "y", "z"], value="y", label="the pin (axial direction) runs along")
    ratio_pick = mo.ui.slider(1, 10, value=5, step=0.5, label="axial compliance / radial compliance")
    return axis_pick, ratio_pick


@app.cell
def _(axial_pred, axial_q, axis_pick, learn, math, mo, ratio_pick, tie_pl, ubj):
    _comp = ubj["components"]
    _all = min(ubj["ladder"], key=lambda s: abs(math.log10(s["c"]) + 6))
    _lam = {a: ubj["lam"][ubj["names"].index(f"uca-up.t{a}")] for a in "xyz"}
    _per = {a: _comp[f"{a} only"] for a in "xyz"}
    _single = "\n".join(
        f"| {a} | {-_lam[a]:+.1f} | {1e3 * 1e-6 * -_lam[a]:+.4f} | {_per[a]['camber']:+.6f} | {_per[a]['toe']:+.6f} |"
        for a in "xyz"
    )
    _sum = sum(p["camber"] for p in _per.values())

    def _linear(c):
        return sum(_per[a]["camber"] * c[a] / 1e-6 for a in "xyz"), sum(_per[a]["toe"] * c[a] / 1e-6 for a in "xyz")

    _check = _linear({"x": 1e-6, "y": 5e-6, "z": 1e-6})
    _chosen = {a: (ratio_pick.value if a == axis_pick.value else 1.0) * 1e-6 for a in "xyz"}
    _cam, _toe = _linear(_chosen)
    _tie = next(f for f in tie_pl["sweep"]["frames"] if f["theta"] == 0.0)
    _tie_g = _tie["springs"]["tie-rod.length"]
    _tie_lam = ubj["lam"][ubj["names"].index("tie-rod.length")]
    learn.reveal(
        axial_q,
        axial_pred.value,
        mo.vstack(
            [
                mo.md(
                    f"""
                    **Deflection is compliance times the rigid force.** Expand about $c = 0$:
                    $g_i = c_i f_i + O(c^2)$ with $f_i = -\\lambda_i$ from the rigid solve (§3). So the
                    rigid multipliers say, before any compliant solve, which components would move
                    and by how much. One component at a time, each at $10^{{-6}}$ m/N with the other
                    two rigid (otkd's equilibrium each time):
                    """
                ),
                mo.md(
                    "| component | rigid tension $-\\lambda$ (N) | $c f$ (mm) | camber shift (deg) | "
                    "toe shift (deg) |\n|---|---|---|---|---|\n" + _single
                ),
                mo.md(
                    f"""
                    The camber sees $x$: the top of the upright moving sideways. With all three at
                    $10^{{-6}}$ the full solve gives {_all['camber']:+.6f}°; the three single shifts
                    add to {_sum:+.6f}°, so to this accuracy the effects superpose. With the axial
                    $y$ five times softer, the linear estimate is {_check[0]:+.6f}° and the full
                    solve gives **{_comp['y five times softer']['camber']:+.6f}°**: the camber
                    barely notices the axial rate.

                    **Turn the pin.** The estimate below uses the single-component shifts, scaled by
                    each compliance; it is first order, so check one case with a full solve.
                    """
                ),
                axis_pick,
                ratio_pick,
                mo.md(
                    f"Radial compliance $10^{{-6}}$ m/N, axial {ratio_pick.value:g} times that, pin along "
                    f"${axis_pick.value}$: camber shift **{_cam:+.4f}°**, toe shift {_toe:+.4f}°. A pin "
                    "along $x$ puts the soft direction where the camber looks."
                ),
                mo.md(
                    f"""
                    **Which components deserve compliance.** A component that carries little load
                    gains little from it. The tie rod carries {abs(_tie_lam):.1f} N in the rigid
                    corner. The compliant example softens exactly that row at
                    $10^{{-6}}$ m/N: its committed export deflects it by {1e3 * _tie_g:+.4f} mm at
                    rest, $c$ times the rigid force, and moves the toe by {_tie['toe']:+.4f}° and the
                    camber by {_tie['camber']:+.4f}°. The same compliance at the upper ball joint,
                    which carries {-_lam['x']:.0f} N in $x$, moves the camber by
                    {_all['camber']:.3f}°. Which joint you soften decides which angle moves, and the
                    rigid multipliers say which joints are worth softening.

                    The book's §1.5 tie-rod table starts from this rung, {_tie['toe']:.3f}° of toe, and
                    its two softer rungs scale with $c$, to about 0.09° at $10^{{-5}}$ m/N.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s06", 5))


@app.cell
def _(learn, mo, ubj):
    _h = ubj["points"]["ubj"][2] - ubj["points"]["lbj"][2]
    _fx = -ubj["lam"][ubj["names"].index("uca-up.tx")]
    faded_a = learn.numeric(
        f"**Practice A (steps partly filled).** In the rigid corner the upper ball joint carries "
        f"{_fx:.0f} N in $x$. A bush of $c = 10^{{-6}}$ m/N there deflects "
        f"$\\delta_x = c f_x = \\;?$ m. The ball joints are $h$ = {_h:.2f} m apart in height, so the "
        "camber shifts by about $\\delta_x / h$ radians. Enter the shift in degrees.",
        step=0.001,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, math, ubj):
    _h = ubj["points"]["ubj"][2] - ubj["points"]["lbj"][2]
    _fx = -ubj["lam"][ubj["names"].index("uca-up.tx")]
    _est = math.degrees(1e-6 * _fx / _h)
    learn.check(
        faded_a.value,
        answer=_est,
        tolerance=0.005,
        worked=f"$\\delta_x$ = {1e-6 * _fx:.3e} m, and {1e-6 * _fx:.3e} / {_h:.2f} = "
        f"{1e-6 * _fx / _h:.3e} rad = {_est:.3f}°. The full solve with only $x$ compliant gives "
        f"{ubj['components']['x only']['camber']:.3f}°, and with all three "
        f"{min(ubj['ladder'], key=lambda s: abs(math.log10(s['c']) + 6))['camber']:.3f}°: the "
        "estimate ignores that the upright turns about the lower ball joint, not about a point "
        "directly below.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** The export's camber shift at rest is 0.1796° at 1 MN/m, and "
        "it is first order in the compliance. Enter the stiffness, in MN/m, at which the shift is 0.1°.",
        step=0.01,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "First order in $c$ means shift $= S c = S / k$ for some constant $S$.",
                "So $k_{0.1} = (0.1796 / 0.1) \\times 1$ MN/m.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(bushed_pl, faded_b, learn):
    _shift = next(f["camber"] for f in bushed_pl["sweep"]["frames"] if f["axis"][0] == 1e-6 and f["theta"] == 0.0)
    learn.check(
        faded_b.value,
        answer=_shift / 0.1,
        tolerance=0.02,
        worked=f"$k = {_shift} / 0.1 \\times 1$ = {_shift / 0.1:.2f} MN/m, the book's 1.8 MN/m. The "
        "export's 0.2 MN/m rung is softer than that and the 10 MN/m rung stiffer, so the ladder "
        "brackets it.",
    )


@app.cell
def _(learn, np, ubj):
    _steps = ubj["ladder"]
    practice_C = float(np.median([s["force_error"] / s["c"] for s in _steps if not s["refused"] and 1e-9 <= s["c"] <= 1e-6]))
    practice_D = float(np.median([s["force_error"] * s["c"] for s in _steps if 1e-14 <= s["c"] <= 1e-12]))
    faded_c = learn.numeric(
        f"**Practice C (on your own).** On §4's ladder the force error is about $C c$ with "
        f"C = {practice_C:.3g} N per m/N on the stiff rungs, and about $D / c$ with "
        f"D = {practice_D:.2g} m on the soft ones. Enter $\\log_{{10}}$ of the compliance at the "
        "bottom of the V.",
        step=0.01,
    )
    faded_c
    return faded_c, practice_C, practice_D


@app.cell
def _(faded_c, learn, math, practice_C, practice_D):
    _best = math.sqrt(practice_D / practice_C)
    learn.check(
        faded_c.value,
        answer=math.log10(_best),
        tolerance=0.1,
        worked=f"$E(c) = Cc + D/c$ has $E'(c) = C - D/c^2 = 0$ at $c^* = \\sqrt{{D/C}}$ = {_best:.2e} m/N, "
        f"so $\\log_{{10}} c^*$ = {math.log10(_best):.2f}. It is M01's best step with $p = 1$.",
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="Find the bush stiffness at which the camber shift at rest is exactly 0.1°, with "
            "otkd's equilibrium inside. Which method, and why?",
            options={
                "Time-step the bushed corner and read the camber when it settles": (
                    "Adding mass and waiting answers a static question with an integrator, a step "
                    "and a stopping rule, each a new error. The Deeper page's trap."
                ),
                "A bracketing or secant root-finder on the stiffness, one equilibrium per evaluation": (
                    "The shift is a smooth, monotone function of one number: a scalar root (M02). "
                    "Each evaluation is a KKT solve, and first-order theory gives a good bracket."
                ),
                "Gradient descent on the squared camber error over the stiffness": (
                    "It would get there, linearly (M04), on a problem a root-finder solves in a "
                    "handful of evaluations."
                ),
            },
            answer="A bracketing or secant root-finder on the stiffness, one equilibrium per evaluation",
            revisit="m02 §1",
        ),
        learn.Question(
            prompt="The loaded, bushed corner at one drive angle: find the pose. Which method, and why?",
            options={
                "Newton on the 21 rows, as for the rigid corner": (
                    "The spring rows are not equations $g = 0$. Solving them as rows returns the "
                    "rigid corner and ignores the load."
                ),
                "Least squares on all the rows, springs included": (
                    "That drives $g$ towards zero too, weighted by units: a compromise between the "
                    "rows, not a force balance."
                ),
                "The KKT system of the constrained minimum, solved for pose and multipliers": (
                    "Stationarity of the potential subject to the rigid rows: a saddle point, solved "
                    "in $(q, \\lambda)$ (M04 §6, M08 §3), and it returns the reactions."
                ),
            },
            answer="The KKT system of the constrained minimum, solved for pose and multipliers",
            revisit="m08 §3",
        ),
        learn.Question(
            prompt="Give the bushed corner a two-leg upper arm, so one rigid row is spare. What "
            "becomes of the answer?",
            options={
                "The pose is still determined, but the multipliers are not": (
                    "The spare row adds no restriction, so the pose is unchanged. $B^{\\mathsf T}$ "
                    "gains a null space (the left null space of $B$, M08 §2), and the spare row's "
                    "load can be split in any proportion."
                ),
                "Pose and multipliers are both unique if least squares converges": (
                    "Convergence does not remove a null space: any multiple of a left null vector "
                    "can be added to $\\lambda$ with the same residual."
                ),
                "The equilibrium no longer exists": (
                    "The spare row agrees with the others, so the mechanism is unchanged and so is "
                    "its equilibrium. Only the split of the force is undetermined."
                ),
            },
            answer="The pose is still determined, but the multipliers are not",
            revisit="m08 §2",
        ),
        learn.Question(
            prompt="You want the force the upper ball joint carries when it is effectively rigid, "
            "to eight significant figures. Which approach, and why?",
            options={
                "Read the multiplier from the rigid solve": (
                    "One linear solve with no $1/c$ in it: the limit itself. With no rigid model, "
                    "Richardson extrapolation of $g/c$ from first-order rungs would do (M01)."
                ),
                "Solve at the stiffest compliance otkd accepts and read g/c": (
                    "At $10^{-10}$ the first-order error is about $3.6 \\times 10^{-4}$ N on about "
                    "1.2 kN: fewer than eight figures."
                ),
                "Solve at the stiffest compliance that returns at all and read g/c": (
                    "That is up the right arm of the V: at $10^{-16}$ the rounding in $g/c$ is "
                    "far larger than at the bottom."
                ),
            },
            answer="Read the multiplier from the rigid solve",
            revisit="s06 §4",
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
    final = learn.quiz(learn.bank.questions("s06"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(bushed_pl, final, learn, math, mo, practice_C, practice_D, ubj):
    _all = min(ubj["ladder"], key=lambda s: abs(math.log10(s["c"]) + 6))
    _refused = next(s for s in ubj["ladder"] if s["refused"])
    _h = ubj["points"]["ubj"][2] - ubj["points"]["lbj"][2]
    _est = math.degrees(-1e-6 * ubj["lam"][ubj["names"].index("uca-up.tx")] / _h)
    _shift = next(f["camber"] for f in bushed_pl["sweep"]["frames"] if f["axis"][0] == 1e-6 and f["theta"] == 0.0)
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s06"), final.value),
            learn.takeaways(
                [
                    "A bush is a potential $\\tfrac12 g^2/c$, not a row. Under load the pose is a "
                    "constrained minimum; its stationarity is a KKT system in $(q, \\lambda)$, a saddle "
                    "point with inertia $(n, m, 0)$.",
                    "$-\\lambda_i$ is row $i$'s tension, per unit of the row: newtons for metres, "
                    "newton-metres for radians. Check it with a force balance.",
                    f"Deflection is about $c$ times the rigid force. At 1 MN/m the bush shifts the "
                    f"camber at rest by {_all['camber']:.2f}° but hardly tilts the curve: attach the "
                    "tolerance to the quantity asked.",
                    f"The stiff limit is first order in $c$. The force $g/c$ has a rounding floor "
                    f"$D/c$, so it turns round in a V; otkd's residual conditioning grows like $1/c$ "
                    f"and it refuses from $c$ = {_refused['c']:.0e}.",
                    "The rigid multipliers say which components deserve compliance, and a bush's "
                    "orientation decides which rate the answer sees.",
                ]
            ),
            learn.connection(
                "Name a model you use with a parameter taken to a limit (a stiff spring, a penalty, "
                "a small step). What would its ladder look like, and which output would show the V first?"
            ),
            learn.answers(
                {
                    "Practice A": f"{_est:.3f}°, against {ubj['components']['x only']['camber']:.3f}° "
                    "for the full solve with only $x$ compliant.",
                    "Practice B": f"{_shift / 0.1:.2f} MN/m.",
                    "Practice C": f"$\\log_{{10}} c^*$ = {math.log10(math.sqrt(practice_D / practice_C)):.2f}, "
                    "from $c^* = \\sqrt{D/C}$.",
                    "Mixed practice": "a scalar root-finder on $k$; the KKT system; pose determined, "
                    "multipliers not; the rigid multiplier.",
                }
            ),
            learn.derivations(learn.bank.derived("s06")),
        ]
    )


if __name__ == "__main__":
    app.run()
