import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import numpy as np
    import polars as pl

    import learn
    from learn import suspension
    from learn.wasm import Kernel

    return Kernel, learn, mo, np, pl, suspension


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # S09 — Four corners, and the ground that moves

            S01 to S08 built one corner. This notebook bolts four of them to one chassis, fixes the
            car and moves the road under each wheel, which is the convention a moving-ground CFD
            run uses. Then it asks what a corner cannot answer: what roll does to the four
            cambers, what the rack does to the two front toes, and what yaw does.

            The model is 13 moving bodies and 91 unknowns. It is derived once and shipped as a
            WebAssembly kernel; this notebook loads that kernel and runs it, so the numbers come
            from the bytes the page loads, not from a second implementation.

            Book: *Maths Applied* Chapter 1, §1.7 *The full vehicle* and the Review.
            Design: `solvers/otkd/docs/config-layer.md`, `docs/dynamics.md` §7 and `docs/wasm.md`.
            """),
            learn.question(
                "Four corners share one chassis. With the car held still and the road moving, what "
                "does a change of ride height, roll, pitch or steer do to each corner — and what "
                "does yaw not do?"
            ),
            learn.objectives(
                [
                    "name the five drives and say which body each moves",
                    "explain why the front is a double wishbone and the rear a five-link",
                    "read a camber and a toe from the kernel's world points, and give their signs",
                    "run the committed kernel from Python and say how closely it agrees with the "
                    "Python engine, and which one is the reference",
                    "explain why yaw is not a suspension input in a kinematic model",
                    "say what the model still cannot answer: load, grip, damping and tyre slip",
                ],
                before="S01–S08: the corner, its rows, the sweep, mass and dampers, and the "
                "generated kernel.",
            ),
        ]
    )


@app.cell
def _(learn):
    try_q = learn.Question(
        prompt="Try first: the car is fixed and all four roads rise together by 30 mm. What "
        "happens to the four corners?",
        options={
            "Each corner moves into bump, and camber changes at all four": (
                "The contact row holds each wheel one tyre radius above its own patch, so a "
                "rising patch lifts that wheel. Bump changes camber, and the four corners move "
                "together."
            ),
            "Nothing: the car did not move": (
                "The car is the reference, not the input. The road is the input, and the road just "
                "moved 30 mm into the wheel."
            ),
            "The wheels stay put and the chassis lifts": (
                "The chassis is fixed by construction. That is the moving-ground convention: raise "
                "the floor, not the car."
            ),
        },
        answer="Each corner moves into bump, and camber changes at all four",
        revisit="s09 §1",
    )
    try_pred = learn.predict(try_q)
    try_pred
    return try_pred, try_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("s09"))
    mo.vstack([mo.md("## Warm-up: remember"), warm])


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("s09"), warm.value)


@app.cell
def _(Kernel, learn, suspension):
    KERNEL = learn.corner.BUNDLE / "four-corner-multilink" / "kernel"
    TYRE_KERNEL = learn.corner.BUNDLE / "four-corner-tyre-spring" / "kernel"
    kernel = Kernel(KERNEL)
    status = kernel.geometry()
    design = kernel.solve(suspension.drive(0.0, 0.0, 0.0, 0.0), reset=True)
    tyre_kernel = Kernel(TYRE_KERNEL)
    tyre_status = tyre_kernel.geometry()
    tyre_design = tyre_kernel.solve({"steer": 0.0}, reset=True)
    return KERNEL, TYRE_KERNEL, design, kernel, status, tyre_design, tyre_kernel, tyre_status


@app.cell
def _(design, learn, mo, pl, suspension):
    _bodies = pl.DataFrame(
        {
            "part": ["chassis", "rack", "front upright ×2", "front lower arm ×2",
                     "front upper arm ×2", "rear upright ×2", "road ×4"],
            "bodies": [0, 1, 2, 2, 2, 2, 4],
            "unknowns": [0, 7, 14, 14, 14, 14, 28],
        }
    )
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Four corners and five drives

            The chassis is the fixed body. Each front corner is a double wishbone: a lower arm and
            an upper arm, each on a revolute at the chassis, meeting the upright at two spherical
            joints. A track rod runs from the rack to the steering arm. Each rear corner is a
            five-link: four distance links from the chassis to the upright, and a fifth to the toe
            arm. Every road is a body on a vertical slide, and a `plane-gap` row holds the wheel
            centre one tyre radius above its patch.
            """,),
            learn.setting(
                r"Given four corners joined to one fixed chassis, four road heights "
                r"$r_i \in \mathbb{R}$ and a rack travel $s \in \mathbb{R}$, find the pose "
                r"$q \in \mathbb{R}^{91}$ of the thirteen moving bodies and, at each corner, the "
                r"camber and toe of its axle.",
                ("q", "\\mathbb{R}^{91}", "the thirteen moving poses: seven per body, m and dimensionless quaternions"),
                ("g", "\\mathbb{R}^{316}", "the resolved geometry: points, axes, link lengths and tyre gaps"),
                ("t", "\\mathbb{R}^{5}", "the drives: four road heights and the rack travel, m"),
                ("r_i", "\\mathbb{R}", "the road height under corner $i$, m; $i \\in \\{\\mathrm{fr}, \\mathrm{fl}, \\mathrm{rr}, \\mathrm{rl}\\}$"),
                ("s", "\\mathbb{R}", "the rack's lateral travel, m; positive moves it to the right"),
                ("\\Phi", "\\mathbb{R}^{91} \\times \\mathbb{R}^{316} \\times \\mathbb{R}^{5} \\to \\mathbb{R}^{91}", "joints, norm rows, drivers and four contacts"),
                ("\\mathrm{wc}_i, \\mathrm{patch}_i", "\\mathbb{R}^{3}", "the wheel centre and its road patch, m, world axes"),
                ("\\kappa_i", "\\mathbb{R} \\to \\mathbb{R}", "camber: $\\arcsin(-n_z)$ from the axle $n$, degrees"),
                connects=(
                    r"Each road height $r_i$ is written into the drive block and moves the road "
                    r"body on its slide; the contact row then holds $\mathrm{wc}_i$ one tyre radius "
                    r"above $\mathrm{patch}_i$, so the upright follows. The rack travel $s$ moves "
                    r"one prismatic body, and the two front track rods turn that motion into the "
                    r"steering rotation of the front uprights. The solved pose $q$ is read through "
                    r"$\Phi$; camber and toe come from each upright's axle, not from a stored "
                    r"output."
                ),
                notes={
                    r"$q$ — thirteen bodies, not four": (
                        r"Each moving body contributes seven unknowns: three positions in m and a "
                        r"unit quaternion. The chassis is fixed and contributes none. The rack and "
                        r"the four roads are bodies too, so the count is 13 × 7 = 91."
                    ),
                    r"$r_i$ — the road moves, the car does not": (
                        r"A moving-ground wind-tunnel run keeps the car still and drives the road, "
                        r"so the suspension sees the relative motion a road car sees against a "
                        r"fixed floor. The chassis is the inertial frame here."
                    ),
                    r"front double wishbone, rear five-link": (
                        r"A five-link locates an upright in five degrees of freedom and leaves one. "
                        r"The rack must drive a steered degree of freedom, so the front needs the "
                        r"steering rotation the ball joints leave free. S09 §4 measures what "
                        r"happens when a fifth link is asked to do both."
                    ),
                    r"camber and toe — sign conventions": (
                        r"Camber is positive when the top of the wheel leans outboard, from "
                        r"$\arcsin(-n_z)$ on the unit axle $n = (\mathrm{wco} - \mathrm{wc}) / "
                        r"\lVert \mathrm{wco} - \mathrm{wc} \rVert$. Toe is the change of the "
                        r"axle's plan-view heading from its design heading, positive for toe-in."
                    ),
                },
            ),
            mo.Html(suspension.svg(design.world)),
            _bodies,
            mo.md(
                "The picture is a drawing, not a millimetre model: the panels are simplified, "
                "but every wheel centre, ball joint and track rod is the kernel's own world point "
                "at the solved pose, and the panels are depth-sorted so the near side hides the "
                "far side."
            ),
        ]
    )


@app.cell
def _(learn):
    crate_q = learn.Question(
        prompt="The committed kernel is generated from the same SymPy derivation as the Python "
        "engine. Which one is the reference when they are compared?",
        options={
            "Python: the kernel is generated from it, so a gap means the artefact is stale": (
                "otkd's conformance rule is one-way. The emitter never re-derives, so a "
                "disagreement cannot be a second opinion."
            ),
            "The kernel: it is the artefact that ships, so the page defines the answer": (
                "The page is the consumer, not the definition. Shipping a wrong kernel would make "
                "the book agree with itself and still be wrong."
            ),
            "Neither: both are checked against a closed form": (
                "A closed form exists for the front view of one corner, not for a 91-unknown "
                "four-corner mechanism. The reference is the Python engine."
            ),
        },
        answer="Python: the kernel is generated from it, so a gap means the artefact is stale",
        revisit="s09 §2",
    )
    crate_pred = learn.predict(crate_q)
    crate_pred
    return crate_pred, crate_q


@app.cell
def _(KERNEL, kernel, learn, mo):
    _sizes = kernel.manifest["layout"]["sizes"]
    _offsets = kernel.manifest["layout"]["offsets"]
    _rows = []
    for _name, _size in _sizes.items():
        _rows.append(
            {
                "block": _name,
                "offset (slots)": _offsets[_name],
                "size (slots)": _size,
                "holds": {
                    "q": "the 91 pose unknowns",
                    "g": "the resolved geometry",
                    "t": "the five drives",
                    "out": "the 91 residual rows",
                    "jac": "the 91 × 91 Jacobian",
                    "met": "camber, toe and the front axle's centres",
                    "world": "every geometry point, for the drawing",
                    "pts": "raw points, before pack()",
                    "axs": "raw axes, before pack()",
                    "num": "lengths, gaps and compliances",
                }[_name],
            }
        )
    mo.vstack(
        [
            mo.md(r"""
            ## 2. The crate: the kernel the page loads

            `learn.wasm.Kernel` instantiates the committed `kernel.wasm` with `wasmtime` and
            addresses the one `f64` arena through the exported `MEM` global. It is the same module
            a browser instantiates: 270 KB of wasm, 91 unknowns, `square` Newton compiled in.

            The derivation is not repeated. Compiling this model takes 1 min 47 s and emitting it
            2 min 30 s; the notebook would miss its ten-second budget, and a page could not do it
            at all. The kernel is the artefact that makes the model shippable.
            """,),
            learn.setting(
                r"Given the module's arena blocks $b \in B$ with sizes $s_b$ and offsets $o_b$, and "
                r"the payload `out.js` the Python engine wrote for the same sweep, find the largest "
                r"disagreement $\max_i \lVert p_i^{\mathrm{wasm}} - p_i^{\mathrm{py}} "
                r"\rVert_\infty$ over the world points at every frame.",
                ("B", "\\text{finite set}", "the blocks `q, g, t, out, jac, met, world, pts, axs, num`"),
                ("s_b, o_b", "\\mathbb{N}", "size and offset of block $b$, in f64 slots"),
                ("\\mathcal{A}", "\\mathbb{R}^{N}", "the arena `MEM`, addressed as `MEM.value / 8 + o_b`"),
                ("p_i^{\\mathrm{wasm}}", "\\mathbb{R}^{3}", "a world point from the kernel at frame $i$, m"),
                ("p_i^{\\mathrm{py}}", "\\mathbb{R}^{3}", "the same point from the committed Python payload, m"),
                ("\\tau", "\\mathbb{R}_{>0}", "the conformance tolerance for a point, m"),
                connects=(
                    r"The manifest fixes the blocks $B$ and the slot sizes $s_b$; the loader uses "
                    r"$o_b$ to find each block inside one `f64` arena. For each payload frame $i$, "
                    r"the same drive vector is written into `t`, the kernel solves, and `world()` "
                    r"fills the `world` block. Comparing each $p_i^{\mathrm{wasm}}$ with "
                    r"$p_i^{\mathrm{py}}$ measures whether the committed bytes still compute the "
                    r"derivation; $\tau$ is a tolerance, not bit equality, because the kernel "
                    r"calls `sqrt` and evaluates a reordered program."
                ),
            ),
            mo.ui.table(_rows, selection=None),
            mo.md(
                f"`{KERNEL.relative_to(learn.REPO)}` is the only file the notebook reads for the "
                "model. The payload is the second witness."
            ),
        ]
    )


@app.cell
def _(crate_pred, crate_q, design, kernel, learn, mo, np, pl, suspension):
    _payload = learn.corner.payload("four-corner-multilink")
    _frames = _payload["sweep"]["frames"]
    _rows, _worst, _at = [], 0.0, 0
    for _i, _frame in enumerate(_frames):
        _drive = suspension.drive(0.0, 0.0, 0.0, 0.0)
        _drive["road-fr"] = float(_frame["theta"])
        _solved = kernel.solve(_drive, reset=(_i == 0))
        _gap = max(
            float(np.max(np.abs(_solved.point(_name) - np.asarray(_value))))
            for _name, _value in _frame["points"].items()
        )
        if _gap > _worst:
            _worst, _at = _gap, _i
        if _i % 10 == 0:
            _rows.append({"frame": _i, "road-fr (mm)": round(1000 * _frame["theta"], 1),
                          "largest |wasm − python| (m)": f"{_gap:.2e}"})
    learn.reveal(
        crate_q,
        crate_pred.value,
        mo.vstack(
            [
                mo.md(
                    f"Across {len(_frames)} frames the largest disagreement is **{_worst:.2e} m**, "
                    f"at frame {_at}. That is round-off in a reordered program, not a mechanism "
                    "error: the two implementations agree to the last few bits of a double. The "
                    "Python payload is the reference; the kernel is the artefact that ships."
                ),
                pl.DataFrame(_rows),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s09", 2))


@app.cell
def _(learn, mo):
    roll_q = learn.Question(
        prompt="Positive roll raises the left-hand roads over the right. Which front corner gains "
        "the most negative camber?",
        options={
            "The left, because its road rises and the corner is compressed": (
                "Raising the patch lifts the wheel into bump, and in bump this corner's camber "
                "goes negative."
            ),
            "The right, because its road falls and the corner extends": (
                "Droop moves camber the other way: the right corner becomes less negative."
            ),
            "Neither: camber depends only on the rack": (
                "The rack controls toe, not camber. Camber follows the upright's rotation about the "
                "fore-aft axis."
            ),
        },
        answer="The left, because its road rises and the corner is compressed",
        revisit="s09 §3",
    )
    roll_pred = learn.predict(roll_q)
    mo.vstack(
        [
            mo.md(r"""
            ## 3. Ride height, roll and pitch

            The three body inputs are not new unknowns: they are a recipe for the four road
            heights. Heave lifts every road, roll lifts the left over the right, pitch lifts the
            front over the rear. Each corner then solves its own pose, and the table reads the
            four results.
            """),
            learn.setting(
                r"Given a heave $h$, a roll $r$ and a pitch $p$, define the four road heights and "
                r"find the wheel travel and camber at each corner; then say which corner's camber "
                r"is most negative.",
                ("h", r"\mathbb{R}", "heave: every road rises by $h$, m"),
                ("r", r"\mathbb{R}", "roll: the left roads rise by $r/2$ over the right, m"),
                ("p", r"\mathbb{R}", "pitch: the front roads rise by $p/2$ over the rear, m"),
                ("r_i", r"\mathbb{R}", "the road height at corner $i$, m, from $h$, $r$, $p$"),
                (r"\Delta z_i", r"\mathbb{R}", "wheel travel against the design height, m"),
                (r"\kappa_i", r"\mathbb{R}", "camber at corner $i$, degrees"),
                ("i", r"\{\mathrm{fr}, \mathrm{fl}, \mathrm{rr}, \mathrm{rl}\}", "the corner index"),
                connects=(
                    r"The three body numbers $h, r, p$ are a linear map to four road heights: "
                    r"$r_{\mathrm{fr}} = h + p/2 - r/2$ and its mirrors. Each $r_i$ is written into "
                    r"the drive block, the contact row moves that wheel with its road, and "
                    r"$\Delta z_i$ and $\kappa_i$ are read from the solved world points."
                ),
                notes={
                    r"$r$ — the road difference, not the body angle": (
                        r"Roll is expressed as a difference of road heights, in m, not as an angle. "
                        r"Across a 1.55 m track, 30 mm of difference is about 1.1° of body roll; "
                        r"the model never needs the angle."
                    ),
                    r"$\Delta z_i$ — wheel travel, not ride height": (
                        r"Ride height is the chassis above the ground; with the chassis fixed, the "
                        r"ground moves instead. Wheel travel is the wheel centre's rise from its "
                        r"design height, which is what a bump curve is plotted against."
                    ),
                },
            ),
            roll_pred,
            learn.figure("nb-s09-rig", height="580px"),
        ]
    )
    return roll_pred, roll_q


@app.cell
def _(design, kernel, learn, mo, pl, roll_pred, roll_q, suspension, try_pred, try_q):
    _heave = kernel.solve(suspension.drive(0.030, 0.0, 0.0, 0.0), reset=True)
    _heave_rows = pl.DataFrame(suspension.measure(_heave.world, design.world)).with_columns(
        (pl.col("road") * 1000).round(1).alias("road (mm)"),
        (pl.col("travel") * 1000).round(1).alias("travel (mm)"),
        pl.col("camber").round(2),
    ).select("corner", "road (mm)", "travel (mm)", "camber")
    _rolled = kernel.solve(suspension.drive(0.0, 0.030, 0.0, 0.0), reset=True)
    _roll_rows = pl.DataFrame(suspension.measure(_rolled.world, design.world)).with_columns(
        (pl.col("road") * 1000).round(1).alias("road (mm)"),
        (pl.col("travel") * 1000).round(1).alias("travel (mm)"),
        pl.col("camber").round(2),
    ).select("corner", "road (mm)", "travel (mm)", "camber")
    mo.vstack(
        [
            learn.reveal(try_q, try_pred.value, _heave_rows),
            learn.reveal(roll_q, roll_pred.value, _roll_rows),
        ]
    )


@app.cell
def _(learn, mo):
    faded = learn.numeric(
        "**Practice A.** With heave 20 mm and roll 30 mm (left over right), what is the road "
        "height under the front-left wheel, in mm?",
        step=0.5,
    )
    mo.vstack([faded, learn.hint("The left road gets half the roll on top of the heave.",
                                 "So $r_{\\mathrm{fl}} = h + r/2$.")])
    return (faded,)


@app.cell
def _(faded, learn):
    learn.check(
        faded.value,
        answer=1000 * (0.020 + 0.030 / 2),
        tolerance=0.2,
        worked="$r_{\\mathrm{fl}} = h + r/2 = 20 + 15 = 35$ mm: the left road rises by half the "
        "roll on top of the heave.",
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("s09", 3))


@app.cell
def _(learn, mo):
    steer_q = learn.Question(
        prompt="The rack moves 15 mm to the right. The front-right wheel steers by about 5°. What "
        "does the front-left wheel do?",
        options={
            "Steers the same way, by a slightly smaller angle": (
                "The rack pushes both track rods; the outer wheel takes a wider arc, so it steers "
                "less. That difference is Ackermann, and the model gives it without being told."
            ),
            "Steers the opposite way, because its rod is on the other side": (
                "A rack translation moves both ends the same way in world x. The mirrored steering "
                "arms turn that into the same steer direction, not opposite."
            ),
            "Does not steer, because the rack only drives the right rod": (
                "Both front uprights have a track rod to the rack. The rear has no rack and does not "
                "steer."
            ),
        },
        answer="Steers the same way, by a slightly smaller angle",
        revisit="s09 §4",
    )
    steer_pred = learn.predict(steer_q)
    mo.vstack(
        [
            mo.md(r"""
            ## 4. Steer, and what yaw does not do

            The rack is one body on a lateral slide. Moving it lengthens one front track rod and
            shortens the other; the uprights rotate about the axes their ball joints leave free,
            and the model produces Ackermann without an Ackermann equation. The rear has no rack,
            so its toe links only locate.
            """),
            learn.setting(
                r"Given a rack travel $s$, find the toe change at each front corner and the camber "
                r"change at each rear corner; then yaw the whole car by a rigid rotation $\theta$ "
                r"and say what changes in the mechanism.",
                ("s", "[-0.020, 0.020]", "the rack travel, m; the slider's range"),
                ("\\theta", "\\mathbb{R}", "a rigid yaw of the car and its ground, rad"),
                ("\\mathrm{toe}_i", "\\mathbb{R}", "the axle's plan-view heading against design, degrees"),
                ("R_z(\\theta)", "SO(3)", "the rotation about the vertical through the origin"),
                ("p_j'", "\\mathbb{R}^{3}", "a world point after the yaw: $R_z(\\theta) p_j$"),
                ("\\ell_k", "\\mathbb{R} \\to \\mathbb{R}", "the length of link $k$; $\\ell_k(p') = \\ell_k(p)$"),
                connects=(
                    r"The rack travel $s$ moves the prismatic rack body, the two track rods keep "
                    r"their lengths, and the front uprights rotate; $\mathrm{toe}_i$ is read from "
                    r"each axle. A yaw $R_z(\theta)$ rotates every world point, including the "
                    r"roads, so every link length $\ell_k$ and every angle between links is "
                    r"unchanged: yaw is a change of coordinates, not an input."
                ),
                notes={
                    r"$s$ — rack travel, not steering-wheel angle": (
                        r"The model's drive is the rack's lateral displacement in m. A steering "
                        r"ratio would turn a wheel angle into $s$; the model stops at the rack "
                        r"because that is where the mechanism starts."
                    ),
                    r"$\theta$ — a rigid rotation, not a mechanism input": (
                        r"Yawing car and ground together is not steering: steering rotates the "
                        r"uprights relative to the chassis, while a rigid yaw rotates everything, "
                        r"roads included. Only a tyre model would notice the difference, through "
                        r"slip."
                    ),
                },
            ),
            steer_pred,
        ]
    )
    return steer_pred, steer_q


@app.cell
def _(design, kernel, learn, mo, pl, steer_pred, steer_q, suspension):
    _rows = []
    for _mm in (-20, -10, 0, 10, 20):
        _frame = kernel.solve(suspension.drive(0.0, 0.0, 0.0, _mm / 1000), reset=(_mm == -20))
        for _row in suspension.measure(_frame.world, design.world):
            _rows.append({"rack (mm)": _mm, "corner": _row["corner"],
                          "toe (°)": round(_row["toe"], 2),
                          "camber (°)": round(_row["camber"], 2)})
    _steer = pl.DataFrame(_rows)
    _base = kernel.solve(suspension.drive(0.020, 0.030, 0.010, 0.010)).world
    _yaw = suspension.yawed(_base, 0.2)
    _shift = max(
        abs(a - b)
        for _row_a, _row_b in zip(
            suspension.measure(_yaw, suspension.yawed(design.world, 0.2)),
            suspension.measure(_base, design.world),
        )
        for a, b in zip(
            [_row_a["camber"], _row_a["toe"]], [_row_b["camber"], _row_b["toe"]]
        )
    )
    mo.vstack(
        [
            learn.reveal(steer_q, steer_pred.value, _steer),
            mo.md(
                f"The largest change in any corner's camber or toe after a 0.2 rad rigid yaw is "
                f"**{_shift:.1e}°**: a change of coordinates, not a mechanism input. In a CFD run "
                "yaw matters to the air, not to the suspension; what the corner sees is the road "
                "height and the rack."
            ),
            learn.watch_out(
                "Reading a negative solve return as a mechanism that has no solution.",
                "A slider that jumps from design to 20 mm of rack can land Newton on another "
                "assembly, or leave the branch entirely. The mechanism has a solution nearby; the "
                "iteration did not find it. Move in small steps, or solve from the last pose.",
                "compare the world points with the neighbouring frame: a jump of 0.3 m in an "
                "upright is a branch change, not a 20 mm input.",
            ),
        ]
    )


@app.cell
def _(design, kernel, learn, mo, suspension):
    _frame = kernel.solve(suspension.drive(0.0, 0.0, 0.0, 0.015), reset=True)
    toe_b = abs(next(r for r in suspension.measure(_frame.world, design.world)
                     if r["corner"] == "fr")["toe"])
    practice_b = learn.numeric(
        "**Practice B.** At 15 mm of rack travel, what is the front-right toe change in degrees "
        "(magnitude)? The table's 10 mm and 20 mm rows bracket it; enter it to one decimal place.",
        step=0.1,
    )
    mo.vstack([practice_b, learn.hint("Read the table in this section at 15 mm, not 10 or 20.")])
    return practice_b, toe_b


@app.cell
def _(learn, practice_b, toe_b):
    learn.check(
        practice_b.value,
        answer=toe_b,
        tolerance=0.3,
        worked=f"At 15 mm the front-right axle has turned by {toe_b:.2f}°: the rack's 15 mm "
        "travel divided by the steering arm's lever, with the small camber change the upright "
        "also picks up.",
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            ## 5. Two tyre models

            A tunnel does not simulate the tyre. Its height, or rolling radius, is an actuator, and
            the value comes from a measurement: the model is kinematic and the wheel height is
            **data**. The self-contained model removes that measurement, makes the contact gap a
            spring and gives it a corner load at the contact patch: the compression is an
            **output**.

            Both are the same mechanism. Run one, then the other at the same wheel height, and the
            poses agree. What changes is what you must know before you can solve.
            """),
            learn.setting(
                r"Given either a measured wheel height $z_w$ (model A) or a corner load $F$ and a "
                r"tyre compliance $c$ (model B), find the four corner poses; then compare the two "
                r"at the same wheel height.",
                ("z_w", r"\mathbb{R}", "the measured wheel-centre height, m (model A's input)"),
                ("F", r"\mathbb{R}", "the vertical corner load at the contact patch, N (model B's input)"),
                ("c", r"\mathbb{R}_{>0}", "the tyre compliance, m/N; $c = 1/k$"),
                ("k", r"\mathbb{R}_{>0}", "the tyre stiffness, N/mm; the slider's unit"),
                ("g, g_0", r"\mathbb{R}", "the contact gap and its free length, m: $g = g_0 - F c$"),
                ("q", r"\mathbb{R}^{63}", "the model-B pose; the four roads and the rack are fixed"),
                connects=(
                    r"Model A fixes the contact gap at the free length $g_0$ and drives the road to "
                    r"place the wheel at $z_w$; the pose is kinematic and the tyre is rigid. Model B "
                    r"fixes the roads, makes the gap compliant, and lets the load choose "
                    r"$g = g_0 - F c$; the pose is the equilibrium of the links, the tyre spring "
                    r"and the load. At the same $z_w$ both descriptions name the same upright pose, "
                    r"so their camber and toe agree."
                ),
                notes={
                    r"$z_w$ — measured, not derived": (
                        r"In CFD the wheel height or rolling radius is often a measured actuator "
                        r"value: the tunnel gives it, the model consumes it. That is model A, and "
                        r"it is the four-corner kernel."
                    ),
                    r"$F$ and $c$ — a spring, not a constraint": (
                        r"The tyre spring adds a force, not a row. It selects one pose among the "
                        r"mechanism's free ones, so the equilibrium solve needs the load and the "
                        r"compliance; the kernel exposes the compliance as a number slot."
                    ),
                    r"$k$ in N/mm — the unit a tyre sheet uses": (
                        r"A 200 N/mm tyre compresses 15 mm under 3 kN. The kernel's compliance is "
                        r"in m/N, so $c = 10^{-3}/k$; the notebook converts at the slider."
                    ),
                },
            ),
            learn.figure("nb-s09-tyre", height="560px"),
        ]
    )


@app.cell
def _(learn, mo):
    practice_c = learn.numeric(
        "**Practice C.** A 250 N/mm tyre carries 3 kN. How far does it compress, in mm?",
        step=0.1,
    )
    mo.vstack([practice_c, learn.hint("Compression is force over stiffness: $F/k$.",
                                      "3 kN is 3000 N, so compute $3000 / 250$.")])
    return (practice_c,)


@app.cell
def _(learn, practice_c):
    learn.check(
        practice_c.value,
        answer=3.0e3 / 250.0,
        tolerance=0.1,
        worked=r"$c = 10^{-3}/250 = 4 \times 10^{-6}$ m/N, so $g_0 - g = 3000 \times 4 "
        r"\times 10^{-6} = 0.012$ m = 12 mm.",
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            ## 6. Finding the tyre's number

            The spring model needs one number the mechanism does not supply: the compliance. You do
            not read it off the tyre; you measure it, fit it, validate it, and then put it in.
            The process is the same one every parameter in a vehicle model goes through.

            1. **Rig.** Load the wheel vertically at the contact patch, hold camber, pressure and
               rate, and record the deflection at several loads. One load gives a point; five give
               a curve and a residual.
            2. **Fit.** For a linear spring, the through-origin least-squares estimate is
               $c = \sum F_i d_i / \sum F_i^2$. Inspect the residuals, not only the fit.
            3. **Validate.** Hold out one load, fit the rest, and predict the held-out point.
            4. **Transfer.** Put $c$ into the kernel: the compliance is a number slot, so the
               model now predicts the wheel height from the load.
            5. **State the limits.** The number is static, linear and local to the fitted range.
               Rate, temperature, pressure and camber each move it; a tyre model would replace it.
            """),
            learn.setting(
                r"Given measured pairs $(F_i, d_i)$, find the compliance $c$ that minimises "
                r"$\sum_i (d_i - c F_i)^2$, its stiffness $k = 10^{-3}/c$, and the residual "
                r"$e_i = d_i - c F_i$; then use $c$ in the kernel and compare its compression at "
                r"3 kN with the measurement.",
                ("F_i", r"\mathbb{R}_{>0}", "the vertical load at measurement $i$, N"),
                ("d_i", r"\mathbb{R}_{>0}", "the measured deflection, m"),
                ("c", r"\mathbb{R}_{>0}", "the compliance (the unknown), m/N"),
                ("k", r"\mathbb{R}_{>0}", "the stiffness, N/mm: $k = 10^{-3}/c$"),
                ("e_i", r"\mathbb{R}", "the residual $d_i - c F_i$, m; its RMS is the fit's error"),
                ("i", r"\{1, \dots, 5\}", "the rig's load points"),
                connects=(
                    r"The rig gives pairs $(F_i, d_i)$; the fit chooses $c$ so the squared "
                    r"residuals $e_i$ are smallest, which is the normal equation "
                    r"$c = \sum F_i d_i / \sum F_i^2$ for a line through the origin. The same $c$ "
                    r"enters the kernel's contact gap, and the equilibrium solve returns a wheel "
                    r"height; comparing that height with $d_i$ at a load the fit saw, and at one it "
                    r"did not, is what separates a fit from a validated parameter."
                ),
                notes={
                    r"$c$ through the origin — no free offset": (
                        r"A tyre at zero load has zero deflection, so the line is forced through "
                        r"the origin. An intercept would absorb a rig offset; if you fit one, say "
                        r"what physical quantity it is."
                    ),
                    r"$e_i$ — a pattern, not only a size": (
                        r"A small RMS with residuals that change sign is a good linear fit. A "
                        r"small RMS with residuals that curve is a linear model being asked to "
                        r"describe a nonlinear tyre; the size alone would hide it."
                    ),
                },
            ),
        ]
    )


@app.cell
def _(learn, mo, np, pl, suspension, tyre_kernel):
    _loads = np.array([1.0, 2.0, 3.0, 4.0, 5.0]) * 1000.0
    _measured = 25.0 * (_loads / 5000.0) ** 0.85
    _c = float(np.sum(_loads * (_measured / 1000.0)) / np.sum(_loads**2))
    _k = 1.0 / (_c * 1000.0)
    _fit = _c * _loads * 1000.0
    _residual = _measured - _fit
    _held = _loads != 4000.0
    _c_hold = float(np.sum(_loads[_held] * (_measured[_held] / 1000.0)) / np.sum(_loads[_held] ** 2))
    _predicted = _c_hold * 4000.0 * 1000.0
    _eq, _ = suspension.spring_frame(tyre_kernel, _k, 3000.0)
    _model = 1000.0 * (0.36 - _eq.point("wc-fr")[2])
    _table = pl.DataFrame(
        {
            "load (kN)": (_loads / 1000.0).round(1),
            "measured (mm)": _measured.round(2),
            "line c·F (mm)": _fit.round(2),
            "residual (mm)": _residual.round(2),
        }
    )
    mo.vstack(
        [
            mo.md(
                "The five points below are a **stand-in for a rig measurement**, generated from a "
                "progressive law so the residuals have something to say. Replace them with the "
                "tunnel's numbers and nothing else in this section changes."
            ),
            _table,
            mo.md(
                f"The through-origin fit gives **c = {_c:.3e} m/N**, **k = {_k:.1f} N/mm**, with "
                f"an RMS residual of **{np.sqrt(np.mean(_residual**2)):.2f} mm**. The residual runs "
                f"from {_residual[0]:+.2f} mm at 1 kN to {_residual[-1]:+.2f} mm at 5 kN: a "
                "pattern, not noise. A linear spring is a local model of this tyre.\n\n"
                f"**Validation.** Fitting the other four points and predicting 4 kN gives "
                f"**{_predicted:.2f} mm** against a measured **{_measured[3]:.2f} mm**: "
                f"{_predicted - _measured[3]:+.2f} mm. It interpolates well; extrapolate with care."
                "\n\n"
                f"**Transferred.** With c in the kernel, the 3 kN corner compresses **{_model:.2f} "
                f"mm** against a measured **{_measured[2]:.2f} mm**. The model now predicts the "
                "wheel height instead of being told it."
            ),
            learn.explain(
                "The residual changes sign across the load range. What does that pattern tell you "
                "that the RMS alone does not?",
                "The RMS says how far the line is from the points on average; the sign change says "
                "the points are on a curve that the line crosses, not on a line with random noise. "
                "If you need the tyre at 6 kN, the linear model is extrapolating past its crossing "
                "and the residual pattern is the warning.",
            ),
        ]
    )


@app.cell
def _(learn, mo):
    steps = [
        "Set the four road heights from heave, roll and pitch",
        "Set the rack travel",
        "Solve from the previous pose, so the branch is kept",
        "Read camber and toe from each axle's world points",
        "Compare the kernel with the committed Python payload",
    ]
    prompt = "**Mixed practice.** Put the steps of a four-corner study in order."
    order = learn.ordering(prompt, steps)
    mo.vstack([order])
    return order, prompt, steps


@app.cell
def _(learn, order, prompt, steps):
    learn.check_order(prompt, steps, order.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("s09"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("s09"), final.value),
            learn.takeaways(
                [
                    "The four-corner model is 13 moving bodies and 91 unknowns; the chassis is "
                    "fixed and the roads move.",
                    "Five drives: four road heights and the rack. Heave, roll and pitch are a "
                    "recipe for the four heights.",
                    "The front is a double wishbone because the rack needs a steering degree of "
                    "freedom; the rear five-link only locates.",
                    "The committed kernel and the Python engine agree to about $10^{-13}$ m; "
                    "Python is the reference.",
                    "Yaw changes no link length and no camber; it matters to the air, not to the "
                    "kinematics.",
                ]
            ),
            learn.connection(
                "Name a real four-wheel machine whose corners you could model this way, and one "
                "input it has that this model does not."
            ),
            learn.answers(
                {
                    "Practice A": "$r_{\\mathrm{fl}} = 20 + 15 = 35$ mm.",
                    "Practice B": "about 5°; the table in §4 reads the exact value.",
                    "Practice C": "12 mm: $3000/250$.",
                    "Mixed practice": "heights, rack, solve, read, compare.",
                }
            ),
            learn.derivations(learn.bank.derived("s09")),
        ]
    )


if __name__ == "__main__":
    app.run()
