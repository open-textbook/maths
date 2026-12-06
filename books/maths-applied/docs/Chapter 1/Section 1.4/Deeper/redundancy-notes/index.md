---
title: "Study notes: The redundancy was ours"
kind: study-notes
generated_from: notebooks/suspension/s04_the_redundancy_was_ours.py
source_hash: 3e5e3452edf30c48
chapter: 1
section: "1.4"
---

:::figure study-notes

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

> **The question.** The two-leg corner has 22 equations for 21 unknowns. Which equation is the spare one, how does the solver know, and is the spare equation a fact about the suspension or about how we wrote it down?

> **By the end you can:**
>
> - say which null space of a Jacobian holds the free motions and which the spare rows, and count each from $m$, $n$ and the rank
> - say why a list of singular values can hide a redundancy, or show a zero that is not one
> - judge a rank decision by the gap around the tolerance
> - name the redundant rows with `diagnose`, and choose which one to drop
> - read `System.classify` and predict its verdict for a corner
> - recognise a toggle from $\sigma_{\min}$, the condition number and Newton's step count, and say why Newton slows there
>
> **Assumes:** M02 (Newton, multiple roots), M03 (condition number, least squares, the SVD and rank), M08 §1–2 (the corner as a square and as a redundant system).
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-902473d559" data-nb-payload="{&quot;id&quot;:&quot;pred-902473d559&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s04 §3&quot;}" markdown="1">

**Predict first.** Try first: the two-leg corner holds the upper arm with two ball joints instead of a hinge, and has one row more than unknowns. Solve it and the hinge corner at the same lower-arm angle (0.1 rad). Compared with the hinge corner's, its pose is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-902473d559" value="0"><span>the same, to the solvers&#x27; tolerance: the two models describe one motion</span></label>
  <label class="nb-option"><input type="radio" name="pred-902473d559" value="1"><span>visibly different: two ball joints let the arm move in a way a hinge does not</span></label>
  <label class="nb-option"><input type="radio" name="pred-902473d559" value="2"><span>slightly different: the extra row over-constrains the arm, and least squares splits the difference</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Two ball joints on a rigid arm allow exactly the rotation a hinge allows. The spare row restates the arm's rigidity, which the model already says once.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Pinning two points of a rigid body leaves only rotation about the line through them, which is what a hinge is. The motions coincide.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That would leave a residual floor. The least-squares residual reaches round-off, so every row holds exactly, and the poses match to the solvers' tolerance.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the same, to the solvers' tolerance: the two models describe one motion.** Two ball joints on a rigid arm allow exactly the rotation a hinge allows. The spare row restates the arm's rigidity, which the model already says once.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s03 §3&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s02 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §3&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The frame's rear pivot is 1 mm out, the arm's is not. Which direction of error raises the floor in proportion to the error?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q0" value="0"><span>Along the line between the two pivots, the arm&#x27;s axis</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q0" value="1"><span>Across the arm&#x27;s axis, because that bends the arm</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q0" value="2"><span>Any direction: every millimetre of misfit shows in the residual</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c0" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** A camber sweep has a 20° step between two frames, and every frame's residual is about 1e-15. The most likely cause is

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q1" value="0"><span>a real feature of the mechanism, such as a toggle</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q1" value="1"><span>round-off: the residual is at the floor, so the step is numerical noise</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q1" value="2"><span>the solve landed on the other assembly at that frame</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c1" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The compliant corner's KKT matrix has blocks $H$ and $B^{\mathsf T}$ over $B$ and $0$, with 21 unknowns and 20 constraint rows. Why not use Cholesky or conjugate gradients on it?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q2" value="0"><span>It is symmetric but indefinite, with one negative eigenvalue per constraint row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q2" value="1"><span>It is singular whenever a constraint is active</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1e1f035184-q2" value="2"><span>It is not symmetric</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1e1f035184-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

With $B$ of full row rank and $H$ positive on the null space of $B$, the inertia is 21 positive and 20 negative. Cholesky and CG need positive definiteness.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It is nonsingular when $B$ has full row rank and $H$ is positive on the null space of $B$. A redundant constraint, not an active one, makes it singular.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It is symmetric: the off-diagonal blocks are $B$ and $B^{\mathsf T}$. Symmetry is not the obstacle.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Along the line between the two pivots, the arm's axis.** The left null vector's weights are the axis direction: the floor is $|u^{\mathsf T} e|$, about 0.70 per unit error along the axis and nearly zero across it.

**2. the solve landed on the other assembly at that frame.** Both assemblies satisfy the rows to round-off. Seed each frame from the previous one and flag a frame that moves far from its seed (otkd: 0.25 rad or 0.05 m).

**3. It is symmetric but indefinite, with one negative eigenvalue per constraint row.** With $B$ of full row rank and $H$ positive on the null space of $B$, the inertia is 21 positive and 20 negative. Cholesky and CG need positive definiteness.

</details>

</div>

## 1. Three corners, counted

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a corner model (its moving bodies $\mathcal B$, its joints and one position actuator), find the number of unknowns $n$, the rows $\Phi : \mathbb{R}^n \times \mathbb{R}^p \times \mathbb{R} \to \mathbb{R}^m$, and the partition of the row indices into hard, driver, norm and spring rows.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{B}$ | $\{\mathrm{lca}, \mathrm{uca}, \mathrm{up}\}$ | the moving bodies: lower arm, upper arm, upright |
| $q$ | $\mathbb{R}^{n}$ | the unknowns: per body a position (m) and a unit quaternion (dimensionless) |
| $n$ | $\mathbb{N}$ | the number of unknowns, seven per moving body |
| $g$ | $\mathbb{R}^{p}$ | the data: geometry numbers, points in m, compliances in m/N |
| $\theta$ | $\mathbb{R}$ | the drive: the lower arm's angle about its hinge, rad |
| $\Phi$ | $\mathbb{R}^{n} \times \mathbb{R}^{p} \times \mathbb{R} \to \mathbb{R}^{m}$ | the rows $\Phi(q, g, \theta)$; each in m (translations, lengths), rad (the driver) or dimensionless (rotations, norms); a pose solves the model when $\Phi = 0$ |
| $m$ | $\mathbb{N}$ | the number of rows |
| $H, D, N, S$ | $\subseteq \{1, \dots, m\}$ | index sets of hard, driver, norm and spring rows; disjoint, with union $\{1, \dots, m\}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Each of the three corner models assigns seven coordinates per moving body in $\mathcal{B}$ to form the unknown pose vector $q \in \mathbb{R}^n$. Given the geometry data $g \in \mathbb{R}^p$ and the lower-arm drive angle $\theta \in \mathbb{R}$, the constraint map $\Phi(q, g, \theta)$ produces $m$ scalar residuals in mixed units, and an assembled pose satisfies $\Phi = 0$. Partitioning $\{1, \dots, m\}$ into the disjoint index sets $H$, $D$, $N$, and $S$ separates rigid joints, the actuator, quaternion norms, and compliant springs before any linear algebra is run.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q \in \mathbb{R}^n$ and $\mathcal{B}$</summary>

Each moving body in $\mathcal{B} = \{\mathrm{lca}, \mathrm{uca}, \mathrm{up}\}$ contributes three world-frame position coordinates (m) and a dimensionless four-component unit quaternion, giving $n = 3 \times 7 = 21$ unknowns for every corner. The ground is fixed and excluded from $\mathcal{B}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Data $g$ vs drive $\theta$</summary>

The parameter vector $g \in \mathbb{R}^p$ holds fixed corner geometry (hardpoints in m, site frames, and any bush compliances in m/N), whereas $\theta \in \mathbb{R}$ is the single kinematic input setting the lower arm's hinge angle in rad.

</details>

<details class="nb-fold" markdown="1">
<summary>Mixed row units of $\Phi$</summary>

Entries of $\Phi(q, g, \theta) \in \mathbb{R}^m$ carry each row's own physical unit: translations and lengths in metres, the driver in radians, and orientation and quaternion-norm rows dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Row groups $H, D, N, S$</summary>

The four sets form a disjoint partition of $\{1, \dots, m\}$ into hard joints ($H$), the driver ($D$), quaternion norms ($N$), and spring rows ($S$). Their counts show how many equations of each kind exist, not yet whether those rows are independent.

</details>

</details>

</details>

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

<!-- table:cards -->

| joint or body | group | rows | count |
|---|---|---|---|
| `lca-ground` | hard | tx ty tz rx ry | 5 |
| `uca-front` | hard | tx ty tz | 3 |
| `uca-rear` | hard | tx ty tz | 3 |
| `lca-up` | hard | tx ty tz | 3 |
| `uca-up` | hard | tx ty tz | 3 |
| `tie-rod` | hard | length | 1 |
| `lca-ground` | driver | rz | 1 |
| `lca` | norm | unit | 1 |
| `uca` | norm | unit | 1 |
| `up` | norm | unit | 1 |

<!-- table:cards -->

| corner | unknowns $n$ | rows | hard | driver | norm | spring |
|---|---|---|---|---|---|---|
| `double-wishbone` | 21 | 21 | 17 | 1 | 3 | 0 |
| `double-wishbone-two-leg` | 21 | 22 | 18 | 1 | 3 | 0 |
| `double-wishbone-ubj` | 21 | 21 | 14 | 1 | 3 | 3 |

Counting says the two-leg corner has one row more than unknowns, and nothing else: not which
row, nor whether the other 21 are independent. The bushed corner has as many rows as the hinge
corner, but three of them are springs. The two-leg corner's joints:

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/double-wishbone-two-leg/topology.yaml:23-30</summary>

```yaml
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

## 2. Singular values, and the two null spaces

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a corner, a set of its rows $R$ and the design pose $q_0$, let $J = \partial \Phi_R / \partial q\,(q_0) \in \mathbb{R}^{m \times n}$. Find its singular values, its numerical rank $r$ at a tolerance $\mathrm{rtol}$, bases of $\ker J$ and $\ker J^{\mathsf T}$, and the range of $\mathrm{rtol}$ over which $r$ does not change.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $R$ | $\subseteq \{1, \dots, \lvert\Phi\rvert\}$ | the rows kept: joint and norm rows $H \cup N \cup S$ (as `check` takes them), or the equation rows, all but deflecting springs (as `classify` takes them) |
| $m, n$ | $\mathbb{N}$ | $m = \lvert R \rvert$ rows kept; $n = 21$ unknowns |
| $q_0$ | $\mathbb{R}^{n}$ | the design pose: zero positions (m), identity quaternions |
| $J$ | $\mathbb{R}^{m \times n}$ | the Jacobian of the kept rows at $q_0$; entry $(i, k)$ in row $i$'s unit per unit of $q_k$ |
| $U, V$ | $O(m), \; O(n)$ | orthogonal matrices of left vectors $u_i \in \mathbb{R}^m$ (over rows) and right vectors $v_i \in \mathbb{R}^n$ (over unknowns) |
| $\sigma_i$ | $\mathbb{R}_{\ge 0}$ | the singular values, $i = 1, \dots, \min(m, n)$, descending; $J v_i = \sigma_i u_i$ |
| $\mathrm{rtol}$ | $(0, 1)$ | the relative rank tolerance, dimensionless; otkd uses $10^{-10}$ |
| $r$ | $\{0, \dots, \min(m, n)\}$ | the numerical rank: the number of $\sigma_i > \mathrm{rtol}\,\sigma_1$ |
| $\ker J$ | $\subseteq \mathbb{R}^{n}$ | right null space: motions $\delta q$ with $J\,\delta q = 0$ |
| $\ker J^{\mathsf T}$ | $\subseteq \mathbb{R}^{m}$ | left null space: row weights $u$ with $u^{\mathsf T} J = 0$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Selecting a row subset $R$ of $\Phi$ and linearising at the design pose $q_0$ yields the $m \times n$ Jacobian $J = \partial \Phi_R / \partial q\,(q_0)$, which maps small pose changes $\delta q \in \mathbb{R}^n$ to first-order residual changes $J\,\delta q \in \mathbb{R}^m$. Factorising $J = U \Sigma V^{\mathsf T}$ produces orthogonal bases $U \in O(m)$ over rows and $V \in O(n)$ over unknowns, linked by the descending singular values $\sigma_1 \ge \dots \ge \sigma_{\min(m, n)} \ge 0$ via $J v_i = \sigma_i u_i$. Comparing each $\sigma_i$ against $\mathrm{rtol}\,\sigma_1$ determines the numerical rank $r$ and separates active directions from the two null spaces $\ker J$ and $\ker J^{\mathsf T}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>Row subset $R$ (<code>check</code> vs <code>classify</code>)</summary>

The row count $m = \lvert R \rvert$ depends on which rows are selected: `check` keeps $H \cup N \cup S$ (excluding the driver $D$), whereas `classify` keeps all rows except deflecting springs (including $D$).

</details>

<details class="nb-fold" markdown="1">
<summary>Jacobian $J$ and mixed units</summary>

Each entry $J_{ik} = \partial \Phi_i / \partial q_k$ at $q_0$ carries row $i$'s unit divided by unknown $k$'s unit, so the singular values $\sigma_i$ inherit that mixed-unit scaling rather than a single physical unit.

</details>

<details class="nb-fold" markdown="1">
<summary>$U \in O(m)$ vs $V \in O(n)$</summary>

Both matrices are square and orthogonal ($U^{\mathsf T} U = I_m$, $V^{\mathsf T} V = I_n$), but they live in different spaces: columns $u_i$ of $U$ weight rows in $\mathbb{R}^m$, while columns $v_i$ of $V$ describe pose motions in $\mathbb{R}^n$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\ker J$ vs $\ker J^{\mathsf T}$</summary>

Do not swap the two null spaces. The right null space $\ker J \subseteq \mathbb{R}^n$ holds infinitesimal motions $\delta q$ with $J\,\delta q = 0$; the left null space $\ker J^{\mathsf T} \subseteq \mathbb{R}^m$ holds row weights $u$ with $u^{\mathsf T} J = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathrm{rtol}$ and numerical rank $r$</summary>

Because floating-point round-off turns exact zeros into tiny positive numbers, numerical rank counts singular values satisfying $\sigma_i > \mathrm{rtol}\,\sigma_1$. Scaling by $\sigma_1$ keeps $\mathrm{rtol} \in (0, 1)$ dimensionless; otkd defaults to $10^{-10}$.

</details>

</details>

</details>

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

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-c500183801" data-nb-payload="{&quot;id&quot;:&quot;pred-c500183801&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s04 §2&quot;}" markdown="1">

**Predict first.** `otkd check` ranks the two-leg corner's joint and norm rows, leaving the driver out: a $21 \times 21$ matrix of rank 20. Its SVD shows exactly one zero singular value. That zero belongs to

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-c500183801" value="0"><span>both a free motion and the spare row</span></label>
  <label class="nb-option"><input type="radio" name="pred-c500183801" value="1"><span>only the spare row: a zero singular value is a dependence among rows</span></label>
  <label class="nb-option"><input type="radio" name="pred-c500183801" value="2"><span>only the free motion: a zero singular value is a motion</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Square, rank 20: $n - r = 1$ right null vector, the wheel's travel, and $m - r = 1$ left null vector, the spare row. One zero carries both.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A zero $\sigma_i$ comes with both $u_i$ and $v_i$. For a square matrix of rank 20 the one zero has a left vector (the spare row) and a right one (a motion).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That forgets the left vector. Rank 20 with 21 rows leaves $m - r = 1$ combination of rows that says nothing, as well as the motion.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: both a free motion and the spare row.** Square, rank 20: $n - r = 1$ right null vector, the wheel's travel, and $m - r = 1$ left null vector, the spare row. One zero carries both.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-c500183801" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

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

<!-- table:cards -->

| corner | matrix | m x n | rank r | values listed | zeros shown | mobility n - r | redundancy m - r | smallest σ |
|---|---|---|---|---|---|---|---|---|
| double-wishbone | joint and norm rows (check) | 20 x 21 | 20 | 20 | 0 | 1 | 0 | 8.6e-02 |
| double-wishbone | equation rows (classify) | 21 x 21 | 21 | 21 | 0 | 0 | 0 | 8.6e-02 |
| double-wishbone-two-leg | joint and norm rows (check) | 21 x 21 | 20 | 21 | 1 | 1 | 1 | 5.5e-17 |
| double-wishbone-two-leg | equation rows (classify) | 22 x 21 | 21 | 21 | 0 | 0 | 1 | 8.7e-02 |
| double-wishbone-ubj | joint and norm rows (check) | 20 x 21 | 20 | 20 | 0 | 1 | 0 | 8.6e-02 |
| double-wishbone-ubj | equation rows (classify) | 18 x 21 | 18 | 18 | 0 | 3 | 0 | 1.2e-01 |

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="joint and norm rows (check) against singular value number"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">6</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">11</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">16</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">21</text><line x1="74" y1="239.0" x2="538" y2="239.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="243.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁷</text><line x1="74" y1="195.0" x2="538" y2="195.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="199.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹³</text><line x1="74" y1="151.0" x2="538" y2="151.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="155.0" text-anchor="end" font-size="13" class="text-ink">10⁻⁹</text><line x1="74" y1="107.0" x2="538" y2="107.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="111.0" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="62.9" x2="538" y2="62.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="66.9" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><polyline points="74.0,45.2 97.2,46.0 120.4,46.1 143.6,46.8 166.8,47.6 190.0,47.9 213.2,47.9 236.4,50.7 259.6,50.8 282.8,51.5 306.0,51.7 329.2,52.2 352.4,52.2 375.6,53.1 398.8,53.6 422.0,54.7 445.2,57.2 468.4,57.5 491.6,59.8 514.8,63.6" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">hinge</text><polyline points="74.0,45.1 97.2,45.8 120.4,45.9 143.6,46.5 166.8,47.4 190.0,47.5 213.2,47.8 236.4,50.2 259.6,50.4 282.8,51.5 306.0,51.8 329.2,51.9 352.4,52.8 375.6,53.5 398.8,56.0 422.0,57.0 445.2,58.7 468.4,59.4 491.6,60.6 514.8,63.5 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="152" y1="16" x2="174" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="180" y="20" font-size="13" class="text-ink">two-leg</text><polyline points="74.0,45.2 97.2,46.0 120.4,46.1 143.6,46.8 166.8,47.6 190.0,47.9 213.2,47.9 236.4,50.7 259.6,50.8 282.8,51.5 306.0,51.7 329.2,52.2 352.4,52.2 375.6,53.1 398.8,53.6 422.0,54.7 445.2,57.2 468.4,57.5 491.6,59.8 514.8,63.6" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="246" y1="16" x2="268" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="274" y="20" font-size="13" class="text-ink">bushed</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">singular value number</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">joint and norm rows (check)</text></svg>
</div>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="equation rows (classify) against singular value number"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">6</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">11</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">16</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">21</text><line x1="74" y1="223.5" x2="538" y2="223.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="227.5" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="113.1" x2="538" y2="113.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="117.1" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,46.0 97.2,53.3 120.4,54.3 143.6,61.8 166.8,66.1 190.0,69.9 213.2,72.5 236.4,92.4 259.6,100.8 282.8,108.5 306.0,109.3 329.2,112.4 352.4,116.2 375.6,118.1 398.8,124.9 422.0,129.7 445.2,140.7 468.4,168.4 491.6,190.5 514.8,199.2 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">hinge</text><polyline points="74.0,45.1 97.2,51.7 120.4,52.9 143.6,58.5 166.8,63.3 190.0,67.4 213.2,71.2 236.4,86.5 259.6,96.8 282.8,108.1 306.0,109.0 329.2,111.7 352.4,115.7 375.6,122.2 398.8,129.3 422.0,154.5 445.2,181.2 468.4,186.5 491.6,195.0 514.8,200.1 538.0,230.0" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="152" y1="16" x2="174" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="180" y="20" font-size="13" class="text-ink">two-leg</text><polyline points="74.0,54.2 97.2,60.1 120.4,64.9 143.6,70.8 166.8,72.7 190.0,85.0 213.2,90.4 236.4,94.8 259.6,108.3 282.8,109.0 306.0,114.1 329.2,114.3 352.4,122.3 375.6,123.3 398.8,126.5 422.0,131.3 445.2,141.2 468.4,216.0" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="246" y1="16" x2="268" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="274" y="20" font-size="13" class="text-ink">bushed</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">singular value number</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">equation rows (classify)</text></svg>
</div>

The dashed line is otkd's tolerance, $10^{-10}\sigma_1$. Every value is plotted, an exact zero
clipped to 1e-18; the hinge and bushed `check` matrices are the same matrix, so their points
coincide. Read the table across: the hinge's 20 x 21 joint and norm rows have rank
20, one free motion and no zero singular value at all. The two-leg's 22 equation
rows have one spare row and also no zero. Only the two-leg's square joint and norm matrix shows a
zero, and that zero is the travel and the spare row at once.

The hinge's free motion, split by body (norm of each body's seven entries of $v$): `lca` 0.47, `uca` 0.84, `up` 0.26.
Every body moves: it is the wheel's travel.

</details>

</div>

**Rank is a decision.** In floating point an exact zero computes as round-off, about
$10^{-17}$ here, so rank means "singular values above $\text{rtol}\cdot\sigma_1$". The
decision is trustworthy only if nothing changes when the tolerance moves: the
tolerance must sit in a **gap** between the last value kept, $\sigma_r$, and the first
discarded, $\sigma_{r+1}$. Move it and watch which verdicts survive.

:::figure nb-s04-svd

<!-- table:cards -->

| corner | matrix | rank at 1e-10 | rank at 1e-10 | tolerances giving the same rank |
|---|---|---|---|---|
| `double-wishbone` | joint and norm rows (check) | 20 | 20 | 0 to 2.1e-02 |
| `double-wishbone` | equation rows (classify) | 21 | 21 | 0 to 2.1e-02 |
| `double-wishbone-two-leg` | joint and norm rows (check) | 20 | 20 | 1.3e-17 to 2.1e-02 |
| `double-wishbone-two-leg` | equation rows (classify) | 21 | 21 | 0 to 2.1e-02 |
| `double-wishbone-ubj` | joint and norm rows (check) | 20 | 20 | 0 to 2.1e-02 |
| `double-wishbone-ubj` | equation rows (classify) | 18 | 18 | 0 to 3.4e-02 |

A rank changes only once the tolerance leaves its window. Most windows run from 0 (no value to
discard) up to $\sigma_r/\sigma_1$, between 2.1e-02 and 3.4e-02 here: any
tolerance below that agrees. The
two-leg's square joint and norm matrix has a real gap, about 15 decades between
$\sigma_{20}$ and $\sigma_{21}$, and otkd's 1e-10 sits in the middle of it. Above 3e-02
every verdict collapses: the tolerance is then discarding genuine stiffness of the linkage.

> **Watch out.** Counting the zeros in a list of singular values and calling that the redundancy.
>
> The book's three-row planar model shows a zero because it is $3 \times 2$ and its zero comes from $JJ^{\mathsf T}$; otkd's $22 \times 21$ two-leg matrix has a spare row and no zero, and its $21 \times 21$ joint and norm matrix has a zero that is the travel as much as the spare row. A list of $\min(m, n)$ values cannot show $m - r$ when $m > n$.
>
> **Check:** compute $m - r$ and $n - r$ from the rank, and read which rows or which motion from the left or right vectors beyond the rank.

<details class="nb-breaks" markdown="1">
<summary>When a rank read from singular values breaks</summary>

- **Assumes:** a clear gap between the last kept and the first discarded singular value, with the tolerance inside it
- **When it fails:** near a toggle, or with badly scaled rows, the values decay with no gap and the rank flips as the tolerance moves; a zero can also be forced by the shape alone
- **Check:** move the tolerance a few decades each way and see the rank stay put; report $m - r$ and $n - r$, never a count of zeros

</details>

## 3. Naming the spare row

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the two-leg corner's rows $\Phi(\cdot, \theta) : \mathbb{R}^{21} \to \mathbb{R}^{22}$ at $\theta = 0.1$ rad and their least-squares solution $q^\star$, let $J = \partial\Phi/\partial q\,(q^\star)$. Find a unit $u \in \ker J^{\mathsf T}$ and the rows it names; for each row $i$, the rank and condition number of $J_{(i)}$; and how $q^\star$ compares with the square solution $q_{\mathrm{sq}}$ and with the hinge corner's solution $q_{\mathrm{hinge}}$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\theta$ | $\mathbb{R}$ | the drive, 0.1 rad |
| $q^\star$ | $\mathbb{R}^{21}$ | least-squares solution: minimises $\tfrac12 \lVert \Phi(q, \theta) \rVert^2$ (m and dimensionless) |
| $J$ | $\mathbb{R}^{22 \times 21}$ | the Jacobian of all 22 rows at $q^\star$ |
| $j_i$ | $\mathbb{R}^{21}$ | row $i$ of $J$, as a column; $i \in \{1, \dots, 22\}$ |
| $u$ | $\mathbb{R}^{22}$ | a left null vector, $\lVert u \rVert = 1$, sign fixed so its largest entry is positive; weights, dimensionless |
| $I$ | $\subseteq \{1, \dots, 22\}$ | the rows named: $\lvert u_i \rvert > 10^{-10}$, the tolerance `diagnose` uses |
| $J_{(i)}$ | $\mathbb{R}^{21 \times 21}$ | $J$ with row $i$ deleted |
| $\kappa$ | $[1, \infty]$ | condition number $\sigma_1/\sigma_{r}$, dimensionless |
| $a$ | $\mathbb{R}^{3}$ | unit vector of the upper arm's axis, from `ucaf` to `ucar` |
| $q_{\mathrm{sq}}$ | $\mathbb{R}^{21}$ | Newton's solution with `uca-front.ty` dropped |
| $q_{\mathrm{hinge}}$ | $\mathbb{R}^{21}$ | Newton's solution of the hinge corner at the same $\theta$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

At drive $\theta = 0.1$ rad, solving the two-leg corner's 22 rows by least squares gives a pose $q^\star \in \mathbb{R}^{21}$ and the $22 \times 21$ Jacobian $J$ with rows $j_i^{\mathsf T}$. A unit left null vector $u \in \ker J^{\mathsf T}$ picks out the index set $I$ of rows with $\lvert u_i \rvert > 10^{-10}$, whose weights we read against the upper arm's axis $a$. Deleting a single row $i$ leaves a square $21 \times 21$ Jacobian $J_{(i)}$ with condition number $\kappa$, and solving the reduced square system by Newton gives $q_{\mathrm{sq}}$ to compare with $q^\star$ and with the hinge corner's pose $q_{\mathrm{hinge}}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q^\star$, $q<em>{\mathrm{sq}}$, and $q</em>{\mathrm{hinge}}$</summary>

All three are 21-coordinate poses at the same drive $\theta = 0.1$ rad, obtained by three routes: least squares on all 22 two-leg rows ($q^\star$), Newton on the 21 two-leg rows after dropping `uca-front.ty` ($q_{\mathrm{sq}}$), and Newton on the 21-row hinge corner ($q_{\mathrm{hinge}}$).

</details>

<details class="nb-fold" markdown="1">
<summary>Row vector $j_i$ vs matrix $J$</summary>

Each $j_i \in \mathbb{R}^{21}$ is row $i$ of $J \in \mathbb{R}^{22 \times 21}$ written as a column, so row $i$ is $j_i^{\mathsf T}$. The left-null equation $u^{\mathsf T} J = 0$ then reads $\sum_{i=1}^{22} u_i j_i^{\mathsf T} = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Sign of $u$ and named rows $I$</summary>

A unit left null vector is defined only up to an overall sign $\pm 1$; choosing its largest-magnitude entry to be positive fixes the plot. The support set $I = \{i : \lvert u_i \rvert > 10^{-10}\}$ uses `diagnose`'s cutoff to ignore round-off weights.

</details>

<details class="nb-fold" markdown="1">
<summary>$J_{(i)}$ and $\kappa$</summary>

Deleting row $i$ from $J$ produces the square $21 \times 21$ matrix $J_{(i)}$, with subscript $(i)$ marking the omitted row. Its dimensionless condition number $\kappa = \sigma_1 / \sigma_r$ uses the retained singular values (all 21 when $J_{(i)}$ has full rank) to measure sensitivity of the square step.

</details>

<details class="nb-fold" markdown="1">
<summary>Upper-arm axis $a$</summary>

The dimensionless unit vector $a \in \mathbb{R}^3$ points from front pivot `ucaf` to rear pivot `ucar` in world coordinates at the design geometry, giving the direction joining the upper arm's two spherical joints.

</details>

</details>

</details>

Solve the two-leg corner by least squares at a lower-arm angle of 0.1 rad and take the SVD of all
22 rows at the answer. The rank is 21, so there is 1
left null vector $u$. Its non-zero weights (above 1e-10, the tolerance `diagnose` uses to name rows):

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 184" role="img" aria-label="weight in the left null vector u by row"><line x1="303.0" y1="22" x2="303.0" y2="142" class="fig-grid" stroke-width="1.2"/><text x="94" y="38.0" text-anchor="end" font-size="12" class="text-ink">uca-front.ty</text><rect x="102.0" y="27.0" width="201.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="308.0" y="38.0" text-anchor="start" font-size="11" class="text-ink">-0.699</text><text x="94" y="62.0" text-anchor="end" font-size="12" class="text-ink">uca-front.tz</text><rect x="293.0" y="51.0" width="10.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="308.0" y="62.0" text-anchor="start" font-size="11" class="text-ink">-0.035</text><text x="94" y="86.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.ty</text><rect x="303.0" y="75.0" width="201.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="86.0" text-anchor="start" font-size="11" class="text-ink">0.699</text><text x="94" y="110.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.tz</text><rect x="303.0" y="99.0" width="10.1" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="318.0" y="110.0" text-anchor="start" font-size="11" class="text-ink">0.035</text><text x="94" y="134.0" text-anchor="end" font-size="12" class="text-ink">uca.unit</text><rect x="303.0" y="123.0" width="40.3" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="348.3" y="134.0" text-anchor="start" font-size="11" class="text-ink">0.14</text><text x="303.0" y="174" text-anchor="middle" font-size="13" class="text-ink">weight in the left null vector u</text></svg>
</div>

$\|u^{\mathsf T} J\|_\infty$ = 2.0e-16: a combination of five
rows that is zero, which you can check by hand. At the design pose the same vector comes back to
6e-16, so the dependence does not depend on the pose.

**Why these five.** Each ball joint pins one point of the upper arm, three rows each. Two pinned
points of a rigid body are a fixed distance apart, and the arm's unit-quaternion row `uca.unit`
already says the arm is rigid. So the component of the two pins *along the line joining them*
restates a length the model knows. That line is the arm's axis, from `ucaf` to `ucar`:
$a = (0.0000, -0.9988, -0.0499)$. The weights follow it: the `tz` to `ty` ratio
is 0.0500 and the axis's $z$ to $y$ ratio is
0.0500. Front and rear carry opposite signs because it is their *difference*
that measures the distance between the pins; each pin's `ty` and `tz` weights are in the ratio
of $a_y$ to $a_z$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-ba7ba4ad38" data-nb-payload="{&quot;id&quot;:&quot;pred-ba7ba4ad38&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s04 §3&quot;}" markdown="1">

**Predict first.** Any one of the five named rows can be dropped to make the system square, and the answer is the same. Drop `uca-front.tz` (weight about 0.035) instead of `uca-front.ty` (about 0.70). The condition number of the square system that remains is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-ba7ba4ad38" value="0"><span>about ten times larger</span></label>
  <label class="nb-option"><input type="radio" name="pred-ba7ba4ad38" value="1"><span>about the same: the same answer means the same conditioning</span></label>
  <label class="nb-option"><input type="radio" name="pred-ba7ba4ad38" value="2"><span>infinite: dropping tz removes a real constraint</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Dropping a row with a small weight leaves the strongly dependent rows behind, nearly, not exactly, dependent: the bound below forces a small $\sigma_{\min}$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The answer is the same in exact arithmetic, but the matrices differ. What remains after dropping `tz` still holds most of the dependence.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Every row in the support of $u$ is replaceable: dropping it gives rank 21. Only rows outside the support carry a constraint nothing else states.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: about ten times larger.** Dropping a row with a small weight leaves the strongly dependent rows behind, nearly, not exactly, dependent: the bound below forces a small $\sigma_{\min}$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-ba7ba4ad38" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

**Why.** Write $j_i^{\mathsf T}$ for row $i$ of $J$. Since $\sum_k u_k j_k^{\mathsf T} = 0$, deleting
row $i$ leaves $u'$ (that is, $u$ without entry $i$, of length $\sqrt{1 - u_i^2}$) with
$u'^{\mathsf T} J' = -u_i\, j_i^{\mathsf T}$. For the square $J'$ that gives

$$
\sigma_{\min}(J') \le \frac{|u_i|\,\|j_i\|}{\sqrt{1 - u_i^2}} .
$$

A row that hardly takes part in the dependence leaves the others almost dependent.

<!-- table:cards -->

| row dropped | weight $\lvert u_i \rvert$ | rank after | condition $\sigma_1/\sigma_{21}$ | $\sigma_{\min}$ after | bound |
|---|---|---|---|---|---|
| `uca-rear.ty` | 0.699 | 21 | 46.8 | 8.84e-02 | 1.55e+00 |
| `uca-front.ty` | 0.699 | 21 | 46.8 | 8.84e-02 | 1.56e+00 |
| `uca.unit` | 0.140 | 21 | 56.3 | 7.19e-02 | 2.83e-01 |
| `uca-rear.tz` | 0.035 | 21 | 473.2 | 8.67e-03 | 5.53e-02 |
| `uca-front.tz` | 0.035 | 21 | 470.8 | 8.71e-03 | 5.57e-02 |

Dropping either `tz` row multiplies the condition number by
10.1. Dropping any one of the other
17 rows instead leaves rank 20 in 17 of 17 cases: a real constraint removed, an under-determined model that otkd
refuses. "Which member is removed is arbitrary" (the comment in `study-square.yaml`) holds for
the answer, not for the conditioning: drop the row with the largest weight.

</details>

</div>

**Drop it, and compare.** `study-square.yaml` drops `uca-front.ty`; otkd then classifies the 21 remaining rows as square and solves them by Newton.

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/double-wishbone-two-leg/study-square.yaml:1-9</summary>

```yaml
analysis: kinematics

drivers:
  - actuator: lca-drive
    law: {kind: linear, from: -0.1, to: 0.1, steps: 81}

# The row the SVD names as dependent. Which member of a dependent set is removed is
# arbitrary; that the solution does not change is the point.
drop: [uca-front.ty]
```

</details>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-902473d559" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

At 0.1 rad, all 21 pose coordinates:

<!-- table:cards -->

| comparison | largest difference |
|---|---|
| two-leg, least squares on 22 rows, against two-leg, Newton with `uca-front.ty` dropped | 9.1e-16 |
| two-leg, least squares, against the hinge corner, Newton | 3.4e-12 |

The least-squares residual history is 1.0e-01, 4.7e-03, 1.2e-05, 1.8e-09, 3.7e-16, 3.7e-16, final
cost 1.1e-31: every row holds to round-off, so the spare row agrees with the rest.
(The cost is evidence that the rows are consistent, not that the answer is right; the
comparison is.) And the two-leg corner is the hinge corner to the solvers' tolerance: two pinned
points on a rigid arm allow exactly a hinge's rotation. **The redundancy was ours**: the
mechanism has none; the equations restate the arm's length once more than needed.

</details>

</div>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.svd.diagnose` — `solvers/otkd/src/open_textbook/otkd/solvers/svd.py:23`</summary>

`diagnose` is this section in one function: one SVD, one tolerance for the rank and for naming rows, and names rather than indices.

```python
def diagnose(system: System, q: np.ndarray, *, rows: list[int] | None = None, rtol: float = 1e-10) -> Diagnosis:
    """Rank, left null space and participating row names at `q`.

    `rtol` governs both decisions: singular values at or below `rtol * s[0]` are
    treated as zero when computing `rank`, and rows whose largest left-null
    coefficient exceeds `rtol` are named in `dependent_rows`.
    """
    rows = system.constrained if rows is None else rows
    jac = system.jacobian(q, rows)
    rank, null, s = left_null(jac, rtol=rtol)
    names = [system.problem.rows[i].name for i in rows]
    if null.shape[1]:
        weight = np.max(np.abs(null), axis=1)
        dependent = tuple(name for name, w in zip(names, weight) if w > rtol)
    else:
        dependent = ()
    condition = float(s[0] / s[rank - 1]) if rank else float("inf")
    return Diagnosis(
        singular_values=s,
        rank=rank,
        redundancy=len(rows) - rank,
        dependent_rows=dependent,
        null_space=null,
        condition=condition,
    )
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When naming the spare row from the left null vector breaks</summary>

- **Assumes:** the rows are consistent and the left null space is one-dimensional, so its vector is unique up to sign
- **When it fails:** with two spare rows any basis mixes the two dependences, so weights are not row by row; with an inconsistency the residual stalls and least squares averages rows that disagree
- **Check:** $u^{\mathsf T} J$ and the final residual at round-off; drop the largest-weight row and compare square Newton with least squares

</details>

## 4. Choosing the solve: `System.classify`

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a corner's rows $\Phi$, its compliances $c$ and the design pose $q_0$, find the class $\operatorname{classify} \in \{\text{square}, \text{redundant}, \text{under}, \text{equilibrium}\}$ from the deflecting springs $S_c$ and the rank $r$ of $J_E$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\mathbb{N}$ | the number of unknowns, 21 |
| $q_0$ | $\mathbb{R}^{n}$ | the design pose, where `classify` looks |
| $c$ | $\mathbb{R}_{\ge 0}^{\lvert S \rvert}$ | compliance of each spring row, m/N; the bushed corner's three are those of `uca-up` in $x, y, z$ |
| $S_c$ | $\subseteq S$ | deflecting springs: spring rows with $c_i > 0$ |
| $E$ | $\subseteq \{1, \dots, \lvert \Phi \rvert\}$ | the equation rows: every row not in $S_c$, the driver included |
| $J_E$ | $\mathbb{R}^{\lvert E \rvert \times n}$ | the Jacobian of the equation rows at $q_0$ |
| $r$ | $\{0, \dots, n\}$ | the rank of $J_E$ at $\mathrm{rtol} = 10^{-10}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

At the design pose $q_0$, `System.classify` first reads the compliance vector $c$ on the spring rows $S$ to find the deflecting springs $S_c = \{i \in S : c_i > 0\}$ and excludes them from the equation rows $E$. It then builds the Jacobian $J_E \in \mathbb{R}^{\lvert E \rvert \times n}$ of those equation rows (driver included) and computes its numerical rank $r$ at $\mathrm{rtol} = 10^{-10}$. Together, $S_c$, $\lvert E \rvert$, $r$, and $n$ assign the corner to one of four solver classes: `equilibrium`, `under`, `square`, or `redundant`.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>Compliance $c$ and deflecting springs $S_c$</summary>

Each compliance $c_i \ge 0$ is in m/N (deflection per unit force, the reciprocal of stiffness). Rows with $c_i > 0$ belong to $S_c$ and deflect under load; setting $c_i = 0$ removes a row from $S_c$ so it acts as a rigid equation again.

</details>

<details class="nb-fold" markdown="1">
<summary>Equation rows $E$ vs <code>check</code> rows</summary>

Whereas `otkd check` in §2 drops the driver $D$ and keeps all springs, `classify` drops only the deflecting springs $S_c$ and keeps the driver inside $E$, so $\lvert E \rvert = \lvert \Phi \rvert - \lvert S_c \rvert$.

</details>

<details class="nb-fold" markdown="1">
<summary>$J<em>E$ and rank $r$ at $q</em>0$</summary>

The Jacobian $J_E$ has shape $\lvert E \rvert \times n$ with $n = 21$, evaluated once at the design pose $q_0$; its rank $r \le \min(\lvert E \rvert, n)$ is computed at otkd's relative tolerance $\mathrm{rtol} = 10^{-10}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Single-pose scope at $q_0$</summary>

Because `classify` evaluates $J_E$ only at $q_0$, its verdict reflects the design pose alone and cannot detect a rank drop that arises elsewhere in a sweep.

</details>

</details>

</details>

M03 §6 showed this function on a toy matrix. It runs once, at the design pose $q_0$,
on the **equation rows**: every row except a spring that deflects. A spring with zero
compliance is a rigid row again. Then: any deflecting spring means `equilibrium`
(minimise the energy subject to the rest); otherwise rank below $n$ is `under` and
refused, rows equal to rank is `square` (Newton), and more rows than rank is
`redundant` (least squares, then `diagnose`).

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.system.System.classify` — `solvers/otkd/src/open_textbook/otkd/solvers/system.py:78`</summary>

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

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.system.rank_and_null` — `solvers/otkd/src/open_textbook/otkd/solvers/system.py:89`</summary>

```python
def rank_and_null(matrix: np.ndarray, rtol: float = 1e-10) -> tuple[int, np.ndarray, np.ndarray]:
    """Rank, an orthonormal basis of the right null space, and all singular values."""
    _, s, vt = np.linalg.svd(matrix, full_matrices=True)
    if s.size == 0:
        return 0, np.eye(matrix.shape[1]), s
    rank = int((s > rtol * s[0]).sum())
    return rank, vt[rank:].T, s
```

</details>

<!-- table:cards -->

| corner | deflecting springs | equation rows | rank | $n$ | `classify` | solver |
|---|---|---|---|---|---|---|
| `double-wishbone` | 0 | 21 | 21 | 21 | **square** | Newton |
| `double-wishbone-two-leg` | 0 | 22 | 21 | 21 | **redundant** | least squares, then diagnose |
| `double-wishbone-ubj` | 3 | 18 | 18 | 21 | **equilibrium** | minimise the energy subject to the rigid rows |

**What the bush changes.** The bushed corner's 21 rows are the hinge corner's 21 rows: the two
Jacobians at $q_0$ differ by exactly 0. A bush changes no equation, only the role of three of
them (`compliance.uca-up.tx` 1e-06 m/N, `compliance.uca-up.ty` 1e-06 m/N, `compliance.uca-up.tz` 1e-06 m/N). Taken out of the equation rows, they leave 18 rows of rank 18, three short of
$n$: by the rank test alone the corner is under-determined, with three free motions, the bush's
translations. `classify` asks about springs *before* it asks about rank, because those motions
are closed by the energy, not by an equation. Turn the switch: with zero compliance the springs
are rigid rows again and the verdict is the hinge corner's.

`classify` looks once, at $q_0$. Nothing in it can see a pose elsewhere in the sweep where the
square system loses rank. That is the next section.

<details class="nb-breaks" markdown="1">
<summary>When `System.classify` breaks</summary>

- **Assumes:** the rank at the design pose is the rank everywhere the sweep goes
- **When it fails:** a toggle inside the travel makes the square system singular there, and `classify`, which looks once at $q_0$, cannot see it
- **Check:** track $\sigma_{\min}/\sigma_1$, or Newton's step count, across the sweep

</details>

## 5. A toggle: where a singular value falls to zero

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the hinge corner's square rows $\Phi(\cdot, \theta) : \mathbb{R}^{21} \to \mathbb{R}^{21}$, let $\theta^*$ be the largest drive for which $\Phi(q, \theta) = 0$ has a solution reached continuously from $q_0$. For $\delta = \theta^* - \theta \in [10^{-9}, 10^{-1}]$ rad, find $\sigma_{\min}$ and $\kappa$ of $J$ at the solution $q(\theta)$, and the residual history of Newton started from $q(\theta^* - 0.05)$; and at $\theta^*$, the singular vectors of $\sigma_{\min}$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\theta, \theta^*$ | $\mathbb{R}$ | the drive and its largest feasible value, rad |
| $\delta$ | $(0, \infty)$ | distance to the fold, $\theta^* - \theta$, rad |
| $q(\theta)$ | $\mathbb{R}^{21}$ | the solution followed continuously from $q_0$ |
| $J$ | $\mathbb{R}^{21 \times 21}$ | $\partial \Phi / \partial q$ at $q(\theta)$, all 21 rows including the driver |
| $\sigma_1, \sigma_{\min}$ | $\mathbb{R}_{\ge 0}$ | the largest and smallest singular values of $J$ |
| $\kappa$ | $[1, \infty]$ | condition number $\sigma_1 / \sigma_{\min}$, dimensionless |
| $s$ | $\mathbb{R}$ | arc length along the solution curve $(q(s), \theta(s))$, mixed units |
| $c$ | $\mathbb{R}$ | a constant of the curve near the fold |
| $q_k$ | $\mathbb{R}^{21}$ | Newton's iterate at step $k \in \mathbb{N}$ |
| $\lVert \Phi(q_k) \rVert_\infty$ | $\mathbb{R}_{\ge 0}$ | the residual Newton reports, in row units |
| $u, v$ | $\mathbb{R}^{21}$ | left and right singular vectors of $\sigma_{\min}$ at $\theta^*$ |
| $\epsilon$ | $\mathbb{R}$ | machine epsilon, about 2.2e-16 |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

As the drive $\theta$ approaches the fold limit $\theta^*$ from below with gap $\delta = \theta^* - \theta > 0$, following the continuous solution branch $q(\theta)$ (parametrised along the curve by arc length $s$, with local curve constant $c$) gives a $21 \times 21$ Jacobian $J$ whose extreme singular values $\sigma_1, \sigma_{\min}$ set $\kappa = \sigma_1 / \sigma_{\min}$ and limit pose accuracy relative to $\epsilon$. Starting Newton from $q(\theta^* - 0.05)$ generates iterates $q_k$ tracked by the max-norm residual $\lVert \Phi(q_k) \rVert_\infty$, while at $\theta^*$ itself the singular vectors $u, v$ of $\sigma_{\min}$ reveal the critical row dependence and free motion.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\theta^*$ and $\delta = \theta^* - \theta$</summary>

Here $\theta^*$ (rad) is the largest drive angle reached continuously from $q_0$ on this assembly branch; past $\theta^*$ no nearby solution exists. The positive distance $\delta \in [10^{-9}, 10^{-1}]$ rad measures how close $\theta$ sits below that fold.

</details>

<details class="nb-fold" markdown="1">
<summary>$J$, $\sigma<em>1$, $\sigma</em>{\min}$, and $\kappa$</summary>

With the driver included, the hinge corner's Jacobian $J = \partial \Phi / \partial q$ at $q(\theta)$ is square ($21 \times 21$) with singular values $\sigma_1 \ge \dots \ge \sigma_{21} = \sigma_{\min} \ge 0$. The dimensionless ratio $\kappa = \sigma_1 / \sigma_{\min} \in [1, \infty]$ grows without bound as $\sigma_{\min} \to 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Arc length $s$ and curve constant $c$</summary>

Near $\theta^*$, parametrising the solution locus $(q(s), \theta(s))$ by arc length $s$ stays smooth where the curve turns back in $\theta$, and $c$ is a local geometry constant of that turn. Because $q$ and $\theta$ carry mixed units, $s$ has mixed units too.

</details>

<details class="nb-fold" markdown="1">
<summary>Iterates $q<em>k$, $\lVert \Phi(q</em>k) \rVert_\infty$, and $\epsilon$</summary>

Every Newton run starts from the same pose $q(\theta^* - 0.05)$ and tracks the largest absolute row entry $\lVert \Phi(q_k) \rVert_\infty$ across all 21 rows (in their own units); machine epsilon $\epsilon \approx 2.2 \times 10^{-16}$ sets the round-off scale against which $\kappa \epsilon$ bounds pose accuracy.

</details>

<details class="nb-fold" markdown="1">
<summary>Singular vectors $u, v$ at $\theta^*$</summary>

At the fold, $u \in \mathbb{R}^{21}$ (left) and $v \in \mathbb{R}^{21}$ (right) are the unit singular vectors paired with $\sigma_{\min}$: as in §2, $v$ describes an infinitesimal pose motion and $u$ weights the 21 rows, driver included.

</details>

</details>

</details>

Drive the hinge corner's lower arm well past its travel (the study sweeps ±0.1 rad). Stepping
the angle by 0.05 rad and starting each Newton solve from the last pose, otkd's Newton
converges at 1.20 rad and fails at 1.25 rad. Somewhere between lies the largest
angle $\theta^*$ at which the corner can be assembled at all. Call the distance to it
$\delta = \theta^* - \theta$. At $\theta^*$ the square $21 \times 21$ Jacobian is singular:
the solution curve turns back, and the driver row, which sets the angle, stops being
independent of the joints.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-f97b2898a0" data-nb-payload="{&quot;id&quot;:&quot;pred-f97b2898a0&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s04 §5&quot;}" markdown="1">

**Predict first.** As $\delta \to 0$, the smallest singular value of the square Jacobian falls like

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-f97b2898a0" value="0"><span>delta</span></label>
  <label class="nb-option"><input type="radio" name="pred-f97b2898a0" value="1"><span>delta squared</span></label>
  <label class="nb-option"><input type="radio" name="pred-f97b2898a0" value="2"><span>the square root of delta</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It is linear in the distance $s$ along the solution curve, not in $\delta$. At a fold the angle changes only to second order in $s$: $\delta \approx c s^2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would make $\sigma_{\min}$ vanish faster than $\delta$. It tracks the distance along the curve, which shrinks more slowly than $\delta$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$\delta \approx c s^2$ at the turning point and $\sigma_{\min}$ is linear in $s$, so $\sigma_{\min} \propto \sqrt\delta$: slope 1/2 on log–log axes.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the square root of delta.** $\delta \approx c s^2$ at the turning point and $\sigma_{\min}$ is linear in $s$, so $\sigma_{\min} \propto \sqrt\delta$: slope 1/2 on log–log axes.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-f97b2898a0" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="value against δ = θ* − θ (rad)"><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁹</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁷</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁵</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻³</text><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="237.3" x2="538" y2="237.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="241.3" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="189.9" x2="538" y2="189.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="193.9" text-anchor="end" font-size="13" class="text-ink">10⁻³</text><line x1="74" y1="142.5" x2="538" y2="142.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="146.5" text-anchor="end" font-size="13" class="text-ink">10⁰</text><line x1="74" y1="95.1" x2="538" y2="95.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="99.1" text-anchor="end" font-size="13" class="text-ink">10³</text><line x1="74" y1="47.7" x2="538" y2="47.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="51.7" text-anchor="end" font-size="13" class="text-ink">10⁶</text><polyline points="74.0,167.5 103.0,171.8 132.0,175.8 161.0,179.7 190.0,183.6 219.0,187.5 248.0,191.4 277.0,195.3 306.0,199.3 335.0,203.2 364.0,207.2 393.0,211.1 422.0,215.1 451.0,219.0 480.0,223.0 509.0,226.9 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">smallest singular value</text><polyline points="74.0,108.1 103.0,103.9 132.0,100.1 161.0,96.3 190.0,92.4 219.0,88.5 248.0,84.6 277.0,80.7 306.0,76.7 335.0,72.8 364.0,68.8 393.0,64.9 422.0,60.9 451.0,57.0 480.0,53.0 509.0,49.1 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="296" y1="16" x2="318" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="324" y="20" font-size="13" class="text-ink">condition number</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">δ = θ* − θ (rad)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">value</text></svg>
</div>

$\theta^* = 1.2375939765$ rad, about 70.9°, found by the secant
method on $\sigma_{\min}^2(\theta)$, which is nearly linear in $\theta$ for exactly this reason.
The fitted slope of $\log\sigma_{\min}$ against $\log\delta$ is **0.499**; the
condition number rises with slope $-1/2$, from 150 at $\delta$ = 1e-1 to
1.5e+06 at $\delta$ = 1e-9.

**Why one half.** Along the solution curve $q(s)$, parametrised by arc length, the rows
$\Phi(q(s), \theta(s)) = 0$ hold identically. At the fold $\theta$ is at a maximum, so
$\theta^* - \theta \approx c\,s^2$, while $\sigma_{\min}(J(q(s)))$, a smooth function crossing
zero, is linear in $s$. Eliminate $s$: $\sigma_{\min} \propto \sqrt\delta$, and
$\kappa = \sigma_1/\sigma_{\min} \propto \delta^{-1/2}$. M03 §3's bound then says a round-off
residual buys a pose accurate only to about $\kappa\epsilon$: about
3e-10 at $\delta$ = 1e-9.

</details>

</div>

**Newton on the way in.** Each solve starts from the pose at $\theta^* - 0.05$, as a
sweep frame would, and runs otkd's own `newton`. Move $\delta$ towards the fold.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="max |Φ| against Newton step"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">5.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">8.25</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">11</text><line x1="74" y1="238.2" x2="538" y2="238.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="242.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁴</text><line x1="74" y1="192.6" x2="538" y2="192.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="196.6" text-anchor="end" font-size="13" class="text-ink">10⁻¹¹</text><line x1="74" y1="147.0" x2="538" y2="147.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="151.0" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="101.4" x2="538" y2="101.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="105.4" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="55.8" x2="538" y2="55.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="59.8" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,45.1 116.2,49.7 158.4,57.6 200.5,80.8 242.7,121.0 284.9,214.7" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">1e-1</text><polyline points="74.0,45.1 116.2,49.7 158.4,52.6 200.5,53.9 242.7,55.8 284.9,65.7 327.1,84.0 369.3,101.8 411.5,114.2 453.6,131.8 495.8,164.9 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="144" y1="16" x2="166" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="172" y="20" font-size="13" class="text-ink">1e-6</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">Newton step</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">max |Φ|</text></svg>
</div>

At $\delta$ = 1e-6.0: **11 steps** (against 5 at 1e-1),
$\sigma_{\min}$ = 8.12e-05, condition number 4.61e+04.
Residual ratios step to step: 0.50, 0.65, 0.82, 0.74, 0.23, 0.06, 0.07, 0.15, 0.07, 0.01, 0.00.
No step has a residual between 10δ and 1e-4 at this distance.
At $\delta$ = 1e-9 that median is 0.24.

This is M02 §4's multiple root in 21 dimensions. Near the fold the root is nearly double, the
residual behaves like the square of the pose error, and Newton removes only half the error per
step: a residual ratio near 1/4, while the residual is still large next to $\delta$. The quadratic finish returns only once the error is smaller than
the distance to the other branch, which shrinks like $\sqrt\delta$. So the slow phase lengthens
as the fold nears: 5 steps at 1e-1, 15 at 1e-9.

**What is singular at the fold.** At $\theta^*$, Newton's residual is 9.2e-13 and
$\sigma_{\min}$ = 2.5e-08 against $\sigma_1$ = 3.74.

- *The right vector, a motion the rows allow.* Split by body: `lca` 1.1e-08, `uca` 6.4e-07, `up` 1.0e+00. Only the upright moves.
  Rates at which its points move along it: `lbj` 3.7e-08, `ubj` 2.4e-07, `tro` 1.3e-01, `wc` 6.6e-02. The two ball joints stay put and the
  tie-rod end moves: the upright spins about the line through its ball joints, the steering
  axis. That spin is the freedom the tie rod controls, and here the tie rod has lost its grip:
  the cosine between the tie rod and the velocity of its outer end is -8.0e-07, so a small
  spin does not change the tie rod's length to first order.
- *The left vector, a dependence among the rows.* It has weight above 1e-10 on 21 of the
  21 rows; the driver row's weight is 0.14. Yet the rows are consistent: Newton reached
  9e-13. A dense left vector is not by itself a conflict; the residual decides.
- *Past the fold.* At $\theta^* + 10^{-3}$ otkd's Newton, capped at 20 steps, raises: "Newton did not converge in 20 steps: |r|inf = 8.496e-04, worst row up.unit". No pose
  satisfies the rows; the residual stalls at a floor, the signature of an inconsistent system.

None of this shows at $q_0$, where `classify` looked: the condition number there is
47.3. The fold sits about 71° from it, far outside the
study's ±0.1 rad, which is why the corner is safe to sweep. A study that drove further would
see Newton's step count climb first.

> **Watch out.** Reading a converged Newton solve near a toggle as an accurate pose.
>
> The residual reaches round-off at every $\delta$ here, but the pose is only as good as $\kappa\epsilon$, and $\kappa$ grows like $\delta^{-1/2}$. A residual of 1e-16 at $\kappa$ = 1e6 is a pose good to about ten digits, not sixteen.
>
> **Check:** report $\sigma_{\min}/\sigma_1$ with every frame, and treat a climbing Newton step count as a warning that a fold is near.

<details class="nb-breaks" markdown="1">
<summary>When Newton near a toggle breaks</summary>

- **Assumes:** the Jacobian is nonsingular at the root
- **When it fails:** at a fold the root is double: convergence goes linear, $\kappa$ grows like $\delta^{-1/2}$, and past the fold Newton stalls at a residual floor and raises
- **Check:** a residual ratio near 1/4 per step in the slow phase, and $\sigma_{\min}$ halving for every factor of four in $\delta$

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.05574631160177481,&quot;tolerance&quot;:0.0005}" markdown="1">

**Practice A (steps partly filled).** Bound $\sigma_{\min}$ of the square system left when `uca-front.tz` is dropped. Its weight is $|u_i|$ = 0.0350 and its row has $\|j_i\|$ = 1.5935. The bound is $|u_i|\,\|j_i\| / \sqrt{1 - u_i^2} = \;?$ Enter it.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$0.0350 \times 1.5935 / \sqrt{1 - 0.0350^2} = 0.0557$. The measured $\sigma_{\min}$ after the drop is 0.0087, 6.4 times below the bound, and 9.8 times below the hinge corner's smallest value, 0.0857. The bound is loose; the small weight is what it captures.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:8.077035577589248,&quot;tolerance&quot;:0.2}" markdown="1">

**Practice B (with a hint).** At $\delta$ = 1e-4 the hinge corner's smallest singular value is 8.077e-04. Predict it at $\delta$ = 1e-8. Enter $\sigma_{\min} \times 10^6$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

8.077e-04 / 100 = 8.077e-06, so enter 8.08. otkd measures 8.121e-06 at $\delta$ = 1e-8.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

$\sigma_{\min} \propto \sqrt\delta$ near a fold.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

$\delta$ falls by $10^4$, so $\sigma_{\min}$ falls by $\sqrt{10^4} = 100$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:20.0,&quot;tolerance&quot;:0.5}" markdown="1">

**Practice C (on your own).** On the fold itself the root is exactly double. From a pose error of 1e-3, how many Newton steps until the error is below 1e-9?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

At a double root each step halves the error (M02 §4), so $n$ steps give a factor $2^n$. $2^n \ge 10^6$ needs $n \ge \log_2 10^6 \approx 19.9$: **20 steps**, against about three for a simple root from the same start.

</details>

</div>

## Mixed practice

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s04 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s04 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s04 §4&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Which method, and why? A sweep's Newton step count climbs from 4 to 15 near the end of the travel, and in the middle steps the residual falls by about 4 each time.

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q0" value="0"><span>Tighten the tolerance: the solver is short of precision</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q0" value="1"><span>Switch to least squares: the model has become redundant</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q0" value="2"><span>Keep Newton, and watch the smallest singular value: a fold is near</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It converges, just slowly. Precision is not the limit; the conditioning is (M03 §3), and no residual tolerance beats $\kappa\epsilon$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The rows are still consistent and square. The slowdown is a near-singular Jacobian at one pose, not a spare row; least squares has the same singularity.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A residual ratio of 1/4 is a double root (M02 §4). Track $\sigma_{\min}$ against the drive; past the fold there is no assembly at all.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Which method, and why? A model has 24 rows, 21 unknowns and rank 21, and least squares reaches a residual of 1e-16.

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q1" value="0"><span>Run Newton on all 24 rows</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q1" value="1"><span>Accept the answer: a zero residual proves it</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q1" value="2"><span>Diagnose: read the left null space, drop the largest-weight rows, rerun Newton</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Newton needs a square Jacobian; $24 \times 21$ has no inverse. That is why otkd calls least squares for this class (M03 §5).

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Zero cost says the rows agree, not that they are the rows you meant. Three rows are spare; know which before trusting the model.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$m - r = 3$ spare rows, named by the SVD (M03 §6, this notebook §3). The square Newton answer matching least squares is the evidence.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Which method, and why? Three joint rows become springs; the remaining rigid rows have rank $n - 3$, and the corner carries a load.

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q2" value="0"><span>Minimise the energy subject to the rigid rows</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q2" value="1"><span>Least squares on all rows, springs included</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1fc5402611-q2" value="2"><span>Refuse it: rank below n is under-determined</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1fc5402611-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The springs' energy closes the three free motions: a constrained minimisation, whose Newton matrix is the KKT saddle point (M04, M08 §3).

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That treats a spring as an equation to satisfy, which makes it rigid: the answer is the unloaded hinge corner, not the loaded bushed one.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Only if nothing else closes the motions. Here the energy does, which is why `classify` tests for springs before rank.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Keep Newton, and watch the smallest singular value: a fold is near.** A residual ratio of 1/4 is a double root (M02 §4). Track $\sigma_{\min}$ against the drive; past the fold there is no assembly at all.

**2. Diagnose: read the left null space, drop the largest-weight rows, rerun Newton.** $m - r = 3$ spare rows, named by the SVD (M03 §6, this notebook §3). The square Newton answer matching least squares is the evidence.

**3. Minimise the energy subject to the rigid rows.** The springs' energy closes the three free motions: a constrained minimisation, whose Newton matrix is the KKT saddle point (M04, M08 §3).

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s04 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s04 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s04 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s04 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s04 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s04 §5&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A $22 \times 21$ Jacobian has rank 21. How many singular values does it have, and how many of them are zero?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q0" value="0"><span>21, and none is zero</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q0" value="1"><span>22, and one is zero: the spare row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q0" value="2"><span>21, and one is zero: the spare row</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\min(22, 21) = 21$ values, and rank 21 leaves none at zero. The redundancy $m - r = 1$ is a column of $U$ beyond the rank, not a singular value.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

An $m \times n$ matrix has $\min(m, n)$ singular values. The spare row is real, but it lives in the left null space, $m - r = 1$, not in the list of $\sigma$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

With 21 values and rank 21 every one is above the tolerance. A zero in the list means $r < \min(m, n)$, which is not this matrix.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The two-leg corner's left null vector weights `uca-front.ty` about 0.70 and `uca-front.tz` about 0.035. Drop one of them to make the system square. Which leaves the better-conditioned system?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q1" value="0"><span>Either: the answer is the same, so the conditioning is the same</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q1" value="1"><span>uca-front.ty, the larger weight</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q1" value="2"><span>uca-front.tz, the smaller weight, because it matters less</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The solution is the same in exact arithmetic; the matrices are not. What remains after a drop still contains the rest of the dependence.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Deleting row $i$ leaves $u' = u$ without entry $i$, with $u'^{\mathsf T} J' = -u_i\,j_i^{\mathsf T}$. A large $|u_i|$ keeps that bound loose; a small one forces a small singular value.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Small weight means the row hardly takes part in the dependence, so deleting it leaves the strongly dependent rows behind: $\sigma_{\min} \le |u_i|\,\|j_i\| / \sqrt{1 - u_i^2}$ is small.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The bushed corner has 18 rigid rows of rank 18 and 21 unknowns. Why does `System.classify` not call it under-determined?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q2" value="0"><span>A bush removes three unknowns, so n drops to 18</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q2" value="1"><span>It checks for springs first: the energy closes the three free motions</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q2" value="2"><span>The rank test counts the spring rows as constraints</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The unknowns are the same 21 pose coordinates. A bush changes three rows from equations into springs; it does not change $q$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

`if self.springs: return "equilibrium"` runs before any rank. The three bush translations are fixed by minimising the energy, not by equations.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

`classify` ranks only `constrained` rows, which leave the springs out; that rank is 18. The springs are tested before the rank, not inside it.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** Drive a square mechanism towards a fold, where the drive angle reaches its limit. With $\delta$ the distance to the fold, the smallest singular value of $J$ falls like

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q3" value="0"><span>delta</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q3" value="1"><span>delta squared</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q3" value="2"><span>the square root of delta</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The singular value is linear in the distance $s$ along the solution curve, and $\delta \propto s^2$ at a fold. So it is linear in $s$, not in $\delta$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would need the solution curve to be flatter still. Near a fold $\delta$ grows like the square of the distance along the curve, not the fourth power.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$\delta \approx c s^2$ at a fold and $\sigma_{\min} \propto s$, so $\sigma_{\min} \propto \sqrt\delta$ and $\kappa \propto \delta^{-1/2}$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** The two-leg corner and the hinge corner, solved at the same drive, agree to about $3 \times 10^{-12}$ in every pose coordinate. What does that say about the spare row?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q4" value="0"><span>It is a real over-constraint, which least squares averages away</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q4" value="1"><span>The two agree only because the drive angle is small</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q4" value="2"><span>It is in the equations, not in the mechanism: both models describe one motion</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

An over-constraint that disagreed would leave a residual floor; this one reaches round-off, and the poses match the hinge model's.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The redundancy is structural: two pins on one rigid arm restate its length at every pose. The left null vector is the same at the design pose and at 0.1 rad.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Two ball joints on a rigid arm allow exactly the hinge's rotation. The extra row restates the arm's rigidity, which the unit quaternion already says.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** At the toggle the left singular vector of the smallest $\sigma$ has weight on every row, yet Newton reaches round-off there. What follows?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q5" value="0"><span>A dense left null vector does not by itself mean the rows conflict</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q5" value="1"><span>The spare row is the one with the largest weight</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3134e202cf-q5" value="2"><span>The rows conflict, so the round-off residual is a coincidence</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3134e202cf-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Consistency is decided by the residual. At a fold the rows are consistent and merely dependent to first order; the density reflects coordinates, not conflict.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

There is no spare row: at the fold the square system loses a rank only at that pose. Dropping a row would make it under-determined everywhere else.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A conflict leaves a residual floor that no pose removes. Newton reached round-off, so a pose satisfies every row.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. 21, and none is zero.** $\min(22, 21) = 21$ values, and rank 21 leaves none at zero. The redundancy $m - r = 1$ is a column of $U$ beyond the rank, not a singular value.

**2. uca-front.ty, the larger weight.** Deleting row $i$ leaves $u' = u$ without entry $i$, with $u'^{\mathsf T} J' = -u_i\,j_i^{\mathsf T}$. A large $|u_i|$ keeps that bound loose; a small one forces a small singular value.

**3. It checks for springs first: the energy closes the three free motions.** `if self.springs: return "equilibrium"` runs before any rank. The three bush translations are fixed by minimising the energy, not by equations.

**4. the square root of delta.** $\delta \approx c s^2$ at a fold and $\sigma_{\min} \propto s$, so $\sigma_{\min} \propto \sqrt\delta$ and $\kappa \propto \delta^{-1/2}$.

**5. It is in the equations, not in the mechanism: both models describe one motion.** Two ball joints on a rigid arm allow exactly the hinge's rotation. The extra row restates the arm's rigidity, which the unit quaternion already says.

**6. A dense left null vector does not by itself mean the rows conflict.** Consistency is decided by the residual. At a fold the rows are consistent and merely dependent to first order; the density reflects coordinates, not conflict.

</details>

</div>

> **Keep these:**
>
> 1. Right null space: motions the rows allow, dimension $n - r$. Left null space: dependences among rows, dimension $m - r$.
> 2. A list of $\min(m, n)$ singular values shows $\min(m, n) - r$ zeros, which can hide a redundancy or show a mobility. Count from the rank.
> 3. A rank is a decision with a tolerance; trust it when the tolerance sits in a wide gap.
> 4. The left null vector names the spare rows; drop the one with the largest weight, and compare the square Newton answer with least squares.
> 5. The two-leg corner's spare row was ours: it restates the arm's rigidity, and the pose is the hinge corner's.
> 6. `classify` looks once, at $q_0$. A toggle elsewhere shows as $\sigma_{\min} \propto \sqrt\delta$, linear Newton, and a pose good only to $\kappa\epsilon$.

## Your connection

Think of a model of your own with more equations than it needs, or a sweep that slowed near the end of its range. Which null space would have told you, and what would you have dropped?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** 0.0557 (measured $\sigma_{\min}$ 0.0087).

**Practice B.** 8.08, against the measured 8.12.

**Practice C.** 20 steps.

**Mixed practice.** keep Newton and watch the fold; diagnose and drop; minimise the energy subject to the rigid rows.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§2 Singular values, and the two null spaces**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): the SVD, the subspaces it reveals, rank, and low-rank approximation (lectures 4–5).

**§3 Naming the spare row**

- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): `diagnose`, and the two-leg corner's rows and dependent set (`docs/problem-mapping.md` §6 and §8).

**§4 Choosing the solve**

- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): `System.classify` and the solver each class calls (`docs/problem-mapping.md` §4.1).

**§5 A toggle**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): Newton's method for nonlinear equations, and the nonsingular Jacobian its quadratic convergence needs (ch. 11).
- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): conditioning and the bound from relative residual to relative error (lecture 12).

</details>

---

*Compiled from `notebooks/suspension/s04_the_redundancy_was_ours.py` — run locally with `cd notebooks && uv run marimo edit suspension/s04_the_redundancy_was_ours.py` for live Python scratch cells.*

**Back to the book:** [1.4 The redundancy was ours](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
