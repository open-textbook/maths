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
    from open_textbook.otkd.problem import dynamics
    from open_textbook.otkd.problem.compile import SPRING

    import learn

    return SPRING, alt, dynamics, learn, math, mo, np, otkd, pl, sla


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # S07 — Mass and dampers

            §1.2 to §1.5 asked where the wheel *is*. §1.6 asks what it *does*: release the corner
            and it swings. That needs mass, and mass turns a set of algebraic constraints into a
            differential–algebraic equation. The model is otkd's `examples/quarter-car`: a chassis
            on a vertical slide, the double-wishbone corner hung from it, a coil-over that is a
            spring with no damper, and the tyre held on a road plane. This notebook asks how otkd
            integrates it, how to tell the integration is right, what the energy test cannot see,
            and what a damper would add.

            Book page: §1.6 *Mass and dampers*, Walkthrough, in `books/maths-applied`. The
            quarter-car numbers are otkd's own: the committed 3 s run the book draws, and live
            runs on the same model files, cached after the first.
            """),
            learn.question(
                "Released from its design pose, the quarter car swings for ever. How does otkd "
                "integrate a linkage with mass so that it stays a linkage, how do you know the "
                "integration is right, and what would a damper change?"
            ),
            learn.objectives(
                [
                    r"write a mechanism as $M\ddot q = f - \Phi_q^{\mathsf T}\lambda$, "
                    r"$\Phi(q) = 0$, and check that a multiplier is a force",
                    "reduce the index to the acceleration level, solve the saddle-point system, "
                    "and say why the reduced system drifts",
                    "measure the order of RK4's energy error on the real model, and say why "
                    "projection keeps the constraint at round-off",
                    "say what an energy test cannot detect, with otkd's unrotated inertia tensor "
                    "as the example",
                    "predict a damped quarter car's modes, overshoot and settling, and say why "
                    "§1.6 leaves the damper out",
                ],
                before="M01 (order), M05 (modes), M06 (time stepping and stability), M08 §3–§4 "
                "(the KKT saddle point; the moving corner).",
            ),
        ]
    )


@app.cell
def _(learn):
    order_q = learn.Question(
        prompt="Try first: otkd integrates the quarter car with classical RK4, order 4, and "
        "projects onto the constraints after every step. On M08's linear two-mass sketch, halving "
        "the step divided RK4's energy error by about 32. On the quarter car itself, halving the "
        "step divides the energy drift over the first 0.2 s by about",
        options={
            "32, as on the linear sketch": (
                "The linear sketch is special: there RK4's energy error is amplitude loss alone, "
                "$(h\\omega)^6/72$ a step, which sums to order 5. A nonlinear linkage turns the "
                "step's phase error into energy error too."
            ),
            "16, the method's own order": (
                "Order 4: the local error has a part across the energy surface, so the energy "
                "carries the method's order. The run without projection shows the same, so the "
                "projection is not the cause."
            ),
            "2, because the projection sets the order": (
                "The projection moves the state by about the local error, $O(h^5)$ a step, so "
                "it leaves RK4's order alone."
            ),
        },
        answer="16, the method's own order",
        revisit="s07 §3",
    )
    order_pred = learn.predict(order_q)
    order_pred
    return order_pred, order_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s07"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s07"), warm.value)


@app.cell
def _(learn, np, pl):
    book = learn.corner.read_payload(learn.corner.DATA / "quarter-car" / "trajectory.js")
    swing = pl.DataFrame(book["rows"])
    _t, _travel = swing["t"].to_numpy(), swing["travel"].to_numpy()
    _low = [i for i in range(1, len(_t) - 1) if _t[i] > 0.1 and _travel[i] <= _travel[i - 1] and _travel[i] <= _travel[i + 1]]
    period = float(_t[_low[0]])
    book_step = book["meta"]["duration"] / (book["meta"]["steps"] - 1)
    peak_travel = float(np.max(_travel))
    return book, book_step, period, peak_travel, swing


@app.cell
def _(SPRING, dynamics, np):
    def constrained(problem):
        return [i for i, row in enumerate(problem.rows) if row.group != SPRING]

    def projected(problem, h, duration):
        run = dynamics.integrate(
            problem, problem.q0(), np.zeros(problem.n), duration=duration, steps=round(duration / h) + 1
        )
        return {"t": run.t, "q": run.q, "qdot": run.qdot, "energy": run.energy, "constraint": run.constraint}

    def unprojected(problem, h, duration):
        g, theta, rows = problem.numbers(), problem.theta0(), constrained(problem)
        q, v = problem.q0(), np.zeros(problem.n)
        energy, violation = [dynamics.energy(problem, q, v)[2]], [0.0]
        for _ in range(round(duration / h)):
            k = [(v, dynamics.accelerations(problem, q, v).qddot)]
            for c in (0.5, 0.5, 1.0):
                vc = v + c * h * k[-1][1]
                k.append((vc, dynamics.accelerations(problem, q + c * h * k[-1][0], vc).qddot))
            q = q + h / 6 * (k[0][0] + 2 * k[1][0] + 2 * k[2][0] + k[3][0])
            v = v + h / 6 * (k[0][1] + 2 * k[1][1] + 2 * k[2][1] + k[3][1])
            energy.append(dynamics.energy(problem, q, v)[2])
            violation.append(float(np.max(np.abs(problem.evaluate(q, g, theta)[rows]))))
        return {"energy": np.array(energy), "constraint": np.array(violation)}

    def at_rest(problem, q, mass):
        v, g, theta = np.zeros(problem.n), problem.numbers(), problem.theta0()
        jac, _ = dynamics.acceleration_terms(problem, q, v, g, theta)
        saddle = np.block([[mass, jac.T], [jac, np.zeros((len(jac), len(jac)))]])
        rhs = np.concatenate([dynamics.forces(problem, q, v, g, theta), np.zeros(len(jac))])
        return np.linalg.solve(saddle, rhs), saddle

    return at_rest, constrained, projected, unprojected


@app.cell
def _(dynamics, np):
    def tensor_error(problem, q):
        bodies = problem.model.geometry.dynamics.bodies
        extra = np.zeros((problem.n, problem.n))
        for body in problem.moving:
            s = problem._qstart[body] + 3
            rotation, jw = dynamics._rotation(*q[s : s + 4]), dynamics._omega_map(*q[s : s + 4])
            inertia = dynamics._inertia(bodies[body].inertia)
            extra[s : s + 4, s : s + 4] = jw.T @ (rotation @ inertia @ rotation.T - inertia) @ jw
        return extra

    def rotations(problem, run):
        bodies, out = problem.model.geometry.dynamics.bodies, {}
        for body in problem.moving:
            s, inertia = problem._qstart[body] + 3, dynamics._inertia(bodies[body].inertia)
            given, true = [], []
            for q, v in zip(run["q"], run["qdot"]):
                omega, rotation = dynamics._omega_map(*q[s : s + 4]) @ v[s : s + 4], dynamics._rotation(*q[s : s + 4])
                given.append(0.5 * omega @ inertia @ omega)
                true.append(0.5 * omega @ rotation @ inertia @ rotation.T @ omega)
            angle = 2 * np.degrees(np.arccos(np.clip(np.abs(run["q"][:, s]), 0.0, 1.0)))
            error = float(np.max(np.abs(np.subtract(given, true))))
            out[body] = {"angle": float(angle.max()), "rotational": float(max(true)), "error": error}
        return out

    return rotations, tensor_error


@app.cell
def _(dynamics, np):
    def along(problem, run):
        g, theta = problem.numbers(), problem.theta0()
        coil = problem.row_index["coil.length"]
        rate = 1.0 / problem.compliance(g)[("coil", "length")]
        out = {"contact": [], "coil": [], "kinetic": [], "travel": []}
        for q, v in zip(run["q"], run["qdot"]):
            points = problem.world_points(q)
            out["contact"].append(dynamics.accelerations(problem, q, v).reactions["contact.gap"])
            out["coil"].append(float(problem.evaluate(q, g, theta)[coil]) * rate)
            out["kinetic"].append(dynamics.energy(problem, q, v)[0])
            out["travel"].append(float(points["wc"][2] - points["chassis-origin"][2]))
        out = {k: np.array(v) for k, v in out.items()}
        out["travel"] = 1000 * (out["travel"] - out["travel"][0])
        return out

    def release(problem):
        q, g = problem.q0(), problem.numbers()
        block = problem.model.geometry.dynamics
        state = dynamics.accelerations(problem, q, np.zeros(problem.n))
        lift = 0.0
        for body in problem.moving:
            jac, _ = problem.point_derivatives(body, block.bodies[body].com)
            lift += block.bodies[body].mass * (np.asarray(jac(*q, *g)).reshape(3, problem.n) @ state.qddot)[2]
        weight = -block.gravity[2] * sum(b.mass for b in block.bodies.values())
        return {"contact": state.reactions["contact.gap"], "weight": weight, "balance": weight + lift}

    return along, release


@app.cell
def _(along, at_rest, constrained, dynamics, np, otkd, projected, release, rotations, tensor_error, unprojected):
    def far_end(problem, run, travel):
        q = run["q"][int(np.argmax(travel))]
        mass = dynamics.mass_matrix(problem, q, problem.numbers())
        given, _ = at_rest(problem, q, mass)
        true, _ = at_rest(problem, q, mass + tensor_error(problem, q))
        contact = problem.n + constrained(problem).index(problem.row_index["contact.gap"])
        return {"heave": (given[2], true[2]), "contact": (given[contact], true[contact]),
                "largest": float(np.max(np.abs(true[: problem.n] - given[: problem.n])) / np.max(np.abs(given[: problem.n])))}

    def quarter_car(path):
        report = otkd.check(otkd.load(path))
        problem = report.problem
        groups = [row.group for row in problem.rows]
        _, saddle = at_rest(problem, problem.q0(), dynamics.mass_matrix(problem, problem.q0(), problem.numbers()))
        eig = np.linalg.eigvalsh(saddle)
        long = projected(problem, 0.02, 0.64)
        long |= along(problem, long)
        return {
            "n": problem.n, "groups": {k: groups.count(k) for k in set(groups)},
            "mobility": report.mobility, "redundancy": report.redundancy,
            "saddle": {"positive": int(np.sum(eig > 0)), "negative": int(np.sum(eig < 0)), "cond": float(np.linalg.cond(saddle))},
            "long": long, "release": release(problem), "rotations": rotations(problem, long),
            "far": far_end(problem, long, long["travel"]),
            "projected": {0.01: projected(problem, 0.01, 0.2), 0.005: projected(problem, 0.005, 0.2)},
            "raw": {h: unprojected(problem, h, 0.2) for h in (0.02, 0.01, 0.005)},
        }

    return (quarter_car,)


@app.cell
def _(learn, mo, quarter_car):
    with mo.persistent_cache(name="s07_otkd"):
        car = quarter_car(learn.corner.example("quarter-car"))
    return (car,)


@app.cell
def _(book, car, learn, mo, period, peak_travel, swing):
    moment = mo.ui.slider(0.0, 3.0, value=0.3, step=0.005, label="time t (s) in the committed 3 s run")
    _g = car["groups"]
    mo.vstack(
        [
            mo.md("""
            ## 1. A linkage with mass
            """),
            learn.setting(
                r"Given the moving bodies $\mathcal B$, the constraint map $\Phi$, the mass matrix "
                r"$M$, the forces $f$ and the design pose $q_0$, find $q : [0, t_f] \to \mathbb R^n$ "
                r"and $\lambda : [0, t_f] \to \mathbb R^m$ such that "
                r"$M(q)\ddot q + C(q, \dot q) = f(q, \dot q) - \Phi_q(q)^{\mathsf T}\lambda$ and "
                r"$\Phi(q) = 0$ for every $t \in [0, t_f]$, with $q(0) = q_0$ and $\dot q(0) = 0$. "
                r"The data are $\mathcal B, \Phi, M, f, q_0$; the unknowns are $q$ and $\lambda$.",
                (r"\mathcal B", r"\{\text{chassis}, \text{lca}, \text{uca}, \text{up}\}", "the moving bodies; the ground is fixed"),
                (r"b", r"\mathcal B", "one body"),
                (r"n", r"\mathbb N", "number of pose coordinates, seven per body"),
                (r"m", r"\mathbb N", "number of constraint rows: joint rows, the road contact, one quaternion norm per body"),
                (r"t,\ t_f", r"[0, t_f] \subset \mathbb R", "time and the end of the run (s); the committed run has $t_f$ = 3 s"),
                (r"q(t)", r"\mathbb R^{n}", "the poses: per body a position (m) and a unit quaternion (dimensionless)"),
                (r"\dot q,\ \ddot q", r"\mathbb R^{n}", "their first and second time derivatives (per s, per s²)"),
                (r"q_0", r"\mathbb R^{n}", "the design pose: positions zero, quaternions the identity"),
                (r"\Phi", r"\mathbb R^{n} \to \mathbb R^{m}", "the constraint map (m for a length row, dimensionless for an angle or norm row)"),
                (r"\Phi_q(q)", r"\mathbb R^{m \times n}", "its Jacobian"),
                (r"M(q)", r"\mathbb R^{n \times n}", "the mass matrix, symmetric (kg, kg m²)"),
                (r"C(q, \dot q)", r"\mathbb R^{n}", "the velocity-product term a pose-dependent $M$ brings (generalised force: N, N m)"),
                (r"f(q, \dot q)", r"\mathbb R^{n}", "gravity and the coil spring, as a generalised force (N, N m)"),
                (r"c", r"\mathbb R_{>0}", "the coil's compliance, 10⁻⁵ m/N; the coil row is a force, not a constraint"),
                (r"\lambda(t)", r"\mathbb R^{m}", "the multipliers: each row's reaction (N for a length row)"),
                (r"s(t),\ \theta_c(t)", r"\mathbb R", "wheel travel relative to the chassis (mm, positive in bump) and camber (degrees, otkd's sign)"),
                connects=(
                    r"Each moving body in $\mathcal B$ contributes seven coordinates to $q(t) \in \mathbb R^n$, "
                    r"and the constraint map $\Phi : \mathbb R^n \to \mathbb R^m$ restricts $q(t)$ to the poses "
                    r"the joints, road contact and unit-quaternion norms allow. The applied forces $f(q, \dot q)$ "
                    r"(gravity and the compliant coil of compliance $c$) and the constraint reactions "
                    r"$-\Phi_q(q)^{\mathsf T}\lambda(t)$ drive $M(q)\ddot q + C(q, \dot q)$ over $t \in [0, t_f]$ "
                    r"from rest at $q_0$. Because $q$ mixes metres with dimensionless quaternion entries and $\Phi$ "
                    r"mixes lengths with dimensionless rows, every product $\Phi_q^{\mathsf T}\lambda$ pairs each "
                    r"multiplier's units with its row's units to give generalised forces in N and N m; from $q(t)$, "
                    r"the kinematic readouts $s(t)$ (mm) and $\theta_c(t)$ (degrees) report the wheel motion."
                ),
                notes={
                    r"$q(t)$ and $q_0$ — mixed-unit pose vector": (
                        r"Each body $b \in \mathcal B$ occupies a seven-entry slice: three translational coordinates "
                        r"in m followed by four dimensionless unit-quaternion components. At $q_0$ every translation "
                        r"is zero and every quaternion is the identity $(1, 0, 0, 0)$, so the mechanism starts in its "
                        r"design pose with $\Phi(q_0) = 0$."
                    ),
                    r"$M(q)$ and $C(q, \dot q)$ — configuration-dependent inertia": (
                        r"Because a body's orientation changes with $q$, its rotational block in $M(q)$ depends on "
                        r"the pose. Differentiating $M(q)\dot q$ in time produces both $M(q)\ddot q$ and the "
                        r"velocity-product vector $C(q, \dot q)$, which is quadratic in $\dot q$ and vanishes at "
                        r"rest ($\dot q = 0$)."
                    ),
                    r"$\Phi$, $\Phi_q$ and $\lambda$ — constraints versus spring rows": (
                        r"The $m$ rows of $\Phi$ hold only the hard joint constraints, the road contact and the "
                        r"quaternion norms; the coil spring is excluded from $\Phi$ and enters $f$ through its "
                        r"compliance $c$. Each multiplier $\lambda_i$ has units of energy per unit of row $\Phi_i$ "
                        r"(N for a length row in m, N m for a dimensionless angle or norm row), so "
                        r"$\Phi_q^{\mathsf T}\lambda$ always lands in generalised-force units."
                    ),
                    r"$c$ — compliance, not stiffness": (
                        r"Compliance is the reciprocal of spring rate, measured in m/N rather than N/m. A compliance "
                        r"of $10^{-5}\text{ m/N}$ corresponds to a coil stiffness of $1/c = 10^5\text{ N/m}$ "
                        r"(100 kN/m)."
                    ),
                    r"$s(t)$ and $\theta_c(t)$ — sign conventions": (
                        r"Wheel travel $s(t)$ is measured in mm relative to the chassis, positive into bump (the "
                        r"wheel moving up towards the body). Camber $\theta_c(t)$ uses otkd's sign convention, "
                        r"positive when the top of the wheel leans inboard."
                    ),
                },
            ),
            mo.md(rf"""
            Start with what the book draws. otkd releases the quarter car from its design pose,
            at rest, with only gravity acting: the coil carries no load at that pose, so the chassis
            falls, the coil compresses, and the wheel travels from 0 to {peak_travel:.1f} mm into
            bump and back, once every {period:.3f} s ({1 / period:.2f} Hz). Camber goes from 0 to
            {swing["camber"].min():.2f}° (otkd's sign, and the book's: positive with the top of the wheel outboard).
            There is no damper, so it repeats for the whole {book["meta"]["duration"]:.0f} s.

            **The unknowns and the rows.** otkd gives each of the {len(car["long"]["q"][0]) // 7}
            moving bodies a pose of seven numbers (a position and a unit quaternion), so $q$ has
            $n = {car["n"]}$ entries. The joints give {_g.get("hard", 0)} hard rows (the contact
            with the road is one of them) and the quaternions {_g.get("norm", 0)} norm rows:
            $m = {_g.get("hard", 0) + _g.get("norm", 0)}$ constraints $\Phi(q) = 0$. The coil is
            a **spring** row: a force, not a constraint. So the mechanism has
            $n - m = {car["n"] - _g.get("hard", 0) - _g.get("norm", 0)}$ freedom (otkd's check:
            mobility {car["mobility"]}, redundancy {car["redundancy"]}), the heave of the
            chassis with everything else following it.

            **The equations.** Lagrange's equations with multipliers: each constraint row $i$
            exerts a force along its own gradient, with an unknown size $\lambda_i$,

            $$
            M(q)\,\ddot q + C(q, \dot q) = f(q, \dot q) - \Phi_q(q)^{{\mathsf T}}\lambda,
            \qquad \Phi(q) = 0 .
            $$

            $M$ is the mass matrix, $C$ the velocity-product term a configuration-dependent $M$
            brings, $f$ gravity and the coil, and $\Phi_q^{{\mathsf T}}\lambda$ the forces that keep
            the arms, the joints and the tyre on their rows. Differential equations for $q$,
            algebraic ones for the pose: a **differential–algebraic equation**. Move the slider
            through the committed run.
            """),
            moment,
        ]
    )
    return (moment,)


@app.cell
def _(alt, learn, mo, moment, pl, swing):
    _rule = alt.Chart(pl.DataFrame({"t": [moment.value]})).mark_rule(strokeDash=[4, 4]).encode(x="t:Q")

    def _panel(column, title):
        line = alt.Chart(swing).mark_line().encode(x=alt.X("t:Q", title="t (s)"), y=alt.Y(f"{column}:Q", title=title))
        return alt.layer(line, _rule)

    _row = swing.filter((pl.col("t") - moment.value).abs() < 1e-9).to_dicts()[0]
    mo.vstack(
        [
            learn.style(_panel("travel", "travel (mm)"), height=120),
            learn.style(_panel("camber", "camber (°)"), height=120),
            mo.md(
                f"At $t$ = {_row['t']:.3f} s: travel {_row['travel']:.1f} mm, camber "
                f"{_row['camber']:.3f}°, chassis heave {_row['heave']:.1f} mm. With one freedom, "
                "camber is a function of travel alone, so the two curves keep step."
            ),
        ]
    )


@app.cell
def _(car, learn, mo):
    _r = car["release"]
    mo.vstack(
    [
        mo.md(r"""
        ## 2. Index reduction: from $\Phi(q) = 0$ to one linear solve
        """),
        learn.setting(
            r"Given a state $(q, \dot q) \in \mathbb R^n \times \mathbb R^n$ with $\Phi(q) = 0$ and "
            r"$\Phi_q\dot q = 0$, find $(\ddot q, \lambda) \in \mathbb R^n \times \mathbb R^m$ such that "
            r"$M\ddot q + \Phi_q^{\mathsf T}\lambda = f - C$ and $\Phi_q\ddot q = \gamma$. Then, for a step "
            r"$h$, integrate $(q, \dot q)$ with RK4 on these accelerations over $[0, 0.2]$ s, with and "
            r"without projection, and record the residual $r(t)$.",
            (r"\mathcal B,\ b", r"\{\text{chassis}, \text{lca}, \text{uca}, \text{up}\}", "the moving bodies, and one of them"),
            (r"n,\ m", r"\mathbb N", "pose coordinates (seven per body) and constraint rows"),
            (r"q,\ \dot q,\ \ddot q", r"\mathbb R^{n}", "pose (m; quaternions dimensionless), its velocity and acceleration"),
            (r"\Phi,\ \Phi_q", r"\mathbb R^{n} \to \mathbb R^{m},\ \mathbb R^{m \times n}", "the constraint map and its Jacobian"),
            (r"M,\ C,\ f", r"\mathbb R^{n \times n},\ \mathbb R^{n},\ \mathbb R^{n}", "mass matrix (kg, kg m²), velocity-product term and applied force (N, N m)"),
            (r"\gamma(q, \dot q)", r"\mathbb R^{m}", r"$-(\Phi_q\dot q)_q\,\dot q$, the right side at acceleration level (m/s² for a length row)"),
            (r"\lambda", r"\mathbb R^{m}", r"the multipliers, unknown with $\ddot q$ (N for a length row)"),
            (r"K", r"\mathbb R^{(n+m) \times (n+m)}", "the saddle-point matrix, symmetric"),
            (r"m_b,\ a_{b,z}", r"\mathbb R_{>0},\ \mathbb R", "body $b$'s mass (kg) and its centre of mass's vertical acceleration (m/s²)"),
            (r"W", r"\mathbb R_{>0}", r"the car's weight, $g \sum_b m_b$ (N)"),
            (r"h", r"\{0.02, 0.01, 0.005\}", "the RK4 step (s)"),
            (r"r(t)", r"\mathbb R_{\ge 0}", r"$\lVert \Phi(q(t)) \rVert_\infty$, the largest residual (m for a length row, dimensionless for a norm)"),
            connects=(
                r"At any admissible state $(q, \dot q)$ with $\Phi(q) = 0$ and $\Phi_q\dot q = 0$, differentiating "
                r"the constraints twice yields $\Phi_q\ddot q = \gamma(q, \dot q)$ and stacks with the equations of "
                r"motion into the $(n + m) \times (n + m)$ linear system $K[\ddot q;\ \lambda] = [f - C;\ \gamma]$. "
                r"Solving for $(\ddot q, \lambda)$ supplies the acceleration field that RK4 integrates at step size "
                r"$h$, while $\lambda$ simultaneously returns the reactions checked against the vertical force "
                r"balance $W + \sum_b m_b a_{b,z}$. Monitoring $r(t) = \lVert \Phi(q(t)) \rVert_\infty$ along the "
                r"unprojected and projected runs tests how closely the numerical trajectory stays on $\Phi(q) = 0$."
            ),
            notes={
                r"$\gamma(q, \dot q)$ — acceleration-level right-hand side": (
                    r"Differentiating $\Phi_q(q)\dot q = 0$ once more in time gives "
                    r"$\Phi_q\ddot q + (\Phi_q\dot q)_q\dot q = 0$, so $\gamma = -(\Phi_q\dot q)_q\dot q$ is "
                    r"quadratic in $\dot q$ and vanishes at rest. Its units match $\ddot\Phi$ (m/s² on a length "
                    r"row, s$^{-2}$ on a dimensionless row)."
                ),
                r"$K$ — the saddle-point matrix": (
                    r"Assembled as the block matrix $\begin{bmatrix} M & \Phi_q^{\mathsf T} \\ \Phi_q & 0 "
                    r"\end{bmatrix}$, $K$ is symmetric and indefinite because its lower-right $m \times m$ block is "
                    r"zero. It is nonsingular whenever $\Phi_q$ has full row rank and $M$ is positive definite on "
                    r"the tangent space $\ker(\Phi_q)$."
                ),
                r"$W$, $m_b$ and $a_{b,z}$ — independent force-balance check": (
                    r"Here $W = g\sum_{b \in \mathcal B} m_b$ is the total weight of all moving bodies (positive in "
                    r"N) and $a_{b,z}$ is the vertical component of body $b$'s centre-of-mass acceleration computed "
                    r"from $\ddot q$. Summing $W + \sum_b m_b a_{b,z}$ uses only Newton's second law for the whole "
                    r"car, providing an external check on the road-contact multiplier."
                ),
                r"$r(t)$ — max-norm constraint residual": (
                    r"Defined as $\max_i \lvert \Phi_i(q(t)) \rvert$, the infinity norm combines length rows (m) "
                    r"and dimensionless angle or quaternion-norm rows into one non-negative scalar. Comparing $r(t)$ "
                    r"across $h \in \{0.02, 0.01, 0.005\}$ s tracks how the constraint residual responds to step "
                    r"refinement."
                ),
                r"$\lambda$ — sign of a reaction multiplier": (
                    r"Because the equations of motion carry $-\Phi_q^{\mathsf T}\lambda$, the sign of $\lambda_i$ "
                    r"depends on the direction in which row $\Phi_i$ increases. A negative value on a contact row "
                    r"means the reaction pushes against the gradient $\nabla\Phi_i$."
                ),
            },
        ),
        mo.md(rf"""
    The DAE cannot go to an ODE solver as it stands: $\Phi(q) = 0$ contains neither
    $\ddot q$ nor $\lambda$, so nothing fixes $\lambda$. Differentiate the constraint along the
    motion. Once: $\Phi_q\dot q = 0$, the velocity must be tangent to the constraint. Twice:

    $$
    \Phi_q\ddot q + \big(\Phi_q\dot q\big)_q\,\dot q = 0
    \quad\Longrightarrow\quad
    \Phi_q\ddot q = \gamma, \qquad \gamma = -\big(\Phi_q\dot q\big)_q\,\dot q .
    $$

    Now stack it with the dynamics. At each state, $\ddot q$ and $\lambda$ solve one symmetric
    **saddle-point system** (M08 §3's KKT shape, with $M$ in place of the Hessian):

    $$
    \begin{{bmatrix}} M & \Phi_q^{{\mathsf T}} \\ \Phi_q & 0 \end{{bmatrix}}
    \begin{{bmatrix}} \ddot q \\ \lambda \end{{bmatrix}}
    =
    \begin{{bmatrix}} f - C \\ \gamma \end{{bmatrix}} .
    $$

    Two differentiations gave an equation for $\ddot q$ that, with the dynamics, fixes
    $\lambda$ algebraically; a third would give $\dot\lambda$. The original system has
    **index 3**, the reduced one index 1, and an ODE solver can integrate $(q, \dot q)$ with
    $\ddot q$ from this solve. otkd builds $\gamma$ without a Hessian: two Jacobian
    evaluations, a central difference along $\dot q$.

    **The multiplier is a force.** At the design pose the saddle matrix ($n + m =$
    {car["saddle"]["positive"] + car["saddle"]["negative"]}) has
    {car["saddle"]["positive"]} positive and {car["saddle"]["negative"]} negative eigenvalues,
    one negative per constraint (condition number {car["saddle"]["cond"]:.1e}). At release the
    contact row's multiplier is λ = {_r["contact"]:.2f}. Check it with nothing but
    Newton's second law for the whole car: the only vertical external forces are gravity and the
    road (the chassis slide carries no vertical force), so the road pushes up with
    $W + \sum_b m_b a_{{b,z}}$ = {_r["balance"]:.2f} N, where $W$ = {_r["weight"]:.1f} N and
    $a_{{b,z}}$ is each body's centre-of-mass acceleration from the same solve. The two agree:
    $\lambda$ is the contact force in newtons, negative because the row's gradient points into
    the road.
    """),
    ]
    )


@app.cell
def _(alt, car, dynamics, learn, mo, pl):
    _l = car["long"]
    _frame = pl.DataFrame(
        {"t": list(_l["t"]) * 2, "force (kN)": list(-_l["contact"] / 1000) + list(-_l["coil"] / 1000),
         "row": ["road on the tyre, -λ"] * len(_l["t"]) + ["coil, compression"] * len(_l["t"])}
    )
    _peak = float(-_l["contact"].min())
    mo.vstack(
        [
            learn.style(
                alt.Chart(_frame).mark_line(point=True).encode(
                    x=alt.X("t:Q", title="t (s)"), y=alt.Y("force (kN):Q"), color="row:N"
                ),
                height=200,
            ),
            mo.md(
                f"Along a 20 ms run of the same model: the load at the contact patch is something the "
                f"motion produces, not an input. It peaks at {_peak:.0f} N at the far end of the "
                f"swing, {_peak / car['release']['weight']:.2f} times the car's weight, and the coil "
                f"at {-_l['coil'].min():.0f} N."
            ),
            learn.source(dynamics.accelerations, dynamics.acceleration_terms, note="otkd's saddle-point solve, and $\\gamma$ by a central difference along $\\dot q$."),
        ]
    )


@app.cell
def _(mo):
    drift_h = mo.ui.dropdown(["20 ms", "10 ms", "5 ms"], value="20 ms", label="step h for the runs below")
    drift_h
    return (drift_h,)


@app.cell
def _(learn):
    drift_q = learn.Question(
        prompt="Integrate the index-1 system with plain RK4 for 0.2 s and never touch the "
        "constraint again. Then halve the step. The largest constraint residual at 0.2 s",
        options={
            "stays at round-off either way, since each solve enforces the constraint": (
                "Each solve enforces $\\ddot\\Phi = 0$, not $\\Phi = 0$. An error in $\\Phi$ or "
                "$\\dot\\Phi$ also satisfies $\\ddot\\Phi = 0$, so nothing removes it."
            ),
            "is well above round-off, and falls about sixteenfold when the step halves": (
                "The residual is RK4's own global error showing through the constraint: order 4, "
                "so halving $h$ divides it by about $2^4$."
            ),
            "is well above round-off, and barely changes when the step halves": (
                "A floor that ignores the step would be round-off or a modelling error. This "
                "residual is integration error, and it follows the method's order."
            ),
        },
        answer="is well above round-off, and falls about sixteenfold when the step halves",
        revisit="s07 §2",
    )
    drift_pred = learn.predict(drift_q)
    drift_pred
    return drift_pred, drift_q


@app.cell
def _(car):
    steps = {"20 ms": 0.02, "10 ms": 0.01, "5 ms": 0.005}
    _l = car["long"]
    _first = {k: _l[k][:11] for k in ("t", "energy", "constraint", "kinetic")}
    runs = {0.02: _first, 0.01: car["projected"][0.01], 0.005: car["projected"][0.005]}
    peak_kinetic = float(_l["kinetic"].max())
    return peak_kinetic, runs, steps


@app.cell
def _(alt, car, drift_h, drift_pred, drift_q, learn, math, mo, np, pl, runs, steps):
    _h = steps[drift_h.value]
    _raw, _proj = car["raw"][_h]["constraint"], runs[_h]["constraint"]
    _t = np.arange(len(_raw)) * _h
    _frame = pl.DataFrame(
        {"t": list(_t[1:]) * 2, "residual": list(_raw[1:]) + list(np.clip(_proj[1:], 1e-17, None)),
         "run": ["RK4, never projected"] * (len(_t) - 1) + ["RK4 + projection (otkd)"] * (len(_t) - 1)}
    )
    _end = [car["raw"][h]["constraint"][-1] for h in (0.02, 0.01, 0.005)]
    _rows = [
        {"h (ms)": f"{1000 * h:g}", "largest |Φ| at 0.2 s, unprojected": f"{e:.2e}",
         "ratio to the step before": "" if k == 0 else f"{_end[k - 1] / e:.1f}",
         "observed order": "" if k == 0 else f"{math.log2(_end[k - 1] / e):.2f}",
         "projected, largest over the run": f"{np.max(runs[h]['constraint']):.1e}"}
        for k, (h, e) in enumerate(zip((0.02, 0.01, 0.005), _end))
    ]
    learn.reveal(
        drift_q,
        drift_pred.value,
        mo.vstack(
            [
                learn.style(
                    alt.Chart(_frame).mark_line(point=True).encode(
                        x=alt.X("t:Q", title="t (s)"),
                        y=alt.Y("residual:Q", scale=alt.Scale(type="log"), title="largest |Φ|"),
                        color="run:N",
                    ),
                    height=220,
                ),
                mo.ui.table(_rows, selection=None),
                mo.md(r"""
                **Drift.** The reduced system says $\ddot\Phi = 0$. Integrate that twice and
                $\Phi(t) = \Phi(0) + t\,\dot\Phi(0)$: any error the integrator leaves in
                $\Phi$ or $\dot\Phi$ is a legitimate solution of the reduced equations, so it stays
                and accumulates. The residual grows through the run and falls by about $2^4$ per
                halving: RK4's global error, seen through the constraint. At 20 ms it passes
                $10^{-6}$ in 0.2 s (metres in a length row, a fraction in a quaternion norm),
                and nothing in the reduced system stops it growing.
                The projected run sits at round-off at every step (points at $10^{-17}$ are exact
                zeros, clipped for the log axis). The cure is §3.
                """),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s07", 2))


@app.cell
def _(learn, mo):
    window = mo.ui.slider(0.04, 0.2, value=0.2, step=0.02, label="energy drift measured over [0, T], T (s) =")
    mo.vstack(
        [
            mo.md("""
            ## 3. RK4, projection, and the energy test
            """),
            learn.setting(
                r"Given $\dot y = F(y)$ with $y = (q, \dot q) \in \mathbb R^{2n}$, $y(0) = (q_0, 0)$, a step "
                r"$h$ and a window $[0, T]$, find the RK4 iterates $y_j \approx y(jh)$, each projected by "
                r"$P$ onto $\mathcal M$, and the energy drift $D(h, T) = \max_{jh \le T} \lvert E(y_j) - E(y_0) \rvert$ "
                r"with its observed order $p = \log_2\big(D(h, T)/D(h/2, T)\big)$.",
                (r"y", r"\mathbb R^{2n}", "the state: poses (m; quaternions dimensionless) and velocities"),
                (r"F", r"\mathbb R^{2n} \to \mathbb R^{2n}", r"$(q, \dot q) \mapsto (\dot q, \ddot q)$, with $\ddot q$ from §2's saddle-point solve"),
                (r"q_0", r"\mathbb R^{n}", "the design pose, released at rest"),
                (r"h", r"\{0.02, 0.01, 0.005\}", "the step (s)"),
                (r"j", r"\{0, 1, \dots, T/h\}", "the step index"),
                (r"k_1, \dots, k_4", r"\mathbb R^{2n}", "the RK4 stages"),
                (r"T", r"\{0.04, 0.06, \dots, 0.2\}", "the end of the window (s)"),
                (r"\mathcal M", r"\subset \mathbb R^{2n}", r"$\{(q, \dot q) : \Phi(q) = 0,\ \Phi_q\dot q = 0\}$, the states the linkage allows"),
                (r"P", r"\mathbb R^{2n} \to \mathcal M", r"otkd's projection: Gauss–Newton on $\Phi$, then a linear correction of $\dot q$"),
                (r"E = E_k + E_p", r"\mathbb R^{2n} \to \mathbb R", "total energy (J): kinetic plus coil and gravity potential"),
                (r"g_{\text{coil}}(q),\ c", r"\mathbb R,\ \mathbb R_{>0}", "the coil row's extension (m) and its compliance (m/N)"),
                (r"\mathbf g,\ x_{\text{com},b}(q)", r"\mathbb R^{3}", "gravity (m/s²) and body $b$'s centre of mass (m)"),
                (r"D(h, T)", r"\mathbb R_{\ge 0}", "the largest energy error over the window (J)"),
                (r"p", r"\mathbb R", "the observed order of the energy error"),
                (r"R(z)", r"\mathbb C \to \mathbb C", r"RK4's amplification factor on $\dot u = \mu u$, with $z = h\mu$"),
                connects=(
                    r"Packing $(q, \dot q)$ into $y \in \mathbb R^{2n}$ turns §2's saddle-point solve into the "
                    r"first-order vector field $F : \mathbb R^{2n} \to \mathbb R^{2n}$, which RK4 advances from "
                    r"$(q_0, 0)$ in steps of $h$ using four stage vectors $k_1, \dots, k_4$. After each step, the "
                    r"projection $P$ maps the iterate back onto the constraint manifold $\mathcal M$ so both "
                    r"positions and velocities satisfy the linkage constraints. Evaluating the total energy "
                    r"$E = E_k + E_p$ (in J, from kinetic energy, the coil's $g_{\text{coil}}$ and $c$, and gravity "
                    r"$\mathbf g$ at $x_{\text{com},b}$) across $[0, T]$ gives the peak drift $D(h, T)$, whose "
                    r"halving ratio defines the observed order $p$."
                ),
                notes={
                    r"$\mathcal M$ and $P$ — constraint manifold and two-stage projection": (
                        r"The manifold $\mathcal M$ enforces both $\Phi(q) = 0$ (position level) and "
                        r"$\Phi_q(q)\dot q = 0$ (velocity level). The projection $P$ restores them in order: first "
                        r"minimum-norm Gauss–Newton steps return $q$ to $\Phi(q) = 0$, and then one linear "
                        r"minimum-norm update projects $\dot q$ onto $\ker(\Phi_q(q))$ at the corrected pose."
                    ),
                    r"$E = E_k + E_p$, $g_{\text{coil}}$ and $\mathbf g$ — energy terms and datum": (
                        r"Potential energy sums the coil's elastic term $\tfrac12 g_{\text{coil}}(q)^2 / c$ and the "
                        r"gravitational term $-\sum_b m_b\,\mathbf g \cdot x_{\text{com},b}(q)$, with $\mathbf g$ "
                        r"pointing downwards in world coordinates. Because gravity uses the geometry file's origin "
                        r"as its height datum, $E(y_0)$ depends on that origin, whereas differences $E(y_j) - E(y_0)$ "
                        r"do not."
                    ),
                    r"$D(h, T)$ and $p$ — window drift and observed order": (
                        r"For a chosen end time $T$, $D(h, T)$ is the largest absolute energy discrepancy over all "
                        r"steps $j$ with $jh \le T$. Comparing $D(h, T)$ against $D(h/2, T)$ gives the empirical "
                        r"order $p = \log_2\big(D(h, T)/D(h/2, T)\big)$; very short windows $T$ include only a few "
                        r"steps and can sit in a pre-asymptotic regime."
                    ),
                    r"$R(z)$ — linear test-equation amplification factor": (
                        r"On the scalar linear test equation $\dot u = \mu u$ with dimensionless step "
                        r"$z = h\mu \in \mathbb C$, one RK4 step multiplies $u$ by the degree-4 polynomial "
                        r"$R(z) = 1 + z + z^2/2 + z^3/6 + z^4/24$. On an undamped linear oscillator $z$ is purely "
                        r"imaginary, so $\lvert R(z) \rvert$ measures single-step amplitude change while "
                        r"$\arg R(z)$ measures phase error."
                    ),
                    r"$k_1, \dots, k_4$ — stage derivatives, not states": (
                        r"Each stage $k_r \in \mathbb R^{2n}$ holds a time derivative $(\dot q, \ddot q)$ evaluated "
                        r"at an intermediate state, so $h k_r$ matches the mixed units of $y$. Computing the four "
                        r"stages calls §2's saddle-point solve four times per step."
                    ),
                },
            ),
            mo.md(r"""
            **The step.** Write the state as $y = (q, \dot q)$ and the index-1 system as
            $\dot y = F(y)$, where $F$ returns $(\dot q, \ddot q)$ with $\ddot q$ from §2's
            solve. Classical RK4 takes four stages,

            $$
            k_1 = F(y_j),\quad k_2 = F\big(y_j + \tfrac h2 k_1\big),\quad
            k_3 = F\big(y_j + \tfrac h2 k_2\big),\quad k_4 = F(y_j + h k_3),
            $$

            $$
            y_{j+1} = y_j + \tfrac h6\,(k_1 + 2k_2 + 2k_3 + k_4),
            $$

            four saddle-point solves a step, with a local error $O(h^5)$ and a global one
            $O(h^4)$ (M01's order, M06's stepper).

            **The projection.** After each step otkd pulls the state back: a few Gauss–Newton
            steps (minimum-norm least squares) on $\Phi(q) = 0$ and the quaternion norms, then
            one linear correction of $\dot q$ onto $\Phi_q\dot q = 0$. A Baumgarte term
            (adding $\alpha\dot\Phi + \beta\Phi$ to the acceleration row) is the softer
            alternative; it trades constraint drift for tuning constants and energy drift.

            **The energy test.** With no damper and no friction the constraints do no work, so
            $E = E_k + E_p$ is constant along the true motion: kinetic, plus the coil's
            $\tfrac12 g_{\text{coil}}^2/c$, minus $m\,g \cdot x_{\text{com}}$ for each body. Its
            drift over a run is a check on the integration that needs no reference solution. A
            check is only as good as its order: measure it (M01).
            """),
            window,
        ]
    )
    return (window,)


@app.cell
def _(alt, book, book_step, car, learn, math, mo, np, order_pred, order_q, peak_kinetic, pl, runs, window):
    _hs = (0.02, 0.01, 0.005)
    _label = {"projected": "RK4 + projection (otkd)", "unprojected": "RK4, never projected"}
    _drift = {
        name: [float(np.max(np.abs(e[: round(window.value / h) + 1] - e[0]))) for h, e in zip(_hs, series)]
        for name, series in (
            ("projected", [runs[h]["energy"] for h in _hs]),
            ("unprojected", [car["raw"][h]["energy"] for h in _hs]),
        )
    }
    _rows = []
    for _k, _h in enumerate(_hs):
        _row = {"h (ms)": f"{1000 * _h:g}"}
        for _name, _d in _drift.items():
            _row[f"{_name} drift (J)"] = f"{_d[_k]:.2e}"
            _row[f"{_name} order"] = "" if _k == 0 else f"{math.log2(_d[_k - 1] / _d[_k]):.2f}"
        _rows.append(_row)
    _frame = pl.DataFrame(
        {"h (s)": list(_hs) * 2, "drift (J)": _drift["projected"] + _drift["unprojected"],
         "run": [_label["projected"]] * 3 + [_label["unprojected"]] * 3}
    )
    _e0 = book["rows"][0]["energy"]
    _book_abs = book["meta"]["energy_drift"] * _e0
    learn.reveal(
        order_q,
        order_pred.value,
        mo.vstack(
            [
                mo.ui.table(_rows, selection=None),
                learn.style(
                    alt.Chart(_frame).mark_line(point=True).encode(
                        x=alt.X("h (s):Q", scale=alt.Scale(type="log"), title="step h (s)"),
                        y=alt.Y("drift (J):Q", scale=alt.Scale(type="log"), title="largest |E(t) − E(0)| (J)"),
                        color="run:N",
                    ),
                    height=220,
                ),
                mo.md(rf"""
                **Order 4, with or without the projection.** The projection moves the state by about
                the local error, $O(h^5)$ a step, so it costs no order: both columns agree. M08 §6 measured order 5 for the
                energy on a *linear* oscillator. There RK4 is $R(hA)$ with
                $R(z) = 1 + z + z^2/2 + z^3/6 + z^4/24$; the energy sees only the amplitude, and
                $|R(\mathrm{{i}}h\omega)|^2 = 1 - (h\omega)^6/72 + \dots$, so $h^6$ per step and
                $h^5$ over a run. Phase error costs nothing on a linear oscillator, because every
                phase has the same energy. On the quarter car the coil's motion ratio and the
                gravity potential vary with the pose, so the step's $O(h^5)$ error has a part
                across the energy surface, and the energy inherits the order of the method.
                Move $T$ down: over the first few steps the projected run's orders are erratic
                and can read well above 5, the pre-asymptotic rows of M01 §3, while the
                unprojected run stays between 4.3 and 4.6. Over the full 0.2 s, with real motion
                in the window, both read between 4.1 and 4.5 and fall towards 4 as $h$ shrinks.

                **Which energy to divide by.** $E(0)$ = {_e0:.1f} J in otkd's report, almost all
                of it gravitational potential measured from $z = 0$, a datum set by the geometry
                file's origin, not by the physics. The book's 3 s run at {1000 * book_step:.0f} ms quotes
                {book["meta"]["energy_drift"]:.1e} *of the starting value*, that is
                {_book_abs:.1e} J. Against the energy the motion actually exchanges (the peak
                kinetic energy, {peak_kinetic:.0f} J on the 20 ms run) it is
                {_book_abs / peak_kinetic:.1e}: still small, and now a number that would not
                change if the road were moved.
                """),
            ]
        ),
    )


@app.cell
def _(dynamics, learn, mo):
    mo.vstack(
        [
            learn.source(
                dynamics.integrate,
                dynamics._project,
                note="otkd's RK4 with a quaternion renormalisation inside each stage, then the projection.",
            ),
            learn.breaks(learn.bank.breaks("s07", 3)),
        ]
    )


@app.cell
def _(car, learn, mo):
    body = mo.ui.dropdown(["lca", "uca", "up", "chassis"], value="lca", label="body")
    _rot = car["rotations"]
    mo.vstack(
        [
            mo.md("""
            ## 4. What the energy test cannot see
            """),
            learn.setting(
                r"Given a body $b$ with mass $m_b$ and inertia tensor $I_b$ about its centre of mass in "
                r"design axes, and the 20 ms run $(q_j, \dot q_j)$, find for each $b$ the largest gap "
                r"$e_b = \max_j \lvert \tfrac12\omega^{\mathsf T} I_b\,\omega - \tfrac12\omega^{\mathsf T} R I_b R^{\mathsf T}\omega \rvert$; "
                r"and at the pose of largest travel, with $\dot q = 0$, the change in $\ddot q$ when $M$ "
                r"becomes $M + \Delta M$.",
                (r"\mathcal B,\ b", r"\{\text{chassis}, \text{lca}, \text{uca}, \text{up}\}", "the moving bodies, and one of them"),
                (r"\mathsf q_b", r"S^3 \subset \mathbb R^{4}", "body $b$'s unit quaternion, the identity at design"),
                (r"R(\mathsf q_b)", r"SO(3)", "its rotation from the design orientation"),
                (r"W(\mathsf q_b)", r"\mathbb R^{3 \times 4}", "the map from quaternion rates to world angular velocity"),
                (r"\omega", r"\mathbb R^{3}", "world-frame angular velocity (rad/s)"),
                (r"m_b,\ I_b", r"\mathbb R_{>0},\ \mathbb R^{3 \times 3}", "mass (kg) and inertia tensor, symmetric positive definite (kg m²)"),
                (r"J_v,\ J_\omega", r"\mathbb R^{3 \times 7}", r"derivatives of the centre of mass (m) and of $\omega$ over the body's seven pose numbers"),
                (r"M_b", r"\mathbb R^{7 \times 7}", "the body's block of the mass matrix (kg, kg m²)"),
                (r"\Delta M", r"\mathbb R^{n \times n}", r"$J_\omega^{\mathsf T}(R I_b R^{\mathsf T} - I_b)J_\omega$ per body block, the missing rotation"),
                (r"\theta_b", r"[0, 180]", "the angle body $b$ turns from design (degrees)"),
                (r"e_b", r"\mathbb R_{\ge 0}", "the largest rotational-energy error (J)"),
                connects=(
                    r"For each body $b \in \mathcal B$, its unit quaternion $\mathsf q_b \in S^3$ determines both "
                    r"the rotation $R(\mathsf q_b) \in SO(3)$ from the design orientation and the map "
                    r"$W(\mathsf q_b)$ taking quaternion rates to world-frame angular velocity $\omega \in \mathbb R^3$. "
                    r"Combining $m_b$, $I_b$, $J_v$ and $J_\omega$ builds the $7 \times 7$ mass-matrix block $M_b$, "
                    r"while rotating $I_b$ into world axes via $R I_b R^{\mathsf T}$ shifts the full mass matrix by "
                    r"$\Delta M$. Across the 20 ms trajectory, comparing unrotated and rotated rotational energies "
                    r"yields the peak discrepancy $e_b$ (J) alongside the turn angle $\theta_b$, and re-solving §2's "
                    r"system at rest with $M + \Delta M$ measures the effect on $\ddot q$."
                ),
                notes={
                    r"$\mathsf q_b$ vs $q$ — one body's quaternion vs the full pose": (
                        r"Sans-serif $\mathsf q_b \in S^3 \subset \mathbb R^4$ is the four-component unit quaternion "
                        r"of a single body $b$ (with $\lVert \mathsf q_b \rVert_2 = 1$), not the full $n$-vector of "
                        r"poses $q \in \mathbb R^n$. Its scalar component gives the total rotation angle "
                        r"$\theta_b = 2\arccos\lvert (\mathsf q_b)_0 \rvert$ from the design orientation."
                    ),
                    r"$R(\mathsf q_b)$ and $R I_b R^{\mathsf T}$ — rotating an inertia tensor": (
                        r"Because $I_b$ is given in body design axes, transforming it into world axes at orientation "
                        r"$R \in SO(3)$ uses the congruence $R I_b R^{\mathsf T}$, which preserves symmetry and "
                        r"positive definiteness. At the design orientation $R = I$, the two tensors coincide."
                    ),
                    r"$W(\mathsf q_b)$ and $J_\omega$ — world-frame angular velocity map": (
                        r"Since $\omega = W(\mathsf q_b)\dot{\mathsf q}_b$ is expressed in world axes (rad/s), it "
                        r"pairs directly with the world-frame inertia tensor $R I_b R^{\mathsf T}$ in "
                        r"$\tfrac12\omega^{\mathsf T} R I_b R^{\mathsf T}\omega$. Padding $W(\mathsf q_b)$ with a "
                        r"$3 \times 3$ zero block for the body's position coordinates gives "
                        r"$J_\omega = [\,0 \mid W(\mathsf q_b)\,] \in \mathbb R^{3 \times 7}$."
                    ),
                    r"$M_b$ and $\Delta M$ — body block vs full-system perturbation": (
                        r"Each $M_b \in \mathbb R^{7 \times 7}$ is the diagonal block of $M \in \mathbb R^{n \times n}$ "
                        r"for body $b$'s seven coordinates. The correction $\Delta M$ is likewise block-diagonal "
                        r"across bodies and alters only the $4 \times 4$ quaternion sub-block of each moving body."
                    ),
                    r"$e_b$ — rotational-energy discrepancy": (
                        r"Measured in joules over all states $(q_j, \dot q_j)$ of the 20 ms run, $e_b$ compares "
                        r"otkd's unrotated rotational energy $\tfrac12\omega^{\mathsf T} I_b\omega$ against the "
                        r"world-frame value $\tfrac12\omega^{\mathsf T} R I_b R^{\mathsf T}\omega$ at the same pose "
                        r"and angular velocity. Evaluating both formulas on the same trajectory isolates the effect "
                        r"of omitting $R$."
                    ),
                },
            ),
            mo.md(rf"""
            otkd builds each body's 7×7 block of the mass matrix as

            $$
            M_b = m\,J_v^{{\mathsf T}}J_v + J_\omega^{{\mathsf T}}\,I\,J_\omega,
            \qquad J_\omega = [\,0 \mid W(q)\,],\qquad \omega = W(q)\,\dot q,
            $$

            with $J_v$ the derivative of the centre of mass over all seven pose numbers and
            $W(q)$ the map from quaternion rates to the **world-frame** angular velocity. The
            rotational energy in world axes is $\tfrac12\omega^{{\mathsf T}} R\,I\,R^{{\mathsf T}}\omega$,
            with $R(q)$ the body's rotation from its design pose; otkd uses $I$ as given. The two
            agree when $R = I$, at the design orientation, and `.agents/todo.md` item 233 records
            the gap. The question is whether it matters for the quarter car. Over the 20 ms run
            the bodies turn from design by at most: chassis {_rot["chassis"]["angle"]:.1f}° (it
            slides on a prismatic joint), lower arm {_rot["lca"]["angle"]:.1f}°, upper arm
            {_rot["uca"]["angle"]:.1f}°, upright {_rot["up"]["angle"]:.1f}°.
            """),
            body,
        ]
    )
    return (body,)


@app.cell
def _(learn):
    tensor_q = learn.Question(
        prompt="The lower arm turns about 30° from design. With its inertia tensor left "
        "unrotated, its rotational kinetic energy over the run is wrong by",
        options={
            "about 13 per cent, one minus the cosine of 30 degrees": (
                "That would hold if the whole tensor scaled with $\\cos\\theta$. A rotation "
                "changes which axes carry which moment; what matters is the axis of $\\omega$."
            ),
            "a few per cent, growing with the angle": (
                "That is what happens to a body whose spin axis moves, like the upright. The arm "
                "turns about one hinge axis that the chassis carries without turning."
            ),
            "nothing beyond round-off": (
                "The arm turns about its hinge axis, and its $\\omega$ lies along that axis. "
                "Then $R^{\\mathsf T}\\omega = \\omega$ and "
                "$\\omega^{\\mathsf T}RIR^{\\mathsf T}\\omega = \\omega^{\\mathsf T}I\\omega$ exactly."
            ),
        },
        answer="nothing beyond round-off",
        revisit="s07 §4",
    )
    tensor_pred = learn.predict(tensor_q)
    tensor_pred
    return tensor_pred, tensor_q


@app.cell
def _(body, car, learn, mo, peak_kinetic, tensor_pred, tensor_q):
    _rot, _far = car["rotations"], car["far"]
    _pick = _rot[body.value]
    _share = f"{100 * _pick['error'] / _pick['rotational']:.2g} per cent" if _pick["rotational"] > 1e-12 else "no rotational energy at all"
    _table = [
        {"body": name, "largest turn (°)": f"{r['angle']:.1f}", "largest rotational energy (J)": f"{r['rotational']:.3g}" if r["rotational"] > 1e-12 else "0",
         "largest error (J)": f"{r['error']:.1e}"}
        for name, r in _rot.items()
    ]
    _total = max(r["error"] for r in _rot.values())
    learn.reveal(
        tensor_q,
        tensor_pred.value,
        mo.vstack(
            [
                mo.md(
                    f"**{body.value}**: turns up to {_pick['angle']:.1f}°, rotational energy up to "
                    f"{_pick['rotational']:.3g} J, error up to {_pick['error']:.1e} J ({_share})."
                ),
                mo.ui.table(_table, selection=None),
                mo.md(rf"""
                The chassis does not turn at all. The arms turn about hinge axes fixed in the
                chassis, so their $\omega$ stays on the axis their rotation leaves alone, and the
                unrotated tensor is exact for them: the error is round-off. Only the upright, whose
                spin axis moves as it cambers and steers, sees the missing rotation:
                {_rot["up"]["error"]:.1e} J, against a peak kinetic energy of
                {peak_kinetic:.0f} J for the whole car ({_total / peak_kinetic:.1e}).

                **Does it change the motion?** At the far end of the swing, with $\dot q$ set to
                zero so that only $M$ matters, solve §2's system with otkd's $M$ and again with
                the rotated tensor. Chassis acceleration (upwards): {_far["heave"][0]:.6f}
                against {_far["heave"][1]:.6f} m/s²; contact force {-_far["contact"][0]:.3f} against
                {-_far["contact"][1]:.3f} N; largest change in any acceleration
                {_far["largest"]:.1e} of the largest. For this model item 233 is a relative effect near
                $10^{{-5}}$, below the precision of what §1.6 quotes (a period to the millisecond, camber
                to 0.001° out of 9.5°). It would not be for a body that tumbles, or a chassis free to roll.
                """),
            ]
        ),
    )


@app.cell
def _(dynamics, learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Reading a small energy drift as proof that the model is right.",
                "The mass matrix, the velocity-product term $C$ and the energy all use the same "
                "unrotated tensor. The integrator therefore conserves the energy of the model it "
                "was given, and the test passes whether or not $I$ was rotated. Energy drift "
                "verifies the integration; it cannot validate the equations.",
                "compute one quantity outside the code under test, here "
                "$\\tfrac12\\omega^{\\mathsf T}RIR^{\\mathsf T}\\omega$ per body, or compare with "
                "an independent model (§1.6 compares the dynamic camber with the static one).",
            ),
            learn.source(dynamics.mass_matrix, note="otkd's mass matrix: `_inertia(numbers.inertia)` enters unrotated."),
            learn.breaks(learn.bank.breaks("s07", 4)),
        ]
    )


@app.cell
def _(learn, otkd):
    masses = {k: float(b.mass) for k, b in otkd.load(learn.corner.example("quarter-car")).geometry.dynamics.bodies.items()}
    return (masses,)


@app.cell
def _(learn, masses, math, mo, period):
    zeta = mo.ui.slider(0.0, 2.0, value=0.3, step=0.05, label="damping ratio ζ = c / (2√(k_s m_s))")
    tyre = mo.ui.slider(100, 400, value=200, step=10, label="tyre rate k_t (kN/m)")
    _ms = masses["chassis"]
    _mu = masses["lca"] + masses["uca"] + masses["up"]
    _ks = _ms * (2 * math.pi / period) ** 2
    mo.vstack(
        [
            mo.md("""
            ## 5. What a damper would add
            """),
            learn.setting(
                r"Given masses $m_s, m_u > 0$, rates $k_s, k_t > 0$, a damper rate $c \ge 0$ and a road "
                r"step $r(t) = r_0$ for $t > 0$, find $x : [0, 4]\ \text{s} \to \mathbb R^2$ with "
                r"$M\ddot x + C\dot x + Kx = (0, k_t r)^{\mathsf T}$ and $x(0) = \dot x(0) = 0$; then the "
                r"eigenvalues of $A$, the overshoot $\sigma$ and the settling time $t_s$.",
                (r"m_s,\ m_u", r"\mathbb R_{>0}", "body and wheel masses (kg), from otkd"),
                (r"T", r"\mathbb R_{>0}", "otkd's swing period from §1 (s)"),
                (r"k_s", r"\mathbb R_{>0}", r"wheel rate, $m_s(2\pi/T)^2$ (N/m)"),
                (r"k_t", r"[100, 400]\ \text{kN/m}", "tyre rate, the sketch's own (N/m)"),
                (r"c", r"\mathbb R_{\ge 0}", "damper rate (N s/m)"),
                (r"\zeta", r"[0, 2]", r"$c/(2\sqrt{k_s m_s})$, the body's damping ratio on a rigid tyre (dimensionless)"),
                (r"x = (x_s, x_u)", r"\mathbb R^{2}", "body and wheel heights from rest (m)"),
                (r"r(t),\ r_0", r"\mathbb R", "road height (m); the step is 10 mm"),
                (r"M,\ C,\ K", r"\mathbb R^{2 \times 2}", "mass (kg), damping (N s/m) and stiffness (N/m) matrices"),
                (r"y,\ A,\ b", r"\mathbb R^{4},\ \mathbb R^{4 \times 4},\ \mathbb R^{4}", r"first-order form $\dot y = Ay + b$ with $y = (x, \dot x)$"),
                (r"\lambda_i", r"\mathbb C", "eigenvalues of $A$ (1/s)"),
                (r"\omega_i,\ \zeta_i", r"\mathbb R_{>0},\ \mathbb R_{\ge 0}", r"a mode's natural frequency $\lvert\lambda_i\rvert$ (rad/s) and damping ratio $-\operatorname{Re}\lambda_i/\lvert\lambda_i\rvert$"),
                (r"\sigma", r"\mathbb R", r"overshoot, $\max_t x_s(t)/r_0 - 1$"),
                (r"t_s", r"\mathbb R_{\ge 0}", "the time after which $x_s$ stays within 2% of $r_0$ (s)"),
                connects=(
                    r"The sprung and unsprung masses $m_s, m_u$ and §1's swing period $T$ fix the mass matrix $M$ "
                    r"and wheel rate $k_s$, while the sliders set the tyre rate $k_t$ and reference damping ratio "
                    r"$\zeta$ (hence $c$) to form $C$ and $K$. Rewriting $M\ddot x + C\dot x + Kx = (0, k_t r)^{\mathsf T}$ "
                    r"in first-order form $\dot y = Ay + b$ yields the eigenvalues $\lambda_i$ of $A$, giving each "
                    r"coupled mode's frequency $\omega_i$ and damping ratio $\zeta_i$. Advancing the response to "
                    r"the road step $r(t) = r_0$ over $[0, 4]$ s produces $x_s(t)$, summarised by its dimensionless "
                    r"overshoot $\sigma$ and 2% settling time $t_s$."
                ),
                notes={
                    r"$\zeta$ vs $\zeta_i$ — slider parameter vs modal damping ratio": (
                        r"The slider value $\zeta = c/(2\sqrt{k_s m_s})$ is a dimensionless parameterisation of $c$ "
                        r"taken from the single-mass rigid-tyre oscillator. Once the wheel mass $m_u$ and tyre rate "
                        r"$k_t$ are present, each coupled mode of the $4 \times 4$ matrix $A$ has its own damping "
                        r"ratio $\zeta_i = -\operatorname{Re}\lambda_i / \lvert\lambda_i\rvert$, which need not "
                        r"match $\zeta$."
                    ),
                    r"$c$, $C$ and $K$ — symbols reused from §1–§2": (
                        r"In this linear sketch $c \ge 0$ is a viscous damper rate in N s/m (not §1's coil "
                        r"compliance in m/N), $C \in \mathbb R^{2 \times 2}$ is the constant damping matrix (not "
                        r"§1's velocity-product vector), and $K \in \mathbb R^{2 \times 2}$ is the stiffness matrix "
                        r"(not §2's saddle-point matrix)."
                    ),
                    r"$y$, $A$ and $b$ — first-order state-space form": (
                        r"Stacking heights and velocities as $y = (x_s, x_u, \dot x_s, \dot x_u)^{\mathsf T} \in \mathbb R^4$ "
                        r"gives $A = \begin{bmatrix} 0 & I \\ -M^{-1}K & -M^{-1}C \end{bmatrix}$ and "
                        r"$b = (0, 0, 0, k_t r_0 / m_u)^{\mathsf T}$. Because $A$ is constant, the step response "
                        r"advances exactly by the matrix exponential $\mathrm{e}^{Ah}$."
                    ),
                    r"$\lambda_i$ and $\omega_i$ — complex pairs vs real eigenvalues": (
                        r"Eigenvalues of the real matrix $A$ come either in complex conjugate pairs "
                        r"$-\zeta_i\omega_i \pm \mathrm{i}\,\omega_i\sqrt{1 - \zeta_i^2}$ (oscillatory, "
                        r"$0 \le \zeta_i < 1$) or as negative real numbers ($\zeta_i = 1$ in "
                        r"$-\operatorname{Re}\lambda_i / \lvert\lambda_i\rvert$). Their units are s$^{-1}$ "
                        r"(rad/s for $\omega_i = \lvert\lambda_i\rvert$)."
                    ),
                    r"$\sigma$ and $t_s$ — step-response summaries": (
                        r"Overshoot $\sigma = \max_t x_s(t)/r_0 - 1$ is dimensionless (displayed as a percentage) "
                        r"and measures how far the body rises past the step $r_0$, with $\sigma = 0$ if $x_s$ never "
                        r"exceeds $r_0$. The settling time $t_s$ is the earliest time after which "
                        r"$\lvert x_s(t) - r_0 \rvert \le 0.02\,r_0$ holds to the end of the 4 s run."
                    ),
                },
            ),
            mo.md(rf"""
            otkd's quarter car has a rigid tyre and no damper, so it swings for ever. To see what
            a damper does, use M05's linear two-mass chain and add one. Body $m_s$ = {_ms:.0f} kg
            and wheel $m_u$ = {_mu:.0f} kg are otkd's (the arms and upright lumped at the wheel).
            The wheel rate $k_s$ = {_ks / 1000:.1f} kN/m is chosen so that, on a rigid tyre, the
            body's period is otkd's {period:.3f} s: $k_s = m_s(2\pi/T)^2$. The tyre rate $k_t$
            and the damper are the sketch's own; otkd has neither. With $x = (x_s, x_u)$ and a
            road height $r$,

            $$
            M\ddot x + C\dot x + Kx = \begin{{bmatrix}} 0 \\ k_t r \end{{bmatrix}},\qquad
            C = c\begin{{bmatrix}} 1 & -1 \\ -1 & 1 \end{{bmatrix}},\quad
            K = \begin{{bmatrix}} k_s & -k_s \\ -k_s & k_s + k_t \end{{bmatrix}} .
            $$

            The damper's force depends on the *rate* of compression, $c(\dot x_s - \dot x_u)$.
            Write it as $y = (x, \dot x)$, $\dot y = Ay + b$; the eigenvalues of $A$ are the
            modes. With $c = 0$ they are $\pm\mathrm{{i}}\omega$ from $K v = \omega^2 M v$ (M05).
            With damping each pair becomes $\lambda = -\zeta_i\omega_i \pm
            \mathrm{{i}}\,\omega_i\sqrt{{1 - \zeta_i^2}}$, so a mode's own damping ratio is
            $\zeta_i = -\operatorname{{Re}}\lambda/|\lambda|$. The slider sets
            $\zeta = c/(2\sqrt{{k_s m_s}})$, the ratio the body alone would have on a rigid tyre.
            The input is a 10 mm step in the road at $t = 0$.
            """),
            learn.figure("nb-s07-damper", height="540px"),
            zeta,
            tyre,
        ]
    )
    return tyre, zeta


@app.cell
def _(masses, math, np, period, sla):
    def quarter(kt, zeta):
        ms, mu = masses["chassis"], masses["lca"] + masses["uca"] + masses["up"]
        ks = ms * (2 * math.pi / period) ** 2
        c = 2 * zeta * math.sqrt(ks * ms)
        M, K = np.diag([ms, mu]), np.array([[ks, -ks], [-ks, ks + kt]])
        A = np.block([[np.zeros((2, 2)), np.eye(2)], [-np.linalg.solve(M, K), -np.linalg.solve(M, c * np.array([[1.0, -1.0], [-1.0, 1.0]]))]])
        return M, K, A

    def road_step(A, h=0.002, duration=4.0, rise=0.01):
        step, e = sla.expm(A * h), np.array([-rise, -rise, 0.0, 0.0])
        out = []
        for _ in range(round(duration / h) + 1):
            out.append(e[:2] + rise)
            e = step @ e
        return np.arange(len(out)) * h, np.array(out)

    def verdict(t, x, rise=0.01):
        outside = np.nonzero(np.abs(x - rise) > 0.02 * rise)[0]
        settled = None if len(outside) and outside[-1] == len(t) - 1 else float(t[outside[-1] + 1]) if len(outside) else 0.0
        return float(x.max() / rise - 1), settled

    return quarter, road_step, verdict


@app.cell
def _(learn):
    damp_q = learn.Question(
        prompt="Raise ζ from 0.3 through 1 (critical for the body on a rigid tyre) to 2. The "
        "body's overshoot of the 10 mm road step",
        options={
            "falls all the way, and is zero from ζ = 1 on": (
                "That is the one-mass oscillator driven through its spring. Here the road reaches "
                "the body through the damper too, and the wheel between them has its own mode."
            ),
            "falls to a minimum near ζ = 1, then rises again": (
                "A stiff damper locks body to wheel, and the pair bounces on the tyre spring, "
                "which nothing damps. The coupled mode's own damping ratio falls as $c$ grows."
            ),
            "falls a little, then levels off": (
                "It does not level off. Past the minimum the body-and-wheel mode loses damping and "
                "the overshoot climbs back up."
            ),
        },
        answer="falls to a minimum near ζ = 1, then rises again",
        revisit="s07 §5",
    )
    damp_pred = learn.predict(damp_q)
    damp_pred
    return damp_pred, damp_q


@app.cell
def _(alt, damp_pred, damp_q, learn, math, mo, np, pl, quarter, road_step, sla, tyre, verdict, zeta):
    _kt = tyre.value * 1e3
    _M, _K, _A = quarter(_kt, zeta.value)
    _t, _x = road_step(_A)
    _over, _settle = verdict(_t, _x[:, 0])
    _w0 = np.sqrt(sla.eigh(_K, _M, eigvals_only=True)) / (2 * math.pi)
    _lam = np.linalg.eigvals(_A)
    _modes = [
        {"eigenvalue": f"{l.real:.2f} ± {abs(l.imag):.2f}i" if l.imag else f"{l.real:.2f}",
         "frequency (Hz)": f"{abs(l) / (2 * math.pi):.2f}", "modal ζ": f"{-l.real / abs(l):.3f}"}
        for l in sorted((l for l in _lam if l.imag >= 0), key=abs)
    ]
    _sweep = []
    for _z in np.arange(0.0, 2.01, 0.1):
        _ts, _xs = road_step(quarter(_kt, _z)[2], h=0.004, duration=3.0)
        _sweep.append((float(_z), verdict(_ts, _xs[:, 0])[0]))
    _best = min(_sweep, key=lambda p: p[1])
    _resp = pl.DataFrame(
        {"t": list(_t) * 2, "height (mm)": list(1000 * _x[:, 0]) + list(1000 * _x[:, 1]),
         "mass": ["body"] * len(_t) + ["wheel"] * len(_t)}
    )
    _curve = pl.DataFrame({"ζ": [z for z, _ in _sweep], "overshoot (%)": [100 * o for _, o in _sweep]})
    _here = pl.DataFrame({"ζ": [zeta.value], "overshoot (%)": [100 * _over]})
    learn.reveal(
        damp_q,
        damp_pred.value,
        mo.vstack(
            [
                learn.style(
                    alt.Chart(_resp).mark_line().encode(
                        x=alt.X("t:Q", title="t (s)"), y=alt.Y("height (mm):Q"), color="mass:N"
                    ),
                    height=200,
                ),
                mo.md(
                    f"Undamped modes ({_kt / 1000:.0f} kN/m tyre): bounce {_w0[0]:.2f} Hz, hop "
                    f"{_w0[1]:.1f} Hz. At ζ = {zeta.value:.2f}: overshoot **{100 * _over:.1f}%**, "
                    + (f"inside 2% of the step after **{_settle:.2f} s**." if _settle is not None else "not inside 2% within 4 s.")
                ),
                mo.ui.table(_modes, selection=None),
                learn.style(
                    alt.Chart(_curve).mark_line(point=True).encode(x="ζ:Q", y="overshoot (%):Q")
                    + alt.Chart(_here).mark_point(size=140, shape="diamond", color="#f47230").encode(x="ζ:Q", y="overshoot (%):Q"),
                    height=180,
                ),
                mo.md(rf"""
                The smallest overshoot on the sweep is {100 * _best[1]:.1f}% at ζ = {_best[0]:.1f},
                not zero: even at critical damping the body overshoots, because the road reaches it
                through the damper as well as the spring, and the wheel arrives with its own hop.
                Past the minimum the damper is stiff enough to tie body and wheel together; set ζ = 2
                and the table shows what replaces the two modes: a pair bouncing on the tyre near
                $\sqrt{{k_t/(m_s + m_u)}}$ = {math.sqrt(_kt / (_M[0, 0] + _M[1, 1])) / (2 * math.pi):.1f} Hz,
                whose own damping ratio *falls* as $c$ rises, and real (overdamped) eigenvalues.
                Set ζ = 0: overshoot near 100%, the undamped swing of §1.
                """),
            ]
        ),
    )


@app.cell
def _(dynamics, learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            **Why §1.6 leaves the damper out.** Three reasons, each about what the section can
            check rather than what is realistic.

            1. **The energy test needs a conservative model.** With a damper, $E(t)$ falls by
               design, and the check becomes an energy *balance*,
               $E(t) + \int_0^t c\,\dot g^2\,\mathrm d s = E(0)$, with the dissipation integrated
               alongside the motion by a quadrature whose error now mixes with the integrator's.
               The clean number §3 measured is gone.
            2. **The damper rate is a design choice the chapter has no data for.** Every value
               of ζ gives a different transient (the sweep above), and §1.2–§1.5 contain nothing
               that would fix one.
            3. **It is a model choice, not a missing feature.** otkd's `forces` already carries
               $-(g_i/c_i + d_i\,\dot g_i)\nabla g_i$ for every spring row, with $d_i$ from a
               joint's `damping`; no example declares one. A damped quarter car is the same
               topology with one more number, and a different test.
            """),
            learn.source(dynamics.forces, note="Gravity, loads, and each spring row's tension plus its damping."),
            learn.breaks(learn.bank.breaks("s07", 5)),
        ]
    )


@app.cell
def _(learn, mo, runs):
    _d = [float(abs(runs[h]["energy"] - runs[h]["energy"][0]).max()) for h in (0.02, 0.01)]
    faded_a = learn.numeric(
        f"**Practice A (steps partly filled).** The projected quarter car drifts by "
        f"{_d[0]:.3e} J over 0.2 s at $h$ = 20 ms and {_d[1]:.3e} J at 10 ms. "
        "Ratio $= E_{20}/E_{10} = \\;?$, then $p = \\log_2(\\text{ratio})$. Enter $p$.",
        step=0.01,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, math, runs):
    _d = [float(abs(runs[h]["energy"] - runs[h]["energy"][0]).max()) for h in (0.02, 0.01)]
    learn.check(
        faded_a.value,
        answer=math.log2(_d[0] / _d[1]),
        tolerance=0.05,
        worked=f"Ratio $= {_d[0] / _d[1]:.1f}$, so $p = \\log_2 {_d[0] / _d[1]:.1f} = {math.log2(_d[0] / _d[1]):.2f}$: "
        "order 4, settling from above as the step shrinks (§3's table).",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** A 300 kg body sits on a 30 kN/m wheel rate on a rigid "
        "tyre. What damper rate $c$ (N s/m) gives it a damping ratio of 0.3?",
        step=1.0,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "The damping ratio of one mass on a spring and damper is $\\zeta = c / (2\\sqrt{k m})$.",
                "$\\sqrt{30000 \\times 300} = 3000$, so $c = 2 \\times 0.3 \\times 3000$.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn, math):
    learn.check(
        faded_b.value,
        answer=2 * 0.3 * math.sqrt(30e3 * 300),
        tolerance=5.0,
        worked="$c = 2\\zeta\\sqrt{km} = 2 \\times 0.3 \\times 3000 = 1800$ N s/m.",
    )


@app.cell
def _(car, learn):
    _peak = float(-car["long"]["contact"].min())
    _w = car["release"]["weight"]
    faded_c = learn.numeric(
        f"**Practice C (on your own).** At the far end of the swing the road pushes on the tyre "
        f"with {_peak:.0f} N. The car weighs {_w:.0f} N (g = 9.81 m/s²). What is the "
        "mass-weighted mean vertical acceleration of the car's bodies, in m/s²?",
        step=0.01,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(car, faded_c, learn):
    _peak = float(-car["long"]["contact"].min())
    _w = car["release"]["weight"]
    learn.check(
        faded_c.value,
        answer=(_peak - _w) / (_w / 9.81),
        tolerance=0.1,
        worked=f"Only gravity and the road act vertically, so $\\sum m_b a_{{b,z}} = N - W$ and "
        f"$\\bar a = (N - W)/(W/g) = ({_peak:.0f} - {_w:.0f}) / {_w / 9.81:.1f} = {(_peak - _w) / (_w / 9.81):.2f}$ m/s², "
        "upwards: the car is being stopped at the bottom of its fall. §2 used the same balance to check $\\lambda$.",
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="You want the quarter car's ride height at rest under its own weight. Which method, and why?",
            options={
                "Integrate with a damper until it stops moving": (
                    "That works, slowly, and its answer depends on the damper and the stopping "
                    "rule. The rest state is a root of the static equations: solve it directly."
                ),
                "Solve the static equilibrium directly": (
                    "At rest the accelerations vanish, so the state solves $f - \\Phi_q^{\\mathsf T}\\lambda = 0$ "
                    "with $\\Phi = 0$: Newton on the KKT system (M02, M04), no time at all."
                ),
                "Find the eigenvalues of the linearised model": (
                    "Eigenvalues give the frequencies about a rest state; they presume you already "
                    "have that state."
                ),
            },
            answer="Solve the static equilibrium directly",
        ),
        learn.Question(
            prompt="You want the camber during the first 0.5 s after the wheel hits a kerb. Which method, and why?",
            options={
                "Eigenvalues of the linearised model": (
                    "The modes say how fast it rings, not the camber at each instant of a "
                    "large, nonlinear swing."
                ),
                "A static sweep over travel": (
                    "It gives camber as a function of travel, but not the travel as a function of "
                    "time: that needs the masses."
                ),
                "Time stepping the index-1 system with projection": (
                    "A transient from a given start is an initial-value problem: RK4 on the "
                    "saddle-point accelerations, projected each step (M06, §3), checked by its energy."
                ),
            },
            answer="Time stepping the index-1 system with projection",
        ),
        learn.Question(
            prompt="You want the spread of the body's overshoot when the damper rate varies by 15% across production. Which method, and why?",
            options={
                "Monte Carlo over the damper rate": (
                    "The overshoot is a nonlinear function of $c$ (§5's sweep has a minimum), so "
                    "sample the input distribution and average (M07)."
                ),
                "One run at the mean damper rate": (
                    "The overshoot at the mean rate is not the mean overshoot when the response "
                    "curves, and one run has no spread."
                ),
                "Least squares on the overshoot curve": (
                    "A fit summarises a curve you already have; it does not propagate an input "
                    "distribution into an output one."
                ),
            },
            answer="Monte Carlo over the damper rate",
        ),
    ]
    mixed_form = learn.quiz(mixed, label="Check choices", confidence=False)
    mo.vstack([mo.md("## Mixed practice: which method, and why?"), mixed_form])
    return mixed, mixed_form


@app.cell
def _(learn, mixed, mixed_form):
    learn.feedback(mixed, mixed_form.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("s07"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s07"), final.value),
            learn.takeaways(
                [
                    "A linkage with mass is $M\\ddot q = f - \\Phi_q^{\\mathsf T}\\lambda$, $\\Phi = 0$: "
                    "a DAE of index 3, and each multiplier is a force you can check with Newton's law.",
                    "Differentiate the constraint twice and solve one saddle-point system per stage; "
                    "the reduced system holds only $\\ddot\\Phi = 0$, so it drifts at the method's order.",
                    "Project after each step: the constraint returns to round-off and RK4 keeps order 4.",
                    "On a nonlinear model RK4's energy error is order 4, not the linear sketch's 5; "
                    "divide it by an energy the motion exchanges, not by a datum-dependent $E(0)$.",
                    "The energy test verifies the integration of the model you wrote, so a consistent "
                    "error such as an unrotated tensor passes it; for the quarter car that error is tiny.",
                    "A damper moves each mode's eigenvalue to the left, but a stiff one locks body "
                    "to wheel: overshoot has a minimum near critical, and the energy test is lost.",
                ]
            ),
            learn.connection(
                "Name a simulation you trust because it conserves something. Which error would "
                "that conserved quantity be blind to?"
            ),
            learn.answers(
                {
                    "Practice A": "$p \\approx 4.2$ from a ratio of about 19: order 4 in the step.",
                    "Practice B": "$c = 2\\zeta\\sqrt{km} = 1800$ N s/m.",
                    "Practice C": "$(N - W)/(W/g)$, about 11.3 m/s² upwards.",
                    "Mixed practice": "static equilibrium; time stepping with projection; Monte Carlo.",
                }
            ),
            learn.derivations(learn.bank.derived("s07")),
        ]
    )


if __name__ == "__main__":
    app.run()
