---
title: "Study notes: One rigid triangle"
kind: study-notes
generated_from: notebooks/suspension/s02_one_rigid_triangle.py
source_hash: 6a6a6538bf4e8454
chapter: 1
section: "1.2"
---

:::figure study-notes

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

> **The question.** Fix the lower arm's angle. Where is the wheel, how much does its camber change over ±40 mm of travel, and how do you know the solver handed you the car rather than the other assembly of the same parts?

> **By the end you can:**
>
> - count the front view's freedom and write its two rows as circles
> - derive the closed form, and say when the circles stop meeting
> - explain why Newton's basins for this system are half-planes bounded by the line BC
> - say why seeding each frame from the last keeps the physical branch, and what a fixed seed does
> - compute camber, camber gain and the instant centre from a pose, with the right sign
> - read otkd's damped Newton history on the 3D corner and measure its order
>
> **Assumes:** M01 (order from successive errors), M02 (Newton, basins, multiple roots, damping), M08 §1 (the corner as a square system).
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-0792695316" data-nb-payload="{&quot;id&quot;:&quot;pred-0792695316&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s02 §5&quot;}" markdown="1">

**Predict first.** Try first: the wheel rises 40 mm from rest (bump). With $x$ outboard and camber positive when the top of the wheel leans outboard, the camber of this corner

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-0792695316" value="0"><span>rises by about 1°: the top leans out</span></label>
  <label class="nb-option"><input type="radio" name="pred-0792695316" value="1"><span>falls by about 1°: the top leans further in</span></label>
  <label class="nb-option"><input type="radio" name="pred-0792695316" value="2"><span>turns with the lower arm, by about 5°</span></label>
  <label class="nb-option"><input type="radio" name="pred-0792695316" value="3"><span>barely changes: under 0.1°</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The size is right and the direction is not. It is what you get by *adding* the upright's anticlockwise turn to camber; with $x$ outboard that turn tips the top in.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The upper arm is the shorter one and slopes up outboard, so as both rise its ball joint swings inboard relative to the lower one: the top of the upright tips in.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The upright is not fixed to the lower arm: it hangs between two ball joints and turns only by the mismatch between the two arms' arcs.

</div>
<div class="nb-why" data-nb-opt="3" hidden markdown="1">

That holds for equal parallel arms, where the upright translates without turning. Here the arms differ in length and slope, so it turns.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: falls by about 1°: the top leans further in.** The upper arm is the shorter one and slopes up outboard, so as both rise its ball joint swings inboard relative to the lower one: the top of the upright tips in.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s01 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §6&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m06 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The two-leg corner has 21 unknowns and 21 constraint rows (18 hard, 3 norm), so Grübler's count gives mobility 0. What is its mobility?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q0" value="0"><span>2, because the upper arm can also spin about the line through its two legs</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q0" value="1"><span>0, because the rows match the unknowns</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q0" value="2"><span>1, because one row depends on the others</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c0" value="Certain"><span>Certain</span></label></div>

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

**2.** A linear solve reports a relative residual of $10^{-13}$, and $\kappa(A) = 10^6$. What can you say about the relative error?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q1" value="0"><span>At most about 1e-7</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q1" value="1"><span>Nothing: the residual and the error are unrelated</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q1" value="2"><span>At most about 1e-13, the size of the residual</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\kappa \cdot \|r\| / \|b\| = 10^6 \times 10^{-13} = 10^{-7}$. A small residual is evidence only after the conditioning has been multiplied in.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

They are related through $A^{-1}$: the relative error is at most $\kappa$ times the relative residual. The bound needs no exact answer.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That reads the residual as the error. The residual measures the equation; the error is the residual passed through $A^{-1}$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Jacobi on the five-point Laplacian has spectral radius $\rho = \cos(\pi h)$. Halve $h$: the iterations to a fixed tolerance grow by about

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q2" value="0"><span>a factor of 4</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q2" value="1"><span>a factor of 2</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4dba918d13-q2" value="2"><span>nothing: Jacobi&#x27;s rate does not depend on the mesh</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4dba918d13-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Iterations $\approx \ln(\text{tol})/\ln\rho \approx 2\ln(1/\text{tol})/(\pi^2 h^2)$, so halving $h$ multiplies them by four. §6 measures 4.0.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would hold if $1 - \rho$ were proportional to $h$. It is $\pi^2 h^2/2$, so the count scales like $h^{-2}$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is multigrid's property, not Jacobi's. A sweep moves information one cell, and the mesh gets wider in cells as $h$ shrinks.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. 1, because one row depends on the others.** The rank of the 21 constraint rows is 20, so mobility $= n - \text{rank} = 1$ and one row is redundant. The count only bounds the mobility from below.

**2. At most about 1e-7.** $\kappa \cdot \|r\| / \|b\| = 10^6 \times 10^{-13} = 10^{-7}$. A small residual is evidence only after the conditioning has been multiplied in.

**3. a factor of 4.** Iterations $\approx \ln(\text{tol})/\ln\rho \approx 2\ln(1/\text{tol})/(\pi^2 h^2)$, so halving $h$ multiplies them by four. §6 measures 4.0.

</details>

</div>

## 1. The front view: a four-bar with one freedom

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the design points $p_k \in \mathbb{R}^3$, $k \in K$, and a lower-arm rotation $\theta \in (-\pi, \pi]$, find the mobility $M$ of the planar linkage of the body set $\mathcal{B}$ joined by the pin set $\mathcal{P}$, and the pose $(C, D, W) \in (\mathbb{R}^2)^3$ of the upright at $\theta$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $x,\ z$ | $\mathbb{R}$ | front-view coordinates: $x$ lateral, positive outboard; $z$ up; m |
| $K$ | $\text{set}$ | otkd's point names: lcaf, lcar, ucaf, ucar, lbj, ubj, wc |
| $p_k$ | $\mathbb{R}^3$ | design point $k$ from `geometry.yaml`, $(x, y, z)$ with $y$ forward; m |
| $A,\ B$ | $\mathbb{R}^2$ | lower and upper arm axes cut with the plane $y = 0$; m |
| $C,\ D,\ W$ | $\mathbb{R}^2$ | lower ball joint, upper ball joint, wheel centre (unknowns once $\theta$ is set); m |
| $C_0,\ D_0,\ W_0$ | $\mathbb{R}^2$ | their design positions (data); m |
| $R_A,\ R_B,\ L$ | $\mathbb{R}_{>0}$ | lengths of $AC$, $BD$ and $CD$: lower arm, upper arm, upright; m |
| $\theta$ | $(-\pi, \pi]$ | rotation of the lower arm about $A$ from design, anticlockwise; rad (slider in degrees) |
| $\mathcal{B}$ | $\text{set}$ | bodies: ground, lower arm, upper arm, upright; $\#\mathcal{B} = 4$ |
| $\mathcal{P}$ | $\text{set}$ | pins at $A$, $B$, $C$, $D$; each removes $c_i = 2$ of a planar body's three freedoms |
| $M$ | $\mathbb{Z}$ | mobility, $3(\#\mathcal{B} - 1) - \sum_{i \in \mathcal{P}} c_i$ |
| $s$ | $\mathbb{R}$ | wheel travel, the rise of $W$ from $W_0$; mm |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Projecting the 3D design points $p_k$ ($k \in K$, in metres) onto the front-view plane $(x, z)$ gives the fixed chassis pivots $A, B$ (where each wishbone hinge axis meets $y = 0$) and the rest positions $C_0, D_0, W_0$, which in turn fix the rigid link lengths $R_A, R_B, L$. Counting the four planar bodies $\mathcal{B}$ and four pin joints $\mathcal{P}$ yields the mobility $M$, confirming how many inputs are needed to pose the linkage. Specifying the lower-arm angle $\theta \in (-\pi, \pi]$ (rad) then determines the unknown upright pose $(C, D, W)$ in metres and the resulting wheel travel $s$ in millimetres.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$p<em>k$ versus $(A, B, C</em>0, D<em>0, W</em>0)$ — from 3D geometry to the front view</summary>

Each $p_k \in \mathbb{R}^3$ comes from `geometry.yaml` with $x$ outboard, $y$ forward and $z$ up. The ball joints and wheel centre drop $y$ to give $C_0, D_0, W_0 \in \mathbb{R}^2$, whereas each chassis pivot $A$ or $B$ is the intersection of the line through its front and rear pivots with the plane $y = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$R<em>A, R</em>B, L$ — the three invariant link lengths</summary>

Computed at design as $\lVert C_0 - A \rVert$, $\lVert D_0 - B \rVert$ and $\lVert D_0 - C_0 \rVert$ in metres, these three positive lengths remain fixed as the linkage moves. Because the upright triangle $CDW$ is rigid, once $C$ and $D$ are found, $W$ follows from its fixed coordinates relative to segment $CD$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta$ — input angle and unit mismatch with the slider</summary>

In the equations $\theta \in (-\pi, \pi]$ is measured in radians, anticlockwise from the lower arm's design orientation about $A$. The interactive slider displays degrees for readability and converts to radians before evaluating the pose.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{B}$, $\mathcal{P}$ and $M$ — planar Grübler count</summary>

Each of the $\#\mathcal{B} - 1$ moving planar bodies starts with three freedoms (two translations and one rotation), and each pin in $\mathcal{P}$ locks $c_i = 2$ relative translations. Thus $M = 3(\#\mathcal{B} - 1) - \sum_{i \in \mathcal{P}} c_i$ gives the linkage's planar mobility count.

</details>

<details class="nb-fold" markdown="1">
<summary>$s$ — wheel travel in millimetres</summary>

$s = 1000\,(W_z - W_{0,z})$ is the vertical rise of the wheel centre from rest, in millimetres, so positive $s$ is bump and negative $s$ is droop. Note the unit change from metres for all point coordinates to millimetres for $s$.

</details>

</details>

</details>

Look at the corner from in front of the car, $x$ outboard and $z$ up. Each wishbone
turns about the line through its two chassis pivots. That line runs nearly fore–aft,
so the front view sees it as a point: cut each axis with the plane $y = 0$ and the
lower arm pivots about $A = (0.300, 0.155)$, the upper about
$B = (0.380, 0.475)$ (metres, from otkd's `geometry.yaml`). The ball joints
$C = (0.72, 0.15)$ and $D = (0.68, 0.52)$ and the wheel
centre $W = (0.76, 0.32)$ are points of one rigid upright: the triangle
of the title.

Four bodies (ground, two arms, upright), four pins, each pin removing two of a planar
body's three freedoms:

$$
3\,(4 - 1) - 4 \times 2 = 1 .
$$

One freedom. Set the lower arm's angle $\theta$ and the rest follows, up to a choice
§2 makes explicit. Three lengths carry the whole model: $R_A = |AC|$ = 0.4200 m,
$R_B = |BD|$ = 0.3034 m and the upright's $L = |CD|$ = 0.3722 m.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="z, up (m) against x, outboard (m)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.3</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.415</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.53</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.645</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.76</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">0.096</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.208</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.32</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.432</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.544</text><polyline points="74.0,214.6 154.7,66.0 457.3,45.1 457.3,45.1 497.7,216.9 497.7,216.9 497.7,216.9 538.0,138.0 538.0,230.9 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x, outboard (m)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">z, up (m)</text></svg>
</div>

θ = 0.0°: lower ball joint (0.7200, 0.1500), upper ball joint (0.6800, 0.5200), wheel centre (0.7600, 0.3200), wheel travel +0.0 mm. The dotted line is the ground, one tyre radius below the wheel centre at rest. A turn of about ±5.4° covers the chapter's ±40 mm.

## 2. Two circles: a closed form, and two assemblies

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $\theta \in (-\pi, \pi]$, hence $C = C(\theta)$, and the data $B$, $R_B$, $L$, find every $D \in \mathbb{R}^2$ with $\lVert D - B \rVert^2 = R_B^2$ and $\lVert D - C \rVert^2 = L^2$, and the set $\Theta$ of $\theta$ for which one exists.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\theta$ | $(-\pi, \pi]$ | lower-arm rotation from design; rad (slider in degrees) |
| $A,\ B$ | $\mathbb{R}^2$ | the arms' pivots in the front view (data); m |
| $R_A,\ R_B,\ L$ | $\mathbb{R}_{>0}$ | lower arm, upper arm and upright lengths (data); m |
| $\alpha$ | $(-\pi, \pi]$ | direction of $AC$ at design; rad |
| $C$ | $(-\pi, \pi] \to \mathbb{R}^2$ | lower ball joint, $C(\theta) = A + R_A(\cos(\alpha + \theta), \sin(\alpha + \theta))$; m |
| $D$ | $\mathbb{R}^2$ | upper ball joint: the unknown; m |
| $D_0$ | $\mathbb{R}^2$ | the design upper ball joint, the assembly the car is built on; m |
| $d$ | $\mathbb{R}_{\ge 0}$ | distance from $B$ to $C$; m |
| $u,\ n$ | $S^1$ | unit vector from $B$ towards $C$, and $u$ turned anticlockwise by a right angle |
| $a,\ h$ | $\mathbb{R}$ | coordinates of $D$ in the frame $(B; u, n)$: $D = B + a\,u + h\,n$; m |
| $\Theta$ | $\subseteq (-\pi, \pi]$ | the rotations at which the mechanism assembles |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given the fixed pivots $A, B$, lengths $R_A, R_B, L$ and design angle $\alpha$, choosing $\theta \in (-\pi, \pi]$ places the lower ball joint directly at $C(\theta)$ on the circle of radius $R_A$ about $A$. That fixes the centre-to-centre distance $d = \lVert C(\theta) - B \rVert$ and defines the orthonormal frame $(B; u, n)$ aligned with the segment $BC$, in which any candidate upper ball joint is written as $D = B + a\,u + h\,n$. Substituting this form into the two circle equations $\lVert D - B \rVert^2 = R_B^2$ and $\lVert D - C \rVert^2 = L^2$ determines the coordinates $(a, h)$, identifies the feasible drive set $\Theta$ where real solutions exist, and uses $D_0$ to distinguish the physical car's assembly.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\alpha$ and $C(\theta)$ — explicit position of the lower ball joint</summary>

$\alpha = \operatorname{atan2}(C_{0,z} - A_z,\ C_{0,x} - A_x)$ is the fixed angle of $AC_0$ at design (rad), so rotating the lower arm by $\theta$ puts $C(\theta) = A + R_A(\cos(\alpha + \theta), \sin(\alpha + \theta))$ without any equation-solving. Once $\theta$ is chosen, $C$ acts as known data for finding $D$.

</details>

<details class="nb-fold" markdown="1">
<summary>$d$ and $(u, n)$ — the moving local frame on $BC$</summary>

$d = \lVert C - B \rVert \ge 0$ (m) is the distance between the two circle centres, $u = (C - B)/d \in S^1$ points along $BC$, and $n = (-u_z, u_x) \in S^1$ is $u$ rotated $90°$ anticlockwise. Both $u$ and $n$ are dimensionless unit vectors and rotate as $C(\theta)$ moves.

</details>

<details class="nb-fold" markdown="1">
<summary>$a$ and $h$ — local coordinates of $D$</summary>

Writing $D = B + a\,u + h\,n$ resolves the unknown $D \in \mathbb{R}^2$ into a component $a$ (m) along the line $BC$ from $B$ and a signed perpendicular offset $h$ (m) along $n$. Both $a$ and $h$ are signed real numbers, not necessarily positive.

</details>

<details class="nb-fold" markdown="1">
<summary>$D$ versus $D_0$ — unknown solution versus design reference</summary>

$D \in \mathbb{R}^2$ is the unknown upper ball joint at a general drive $\theta$, whereas $D_0$ is the known design position at $\theta = 0$. Comparing candidate solutions against $D_0$ identifies which assembly matches how the car is bolted together.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Theta \subseteq (-\pi, \pi]$ — feasible drive set</summary>

$\Theta$ collects the angles $\theta$ for which the two circles intersect so that a real $D$ exists. Outside $\Theta$, the rigid links cannot close at that value of $\theta$.

</details>

</details>

</details>

Fix $\theta$. The lower ball joint is then on a known circle about $A$, so $C$ is known.
The upper ball joint is $R_B$ from $B$ (the upper arm is rigid) and $L$ from $C$ (the
upright is rigid):

$$
|D - B|^2 = R_B^2, \qquad |D - C|^2 = L^2 .
$$

Two equations, two unknowns, two circles.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-19a8fad5a2" data-nb-payload="{&quot;id&quot;:&quot;pred-19a8fad5a2&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s02 §2&quot;}" markdown="1">

**Predict first.** With $\theta$ fixed, $C$ is known, and $D$ must satisfy $|D - B| = R_B$ and $|D - C| = L$. At rest the car's answer is $D = (0.68, 0.52)$. The other solution of the same two equations is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-19a8fad5a2" value="0"><span>there is none: one input gives one pose</span></label>
  <label class="nb-option"><input type="radio" name="pred-19a8fad5a2" value="1"><span>the point opposite D on the upper arm&#x27;s circle</span></label>
  <label class="nb-option"><input type="radio" name="pred-19a8fad5a2" value="2"><span>the mirror image of D in the line BC</span></label>
  <label class="nb-option"><input type="radio" name="pred-19a8fad5a2" value="3"><span>the mirror image of D in the vertical through C</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The equations do not know which way round the parts were bolted. Both intersections satisfy them exactly; picking one is a modelling decision.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That point is $R_B$ from $B$ but nearly $2L$ from $C$: it satisfies the first equation only.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each circle is symmetric about the line through its centre, so both are symmetric about $BC$, and so is the pair of points where they meet.

</div>
<div class="nb-why" data-nb-opt="3" hidden markdown="1">

A vertical line is a symmetry of neither circle unless both centres lie on it. The centres are $B$ and $C$, so the symmetry line is $BC$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the mirror image of D in the line BC.** Each circle is symmetric about the line through its centre, so both are symmetric about $BC$, and so is the pair of points where they meet.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-19a8fad5a2" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

**The closed form.** Put the origin at $B$, let $u$ be the unit vector towards $C$,
$n$ the unit normal to it, and $d = |C - B|$. Write $D = B + a\,u + h\,n$. The two
equations become $a^2 + h^2 = R_B^2$ and $(a - d)^2 + h^2 = L^2$. Subtracting them
removes $h^2$ and leaves a *linear* equation for $a$:

$$
a = \frac{R_B^2 - L^2 + d^2}{2d}, \qquad h = \pm\sqrt{R_B^2 - a^2} .
$$

The $\pm$ is the two assemblies, mirror images in $BC$. At rest they are
(0.680, 0.520) and (0.349, 0.173):
the second has the upright folded down and inboard, almost onto the lower arm. Both satisfy
the rows exactly; the book's car is built on the first (design $D$ =
(0.68, 0.52)).

$h$ is real only while $|R_B - L| \le d \le R_B + L$. For this corner $d$ reaches
$R_B + L$ in droop at $\theta$ = -51.48°: the upper arm and the
upright fall into line (a **toggle**), the two assemblies merge, and beyond it the
circles miss. In bump they keep meeting until $\theta$ =
204.8°, far past any wheel travel. Move $\theta$ past the
droop limit.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="z, up (m) against x, outboard (m)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.0766</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.331</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.584</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.838</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.09</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.282</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.00204</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.278</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.558</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.838</text><polyline points="176.1,160.8 212.6,101.5 349.7,93.1 349.7,93.1 368.0,161.8 368.0,161.8 368.0,161.8 386.2,130.2 386.2,167.3 386.2,93.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">design assembly</text><polyline points="176.1,160.8 198.2,157.5 198.2,157.5 204.4,142.8 212.6,101.5 294.5,149.1 368.0,161.8 368.0,161.8 368.0,161.8 384.6,155.4" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="232" y1="16" x2="254" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="260" y="20" font-size="13" class="text-ink">other assembly</text><polyline points="74.0,101.5 74.2,98.5 74.2,104.4 74.8,107.3 74.8,95.6 75.7,110.3 75.7,92.6 77.0,89.7 77.0,113.2 78.7,116.0 78.7,86.9 80.8,118.9 80.8,84.1 83.2,121.6 83.2,81.3 86.0,124.4 86.0,78.5 89.1,127.0 89.1,75.9 92.6,129.6 92.6,73.3 96.4,132.1 96.4,70.8 100.5,134.5 100.5,68.4 104.9,136.9 104.9,66.0 109.6,139.1 109.6,63.8 114.6,141.3 114.6,61.6 119.9,143.3 119.9,59.6 125.4,145.2 125.4,57.7 131.1,147.0 131.1,55.9 137.1,148.7 137.1,54.2 143.3,150.2 143.3,52.7 149.7,151.6 149.7,51.3 156.2,152.9 156.2,50.0 162.9,154.0 162.9,48.9 169.8,155.0 169.8,47.9 176.7,155.8 176.7,47.1 183.8,156.5 183.8,46.4 190.9,157.1 190.9,45.8 197.9,161.8 198.1,157.5 198.1,45.5 198.1,158.2 198.1,165.4 198.8,169.0 198.8,154.6 200.0,172.6 200.0,151.0 201.6,147.4 201.6,176.1 203.7,179.7 203.7,143.9 205.4,157.7 205.4,45.2 206.2,140.4 206.2,183.1 209.2,186.5 209.2,137.0 212.6,157.8 212.6,45.1 212.6,189.9 212.6,133.7 216.4,130.4 216.4,193.1 219.9,157.7 219.9,45.2 220.7,196.3 220.7,127.2 225.3,199.4 225.3,124.2 227.1,157.5 227.1,45.5 230.4,202.4 230.4,121.2 234.3,157.1 234.3,45.8 235.8,205.3 235.8,118.3 241.4,156.5 241.4,46.4 241.6,208.0 241.6,115.6 247.7,210.6 247.7,112.9 248.5,155.8 248.5,47.1 254.2,213.1 254.2,110.4 255.4,155.0 255.4,47.9 260.9,215.5 260.9,108.1 262.3,154.0 262.3,48.9 268.0,217.7 268.0,105.9 269.0,152.9 269.0,50.0 275.3,219.7 275.3,103.8 275.5,51.3 275.5,151.6 281.9,150.2 281.9,52.7 282.9,221.6 282.9,102.0 288.1,148.7 288.1,54.2 290.8,223.3 290.8,100.2 294.1,55.9 294.1,147.0 298.8,224.9 298.8,98.7 299.8,145.2 299.8,57.7 305.4,143.3 305.4,59.6 307.0,226.3 307.0,97.3 310.6,141.3 310.6,61.6 315.4,227.5 315.4,96.1 315.6,139.1 315.6,63.8 320.3,66.0 320.3,136.9 323.9,228.5 323.9,95.1 324.7,68.4 324.7,134.5 328.9,132.1 328.9,70.8 332.6,229.3 332.6,94.2 332.6,129.6 332.6,73.3 336.1,127.0 336.1,75.9 339.2,124.4 339.2,78.5 341.4,230.0 341.4,93.5 342.0,81.3 342.0,121.6 344.4,84.1 344.4,118.9 346.5,86.9 346.5,116.0 348.2,89.7 348.2,113.2 349.5,92.6 349.5,110.3 350.2,230.5 350.2,93.1 350.5,95.6 350.5,107.3 351.0,98.5 351.0,104.4 351.2,101.5 351.2,101.5 359.1,230.8 359.1,92.8 368.0,230.9 368.0,92.7 376.9,230.8 376.9,92.8 385.7,230.5 385.7,93.1 394.6,230.0 394.6,93.5 403.3,229.3 403.3,94.2 412.0,228.5 412.0,95.1 420.5,96.1 420.5,227.5 428.9,226.3 428.9,97.3 437.1,224.9 437.1,98.7 445.2,100.2 445.2,223.3 453.0,221.6 453.0,102.0 460.6,219.7 460.6,103.8 467.9,217.7 467.9,105.9 475.0,215.5 475.0,108.1 481.7,213.1 481.7,110.4 488.2,210.6 488.2,112.9 494.3,208.0 494.3,115.6 500.1,205.3 500.1,118.3 505.5,121.2 505.5,202.4 510.6,199.4 510.6,124.2 515.2,196.3 515.2,127.2 519.5,130.4 519.5,193.1 523.3,189.9 523.3,133.7 526.7,186.5 526.7,137.0 529.7,140.4 529.7,183.1 532.2,179.7 532.2,143.9 534.3,147.4 534.3,176.1 535.9,151.0 535.9,172.6 537.1,154.6 537.1,169.0 537.8,158.2 537.8,165.4 538.0,161.8 538.0,161.8" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="382" y1="16" x2="404" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="410" y="20" font-size="13" class="text-ink">series</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x, outboard (m)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">z, up (m)</text></svg>
</div>

$d$ = 0.4703 m, inside [0.0688, 0.6755] m. Design assembly $D$ = (0.6800, 0.5200); other (0.3486, 0.1733).

</details>

</div>

:::figure nb-s02-fourbar

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.analysis.analytic._solve` — `solvers/otkd/src/open_textbook/otkd/analysis/analytic.py:190`</summary>

otkd's closed-form cross-check meets the same kind of equation in 3D, $A\cos\varphi + B\sin\varphi = C$: two candidates, and it keeps the one nearer the previous angle (continuation, §4). Compare its clip of `ratio` with the condition $|R_B - L| \le d \le R_B + L$ above.

```python
def _solve(circle, target: np.ndarray, length: float, near: float) -> float:
    centre, a, b = circle
    delta = centre - target
    aa = 2.0 * float(delta @ a)
    bb = 2.0 * float(delta @ b)
    cc = length**2 - float(delta @ delta) - float(a @ a)
    radius = float(np.hypot(aa, bb))
    if radius == 0.0:
        raise ValueError("degenerate circle: the arm has no radius")
    ratio = max(-1.0, min(1.0, cc / radius))
    base = float(np.arctan2(bb, aa))
    candidates = [base + np.arccos(ratio), base - np.arccos(ratio)]
    return min(candidates, key=lambda angle: abs(_wrap(angle - near)))
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When the closed form breaks</summary>

- **Assumes:** the two circles meet: $|R_B - L| \le d \le R_B + L$
- **When it fails:** outside the window $\text{across}^2 < 0$ and there is no assembly; near its edge $\text{across}$ is a square root of a small number, so a tiny change in $d$ moves the answer a lot
- **Check:** compute the margin $R_B + L - d$ at every frame and stop, naming the frame, when it goes negative

</details>

## 3. Newton on the same two equations: where do the basins go?

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $C = C(0)$ and the data $B$, $R_B$, $L$, and a start $D^{(0)} \in \mathbb{R}^2$, find the limit of the Newton iterates $D^{(k+1)} = D^{(k)} - J(D^{(k)})^{-1} r(D^{(k)})$, $k \in \mathbb{N}$, and the basin $\mathcal{A}_0 \subseteq \mathbb{R}^2$ of starts whose iterates converge to $D_0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $B,\ C$ | $\mathbb{R}^2$ | upper arm pivot, and the lower ball joint at rest (data); m |
| $R_B,\ L$ | $\mathbb{R}_{>0}$ | upper arm and upright lengths (data); m |
| $r$ | $\mathbb{R}^2 \to \mathbb{R}^2$ | the rows, $(\lVert D - B \rVert^2 - R_B^2,\ \lVert D - C \rVert^2 - L^2)$; m² |
| $f_1,\ f_2$ | $\mathbb{R}^2 \to \mathbb{R}$ | the two components of $r$; m² |
| $J$ | $\mathbb{R}^2 \to \mathbb{R}^{2 \times 2}$ | Jacobian of $r$; m |
| $\Delta$ | $\mathbb{R}^2$ | Newton step, the solution of $J\,\Delta = -r$; m |
| $D^{(k)}$ | $\mathbb{R}^2$ | iterate $k$; $D^{(0)}$ is the start (two sliders); m |
| $D_0,\ D_1$ | $\mathbb{R}^2$ | the two roots: the design assembly and the other one; m |
| $\mathcal{A}_0,\ \mathcal{A}_1$ | $\subseteq \mathbb{R}^2$ | basins: starts whose iterates reach $D_0$, $D_1$ |
| $a,\ h$ | $\mathbb{R}$ | coordinates of $D$ in the frame $(B; u, n)$ of §2, $u$ along $BC$; $a_*$, $h_*$ at a root; m |
| $\theta_t$ | $(-\pi, 0)$ | the droop toggle, where $d = R_B + L$ (§2); rad |
| $e_k$ | $\mathbb{R}_{\ge 0}$ | error $\lVert D^{(k)} - D^* \rVert$ against the root reached; m |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

With $C = C(0)$ and the link lengths $R_B, L$ fixed, the two squared-distance constraints form the residual map $r(D) = (f_1(D), f_2(D)) \in \mathbb{R}^2$ (in $\text{m}^2$) with $2 \times 2$ Jacobian $J(D)$ (in m). From a chosen start $D^{(0)}$, each Newton step solves $J(D^{(k)})\,\Delta = -r(D^{(k)})$ for $\Delta \in \mathbb{R}^2$ and updates $D^{(k+1)} = D^{(k)} + \Delta$, tracking convergence via the error $e_k = \lVert D^{(k)} - D^* \rVert$ and the local $(a, h)$ coordinates of §2. Partitioning $\mathbb{R}^2$ by which root $D_0$ or $D_1$ the sequence reaches defines the basins $\mathcal{A}_0$ and $\mathcal{A}_1$; at the droop toggle $\theta_t$, those two roots coincide.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$r = (f<em>1, f</em>2)$ and $J$ — squared-length residual and its units</summary>

Both components $f_1(D) = \lVert D - B \rVert^2 - R_B^2$ and $f_2(D) = \lVert D - C \rVert^2 - L^2$ have units of $\text{m}^2$ rather than metres, because squaring avoids square roots and keeps $r$ polynomial. Differentiating with respect to $D$ (m) gives $J(D) \in \mathbb{R}^{2 \times 2}$ in metres, so the step $\Delta = -J^{-1} r$ returns to metres.

</details>

<details class="nb-fold" markdown="1">
<summary>$D^{(k)}$ versus $D<em>0, D</em>1$ — iterates versus roots</summary>

Parenthesised superscripts $D^{(k)}$ index Newton's iterate sequence starting at $D^{(0)}$, whereas subscripts $D_0$ and $D_1$ name the two exact roots (design assembly and other assembly) at rest. Do not confuse the start $D^{(0)}$ with the design root $D_0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{A}<em>0$ and $\mathcal{A}</em>1$ — basins of attraction</summary>

$\mathcal{A}_0 \subseteq \mathbb{R}^2$ is the set of starts $D^{(0)}$ whose Newton iterates converge to $D_0$, and $\mathcal{A}_1$ is the set converging to $D_1$. Starts that do not converge to either root belong to neither basin.

</details>

<details class="nb-fold" markdown="1">
<summary>$(a, h)$ and $(a<em>*, h</em>*)$ — coordinates in the $BC$ frame</summary>

As in §2, any iterate $D^{(k)}$ can be written as $B + a\,u + h\,n$ along and perpendicular to $BC$, with $(a_*, h_*)$ denoting the coordinates of a root. Expressing Newton's update in $(a, h)$ makes its behaviour transparent.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta<em>t$ and $e</em>k$ — toggle angle and iterate error</summary>

$\theta_t \in (-\pi, 0)$ is the droop angle from §2 where $d = R_B + L$ and the two assemblies merge into one double root. $e_k = \lVert D^{(k)} - D^* \rVert \ge 0$ (m) measures distance to the converged root $D^*$ at step $k$, used to compare the convergence rate at rest against the rate at $\theta_t$.

</details>

</details>

</details>

otkd does not look for closed forms; it applies Newton (M02 §2) to whatever rows a
model has. Here the rows and their Jacobian are

$$
r(D) = \begin{bmatrix} |D - B|^2 - R_B^2 \\ |D - C|^2 - L^2 \end{bmatrix},
\qquad
J = 2 \begin{bmatrix} (D - B)^{\mathsf T} \\ (D - C)^{\mathsf T} \end{bmatrix},
$$

and each step solves $J\,\Delta = -r$. There are two roots, so every start belongs to
the basin of one of them, or of neither (M02 §3).

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-03c8ab1eea" data-nb-payload="{&quot;id&quot;:&quot;pred-03c8ab1eea&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s02 §3&quot;}" markdown="1">

**Predict first.** Newton starts from every point of the plane around the linkage at rest. The starts that converge to the design assembly form

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-03c8ab1eea" value="0"><span>a fractal patchwork, as for x cubed minus x in M02 §3</span></label>
  <label class="nb-option"><input type="radio" name="pred-03c8ab1eea" value="1"><span>a half-plane: every start on the design side of the line BC</span></label>
  <label class="nb-option"><input type="radio" name="pred-03c8ab1eea" value="2"><span>a disc around the design root; outside it Newton wanders off</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is Newton in general. Here one combination of the rows, $f_1 - f_2$, is exactly linear, and that removes the fractal.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

After one step Newton sits on the chord line, and the coordinate across $BC$ never changes sign. The boundary is $BC$ itself, where $J$ is singular.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The local theorem only promises *some* neighbourhood. For two circles the basin is unbounded: every start on the right side converges.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: a half-plane: every start on the design side of the line BC.** After one step Newton sits on the chord line, and the coordinate across $BC$ never changes sign. The boundary is $BC$ itself, where $J$ is singular.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-03c8ab1eea" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="start z (m) against start x (m)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.3</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.6</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.9</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.2</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.372</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.036</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.3</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.636</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.972</text><polyline points="74.0,230.9 74.0,227.8 74.0,224.7 74.0,221.6 74.0,218.5 74.0,215.4 74.0,212.3 74.0,209.2 74.0,206.1 74.0,203.0 74.0,199.9 74.0,196.8 74.0,193.7 74.0,190.6 74.0,187.5 74.0,184.4 74.0,181.3 74.0,178.2 74.0,175.1 74.0,172.0 74.0,169.0 74.0,165.9 74.0,162.8 74.0,159.7 74.0,156.6 74.0,153.5 74.0,150.4 74.0,147.3 74.0,144.2 74.0,141.1 74.0,138.0 74.0,134.9 74.0,131.8 74.0,128.7 74.0,125.6 74.0,122.5 74.0,119.4 74.0,116.3 74.0,113.2 74.0,110.1 74.0,107.0 74.0,104.0 74.0,100.9 74.0,97.8 74.0,94.7 74.0,91.6 74.0,88.5 74.0,85.4 74.0,82.3 74.0,79.2 74.0,76.1 74.0,73.0 74.0,69.9 74.0,66.8 74.0,63.7 74.0,60.6 74.0,57.5 81.7,230.9 81.7,227.8 81.7,224.7 81.7,221.6 81.7,218.5 81.7,215.4 81.7,212.3 81.7,209.2 81.7,206.1 81.7,203.0 81.7,199.9 81.7,196.8 81.7,193.7 81.7,190.6 81.7,187.5 81.7,184.4 81.7,181.3 81.7,178.2 81.7,175.1 81.7,172.0 81.7,169.0 81.7,165.9 81.7,162.8 81.7,159.7 81.7,156.6 81.7,153.5 81.7,150.4 81.7,147.3 81.7,144.2 81.7,141.1 81.7,138.0 81.7,134.9 81.7,131.8 81.7,128.7 81.7,125.6 81.7,122.5 81.7,119.4 81.7,116.3 81.7,113.2 81.7,110.1 81.7,107.0 81.7,104.0 81.7,100.9 81.7,97.8 81.7,94.7 81.7,91.6 81.7,88.5 81.7,85.4 81.7,82.3 81.7,79.2 81.7,76.1 81.7,73.0 81.7,69.9 81.7,66.8 81.7,63.7 81.7,60.6 89.5,230.9 89.5,227.8 89.5,224.7 89.5,221.6 89.5,218.5 89.5,215.4 89.5,212.3 89.5,209.2 89.5,206.1 89.5,203.0 89.5,199.9 89.5,196.8 89.5,193.7 89.5,190.6 89.5,187.5 89.5,184.4 89.5,181.3 89.5,178.2 89.5,175.1 89.5,172.0 89.5,169.0 89.5,165.9 89.5,162.8 89.5,159.7 89.5,156.6 89.5,153.5 89.5,150.4 89.5,147.3 89.5,144.2 89.5,141.1 89.5,138.0 89.5,134.9 89.5,131.8 89.5,128.7 89.5,125.6 89.5,122.5 89.5,119.4 89.5,116.3 89.5,113.2 89.5,110.1 89.5,107.0 89.5,104.0 89.5,100.9 89.5,97.8 89.5,94.7 89.5,91.6 89.5,88.5 89.5,85.4 89.5,82.3 89.5,79.2 89.5,76.1 89.5,73.0 89.5,69.9 89.5,66.8 89.5,63.7 97.2,230.9 97.2,227.8 97.2,224.7 97.2,221.6 97.2,218.5 97.2,215.4 97.2,212.3 97.2,209.2 97.2,206.1 97.2,203.0 97.2,199.9 97.2,196.8 97.2,193.7 97.2,190.6 97.2,187.5 97.2,184.4 97.2,181.3 97.2,178.2 97.2,175.1 97.2,172.0 97.2,169.0 97.2,165.9 97.2,162.8 97.2,159.7 97.2,156.6 97.2,153.5 97.2,150.4 97.2,147.3 97.2,144.2 97.2,141.1 97.2,138.0 97.2,134.9 97.2,131.8 97.2,128.7 97.2,125.6 97.2,122.5 97.2,119.4 97.2,116.3 97.2,113.2 97.2,110.1 97.2,107.0 97.2,104.0 97.2,100.9 97.2,97.8 97.2,94.7 97.2,91.6 97.2,88.5 97.2,85.4 97.2,82.3 97.2,79.2 97.2,76.1 97.2,73.0 97.2,69.9 97.2,66.8 97.2,63.7 104.9,230.9 104.9,227.8 104.9,224.7 104.9,221.6 104.9,218.5 104.9,215.4 104.9,212.3 104.9,209.2 104.9,206.1 104.9,203.0 104.9,199.9 104.9,196.8 104.9,193.7 104.9,190.6 104.9,187.5 104.9,184.4 104.9,181.3 104.9,178.2 104.9,175.1 104.9,172.0 104.9,169.0 104.9,165.9 104.9,162.8 104.9,159.7 104.9,156.6 104.9,153.5 104.9,150.4 104.9,147.3 104.9,144.2 104.9,141.1 104.9,138.0 104.9,134.9 104.9,131.8 104.9,128.7 104.9,125.6 104.9,122.5 104.9,119.4 104.9,116.3 104.9,113.2 104.9,110.1 104.9,107.0 104.9,104.0 104.9,100.9 104.9,97.8 104.9,94.7 104.9,91.6 104.9,88.5 104.9,85.4 104.9,82.3 104.9,79.2 104.9,76.1 104.9,73.0 104.9,69.9 104.9,66.8 112.7,230.9 112.7,227.8 112.7,224.7 112.7,221.6 112.7,218.5 112.7,215.4 112.7,212.3 112.7,209.2 112.7,206.1 112.7,203.0 112.7,199.9 112.7,196.8 112.7,193.7 112.7,190.6 112.7,187.5 112.7,184.4 112.7,181.3 112.7,178.2 112.7,175.1 112.7,172.0 112.7,169.0 112.7,165.9 112.7,162.8 112.7,159.7 112.7,156.6 112.7,153.5 112.7,150.4 112.7,147.3 112.7,144.2 112.7,141.1 112.7,138.0 112.7,134.9 112.7,131.8 112.7,128.7 112.7,125.6 112.7,122.5 112.7,119.4 112.7,116.3 112.7,113.2 112.7,110.1 112.7,107.0 112.7,104.0 112.7,100.9 112.7,97.8 112.7,94.7 112.7,91.6 112.7,88.5 112.7,85.4 112.7,82.3 112.7,79.2 112.7,76.1 112.7,73.0 112.7,69.9 120.4,230.9 120.4,227.8 120.4,224.7 120.4,221.6 120.4,218.5 120.4,215.4 120.4,212.3 120.4,209.2 120.4,206.1 120.4,203.0 120.4,199.9 120.4,196.8 120.4,193.7 120.4,190.6 120.4,187.5 120.4,184.4 120.4,181.3 120.4,178.2 120.4,175.1 120.4,172.0 120.4,169.0 120.4,165.9 120.4,162.8 120.4,159.7 120.4,156.6 120.4,153.5 120.4,150.4 120.4,147.3 120.4,144.2 120.4,141.1 120.4,138.0 120.4,134.9 120.4,131.8 120.4,128.7 120.4,125.6 120.4,122.5 120.4,119.4 120.4,116.3 120.4,113.2 120.4,110.1 120.4,107.0 120.4,104.0 120.4,100.9 120.4,97.8 120.4,94.7 120.4,91.6 120.4,88.5 120.4,85.4 120.4,82.3 120.4,79.2 120.4,76.1 120.4,73.0 128.1,230.9 128.1,227.8 128.1,224.7 128.1,221.6 128.1,218.5 128.1,215.4 128.1,212.3 128.1,209.2 128.1,206.1 128.1,203.0 128.1,199.9 128.1,196.8 128.1,193.7 128.1,190.6 128.1,187.5 128.1,184.4 128.1,181.3 128.1,178.2 128.1,175.1 128.1,172.0 128.1,169.0 128.1,165.9 128.1,162.8 128.1,159.7 128.1,156.6 128.1,153.5 128.1,150.4 128.1,147.3 128.1,144.2 128.1,141.1 128.1,138.0 128.1,134.9 128.1,131.8 128.1,128.7 128.1,125.6 128.1,122.5 128.1,119.4 128.1,116.3 128.1,113.2 128.1,110.1 128.1,107.0 128.1,104.0 128.1,100.9 128.1,97.8 128.1,94.7 128.1,91.6 128.1,88.5 128.1,85.4 128.1,82.3 128.1,79.2 128.1,76.1 135.9,230.9 135.9,227.8 135.9,224.7 135.9,221.6 135.9,218.5 135.9,215.4 135.9,212.3 135.9,209.2 135.9,206.1 135.9,203.0 135.9,199.9 135.9,196.8 135.9,193.7 135.9,190.6 135.9,187.5 135.9,184.4 135.9,181.3 135.9,178.2 135.9,175.1 135.9,172.0 135.9,169.0 135.9,165.9 135.9,162.8 135.9,159.7 135.9,156.6 135.9,153.5 135.9,150.4 135.9,147.3 135.9,144.2 135.9,141.1 135.9,138.0 135.9,134.9 135.9,131.8 135.9,128.7 135.9,125.6 135.9,122.5 135.9,119.4 135.9,116.3 135.9,113.2 135.9,110.1 135.9,107.0 135.9,104.0 135.9,100.9 135.9,97.8 135.9,94.7 135.9,91.6 135.9,88.5 135.9,85.4 135.9,82.3 135.9,79.2 143.6,230.9 143.6,227.8 143.6,224.7 143.6,221.6 143.6,218.5 143.6,215.4 143.6,212.3 143.6,209.2 143.6,206.1 143.6,203.0 143.6,199.9 143.6,196.8 143.6,193.7 143.6,190.6 143.6,187.5 143.6,184.4 143.6,181.3 143.6,178.2 143.6,175.1 143.6,172.0 143.6,169.0 143.6,165.9 143.6,162.8 143.6,159.7 143.6,156.6 143.6,153.5 143.6,150.4 143.6,147.3 143.6,144.2 143.6,141.1 143.6,138.0 143.6,134.9 143.6,131.8 143.6,128.7 143.6,125.6 143.6,122.5 143.6,119.4 143.6,116.3 143.6,113.2 143.6,110.1 143.6,107.0 143.6,104.0 143.6,100.9 143.6,97.8 143.6,94.7 143.6,91.6 143.6,88.5 143.6,85.4 143.6,82.3 151.3,230.9 151.3,227.8 151.3,224.7 151.3,221.6 151.3,218.5 151.3,215.4 151.3,212.3 151.3,209.2 151.3,206.1 151.3,203.0 151.3,199.9 151.3,196.8 151.3,193.7 151.3,190.6 151.3,187.5 151.3,184.4 151.3,181.3 151.3,178.2 151.3,175.1 151.3,172.0 151.3,169.0 151.3,165.9 151.3,162.8 151.3,159.7 151.3,156.6 151.3,153.5 151.3,150.4 151.3,147.3 151.3,144.2 151.3,141.1 151.3,138.0 151.3,134.9 151.3,131.8 151.3,128.7 151.3,125.6 151.3,122.5 151.3,119.4 151.3,116.3 151.3,113.2 151.3,110.1 151.3,107.0 151.3,104.0 151.3,100.9 151.3,97.8 151.3,94.7 151.3,91.6 151.3,88.5 151.3,85.4 159.1,230.9 159.1,227.8 159.1,224.7 159.1,221.6 159.1,218.5 159.1,215.4 159.1,212.3 159.1,209.2 159.1,206.1 159.1,203.0 159.1,199.9 159.1,196.8 159.1,193.7 159.1,190.6 159.1,187.5 159.1,184.4 159.1,181.3 159.1,178.2 159.1,175.1 159.1,172.0 159.1,169.0 159.1,165.9 159.1,162.8 159.1,159.7 159.1,156.6 159.1,153.5 159.1,150.4 159.1,147.3 159.1,144.2 159.1,141.1 159.1,138.0 159.1,134.9 159.1,131.8 159.1,128.7 159.1,125.6 159.1,122.5 159.1,119.4 159.1,116.3 159.1,113.2 159.1,110.1 159.1,107.0 159.1,104.0 159.1,100.9 159.1,97.8 159.1,94.7 159.1,91.6 159.1,88.5 166.8,230.9 166.8,227.8 166.8,224.7 166.8,221.6 166.8,218.5 166.8,215.4 166.8,212.3 166.8,209.2 166.8,206.1 166.8,203.0 166.8,199.9 166.8,196.8 166.8,193.7 166.8,190.6 166.8,187.5 166.8,184.4 166.8,181.3 166.8,178.2 166.8,175.1 166.8,172.0 166.8,169.0 166.8,165.9 166.8,162.8 166.8,159.7 166.8,156.6 166.8,153.5 166.8,150.4 166.8,147.3 166.8,144.2 166.8,141.1 166.8,138.0 166.8,134.9 166.8,131.8 166.8,128.7 166.8,125.6 166.8,122.5 166.8,119.4 166.8,116.3 166.8,113.2 166.8,110.1 166.8,107.0 166.8,104.0 166.8,100.9 166.8,97.8 166.8,94.7 166.8,91.6 174.5,230.9 174.5,227.8 174.5,224.7 174.5,221.6 174.5,218.5 174.5,215.4 174.5,212.3 174.5,209.2 174.5,206.1 174.5,203.0 174.5,199.9 174.5,196.8 174.5,193.7 174.5,190.6 174.5,187.5 174.5,184.4 174.5,181.3 174.5,178.2 174.5,175.1 174.5,172.0 174.5,169.0 174.5,165.9 174.5,162.8 174.5,159.7 174.5,156.6 174.5,153.5 174.5,150.4 174.5,147.3 174.5,144.2 174.5,141.1 174.5,138.0 174.5,134.9 174.5,131.8 174.5,128.7 174.5,125.6 174.5,122.5 174.5,119.4 174.5,116.3 174.5,113.2 174.5,110.1 174.5,107.0 174.5,104.0 174.5,100.9 174.5,97.8 174.5,94.7 182.3,230.9 182.3,227.8 182.3,224.7 182.3,221.6 182.3,218.5 182.3,215.4 182.3,212.3 182.3,209.2 182.3,206.1 182.3,203.0 182.3,199.9 182.3,196.8 182.3,193.7 182.3,190.6 182.3,187.5 182.3,184.4 182.3,181.3 182.3,178.2 182.3,175.1 182.3,172.0 182.3,169.0 182.3,165.9 182.3,162.8 182.3,159.7 182.3,156.6 182.3,153.5 182.3,150.4 182.3,147.3 182.3,144.2 182.3,141.1 182.3,138.0 182.3,134.9 182.3,131.8 182.3,128.7 182.3,125.6 182.3,122.5 182.3,119.4 182.3,116.3 182.3,113.2 182.3,110.1 182.3,107.0 182.3,104.0 182.3,100.9 182.3,97.8 190.0,230.9 190.0,227.8 190.0,224.7 190.0,221.6 190.0,218.5 190.0,215.4 190.0,212.3 190.0,209.2 190.0,206.1 190.0,203.0 190.0,199.9 190.0,196.8 190.0,193.7 190.0,190.6 190.0,187.5 190.0,184.4 190.0,181.3 190.0,178.2 190.0,175.1 190.0,172.0 190.0,169.0 190.0,165.9 190.0,162.8 190.0,159.7 190.0,156.6 190.0,153.5 190.0,150.4 190.0,147.3 190.0,144.2 190.0,141.1 190.0,138.0 190.0,134.9 190.0,131.8 190.0,128.7 190.0,125.6 190.0,122.5 190.0,119.4 190.0,116.3 190.0,113.2 190.0,110.1 190.0,107.0 190.0,104.0 190.0,100.9 197.7,230.9 197.7,227.8 197.7,224.7 197.7,221.6 197.7,218.5 197.7,215.4 197.7,212.3 197.7,209.2 197.7,206.1 197.7,203.0 197.7,199.9 197.7,196.8 197.7,193.7 197.7,190.6 197.7,187.5 197.7,184.4 197.7,181.3 197.7,178.2 197.7,175.1 197.7,172.0 197.7,169.0 197.7,165.9 197.7,162.8 197.7,159.7 197.7,156.6 197.7,153.5 197.7,150.4 197.7,147.3 197.7,144.2 197.7,141.1 197.7,138.0 197.7,134.9 197.7,131.8 197.7,128.7 197.7,125.6 197.7,122.5 197.7,119.4 197.7,116.3 197.7,113.2 197.7,110.1 197.7,107.0 197.7,104.0 205.5,230.9 205.5,227.8 205.5,224.7 205.5,221.6 205.5,218.5 205.5,215.4 205.5,212.3 205.5,209.2 205.5,206.1 205.5,203.0 205.5,199.9 205.5,196.8 205.5,193.7 205.5,190.6 205.5,187.5 205.5,184.4 205.5,181.3 205.5,178.2 205.5,175.1 205.5,172.0 205.5,169.0 205.5,165.9 205.5,162.8 205.5,159.7 205.5,156.6 205.5,153.5 205.5,150.4 205.5,147.3 205.5,144.2 205.5,141.1 205.5,138.0 205.5,134.9 205.5,131.8 205.5,128.7 205.5,125.6 205.5,122.5 205.5,119.4 205.5,116.3 205.5,113.2 205.5,110.1 205.5,107.0 213.2,230.9 213.2,227.8 213.2,224.7 213.2,221.6 213.2,218.5 213.2,215.4 213.2,212.3 213.2,209.2 213.2,206.1 213.2,203.0 213.2,199.9 213.2,196.8 213.2,193.7 213.2,190.6 213.2,187.5 213.2,184.4 213.2,181.3 213.2,178.2 213.2,175.1 213.2,172.0 213.2,169.0 213.2,165.9 213.2,162.8 213.2,159.7 213.2,156.6 213.2,153.5 213.2,150.4 213.2,147.3 213.2,144.2 213.2,141.1 213.2,138.0 213.2,134.9 213.2,131.8 213.2,128.7 213.2,125.6 213.2,122.5 213.2,119.4 213.2,116.3 213.2,113.2 213.2,110.1 220.9,230.9 220.9,227.8 220.9,224.7 220.9,221.6 220.9,218.5 220.9,215.4 220.9,212.3 220.9,209.2 220.9,206.1 220.9,203.0 220.9,199.9 220.9,196.8 220.9,193.7 220.9,190.6 220.9,187.5 220.9,184.4 220.9,181.3 220.9,178.2 220.9,175.1 220.9,172.0 220.9,169.0 220.9,165.9 220.9,162.8 220.9,159.7 220.9,156.6 220.9,153.5 220.9,150.4 220.9,147.3 220.9,144.2 220.9,141.1 220.9,138.0 220.9,134.9 220.9,131.8 220.9,128.7 220.9,125.6 220.9,122.5 220.9,119.4 220.9,116.3 220.9,113.2 228.7,230.9 228.7,227.8 228.7,224.7 228.7,221.6 228.7,218.5 228.7,215.4 228.7,212.3 228.7,209.2 228.7,206.1 228.7,203.0 228.7,199.9 228.7,196.8 228.7,193.7 228.7,190.6 228.7,187.5 228.7,184.4 228.7,181.3 228.7,178.2 228.7,175.1 228.7,172.0 228.7,169.0 228.7,165.9 228.7,162.8 228.7,159.7 228.7,156.6 228.7,153.5 228.7,150.4 228.7,147.3 228.7,144.2 228.7,141.1 228.7,138.0 228.7,134.9 228.7,131.8 228.7,128.7 228.7,125.6 228.7,122.5 228.7,119.4 228.7,116.3 236.4,230.9 236.4,227.8 236.4,224.7 236.4,221.6 236.4,218.5 236.4,215.4 236.4,212.3 236.4,209.2 236.4,206.1 236.4,203.0 236.4,199.9 236.4,196.8 236.4,193.7 236.4,190.6 236.4,187.5 236.4,184.4 236.4,181.3 236.4,178.2 236.4,175.1 236.4,172.0 236.4,169.0 236.4,165.9 236.4,162.8 236.4,159.7 236.4,156.6 236.4,153.5 236.4,150.4 236.4,147.3 236.4,144.2 236.4,141.1 236.4,138.0 236.4,134.9 236.4,131.8 236.4,128.7 236.4,125.6 236.4,122.5 236.4,119.4 244.1,230.9 244.1,227.8 244.1,224.7 244.1,221.6 244.1,218.5 244.1,215.4 244.1,212.3 244.1,209.2 244.1,206.1 244.1,203.0 244.1,199.9 244.1,196.8 244.1,193.7 244.1,190.6 244.1,187.5 244.1,184.4 244.1,181.3 244.1,178.2 244.1,175.1 244.1,172.0 244.1,169.0 244.1,165.9 244.1,162.8 244.1,159.7 244.1,156.6 244.1,153.5 244.1,150.4 244.1,147.3 244.1,144.2 244.1,141.1 244.1,138.0 244.1,134.9 244.1,131.8 244.1,128.7 244.1,125.6 244.1,122.5 251.9,230.9 251.9,227.8 251.9,224.7 251.9,221.6 251.9,218.5 251.9,215.4 251.9,212.3 251.9,209.2 251.9,206.1 251.9,203.0 251.9,199.9 251.9,196.8 251.9,193.7 251.9,190.6 251.9,187.5 251.9,184.4 251.9,181.3 251.9,178.2 251.9,175.1 251.9,172.0 251.9,169.0 251.9,165.9 251.9,162.8 251.9,159.7 251.9,156.6 251.9,153.5 251.9,150.4 251.9,147.3 251.9,144.2 251.9,141.1 251.9,138.0 251.9,134.9 251.9,131.8 251.9,128.7 251.9,125.6 259.6,230.9 259.6,227.8 259.6,224.7 259.6,221.6 259.6,218.5 259.6,215.4 259.6,212.3 259.6,209.2 259.6,206.1 259.6,203.0 259.6,199.9 259.6,196.8 259.6,193.7 259.6,190.6 259.6,187.5 259.6,184.4 259.6,181.3 259.6,178.2 259.6,175.1 259.6,172.0 259.6,169.0 259.6,165.9 259.6,162.8 259.6,159.7 259.6,156.6 259.6,153.5 259.6,150.4 259.6,147.3 259.6,144.2 259.6,141.1 259.6,138.0 259.6,134.9 259.6,131.8 259.6,128.7 267.3,230.9 267.3,227.8 267.3,224.7 267.3,221.6 267.3,218.5 267.3,215.4 267.3,212.3 267.3,209.2 267.3,206.1 267.3,203.0 267.3,199.9 267.3,196.8 267.3,193.7 267.3,190.6 267.3,187.5 267.3,184.4 267.3,181.3 267.3,178.2 267.3,175.1 267.3,172.0 267.3,169.0 267.3,165.9 267.3,162.8 267.3,159.7 267.3,156.6 267.3,153.5 267.3,150.4 267.3,147.3 267.3,144.2 267.3,141.1 267.3,138.0 267.3,134.9 267.3,131.8 267.3,128.7 275.1,230.9 275.1,227.8 275.1,224.7 275.1,221.6 275.1,218.5 275.1,215.4 275.1,212.3 275.1,209.2 275.1,206.1 275.1,203.0 275.1,199.9 275.1,196.8 275.1,193.7 275.1,190.6 275.1,187.5 275.1,184.4 275.1,181.3 275.1,178.2 275.1,175.1 275.1,172.0 275.1,169.0 275.1,165.9 275.1,162.8 275.1,159.7 275.1,156.6 275.1,153.5 275.1,150.4 275.1,147.3 275.1,144.2 275.1,141.1 275.1,138.0 275.1,134.9 275.1,131.8 282.8,230.9 282.8,227.8 282.8,224.7 282.8,221.6 282.8,218.5 282.8,215.4 282.8,212.3 282.8,209.2 282.8,206.1 282.8,203.0 282.8,199.9 282.8,196.8 282.8,193.7 282.8,190.6 282.8,187.5 282.8,184.4 282.8,181.3 282.8,178.2 282.8,175.1 282.8,172.0 282.8,169.0 282.8,165.9 282.8,162.8 282.8,159.7 282.8,156.6 282.8,153.5 282.8,150.4 282.8,147.3 282.8,144.2 282.8,141.1 282.8,138.0 282.8,134.9 290.5,230.9 290.5,227.8 290.5,224.7 290.5,221.6 290.5,218.5 290.5,215.4 290.5,212.3 290.5,209.2 290.5,206.1 290.5,203.0 290.5,199.9 290.5,196.8 290.5,193.7 290.5,190.6 290.5,187.5 290.5,184.4 290.5,181.3 290.5,178.2 290.5,175.1 290.5,172.0 290.5,169.0 290.5,165.9 290.5,162.8 290.5,159.7 290.5,156.6 290.5,153.5 290.5,150.4 290.5,147.3 290.5,144.2 290.5,141.1 290.5,138.0 298.3,230.9 298.3,227.8 298.3,224.7 298.3,221.6 298.3,218.5 298.3,215.4 298.3,212.3 298.3,209.2 298.3,206.1 298.3,203.0 298.3,199.9 298.3,196.8 298.3,193.7 298.3,190.6 298.3,187.5 298.3,184.4 298.3,181.3 298.3,178.2 298.3,175.1 298.3,172.0 298.3,169.0 298.3,165.9 298.3,162.8 298.3,159.7 298.3,156.6 298.3,153.5 298.3,150.4 298.3,147.3 298.3,144.2 298.3,141.1 306.0,230.9 306.0,227.8 306.0,224.7 306.0,221.6 306.0,218.5 306.0,215.4 306.0,212.3 306.0,209.2 306.0,206.1 306.0,203.0 306.0,199.9 306.0,196.8 306.0,193.7 306.0,190.6 306.0,187.5 306.0,184.4 306.0,181.3 306.0,178.2 306.0,175.1 306.0,172.0 306.0,169.0 306.0,165.9 306.0,162.8 306.0,159.7 306.0,156.6 306.0,153.5 306.0,150.4 306.0,147.3 306.0,144.2 313.7,230.9 313.7,227.8 313.7,224.7 313.7,221.6 313.7,218.5 313.7,215.4 313.7,212.3 313.7,209.2 313.7,206.1 313.7,203.0 313.7,199.9 313.7,196.8 313.7,193.7 313.7,190.6 313.7,187.5 313.7,184.4 313.7,181.3 313.7,178.2 313.7,175.1 313.7,172.0 313.7,169.0 313.7,165.9 313.7,162.8 313.7,159.7 313.7,156.6 313.7,153.5 313.7,150.4 313.7,147.3 321.5,230.9 321.5,227.8 321.5,224.7 321.5,221.6 321.5,218.5 321.5,215.4 321.5,212.3 321.5,209.2 321.5,206.1 321.5,203.0 321.5,199.9 321.5,196.8 321.5,193.7 321.5,190.6 321.5,187.5 321.5,184.4 321.5,181.3 321.5,178.2 321.5,175.1 321.5,172.0 321.5,169.0 321.5,165.9 321.5,162.8 321.5,159.7 321.5,156.6 321.5,153.5 321.5,150.4 329.2,230.9 329.2,227.8 329.2,224.7 329.2,221.6 329.2,218.5 329.2,215.4 329.2,212.3 329.2,209.2 329.2,206.1 329.2,203.0 329.2,199.9 329.2,196.8 329.2,193.7 329.2,190.6 329.2,187.5 329.2,184.4 329.2,181.3 329.2,178.2 329.2,175.1 329.2,172.0 329.2,169.0 329.2,165.9 329.2,162.8 329.2,159.7 329.2,156.6 329.2,153.5 336.9,230.9 336.9,227.8 336.9,224.7 336.9,221.6 336.9,218.5 336.9,215.4 336.9,212.3 336.9,209.2 336.9,206.1 336.9,203.0 336.9,199.9 336.9,196.8 336.9,193.7 336.9,190.6 336.9,187.5 336.9,184.4 336.9,181.3 336.9,178.2 336.9,175.1 336.9,172.0 336.9,169.0 336.9,165.9 336.9,162.8 336.9,159.7 336.9,156.6 344.7,230.9 344.7,227.8 344.7,224.7 344.7,221.6 344.7,218.5 344.7,215.4 344.7,212.3 344.7,209.2 344.7,206.1 344.7,203.0 344.7,199.9 344.7,196.8 344.7,193.7 344.7,190.6 344.7,187.5 344.7,184.4 344.7,181.3 344.7,178.2 344.7,175.1 344.7,172.0 344.7,169.0 344.7,165.9 344.7,162.8 344.7,159.7 352.4,230.9 352.4,227.8 352.4,224.7 352.4,221.6 352.4,218.5 352.4,215.4 352.4,212.3 352.4,209.2 352.4,206.1 352.4,203.0 352.4,199.9 352.4,196.8 352.4,193.7 352.4,190.6 352.4,187.5 352.4,184.4 352.4,181.3 352.4,178.2 352.4,175.1 352.4,172.0 352.4,169.0 352.4,165.9 352.4,162.8 360.1,230.9 360.1,227.8 360.1,224.7 360.1,221.6 360.1,218.5 360.1,215.4 360.1,212.3 360.1,209.2 360.1,206.1 360.1,203.0 360.1,199.9 360.1,196.8 360.1,193.7 360.1,190.6 360.1,187.5 360.1,184.4 360.1,181.3 360.1,178.2 360.1,175.1 360.1,172.0 360.1,169.0 360.1,165.9 367.9,230.9 367.9,227.8 367.9,224.7 367.9,221.6 367.9,218.5 367.9,215.4 367.9,212.3 367.9,209.2 367.9,206.1 367.9,203.0 367.9,199.9 367.9,196.8 367.9,193.7 367.9,190.6 367.9,187.5 367.9,184.4 367.9,181.3 367.9,178.2 367.9,175.1 367.9,172.0 367.9,169.0 375.6,230.9 375.6,227.8 375.6,224.7 375.6,221.6 375.6,218.5 375.6,215.4 375.6,212.3 375.6,209.2 375.6,206.1 375.6,203.0 375.6,199.9 375.6,196.8 375.6,193.7 375.6,190.6 375.6,187.5 375.6,184.4 375.6,181.3 375.6,178.2 375.6,175.1 375.6,172.0 383.3,230.9 383.3,227.8 383.3,224.7 383.3,221.6 383.3,218.5 383.3,215.4 383.3,212.3 383.3,209.2 383.3,206.1 383.3,203.0 383.3,199.9 383.3,196.8 383.3,193.7 383.3,190.6 383.3,187.5 383.3,184.4 383.3,181.3 383.3,178.2 383.3,175.1 391.1,230.9 391.1,227.8 391.1,224.7 391.1,221.6 391.1,218.5 391.1,215.4 391.1,212.3 391.1,209.2 391.1,206.1 391.1,203.0 391.1,199.9 391.1,196.8 391.1,193.7 391.1,190.6 391.1,187.5 391.1,184.4 391.1,181.3 391.1,178.2 398.8,230.9 398.8,227.8 398.8,224.7 398.8,221.6 398.8,218.5 398.8,215.4 398.8,212.3 398.8,209.2 398.8,206.1 398.8,203.0 398.8,199.9 398.8,196.8 398.8,193.7 398.8,190.6 398.8,187.5 398.8,184.4 398.8,181.3 406.5,230.9 406.5,227.8 406.5,224.7 406.5,221.6 406.5,218.5 406.5,215.4 406.5,212.3 406.5,209.2 406.5,206.1 406.5,203.0 406.5,199.9 406.5,196.8 406.5,193.7 406.5,190.6 406.5,187.5 406.5,184.4 414.3,230.9 414.3,227.8 414.3,224.7 414.3,221.6 414.3,218.5 414.3,215.4 414.3,212.3 414.3,209.2 414.3,206.1 414.3,203.0 414.3,199.9 414.3,196.8 414.3,193.7 414.3,190.6 414.3,187.5 422.0,230.9 422.0,227.8 422.0,224.7 422.0,221.6 422.0,218.5 422.0,215.4 422.0,212.3 422.0,209.2 422.0,206.1 422.0,203.0 422.0,199.9 422.0,196.8 422.0,193.7 422.0,190.6 429.7,230.9 429.7,227.8 429.7,224.7 429.7,221.6 429.7,218.5 429.7,215.4 429.7,212.3 429.7,209.2 429.7,206.1 429.7,203.0 429.7,199.9 429.7,196.8 429.7,193.7 437.5,230.9 437.5,227.8 437.5,224.7 437.5,221.6 437.5,218.5 437.5,215.4 437.5,212.3 437.5,209.2 437.5,206.1 437.5,203.0 437.5,199.9 437.5,196.8 445.2,230.9 445.2,227.8 445.2,224.7 445.2,221.6 445.2,218.5 445.2,215.4 445.2,212.3 445.2,209.2 445.2,206.1 445.2,203.0 445.2,199.9 445.2,196.8 452.9,230.9 452.9,227.8 452.9,224.7 452.9,221.6 452.9,218.5 452.9,215.4 452.9,212.3 452.9,209.2 452.9,206.1 452.9,203.0 452.9,199.9 460.7,230.9 460.7,227.8 460.7,224.7 460.7,221.6 460.7,218.5 460.7,215.4 460.7,212.3 460.7,209.2 460.7,206.1 460.7,203.0 468.4,230.9 468.4,227.8 468.4,224.7 468.4,221.6 468.4,218.5 468.4,215.4 468.4,212.3 468.4,209.2 468.4,206.1 476.1,230.9 476.1,227.8 476.1,224.7 476.1,221.6 476.1,218.5 476.1,215.4 476.1,212.3 476.1,209.2 483.9,230.9 483.9,227.8 483.9,224.7 483.9,221.6 483.9,218.5 483.9,215.4 483.9,212.3 491.6,230.9 491.6,227.8 491.6,224.7 491.6,221.6 491.6,218.5 491.6,215.4 499.3,230.9 499.3,227.8 499.3,224.7 499.3,221.6 499.3,218.5 507.1,230.9 507.1,227.8 507.1,224.7 507.1,221.6 514.8,230.9 514.8,227.8 514.8,224.7 522.5,230.9 522.5,227.8 530.3,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">other</text><polyline points="74.0,54.4 74.0,51.3 74.0,48.2 74.0,45.1 81.7,57.5 81.7,54.4 81.7,51.3 81.7,48.2 81.7,45.1 89.5,57.5 89.5,54.4 89.5,51.3 89.5,48.2 89.5,45.1 97.2,60.6 97.2,57.5 97.2,54.4 97.2,51.3 97.2,48.2 97.2,45.1 104.9,63.7 104.9,60.6 104.9,57.5 104.9,54.4 104.9,51.3 104.9,48.2 104.9,45.1 112.7,66.8 112.7,63.7 112.7,60.6 112.7,57.5 112.7,54.4 112.7,51.3 112.7,48.2 112.7,45.1 120.4,69.9 120.4,66.8 120.4,63.7 120.4,60.6 120.4,57.5 120.4,54.4 120.4,51.3 120.4,48.2 120.4,45.1 128.1,73.0 128.1,69.9 128.1,66.8 128.1,63.7 128.1,60.6 128.1,57.5 128.1,54.4 128.1,51.3 128.1,48.2 128.1,45.1 135.9,76.1 135.9,73.0 135.9,69.9 135.9,66.8 135.9,63.7 135.9,60.6 135.9,57.5 135.9,54.4 135.9,51.3 135.9,48.2 135.9,45.1 143.6,79.2 143.6,76.1 143.6,73.0 143.6,69.9 143.6,66.8 143.6,63.7 143.6,60.6 143.6,57.5 143.6,54.4 143.6,51.3 143.6,48.2 143.6,45.1 151.3,82.3 151.3,79.2 151.3,76.1 151.3,73.0 151.3,69.9 151.3,66.8 151.3,63.7 151.3,60.6 151.3,57.5 151.3,54.4 151.3,51.3 151.3,48.2 151.3,45.1 159.1,85.4 159.1,82.3 159.1,79.2 159.1,76.1 159.1,73.0 159.1,69.9 159.1,66.8 159.1,63.7 159.1,60.6 159.1,57.5 159.1,54.4 159.1,51.3 159.1,48.2 159.1,45.1 166.8,88.5 166.8,85.4 166.8,82.3 166.8,79.2 166.8,76.1 166.8,73.0 166.8,69.9 166.8,66.8 166.8,63.7 166.8,60.6 166.8,57.5 166.8,54.4 166.8,51.3 166.8,48.2 166.8,45.1 174.5,91.6 174.5,88.5 174.5,85.4 174.5,82.3 174.5,79.2 174.5,76.1 174.5,73.0 174.5,69.9 174.5,66.8 174.5,63.7 174.5,60.6 174.5,57.5 174.5,54.4 174.5,51.3 174.5,48.2 174.5,45.1 182.3,94.7 182.3,91.6 182.3,88.5 182.3,85.4 182.3,82.3 182.3,79.2 182.3,76.1 182.3,73.0 182.3,69.9 182.3,66.8 182.3,63.7 182.3,60.6 182.3,57.5 182.3,54.4 182.3,51.3 182.3,48.2 182.3,45.1 190.0,97.8 190.0,94.7 190.0,91.6 190.0,88.5 190.0,85.4 190.0,82.3 190.0,79.2 190.0,76.1 190.0,73.0 190.0,69.9 190.0,66.8 190.0,63.7 190.0,60.6 190.0,57.5 190.0,54.4 190.0,51.3 190.0,48.2 190.0,45.1 197.7,100.9 197.7,97.8 197.7,94.7 197.7,91.6 197.7,88.5 197.7,85.4 197.7,82.3 197.7,79.2 197.7,76.1 197.7,73.0 197.7,69.9 197.7,66.8 197.7,63.7 197.7,60.6 197.7,57.5 197.7,54.4 197.7,51.3 197.7,48.2 197.7,45.1 205.5,104.0 205.5,100.9 205.5,97.8 205.5,94.7 205.5,91.6 205.5,88.5 205.5,85.4 205.5,82.3 205.5,79.2 205.5,76.1 205.5,73.0 205.5,69.9 205.5,66.8 205.5,63.7 205.5,60.6 205.5,57.5 205.5,54.4 205.5,51.3 205.5,48.2 205.5,45.1 213.2,107.0 213.2,104.0 213.2,100.9 213.2,97.8 213.2,94.7 213.2,91.6 213.2,88.5 213.2,85.4 213.2,82.3 213.2,79.2 213.2,76.1 213.2,73.0 213.2,69.9 213.2,66.8 213.2,63.7 213.2,60.6 213.2,57.5 213.2,54.4 213.2,51.3 213.2,48.2 213.2,45.1 220.9,110.1 220.9,107.0 220.9,104.0 220.9,100.9 220.9,97.8 220.9,94.7 220.9,91.6 220.9,88.5 220.9,85.4 220.9,82.3 220.9,79.2 220.9,76.1 220.9,73.0 220.9,69.9 220.9,66.8 220.9,63.7 220.9,60.6 220.9,57.5 220.9,54.4 220.9,51.3 220.9,48.2 220.9,45.1 228.7,113.2 228.7,110.1 228.7,107.0 228.7,104.0 228.7,100.9 228.7,97.8 228.7,94.7 228.7,91.6 228.7,88.5 228.7,85.4 228.7,82.3 228.7,79.2 228.7,76.1 228.7,73.0 228.7,69.9 228.7,66.8 228.7,63.7 228.7,60.6 228.7,57.5 228.7,54.4 228.7,51.3 228.7,48.2 228.7,45.1 236.4,116.3 236.4,113.2 236.4,110.1 236.4,107.0 236.4,104.0 236.4,100.9 236.4,97.8 236.4,94.7 236.4,91.6 236.4,88.5 236.4,85.4 236.4,82.3 236.4,79.2 236.4,76.1 236.4,73.0 236.4,69.9 236.4,66.8 236.4,63.7 236.4,60.6 236.4,57.5 236.4,54.4 236.4,51.3 236.4,48.2 236.4,45.1 244.1,119.4 244.1,116.3 244.1,113.2 244.1,110.1 244.1,107.0 244.1,104.0 244.1,100.9 244.1,97.8 244.1,94.7 244.1,91.6 244.1,88.5 244.1,85.4 244.1,82.3 244.1,79.2 244.1,76.1 244.1,73.0 244.1,69.9 244.1,66.8 244.1,63.7 244.1,60.6 244.1,57.5 244.1,54.4 244.1,51.3 244.1,48.2 244.1,45.1 251.9,122.5 251.9,119.4 251.9,116.3 251.9,113.2 251.9,110.1 251.9,107.0 251.9,104.0 251.9,100.9 251.9,97.8 251.9,94.7 251.9,91.6 251.9,88.5 251.9,85.4 251.9,82.3 251.9,79.2 251.9,76.1 251.9,73.0 251.9,69.9 251.9,66.8 251.9,63.7 251.9,60.6 251.9,57.5 251.9,54.4 251.9,51.3 251.9,48.2 251.9,45.1 259.6,125.6 259.6,122.5 259.6,119.4 259.6,116.3 259.6,113.2 259.6,110.1 259.6,107.0 259.6,104.0 259.6,100.9 259.6,97.8 259.6,94.7 259.6,91.6 259.6,88.5 259.6,85.4 259.6,82.3 259.6,79.2 259.6,76.1 259.6,73.0 259.6,69.9 259.6,66.8 259.6,63.7 259.6,60.6 259.6,57.5 259.6,54.4 259.6,51.3 259.6,48.2 259.6,45.1 267.3,125.6 267.3,122.5 267.3,119.4 267.3,116.3 267.3,113.2 267.3,110.1 267.3,107.0 267.3,104.0 267.3,100.9 267.3,97.8 267.3,94.7 267.3,91.6 267.3,88.5 267.3,85.4 267.3,82.3 267.3,79.2 267.3,76.1 267.3,73.0 267.3,69.9 267.3,66.8 267.3,63.7 267.3,60.6 267.3,57.5 267.3,54.4 267.3,51.3 267.3,48.2 267.3,45.1 275.1,128.7 275.1,125.6 275.1,122.5 275.1,119.4 275.1,116.3 275.1,113.2 275.1,110.1 275.1,107.0 275.1,104.0 275.1,100.9 275.1,97.8 275.1,94.7 275.1,91.6 275.1,88.5 275.1,85.4 275.1,82.3 275.1,79.2 275.1,76.1 275.1,73.0 275.1,69.9 275.1,66.8 275.1,63.7 275.1,60.6 275.1,57.5 275.1,54.4 275.1,51.3 275.1,48.2 275.1,45.1 282.8,131.8 282.8,128.7 282.8,125.6 282.8,122.5 282.8,119.4 282.8,116.3 282.8,113.2 282.8,110.1 282.8,107.0 282.8,104.0 282.8,100.9 282.8,97.8 282.8,94.7 282.8,91.6 282.8,88.5 282.8,85.4 282.8,82.3 282.8,79.2 282.8,76.1 282.8,73.0 282.8,69.9 282.8,66.8 282.8,63.7 282.8,60.6 282.8,57.5 282.8,54.4 282.8,51.3 282.8,48.2 282.8,45.1 290.5,134.9 290.5,131.8 290.5,128.7 290.5,125.6 290.5,122.5 290.5,119.4 290.5,116.3 290.5,113.2 290.5,110.1 290.5,107.0 290.5,104.0 290.5,100.9 290.5,97.8 290.5,94.7 290.5,91.6 290.5,88.5 290.5,85.4 290.5,82.3 290.5,79.2 290.5,76.1 290.5,73.0 290.5,69.9 290.5,66.8 290.5,63.7 290.5,60.6 290.5,57.5 290.5,54.4 290.5,51.3 290.5,48.2 290.5,45.1 298.3,138.0 298.3,134.9 298.3,131.8 298.3,128.7 298.3,125.6 298.3,122.5 298.3,119.4 298.3,116.3 298.3,113.2 298.3,110.1 298.3,107.0 298.3,104.0 298.3,100.9 298.3,97.8 298.3,94.7 298.3,91.6 298.3,88.5 298.3,85.4 298.3,82.3 298.3,79.2 298.3,76.1 298.3,73.0 298.3,69.9 298.3,66.8 298.3,63.7 298.3,60.6 298.3,57.5 298.3,54.4 298.3,51.3 298.3,48.2 298.3,45.1 306.0,141.1 306.0,138.0 306.0,134.9 306.0,131.8 306.0,128.7 306.0,125.6 306.0,122.5 306.0,119.4 306.0,116.3 306.0,113.2 306.0,110.1 306.0,107.0 306.0,104.0 306.0,100.9 306.0,97.8 306.0,94.7 306.0,91.6 306.0,88.5 306.0,85.4 306.0,82.3 306.0,79.2 306.0,76.1 306.0,73.0 306.0,69.9 306.0,66.8 306.0,63.7 306.0,60.6 306.0,57.5 306.0,54.4 306.0,51.3 306.0,48.2 306.0,45.1 313.7,144.2 313.7,141.1 313.7,138.0 313.7,134.9 313.7,131.8 313.7,128.7 313.7,125.6 313.7,122.5 313.7,119.4 313.7,116.3 313.7,113.2 313.7,110.1 313.7,107.0 313.7,104.0 313.7,100.9 313.7,97.8 313.7,94.7 313.7,91.6 313.7,88.5 313.7,85.4 313.7,82.3 313.7,79.2 313.7,76.1 313.7,73.0 313.7,69.9 313.7,66.8 313.7,63.7 313.7,60.6 313.7,57.5 313.7,54.4 313.7,51.3 313.7,48.2 313.7,45.1 321.5,147.3 321.5,144.2 321.5,141.1 321.5,138.0 321.5,134.9 321.5,131.8 321.5,128.7 321.5,125.6 321.5,122.5 321.5,119.4 321.5,116.3 321.5,113.2 321.5,110.1 321.5,107.0 321.5,104.0 321.5,100.9 321.5,97.8 321.5,94.7 321.5,91.6 321.5,88.5 321.5,85.4 321.5,82.3 321.5,79.2 321.5,76.1 321.5,73.0 321.5,69.9 321.5,66.8 321.5,63.7 321.5,60.6 321.5,57.5 321.5,54.4 321.5,51.3 321.5,48.2 321.5,45.1 329.2,150.4 329.2,147.3 329.2,144.2 329.2,141.1 329.2,138.0 329.2,134.9 329.2,131.8 329.2,128.7 329.2,125.6 329.2,122.5 329.2,119.4 329.2,116.3 329.2,113.2 329.2,110.1 329.2,107.0 329.2,104.0 329.2,100.9 329.2,97.8 329.2,94.7 329.2,91.6 329.2,88.5 329.2,85.4 329.2,82.3 329.2,79.2 329.2,76.1 329.2,73.0 329.2,69.9 329.2,66.8 329.2,63.7 329.2,60.6 329.2,57.5 329.2,54.4 329.2,51.3 329.2,48.2 329.2,45.1 336.9,153.5 336.9,150.4 336.9,147.3 336.9,144.2 336.9,141.1 336.9,138.0 336.9,134.9 336.9,131.8 336.9,128.7 336.9,125.6 336.9,122.5 336.9,119.4 336.9,116.3 336.9,113.2 336.9,110.1 336.9,107.0 336.9,104.0 336.9,100.9 336.9,97.8 336.9,94.7 336.9,91.6 336.9,88.5 336.9,85.4 336.9,82.3 336.9,79.2 336.9,76.1 336.9,73.0 336.9,69.9 336.9,66.8 336.9,63.7 336.9,60.6 336.9,57.5 336.9,54.4 336.9,51.3 336.9,48.2 336.9,45.1 344.7,156.6 344.7,153.5 344.7,150.4 344.7,147.3 344.7,144.2 344.7,141.1 344.7,138.0 344.7,134.9 344.7,131.8 344.7,128.7 344.7,125.6 344.7,122.5 344.7,119.4 344.7,116.3 344.7,113.2 344.7,110.1 344.7,107.0 344.7,104.0 344.7,100.9 344.7,97.8 344.7,94.7 344.7,91.6 344.7,88.5 344.7,85.4 344.7,82.3 344.7,79.2 344.7,76.1 344.7,73.0 344.7,69.9 344.7,66.8 344.7,63.7 344.7,60.6 344.7,57.5 344.7,54.4 344.7,51.3 344.7,48.2 344.7,45.1 352.4,159.7 352.4,156.6 352.4,153.5 352.4,150.4 352.4,147.3 352.4,144.2 352.4,141.1 352.4,138.0 352.4,134.9 352.4,131.8 352.4,128.7 352.4,125.6 352.4,122.5 352.4,119.4 352.4,116.3 352.4,113.2 352.4,110.1 352.4,107.0 352.4,104.0 352.4,100.9 352.4,97.8 352.4,94.7 352.4,91.6 352.4,88.5 352.4,85.4 352.4,82.3 352.4,79.2 352.4,76.1 352.4,73.0 352.4,69.9 352.4,66.8 352.4,63.7 352.4,60.6 352.4,57.5 352.4,54.4 352.4,51.3 352.4,48.2 352.4,45.1 360.1,162.8 360.1,159.7 360.1,156.6 360.1,153.5 360.1,150.4 360.1,147.3 360.1,144.2 360.1,141.1 360.1,138.0 360.1,134.9 360.1,131.8 360.1,128.7 360.1,125.6 360.1,122.5 360.1,119.4 360.1,116.3 360.1,113.2 360.1,110.1 360.1,107.0 360.1,104.0 360.1,100.9 360.1,97.8 360.1,94.7 360.1,91.6 360.1,88.5 360.1,85.4 360.1,82.3 360.1,79.2 360.1,76.1 360.1,73.0 360.1,69.9 360.1,66.8 360.1,63.7 360.1,60.6 360.1,57.5 360.1,54.4 360.1,51.3 360.1,48.2 360.1,45.1 367.9,165.9 367.9,162.8 367.9,159.7 367.9,156.6 367.9,153.5 367.9,150.4 367.9,147.3 367.9,144.2 367.9,141.1 367.9,138.0 367.9,134.9 367.9,131.8 367.9,128.7 367.9,125.6 367.9,122.5 367.9,119.4 367.9,116.3 367.9,113.2 367.9,110.1 367.9,107.0 367.9,104.0 367.9,100.9 367.9,97.8 367.9,94.7 367.9,91.6 367.9,88.5 367.9,85.4 367.9,82.3 367.9,79.2 367.9,76.1 367.9,73.0 367.9,69.9 367.9,66.8 367.9,63.7 367.9,60.6 367.9,57.5 367.9,54.4 367.9,51.3 367.9,48.2 367.9,45.1 375.6,169.0 375.6,165.9 375.6,162.8 375.6,159.7 375.6,156.6 375.6,153.5 375.6,150.4 375.6,147.3 375.6,144.2 375.6,141.1 375.6,138.0 375.6,134.9 375.6,131.8 375.6,128.7 375.6,125.6 375.6,122.5 375.6,119.4 375.6,116.3 375.6,113.2 375.6,110.1 375.6,107.0 375.6,104.0 375.6,100.9 375.6,97.8 375.6,94.7 375.6,91.6 375.6,88.5 375.6,85.4 375.6,82.3 375.6,79.2 375.6,76.1 375.6,73.0 375.6,69.9 375.6,66.8 375.6,63.7 375.6,60.6 375.6,57.5 375.6,54.4 375.6,51.3 375.6,48.2 375.6,45.1 383.3,172.0 383.3,169.0 383.3,165.9 383.3,162.8 383.3,159.7 383.3,156.6 383.3,153.5 383.3,150.4 383.3,147.3 383.3,144.2 383.3,141.1 383.3,138.0 383.3,134.9 383.3,131.8 383.3,128.7 383.3,125.6 383.3,122.5 383.3,119.4 383.3,116.3 383.3,113.2 383.3,110.1 383.3,107.0 383.3,104.0 383.3,100.9 383.3,97.8 383.3,94.7 383.3,91.6 383.3,88.5 383.3,85.4 383.3,82.3 383.3,79.2 383.3,76.1 383.3,73.0 383.3,69.9 383.3,66.8 383.3,63.7 383.3,60.6 383.3,57.5 383.3,54.4 383.3,51.3 383.3,48.2 383.3,45.1 391.1,175.1 391.1,172.0 391.1,169.0 391.1,165.9 391.1,162.8 391.1,159.7 391.1,156.6 391.1,153.5 391.1,150.4 391.1,147.3 391.1,144.2 391.1,141.1 391.1,138.0 391.1,134.9 391.1,131.8 391.1,128.7 391.1,125.6 391.1,122.5 391.1,119.4 391.1,116.3 391.1,113.2 391.1,110.1 391.1,107.0 391.1,104.0 391.1,100.9 391.1,97.8 391.1,94.7 391.1,91.6 391.1,88.5 391.1,85.4 391.1,82.3 391.1,79.2 391.1,76.1 391.1,73.0 391.1,69.9 391.1,66.8 391.1,63.7 391.1,60.6 391.1,57.5 391.1,54.4 391.1,51.3 391.1,48.2 391.1,45.1 398.8,178.2 398.8,175.1 398.8,172.0 398.8,169.0 398.8,165.9 398.8,162.8 398.8,159.7 398.8,156.6 398.8,153.5 398.8,150.4 398.8,147.3 398.8,144.2 398.8,141.1 398.8,138.0 398.8,134.9 398.8,131.8 398.8,128.7 398.8,125.6 398.8,122.5 398.8,119.4 398.8,116.3 398.8,113.2 398.8,110.1 398.8,107.0 398.8,104.0 398.8,100.9 398.8,97.8 398.8,94.7 398.8,91.6 398.8,88.5 398.8,85.4 398.8,82.3 398.8,79.2 398.8,76.1 398.8,73.0 398.8,69.9 398.8,66.8 398.8,63.7 398.8,60.6 398.8,57.5 398.8,54.4 398.8,51.3 398.8,48.2 398.8,45.1 406.5,181.3 406.5,178.2 406.5,175.1 406.5,172.0 406.5,169.0 406.5,165.9 406.5,162.8 406.5,159.7 406.5,156.6 406.5,153.5 406.5,150.4 406.5,147.3 406.5,144.2 406.5,141.1 406.5,138.0 406.5,134.9 406.5,131.8 406.5,128.7 406.5,125.6 406.5,122.5 406.5,119.4 406.5,116.3 406.5,113.2 406.5,110.1 406.5,107.0 406.5,104.0 406.5,100.9 406.5,97.8 406.5,94.7 406.5,91.6 406.5,88.5 406.5,85.4 406.5,82.3 406.5,79.2 406.5,76.1 406.5,73.0 406.5,69.9 406.5,66.8 406.5,63.7 406.5,60.6 406.5,57.5 406.5,54.4 406.5,51.3 406.5,48.2 406.5,45.1 414.3,184.4 414.3,181.3 414.3,178.2 414.3,175.1 414.3,172.0 414.3,169.0 414.3,165.9 414.3,162.8 414.3,159.7 414.3,156.6 414.3,153.5 414.3,150.4 414.3,147.3 414.3,144.2 414.3,141.1 414.3,138.0 414.3,134.9 414.3,131.8 414.3,128.7 414.3,125.6 414.3,122.5 414.3,119.4 414.3,116.3 414.3,113.2 414.3,110.1 414.3,107.0 414.3,104.0 414.3,100.9 414.3,97.8 414.3,94.7 414.3,91.6 414.3,88.5 414.3,85.4 414.3,82.3 414.3,79.2 414.3,76.1 414.3,73.0 414.3,69.9 414.3,66.8 414.3,63.7 414.3,60.6 414.3,57.5 414.3,54.4 414.3,51.3 414.3,48.2 414.3,45.1 422.0,187.5 422.0,184.4 422.0,181.3 422.0,178.2 422.0,175.1 422.0,172.0 422.0,169.0 422.0,165.9 422.0,162.8 422.0,159.7 422.0,156.6 422.0,153.5 422.0,150.4 422.0,147.3 422.0,144.2 422.0,141.1 422.0,138.0 422.0,134.9 422.0,131.8 422.0,128.7 422.0,125.6 422.0,122.5 422.0,119.4 422.0,116.3 422.0,113.2 422.0,110.1 422.0,107.0 422.0,104.0 422.0,100.9 422.0,97.8 422.0,94.7 422.0,91.6 422.0,88.5 422.0,85.4 422.0,82.3 422.0,79.2 422.0,76.1 422.0,73.0 422.0,69.9 422.0,66.8 422.0,63.7 422.0,60.6 422.0,57.5 422.0,54.4 422.0,51.3 422.0,48.2 422.0,45.1 429.7,190.6 429.7,187.5 429.7,184.4 429.7,181.3 429.7,178.2 429.7,175.1 429.7,172.0 429.7,169.0 429.7,165.9 429.7,162.8 429.7,159.7 429.7,156.6 429.7,153.5 429.7,150.4 429.7,147.3 429.7,144.2 429.7,141.1 429.7,138.0 429.7,134.9 429.7,131.8 429.7,128.7 429.7,125.6 429.7,122.5 429.7,119.4 429.7,116.3 429.7,113.2 429.7,110.1 429.7,107.0 429.7,104.0 429.7,100.9 429.7,97.8 429.7,94.7 429.7,91.6 429.7,88.5 429.7,85.4 429.7,82.3 429.7,79.2 429.7,76.1 429.7,73.0 429.7,69.9 429.7,66.8 429.7,63.7 429.7,60.6 429.7,57.5 429.7,54.4 429.7,51.3 429.7,48.2 429.7,45.1 437.5,193.7 437.5,190.6 437.5,187.5 437.5,184.4 437.5,181.3 437.5,178.2 437.5,175.1 437.5,172.0 437.5,169.0 437.5,165.9 437.5,162.8 437.5,159.7 437.5,156.6 437.5,153.5 437.5,150.4 437.5,147.3 437.5,144.2 437.5,141.1 437.5,138.0 437.5,134.9 437.5,131.8 437.5,128.7 437.5,125.6 437.5,122.5 437.5,119.4 437.5,116.3 437.5,113.2 437.5,110.1 437.5,107.0 437.5,104.0 437.5,100.9 437.5,97.8 437.5,94.7 437.5,91.6 437.5,88.5 437.5,85.4 437.5,82.3 437.5,79.2 437.5,76.1 437.5,73.0 437.5,69.9 437.5,66.8 437.5,63.7 437.5,60.6 437.5,57.5 437.5,54.4 437.5,51.3 437.5,48.2 437.5,45.1 445.2,193.7 445.2,190.6 445.2,187.5 445.2,184.4 445.2,181.3 445.2,178.2 445.2,175.1 445.2,172.0 445.2,169.0 445.2,165.9 445.2,162.8 445.2,159.7 445.2,156.6 445.2,153.5 445.2,150.4 445.2,147.3 445.2,144.2 445.2,141.1 445.2,138.0 445.2,134.9 445.2,131.8 445.2,128.7 445.2,125.6 445.2,122.5 445.2,119.4 445.2,116.3 445.2,113.2 445.2,110.1 445.2,107.0 445.2,104.0 445.2,100.9 445.2,97.8 445.2,94.7 445.2,91.6 445.2,88.5 445.2,85.4 445.2,82.3 445.2,79.2 445.2,76.1 445.2,73.0 445.2,69.9 445.2,66.8 445.2,63.7 445.2,60.6 445.2,57.5 445.2,54.4 445.2,51.3 445.2,48.2 445.2,45.1 452.9,196.8 452.9,193.7 452.9,190.6 452.9,187.5 452.9,184.4 452.9,181.3 452.9,178.2 452.9,175.1 452.9,172.0 452.9,169.0 452.9,165.9 452.9,162.8 452.9,159.7 452.9,156.6 452.9,153.5 452.9,150.4 452.9,147.3 452.9,144.2 452.9,141.1 452.9,138.0 452.9,134.9 452.9,131.8 452.9,128.7 452.9,125.6 452.9,122.5 452.9,119.4 452.9,116.3 452.9,113.2 452.9,110.1 452.9,107.0 452.9,104.0 452.9,100.9 452.9,97.8 452.9,94.7 452.9,91.6 452.9,88.5 452.9,85.4 452.9,82.3 452.9,79.2 452.9,76.1 452.9,73.0 452.9,69.9 452.9,66.8 452.9,63.7 452.9,60.6 452.9,57.5 452.9,54.4 452.9,51.3 452.9,48.2 452.9,45.1 460.7,199.9 460.7,196.8 460.7,193.7 460.7,190.6 460.7,187.5 460.7,184.4 460.7,181.3 460.7,178.2 460.7,175.1 460.7,172.0 460.7,169.0 460.7,165.9 460.7,162.8 460.7,159.7 460.7,156.6 460.7,153.5 460.7,150.4 460.7,147.3 460.7,144.2 460.7,141.1 460.7,138.0 460.7,134.9 460.7,131.8 460.7,128.7 460.7,125.6 460.7,122.5 460.7,119.4 460.7,116.3 460.7,113.2 460.7,110.1 460.7,107.0 460.7,104.0 460.7,100.9 460.7,97.8 460.7,94.7 460.7,91.6 460.7,88.5 460.7,85.4 460.7,82.3 460.7,79.2 460.7,76.1 460.7,73.0 460.7,69.9 460.7,66.8 460.7,63.7 460.7,60.6 460.7,57.5 460.7,54.4 460.7,51.3 460.7,48.2 460.7,45.1 468.4,203.0 468.4,199.9 468.4,196.8 468.4,193.7 468.4,190.6 468.4,187.5 468.4,184.4 468.4,181.3 468.4,178.2 468.4,175.1 468.4,172.0 468.4,169.0 468.4,165.9 468.4,162.8 468.4,159.7 468.4,156.6 468.4,153.5 468.4,150.4 468.4,147.3 468.4,144.2 468.4,141.1 468.4,138.0 468.4,134.9 468.4,131.8 468.4,128.7 468.4,125.6 468.4,122.5 468.4,119.4 468.4,116.3 468.4,113.2 468.4,110.1 468.4,107.0 468.4,104.0 468.4,100.9 468.4,97.8 468.4,94.7 468.4,91.6 468.4,88.5 468.4,85.4 468.4,82.3 468.4,79.2 468.4,76.1 468.4,73.0 468.4,69.9 468.4,66.8 468.4,63.7 468.4,60.6 468.4,57.5 468.4,54.4 468.4,51.3 468.4,48.2 468.4,45.1 476.1,206.1 476.1,203.0 476.1,199.9 476.1,196.8 476.1,193.7 476.1,190.6 476.1,187.5 476.1,184.4 476.1,181.3 476.1,178.2 476.1,175.1 476.1,172.0 476.1,169.0 476.1,165.9 476.1,162.8 476.1,159.7 476.1,156.6 476.1,153.5 476.1,150.4 476.1,147.3 476.1,144.2 476.1,141.1 476.1,138.0 476.1,134.9 476.1,131.8 476.1,128.7 476.1,125.6 476.1,122.5 476.1,119.4 476.1,116.3 476.1,113.2 476.1,110.1 476.1,107.0 476.1,104.0 476.1,100.9 476.1,97.8 476.1,94.7 476.1,91.6 476.1,88.5 476.1,85.4 476.1,82.3 476.1,79.2 476.1,76.1 476.1,73.0 476.1,69.9 476.1,66.8 476.1,63.7 476.1,60.6 476.1,57.5 476.1,54.4 476.1,51.3 476.1,48.2 476.1,45.1 483.9,209.2 483.9,206.1 483.9,203.0 483.9,199.9 483.9,196.8 483.9,193.7 483.9,190.6 483.9,187.5 483.9,184.4 483.9,181.3 483.9,178.2 483.9,175.1 483.9,172.0 483.9,169.0 483.9,165.9 483.9,162.8 483.9,159.7 483.9,156.6 483.9,153.5 483.9,150.4 483.9,147.3 483.9,144.2 483.9,141.1 483.9,138.0 483.9,134.9 483.9,131.8 483.9,128.7 483.9,125.6 483.9,122.5 483.9,119.4 483.9,116.3 483.9,113.2 483.9,110.1 483.9,107.0 483.9,104.0 483.9,100.9 483.9,97.8 483.9,94.7 483.9,91.6 483.9,88.5 483.9,85.4 483.9,82.3 483.9,79.2 483.9,76.1 483.9,73.0 483.9,69.9 483.9,66.8 483.9,63.7 483.9,60.6 483.9,57.5 483.9,54.4 483.9,51.3 483.9,48.2 483.9,45.1 491.6,212.3 491.6,209.2 491.6,206.1 491.6,203.0 491.6,199.9 491.6,196.8 491.6,193.7 491.6,190.6 491.6,187.5 491.6,184.4 491.6,181.3 491.6,178.2 491.6,175.1 491.6,172.0 491.6,169.0 491.6,165.9 491.6,162.8 491.6,159.7 491.6,156.6 491.6,153.5 491.6,150.4 491.6,147.3 491.6,144.2 491.6,141.1 491.6,138.0 491.6,134.9 491.6,131.8 491.6,128.7 491.6,125.6 491.6,122.5 491.6,119.4 491.6,116.3 491.6,113.2 491.6,110.1 491.6,107.0 491.6,104.0 491.6,100.9 491.6,97.8 491.6,94.7 491.6,91.6 491.6,88.5 491.6,85.4 491.6,82.3 491.6,79.2 491.6,76.1 491.6,73.0 491.6,69.9 491.6,66.8 491.6,63.7 491.6,60.6 491.6,57.5 491.6,54.4 491.6,51.3 491.6,48.2 491.6,45.1 499.3,215.4 499.3,212.3 499.3,209.2 499.3,206.1 499.3,203.0 499.3,199.9 499.3,196.8 499.3,193.7 499.3,190.6 499.3,187.5 499.3,184.4 499.3,181.3 499.3,178.2 499.3,175.1 499.3,172.0 499.3,169.0 499.3,165.9 499.3,162.8 499.3,159.7 499.3,156.6 499.3,153.5 499.3,150.4 499.3,147.3 499.3,144.2 499.3,141.1 499.3,138.0 499.3,134.9 499.3,131.8 499.3,128.7 499.3,125.6 499.3,122.5 499.3,119.4 499.3,116.3 499.3,113.2 499.3,110.1 499.3,107.0 499.3,104.0 499.3,100.9 499.3,97.8 499.3,94.7 499.3,91.6 499.3,88.5 499.3,85.4 499.3,82.3 499.3,79.2 499.3,76.1 499.3,73.0 499.3,69.9 499.3,66.8 499.3,63.7 499.3,60.6 499.3,57.5 499.3,54.4 499.3,51.3 499.3,48.2 499.3,45.1 507.1,218.5 507.1,215.4 507.1,212.3 507.1,209.2 507.1,206.1 507.1,203.0 507.1,199.9 507.1,196.8 507.1,193.7 507.1,190.6 507.1,187.5 507.1,184.4 507.1,181.3 507.1,178.2 507.1,175.1 507.1,172.0 507.1,169.0 507.1,165.9 507.1,162.8 507.1,159.7 507.1,156.6 507.1,153.5 507.1,150.4 507.1,147.3 507.1,144.2 507.1,141.1 507.1,138.0 507.1,134.9 507.1,131.8 507.1,128.7 507.1,125.6 507.1,122.5 507.1,119.4 507.1,116.3 507.1,113.2 507.1,110.1 507.1,107.0 507.1,104.0 507.1,100.9 507.1,97.8 507.1,94.7 507.1,91.6 507.1,88.5 507.1,85.4 507.1,82.3 507.1,79.2 507.1,76.1 507.1,73.0 507.1,69.9 507.1,66.8 507.1,63.7 507.1,60.6 507.1,57.5 507.1,54.4 507.1,51.3 507.1,48.2 507.1,45.1 514.8,221.6 514.8,218.5 514.8,215.4 514.8,212.3 514.8,209.2 514.8,206.1 514.8,203.0 514.8,199.9 514.8,196.8 514.8,193.7 514.8,190.6 514.8,187.5 514.8,184.4 514.8,181.3 514.8,178.2 514.8,175.1 514.8,172.0 514.8,169.0 514.8,165.9 514.8,162.8 514.8,159.7 514.8,156.6 514.8,153.5 514.8,150.4 514.8,147.3 514.8,144.2 514.8,141.1 514.8,138.0 514.8,134.9 514.8,131.8 514.8,128.7 514.8,125.6 514.8,122.5 514.8,119.4 514.8,116.3 514.8,113.2 514.8,110.1 514.8,107.0 514.8,104.0 514.8,100.9 514.8,97.8 514.8,94.7 514.8,91.6 514.8,88.5 514.8,85.4 514.8,82.3 514.8,79.2 514.8,76.1 514.8,73.0 514.8,69.9 514.8,66.8 514.8,63.7 514.8,60.6 514.8,57.5 514.8,54.4 514.8,51.3 514.8,48.2 514.8,45.1 522.5,224.7 522.5,221.6 522.5,218.5 522.5,215.4 522.5,212.3 522.5,209.2 522.5,206.1 522.5,203.0 522.5,199.9 522.5,196.8 522.5,193.7 522.5,190.6 522.5,187.5 522.5,184.4 522.5,181.3 522.5,178.2 522.5,175.1 522.5,172.0 522.5,169.0 522.5,165.9 522.5,162.8 522.5,159.7 522.5,156.6 522.5,153.5 522.5,150.4 522.5,147.3 522.5,144.2 522.5,141.1 522.5,138.0 522.5,134.9 522.5,131.8 522.5,128.7 522.5,125.6 522.5,122.5 522.5,119.4 522.5,116.3 522.5,113.2 522.5,110.1 522.5,107.0 522.5,104.0 522.5,100.9 522.5,97.8 522.5,94.7 522.5,91.6 522.5,88.5 522.5,85.4 522.5,82.3 522.5,79.2 522.5,76.1 522.5,73.0 522.5,69.9 522.5,66.8 522.5,63.7 522.5,60.6 522.5,57.5 522.5,54.4 522.5,51.3 522.5,48.2 522.5,45.1 530.3,227.8 530.3,224.7 530.3,221.6 530.3,218.5 530.3,215.4 530.3,212.3 530.3,209.2 530.3,206.1 530.3,203.0 530.3,199.9 530.3,196.8 530.3,193.7 530.3,190.6 530.3,187.5 530.3,184.4 530.3,181.3 530.3,178.2 530.3,175.1 530.3,172.0 530.3,169.0 530.3,165.9 530.3,162.8 530.3,159.7 530.3,156.6 530.3,153.5 530.3,150.4 530.3,147.3 530.3,144.2 530.3,141.1 530.3,138.0 530.3,134.9 530.3,131.8 530.3,128.7 530.3,125.6 530.3,122.5 530.3,119.4 530.3,116.3 530.3,113.2 530.3,110.1 530.3,107.0 530.3,104.0 530.3,100.9 530.3,97.8 530.3,94.7 530.3,91.6 530.3,88.5 530.3,85.4 530.3,82.3 530.3,79.2 530.3,76.1 530.3,73.0 530.3,69.9 530.3,66.8 530.3,63.7 530.3,60.6 530.3,57.5 530.3,54.4 530.3,51.3 530.3,48.2 530.3,45.1 538.0,230.9 538.0,227.8 538.0,224.7 538.0,221.6 538.0,218.5 538.0,215.4 538.0,212.3 538.0,209.2 538.0,206.1 538.0,203.0 538.0,199.9 538.0,196.8 538.0,193.7 538.0,190.6 538.0,187.5 538.0,184.4 538.0,181.3 538.0,178.2 538.0,175.1 538.0,172.0 538.0,169.0 538.0,165.9 538.0,162.8 538.0,159.7 538.0,156.6 538.0,153.5 538.0,150.4 538.0,147.3 538.0,144.2 538.0,141.1 538.0,138.0 538.0,134.9 538.0,131.8 538.0,128.7 538.0,125.6 538.0,122.5 538.0,119.4 538.0,116.3 538.0,113.2 538.0,110.1 538.0,107.0 538.0,104.0 538.0,100.9 538.0,97.8 538.0,94.7 538.0,91.6 538.0,88.5 538.0,85.4 538.0,82.3 538.0,79.2 538.0,76.1 538.0,73.0 538.0,69.9 538.0,66.8 538.0,63.7 538.0,60.6 538.0,57.5 538.0,54.4 538.0,51.3 538.0,48.2 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="152" y1="16" x2="174" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="180" y="20" font-size="13" class="text-ink">design</text><polyline points="89.5,60.6" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="238" y1="16" x2="260" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="266" y="20" font-size="13" class="text-ink">neither</text><polyline points="115.8,70.7 151.3,153.5 199.4,161.6 208.2,157.9 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 208.8,157.6 431.3,191.4" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="332" y1="16" x2="354" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="360" y="20" font-size="13" class="text-ink">series</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">start x (m)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">start z (m)</text></svg>
</div>

The dashed line is $BC$. Of the 3720 grid starts off it, **0**
converge to the root on the other side. From (0.20, 0.20)
Newton reaches the **other** assembly; the residual at the end is 2.8e-17, and
at either root it is at round-off, so the residual cannot say which one you have.

**Why a half-plane.** $f_1 - f_2 = 2(C - B)\cdot D + \text{const}$ is linear in $D$,
and Newton is exact on a linear equation, so after one step $f_1 = f_2$: $D$ sits on
the chord line $a = a_*$ of §2. Its signed distance $h$ from $BC$ then updates as

$$
h_{k+1} = \frac{h_k^2 + h_*^2 + \Delta a_k^2}{2 h_k},
$$

whose numerator is positive: $h$ keeps its sign, and Newton never crosses $BC$.
With $\Delta a = 0$ from the second step on, this is Heron's iteration for
$h^2 = h_*^2$, M02 §2's $x^2 = 2$ example in disguise. The signed distance along
this path: -0.323, -0.275, -0.242, -0.240, -0.240, -0.240 m.

</details>

</div>

**At the toggle.** At $\theta$ = -51.48° the two roots are one, the
point where the circles touch, and $J$ is singular there because $D - B$ and $D - C$ are
parallel. Started 36 mm away, Newton's error ratios $e_{k+1}/e_k$ are
0.663, 0.500, 0.500, 0.500, 0.500, 0.500, 0.500, 0.500: linear, tending to 1/2, the double-root rate of
M02 §4. At rest, from the same offset, the errors are
3.6e-02, 2.4e-03, 1.2e-05, 2.8e-10, 1.1e-16: quadratic. Near the toggle the two assemblies are
close and the problem is ill-conditioned, whichever method solves it ($L$ = 0.3722 m, $R_B$ =
0.3034 m, so the upright and upper arm are then one straight bar of 0.6755 m).

<details class="nb-breaks" markdown="1">
<summary>When Newton on the two circles breaks</summary>

- **Assumes:** the start is off the line $BC$ and the two roots are distinct
- **When it fails:** on $BC$ the Jacobian is singular; at the toggle the roots merge and the convergence becomes linear with ratio 1/2
- **Check:** watch $\det J = 4\,(D - B) \times (D - C)$; a ratio $e_{k+1}/e_k$ settling near 0.5 means a double root

</details>

## 4. Following the branch along a sweep

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the travel grid $s_j$, $j \in \mathcal{J}$, the rotations $\theta_j = \theta(s_j)$ and a seed rule $\sigma_j$, find $D_j$, the Newton limit of §3 for the rows at $\theta_j$ started from $\sigma_j$, for (i) $\sigma_j = D_{j-1}$ with $\sigma_0 = D_0(\theta_0)$, and (ii) $\sigma_j = S$ fixed; and the frames $j$ at which $D_j$ is not the design root $D_0(\theta_j)$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{J}$ | $\text{set}$ | frame indices $\{0, 1, \dots, 80\}$ |
| $s_j$ | $[-40, 40]$ | wheel travel at frame $j$, 1 mm apart; mm |
| $\theta$ | $[-40, 40] \to (-\pi, \pi]$ | the rotation giving travel $s$ (Brent on a bracket); rad |
| $D_0(\theta),\ D_1(\theta)$ | $\mathbb{R}^2$ | design and other root at rotation $\theta$; m |
| $\sigma_j$ | $\mathbb{R}^2$ | the seed (start) of frame $j$; m |
| $S$ | $\mathbb{R}^2$ | the fixed seed $(x_W, z_s)$, $x_W$ the design wheel centre's $x$; m |
| $z_s$ | $[-0.05, 0.25]$ | the fixed seed's height (slider); m |
| $D_j$ | $\mathbb{R}^2$ | the answer at frame $j$; m |
| $h_0$ | $\mathbb{R}_{\ge 0}$ | distance of $D_0$ from the line $BC$ at rest; m |
| $\delta$ | $\mathbb{R}_{>0}$ | otkd's branch-change threshold on a body's position, 0.05 m (problem-mapping §7) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The travel grid $s_j$ ($j \in \mathcal{J}$, in mm) is mapped by $\theta(s)$ into a sequence of lower-arm angles $\theta_j$ (rad), each defining a two-circle problem with roots $D_0(\theta_j)$ and $D_1(\theta_j)$. At every frame $j$, Newton runs from a seed $\sigma_j \in \mathbb{R}^2$ — either the previous answer $D_{j-1}$ (continuation) or the fixed guess $S = (x_W, z_s)$ — and converges to $D_j \in \{D_0(\theta_j), D_1(\theta_j)\}$. Comparing successive poses against `otkd`'s jump threshold $\delta = 0.05\text{ m}$ and comparing step motion against the rest clearance $h_0$ from the line $BC$ reveals whether the sweep stayed on $D_0(\theta_j)$ or jumped to $D_1(\theta_j)$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$s_j$ and $\theta(s)$ — inverting wheel travel to lower-arm angle</summary>

The 81 grid points $s_j \in [-40, 40]$ are spaced 1 mm apart in wheel travel, not in angle. For each $s_j$, the map $\theta(s)$ uses Brent's bracketing root finder to solve for the rotation $\theta_j$ (rad) that produces that exact vertical rise of $W$.

</details>

<details class="nb-fold" markdown="1">
<summary>$D<em>0(\theta), D</em>1(\theta)$ versus $D_j$ — true branches versus computed frame</summary>

$D_0(\theta)$ and $D_1(\theta)$ denote the exact design and folded roots as functions of $\theta$, whereas $D_j$ is the root Newton actually lands on at frame $j$. A frame has changed branch whenever $D_j = D_1(\theta_j)$ instead of $D_0(\theta_j)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\sigma<em>j$, $S$ and $z</em>s$ — continuation seed versus fixed seed</summary>

$\sigma_j \in \mathbb{R}^2$ is the starting guess handed to Newton at frame $j$: under continuation $\sigma_j = D_{j-1}$ (with $\sigma_0 = D_0(\theta_0)$), while the fixed-seed experiment sets $\sigma_j = S = (x_W, z_s)$ for every frame, varying only the height $z_s \in [-0.05, 0.25]$ m via the slider.

</details>

<details class="nb-fold" markdown="1">
<summary>$h_0$ — rest clearance from the basin boundary</summary>

$h_0 \ge 0$ (m) is the perpendicular distance of $D_0(0)$ from the line $BC$ at rest. As long as one continuation step moves $BC$ by much less than this clearance, $D_{j-1}$ remains on the design side of the next frame's $BC$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\delta$ — branch-jump detection threshold</summary>

$\delta = 0.05\text{ m}$ is `otkd`'s guard threshold on how far a body's position may move from its seed in one frame; a jump larger than $\delta$ flags a likely branch switch even though the residual is at round-off.

</details>

</details>

</details>

A camber curve is a sweep: $\theta$ steps through the travel and every frame is solved.
§3 says which root a frame lands on: the one on the same side of *that frame's* line
$BC$ as the seed. Seed each frame from the previous answer, and the seed is on the
right side unless $BC$ sweeps past it within one step. At rest $D$ is
0.240 m from $BC$, so that needs a step far larger than any sweep takes:
**continuity selects the branch**, with no rule about which side is the car.

Seed every frame from one fixed guess instead (a constant `x0` passed to a solver in a
loop), and each frame lands on whichever side of its own $BC$ the guess happens to be.
The line $BC$ turns as $C$ moves, so somewhere in the sweep it may cross the guess.
Move the fixed seed's height.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="upper ball joint x (m) against travel (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-40</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-20</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">20</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">40</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">0.326</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.422</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.517</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.613</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.709</text><polyline points="74.0,47.7 79.8,47.7 85.6,47.7 91.4,47.8 97.2,47.8 103.0,47.8 108.8,47.8 114.6,47.8 120.4,47.9 126.2,47.9 132.0,47.9 137.8,47.9 143.6,48.0 149.4,48.0 155.2,48.0 161.0,48.1 166.8,48.1 172.6,48.2 178.4,48.2 184.2,48.2 190.0,48.3 195.8,48.3 201.6,48.4 207.4,48.4 213.2,48.5 219.0,48.5 224.8,48.6 230.6,48.6 236.4,48.7 242.2,48.8 248.0,48.8 253.8,48.9 259.6,48.9 265.4,49.0 271.2,49.1 277.0,49.1 282.8,49.2 288.6,49.3 294.4,49.4 300.2,49.4 306.0,49.5 311.8,49.6 317.6,49.7 323.4,49.8 329.2,49.8 335.0,49.9 340.8,50.0 346.6,50.1 352.4,50.2 358.2,50.3 364.0,50.4 369.8,50.5 375.6,50.6 381.4,50.7 387.2,50.8 393.0,50.9 398.8,51.0 404.6,51.1 410.4,51.2 416.2,51.3 422.0,51.4 427.8,51.6 433.6,51.7 439.4,51.8 445.2,51.9 451.0,52.0 456.8,52.2 462.6,52.3 468.4,52.4 474.2,52.5 480.0,52.7 485.8,52.8 491.6,52.9 497.4,53.1 503.2,53.2 509.0,53.3 514.8,53.5 520.6,53.6 526.4,53.8 532.2,53.9 538.0,54.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">previous frame</text><polyline points="74.0,47.7 79.8,47.7 85.6,47.7 91.4,47.8 97.2,47.8 103.0,47.8 108.8,47.8 114.6,47.8 120.4,47.9 126.2,47.9 132.0,47.9 137.8,47.9 143.6,48.0 149.4,48.0 155.2,48.0 161.0,48.1 166.8,48.1 172.6,48.2 178.4,48.2 184.2,48.2 190.0,48.3 195.8,48.3 201.6,48.4 207.4,48.4 213.2,48.5 219.0,48.5 224.8,48.6 230.6,48.6 236.4,48.7 242.2,48.8 248.0,48.8 253.8,48.9 259.6,48.9 265.4,49.0 271.2,49.1 277.0,49.1 282.8,49.2 288.6,49.3 294.4,45.1 300.2,230.8 306.0,229.9 311.8,229.9 317.6,230.0 323.4,230.0 329.2,230.0 335.0,230.0 340.8,230.1 346.6,230.1 352.4,230.1 358.2,230.1 364.0,230.2 369.8,230.2 375.6,230.2 381.4,230.2 387.2,230.3 393.0,230.3 398.8,230.3 404.6,230.3 410.4,230.4 416.2,230.4 422.0,230.4 427.8,230.4 433.6,230.5 439.4,230.5 445.2,230.5 451.0,230.5 456.8,230.5 462.6,230.6 468.4,230.6 474.2,230.6 480.0,230.6 485.8,230.7 491.6,230.7 497.4,230.7 503.2,230.7 509.0,230.7 514.8,230.8 520.6,230.8 526.4,230.8 532.2,230.8 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="224" y1="16" x2="246" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="252" y="20" font-size="13" class="text-ink">fixed guess</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">travel (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">upper ball joint x (m)</text></svg>
</div>

Seed (0.76, 0.11): **42 of 81** frames land on the other assembly, every one at residual round-off. otkd (problem-mapping §7) flags a frame whose pose moved more than 0.05 m from its seed, which under continuation is the previous frame. The same test on the fixed-seed curve flags **1** frame(s): the jumps. Continuation stays on the design branch throughout.

<details class="nb-breaks" markdown="1">
<summary>When continuation breaks</summary>

- **Assumes:** each frame moves the root less than its distance from the line $BC$, the $\text{across}$ of the chord construction
- **When it fails:** near a toggle $\text{across} \to 0$, so even a small step can cross into the other basin; a fixed seed crosses whenever $BC$ sweeps past it
- **Check:** flag any frame whose answer moved far from its seed (otkd: 0.25 rad or 0.05 m)

</details>

## 5. Camber, camber gain and the instant centre

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the design-branch pose $(C, D, W)(\theta(s))$ for $s \in [-40, 40]$ mm, find the camber $\gamma(s)$, the camber gain $\gamma'(s)$, the instant centre $I(s)$, the roll-centre height and the track change.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $s$ | $[-40, 40]$ | wheel travel; mm |
| $\theta(s)$ | $(-\pi, \pi]$ | lower-arm rotation giving travel $s$; rad |
| $A,\ B$ | $\mathbb{R}^2$ | arm pivots (data); m |
| $C,\ D,\ W$ | $\mathbb{R}^2$ | lower and upper ball joint, wheel centre on the design branch; m |
| $\phi,\ \phi_0$ | $(-\pi, \pi]$ | direction of $CD$, anticlockwise from $+x$, now and at design; rad |
| $\gamma$ | $\mathbb{R}$ | camber, positive when the top of the wheel leans outboard; degrees |
| $\gamma_0$ | $\mathbb{R}$ | design camber, $-1.0°$ as the book declares (otkd's geometry: 0); degrees |
| $\gamma'$ | $\mathbb{R}$ | camber gain $d\gamma/ds$; rad/m or °/mm |
| $I$ | $\mathbb{R}^2$ | instant centre of the upright relative to the body; m |
| $\omega$ | $\mathbb{R}$ | the upright's angular rate about $I$, per unit of any time-like parameter |
| $\ell$ | $\mathbb{R}$ | horizontal lever $W_x - I_x$; m |
| $R_t$ | $\mathbb{R}_{>0}$ | tyre radius, `tyre-radius` in `geometry.yaml`; m |
| $P$ | $\mathbb{R}^2$ | contact patch, $W - (0, R_t)$; m |
| $z_g$ | $\mathbb{R}$ | ground height, $W_{0,z} - R_t$; m |
| $z_{rc}$ | $\mathbb{R}$ | roll centre: where the line $PI$ meets $x = 0$, quoted above the ground; mm |
| $\Delta t$ | $\mathbb{R}$ | track change, both sides, $2(P_x - W_{0,x})$; mm |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

At any wheel travel $s \in [-40, 40]\text{ mm}$, the design-branch pose $(C, D, W)(\theta(s))$ fixes the upright's orientation $\phi$ relative to $\phi_0$, giving camber $\gamma(s) = \gamma_0 - (\phi - \phi_0)$ in degrees. Intersecting the arm lines $AC$ and $BD$ gives the upright's instant centre $I(s) \in \mathbb{R}^2$, whose horizontal lever $\ell = W_x - I_x$ (m) links the upright's angular rate $\omega$ to the wheel's vertical rise and fixes the camber gain $\gamma'(s) = -1/\ell$ (rad/m, convertible to °/mm). Dropping one tyre radius $R_t$ below $W$ gives the contact patch $P$ and ground height $z_g$, from which the line $PI$ yields the roll-centre height $z_{rc}$ above ground and the lateral motion of $P$ yields the total track change $\Delta t$ (both in mm).

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\phi, \phi<em>0$ and $\gamma, \gamma</em>0$ — upright angle versus camber sign</summary>

$\phi \in (-\pi, \pi]$ (rad) is the direction of segment $CD$ measured anticlockwise from $+x$, with $\phi_0$ its design value. Camber $\gamma$ (degrees) is positive when the top of the wheel leans outboard ($+x$), so an anticlockwise turn $\phi - \phi_0 > 0$ tips the top inboard and enters with a minus sign: $\gamma = \gamma_0 - (\phi - \phi_0)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma_0$ — design camber offset (book versus otkd)</summary>

The book declares a static camber $\gamma_0 = -1.0°$ (top leaning in at rest), whereas `otkd`'s illustrative geometry starts at $0°$. Because $\gamma_0$ is an additive constant, it shifts the camber curve vertically without changing camber change or camber gain $\gamma'$.

</details>

<details class="nb-fold" markdown="1">
<summary>$I$, $\omega$ and $\ell$ — instant centre and horizontal lever</summary>

$I \in \mathbb{R}^2$ (m) is the intersection of the lines $AC$ and $BD$, where the upright has momentarily zero velocity; $\omega$ is its instantaneous angular rate about $I$ with respect to any smooth parameter. The signed horizontal lever $\ell = W_x - I_x$ (m) links vertical wheel velocity $\omega\,\ell$ to upright rotation $\omega$, giving $\gamma' = d\gamma/ds = -1/\ell$ in rad/m (multiply by $180/(1000\pi)$ for °/mm).

</details>

<details class="nb-fold" markdown="1">
<summary>$R<em>t$, $P$ and $z</em>g$ — contact patch and ground reference</summary>

With tyre radius $R_t > 0$ (m) from `geometry.yaml`, the contact patch is placed vertically below the wheel centre at $P = W - (0, R_t)$, and the fixed ground plane sits at $z_g = W_{0,z} - R_t$.

</details>

<details class="nb-fold" markdown="1">
<summary>$z_{rc}$ — roll-centre height above ground</summary>

The roll centre is where the line through $P$ and $I$ meets the car's centreline $x = 0$. Here $z_{rc}$ is quoted in millimetres measured above the ground height $z_g$, not above $z = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta t$ — total track change (both sides)</summary>

For a symmetric axle, shifting one contact patch laterally by $P_x - W_{0,x}$ moves both tyres by twice that amount, so $\Delta t = 2(P_x - W_{0,x})$, converted from metres to millimetres.

</details>

</details>

</details>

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

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-0792695316" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="camber γ (°) against travel (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-40</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-20</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">20</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">40</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-2.2</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-1.65</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-1.11</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">-0.56</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">-0.0143</text><polyline points="74.0,45.1 85.6,48.8 97.2,52.6 108.8,56.4 120.4,60.2 132.0,64.1 143.6,68.0 155.2,71.9 166.8,76.0 178.4,80.0 190.0,84.1 201.6,88.3 213.2,92.5 224.8,96.7 236.4,101.0 248.0,105.4 259.6,109.8 271.2,114.2 282.8,118.7 294.4,123.3 306.0,127.9 317.6,132.5 329.2,137.2 340.8,141.9 352.4,146.7 364.0,151.6 375.6,156.5 387.2,161.4 398.8,166.5 410.4,171.5 422.0,176.6 433.6,181.8 445.2,187.0 456.8,192.3 468.4,197.6 480.0,203.0 491.6,208.5 503.2,214.0 514.8,219.5 526.4,225.2 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">travel (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">camber γ (°)</text></svg>
</div>

<!-- table:cards -->

| travel (mm) | arm turn (°) | camber γ (°) | instant centre | roll centre (mm) | track, both sides (mm) |
| --- | --- | --- | --- | --- | --- |
| -40 | -5.4 | -0.13 | 2.21 m inboard, +0.30 m | +47 | +0.5 |
| -20 | -2.7 | -0.54 | 1.88 m inboard, +0.16 m | +33 | +1.3 |
| 0 | +0.0 | -1.00 | 1.60 m inboard, +0.06 m | +19 | +0.0 |
| 20 | +2.7 | -1.51 | 1.36 m inboard, -0.02 m | +5 | -3.5 |
| 40 | +5.4 | -2.08 | 1.15 m inboard, -0.08 m | -9 | -9.2 |

The front view with the book's $\gamma_0 = -1.0°$. Camber moves
**1.95°** over the 80 mm, an average of
**0.024° per mm**; the 40 mm of bump alone is worth
**1.08°**, a little more than half, because the curve bends.
At rest the instant centre is 2.36 m from the hub. Those are the book's §1.2
numbers; the instant-centre and roll-centre columns match its table, and the track
column its "narrows by 9.2 mm in bump, widens a little in droop". The camber column
is the book's too, digit for digit: camber falls in bump, as otkd's does in §6.

</details>

</div>

<!-- table:cards -->

| at $s$ = +0 mm | value |
|---|---|
| camber $\gamma$ | -1.000° |
| instant centre $I$ | (-1.602, 0.178) m, +0.058 m above the ground |
| lever $\ell = W_x - I_x$ | 2.3624 m |
| gain, central difference ($h$ = 0.5 mm, M01 §3) | -0.024254 °/mm |
| gain, $-1/\ell$ | -0.024254 °/mm |
| difference | 2.0e-08 °/mm |

Two routes, one number: the difference is the central difference's own $O(h^2)$ error.
The instant centre lies between 1.15 and
2.21 m inboard of the centreline over the travel, so it
cannot be drawn to scale beside the wheel; a drawing that shows it there has stretched one
axis, and every angle in it is wrong.

> **Watch out.** Writing camber as $\gamma = \gamma_0 + (\phi - \phi_0)$: adding the upright's anticlockwise turn.
>
> With $x$ outboard and $z$ up, an anticlockwise turn tips the top of the upright towards $-x$, inboard, which is *negative* camber, so $\gamma = \gamma_0 - (\phi - \phi_0)$. Adding gives the right magnitudes with the direction of change reversed: +0.08° at +40 mm instead of -2.08°.
>
> **Check:** compare with otkd, whose camber comes from the axle vector, `asin(−n_z)`, with its sign pinned by tests. In §6 its camber *falls* in bump, as this model's does.

<details class="nb-breaks" markdown="1">
<summary>When camber gain from the instant centre breaks</summary>

- **Assumes:** the motion is planar: each arm turns about an axis perpendicular to the view
- **When it fails:** otkd's arm axes tilt by a few degrees, so its front-view centre is a construction and differs from the planar one (by 20 mm here); with parallel arms the centre is at infinity and the formula reads 0
- **Check:** compare $1/\ell$ with a central difference of the camber curve; they agree to the difference's own error in the planar model

</details>

## 6. Three dimensions: the same idea, solved by otkd's damped Newton

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the `double-wishbone` model (geometry $g$) and a drive $\theta$, find $q \in \mathbb{R}^n$ with $r(q; g, \theta) = 0$ by otkd's damped Newton from the design pose $q^0$; record the iterates $q^k$, step factors $\alpha_k$ and observed orders $p_k$; and compare the camber over $s \in [-40, 40]$ mm with the front view's.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{B}_m$ | $\text{set}$ | moving bodies: lca, uca, up |
| $n$ | $\mathbb{N}$ | unknowns, $7\,\#\mathcal{B}_m$: per body a position (m) and a unit quaternion |
| $q$ | $\mathbb{R}^n$ | the pose of every moving body; $q^0$ the design pose, $q^*$ the final iterate |
| $g$ | $\mathbb{R}^{n_g}$ | geometry numbers: points, axes, the tie-rod length; m |
| $\theta$ | $\mathbb{R}$ | drive of `lca-drive`, the lower arm's rotation about its 3D hinge; rad |
| $\mathcal{R}$ | $\text{set}$ | rows: joint (hard), driver and quaternion-norm rows; $m = \#\mathcal{R}$ |
| $r$ | $\mathbb{R}^n \to \mathbb{R}^m$ | the residual of the rows; m, rad or dimensionless by row |
| $J$ | $\mathbb{R}^n \to \mathbb{R}^{m \times n}$ | $\partial r / \partial q$, derived symbolically |
| $\Delta q$ | $\mathbb{R}^n$ | Newton step, $J\,\Delta q = -r$ |
| $\alpha_k$ | $(0, 1]$ | accepted step factor, halved until $\lVert r \rVert_\infty$ falls |
| $e_k$ | $\mathbb{R}_{\ge 0}$ | error $\lVert q^k - q^* \rVert_\infty$, mixed units |
| $p_k$ | $\mathbb{R}$ | observed order $\log(e_{k+1}/e_k) / \log(e_k/e_{k-1})$ |
| $\gamma_{3D}$ | $\mathbb{R}$ | otkd camber $\arcsin(-n_z)$ from the axle unit vector $n$, change from design; degrees |
| $s$ | $[-40, 40]$ | wheel travel, set through the front view's $\theta(s)$; mm |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

In `otkd`'s 3D `double-wishbone` model, the moving bodies $\mathcal{B}_m$ supply $n = 7\,\#\mathcal{B}_m$ pose unknowns $q \in \mathbb{R}^n$, and with geometry $g$ and drive $\theta$ fixed, the $m = \#\mathcal{R}$ equations form the residual map $r(q; g, \theta) \in \mathbb{R}^m$ with symbolic Jacobian $J(q) \in \mathbb{R}^{m \times n}$. Starting from the design pose $q^0$, damped Newton solves $J(q^k)\,\Delta q = -r(q^k)$, halves the step factor $\alpha_k \in (0, 1]$ until $\lVert r \rVert_\infty$ falls, and updates $q^{k+1} = q^k + \alpha_k \Delta q$ towards the final iterate $q^*$. Tracking the errors $e_k = \lVert q^k - q^* \rVert_\infty$ gives the empirical order $p_k$, while extracting the axle unit vector from $q^*$ at each front-view drive $\theta(s)$ yields $\gamma_{3D}$ to compare against the 2D model over $s \in [-40, 40]\text{ mm}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q$, $q^0$, $q^*$ and $n = 7\,\#\mathcal{B}_m$ — 3D pose vector</summary>

Each moving body in $\mathcal{B}_m$ (`lca`, `uca`, `up`) carries a 3D position (m) and a dimensionless four-component unit quaternion, giving $n$ mixed-unit unknowns in $q \in \mathbb{R}^n$. Superscripts $q^k$ denote Newton iterates from the design pose $q^0$ to the converged pose $q^*$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{R}$, $r$ and $J$ — residual rows and symbolic Jacobian</summary>

The row set $\mathcal{R}$ combines hard joint constraints, the `lca-drive` position driver and one quaternion-norm row per moving body, so $r(q; g, \theta) \in \mathbb{R}^m$ mixes metres, radians and dimensionless entries. $J = \partial r / \partial q \in \mathbb{R}^{m \times n}$ is differentiated symbolically from the topology and evaluated at each iterate $q^k$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta q$ and $\alpha_k \in (0, 1]$ — damped Newton step</summary>

$\Delta q$ is the full linearised Newton step solving $J\,\Delta q = -r$, and $\alpha_k \in \{1, \tfrac12, \tfrac14, \dots\}$ is the largest power-of-two factor for which $\lVert r(q^k + \alpha_k \Delta q) \rVert_\infty < \lVert r(q^k) \rVert_\infty$. A full step has $\alpha_k = 1$; values $\alpha_k < 1$ indicate backtracking when the full step overshoots.

</details>

<details class="nb-fold" markdown="1">
<summary>$e<em>k$ and $p</em>k$ — error norm and observed order</summary>

$e_k = \lVert q^k - q^* \rVert_\infty \ge 0$ takes the largest component difference across mixed units (metres and dimensionless quaternion entries) against the final iterate $q^*$. From three consecutive nonzero errors, $p_k = \log(e_{k+1}/e_k) / \log(e_k/e_{k-1})$ estimates the local order of convergence.

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma_{3D}$ — 3D camber change from design</summary>

Computed by `otkd` as $\arcsin(-n_z)$ (degrees) from the outboard axle unit vector $n$ of the converged 3D pose, with positive camber meaning top-out. Because `otkd`'s illustrative geometry starts at zero camber, $\gamma_{3D}$ is directly the camber change from design, matching the front view's sign convention.

</details>

<details class="nb-fold" markdown="1">
<summary>$s$ and $\theta$ — matching frames between 2D and 3D</summary>

To compare models at the same inputs, each travel value $s \in [-40, 40]\text{ mm}$ is converted via the front view's $\theta(s)$ (rad) and passed to `otkd`'s 3D `lca-drive` actuator.

</details>

</details>

</details>

The `double-wishbone` model keeps the parts and drops the front view. Each arm is a
body on a revolute hinge about its tilted 3D axis, the upright meets the arms at
spherical joints, and a tie rod (a fixed distance) stops it spinning about the
kingpin. Seven unknowns per moving body (a position and a unit quaternion) give
$n$ = 21 unknowns and 21 rows: constraint rows of rank 20,
mobility 1, closed by one driver row. Square, so Newton (M08 §1 has the
row table). The two assemblies are still
there: the upright can still fold about the line between the ball joints.

M08 §1 drove it 0.1 rad from the design pose. Drive it further, each solve cold from
the design pose, and measure the order from the errors as in M01 §3:
$p_k \approx \log(e_{k+1}/e_k) / \log(e_k/e_{k-1})$, with $e_k$ the distance to
the final iterate.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-f7e6766be9" data-nb-payload="{&quot;id&quot;:&quot;pred-f7e6766be9&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s02 §6&quot;}" markdown="1">

**Predict first.** otkd's Newton is damped: it solves $J\,\Delta q = -r$, then halves $\alpha$ until $\|r(q + \alpha\Delta q)\|_\infty$ falls. Started at the design pose, a drive of 1.0 rad (ten times the chapter's travel) gives a residual history that

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-f7e6766be9" value="0"><span>stalls near one value for several damped steps, then doubles its digits</span></label>
  <label class="nb-option"><input type="radio" name="pred-f7e6766be9" value="1"><span>doubles its digits from the first step, as at small drives</span></label>
  <label class="nb-option"><input type="radio" name="pred-f7e6766be9" value="2"><span>never converges: damping cannot recover from so far away</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The middle steps are cut, to as little as 1/32, while the residual sits near 0.12; once close, full steps return and the last few are quadratic.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Quadratic convergence is local. From 1.0 rad away the full step overshoots and is cut, and cut steps converge slowly.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It converges, at the design assembly's pose. What does fail is a drive beyond the assembly limit, where there is no root at all.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: stalls near one value for several damped steps, then doubles its digits.** The middle steps are cut, to as little as 1/32, while the residual sits near 0.12; once close, full steps return and the last few are quadratic.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-f7e6766be9" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="max-norm against step"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">7</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">14</text><line x1="74" y1="238.3" x2="538" y2="238.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="242.3" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="141.7" x2="538" y2="141.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="145.7" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="93.4" x2="538" y2="93.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="97.4" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="45.1" x2="538" y2="45.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="49.1" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,45.1 107.1,48.9 140.3,56.1 173.4,56.1 206.6,56.1 239.7,56.2 272.9,56.3 306.0,56.6 339.1,57.3 372.3,58.7 405.4,68.4 438.6,75.0 471.7,107.3 504.9,146.4 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">residual ‖r‖∞</text><polyline points="74.0,45.5 107.1,46.6 140.3,46.6 173.4,47.2 206.6,47.7 239.7,48.7 272.9,50.4 306.0,51.9 339.1,53.3 372.3,57.6 405.4,59.2 438.6,73.3 471.7,94.6 504.9,145.3" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="216" y1="16" x2="238" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="244" y="20" font-size="13" class="text-ink">error ‖q − q*‖∞</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">max-norm</text></svg>
</div>

<!-- table:cards -->

| step | ‖r‖∞ | ‖q − q*‖∞ | α | order p |
| --- | --- | --- | --- | --- |
| 0 | 1.00e+00 | 9.42e-01 | 1 |  |
| 1 | 4.90e-01 | 7.63e-01 | 1 | 0.05 |
| 2 | 1.25e-01 | 7.55e-01 | 0.03125 | 10.67 |
| 3 | 1.24e-01 | 6.75e-01 | 0.03125 | 0.89 |
| 4 | 1.23e-01 | 6.10e-01 | 0.0625 | 1.92 |
| 5 | 1.21e-01 | 5.03e-01 | 0.125 | 1.67 |
| 6 | 1.19e-01 | 3.64e-01 | 0.25 | 0.88 |
| 7 | 1.12e-01 | 2.74e-01 | 1 | 0.90 |
| 8 | 9.89e-02 | 2.13e-01 | 0.5 | 3.30 |
| 9 | 7.59e-02 | 9.20e-02 | 1 | 0.35 |
| 10 | 1.18e-02 | 6.88e-02 | 1 | 9.25 |
| 11 | 3.38e-03 | 4.67e-03 | 1 | 1.51 |
| 12 | 7.09e-06 | 8.02e-05 | 1 | 2.38 |
| 13 | 4.05e-09 | 5.01e-09 | 1 |  |
| 14 | 4.11e-16 | 0.00e+00 |  |  |

14 steps, 6 of them damped ($\alpha < 1$). Camber at the answer -34.189° (otkd's sign, design 0). The order column scatters about 2 in the last rows and means nothing in the damped ones: an order is a statement about the asymptotic region (M01 §3).

</details>

</div>

**What the front view costs.** Both models driven at the same lower-arm angles, camber measured from the design pose in otkd's sign:

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="camber change (°) against travel (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-40</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-20</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">20</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">40</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-1.2</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.653</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-0.107</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.44</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.986</text><polyline points="74.0,45.1 97.2,52.6 120.4,60.2 143.6,68.0 166.8,76.0 190.0,84.1 213.2,92.5 236.4,101.0 259.6,109.8 282.8,118.7 306.0,127.9 329.2,137.2 352.4,146.7 375.6,156.5 398.8,166.5 422.0,176.6 445.2,187.0 468.4,197.6 491.6,208.5 514.8,219.5 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">front view (2 rows)</text><polyline points="74.0,46.8 97.2,54.2 120.4,61.6 143.6,69.3 166.8,77.1 190.0,85.1 213.2,93.3 236.4,101.7 259.6,110.2 282.8,118.9 306.0,127.9 329.2,137.0 352.4,146.2 375.6,155.7 398.8,165.4 422.0,175.3 445.2,185.3 468.4,195.6 491.6,206.1 514.8,216.8 538.0,227.7" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="264" y1="16" x2="286" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="292" y="20" font-size="13" class="text-ink">otkd 3D (21 rows)</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">travel (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">camber change (°)</text></svg>
</div>

The largest gap over the 21 frames is **0.033°**: the book's "within 0.033°", inside
the chapter's tenth-of-a-degree budget. In bump both curves fall, as §5 said. The front
view's instant centre at rest is 1.602 m inboard; otkd's
front-view construction, with the tilted hinge axes, puts it at
1.622 m (the payload's design frame). The payload's own two routes,
closed form against symbolic Newton, agree to `agreement.max_abs_diff` =
2e-13.

**Continuation, and cold starts.** Seeded from the previous frame, the 21 frames take
4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 Newton steps; each solved cold from the
design pose takes 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 0, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4. Over ±40 mm a cold start
costs at most one step more and lands on the same branch. The difference is in where it
fails:

- Followed in steps of 0.01 rad, the design assembly can be continued to
  **1.23 rad** and no further. At 1.0 rad the cold start agrees with it to
  1.6e-13 m in the upper ball joint.
- At **1.5 rad**, past that limit, the cold start still converges, to residual
  1e-15 and camber +25.7°: a pose of the same
  parts that the design assembly does not reach. A residual at round-off certifies
  *a* root, never *the* root.
- At **−0.9 rad**, past the front view's droop toggle at
  -0.8986 rad, it reports "Newton did not converge in 60 steps" with $\|r\|_\infty$ =
  1.4e-03: there is no assembly there to find, and otkd says so.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.newton.newton` — `solvers/otkd/src/open_textbook/otkd/solvers/newton.py:11`</summary>

The damping is the inner loop: halve `alpha` until `‖r‖∞` falls. It guards the first frame and far starts; it does not choose the assembly.

```python
def newton(
    system: System,
    q0: np.ndarray,
    *,
    rows: list[int] | None = None,
    tol: float = 1e-12,
    max_steps: int = 60,
) -> tuple[np.ndarray, int, list[tuple[np.ndarray, np.ndarray]]]:
    """Solve `rows(q) = 0` from `q0`. Returns the solution, step count and residual history."""
    q = np.array(q0, dtype=float)
    history: list[tuple[np.ndarray, np.ndarray]] = []
    for step in range(max_steps):
        r = system.residual(q, rows)
        history.append((q.copy(), r.copy()))
        error = float(np.max(np.abs(r))) if r.size else 0.0
        if error < tol:
            return q, step, history
        jac = system.jacobian(q, rows)
        try:
            delta = np.linalg.solve(jac, -r)
        except np.linalg.LinAlgError:
            delta, *_ = np.linalg.lstsq(jac, -r, rcond=None)
        if not np.all(np.isfinite(delta)):
            raise SolverError("Newton step is not finite", residual=error)
        base = float(np.max(np.abs(r)))
        alpha = 1.0
        for _ in range(40):
            trial = q + alpha * delta
            if float(np.max(np.abs(system.residual(trial, rows)))) < base or alpha < 1e-8:
                break
            alpha *= 0.5
        q = q + alpha * delta

    r = system.residual(q, rows)
    index = (rows or system.constrained)[int(np.argmax(np.abs(r)))]
    raise SolverError(
        f"Newton did not converge in {max_steps} steps: |r|inf = {np.max(np.abs(r)):.3e}, "
        f"worst row {system.problem.rows[index].name}",
        residual=float(np.max(np.abs(r))),
    )
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When damped Newton from a far start breaks</summary>

- **Assumes:** a root of the *same* assembly lies downhill of the start in $\|r\|_\infty$
- **When it fails:** beyond an assembly limit there is no root and it stops after 60 steps; far from the design it can converge to another assembly with a residual of 1e-15
- **Check:** solve by continuation from the design pose, and compare each answer with its seed

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.2541645320948617,&quot;tolerance&quot;:0.0005}" markdown="1">

**Practice A (steps partly filled).** Circles about $B = (0, 0)$ with $R_B = 0.30$ m and about $C = (0.40, 0)$ with $L = 0.35$ m. Then $d = 0.40$, $a = (R_B^2 - L^2 + d^2)/(2d) = \;?$ and $h = \sqrt{R_B^2 - a^2}$. Enter $h$ in metres.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$a = (0.09 - 0.1225 + 0.16)/0.8$ = 0.15938 m, so $h = \sqrt{0.09 - a^2}$ = 0.2542 m. The assemblies are $(a, \pm h)$.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.03183098861837907,&quot;tolerance&quot;:0.0005}" markdown="1">

**Practice B (with a hint).** A front view puts the instant centre 1.80 m inboard of the wheel centre. Enter the size of the camber gain in degrees per millimetre of wheel travel.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$1/1.80$ = 0.5556 rad/m = 31.83 °/m = 0.0318 °/mm: steeper than this corner's, whose lever is longer.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

The upright turns about the instant centre: rise $= \omega\,\ell$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

So the gain is $1/\ell$ rad per metre; convert to degrees, then divide by 1000.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:2.3765411402115513,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C (on your own).** The last three nonzero errors of the 1.0 rad solve in §6 are 4.7e-03, 8.0e-05, 5.0e-09. Enter the observed order.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$p \approx \log(e_3/e_2)/\log(e_2/e_1)$ = 2.38: quadratic, up to the scatter of an estimate from three max-norm errors over mixed units.

</details>

</div>

## Mixed practice: which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m02 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m01 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s02 §4&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** You need the lower-arm angle that puts the wheel centre exactly 40 mm up. The travel is a smooth increasing function of the angle, and the angle lies in $[-0.5, 0.5]$ rad. Use

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q0" value="0"><span>least squares on the travel residual</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q0" value="1"><span>Newton from 0 with a forward-difference derivative</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q0" value="2"><span>a bracketing root finder (bisection or Brent)</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

One equation in one unknown is square. Least squares adds nothing but a minimiser that need not respect the bracket.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It would probably work, but it can leave the bracket, and a forward difference loses half the digits of the derivative (M01 §5).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A sign change on a known interval is the one guarantee root finding offers (M02 §1, §5); this notebook's `theta_for` is Brent on that bracket.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The upper arm is remodelled as two ball-jointed legs: 22 rows, 21 unknowns, one row redundant but consistent. Solve it with

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q1" value="0"><span>least squares, then the SVD to name the spare row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q1" value="1"><span>Newton on all 22 rows</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q1" value="2"><span>Newton, after deleting any one row</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Rows exceed rank and rank equals $n$: redundant. Least squares solves it and the left null vector names the rows that say the same thing (M08 §2).

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$J$ is $22 \times 21$: there is no square system to solve, so a plain Newton step is not defined.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Only a row in the dependent set can go; delete an independent one and the system becomes under-determined (M08 §2).

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** You have a camber curve sampled every 1 mm and want the camber gain at rest to four digits. Use

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q2" value="0"><span>a central difference of neighbouring samples</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q2" value="1"><span>a forward difference with h = 1e-12 mm</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q2" value="2"><span>the slope of a straight line fitted to the whole ±40 mm</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Error $O(h^2)$ (M01 §3). With a solver in the loop, a smaller $h$ is cheap, and $-1/\ell$ from the instant centre is an independent check (§5).

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Below $h \sim \epsilon^{1/2}$ round-off dominates; at $10^{-12}$ it destroys almost every digit (M01 §5).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is the average gain, 0.024 °/mm, not the gain at rest: the curve bends.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** A 21-row square system is solved at 81 drive values, each close to the last. Seed each frame from

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q3" value="0"><span>the previous frame&#x27;s answer</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q3" value="1"><span>a random pose, to avoid bias</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2bf76cf78d-q3" value="2"><span>the design pose, every time</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2bf76cf78d-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Closest start, fewest steps, and it keeps the branch: continuation (§4). Flag a frame that moves far from its seed.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A random seed picks a random basin: the branch changes from frame to frame, and the curve jumps.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Fine over ±40 mm here, but it can converge to another assembly when the drive is far from design (1.5 rad in §6).

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. a bracketing root finder (bisection or Brent).** A sign change on a known interval is the one guarantee root finding offers (M02 §1, §5); this notebook's `theta_for` is Brent on that bracket.

**2. least squares, then the SVD to name the spare row.** Rows exceed rank and rank equals $n$: redundant. Least squares solves it and the left null vector names the rows that say the same thing (M08 §2).

**3. a central difference of neighbouring samples.** Error $O(h^2)$ (M01 §3). With a solver in the loop, a smaller $h$ is cheap, and $-1/\ell$ from the instant centre is an independent check (§5).

**4. the previous frame's answer.** Closest start, fewest steps, and it keeps the branch: continuation (§4). Flag a frame that moves far from its seed.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s02 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s02 §3&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s02 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s02 §5&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s02 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s02 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Two circles have radii $R_B$ and $L$ and centres a distance $d$ apart. They meet in two points exactly when

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q0" value="0"><span>always: the two equations are quadratics, so they have two roots</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q0" value="1"><span>d is less than R_B + L</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q0" value="2"><span>the absolute difference of R_B and L is less than d, and d is less than R_B + L</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Two quadratics in two unknowns can have no real common root. Real roots need $d$ inside a window, and the window is the mechanism's range of travel.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is only the outer limit. If one circle sits inside the other, $d < |R_B - L|$, they miss as well.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Then the chord construction's $\text{across}^2 = R_B^2 - \text{along}^2$ is positive. At either end the two assemblies merge (a toggle); beyond, there is no assembly.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Newton on the two-circle system $|D - B|^2 = R_B^2$, $|D - C|^2 = L^2$. Which root it reaches is decided by

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q1" value="0"><span>the size of the first residual: small starts converge to the design root</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q1" value="1"><span>which side of the line BC the start lies on</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q1" value="2"><span>nothing predictable: the basin boundary is fractal, as for z cubed minus 1</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Both roots have zero residual, and a start can have a small residual near either. The residual measures distance to *a* root, not to the one you want.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$f_1 - f_2$ is linear, so the first step lands on the chord line, and the coordinate across $BC$ keeps its sign every step after. The basins are two half-planes.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is Newton in general (M02 §3). This system is special: a linear combination of its rows is exactly linear, and that removes the fractal.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A camber sweep has a 20° step between two frames, and every frame's residual is about 1e-15. The most likely cause is

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q2" value="0"><span>a real feature of the mechanism, such as a toggle</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q2" value="1"><span>round-off: the residual is at the floor, so the step is numerical noise</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q2" value="2"><span>the solve landed on the other assembly at that frame</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

At a toggle the two assemblies meet and the curve is continuous, with a steep slope. A jump between two finite values is a change of branch.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Round-off moves answers by about $10^{-15}$, not by 20°. A residual at the floor says the frame is *a* solution, not which one.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Both assemblies satisfy the rows to round-off. Seed each frame from the previous one and flag a frame that moves far from its seed (otkd: 0.25 rad or 0.05 m).

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** In the front view, the upright's instant centre is

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q3" value="0"><span>where the line through the lower arm&#x27;s pivot and ball joint meets the same line for the upper arm</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q3" value="1"><span>the midpoint of the two ball joints</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q3" value="2"><span>where the line through the two ball joints meets the ground</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Each ball joint moves perpendicular to its arm, so the point with zero velocity lies on both arm lines (Kennedy). Here it is 2.36 m inboard of the hub.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That point moves: both ball joints have velocity. The instant centre is where the upright is momentarily *still*, which is off the upright altogether.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That line is the kingpin axis in the front view; its ground point gives the scrub radius, not the centre of rotation.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** Camber gain in the front view is $1/\ell$ radians per metre of wheel travel, with $\ell$ the horizontal distance from the wheel centre to the instant centre. If a redesign moves the instant centre closer to the wheel, the gain

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q4" value="0"><span>is unchanged: gain depends on the arm lengths, not the centre</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q4" value="1"><span>rises, because the upright turns through a larger angle per millimetre</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q4" value="2"><span>falls, because a closer centre means less leverage</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Arm lengths and angles fix where the centre is; the centre is the summary. Change it and the gain changes.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Rise $= \omega\,\ell$, so $\omega$ per unit rise is $1/\ell$. Halve $\ell$ and the gain doubles; parallel equal arms put the centre at infinity and the gain at 0.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Leverage runs the other way: the upright turns about the centre, so a shorter radius turns it through a larger angle for the same rise.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** otkd's Newton halves its step until $\|r\|_\infty$ falls. Started far from the root (a drive of 1.0 rad from the design pose) it

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q5" value="0"><span>is guaranteed to stay on the design assembly</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q5" value="1"><span>converges linearly all the way, because damping slows every step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-6ded83f1cc-q5" value="2"><span>takes several short damped steps that barely reduce the residual, then full steps that double the digits</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-6ded83f1cc-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A falling residual can lead to *any* root. From the design pose to 1.5 rad it converges to a different assembly; only continuation keeps the branch.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Damping only acts when the full step fails to reduce the residual. Close to the root it never does, so the last steps are undamped and quadratic.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Far away the full step overshoots, so it is cut, to as little as 1/32; near the root the full step is accepted and the convergence is quadratic again.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. the absolute difference of R_B and L is less than d, and d is less than R_B + L.** Then the chord construction's $\text{across}^2 = R_B^2 - \text{along}^2$ is positive. At either end the two assemblies merge (a toggle); beyond, there is no assembly.

**2. which side of the line BC the start lies on.** $f_1 - f_2$ is linear, so the first step lands on the chord line, and the coordinate across $BC$ keeps its sign every step after. The basins are two half-planes.

**3. the solve landed on the other assembly at that frame.** Both assemblies satisfy the rows to round-off. Seed each frame from the previous one and flag a frame that moves far from its seed (otkd: 0.25 rad or 0.05 m).

**4. where the line through the lower arm's pivot and ball joint meets the same line for the upper arm.** Each ball joint moves perpendicular to its arm, so the point with zero velocity lies on both arm lines (Kennedy). Here it is 2.36 m inboard of the hub.

**5. rises, because the upright turns through a larger angle per millimetre.** Rise $= \omega\,\ell$, so $\omega$ per unit rise is $1/\ell$. Halve $\ell$ and the gain doubles; parallel equal arms put the centre at infinity and the gain at 0.

**6. takes several short damped steps that barely reduce the residual, then full steps that double the digits.** Far away the full step overshoots, so it is cut, to as little as 1/32; near the root the full step is accepted and the convergence is quadratic again.

</details>

</div>

> **Keep these:**
>
> 1. The front view is a four-bar with one freedom; its two rows are circles, and circles meet twice: two assemblies of the same parts.
> 2. Subtracting the rows gives a linear equation: the closed form, the mirror symmetry in $BC$, and the toggle where $d = R_B + L$.
> 3. Newton's basins for this system are the two half-planes of $BC$; a residual at round-off says *a* root, never which.
> 4. Continuation (seed from the previous frame) keeps the branch; flag a frame that moves far from its seed.
> 5. Camber gain is $-1/\ell$ with $\ell$ the lever to the instant centre; mind the sign: an anticlockwise upright is negative camber with $x$ outboard.
> 6. otkd's damped Newton is quadratic near the root and damped far from it; the 3D camber is within 0.033° of the front view over ±40 mm.

## Your connection

Name another computation you run in a loop over a parameter (a sweep, a time step, a design study). Is each solve seeded from the last, and would you notice if one frame changed branch?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $a$ = 0.15938 m, $h$ = 0.2542 m.

**Practice B.** 0.0318 °/mm.

**Practice C.** $p$ ≈ 2.38.

**Mixed practice.** Brent on the bracket; least squares and the SVD; a central difference; seed from the previous frame.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 The front view as a four-bar**

- [McCarthy and Soh (2011), Geometric Design of Linkages](https://link.springer.com/book/10.1007/978-1-4419-7892-9): mobility counts, planar four-bar linkages and their assembly configurations.

**§2 Two circles, two assemblies**

- [McCarthy and Soh (2011), Geometric Design of Linkages](https://link.springer.com/book/10.1007/978-1-4419-7892-9): the four-bar's input-output equation, its two branches and the toggle positions.

**§3 Newton on the two circles**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): Newton's method for nonlinear equations and its local quadratic convergence.

**§5 Camber gain and the instant centre**

- [Milliken and Milliken (1995), Race Car Vehicle Dynamics](https://www.sae.org/publications/books/content/r-146): front-view suspension geometry: instant centre, roll centre and camber change.

**§6 Damped Newton on the 3D corner**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): line-search globalisation of Newton's method on a merit function, and why it can still reach an unwanted root.
- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): the rows, the quaternion unknowns and the solver the corner is posed for (docs/problem-mapping.md).

</details>

---

*Compiled from `notebooks/suspension/s02_one_rigid_triangle.py` — run locally with `cd notebooks && uv run marimo edit suspension/s02_one_rigid_triangle.py` for live Python scratch cells.*

**Back to the book:** [1.2 One rigid triangle](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
