import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import altair as alt
    import marimo as mo
    import numpy as np
    import polars as pl
    import scipy.linalg as sla
    from open_textbook import otkd
    from open_textbook.otkd.analysis import outputs as otkd_outputs
    from open_textbook.otkd.config.study import Study
    from open_textbook.otkd.errors import SolverError
    from open_textbook.otkd.solvers import sweep as otkd_sweep
    from open_textbook.otkd.solvers.newton import newton
    from open_textbook.otkd.solvers.system import System

    import learn

    return (
        SolverError,
        Study,
        System,
        alt,
        learn,
        mo,
        newton,
        np,
        otkd,
        otkd_outputs,
        otkd_sweep,
        pl,
        sla,
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # S05 — Sweeping the travel: from poses to the numbers an engineer reads

            A suspension engineer does not read poses. They read curves: camber, toe, track and roll
            centre against wheel travel, and how those curves move when a hardpoint moves. otkd makes
            the curves by solving the corner once per frame and reading each pose through
            `analysis/outputs.py`. This notebook takes that pipeline apart: how a sweep is solved,
            how it keeps to one assembly of the corner, what each output is geometrically, how to
            differentiate a whole curve with respect to a hardpoint, and what changes when the road
            drives the corner instead of the arm.

            Book: *Maths Applied* Chapter 1, Sections 1.2 to 1.4 (the curves) and the chapter index.
            Design: `solvers/otkd/docs/problem-mapping.md` §7 to §9 and `config-layer.md` §8. Every
            number here is otkd's own, solved live and cached, or read from the book's committed
            payloads.
            """),
            learn.question(
                "otkd turns one arm angle into 81 poses and the poses into camber and toe curves. "
                "Why does each pose start from the last, how much does a curve move when a hardpoint "
                "moves, and what changes if the road drives the corner instead of the arm?"
            ),
            learn.objectives(
                [
                    "describe a sweep as natural-parameter continuation, and say what the warm start "
                    "buys in iterations and in which root Newton finds",
                    "read otkd's `branch_changed` flag for what it measures, and check a suspect frame",
                    "define camber, toe, track change, instant centre and roll centre from a pose, and "
                    "find each in `analysis/outputs.py`",
                    "differentiate a re-solved curve with respect to a hardpoint by finite differences "
                    "and by the implicit-function theorem, and say which costs less",
                    "say what driving ride height changes in the problem, and what it does not",
                ],
                before="M01 (step choice), M02 (Newton, basins), M03 (LU, SVD), S01–S04 (the corner, "
                "its rows, otkd's API).",
            ),
        ]
    )


@app.cell
def _(learn):
    first_q = learn.Question(
        prompt="Try first: otkd sweeps the lower arm from $-0.10$ to $+0.10$ rad, but with **2 frames** "
        "instead of 81. Frame 2 is solved from frame 1's pose, 0.2 rad away. What does otkd report "
        "for frame 2?",
        options={
            "The right pose, flagged branch_changed": (
                "The step stays inside Newton's basin, so the pose is the 81-frame sweep's last pose to "
                "round-off. But the upper arm's frame origin moved more than 0.05 m, so the distance "
                "test fires: a false alarm."
            ),
            "The right pose, not flagged": (
                "The pose is right, but the flag does not measure rightness. It measures how far "
                "each body moved from its seed, and 0.2 rad of arm moves the upper arm's frame "
                "origin more than 0.05 m."
            ),
            "The other assembly, flagged branch_changed": (
                "Leaving the design assembly needs a far larger step for this corner, over a "
                "radian (§2). This step lands on the design assembly; the flag is a false alarm."
            ),
            "No pose: Newton fails to converge": (
                "Newton converges in four iterations: the basin of the design assembly is wide. A "
                "failure would raise SolverError, not return a frame."
            ),
        },
        answer="The right pose, flagged branch_changed",
        revisit="s05 §3",
    )
    first_pred = learn.predict(first_q)
    first_pred
    return first_pred, first_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s05"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s05"), warm.value)


@app.cell
def _(Study):
    def linear(start, stop, steps):
        law = {"kind": "linear", "from": start, "to": stop, "steps": steps}
        return Study(drivers=[{"actuator": "lca-drive", "law": law}])

    def table(values):
        law = {"kind": "table", "values": [float(v) for v in values]}
        return Study(drivers=[{"actuator": "lca-drive", "law": law}])

    def moved(geometry, point, axis, metres):
        points = {name: list(xyz) for name, xyz in geometry.points.items()}
        points[point][axis] += metres
        return geometry.model_copy(update={"points": points})

    return linear, moved, table


@app.cell
def _(np):
    def frame_rows(sweep, z0):
        rows = []
        for f in sweep.frames:
            o = f.outputs
            rows.append({
                "theta": f.values[sweep.primary], "travel": 1000 * (float(f.points["wc"][2]) - z0),
                "camber": o.camber, "toe": o.toe, "track": 1000 * o.track,
                "ic_x": o.ic[0] if o.ic else None, "ic_z": o.ic[1] if o.ic else None,
                "rc_z": o.rc[1] if o.rc else None, "contact_x": o.contact[0], "contact_z": o.contact[1],
                "iterations": len(f.history) - 1, "flag": bool(f.branch_changed),
                "sigma_min": float(f.singular_values[-1]),
            })
        return rows

    def pose_change(problem, qa, qb):
        a, b = problem.poses(qa), problem.poses(qb)
        out = {}
        for body in a:
            cosine = (np.trace(a[body][1].T @ b[body][1]) - 1) / 2
            shift = float(np.linalg.norm(a[body][0] - b[body][0]))
            out[body] = (float(np.arccos(np.clip(cosine, -1, 1))), shift)
        return out

    return frame_rows, pose_change


@app.cell
def _(System, linear, newton, np, pose_change, table):
    def step_study(problem, geometry, end_q):
        rows = []
        for n in (2, 3, 5, 9, 17, 41, 81):
            s = problem.solve(geometry, linear(-0.1, 0.1, n))
            its = [len(f.history) - 1 for f in s.frames]
            rows.append({
                "frames": n, "step": 0.2 / (n - 1), "first": its[0], "later": float(np.mean(its[1:])),
                "flags": [round(f.values["lca-drive"], 4) for f in s.frames if f.branch_changed],
                "end_gap": float(np.max(np.abs(s.frames[-1].q - end_q))),
            })
        return rows

    def predictor_errors(problem, steps):
        g, q0, at = problem.numbers(), problem.q0(), problem.theta_for
        r_theta = (problem.evaluate(q0, g, at({"lca-drive": 1e-6})) - problem.evaluate(q0, g, at({"lca-drive": -1e-6}))) / 2e-6
        tangent = -np.linalg.solve(problem.jacobian(q0, g, at({"lca-drive": 0.0})), r_theta)
        rows = []
        for d in steps:
            system = System(problem, g, at({"lca-drive": float(d)}))
            q, k_previous, _ = newton(system, q0)
            _, k_tangent, _ = newton(system, q0 + d * tangent)
            rows.append({"step": float(d), "previous": float(np.max(np.abs(q - q0))),
                         "tangent": float(np.max(np.abs(q - q0 - d * tangent))),
                         "k_previous": k_previous, "k_tangent": k_tangent})
        return rows

    def first_flag(problem, geometry):
        for d in np.round(np.arange(0.01, 0.3, 0.01), 2):
            s = problem.solve(geometry, table([0.0, d]))
            if s.frames[1].branch_changed:
                fine = problem.solve(geometry, linear(0.0, float(d), 41)).frames[-1]
                apart = max(max(p) for p in pose_change(problem, s.frames[1].q, fine.q).values())
                return {"step": float(d), "change": pose_change(problem, s.frames[1].q, s.frames[0].q), "apart": apart}
        return None

    return first_flag, predictor_errors, step_study


@app.cell
def _(SolverError, System, frame_rows, linear, newton, np, pose_change, table):
    def fold(problem, geometry, z0):
        s = problem.solve(geometry, linear(0.0, 1.22, 123))
        rows = frame_rows(s, z0)
        rows[0]["up_move"] = 0.0
        for i in range(1, len(rows)):
            rows[i]["up_move"] = pose_change(problem, s.frames[i].q, s.frames[i - 1].q)["up"][1]
        q, g = s.frames[-1].q, problem.numbers()
        for th in np.round(np.arange(1.21, 1.095, -0.01), 2):
            q, _, _ = newton(System(problem, g, problem.theta_for({"lca-drive": float(th)})), q)
        back = float(np.max(np.abs(q - s.frames[110].q)))
        try:
            newton(System(problem, g, problem.theta_for({"lca-drive": 1.25})), s.frames[-1].q)
            beyond = {"theta": 1.25, "converged": True}
        except SolverError:
            beyond = {"theta": 1.25, "converged": False}
        return rows, back, beyond, {round(f.values["lca-drive"], 2): f.q for f in s.frames}

    def one_shot(problem, target, reference_q):
        system = System(problem, problem.numbers(), problem.theta_for({"lca-drive": target}))
        q, k, _ = newton(system, problem.q0())
        apart = max(max(p) for p in pose_change(problem, q, reference_q).values())
        return {"target": target, "iterations": k, "apart": apart}

    def jump_strip(problem, geometry, target, seeds, right_q):
        rows = []
        for a in seeds:
            row = {"seed": float(a), "step": float(target - a), "outcome": "no convergence"}
            try:
                f = problem.solve(geometry, table([a, target])).frames[1]
            except SolverError:
                rows.append(row)
                continue
            change = pose_change(problem, f.q, right_q)
            same = max(max(p) for p in change.values()) < 1e-6
            row.update(outcome="design assembly" if same else "other assembly", camber=f.outputs.camber,
                       toe=f.outputs.toe, flag=bool(f.branch_changed), iterations=len(f.history) - 1,
                       arms=max(change["lca"] + change["uca"]), upright=change["up"][0])
            rows.append(row)
        return rows

    return fold, jump_strip, one_shot


@app.cell
def _(System, newton, np, otkd_outputs, sla):
    def g_moved(problem, g0, name, h):
        names, g = problem.number_names, g0.copy()
        g[names.index(name)] += h
        tri = g[[names.index(f"point.tri.{i}") for i in range(3)]]
        tro = g[[names.index(f"point.tro.{i}") for i in range(3)]]
        g[names.index("length.tie-rod")] = np.linalg.norm(tro - tri)
        return g

    def camber_toe(problem, q, reference):
        o = otkd_outputs.compute(problem, q, reference)
        return np.array([o.camber, o.toe])

    def fd_scan(problem, frame, reference, name, steps):
        g0, theta = problem.numbers(), problem.theta_for(frame.values)
        rows = []
        for h in steps:
            ends = []
            for s in (h, -h):
                q, _, _ = newton(System(problem, g_moved(problem, g0, name, s), theta), frame.q)
                ends.append(camber_toe(problem, q, reference))
            d = (ends[0] - ends[1]) / (2 * h)
            rows.append({"h": float(h), "camber": float(d[0]), "toe": float(d[1])})
        return rows

    def ift(problem, frame, reference, names, s=1e-6):
        g0, theta, q = problem.numbers(), problem.theta_for(frame.values), frame.q
        lu = sla.lu_factor(problem.jacobian(q, g0, theta))
        out = {}
        for name in names:
            r_g = (problem.evaluate(q, g_moved(problem, g0, name, s), theta)
                   - problem.evaluate(q, g_moved(problem, g0, name, -s), theta)) / (2 * s)
            dq = sla.lu_solve(lu, -r_g)
            d = (camber_toe(problem, q + s * dq, reference) - camber_toe(problem, q - s * dq, reference)) / (2 * s)
            out[name] = {"camber": float(d[0]), "toe": float(d[1]), "column": float(np.max(np.abs(r_g)))}
        return out

    return fd_scan, ift


@app.cell
def _(fd_scan, frame_rows, ift, moved, np):
    POINTS = ("lcaf", "lcar", "ucaf", "ucar", "lbj", "ubj", "tri", "tro")

    def sensitivity(problem, geometry, base, z0):
        frames, ref = base.frames, base.reference
        names = [f"point.{p}.{a}" for p in POINTS for a in range(3)]
        curves = {d: frame_rows(problem.solve(moved(geometry, "tri", 2, d / 1000)), z0) for d in (-10, -5, 5, 10)}
        along = [ift(problem, f, ref, ["point.tri.2"])["point.tri.2"] for f in frames]
        pair = [problem.solve(moved(geometry, "tri", 2, s)) for s in (1e-4, -1e-4)]
        swept = [(a.outputs.toe - b.outputs.toe) / 2e-4 for a, b in zip(pair[0].frames, pair[1].frames)]
        ranking = ift(problem, frames[-1], ref, names)
        shift = -frames[-1].outputs.toe / ranking["point.tri.2"]["toe"]
        return {
            "curves": curves, "along": along, "swept": swept, "ranking": ranking,
            "scan": fd_scan(problem, frames[-1], ref, "point.tri.2", 10.0 ** np.arange(-10, -0.9, 0.5)),
            "fix_shift": shift, "fix": frame_rows(problem.solve(moved(geometry, "tri", 2, shift)), z0),
        }

    return (sensitivity,)


@app.cell
def _(first_flag, fold, frame_rows, jump_strip, np, one_shot, otkd, predictor_errors, sensitivity, step_study):
    def corner_numbers(path):
        model = otkd.load(path)
        problem = otkd.compile(model)
        base = problem.solve(model.geometry)
        z0 = float(model.geometry.points["wc"][2])
        fold_rows, back, beyond, path_q = fold(problem, model.geometry, z0)
        seeds = np.round(np.concatenate([np.arange(-0.8, -0.49, 0.02), np.arange(-0.45, 0.001, 0.05)]), 2)
        return {
            "n": problem.n, "rows": len(problem.rows), "z0": z0, "base": frame_rows(base, z0),
            "steps": step_study(problem, model.geometry, base.frames[-1].q),
            "orders": predictor_errors(problem, 10.0 ** np.arange(-4, -0.4, 0.25)),
            "first_flag": first_flag(problem, model.geometry),
            "fold": fold_rows, "back": back, "beyond": beyond,
            "far": one_shot(problem, 0.8, path_q[0.8]),
            "jumps": jump_strip(problem, model.geometry, 0.5, seeds, path_q[0.5]),
            "sens": sensitivity(problem, model.geometry, base, z0),
        }

    return (corner_numbers,)


@app.cell
def _(corner_numbers, learn, mo):
    with mo.persistent_cache(name="s05_otkd"):
        corner = corner_numbers(learn.corner.example("double-wishbone"))
    return (corner,)


@app.cell
def _(learn, otkd):
    def counts(model):
        resolved = model.resolve()
        moving = [b for b, fixed in resolved.bodies.items() if not fixed]
        locked = sum(sum(mode == "locked" for mode in j.modes.values()) for j in resolved.joints.values())
        (actuator,) = resolved.actuators.values()
        return {"moving bodies": len(moving), "unknowns": 7 * len(moving), "joint rows": locked,
                "driver rows": 1, "norm rows": len(moving), "driver": f"{actuator.joint}.{actuator.dof}",
                "unit": actuator.unit}

    arm_model = otkd.load(learn.corner.example("double-wishbone"))
    road_model = otkd.load(learn.corner.example("ride-height"))
    arm_counts, road_counts = counts(arm_model), counts(road_model)
    arm_payload = learn.corner.payload("double-wishbone")
    road_payload = learn.corner.payload("ride-height")
    tyre_radius = float(arm_model.geometry.scalars["tyre-radius"])
    return arm_counts, arm_model, arm_payload, road_counts, road_payload, tyre_radius


@app.cell
def _(corner, pl):
    base = pl.DataFrame(corner["base"])
    bump, droop, design = corner["base"][-1], corner["base"][0], corner["base"][len(corner["base"]) // 2]
    ground = design["contact_z"]
    return base, bump, design, droop, ground


@app.cell
def _(base, learn, mo):
    _head = mo.md("""
    ## 1. A sweep is a sequence of solves
    """)
    _setting = learn.setting(
        r"Given the geometry $g$ (fixed) and the drive grid $\theta_k = \theta_0 + k\,\Delta\theta$, "
        r"find poses $q_k$ with $r(q_k, \theta_k) = 0$ for every $k$, each by Newton seeded from "
        r"$q_{k-1}$; and measure how far a seed lies from the converged pose, for the previous-pose "
        r"and the tangent predictors, as a function of $\Delta\theta$.",
        ("\\theta", "[-0.10,\\ 0.10]", "lower-arm angle, the drive (rad)"),
        ("k", "\\{0, \\dots, N-1\\}", "frame index"),
        ("N", "\\{2, 3, 5, 9, 17, 41, 81\\}", "frames in the sweep"),
        ("\\Delta\\theta", "\\mathbb{R}_{>0}", "step between frames, $0.2/(N-1)$ (rad)"),
        ("q", "\\mathbb{R}^{21}", "pose unknowns: position (m) and unit quaternion of each of `lca`, `uca`, `up`"),
        ("g", "\\mathbb{R}^{67}", "geometry numbers: 10 points, 4 site frames, the tie-rod length (m)"),
        ("r", "\\mathbb{R}^{21} \\times \\mathbb{R} \\to \\mathbb{R}^{21}", "the rows: 17 joint, 1 driver, 3 quaternion norms (m, rad, 1)"),
        ("J_q", "\\mathbb{R}^{21 \\times 21}", "$\\partial r / \\partial q$ at a pose"),
        ("q'", "\\mathbb{R}^{21}", "tangent $dq/d\\theta$ of the solution path (m/rad, 1/rad)"),
        ("e", "\\mathbb{R}_{\\ge 0}", "seed error, $\\max_i \\lvert q_i - \\text{seed}_i \\rvert$ (mixed units)"),
        connects=(
            r"Fixing the geometry $g \in \mathbb{R}^{67}$ reduces the residual $r(q, \theta)$ to a "
            r"family of 21 equations in 21 pose unknowns $q \in \mathbb{R}^{21}$, parametrised by "
            r"the lower-arm angle $\theta \in [-0.10, 0.10]$ rad. Discretising that interval into "
            r"$N$ frames gives the grid $\theta_k$ with step $\Delta\theta = 0.2/(N - 1)$ rad, and "
            r"solving $r(q_k, \theta_k) = 0$ sequentially from the previous pose $q_{k-1}$ traces "
            r"out the solution path. Differentiating the identity $r(q(\theta), \theta) = 0$ links "
            r"the Jacobian $J_q$ to the path tangent $q' = dq/d\theta$, letting us compare the seed "
            r"error $e$ of the previous-pose seed $q_{k-1}$ against the tangent predictor "
            r"$q_{k-1} + q'\Delta\theta$."
        ),
        notes={
            r"$q$ — 21 pose unknowns (mixed units)": (
                r"Each of the three moving bodies (`lca`, `uca`, `up`) contributes 7 numbers: 3 "
                r"translation components in metres and 4 dimensionless unit-quaternion components. "
                r"Because positions and quaternion entries sit in one vector, norms and seed "
                r"errors on $q$ combine metres and dimensionless numbers."
            ),
            r"$g$ — fixed geometry numbers": (
                r"All 67 scalar parameters resolved from `geometry.yaml` (10 points, 4 site "
                r"frames, and the tie-rod length, in metres and dimensionless frame entries). They "
                r"stay constant across every frame of a sweep; only the drive $\theta_k$ changes "
                r"from frame to frame."
            ),
            r"$r$ — the 21 residual rows": (
                r"At each drive angle $\theta_k$, $r(q, \theta_k) = 0$ enforces 17 locked joint "
                r"constraints (metres or dimensionless rotation components), 1 driver row setting "
                r"the lower-arm angle (rad), and 3 unit-quaternion norm rows (dimensionless). "
                r"Matching 21 rows to 21 unknowns makes every frame a square nonlinear system."
            ),
            r"$J_q$ and $q'$ — Jacobian and path tangent": (
                r"$J_q = \partial r / \partial q \in \mathbb{R}^{21 \times 21}$ is the derivative "
                r"of all 21 rows with respect to the pose $q$ at fixed $\theta$. Where $J_q$ is "
                r"nonsingular, differentiating $r(q(\theta), \theta) = 0$ yields "
                r"$J_q\,q' = -\partial r / \partial \theta$ for the tangent $q' = dq/d\theta$, "
                r"in m/rad for positions and 1/rad for quaternion components."
            ),
            r"$e$ — seed error": (
                r"The infinity norm $\max_i \lvert q_i - \text{seed}_i \rvert$ between a "
                r"predictor's starting guess and the converged pose $q$ at the same angle. It "
                r"measures how close the seed starts in pose space, in mixed units, before Newton "
                r"iterates."
            ),
        },
    )
    _body = mo.md(rf"""
    `double-wishbone/study.yaml` drives the lower arm's angle $\theta$ from
    {base["theta"][0]:.2f} to {base["theta"][-1]:.2f} rad in {base.height} frames. Each frame is one
    square nonlinear system: 21 rows $r(q, \theta) = 0$ in the 21 pose unknowns $q$ (S02). Solving
    them one after another, with $\theta$ as the parameter, is **natural-parameter
    continuation**:

    $$
    \theta_{{k+1}} = \theta_k + \Delta\theta, \qquad
    q_{{k+1}} = \text{{Newton}}\big(r(\cdot, \theta_{{k+1}}),\ \text{{seed}} = q_k\big).
    $$

    The seed is the last solution, the simplest **predictor**. How far is it from the answer?
    Expand the solution path: $q(\theta + \Delta\theta) = q(\theta) + q'(\theta)\,\Delta\theta +
    O(\Delta\theta^2)$. So the previous pose is wrong by $O(\Delta\theta)$, an order-1 predictor
    in M01's sense. The tangent $q'$ comes free from differentiating $r(q(\theta), \theta) = 0$:

    $$
    J_q\, q' + \frac{{\partial r}}{{\partial \theta}} = 0
    \quad\Rightarrow\quad
    q' = -J_q^{{-1}}\,\frac{{\partial r}}{{\partial \theta}},
    $$

    and seeding from $q_k + q'\Delta\theta$ (an Euler predictor) leaves an $O(\Delta\theta^2)$
    error. otkd uses the plain previous pose. The chart measures both seeds' distance from the
    converged pose at the design frame, for steps from $10^{{-4}}$ to $0.3$ rad.
    """)
    mo.vstack([_head, _setting, _body])


@app.cell
def _(alt, corner, learn, pl):
    _long = pl.DataFrame(corner["orders"]).unpivot(
        index="step", on=["previous", "tangent"], variable_name="seed", value_name="error"
    ).with_columns(
        pl.col("seed").replace({"previous": "previous pose (otkd)", "tangent": "tangent predictor"}),
        pl.col("error").clip(lower_bound=1e-16),
    )
    learn.style(
        alt.Chart(_long)
        .mark_line(point=True)
        .encode(
            x=alt.X("step:Q", scale=alt.Scale(type="log"), title="step Δθ (rad)"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="seed error, max |q − seed|"),
            color="seed:N",
        )
    )


@app.cell
def _(learn, np, pl, corner):
    _o = pl.DataFrame(corner["orders"])
    _slope = {k: float(np.polyfit(np.log10(_o["step"][:6]), np.log10(_o[k][:6]), 1)[0]) for k in ("previous", "tangent")}
    iter_q = learn.Question(
        prompt=f"The slopes are {_slope['previous']:.2f} and {_slope['tangent']:.2f}: orders 1 and 2. "
        "Now go from 81 frames to 5, so the step grows 20 times (0.0025 to 0.05 rad) and the seed "
        "error with it. Newton's iterations per frame",
        options={
            "rise about twentyfold": (
                "That would be a linearly convergent method. Newton squares its error each step, so a "
                "20 times larger start costs about $\\log_2$ of one more squaring, not 20 times the work."
            ),
            "rise by about one": (
                "Quadratic convergence: $e_{k+1} \\approx C e_k^2$. A seed 20 times worse needs one "
                "more squaring to reach $10^{-12}$. The table shows 3 iterations becoming 4."
            ),
            "stay exactly the same": (
                "Close, but the larger seed error does cost an iteration: the count rises from 3 to 4 "
                "between 9 and 5 frames."
            ),
        },
        answer="rise by about one",
        revisit="s05 §1",
    )
    iter_pred = learn.predict(iter_q)
    iter_pred
    return iter_pred, iter_q


@app.cell
def _(learn, mo):
    frames_pick = mo.ui.slider(steps=[2, 3, 5, 9, 17, 41, 81], value=81, label="frames in the sweep", show_value=True)
    mo.vstack([learn.figure("nb-s05-sweep", height="520px"), frames_pick])
    return (frames_pick,)


@app.cell
def _(corner, frames_pick, iter_pred, iter_q, learn, mo):
    _rows = {r["frames"]: r for r in corner["steps"]}
    _pick = _rows[frames_pick.value]
    _orders = corner["orders"]
    _table = "\n".join(
        f"| {r['frames']} | {r['step']:.4f} | {r['first']} | {r['later']:.2f} |" for r in corner["steps"]
    )
    _text = "\n".join([
        "| frames | step (rad) | iterations, frame 1 (from design) | mean iterations, later frames |",
        "|---|---|---|---|",
        _table,
        "",
        f"At {frames_pick.value} frames each later frame needs **{_pick['later']:.2f}** iterations. "
        f"Frame 1 always starts from the design pose, 0.1 rad away, so it always pays {_pick['first']}. "
        "The sweep's cost is set by the number of frames, not by the iterations per frame: halving the "
        "frame count halves the work and adds at most one iteration. The single-frame solves behind "
        "the chart say the same: from the design pose, the previous-pose seed needs "
        f"{_orders[0]['k_previous']} iterations at a step of 1e-04 rad and {_orders[-1]['k_previous']} at "
        f"{_orders[-1]['step']:.2f} rad; the tangent seed needs {_orders[0]['k_tangent']} and "
        f"{_orders[-1]['k_tangent']}.",
        "",
        "So why 81 frames? Not for Newton. For the **curve**: an engineer reads camber at every "
        "millimetre of travel, and a figure draws through the frames. The step is set by what you want "
        "to read, and the warm start makes small steps nearly free.",
    ])
    learn.reveal(iter_q, iter_pred.value, mo.md(_text))


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s05", 1))


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            ## 2. Why the warm start keeps Newton on one assembly
            """),
            learn.setting(
                r"Given a seed pose $q_s$ with $r(q_s, \theta_s) = 0$ on the design assembly and a target "
                r"angle $\theta_t$, find which solution of $r(q, \theta_t) = 0$ damped Newton reaches from "
                r"$q_s$ within $K$ iterations: one on $A_0$, one on $A_1$, or none.",
                ("\\theta_s", "[-0.8,\\ 0]", "seed angle (rad); $\\theta_s = 0$ is the design pose"),
                ("\\theta_t", "\\{0.5,\\ 0.8\\}", "target angle (rad)"),
                ("q_s", "\\mathbb{R}^{21}", "seed pose, the solution at $\\theta_s$"),
                ("r", "\\mathbb{R}^{21} \\times \\mathbb{R} \\to \\mathbb{R}^{21}", "the 21 rows (m, rad, 1)"),
                ("A_0,\\ A_1", "\\subset \\mathbb{R}^{21}", "the design assembly and the other assembly: solution sets, one pose per angle"),
                ("\\ell", "\\text{line in } \\mathbb{R}^3", "kingpin axis, through the ball joints `lbj` and `ubj` (m)"),
                ("t_i,\\ t_o", "\\mathbb{R}^3", "tie-rod inner end `tri` (chassis) and outer end `tro` (upright) (m)"),
                ("L", "\\mathbb{R}_{>0}", "tie-rod length, the design separation $\\lVert t_o - t_i \\rVert$ (m)"),
                ("K", "60", "Newton's iteration limit in `solvers/newton.py`"),
                connects=(
                    r"At any target angle $\theta_t$, the 21 equations $r(q, \theta_t) = 0$ admit "
                    r"two valid poses, one on the design assembly $A_0$ and one on the other "
                    r"assembly $A_1$, arising from the two intersections of the upright's kingpin "
                    r"circle about $\ell$ with the tie-rod sphere of radius $L$ centred at $t_i$. "
                    r"Seeding damped Newton with a converged design-assembly pose $q_s$ from an "
                    r"angle $\theta_s$ tests which root's basin of attraction holds $q_s$, or "
                    r"whether Newton fails to converge within $K = 60$ iterations. Varying "
                    r"$\theta_s$ across $[-0.8, 0]$ rad maps out the regions that land on $A_0$, "
                    r"jump to $A_1$, or fail to converge."
                ),
                notes={
                    r"$\theta_s$, $q_s$, and $\theta_t$ — seed versus target": (
                        r"$q_s \in \mathbb{R}^{21}$ is always a converged solution on $A_0$ at the "
                        r"seed angle $\theta_s \in [-0.8, 0]$ rad (with $\theta_s = 0$ giving the "
                        r"design pose). Newton then solves $r(q, \theta_t) = 0$ at the target "
                        r"angle $\theta_t \in \{0.5, 0.8\}$ rad, so the step in angle is "
                        r"$\theta_t - \theta_s$ rad."
                    ),
                    r"$A_0$ and $A_1$ — the two assemblies": (
                        r"Both sets are solution branches of the same 21 equations "
                        r"$r(q, \theta) = 0$, each containing one pose per arm angle. $A_0$ is the "
                        r"branch holding the car's design pose; $A_1$ is the second mathematical "
                        r"solution where the upright flips to the other intersection of the "
                        r"tie-rod constraint."
                    ),
                    r"$\ell$, $t_i$, $t_o$, and $L$ — geometry of the second root": (
                        r"Once the arms place `lbj` and `ubj`, the upright can only spin about the "
                        r"kingpin line $\ell$ through them, so its outer tie-rod end $t_o$ lies on "
                        r"a circle. The tie-rod constraint demands $\lVert t_o - t_i \rVert = L$ "
                        r"(a sphere about the chassis point $t_i$), and a circle meets a sphere in "
                        r"up to two points."
                    ),
                    r"$K$ — Newton's iteration cap": (
                        r"The hard limit of 60 iterations in `solvers/newton.py`, with line-search "
                        r"damping. If the residual has not met tolerance within $K$ steps, otkd "
                        r"raises `SolverError` rather than returning an unconverged pose."
                    ),
                },
            ),
            mo.md(r"""
            The corner has two **assemblies** at every arm angle. The upright is pinned to the arms
            at two ball joints, so once the arms are placed it can only spin about the line through
            them (the kingpin axis). The tie-rod's outer end then lies on a circle about that line,
            and the tie rod demands that it lie on a sphere about the inner end. A circle meets a
            sphere in two points: the design assembly and a second one. Both satisfy all 21 rows;
            only one is a car. Newton finds whichever root's basin holds the seed (M02).
            """),
        ]
    )


@app.cell
def _(corner, learn):
    _far = corner["far"]
    _travel = next(r["travel"] for r in corner["fold"] if abs(r["theta"] - _far["target"]) < 1e-9)
    far_q = learn.Question(
        prompt=f"From the design pose (θ = 0), solve one frame at θ = {_far['target']} rad: eight times "
        f"the sweep's half-travel in angle, {_travel:.0f} mm of wheel-centre travel. Newton",
        options={
            "lands on the design assembly": (
                f"It does, in {_far['iterations']} iterations: the design assembly's basin around "
                "the design pose is wide for this corner. The other assembly is far away in pose space."
            ),
            "lands on the other assembly": (
                "A long step does not by itself switch assemblies: the other assembly is the upright "
                "turned through more than two radians, and Newton with a line search does not get there "
                "from the design pose."
            ),
            "fails to converge": (
                "The step is large, but the damped Newton in `solvers/newton.py` halves any step that "
                "does not reduce the residual, and from the design pose that is enough."
            ),
        },
        answer="lands on the design assembly",
        revisit="s05 §2",
    )
    far_pred = learn.predict(far_q)
    far_pred
    return far_pred, far_q


@app.cell
def _(corner, far_pred, far_q, learn, mo):
    _far = corner["far"]
    learn.reveal(
        far_q,
        far_pred.value,
        mo.md(
            f"One frame, seeded from the design pose at {_far['target']} rad: {_far['iterations']} "
            f"iterations, and the pose matches the continuation path (0.01 rad steps) to "
            f"{_far['apart']:.1e} in every body's rotation and position. The basin is wide here. "
            "To leave it the seed must come from far on the other side of the travel, which is "
            "what the strip below does."
        ),
    )


@app.cell
def _(corner, mo):
    seed_pick = mo.ui.slider(
        steps=[r["seed"] for r in corner["jumps"]], value=-0.64, label="seed angle θs (rad), target 0.5 rad",
        show_value=True,
    )
    mo.vstack(
        [
            mo.md(r"""
            Seed Newton from the design-assembly pose at angle $\theta_s$ and ask for the frame at
            $\theta = 0.5$ rad, using otkd's own sweep with a two-value `table` law. The step is
            $0.5 - \theta_s$, from 0.5 to 1.3 rad. Each dot is one such two-frame sweep, coloured
            by where frame 2 landed.
            """),
            seed_pick,
        ]
    )
    return (seed_pick,)


@app.cell
def _(alt, corner, learn, mo, pl, seed_pick):
    _strip = pl.DataFrame([{k: r[k] for k in ("seed", "step", "outcome")} for r in corner["jumps"]])
    _chart = alt.Chart(_strip).mark_point(filled=True, size=90).encode(
        x=alt.X("step:Q", title="step from the seed, 0.5 − θs (rad)", scale=alt.Scale(zero=False),
                axis=alt.Axis(values=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3], format=".1f")),
        y=alt.Y("outcome:N", title=None),
        color=alt.Color("outcome:N", legend=None),
    ) + alt.Chart(pl.DataFrame({"step": [0.5 - seed_pick.value]})).mark_rule(strokeDash=[4, 4]).encode(x="step:Q")
    _row = next(r for r in corner["jumps"] if r["seed"] == seed_pick.value)
    _right = next(r for r in corner["fold"] if round(r["theta"], 2) == 0.5)
    if _row["outcome"] == "no convergence":
        _text = "Newton does not converge in 60 iterations: `SolverError`, and the sweep stops."
    else:
        _text = (
            f"Frame 2: **{_row['outcome']}**, {_row['iterations']} iterations. Camber "
            f"{_row['camber']:.2f}° and toe {_row['toe']:.2f}°, against {_right['camber']:.2f}° and "
            f"{_right['toe']:.2f}° on the design assembly. The arms differ from the design assembly's "
            f"by {_row['arms']:.1e}; the upright is turned {_row['upright']:.2f} rad."
        )
    _counts = _strip.group_by("outcome").len().sort("outcome").to_dicts()
    _escape = _strip.filter(pl.col("outcome") != "design assembly")["step"].min()
    mo.vstack(
        [
            learn.style(_chart, height=140),
            mo.md(
                f"Seed {seed_pick.value:.2f} rad, step {0.5 - seed_pick.value:.2f} rad. {_text}\n\n"
                "Over the strip: " + ", ".join(f"{c['outcome']} {c['len']}" for c in _counts) + ". "
                f"Every escape needs a step of at least {_escape:.2f} rad, and the outcomes interleave: "
                "near a basin boundary a slightly different seed gives a different answer (M02). A sweep "
                f"with 81 frames takes steps of 0.0025 rad, {_escape / 0.0025:.0f} times smaller than the "
                "smallest step here that escaped."
            ),
        ]
    )


@app.cell
def _(corner, first_pred, first_q, learn, mo):
    _two = next(r for r in corner["steps"] if r["frames"] == 2)
    mo.vstack(
        [
            mo.md(r"""
            ## 3. otkd's branch test, and what it cannot tell
            """),
            learn.setting(
                r"Given consecutive frames of a sweep, the seed $q_{k-1}$ and the solution $q_k$, otkd sets "
                r"$b_k = 1$ when some body $B$ has $\phi_B > \phi_{\max}$ or "
                r"$\lVert p_B(q_k) - p_B(q_{k-1}) \rVert > d_{\max}$. Decide whether $b_k = 1$ means "
                r"$q_k$ lies on a different assembly from $q_{k-1}$, and whether $b_k = 0$ means it does not.",
                ("B", "\\{\\texttt{lca}, \\texttt{uca}, \\texttt{up}\\}", "the moving bodies"),
                ("(p_B, R_B)", "\\mathbb{R}^3 \\times SO(3)", "body pose: where the body carries the world origin (m), and its rotation"),
                ("\\phi_B", "[0, \\pi]", "angle of $R_B(q_k)^{\\mathsf T} R_B(q_{k-1})$ (rad)"),
                ("\\phi_{\\max},\\ d_{\\max}", "\\mathbb{R}_{>0}", "thresholds `_JUMP_ANGLE` (rad) and `_JUMP_DISTANCE` (m)"),
                ("b_k", "\\{0, 1\\}", "`branch_changed` of frame $k$"),
                ("\\theta", "[0,\\ 1.22]", "lower-arm angle for the long sweep (rad), steps of 0.01 rad"),
                ("\\sigma_{\\min}", "\\mathbb{R}_{\\ge 0}", "smallest singular value of $J_q$ at a frame"),
                connects=(
                    r"After frame $k$ converges from seed $q_{k-1}$ to pose $q_k$, otkd unpacks "
                    r"each moving body $B$'s translation and rotation $(p_B, R_B) \in \mathbb{R}^3 "
                    r"\times SO(3)$ at both poses and computes the relative rotation angle "
                    r"$\phi_B$ and origin displacement $\lVert p_B(q_k) - p_B(q_{k-1}) \rVert$. "
                    r"Comparing those two quantities against the fixed thresholds $\phi_{\max}$ "
                    r"and $d_{\max}$ sets the binary flag $b_k \in \{0, 1\}$. Extending the sweep "
                    r"in $\theta$ out to $1.22$ rad while tracking the smallest singular value "
                    r"$\sigma_{\min}$ of $J_q$ then shows how approaching a singular Jacobian "
                    r"interacts with this step-size test."
                ),
                notes={
                    r"$(p_B, R_B)$ — what $p_B$ actually tracks": (
                        r"Each body's pose pairs a position vector $p_B \in \mathbb{R}^3$ (m) with "
                        r"a rotation matrix $R_B \in SO(3)$ built from its unit quaternion. "
                        r"Because a body's local frame coincides with the world frame at the "
                        r"design pose, $p_B(q)$ is where body $B$ has carried the world origin, "
                        r"not a joint or centroid on the body."
                    ),
                    r"$\phi_B$ — relative rotation angle": (
                        r"The geodesic angle in $[0, \pi]$ rad between $R_B(q_k)$ and "
                        r"$R_B(q_{k-1})$, from $\cos\phi_B = (\operatorname{tr}(R_B(q_k)^{\mathsf T} "
                        r"R_B(q_{k-1})) - 1)/2$. It measures how far body $B$ turned in one frame "
                        r"step, independent of its translation $p_B$."
                    ),
                    r"$\phi_{\max}$ and $d_{\max}$ — step thresholds": (
                        r"Constants `_JUMP_ANGLE` (rad) and `_JUMP_DISTANCE` (m) in "
                        r"`solvers/sweep.py`. Exceeding either threshold on any single moving body "
                        r"$B \in \{\texttt{lca}, \texttt{uca}, \texttt{up}\}$ sets $b_k = 1$."
                    ),
                    r"$b_k$ — the `branch_changed` flag": (
                        r"A per-frame boolean ($0$ or $1$) recorded by the sweep; setting $b_k = 1$ "
                        r"never stops or alters the solve. This section tests what $b_k = 1$ and "
                        r"$b_k = 0$ can and cannot establish about staying on one assembly."
                    ),
                    r"$\sigma_{\min}$ — distance to a singular Jacobian": (
                        r"The smallest singular value of $J_q \in \mathbb{R}^{21 \times 21}$ at "
                        r"frame $k$, in mixed residual-to-pose units. As $\sigma_{\min} \to 0$, "
                        r"$J_q$ approaches singularity and the path tangent "
                        r"$q' = -J_q^{-1}\partial r/\partial\theta$ grows rapidly per unit step in "
                        r"$\theta$."
                    ),
                },
            ),
            mo.md(r"""
            Back to the opening prediction: the sweep from $-0.10$ to $+0.10$ rad with 2 frames, so
            frame 2 is seeded from a pose 0.2 rad away.
            """),
            learn.reveal(
                first_q,
                first_pred.value,
                mo.md(
                    f"Frame 2 took {_two['first']} iterations and converged to a pose within "
                    f"{_two['end_gap']:.1e} of the 81-frame sweep's last frame: the same assembly. "
                    f"It is flagged `branch_changed` all the same (at θ = {_two['flags'][0]:.2f} rad). "
                    "The flag fired on a correct frame."
                ),
            ),
        ]
    )


@app.cell
def _(arm_model, corner, learn, mo, np, otkd_sweep):
    _flag = corner["first_flag"]
    _uca = _flag["change"]["uca"]
    _p = np.array(arm_model.geometry.points["ucaf"])
    _u = np.array(arm_model.geometry.axes["uca-axis"]) / np.linalg.norm(arm_model.geometry.axes["uca-axis"])
    _lever = float(np.linalg.norm(_p - (_p @ _u) * _u))
    mo.vstack(
        [
            mo.md(rf"""
            The test is `_jumped` in `solvers/sweep.py`. For every body it compares the solved pose
            with the seed: the angle $\phi$ of the relative rotation, from
            $\cos\phi = (\operatorname{{tr}}(R_{{\text{{solved}}}}^{{\mathsf T}} R_{{\text{{seed}}}}) - 1)/2$,
            against {otkd_sweep._JUMP_ANGLE} rad, and the distance between the two body positions
            $p$ against {otkd_sweep._JUMP_DISTANCE} m. Either one over raises the flag; nothing stops
            the sweep (`problem-mapping.md` §7: recorded, never raised).

            What is $p$? A body's local frame *is* the world frame at the design position
            (`config/geometry.py`), so $p$ is where the body has carried the **world origin**. The
            upper arm's hinge line passes {_lever:.3f} m from the world origin, so turning that arm
            by $\phi$ moves its $p$ by about {_lever:.3f} m times $\phi$. From the design pose the
            flag first fires at a lower-arm step of **{_flag['step']:.2f} rad**: the upper arm turns
            {_uca[0]:.4f} rad, and {_lever:.3f} × {_uca[0]:.4f} = {_lever * _uca[0]:.4f} m against
            the measured {_uca[1]:.4f} m, just over the threshold. That frame agrees with a fine
            continuation to {_flag['apart']:.1e}: a false alarm. The distance test is in metres at a
            point chosen by where the model's origin happens to be.
            """),
            learn.source(otkd_sweep._jumped, note="The whole branch test: one pose comparison per body."),
        ]
    )


@app.cell
def _(alt, corner, learn, mo, pl):
    _fold = pl.DataFrame(corner["fold"]).select("theta", "sigma_min", "up_move", "toe", "flag").with_columns(
        pl.when(pl.col("flag")).then(pl.lit("flagged")).otherwise(pl.lit("not flagged")).alias("frame")
    )
    _sigma = alt.Chart(_fold).mark_line().encode(
        x=alt.X("theta:Q", title="lower-arm angle θ (rad)"),
        y=alt.Y("sigma_min:Q", title="smallest singular value of J"),
    )
    _move = alt.Chart(_fold).mark_point(filled=True).encode(
        x=alt.X("theta:Q", title="lower-arm angle θ (rad)"),
        y=alt.Y("up_move:Q", title="upright's p moved this step (m)"),
        color=alt.Color("frame:N", title=None),
    )
    _flagged = _fold.filter(pl.col("flag"))
    _last = corner["fold"][-1]
    mo.vstack(
        [
            mo.md(rf"""
            The flag has a second blind side. Sweep on past the travel, from 0 to {_last['theta']:.2f}
            rad in 0.01 rad steps. As $\theta$ grows the smallest singular value of $J_q$ falls
            towards zero: a **fold** is near, where two solutions of the rows merge and the path in
            $\theta$ turns back. Close to it the pose moves fast for each step in $\theta$, so a
            step that was harmless at design now moves the upright over 0.05 m.
            """),
            learn.style(_sigma, height=180),
            learn.style(_move, height=180),
            mo.md(
                f"Flagged frames: θ = {_flagged['theta'].min():.2f} to {_flagged['theta'].max():.2f} rad, "
                f"where σ_min is down to {_flagged['sigma_min'].min():.4f} (from "
                f"{corner['fold'][0]['sigma_min']:.4f} at design) and the toe has swung to "
                f"{_last['toe']:.1f}°. Are they a different assembly? Continue back from "
                f"{_last['theta']:.2f} rad to {corner['fold'][110]['theta']:.2f} rad, before the first flag, "
                f"in 0.01 rad steps: the pose returns to the forward sweep's pose there to "
                f"{corner['back']:.1e}. Same assembly all the way; every flag was a false alarm. "
                f"One frame further, at {corner['beyond']['theta']:.2f} rad, Newton "
                + ("converges" if corner["beyond"]["converged"] else "does not converge")
                + ": natural-parameter continuation cannot step round a fold. Arc-length continuation, "
                "which takes the arc length along the path as the parameter instead of $\\theta$, can."
            ),
        ]
    )


@app.cell
def _(corner, learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Reading `branch_changed` as proof that the solver switched assembly, or its absence "
                "as proof that it did not.",
                "Here the flag fired on correct frames twice: a 2-frame sweep, and every step near the "
                f"fold, where continuing back returned the forward sweep's pose to {corner['back']:.0e}. The "
                "converse fails too: the test measures distance, so two assemblies closer than "
                "0.25 rad and 0.05 m, as they become near a fold, can swap without tripping it.",
                "refine the step (a real switch survives refinement; a false alarm goes away), or "
                "continue back to the design drive and compare with the design pose.",
            ),
            learn.breaks(learn.bank.breaks("s05", 3)),
        ]
    )


@app.cell
def _(learn, mo, otkd_outputs):
    mo.vstack(
        [
            mo.md(r"""
            ## 4. From a pose to the numbers an engineer reads
            """),
            learn.setting(
                r"Given a solved pose $q$ and the design reference (heading $\psi_0$, contact point $c_0$, "
                r"hinge lines), compute camber $\gamma$, toe $\tau$, track change $\Delta t$, instant centre "
                r"$I$ and roll centre $C$, each a function of $q$; and trace them over the sweep as functions "
                r"of wheel-centre travel $s$.",
                ("q", "\\mathbb{R}^{21}", "solved pose of a frame"),
                ("w,\\ w_o", "\\mathbb{R}^3", "wheel centre `wc` and outer axle point `wco` (m); $x$ outboard, $y$ forward, $z$ up"),
                ("n", "S^2", "axle unit vector $(w_o - w)/\\lVert w_o - w \\rVert$"),
                ("\\gamma", "[-90, 90]", "camber (degrees), positive top outboard"),
                ("\\psi,\\ \\psi_0", "(-180, 180]", "axle heading in plan view, now and at design (degrees)"),
                ("\\tau", "(-180, 180]", "toe $\\psi - \\psi_0$, wrapped (degrees), positive toe-in"),
                ("m,\\ c", "\\mathbb{R}^3", "axle midpoint and contact point (m)"),
                ("r", "\\mathbb{R}_{>0}", "tyre radius, `scalars.tyre-radius` (m)"),
                ("\\Delta t", "\\mathbb{R}", "track change, $c_x - c_{0,x}$ (mm)"),
                ("I", "\\mathbb{R}^2", "instant centre in the front view $(x, z)$ (m)"),
                ("C", "\\{0\\} \\times \\mathbb{R}", "roll centre on the centreline $x = 0$ (m)"),
                ("s", "\\mathbb{R}", "wheel-centre travel, $w_z$ minus its design value (mm)"),
                connects=(
                    r"From each solved pose $q \in \mathbb{R}^{21}$, otkd evaluates the world "
                    r"positions of the axle points $w, w_o$ and the ball joints, then forms the "
                    r"unit axle vector $n \in S^2$ and the rim contact point $c \in \mathbb{R}^3$ "
                    r"using the tyre radius $r$. Camber $\gamma$ and heading $\psi$ come directly "
                    r"from the components of $n$, with toe $\tau = \psi - \psi_0$ and track change "
                    r"$\Delta t = c_x - c_{0,x}$ referenced to design; meanwhile the projected arm "
                    r"lines meet at the instant centre $I$, and the line from $c$ through $I$ "
                    r"crosses $x = 0$ at the roll centre $C$. Plotting all five outputs against "
                    r"wheel-centre travel $s$ turns a sequence of 21-dimensional poses into the "
                    r"curves an engineer reads."
                ),
                notes={
                    r"$w$, $w_o$, and $n$ — axle points and unit vector": (
                        r"$w$ (`wc`) is the wheel centre and $w_o$ (`wco`) lies further outboard "
                        r"along the spindle, both in metres in the chassis frame ($x$ outboard, "
                        r"$y$ forward, $z$ up). Normalising $w_o - w$ gives the dimensionless unit "
                        r"vector $n \in S^2$ from which camber and toe are read."
                    ),
                    r"$\gamma$, $\psi$, and $\tau$ — camber versus toe": (
                        r"Camber $\gamma = \arcsin(-n_z)$ (degrees) measures vertical tilt "
                        r"(positive top outboard), whereas heading $\psi = \operatorname{atan2}"
                        r"(n_y, n_x)$ (degrees) measures direction in plan view. Toe "
                        r"$\tau = \psi - \psi_0$ is wrapped to $(-180, 180]$ degrees and records "
                        r"the heading change from design (positive toe-in on this right-hand "
                        r"corner)."
                    ),
                    r"$m$, $r$, $c$, and $\Delta t$ — rim contact point and track change": (
                        r"With no road body in the model, the contact point $c$ sits one tyre "
                        r"radius $r$ (`scalars.tyre-radius`, m) below the axle midpoint "
                        r"$m = (w + w_o)/2$ in the wheel plane. Track change "
                        r"$\Delta t = c_x - c_{0,x}$ is reported in millimetres ($1000\times$ the "
                        r"change in metres) and tracks sideways movement of $c$."
                    ),
                    r"$I$ and $C$ — instant centre and roll centre": (
                        r"Both live in the front $(x, z)$ view in metres: $I \in \mathbb{R}^2$ is "
                        r"where the two arm lines meet in the front plane, and "
                        r"$C \in \{0\} \times \mathbb{R}$ is where the line from $c$ through $I$ "
                        r"crosses the centreline $x = 0$. The roll-centre height plotted below is "
                        r"$C_z - c_{0,z}$, converted to millimetres."
                    ),
                    r"$s$ — wheel-centre travel": (
                        r"Defined as $1000\,(w_z - w_{0,z})$ in millimetres, so $s = 0$ at design, "
                        r"positive in bump and negative in droop. Using $s$ instead of $\theta$ on "
                        r"the horizontal axis lets curves be compared across different drive laws."
                    ),
                },
            ),
            mo.md(r"""

            A solved frame is a pose: every body's position and rotation. `analysis/outputs.py`
            turns it into five numbers, each a piece of geometry. Write $w$ and $w_o$ for the wheel
            centre and a point further out on the axle (`roles.axle: [wc, wco]`), and
            $n = (w_o - w)/\lVert w_o - w \rVert$ for the axle's unit vector; $x$ points outboard, $y$ forward,
            $z$ up.

            - **Camber** $\gamma = \arcsin(-n_z)$ in degrees, positive when the top of the wheel
              leans outboard. This example's axle is horizontal at design, so its camber starts at
              zero: it is camber *change*. Section 1.2's front view starts from a static $-1.0°$ and
              counts the other way round.
            - **Toe** is the change in the axle's plan-view heading $\psi = \operatorname{atan2}(n_y, n_x)$
              from design, wrapped to a half-turn, positive for toe-in on this right-hand corner.
              Toe against travel is **bump steer**.
            - **Track change** is the contact point's sideways movement. With no road in the model
              the contact point is the lowest point of a rim of radius $r$ in the wheel plane:
              $c = m + r\,\hat d_\perp$, where $m$ is the midpoint of $w$ and $w_o$ and $\hat d_\perp$
              is straight down with its axle component removed, normalised.
            - **Instant centre** (front view, $x$–$z$): for each arm, the line through its ball joint
              and the foot of the perpendicular from that joint to the arm's hinge line. The two lines
              meet at the upright's instantaneous pole. Exact when the hinge axes are perpendicular
              to the front view; an approximation of the order of their tilt otherwise.
            - **Roll centre**: where the line from the contact point through the instant centre
              crosses the centreline $x = 0$, assuming the other corner is this one's mirror image.
            """),
            learn.source(
                otkd_outputs.compute,
                otkd_outputs._contact,
                otkd_outputs._roll_centre,
                note="All five outputs from one pose, in the reference body's frame.",
            ),
        ]
    )


@app.cell
def _(bump, design, droop, ground, learn, mo):
    _rc = [1000 * (r["rc_z"] - ground) for r in (droop, design, bump)]
    _move = abs(_rc[2] - _rc[0])
    _rise = bump["travel"] - droop["travel"]
    rc_q = learn.Question(
        prompt=f"Over the sweep the wheel centre rises {_rise:.1f} mm. The roll centre",
        options={
            "falls, by roughly three quarters of the wheel's rise": (
                f"It falls {_move:.1f} mm, from {_rc[0]:.1f} mm to {_rc[2]:.1f} mm above the ground: "
                f"{_move / _rise:.2f} mm per mm of wheel travel. The instant centre swings down and towards the wheel as "
                "the arms rotate, and the roll centre follows."
            ),
            "stays within a few millimetres: it is a property of the linkage": (
                "It is a property of the linkage *and its pose*. Both lines that make the instant "
                f"centre rotate with the arms, so it moves {_move:.1f} mm over the travel."
            ),
            "rises with the wheel, about millimetre for millimetre": (
                "The opposite way: as the wheel rises the arms tilt so that their lines meet lower, "
                f"and the roll centre falls {_move:.1f} mm."
            ),
        },
        answer="falls, by roughly three quarters of the wheel's rise",
        revisit="s05 §4",
    )
    rc_pred = learn.predict(rc_q)
    output_pick = mo.ui.dropdown(
        ["camber", "toe", "track", "rc height", "ic x"], value="camber", label="output"
    )
    mo.vstack([rc_pred, output_pick])
    return output_pick, rc_pred, rc_q


@app.cell
def _(arm_payload, corner, pl):
    def payload_rows(payload, z0):
        rows = []
        for f in payload["sweep"]["frames"]:
            rows.append({
                "theta": f["theta"], "travel": 1000 * (f["wc"][1] - z0), "camber": f["camber"],
                "toe": f["toe"], "track": 1000 * f["track"], "contact_z": f["contact"][1],
                "ic_x": f["ic"][0], "ic_z": f["ic"][1], "rc_z": f["rc"][1],
            })
        return pl.DataFrame(rows)

    arm_book = payload_rows(arm_payload, corner["z0"])
    return arm_book, payload_rows


@app.cell
def _(alt, arm_book, base, bump, design, droop, ground, learn, mo, output_pick, pl, rc_pred, rc_q):
    _columns = {"camber": "camber", "toe": "toe", "track": "track", "rc height": "rc_z", "ic x": "ic_x"}
    _units = {"camber": "°", "toe": "°", "track": "mm", "rc height": "mm", "ic x": "m"}

    def _value(frame, name):
        v = frame[_columns[name]]
        return round(1000 * (v - ground) if name == "rc height" else v, 6) + 0.0

    _col = _columns[output_pick.value]
    _scale = (lambda c: (pl.col(c) - ground) * 1000) if output_pick.value == "rc height" else pl.col
    _live = base.select("travel", _scale(_col).alias("value")).with_columns(pl.lit("otkd, solved here").alias("source"))
    _book = arm_book.gather_every(4).select("travel", _scale(_col).alias("value")).with_columns(pl.lit("book payload").alias("source"))
    _chart = alt.Chart(_live).mark_line().encode(
        x=alt.X("travel:Q", title="wheel-centre travel (mm)"),
        y=alt.Y("value:Q", title=f"{output_pick.value} ({_units[output_pick.value]})", scale=alt.Scale(zero=False)),
        color=alt.Color("source:N"),
    ) + alt.Chart(_book).mark_point(filled=True).encode(x="travel:Q", y="value:Q", color="source:N")
    _gap = {k: float((base[c] - arm_book[c]).abs().max()) * (1000 if k == "rc height" else 1) for k, c in _columns.items()}
    _table = "\n".join(
        f"| {k} ({_units[k]}) | {_value(droop, k):.4f} | {_value(design, k):.4f} | {_value(bump, k):.4f} | {_gap[k]:.1e} |"
        for k in _columns
    )
    learn.reveal(
        rc_q,
        rc_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md("\n".join([
                    f"| output | droop ({droop['travel']:.1f} mm) | design | bump (+{bump['travel']:.1f} mm) | max gap to payload |",
                    "|---|---|---|---|---|",
                    _table,
                    "",
                    "The last column compares this notebook's live solve with the book's committed payload "
                    "frame by frame; the payload rounds angles to 4 decimals, so a gap below 5e-05 degrees is "
                    "agreement. \"rc height\" is above the ground, the contact point's height at design "
                    f"({1000 * ground:.0f} mm in model coordinates). At design it is "
                    f"{_value(design, 'rc height'):.1f} mm; Section 1.2's front-view table gives 19 mm. The "
                    f"instant centre at design is {abs(design['ic_x']):.2f} m across the centreline, "
                    f"{abs(design['ic_x'] - design['contact_x']):.2f} m from the contact point in x; it sits "
                    "so far out because the arms are nearly parallel.",
                ])),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s05", 4))


@app.cell
def _(learn, mo):
    tri_pick = mo.ui.slider(
        steps=[-10, -5, 0, 5, 10], value=5, label="inner tie-rod point tri, height change (mm)", show_value=True
    )
    mo.vstack(
        [
            mo.md(r"""
            ## 5. Sensitivity by finite differences
            """),
            learn.setting(
                r"Given the design geometry $g_0$ and the re-solved toe curve $\tau(s; \Delta)$ when the "
                r"height of `tri` changes by $\Delta$, find the derivative $y'(0)$ of the full-bump toe "
                r"$y(h)$ by the central difference $D(h)$, and the step $h$ that makes $D(h)$ most accurate.",
                ("g_0,\\ g(h)", "\\mathbb{R}^{67}", "geometry numbers; $g(h)$ has `point.tri.2` $+ h$ and the tie-rod length reset to $\\lVert t_o - t_i \\rVert$ (m)"),
                ("\\Delta", "\\{-10, -5, 0, 5, 10\\}", "height change of `tri` for whole re-solved sweeps (mm)"),
                ("s", "\\mathbb{R}", "wheel-centre travel (mm)"),
                ("\\tau(s; \\Delta)", "\\mathbb{R}", "toe at travel $s$ on the geometry moved by $\\Delta$ (degrees)"),
                ("y", "\\mathbb{R} \\to \\mathbb{R}", "toe at the full-bump frame ($\\theta = 0.1$ rad) after re-solving with $g(h)$ (degrees)"),
                ("h", "[10^{-10},\\ 10^{-1}]", "finite-difference step (m)"),
                ("D(h)", "\\mathbb{R}", "$(y(h) - y(-h))/2h$ (degrees per m)"),
                ("\\epsilon", "\\approx 2.2 \\times 10^{-16}", "machine epsilon (M01)"),
                connects=(
                    r"Perturbing the height coordinate of `tri` in the design geometry "
                    r"$g_0 \in \mathbb{R}^{67}$ by $\Delta$ (in mm for whole-sweep plots) or "
                    r"$\pm h$ (in m for derivatives), and resetting the tie-rod length to the new "
                    r"design separation, produces a modified geometry $g(h)$ and a re-solved toe "
                    r"curve $\tau(s; \Delta)$. Fixing the drive at the full-bump frame "
                    r"($\theta = 0.1$ rad) defines the scalar function $y(h)$ of toe (degrees) "
                    r"against the perturbation $h$ (m). Forming the central difference "
                    r"$D(h) = (y(h) - y(-h))/(2h)$ estimates $y'(0)$ in degrees per metre, "
                    r"trading truncation error against floating-point noise scaled by machine "
                    r"epsilon $\epsilon$."
                ),
                notes={
                    r"$g_0$ and $g(h)$ — why the tie-rod length resets too": (
                        r"$g(h) \in \mathbb{R}^{67}$ adds $h$ (m) to `point.tri.2` and resets "
                        r"`length.tie-rod` to $\lVert t_o - t_i \rVert$ at the new design points. "
                        r"That keeps the design pose assembled at $\theta = 0$, matching what "
                        r"`Problem.solve` does when resolving `geometry.yaml`."
                    ),
                    r"$\Delta$ versus $h$ — unit distinction": (
                        r"Both perturb the same coordinate (`point.tri.2`), but "
                        r"$\Delta \in \{-10, -5, 0, 5, 10\}$ is in millimetres for visualising "
                        r"whole re-solved sweeps $\tau(s; \Delta)$, whereas "
                        r"$h \in [10^{-10}, 10^{-1}]$ is in metres so $D(h)$ has units of degrees "
                        r"per metre."
                    ),
                    r"$y(h)$ and $D(h)$ — re-solved output and central difference": (
                        r"Each evaluation of $y(h)$ runs Newton on $r(q, g(h), 0.1) = 0$ and "
                        r"reads toe from `analysis/outputs.py` (degrees). The central difference "
                        r"$D(h) = (y(h) - y(-h))/(2h)$ therefore costs two nonlinear solves per "
                        r"step $h$."
                    ),
                    r"$\epsilon$ — machine epsilon": (
                        r"IEEE 754 double-precision unit round-off, "
                        r"$2^{-52} \approx 2.2 \times 10^{-16}$ (dimensionless). It sets the "
                        r"floating-point floor inside both Newton's residual and the difference "
                        r"$y(h) - y(-h)$."
                    ),
                },
            ),
            mo.md(r"""
            Geometry is an argument of the derived functions, not part of them: `Problem.solve(geometry)`
            reuses the derivation and only re-resolves the numbers (`entry-points.md` §4). So a
            hardpoint study is a loop of re-solved sweeps, about a second each after the one compile.
            Move the inner tie-rod point `tri` up or down and watch the toe curve. The tie-rod length
            is not given in `geometry.yaml`, so it defaults to the new design separation and the
            design pose still assembles.
            """),
            tri_pick,
        ]
    )
    return (tri_pick,)


@app.cell
def _(alt, base, corner, learn, mo, pl, tri_pick):
    _curves = corner["sens"]["curves"]
    _moved = pl.DataFrame(_curves[tri_pick.value]) if tri_pick.value else base
    _long = pl.concat([
        base.select("travel", "toe").with_columns(pl.lit("design geometry").alias("geometry")),
        _moved.select("travel", "toe").with_columns(pl.lit(f"tri {tri_pick.value:+d} mm").alias("geometry")),
    ])
    _chart = alt.Chart(_long).mark_line().encode(
        x=alt.X("travel:Q", title="wheel-centre travel (mm)"),
        y=alt.Y("toe:Q", title="toe (°)"),
        color=alt.Color("geometry:N"),
    )
    _ends = {d: (rows[0]["toe"], rows[-1]["toe"]) for d, rows in _curves.items()}
    mo.vstack(
        [
            learn.style(_chart),
            mo.md(
                f"Toe at full bump: {base['toe'][-1]:.3f}° on the design geometry; "
                + ", ".join(f"{ends[1]:.3f}° with tri {d:+d} mm" for d, ends in sorted(_ends.items()))
                + ". Every curve passes through zero at design, because toe is measured from the "
                "design heading of its own geometry. Moving `tri` changes the curve's slope."
            ),
        ]
    )


@app.cell
def _(learn, mo):
    step_q = learn.Question(
        prompt="Differentiate toe at full bump with respect to the height of `tri` by a central "
        "difference, $(y(h) - y(-h))/2h$, re-solving the frame each time. Newton converges to about "
        "$10^{-12}$ in the residual. Which step $h$ (metres) gives the most accurate derivative?",
        options={
            "somewhere near 1e-6 m, where M01 put the best central step": (
                "Truncation $\\propto h^2$ against noise $\\propto \\epsilon/h$ puts the best step near "
                "$\\epsilon^{1/3}$ times the input's scale. The scan has a flat floor around it."
            ),
            "the smallest, 1e-10 m: the solver is exact to round-off": (
                "The solver's answer is exact to round-off, so the *difference* of two answers is "
                "round-off divided by $2h$: tiny steps are the noisiest."
            ),
            "1 mm: a step a designer would actually make": (
                "A millimetre is accurate enough for design here, but its $O(h^2)$ truncation is far "
                "above the floor the smaller steps reach."
            ),
        },
        answer="somewhere near 1e-6 m, where M01 put the best central step",
        revisit="s05 §5",
    )
    step_pred = learn.predict(step_q)
    mo.vstack(
        [
            mo.md(r"""
            One frame is enough to study the step. Take the full-bump frame, perturb the geometry
            vector $g$ directly (the height of `tri` by $\pm h$, and the tie-rod length to the new
            separation, as resolving the geometry would), and re-solve with Newton seeded from the
            unperturbed pose: a warm start in $g$ instead of in $\theta$. The outputs read only the
            axle points `wc` and `wco`, which nothing here moves, so `compute` can use the base
            model's reference.
            """),
            step_pred,
        ]
    )
    return step_pred, step_q


@app.cell
def _(alt, corner, learn, mo, pl, step_pred, step_q):
    _exact = corner["sens"]["ranking"]["point.tri.2"]["toe"]
    _scan = pl.DataFrame(corner["sens"]["scan"]).with_columns(
        ((pl.col("toe") - _exact).abs()).clip(lower_bound=1e-13).alias("error")
    )
    _best = _scan.sort("error").row(0, named=True)
    _mm = _scan.filter((pl.col("h") - 1e-3).abs() < 1e-9).row(0, named=True)
    _floor = _scan.filter((pl.col("h") > 2e-7) & (pl.col("h") < 2e-4))["error"]
    _tiny = _scan.row(0, named=True)
    _chart = alt.Chart(_scan).mark_line(point=True).encode(
        x=alt.X("h:Q", scale=alt.Scale(type="log"), title="step h (m)"),
        y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|central difference − reference| (°/m)"),
    )
    learn.reveal(
        step_q,
        step_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md(
                    f"The reference is §6's implicit-function value, {_exact:.6f} °/m, which needs no "
                    f"step in g. Smallest error at h = {_best['h']:.1e} m ({_best['error']:.1e} °/m). From "
                    f"3e-07 to 1e-04 m the error stays between {_floor.min():.1e} and {_floor.max():.1e} °/m: "
                    "a floor, on which the lowest point is luck. At 1 mm the error is "
                    f"{_mm['error']:.1e} °/m, second-order truncation: {_mm['error'] / _floor.max():.0f} times "
                    f"the top of the floor, yet only {_mm['error'] / abs(_exact):.0e} relative. At 1e-10 m "
                    f"it is {_tiny['error']:.1e} °/m: the round-off side of M01's V. The floor is low "
                    "because Newton's last step squares an error that was already near 1e-12."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s05", 5))


@app.cell
def _(alt, base, corner, learn, mo, pl):
    _along = pl.DataFrame({
        "travel": base["travel"],
        "ift": [r["toe"] / 1000 for r in corner["sens"]["along"]],
        "swept": [v / 1000 for v in corner["sens"]["swept"]],
    })
    _gap = max(abs(r["toe"] - v) for r, v in zip(corner["sens"]["along"], corner["sens"]["swept"]))
    _lines = _along.with_columns(pl.lit("implicit function, one LU a frame").alias("method"))
    _dots = _along.gather_every(5).with_columns(pl.lit("re-solved sweeps, h = 0.1 mm").alias("method"))
    _chart = alt.Chart(_lines).mark_line().encode(
        x=alt.X("travel:Q", title="wheel-centre travel (mm)"),
        y=alt.Y("ift:Q", title="d toe / d tri height (° per mm)"),
        color=alt.Color("method:N"),
    ) + alt.Chart(_dots).mark_point(filled=True).encode(x="travel:Q", y="swept:Q", color="method:N")
    mo.vstack(
        [
            mo.md(r"""
            ## 6. Sensitivity by the implicit-function theorem
            """),
            learn.setting(
                r"Given a solved frame, $r(q_k, g_0, \theta_k) = 0$ with $J_q$ nonsingular, find "
                r"$dq/dg_j$ and $dy/dg_j$ for each geometry number $g_j$ in $\mathcal{H}$ and each output "
                r"$y \in \{\gamma, \tau\}$, from the identity $r(q(g), g, \theta_k) = 0$ near $g_0$.",
                ("k", "\\{0, \\dots, 80\\}", "frame index of the design sweep"),
                ("q_k", "\\mathbb{R}^{21}", "solved pose at frame $k$"),
                ("g", "\\mathbb{R}^{67}", "geometry numbers, near the design values $g_0$ (m)"),
                ("\\mathcal{H}", "8 \\times 3 \\text{ numbers}", "coordinates of `lcaf`, `lcar`, `ucaf`, `ucar`, `lbj`, `ubj`, `tri`, `tro`"),
                ("J_q", "\\mathbb{R}^{21 \\times 21}", "$\\partial r / \\partial q$ at $(q_k, g_0)$"),
                ("J_g", "\\mathbb{R}^{21 \\times 67}", "$\\partial r / \\partial g$ at $(q_k, g_0)$; one column per number"),
                ("y", "\\mathbb{R}^{21} \\to \\mathbb{R}", "an output of the pose: camber $\\gamma$ or toe $\\tau$ (degrees)"),
                ("dy/dg_j", "\\mathbb{R}", "sensitivity (degrees per m; tables show degrees per mm)"),
                connects=(
                    r"Because the residual vanishes identically along the solution manifold "
                    r"$r(q(g), g, \theta_k) = 0$ near $g_0$, differentiating with respect to $g$ "
                    r"yields the linear system $J_q\,(dq/dg) = -J_g$ at each solved frame "
                    r"$(q_k, g_0)$. Factorising the square $21 \times 21$ pose Jacobian $J_q$ once "
                    r"per frame gives every pose sensitivity $dq/dg_j \in \mathbb{R}^{21}$ for "
                    r"$g_j \in \mathcal{H}$ by back-substitution against the corresponding column "
                    r"of $J_g \in \mathbb{R}^{21 \times 67}$, without re-solving Newton. Applying "
                    r"the chain rule $\nabla_q y \cdot (dq/dg_j)$ then turns each pose sensitivity "
                    r"into the output sensitivity $dy/dg_j$ for camber $\gamma$ or toe $\tau$."
                ),
                notes={
                    r"$\mathcal{H}$ — the 24 hardpoint coordinates": (
                        r"The $x, y, z$ coordinates (indices `0, 1, 2`, in metres) of the 8 named "
                        r"suspension hardpoints (`lcaf`, `lcar`, `ucaf`, `ucar`, `lbj`, `ubj`, "
                        r"`tri`, `tro`). They form a 24-entry subset of the 67-entry geometry "
                        r"vector $g$."
                    ),
                    r"$J_q$ — pose Jacobian (reused across all $g_j$)": (
                        r"The square $21 \times 21$ matrix $\partial r / \partial q$ evaluated at "
                        r"$(q_k, g_0, \theta_k)$, the same Jacobian Newton forms at the converged "
                        r"pose. The implicit-function theorem requires $J_q$ to be nonsingular so "
                        r"that $q(g)$ is locally unique and smooth."
                    ),
                    r"$J_g$ — geometry Jacobian": (
                        r"The $21 \times 67$ matrix $\partial r / \partial g$ at "
                        r"$(q_k, g_0, \theta_k)$, where column $j$ measures how the 21 residual "
                        r"rows change when geometry number $g_j$ is nudged at fixed pose $q_k$. "
                        r"Forming a column calls `Problem.evaluate` directly and needs no Newton "
                        r"solve."
                    ),
                    r"$y$ and $dy/dg_j$ — output sensitivity and units": (
                        r"$y$ maps a pose $q \in \mathbb{R}^{21}$ to camber $\gamma$ or toe "
                        r"$\tau$ in degrees. Differentiating with respect to $g_j$ (in metres) "
                        r"gives $dy/dg_j$ in degrees per metre; dividing by 1000 converts it to "
                        r"degrees per millimetre for the ranking tables."
                    ),
                },
            ),
            mo.md(r"""
            Central differences cost two re-solved sweeps per geometry number. There is a cheaper
            route. At every frame the rows vanish for every geometry near the design:
            $r(q(g), g) = 0$. Differentiate with respect to $g$:

            $$
            J_q \frac{dq}{dg} + J_g = 0
            \quad\Rightarrow\quad
            \frac{dq}{dg} = -J_q^{-1} J_g,
            \qquad
            \frac{dy}{dg} = \nabla_q y \cdot \frac{dq}{dg}.
            $$

            $J_q$ is the Jacobian Newton already uses at the solved pose. $J_g$, the rows'
            derivative with respect to one geometry number, needs no solve at all: here it is a
            central difference of `Problem.evaluate` in $g$. Factorise $J_q$ once per frame (LU,
            M03) and every geometry number is one back-substitution. The output's gradient enters
            only along the direction $dq/dg$, so one directional difference of `compute` finishes
            it. The theorem needs $J_q$ square and nonsingular, which §3's smallest singular value
            confirms over the travel.

            The chart is $d(\text{toe})/d(\text{tri height})$ at every frame, from one LU each,
            against central differences of two whole re-solved sweeps.
            """),
            learn.style(_chart),
            mo.md(
                f"Largest gap over the 81 frames: {_gap:.1e} °/m, against values up to "
                f"{max(abs(r['toe']) for r in corner['sens']['along']):.1f} °/m. The derivative is zero "
                "at design (toe is zero there for every geometry) and grows almost linearly with travel: "
                "`tri` mainly sets the slope of the bump-steer curve."
            ),
        ]
    )


@app.cell
def _(learn, mo):
    lcar_q = learn.Question(
        prompt="The same machinery gives every hardpoint at once. `lcar` is the lower arm's rear inner "
        "pivot. Raise it by 1 mm: camber at full bump changes by",
        options={
            "about as much as raising the front pivot lcaf": (
                "That is what the hardware does: two pivots set the hinge line. This model's hinge line "
                "is `lcaf` plus the direction `axes.lca-axis`, so `lcar` is never read."
            ),
            "exactly nothing": (
                "No row contains `lcar`, so its column of $J_g$ is exactly zero. In this example the "
                "hinge direction is a separate number in `axes`, and `lcar` is only a label."
            ),
            "about half as much as raising lcaf, since the arm tilts about lcaf": (
                "A real arm would tilt about the front pivot, but this model never reads `lcar`: its "
                "column of $J_g$ is exactly zero."
            ),
        },
        answer="exactly nothing",
        revisit="s05 §6",
    )
    lcar_pred = learn.predict(lcar_q)
    sort_pick = mo.ui.dropdown(["toe", "camber"], value="toe", label="rank by")
    mo.vstack([lcar_pred, sort_pick])
    return lcar_pred, lcar_q, sort_pick


@app.cell
def _(corner, lcar_pred, lcar_q, learn, mo, pl, sort_pick):
    _rank = pl.DataFrame([
        {"number": name.removeprefix("point."), "camber (°/mm)": v["camber"] / 1000,
         "toe (°/mm)": v["toe"] / 1000, "largest entry of J_g column": v["column"]}
        for name, v in corner["sens"]["ranking"].items()
    ])
    _key = f"{sort_pick.value} (°/mm)"
    _sorted = _rank.sort(pl.col(_key).abs(), descending=True).with_columns(
        pl.col("camber (°/mm)", "toe (°/mm)", "largest entry of J_g column").map_elements(
            lambda v: f"{v:.3g}", return_dtype=pl.String
        )
    )
    _zero = _rank.filter(pl.col("largest entry of J_g column") == 0.0)["number"].to_list()
    learn.reveal(
        lcar_q,
        lcar_pred.value,
        mo.vstack(
            [
                mo.ui.table(_sorted.to_dicts(), selection=None, page_size=24),
                mo.md(
                    f"Exactly zero columns: {', '.join(_zero)}. The rear pivots are labels in this "
                    "example: `axes.lca-axis` and `axes.uca-axis` carry the hinge directions (the file's "
                    "comment says they were computed from `lcaf` to `lcar`). Move a rear pivot in "
                    "`geometry.yaml` and nothing happens; move the axis. Of the numbers that are read, "
                    "the tie-rod heights (`tri.2`, `tro.2`) dominate toe, as bump-steer folklore says; "
                    "the heights of the inner pivots and ball joints (`ucaf.2`, `ubj.2`, `lcaf.2`, `lbj.2`) dominate camber. 24 numbers "
                    "cost 24 back-substitutions on one LU here; by differences they would cost 48 sweeps."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s05", 6))


@app.cell
def _(arm_counts, corner, learn, mo, road_counts):
    _keys = ["moving bodies", "unknowns", "joint rows", "driver rows", "norm rows"]
    _total = {m: c["joint rows"] + c["driver rows"] + c["norm rows"] for m, c in (("arm", arm_counts), ("road", road_counts))}
    _table = "\n".join(f"| {k} | {arm_counts[k]} | {road_counts[k]} |" for k in _keys)
    _head = mo.md("""
    ## 7. Ride height: same mechanism, different input
    """)
    _setting = learn.setting(
        r"Given two models of one corner, $M_{\text{arm}}$ driven by the arm angle $\theta$ and "
        r"$M_{\text{road}}$ driven by the road height $\zeta$, compare their problems (unknowns, rows, "
        r"input) and their outputs as functions of wheel-centre travel $s$.",
        ("\\theta", "[-0.10,\\ 0.10]", "lower-arm angle, the arm model's drive (rad)"),
        ("\\zeta", "[-0.042,\\ 0.042]", "road height, the road model's drive (m)"),
        ("q_{\\text{arm}},\\ q_{\\text{road}}", "\\mathbb{R}^{n}", "pose unknowns, $n = 7 \\times$ moving bodies"),
        ("r", "\\mathbb{R}^{n} \\times \\mathbb{R} \\to \\mathbb{R}^{m}", "each model's rows (m, rad, 1)"),
        ("s", "\\mathbb{R}", "wheel-centre travel relative to the chassis (mm)"),
        ("c", "\\mathbb{R}^3", "contact point; its definition depends on the model (m)"),
        ("r_t", "\\mathbb{R}_{>0}", "tyre radius: `scalars.tyre-radius` or `joints.contact.gap` (m)"),
        ("\\gamma,\\ \\tau,\\ \\Delta t,\\ C", "\\mathbb{R}", "camber, toe (degrees), track change (mm), roll centre (m)"),
        connects=(
            r"Both $M_{\text{arm}}$ and $M_{\text{road}}$ represent the same suspension linkage, "
            r"but they differ in their moving bodies and driving input: $M_{\text{arm}}$ drives "
            r"the lower-arm angle $\theta \in [-0.10, 0.10]$ rad on 3 moving bodies, whereas "
            r"$M_{\text{road}}$ adds a moving road body driven in vertical height "
            r"$\zeta \in [-0.042, 0.042]$ m while a plane-gap row holds the wheel centre a tyre "
            r"radius $r_t$ above it. Each model solves a square system $r(q, \text{drive}) = 0$ "
            r"for its pose vector ($q_{\text{arm}}$ or $q_{\text{road}}$), from which wheel-centre "
            r"travel $s$ and the outputs $\gamma, \tau, \Delta t, C$ are read. Comparing those "
            r"outputs on the common axis $s$ separates what depends only on the mechanism's pose "
            r"from what depends on each model's definition of the contact point $c$."
        ),
        notes={
            r"$\theta$ versus $\zeta$ — two different drives": (
                r"$\theta$ is the lower-arm hinge angle in radians (`lca-drive`), whereas $\zeta$ "
                r"is the vertical height of the road body in metres. Evenly spaced grids in "
                r"$\theta$ and in $\zeta$ sample different points along the travel, so outputs "
                r"are compared against wheel-centre travel $s$."
            ),
            r"$q_{\text{arm}}$ and $q_{\text{road}}$ — different state sizes": (
                r"Each moving body contributes 7 pose unknowns (position in m and unit "
                r"quaternion). $M_{\text{arm}}$ has 3 moving bodies ($n = 21$), while "
                r"$M_{\text{road}}$ adds the road as a 4th moving body ($n = 28$) together with "
                r"its locked degrees of freedom and quaternion norm."
            ),
            r"$r$ — square residual of each model": (
                r"Maps $\mathbb{R}^n \times \mathbb{R} \to \mathbb{R}^m$ with $m = n$ in both "
                r"models (21 rows for $M_{\text{arm}}$, 28 for $M_{\text{road}}$), combining "
                r"locked joint rows (m or dimensionless), 1 driver row (rad or m), and 1 "
                r"quaternion norm per moving body (dimensionless)."
            ),
            r"$c$ and $r_t$ — contact point and tyre radius": (
                r"The tyre radius $r_t$ (m) enters as `scalars.tyre-radius` in $M_{\text{arm}}$ "
                r"and as `joints.contact.gap` in $M_{\text{road}}$. In $M_{\text{arm}}$ the "
                r"contact point $c$ is derived from the rim geometry in `outputs.py`, whereas in "
                r"$M_{\text{road}}$ it is read on the road plane."
            ),
            r"$\gamma$, $\tau$, $\Delta t$, $C$ — outputs on a common axis": (
                r"Camber $\gamma$ and toe $\tau$ (degrees) are read from the axle direction alone; "
                r"track change $\Delta t$ (mm) and roll centre $C$ (m, or height in mm above "
                r"ground) also use the contact point $c$. Plotting against $s$ (mm) puts both "
                r"models on the same horizontal coordinate."
            ),
        },
    )
    _body = mo.md(rf"""
    The `ride-height` example holds the car still and moves the road. The chassis is the fixed
    body, the road is a fourth moving body on a vertical slide, and one `plane-gap` row keeps the
    wheel centre a tyre radius above it (`problem-mapping.md` §8). The study drives the road's
    height in metres instead of the arm's angle in radians. Counted from each model's resolved
    joints (locked components, one driver, one quaternion norm per moving body):

    | | `double-wishbone` | `ride-height` |
    |---|---|---|
    {_table}
    | total rows | {_total['arm']} | {_total['road']} |
    | driven joint and unit | `{arm_counts['driver']}`, {arm_counts['unit']} | `{road_counts['driver']}`, {road_counts['unit']} |

    The arm model's count matches its compiled problem ({corner['n']} unknowns, {corner['rows']}
    rows). Both are square with one degree of freedom, so both are Newton problems. What else
    changes: the frames are evenly spaced in road height rather than arm angle; the contact point
    is now solved on the road; and the closed-form agreement panel is gone, because
    `_attach_analytic` only compares rigid, angle-driven models.
    """)
    mo.vstack([_head, _setting, _body])


@app.cell
def _(arm_payload, learn, mo, otkd_sweep, road_payload):
    ride_q = learn.Question(
        prompt="Plot camber against wheel-centre travel for both models, from the book's two payloads. "
        "How far apart are the curves?",
        options={
            "within the payloads' rounding, about 1e-4 degrees": (
                "One mechanism: a road-driven pose, re-solved with the arm angle it implies, is the "
                "arm-driven pose (otkd tests this to $10^{-9}$). Camber depends only on the pose."
            ),
            "about 0.1 degrees, because the road model includes the tyre": (
                "The tyre enters only through the contact point. Camber is a function of the axle "
                "direction, and the axle's pose is the same at the same wheel height."
            ),
            "they differ near the ends, where one grid is even in angle and the other in height": (
                "The grids differ, but both sample the same curve; interpolating one onto the other's "
                "travel leaves only rounding."
            ),
        },
        answer="within the payloads' rounding, about 1e-4 degrees",
        revisit="s05 §7",
    )
    ride_pred = learn.predict(ride_q)
    ride_pick = mo.ui.dropdown(["camber", "toe", "track", "rc height"], value="camber", label="output")
    _agree = arm_payload.get("agreement", {}).get("max_abs_diff")
    mo.vstack(
        [
            mo.md(
                f"The arm payload carries `agreement.max_abs_diff` = {_agree}; the road payload's "
                f"`agreement` is {'null' if road_payload.get('agreement') is None else 'present'}."
            ),
            learn.source(otkd_sweep._attach_analytic),
            ride_pred,
            ride_pick,
        ]
    )
    return ride_pick, ride_pred, ride_q


@app.cell
def _(alt, arm_book, corner, learn, mo, np, otkd_outputs, payload_rows, pl, ride_pick, ride_pred, ride_q, road_payload, tyre_radius):
    _road = payload_rows(road_payload, corner["z0"])
    _ground = {"arm": arm_book["contact_z"][len(arm_book) // 2], "road": _road["contact_z"][len(_road) // 2]}
    _col = {"camber": "camber", "toe": "toe", "track": "track", "rc height": "rc_z"}[ride_pick.value]

    def _series(frame, name, label):
        values = (frame[_col] - _ground[name]) * 1000 if ride_pick.value == "rc height" else frame[_col]
        return pl.DataFrame({"travel": frame["travel"], "value": values, "model": label})

    _chart = alt.Chart(_series(arm_book, "arm", "arm-driven")).mark_line().encode(
        x=alt.X("travel:Q", title="wheel-centre travel (mm)"),
        y=alt.Y("value:Q", title=ride_pick.value, scale=alt.Scale(zero=False)), color="model:N",
    ) + alt.Chart(_series(_road.gather_every(4), "road", "road-driven")).mark_point(filled=True).encode(
        x="travel:Q", y="value:Q", color="model:N"
    )
    _at = {c: np.interp(_road["travel"], arm_book["travel"], arm_book[c]) for c in ("camber", "toe", "track", "rc_z")}
    _gap = {c: float(np.max(np.abs(_at[c] - _road[c].to_numpy()))) for c in _at}
    _sin = -1000 * tyre_radius * np.sin(np.radians(_road["camber"].to_numpy()))
    _rsin = float(np.max(np.abs((_at["track"] - _road["track"].to_numpy()) - _sin)))
    learn.reveal(
        ride_q,
        ride_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md(rf"""
                Largest gap at equal travel (the arm curve interpolated onto the road frames): camber
                {_gap['camber']:.1e}°, toe {_gap['toe']:.1e}°, but track {_gap['track']:.2f} mm and roll
                centre {1000 * _gap['rc_z']:.2f} mm. Camber and toe read only the axle's pose, and the
                pose is the same. Track and roll centre read the **contact point**, and the two models
                define it differently. The arm model takes the lowest point of a rim of radius
                $r_t$ = {tyre_radius} m in the wheel plane. The road model takes the foot of the axle
                midpoint on the road plane. With the wheel cambered by $\gamma$ these differ sideways
                by $-r_t\sin\gamma$: subtracting it leaves {_rsin:.1e} mm. So "the same mechanism" is
                exactly true of the poses, and not of every output: an output is a pose plus a
                definition, and the definition came with the model.
                """),
                learn.source(otkd_outputs._contact, note="Two contact points: the road branch, then the rim branch."),
            ]
        ),
    )


@app.cell
def _(arm_book, learn, mo):
    _d, _b = arm_book.row(0, named=True), arm_book.row(-1, named=True)
    practice_a = {"td": round(_d["toe"], 4), "tb": round(_b["toe"], 4), "zd": round(_d["travel"], 1), "zb": round(_b["travel"], 1)}
    faded_a = learn.numeric(
        f"**Practice A (steps partly filled).** In the book's payload, toe is {practice_a['td']}° at "
        f"{practice_a['zd']} mm of travel and {practice_a['tb']}° at +{practice_a['zb']} mm. The average "
        "bump steer is $(\\text{toe}_b - \\text{toe}_d)/(z_b - z_d)$ = ? degrees per mm. "
        "Enter it in **degrees per 10 mm**.",
        step=0.0001,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return faded_a, practice_a


@app.cell
def _(faded_a, learn, practice_a):
    _p = practice_a
    _slope = 10 * (_p["tb"] - _p["td"]) / (_p["zb"] - _p["zd"])
    learn.check(
        faded_a.value,
        answer=_slope,
        tolerance=0.002,
        worked=f"$({_p['tb']} - {_p['td']}) / ({_p['zb']} - ({_p['zd']})) \\times 10$ = {_slope:.4f}° per "
        "10 mm: toe-out in bump, about 0.15° every centimetre.",
    )


@app.cell
def _(design, learn, mo):
    practice_b = {"xc": round(design["contact_x"], 4), "zc": round(design["contact_z"], 4),
                  "xi": round(design["ic_x"], 4), "zi": round(design["ic_z"], 4)}
    faded_b = learn.numeric(
        f"**Practice B (with a hint).** At design the contact point is "
        f"({practice_b['xc']}, {practice_b['zc']}) m and the instant centre is "
        f"({practice_b['xi']}, {practice_b['zi']}) m, in front-view $(x, z)$. Enter the roll centre's "
        "height **above the contact point**, in mm.",
        step=0.01,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "The roll centre is on the line from the contact point through the instant centre, at $x = 0$.",
                "Parametrise $z = z_c + t(z_i - z_c)$ with $t = (0 - x_c)/(x_i - x_c)$; the answer is $z - z_c$.",
            ),
        ]
    )
    return faded_b, practice_b


@app.cell
def _(faded_b, learn, practice_b):
    _p = practice_b
    _t = (0 - _p["xc"]) / (_p["xi"] - _p["xc"])
    _h = 1000 * _t * (_p["zi"] - _p["zc"])
    learn.check(
        faded_b.value,
        answer=_h,
        tolerance=0.1,
        worked=f"$t = -{_p['xc']} / ({_p['xi']} - {_p['xc']})$ = {_t:.4f}, so the height is "
        f"{_t:.4f} × ({_p['zi']} − {_p['zc']}) m = {_h:.2f} mm. The roll centre is close to the "
        "ground because the instant centre is low and far away.",
    )


@app.cell
def _(bump, corner, learn):
    practice_c = {"slope": round(corner["sens"]["ranking"]["point.tri.2"]["toe"] / 1000, 4), "toe": round(bump["toe"], 4)}
    faded_c = learn.numeric(
        f"**Practice C (on your own).** At full bump the toe is {practice_c['toe']}° and its "
        f"derivative with respect to the height of `tri` is {practice_c['slope']} ° per mm. To first "
        "order, how far (mm, signed) should `tri` move to make the toe at full bump zero?",
        step=0.01,
    )
    faded_c
    return faded_c, practice_c


@app.cell
def _(corner, faded_c, learn, practice_c):
    _p = practice_c
    _fix = corner["sens"]["fix"]
    learn.check(
        faded_c.value,
        answer=-_p["toe"] / _p["slope"],
        tolerance=0.1,
        worked=f"One Newton step in the design space: $\\Delta = -{_p['toe']}/{_p['slope']}$ = "
        f"{-_p['toe'] / _p['slope']:.2f} mm. Re-solving the sweep with `tri` moved by "
        f"{1000 * corner['sens']['fix_shift']:.2f} mm gives toe {_fix[-1]['toe']:.4f}° at full bump and "
        f"{_fix[0]['toe']:.4f}° at full droop: one linear step nearly removes the bump steer over the "
        "whole travel, because the derivative curve of §6 is nearly linear in travel.",
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="You need camber's sensitivity to 24 hardpoint coordinates at all 81 frames, and the "
            "solver gives you its Jacobian. Which method, and why?",
            options={
                "Central differences of re-solved sweeps, h near 1e-6 m": (
                    "Accurate (§5) but 48 sweeps. Right when the solver is a black box; here it is not."
                ),
                "The implicit-function theorem: one LU of J_q per frame, one back-solve per coordinate": (
                    "M03's factorise-once, solve-many. Newton already formed $J_q$; $J_g$ needs no solve."
                ),
                "Monte Carlo over random hardpoint perturbations": (
                    "M07 estimates a spread under uncertainty, not each derivative; it would need "
                    "thousands of sweeps to give what one LU gives."
                ),
            },
            answer="The implicit-function theorem: one LU of J_q per frame, one back-solve per coordinate",
            revisit="s05 §6",
        ),
        learn.Question(
            prompt="Each hardpoint is built to within ±0.5 mm, independently. You want the spread of "
            "camber at full bump. Which method, and why?",
            options={
                "Propagate with the gradient, then confirm with a modest Monte Carlo": (
                    "§5 showed the response is linear to $10^{-7}$ over a millimetre, so "
                    "$\\operatorname{Var} y \\approx \\sum k_i^2 \\sigma_i^2$ (M07) is nearly exact; a "
                    "few hundred re-solves check it."
                ),
                "Newton on the hardpoints until camber is zero": (
                    "That is design (Practice C), not tolerance analysis. The question asks for a "
                    "spread over random builds."
                ),
                "Sweep every hardpoint from -0.5 to +0.5 mm one at a time": (
                    "One-at-a-time sweeps give the sensitivities, not the spread of their sum; you "
                    "still need M07's variance sum or sampling."
                ),
            },
            answer="Propagate with the gradient, then confirm with a modest Monte Carlo",
            revisit="m07 §6",
        ),
        learn.Question(
            prompt="A sweep past the travel stops converging, and the smallest singular value of J "
            "falls towards zero on the way. Which method, and why?",
            options={
                "Smaller steps in the arm angle": (
                    "Past a fold there is no solution at larger angle to step to; smaller steps only "
                    "approach the fold more slowly."
                ),
                "Least squares instead of Newton": (
                    "M03/S03's tool for redundant rows. Here the rows are consistent but the path in "
                    "the arm angle turns back; least squares would return the nearest misfit."
                ),
                "Arc-length continuation: parametrise by distance along the solution path": (
                    "The path is smooth through the fold; only the arm angle is a bad parameter there. "
                    "Arc length stays monotone, so the bordered system stays nonsingular."
                ),
            },
            answer="Arc-length continuation: parametrise by distance along the solution path",
            revisit="s05 §3",
        ),
        learn.Question(
            prompt="You must find the height of `tri` that makes toe at full bump exactly zero, to "
            "1e-6 degrees. Which method, and why?",
            options={
                "Newton or secant on one scalar, using the implicit-function derivative": (
                    "M02 in one unknown: one linear step got within about 0.001° (Practice C); a second "
                    "converges quadratically."
                ),
                "Bisection on the height between -20 and 0 mm": (
                    "It works (M02) but needs about twenty re-solved sweeps for $10^{-6}$; the "
                    "derivative is free, so Newton needs two or three."
                ),
                "Read it off the 5 mm slider curves by eye": (
                    "A chart gives about 0.01° at best; the target is $10^{-6}$."
                ),
            },
            answer="Newton or secant on one scalar, using the implicit-function derivative",
            revisit="m02",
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
    final = learn.quiz(learn.bank.questions("s05"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo, practice_a, practice_b, practice_c):
    _a = 10 * (practice_a["tb"] - practice_a["td"]) / (practice_a["zb"] - practice_a["zd"])
    _t = (0 - practice_b["xc"]) / (practice_b["xi"] - practice_b["xc"])
    _b = 1000 * _t * (practice_b["zi"] - practice_b["zc"])
    _c = -practice_c["toe"] / practice_c["slope"]
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s05"), final.value),
            learn.takeaways(
                [
                    "A sweep is natural-parameter continuation: each frame seeded from the last, an "
                    "order-1 predictor that keeps Newton in its basin for a few iterations a frame.",
                    "`branch_changed` measures how far a body moved from its seed, not which assembly it "
                    "is on; refine or continue back before believing it.",
                    "Camber, toe, track, instant and roll centre are geometry read off a pose; track and "
                    "roll centre also depend on how the model defines the contact point.",
                    "Differentiate a re-solved output with a central step near 1e-6 m, or better with "
                    "$dq/dg = -J_q^{-1}J_g$: one LU per frame for every geometry number.",
                    "Driving the road instead of the arm changes the problem's size and input, not the "
                    "poses.",
                ]
            ),
            learn.connection(
                "Pick one curve you have relied on that came from a sweep (a camber curve, a load "
                "case, a parameter study). How would you know that every frame was on the same branch, "
                "and what would its derivative with respect to one input have cost you?"
            ),
            learn.answers(
                {
                    "Practice A": f"{_a:.4f}° per 10 mm.",
                    "Practice B": f"{_b:.2f} mm above the contact point.",
                    "Practice C": f"{_c:.2f} mm (lower `tri`).",
                    "Mixed practice": "implicit-function derivative; gradient propagation checked by Monte "
                    "Carlo; arc-length continuation; Newton on one scalar.",
                }
            ),
            learn.derivations(learn.bank.derived("s05")),
        ]
    )


if __name__ == "__main__":
    app.run()
