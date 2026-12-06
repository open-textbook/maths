---
title: "Study notes: Two legs, one contradiction"
kind: study-notes
generated_from: notebooks/suspension/s03_two_legs_least_squares.py
source_hash: a34ff02329bae5da
chapter: 1
section: "1.3"
---

:::figure study-notes

# S03 — Two legs, one contradiction

Replace the upper wishbone's hinge by two ball-jointed legs and otkd's corner has 22
rows for 21 unknowns. If the rows agree, least squares returns the same pose as the
square model. If one hardpoint is out, no pose satisfies every row, and least squares
still returns a pose. This notebook measures the difference between those two cases
on otkd's `double-wishbone-two-leg` model, and asks what the compromise pose is worth.

Book pages: *1.3 Two legs, one contradiction* and its deeper page *What least squares is
minimising* in `books/maths-applied`. Design: `solvers/otkd/docs/problem-mapping.md` §6
(the solvers) and §8 (the row tables). Every solver number here is otkd's, run live and
cached.

> **The question.** When least squares returns a pose for a model with more rows than unknowns, is that pose right, or only the smallest misfit the rows allow? And how would you tell?

> **By the end you can:**
>
> - count rows, rank and redundancy, and read which rows depend on each other off the left null vector
> - say what least squares minimises, how Gauss–Newton and otkd's trust-region solve minimise it, and what their stopping test certifies
> - tell a consistent redundancy from a contradiction by the residual floor, and predict the floor per millimetre of error as $|u^{\mathsf T} e|$
> - explain why weights and units decide a contradicted answer and change nothing in a consistent one
> - decide when a least-squares pose is right and when it is merely small
>
> **Assumes:** M03 §5–6 (normal equations, QR, the SVD), M04 §5 (Gauss–Newton) and M08 §2 (the two-leg corner's counts).
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-ad13b40ca7" data-nb-payload="{&quot;id&quot;:&quot;pred-ad13b40ca7&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s03 §3&quot;}" markdown="1">

**Predict first.** Try first: the frame's bracket for the upper arm's rear leg is welded 1 mm aft of the drawing; the arm itself is to drawing. Least squares returns a pose for the two-leg corner. What does its residual look like?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-ad13b40ca7" value="0"><span>shared: about half a millimetre in each leg, with no dependent row met</span></label>
  <label class="nb-option"><input type="radio" name="pred-ad13b40ca7" value="1"><span>about 1 mm, all in the rear leg&#x27;s rows</span></label>
  <label class="nb-option"><input type="radio" name="pred-ad13b40ca7" value="2"><span>round-off, as before: two legs leave room to absorb 1 mm</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The front and rear legs' fore-aft rows each keep about 0.49 mm, with opposite signs, and the upper arm's quaternion norm takes a small share. The compromise satisfies none of the dependent rows.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Least squares does not localise an error. The residual it leaves is the error's projection onto the left null space, so it is spread over every row in the dependent set, in that vector's pattern.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Redundancy is not slack. The second leg restates a fact the first already fixed; if the restatement disagrees, no pose meets both, and the floor rises.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: shared: about half a millimetre in each leg, with no dependent row met.** The front and rear legs' fore-aft rows each keep about 0.49 mm, with opposite signs, and the upper arm's quaternion norm takes a small share. The compromise satisfies none of the dependent rows.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s02 §3&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s01 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §1&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Newton on the two-circle system $|D - B|^2 = R_B^2$, $|D - C|^2 = L^2$. Which root it reaches is decided by

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q0" value="0"><span>the size of the first residual: small starts converge to the design root</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q0" value="1"><span>which side of the line BC the start lies on</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q0" value="2"><span>nothing predictable: the basin boundary is fractal, as for z cubed minus 1</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c0" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** A spherical joint locks $t_x, t_y, t_z$ and frees $r_x, r_y, r_z$. How many rows does it write?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q1" value="0"><span>Three, plus three new unknowns for the joint&#x27;s angles</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q1" value="1"><span>Six: one per component, with the free ones set to zero</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q1" value="2"><span>Three: one for each locked translation</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c1" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A Monte Carlo estimate has a standard error of $0.03$. To bring it to $0.003$ you need

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q2" value="0"><span>100 times the samples</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q2" value="1"><span>10 times the samples</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1ad792a5a3-q2" value="2"><span>about 3.2 times the samples</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1ad792a5a3-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\sigma/\sqrt{N}$ divided by 10 needs $\sqrt N$ multiplied by 10, so $N$ by 100: one more digit costs a hundredfold.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That treats the error as falling like $1/N$. It falls like $\sigma/\sqrt N$, so a tenfold cut costs $10^2$ times the samples.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That takes a square root the wrong way round: $\sqrt{10}$ times the samples divides the error by only $10^{1/4} \approx 1.8$.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. which side of the line BC the start lies on.** $f_1 - f_2$ is linear, so the first step lands on the chord line, and the coordinate across $BC$ keeps its sign every step after. The basins are two half-planes.

**2. Three: one for each locked translation.** Each locked component is one row $d_i = 0$ in the site frame. The free rotations are coordinates the mechanism may use, not equations.

**3. 100 times the samples.** $\sigma/\sqrt{N}$ divided by 10 needs $\sqrt N$ multiplied by 10, so $N$ by 100: one more digit costs a hundredfold.

</details>

</div>

## 1. Two legs, twenty-two rows

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the two-leg corner's geometry $g$ and drive $\theta$, the constraint map $\Phi(\cdot\,; g, \theta): \mathbb{R}^n \to \mathbb{R}^m$ and its Jacobian $J$ at a solved pose, find $\operatorname{rank} J$, the redundancy $m - \operatorname{rank} J$, and a unit vector $u \in \mathbb{R}^m$ with $u^{\mathsf T} J = 0$; read which rows $u$ links and why.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $B$ | $\{\mathrm{lca}, \mathrm{uca}, \mathrm{up}\}$ | the moving bodies; the ground is fixed |
| $q$ | $\mathbb{R}^{n},\ n = 7 \cdot 3$ | the unknowns: per body a position (m) and a quaternion $(w, x, y, z)$ (dimensionless) |
| $g$ | $\mathbb{R}^{m_g}$ | the data: hardpoint coordinates (m), site frames (dimensionless), the tie-rod length (m) |
| $\theta$ | $\mathbb{R}$ | the drive: the lower arm's angle (rad) |
| $I$ | $\{1, \dots, m\}$ | the row index set, $m = 22$: joint rows (m or dimensionless), one driver row (rad), one norm row per body (dimensionless) |
| $\Phi$ | $\mathbb{R}^{n} \to \mathbb{R}^{m}$ | the constraint map; $r = \Phi(q)$ is the residual, in each row's own unit |
| $J$ | $\mathbb{R}^{m \times n}$ | the Jacobian $\partial \Phi / \partial q$, exact (otkd differentiates symbolically) |
| $U \Sigma V^{\mathsf T}$ | $\mathbb{R}^{m \times m} \times \mathbb{R}^{m \times n} \times \mathbb{R}^{n \times n}$ | the SVD of $J$; $U$, $V$ orthogonal, $\Sigma$ the singular values |
| $u$ | $\mathbb{R}^{m},\ \lVert u \rVert = 1$ | a left null vector, $u^{\mathsf T} J = 0$: a combination of rows that vanishes (dimensionless weights) |
| $a$ | $\mathbb{R}^{3},\ \lVert a \rVert = 1$ | the upper arm's axis, from `ucaf` to `ucar` (dimensionless) |
| $R(q)$ | $\mathbb{R}^{3 \times 3}$ | otkd's rotation matrix, quadratic in the quaternion |
| $D,\ B_1,\ B_2,\ C$ | $\mathbb{R}^{2}$ | the book's planar sketch: upper ball joint, the two leg pivots, the lower ball joint (m) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Fixing the geometry $g$ and drive angle $\theta$ defines the constraint map $\Phi(\cdot\,; g, \theta): \mathbb{R}^{21} \to \mathbb{R}^{22}$ across the three moving bodies $B$, mapping a pose $q$ to a residual vector $r$ in mixed row units. Differentiating $\Phi$ symbolically at a solved pose gives the $22 \times 21$ Jacobian $J$, whose SVD $J = U \Sigma V^{\mathsf T}$ determines $\operatorname{rank} J$ and any unit left null vector $u$ satisfying $u^{\mathsf T} J = 0$. The non-zero entries of $u$ index the linearly dependent rows in $I$, which we interpret geometrically through the upper arm's axis $a$ and otkd's rotation matrix $R(q)$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q \in \mathbb{R}^{21}$ and moving bodies $B$</summary>

Each body in $B = \{\mathrm{lca}, \mathrm{uca}, \mathrm{up}\}$ contributes seven unknowns: three world-frame position coordinates in metres and a dimensionless quaternion $(w, x, y, z)$. The ground is fixed and carries no unknowns.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Phi$ and row units on $I$</summary>

The $m = 22$ rows in $I$ carry mixed units: joint translations and the tie-rod length are in metres, the single driver row is in radians, and joint orientation rows plus the three quaternion-norm rows are dimensionless. Entry $(i, j)$ of $J = \partial\Phi/\partial q$ therefore has row $i$'s unit divided by unknown $j$'s unit.

</details>

<details class="nb-fold" markdown="1">
<summary>$U \Sigma V^{\mathsf T}$ and $u$</summary>

For the tall Jacobian $J \in \mathbb{R}^{22 \times 21}$, $U$ is $22 \times 22$, $V$ is $21 \times 21$, and $\Sigma$ holds $\min(m, n) = 21$ singular values. A left null vector $u \in \mathbb{R}^{22}$ ($u^{\mathsf T} J = 0$) is a unit vector of dimensionless row weights, distinct from a right null vector $v \in \mathbb{R}^{21}$ ($J v = 0$), which describes a free pose motion.

</details>

<details class="nb-fold" markdown="1">
<summary>$R(q)$ and quaternion scaling</summary>

Here $R(q) \in \mathbb{R}^{3 \times 3}$ refers to one body's rotation matrix built from its four quaternion components, not the full 21-coordinate vector. Because otkd writes $R(q)$ as a quadratic polynomial in the quaternion without dividing by $\lvert q \rvert^2$, any departure from unit norm scales lengths on that body by $\lvert q \rvert^2$.

</details>

<details class="nb-fold" markdown="1">
<summary>$D, B<em>1, B</em>2, C$ vs the 3D corner</summary>

These four points belong only to the book's two-dimensional front-view sketch (metres in $\mathbb{R}^2$), used to introduce the two-leg geometry before switching to otkd's three-dimensional bodies $B$ and 21-coordinate pose $q$.

</details>

</details>

</details>

The book starts in the plane. The upper ball joint $D$ is two unknowns, and three facts
pin it: the front leg keeps its length, the rear leg keeps its length, the upright keeps
its length. Three equations, two unknowns. Seen from the front, the two legs lie almost
along the line of sight, so their two circles are the same circle: one fact written twice.

otkd keeps all three dimensions. Its `double-wishbone-two-leg` model replaces the upper
arm's hinge by two spherical joints, `uca-front` at `ucaf` and `uca-rear` at `ucar`, which
are 200.2 mm apart. Seven pose coordinates per moving body give
$n = 21$ unknowns; the rows are the joints, one driver row (the lower arm's angle,
in radians) and one quaternion norm per body. `check` reports:

<!-- table:cards -->

| unknowns | rows | rank of the constraint rows | rank of all rows | redundancy | mobility |
|---|---|---|---|---|---|
| 21 | 22 | 20 | 21 | 1 | 1 |

A body held at two points can still turn about the line through them, so the second leg
adds three rows but only two restrictions. Rows exceed rank by one: one row is a
combination of the others. The SVD names the combination (M03 §6, M08 §2). With
$J = U\Sigma V^{\mathsf T}$, the last column $u$ of $U$ satisfies $u^{\mathsf T} J = 0$,
and its non-zero weights at the solved pose are:

<!-- table:cards -->

| row | unit | weight in u |
| --- | --- | --- |
| uca-front.ty | m | -0.6992 |
| uca-front.tz | m | -0.0350 |
| uca-rear.ty | m | +0.6992 |
| uca-rear.tz | m | +0.0350 |
| uca.unit | — | +0.1402 |

Read it as an identity. The arm's two pivots are a fixed distance apart, so moving the
rear pivot along the arm's axis $a$ must be matched by the front pivot, unless the arm
itself changes size. $u$'s weights on the front and rear $y$ and $z$ rows are $\mp$ the
axis direction, $a \approx (0.000, -0.999, -0.050)$,
scaled; the $x$ rows carry nothing because the axis has no $x$ component. The arm's size
enters through its quaternion: otkd's rotation matrix $R(q)$ is quadratic in $q$, so it
scales lengths by $|q|^2$, and the norm row `uca.unit` is the fifth member. The driver row
and every other row have weight zero: only these five rows can disagree with each other.
The smallest singular value is 0.088, far from zero: the redundancy is
not in the singular values at all.

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/double-wishbone-two-leg/topology.yaml:20-30</summary>

The two legs, as otkd reads them.

```yaml
  tri: {origin: tri}
  tro: {origin: tro}

joints:
  - {name: lca-ground, kind: revolute, a: ground, b: lca, site: lca-hinge}
  # two sphericals pin two points of one rigid body: six rows, five independent
  - {name: uca-front, kind: spherical, a: ground, b: uca, site: ucaf}
  - {name: uca-rear, kind: spherical, a: ground, b: uca, site: ucar}
  - {name: lca-up, kind: spherical, a: lca, b: up, site: lbj}
  - {name: uca-up, kind: spherical, a: uca, b: up, site: ubj}
  - {name: tie-rod, kind: distance, a: ground, b: up, from: tri, to: tro}
```

</details>

## 2. What least squares minimises, and how otkd minimises it

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $\Phi: \mathbb{R}^n \to \mathbb{R}^m$ with $m > n$ and a start $q_0$, find $q^* \in \arg\min_{q \in \mathbb{R}^n} S(q)$ by iterates $q_{k+1} = q_k + \Delta_k$, with $\Delta_k$ the Gauss–Newton step or the trust-region step; say what each stopping test certifies.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q,\ q_k,\ q^*$ | $\mathbb{R}^{n},\ n = 21$ | the unknowns, the $k$-th iterate, a minimiser: positions (m) and quaternions |
| $\Phi,\ r$ | $\mathbb{R}^{n} \to \mathbb{R}^{m},\ m = 22$ | the rows and the residual $r = \Phi(q)$, in mixed units (m, rad, dimensionless) |
| $J$ | $\mathbb{R}^{m \times n}$ | the Jacobian $\partial \Phi / \partial q$ |
| $S$ | $\mathbb{R}^{n} \to [0, \infty)$ | the objective $\tfrac12 \lVert r \rVert^2$ |
| $\nabla S,\ \nabla^2 S$ | $\mathbb{R}^{n},\ \mathbb{R}^{n \times n}$ | its gradient and Hessian |
| $\Delta_k$ | $\mathbb{R}^{n}$ | the step at iterate $k$ |
| $\rho_k$ | $(0, \infty)$ | the trust-region radius, in the scaled variables |
| $D$ | $\mathbb{R}^{n \times n}$ | SciPy's diagonal scaling of the variables |
| $\theta$ | $\{0.02, 0.04, \dots, 0.2\}$ | the drive the slider sets (rad); $q_0$ is the design pose |
| $\kappa(\cdot)$ | $[1, \infty)$ | the 2-norm condition number of a matrix |
| $\epsilon$ | $\mathbb{R}_{>0}$ | machine epsilon for doubles, $2^{-52}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

At a drive angle $\theta$ chosen on the slider, the constraint map $\Phi$ turns each iterate $q_k$ (starting from the design pose $q_0$) into a 22-row residual $r = \Phi(q_k)$ and the scalar objective $S(q) = \tfrac12 \lVert r \rVert^2$. Linearising $r$ with $J$ produces the update $q_{k+1} = q_k + \Delta_k$: Gauss–Newton solves an unconstrained linear least-squares step from $J$ and $r$, whereas otkd's trust-region method restricts that step to the scaled ball $\lVert D \Delta_k \rVert \le \rho_k$. Convergence and accuracy depend on $\kappa(J)$, $\kappa(J^{\mathsf T} J)$, machine epsilon $\epsilon$, and whether stopping checks $\nabla S \approx 0$ or $r \approx 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$S(q)$ and mixed row units</summary>

Because $r = \Phi(q)$ combines metres, radians, and dimensionless entries without weighting, $\lVert r \rVert^2 = \sum_i r_i^2$ sums squares numerically in those raw units. The factor $\tfrac12$ keeps the gradient tidy as $\nabla S = J^{\mathsf T} r$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\nabla S$ and $\nabla^2 S$</summary>

The gradient $\nabla S = J^{\mathsf T} r \in \mathbb{R}^{21}$ vanishes at any stationary point of $S$, whether or not $r = 0$. The full Hessian $\nabla^2 S = J^{\mathsf T} J + \sum_i r_i \nabla^2 r_i$ includes a second-derivative sum weighted by $r_i$ that Gauss–Newton omits.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta<em>k$, $D$, and $\rho</em>k$</summary>

The step $\Delta_k \in \mathbb{R}^{21}$ shares the mixed units of $q$ (metres for positions, dimensionless for quaternions). SciPy's diagonal matrix $D$ rescales those variables before enforcing $\lVert D \Delta_k \rVert \le \rho_k$, so the radius $\rho_k > 0$ is measured in the scaled coordinates rather than raw metres.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa(\cdot)$ for $J$ vs $J^{\mathsf T} J$</summary>

For a full-column-rank matrix $J$, the 2-norm condition number is $\kappa(J) = \sigma_1 / \sigma_n \ge 1$. Forming the normal-equations matrix squares it, $\kappa(J^{\mathsf T} J) = \kappa(J)^2$, magnifying rounding errors of size $\epsilon$ in the linear step.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta$ and start pose $q_0$</summary>

Each slider value $\theta \in \{0.02, 0.04, \dots, 0.2\}$ rad defines a fresh drive target, while every curve starts from the same design pose $q_0$ (where $\theta = 0$).

</details>

</details>

</details>

Given rows $r(q) \in \mathbb R^{22}$, least squares minimises

$$
S(q) = \tfrac12 \|r(q)\|^2, \qquad \nabla S = J^{\mathsf T} r, \qquad
\nabla^2 S = J^{\mathsf T} J + \sum_i r_i\, \nabla^2 r_i .
$$

**Gauss–Newton** (M04 §5) drops the second term of the Hessian, which needs second
derivatives of every row. The Newton step on $S$ becomes $J^{\mathsf T} J\,\Delta = -J^{\mathsf T} r$:
exactly the normal equations of the linear problem $\min_\Delta \|r + J\Delta\|$. So each
step is a linear least-squares solve, and M03 §5 says how to do it: by QR, because
$\kappa(J^{\mathsf T} J) = \kappa(J)^2$. The dropped term is weighted by $r_i$, so when the
rows can all be met it vanishes at the answer and Gauss–Newton converges like Newton.

**otkd's solver** hands $r$ to SciPy's `least_squares(method="trf")`, a trust-region
method. Each step minimises $\|r + J\Delta\|^2$ only within $\|D\Delta\| \le \rho_k$, with $D$
a scaling of the variables. If the actual fall in $S$ matches the model's prediction,
$\rho$ grows and the step becomes the Gauss–Newton step; if not, $\rho$ shrinks and the
step turns towards steepest descent. "Reflective" refers to how it handles bounds; otkd
sets none. SciPy stops when the gradient, the step or the fall in $S$ is below tolerance.
None of those tests asks for $r = 0$. otkd adds that check afterwards: it raises unless
$\|r\|_\infty \le 10^{-8}$.

Move the drive angle. Each curve starts at the design pose, where only the driver row is
wrong.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="max |r| against iteration"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">6</text><line x1="74" y1="231.4" x2="538" y2="231.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="235.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="181.7" x2="538" y2="181.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="185.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="132.1" x2="538" y2="132.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="136.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="82.4" x2="538" y2="82.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="86.4" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><polyline points="74.0,45.1 151.3,61.6 228.7,93.8 306.0,141.3 383.3,224.4 460.7,224.4" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">otkd trf</text><polyline points="74.0,45.1 151.3,61.6 228.7,93.8 306.0,141.3 383.3,227.1 460.7,227.1 538.0,227.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="176" y1="16" x2="198" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="204" y="20" font-size="13" class="text-ink">GN, QR</text><polyline points="74.0,45.1 151.3,61.6 228.7,93.8 306.0,141.3 383.3,227.1 460.7,230.9 538.0,225.9" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="262" y1="16" x2="284" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="290" y="20" font-size="13" class="text-ink">GN, normal eqs</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">iteration</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">max |r|</text></svg>
</div>

<!-- table:cards -->

| θ (rad) | otkd evaluations (SciPy's count) | otkd residual calls (all) | $\kappa(J)$ | $\kappa(J^{\mathsf T}J)$ | final cost |
|---|---|---|---|---|---|
| 0.10 | 5 | 116 | 46.8 | 2187 | 1.1e-31 |

All three reach round-off, and the correct digits roughly double each step: a
zero-residual problem, so Gauss–Newton is quadratic. The normal equations lose about
1.7 more digits in
each step's direction than QR, and the next step corrects them; with $\kappa(J)$
near 47 that costs nothing visible.

otkd passes no Jacobian, so SciPy differences the residual: one call per unknown
for every Jacobian, which is why the calls outnumber SciPy's own count. A forward
difference with SciPy's default step differs from otkd's exact symbolic $J$ by
3.5e-08 relative to its largest entry at θ = 0.1, and the iteration
still reaches round-off: an approximate Jacobian slows convergence, the exact residual
decides where it ends.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.least_squares.least_squares` — `solvers/otkd/src/open_textbook/otkd/solvers/least_squares.py:12`</summary>

otkd's least squares: SciPy's trust region, no Jacobian passed, and its own refusal of any floor.

```python
def least_squares(
    system: System,
    q0: np.ndarray,
    *,
    rows: list[int] | None = None,
    tol: float = 1e-12,
    max_steps: int = 200,
) -> tuple[np.ndarray, int, list[tuple[np.ndarray, np.ndarray]], float]:
    """Solve the over-determined system. Returns the solution, evaluations, history, cost."""
    history: list[tuple[np.ndarray, np.ndarray]] = []

    def residual(x: np.ndarray) -> np.ndarray:
        return system.residual(x, rows)

    def record(x: np.ndarray) -> None:
        history.append((np.asarray(x).copy(), residual(x).copy()))

    x0 = np.asarray(q0, dtype=float)
    record(x0)
    result = scipy_least_squares(
        residual,
        x0,
        method="trf",
        ftol=tol,
        xtol=tol,
        gtol=tol,
        max_nfev=max_steps * (system.problem.n + 1),
        callback=record,
    )
    record(result.x)
    if float(np.max(np.abs(result.fun))) > 1e-8:
        raise SolverError(
            f"least squares did not converge: {result.message}",
            residual=float(np.max(np.abs(result.fun))),
        )
    return result.x, int(result.nfev), history, float(result.cost)
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When Gauss–Newton and the trust region breaks</summary>

- **Assumes:** the residual at the answer is small, so the neglected $\sum r_i \nabla^2 r_i$ is too
- **When it fails:** with a large floor the step is wrong in the curvature and convergence is linear, or the trust region shrinks step after step; a rank-deficient $J$ makes the step itself undefined
- **Check:** watch $\|J^{\mathsf T} r\|$ and $\|r\|$ separately: the first must fall to round-off, the second tells you whether the rows agree

</details>

## 3. A consistent redundancy, and a contradiction

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the consistent rows $\Phi$ at $\theta = 0.1$ rad, their solution $q^*$, and an error $\delta$ in the frame's rear pivot only, find $q^*_\delta \in \arg\min_q \tfrac12 \lVert r_\delta(q) \rVert^2$, the floor $\lVert r_\delta(q^*_\delta) \rVert$ as a function of $\delta$, and the change of pose and camber from $q^*$. First, as a control, the same question for a moved shared point.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q,\ q^*$ | $\mathbb{R}^{n},\ n = 21$ | the unknowns and the consistent least-squares pose |
| $\Phi$ | $\mathbb{R}^{n} \to \mathbb{R}^{m},\ m = 22$ | the rows (m, rad, dimensionless), with Jacobian $J$ |
| $u$ | $\mathbb{R}^{m}$ | the unit left null vector of $J$ at $q^*$ (§1) |
| $A,\ B$ | $\{\mathrm{ground}\} \cup \{\mathrm{lca}, \mathrm{uca}, \mathrm{up}\}$ | the two bodies a joint connects |
| $p_A,\ R_A$ | $\mathbb{R}^{3},\ \mathbb{R}^{3 \times 3}$ | body $A$'s position (m) and rotation; the ground has $p = 0$, $R = I$ |
| $o$ | $\mathbb{R}^{3}$ | a joint's site origin, from the geometry (m) |
| $C$ | $\mathbb{R}^{3 \times 3}$ | the site's frame (dimensionless) |
| $d$ | $\mathbb{R}^{3}$ | a spherical joint's three rows: the relative displacement of the bodies' attachment points, in the site frame (m) |
| $\delta$ | $[-2, 2]\ \text{mm along one axis}$ | the error of the frame's pivot of `uca-rear`; the arm's attachment is unchanged |
| $I_r$ | $\subset \{1, \dots, m\}$ | the three `uca-rear` rows |
| $e$ | $\mathbb{R}^{m}$ | the shift of the residual: $-\delta$ on $I_r$, zero elsewhere (m) |
| $r_\delta$ | $\mathbb{R}^{n} \to \mathbb{R}^{m}$ | the contradicted residual $\Phi(q) + e$ |
| $q^*_\delta$ | $\mathbb{R}^{n}$ | its least-squares pose |
| $\gamma$ | $(-90, 90)$ | camber (deg), from the axle `wc` to `wco` |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Starting from the consistent rows $\Phi$ and their solved pose $q^*$ at $\theta = 0.1$ rad, each spherical joint links two bodies $A$ and $B$ via their poses $(p_A, R_A)$, $(p_B, R_B)$ and site data $(o, C)$ to form three displacement rows $d$ in metres. Displacing only the frame's pivot of `uca-rear` by $\delta$ adds a constant offset $e$ supported on the three rows $I_r$, turning $\Phi(q)$ into the perturbed residual $r_\delta(q) = \Phi(q) + e$. Minimising $\tfrac12 \lVert r_\delta(q) \rVert^2$ yields $q^*_\delta$, whose residual floor $\lVert r_\delta(q^*_\delta) \rVert$, point shifts, and camber $\gamma$ we compare against $q^*$ alongside the left null vector $u$ from §1.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$A, B$, $(p<em>A, R</em>A)$, and site $(o, C)$</summary>

Each joint connects an ordered pair of bodies $A$ and $B$, with the fixed ground given $p = 0$ and $R = I$. The site origin $o \in \mathbb{R}^3$ (metres) locates the joint in the geometry, and the orthogonal frame $C \in \mathbb{R}^{3 \times 3}$ sets the axes in which the displacement $d$ is measured.

</details>

<details class="nb-fold" markdown="1">
<summary>$\delta$, $I_r$, and $e$</summary>

The error $\delta \in [-2, 2]$ mm shifts the frame's pivot of `uca-rear` along one chosen axis while leaving the arm's attachment unchanged. In metres, $e \in \mathbb{R}^{22}$ places $-\delta$ on the matching row of $I_r$ (`uca-rear.tx`, `.ty`, `.tz`) and zero on all other 19 rows.

</details>

<details class="nb-fold" markdown="1">
<summary>$r<em>\delta$ vs $\Phi$, and $q^*</em>\delta$ vs $q^*$</summary>

Adding the constant vector $e$ shifts the residual map to $r_\delta(q) = \Phi(q) + e$ while leaving the Jacobian $\partial r_\delta / \partial q = J$ unchanged. Keep $q^*$ (the consistent solution of $\Phi(q) = 0$) distinct from $q^*_\delta$ (the least-squares minimiser of $\tfrac12 \lVert r_\delta(q) \rVert^2$).

</details>

<details class="nb-fold" markdown="1">
<summary>Units of $\lVert r<em>\delta(q^*</em>\delta) \rVert$</summary>

Because $r_\delta$ mixes metres, radians, and dimensionless rows, the unweighted Euclidean norm $\lVert r_\delta \rVert$ combines those units into one scalar; the charts display entries scaled by $10^3$ (millimetres for translation rows, $10^{-3}$ for dimensionless rows).

</details>

<details class="nb-fold" markdown="1">
<summary>Camber $\gamma$</summary>

Computed in degrees on $(-90, 90)$ from the solved world-frame axle vector joining wheel centre `wc` to outboard point `wco`, giving a physical angle by which to compare $q^*_\delta$ with $q^*$.

</details>

</details>

</details>

A redundant model is *consistent* when some pose satisfies every row; then least squares
finds it, the residual falls to round-off, and the answer is the square model's. It is a
*contradiction* when no pose does; then least squares finds the pose of smallest misfit,
and the residual stops on a floor above round-off. The prediction below tests the
first way you might try to make one.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-70c4d4e2fb" data-nb-payload="{&quot;id&quot;:&quot;pred-70c4d4e2fb&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s03 §3&quot;}" markdown="1">

**Predict first.** Before the contradiction, a control. In `geometry.yaml` move `ucar` 2 mm forward and solve again at θ = 0.1. The least-squares residual floor:

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-70c4d4e2fb" value="0"><span>rises by about 2 mm, in the rear leg&#x27;s rows</span></label>
  <label class="nb-option"><input type="radio" name="pred-70c4d4e2fb" value="1"><span>rises by about 1 mm in each leg</span></label>
  <label class="nb-option"><input type="radio" name="pred-70c4d4e2fb" value="2"><span>stays at round-off</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That needs the frame's pivot and the arm's pivot to be different numbers. In otkd one point places both, so the arm is redrawn to meet the moved pivot.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A shared error needs two things to disagree. Moving one shared point moves both sides of the joint together: nothing disagrees.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Every joint row uses one site origin for both bodies, so the design pose satisfies every row for any numbers. You have built a different car, not a contradictory one.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: stays at round-off.** Every joint row uses one site origin for both bodies, so the design pose satisfies every row for any numbers. You have built a different car, not a contradictory one.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-70c4d4e2fb" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

At the design pose with the drive at zero, the largest row with `ucar` moved is
6.1e-18. At θ = 0.1 the least-squares cost is
6.4e-32, and camber is -1.1297° against
-1.1287° before: a different, consistent mechanism. The reason is in
the row (problem-mapping §3): a joint at site origin $o$ between bodies $A$ and $B$ is

$$
d = C^{\mathsf T} R_A^{\mathsf T} \big( (p_B + R_B\, o) - (p_A + R_A\, o) \big),
$$

one $o$ for both bodies. At the design pose ($p = 0$, $R = I$), $d = 0$ whatever $o$ is.

A real contradiction needs the frame and the arm to disagree: the frame's pivot at
$o + \delta$, the arm's still at $o$. With the frame as $A$ ($p_A = 0$, $R_A = I$) and
this site's $C = I$, the three `uca-rear` rows become $d - \delta$. The Jacobian is
unchanged; the residual is shifted by $e$, with $e = -\delta$ in those three rows and
zero elsewhere. Below, that is exactly what is solved.

</details>

</div>

Move the frame's rear pivot. Negative fore-aft is aft, positive lateral is outboard. Each pose is the least-squares solution at θ = 0.1 rad, from SciPy's `trf` with otkd's exact Jacobian, seeded with the consistent pose.

:::figure nb-s03-least-squares

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-ad13b40ca7" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="floor ‖r‖ (×10⁻³) against δ (mm)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-2</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-1</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.0839</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.308</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.699</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">1.09</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.48</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,45.1 103.0,68.4 132.0,91.6 161.0,114.8 190.0,138.0 219.0,161.2 248.0,184.4 277.0,207.6 306.0,230.9 335.0,207.6 364.0,184.4 393.0,161.2 422.0,138.0 451.0,114.8 480.0,91.6 509.0,68.4 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">fore-aft (y)</text><polyline points="74.0,229.9 103.0,230.1 132.0,230.3 161.0,230.5 190.0,230.6 219.0,230.7 248.0,230.8 277.0,230.8 306.0,230.9 335.0,230.8 364.0,230.8 393.0,230.7 422.0,230.6 451.0,230.5 480.0,230.3 509.0,230.1 538.0,229.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="208" y1="16" x2="230" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="236" y="20" font-size="13" class="text-ink">lateral (x)</text><polyline points="74.0,220.6 103.0,222.0 132.0,223.4 161.0,224.7 190.0,226.0 219.0,227.2 248.0,228.5 277.0,229.7 306.0,230.9 335.0,229.7 364.0,228.6 393.0,227.5 422.0,226.4 451.0,225.4 480.0,224.4 509.0,223.4 538.0,222.5" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="334" y1="16" x2="356" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="362" y="20" font-size="13" class="text-ink">vertical (z)</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">δ (mm)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">floor ‖r‖ (×10⁻³)</text></svg>
</div>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 592" role="img" aria-label="residual (mm, or 10⁻³ for unitless rows) by row"><line x1="310.0" y1="22" x2="310.0" y2="550" class="fig-grid" stroke-width="1.2"/><text x="108" y="38.0" text-anchor="end" font-size="12" class="text-ink">lca-ground.tx</text><rect x="310.0" y="27.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="38.0" text-anchor="start" font-size="11" class="text-ink">5.54e-14</text><text x="108" y="62.0" text-anchor="end" font-size="12" class="text-ink">lca-ground.ty</text><rect x="310.0" y="51.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="62.0" text-anchor="start" font-size="11" class="text-ink">2.12e-14</text><text x="108" y="86.0" text-anchor="end" font-size="12" class="text-ink">lca-ground.tz</text><rect x="310.0" y="75.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="86.0" text-anchor="start" font-size="11" class="text-ink">2.17e-14</text><text x="108" y="110.0" text-anchor="end" font-size="12" class="text-ink">lca-ground.rx</text><rect x="310.0" y="99.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="110.0" text-anchor="start" font-size="11" class="text-ink">8.05e-15</text><text x="108" y="134.0" text-anchor="end" font-size="12" class="text-ink">lca-ground.ry</text><rect x="310.0" y="123.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="134.0" text-anchor="start" font-size="11" class="text-ink">-3.17e-14</text><text x="108" y="158.0" text-anchor="end" font-size="12" class="text-ink">uca-front.tx</text><rect x="310.0" y="147.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="158.0" text-anchor="start" font-size="11" class="text-ink">-2.33e-11</text><text x="108" y="182.0" text-anchor="end" font-size="12" class="text-ink">uca-front.ty</text><rect x="116.0" y="171.0" width="194.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="182.0" text-anchor="start" font-size="11" class="text-ink">-0.489</text><text x="108" y="206.0" text-anchor="end" font-size="12" class="text-ink">uca-front.tz</text><rect x="300.3" y="195.0" width="9.7" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="206.0" text-anchor="start" font-size="11" class="text-ink">-0.0243</text><text x="108" y="230.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.tx</text><rect x="310.0" y="219.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="230.0" text-anchor="start" font-size="11" class="text-ink">2.34e-11</text><text x="108" y="254.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.ty</text><rect x="310.0" y="243.0" width="194.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="254.0" text-anchor="start" font-size="11" class="text-ink">0.489</text><text x="108" y="278.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.tz</text><rect x="310.0" y="267.0" width="9.7" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="324.7" y="278.0" text-anchor="start" font-size="11" class="text-ink">0.0243</text><text x="108" y="302.0" text-anchor="end" font-size="12" class="text-ink">lca-up.tx</text><rect x="310.0" y="291.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="302.0" text-anchor="start" font-size="11" class="text-ink">9.13e-14</text><text x="108" y="326.0" text-anchor="end" font-size="12" class="text-ink">lca-up.ty</text><rect x="310.0" y="315.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="326.0" text-anchor="start" font-size="11" class="text-ink">-1.22e-12</text><text x="108" y="350.0" text-anchor="end" font-size="12" class="text-ink">lca-up.tz</text><rect x="310.0" y="339.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="350.0" text-anchor="start" font-size="11" class="text-ink">6.83e-15</text><text x="108" y="374.0" text-anchor="end" font-size="12" class="text-ink">uca-up.tx</text><rect x="310.0" y="363.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="374.0" text-anchor="start" font-size="11" class="text-ink">-5.15e-13</text><text x="108" y="398.0" text-anchor="end" font-size="12" class="text-ink">uca-up.ty</text><rect x="310.0" y="387.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="398.0" text-anchor="start" font-size="11" class="text-ink">2.19e-11</text><text x="108" y="422.0" text-anchor="end" font-size="12" class="text-ink">uca-up.tz</text><rect x="310.0" y="411.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="422.0" text-anchor="start" font-size="11" class="text-ink">1.91e-14</text><text x="108" y="446.0" text-anchor="end" font-size="12" class="text-ink">tie-rod.length</text><rect x="310.0" y="435.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="446.0" text-anchor="start" font-size="11" class="text-ink">-2.22e-13</text><text x="108" y="470.0" text-anchor="end" font-size="12" class="text-ink">lca-ground.rz</text><rect x="310.0" y="459.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="470.0" text-anchor="start" font-size="11" class="text-ink">0</text><text x="108" y="494.0" text-anchor="end" font-size="12" class="text-ink">lca.unit</text><rect x="310.0" y="483.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="494.0" text-anchor="start" font-size="11" class="text-ink">0</text><text x="108" y="518.0" text-anchor="end" font-size="12" class="text-ink">uca.unit</text><rect x="310.0" y="507.0" width="38.9" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="353.9" y="518.0" text-anchor="start" font-size="11" class="text-ink">0.098</text><text x="108" y="542.0" text-anchor="end" font-size="12" class="text-ink">up.unit</text><rect x="310.0" y="531.0" width="2.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="315.0" y="542.0" text-anchor="start" font-size="11" class="text-ink">-1.11e-13</text><text x="310.0" y="582" text-anchor="middle" font-size="13" class="text-ink">residual (mm, or 10⁻³ for unitless rows)</text></svg>
</div>

<!-- table:cards -->

| δ | floor $\|r\|$ | predicted $\lvert u^{\mathsf T} e \rvert$ | largest row | `uca.unit` | largest point shift | camber shift |
|---|---|---|---|---|---|---|
| -1.00 mm, fore-aft (y) | 6.99e-04 | 6.99e-04 | 4.89e-04 | +9.8e-05 | 0.479 mm | +0.0053° |

**Why the floor is $|u^{\mathsf T} e|$.** Near the consistent pose $q^*$,
$r(q^* + \Delta) + e \approx J\Delta + e$. Minimising over $\Delta$ is a linear least
squares problem; its residual is $e$ minus its projection onto the range of $J$,
that is the projection of $e$ onto the left null space. With one redundancy that
space is the line through $u$, so

$$
r^* \approx u\,(u^{\mathsf T} e), \qquad \|r^*\| \approx |u^{\mathsf T} e| .
$$

The residual's *pattern* is always $u$'s: front and rear fore-aft rows with
opposite signs, a small share in the vertical rows and in `uca.unit`. Its *size* is
the component of the error along $u$. For the rear pivot that is $\delta$ times
$u$'s rear weights dotted with the direction of the error: about
0.70 per unit fore-aft,
0.035 vertically, and zero laterally.
The lateral curve is not zero but quadratic: across the axis the arm swings to meet
the pivot, the distance between the pivots changes only by about
$\delta^2 / (2L)$, and the pose moves instead. A 2 mm lateral error leaves a floor
of 7.0e-06
and moves a point by
3.05 mm.

**otkd's verdict.** Run through otkd's own `least_squares`, the 1 mm aft case raises:

> least squares did not converge: Both `ftol` and `xtol` termination conditions are satisfied.

Read the message with care. The quoted SciPy reason is a convergence message:
its own tests on the step and on the fall in $S$ were met, at a minimum. What failed
is otkd's extra demand that $r$ vanish too.
A Gauss–Newton run on the same case shows both quantities:
$\|r\|$ goes 1.0e-01, 8.4e-03, 7.0e-04, 7.0e-04, 7.0e-04 and stops,
while $\|J^{\mathsf T} r\|$ goes 2.0e-01, 1.9e-02, 3.7e-05, 8.3e-09, 4.3e-14, 1.9e-15.
The minimum was found; the rows disagree.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When reading the residual floor breaks</summary>

- **Assumes:** the floor is measured against round-off for the size of the rows
- **When it fails:** an error across the dependent direction raises the floor only quadratically, so a millimetre of misplacement can hide below a tolerance of $10^{-5}$ while the pose moves
- **Check:** compare the floor with $|u^{\mathsf T} e|$ for the errors you can imagine, and look at the pose, not just the residual

</details>

## 4. Weights and units

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the contradicted residual $r_\delta$ with $\delta$ = 1 mm aft, and a diagonal weight $W$, find $q^*_W \in \arg\min_q \tfrac12 \lVert W r_\delta(q) \rVert^2$, and how $q^*_W$, its camber and its per-row residual depend on $W$; repeat with $\delta = 0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q$ | $\mathbb{R}^{n},\ n = 21$ | the unknowns |
| $r_\delta$ | $\mathbb{R}^{n} \to \mathbb{R}^{m},\ m = 22$ | the residual of §3, $\Phi(q) + e$, with the 1 mm aft error |
| $W$ | $\operatorname{diag}(w_1, \dots, w_m),\ w_i > 0$ | the weights; $w_i$ carries the inverse of row $i$'s unit, so every $w_i r_i$ is in one currency |
| $w$ | $\{10^{-2}, 10^{-1.5}, \dots, 10^{2}\}$ | the slider's weight on the three `uca-rear` rows |
| $M$ | $\subset \{1, \dots, m\}$ | the rows in metres (joint translations, the tie rod) |
| $\text{units}$ | $\{\text{metres}, \text{millimetres}\}$ | millimetres multiplies $w_i$ by 1000 for $i \in M$ |
| $q^*_W,\ q^*$ | $\mathbb{R}^{n}$ | the weighted pose, and the consistent pose of §1 |
| $\gamma$ | $(-90, 90)$ | camber (deg) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Premultiplying the 22-row residual $r_\delta(q)$ by a positive diagonal matrix $W$ forms the weighted objective $\tfrac12 \lVert W r_\delta(q) \rVert^2$, whose minimiser is $q^*_W \in \mathbb{R}^{21}$. The two controls assemble $W$ together: $\text{units}$ scales every metre-valued row in $M$ by $1000$ when switched to millimetres, while the slider multiplies the three `uca-rear` rows by $w$. Solving for $q^*_W$ at both $\delta = 1$ mm aft and $\delta = 0$, and comparing camber $\gamma$ and unweighted residuals against $q^*$, measures how row scaling influences the pose.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$W$ and its units</summary>

Here $W = \operatorname{diag}(w_1, \dots, w_m)$ with every $w_i > 0$, so each row contributes $w_i^2 r_i^2$ to $\lVert W r_\delta \rVert^2$. Assigning $w_i$ the inverse of row $i$'s unit puts every product $w_i r_i$ into one dimensionless currency before squaring.

</details>

<details class="nb-fold" markdown="1">
<summary>$w$ vs $W$</summary>

Lowercase $w \in \{10^{-2}, 10^{-1.5}, \dots, 10^2\}$ is the slider factor applied only to the three `uca-rear` rows (`tx`, `ty`, `tz`), whereas uppercase $W$ is the full $22 \times 22$ diagonal matrix combining $w$ with any unit rescaling on $M$.

</details>

<details class="nb-fold" markdown="1">
<summary>$M$ and $\text{units}$</summary>

The subset $M \subset \{1, \dots, 22\}$ contains only the rows in metres (joint translations and the tie-rod length), excluding the driver row (rad) and dimensionless rotation and quaternion-norm rows. Selecting millimetres multiplies $w_i$ by $1000$ for $i \in M$ while leaving all other rows unchanged.

</details>

<details class="nb-fold" markdown="1">
<summary>$q^*_W$ vs $q^*$</summary>

Both live in $\mathbb{R}^{21}$, and camber $\gamma$ and point shifts compare $q^*_W$ against the unweighted consistent pose $q^*$ from §1; after solving with $W$, individual row residuals are still displayed unweighted in their original units.

</details>

</details>

</details>

One residual holds metres (joint rows), radians (the driver row) and pure numbers (the
rotation and quaternion-norm rows; problem-mapping §3.6 lists each row's unit). An
unweighted $\tfrac12\|r\|^2$ prices a metre, a radian and a unit of norm the same: an
exchange rate no one chose. Weighting makes the choice explicit: minimise
$\tfrac12\|W r\|^2$ with $W$ diagonal. Writing rows in millimetres is $W = 1000$ on those
rows. The prediction below asks what that choice does.

The control is the weight on the rear leg's rows, with the 1 mm aft error of §3.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-643805ff7a" data-nb-payload="{&quot;id&quot;:&quot;pred-643805ff7a&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s03 §4&quot;}" markdown="1">

**Predict first.** Keep the 1 mm aft error. Rewrite every joint row in millimetres instead of metres (the driver row stays in radians, the norm rows stay pure numbers). Where does the misfit go?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-643805ff7a" value="0"><span>nowhere new: units only rescale the residual</span></label>
  <label class="nb-option"><input type="radio" name="pred-643805ff7a" value="1"><span>into the upper arm&#x27;s quaternion norm: the arm changes size</span></label>
  <label class="nb-option"><input type="radio" name="pred-643805ff7a" value="2"><span>into the driver row: the arm angle shifts</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

They rescale the rows relative to each other, which is a change of weights. With a contradiction, the weights decide the answer.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Millimetre rows cost a thousand times more per metre, while `uca.unit` costs the same; $R(q)$ scales lengths by $|q|^2$, so resizing the arm by the error over its length is the cheapest compromise. The legs are then met almost exactly.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The driver row has zero weight in the left null vector. It is not in the dependent set, so no share of this misfit can reach it.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: into the upper arm's quaternion norm: the arm changes size.** Millimetre rows cost a thousand times more per metre, while `uca.unit` costs the same; $R(q)$ scales lengths by $|q|^2$, so resizing the arm by the error over its length is the cheapest compromise. The legs are then met almost exactly.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-643805ff7a" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 184" role="img" aria-label="residual (×10⁻³) by row"><line x1="303.0" y1="22" x2="303.0" y2="142" class="fig-grid" stroke-width="1.2"/><text x="94" y="38.0" text-anchor="end" font-size="12" class="text-ink">uca-front.ty</text><rect x="102.0" y="27.0" width="201.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="308.0" y="38.0" text-anchor="start" font-size="11" class="text-ink">-0.489</text><text x="94" y="62.0" text-anchor="end" font-size="12" class="text-ink">uca-front.tz</text><rect x="293.0" y="51.0" width="10.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="308.0" y="62.0" text-anchor="start" font-size="11" class="text-ink">-0.0243</text><text x="94" y="86.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.ty</text><rect x="303.0" y="75.0" width="201.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="86.0" text-anchor="start" font-size="11" class="text-ink">0.489</text><text x="94" y="110.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.tz</text><rect x="303.0" y="99.0" width="10.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="318.0" y="110.0" text-anchor="start" font-size="11" class="text-ink">0.0243</text><text x="94" y="134.0" text-anchor="end" font-size="12" class="text-ink">uca.unit</text><rect x="303.0" y="123.0" width="40.3" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="348.3" y="134.0" text-anchor="start" font-size="11" class="text-ink">0.098</text><text x="303.0" y="174" text-anchor="middle" font-size="13" class="text-ink">residual (×10⁻³)</text></svg>
</div>

<!-- table:cards -->

| joint rows in | rear-leg weight | camber | camber shift from consistent | largest point shift | `uca.unit` |
|---|---|---|---|---|---|
| metres | 1 | -1.1234° | +0.0053° | 0.479 mm | +9.80e-05 |

Residuals are shown unweighted, in metres (×10⁻³, so millimetres) or as pure numbers.
In metres with equal weights the camber moves +0.0053°;
in millimetres it moves +0.2238°, about
42 times as far,
because `uca.unit` takes +4.99e-03: the arm is scaled by $|q|^2$, about
0.50 %, which is 1 mm over the 200 mm
between the pivots. A heavy rear weight puts the misfit in the front leg, a light one
in the rear leg: the pose follows the weights.

**The consistent model does not care.** With no error, across every weight and both
units on this slider, the solved pose differs from the unweighted one by at most
1.7e-15. Weights change a consistent model's conditioning and iteration path,
never its answer.

</details>

</div>

> **Watch out.** Mixing units in one residual and calling the minimiser *the* least-squares answer.
>
> With joint rows in millimetres, the legs are met to 2.5e-08 m, so a check on the leg lengths alone passes, while the upper arm has grown by half a per cent: the rigid body is no longer rigid. In metres the same error leaves the arm almost exact and the legs each half a millimetre out. Neither unit is wrong; both are a choice of weights, and with a contradiction the weights are the answer.
>
> **Check:** solve with two defensible weightings. If the pose moves, the model is contradicted and the answer belongs to the weights; then check the rows that must hold exactly (the quaternion norms) separately from the rest.

<details class="nb-breaks" markdown="1">
<summary>When a weighted residual breaks</summary>

- **Assumes:** the weights say how much a unit of misfit in each row costs, in one common currency
- **When it fails:** rows in different units are weighted by accident; a weak row (here the quaternion norm) absorbs the contradiction and the model stops being the mechanism
- **Check:** solve with two different, defensible weightings: a consistent model gives the same pose, a contradicted one does not

</details>

## 5. Right, or merely small

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the contradicted residual $r_\delta$ and the dependent set $K$, (i) compare $r_\delta(q^*_\delta)$ for the error on the rear pivot with the residual for the same error on the front pivot; (ii) for each $k \in K$ find $q^{(k)}$ solving the square system $r_{\delta, i}(q) = 0$, $i \in I \setminus \{k\}$, and compare the $q^{(k)}$ with each other and with $q^*_\delta$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $I$ | $\{1, \dots, m\},\ m = 22$ | the row index set |
| $K$ | $\{i \in I : u_i \neq 0\}$ | the dependent set: the rows the left null vector $u$ links (§1) |
| $r_\delta$ | $\mathbb{R}^{n} \to \mathbb{R}^{m}$ | the residual with the 1 mm aft error (§3), mixed units |
| $e_{\mathrm{f}},\ e_{\mathrm{r}}$ | $\mathbb{R}^{m}$ | the shift for the error on the front pivot, and on the rear (m) |
| $q^*_\delta$ | $\mathbb{R}^{n},\ n = 21$ | the unweighted least-squares pose |
| $q^{(k)}$ | $\mathbb{R}^{n}$ | the solution with row $k$ dropped |
| $J_{-k}$ | $\mathbb{R}^{n \times n}$ | the Jacobian without row $k$, and $\kappa(J_{-k})$ its condition number |
| $\gamma$ | $(-90, 90)$ | camber (deg) |
| $k_i$ | $(0, \infty)$ | a joint row's stiffness (N/m), for the closing argument |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

This section runs two tests on the contradicted model using the dependent row set $K \subset I$ named by $u$ in §1. First, applying the 1 mm aft pivot offset as $e_{\mathrm{f}}$ (front pivot) versus $e_{\mathrm{r}}$ (rear pivot) lets us compare the resulting least-squares residuals and poses $q^*_\delta$. Second, deleting each row $k \in K$ in turn leaves a $21 \times 21$ square system with Jacobian $J_{-k}$ and exact solution $q^{(k)}$, whose camber $\gamma$ and conditioning $\kappa(J_{-k})$ we compare across $K$ and against $q^*_\delta$, before using physical joint stiffnesses $k_i$ to judge when a weighted compromise has physical meaning.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$K \subset I$</summary>

The dependent set $K = \{i \in I : u_i \neq 0\}$ collects only the rows carrying non-zero weight in the left null vector $u$ of §1 (numerically above $10^{-10}$). Rows in $I \setminus K$ do not participate in the redundancy.

</details>

<details class="nb-fold" markdown="1">
<summary>$e<em>{\mathrm{f}}$ vs $e</em>{\mathrm{r}}$</summary>

Both vectors lie in $\mathbb{R}^{22}$ (entries in metres) and encode the same 1 mm aft frame-pivot offset: $e_{\mathrm{f}}$ places $-\delta$ on `uca-front.ty`, whereas $e_{\mathrm{r}}$ places it on `uca-rear.ty` (the shift used in §3–4).

</details>

<details class="nb-fold" markdown="1">
<summary>$q^{(k)}$ and $J_{-k}$</summary>

Omitting one row $k \in K$ removes one equation from the 22-row model, leaving the square $21 \times 21$ Jacobian $J_{-k}$ and the pose $q^{(k)}$ where the remaining 21 rows vanish exactly. The superscript $(k)$ labels the omitted row, not an iteration counter.

</details>

<details class="nb-fold" markdown="1">
<summary>$q^*_\delta$ vs $q^{(k)}$</summary>

While $q^*_\delta$ minimises $\tfrac12 \lVert r_\delta(q) \rVert^2$ across all 22 rows in $I$, each $q^{(k)}$ satisfies $r_{\delta, i}(q^{(k)}) = 0$ for all $i \neq k$ and leaves any residual solely in the omitted row $k$.

</details>

<details class="nb-fold" markdown="1">
<summary>Stiffness $k_i$ vs omitted row $k$</summary>

Do not confuse the omitted row index $k \in K$ with the physical joint stiffness $k_i > 0$ (in N/m), used in the closing discussion to connect weighted least squares with elastic strain energy.

</details>

</details>

</details>

Two tests decide what a least-squares pose is worth. The first is the prediction below:
can the residual say which row is wrong? The second drops rows.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-e6a9f8ff46" data-nb-payload="{&quot;id&quot;:&quot;pred-e6a9f8ff46&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s03 §5&quot;}" markdown="1">

**Predict first.** Put the same 1 mm aft error on the *front* leg's frame pivot instead of the rear. Does the least-squares residual point at the front leg?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-e6a9f8ff46" value="0"><span>no: the residual falls to round-off, because the front leg is the reference</span></label>
  <label class="nb-option"><input type="radio" name="pred-e6a9f8ff46" value="1"><span>yes: the large residuals move to the front leg&#x27;s rows</span></label>
  <label class="nb-option"><input type="radio" name="pred-e6a9f8ff46" value="2"><span>no: the same pattern, with the opposite sign</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Neither leg is a reference: both are rows of equal standing, and the contradiction is the same size either way.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

To first order the residual is $u (u^{\mathsf T} e)$, always $u$'s pattern. Moving the error to the other leg changes only the sign of $u^{\mathsf T} e$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Both errors project onto the same line, the left null space. The residual names the dependent set, never its faulty member; the two poses differ, the residuals do not.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: no: the same pattern, with the opposite sign.** Both errors project onto the same line, the left null space. The residual names the dependent set, never its faulty member; the two poses differ, the residuals do not.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-e6a9f8ff46" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

Residual with the error on the front pivot plus residual with it on the rear: at
most 2.4e-07 in any row, against a floor of
7.0e-04. The patterns are equal and opposite to second order.
The poses are not: camber -1.1321° with the front pivot out,
-1.1234° with the rear, -1.1287° as drawn. The
residual is the projection of the error onto the left null space, a single line, so
it cannot carry which member of the dependent set is wrong. This is the deeper
page's warning, measured: least squares does not tell you which equation is wrong.

</details>

</div>

**Drop a dependent row.** M08 §2 dropped `uca-front.ty` and showed that Newton on the
square system matches least squares. That is a test of consistency only if it is repeated:
in a consistent model every member of the dependent set says the same thing, so every drop
gives the same pose. Keep the 1 mm aft error and drop each of the five in turn.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 208" role="img" aria-label="camber at θ = 0.1 (deg) by solve"><line x1="504.0" y1="22" x2="504.0" y2="166" class="fig-grid" stroke-width="1.2"/><text x="171" y="38.0" text-anchor="end" font-size="12" class="text-ink">drop uca-front.ty</text><rect x="219.8" y="27.0" width="284.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="38.0" text-anchor="start" font-size="11" class="text-ink">-1.13</text><text x="171" y="62.0" text-anchor="end" font-size="12" class="text-ink">drop uca-front.tz</text><rect x="179.0" y="51.0" width="325.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="62.0" text-anchor="start" font-size="11" class="text-ink">-1.29</text><text x="171" y="86.0" text-anchor="end" font-size="12" class="text-ink">drop uca-rear.ty</text><rect x="219.3" y="75.0" width="284.7" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="86.0" text-anchor="start" font-size="11" class="text-ink">-1.13</text><text x="171" y="110.0" text-anchor="end" font-size="12" class="text-ink">drop uca-rear.tz</text><rect x="271.5" y="99.0" width="232.5" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="110.0" text-anchor="start" font-size="11" class="text-ink">-0.922</text><text x="171" y="134.0" text-anchor="end" font-size="12" class="text-ink">drop uca.unit</text><rect x="275.8" y="123.0" width="228.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="134.0" text-anchor="start" font-size="11" class="text-ink">-0.905</text><text x="171" y="158.0" text-anchor="end" font-size="12" class="text-ink">least squares, all rows</text><rect x="220.7" y="147.0" width="283.3" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="158.0" text-anchor="start" font-size="11" class="text-ink">-1.12</text><text x="341.5" y="198" text-anchor="middle" font-size="13" class="text-ink">camber at θ = 0.1 (deg)</text></svg>
</div>

Dropping `uca-front.ty`: the square system has condition number 47; its
exact solution leaves 1.00e-03 in the dropped row, moves a point by
1.00 mm and gives camber -1.1268° (the dashed line is the
pose as drawn, -1.1287°). With no error, all five drops agree with least
squares to 1.7e-15 in every pose coordinate.

Each drop declares one member of the dependent set to be the wrong one and believes
the rest. Dropping `uca-rear.ty` discards exactly the row that carries this error and
recovers the drawn pose. The vertical rows have small weight in $u$, so believing them
over a fore-aft row moves points several millimetres for a 1 mm error, through a square system with condition number near 10⁴. Dropping
`uca.unit` lets the arm change size freely, and lands on the millimetre-weighted pose of §4.
Least squares sits between them, at a point set by the weights.

So a least-squares pose is **right** when the floor is at round-off: the model is
consistent, every drop agrees, and the weights do not matter. With a floor above
round-off it is **merely small**, unless the weights mean something physical. One
choice does: if each row is a joint of stiffness $k_i$, then $\tfrac12\|W r\|^2$ with
$W = \operatorname{diag}(\sqrt{k_i})$ is the strain energy, and its minimum is the
pose the real corner takes when its bushes share the misfit. That needs the rigid rows,
such as the quaternion norms, held as hard constraints, which is the KKT problem of
M04 §6. Unit weights in mixed units are not that.

<details class="nb-breaks" markdown="1">
<summary>When dropping a dependent row breaks</summary>

- **Assumes:** the model is consistent, so every member of the dependent set says the same thing
- **When it fails:** with a contradiction each drop gives a different pose, and a row with a small weight in the left null vector gives an ill-conditioned square system that moves the pose far
- **Check:** drop each member of the dependent set in turn; agreement to round-off is consistency

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1.363,&quot;tolerance&quot;:0.005}" markdown="1">

**Practice A (steps partly filled).** The left null vector's rear-leg weights are 0.699 on `uca-rear.ty` and 0.035 on `uca-rear.tz` (same sign), and zero on `uca-rear.tx`. The frame's rear pivot is 2 mm aft ($\delta_y = -2$ mm) and 1 mm high ($\delta_z = +1$ mm). The shift is $e = -\delta$ in those rows, so $u^{\mathsf T} e = 0.699 \times 2 + 0.035 \times (-1) = \;?$ Enter the floor $|u^{\mathsf T} e|$ in millimetres.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$|0.699 \times 2 - 0.035 \times 1| = 1.363$ mm. The two errors partly cancel, because aft and up are opposite senses along this arm's axis. The nonlinear least-squares solve for the same error leaves a floor of 1.366 mm.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.9,&quot;tolerance&quot;:0.01}" markdown="1">

**Practice B (with a hint).** Two rows disagree about one unknown: $x = 0$ with weight $w_1 = 1$, and $x = d$ with weight $w_2 = 3$, where $d = 1$ mm. Enter the weighted least-squares $x$, in millimetres.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$x^* = 9 \times 1 / (1 + 9) = 0.9$ mm. A weight of 3 buys nine times the say. With stiffnesses as $w^2$, this is two springs in series sharing a 1 mm misfit, and $x^*$ is where they balance.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

Minimise $\tfrac12\big(w_1^2 x^2 + w_2^2 (x - d)^2\big)$: set the derivative to zero.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

$x^* = w_2^2 d / (w_1^2 + w_2^2)$: the weights enter squared.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:3.339872400998195,&quot;tolerance&quot;:0.05}" markdown="1">

**Practice C (on your own).** At the two-leg answer, $\kappa(J) \approx 47$ (§2). Enter $\log_{10}$ of the condition number of the normal-equations matrix $J^{\mathsf T} J$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\kappa(J^{\mathsf T}J) = \kappa(J)^2$, so $2 \log_{10} 46.8 = 3.34$; §2's table measures 2187. About three and a third digits lost per step, which the next Gauss–Newton step repairs on a consistent model.

</details>

</div>

## Mixed practice: which method, and why?

Name the class of problem before you pick.

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;M03 §5&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;M02&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;M03 §6&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;M04 §6&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;M07&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A rig measures camber at 200 wheel travels; you fit a three-coefficient curve. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q0" value="0"><span>Gauss–Newton with otkd&#x27;s refusal of any floor above 1e-8</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q0" value="1"><span>Newton on the 200 equations</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q0" value="2"><span>Linear least squares by QR, and read the floor as noise</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That test belongs to a kinematic model whose rows should all hold. Fitted data always leaves a floor.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Newton needs a square system. Two hundred noisy equations in three unknowns have no exact solution.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The curve is linear in its coefficients, so one QR solve (M03 §5). The floor is expected here: it is measurement noise, not a modelling fault.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** otkd's one-piece `double-wishbone` corner (the book's §1.2 mechanism): 21 rows, 21 unknowns, full rank. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q1" value="0"><span>An SVD of the Jacobian, then nothing else</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q1" value="1"><span>Newton, seeded from the previous frame</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q1" value="2"><span>Least squares, to be safe</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The SVD diagnoses; it does not solve a nonlinear system.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Square and full rank: Newton converges quadratically, and the previous frame keeps the same assembly (M02).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It works, but on a square system it hides a singular Jacobian behind a small cost. A square, full-rank system wants Newton.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A redundant corner's least-squares floor is 1e-15. You want to know which rows are spare. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q2" value="0"><span>Increase the weights until the floor rises</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q2" value="1"><span>Look for the smallest singular value of the Jacobian</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q2" value="2"><span>The left null vectors of the SVD, then drop one dependent row and re-solve</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A consistent model's floor stays at round-off for every weighting.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A tall full-rank Jacobian has no zero singular value. The spare rows show in the left null space instead.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The left null space names the dependent set (M03 §6); dropping one member and re-solving must give the same pose, which confirms consistency.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** A corner with rubber bushes at the inner pivots, and a bracket known to be 1 mm out. You want the pose the car actually takes. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q3" value="0"><span>Minimise strain energy, the rigid rows held as constraints: a KKT solve</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q3" value="1"><span>Drop the faulty bracket&#x27;s row and solve the square system</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q3" value="2"><span>Unweighted least squares on all rows</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Weights of $\sqrt{k}$ on the compliant rows make $\tfrac12\|Wr\|^2$ the energy; the norms and rigid joints stay hard, which is the KKT system of M04 §6.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That gives the drawn pose with the bracket ignored; the real bushes share the misfit instead.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That prices a metre, a radian and a unit of quaternion norm equally, which is not the physics; the answer depends on that accident.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** Every hardpoint is placed to within 0.5 mm, independently. How far does camber at bump spread? Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q4" value="0"><span>Newton once at the worst case</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q4" value="1"><span>One least-squares solve with all the tolerances as extra rows</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5dadfce58c-q4" value="2"><span>Sample the hardpoints, solve each corner, report the spread with an error bar</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5dadfce58c-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A worst case is a bound, not a spread, and finding it is itself an optimisation over many pivots.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Tolerances are a distribution of inputs, not rows to satisfy; least squares would return one compromise, not a spread.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A spread over uncertain inputs is an average; Monte Carlo's error falls like $1/\sqrt N$ (M07). Each sample is a consistent model if the error is in shared points, as §3 showed.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Linear least squares by QR, and read the floor as noise.** The curve is linear in its coefficients, so one QR solve (M03 §5). The floor is expected here: it is measurement noise, not a modelling fault.

**2. Newton, seeded from the previous frame.** Square and full rank: Newton converges quadratically, and the previous frame keeps the same assembly (M02).

**3. The left null vectors of the SVD, then drop one dependent row and re-solve.** The left null space names the dependent set (M03 §6); dropping one member and re-solving must give the same pose, which confirms consistency.

**4. Minimise strain energy, the rigid rows held as constraints: a KKT solve.** Weights of $\sqrt{k}$ on the compliant rows make $\tfrac12\|Wr\|^2$ the energy; the norms and rigid joints stay hard, which is the KKT system of M04 §6.

**5. Sample the hardpoints, solve each corner, report the spread with an error bar.** A spread over uncertain inputs is an average; Monte Carlo's error falls like $1/\sqrt N$ (M07). Each sample is a consistent model if the error is in shared points, as §3 showed.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s03 §2&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s03 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s03 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s03 §3&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s03 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s03 §4&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s03 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s03 §5&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** otkd's `least_squares` hands SciPy the residual $r(q)$ of the two-leg corner. What does it minimise, and when does it stop?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q0" value="0"><span>Half the squared length of r; it stops when the gradient J^T r vanishes</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q0" value="1"><span>The largest row of r; it stops when every row is below the tolerance</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q0" value="2"><span>The length of r; it stops when r reaches zero</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$S(q) = \tfrac12\|r\|^2$ has gradient $J^{\mathsf T} r$. A minimum is where no move reduces $S$, which is not the same as $r = 0$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is a minimax fit, a different compromise with no projection property. Least squares sums squares, and its stopping test is on the gradient.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A floor above zero is a legitimate least-squares answer: the gradient vanishes there. SciPy stops on its gradient, step and cost tolerances; otkd then refuses any floor above $10^{-8}$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Gauss–Newton drops the term $\sum_i r_i \nabla^2 r_i$ from the Hessian of $\tfrac12\|r\|^2$. On which problems does that cost it its fast convergence?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q1" value="0"><span>Problems with more rows than unknowns</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q1" value="1"><span>Problems with an ill-conditioned Jacobian</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q1" value="2"><span>Problems whose residual at the answer is large</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The row count is not the issue: the consistent 22-row corner converges as fast as Newton on the square one.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Conditioning limits the accuracy of each step (and is squared by the normal equations), but the rate is set by the size of the neglected residual term.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The dropped term is weighted by the residual. At a zero residual it vanishes and Gauss–Newton is as fast as Newton; with a large floor it converges only linearly.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** You move `ucar` 2 mm in the two-leg corner's `geometry.yaml`. What happens to the least-squares residual floor?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q2" value="0"><span>It rises a little, by a second-order amount</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q2" value="1"><span>It stays at round-off: both bodies&#x27; copies of the point move together</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q2" value="2"><span>It rises by about 2 mm, in the rear leg&#x27;s rows</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Second-order floors appear when the arm and the frame disagree off the axis. Moving a shared point creates no disagreement at all: the residual at the design pose is zero.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Every joint row uses one site origin for both bodies, so the design pose satisfies every row exactly, whatever the numbers. The model is a different mechanism, not an inconsistent one.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That would need the frame's pivot and the arm's pivot to differ. In otkd one number places both, so the arm is redrawn to meet the pivot.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** The frame's rear pivot is 1 mm out, the arm's is not. Which direction of error raises the floor in proportion to the error?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q3" value="0"><span>Along the line between the two pivots, the arm&#x27;s axis</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q3" value="1"><span>Across the arm&#x27;s axis, because that bends the arm</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q3" value="2"><span>Any direction: every millimetre of misfit shows in the residual</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The left null vector's weights are the axis direction: the floor is $|u^{\mathsf T} e|$, about 0.70 per unit error along the axis and nearly zero across it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A rigid arm held at two points can rotate about them. An error across the axis is absorbed by that rotation to first order; the floor grows only like the error squared.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Only the component that changes the pivot-to-pivot distance contradicts the rigid arm. Across the axis the arm swings to meet the pivot, and the pose moves instead.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** A consistent redundant model is solved with different row weights. What changes?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q4" value="0"><span>Only the residual floor, which scales with the weights</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q4" value="1"><span>The solution, because the weights move the compromise</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q4" value="2"><span>Nothing that matters: the same pose, perhaps a different iteration path</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c4" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** The two-leg corner's residual mixes metres (joint rows), radians (the driver) and pure numbers (quaternion norms). Rewrite the joint rows in millimetres. With a 1 mm contradiction, where does the misfit go?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q5" value="0"><span>Nowhere new: units only rescale the residual</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q5" value="1"><span>Into the driver row, so the arm angle shifts</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q5" value="2"><span>Into the upper arm&#x27;s quaternion norm: the arm changes size instead of the legs</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

They rescale rows *relative to each other*, which is a change of weights. With a contradiction, weights decide the answer.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The driver row is not in the dependent set (its weight in the left null vector is zero), so it cannot take a share of this misfit.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Millimetre rows are a thousand times dearer, and $R(q)$ scales with $|q|^2$, so the cheapest compromise denormalises the quaternion: about a 0.5 % change of size, and a camber shift forty times larger than in metres.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** With one redundancy, a contradicted least-squares residual has a pattern over the rows. Does it say which leg's pivot is wrong?

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q6" value="0"><span>Yes: the largest residual sits in the faulty row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q6" value="1"><span>No: it names the dependent set, not the faulty member</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q6" value="2"><span>Yes, if you weight the rows by their units first</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

To first order the residual is $u u^{\mathsf T} e$: always the left null vector's pattern, scaled. The front and the rear leg give the same pattern with opposite sign.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The residual is the projection of the error onto the left null space, which is one fixed direction. Any row in the dependent set could carry the error.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Weights move the compromise between the rows; they cannot recover information the projection threw away.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="7" markdown="1">

**8.** When is a contradicted least-squares pose the physically right one?

<fieldset class="nb-options">
<legend class="sr-only">Question 8</legend>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q7" value="0"><span>When the residual floor is small compared with the tolerances</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q7" value="1"><span>Never: a contradicted model has no right answer</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d77e6f678d-q7" value="2"><span>When each weight is the square root of that row&#x27;s stiffness and the rigid rows are hard</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c7" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c7" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d77e6f678d-c7" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Small says the arithmetic did its best with these rows. The pose still depends on the weights, so a small floor with arbitrary weights is an arbitrary answer.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A real corner with a mislocated bracket does settle somewhere: where its compliant joints share the strain. That place is a weighted least-squares answer.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Then $\tfrac12\|W r\|^2$ is the elastic energy, and its minimum is the equilibrium. Unit weights, or a soft quaternion norm, are not physics.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Half the squared length of r; it stops when the gradient J^T r vanishes.** $S(q) = \tfrac12\|r\|^2$ has gradient $J^{\mathsf T} r$. A minimum is where no move reduces $S$, which is not the same as $r = 0$.

**2. Problems whose residual at the answer is large.** The dropped term is weighted by the residual. At a zero residual it vanishes and Gauss–Newton is as fast as Newton; with a large floor it converges only linearly.

**3. It stays at round-off: both bodies' copies of the point move together.** Every joint row uses one site origin for both bodies, so the design pose satisfies every row exactly, whatever the numbers. The model is a different mechanism, not an inconsistent one.

**4. Along the line between the two pivots, the arm's axis.** The left null vector's weights are the axis direction: the floor is $|u^{\mathsf T} e|$, about 0.70 per unit error along the axis and nearly zero across it.

**5. Nothing that matters: the same pose, perhaps a different iteration path.** The zero-residual point is the minimum for every positive weighting. Weights change the conditioning and the path, not where the iteration ends.

**6. Into the upper arm's quaternion norm: the arm changes size instead of the legs.** Millimetre rows are a thousand times dearer, and $R(q)$ scales with $|q|^2$, so the cheapest compromise denormalises the quaternion: about a 0.5 % change of size, and a camber shift forty times larger than in metres.

**7. No: it names the dependent set, not the faulty member.** The residual is the projection of the error onto the left null space, which is one fixed direction. Any row in the dependent set could carry the error.

**8. When each weight is the square root of that row's stiffness and the rigid rows are hard.** Then $\tfrac12\|W r\|^2$ is the elastic energy, and its minimum is the equilibrium. Unit weights, or a soft quaternion norm, are not physics.

</details>

</div>

> **Keep these:**
>
> 1. Redundancy is rows minus rank; the left null vector names the rows that restate each other, here both legs' fore-aft and vertical rows and the arm's quaternion norm.
> 2. Least squares minimises $\tfrac12\|r\|^2$ and stops when $J^{\mathsf T} r = 0$; Gauss–Newton solves a linear least-squares problem per step (by QR), and otkd's trust region limits that step until the model is trusted.
> 3. Floor at round-off: consistent, and the answer is the square model's. Floor above it: a contradiction, of size about $|u^{\mathsf T} e|$, and only errors along the dependent direction raise it in proportion.
> 4. A contradicted answer belongs to the weights; units are weights. A consistent answer does not depend on them.
> 5. The residual names the dependent set, never the faulty row. A compromise is right only when the weights are physical (square roots of stiffnesses) and the rigid rows are hard.

## Your connection

Think of a fit or a model you rely on that has more equations than unknowns. Is its floor round-off, noise or a contradiction, and what weights is its answer using?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $|0.699 \times 2 - 0.035| = 1.363$ mm.

**Practice B.** $x^* = 0.9$ mm.

**Practice C.** $3.34$, since $\kappa(J^{\mathsf T}J) = \kappa(J)^2$.

**Mixed practice.** QR least squares; Newton; the left null space then a drop; an energy minimisation with hard rows (KKT); Monte Carlo.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§2 What least squares minimises, and how otkd does it**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): trust-region methods (ch. 4), and Gauss–Newton, Levenberg–Marquardt and the large-residual case (ch. 10).

**§3 A consistent redundancy against a contradiction**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): least squares as an orthogonal projection, and the SVD's four fundamental subspaces.

**§4 Weights and units**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): scaling of variables and of the trust region (ch. 4), and the least-squares problem with its weights (ch. 10).

</details>

---

*Compiled from `notebooks/suspension/s03_two_legs_least_squares.py` — run locally with `cd notebooks && uv run marimo edit suspension/s03_two_legs_least_squares.py` for live Python scratch cells.*

**Back to the book:** [1.3 Two legs, one contradiction](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
