---
title: "Study notes: Sweeping the travel"
kind: study-notes
generated_from: notebooks/suspension/s05_sweeping_the_travel.py
source_hash: 891bb41555ff6974
chapter: 1
section: "1.4"
---

:::figure study-notes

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

> **The question.** otkd turns one arm angle into 81 poses and the poses into camber and toe curves. Why does each pose start from the last, how much does a curve move when a hardpoint moves, and what changes if the road drives the corner instead of the arm?

> **By the end you can:**
>
> - describe a sweep as natural-parameter continuation, and say what the warm start buys in iterations and in which root Newton finds
> - read otkd's `branch_changed` flag for what it measures, and check a suspect frame
> - define camber, toe, track change, instant centre and roll centre from a pose, and find each in `analysis/outputs.py`
> - differentiate a re-solved curve with respect to a hardpoint by finite differences and by the implicit-function theorem, and say which costs less
> - say what driving ride height changes in the problem, and what it does not
>
> **Assumes:** M01 (step choice), M02 (Newton, basins), M03 (LU, SVD), S01–S04 (the corner, its rows, otkd's API).
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-cdcec8fcd0" data-nb-payload="{&quot;id&quot;:&quot;pred-cdcec8fcd0&quot;,&quot;answer&quot;:3,&quot;revisit&quot;:&quot;s05 §3&quot;}" markdown="1">

**Predict first.** Try first: otkd sweeps the lower arm from $-0.10$ to $+0.10$ rad, but with **2 frames** instead of 81. Frame 2 is solved from frame 1's pose, 0.2 rad away. What does otkd report for frame 2?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-cdcec8fcd0" value="0"><span>No pose: Newton fails to converge</span></label>
  <label class="nb-option"><input type="radio" name="pred-cdcec8fcd0" value="1"><span>The right pose, not flagged</span></label>
  <label class="nb-option"><input type="radio" name="pred-cdcec8fcd0" value="2"><span>The other assembly, flagged branch_changed</span></label>
  <label class="nb-option"><input type="radio" name="pred-cdcec8fcd0" value="3"><span>The right pose, flagged branch_changed</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Newton converges in four iterations: the basin of the design assembly is wide. A failure would raise SolverError, not return a frame.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The pose is right, but the flag does not measure rightness. It measures how far each body moved from its seed, and 0.2 rad of arm moves the upper arm's frame origin more than 0.05 m.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Leaving the design assembly needs a far larger step for this corner, over a radian (§2). This step lands on the design assembly; the flag is a false alarm.

</div>
<div class="nb-why" data-nb-opt="3" hidden markdown="1">

The step stays inside Newton's basin, so the pose is the 81-frame sweep's last pose to round-off. But the upper arm's frame origin moved more than 0.05 m, so the distance test fires: a false alarm.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: The right pose, flagged branch_changed.** The step stays inside Newton's basin, so the pose is the 81-frame sweep's last pose to round-off. But the upper arm's frame origin moved more than 0.05 m, so the distance test fires: a false alarm.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s04 §2&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s03 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s01 §1&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Which null space of the constraint Jacobian $J$ holds the motions the joints allow?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q0" value="0"><span>The left null space: combinations u of rows with u J = 0</span></label>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q0" value="1"><span>Neither: a free motion shows as a zero singular value</span></label>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q0" value="2"><span>The right null space: motions dq with J dq = 0</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That space is over the rows: a weighted sum of equations that says nothing. Its dimension $m - r$ is the redundancy, not the mobility.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Only if the matrix is square or wide enough to list it. The $20 \times 21$ hinge matrix has one free motion and no zero singular value.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A motion that changes no row to first order is a vector $v$ with $Jv = 0$. Its dimension $n - r$ is the mobility.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** A consistent redundant model is solved with different row weights. What changes?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q1" value="0"><span>Only the residual floor, which scales with the weights</span></label>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q1" value="1"><span>The solution, because the weights move the compromise</span></label>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q1" value="2"><span>Nothing that matters: the same pose, perhaps a different iteration path</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The floor is round-off in every weighting, because the rows can all be met.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

With a consistent model there is no compromise: the exact solution makes every row zero, and zero times any weight is zero.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The zero-residual point is the minimum for every positive weighting. Weights change the conditioning and the path, not where the iteration ends.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The axle's outboard unit vector has $n_z = -0.0157$. With otkd's convention $\text{camber} = \arcsin(-n_z)$, the camber is

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q2" value="0"><span>about +0.9 degrees: the top of the wheel leans out</span></label>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q2" value="1"><span>about 89 degrees, the angle between the axle and the vertical</span></label>
  <label class="nb-option"><input type="radio" name="quiz-0d003008d5-q2" value="2"><span>about -0.9 degrees: the top of the wheel leans in</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-0d003008d5-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\arcsin(0.0157) = 0.90°$. The outboard end of the axle dips, so the wheel plane tips its top outboard: positive camber.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Camber is the wheel plane's tilt from vertical, which equals the axle's tilt from horizontal, a small angle near zero.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The sign is the trap. A dipping outboard axle end tips the top of the wheel out, which this chapter calls positive.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. The right null space: motions dq with J dq = 0.** A motion that changes no row to first order is a vector $v$ with $Jv = 0$. Its dimension $n - r$ is the mobility.

**2. Nothing that matters: the same pose, perhaps a different iteration path.** The zero-residual point is the minimum for every positive weighting. Weights change the conditioning and the path, not where the iteration ends.

**3. about +0.9 degrees: the top of the wheel leans out.** $\arcsin(0.0157) = 0.90°$. The outboard end of the axle dips, so the wheel plane tips its top outboard: positive camber.

</details>

</div>

## 1. A sweep is a sequence of solves

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the geometry $g$ (fixed) and the drive grid $\theta_k = \theta_0 + k\,\Delta\theta$, find poses $q_k$ with $r(q_k, \theta_k) = 0$ for every $k$, each by Newton seeded from $q_{k-1}$; and measure how far a seed lies from the converged pose, for the previous-pose and the tangent predictors, as a function of $\Delta\theta$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\theta$ | $[-0.10,\ 0.10]$ | lower-arm angle, the drive (rad) |
| $k$ | $\{0, \dots, N-1\}$ | frame index |
| $N$ | $\{2, 3, 5, 9, 17, 41, 81\}$ | frames in the sweep |
| $\Delta\theta$ | $\mathbb{R}_{>0}$ | step between frames, $0.2/(N-1)$ (rad) |
| $q$ | $\mathbb{R}^{21}$ | pose unknowns: position (m) and unit quaternion of each of `lca`, `uca`, `up` |
| $g$ | $\mathbb{R}^{67}$ | geometry numbers: 10 points, 4 site frames, the tie-rod length (m) |
| $r$ | $\mathbb{R}^{21} \times \mathbb{R} \to \mathbb{R}^{21}$ | the rows: 17 joint, 1 driver, 3 quaternion norms (m, rad, 1) |
| $J_q$ | $\mathbb{R}^{21 \times 21}$ | $\partial r / \partial q$ at a pose |
| $q'$ | $\mathbb{R}^{21}$ | tangent $dq/d\theta$ of the solution path (m/rad, 1/rad) |
| $e$ | $\mathbb{R}_{\ge 0}$ | seed error, $\max_i \lvert q_i - \text{seed}_i \rvert$ (mixed units) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Fixing the geometry $g \in \mathbb{R}^{67}$ reduces the residual $r(q, \theta)$ to a family of 21 equations in 21 pose unknowns $q \in \mathbb{R}^{21}$, parametrised by the lower-arm angle $\theta \in [-0.10, 0.10]$ rad. Discretising that interval into $N$ frames gives the grid $\theta_k$ with step $\Delta\theta = 0.2/(N - 1)$ rad, and solving $r(q_k, \theta_k) = 0$ sequentially from the previous pose $q_{k-1}$ traces out the solution path. Differentiating the identity $r(q(\theta), \theta) = 0$ links the Jacobian $J_q$ to the path tangent $q' = dq/d\theta$, letting us compare the seed error $e$ of the previous-pose seed $q_{k-1}$ against the tangent predictor $q_{k-1} + q'\Delta\theta$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q$ — 21 pose unknowns (mixed units)</summary>

Each of the three moving bodies (`lca`, `uca`, `up`) contributes 7 numbers: 3 translation components in metres and 4 dimensionless unit-quaternion components. Because positions and quaternion entries sit in one vector, norms and seed errors on $q$ combine metres and dimensionless numbers.

</details>

<details class="nb-fold" markdown="1">
<summary>$g$ — fixed geometry numbers</summary>

All 67 scalar parameters resolved from `geometry.yaml` (10 points, 4 site frames, and the tie-rod length, in metres and dimensionless frame entries). They stay constant across every frame of a sweep; only the drive $\theta_k$ changes from frame to frame.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$ — the 21 residual rows</summary>

At each drive angle $\theta_k$, $r(q, \theta_k) = 0$ enforces 17 locked joint constraints (metres or dimensionless rotation components), 1 driver row setting the lower-arm angle (rad), and 3 unit-quaternion norm rows (dimensionless). Matching 21 rows to 21 unknowns makes every frame a square nonlinear system.

</details>

<details class="nb-fold" markdown="1">
<summary>$J_q$ and $q&#x27;$ — Jacobian and path tangent</summary>

$J_q = \partial r / \partial q \in \mathbb{R}^{21 \times 21}$ is the derivative of all 21 rows with respect to the pose $q$ at fixed $\theta$. Where $J_q$ is nonsingular, differentiating $r(q(\theta), \theta) = 0$ yields $J_q\,q' = -\partial r / \partial \theta$ for the tangent $q' = dq/d\theta$, in m/rad for positions and 1/rad for quaternion components.

</details>

<details class="nb-fold" markdown="1">
<summary>$e$ — seed error</summary>

The infinity norm $\max_i \lvert q_i - \text{seed}_i \rvert$ between a predictor's starting guess and the converged pose $q$ at the same angle. It measures how close the seed starts in pose space, in mixed units, before Newton iterates.

</details>

</details>

</details>

`double-wishbone/study.yaml` drives the lower arm's angle $\theta$ from
-0.10 to 0.10 rad in 81 frames. Each frame is one
square nonlinear system: 21 rows $r(q, \theta) = 0$ in the 21 pose unknowns $q$ (S02). Solving
them one after another, with $\theta$ as the parameter, is **natural-parameter
continuation**:

$$
\theta_{k+1} = \theta_k + \Delta\theta, \qquad
q_{k+1} = \text{Newton}\big(r(\cdot, \theta_{k+1}),\ \text{seed} = q_k\big).
$$

The seed is the last solution, the simplest **predictor**. How far is it from the answer?
Expand the solution path: $q(\theta + \Delta\theta) = q(\theta) + q'(\theta)\,\Delta\theta +
O(\Delta\theta^2)$. So the previous pose is wrong by $O(\Delta\theta)$, an order-1 predictor
in M01's sense. The tangent $q'$ comes free from differentiating $r(q(\theta), \theta) = 0$:

$$
J_q\, q' + \frac{\partial r}{\partial \theta} = 0
\quad\Rightarrow\quad
q' = -J_q^{-1}\,\frac{\partial r}{\partial \theta},
$$

and seeding from $q_k + q'\Delta\theta$ (an Euler predictor) leaves an $O(\Delta\theta^2)$
error. otkd uses the plain previous pose. The chart measures both seeds' distance from the
converged pose at the design frame, for steps from $10^{-4}$ to $0.3$ rad.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="seed error, max |q − seed| against step Δθ (rad)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁴</text><line x1="206.6" y1="34" x2="206.6" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="206.6" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻³</text><line x1="339.1" y1="34" x2="339.1" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="339.1" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻²</text><line x1="471.7" y1="34" x2="471.7" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="471.7" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="221.6" x2="538" y2="221.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="225.6" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="173.8" x2="538" y2="173.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="177.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="126.1" x2="538" y2="126.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="130.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="78.3" x2="538" y2="78.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="82.3" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,130.0 107.1,124.0 140.3,118.0 173.4,112.1 206.6,106.1 239.7,100.1 272.9,94.1 306.0,88.2 339.1,82.2 372.3,76.2 405.4,70.2 438.6,64.2 471.7,58.2 504.9,51.8 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">previous pose (otkd)</text><polyline points="74.0,230.9 107.1,218.9 140.3,207.0 173.4,195.0 206.6,183.1 239.7,171.1 272.9,159.2 306.0,147.2 339.1,135.3 372.3,123.3 405.4,111.3 438.6,99.2 471.7,87.1 504.9,74.8 538.0,62.2" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="272" y1="16" x2="294" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="300" y="20" font-size="13" class="text-ink">tangent predictor</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step Δθ (rad)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">seed error, max |q − seed|</text></svg>
</div>

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-6ae6bfc858" data-nb-payload="{&quot;id&quot;:&quot;pred-6ae6bfc858&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s05 §1&quot;}" markdown="1">

**Predict first.** The slopes are 1.00 and 2.00: orders 1 and 2. Now go from 81 frames to 5, so the step grows 20 times (0.0025 to 0.05 rad) and the seed error with it. Newton's iterations per frame

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-6ae6bfc858" value="0"><span>stay exactly the same</span></label>
  <label class="nb-option"><input type="radio" name="pred-6ae6bfc858" value="1"><span>rise by about one</span></label>
  <label class="nb-option"><input type="radio" name="pred-6ae6bfc858" value="2"><span>rise about twentyfold</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Close, but the larger seed error does cost an iteration: the count rises from 3 to 4 between 9 and 5 frames.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Quadratic convergence: $e_{k+1} \approx C e_k^2$. A seed 20 times worse needs one more squaring to reach $10^{-12}$. The table shows 3 iterations becoming 4.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That would be a linearly convergent method. Newton squares its error each step, so a 20 times larger start costs about $\log_2$ of one more squaring, not 20 times the work.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: rise by about one.** Quadratic convergence: $e_{k+1} \approx C e_k^2$. A seed 20 times worse needs one more squaring to reach $10^{-12}$. The table shows 3 iterations becoming 4.

</details>

</div>

:::figure nb-s05-sweep

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-6ae6bfc858" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| frames | step (rad) | iterations, frame 1 (from design) | mean iterations, later frames |
|---|---|---|---|
| 2 | 0.2000 | 4 | 4.00 |
| 3 | 0.1000 | 4 | 4.00 |
| 5 | 0.0500 | 4 | 4.00 |
| 9 | 0.0250 | 4 | 3.00 |
| 17 | 0.0125 | 4 | 3.00 |
| 41 | 0.0050 | 4 | 3.00 |
| 81 | 0.0025 | 4 | 3.00 |

At 81 frames each later frame needs **3.00** iterations. Frame 1 always starts from the design pose, 0.1 rad away, so it always pays 4. The sweep's cost is set by the number of frames, not by the iterations per frame: halving the frame count halves the work and adds at most one iteration. The single-frame solves behind the chart say the same: from the design pose, the previous-pose seed needs 2 iterations at a step of 1e-04 rad and 5 at 0.32 rad; the tangent seed needs 1 and 4.

So why 81 frames? Not for Newton. For the **curve**: an engineer reads camber at every millimetre of travel, and a figure draws through the frames. The step is set by what you want to read, and the warm start makes small steps nearly free.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When natural-parameter continuation breaks</summary>

- **Assumes:** the pose is a smooth function of the drive with $J_q$ nonsingular along the path, and the step is small next to the distance to the nearest other root.
- **When it fails:** at a fold, where $J_q$ turns singular and the path turns back: past about 1.23 rad of arm angle there is no solution to step to, and Newton stops converging.
- **Check:** read `frame.singular_values[-1]` along the sweep; a smallest singular value falling towards zero, and iteration counts rising, say a fold is near.

</details>

## 2. Why the warm start keeps Newton on one assembly

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a seed pose $q_s$ with $r(q_s, \theta_s) = 0$ on the design assembly and a target angle $\theta_t$, find which solution of $r(q, \theta_t) = 0$ damped Newton reaches from $q_s$ within $K$ iterations: one on $A_0$, one on $A_1$, or none.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\theta_s$ | $[-0.8,\ 0]$ | seed angle (rad); $\theta_s = 0$ is the design pose |
| $\theta_t$ | $\{0.5,\ 0.8\}$ | target angle (rad) |
| $q_s$ | $\mathbb{R}^{21}$ | seed pose, the solution at $\theta_s$ |
| $r$ | $\mathbb{R}^{21} \times \mathbb{R} \to \mathbb{R}^{21}$ | the 21 rows (m, rad, 1) |
| $A_0,\ A_1$ | $\subset \mathbb{R}^{21}$ | the design assembly and the other assembly: solution sets, one pose per angle |
| $\ell$ | $\text{line in } \mathbb{R}^3$ | kingpin axis, through the ball joints `lbj` and `ubj` (m) |
| $t_i,\ t_o$ | $\mathbb{R}^3$ | tie-rod inner end `tri` (chassis) and outer end `tro` (upright) (m) |
| $L$ | $\mathbb{R}_{>0}$ | tie-rod length, the design separation $\lVert t_o - t_i \rVert$ (m) |
| $K$ | $60$ | Newton's iteration limit in `solvers/newton.py` |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

At any target angle $\theta_t$, the 21 equations $r(q, \theta_t) = 0$ admit two valid poses, one on the design assembly $A_0$ and one on the other assembly $A_1$, arising from the two intersections of the upright's kingpin circle about $\ell$ with the tie-rod sphere of radius $L$ centred at $t_i$. Seeding damped Newton with a converged design-assembly pose $q_s$ from an angle $\theta_s$ tests which root's basin of attraction holds $q_s$, or whether Newton fails to converge within $K = 60$ iterations. Varying $\theta_s$ across $[-0.8, 0]$ rad maps out the regions that land on $A_0$, jump to $A_1$, or fail to converge.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\theta<em>s$, $q</em>s$, and $\theta_t$ — seed versus target</summary>

$q_s \in \mathbb{R}^{21}$ is always a converged solution on $A_0$ at the seed angle $\theta_s \in [-0.8, 0]$ rad (with $\theta_s = 0$ giving the design pose). Newton then solves $r(q, \theta_t) = 0$ at the target angle $\theta_t \in \{0.5, 0.8\}$ rad, so the step in angle is $\theta_t - \theta_s$ rad.

</details>

<details class="nb-fold" markdown="1">
<summary>$A<em>0$ and $A</em>1$ — the two assemblies</summary>

Both sets are solution branches of the same 21 equations $r(q, \theta) = 0$, each containing one pose per arm angle. $A_0$ is the branch holding the car's design pose; $A_1$ is the second mathematical solution where the upright flips to the other intersection of the tie-rod constraint.

</details>

<details class="nb-fold" markdown="1">
<summary>$\ell$, $t<em>i$, $t</em>o$, and $L$ — geometry of the second root</summary>

Once the arms place `lbj` and `ubj`, the upright can only spin about the kingpin line $\ell$ through them, so its outer tie-rod end $t_o$ lies on a circle. The tie-rod constraint demands $\lVert t_o - t_i \rVert = L$ (a sphere about the chassis point $t_i$), and a circle meets a sphere in up to two points.

</details>

<details class="nb-fold" markdown="1">
<summary>$K$ — Newton&#x27;s iteration cap</summary>

The hard limit of 60 iterations in `solvers/newton.py`, with line-search damping. If the residual has not met tolerance within $K$ steps, otkd raises `SolverError` rather than returning an unconverged pose.

</details>

</details>

</details>

The corner has two **assemblies** at every arm angle. The upright is pinned to the arms
at two ball joints, so once the arms are placed it can only spin about the line through
them (the kingpin axis). The tie-rod's outer end then lies on a circle about that line,
and the tie rod demands that it lie on a sphere about the inner end. A circle meets a
sphere in two points: the design assembly and a second one. Both satisfy all 21 rows;
only one is a car. Newton finds whichever root's basin holds the seed (M02).

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-5455ea983b" data-nb-payload="{&quot;id&quot;:&quot;pred-5455ea983b&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §2&quot;}" markdown="1">

**Predict first.** From the design pose (θ = 0), solve one frame at θ = 0.8 rad: eight times the sweep's half-travel in angle, 301 mm of wheel-centre travel. Newton

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-5455ea983b" value="0"><span>lands on the other assembly</span></label>
  <label class="nb-option"><input type="radio" name="pred-5455ea983b" value="1"><span>fails to converge</span></label>
  <label class="nb-option"><input type="radio" name="pred-5455ea983b" value="2"><span>lands on the design assembly</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A long step does not by itself switch assemblies: the other assembly is the upright turned through more than two radians, and Newton with a line search does not get there from the design pose.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The step is large, but the damped Newton in `solvers/newton.py` halves any step that does not reduce the residual, and from the design pose that is enough.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It does, in 7 iterations: the design assembly's basin around the design pose is wide for this corner. The other assembly is far away in pose space.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: lands on the design assembly.** It does, in 7 iterations: the design assembly's basin around the design pose is wide for this corner. The other assembly is far away in pose space.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-5455ea983b" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

One frame, seeded from the design pose at 0.8 rad: 7 iterations, and the pose matches the continuation path (0.01 rad steps) to 7.2e-14 in every body's rotation and position. The basin is wide here. To leave it the seed must come from far on the other side of the travel, which is what the strip below does.

</details>

</div>

Seed Newton from the design-assembly pose at angle $\theta_s$ and ask for the frame at
$\theta = 0.5$ rad, using otkd's own sweep with a two-value `table` law. The step is
$0.5 - \theta_s$, from 0.5 to 1.3 rad. Each dot is one such two-frame sweep, coloured
by where frame 2 landed.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 140" role="img" aria-label="step from the seed, 0.5 − θs (rad) by outcome"><line x1="123.0" y1="22" x2="123.0" y2="98" class="fig-grid" stroke-width="1.2"/><text x="115" y="38.0" text-anchor="end" font-size="12" class="text-ink">design assembly</text><rect x="123.0" y="27.0" width="164.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="292.2" y="38.0" text-anchor="start" font-size="11" class="text-ink">0.5</text><text x="115" y="62.0" text-anchor="end" font-size="12" class="text-ink">no convergence</text><rect x="123.0" y="51.0" width="381.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="62.0" text-anchor="start" font-size="11" class="text-ink">1.16</text><text x="115" y="86.0" text-anchor="end" font-size="12" class="text-ink">other assembly</text><rect x="123.0" y="75.0" width="374.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="502.4" y="86.0" text-anchor="start" font-size="11" class="text-ink">1.14</text><text x="313.5" y="130" text-anchor="middle" font-size="13" class="text-ink">step from the seed, 0.5 − θs (rad)</text></svg>
</div>

Seed -0.64 rad, step 1.14 rad. Frame 2: **other assembly**, 30 iterations. Camber 15.41° and toe 139.61°, against -8.90° and -4.04° on the design assembly. The arms differ from the design assembly's by 8.1e-16; the upright is turned 2.55 rad.

Over the strip: design assembly 22, no convergence 3, other assembly 1. Every escape needs a step of at least 1.14 rad, and the outcomes interleave: near a basin boundary a slightly different seed gives a different answer (M02). A sweep with 81 frames takes steps of 0.0025 rad, 456 times smaller than the smallest step here that escaped.

## 3. otkd's branch test, and what it cannot tell

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given consecutive frames of a sweep, the seed $q_{k-1}$ and the solution $q_k$, otkd sets $b_k = 1$ when some body $B$ has $\phi_B > \phi_{\max}$ or $\lVert p_B(q_k) - p_B(q_{k-1}) \rVert > d_{\max}$. Decide whether $b_k = 1$ means $q_k$ lies on a different assembly from $q_{k-1}$, and whether $b_k = 0$ means it does not.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $B$ | $\{\texttt{lca}, \texttt{uca}, \texttt{up}\}$ | the moving bodies |
| $(p_B, R_B)$ | $\mathbb{R}^3 \times SO(3)$ | body pose: where the body carries the world origin (m), and its rotation |
| $\phi_B$ | $[0, \pi]$ | angle of $R_B(q_k)^{\mathsf T} R_B(q_{k-1})$ (rad) |
| $\phi_{\max},\ d_{\max}$ | $\mathbb{R}_{>0}$ | thresholds `_JUMP_ANGLE` (rad) and `_JUMP_DISTANCE` (m) |
| $b_k$ | $\{0, 1\}$ | `branch_changed` of frame $k$ |
| $\theta$ | $[0,\ 1.22]$ | lower-arm angle for the long sweep (rad), steps of 0.01 rad |
| $\sigma_{\min}$ | $\mathbb{R}_{\ge 0}$ | smallest singular value of $J_q$ at a frame |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

After frame $k$ converges from seed $q_{k-1}$ to pose $q_k$, otkd unpacks each moving body $B$'s translation and rotation $(p_B, R_B) \in \mathbb{R}^3 \times SO(3)$ at both poses and computes the relative rotation angle $\phi_B$ and origin displacement $\lVert p_B(q_k) - p_B(q_{k-1}) \rVert$. Comparing those two quantities against the fixed thresholds $\phi_{\max}$ and $d_{\max}$ sets the binary flag $b_k \in \{0, 1\}$. Extending the sweep in $\theta$ out to $1.22$ rad while tracking the smallest singular value $\sigma_{\min}$ of $J_q$ then shows how approaching a singular Jacobian interacts with this step-size test.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$(p<em>B, R</em>B)$ — what $p_B$ actually tracks</summary>

Each body's pose pairs a position vector $p_B \in \mathbb{R}^3$ (m) with a rotation matrix $R_B \in SO(3)$ built from its unit quaternion. Because a body's local frame coincides with the world frame at the design pose, $p_B(q)$ is where body $B$ has carried the world origin, not a joint or centroid on the body.

</details>

<details class="nb-fold" markdown="1">
<summary>$\phi_B$ — relative rotation angle</summary>

The geodesic angle in $[0, \pi]$ rad between $R_B(q_k)$ and $R_B(q_{k-1})$, from $\cos\phi_B = (\operatorname{tr}(R_B(q_k)^{\mathsf T} R_B(q_{k-1})) - 1)/2$. It measures how far body $B$ turned in one frame step, independent of its translation $p_B$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\phi<em>{\max}$ and $d</em>{\max}$ — step thresholds</summary>

Constants `_JUMP_ANGLE` (rad) and `_JUMP_DISTANCE` (m) in `solvers/sweep.py`. Exceeding either threshold on any single moving body $B \in \{\texttt{lca}, \texttt{uca}, \texttt{up}\}$ sets $b_k = 1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$b<em>k$ — the <code>branch</em>changed</code> flag</summary>

A per-frame boolean ($0$ or $1$) recorded by the sweep; setting $b_k = 1$ never stops or alters the solve. This section tests what $b_k = 1$ and $b_k = 0$ can and cannot establish about staying on one assembly.

</details>

<details class="nb-fold" markdown="1">
<summary>$\sigma_{\min}$ — distance to a singular Jacobian</summary>

The smallest singular value of $J_q \in \mathbb{R}^{21 \times 21}$ at frame $k$, in mixed residual-to-pose units. As $\sigma_{\min} \to 0$, $J_q$ approaches singularity and the path tangent $q' = -J_q^{-1}\partial r/\partial\theta$ grows rapidly per unit step in $\theta$.

</details>

</details>

</details>

Back to the opening prediction: the sweep from $-0.10$ to $+0.10$ rad with 2 frames, so
frame 2 is seeded from a pose 0.2 rad away.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-cdcec8fcd0" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

Frame 2 took 4 iterations and converged to a pose within 4.8e-13 of the 81-frame sweep's last frame: the same assembly. It is flagged `branch_changed` all the same (at θ = 0.10 rad). The flag fired on a correct frame.

</details>

</div>

The test is `_jumped` in `solvers/sweep.py`. For every body it compares the solved pose
with the seed: the angle $\phi$ of the relative rotation, from
$\cos\phi = (\operatorname{tr}(R_{\text{solved}}^{\mathsf T} R_{\text{seed}}) - 1)/2$,
against 0.25 rad, and the distance between the two body positions
$p$ against 0.05 m. Either one over raises the flag; nothing stops
the sweep (`problem-mapping.md` §7: recorded, never raised).

What is $p$? A body's local frame *is* the world frame at the design position
(`config/geometry.py`), so $p$ is where the body has carried the **world origin**. The
upper arm's hinge line passes 0.608 m from the world origin, so turning that arm
by $\phi$ moves its $p$ by about 0.608 m times $\phi$. From the design pose the
flag first fires at a lower-arm step of **0.06 rad**: the upper arm turns
0.0828 rad, and 0.608 × 0.0828 = 0.0503 m against
the measured 0.0503 m, just over the threshold. That frame agrees with a fine
continuation to 3.0e-12: a false alarm. The distance test is in metres at a
point chosen by where the model's origin happens to be.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.sweep._jumped` — `solvers/otkd/src/open_textbook/otkd/solvers/sweep.py:251`</summary>

The whole branch test: one pose comparison per body.

```python
def _jumped(problem: Problem, q: np.ndarray, seed: np.ndarray) -> bool:
    a = problem.poses(q)
    b = problem.poses(seed)
    for body in a:
        delta = a[body][1].T @ b[body][1]
        angle = float(np.arccos(np.clip((np.trace(delta) - 1.0) / 2.0, -1.0, 1.0)))
        if angle > _JUMP_ANGLE or np.linalg.norm(a[body][0] - b[body][0]) > _JUMP_DISTANCE:
            return True
    return False
```

</details>

The flag has a second blind side. Sweep on past the travel, from 0 to 1.22
rad in 0.01 rad steps. As $\theta$ grows the smallest singular value of $J_q$ falls
towards zero: a **fold** is near, where two solutions of the rows merge and the path in
$\theta$ turns back. Close to it the pose moves fast for each step in $\theta$, so a
step that was harmless at design now moves the upright over 0.05 m.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="smallest singular value of J against lower-arm angle θ (rad)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.305</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.61</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.915</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.22</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">0.00577</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.0272</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.0486</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.07</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.0914</text><polyline points="74.0,47.8 77.8,47.5 81.6,47.2 85.4,46.9 89.2,46.6 93.0,46.3 96.8,46.1 100.6,45.9 104.4,45.7 108.2,45.6 112.0,45.4 115.8,45.3 119.6,45.3 123.4,45.2 127.2,45.2 131.0,45.1 134.9,45.2 138.7,45.2 142.5,45.2 146.3,45.3 150.1,45.4 153.9,45.5 157.7,45.7 161.5,45.8 165.3,46.0 169.1,46.2 172.9,46.5 176.7,46.7 180.5,47.0 184.3,47.3 188.1,47.6 191.9,47.9 195.7,48.2 199.5,48.6 203.3,49.0 207.1,49.4 210.9,49.8 214.7,50.3 218.5,50.7 222.3,51.2 226.1,51.7 229.9,52.2 233.7,52.7 237.5,53.3 241.3,53.8 245.1,54.4 249.0,55.0 252.8,55.7 256.6,56.3 260.4,56.9 264.2,57.6 268.0,58.3 271.8,59.0 275.6,59.8 279.4,60.5 283.2,61.3 287.0,62.1 290.8,62.9 294.6,63.8 298.4,64.6 302.2,65.5 306.0,66.5 309.8,67.4 313.6,68.4 317.4,69.4 321.2,70.5 325.0,71.6 328.8,72.7 332.6,73.9 336.4,75.2 340.2,76.5 344.0,77.8 347.8,79.2 351.6,80.7 355.4,82.2 359.2,83.8 363.0,85.5 366.9,87.3 370.7,89.1 374.5,91.0 378.3,93.0 382.1,95.0 385.9,97.2 389.7,99.4 393.5,101.7 397.3,104.1 401.1,106.5 404.9,109.0 408.7,111.6 412.5,114.2 416.3,116.9 420.1,119.6 423.9,122.4 427.7,125.3 431.5,128.2 435.3,131.1 439.1,134.0 442.9,137.0 446.7,140.0 450.5,143.1 454.3,146.2 458.1,149.3 461.9,152.4 465.7,155.6 469.5,158.7 473.3,162.0 477.1,165.2 481.0,168.5 484.8,171.8 488.6,175.1 492.4,178.6 496.2,182.0 500.0,185.5 503.8,189.2 507.6,192.9 511.4,196.7 515.2,200.6 519.0,204.8 522.8,209.1 526.6,213.8 530.4,218.8 534.2,224.4 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">lower-arm angle θ (rad)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">smallest singular value of J</text></svg>
</div>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="upright&#x27;s p moved this step (m) against lower-arm angle θ (rad)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.305</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.61</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.915</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.22</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.00584</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.0214</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.0487</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.0759</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.103</text><polyline points="74.0,230.9 77.8,224.9 81.6,224.9 85.4,225.0 89.2,225.1 93.0,225.1 96.8,225.2 100.6,225.2 104.4,225.3 108.2,225.4 112.0,225.4 115.8,225.5 119.6,225.5 123.4,225.6 127.2,225.7 131.0,225.7 134.9,225.8 138.7,225.8 142.5,225.9 146.3,226.0 150.1,226.0 153.9,226.1 157.7,226.2 161.5,226.2 165.3,226.3 169.1,226.3 172.9,226.4 176.7,226.5 180.5,226.5 184.3,226.6 188.1,226.6 191.9,226.7 195.7,226.8 199.5,226.8 203.3,226.9 207.1,226.9 210.9,226.9 214.7,227.0 218.5,227.0 222.3,227.0 226.1,227.1 229.9,227.1 233.7,227.1 237.5,227.1 241.3,227.1 245.1,227.1 249.0,227.1 252.8,227.1 256.6,227.0 260.4,227.0 264.2,226.9 268.0,226.8 271.8,226.7 275.6,226.6 279.4,226.5 283.2,226.4 287.0,226.3 290.8,226.1 294.6,225.9 298.4,225.8 302.2,225.6 306.0,225.3 309.8,225.1 313.6,224.9 317.4,224.6 321.2,224.3 325.0,224.0 328.8,223.7 332.6,223.4 336.4,223.0 340.2,222.7 344.0,222.3 347.8,221.9 351.6,221.4 355.4,221.0 359.2,220.5 363.0,220.0 366.9,219.5 370.7,218.9 374.5,218.4 378.3,217.7 382.1,217.1 385.9,216.4 389.7,215.7 393.5,215.0 397.3,214.2 401.1,213.4 404.9,212.5 408.7,211.6 412.5,210.7 416.3,209.7 420.1,208.6 423.9,207.5 427.7,206.4 431.5,205.2 435.3,203.9 439.1,202.5 442.9,201.1 446.7,199.6 450.5,198.0 454.3,196.3 458.1,194.5 461.9,192.7 465.7,190.7 469.5,188.5 473.3,186.3 477.1,183.9 481.0,181.3 484.8,178.5 488.6,175.6 492.4,172.3 496.2,168.8 500.0,164.9 503.8,160.6 507.6,155.7 511.4,150.2 515.2,143.8 519.0,136.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">not flagged</text><polyline points="522.8,126.9 526.6,115.2 530.4,100.0 534.2,78.6 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="200" y1="16" x2="222" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="228" y="20" font-size="13" class="text-ink">flagged</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">lower-arm angle θ (rad)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">upright&#x27;s p moved this step (m)</text></svg>
</div>

Flagged frames: θ = 1.18 to 1.22 rad, where σ_min is down to 0.0104 (from 0.0857 at design) and the toe has swung to -79.8°. Are they a different assembly? Continue back from 1.22 rad to 1.10 rad, before the first flag, in 0.01 rad steps: the pose returns to the forward sweep's pose there to 3.1e-15. Same assembly all the way; every flag was a false alarm. One frame further, at 1.25 rad, Newton does not converge: natural-parameter continuation cannot step round a fold. Arc-length continuation, which takes the arc length along the path as the parameter instead of $\theta$, can.

> **Watch out.** Reading `branch_changed` as proof that the solver switched assembly, or its absence as proof that it did not.
>
> Here the flag fired on correct frames twice: a 2-frame sweep, and every step near the fold, where continuing back returned the forward sweep's pose to 3e-15. The converse fails too: the test measures distance, so two assemblies closer than 0.25 rad and 0.05 m, as they become near a fold, can swap without tripping it.
>
> **Check:** refine the step (a real switch survives refinement; a false alarm goes away), or continue back to the design drive and compare with the design pose.

<details class="nb-breaks" markdown="1">
<summary>When the branch test breaks</summary>

- **Assumes:** a step on one assembly moves every body less than 0.25 rad and 0.05 m, and a switch to another assembly moves some body more.
- **When it fails:** a coarse step (0.06 rad from design) or any step near a fold trips it on the same assembly; two assemblies that are close, near a fold, can swap without tripping it.
- **Check:** refine the step and see whether the flag goes; or continue back to the design drive and see whether the design pose comes back.

</details>

## 4. From a pose to the numbers an engineer reads

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a solved pose $q$ and the design reference (heading $\psi_0$, contact point $c_0$, hinge lines), compute camber $\gamma$, toe $\tau$, track change $\Delta t$, instant centre $I$ and roll centre $C$, each a function of $q$; and trace them over the sweep as functions of wheel-centre travel $s$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q$ | $\mathbb{R}^{21}$ | solved pose of a frame |
| $w,\ w_o$ | $\mathbb{R}^3$ | wheel centre `wc` and outer axle point `wco` (m); $x$ outboard, $y$ forward, $z$ up |
| $n$ | $S^2$ | axle unit vector $(w_o - w)/\lVert w_o - w \rVert$ |
| $\gamma$ | $[-90, 90]$ | camber (degrees), positive top outboard |
| $\psi,\ \psi_0$ | $(-180, 180]$ | axle heading in plan view, now and at design (degrees) |
| $\tau$ | $(-180, 180]$ | toe $\psi - \psi_0$, wrapped (degrees), positive toe-in |
| $m,\ c$ | $\mathbb{R}^3$ | axle midpoint and contact point (m) |
| $r$ | $\mathbb{R}_{>0}$ | tyre radius, `scalars.tyre-radius` (m) |
| $\Delta t$ | $\mathbb{R}$ | track change, $c_x - c_{0,x}$ (mm) |
| $I$ | $\mathbb{R}^2$ | instant centre in the front view $(x, z)$ (m) |
| $C$ | $\{0\} \times \mathbb{R}$ | roll centre on the centreline $x = 0$ (m) |
| $s$ | $\mathbb{R}$ | wheel-centre travel, $w_z$ minus its design value (mm) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

From each solved pose $q \in \mathbb{R}^{21}$, otkd evaluates the world positions of the axle points $w, w_o$ and the ball joints, then forms the unit axle vector $n \in S^2$ and the rim contact point $c \in \mathbb{R}^3$ using the tyre radius $r$. Camber $\gamma$ and heading $\psi$ come directly from the components of $n$, with toe $\tau = \psi - \psi_0$ and track change $\Delta t = c_x - c_{0,x}$ referenced to design; meanwhile the projected arm lines meet at the instant centre $I$, and the line from $c$ through $I$ crosses $x = 0$ at the roll centre $C$. Plotting all five outputs against wheel-centre travel $s$ turns a sequence of 21-dimensional poses into the curves an engineer reads.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$w$, $w_o$, and $n$ — axle points and unit vector</summary>

$w$ (`wc`) is the wheel centre and $w_o$ (`wco`) lies further outboard along the spindle, both in metres in the chassis frame ($x$ outboard, $y$ forward, $z$ up). Normalising $w_o - w$ gives the dimensionless unit vector $n \in S^2$ from which camber and toe are read.

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma$, $\psi$, and $\tau$ — camber versus toe</summary>

Camber $\gamma = \arcsin(-n_z)$ (degrees) measures vertical tilt (positive top outboard), whereas heading $\psi = \operatorname{atan2}(n_y, n_x)$ (degrees) measures direction in plan view. Toe $\tau = \psi - \psi_0$ is wrapped to $(-180, 180]$ degrees and records the heading change from design (positive toe-in on this right-hand corner).

</details>

<details class="nb-fold" markdown="1">
<summary>$m$, $r$, $c$, and $\Delta t$ — rim contact point and track change</summary>

With no road body in the model, the contact point $c$ sits one tyre radius $r$ (`scalars.tyre-radius`, m) below the axle midpoint $m = (w + w_o)/2$ in the wheel plane. Track change $\Delta t = c_x - c_{0,x}$ is reported in millimetres ($1000\times$ the change in metres) and tracks sideways movement of $c$.

</details>

<details class="nb-fold" markdown="1">
<summary>$I$ and $C$ — instant centre and roll centre</summary>

Both live in the front $(x, z)$ view in metres: $I \in \mathbb{R}^2$ is where the two arm lines meet in the front plane, and $C \in \{0\} \times \mathbb{R}$ is where the line from $c$ through $I$ crosses the centreline $x = 0$. The roll-centre height plotted below is $C_z - c_{0,z}$, converted to millimetres.

</details>

<details class="nb-fold" markdown="1">
<summary>$s$ — wheel-centre travel</summary>

Defined as $1000\,(w_z - w_{0,z})$ in millimetres, so $s = 0$ at design, positive in bump and negative in droop. Using $s$ instead of $\theta$ on the horizontal axis lets curves be compared across different drive laws.

</details>

</details>

</details>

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

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.analysis.outputs.compute` — `solvers/otkd/src/open_textbook/otkd/analysis/outputs.py:84`</summary>

```python
def compute(problem: Problem, q: np.ndarray, reference: Reference) -> Outputs:
    poses = problem.poses(q)
    points = problem.world_points(q)
    p_ref, r_ref = poses[problem.resolved.reference]

    def to_ref(point: np.ndarray) -> np.ndarray:
        return r_ref.T @ (point - p_ref)

    axle = _axle(problem, points)
    heading = float(np.arctan2(axle[1], axle[0]))
    toe = float(
        np.degrees(np.arctan2(np.sin(heading - reference.heading), np.cos(heading - reference.heading)))
    )
    camber = float(np.degrees(np.arcsin(np.clip(-axle[2], -1.0, 1.0))))
    contact = to_ref(_contact(problem, points, poses, axle, reference.tyre_radius))
    track = float(contact[0] - reference.contact[0])

    ic = None
    rc = None
    if reference.lines is not None:
        structure = _front_view(problem)
        assert structure is not None
        lbj, _, ubj, _ = structure
        lower = to_ref(points[lbj])
        upper = to_ref(points[ubj])
        ic = _intersect(
            (
                np.array([lower[0], lower[2]]),
                np.array([reference.lines[0][1][0] - lower[0], reference.lines[0][1][2] - lower[2]]),
            ),
            (
                np.array([upper[0], upper[2]]),
                np.array([reference.lines[1][1][0] - upper[0], reference.lines[1][1][2] - upper[2]]),
            ),
        )
        if ic is not None:
            rc = _roll_centre(contact, ic)

    return Outputs(
        camber=camber,
        toe=toe,
        ic=ic,
        rc=rc,
        track=track,
        # Always reported: the solved patch where there is a road, the lowest point of the
        # wheel where there is not. A figure wants it either way.
        contact=(float(contact[0]), float(contact[2])),
    )
```

</details>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.analysis.outputs._contact` — `solvers/otkd/src/open_textbook/otkd/analysis/outputs.py:168`</summary>

```python
def _contact(
    problem: Problem,
    points: dict[str, np.ndarray],
    poses: dict[str, tuple[np.ndarray, np.ndarray]],
    axle: np.ndarray,
    radius: float,
) -> np.ndarray:
    a, b = problem.resolved.axle
    centre = 0.5 * (points[a] + points[b])
    road = problem.resolved.road
    if road is not None:
        for joint in problem.resolved.joints.values():
            if joint.family == "plane" and joint.a == road:
                p_a, r_a = poses[joint.a]
                site = problem.resolved.sites[joint.from_]
                normal = _unit(r_a @ site.normal)
                distance = float(normal @ (centre - (p_a + r_a @ site.origin)))
                return centre - distance * normal
    down = -np.array([0.0, 0.0, 1.0])
    in_plane = down - float(down @ axle) * axle
    return centre + radius * _unit(in_plane)
```

</details>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.analysis.outputs._roll_centre` — `solvers/otkd/src/open_textbook/otkd/analysis/outputs.py:271`</summary>

```python
def _roll_centre(contact: np.ndarray, ic: tuple[float, float]) -> tuple[float, float] | None:
    x_c, z_c = float(contact[0]), float(contact[2])
    x_i, z_i = ic
    if abs(x_i - x_c) < 1e-12:
        return None
    t = (0.0 - x_c) / (x_i - x_c)
    return (0.0, float(z_c + t * (z_i - z_c)))
```

</details>

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-d007536b07" data-nb-payload="{&quot;id&quot;:&quot;pred-d007536b07&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §4&quot;}" markdown="1">

**Predict first.** Over the sweep the wheel centre rises 85.0 mm. The roll centre

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-d007536b07" value="0"><span>stays within a few millimetres: it is a property of the linkage</span></label>
  <label class="nb-option"><input type="radio" name="pred-d007536b07" value="1"><span>rises with the wheel, about millimetre for millimetre</span></label>
  <label class="nb-option"><input type="radio" name="pred-d007536b07" value="2"><span>falls, by roughly three quarters of the wheel&#x27;s rise</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It is a property of the linkage *and its pose*. Both lines that make the instant centre rotate with the arms, so it moves 65.7 mm over the travel.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The opposite way: as the wheel rises the arms tilt so that their lines meet lower, and the roll centre falls 65.7 mm.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It falls 65.7 mm, from 52.2 mm to -13.5 mm above the ground: 0.77 mm per mm of wheel travel. The instant centre swings down and towards the wheel as the arms rotate, and the roll centre follows.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: falls, by roughly three quarters of the wheel's rise.** It falls 65.7 mm, from 52.2 mm to -13.5 mm above the ground: 0.77 mm per mm of wheel travel. The instant centre swings down and towards the wheel as the arms rotate, and the roll centre follows.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-d007536b07" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="camber (°) against wheel-centre travel (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-42.4</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-21.2</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.0635</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">21.3</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">42.5</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-1.25</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.683</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-0.115</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.453</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.02</text><polyline points="74.0,45.1 79.8,47.0 85.5,48.8 91.3,50.6 97.1,52.5 102.8,54.4 108.6,56.2 114.4,58.1 120.2,60.0 125.9,62.0 131.7,63.9 137.5,65.8 143.3,67.8 149.1,69.7 154.9,71.7 160.6,73.7 166.4,75.7 172.2,77.7 178.0,79.7 183.8,81.8 189.6,83.8 195.4,85.9 201.2,88.0 207.0,90.1 212.8,92.2 218.6,94.3 224.4,96.4 230.2,98.5 236.0,100.7 241.8,102.8 247.6,105.0 253.4,107.2 259.2,109.4 265.0,111.6 270.8,113.9 276.6,116.1 282.4,118.3 288.2,120.6 294.0,122.9 299.8,125.2 305.7,127.5 311.5,129.8 317.3,132.1 323.1,134.5 328.9,136.8 334.7,139.2 340.5,141.6 346.3,144.0 352.1,146.4 358.0,148.8 363.8,151.3 369.6,153.7 375.4,156.2 381.2,158.7 387.0,161.1 392.8,163.7 398.6,166.2 404.5,168.7 410.3,171.3 416.1,173.8 421.9,176.4 427.7,179.0 433.5,181.6 439.3,184.2 445.1,186.8 450.9,189.5 456.7,192.1 462.6,194.8 468.4,197.5 474.2,200.2 480.0,202.9 485.8,205.6 491.6,208.4 497.4,211.1 503.2,213.9 509.0,216.7 514.8,219.5 520.6,222.3 526.4,225.1 532.2,228.0 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">otkd, solved here</text><polyline points="74.0,45.1 97.1,52.5 120.2,60.0 143.3,67.8 166.4,75.7 189.6,83.8 212.8,92.2 236.0,100.7 259.2,109.4 282.4,118.4 305.7,127.5 328.9,136.8 352.1,146.4 375.4,156.2 398.6,166.2 421.9,176.4 445.1,186.8 468.4,197.5 491.6,208.4 514.8,219.5 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="248" y1="16" x2="270" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="276" y="20" font-size="13" class="text-ink">book payload</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">wheel-centre travel (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">camber (°)</text></svg>
</div>

<!-- table:cards -->

| output | droop (-42.4 mm) | design | bump (+42.5 mm) | max gap to payload |
|---|---|---|---|---|
| camber (°) | 0.8992 | 0.0000 | -1.1287 | 5.0e-05 |
| toe (°) | 0.6514 | 0.0000 | -0.6224 | 4.9e-05 |
| track (mm) | -2.9497 | 0.0000 | -1.2005 | 4.9e-04 |
| rc height (mm) | 52.1794 | 18.4880 | -13.5364 | 4.9e-04 |
| ic x (m) | -2.2892 | -1.6223 | -1.1438 | 4.9e-07 |

The last column compares this notebook's live solve with the book's committed payload frame by frame; the payload rounds angles to 4 decimals, so a gap below 5e-05 degrees is agreement. "rc height" is above the ground, the contact point's height at design (120 mm in model coordinates). At design it is 18.5 mm; Section 1.2's front-view table gives 19 mm. The instant centre at design is 1.62 m across the centreline, 2.43 m from the contact point in x; it sits so far out because the arms are nearly parallel.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When the front-view instant centre breaks</summary>

- **Assumes:** both hinge axes are perpendicular to the front view, so each arm's motion is a rotation in that view.
- **When it fails:** with tilted axes it is an approximation of order the tilt; with parallel lines there is no intersection and `ic` and `rc` are `None`.
- **Check:** look at the hinge directions in `geometry.yaml`, and treat `None` as a result: the arms are parallel in front view at that frame.

</details>

## 5. Sensitivity by finite differences

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the design geometry $g_0$ and the re-solved toe curve $\tau(s; \Delta)$ when the height of `tri` changes by $\Delta$, find the derivative $y'(0)$ of the full-bump toe $y(h)$ by the central difference $D(h)$, and the step $h$ that makes $D(h)$ most accurate.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $g_0,\ g(h)$ | $\mathbb{R}^{67}$ | geometry numbers; $g(h)$ has `point.tri.2` $+ h$ and the tie-rod length reset to $\lVert t_o - t_i \rVert$ (m) |
| $\Delta$ | $\{-10, -5, 0, 5, 10\}$ | height change of `tri` for whole re-solved sweeps (mm) |
| $s$ | $\mathbb{R}$ | wheel-centre travel (mm) |
| $\tau(s; \Delta)$ | $\mathbb{R}$ | toe at travel $s$ on the geometry moved by $\Delta$ (degrees) |
| $y$ | $\mathbb{R} \to \mathbb{R}$ | toe at the full-bump frame ($\theta = 0.1$ rad) after re-solving with $g(h)$ (degrees) |
| $h$ | $[10^{-10},\ 10^{-1}]$ | finite-difference step (m) |
| $D(h)$ | $\mathbb{R}$ | $(y(h) - y(-h))/2h$ (degrees per m) |
| $\epsilon$ | $\approx 2.2 \times 10^{-16}$ | machine epsilon (M01) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Perturbing the height coordinate of `tri` in the design geometry $g_0 \in \mathbb{R}^{67}$ by $\Delta$ (in mm for whole-sweep plots) or $\pm h$ (in m for derivatives), and resetting the tie-rod length to the new design separation, produces a modified geometry $g(h)$ and a re-solved toe curve $\tau(s; \Delta)$. Fixing the drive at the full-bump frame ($\theta = 0.1$ rad) defines the scalar function $y(h)$ of toe (degrees) against the perturbation $h$ (m). Forming the central difference $D(h) = (y(h) - y(-h))/(2h)$ estimates $y'(0)$ in degrees per metre, trading truncation error against floating-point noise scaled by machine epsilon $\epsilon$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$g_0$ and $g(h)$ — why the tie-rod length resets too</summary>

$g(h) \in \mathbb{R}^{67}$ adds $h$ (m) to `point.tri.2` and resets `length.tie-rod` to $\lVert t_o - t_i \rVert$ at the new design points. That keeps the design pose assembled at $\theta = 0$, matching what `Problem.solve` does when resolving `geometry.yaml`.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta$ versus $h$ — unit distinction</summary>

Both perturb the same coordinate (`point.tri.2`), but $\Delta \in \{-10, -5, 0, 5, 10\}$ is in millimetres for visualising whole re-solved sweeps $\tau(s; \Delta)$, whereas $h \in [10^{-10}, 10^{-1}]$ is in metres so $D(h)$ has units of degrees per metre.

</details>

<details class="nb-fold" markdown="1">
<summary>$y(h)$ and $D(h)$ — re-solved output and central difference</summary>

Each evaluation of $y(h)$ runs Newton on $r(q, g(h), 0.1) = 0$ and reads toe from `analysis/outputs.py` (degrees). The central difference $D(h) = (y(h) - y(-h))/(2h)$ therefore costs two nonlinear solves per step $h$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\epsilon$ — machine epsilon</summary>

IEEE 754 double-precision unit round-off, $2^{-52} \approx 2.2 \times 10^{-16}$ (dimensionless). It sets the floating-point floor inside both Newton's residual and the difference $y(h) - y(-h)$.

</details>

</details>

</details>

Geometry is an argument of the derived functions, not part of them: `Problem.solve(geometry)`
reuses the derivation and only re-resolves the numbers (`entry-points.md` §4). So a
hardpoint study is a loop of re-solved sweeps, about a second each after the one compile.
Move the inner tie-rod point `tri` up or down and watch the toe curve. The tie-rod length
is not given in `geometry.yaml`, so it defaults to the new design separation and the
design pose still assembles.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="toe (°) against wheel-centre travel (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-42.4</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-21.2</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.0632</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">21.3</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">42.5</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-1.02</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.502</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.0178</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.538</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.06</text><polyline points="74.0,74.6 79.8,76.3 85.5,78.0 91.3,79.7 97.1,81.4 102.8,83.1 108.6,84.7 114.4,86.4 120.2,88.1 125.9,89.7 131.7,91.4 137.5,93.0 143.3,94.7 149.1,96.4 154.9,98.0 160.6,99.6 166.4,101.3 172.2,102.9 178.0,104.5 183.8,106.2 189.6,107.8 195.4,109.4 201.2,111.1 207.0,112.7 212.8,114.3 218.6,115.9 224.4,117.5 230.2,119.1 236.0,120.7 241.8,122.3 247.6,123.9 253.4,125.5 259.2,127.1 265.0,128.7 270.8,130.3 276.6,131.9 282.4,133.5 288.2,135.0 294.0,136.6 299.8,138.2 305.7,139.8 311.5,141.4 317.3,142.9 323.1,144.5 328.9,146.1 334.7,147.6 340.5,149.2 346.3,150.8 352.1,152.3 358.0,153.9 363.8,155.5 369.6,157.0 375.4,158.6 381.2,160.1 387.0,161.7 392.8,163.2 398.6,164.8 404.5,166.4 410.3,167.9 416.1,169.5 421.9,171.0 427.7,172.6 433.5,174.1 439.3,175.7 445.1,177.2 450.9,178.8 456.8,180.3 462.6,181.9 468.4,183.4 474.2,185.0 480.0,186.5 485.8,188.1 491.6,189.6 497.4,191.2 503.2,192.7 509.0,194.3 514.8,195.8 520.6,197.4 526.4,198.9 532.2,200.5 538.0,202.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">design geometry</text><polyline points="74.0,45.1 79.8,47.6 85.6,50.0 91.3,52.5 97.1,54.9 102.9,57.3 108.6,59.7 114.4,62.2 120.2,64.6 126.0,67.0 131.8,69.4 137.5,71.8 143.3,74.2 149.1,76.6 154.9,79.0 160.7,81.3 166.5,83.7 172.2,86.1 178.0,88.5 183.8,90.8 189.6,93.2 195.4,95.6 201.2,97.9 207.0,100.3 212.8,102.6 218.6,105.0 224.4,107.3 230.2,109.6 236.0,112.0 241.8,114.3 247.6,116.6 253.4,119.0 259.2,121.3 265.0,123.6 270.8,125.9 276.6,128.2 282.4,130.5 288.2,132.9 294.0,135.2 299.8,137.5 305.7,139.8 311.5,142.1 317.3,144.4 323.1,146.7 328.9,149.0 334.7,151.3 340.5,153.5 346.3,155.8 352.1,158.1 357.9,160.4 363.8,162.7 369.6,165.0 375.4,167.3 381.2,169.5 387.0,171.8 392.8,174.1 398.6,176.4 404.4,178.6 410.2,180.9 416.0,183.2 421.9,185.5 427.7,187.7 433.5,190.0 439.3,192.3 445.1,194.5 450.9,196.8 456.7,199.1 462.5,201.4 468.3,203.6 474.1,205.9 479.9,208.2 485.7,210.4 491.5,212.7 497.3,215.0 503.1,217.2 508.9,219.5 514.7,221.8 520.5,224.0 526.3,226.3 532.1,228.6 537.9,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="232" y1="16" x2="254" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="260" y="20" font-size="13" class="text-ink">tri +5 mm</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">wheel-centre travel (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">toe (°)</text></svg>
</div>

Toe at full bump: -0.622° on the design geometry; -0.048° with tri -10 mm, -0.335° with tri -5 mm, -0.911° with tri +5 mm, -1.199° with tri +10 mm. Every curve passes through zero at design, because toe is measured from the design heading of its own geometry. Moving `tri` changes the curve's slope.

One frame is enough to study the step. Take the full-bump frame, perturb the geometry
vector $g$ directly (the height of `tri` by $\pm h$, and the tie-rod length to the new
separation, as resolving the geometry would), and re-solve with Newton seeded from the
unperturbed pose: a warm start in $g$ instead of in $\theta$. The outputs read only the
axle points `wc` and `wco`, which nothing here moves, so `compute` can use the base
model's reference.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-6670642c74" data-nb-payload="{&quot;id&quot;:&quot;pred-6670642c74&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s05 §5&quot;}" markdown="1">

**Predict first.** Differentiate toe at full bump with respect to the height of `tri` by a central difference, $(y(h) - y(-h))/2h$, re-solving the frame each time. Newton converges to about $10^{-12}$ in the residual. Which step $h$ (metres) gives the most accurate derivative?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-6670642c74" value="0"><span>1 mm: a step a designer would actually make</span></label>
  <label class="nb-option"><input type="radio" name="pred-6670642c74" value="1"><span>somewhere near 1e-6 m, where M01 put the best central step</span></label>
  <label class="nb-option"><input type="radio" name="pred-6670642c74" value="2"><span>the smallest, 1e-10 m: the solver is exact to round-off</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A millimetre is accurate enough for design here, but its $O(h^2)$ truncation is far above the floor the smaller steps reach.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Truncation $\propto h^2$ against noise $\propto \epsilon/h$ puts the best step near $\epsilon^{1/3}$ times the input's scale. The scan has a flat floor around it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The solver's answer is exact to round-off, so the *difference* of two answers is round-off divided by $2h$: tiny steps are the noisiest.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: somewhere near 1e-6 m, where M01 put the best central step.** Truncation $\propto h^2$ against noise $\propto \epsilon/h$ puts the best step near $\epsilon^{1/3}$ times the input's scale. The scan has a flat floor around it.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-6670642c74" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|central difference − reference| (°/m) against step h (m)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="177.1" y1="34" x2="177.1" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="177.1" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁸</text><line x1="280.2" y1="34" x2="280.2" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="280.2" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁶</text><line x1="383.3" y1="34" x2="383.3" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="383.3" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁴</text><line x1="486.4" y1="34" x2="486.4" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="486.4" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="231.8" x2="538" y2="231.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="235.8" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="189.5" x2="538" y2="189.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="193.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="147.1" x2="538" y2="147.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="151.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="104.8" x2="538" y2="104.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="108.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="62.4" x2="538" y2="62.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="66.4" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,106.5 99.8,96.0 125.6,120.8 151.3,139.8 177.1,140.3 202.9,153.6 228.7,160.1 254.4,187.6 280.2,230.9 306.0,176.3 331.8,184.7 357.6,194.2 383.3,173.7 409.1,151.2 434.9,129.9 460.7,108.7 486.4,87.5 512.2,66.3 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step h (m)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|central difference − reference| (°/m)</text></svg>
</div>

The reference is §6's implicit-function value, -57.577496 °/m, which needs no step in g. Smallest error at h = 1.0e-06 m (1.1e-10 °/m). From 3e-07 to 1e-04 m the error stays between 1.1e-10 and 5.6e-08 °/m: a floor, on which the lowest point is luck. At 1 mm the error is 6.5e-06 °/m, second-order truncation: 117 times the top of the floor, yet only 1e-07 relative. At 1e-10 m it is 8.3e-05 °/m: the round-off side of M01's V. The floor is low because Newton's last step squares an error that was already near 1e-12.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When a finite-difference sensitivity breaks</summary>

- **Assumes:** both re-solves converge to the same assembly, tightly, so the output noise is near round-off and the response is smooth over $\pm h$.
- **When it fails:** too small an $h$ divides solver noise by $h$; too large an $h$ adds $O(h^2)$ truncation and can cross a branch or a fold.
- **Check:** scan $h$ over decades and use the plateau; check one value against the implicit-function derivative.

</details>

## 6. Sensitivity by the implicit-function theorem

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a solved frame, $r(q_k, g_0, \theta_k) = 0$ with $J_q$ nonsingular, find $dq/dg_j$ and $dy/dg_j$ for each geometry number $g_j$ in $\mathcal{H}$ and each output $y \in \{\gamma, \tau\}$, from the identity $r(q(g), g, \theta_k) = 0$ near $g_0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $k$ | $\{0, \dots, 80\}$ | frame index of the design sweep |
| $q_k$ | $\mathbb{R}^{21}$ | solved pose at frame $k$ |
| $g$ | $\mathbb{R}^{67}$ | geometry numbers, near the design values $g_0$ (m) |
| $\mathcal{H}$ | $8 \times 3 \text{ numbers}$ | coordinates of `lcaf`, `lcar`, `ucaf`, `ucar`, `lbj`, `ubj`, `tri`, `tro` |
| $J_q$ | $\mathbb{R}^{21 \times 21}$ | $\partial r / \partial q$ at $(q_k, g_0)$ |
| $J_g$ | $\mathbb{R}^{21 \times 67}$ | $\partial r / \partial g$ at $(q_k, g_0)$; one column per number |
| $y$ | $\mathbb{R}^{21} \to \mathbb{R}$ | an output of the pose: camber $\gamma$ or toe $\tau$ (degrees) |
| $dy/dg_j$ | $\mathbb{R}$ | sensitivity (degrees per m; tables show degrees per mm) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Because the residual vanishes identically along the solution manifold $r(q(g), g, \theta_k) = 0$ near $g_0$, differentiating with respect to $g$ yields the linear system $J_q\,(dq/dg) = -J_g$ at each solved frame $(q_k, g_0)$. Factorising the square $21 \times 21$ pose Jacobian $J_q$ once per frame gives every pose sensitivity $dq/dg_j \in \mathbb{R}^{21}$ for $g_j \in \mathcal{H}$ by back-substitution against the corresponding column of $J_g \in \mathbb{R}^{21 \times 67}$, without re-solving Newton. Applying the chain rule $\nabla_q y \cdot (dq/dg_j)$ then turns each pose sensitivity into the output sensitivity $dy/dg_j$ for camber $\gamma$ or toe $\tau$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{H}$ — the 24 hardpoint coordinates</summary>

The $x, y, z$ coordinates (indices `0, 1, 2`, in metres) of the 8 named suspension hardpoints (`lcaf`, `lcar`, `ucaf`, `ucar`, `lbj`, `ubj`, `tri`, `tro`). They form a 24-entry subset of the 67-entry geometry vector $g$.

</details>

<details class="nb-fold" markdown="1">
<summary>$J<em>q$ — pose Jacobian (reused across all $g</em>j$)</summary>

The square $21 \times 21$ matrix $\partial r / \partial q$ evaluated at $(q_k, g_0, \theta_k)$, the same Jacobian Newton forms at the converged pose. The implicit-function theorem requires $J_q$ to be nonsingular so that $q(g)$ is locally unique and smooth.

</details>

<details class="nb-fold" markdown="1">
<summary>$J_g$ — geometry Jacobian</summary>

The $21 \times 67$ matrix $\partial r / \partial g$ at $(q_k, g_0, \theta_k)$, where column $j$ measures how the 21 residual rows change when geometry number $g_j$ is nudged at fixed pose $q_k$. Forming a column calls `Problem.evaluate` directly and needs no Newton solve.

</details>

<details class="nb-fold" markdown="1">
<summary>$y$ and $dy/dg_j$ — output sensitivity and units</summary>

$y$ maps a pose $q \in \mathbb{R}^{21}$ to camber $\gamma$ or toe $\tau$ in degrees. Differentiating with respect to $g_j$ (in metres) gives $dy/dg_j$ in degrees per metre; dividing by 1000 converts it to degrees per millimetre for the ranking tables.

</details>

</details>

</details>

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

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="d toe / d tri height (° per mm) against wheel-centre travel (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-42.4</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-21.2</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.0632</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">21.3</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">42.5</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.0646</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.032</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.0006</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.0332</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.0658</text><polyline points="74.0,45.1 79.8,47.5 85.5,49.9 91.3,52.3 97.1,54.7 102.8,57.0 108.6,59.4 114.4,61.8 120.2,64.2 125.9,66.5 131.7,68.9 137.5,71.3 143.3,73.6 149.1,76.0 154.9,78.3 160.6,80.7 166.4,83.0 172.2,85.4 178.0,87.7 183.8,90.1 189.6,92.4 195.4,94.8 201.2,97.1 207.0,99.4 212.8,101.8 218.6,104.1 224.4,106.4 230.2,108.8 236.0,111.1 241.8,113.4 247.6,115.8 253.4,118.1 259.2,120.4 265.0,122.7 270.8,125.1 276.6,127.4 282.4,129.7 288.2,132.0 294.0,134.3 299.8,136.6 305.7,139.0 311.5,141.3 317.3,143.6 323.1,145.9 328.9,148.2 334.7,150.5 340.5,152.8 346.3,155.1 352.1,157.4 358.0,159.7 363.8,162.0 369.6,164.3 375.4,166.6 381.2,168.9 387.0,171.2 392.8,173.5 398.6,175.8 404.5,178.1 410.3,180.4 416.1,182.7 421.9,185.0 427.7,187.3 433.5,189.6 439.3,191.9 445.1,194.2 450.9,196.5 456.8,198.8 462.6,201.1 468.4,203.4 474.2,205.7 480.0,208.0 485.8,210.3 491.6,212.5 497.4,214.8 503.2,217.1 509.0,219.4 514.8,221.7 520.6,224.0 526.4,226.3 532.2,228.6 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">implicit function, one LU a frame</text><polyline points="74.0,45.1 102.8,57.0 131.7,68.9 160.6,80.7 189.6,92.4 218.6,104.1 247.6,115.8 276.6,127.4 305.7,139.0 334.7,150.5 363.8,162.0 392.8,173.5 421.9,185.0 450.9,196.5 480.0,208.0 509.0,219.4 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="376" y1="16" x2="398" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="404" y="20" font-size="13" class="text-ink">re-solved sweeps, h = 0.1 mm</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">wheel-centre travel (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">d toe / d tri height (° per mm)</text></svg>
</div>

Largest gap over the 81 frames: 3.2e-07 °/m, against values up to 58.8 °/m. The derivative is zero at design (toe is zero there for every geometry) and grows almost linearly with travel: `tri` mainly sets the slope of the bump-steer curve.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-1882a8704c" data-nb-payload="{&quot;id&quot;:&quot;pred-1882a8704c&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §6&quot;}" markdown="1">

**Predict first.** The same machinery gives every hardpoint at once. `lcar` is the lower arm's rear inner pivot. Raise it by 1 mm: camber at full bump changes by

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-1882a8704c" value="0"><span>about as much as raising the front pivot lcaf</span></label>
  <label class="nb-option"><input type="radio" name="pred-1882a8704c" value="1"><span>about half as much as raising lcaf, since the arm tilts about lcaf</span></label>
  <label class="nb-option"><input type="radio" name="pred-1882a8704c" value="2"><span>exactly nothing</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is what the hardware does: two pivots set the hinge line. This model's hinge line is `lcaf` plus the direction `axes.lca-axis`, so `lcar` is never read.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A real arm would tilt about the front pivot, but this model never reads `lcar`: its column of $J_g$ is exactly zero.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

No row contains `lcar`, so its column of $J_g$ is exactly zero. In this example the hinge direction is a separate number in `axes`, and `lcar` is only a label.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: exactly nothing.** No row contains `lcar`, so its column of $J_g$ is exactly zero. In this example the hinge direction is a separate number in `axes`, and `lcar` is only a label.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-1882a8704c" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| number | camber (°/mm) | toe (°/mm) | largest entry of J_g column |
| --- | --- | --- | --- |
| tri.2 | 0.00223 | -0.0576 | 0.115 |
| tro.2 | -0.00186 | 0.0481 | 0.0963 |
| ucaf.2 | 0.0199 | 0.0297 | 0.138 |
| lcaf.2 | -0.0162 | 0.0282 | 0.0997 |
| ubj.2 | -0.0171 | -0.0259 | 0.118 |
| lbj.2 | 0.0131 | -0.0225 | 0.0799 |
| ucaf.0 | -0.00441 | -0.00659 | 0.138 |
| tro.1 | -0.000241 | 0.00624 | 0.0125 |
| ubj.0 | 0.0036 | 0.0051 | 0.118 |
| tri.0 | -0.000189 | 0.0049 | 0.00981 |
| lbj.1 | 0.0029 | -0.00429 | 0.0159 |
| tro.0 | 0.000129 | -0.00333 | 0.00668 |
| ucaf.1 | -0.000994 | -0.00149 | 0.00689 |
| ubj.1 | -0.000995 | -0.00147 | 0.0105 |
| lcaf.1 | -0.000676 | 0.00117 | 0.00416 |
| lbj.0 | -0.00275 | -0.000453 | 0.0801 |
| lcaf.0 | 0.00362 | 0.000379 | 0.0998 |
| tri.1 | 6.34e-06 | -0.000164 | 0.000328 |
| lcar.0 | 0 | 0 | 0 |
| lcar.1 | 0 | 0 | 0 |
| lcar.2 | 0 | 0 | 0 |
| ucar.0 | 0 | 0 | 0 |
| ucar.1 | 0 | 0 | 0 |
| ucar.2 | 0 | 0 | 0 |

Exactly zero columns: lcar.0, lcar.1, lcar.2, ucar.0, ucar.1, ucar.2. The rear pivots are labels in this example: `axes.lca-axis` and `axes.uca-axis` carry the hinge directions (the file's comment says they were computed from `lcaf` to `lcar`). Move a rear pivot in `geometry.yaml` and nothing happens; move the axis. Of the numbers that are read, the tie-rod heights (`tri.2`, `tro.2`) dominate toe, as bump-steer folklore says; the heights of the inner pivots and ball joints (`ucaf.2`, `ubj.2`, `lcaf.2`, `lbj.2`) dominate camber. 24 numbers cost 24 back-substitutions on one LU here; by differences they would cost 48 sweeps.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When the implicit-function derivative breaks</summary>

- **Assumes:** a square, nonsingular $J_q$ at the solved pose, and outputs that are smooth in $q$.
- **When it fails:** near a fold $J_q$ is nearly singular and $dq/dg$ blows up; a redundant model has a non-square $J_q$, and the inverse must become a least-squares solve.
- **Check:** watch the smallest singular value of $J_q$, and compare one column with a finite difference of re-solved sweeps.

</details>

## 7. Ride height: same mechanism, different input

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given two models of one corner, $M_{\text{arm}}$ driven by the arm angle $\theta$ and $M_{\text{road}}$ driven by the road height $\zeta$, compare their problems (unknowns, rows, input) and their outputs as functions of wheel-centre travel $s$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\theta$ | $[-0.10,\ 0.10]$ | lower-arm angle, the arm model's drive (rad) |
| $\zeta$ | $[-0.042,\ 0.042]$ | road height, the road model's drive (m) |
| $q_{\text{arm}},\ q_{\text{road}}$ | $\mathbb{R}^{n}$ | pose unknowns, $n = 7 \times$ moving bodies |
| $r$ | $\mathbb{R}^{n} \times \mathbb{R} \to \mathbb{R}^{m}$ | each model's rows (m, rad, 1) |
| $s$ | $\mathbb{R}$ | wheel-centre travel relative to the chassis (mm) |
| $c$ | $\mathbb{R}^3$ | contact point; its definition depends on the model (m) |
| $r_t$ | $\mathbb{R}_{>0}$ | tyre radius: `scalars.tyre-radius` or `joints.contact.gap` (m) |
| $\gamma,\ \tau,\ \Delta t,\ C$ | $\mathbb{R}$ | camber, toe (degrees), track change (mm), roll centre (m) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Both $M_{\text{arm}}$ and $M_{\text{road}}$ represent the same suspension linkage, but they differ in their moving bodies and driving input: $M_{\text{arm}}$ drives the lower-arm angle $\theta \in [-0.10, 0.10]$ rad on 3 moving bodies, whereas $M_{\text{road}}$ adds a moving road body driven in vertical height $\zeta \in [-0.042, 0.042]$ m while a plane-gap row holds the wheel centre a tyre radius $r_t$ above it. Each model solves a square system $r(q, \text{drive}) = 0$ for its pose vector ($q_{\text{arm}}$ or $q_{\text{road}}$), from which wheel-centre travel $s$ and the outputs $\gamma, \tau, \Delta t, C$ are read. Comparing those outputs on the common axis $s$ separates what depends only on the mechanism's pose from what depends on each model's definition of the contact point $c$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\theta$ versus $\zeta$ — two different drives</summary>

$\theta$ is the lower-arm hinge angle in radians (`lca-drive`), whereas $\zeta$ is the vertical height of the road body in metres. Evenly spaced grids in $\theta$ and in $\zeta$ sample different points along the travel, so outputs are compared against wheel-centre travel $s$.

</details>

<details class="nb-fold" markdown="1">
<summary>$q<em>{\text{arm}}$ and $q</em>{\text{road}}$ — different state sizes</summary>

Each moving body contributes 7 pose unknowns (position in m and unit quaternion). $M_{\text{arm}}$ has 3 moving bodies ($n = 21$), while $M_{\text{road}}$ adds the road as a 4th moving body ($n = 28$) together with its locked degrees of freedom and quaternion norm.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$ — square residual of each model</summary>

Maps $\mathbb{R}^n \times \mathbb{R} \to \mathbb{R}^m$ with $m = n$ in both models (21 rows for $M_{\text{arm}}$, 28 for $M_{\text{road}}$), combining locked joint rows (m or dimensionless), 1 driver row (rad or m), and 1 quaternion norm per moving body (dimensionless).

</details>

<details class="nb-fold" markdown="1">
<summary>$c$ and $r_t$ — contact point and tyre radius</summary>

The tyre radius $r_t$ (m) enters as `scalars.tyre-radius` in $M_{\text{arm}}$ and as `joints.contact.gap` in $M_{\text{road}}$. In $M_{\text{arm}}$ the contact point $c$ is derived from the rim geometry in `outputs.py`, whereas in $M_{\text{road}}$ it is read on the road plane.

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma$, $\tau$, $\Delta t$, $C$ — outputs on a common axis</summary>

Camber $\gamma$ and toe $\tau$ (degrees) are read from the axle direction alone; track change $\Delta t$ (mm) and roll centre $C$ (m, or height in mm above ground) also use the contact point $c$. Plotting against $s$ (mm) puts both models on the same horizontal coordinate.

</details>

</details>

</details>

The `ride-height` example holds the car still and moves the road. The chassis is the fixed
body, the road is a fourth moving body on a vertical slide, and one `plane-gap` row keeps the
wheel centre a tyre radius above it (`problem-mapping.md` §8). The study drives the road's
height in metres instead of the arm's angle in radians. Counted from each model's resolved
joints (locked components, one driver, one quaternion norm per moving body):

<!-- table:cards -->

| | `double-wishbone` | `ride-height` |
|---|---|---|
| moving bodies | 3 | 4 |
| unknowns | 21 | 28 |
| joint rows | 17 | 23 |
| driver rows | 1 | 1 |
| norm rows | 3 | 4 |
| total rows | 21 | 28 |
| driven joint and unit | `lca-ground.rz`, rad | `road-chassis.tz`, m |

The arm model's count matches its compiled problem (21 unknowns, 21
rows). Both are square with one degree of freedom, so both are Newton problems. What else
changes: the frames are evenly spaced in road height rather than arm angle; the contact point
is now solved on the road; and the closed-form agreement panel is gone, because
`_attach_analytic` only compares rigid, angle-driven models.

The arm payload carries `agreement.max_abs_diff` = 2e-13; the road payload's `agreement` is null.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.sweep._attach_analytic` — `solvers/otkd/src/open_textbook/otkd/solvers/sweep.py:222`</summary>

```python
def _attach_analytic(result: Sweep) -> None:
    """The independent closed form, where the model has one. Never raises: a model without
    the wishbone structure simply has no agreement panel."""
    from ..analysis import analytic

    # The closed form is a rigid, angle-driven statement. A compliant or length-driven model
    # has no directly comparable closed form, and pretending otherwise would put a number on
    # an agreement panel that means nothing.
    if result.problem.has_springs or result.unit != "rad":
        return
    wishbone = analytic.extract(result.problem)
    if wishbone is None:
        return
    thetas = result.theta
    result.analytic = analytic.camber_curve(wishbone, thetas)
    result.agreement = max(
        abs(a - frame.outputs.camber) for a, frame in zip(result.analytic, result.frames)
    )
```

</details>

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-cb97fe5121" data-nb-payload="{&quot;id&quot;:&quot;pred-cb97fe5121&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s05 §7&quot;}" markdown="1">

**Predict first.** Plot camber against wheel-centre travel for both models, from the book's two payloads. How far apart are the curves?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-cb97fe5121" value="0"><span>within the payloads&#x27; rounding, about 1e-4 degrees</span></label>
  <label class="nb-option"><input type="radio" name="pred-cb97fe5121" value="1"><span>they differ near the ends, where one grid is even in angle and the other in height</span></label>
  <label class="nb-option"><input type="radio" name="pred-cb97fe5121" value="2"><span>about 0.1 degrees, because the road model includes the tyre</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

One mechanism: a road-driven pose, re-solved with the arm angle it implies, is the arm-driven pose (otkd tests this to $10^{-9}$). Camber depends only on the pose.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The grids differ, but both sample the same curve; interpolating one onto the other's travel leaves only rounding.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The tyre enters only through the contact point. Camber is a function of the axle direction, and the axle's pose is the same at the same wheel height.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: within the payloads' rounding, about 1e-4 degrees.** One mechanism: a road-driven pose, re-solved with the arm angle it implies, is the arm-driven pose (otkd tests this to $10^{-9}$). Camber depends only on the pose.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-cb97fe5121" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="camber against wheel-centre travel (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-42.4</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-21.2</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.0635</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">21.3</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">42.5</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-1.25</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.683</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-0.115</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.453</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.02</text><polyline points="74.0,45.1 79.8,47.0 85.5,48.8 91.3,50.6 97.1,52.5 102.8,54.4 108.6,56.2 114.4,58.1 120.2,60.0 125.9,61.9 131.7,63.9 137.5,65.8 143.3,67.8 149.1,69.7 154.8,71.7 160.6,73.7 166.4,75.7 172.2,77.7 178.0,79.7 183.8,81.8 189.6,83.8 195.4,85.9 201.2,88.0 207.0,90.1 212.8,92.2 218.6,94.3 224.4,96.4 230.2,98.5 236.0,100.7 241.8,102.8 247.6,105.0 253.4,107.2 259.2,109.4 265.0,111.6 270.8,113.9 276.6,116.1 282.4,118.4 288.2,120.6 294.0,122.9 299.8,125.2 305.7,127.5 311.5,129.8 317.3,132.1 323.1,134.5 328.9,136.8 334.7,139.2 340.5,141.6 346.3,144.0 352.1,146.4 358.0,148.8 363.8,151.3 369.6,153.7 375.4,156.2 381.2,158.7 387.0,161.1 392.8,163.7 398.6,166.2 404.5,168.7 410.3,171.3 416.1,173.8 421.9,176.4 427.7,179.0 433.5,181.6 439.3,184.2 445.1,186.8 450.9,189.5 456.8,192.1 462.6,194.8 468.4,197.5 474.2,200.2 480.0,202.9 485.8,205.6 491.6,208.4 497.4,211.1 503.2,213.9 509.0,216.7 514.8,219.5 520.6,222.3 526.4,225.2 532.2,228.0 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">arm-driven</text><polyline points="76.3,45.9 99.2,53.2 122.2,60.7 145.1,68.4 168.0,76.3 191.0,84.3 213.9,92.6 236.8,101.0 259.8,109.6 282.7,118.5 305.7,127.5 328.6,136.7 351.5,146.1 374.5,155.8 397.4,165.6 420.3,175.7 443.3,186.0 466.2,196.5 489.2,207.2 512.1,218.2 535.0,229.4" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="192" y1="16" x2="214" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="220" y="20" font-size="13" class="text-ink">road-driven</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">wheel-centre travel (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">camber</text></svg>
</div>

Largest gap at equal travel (the arm curve interpolated onto the road frames): camber
8.0e-05°, toe 8.0e-05°, but track 3.88 mm and roll
centre 0.83 mm. Camber and toe read only the axle's pose, and the
pose is the same. Track and roll centre read the **contact point**, and the two models
define it differently. The arm model takes the lowest point of a rim of radius
$r_t$ = 0.2 m in the wheel plane. The road model takes the foot of the axle
midpoint on the road plane. With the wheel cambered by $\gamma$ these differ sideways
by $-r_t\sin\gamma$: subtracting it leaves 1.3e-03 mm. So "the same mechanism" is
exactly true of the poses, and not of every output: an output is a pose plus a
definition, and the definition came with the model.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.analysis.outputs._contact` — `solvers/otkd/src/open_textbook/otkd/analysis/outputs.py:168`</summary>

Two contact points: the road branch, then the rim branch.

```python
def _contact(
    problem: Problem,
    points: dict[str, np.ndarray],
    poses: dict[str, tuple[np.ndarray, np.ndarray]],
    axle: np.ndarray,
    radius: float,
) -> np.ndarray:
    a, b = problem.resolved.axle
    centre = 0.5 * (points[a] + points[b])
    road = problem.resolved.road
    if road is not None:
        for joint in problem.resolved.joints.values():
            if joint.family == "plane" and joint.a == road:
                p_a, r_a = poses[joint.a]
                site = problem.resolved.sites[joint.from_]
                normal = _unit(r_a @ site.normal)
                distance = float(normal @ (centre - (p_a + r_a @ site.origin)))
                return centre - distance * normal
    down = -np.array([0.0, 0.0, 1.0])
    in_plane = down - float(down @ axle) * axle
    return centre + radius * _unit(in_plane)
```

</details>

</details>

</div>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-0.15003533568904592,&quot;tolerance&quot;:0.002}" markdown="1">

**Practice A (steps partly filled).** In the book's payload, toe is 0.6514° at -42.4 mm of travel and -0.6224° at +42.5 mm. The average bump steer is $(\text{toe}_b - \text{toe}_d)/(z_b - z_d)$ = ? degrees per mm. Enter it in **degrees per 10 mm**.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$(-0.6224 - 0.6514) / (42.5 - (-42.4)) \times 10$ = -0.1500° per 10 mm: toe-out in bump, about 0.15° every centimetre.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:18.482506269785794,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice B (with a hint).** At design the contact point is (0.81, 0.12) m and the instant centre is (-1.6223, 0.1755) m, in front-view $(x, z)$. Enter the roll centre's height **above the contact point**, in mm.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$t = -0.81 / (-1.6223 - 0.81)$ = 0.3330, so the height is 0.3330 × (0.1755 − 0.12) m = 18.48 mm. The roll centre is close to the ground because the instant centre is low and far away.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

The roll centre is on the line from the contact point through the instant centre, at $x = 0$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

Parametrise $z = z_c + t(z_i - z_c)$ with $t = (0 - x_c)/(x_i - x_c)$; the answer is $z - z_c$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-10.805555555555555,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C (on your own).** At full bump the toe is -0.6224° and its derivative with respect to the height of `tri` is -0.0576 ° per mm. To first order, how far (mm, signed) should `tri` move to make the toe at full bump zero?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

One Newton step in the design space: $\Delta = --0.6224/-0.0576$ = -10.81 mm. Re-solving the sweep with `tri` moved by -10.81 mm gives toe -0.0010° at full bump and 0.0192° at full droop: one linear step nearly removes the bump steer over the whole travel, because the derivative curve of §6 is nearly linear in travel.

</details>

</div>

## Mixed practice: which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s05 §6&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §6&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s05 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** You need camber's sensitivity to 24 hardpoint coordinates at all 81 frames, and the solver gives you its Jacobian. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q0" value="0"><span>The implicit-function theorem: one LU of J_q per frame, one back-solve per coordinate</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q0" value="1"><span>Monte Carlo over random hardpoint perturbations</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q0" value="2"><span>Central differences of re-solved sweeps, h near 1e-6 m</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

M03's factorise-once, solve-many. Newton already formed $J_q$; $J_g$ needs no solve.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

M07 estimates a spread under uncertainty, not each derivative; it would need thousands of sweeps to give what one LU gives.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Accurate (§5) but 48 sweeps. Right when the solver is a black box; here it is not.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Each hardpoint is built to within ±0.5 mm, independently. You want the spread of camber at full bump. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q1" value="0"><span>Newton on the hardpoints until camber is zero</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q1" value="1"><span>Propagate with the gradient, then confirm with a modest Monte Carlo</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q1" value="2"><span>Sweep every hardpoint from -0.5 to +0.5 mm one at a time</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is design (Practice C), not tolerance analysis. The question asks for a spread over random builds.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

§5 showed the response is linear to $10^{-7}$ over a millimetre, so $\operatorname{Var} y \approx \sum k_i^2 \sigma_i^2$ (M07) is nearly exact; a few hundred re-solves check it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

One-at-a-time sweeps give the sensitivities, not the spread of their sum; you still need M07's variance sum or sampling.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A sweep past the travel stops converging, and the smallest singular value of J falls towards zero on the way. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q2" value="0"><span>Least squares instead of Newton</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q2" value="1"><span>Arc-length continuation: parametrise by distance along the solution path</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q2" value="2"><span>Smaller steps in the arm angle</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

M03/S03's tool for redundant rows. Here the rows are consistent but the path in the arm angle turns back; least squares would return the nearest misfit.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The path is smooth through the fold; only the arm angle is a bad parameter there. Arc length stays monotone, so the bordered system stays nonsingular.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Past a fold there is no solution at larger angle to step to; smaller steps only approach the fold more slowly.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** You must find the height of `tri` that makes toe at full bump exactly zero, to 1e-6 degrees. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q3" value="0"><span>Newton or secant on one scalar, using the implicit-function derivative</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q3" value="1"><span>Bisection on the height between -20 and 0 mm</span></label>
  <label class="nb-option"><input type="radio" name="quiz-16b3554784-q3" value="2"><span>Read it off the 5 mm slider curves by eye</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

M02 in one unknown: one linear step got within about 0.001° (Practice C); a second converges quadratically.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It works (M02) but needs about twenty re-solved sweeps for $10^{-6}$; the derivative is free, so Newton needs two or three.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A chart gives about 0.01° at best; the target is $10^{-6}$.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. The implicit-function theorem: one LU of J_q per frame, one back-solve per coordinate.** M03's factorise-once, solve-many. Newton already formed $J_q$; $J_g$ needs no solve.

**2. Propagate with the gradient, then confirm with a modest Monte Carlo.** §5 showed the response is linear to $10^{-7}$ over a millimetre, so $\operatorname{Var} y \approx \sum k_i^2 \sigma_i^2$ (M07) is nearly exact; a few hundred re-solves check it.

**3. Arc-length continuation: parametrise by distance along the solution path.** The path is smooth through the fold; only the arm angle is a bad parameter there. Arc length stays monotone, so the bordered system stays nonsingular.

**4. Newton or secant on one scalar, using the implicit-function derivative.** M02 in one unknown: one linear step got within about 0.001° (Practice C); a second converges quadratically.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §1&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s05 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s05 §6&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s05 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §7&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** otkd seeds each frame of a sweep from the previous frame's solution. What does that buy?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q0" value="0"><span>It makes each Newton iteration cheaper to compute</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q0" value="1"><span>Nothing for this corner: the design pose is always a good enough seed</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q0" value="2"><span>A seed within about the step size of the answer, so Newton stays on the assembly it started on</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

An iteration costs one residual, one Jacobian and one linear solve whatever the seed. The seed changes how many iterations are needed and, more importantly, which root.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

From the design pose Newton does find the design assembly far out (0.8 rad here), but that is luck of this geometry, and it gives no guarantee of continuity from frame to frame.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The pose moves by about $|q'(\theta)|\,\Delta\theta$ between frames, so the seed sits deep inside the basin of the root it came from. That is branch continuity.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** A frame of an otkd sweep has `branch_changed = True`. What do you know for certain?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q1" value="0"><span>The solver has found the other assembly of the corner</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q1" value="1"><span>Newton did not converge at that frame</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q1" value="2"><span>Some body moved more than 0.25 rad or 0.05 m from the frame&#x27;s seed</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Not for certain. The flag fires on a 0.06 rad step from design that stays on the design assembly, and on every step near the fold. It is a heuristic about distance.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A frame that does not converge raises `SolverError`; the sweep stops. The flag is recorded on a converged frame.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is exactly the test in `_jumped`. Whether it means a different assembly is for you to check, by refining the step or continuing back to the design pose.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** You raise the inner tie-rod point by 5 mm and re-solve the sweep. What is the toe at the design frame?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q2" value="0"><span>About 5 mm times the bump-steer slope</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q2" value="1"><span>Exactly zero, because toe is measured from the design heading of the same geometry</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q2" value="2"><span>Non-zero, because the tie rod now has the wrong length</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That linear estimate is for frames away from design. At the design frame the pose is the design pose, and toe is measured from it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

`toe` is the change of the axle's plan-view heading from the design position, so it is zero there for every geometry; its derivative with respect to any hardpoint is zero too.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The length defaults to the new design separation, so the design pose still assembles exactly. Only a length given explicitly in `geometry.yaml` would be wrong.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** You want the sensitivity of camber to 24 hardpoint coordinates at all 81 frames. Why is $dq/dg = -J_q^{-1} J_g$ cheaper than central differences of re-solved sweeps?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q3" value="0"><span>One factorisation of J_q per frame serves every coordinate; differences need two sweeps per coordinate</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q3" value="1"><span>It never needs the Jacobian J_q</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q3" value="2"><span>It is exact, while central differences are only first order</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Central differences cost $2 \times 24$ re-solved sweeps. The implicit-function route factorises the Jacobian Newton already has once per frame and back-solves 24 times.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It needs exactly $J_q$, at the solved pose. That is why it is cheap: Newton built it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Central differences are second order, and here they agree with the implicit route to about eight significant figures. Accuracy is not the reason; cost is.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** You difference a re-solved output with respect to a hardpoint height in metres. Newton converges to round-off. Which step is most accurate?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q4" value="0"><span>Around 1e-6 to 1e-5 m</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q4" value="1"><span>As small as possible, say 1e-12 m</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q4" value="2"><span>1 mm, because a physically meaningful step is the honest one</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

M01's balance: truncation $\propto h^2$ against noise $\propto \epsilon/h$, best near $\epsilon^{1/3}$ times the scale of the input. The scan in §5 bottoms out there.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Below about $10^{-7}$ m the difference of two re-solved outputs is mostly rounding noise divided by a tiny $h$: the error grows again.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A 1 mm step is accurate to about $10^{-7}$ relative here, which is plenty for design, but its truncation error is still over a hundred times the floor the smaller steps reach.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** The `ride-height` model drives the road instead of the lower arm. At the same wheel-centre height, which output differs from the arm-driven model?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q5" value="0"><span>Camber, because the road adds a body and seven unknowns</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q5" value="1"><span>None: they are one mechanism, so every output agrees</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q5" value="2"><span>Track change, by about r sin(camber), because the contact point is defined differently</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The extra body changes the problem's size, not the mechanism. Camber agrees to the payload's rounding, about $10^{-4}$ degrees.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The poses agree, but two outputs are not functions of the pose alone: they depend on how the contact point is defined, and the two models define it differently.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The arm-driven model takes the lowest point of a rim of radius $r$ in the wheel plane; the road model takes the foot of the axle centre on the road. Their gap is $r\sin\gamma$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** In otkd's `double-wishbone` example, you raise `lcar`, the lower arm's rear pivot, by 1 mm. Camber at full bump changes by

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q6" value="0"><span>about half as much as raising lcaf</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q6" value="1"><span>about the same as raising lcaf</span></label>
  <label class="nb-option"><input type="radio" name="quiz-68587866aa-q6" value="2"><span>exactly nothing</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-68587866aa-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A real arm would tilt about the front pivot, but this model never reads `lcar`. Its column of $J_g$ is exactly zero.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is what the hardware would do, because two pivots set the hinge line. In this model the hinge line is `lcaf` plus the direction `axes.lca-axis`, so `lcar` is not used.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

No row of the model contains `lcar`: its column of $J_g$ is zero. Move the axis direction in `axes` to move the hinge.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. A seed within about the step size of the answer, so Newton stays on the assembly it started on.** The pose moves by about $|q'(\theta)|\,\Delta\theta$ between frames, so the seed sits deep inside the basin of the root it came from. That is branch continuity.

**2. Some body moved more than 0.25 rad or 0.05 m from the frame's seed.** That is exactly the test in `_jumped`. Whether it means a different assembly is for you to check, by refining the step or continuing back to the design pose.

**3. Exactly zero, because toe is measured from the design heading of the same geometry.** `toe` is the change of the axle's plan-view heading from the design position, so it is zero there for every geometry; its derivative with respect to any hardpoint is zero too.

**4. One factorisation of J_q per frame serves every coordinate; differences need two sweeps per coordinate.** Central differences cost $2 \times 24$ re-solved sweeps. The implicit-function route factorises the Jacobian Newton already has once per frame and back-solves 24 times.

**5. Around 1e-6 to 1e-5 m.** M01's balance: truncation $\propto h^2$ against noise $\propto \epsilon/h$, best near $\epsilon^{1/3}$ times the scale of the input. The scan in §5 bottoms out there.

**6. Track change, by about r sin(camber), because the contact point is defined differently.** The arm-driven model takes the lowest point of a rim of radius $r$ in the wheel plane; the road model takes the foot of the axle centre on the road. Their gap is $r\sin\gamma$.

**7. exactly nothing.** No row of the model contains `lcar`: its column of $J_g$ is zero. Move the axis direction in `axes` to move the hinge.

</details>

</div>

> **Keep these:**
>
> 1. A sweep is natural-parameter continuation: each frame seeded from the last, an order-1 predictor that keeps Newton in its basin for a few iterations a frame.
> 2. `branch_changed` measures how far a body moved from its seed, not which assembly it is on; refine or continue back before believing it.
> 3. Camber, toe, track, instant and roll centre are geometry read off a pose; track and roll centre also depend on how the model defines the contact point.
> 4. Differentiate a re-solved output with a central step near 1e-6 m, or better with $dq/dg = -J_q^{-1}J_g$: one LU per frame for every geometry number.
> 5. Driving the road instead of the arm changes the problem's size and input, not the poses.

## Your connection

Pick one curve you have relied on that came from a sweep (a camber curve, a load case, a parameter study). How would you know that every frame was on the same branch, and what would its derivative with respect to one input have cost you?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** -0.1500° per 10 mm.

**Practice B.** 18.48 mm above the contact point.

**Practice C.** -10.81 mm (lower `tri`).

**Mixed practice.** implicit-function derivative; gradient propagation checked by Monte Carlo; arc-length continuation; Newton on one scalar.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 Continuation**

- [McCarthy and Soh (2011), Geometric Design of Linkages](https://link.springer.com/book/10.1007/978-1-4419-7892-9): kinematic theory of linkages: assembly branches and singular configurations.

**§3 The branch test**

- [otkd, the package and its design documents](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): branch continuity and its thresholds (`docs/problem-mapping.md` §7, `solvers/sweep.py`), and the outputs' sign conventions (`analysis/outputs.py`).

**§4 The outputs**

- [SAE J670, Vehicle Dynamics Terminology](https://www.sae.org/standards/content/j670_202208/): the standard vocabulary for camber, toe, instant centre and roll centre.
- [Milliken and Milliken (1995), Race Car Vehicle Dynamics](https://www.sae.org/publications/books/content/r-146): why camber and the roll centre matter to the tyre and the car.

**§5 Finite differences**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): finite-difference derivative approximations and how to choose the step.

**§6 The implicit-function derivative**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): LU factorisation reused for many right-hand sides, and the conditioning that bounds a linear solve's accuracy.

</details>

---

*Compiled from `notebooks/suspension/s05_sweeping_the_travel.py` — run locally with `cd notebooks && uv run marimo edit suspension/s05_sweeping_the_travel.py` for live Python scratch cells.*

**Back to the book:** [1.4 The redundancy was ours](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
