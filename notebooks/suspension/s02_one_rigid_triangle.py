import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import altair as alt
    import marimo as mo
    import numpy as np
    import polars as pl
    from open_textbook import otkd
    from open_textbook.otkd.analysis import analytic
    from open_textbook.otkd.analysis.outputs import compute, make_reference
    from open_textbook.otkd.errors import SolverError
    from open_textbook.otkd.solvers.newton import newton
    from open_textbook.otkd.solvers.system import System
    from scipy.optimize import brentq

    import learn

    return (
        SolverError,
        System,
        alt,
        analytic,
        brentq,
        compute,
        learn,
        make_reference,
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
            # S02 — One rigid triangle

            The book's first suspension model looks at the corner from in front of the car: two
            arms and an upright, each one rigid body, joined by pins. It has one degree of
            freedom, and solving it means intersecting two circles. Two circles meet twice, so the
            model has two answers at every wheel position, and only one of them is a car. This
            notebook solves it three ways (closed form, Newton, continuation), reads camber, camber
            gain and the instant centre off the pose, and then steps up to otkd's three-dimensional
            `double-wishbone` model to see what the front view costs.

            Book pages: *1.2 One rigid triangle* (Walkthrough) and *Why two circles meet twice*
            (Deeper) in `books/maths-applied`. Design: `solvers/otkd/docs/problem-mapping.md`
            §4, §6, §7 and §8.
            """),
            learn.question(
                "Fix the lower arm's angle. Where is the wheel, how much does its camber change "
                "over ±40 mm of travel, and how do you know the solver handed you the car rather "
                "than the other assembly of the same parts?"
            ),
            learn.objectives(
                [
                    "count the front view's freedom and write its two rows as circles",
                    "derive the closed form, and say when the circles stop meeting",
                    "explain why Newton's basins for this system are half-planes bounded by the line BC",
                    "say why seeding each frame from the last keeps the physical branch, and what a fixed seed does",
                    "compute camber, camber gain and the instant centre from a pose, with the right sign",
                    "read otkd's damped Newton history on the 3D corner and measure its order",
                ],
                before="M01 (order from successive errors), M02 (Newton, basins, multiple roots, "
                "damping), M08 §1 (the corner as a square system).",
            ),
        ]
    )


@app.cell
def _(learn):
    camber_q = learn.Question(
        prompt="Try first: the wheel rises 40 mm from rest (bump). With $x$ outboard and camber "
        "positive when the top of the wheel leans outboard, the camber of this corner",
        options={
            "turns with the lower arm, by about 5°": (
                "The upright is not fixed to the lower arm: it hangs between two ball joints and "
                "turns only by the mismatch between the two arms' arcs."
            ),
            "barely changes: under 0.1°": (
                "That holds for equal parallel arms, where the upright translates without turning. "
                "Here the arms differ in length and slope, so it turns."
            ),
            "falls by about 1°: the top leans further in": (
                "The upper arm is the shorter one and slopes up outboard, so as both rise its ball "
                "joint swings inboard relative to the lower one: the top of the upright tips in."
            ),
            "rises by about 1°: the top leans out": (
                "The size is right and the direction is not. It is what you get by *adding* the "
                "upright's anticlockwise turn to camber; with $x$ outboard that turn tips the top in."
            ),
        },
        answer="falls by about 1°: the top leans further in",
        revisit="s02 §5",
    )
    camber_pred = learn.predict(camber_q)
    camber_pred
    return camber_pred, camber_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s02"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s02"), warm.value)


@app.cell
def _(learn, np, otkd):
    corner_path = learn.corner.example("double-wishbone")
    _model = otkd.load(corner_path)
    P = {k: np.array(v, dtype=float) for k, v in _model.geometry.points.items()}
    TYRE = float(_model.geometry.scalars["tyre-radius"])

    def cut(a, b):
        t = -a[1] / (b[1] - a[1])
        return np.array([a[0] + t * (b[0] - a[0]), a[2] + t * (b[2] - a[2])])

    def cross2(a, b):
        return float(a[0] * b[1] - a[1] * b[0])

    A, B = cut(P["lcaf"], P["lcar"]), cut(P["ucaf"], P["ucar"])
    C0, D0, W0 = (P[k][[0, 2]] for k in ("lbj", "ubj", "wc"))
    RA, RB, L = (float(np.linalg.norm(v)) for v in (C0 - A, D0 - B, D0 - C0))
    SIDE = np.sign(cross2(D0 - B, C0 - B))
    U0 = (D0 - C0) / L
    LW = np.array([float((W0 - C0) @ U0), cross2(U0, W0 - C0)])
    GROUND = float(W0[1] - TYRE)
    return A, B, C0, D0, GROUND, L, LW, P, RA, RB, SIDE, TYRE, U0, W0, corner_path, cross2


@app.cell
def _(A, B, C0, L, LW, RA, RB, SIDE, TYRE, U0, W0, brentq, cross2, np):
    def lower(t):
        a = np.arctan2(C0[1] - A[1], C0[0] - A[0]) + t
        return A + RA * np.array([np.cos(a), np.sin(a)])

    def assemblies(c):
        d = float(np.linalg.norm(c - B))
        if not abs(RB - L) <= d <= RB + L:
            return None
        u = (c - B) / d
        along = (RB**2 - L**2 + d**2) / (2 * d)
        across = np.sqrt(max(RB**2 - along**2, 0.0))
        n = np.array([-u[1], u[0]])
        p, q = B + along * u + across * n, B + along * u - across * n
        return (p, q) if np.sign(cross2(p - B, c - B)) == SIDE else (q, p)

    def meet(p1, p2, q1, q2):
        d1, d2 = p2 - p1, q2 - q1
        return p1 + d1 * cross2(q1 - p1, d2) / cross2(d1, d2)

    def angle(v):
        return float(np.degrees(np.arctan2(v[1], v[0])))

    def pose(t, d=None):
        c = lower(t)
        d = assemblies(c)[0] if d is None else d
        u = (d - c) / np.linalg.norm(d - c)
        w = c + LW[0] * u + LW[1] * np.array([-u[1], u[0]])
        ic = meet(A, c, B, d)
        patch = np.array([w[0], w[1] - TYRE])
        rc = patch[1] + (ic[1] - patch[1]) * (0 - patch[0]) / (ic[0] - patch[0])
        return {"C": c, "D": d, "W": w, "ic": ic, "rc": float(rc), "track": float(patch[0] - W0[0]),
                "camber": angle(U0) - angle(u), "travel": float(1000 * (w[1] - W0[1]))}

    def theta_for(travel):
        return brentq(lambda t: pose(t)["travel"] - travel, -0.5, 0.5, xtol=1e-15)

    return assemblies, lower, pose, theta_for


@app.cell
def _(A, B, L, RB, TYRE, np, pose):
    def drawing(t, d=None, tag="design assembly"):
        p = pose(t, d)
        turn = np.radians(-p["camber"])
        up = np.array([-np.sin(turn), np.cos(turn)])
        parts = {
            "lower arm": [A, p["C"]], "upper arm": [B, p["D"]],
            "upright": [p["C"], p["D"], p["W"], p["C"]], "wheel": [p["W"] - TYRE * up, p["W"] + TYRE * up],
        }
        return [
            {"x": float(v[0]), "z": float(v[1]), "part": f"{tag}: {k}", "order": i, "assembly": tag}
            for k, vs in parts.items() for i, v in enumerate(vs)
        ]

    def circle_rows(p, c):
        return np.array([np.sum((p - B) ** 2) - RB**2, np.sum((p - c) ** 2) - L**2])

    def newton2(start, c, steps=12):
        path = [np.array(start, dtype=float)]
        for _ in range(steps):
            p = path[-1]
            jac = 2 * np.array([p - B, p - c])
            if abs(np.linalg.det(jac)) < 1e-14:
                break
            path.append(p - np.linalg.solve(jac, circle_rows(p, c)))
        return path

    def basins(c, xs, zs, steps=40):
        px, pz = np.meshgrid(xs, zs)
        for _ in range(steps):
            r1 = (px - B[0]) ** 2 + (pz - B[1]) ** 2 - RB**2
            r2 = (px - c[0]) ** 2 + (pz - c[1]) ** 2 - L**2
            a, b, e, f = 2 * (px - B[0]), 2 * (pz - B[1]), 2 * (px - c[0]), 2 * (pz - c[1])
            with np.errstate(all="ignore"):
                det = a * f - b * e
                px, pz = px - (f * r1 - b * r2) / det, pz - (a * r2 - e * r1) / det
        return px, pz

    return basins, circle_rows, drawing, newton2


@app.cell
def _(GROUND, alt, learn, pl):
    def linkage_chart(rows, extra=None, width=440, height=385):
        frame = pl.DataFrame(rows)
        x = alt.X("x:Q", scale=alt.Scale(domain=[0.2, 1.0], clamp=True), title="x, outboard (m)")
        z = alt.Y("z:Q", scale=alt.Scale(domain=[0.0, 0.7], clamp=True), title="z, up (m)")
        lines = alt.Chart(frame).mark_line(point=True, clip=True).encode(
            x=x, y=z, detail="part:N", order="order:Q",
            color=alt.Color("assembly:N", scale=alt.Scale(range=[learn.charts.SERIES[0], learn.charts.MUTED])),
        )
        ground = alt.Chart(pl.DataFrame({"z": [GROUND]})).mark_rule(strokeDash=[2, 3]).encode(y="z:Q")
        chart = lines + ground if extra is None else lines + ground + extra
        return learn.style(chart, width=width, height=height)

    return (linkage_chart,)


@app.cell
def _(A, B, C0, D0, L, RA, RB, W0, learn, mo):
    arm = mo.ui.slider(-6.0, 6.0, value=0.0, step=0.1, label="lower-arm rotation θ (degrees)")
    mo.vstack(
        [
            mo.md("""
            ## 1. The front view: a four-bar with one freedom
            """),
            learn.setting(
                r"Given the design points $p_k \in \mathbb{R}^3$, $k \in K$, and a lower-arm rotation "
                r"$\theta \in (-\pi, \pi]$, find the mobility $M$ of the planar linkage of the body set "
                r"$\mathcal{B}$ joined by the pin set $\mathcal{P}$, and the pose $(C, D, W) \in (\mathbb{R}^2)^3$ "
                r"of the upright at $\theta$.",
                (r"x,\ z", r"\mathbb{R}", r"front-view coordinates: $x$ lateral, positive outboard; $z$ up; m"),
                (r"K", r"\text{set}", r"otkd's point names: lcaf, lcar, ucaf, ucar, lbj, ubj, wc"),
                (r"p_k", r"\mathbb{R}^3", r"design point $k$ from `geometry.yaml`, $(x, y, z)$ with $y$ forward; m"),
                (r"A,\ B", r"\mathbb{R}^2", r"lower and upper arm axes cut with the plane $y = 0$; m"),
                (r"C,\ D,\ W", r"\mathbb{R}^2", r"lower ball joint, upper ball joint, wheel centre (unknowns once $\theta$ is set); m"),
                (r"C_0,\ D_0,\ W_0", r"\mathbb{R}^2", r"their design positions (data); m"),
                (r"R_A,\ R_B,\ L", r"\mathbb{R}_{>0}", r"lengths of $AC$, $BD$ and $CD$: lower arm, upper arm, upright; m"),
                (r"\theta", r"(-\pi, \pi]", r"rotation of the lower arm about $A$ from design, anticlockwise; rad (slider in degrees)"),
                (r"\mathcal{B}", r"\text{set}", r"bodies: ground, lower arm, upper arm, upright; $\#\mathcal{B} = 4$"),
                (r"\mathcal{P}", r"\text{set}", r"pins at $A$, $B$, $C$, $D$; each removes $c_i = 2$ of a planar body's three freedoms"),
                (r"M", r"\mathbb{Z}", r"mobility, $3(\#\mathcal{B} - 1) - \sum_{i \in \mathcal{P}} c_i$"),
                (r"s", r"\mathbb{R}", r"wheel travel, the rise of $W$ from $W_0$; mm"),
                connects=(
                    r"Projecting the 3D design points $p_k$ ($k \in K$, in metres) onto the front-view plane "
                    r"$(x, z)$ gives the fixed chassis pivots $A, B$ (where each wishbone hinge axis meets "
                    r"$y = 0$) and the rest positions $C_0, D_0, W_0$, which in turn fix the rigid link lengths "
                    r"$R_A, R_B, L$. "
                    r"Counting the four planar bodies $\mathcal{B}$ and four pin joints $\mathcal{P}$ yields "
                    r"the mobility $M$, confirming how many inputs are needed to pose the linkage. "
                    r"Specifying the lower-arm angle $\theta \in (-\pi, \pi]$ (rad) then determines the unknown "
                    r"upright pose $(C, D, W)$ in metres and the resulting wheel travel $s$ in millimetres."
                ),
                notes={
                    r"$p_k$ versus $(A, B, C_0, D_0, W_0)$ — from 3D geometry to the front view": (
                        r"Each $p_k \in \mathbb{R}^3$ comes from `geometry.yaml` with $x$ outboard, $y$ forward "
                        r"and $z$ up. The ball joints and wheel centre drop $y$ to give $C_0, D_0, W_0 \in "
                        r"\mathbb{R}^2$, whereas each chassis pivot $A$ or $B$ is the intersection of the line "
                        r"through its front and rear pivots with the plane $y = 0$."
                    ),
                    r"$R_A, R_B, L$ — the three invariant link lengths": (
                        r"Computed at design as $\lVert C_0 - A \rVert$, $\lVert D_0 - B \rVert$ and "
                        r"$\lVert D_0 - C_0 \rVert$ in metres, these three positive lengths remain fixed as the "
                        r"linkage moves. Because the upright triangle $CDW$ is rigid, once $C$ and $D$ are found, "
                        r"$W$ follows from its fixed coordinates relative to segment $CD$."
                    ),
                    r"$\theta$ — input angle and unit mismatch with the slider": (
                        r"In the equations $\theta \in (-\pi, \pi]$ is measured in radians, anticlockwise from the "
                        r"lower arm's design orientation about $A$. The interactive slider displays degrees for "
                        r"readability and converts to radians before evaluating the pose."
                    ),
                    r"$\mathcal{B}$, $\mathcal{P}$ and $M$ — planar Grübler count": (
                        r"Each of the $\#\mathcal{B} - 1$ moving planar bodies starts with three freedoms (two "
                        r"translations and one rotation), and each pin in $\mathcal{P}$ locks $c_i = 2$ relative "
                        r"translations. Thus $M = 3(\#\mathcal{B} - 1) - \sum_{i \in \mathcal{P}} c_i$ gives the "
                        r"linkage's planar mobility count."
                    ),
                    r"$s$ — wheel travel in millimetres": (
                        r"$s = 1000\,(W_z - W_{0,z})$ is the vertical rise of the wheel centre from rest, in "
                        r"millimetres, so positive $s$ is bump and negative $s$ is droop. Note the unit change "
                        r"from metres for all point coordinates to millimetres for $s$."
                    ),
                },
            ),
            mo.md(rf"""
            Look at the corner from in front of the car, $x$ outboard and $z$ up. Each wishbone
            turns about the line through its two chassis pivots. That line runs nearly fore–aft,
            so the front view sees it as a point: cut each axis with the plane $y = 0$ and the
            lower arm pivots about $A = ({A[0]:.3f}, {A[1]:.3f})$, the upper about
            $B = ({B[0]:.3f}, {B[1]:.3f})$ (metres, from otkd's `geometry.yaml`). The ball joints
            $C = ({C0[0]:.2f}, {C0[1]:.2f})$ and $D = ({D0[0]:.2f}, {D0[1]:.2f})$ and the wheel
            centre $W = ({W0[0]:.2f}, {W0[1]:.2f})$ are points of one rigid upright: the triangle
            of the title.

            Four bodies (ground, two arms, upright), four pins, each pin removing two of a planar
            body's three freedoms:

            $$
            3\,(4 - 1) - 4 \times 2 = 1 .
            $$

            One freedom. Set the lower arm's angle $\theta$ and the rest follows, up to a choice
            §2 makes explicit. Three lengths carry the whole model: $R_A = |AC|$ = {RA:.4f} m,
            $R_B = |BD|$ = {RB:.4f} m and the upright's $L = |CD|$ = {L:.4f} m.
            """),
            arm,
        ]
    )
    return (arm,)


@app.cell
def _(arm, drawing, linkage_chart, mo, np, pose):
    _t = np.radians(arm.value)
    _p = pose(_t)
    mo.vstack(
        [
            linkage_chart(drawing(_t)),
            mo.md(
                f"θ = {arm.value:.1f}°: lower ball joint ({_p['C'][0]:.4f}, {_p['C'][1]:.4f}), upper "
                f"ball joint ({_p['D'][0]:.4f}, {_p['D'][1]:.4f}), wheel centre "
                f"({_p['W'][0]:.4f}, {_p['W'][1]:.4f}), wheel travel {_p['travel']:+.1f} mm. The dotted "
                "line is the ground, one tyre radius below the wheel centre at rest. A turn of about "
                "±5.4° covers the chapter's ±40 mm."
            ),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md("""
            ## 2. Two circles: a closed form, and two assemblies
            """),
            learn.setting(
                r"Given $\theta \in (-\pi, \pi]$, hence $C = C(\theta)$, and the data $B$, $R_B$, $L$, "
                r"find every $D \in \mathbb{R}^2$ with $\lVert D - B \rVert^2 = R_B^2$ and "
                r"$\lVert D - C \rVert^2 = L^2$, and the set $\Theta$ of $\theta$ for which one exists.",
                (r"\theta", r"(-\pi, \pi]", r"lower-arm rotation from design; rad (slider in degrees)"),
                (r"A,\ B", r"\mathbb{R}^2", r"the arms' pivots in the front view (data); m"),
                (r"R_A,\ R_B,\ L", r"\mathbb{R}_{>0}", r"lower arm, upper arm and upright lengths (data); m"),
                (r"\alpha", r"(-\pi, \pi]", r"direction of $AC$ at design; rad"),
                (r"C", r"(-\pi, \pi] \to \mathbb{R}^2", r"lower ball joint, $C(\theta) = A + R_A(\cos(\alpha + \theta), \sin(\alpha + \theta))$; m"),
                (r"D", r"\mathbb{R}^2", r"upper ball joint: the unknown; m"),
                (r"D_0", r"\mathbb{R}^2", r"the design upper ball joint, the assembly the car is built on; m"),
                (r"d", r"\mathbb{R}_{\ge 0}", r"distance from $B$ to $C$; m"),
                (r"u,\ n", r"S^1", r"unit vector from $B$ towards $C$, and $u$ turned anticlockwise by a right angle"),
                (r"a,\ h", r"\mathbb{R}", r"coordinates of $D$ in the frame $(B; u, n)$: $D = B + a\,u + h\,n$; m"),
                (r"\Theta", r"\subseteq (-\pi, \pi]", r"the rotations at which the mechanism assembles"),
                connects=(
                    r"Given the fixed pivots $A, B$, lengths $R_A, R_B, L$ and design angle $\alpha$, choosing "
                    r"$\theta \in (-\pi, \pi]$ places the lower ball joint directly at $C(\theta)$ on the circle "
                    r"of radius $R_A$ about $A$. "
                    r"That fixes the centre-to-centre distance $d = \lVert C(\theta) - B \rVert$ and defines the "
                    r"orthonormal frame $(B; u, n)$ aligned with the segment $BC$, in which any candidate upper "
                    r"ball joint is written as $D = B + a\,u + h\,n$. "
                    r"Substituting this form into the two circle equations $\lVert D - B \rVert^2 = R_B^2$ and "
                    r"$\lVert D - C \rVert^2 = L^2$ determines the coordinates $(a, h)$, identifies the feasible "
                    r"drive set $\Theta$ where real solutions exist, and uses $D_0$ to distinguish the physical "
                    r"car's assembly."
                ),
                notes={
                    r"$\alpha$ and $C(\theta)$ — explicit position of the lower ball joint": (
                        r"$\alpha = \operatorname{atan2}(C_{0,z} - A_z,\ C_{0,x} - A_x)$ is the fixed angle of "
                        r"$AC_0$ at design (rad), so rotating the lower arm by $\theta$ puts "
                        r"$C(\theta) = A + R_A(\cos(\alpha + \theta), \sin(\alpha + \theta))$ without any "
                        r"equation-solving. Once $\theta$ is chosen, $C$ acts as known data for finding $D$."
                    ),
                    r"$d$ and $(u, n)$ — the moving local frame on $BC$": (
                        r"$d = \lVert C - B \rVert \ge 0$ (m) is the distance between the two circle centres, "
                        r"$u = (C - B)/d \in S^1$ points along $BC$, and $n = (-u_z, u_x) \in S^1$ is $u$ rotated "
                        r"$90°$ anticlockwise. Both $u$ and $n$ are dimensionless unit vectors and rotate as "
                        r"$C(\theta)$ moves."
                    ),
                    r"$a$ and $h$ — local coordinates of $D$": (
                        r"Writing $D = B + a\,u + h\,n$ resolves the unknown $D \in \mathbb{R}^2$ into a "
                        r"component $a$ (m) along the line $BC$ from $B$ and a signed perpendicular offset $h$ (m) "
                        r"along $n$. Both $a$ and $h$ are signed real numbers, not necessarily positive."
                    ),
                    r"$D$ versus $D_0$ — unknown solution versus design reference": (
                        r"$D \in \mathbb{R}^2$ is the unknown upper ball joint at a general drive $\theta$, "
                        r"whereas $D_0$ is the known design position at $\theta = 0$. Comparing candidate "
                        r"solutions against $D_0$ identifies which assembly matches how the car is bolted "
                        r"together."
                    ),
                    r"$\Theta \subseteq (-\pi, \pi]$ — feasible drive set": (
                        r"$\Theta$ collects the angles $\theta$ for which the two circles intersect so that a "
                        r"real $D$ exists. Outside $\Theta$, the rigid links cannot close at that value of "
                        r"$\theta$."
                    ),
                },
            ),
            mo.md(r"""
            Fix $\theta$. The lower ball joint is then on a known circle about $A$, so $C$ is known.
            The upper ball joint is $R_B$ from $B$ (the upper arm is rigid) and $L$ from $C$ (the
            upright is rigid):

            $$
            |D - B|^2 = R_B^2, \qquad |D - C|^2 = L^2 .
            $$

            Two equations, two unknowns, two circles.
            """),
        ]
    )


@app.cell
def _(learn, mo):
    mirror_q = learn.Question(
        prompt="With $\\theta$ fixed, $C$ is known, and $D$ must satisfy $|D - B| = R_B$ and "
        "$|D - C| = L$. At rest the car's answer is $D = (0.68, 0.52)$. The other solution of the "
        "same two equations is",
        options={
            "the mirror image of D in the line BC": (
                "Each circle is symmetric about the line through its centre, so both are symmetric "
                "about $BC$, and so is the pair of points where they meet."
            ),
            "the point opposite D on the upper arm's circle": (
                "That point is $R_B$ from $B$ but nearly $2L$ from $C$: it satisfies the first "
                "equation only."
            ),
            "the mirror image of D in the vertical through C": (
                "A vertical line is a symmetry of neither circle unless both centres lie on it. "
                "The centres are $B$ and $C$, so the symmetry line is $BC$."
            ),
            "there is none: one input gives one pose": (
                "The equations do not know which way round the parts were bolted. Both "
                "intersections satisfy them exactly; picking one is a modelling decision."
            ),
        },
        answer="the mirror image of D in the line BC",
        revisit="s02 §2",
    )
    mirror_pred = learn.predict(mirror_q)
    fold = mo.ui.slider(-60.0, 60.0, value=0.0, step=0.5, label="lower-arm rotation θ (degrees)")
    mirror_pred
    return fold, mirror_pred, mirror_q


@app.cell
def _(B, L, RB, brentq, lower, np):
    _margin = lambda t: float(np.linalg.norm(lower(t) - B)) - (RB + L)
    droop_limit = brentq(_margin, -1.5, 0.0, xtol=1e-15)
    far_limit = brentq(_margin, -3.0, -1.5, xtol=1e-15)
    return droop_limit, far_limit


@app.cell
def _(
    B,
    D0,
    C0,
    L,
    RB,
    alt,
    assemblies,
    drawing,
    droop_limit,
    far_limit,
    fold,
    learn,
    linkage_chart,
    lower,
    mirror_pred,
    mirror_q,
    mo,
    np,
    pl,
):
    _t = np.radians(fold.value)
    _c = lower(_t)
    _pair = assemblies(_c)
    _d = float(np.linalg.norm(_c - B))
    _ring = np.linspace(0, 2 * np.pi, 121)
    _circles = pl.DataFrame(
        [{"x": float(cx + r * np.cos(a)), "z": float(cz + r * np.sin(a)), "circle": name, "i": i}
         for name, (cx, cz), r in (("about B", B, RB), ("about C", _c, L)) for i, a in enumerate(_ring)]
    )
    _extra = alt.Chart(_circles).mark_line(strokeDash=[4, 4], strokeWidth=1, clip=True).encode(
        x="x:Q", y="z:Q", detail="circle:N", order="i:Q", color=alt.value(learn.charts.MUTED)
    )
    if _pair is None:
        _rows = [{"x": float(B[0]), "z": float(B[1]), "part": "B", "order": 0, "assembly": "design assembly"}]
        _status = (f"**No assembly.** $d$ = {_d:.4f} m exceeds $R_B + L$ = {RB + L:.4f} m: the circles miss, "
                   "and an honest solver says so and stops.")
    else:
        _rows = drawing(_t) + drawing(_t, _pair[1], "other assembly")
        _status = (f"$d$ = {_d:.4f} m, inside [{abs(RB - L):.4f}, {RB + L:.4f}] m. Design assembly "
                   f"$D$ = ({_pair[0][0]:.4f}, {_pair[0][1]:.4f}); other ({_pair[1][0]:.4f}, {_pair[1][1]:.4f}).")
    _rest = assemblies(C0)
    learn.reveal(
        mirror_q,
        mirror_pred.value,
        mo.vstack(
            [
                mo.md(rf"""
                **The closed form.** Put the origin at $B$, let $u$ be the unit vector towards $C$,
                $n$ the unit normal to it, and $d = |C - B|$. Write $D = B + a\,u + h\,n$. The two
                equations become $a^2 + h^2 = R_B^2$ and $(a - d)^2 + h^2 = L^2$. Subtracting them
                removes $h^2$ and leaves a *linear* equation for $a$:

                $$
                a = \frac{{R_B^2 - L^2 + d^2}}{{2d}}, \qquad h = \pm\sqrt{{R_B^2 - a^2}} .
                $$

                The $\pm$ is the two assemblies, mirror images in $BC$. At rest they are
                ({_rest[0][0]:.3f}, {_rest[0][1]:.3f}) and ({_rest[1][0]:.3f}, {_rest[1][1]:.3f}):
                the second has the upright folded down and inboard, almost onto the lower arm. Both satisfy
                the rows exactly; the book's car is built on the first (design $D$ =
                ({D0[0]:.2f}, {D0[1]:.2f})).

                $h$ is real only while $|R_B - L| \le d \le R_B + L$. For this corner $d$ reaches
                $R_B + L$ in droop at $\theta$ = {np.degrees(droop_limit):.2f}°: the upper arm and the
                upright fall into line (a **toggle**), the two assemblies merge, and beyond it the
                circles miss. In bump they keep meeting until $\theta$ =
                {np.degrees(far_limit) + 360:.1f}°, far past any wheel travel. Move $\theta$ past the
                droop limit.
                """),
                fold,
                linkage_chart(_rows, _extra),
                mo.md(_status),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.figure("nb-s02-fourbar", height="500px")


@app.cell
def _(analytic, learn, mo):
    mo.vstack(
        [
            learn.source(
                analytic._solve,
                note="otkd's closed-form cross-check meets the same kind of equation in 3D, "
                "$A\\cos\\varphi + B\\sin\\varphi = C$: two candidates, and it keeps the one nearer the "
                "previous angle (continuation, §4). Compare its clip of `ratio` with the condition "
                "$|R_B - L| \\le d \\le R_B + L$ above.",
            ),
            learn.breaks(learn.bank.breaks("s02", 2)),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md("""
            ## 3. Newton on the same two equations: where do the basins go?
            """),
            learn.setting(
                r"Given $C = C(0)$ and the data $B$, $R_B$, $L$, and a start $D^{(0)} \in \mathbb{R}^2$, "
                r"find the limit of the Newton iterates $D^{(k+1)} = D^{(k)} - J(D^{(k)})^{-1} r(D^{(k)})$, "
                r"$k \in \mathbb{N}$, and the basin $\mathcal{A}_0 \subseteq \mathbb{R}^2$ of starts whose "
                r"iterates converge to $D_0$.",
                (r"B,\ C", r"\mathbb{R}^2", r"upper arm pivot, and the lower ball joint at rest (data); m"),
                (r"R_B,\ L", r"\mathbb{R}_{>0}", r"upper arm and upright lengths (data); m"),
                (r"r", r"\mathbb{R}^2 \to \mathbb{R}^2", r"the rows, $(\lVert D - B \rVert^2 - R_B^2,\ \lVert D - C \rVert^2 - L^2)$; m²"),
                (r"f_1,\ f_2", r"\mathbb{R}^2 \to \mathbb{R}", r"the two components of $r$; m²"),
                (r"J", r"\mathbb{R}^2 \to \mathbb{R}^{2 \times 2}", r"Jacobian of $r$; m"),
                (r"\Delta", r"\mathbb{R}^2", r"Newton step, the solution of $J\,\Delta = -r$; m"),
                (r"D^{(k)}", r"\mathbb{R}^2", r"iterate $k$; $D^{(0)}$ is the start (two sliders); m"),
                (r"D_0,\ D_1", r"\mathbb{R}^2", r"the two roots: the design assembly and the other one; m"),
                (r"\mathcal{A}_0,\ \mathcal{A}_1", r"\subseteq \mathbb{R}^2", r"basins: starts whose iterates reach $D_0$, $D_1$"),
                (r"a,\ h", r"\mathbb{R}", r"coordinates of $D$ in the frame $(B; u, n)$ of §2, $u$ along $BC$; $a_*$, $h_*$ at a root; m"),
                (r"\theta_t", r"(-\pi, 0)", r"the droop toggle, where $d = R_B + L$ (§2); rad"),
                (r"e_k", r"\mathbb{R}_{\ge 0}", r"error $\lVert D^{(k)} - D^* \rVert$ against the root reached; m"),
                connects=(
                    r"With $C = C(0)$ and the link lengths $R_B, L$ fixed, the two squared-distance constraints "
                    r"form the residual map $r(D) = (f_1(D), f_2(D)) \in \mathbb{R}^2$ (in $\text{m}^2$) with "
                    r"$2 \times 2$ Jacobian $J(D)$ (in m). "
                    r"From a chosen start $D^{(0)}$, each Newton step solves $J(D^{(k)})\,\Delta = -r(D^{(k)})$ "
                    r"for $\Delta \in \mathbb{R}^2$ and updates $D^{(k+1)} = D^{(k)} + \Delta$, tracking "
                    r"convergence via the error $e_k = \lVert D^{(k)} - D^* \rVert$ and the local $(a, h)$ "
                    r"coordinates of §2. "
                    r"Partitioning $\mathbb{R}^2$ by which root $D_0$ or $D_1$ the sequence reaches defines the "
                    r"basins $\mathcal{A}_0$ and $\mathcal{A}_1$; at the droop toggle $\theta_t$, those two "
                    r"roots coincide."
                ),
                notes={
                    r"$r = (f_1, f_2)$ and $J$ — squared-length residual and its units": (
                        r"Both components $f_1(D) = \lVert D - B \rVert^2 - R_B^2$ and "
                        r"$f_2(D) = \lVert D - C \rVert^2 - L^2$ have units of $\text{m}^2$ rather than metres, "
                        r"because squaring avoids square roots and keeps $r$ polynomial. Differentiating with "
                        r"respect to $D$ (m) gives $J(D) \in \mathbb{R}^{2 \times 2}$ in metres, so the step "
                        r"$\Delta = -J^{-1} r$ returns to metres."
                    ),
                    r"$D^{(k)}$ versus $D_0, D_1$ — iterates versus roots": (
                        r"Parenthesised superscripts $D^{(k)}$ index Newton's iterate sequence starting at "
                        r"$D^{(0)}$, whereas subscripts $D_0$ and $D_1$ name the two exact roots (design assembly "
                        r"and other assembly) at rest. Do not confuse the start $D^{(0)}$ with the design root "
                        r"$D_0$."
                    ),
                    r"$\mathcal{A}_0$ and $\mathcal{A}_1$ — basins of attraction": (
                        r"$\mathcal{A}_0 \subseteq \mathbb{R}^2$ is the set of starts $D^{(0)}$ whose Newton "
                        r"iterates converge to $D_0$, and $\mathcal{A}_1$ is the set converging to $D_1$. Starts "
                        r"that do not converge to either root belong to neither basin."
                    ),
                    r"$(a, h)$ and $(a_*, h_*)$ — coordinates in the $BC$ frame": (
                        r"As in §2, any iterate $D^{(k)}$ can be written as $B + a\,u + h\,n$ along and "
                        r"perpendicular to $BC$, with $(a_*, h_*)$ denoting the coordinates of a root. Expressing "
                        r"Newton's update in $(a, h)$ makes its behaviour transparent."
                    ),
                    r"$\theta_t$ and $e_k$ — toggle angle and iterate error": (
                        r"$\theta_t \in (-\pi, 0)$ is the droop angle from §2 where $d = R_B + L$ and the two "
                        r"assemblies merge into one double root. $e_k = \lVert D^{(k)} - D^* \rVert \ge 0$ (m) "
                        r"measures distance to the converged root $D^*$ at step $k$, used to compare the "
                        r"convergence rate at rest against the rate at $\theta_t$."
                    ),
                },
            ),
            mo.md(r"""
            otkd does not look for closed forms; it applies Newton (M02 §2) to whatever rows a
            model has. Here the rows and their Jacobian are

            $$
            r(D) = \begin{bmatrix} |D - B|^2 - R_B^2 \\ |D - C|^2 - L^2 \end{bmatrix},
            \qquad
            J = 2 \begin{bmatrix} (D - B)^{\mathsf T} \\ (D - C)^{\mathsf T} \end{bmatrix},
            $$

            and each step solves $J\,\Delta = -r$. There are two roots, so every start belongs to
            the basin of one of them, or of neither (M02 §3).
            """),
        ]
    )


@app.cell
def _(learn, mo):
    basin_q = learn.Question(
        prompt="Newton starts from every point of the plane around the linkage at rest. The starts "
        "that converge to the design assembly form",
        options={
            "a fractal patchwork, as for x cubed minus x in M02 §3": (
                "That is Newton in general. Here one combination of the rows, $f_1 - f_2$, is "
                "exactly linear, and that removes the fractal."
            ),
            "a disc around the design root; outside it Newton wanders off": (
                "The local theorem only promises *some* neighbourhood. For two circles the basin "
                "is unbounded: every start on the right side converges."
            ),
            "a half-plane: every start on the design side of the line BC": (
                "After one step Newton sits on the chord line, and the coordinate across $BC$ "
                "never changes sign. The boundary is $BC$ itself, where $J$ is singular."
            ),
        },
        answer="a half-plane: every start on the design side of the line BC",
        revisit="s02 §3",
    )
    basin_pred = learn.predict(basin_q)
    start_x = mo.ui.slider(0.0, 1.2, value=0.2, step=0.02, label="start x (m)")
    start_z = mo.ui.slider(-0.3, 0.9, value=0.2, step=0.02, label="start z (m)")
    basin_pred
    return basin_pred, basin_q, start_x, start_z


@app.cell
def _(B, C0, SIDE, assemblies, basins, cross2, np):
    _xs, _zs = np.linspace(0.0, 1.2, 61), np.linspace(-0.3, 0.9, 61)
    _px, _pz = basins(C0, _xs, _zs)
    _design, _other = assemblies(C0)
    _gx, _gz = np.meshgrid(_xs, _zs)
    _to_design = np.hypot(_px - _design[0], _pz - _design[1]) < 1e-9
    _to_other = np.hypot(_px - _other[0], _pz - _other[1]) < 1e-9
    basin_grid = {
        "x": _gx.ravel(), "z": _gz.ravel(),
        "lands on": np.where(_to_design, "design", np.where(_to_other, "other", "neither")).ravel(),
    }
    _side = np.array([np.sign(cross2(np.array([x, z]) - B, C0 - B)) for x, z in zip(_gx.ravel(), _gz.ravel())])
    _decided = (_side != 0) & (basin_grid["lands on"] != "neither")
    basin_misfits = int(np.sum(_decided & ((basin_grid["lands on"] == "design") != (_side == SIDE))))
    basin_count = int(np.sum(_decided))
    return basin_count, basin_grid, basin_misfits


@app.cell
def _(
    B,
    C0,
    alt,
    assemblies,
    basin_count,
    basin_grid,
    basin_misfits,
    basin_pred,
    basin_q,
    circle_rows,
    learn,
    mo,
    newton2,
    np,
    pl,
    start_x,
    start_z,
):
    _path = newton2([start_x.value, start_z.value], C0, 40)
    _end = _path[-1]
    _design, _other = assemblies(C0)
    _which = "design" if np.linalg.norm(_end - _design) < 1e-9 else ("other" if np.linalg.norm(_end - _other) < 1e-9 else "neither")
    _cells = alt.Chart(pl.DataFrame(basin_grid)).mark_square(size=34, opacity=0.55).encode(
        x=alt.X("x:Q", title="start x (m)", scale=alt.Scale(domain=[0.0, 1.2])),
        y=alt.Y("z:Q", title="start z (m)", scale=alt.Scale(domain=[-0.3, 0.9])),
        color=alt.Color("lands on:N", scale=alt.Scale(domain=["design", "other", "neither"],
                                                     range=[learn.charts.SERIES[0], learn.charts.SERIES[1], learn.charts.MUTED])),
    )
    _line = pl.DataFrame({"x": [B[0] - 0.8 * (C0[0] - B[0]), C0[0] + 0.6 * (C0[0] - B[0])],
                          "z": [B[1] - 0.8 * (C0[1] - B[1]), C0[1] + 0.6 * (C0[1] - B[1])]})
    _bc = alt.Chart(_line).mark_line(color="black", strokeDash=[5, 3], clip=True).encode(x="x:Q", y="z:Q")
    _walk = pl.DataFrame({"x": [float(p[0]) for p in _path], "z": [float(p[1]) for p in _path], "k": list(range(len(_path)))})
    _steps = alt.Chart(_walk).mark_line(point=True, color="black", clip=True).encode(x="x:Q", y="z:Q", order="k:Q")
    _res = [float(np.max(np.abs(circle_rows(p, C0)))) for p in _path]
    _normal = np.array([-(C0 - B)[1], (C0 - B)[0]]) / np.linalg.norm(C0 - B)
    _h = [float((p - B) @ _normal) for p in _path]
    learn.reveal(
        basin_q,
        basin_pred.value,
        mo.vstack(
            [
                learn.style(_cells + _bc + _steps, width=420, height=420),
                mo.md(rf"""
                The dashed line is $BC$. Of the {basin_count} grid starts off it, **{basin_misfits}**
                converge to the root on the other side. From ({start_x.value:.2f}, {start_z.value:.2f})
                Newton reaches the **{_which}** assembly; the residual at the end is {_res[-1]:.1e}, and
                at either root it is at round-off, so the residual cannot say which one you have.

                **Why a half-plane.** $f_1 - f_2 = 2(C - B)\cdot D + \text{{const}}$ is linear in $D$,
                and Newton is exact on a linear equation, so after one step $f_1 = f_2$: $D$ sits on
                the chord line $a = a_*$ of §2. Its signed distance $h$ from $BC$ then updates as

                $$
                h_{{k+1}} = \frac{{h_k^2 + h_*^2 + \Delta a_k^2}}{{2 h_k}},
                $$

                whose numerator is positive: $h$ keeps its sign, and Newton never crosses $BC$.
                With $\Delta a = 0$ from the second step on, this is Heron's iteration for
                $h^2 = h_*^2$, M02 §2's $x^2 = 2$ example in disguise. The signed distance along
                this path: {", ".join(f"{h:+.3f}" for h in _h[:6])} m.
                """),
            ]
        ),
    )


@app.cell
def _(B, D0, L, RB, assemblies, droop_limit, lower, mo, newton2, np):
    _c = lower(droop_limit)
    _root = B + RB * (_c - B) / np.linalg.norm(_c - B)
    _errors = [float(np.linalg.norm(p - _root)) for p in newton2(_root + np.array([0.02, 0.03]), _c, 14)]
    _ratios = [b / a for a, b in zip(_errors, _errors[1:]) if a > 1e-7]
    _rest = [float(np.linalg.norm(p - assemblies(lower(0.0))[0])) for p in newton2(D0 + np.array([0.02, 0.03]), lower(0.0), 6)]
    mo.md(rf"""
    **At the toggle.** At $\theta$ = {np.degrees(droop_limit):.2f}° the two roots are one, the
    point where the circles touch, and $J$ is singular there because $D - B$ and $D - C$ are
    parallel. Started 36 mm away, Newton's error ratios $e_{{k+1}}/e_k$ are
    {", ".join(f"{r:.3f}" for r in _ratios[:8])}: linear, tending to 1/2, the double-root rate of
    M02 §4. At rest, from the same offset, the errors are
    {", ".join(f"{e:.1e}" for e in _rest[:5])}: quadratic. Near the toggle the two assemblies are
    close and the problem is ill-conditioned, whichever method solves it ($L$ = {L:.4f} m, $R_B$ =
    {RB:.4f} m, so the upright and upper arm are then one straight bar of {RB + L:.4f} m).
    """)


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s02", 3))


@app.cell
def _(B, C0, D0, learn, mo, np):
    _n = np.array([-(C0 - B)[1], (C0 - B)[0]]) / np.linalg.norm(C0 - B)
    rest_across = abs(float((D0 - B) @ _n))
    seed_z = mo.ui.slider(-0.05, 0.25, value=0.11, step=0.01, label="fixed seed height z_s (m), at x under the hub")
    mo.vstack(
        [
            mo.md("""
            ## 4. Following the branch along a sweep
            """),
            learn.setting(
                r"Given the travel grid $s_j$, $j \in \mathcal{J}$, the rotations $\theta_j = \theta(s_j)$ and a "
                r"seed rule $\sigma_j$, find $D_j$, the Newton limit of §3 for the rows at $\theta_j$ started "
                r"from $\sigma_j$, for (i) $\sigma_j = D_{j-1}$ with $\sigma_0 = D_0(\theta_0)$, and (ii) "
                r"$\sigma_j = S$ fixed; and the frames $j$ at which $D_j$ is not the design root $D_0(\theta_j)$.",
                (r"\mathcal{J}", r"\text{set}", r"frame indices $\{0, 1, \dots, 80\}$"),
                (r"s_j", r"[-40, 40]", r"wheel travel at frame $j$, 1 mm apart; mm"),
                (r"\theta", r"[-40, 40] \to (-\pi, \pi]", r"the rotation giving travel $s$ (Brent on a bracket); rad"),
                (r"D_0(\theta),\ D_1(\theta)", r"\mathbb{R}^2", r"design and other root at rotation $\theta$; m"),
                (r"\sigma_j", r"\mathbb{R}^2", r"the seed (start) of frame $j$; m"),
                (r"S", r"\mathbb{R}^2", r"the fixed seed $(x_W, z_s)$, $x_W$ the design wheel centre's $x$; m"),
                (r"z_s", r"[-0.05, 0.25]", r"the fixed seed's height (slider); m"),
                (r"D_j", r"\mathbb{R}^2", r"the answer at frame $j$; m"),
                (r"h_0", r"\mathbb{R}_{\ge 0}", r"distance of $D_0$ from the line $BC$ at rest; m"),
                (r"\delta", r"\mathbb{R}_{>0}", r"otkd's branch-change threshold on a body's position, 0.05 m (problem-mapping §7)"),
                connects=(
                    r"The travel grid $s_j$ ($j \in \mathcal{J}$, in mm) is mapped by $\theta(s)$ into a "
                    r"sequence of lower-arm angles $\theta_j$ (rad), each defining a two-circle problem with "
                    r"roots $D_0(\theta_j)$ and $D_1(\theta_j)$. "
                    r"At every frame $j$, Newton runs from a seed $\sigma_j \in \mathbb{R}^2$ — either the "
                    r"previous answer $D_{j-1}$ (continuation) or the fixed guess $S = (x_W, z_s)$ — and "
                    r"converges to $D_j \in \{D_0(\theta_j), D_1(\theta_j)\}$. "
                    r"Comparing successive poses against `otkd`'s jump threshold $\delta = 0.05\text{ m}$ and "
                    r"comparing step motion against the rest clearance $h_0$ from the line $BC$ reveals whether "
                    r"the sweep stayed on $D_0(\theta_j)$ or jumped to $D_1(\theta_j)$."
                ),
                notes={
                    r"$s_j$ and $\theta(s)$ — inverting wheel travel to lower-arm angle": (
                        r"The 81 grid points $s_j \in [-40, 40]$ are spaced 1 mm apart in wheel travel, not in "
                        r"angle. For each $s_j$, the map $\theta(s)$ uses Brent's bracketing root finder to solve "
                        r"for the rotation $\theta_j$ (rad) that produces that exact vertical rise of $W$."
                    ),
                    r"$D_0(\theta), D_1(\theta)$ versus $D_j$ — true branches versus computed frame": (
                        r"$D_0(\theta)$ and $D_1(\theta)$ denote the exact design and folded roots as functions "
                        r"of $\theta$, whereas $D_j$ is the root Newton actually lands on at frame $j$. A frame "
                        r"has changed branch whenever $D_j = D_1(\theta_j)$ instead of $D_0(\theta_j)$."
                    ),
                    r"$\sigma_j$, $S$ and $z_s$ — continuation seed versus fixed seed": (
                        r"$\sigma_j \in \mathbb{R}^2$ is the starting guess handed to Newton at frame $j$: under "
                        r"continuation $\sigma_j = D_{j-1}$ (with $\sigma_0 = D_0(\theta_0)$), while the "
                        r"fixed-seed experiment sets $\sigma_j = S = (x_W, z_s)$ for every frame, varying only "
                        r"the height $z_s \in [-0.05, 0.25]$ m via the slider."
                    ),
                    r"$h_0$ — rest clearance from the basin boundary": (
                        r"$h_0 \ge 0$ (m) is the perpendicular distance of $D_0(0)$ from the line $BC$ at rest. As "
                        r"long as one continuation step moves $BC$ by much less than this clearance, $D_{j-1}$ "
                        r"remains on the design side of the next frame's $BC$."
                    ),
                    r"$\delta$ — branch-jump detection threshold": (
                        r"$\delta = 0.05\text{ m}$ is `otkd`'s guard threshold on how far a body's position may "
                        r"move from its seed in one frame; a jump larger than $\delta$ flags a likely branch "
                        r"switch even though the residual is at round-off."
                    ),
                },
            ),
            mo.md(rf"""
            A camber curve is a sweep: $\theta$ steps through the travel and every frame is solved.
            §3 says which root a frame lands on: the one on the same side of *that frame's* line
            $BC$ as the seed. Seed each frame from the previous answer, and the seed is on the
            right side unless $BC$ sweeps past it within one step. At rest $D$ is
            {rest_across:.3f} m from $BC$, so that needs a step far larger than any sweep takes:
            **continuity selects the branch**, with no rule about which side is the car.

            Seed every frame from one fixed guess instead (a constant `x0` passed to a solver in a
            loop), and each frame lands on whichever side of its own $BC$ the guess happens to be.
            The line $BC$ turns as $C$ moves, so somewhere in the sweep it may cross the guess.
            Move the fixed seed's height.
            """),
            seed_z,
        ]
    )
    return rest_across, seed_z


@app.cell
def _(W0, alt, assemblies, learn, lower, mo, newton2, np, pl, seed_z, theta_for):
    _travel = np.linspace(-40, 40, 81)
    _rows, _prev, _last, _flags = [], None, None, 0
    _seed = np.array([W0[0], seed_z.value])
    for _s in _travel:
        _c = lower(theta_for(_s))
        _design = assemblies(_c)[0]
        _cont = newton2(_design if _prev is None else _prev, _c)[-1]
        _fixed = newton2(_seed, _c)[-1]
        _flags += int(_last is not None and np.linalg.norm(_fixed - _last) > 0.05)
        _prev, _last = _cont, _fixed
        _rows += [{"travel (mm)": _s, "D_x (m)": float(_cont[0]), "seeding": "previous frame"},
                  {"travel (mm)": _s, "D_x (m)": float(_fixed[0]), "seeding": "fixed guess"}]
    _frame = pl.DataFrame(_rows)
    _other = int(_frame.filter(pl.col("seeding") == "fixed guess")["D_x (m)"].lt(0.5).sum())
    _chart = alt.Chart(_frame).mark_line(point=True).encode(
        x="travel (mm):Q", y=alt.Y("D_x (m):Q", title="upper ball joint x (m)"), color="seeding:N"
    )
    mo.vstack(
        [
            learn.style(_chart, height=240),
            mo.md(
                f"Seed ({W0[0]:.2f}, {seed_z.value:.2f}): **{_other} of 81** frames land on the other "
                "assembly, every one at residual round-off. otkd (problem-mapping §7) flags a frame "
                "whose pose moved more than 0.05 m from its seed, which under continuation is the "
                f"previous frame. The same test on the fixed-seed curve flags **{_flags}** frame(s): "
                "the jumps. Continuation stays on the design branch throughout."
            ),
        ]
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s02", 4))


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md("""
            ## 5. Camber, camber gain and the instant centre
            """),
            learn.setting(
                r"Given the design-branch pose $(C, D, W)(\theta(s))$ for $s \in [-40, 40]$ mm, find the "
                r"camber $\gamma(s)$, the camber gain $\gamma'(s)$, the instant centre $I(s)$, the roll-centre "
                r"height and the track change.",
                (r"s", r"[-40, 40]", r"wheel travel; mm"),
                (r"\theta(s)", r"(-\pi, \pi]", r"lower-arm rotation giving travel $s$; rad"),
                (r"A,\ B", r"\mathbb{R}^2", r"arm pivots (data); m"),
                (r"C,\ D,\ W", r"\mathbb{R}^2", r"lower and upper ball joint, wheel centre on the design branch; m"),
                (r"\phi,\ \phi_0", r"(-\pi, \pi]", r"direction of $CD$, anticlockwise from $+x$, now and at design; rad"),
                (r"\gamma", r"\mathbb{R}", r"camber, positive when the top of the wheel leans outboard; degrees"),
                (r"\gamma_0", r"\mathbb{R}", r"design camber, $-1.0°$ as the book declares (otkd's geometry: 0); degrees"),
                (r"\gamma'", r"\mathbb{R}", r"camber gain $d\gamma/ds$; rad/m or °/mm"),
                (r"I", r"\mathbb{R}^2", r"instant centre of the upright relative to the body; m"),
                (r"\omega", r"\mathbb{R}", r"the upright's angular rate about $I$, per unit of any time-like parameter"),
                (r"\ell", r"\mathbb{R}", r"horizontal lever $W_x - I_x$; m"),
                (r"R_t", r"\mathbb{R}_{>0}", r"tyre radius, `tyre-radius` in `geometry.yaml`; m"),
                (r"P", r"\mathbb{R}^2", r"contact patch, $W - (0, R_t)$; m"),
                (r"z_g", r"\mathbb{R}", r"ground height, $W_{0,z} - R_t$; m"),
                (r"z_{rc}", r"\mathbb{R}", r"roll centre: where the line $PI$ meets $x = 0$, quoted above the ground; mm"),
                (r"\Delta t", r"\mathbb{R}", r"track change, both sides, $2(P_x - W_{0,x})$; mm"),
                connects=(
                    r"At any wheel travel $s \in [-40, 40]\text{ mm}$, the design-branch pose "
                    r"$(C, D, W)(\theta(s))$ fixes the upright's orientation $\phi$ relative to $\phi_0$, "
                    r"giving camber $\gamma(s) = \gamma_0 - (\phi - \phi_0)$ in degrees. "
                    r"Intersecting the arm lines $AC$ and $BD$ gives the upright's instant centre "
                    r"$I(s) \in \mathbb{R}^2$, whose horizontal lever $\ell = W_x - I_x$ (m) links the upright's "
                    r"angular rate $\omega$ to the wheel's vertical rise and fixes the camber gain "
                    r"$\gamma'(s) = -1/\ell$ (rad/m, convertible to °/mm). "
                    r"Dropping one tyre radius $R_t$ below $W$ gives the contact patch $P$ and ground height "
                    r"$z_g$, from which the line $PI$ yields the roll-centre height $z_{rc}$ above ground and "
                    r"the lateral motion of $P$ yields the total track change $\Delta t$ (both in mm)."
                ),
                notes={
                    r"$\phi, \phi_0$ and $\gamma, \gamma_0$ — upright angle versus camber sign": (
                        r"$\phi \in (-\pi, \pi]$ (rad) is the direction of segment $CD$ measured anticlockwise "
                        r"from $+x$, with $\phi_0$ its design value. Camber $\gamma$ (degrees) is positive when "
                        r"the top of the wheel leans outboard ($+x$), so an anticlockwise turn "
                        r"$\phi - \phi_0 > 0$ tips the top inboard and enters with a minus sign: "
                        r"$\gamma = \gamma_0 - (\phi - \phi_0)$."
                    ),
                    r"$\gamma_0$ — design camber offset (book versus otkd)": (
                        r"The book declares a static camber $\gamma_0 = -1.0°$ (top leaning in at rest), whereas "
                        r"`otkd`'s illustrative geometry starts at $0°$. Because $\gamma_0$ is an additive "
                        r"constant, it shifts the camber curve vertically without changing camber change or "
                        r"camber gain $\gamma'$."
                    ),
                    r"$I$, $\omega$ and $\ell$ — instant centre and horizontal lever": (
                        r"$I \in \mathbb{R}^2$ (m) is the intersection of the lines $AC$ and $BD$, where the "
                        r"upright has momentarily zero velocity; $\omega$ is its instantaneous angular rate about "
                        r"$I$ with respect to any smooth parameter. The signed horizontal lever $\ell = W_x - I_x$ "
                        r"(m) links vertical wheel velocity $\omega\,\ell$ to upright rotation $\omega$, giving "
                        r"$\gamma' = d\gamma/ds = -1/\ell$ in rad/m (multiply by $180/(1000\pi)$ for °/mm)."
                    ),
                    r"$R_t$, $P$ and $z_g$ — contact patch and ground reference": (
                        r"With tyre radius $R_t > 0$ (m) from `geometry.yaml`, the contact patch is placed "
                        r"vertically below the wheel centre at $P = W - (0, R_t)$, and the fixed ground plane "
                        r"sits at $z_g = W_{0,z} - R_t$."
                    ),
                    r"$z_{rc}$ — roll-centre height above ground": (
                        r"The roll centre is where the line through $P$ and $I$ meets the car's centreline "
                        r"$x = 0$. Here $z_{rc}$ is quoted in millimetres measured above the ground height $z_g$, "
                        r"not above $z = 0$."
                    ),
                    r"$\Delta t$ — total track change (both sides)": (
                        r"For a symmetric axle, shifting one contact patch laterally by $P_x - W_{0,x}$ moves "
                        r"both tyres by twice that amount, so $\Delta t = 2(P_x - W_{0,x})$, converted from "
                        r"metres to millimetres."
                    ),
                },
            ),
            mo.md(r"""
    **Camber from the pose.** The wheel plane is fixed in the upright, so the wheel turns exactly
    as the upright does. Let $\phi$ be the direction of $CD$, measured anticlockwise from $+x$
    (so $x$ outboard, $z$ up). Camber $\gamma$ is positive when the top of the wheel leans
    outboard: otkd's convention (`analysis/outputs.py`, `camber = asin(−n_z)` from the axle
    vector), and the book's, whose design value $\gamma_0 = -1.0°$ is top-in. An anticlockwise
    turn carries the top of the upright towards $-x$, inboard, so

    $$
    \gamma = \gamma_0 - (\phi - \phi_0).
    $$

    **The instant centre.** The lower ball joint moves perpendicular to $AC$, the upper one
    perpendicular to $BD$. A point of the upright with zero velocity must lie on both lines, so
    the upright is momentarily turning about their intersection $I$ (Kennedy's theorem for the
    four-bar). If it turns at rate $\omega$, the wheel centre rises at $\omega\,\ell$ with
    $\ell = W_x - I_x$ the horizontal lever. Per metre $s$ of wheel travel, then,

    $$
    \frac{d\phi}{ds} = \frac{1}{\ell}, \qquad \frac{d\gamma}{ds} = -\frac{1}{\ell}\ \text{rad/m}.
    $$

    That is the **camber gain**, and the reason a far instant centre means a small one. The
    **roll centre** is where the line from the contact patch through $I$ crosses the centreline
    $x = 0$.
    """),
        ]
    )


@app.cell
def _(GROUND, alt, camber_pred, camber_q, learn, mo, np, pl, pose, theta_for):
    _rows = []
    for _s in (-40, -20, 0, 20, 40):
        _t = theta_for(_s)
        _p = pose(_t)
        _rows.append({
            "travel (mm)": _s, "arm turn (°)": f"{round(np.degrees(_t), 1) + 0.0:+.1f}",
            "camber γ (°)": f"{-1.0 + _p['camber']:+.2f}",
            "instant centre": f"{-_p['ic'][0]:.2f} m inboard, {_p['ic'][1] - GROUND:+.2f} m",
            "roll centre (mm)": f"{1000 * (_p['rc'] - GROUND):+.0f}",
            "track, both sides (mm)": f"{2000 * _p['track']:+.1f}",
        })
    _ends = [pose(theta_for(s))["camber"] for s in (-40, 0, 40)]
    _curve = pl.DataFrame([{"travel (mm)": float(s), "camber γ (°)": -1.0 + pose(theta_for(s))["camber"]} for s in np.linspace(-40, 40, 41)])
    _chart = alt.Chart(_curve).mark_line().encode(x="travel (mm):Q", y=alt.Y("camber γ (°):Q", scale=alt.Scale(zero=False)))
    _lever = pose(0.0)["W"][0] - pose(0.0)["ic"][0]
    learn.reveal(
        camber_q,
        camber_pred.value,
        mo.vstack(
            [
                learn.style(_chart, height=220),
                mo.ui.table(_rows, selection=None),
                mo.md(rf"""
                The front view with the book's $\gamma_0 = -1.0°$. Camber moves
                **{abs(_ends[2] - _ends[0]):.2f}°** over the 80 mm, an average of
                **{abs(_ends[2] - _ends[0]) / 80:.3f}° per mm**; the 40 mm of bump alone is worth
                **{abs(_ends[2] - _ends[1]):.2f}°**, a little more than half, because the curve bends.
                At rest the instant centre is {_lever:.2f} m from the hub. Those are the book's §1.2
                numbers; the instant-centre and roll-centre columns match its table, and the track
                column its "narrows by 9.2 mm in bump, widens a little in droop". The camber column
                is the book's too, digit for digit: camber falls in bump, as otkd's does in §6.
                """),
            ]
        ),
    )


@app.cell
def _(mo):
    travel = mo.ui.slider(-40, 40, value=0, step=1, label="wheel travel s (mm)")
    travel
    return (travel,)


@app.cell
def _(GROUND, mo, np, pose, theta_for, travel):
    _p = pose(theta_for(travel.value))
    _h = 0.5
    _up, _down = pose(theta_for(travel.value + _h)), pose(theta_for(travel.value - _h))
    _central = (_up["camber"] - _down["camber"]) / (2 * _h)
    _lever = _p["W"][0] - _p["ic"][0]
    _formula = -np.degrees(1 / _lever) / 1000
    mo.md(rf"""
    | at $s$ = {travel.value:+d} mm | value |
    |---|---|
    | camber $\gamma$ | {-1.0 + _p["camber"]:+.3f}° |
    | instant centre $I$ | ({_p["ic"][0]:.3f}, {_p["ic"][1]:.3f}) m, {_p["ic"][1] - GROUND:+.3f} m above the ground |
    | lever $\ell = W_x - I_x$ | {_lever:.4f} m |
    | gain, central difference ($h$ = 0.5 mm, M01 §3) | {_central:.6f} °/mm |
    | gain, $-1/\ell$ | {_formula:.6f} °/mm |
    | difference | {abs(_central - _formula):.1e} °/mm |

    Two routes, one number: the difference is the central difference's own $O(h^2)$ error.
    The instant centre lies between {abs(pose(theta_for(40))["ic"][0]):.2f} and
    {abs(pose(theta_for(-40))["ic"][0]):.2f} m inboard of the centreline over the travel, so it
    cannot be drawn to scale beside the wheel; a drawing that shows it there has stretched one
    axis, and every angle in it is wrong.
    """)


@app.cell
def _(learn, mo, pose, theta_for):
    _bump = pose(theta_for(40))["camber"]
    mo.vstack(
        [
            learn.watch_out(
                "Writing camber as $\\gamma = \\gamma_0 + (\\phi - \\phi_0)$: adding the upright's "
                "anticlockwise turn.",
                "With $x$ outboard and $z$ up, an anticlockwise turn tips the top of the upright "
                "towards $-x$, inboard, which is *negative* camber, so "
                "$\\gamma = \\gamma_0 - (\\phi - \\phi_0)$. Adding gives the right magnitudes with "
                f"the direction of change reversed: {-1.0 - _bump:+.2f}° at +40 mm instead of "
                f"{-1.0 + _bump:+.2f}°.",
                "compare with otkd, whose camber comes from the axle vector, `asin(−n_z)`, with "
                "its sign pinned by tests. In §6 its camber *falls* in bump, as this model's does.",
            ),
            learn.breaks(learn.bank.breaks("s02", 5)),
        ]
    )


@app.cell
def _(SolverError, System, compute, make_reference, newton, np, otkd):
    def frame(problem, drive):
        return System(problem, problem.numbers(), problem.theta_for({"lca-drive": drive}))

    def damped_history(system, q0):
        q, _, steps = newton(system, q0)
        rows = []
        for k, (qk, rk) in enumerate(steps):
            alpha = None
            if k + 1 < len(steps):
                full = np.linalg.solve(system.jacobian(qk), -rk)
                alpha = float(np.max(np.abs(steps[k + 1][0] - qk)) / np.max(np.abs(full)))
            rows.append({"residual": float(np.max(np.abs(rk))), "error": float(np.max(np.abs(qk - q))), "alpha": alpha})
        return q, rows

    def cold_start(problem, ref, drive):
        try:
            q, rows = damped_history(frame(problem, drive), problem.q0())
        except SolverError as error:
            return {"drive": drive, "failed": str(error).split(":")[0], "residual": error.residual}
        ubj = problem.world_points(q)["ubj"]
        return {"drive": drive, "rows": rows, "camber": compute(problem, q, ref).camber, "ubj": [float(v) for v in ubj]}

    def follow(problem, ref, drives):
        q, steps, cold, camber = problem.q0(), [], [], []
        for drive in drives:
            q, k, _ = newton(frame(problem, drive), q)
            steps.append(k)
            cold.append(newton(frame(problem, drive), problem.q0())[1])
            camber.append(compute(problem, q, ref).camber)
        return {"steps": steps, "cold": cold, "camber": camber}

    def reach(problem, step=0.01, stop=1.6):
        q, last, poses = problem.q0(), 0.0, {}
        for drive in np.arange(step, stop, step):
            try:
                q, _, _ = newton(frame(problem, float(drive)), q)
            except SolverError:
                break
            last = float(drive)
            poses[round(last, 2)] = [float(v) for v in problem.world_points(q)["ubj"]]
        return {"last": last, "ubj": poses}

    def corner_study(path, sweep, drives):
        report = otkd.check(otkd.load(path))
        problem = report.problem
        ref = make_reference(problem)
        counts = {"n": problem.n, "rows": len(report.rows), "rank": report.rank, "mobility": report.mobility}
        return counts | {
            "cold": [cold_start(problem, ref, d) for d in drives],
            "follow": follow(problem, ref, sweep),
            "reach": reach(problem),
        }

    return (corner_study,)


@app.cell
def _(corner_path, corner_study, mo, np, theta_for):
    sweep_travel = [float(s) for s in np.linspace(-40, 40, 21)]
    sweep_theta = tuple(round(theta_for(s), 12) for s in sweep_travel)
    drives = (round(theta_for(40), 12), 0.3, 0.6, 1.0, 1.5, -0.9)
    with mo.persistent_cache(name="s02_otkd"):
        kd = corner_study(corner_path, sweep_theta, drives)
    return drives, kd, sweep_theta, sweep_travel


@app.cell
def _(kd, learn, mo):
    mo.vstack(
        [
            mo.md("""
            ## 6. Three dimensions: the same idea, solved by otkd's damped Newton
            """),
            learn.setting(
                r"Given the `double-wishbone` model (geometry $g$) and a drive $\theta$, find "
                r"$q \in \mathbb{R}^n$ with $r(q; g, \theta) = 0$ by otkd's damped Newton from the design "
                r"pose $q^0$; record the iterates $q^k$, step factors $\alpha_k$ and observed orders $p_k$; and "
                r"compare the camber over $s \in [-40, 40]$ mm with the front view's.",
                (r"\mathcal{B}_m", r"\text{set}", r"moving bodies: lca, uca, up"),
                (r"n", r"\mathbb{N}", r"unknowns, $7\,\#\mathcal{B}_m$: per body a position (m) and a unit quaternion"),
                (r"q", r"\mathbb{R}^n", r"the pose of every moving body; $q^0$ the design pose, $q^*$ the final iterate"),
                (r"g", r"\mathbb{R}^{n_g}", r"geometry numbers: points, axes, the tie-rod length; m"),
                (r"\theta", r"\mathbb{R}", r"drive of `lca-drive`, the lower arm's rotation about its 3D hinge; rad"),
                (r"\mathcal{R}", r"\text{set}", r"rows: joint (hard), driver and quaternion-norm rows; $m = \#\mathcal{R}$"),
                (r"r", r"\mathbb{R}^n \to \mathbb{R}^m", r"the residual of the rows; m, rad or dimensionless by row"),
                (r"J", r"\mathbb{R}^n \to \mathbb{R}^{m \times n}", r"$\partial r / \partial q$, derived symbolically"),
                (r"\Delta q", r"\mathbb{R}^n", r"Newton step, $J\,\Delta q = -r$"),
                (r"\alpha_k", r"(0, 1]", r"accepted step factor, halved until $\lVert r \rVert_\infty$ falls"),
                (r"e_k", r"\mathbb{R}_{\ge 0}", r"error $\lVert q^k - q^* \rVert_\infty$, mixed units"),
                (r"p_k", r"\mathbb{R}", r"observed order $\log(e_{k+1}/e_k) / \log(e_k/e_{k-1})$"),
                (r"\gamma_{3D}", r"\mathbb{R}", r"otkd camber $\arcsin(-n_z)$ from the axle unit vector $n$, change from design; degrees"),
                (r"s", r"[-40, 40]", r"wheel travel, set through the front view's $\theta(s)$; mm"),
                connects=(
                    r"In `otkd`'s 3D `double-wishbone` model, the moving bodies $\mathcal{B}_m$ supply "
                    r"$n = 7\,\#\mathcal{B}_m$ pose unknowns $q \in \mathbb{R}^n$, and with geometry $g$ and "
                    r"drive $\theta$ fixed, the $m = \#\mathcal{R}$ equations form the residual map "
                    r"$r(q; g, \theta) \in \mathbb{R}^m$ with symbolic Jacobian $J(q) \in \mathbb{R}^{m \times n}$. "
                    r"Starting from the design pose $q^0$, damped Newton solves $J(q^k)\,\Delta q = -r(q^k)$, "
                    r"halves the step factor $\alpha_k \in (0, 1]$ until $\lVert r \rVert_\infty$ falls, and "
                    r"updates $q^{k+1} = q^k + \alpha_k \Delta q$ towards the final iterate $q^*$. "
                    r"Tracking the errors $e_k = \lVert q^k - q^* \rVert_\infty$ gives the empirical order "
                    r"$p_k$, while extracting the axle unit vector from $q^*$ at each front-view drive "
                    r"$\theta(s)$ yields $\gamma_{3D}$ to compare against the 2D model over "
                    r"$s \in [-40, 40]\text{ mm}$."
                ),
                notes={
                    r"$q$, $q^0$, $q^*$ and $n = 7\,\#\mathcal{B}_m$ — 3D pose vector": (
                        r"Each moving body in $\mathcal{B}_m$ (`lca`, `uca`, `up`) carries a 3D position (m) and "
                        r"a dimensionless four-component unit quaternion, giving $n$ mixed-unit unknowns in "
                        r"$q \in \mathbb{R}^n$. Superscripts $q^k$ denote Newton iterates from the design pose "
                        r"$q^0$ to the converged pose $q^*$."
                    ),
                    r"$\mathcal{R}$, $r$ and $J$ — residual rows and symbolic Jacobian": (
                        r"The row set $\mathcal{R}$ combines hard joint constraints, the `lca-drive` position "
                        r"driver and one quaternion-norm row per moving body, so $r(q; g, \theta) \in \mathbb{R}^m$ "
                        r"mixes metres, radians and dimensionless entries. $J = \partial r / \partial q \in "
                        r"\mathbb{R}^{m \times n}$ is differentiated symbolically from the topology and evaluated "
                        r"at each iterate $q^k$."
                    ),
                    r"$\Delta q$ and $\alpha_k \in (0, 1]$ — damped Newton step": (
                        r"$\Delta q$ is the full linearised Newton step solving $J\,\Delta q = -r$, and "
                        r"$\alpha_k \in \{1, \tfrac12, \tfrac14, \dots\}$ is the largest power-of-two factor for "
                        r"which $\lVert r(q^k + \alpha_k \Delta q) \rVert_\infty < \lVert r(q^k) \rVert_\infty$. "
                        r"A full step has $\alpha_k = 1$; values $\alpha_k < 1$ indicate backtracking when the "
                        r"full step overshoots."
                    ),
                    r"$e_k$ and $p_k$ — error norm and observed order": (
                        r"$e_k = \lVert q^k - q^* \rVert_\infty \ge 0$ takes the largest component difference "
                        r"across mixed units (metres and dimensionless quaternion entries) against the final "
                        r"iterate $q^*$. From three consecutive nonzero errors, "
                        r"$p_k = \log(e_{k+1}/e_k) / \log(e_k/e_{k-1})$ estimates the local order of convergence."
                    ),
                    r"$\gamma_{3D}$ — 3D camber change from design": (
                        r"Computed by `otkd` as $\arcsin(-n_z)$ (degrees) from the outboard axle unit vector $n$ "
                        r"of the converged 3D pose, with positive camber meaning top-out. Because `otkd`'s "
                        r"illustrative geometry starts at zero camber, $\gamma_{3D}$ is directly the camber "
                        r"change from design, matching the front view's sign convention."
                    ),
                    r"$s$ and $\theta$ — matching frames between 2D and 3D": (
                        r"To compare models at the same inputs, each travel value $s \in [-40, 40]\text{ mm}$ is "
                        r"converted via the front view's $\theta(s)$ (rad) and passed to `otkd`'s 3D `lca-drive` "
                        r"actuator."
                    ),
                },
            ),
            mo.md(rf"""
            The `double-wishbone` model keeps the parts and drops the front view. Each arm is a
            body on a revolute hinge about its tilted 3D axis, the upright meets the arms at
            spherical joints, and a tie rod (a fixed distance) stops it spinning about the
            kingpin. Seven unknowns per moving body (a position and a unit quaternion) give
            $n$ = {kd["n"]} unknowns and {kd["rows"]} rows: constraint rows of rank {kd["rank"]},
            mobility {kd["mobility"]}, closed by one driver row. Square, so Newton (M08 §1 has the
            row table). The two assemblies are still
            there: the upright can still fold about the line between the ball joints.

            M08 §1 drove it 0.1 rad from the design pose. Drive it further, each solve cold from
            the design pose, and measure the order from the errors as in M01 §3:
            $p_k \approx \log(e_{{k+1}}/e_k) / \log(e_k/e_{{k-1}})$, with $e_k$ the distance to
            the final iterate.
            """),
        ]
    )


@app.cell
def _(drives, learn, mo):
    far_q = learn.Question(
        prompt="otkd's Newton is damped: it solves $J\\,\\Delta q = -r$, then halves $\\alpha$ until "
        "$\\|r(q + \\alpha\\Delta q)\\|_\\infty$ falls. Started at the design pose, a drive of 1.0 rad "
        "(ten times the chapter's travel) gives a residual history that",
        options={
            "doubles its digits from the first step, as at small drives": (
                "Quadratic convergence is local. From 1.0 rad away the full step overshoots and is "
                "cut, and cut steps converge slowly."
            ),
            "stalls near one value for several damped steps, then doubles its digits": (
                "The middle steps are cut, to as little as 1/32, while the residual sits near "
                "0.12; once close, full steps return and the last few are quadratic."
            ),
            "never converges: damping cannot recover from so far away": (
                "It converges, at the design assembly's pose. What does fail is a drive beyond the "
                "assembly limit, where there is no root at all."
            ),
        },
        answer="stalls near one value for several damped steps, then doubles its digits",
        revisit="s02 §6",
    )
    far_pred = learn.predict(far_q)
    _labels = {f"{d:+.4f} rad" + (" (+40 mm)" if i == 0 else ""): i for i, d in enumerate(drives[:5])}
    drive_pick = mo.ui.dropdown(_labels, value="+1.0000 rad", label="drive from the design pose")
    far_pred
    return drive_pick, far_pred, far_q


@app.cell
def _(alt, drive_pick, far_pred, far_q, kd, learn, math_log, mo, pl):
    _case = kd["cold"][drive_pick.value]
    _rows = _case["rows"]
    _e = [r["error"] for r in _rows]
    _table = [
        {"step": k, "‖r‖∞": f"{r['residual']:.2e}", "‖q − q*‖∞": f"{r['error']:.2e}",
         "α": "" if r["alpha"] is None else f"{r['alpha']:.4g}",
         "order p": f"{math_log(_e[k + 1] / _e[k]) / math_log(_e[k] / _e[k - 1]):.2f}"
         if 0 < k < len(_e) - 1 and _e[k + 1] > 0 else ""}
        for k, r in enumerate(_rows)
    ]
    _long = pl.DataFrame(
        [{"step": k, "value": r["residual"], "measure": "residual ‖r‖∞"} for k, r in enumerate(_rows) if r["residual"] > 0]
        + [{"step": k, "value": r["error"], "measure": "error ‖q − q*‖∞"} for k, r in enumerate(_rows) if r["error"] > 0]
    )
    _chart = alt.Chart(_long).mark_line(point=True).encode(
        x=alt.X("step:Q", axis=alt.Axis(tickMinStep=1, format="d")),
        y=alt.Y("value:Q", scale=alt.Scale(type="log"), axis=alt.Axis(format=".0e"), title="max-norm"),
        color="measure:N",
    )
    _cut = sum(1 for r in _rows if r["alpha"] is not None and r["alpha"] < 1)
    learn.reveal(
        far_q,
        far_pred.value,
        mo.vstack(
            [
                drive_pick,
                learn.style(_chart, height=230),
                mo.ui.table(_table, selection=None, page_size=20),
                mo.md(
                    f"{len(_rows) - 1} steps, {_cut} of them damped ($\\alpha < 1$). Camber at the "
                    f"answer {_case['camber']:+.3f}° (otkd's sign, design 0). The order column "
                    "scatters about 2 in the last rows and means nothing in the damped ones: an "
                    "order is a statement about the asymptotic region (M01 §3)."
                ),
            ]
        ),
    )


@app.cell
def _(np):
    def math_log(x):
        return float(np.log(x))

    return (math_log,)


@app.cell
def _(alt, droop_limit, kd, learn, mo, np, payload, pl, pose, sweep_theta, sweep_travel):
    _plane = [pose(t)["camber"] for t in sweep_theta]
    _space = kd["follow"]["camber"]
    _gap = max(abs(a - b) for a, b in zip(_plane, _space))
    _frame = pl.DataFrame(
        [{"travel (mm)": s, "camber change (°)": c, "model": "front view (2 rows)"} for s, c in zip(sweep_travel, _plane)]
        + [{"travel (mm)": s, "camber change (°)": c, "model": "otkd 3D (21 rows)"} for s, c in zip(sweep_travel, _space)]
    )
    _chart = alt.Chart(_frame).mark_line(point=True).encode(x="travel (mm):Q", y="camber change (°):Q", color="model:N")
    _far, _droop = kd["cold"][4], kd["cold"][5]
    _reach = kd["reach"]
    _at1 = np.array(_reach["ubj"][1.0])
    _cold1 = np.array(kd["cold"][3]["ubj"])
    _rest = payload["sweep"]["frames"][payload["meta"]["representative_frame"]]
    mo.vstack(
        [
            mo.md("**What the front view costs.** Both models driven at the same lower-arm angles, "
                  "camber measured from the design pose in otkd's sign:"),
            learn.style(_chart, height=230),
            mo.md(rf"""
            The largest gap over the 21 frames is **{_gap:.3f}°**: the book's "within 0.033°", inside
            the chapter's tenth-of-a-degree budget. In bump both curves fall, as §5 said. The front
            view's instant centre at rest is {abs(pose(0.0)["ic"][0]):.3f} m inboard; otkd's
            front-view construction, with the tilted hinge axes, puts it at
            {abs(_rest["ic"][0]):.3f} m (the payload's design frame). The payload's own two routes,
            closed form against symbolic Newton, agree to `agreement.max_abs_diff` =
            {payload["agreement"]["max_abs_diff"]:.0e}.

            **Continuation, and cold starts.** Seeded from the previous frame, the 21 frames take
            {", ".join(map(str, kd["follow"]["steps"]))} Newton steps; each solved cold from the
            design pose takes {", ".join(map(str, kd["follow"]["cold"]))}. Over ±40 mm a cold start
            costs at most one step more and lands on the same branch. The difference is in where it
            fails:

            - Followed in steps of 0.01 rad, the design assembly can be continued to
              **{_reach["last"]:.2f} rad** and no further. At 1.0 rad the cold start agrees with it to
              {float(np.max(np.abs(_at1 - _cold1))):.1e} m in the upper ball joint.
            - At **1.5 rad**, past that limit, the cold start still converges, to residual
              {_far["rows"][-1]["residual"]:.0e} and camber {_far["camber"]:+.1f}°: a pose of the same
              parts that the design assembly does not reach. A residual at round-off certifies
              *a* root, never *the* root.
            - At **−0.9 rad**, past the front view's droop toggle at
              {droop_limit:.4f} rad, it reports "{_droop["failed"]}" with $\|r\|_\infty$ =
              {_droop["residual"]:.1e}: there is no assembly there to find, and otkd says so.
            """),
        ]
    )


@app.cell
def _(learn):
    payload = learn.corner.payload("double-wishbone")
    return (payload,)


@app.cell
def _(learn, mo, newton):
    mo.vstack(
        [
            learn.source(
                newton,
                note="The damping is the inner loop: halve `alpha` until `‖r‖∞` falls. It guards the "
                "first frame and far starts; it does not choose the assembly.",
            ),
            learn.breaks(learn.bank.breaks("s02", 6)),
        ]
    )


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** Circles about $B = (0, 0)$ with $R_B = 0.30$ m and "
        "about $C = (0.40, 0)$ with $L = 0.35$ m. Then $d = 0.40$, "
        "$a = (R_B^2 - L^2 + d^2)/(2d) = \\;?$ and $h = \\sqrt{R_B^2 - a^2}$. Enter $h$ in metres.",
        step=0.0001,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, np):
    _a = (0.30**2 - 0.35**2 + 0.40**2) / (2 * 0.40)
    learn.check(
        faded_a.value,
        answer=float(np.sqrt(0.30**2 - _a**2)),
        tolerance=0.0005,
        worked=f"$a = (0.09 - 0.1225 + 0.16)/0.8$ = {_a:.5f} m, so $h = \\sqrt{{0.09 - a^2}}$ = "
        f"{np.sqrt(0.30**2 - _a**2):.4f} m. The assemblies are $(a, \\pm h)$.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** A front view puts the instant centre 1.80 m inboard of the "
        "wheel centre. Enter the size of the camber gain in degrees per millimetre of wheel travel.",
        step=0.0001,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "The upright turns about the instant centre: rise $= \\omega\\,\\ell$.",
                "So the gain is $1/\\ell$ rad per metre; convert to degrees, then divide by 1000.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn, np):
    learn.check(
        faded_b.value,
        answer=float(np.degrees(1 / 1.80) / 1000),
        tolerance=0.0005,
        worked=f"$1/1.80$ = {1 / 1.80:.4f} rad/m = {np.degrees(1 / 1.80):.2f} °/m = "
        f"{np.degrees(1 / 1.80) / 1000:.4f} °/mm: steeper than this corner's, whose lever is longer.",
    )


@app.cell
def _(kd, learn):
    _e = [r["error"] for r in kd["cold"][3]["rows"] if r["error"] > 0][-3:]
    practice_errors = [float(f"{e:.2g}") for e in _e]
    faded_c = learn.numeric(
        "**Practice C (on your own).** The last three nonzero errors of the 1.0 rad solve in §6 are "
        + ", ".join(f"{e:.1e}" for e in practice_errors)
        + ". Enter the observed order.",
        step=0.01,
    )
    faded_c
    return faded_c, practice_errors


@app.cell
def _(faded_c, learn, math_log, practice_errors):
    _e1, _e2, _e3 = practice_errors
    practice_order = math_log(_e3 / _e2) / math_log(_e2 / _e1)
    learn.check(
        faded_c.value,
        answer=practice_order,
        tolerance=0.1,
        worked=f"$p \\approx \\log(e_3/e_2)/\\log(e_2/e_1)$ = {practice_order:.2f}: quadratic, up to "
        "the scatter of an estimate from three max-norm errors over mixed units.",
    )
    return (practice_order,)


@app.cell
def _(learn, mo):
    mix_qs = [
        learn.Question(
            prompt="You need the lower-arm angle that puts the wheel centre exactly 40 mm up. The "
            "travel is a smooth increasing function of the angle, and the angle lies in "
            "$[-0.5, 0.5]$ rad. Use",
            options={
                "least squares on the travel residual": (
                    "One equation in one unknown is square. Least squares adds nothing but a "
                    "minimiser that need not respect the bracket."
                ),
                "a bracketing root finder (bisection or Brent)": (
                    "A sign change on a known interval is the one guarantee root finding offers "
                    "(M02 §1, §5); this notebook's `theta_for` is Brent on that bracket."
                ),
                "Newton from 0 with a forward-difference derivative": (
                    "It would probably work, but it can leave the bracket, and a forward "
                    "difference loses half the digits of the derivative (M01 §5)."
                ),
            },
            answer="a bracketing root finder (bisection or Brent)",
            revisit="m02 §5",
        ),
        learn.Question(
            prompt="The upper arm is remodelled as two ball-jointed legs: 22 rows, 21 unknowns, one "
            "row redundant but consistent. Solve it with",
            options={
                "least squares, then the SVD to name the spare row": (
                    "Rows exceed rank and rank equals $n$: redundant. Least squares solves it and "
                    "the left null vector names the rows that say the same thing (M08 §2)."
                ),
                "Newton, after deleting any one row": (
                    "Only a row in the dependent set can go; delete an independent one and the "
                    "system becomes under-determined (M08 §2)."
                ),
                "Newton on all 22 rows": (
                    "$J$ is $22 \\times 21$: there is no square system to solve, so a plain Newton "
                    "step is not defined."
                ),
            },
            answer="least squares, then the SVD to name the spare row",
            revisit="m08 §2",
        ),
        learn.Question(
            prompt="You have a camber curve sampled every 1 mm and want the camber gain at rest "
            "to four digits. Use",
            options={
                "a central difference of neighbouring samples": (
                    "Error $O(h^2)$ (M01 §3). With a solver in the loop, a smaller $h$ is cheap, and "
                    "$-1/\\ell$ from the instant centre is an independent check (§5)."
                ),
                "a forward difference with h = 1e-12 mm": (
                    "Below $h \\sim \\epsilon^{1/2}$ round-off dominates; at $10^{-12}$ it destroys "
                    "almost every digit (M01 §5)."
                ),
                "the slope of a straight line fitted to the whole ±40 mm": (
                    "That is the average gain, 0.024 °/mm, not the gain at rest: the curve bends."
                ),
            },
            answer="a central difference of neighbouring samples",
            revisit="m01 §3",
        ),
        learn.Question(
            prompt="A 21-row square system is solved at 81 drive values, each close to the last. "
            "Seed each frame from",
            options={
                "the design pose, every time": (
                    "Fine over ±40 mm here, but it can converge to another assembly when the drive "
                    "is far from design (1.5 rad in §6)."
                ),
                "the previous frame's answer": (
                    "Closest start, fewest steps, and it keeps the branch: continuation (§4). Flag a "
                    "frame that moves far from its seed."
                ),
                "a random pose, to avoid bias": (
                    "A random seed picks a random basin: the branch changes from frame to frame, "
                    "and the curve jumps."
                ),
            },
            answer="the previous frame's answer",
            revisit="s02 §4",
        ),
    ]
    mix = learn.quiz(mix_qs, label="Check choices")
    mo.vstack([mo.md("## Mixed practice: which method, and why?"), mix])
    return mix, mix_qs


@app.cell
def _(learn, mix, mix_qs):
    learn.feedback(mix_qs, mix.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("s02"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo, np, practice_order):
    _a = (0.30**2 - 0.35**2 + 0.40**2) / (2 * 0.40)
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s02"), final.value),
            learn.takeaways(
                [
                    "The front view is a four-bar with one freedom; its two rows are circles, and "
                    "circles meet twice: two assemblies of the same parts.",
                    "Subtracting the rows gives a linear equation: the closed form, the mirror "
                    "symmetry in $BC$, and the toggle where $d = R_B + L$.",
                    "Newton's basins for this system are the two half-planes of $BC$; a residual at "
                    "round-off says *a* root, never which.",
                    "Continuation (seed from the previous frame) keeps the branch; flag a frame that "
                    "moves far from its seed.",
                    "Camber gain is $-1/\\ell$ with $\\ell$ the lever to the instant centre; mind "
                    "the sign: an anticlockwise upright is negative camber with $x$ outboard.",
                    "otkd's damped Newton is quadratic near the root and damped far from it; the "
                    "3D camber is within 0.033° of the front view over ±40 mm.",
                ]
            ),
            learn.connection(
                "Name another computation you run in a loop over a parameter (a sweep, a time "
                "step, a design study). Is each solve seeded from the last, and would you notice "
                "if one frame changed branch?"
            ),
            learn.answers(
                {
                    "Practice A": f"$a$ = {_a:.5f} m, $h$ = {np.sqrt(0.30**2 - _a**2):.4f} m.",
                    "Practice B": f"{np.degrees(1 / 1.80) / 1000:.4f} °/mm.",
                    "Practice C": f"$p$ ≈ {practice_order:.2f}.",
                    "Mixed practice": "Brent on the bracket; least squares and the SVD; a central "
                    "difference; seed from the previous frame.",
                }
            ),
            learn.derivations(learn.bank.derived("s02")),
        ]
    )


if __name__ == "__main__":
    app.run()
