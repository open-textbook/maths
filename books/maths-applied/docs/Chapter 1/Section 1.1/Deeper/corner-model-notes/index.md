---
title: "Study notes: The corner as a model"
kind: study-notes
generated_from: notebooks/suspension/s01_corner_as_a_model.py
source_hash: 81d50f986eb4d0e1
chapter: 1
section: "1.1"
---

:::figure study-notes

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

> **The question.** How does a suspension corner become a set of equations a solver can be trusted with, and how do you know there are the right number of them?

> **By the end you can:**
>
> - name the corner's parts, and define camber and toe from the axle vector, signs included
> - say what each of otkd's four input files holds, and why the topology has no numbers
> - write a joint as six components, each locked, free or compliant, and read a constraint kind as a named bundle of modes
> - count the unknowns (position and unit quaternion per moving body) and say why each body needs a norm row
> - name every row type (hard, driver, norm, axial, plane, spring) and its expression
> - compute mobility as $n - \text{rank}$, say when Grübler's count disagrees, and say why otkd chooses its solver from the rank
>
> **Assumes:** M03 (rank and the SVD) and M08 §1–§2; vectors, rotation matrices, and what a Jacobian is.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-4d8e6fa8cb" data-nb-payload="{&quot;id&quot;:&quot;pred-4d8e6fa8cb&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s01 §5&quot;}" markdown="1">

**Predict first.** Try first: replace the upper wishbone's hinge with two ball joints, one at the end of each leg. The model then has 21 unknowns (three moving bodies, seven numbers each) and 21 constraint rows (18 from the joints, 3 that fix each quaternion's length). Grübler's count, unknowns minus rows, gives mobility 0. Is the mechanism locked?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-4d8e6fa8cb" value="0"><span>Yes: rows equal unknowns, so it is held rigid</span></label>
  <label class="nb-option"><input type="radio" name="pred-4d8e6fa8cb" value="1"><span>No: it still has one freedom, and one of the 21 rows says nothing new</span></label>
  <label class="nb-option"><input type="radio" name="pred-4d8e6fa8cb" value="2"><span>No: it gains a freedom, since two ball joints are looser than a hinge</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the count, and it assumes every row is independent. Counting cannot see a row that repeats the others; only the rank can.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The rank of the 21 rows is 20. Two ball joints pin two points of the upper arm, which leaves it free to turn about the line through them: exactly the hinge. Six rows say what five said before, so mobility is $21 - 20 = 1$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Two ball joints on one rigid body allow only the rotation about the line through them, which is what the hinge on that line allowed. The freedom is unchanged; the row count is not.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: No: it still has one freedom, and one of the 21 rows says nothing new.** The rank of the 21 rows is 20. Two ball joints pin two points of the upper arm, which leaves it free to turn about the line through them: exactly the hinge. Six rows say what five said before, so mobility is $21 - 20 = 1$.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §5&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §5&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Newton's residual alternates between two values and never falls. The most likely cause?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q0" value="0"><span>The model has a redundant row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q0" value="1"><span>The tolerance is set too tight</span></label>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q0" value="2"><span>A Jacobian wrong by a constant factor, so each step overshoots</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A consistent redundant model still converges under least squares. Redundancy shows in the rank, not as an oscillating residual.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A tolerance decides when to stop, not where the iterate goes. A residual that alternates is a step that is wrong in size.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

With $J/2$ in place of $J$ every step is twice the Newton step and lands as far past the root as it started. Check the Jacobian by finite differences.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** In a least-squares fit $X\hat\beta \approx y$, the residual $e = y - X\hat\beta$ is orthogonal to

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q1" value="0"><span>every column of X, ones included</span></label>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q1" value="1"><span>the data vector y</span></label>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q1" value="2"><span>the x column only, not the column of ones</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$X^\top(y - X\hat\beta) = 0$ is the normal equations. The fit is the orthogonal projection of $y$ onto the columns of $X$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Then $\|y\|^2$ would equal the residual's norm plus nothing. The residual is orthogonal to the column space; $y$ is generally not in it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The normal equations hold row by row: $\sum e_i = 0$ from the ones column is the first of them, and it is why the line passes through the mean point.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** You pass a non-symmetric matrix to `numpy.linalg.eigh`. What happens?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q2" value="0"><span>It raises an error</span></label>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q2" value="1"><span>It returns the eigenvalues of the matrix built from its lower triangle, with no warning</span></label>
  <label class="nb-option"><input type="radio" name="quiz-972e53d297-q2" value="2"><span>It returns the real parts of the true eigenvalues</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-972e53d297-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It does not check. It reads one triangle and assumes the other mirrors it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

`eigh` reads only the lower triangle by default, so the answer belongs to a different, symmetric matrix. Check `np.allclose(A, A.T)` first.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Its answer has nothing to do with the true eigenvalues: it solves the symmetric matrix its triangle describes.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. A Jacobian wrong by a constant factor, so each step overshoots.** With $J/2$ in place of $J$ every step is twice the Newton step and lands as far past the root as it started. Check the Jacobian by finite differences.

**2. every column of X, ones included.** $X^\top(y - X\hat\beta) = 0$ is the normal equations. The fit is the orthogonal projection of $y$ onto the columns of $X$.

**3. It returns the eigenvalues of the matrix built from its lower triangle, with no warning.** `eigh` reads only the lower triangle by default, so the answer belongs to a different, symmetric matrix. Check `np.allclose(A, A.T)` first.

</details>

</div>

## 1. The question, the parts, and the two angles

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the corner's design points $P_k$ ($k \in \mathcal{K}$) and a drive $\theta \in \Theta$, find for each $\theta$ the wheel-centre travel $\Delta z(\theta)$, the axle's outboard unit vector $n(\theta)$, and from it the camber $\gamma(\theta)$ and the toe $\tau(\theta)$; then find the simplest model whose $\gamma$ is within $\varepsilon$ of the truth over all of $\Theta$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{K}$ | $\text{finite set}$ | point names: `lcaf`, `lcar`, `ucaf`, `ucar`, `tri`, `lbj`, `ubj`, `wc`, `wco`, `tro` |
| $P_k$ | $\mathbb{R}^3$ | design position of point $k$; $x$ outboard, $y$ forward, $z$ up; m |
| $\theta$ | $\Theta = [-0.10,\ 0.10]$ | the drive (data): lower-arm rotation about its hinge from design, rad |
| $w_c(\theta),\ w_{co}(\theta)$ | $\mathbb{R}^3$ | wheel centre, and a point on the axle outboard of it, m |
| $n(\theta)$ | $S^2 \subset \mathbb{R}^3$ | axle unit vector $(w_{co} - w_c) / \lVert w_{co} - w_c \rVert$, dimensionless |
| $\gamma(\theta)$ | $(-90°,\ 90°)$ | camber $\arcsin(-n_z)$, deg; positive when the top of the wheel leans out |
| $\psi(\theta)$ | $(-180°,\ 180°]$ | plan-view heading $\operatorname{atan2}(n_y, n_x)$ of the axle, deg |
| $\tau(\theta)$ | $(-180°,\ 180°]$ | toe: $\psi(\theta) - \psi(0)$, deg; positive for toe-in |
| $\Delta z(\theta)$ | $\mathbb{R}$ | wheel-centre height change from design, mm |
| $\varepsilon$ | $\mathbb{R}_{>0}$ | the question's tolerance on camber: 0.1° |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The design points $P_k$ ($k \in \mathcal{K}$, in metres) fix the corner's geometry at rest, and driving the lower arm to angle $\theta \in \Theta$ (rad) moves the upright and hence the two axle points $w_c(\theta)$ and $w_{co}(\theta)$ in $\mathbb{R}^3$. From $w_c(\theta)$ alone we read the wheel-centre travel $\Delta z(\theta)$ (converted from metres to millimetres), while normalising $w_{co}(\theta) - w_c(\theta)$ produces the dimensionless axle unit vector $n(\theta) \in S^2$. Its vertical component $n_z$ gives camber $\gamma(\theta) = \arcsin(-n_z)$, and its horizontal components $(n_x, n_y)$ give heading $\psi(\theta)$ and toe $\tau(\theta) = \psi(\theta) - \psi(0)$, both in degrees; candidate models are judged by whether their camber curve stays within $\varepsilon = 0.1°$ of the full model across $\Theta$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$P_k$ — design coordinates and axis convention</summary>

All design points $P_k \in \mathbb{R}^3$ live in one right-hand world frame in metres: $x$ outboard, $y$ forward, $z$ up. Because the signs of camber and toe depend on $x$ pointing outboard, mirroring to a left-hand corner flips the sign conventions.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta \in \Theta$ — driven input, not wheel height</summary>

The sweep prescribes the lower arm's hinge rotation $\theta$ in radians over $[-0.10,\ 0.10]$, rather than prescribing wheel height directly. The vertical wheel-centre travel $\Delta z(\theta) = 1000\,(w_{c,z}(\theta) - P_{\mathrm{wc},z})$ is an output in millimetres, not the independent variable.

</details>

<details class="nb-fold" markdown="1">
<summary>$n(\theta) \in S^2$ — outboard axle unit vector</summary>

Defined as $(w_{co} - w_c)/\lVert w_{co} - w_c \rVert$, $n(\theta)$ lies on the unit sphere $S^2 \subset \mathbb{R}^3$ and is dimensionless, so its direction does not depend on how far outboard $w_{co}$ sits from $w_c$. The wheel plane is perpendicular to $n(\theta)$, so tilting the wheel tilts $n(\theta)$ by the same angle.

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma(\theta)$ — camber and its minus sign</summary>

Camber $\gamma = \arcsin(-n_z)$ is positive when the top of the wheel leans outboard, which dips the outboard end of the axle downward ($n_z < 0$) and explains the minus sign inside $\arcsin$. It is reported in degrees and judged against the tolerance $\varepsilon = 0.1°$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\psi(\theta)$ and $\tau(\theta)$ — heading versus toe</summary>

$\psi(\theta) = \operatorname{atan2}(n_y, n_x)$ is the absolute plan-view direction of the axle, whereas toe $\tau(\theta) = \psi(\theta) - \psi(0)$ is its change relative to the design pose $\theta = 0$. On this right-hand corner ($x$ outboard, $y$ forward), positive $n_y$ swings the outboard axle end forward and turns the front of the wheel inboard (toe-in).

</details>

</details>

</details>

**The question.** The chapter's problem has two halves. *How far does camber change over
±40 mm of travel* needs a model that turns travel into an angle. *What is the simplest
model that answers to 0.1°* needs a way to compare models, by the size of what each one
leaves out against the tolerance. Both halves start from the same object.

**The parts.** A double-wishbone corner: two wishbones, each hinged to the body at two
pivots and joined to the upright by a ball joint; an upright carrying the hub, so upright and
wheel turn together; a tie rod from the steering rack to an arm on the upright, which stops
the upright turning about the line through its ball joints. In otkd's example these are
four bodies, and each owns the geometry points it carries:

<!-- table:cards -->

| body | part | points it owns |
|---|---|---|
| `ground` | the car's body, fixed: the frame everything is measured in | `lcaf`, `lcar`, `ucaf`, `ucar`, `tri` |
    | `lca` | lower wishbone (A-arm) | (none: its joints are shared sites) |
    | `uca` | upper wishbone | (none: its joints are shared sites) |
    | `up` | upright, with the hub and the wheel bolted to it | `lbj`, `ubj`, `wc`, `wco`, `tro` |

`lcaf`, `lcar` and `ucaf`, `ucar` are the front and rear pivots of each wishbone; `lbj`,
`ubj` the ball joints; `tri`, `tro` the tie rod's inner and outer ends; `wc` the wheel centre
and `wco` a point 0.100 m outboard on the axle. The tie rod is not a
body at all: §3 says why.

**Axes.** $x$ lateral (positive outboard), $y$ forward, $z$ up, metres: a right-hand corner.

**The two angles.** Both come from the axle's outboard unit vector
$n = (w_{co} - w_c)/|w_{co} - w_c|$. The wheel's plane is perpendicular to $n$.

- **Camber** is the wheel plane's tilt from vertical in the front view, positive when the
  top of the wheel leans *out*. Tipping the top out dips the axle's outboard end, so
  $n_z < 0$, and $\text{camber} = \arcsin(-n_z)$.
- **Toe** is the change of the axle's plan-view heading $\psi = \operatorname{atan2}(n_y, n_x)$
  from design, positive for toe-in. A positive $n_y$ points the outboard end forward, which
  turns the front of the wheel inboard: toe-in on a right-hand corner.

At the design pose $n = (1, 0, 0)$, so this illustrative geometry
starts at zero camber and zero toe.

**What the study drives.** Not the wheel: the lower arm's angle about its hinge, from
−0.10 to +0.10 rad in 81 steps. That moves the wheel centre from
-42.4 mm to +42.5 mm, the chapter's ±40 mm with a little to spare.
Choosing the input is part of the model; otkd's `ride-height` example drives the road instead.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-ec7c5379c9" data-nb-payload="{&quot;id&quot;:&quot;pred-ec7c5379c9&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s01 §1&quot;}" markdown="1">

**Predict first.** Over that sweep, about ±42 mm of wheel-centre travel, how much does the camber change from one end to the other?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-ec7c5379c9" value="0"><span>about 0.2 degrees</span></label>
  <label class="nb-option"><input type="radio" name="pred-ec7c5379c9" value="1"><span>about 10 degrees</span></label>
  <label class="nb-option"><input type="radio" name="pred-ec7c5379c9" value="2"><span>about 2 degrees</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the size of the question's tolerance, not of the effect. If the effect were that small, no model would be worth building.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A wheel leaning that far would be visible from across the road. A double wishbone is laid out to keep the wheel nearly upright; it tilts, but by degrees, not tens.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The arms are of unequal length and not parallel, so the upright tilts as it rises: a couple of degrees over the travel, about twenty times the tolerance.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: about 2 degrees.** The arms are of unequal length and not parallel, so the upright tilts as it rises: a couple of degrees over the travel, about twenty times the tolerance.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-ec7c5379c9" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="z, up (m) against x, outboard (m)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.3</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.44</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.58</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.72</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.86</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">0.096</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.208</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.32</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.432</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.544</text><polyline points="74.0,214.6 98.9,147.3 140.3,66.0 388.9,45.1 388.9,45.1 405.4,142.6 422.0,216.9 422.0,216.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">linkage</text><polyline points="455.1,138.0 538.0,138.0" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">axle</text><polyline points="455.1,230.9 455.1,45.1" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="238" y1="16" x2="260" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="266" y="20" font-size="13" class="text-ink">wheel</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x, outboard (m)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">z, up (m)</text></svg>
</div>

At +0.0000 rad the wheel centre has moved +0.0 mm; camber +0.000°, toe +0.000°.

Over the whole sweep camber runs from +0.899° (full droop) to -1.129° (full bump): a change of 2.03°, 20 times the 0.1° tolerance. The wheel leans in at the top as it rises. Toe moves too, from +0.651° to -0.622° (bump steer), which a front view cannot see. These are otkd's committed results for this example (the book's payload); the rest of the notebook is about the equations that produce them.

</details>

</div>

:::figure nb-s01-corner

## 2. Three files and a library

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a topology $\mathcal{T}$, a kind library $\mathcal{L}$, a geometry $g$ and a study $\sigma$, find the compiled problem: the rows $\Phi(q; g, \theta)$ and their Jacobian $J = \partial \Phi / \partial q$ as functions of $(q, g, \theta)$, derived from $(\mathcal{T}, \mathcal{L})$ alone, so that a new $g$ needs no new derivation.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{T}$ | $\text{topology}$ | bodies, sites, joints with their kinds, actuators; no numbers |
| $\mathcal{L}$ | $\text{kind library}$ | `constraints.yaml`: each kind's family and component modes |
| $g$ | $\mathbb{R}^{n_g}$ | geometry numbers: point coordinates (m), site-frame entries (dimensionless), lengths (m), compliances (m/N or rad/(N·m)) |
| $n_g$ | $\mathbb{N}$ | how many geometry numbers $\mathcal{T}$ asks for |
| $\sigma$ | $\text{study}$ | drivers and their laws, loads, dropped rows, swept numbers |
| $q$ | $\mathbb{R}^{n}$ | the unknowns: every moving body's pose (§4) |
| $\theta$ | $\mathbb{R}^{a}$ | drive values, one per actuator; rad or m |
| $\Phi$ | $\mathbb{R}^{n} \times \mathbb{R}^{n_g} \times \mathbb{R}^{a} \to \mathbb{R}^{r}$ | the $r$ rows; each carries its own unit (m, rad or none) |
| $J$ | $\mathbb{R}^{r \times n}$ | $\partial \Phi / \partial q$, derived symbolically |
| $\kappa$ | $(\mathcal{T}, \mathcal{L}) \mapsto \text{string}$ | the compile cache key |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

`otkd` splits a model into symbolic structure and numerical data: the topology $\mathcal{T}$ and the kind library $\mathcal{L}$ determine the cache key $\kappa(\mathcal{T}, \mathcal{L})$ and generate the symbolic residual map $\Phi(q; g, \theta)$ and its Jacobian $J = \partial \Phi / \partial q$ once. The geometry vector $g \in \mathbb{R}^{n_g}$ supplies the design numbers (coordinates, site frames, lengths and compliances), while the study $\sigma$ supplies the drive values $\theta \in \mathbb{R}^a$ and any loads or dropped rows. Evaluating $\Phi$ and $J$ at a candidate pose $q \in \mathbb{R}^n$ plugs $(q, g, \theta)$ into those compiled expressions without re-deriving them when $g$ changes.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{T}$ and $\mathcal{L}$ — structure without numbers</summary>

$\mathcal{T}$ (`topology.yaml`) names bodies, sites, joints and actuators, while $\mathcal{L}$ (`constraints.yaml`) defines what each joint kind means as component modes. Neither file holds coordinates or lengths, so one symbolic derivation serves every geometry sharing that layout.

</details>

<details class="nb-fold" markdown="1">
<summary>$g \in \mathbb{R}^{n_g}$ — packed geometry parameters</summary>

All numerical entries from `geometry.yaml` — point coordinates (m), site-frame matrix entries (dimensionless), axial lengths (m) and spring compliances (m/N or rad/(N·m)) — are packed into one vector of length $n_g$. Do not confuse $g$ with the unknown pose $q$: $g$ is fixed during a solve and varies only across design variants.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Phi(q; g, \theta)$ and $J$ — compiled residual map and Jacobian</summary>

$\Phi$ maps unknowns $q \in \mathbb{R}^n$, geometry $g \in \mathbb{R}^{n_g}$ and drives $\theta \in \mathbb{R}^a$ to $r$ scalar residuals whose units vary by row (metres, radians or dimensionless). Its Jacobian $J = \partial \Phi / \partial q \in \mathbb{R}^{r \times n}$ is differentiated symbolically with respect to $q$ only, treating $g$ and $\theta$ as parameters.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta \in \mathbb{R}^a$ and $\sigma$ — the study&#x27;s prescribed inputs</summary>

$\sigma$ (`study.yaml`) states the question being asked — which actuators are driven, which rows are dropped and which parameters are swept — and $\theta$ holds the $a$ scalar drive values (radians for rotational actuators, metres for translational ones). Changing $\sigma$ changes the question without altering the mechanism's geometry $g$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa(\mathcal{T}, \mathcal{L})$ — compile cache key</summary>

$\kappa$ is a string computed solely from topology $\mathcal{T}$ and kind library $\mathcal{L}$, never from $g$. Two geometries with the same $\kappa$ reuse the exact same compiled $\Phi$ and $J$ expressions.

</details>

</details>

</details>

otkd owns no model. It reads four files:

<!-- table:cards -->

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
corner 67 of them (30 `point`, 36 `site`, 1 `length`
entries: point coordinates, the nine entries of each frame joint's site axes, and the tie
rod's length). The compiled functions take $(q, g, \theta)$: pose, geometry, drive.

**Checked here.** Moving the lower ball joint 5 mm outboard changes exactly
`point.lbj.0` in $g$. The compile cache key (topology plus
kinds) is unchanged, and the second `compile`
returned the very same row expressions, not a re-derivation.
The derivation is the slow part (tens of seconds for this corner), so it is done once per topology.

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/double-wishbone/topology.yaml:1</summary>

```yaml
id: dw-1dof
constraints: ../constraints.yaml

# The book's §1: the wishbone as one rigid body per arm, one degree of freedom.
bodies:
  ground: {fixed: true, points: [lcaf, lcar, ucaf, ucar, tri]}
  lca: {points: []}
  uca: {points: []}
  up: {points: [lbj, ubj, wc, wco, tro]}

roles: {axle: [wc, wco]}

sites:
  lca-hinge: {origin: lcaf, z: lca-axis}
  uca-hinge: {origin: ucaf, z: uca-axis}
  lbj: {origin: lbj}
  ubj: {origin: ubj}
  tri: {origin: tri}
  tro: {origin: tro}

joints:
  - {name: lca-ground, kind: revolute, a: ground, b: lca, site: lca-hinge}
  - {name: uca-ground, kind: revolute, a: ground, b: uca, site: uca-hinge}
  - {name: lca-up, kind: spherical, a: lca, b: up, site: lbj}
  - {name: uca-up, kind: spherical, a: uca, b: up, site: ubj}
  - {name: tie-rod, kind: distance, a: ground, b: up, from: tri, to: tro}

actuators:
  - {name: lca-drive, joint: lca-ground, dof: rz, effort: position}
```

</details>

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/double-wishbone/study.yaml:1</summary>

```yaml
# ±0.10 rad of lower-arm rotation is ±42 mm of wheel-centre travel (a 0.42 m arm, amplified a
# little by the upright). The original ±0.35 rad assumed a 0.2 m arm; with this geometry it
# would be a 290 mm sweep. See docs/config-layer.md §10.
analysis: kinematics

drivers:
  - actuator: lca-drive
    law: {kind: linear, from: -0.10, to: 0.10, steps: 81}
```

</details>

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/double-wishbone/geometry.yaml:1</summary>

```yaml
# Every number in the model, in metres, at the design position.
# x lateral (positive outboard), y forward, z up. Illustrative, not a measured car.

points:
  lcaf: [0.300, 0.120, 0.150]
  lcar: [0.300, -0.120, 0.160]
  lbj: [0.720, 0.010, 0.150]
  ucaf: [0.380, 0.100, 0.480]
  ucar: [0.380, -0.100, 0.470]
  ubj: [0.680, 0.000, 0.520]
  wc: [0.760, 0.000, 0.320]
  wco: [0.860, 0.000, 0.320]
  tri: [0.330, 0.140, 0.300]
  tro: [0.700, 0.120, 0.310]

axes:
  lca-axis: [0.000000000, -0.999133073, 0.041630545]   # lcaf -> lcar, unit
  uca-axis: [0.000000000, -0.998752339, -0.049937617]  # ucaf -> ucar, unit

# `tie-rod.length` is omitted: it defaults to the design separation, which is exact.
# Giving it explicitly is a check; a rounded value is a real (if tiny) modelling error.

scalars:
  tyre-radius: 0.200
```

</details>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.problem.compile._key` — `solvers/otkd/src/open_textbook/otkd/problem/compile.py:435`</summary>

The compile cache key: topology and kinds, never geometry.

```python
def _key(model: Model) -> str:
    return model.topology.model_dump_json() + "|" + "|".join(
        f"{name}:{kind.model_dump_json()}" for name, kind in sorted(model.kinds.items())
    )
```

</details>

## 3. Bodies, sites, and a joint as six components

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given bodies $A \ne B$ with poses $(p_A, R_A)$ and $(p_B, R_B)$, a site with origin $o$ and frame $C$, and a kind $\mu$ assigning each component $i \in \mathcal{C}$ a mode, find the scalar rows the joint contributes: $d_i = 0$ or $V_i = 0$ for each locked $i$, nothing for a free $i$, and a potential term $\tfrac12 g_i^2 / c_i$ for a spring $i$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{B}$ | $\text{finite set}$ | bodies: one fixed (`ground`), the rest moving |
| $A, B$ | $\mathcal{B},\ A \ne B$ | the bodies a joint connects, in the order `a → b` |
| $p_A, p_B$ | $\mathbb{R}^3$ | body positions, m |
| $R_A, R_B$ | $SO(3)$ | body rotations, dimensionless |
| $q_A, q_B$ | $S^3 \subset \mathbb{R}^4$ | the bodies' unit quaternions (§4) |
| $o$ | $\mathbb{R}^3$ | site origin, world coordinates at design, m |
| $C$ | $SO(3)$ | site frame: columns are the site's $x, y, z$ in world; $z$ is the joint axis |
| $x_A, x_B$ | $\mathbb{R}^3$ | the site as carried by each body, $p + R o$, m |
| $d$ | $\mathbb{R}^3$ | relative translation $C^{\mathsf T} R_A^{\mathsf T} (x_B - x_A)$, components $t_x, t_y, t_z$, m |
| $\phi,\ u$ | $\mathbb{R} \times S^2$ | angle (rad) and unit axis of the relative rotation of $B$ from $A$ |
| $V$ | $\mathbb{R}^3$ | vector part of $q_A^{-1} q_B$ in the site frame, components $r_x, r_y, r_z$, dimensionless |
| $\mathcal{C}$ | $\{t_x, t_y, t_z, r_x, r_y, r_z\}$ | components of the `frame` family; `axial` has $\{\text{length}\}$, `plane` has $\{\text{gap}\}$ |
| $\mu$ | $\mathcal{C} \to \{\text{locked}, \text{free}, \text{spring}\}$ | a kind: the mode of each component |
| $g_i$ | $\mathbb{R}$ | the residual of component $i$ ($d_i$, $V_i$, or a length or gap error); m or none |
| $c_i$ | $\mathbb{R}_{\ge 0}$ | compliance of a spring component, m/N or rad/(N·m) |
| $L$ | $\mathbb{R}_{>0}$ | a `distance` joint's length, m |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

For two bodies $A, B \in \mathcal{B}$ sharing a site $(o, C)$ at design, their poses $(p_A, R_A)$ and $(p_B, R_B)$ carry the common origin $o$ to $x_A$ and $x_B$ in world coordinates, and projecting $x_B - x_A$ back through $R_A^{\mathsf T}$ and $C^{\mathsf T}$ yields the three translation residuals $d = (t_x, t_y, t_z)$ in metres. In parallel, the relative quaternion $q_A^{-1} q_B$ projected into the site frame $C$ yields the three dimensionless rotation residuals $V = (r_x, r_y, r_z)$. The joint's kind $\mu$ maps each component $i \in \mathcal{C}$ to its role: a hard row $g_i = 0$ if `locked`, nothing if `free`, or a potential term $\tfrac12 g_i^2 / c_i$ if `spring`; `axial` and `plane` families instead supply one scalar residual (`length` using $L$, or `gap`).

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$o$ and $C \in SO(3)$ — site origin and frame</summary>

$o \in \mathbb{R}^3$ is the site's world position at design (m), and the columns of $C \in SO(3)$ are the site's local $x, y, z$ unit axes in world coordinates. By convention the third column (site $z$) is the joint axis, so a revolute joint frees $r_z$ and a prismatic joint frees $t_z$.

</details>

<details class="nb-fold" markdown="1">
<summary>$x<em>A, x</em>B$ and $d \in \mathbb{R}^3$ — relative site translation</summary>

Because every body frame coincides with the world frame at design, body $A$ carries $o$ to $x_A = p_A + R_A o$, and similarly $x_B = p_B + R_B o$. Multiplying $x_B - x_A$ by $C^{\mathsf T} R_A^{\mathsf T}$ expresses the separation in $A$'s moving copy of the site frame, giving the components $(t_x, t_y, t_z)$ in metres.

</details>

<details class="nb-fold" markdown="1">
<summary>$q<em>A, q</em>B$ and $V \in \mathbb{R}^3$ — quaternion rotation residual</summary>

$q_A, q_B \in S^3$ encode the same orientations as $R_A, R_B \in SO(3)$, and $q_A^{-1} q_B$ is the relative rotation of $B$ from $A$ by angle $\phi$ about unit axis $u \in S^2$. Its vector part in the site frame, $V = C^{\mathsf T} \operatorname{vec}(q_A^{-1} q_B) = \sin(\phi/2)\, C^{\mathsf T} u$, is dimensionless and polynomial in the unknowns, avoiding trigonometric singularities at $\phi = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{C}$ and $\mu$ — component set and kind map</summary>

For `frame` joints $\mathcal{C} = \{t_x, t_y, t_z, r_x, r_y, r_z\}$, while `axial` has $\{\text{length}\}$ and `plane` has $\{\text{gap}\}$. A kind $\mu$ assigns every component in $\mathcal{C}$ one of `locked`, `free` or `spring` with no implicit defaults, and the body ordering `a → b` sets the sign of $d$ and $V$.

</details>

<details class="nb-fold" markdown="1">
<summary>$g<em>i$ and $c</em>i$ — generic residual and spring compliance</summary>

$g_i \in \mathbb{R}$ stands for whichever scalar component residual applies ($d_i$, $V_i$, length error or plane gap), in metres or dimensionless. Compliance $c_i \ge 0$ is the inverse of stiffness (m/N or rad/(N·m)), so a smaller $c_i$ is stiffer and $c_i = 0$ is the rigid limit; do not confuse $g_i$ here with the geometry vector $g$ of §2.

</details>

<details class="nb-fold" markdown="1">
<summary>$L \in \mathbb{R}_{&gt;0}$ — distance-joint length</summary>

An `axial` `distance` joint writes one scalar row $\lVert x_B - x_A \rVert - L = 0$ in metres between a point on $A$ and a point on $B$, without introducing an intermediate rigid body.

</details>

</details>

</details>

**A site** is a named point with axes: an origin $o$ and a frame $C$ (columns: the site's
$x, y, z$ in world). Every body's local frame *is* the world frame at the design pose, so a
joint's site is one point that both bodies share at design, and geometry is written once,
in world coordinates, as CAD exports it.

**A joint between bodies $A$ and $B$ at a site** compares where each body puts that site.
With poses $(p_A, R_A)$ and $(p_B, R_B)$:

$$
x_A = p_A + R_A o,\qquad x_B = p_B + R_B o,\qquad
d = C^{\mathsf T} R_A^{\mathsf T} (x_B - x_A).
$$

$d$ is $B$'s displacement from $A$ at the site, in $A$'s copy of the site frame: three
components $t_x, t_y, t_z$. For the relative rotation, take the quaternion $q_A^{-1} q_B$. A
rotation by $\phi$ about a unit axis $u$ is the quaternion
$(\cos\tfrac\phi2,\ \sin\tfrac\phi2\, u)$, so the vector part in the site frame is

$$
V = C^{\mathsf T} \operatorname{vec}(q_A^{-1} q_B) = \sin\tfrac\phi2\; C^{\mathsf T} u,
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

<!-- table:cards -->

| kind | family | locked | free | spring | hard rows |
|---|---|---|---|---|---|
| `spherical` | frame | tx, ty, tz | rx, ry, rz | — | 3 |
    | `revolute` | frame | tx, ty, tz, rx, ry | rz | — | 5 |
    | `cylindrical` | frame | tx, ty, rx, ry | tz, rz | — | 4 |
    | `planar` | frame | tz, rx, ry | tx, ty, rz | — | 3 |
    | `prismatic` | frame | tx, ty, rx, ry, rz | tz | — | 5 |
    | `universal` | frame | tx, ty, tz, rx | ry, rz | — | 4 |
    | `rigid` | frame | tx, ty, tz, rx, ry, rz | — | — | 6 |
    | `bushed` | frame | — | — | tx, ty, tz, rx, ry, rz | 0 |
    | `distance` | axial | length | — | — | 1 |
    | `plane-gap` | plane | gap | — | — | 1 |

The `axial` and `plane` families have one component each: `length`, the distance between a
point on $A$ and a point on $B$, and `gap`, a point's signed height above a plane.

**The corner's joints**, and the rows each writes:

<!-- table:cards -->

| joint | kind | bodies | rows |
|---|---|---|---|
| `lca-ground` | `revolute` | `ground` → `lca` | `lca-ground.tx`, `lca-ground.ty`, `lca-ground.tz`, `lca-ground.rx`, `lca-ground.ry` |
    | `uca-ground` | `revolute` | `ground` → `uca` | `uca-ground.tx`, `uca-ground.ty`, `uca-ground.tz`, `uca-ground.rx`, `uca-ground.ry` |
    | `lca-up` | `spherical` | `lca` → `up` | `lca-up.tx`, `lca-up.ty`, `lca-up.tz` |
    | `uca-up` | `spherical` | `uca` → `up` | `uca-up.tx`, `uca-up.ty`, `uca-up.tz` |
    | `tie-rod` | `distance` | `ground` → `up` | `tie-rod.length` |

17 hard rows in all.

**An actuator** names one *free* component of one frame joint: `lca-drive` acts on
`lca-ground.rz`, the lower arm's hinge angle. A rotational actuator needs exactly one free
rotation on its joint, because "the angle" is not a single coordinate of a joint free about
two axes.

**Why the tie rod is a distance, not a body.** A rod with a ball joint at each end can spin
about its own axis, and nothing resists it. As a fifth body it would add 6 freedoms and 6 rows,
and the count becomes $6 \times 4 - (2 \times 5 + 4 \times 3) = 2$: the
wheel's travel plus that idle spin, which no actuator drives, so `check` would refuse the
model. The `distance` row, $|x_B - x_A| - L = 0$, says only what the rod does: it keeps two
points a fixed distance apart.

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/constraints.yaml:30-77</summary>

The kind library the examples share. Every component must be listed: omission is an error, not a default.

```yaml
constraint_kinds:
  spherical:
    family: frame
    modes: {tx: locked, ty: locked, tz: locked, rx: free,   ry: free,   rz: free}

  revolute:
    family: frame
    modes: {tx: locked, ty: locked, tz: locked, rx: locked, ry: locked, rz: free}

  cylindrical:
    family: frame
    modes: {tx: locked, ty: locked, tz: free,   rx: locked, ry: locked, rz: free}

  planar:
    family: frame
    modes: {tx: free,   ty: free,   tz: locked, rx: locked, ry: locked, rz: free}

  # Slides along the site's z, which is also the axis a revolute would turn about. A
  # vertical slide for a road body needs a site whose z is up; that is the whole of it.
  prismatic:
    family: frame
    modes: {tx: locked, ty: locked, tz: free,   rx: locked, ry: locked, rz: locked}

  universal:
    family: frame
    modes: {tx: locked, ty: locked, tz: locked, rx: locked, ry: free,   rz: free}

  rigid:
    family: frame
    modes: {tx: locked, ty: locked, tz: locked, rx: locked, ry: locked, rz: locked}

  # Every component compliant: the joint is located and oriented by its bushes. What the
  # book's §4 needs if the compliance is at the inner pivots rather than the tie rod.
  bushed:
    family: frame
    modes: {tx: spring, ty: spring, tz: spring, rx: spring, ry: spring, rz: spring}

  distance:
    family: axial
    modes: {length: locked}

  # A point held a fixed perpendicular distance from a plane: a wheel of radius `gap`
  # touching a road, with the plane at the `from` site and the wheel centre at `to`. Set
  # `gap: spring` for a compliant tyre; that makes the study an equilibrium problem, with
  # the same machinery §4 uses.
  plane-gap:
    family: plane
    modes: {gap: locked}
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When the component model of a joint breaks</summary>

- **Assumes:** every component is exactly locked, free or linearly compliant, in the site's fixed frame
- **When it fails:** a joint with play, an end stop, or a coupling such as a screw ($d_z$ tied to $\theta_z$) is not a mode map; forced into one it gives a row set that still passes `check` but describes a different part
- **Check:** go through the six components of each joint and ask what the real part allows along each; a coupling needs a new family, not a new kind

</details>

## 4. Unknowns and rows

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the moving bodies $\mathcal{M}$ and the corner's joints and actuator, find the unknown vector $q$ and the row map $\Phi$ (hard, driver, norm and spring rows) such that $\Phi(q_0; g, 0) = 0$ at the design pose; then ask which rows $q$ needs for every solution to be a rigid pose of each body.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{M}$ | $\subset \mathcal{B}$ | the moving bodies: `lca`, `uca`, `up` |
| $p_b$ | $\mathbb{R}^3$ | position of body $b \in \mathcal{M}$, m |
| $q_b = (q_w, v)$ | $\mathbb{R}^4$ | quaternion of body $b$, $v = (q_x, q_y, q_z)$; a rotation only when $\lVert q_b \rVert = 1$ |
| $R(q_b)$ | $\mathbb{R}^{3 \times 3}$ | $(q_w^2 - \lVert v \rVert^2) I + 2 v v^{\mathsf T} + 2 q_w [v]_\times$ |
| $q$ | $\mathbb{R}^{n},\ n = 7 \lvert \mathcal{M} \rvert$ | the unknowns: $(p_b, q_b)$ for each moving body |
| $q_0$ | $\mathbb{R}^{n}$ | design pose: $p_b = 0$, $q_b = (1, 0, 0, 0)$ |
| $g$ | $\mathbb{R}^{n_g}$ | geometry numbers (§2), held fixed here |
| $\theta$ | $\mathbb{R}$ | the drive: lower-arm hinge angle, rad |
| $\Phi$ | $\mathbb{R}^{n} \to \mathbb{R}^{r}$ | rows in otkd's order: joint rows, drivers, norms; m, rad or none |
| $J$ | $\mathbb{R}^{r \times n}$ | $\partial \Phi / \partial q$ at $q_0$ |
| $J_c$ | $\mathbb{R}^{r_c \times n}$ | the hard and norm rows of $J$, driver left out |
| $L$ | $\mathbb{R}_{>0}$ | tie-rod length, m |
| $\Pi$ | $\mathbb{R}^{n} \to \mathbb{R}$ | potential of the spring terms and loads, J |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Each moving body $b \in \mathcal{M}$ contributes seven unknowns $(p_b, q_b) \in \mathbb{R}^3 \times \mathbb{R}^4$, stacked into $q \in \mathbb{R}^n$ with $n = 7 \lvert \mathcal{M} \rvert$ and known design pose $q_0$. With geometry $g$ fixed and drive $\theta$ applied, $\Phi(q; g, \theta)$ collects every non-spring scalar equation in order — joint hard rows (including axial length $L$), driver rows and one norm row per moving body — while any `spring` components and external loads enter the potential $\Pi(q)$ in joules. Differentiating $\Phi$ at $q_0$ gives the full Jacobian $J \in \mathbb{R}^{r \times n}$, and leaving out the driver rows gives the constraint Jacobian $J_c \in \mathbb{R}^{r_c \times n}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q<em>b = (q</em>w, v)$ versus $q$ — body quaternion and stacked pose</summary>

Do not confuse a single body's four-number quaternion $q_b = (q_w, q_x, q_y, q_z) \in \mathbb{R}^4$ with the full unknown vector $q \in \mathbb{R}^n$ stacking $(p_b, q_b)$ over all moving bodies $b \in \mathcal{M}$. At the design pose $q_0$, every body has $p_b = 0$ and $q_b = (1, 0, 0, 0)$ because every body frame matches the world frame at rest.

</details>

<details class="nb-fold" markdown="1">
<summary>$R(q_b)$ — polynomial rotation formula</summary>

$R(q_b) = (q_w^2 - \lVert v \rVert^2) I + 2 v v^{\mathsf T} + 2 q_w [v]_\times$ maps $q_b \in \mathbb{R}^4$ to a $3 \times 3$ matrix using polynomials only, so its derivatives are smooth everywhere, including at $v = 0$. It represents a proper rotation in $SO(3)$ only when $\lVert q_b \rVert = 1$; $[v]_\times$ is the $3 \times 3$ skew-symmetric cross-product matrix of $v$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Phi$ — row groups and mixed units</summary>

$\Phi$ orders its $r$ scalar rows as hard joint rows (m, or dimensionless for $V_i$), then actuator driver rows (rad or m), then one norm row $\lVert q_b \rVert^2 - 1 = 0$ (dimensionless) per moving body. Because rows carry different physical units, residuals and tolerances must be read with each row's unit in mind.

</details>

<details class="nb-fold" markdown="1">
<summary>$J$ versus $J_c$ — full Jacobian and constraint Jacobian</summary>

$J = \partial \Phi / \partial q \in \mathbb{R}^{r \times n}$ includes the driver rows, whereas $J_c \in \mathbb{R}^{r_c \times n}$ keeps only the hard joint rows and the body norm rows. Omitting the drivers from $J_c$ isolates the freedoms of the unactuated mechanism.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Pi(q)$ — elastic and load potential</summary>

$\Pi(q) = \tfrac12 \sum g_i(q)^2 / c_i - \sum F \cdot x(q)$ has units of joules (N·m) and enters the solve only when the model has `spring` components or external loads; a purely rigid kinematic model solves $\Phi = 0$ without $\Pi$.

</details>

</details>

</details>

**Unknowns.** Each moving body has a position $p$ and a unit quaternion
$q = (q_w, q_x, q_y, q_z)$: 7 numbers. The corner has
3 moving bodies, so $n = 21$. The design pose is
exact and known: $p = 0$, $q = (1, 0, 0, 0)$ for every body, because every body's frame is the
world frame at design.

**Why a quaternion.** A rotation vector $\omega$ (angle times axis) has three numbers, but
$R = \exp([\omega]_\times)$ has a derivative of the form $0/0$ at $\omega = 0$, and $\omega = 0$
is the design pose every model is assembled, checked and first solved at. The quaternion's
rotation matrix

$$
R(q) = (q_w^2 - |v|^2)\, I + 2\, v v^{\mathsf T} + 2\, q_w [v]_\times, \qquad v = (q_x, q_y, q_z),
$$

is a polynomial, so every row and its Jacobian are exact everywhere. The cost is a fourth
number for three rotations, and one more row per body, the **norm row**
$q_w^2 + q_x^2 + q_y^2 + q_z^2 - 1 = 0$. Whether the joints would pin the fourth number
without it is the prediction below.

**Rows**, one scalar equation each, named `<joint>.<component>`:

<!-- table:cards -->

| group | from | expression | unit |
|---|---|---|---|
| hard | a `locked` frame component | $d_i$ or $V_i$ | m, or none |
| hard (axial) | a `distance` joint | $\lvert x_B - x_A \rvert - L$ | m |
| hard (plane) | a `plane-gap` joint | $n \cdot (x_B - x_A) - g$ | m |
| driver | a `position` actuator | $2 \operatorname{atan2}(V_i, w) - \theta$, or $d_i - \theta$ | rad or m |
| norm | each moving body | $\lvert q \rvert^2 - 1$ | none |
| spring | a `spring` component | the same $g_i(q)$, entering $\Pi = \tfrac12 \sum g_i^2 / c_i - \sum F \cdot x$ | m, or none |

The driver reads the signed angle about the site axis: near design $2\operatorname{atan2}(V_z, w)
\approx 2 V_z = 2\sin\tfrac\theta2 \approx \theta$. It is the only trigonometry in the model.

**`check` on the corner** evaluates every row at the design pose (each must be zero to
$10^{-9}$, or the model is not assembled):

<!-- table:cards -->

| row | group | unit | design residual |
|---|---|---|---|
| `lca-ground.tx` | hard | m | +0.0e+00 |
    | `lca-ground.ty` | hard | m | +0.0e+00 |
    | `lca-ground.tz` | hard | m | +6.1e-18 |
    | `lca-ground.rx` | hard | — | +0.0e+00 |
    | `lca-ground.ry` | hard | — | +0.0e+00 |
    | `uca-ground.tx` | hard | m | +0.0e+00 |
    | `uca-ground.ty` | hard | m | +0.0e+00 |
    | `uca-ground.tz` | hard | m | -6.9e-18 |
    | `uca-ground.rx` | hard | — | +0.0e+00 |
    | `uca-ground.ry` | hard | — | +0.0e+00 |
    | `lca-up.tx` | hard | m | +0.0e+00 |
    | `lca-up.ty` | hard | m | +0.0e+00 |
    | `lca-up.tz` | hard | m | +0.0e+00 |
    | `uca-up.tx` | hard | m | +0.0e+00 |
    | `uca-up.ty` | hard | m | +0.0e+00 |
    | `uca-up.tz` | hard | m | +0.0e+00 |
    | `tie-rod.length` | hard | m | +0.0e+00 |
    | `lca-ground.rz` | driver | rad | +0.0e+00 |
    | `lca.unit` | norm | — | +0.0e+00 |
    | `uca.unit` | norm | — | +0.0e+00 |
    | `up.unit` | norm | — | +0.0e+00 |

**The rows themselves**, from `otkd.compile` in the names `otkd compile --format latex`
prints ($P$ a design point, $C$ a site-frame entry, $p, q$ the unknowns, $\theta$ the drive).
The hinge's locked rotation about its site $x$, the driver, and a norm row:

$$\texttt{lca-ground.rx}:\quad C_{\text{lca-hinge},11} q_{\text{lca},x} + C_{\text{lca-hinge},21} q_{\text{lca},y} + C_{\text{lca-hinge},31} q_{\text{lca},z} = 0$$

$$\texttt{lca-ground.rz}:\quad - \theta_{\text{lca-drive}} + 2 \operatorname{atan}_{2}{\left(C_{\text{lca-hinge},13} q_{\text{lca},x} + C_{\text{lca-hinge},23} q_{\text{lca},y} + C_{\text{lca-hinge},33} q_{\text{lca},z},q_{\text{lca},w} \right)} = 0$$

$$\texttt{up.unit}:\quad q_{\text{up},w}^{2} + q_{\text{up},x}^{2} + q_{\text{up},y}^{2} + q_{\text{up},z}^{2} - 1 = 0$$

The ground side has $q_w = 1$, $v = 0$, so $V$ for a hinge to ground is $C^{\mathsf T} v_{\text{lca}}$,
linear. A translation row between two *moving* bodies multiplies two rotation matrices
and is expanded in full, which is why otkd derives rows and never asks for them by hand.
Operation counts of the expanded expressions:

<!-- table:cards -->

| row | operations |
|---|---|
| `lca-ground.tx` | 119 |
    | `lca-ground.rx` | 5 |
    | `uca-ground.tx` | 119 |
    | `lca-up.tx` | 1685 |
    | `tie-rod.length` | 437 |
    | `lca-ground.rz` | 8 |
    | `up.unit` | 8 |

<details class="nb-fold" markdown="1">
<summary>compile --format latex: lca-ground.tx and tie-rod.length</summary>

```text
lca-ground\,tx &: C_{\text{lca-hinge},11} P_{\text{lcaf},x} q_{\text{lca},w}^{2} + C_{\text{lca-hinge},11} P_{\text{lcaf},x} q_{\text{lca},x}^{2} - C_{\text{lca-hinge},11} P_{\text{lcaf},x} q_{\text{lca},y}^{2} - C_{\text{lca-hinge},11} P_{\text{lcaf},x} q_{\text{lca},z}^{2} - C_{\text{lca-hinge},11} P_{\text{lcaf},x} - 2 C_{\text{lca-hinge},11} P_{\text{lcaf},y} q_{\text{lca},w} q_{\text{lca},z} + 2 C_{\text{lca-hinge},11} P_{\text{lcaf},y} q_{\text{lca},x} q_{\text{lca},y} + 2 C_{\text{lca-hinge},11} P_{\text{lcaf},z} q_{\text{lca},w} q_{\text{lca},y} + 2 C_{\text{lca-hinge},11} P_{\text{lcaf},z} q_{\text{lca},x} q_{\text{lca},z} + C_{\text{lca-hinge},11} p_{\text{lca},x} + 2 C_{\text{lca-hinge},21} P_{\text{lcaf},x} q_{\text{lca},w} q_{\text{lca},z} + 2 C_{\text{lca-hinge},21} P_{\text{lcaf},x} q_{\text{lca},x} q_{\text{lca},y} + C_{\text{lca-hinge},21} P_{\text{lcaf},y} q_{\text{lca},w}^{2} - C_{\text{lca-hinge},21} P_{\text{lcaf},y} q_{\text{lca},x}^{2} + C_{\text{lca-hinge},21} P_{\text{lcaf},y} q_{\text{lca},y}^{2} - C_{\text{lca-hinge},21} P_{\text{lcaf},y} q_{\text{lca},z}^{2} - C_{\text{lca-hinge},21} P_{\text{lcaf},y} - 2 C_{\text{lca-hinge},21} P_{\text{lcaf},z} q_{\text{lca},w} q_{\text{lca},x} + 2 C_{\text{lca-hinge},21} P_{\text{lcaf},z} q_{\text{lca},y} q_{\text{lca},z} + C_{\text{lca-hinge},21} p_{\text{lca},y} - 2 C_{\text{lca-hinge},31} P_{\text{lcaf},x} q_{\text{lca},w} q_{\text{lca},y} + 2 C_{\text{lca-hinge},31} P_{\text{lcaf},x} q_{\text{lca},x} q_{\text{lca},z} + 2 C_{\text{lca-hinge},31} P_{\text{lcaf},y} q_{\text{lca},w} q_{\text{lca},x} + 2 C_{\text{lca-hinge},31} P_{\text{lcaf},y} q_{\text{lca},y} q_{\text{lca},z} + C_{\text{lca-hinge},31} P_{\text{lcaf},z} q_{\text{lca},w}^{2} - C_{\text{lca-hinge},31} P_{\text{lcaf},z} q_{\text{lca},x}^{2} - C_{\text{lca-hinge},31} P_{\text{lcaf},z} q_{\text{lca},y}^{2} + C_{\text{lca-hinge},31} P_{\text{lcaf},z} q_{\text{lca},z}^{2} - C_{\text{lca-hinge},31} P_{\text{lcaf},z} + C_{\text{lca-hinge},31} p_{\text{lca},z} = 0
tie-rod\,length &: - L_{\text{tie-rod}} + \sqrt{P_{\text{tri},x}^{2} - 2 P_{\text{tri},x} P_{\text{tro},x} q_{\text{up},w}^{2} - 2 P_{\text{tri},x} P_{\text{tro},x} q_{\text{up},x}^{2} + 2 P_{\text{tri},x} P_{\text{tro},x} q_{\text{up},y}^{2} + 2 P_{\text{tri},x} P_{\text{tro},x} q_{\text{up},z}^{2} + 4 P_{\text{tri},x} P_{\text{tro},y} q_{\text{up},w} q_{\text{up},z} - 4 P_{\text{tri},x} P_{\text{tro},y} q_{\text{up},x} q_{\text{up},y} - 4 P_{\text{tri},x} P_{\text{tro},z} q_{\text{up},w} q_{\text{up},y} - 4 P_{\text{tri},x} P_{\text{tro},z} q_{\text{up},x} q_{\text{up},z} - 2 P_{\text{tri},x} p_{\text{up},x} + P_{\text{tri},y}^{2} - 4 P_{\text{tri},y} P_{\text{tro},x} q_{\text{up},w} q_{\text{up},z} - 4 P_{\text{tri},y} P_{\text{tro},x} q_{\text{up},x} q_{\text{up},y} - 2 P_{\text{tri},y} P_{\text{tro},y} q_{\text{up},w}^{2} + 2 P_{\text{tri},y} P_{\text{tro},y} q_{\text{up},x}^{2} - 2 P_{\text{tri},y} P_{\text{tro},y} q_{\text{up},y}^{2} + 2 P_{\text{tri},y} P_{\text{tro},y} q_{\text{up},z}^{2} + 4 P_{\text{tri},y} P_{\text{tro},z} q_{\text{up},w} q_{\text{up},x} - 4 P_{\text{tri},y} P_{\text{tro},z} q_{\text{up},y} q_{\text{up},z} - 2 P_{\text{tri},y} p_{\text{up},y} + P_{\text{tri},z}^{2} + 4 P_{\text{tri},z} P_{\text{tro},x} q_{\text{up},w} q_{\text{up},y} - 4 P_{\text{tri},z} P_{\text{tro},x} q_{\text{up},x} q_{\text{up},z} - 4 P_{\text{tri},z} P_{\text{tro},y} q_{\text{up},w} q_{\text{up},x} - 4 P_{\text{tri},z} P_{\text{tro},y} q_{\text{up},y} q_{\text{up},z} - 2 P_{\text{tri},z} P_{\text{tro},z} q_{\text{up},w}^{2} + 2 P_{\text{tri},z} P_{\text{tro},z} q_{\text{up},x}^{2} + 2 P_{\text{tri},z} P_{\text{tro},z} q_{\text{up},y}^{2} - 2 P_{\text{tri},z} P_{\text{tro},z} q_{\text{up},z}^{2} - 2 P_{\text{tri},z} p_{\text{up},z} + P_{\text{tro},x}^{2} q_{\text{up},w}^{4} + 2 P_{\text{tro},x}^{2} q_{\text{up},w}^{2} q_{\text{up},x}^{2} + 2 P_{\text{tro},x}^{2} q_{\text{up},w}^{2} q_{\text{up},y}^{2} + 2 P_{\text{tro},x}^{2} q_{\text{up},w}^{2} q_{\text{up},z}^{2} + P_{\text{tro},x}^{2} q_{\text{up},x}^{4} + 2 P_{\text{tro},x}^{2} q_{\text{up},x}^{2} q_{\text{up},y}^{2} + 2 P_{\text{tro},x}^{2} q_{\text{up},x}^{2} q_{\text{up},z}^{2} + P_{\text{tro},x}^{2} q_{\text{up},y}^{4} + 2 P_{\text{tro},x}^{2} q_{\text{up},y}^{2} q_{\text{up},z}^{2} + P_{\text{tro},x}^{2} q_{\text{up},z}^{4} + 2 P_{\text{tro},x} p_{\text{up},x} q_{\text{up},w}^{2} + 2 P_{\text{tro},x} p_{\text{up},x} q_{\text{up},x}^{2} - 2 P_{\text{tro},x} p_{\text{up},x} q_{\text{up},y}^{2} - 2 P_{\text{tro},x} p_{\text{up},x} q_{\text{up},z}^{2} + 4 P_{\text{tro},x} p_{\text{up},y} q_{\text{up},w} q_{\text{up},z} + 4 P_{\text{tro},x} p_{\text{up},y} q_{\text{up},x} q_{\text{up},y} - 4 P_{\text{tro},x} p_{\text{up},z} q_{\text{up},w} q_{\text{up},y} + 4 P_{\text{tro},x} p_{\text{up},z} q_{\text{up},x} q_{\text{up},z} + P_{\text{tro},y}^{2} q_{\text{up},w}^{4} + 2 P_{\text{tro},y}^{2} q_{\text{up},w}^{2} q_{\text{up},x}^{2} + 2 P_{\text{tro},y}^{2} q_{\text{up},w}^{2} q_{\text{up},y}^{2} + 2 P_{\text{tro},y}^{2} q_{\text{up},w}^{2} q_{\text{up},z}^{2} + P_{\text{tro},y}^{2} q_{\text{up},x}^{4} + 2 P_{\text{tro},y}^{2} q_{\text{up},x}^{2} q_{\text{up},y}^{2} + 2 P_{\text{tro},y}^{2} q_{\text{up},x}^{2} q_{\text{up},z}^{2} + P_{\text{tro},y}^{2} q_{\text{up},y}^{4} + 2 P_{\text{tro},y}^{2} q_{\text{up},y}^{2} q_{\text{up},z}^{2} + P_{\text{tro},y}^{2} q_{\text{up},z}^{4} - 4 P_{\text{tro},y} p_{\text{up},x} q_{\text{up},w} q_{\text{up},z} + 4 P_{\text{tro},y} p_{\text{up},x} q_{\text{up},x} q_{\text{up},y} + 2 P_{\text{tro},y} p_{\text{up},y} q_{\text{up},w}^{2} - 2 P_{\text{tro},y} p_{\text{up},y} q_{\text{up},x}^{2} + 2 P_{\text{tro},y} p_{\text{up},y} q_{\text{up},y}^{2} - 2 P_{\text{tro},y} p_{\text{up},y} q_{\text{up},z}^{2} + 4 P_{\text{tro},y} p_{\text{up},z} q_{\text{up},w} q_{\text{up},x} + 4 P_{\text{tro},y} p_{\text{up},z} q_{\text{up},y} q_{\text{up},z} + P_{\text{tro},z}^{2} q_{\text{up},w}^{4} + 2 P_{\text{tro},z}^{2} q_{\text{up},w}^{2} q_{\text{up},x}^{2} + 2 P_{\text{tro},z}^{2} q_{\text{up},w}^{2} q_{\text{up},y}^{2} + 2 P_{\text{tro},z}^{2} q_{\text{up},w}^{2} q_{\text{up},z}^{2} + P_{\text{tro},z}^{2} q_{\text{up},x}^{4} + 2 P_{\text{tro},z}^{2} q_{\text{up},x}^{2} q_{\text{up},y}^{2} + 2 P_{\text{tro},z}^{2} q_{\text{up},x}^{2} q_{\text{up},z}^{2} + P_{\text{tro},z}^{2} q_{\text{up},y}^{4} + 2 P_{\text{tro},z}^{2} q_{\text{up},y}^{2} q_{\text{up},z}^{2} + P_{\text{tro},z}^{2} q_{\text{up},z}^{4} + 4 P_{\text{tro},z} p_{\text{up},x} q_{\text{up},w} q_{\text{up},y} + 4 P_{\text{tro},z} p_{\text{up},x} q_{\text{up},x} q_{\text{up},z} - 4 P_{\text{tro},z} p_{\text{up},y} q_{\text{up},w} q_{\text{up},x} + 4 P_{\text{tro},z} p_{\text{up},y} q_{\text{up},y} q_{\text{up},z} + 2 P_{\text{tro},z} p_{\text{up},z} q_{\text{up},w}^{2} - 2 P_{\text{tro},z} p_{\text{up},z} q_{\text{up},x}^{2} - 2 P_{\text{tro},z} p_{\text{up},z} q_{\text{up},y}^{2} + 2 P_{\text{tro},z} p_{\text{up},z} q_{\text{up},z}^{2} + p_{\text{up},x}^{2} + p_{\text{up},y}^{2} + p_{\text{up},z}^{2}} = 0
```

</details>

**The Jacobian at the design pose**, 21 rows by 21 unknowns, 92 non-zero entries. Each joint's rows touch only the bodies it joins; rows to ground touch one body. The norm rows touch only $q_w$, with entry 2: at $q = (1, 0, 0, 0)$ the derivative of $|q|^2 - 1$ is $2q$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-1d3e6d1ae1" data-nb-payload="{&quot;id&quot;:&quot;pred-1d3e6d1ae1&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s01 §4&quot;}" markdown="1">

**Predict first.** Delete the upright's norm row `up.unit` and keep every other constraint row. The mobility (unknowns minus the rank of the constraint rows) becomes

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-1d3e6d1ae1" value="0"><span>1: the joints already fix the upright&#x27;s orientation, so the row was spare</span></label>
  <label class="nb-option"><input type="radio" name="pred-1d3e6d1ae1" value="1"><span>2: the quaternion&#x27;s length becomes a free direction</span></label>
  <label class="nb-option"><input type="radio" name="pred-1d3e6d1ae1" value="2"><span>0: the model has one row fewer, so nothing can move</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The joints fix where the upright's points go, but not how long its quaternion is. Without the row the rank falls by one.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$R(q)$ is $|q|^2$ times a rotation, so a longer $q$ scales the upright about the origin; the arms can swing to absorb it. One more freedom, rank 19.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Removing a row can only lower the rank, so mobility can only rise. Fewer rows never lock a mechanism.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 2: the quaternion's length becomes a free direction.** $R(q)$ is $|q|^2$ times a rotation, so a longer $q$ scales the upright about the origin; the arms can swing to absorb it. One more freedom, rank 19.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-1d3e6d1ae1" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

All 20 constraint rows: rank 20, mobility 1. Drop one
norm row at a time:

<!-- table:cards -->

| dropped | rank | mobility |
|---|---|---|
| `lca.unit` | 19 | 2 |
    | `uca.unit` | 19 | 2 |
    | `up.unit` | 19 | 2 |

The new free direction (the part of the null space not already there) has its largest
entries at `up.px` (-0.68), `up.qw` (+0.46), `up.pz` (-0.33): the
upright's quaternion grows while the body shifts and the arms swing. Because $R(q)$ is
homogeneous of degree 2, a non-unit $q$ gives $|q|^2$ times a rotation: a scaling of the
upright's points about the world origin. The joint rows fix where three of those points go,
not the length of $q$, and to first order a scaled, shifted upright with the arms swung to
match satisfies them all. The rank finds that without anyone having to see it.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When the quaternion pose breaks</summary>

- **Assumes:** every moving body has its norm row, and its design frame is the world frame so the seed $q = (1, 0, 0, 0)$ is exact
- **When it fails:** without the norm row the quaternion's length is a free direction and $R(q)$ stops being a rotation; a design authored with per-body frames would seed far from the root
- **Check:** `check` lists one `<body>.unit` row per moving body, and every row's design residual is zero to $10^{-9}$

</details>

## 5. Counting: Grübler against the rank

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a model's unknowns $q \in \mathbb{R}^n$, its constraint rows (hard and norm) with Jacobian $J_c$ at the design pose $q_0$, its driver rows and its $a$ position actuators, find the mobility $M = \dim \ker J_c$ and the redundancy $\rho$, compare $M$ with Grübler's count, and decide the solver class.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $N$ | $\mathbb{N}$ | bodies, the fixed one included |
| $c_j$ | $\mathbb{N}$ | constraints joint $j$ imposes: its locked components |
| $M_{\text{count}}$ | $\mathbb{Z}$ | Grübler's count $6(N - 1) - \sum_j c_j$ |
| $n$ | $\mathbb{N}$ | unknowns, $7(N - 1)$ |
| $r_c$ | $\mathbb{N}$ | hard plus norm rows |
| $J_c$ | $\mathbb{R}^{r_c \times n}$ | Jacobian of the hard and norm rows at $q_0$, rows in m or none |
| $J$ | $\mathbb{R}^{r \times n}$ | Jacobian of every non-spring row, driver included |
| $\sigma_1 \ge \sigma_2 \ge \dots$ | $\mathbb{R}_{\ge 0}$ | singular values of $J_c$ |
| $\operatorname{rank}$ | $\mathbb{R}^{r \times n} \to \mathbb{N}$ | number of $\sigma_i > 10^{-10} \sigma_1$ |
| $M$ | $\mathbb{N}$ | mobility $n - \operatorname{rank} J_c$ |
| $\rho$ | $\mathbb{N}$ | redundancy: rows of $J$ minus $\operatorname{rank} J$ |
| $a$ | $\mathbb{N}$ | position actuators; `check` requires $M = a$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

From the model's $N$ bodies (including `ground`) and its joint constraint counts $c_j$, Grübler's formula produces the integer count $M_{\text{count}} = 6(N - 1) - \sum_j c_j$, which in `otkd`'s coordinates equals $n - r_c$ because each moving body adds $7$ unknowns and $1$ norm row. To test linear independence at the design pose $q_0$, `otkd` takes the SVD of the constraint Jacobian $J_c \in \mathbb{R}^{r_c \times n}$, counts its singular values above $10^{-10} \sigma_1$ to get $\operatorname{rank} J_c$, and defines the true mobility $M = n - \operatorname{rank} J_c$, which `check` compares against the actuator count $a$. Including the driver rows gives the full Jacobian $J \in \mathbb{R}^{r \times n}$, whose excess of rows over rank is the redundancy $\rho$; together, $\operatorname{rank} J$, $\rho$ and the presence of springs determine the solver class.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$N$, $n$ and $r_c$ — translating bodies into matrix dimensions</summary>

$N$ counts all bodies including the fixed `ground`, so there are $N - 1$ moving bodies and $n = 7(N - 1)$ scalar unknowns. $r_c$ counts every hard joint row plus the $N - 1$ quaternion norm rows, excluding driver rows, so $n - r_c = 6(N - 1) - \sum_j c_j = M_{\text{count}}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$M_{\text{count}}$ versus $M$ — combinatorial count versus rank mobility</summary>

$M_{\text{count}} \in \mathbb{Z}$ depends only on how many bodies and locked components are listed (and can be zero or negative), whereas $M = n - \operatorname{rank} J_c \in \mathbb{N}$ measures the dimension of the first-order free-motion space $\ker J_c$ at $q_0$. Because $\operatorname{rank} J_c \le r_c$, $M_{\text{count}}$ never exceeds $M$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\sigma_i$ and $\operatorname{rank}$ — SVD tolerance</summary>

The singular values $\sigma_1 \ge \sigma_2 \ge \dots \ge 0$ of $J_c$ (or $J$) are ordered largest to smallest, and $\operatorname{rank}$ counts those strictly larger than $10^{-10} \sigma_1$. Comparing the smallest kept singular value with $10^{-10} \sigma_1$ shows whether the rank decision sits cleanly away from round-off.

</details>

<details class="nb-fold" markdown="1">
<summary>$J_c$ versus $J$, and $\rho$ — redundancy with drivers included</summary>

$J_c$ omits the driver rows so $M = n - \operatorname{rank} J_c$ counts the unactuated freedoms, while $J$ includes the $a$ driver rows so $\rho = r - \operatorname{rank} J$ counts how many equations in the full system are linearly dependent on the rest. A square system has $\rho = 0$ and $\operatorname{rank} J = n$; $\rho > 0$ with $\operatorname{rank} J = n$ is redundant.

</details>

<details class="nb-fold" markdown="1">
<summary>$a$ — position actuators and the <code>check</code> gate</summary>

$a \in \mathbb{N}$ is the number of prescribed position drivers in the study. `otkd.check` requires $M = a$ so that the drivers supply exactly the freedoms the mechanism possesses.

</details>

</details>

</details>

**The count.** Grübler's (Kutzbach's) formula for a spatial mechanism of $N$ bodies, one fixed,
gives each moving body 6 freedoms and subtracts the constraints $c_j$ each joint imposes:

$$
M_{\text{count}} = 6(N - 1) - \sum_j c_j.
$$

In otkd's terms each moving body has 7 unknowns and 1 norm row, which is the same 6, so the
count is $n$ minus the hard and norm rows. For the corner: $21 - (17 + 3) =
1$.

**The rank.** Write $J_c$ for the Jacobian of the hard and norm rows at the design pose (the
driver row left out). Its null space is the set of first-order motions the joints allow, so

$$
\text{mobility} = n - \operatorname{rank} J_c,\qquad
\text{redundancy} = (\text{rows with the driver}) - \operatorname{rank}(\text{those rows}).
$$

Since a rank never exceeds the row count, $n - \operatorname{rank} J_c \ge n - \text{rows}$: the
count is a **lower bound** on the mobility, equal to it exactly when the rows are
independent. otkd computes the rank from the SVD with a relative tolerance of $10^{-10}$, at
no cost, because the Jacobian is already symbolic. The corner's 20 singular
values of $J_c$ run from 4.053 down to 0.0864: the
smallest is 2.1e-02 of the largest, nowhere near the
tolerance, so the rank is unambiguous. `check` then requires mobility to equal the number of
position actuators: 1 against 1 here.

Your prediction at the top is answered here.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-4d8e6fa8cb" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

From `otkd.check` on both models:

<!-- table:cards -->

| model | $n$ | constraint rows | count | rank of $J_c$ | mobility | redundancy |
|---|---|---|---|---|---|---|
| double-wishbone (hinge) | 21 | 20 | 1 | 20 | 1 | 0 |
| double-wishbone-two-leg | 21 | 21 | 0 | 20 | 1 | 1 |

The two-leg model's count says 0 and its rank says 1. A count would reject
the model the chapter exists to explain; the rank reports the truth, one freedom and one
spare row. M08 §2 finds which row with the left null space of the SVD.

</details>

</div>

**Change a joint's kind and recount.** Each joint offers the library's kinds of the same family that lock a subset of what it locks now, so every row needed is already in the compiled Jacobian; `(none)` deletes the joint. The rank is recomputed live from otkd's design Jacobian; the verdict applies otkd's rules (config-layer §9, rules 6–7, and problem-mapping §4.1) without re-running `check`. Try the two-leg model with `uca-rear` deleted: the count and the rank agree again, because the spare row went with it; then make the hinge model's lower joint `spherical` and see the actuator refused.

<!-- table:cards -->

| unknowns $n$ | constraint rows | count $n -$ rows | rank of $J_c$ | mobility | redundancy |
|---|---|---|---|---|---|
| 21 | 20 | 1 | 20 | 1 | 0 |

**otkd:** square: Newton.

**The solver follows from the rank, never from a flag.** At the design pose, with the
driver row included:

<!-- table:cards -->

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

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.system.System.classify` — `solvers/otkd/src/open_textbook/otkd/solvers/system.py:78`</summary>

The classification, at the design pose.

```python
def classify(self) -> str:
    """`square`, `redundant`, `under`, or `equilibrium`."""
    if self.springs:
        return "equilibrium"
    rank, _, _ = rank_and_null(self.jacobian(self.problem.q0()), rtol=1e-10)
    n = self.problem.n
    if rank < n:
        return "under"
    return "square" if len(self.constrained) == rank else "redundant"
```

</details>

> **Watch out.** Reading the mobility off a count of rows against unknowns.
>
> The count $n - \text{rows}$ is only a lower bound. The two-leg corner has as many constraint rows as unknowns and still moves, because two ball joints on one arm write six rows of which five are independent. Mobility is $n - \operatorname{rank} J_c$; the gap between the two numbers is the redundancy.
>
> **Check:** compute both; if the count and $n - \operatorname{rank}$ differ, some rows are dependent, and the left null space of $J$ names them.

<details class="nb-breaks" markdown="1">
<summary>When counting by rank breaks</summary>

- **Assumes:** the design pose is a generic configuration, so the rank there is the rank nearby
- **When it fails:** at a toggle or a singular pose the Jacobian loses rank: the count shows a freedom the mechanism does not have, or a smallest singular value near the tolerance makes the rank depend on $10^{-10}$
- **Check:** read the ratio of the smallest to the largest singular value of the constraint rows; far above $10^{-10}$ the count is safe

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:2.0,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice A (steps partly filled).** A MacPherson corner has three moving bodies: a lower arm (revolute to the body), an upright (ball joint to the arm), and the strut's piston rod (ball joint to the body at the top mount, cylindrical joint sliding in the upright's tube). A distance row is the tie rod. Unknowns $n = 7 \times 3 = 21$; norm rows $3$; hard rows $5 + 3 + 3 + \;? + 1$. Enter Grübler's count $n - \text{hard} - \text{norm}$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

A cylindrical joint locks 4 components ($t_x, t_y, r_x, r_y$), so the hard rows are 5 + 3 + 3 + 4 + 1 = 16, and the count is $21 - 16 - 3 = 2$. The second freedom is the piston rod spinning about its own axis inside the tube: a ball joint at the top and a cylindrical joint below leave that spin free. The rank can only raise the count, so `check` would see at least 2 against one actuator. Real models lock that spin, or treat the strut as a slider row, like the tie rod.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.8990096966738083,&quot;tolerance&quot;:0.01}" markdown="1">

**Practice B (with a hint).** At full droop otkd's payload puts the wheel centre at $w_c = (0.760198, 0.000668, 0.277583)$ and the outboard axle point at $w_{co} = (0.860179, 0.001805, 0.276014)$. Enter the camber in degrees.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$w_{co} - w_c = (0.099981, 0.001137, -0.001569)$, length 0.100000, so $n_z = -0.01569$ and camber $= \arcsin(0.01569) = 0.8990°$. The payload's own camber for this frame is 0.8992°; the 0.0002° between them is the rounding of the exported points to a micrometre.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

Form $n = (w_{co} - w_c) / |w_{co} - w_c|$; only $n_z$ matters for camber.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

camber $= \arcsin(-n_z)$, converted to degrees. The outboard end dips, so expect a positive answer.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.04997916927067833,&quot;tolerance&quot;:0.0002}" markdown="1">

**Practice C (on your own).** The lower arm has turned 0.1 rad about its hinge. Enter the vector-part component $V_z$ that the hinge's rows see.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$V = \sin\tfrac\theta2\, u$ in the site frame, with $u = (0, 0, 1)$ for a hinge about its site $z$: $V_z = \sin 0.05 = 0.04998$, and $w = \cos 0.05$. The driver row reads $2\operatorname{atan2}(V_z, w) = 0.1$ exactly; the small-angle reading $2V_z$ would give 0.09996.

</details>

</div>

## Mixed practice: which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s01 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The two-leg corner with all 22 rows kept, solved across the sweep. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q0" value="0"><span>Least squares, then the SVD to name the spare row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q0" value="1"><span>An implicit time stepper</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q0" value="2"><span>Newton on all 22 rows</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Rows exceed rank, and rank equals $n$: consistent but redundant. Gauss–Newton finds the exact pose; the left null space names the row (M03, M08 §2).

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Nothing here moves in time; each frame is a static root problem (M06). A stepper answers a different question.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The Jacobian is $22 \times 21$: Newton's step $J\Delta q = -r$ is over-determined and has no exact solution in general (M02, M03).

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Before solving anything, you must know whether a new topology moves with exactly one freedom. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q1" value="0"><span>Grübler&#x27;s count of rows against unknowns</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q1" value="1"><span>The rank of the design Jacobian from its SVD, with a relative tolerance</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q1" value="2"><span>Run Newton and see whether it converges</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A lower bound only: it misses every dependent row, as the two-leg corner shows.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Mobility is $n - \operatorname{rank} J_c$, and the singular values show how safely the rank can be read (M03).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A least-squares Newton step can converge on an under-determined system to one of infinitely many poses. Convergence is not a count.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The upper ball joint becomes `bushed`, and the wheel centre carries 3500 N. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q2" value="0"><span>Power iteration on the stiffness matrix</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q2" value="1"><span>Rigid Newton, then add each bush&#x27;s deflection as compliance times force</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q2" value="2"><span>Stationarity of the potential under the hard rows: a KKT system</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That finds a dominant eigenvalue (M05), a frequency or a stiffness mode, not the pose under a load.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

otkd rejects this: the deflection changes the load path, so the rigid reaction is the wrong force (problem-mapping §5).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A spring component enters $\Pi$, the hard rows stay constraints, and the equilibrium is a saddle point in $(q, \lambda)$ (M04, M08 §3).

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** The quarter car's body-bounce and wheel-hop frequencies. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q3" value="0"><span>A least-squares fit to a simulated time history</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q3" value="1"><span>The symmetric generalised eigenproblem for stiffness and mass</span></label>
  <label class="nb-option"><input type="radio" name="quiz-90481c5eef-q3" value="2"><span>Monte Carlo over random road inputs</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Possible but indirect, and it inherits the stepper's error. The frequencies are available exactly from the model.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$Kx = \omega^2 M x$ with $K$ symmetric and $M$ positive definite: real frequencies and orthogonal modes (M05).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That estimates statistics of a response (M07). Natural frequencies are a property of the matrices, with no randomness in them.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Least squares, then the SVD to name the spare row.** Rows exceed rank, and rank equals $n$: consistent but redundant. Gauss–Newton finds the exact pose; the left null space names the row (M03, M08 §2).

**2. The rank of the design Jacobian from its SVD, with a relative tolerance.** Mobility is $n - \operatorname{rank} J_c$, and the singular values show how safely the rank can be read (M03).

**3. Stationarity of the potential under the hard rows: a KKT system.** A spring component enters $\Pi$, the hard rows stay constraints, and the equilibrium is a saddle point in $(q, \lambda)$ (M04, M08 §3).

**4. The symmetric generalised eigenproblem for stiffness and mass.** $Kx = \omega^2 M x$ with $K$ symmetric and $M$ positive definite: real frequencies and orthogonal modes (M05).

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s01 §5&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s01 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s01 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s01 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s01 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s01 §3&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The two-leg corner has 21 unknowns and 21 constraint rows (18 hard, 3 norm), so Grübler's count gives mobility 0. What is its mobility?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q0" value="0"><span>2, because the upper arm can also spin about the line through its two legs</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q0" value="1"><span>0, because the rows match the unknowns</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q0" value="2"><span>1, because one row depends on the others</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That spin is the arm's swing about its pivots, the very motion the hinge model allowed. It is the mechanism's one freedom, not an extra one.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is the count, and it assumes every row is independent. Two ball joints on one arm write six rows of which only five are independent, so the count is one short.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The rank of the 21 constraint rows is 20, so mobility $= n - \text{rank} = 1$ and one row is redundant. The count only bounds the mobility from below.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Why does otkd add the row $q_w^2 + q_x^2 + q_y^2 + q_z^2 - 1 = 0$ for every moving body?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q1" value="0"><span>It keeps the Jacobian square, so Newton can be used</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q1" value="1"><span>Four numbers describe three rotations, and the row removes the spare one</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q1" value="2"><span>It is needed only once a body has turned far from the design pose</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Squareness is a consequence, not the purpose. The row pins the quaternion's length; a redundant model has more rows than unknowns whatever the norm rows do.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$R(q)$ is $|q|^2$ times a rotation, so without the row the body may grow or shrink. Drop one norm row from the corner and the rank falls by one: mobility 2.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It is needed at the design pose too: dropping it there already lowers the rank. The quaternion has no singular pose, but it always has one spare number.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A spherical joint locks $t_x, t_y, t_z$ and frees $r_x, r_y, r_z$. How many rows does it write?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q2" value="0"><span>Three, plus three new unknowns for the joint&#x27;s angles</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q2" value="1"><span>Six: one per component, with the free ones set to zero</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q2" value="2"><span>Three: one for each locked translation</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Joints add no unknowns in otkd. The unknowns are the bodies' poses; the joint's angles are whatever those poses imply.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A free component writes nothing: setting a free rotation to zero would lock it. Only locked components become rows.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each locked component is one row $d_i = 0$ in the site frame. The free rotations are coordinates the mechanism may use, not equations.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** otkd has no `solver:` key. What decides whether a kinematic study is solved by Newton or by least squares?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q3" value="0"><span>The study chooses, and Newton is the default</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q3" value="1"><span>The rank of the Jacobian at the design pose, against n and the row count</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q3" value="2"><span>The joint kinds: any pair of sphericals on one body means least squares</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A study can only remove rows. A model asking for least squares that is not redundant should not be trusted; a redundant one asking for Newton cannot be.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Rows $=$ rank $= n$ is square: Newton. Rows $>$ rank $= n$ is redundant: least squares and a diagnosis. Rank $< n$ is refused.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

No solver knows a kind by name. Two sphericals on one body happen to be redundant; the rank says so, the kind names do not.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** You move the lower ball joint 5 mm outboard. Which file changes, and what does otkd derive again?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q4" value="0"><span>geometry.yaml only, and nothing: the rows take the numbers as arguments</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q4" value="1"><span>topology.yaml, because a joint moved, and then every row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q4" value="2"><span>geometry.yaml, and every row, because the rows contain the coordinates</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Coordinates are symbols in the compiled rows, so a new geometry is a new argument vector. The derivation is keyed on topology and kinds, which did not change.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The topology says which bodies are joined by which kinds; it holds no coordinates. Moving a joint is a geometry edit.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

They contain symbols for the coordinates, not their values. One topology compiles once and then solves any number of geometries.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** Why may an actuator not drive a rotation of a spherical joint?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q5" value="0"><span>Its three rotations are all free, so there is no single angle to prescribe</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q5" value="1"><span>Only translations can be prescribed</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5d2707a853-q5" value="2"><span>A spherical joint writes no rows, so there is nothing to drive</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5d2707a853-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A rotational driver reads the angle about one site axis. With three free rotations that is not a coordinate of the joint, so otkd requires exactly one.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Rotations can be driven: the corner's actuator drives the lower arm's hinge rotation. The restriction is about how many rotations are free.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It writes three rows, its locked translations. An actuator acts on a free component, never on a row.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. 1, because one row depends on the others.** The rank of the 21 constraint rows is 20, so mobility $= n - \text{rank} = 1$ and one row is redundant. The count only bounds the mobility from below.

**2. Four numbers describe three rotations, and the row removes the spare one.** $R(q)$ is $|q|^2$ times a rotation, so without the row the body may grow or shrink. Drop one norm row from the corner and the rank falls by one: mobility 2.

**3. Three: one for each locked translation.** Each locked component is one row $d_i = 0$ in the site frame. The free rotations are coordinates the mechanism may use, not equations.

**4. The rank of the Jacobian at the design pose, against n and the row count.** Rows $=$ rank $= n$ is square: Newton. Rows $>$ rank $= n$ is redundant: least squares and a diagnosis. Rank $< n$ is refused.

**5. geometry.yaml only, and nothing: the rows take the numbers as arguments.** Coordinates are symbols in the compiled rows, so a new geometry is a new argument vector. The derivation is keyed on topology and kinds, which did not change.

**6. Its three rotations are all free, so there is no single angle to prescribe.** A rotational driver reads the angle about one site axis. With three free rotations that is not a coordinate of the joint, so otkd requires exactly one.

</details>

</div>

> **Keep these:**
>
> 1. Camber is $\arcsin(-n_z)$ for the axle's outboard unit vector: positive when the top of the wheel leans out. Toe is the change of the axle's heading, positive in.
> 2. Topology says what is joined to what and holds no numbers; geometry holds every number; the study is the question; the kinds are a library. One derivation per topology.
> 3. A joint is six components in its site frame, each locked (a row), free (nothing) or spring (a potential term). A kind is a named bundle of those modes.
> 4. Each moving body is seven unknowns, position and unit quaternion, and one norm row; without it the quaternion's length is a free direction.
> 5. Mobility is $n - \operatorname{rank} J_c$; Grübler's count is a lower bound that misses dependent rows. otkd picks its solver from the rank, never from a flag.

## Your connection

Pick a mechanism you know (a bicycle's rear suspension, a folding chair, a desk lamp). Name its bodies and joints, write each joint as locked and free components, and count. Where might the count and the rank disagree?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** 4 rows for the cylindrical joint, 16 hard rows, count $21 - 16 - 3 = 2$: the travel plus the piston rod's spin.

**Practice B.** about $+0.899°$, top of the wheel out at full droop.

**Practice C.** $V_z = \sin 0.05 \approx 0.04998$.

**Mixed practice.** least squares and the SVD; the rank from the SVD; the KKT system; the generalised eigenproblem.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 The question, the parts, and the two angles**

- [SAE J670, Vehicle Dynamics Terminology](https://www.sae.org/standards/content/j670_202208/): the standard definitions of camber and toe; check its sign wording against the book's own.
- [Milliken and Milliken (1995), Race Car Vehicle Dynamics](https://www.sae.org/publications/books/content/r-146): why camber matters: how the tyre turns the angle into grip.

**§2 Three files and a library**

- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): the file split and the compile cache (docs/config-layer.md §1, docs/entry-points.md §4).

**§3 Bodies, sites, and a joint as six components**

- [McCarthy and Soh (2011), Geometric Design of Linkages](https://link.springer.com/book/10.1007/978-1-4419-7892-9): joints as constraints on relative motion, and spatial linkages built from them.

**§4 Unknowns and rows**

- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): the quaternion unknowns, the norm row and every row shape (docs/problem-mapping.md §2–§3).

**§5 Counting: Grübler against the rank**

- [McCarthy and Soh (2011), Geometric Design of Linkages](https://link.springer.com/book/10.1007/978-1-4419-7892-9): mobility of a linkage, and why a count of constraints can disagree with it.
- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): rank from the singular value decomposition, and why a tolerance is needed to read it.

</details>

---

*Compiled from `notebooks/suspension/s01_corner_as_a_model.py` — run locally with `cd notebooks && uv run marimo edit suspension/s01_corner_as_a_model.py` for live Python scratch cells.*

**Back to the book:** [1.1 The question](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
