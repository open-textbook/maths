---
title: "Study notes: Mass and dampers"
kind: study-notes
generated_from: notebooks/suspension/s07_mass_and_dampers.py
source_hash: 74f4c9de32033f18
chapter: 1
section: "1.6"
---

:::figure study-notes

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

> **The question.** Released from its design pose, the quarter car swings for ever. How does otkd integrate a linkage with mass so that it stays a linkage, how do you know the integration is right, and what would a damper change?

> **By the end you can:**
>
> - write a mechanism as $M\ddot q = f - \Phi_q^{\mathsf T}\lambda$, $\Phi(q) = 0$, and check that a multiplier is a force
> - reduce the index to the acceleration level, solve the saddle-point system, and say why the reduced system drifts
> - measure the order of RK4's energy error on the real model, and say why projection keeps the constraint at round-off
> - say what an energy test cannot detect, with otkd's unrotated inertia tensor as the example
> - predict a damped quarter car's modes, overshoot and settling, and say why §1.6 leaves the damper out
>
> **Assumes:** M01 (order), M05 (modes), M06 (time stepping and stability), M08 §3–§4 (the KKT saddle point; the moving corner).
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-7e37ae3581" data-nb-payload="{&quot;id&quot;:&quot;pred-7e37ae3581&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s07 §3&quot;}" markdown="1">

**Predict first.** Try first: otkd integrates the quarter car with classical RK4, order 4, and projects onto the constraints after every step. On M08's linear two-mass sketch, halving the step divided RK4's energy error by about 32. On the quarter car itself, halving the step divides the energy drift over the first 0.2 s by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-7e37ae3581" value="0"><span>2, because the projection sets the order</span></label>
  <label class="nb-option"><input type="radio" name="pred-7e37ae3581" value="1"><span>16, the method&#x27;s own order</span></label>
  <label class="nb-option"><input type="radio" name="pred-7e37ae3581" value="2"><span>32, as on the linear sketch</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The projection moves the state by about the local error, $O(h^5)$ a step, so it leaves RK4's order alone.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Order 4: the local error has a part across the energy surface, so the energy carries the method's order. The run without projection shows the same, so the projection is not the cause.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The linear sketch is special: there RK4's energy error is amplitude loss alone, $(h\omega)^6/72$ a step, which sums to order 5. A nonlinear linkage turns the step's phase error into energy error too.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 16, the method's own order.** Order 4: the local error has a part across the energy surface, so the energy carries the method's order. The run without projection shows the same, so the projection is not the cause.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s06 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s05 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s03 §2&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A compliant model is solved with no load at a ladder of stiffnesses, and every rung matches the rigid answer exactly. What does that show?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q0" value="0"><span>Nothing: with no load every deflection is zero at any stiffness</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q0" value="1"><span>That the bush is stiff enough to ignore</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q0" value="2"><span>That the compliant model reduces to the rigid one, as it should</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Stationarity gives $g = 0$ when $F = 0$, so the ladder is flat. A limit test needs a load, and a deflection you can see.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Stiffness was never tested: no force passed through the bush. Under load the same bush may move the camber by a tenth of a degree.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

With no load the spring force is zero and so is every deflection, at any stiffness. The test passes vacuously; it would pass for a wrong spring too.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** otkd's `branch_changed` flag compares each frame's solution with

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q1" value="0"><span>the design pose</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q1" value="1"><span>its seed, the previous frame, against 0.25 rad and 0.05 m per body</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q1" value="2"><span>the closed-form construction in analytic.py</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It compares with the frame's seed, which is the previous frame. Every body is far from the design pose at the end of the travel, with no branch change.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Any body that turned more than 0.25 rad or moved more than 0.05 m since the seed raises the flag. It is recorded, never raised as an error.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That comparison is the agreement panel, a separate check. The flag only looks at how far the pose moved in one step.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** otkd's `least_squares` passes no Jacobian to SciPy. What does that cost on the 21-unknown corner?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q2" value="0"><span>It cannot converge below the finite-difference error</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q2" value="1"><span>About 21 extra residual calls per Jacobian, and a Jacobian good to about 8 digits</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b4d0cad7da-q2" value="2"><span>Nothing: SciPy derives the Jacobian symbolically</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b4d0cad7da-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

An approximate Jacobian slows the iteration but does not move the answer: the residual is still evaluated exactly, and it reaches round-off.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Forward differences cost $n$ calls and have error near $\sqrt{\epsilon}$. Here the solve made 116 residual calls for 5 counted evaluations, and still reached round-off.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

SciPy never differentiates symbolically. With no `jac` it uses forward differences: one residual call per unknown for every Jacobian.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Nothing: with no load every deflection is zero at any stiffness.** Stationarity gives $g = 0$ when $F = 0$, so the ladder is flat. A limit test needs a load, and a deflection you can see.

**2. its seed, the previous frame, against 0.25 rad and 0.05 m per body.** Any body that turned more than 0.25 rad or moved more than 0.05 m since the seed raises the flag. It is recorded, never raised as an error.

**3. About 21 extra residual calls per Jacobian, and a Jacobian good to about 8 digits.** Forward differences cost $n$ calls and have error near $\sqrt{\epsilon}$. Here the solve made 116 residual calls for 5 counted evaluations, and still reached round-off.

</details>

</div>

## 1. A linkage with mass

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the moving bodies $\mathcal B$, the constraint map $\Phi$, the mass matrix $M$, the forces $f$ and the design pose $q_0$, find $q : [0, t_f] \to \mathbb R^n$ and $\lambda : [0, t_f] \to \mathbb R^m$ such that $M(q)\ddot q + C(q, \dot q) = f(q, \dot q) - \Phi_q(q)^{\mathsf T}\lambda$ and $\Phi(q) = 0$ for every $t \in [0, t_f]$, with $q(0) = q_0$ and $\dot q(0) = 0$. The data are $\mathcal B, \Phi, M, f, q_0$; the unknowns are $q$ and $\lambda$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal B$ | $\{\text{chassis}, \text{lca}, \text{uca}, \text{up}\}$ | the moving bodies; the ground is fixed |
| $b$ | $\mathcal B$ | one body |
| $n$ | $\mathbb N$ | number of pose coordinates, seven per body |
| $m$ | $\mathbb N$ | number of constraint rows: joint rows, the road contact, one quaternion norm per body |
| $t,\ t_f$ | $[0, t_f] \subset \mathbb R$ | time and the end of the run (s); the committed run has $t_f$ = 3 s |
| $q(t)$ | $\mathbb R^{n}$ | the poses: per body a position (m) and a unit quaternion (dimensionless) |
| $\dot q,\ \ddot q$ | $\mathbb R^{n}$ | their first and second time derivatives (per s, per s²) |
| $q_0$ | $\mathbb R^{n}$ | the design pose: positions zero, quaternions the identity |
| $\Phi$ | $\mathbb R^{n} \to \mathbb R^{m}$ | the constraint map (m for a length row, dimensionless for an angle or norm row) |
| $\Phi_q(q)$ | $\mathbb R^{m \times n}$ | its Jacobian |
| $M(q)$ | $\mathbb R^{n \times n}$ | the mass matrix, symmetric (kg, kg m²) |
| $C(q, \dot q)$ | $\mathbb R^{n}$ | the velocity-product term a pose-dependent $M$ brings (generalised force: N, N m) |
| $f(q, \dot q)$ | $\mathbb R^{n}$ | gravity and the coil spring, as a generalised force (N, N m) |
| $c$ | $\mathbb R_{>0}$ | the coil's compliance, 10⁻⁵ m/N; the coil row is a force, not a constraint |
| $\lambda(t)$ | $\mathbb R^{m}$ | the multipliers: each row's reaction (N for a length row) |
| $s(t),\ \theta_c(t)$ | $\mathbb R$ | wheel travel relative to the chassis (mm, positive in bump) and camber (degrees, otkd's sign) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Each moving body in $\mathcal B$ contributes seven coordinates to $q(t) \in \mathbb R^n$, and the constraint map $\Phi : \mathbb R^n \to \mathbb R^m$ restricts $q(t)$ to the poses the joints, road contact and unit-quaternion norms allow. The applied forces $f(q, \dot q)$ (gravity and the compliant coil of compliance $c$) and the constraint reactions $-\Phi_q(q)^{\mathsf T}\lambda(t)$ drive $M(q)\ddot q + C(q, \dot q)$ over $t \in [0, t_f]$ from rest at $q_0$. Because $q$ mixes metres with dimensionless quaternion entries and $\Phi$ mixes lengths with dimensionless rows, every product $\Phi_q^{\mathsf T}\lambda$ pairs each multiplier's units with its row's units to give generalised forces in N and N m; from $q(t)$, the kinematic readouts $s(t)$ (mm) and $\theta_c(t)$ (degrees) report the wheel motion.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q(t)$ and $q_0$ — mixed-unit pose vector</summary>

Each body $b \in \mathcal B$ occupies a seven-entry slice: three translational coordinates in m followed by four dimensionless unit-quaternion components. At $q_0$ every translation is zero and every quaternion is the identity $(1, 0, 0, 0)$, so the mechanism starts in its design pose with $\Phi(q_0) = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$M(q)$ and $C(q, \dot q)$ — configuration-dependent inertia</summary>

Because a body's orientation changes with $q$, its rotational block in $M(q)$ depends on the pose. Differentiating $M(q)\dot q$ in time produces both $M(q)\ddot q$ and the velocity-product vector $C(q, \dot q)$, which is quadratic in $\dot q$ and vanishes at rest ($\dot q = 0$).

</details>

<details class="nb-fold" markdown="1">
<summary>$\Phi$, $\Phi_q$ and $\lambda$ — constraints versus spring rows</summary>

The $m$ rows of $\Phi$ hold only the hard joint constraints, the road contact and the quaternion norms; the coil spring is excluded from $\Phi$ and enters $f$ through its compliance $c$. Each multiplier $\lambda_i$ has units of energy per unit of row $\Phi_i$ (N for a length row in m, N m for a dimensionless angle or norm row), so $\Phi_q^{\mathsf T}\lambda$ always lands in generalised-force units.

</details>

<details class="nb-fold" markdown="1">
<summary>$c$ — compliance, not stiffness</summary>

Compliance is the reciprocal of spring rate, measured in m/N rather than N/m. A compliance of $10^{-5}\text{ m/N}$ corresponds to a coil stiffness of $1/c = 10^5\text{ N/m}$ (100 kN/m).

</details>

<details class="nb-fold" markdown="1">
<summary>$s(t)$ and $\theta_c(t)$ — sign conventions</summary>

Wheel travel $s(t)$ is measured in mm relative to the chassis, positive into bump (the wheel moving up towards the body). Camber $\theta_c(t)$ uses otkd's sign convention, positive when the top of the wheel leans inboard.

</details>

</details>

</details>

Start with what the book draws. otkd releases the quarter car from its design pose,
at rest, with only gravity acting: the coil carries no load at that pose, so the chassis
falls, the coil compresses, and the wheel travels from 0 to 212.8 mm into
bump and back, once every 0.625 s (1.60 Hz). Camber goes from 0 to
-9.53° (otkd's sign, and the book's: positive with the top of the wheel outboard).
There is no damper, so it repeats for the whole 3 s.

**The unknowns and the rows.** otkd gives each of the 4
moving bodies a pose of seven numbers (a position and a unit quaternion), so $q$ has
$n = 28$ entries. The joints give 23 hard rows (the contact
with the road is one of them) and the quaternions 4 norm rows:
$m = 27$ constraints $\Phi(q) = 0$. The coil is
a **spring** row: a force, not a constraint. So the mechanism has
$n - m = 1$ freedom (otkd's check:
mobility 1, redundancy 0), the heave of the
chassis with everything else following it.

**The equations.** Lagrange's equations with multipliers: each constraint row $i$
exerts a force along its own gradient, with an unknown size $\lambda_i$,

$$
M(q)\,\ddot q + C(q, \dot q) = f(q, \dot q) - \Phi_q(q)^{\mathsf T}\lambda,
\qquad \Phi(q) = 0 .
$$

$M$ is the mass matrix, $C$ the velocity-product term a configuration-dependent $M$
brings, $f$ gravity and the coil, and $\Phi_q^{\mathsf T}\lambda$ the forces that keep
the arms, the joints and the tyre on their rows. Differential equations for $q$,
algebraic ones for the pose: a **differential–algebraic equation**. Move the slider
through the committed run.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="travel (mm) against t (s)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.25</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-12.8</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">46.8</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">106</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">166</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">226</text><line x1="120.4" y1="34" x2="120.4" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,230.9 74.8,230.7 75.5,230.4 76.3,229.9 77.1,229.1 77.9,228.2 78.6,227.0 79.4,225.7 80.2,224.1 81.0,222.3 81.7,220.3 82.5,218.2 83.3,215.8 84.1,213.3 84.8,210.5 85.6,207.6 86.4,204.6 87.1,201.4 87.9,198.0 88.7,194.4 89.5,190.8 90.2,187.0 91.0,183.1 91.8,179.0 92.6,174.9 93.3,170.6 94.1,166.3 94.9,161.9 95.7,157.4 96.4,152.8 97.2,148.3 98.0,143.6 98.7,139.0 99.5,134.3 100.3,129.7 101.1,125.0 101.8,120.4 102.6,115.8 103.4,111.2 104.2,106.8 104.9,102.3 105.7,98.0 106.5,93.8 107.3,89.6 108.0,85.6 108.8,81.7 109.6,78.0 110.3,74.4 111.1,71.0 111.9,67.7 112.7,64.7 113.4,61.8 114.2,59.1 115.0,56.7 115.8,54.4 116.5,52.4 117.3,50.6 118.1,49.1 118.9,47.8 119.6,46.8 120.4,46.0 121.2,45.5 121.9,45.2 122.7,45.2 123.5,45.4 124.3,45.9 125.0,46.7 125.8,47.7 126.6,48.9 127.4,50.4 128.1,52.2 128.9,54.1 129.7,56.3 130.5,58.8 131.2,61.4 132.0,64.3 132.8,67.3 133.5,70.5 134.3,73.9 135.1,77.5 135.9,81.2 136.6,85.1 137.4,89.1 138.2,93.2 139.0,97.4 139.7,101.7 140.5,106.2 141.3,110.6 142.1,115.2 142.8,119.8 143.6,124.4 144.4,129.0 145.1,133.7 145.9,138.4 146.7,143.0 147.5,147.6 148.2,152.2 149.0,156.8 149.8,161.3 150.6,165.7 151.3,170.0 152.1,174.3 152.9,178.5 153.7,182.5 154.4,186.5 155.2,190.3 156.0,194.0 156.7,197.5 157.5,200.9 158.3,204.2 159.1,207.2 159.8,210.2 160.6,212.9 161.4,215.5 162.2,217.9 162.9,220.0 163.7,222.0 164.5,223.9 165.3,225.5 166.0,226.9 166.8,228.0 167.6,229.0 168.3,229.8 169.1,230.4 169.9,230.7 170.7,230.9 171.4,230.8 172.2,230.5 173.0,230.0 173.8,229.3 174.5,228.3 175.3,227.2 176.1,225.9 176.9,224.3 177.6,222.6 178.4,220.6 179.2,218.5 179.9,216.1 180.7,213.6 181.5,210.9 182.3,208.0 183.0,205.0 183.8,201.8 184.6,198.4 185.4,194.9 186.1,191.3 186.9,187.5 187.7,183.6 188.5,179.6 189.2,175.4 190.0,171.2 190.8,166.9 191.5,162.5 192.3,158.0 193.1,153.5 193.9,148.9 194.6,144.3 195.4,139.6 196.2,135.0 197.0,130.3 197.7,125.6 198.5,121.0 199.3,116.4 200.1,111.9 200.8,107.4 201.6,102.9 202.4,98.6 203.1,94.3 203.9,90.2 204.7,86.1 205.5,82.2 206.2,78.5 207.0,74.9 207.8,71.4 208.6,68.1 209.3,65.1 210.1,62.2 210.9,59.5 211.7,57.0 212.4,54.7 213.2,52.7 214.0,50.9 214.7,49.3 215.5,48.0 216.3,46.9 217.1,46.1 217.8,45.5 218.6,45.2 219.4,45.2 220.2,45.4 220.9,45.8 221.7,46.5 222.5,47.5 223.3,48.7 224.0,50.2 224.8,51.9 225.6,53.9 226.3,56.0 227.1,58.4 227.9,61.0 228.7,63.9 229.4,66.9 230.2,70.1 231.0,73.5 231.8,77.0 232.5,80.7 233.3,84.6 234.1,88.5 234.9,92.6 235.6,96.9 236.4,101.2 237.2,105.6 237.9,110.0 238.7,114.6 239.5,119.2 240.3,123.8 241.0,128.4 241.8,133.1 242.6,137.7 243.4,142.4 244.1,147.0 244.9,151.6 245.7,156.2 246.5,160.7 247.2,165.1 248.0,169.5 248.8,173.7 249.5,177.9 250.3,182.0 251.1,185.9 251.9,189.8 252.6,193.5 253.4,197.0 254.2,200.5 255.0,203.7 255.7,206.8 256.5,209.8 257.3,212.5 258.1,215.1 258.8,217.5 259.6,219.8 260.4,221.8 261.1,223.6 261.9,225.3 262.7,226.7 263.5,227.9 264.2,228.9 265.0,229.7 265.8,230.3 266.6,230.7 267.3,230.8 268.1,230.8 268.9,230.5 269.7,230.1 270.4,229.4 271.2,228.5 272.0,227.4 272.7,226.0 273.5,224.5 274.3,222.8 275.1,220.9 275.8,218.8 276.6,216.5 277.4,214.0 278.2,211.3 278.9,208.4 279.7,205.4 280.5,202.2 281.3,198.9 282.0,195.4 282.8,191.8 283.6,188.0 284.3,184.1 285.1,180.1 285.9,176.0 286.7,171.8 287.4,167.5 288.2,163.1 289.0,158.6 289.8,154.1 290.5,149.5 291.3,144.9 292.1,140.2 292.9,135.6 293.6,130.9 294.4,126.3 295.2,121.6 295.9,117.0 296.7,112.5 297.5,108.0 298.3,103.5 299.0,99.2 299.8,94.9 300.6,90.7 301.4,86.7 302.1,82.7 302.9,79.0 303.7,75.3 304.5,71.9 305.2,68.6 306.0,65.5 306.8,62.5 307.5,59.8 308.3,57.3 309.1,55.0 309.9,52.9 310.6,51.1 311.4,49.5 312.2,48.1 313.0,47.0 313.7,46.2 314.5,45.6 315.3,45.2 316.1,45.1 316.8,45.3 317.6,45.7 318.4,46.4 319.1,47.4 319.9,48.6 320.7,50.0 321.5,51.7 322.2,53.6 323.0,55.7 323.8,58.1 324.6,60.7 325.3,63.5 326.1,66.5 326.9,69.6 327.7,73.0 328.4,76.5 329.2,80.2 330.0,84.0 330.7,88.0 331.5,92.1 332.3,96.3 333.1,100.6 333.8,105.0 334.6,109.4 335.4,114.0 336.2,118.5 336.9,123.2 337.7,127.8 338.5,132.5 339.3,137.1 340.0,141.8 340.8,146.4 341.6,151.0 342.3,155.6 343.1,160.1 343.9,164.5 344.7,168.9 345.4,173.2 346.2,177.4 347.0,181.4 347.8,185.4 348.5,189.3 349.3,193.0 350.1,196.6 350.9,200.0 351.6,203.3 352.4,206.4 353.2,209.4 353.9,212.2 354.7,214.8 355.5,217.2 356.3,219.5 357.0,221.5 357.8,223.4 358.6,225.0 359.4,226.5 360.1,227.7 360.9,228.8 361.7,229.6 362.5,230.2 363.2,230.6 364.0,230.8 364.8,230.8 365.5,230.6 366.3,230.1 367.1,229.5 367.9,228.6 368.6,227.5 369.4,226.2 370.2,224.7 371.0,223.0 371.7,221.1 372.5,219.1 373.3,216.8 374.1,214.3 374.8,211.7 375.6,208.8 376.4,205.8 377.1,202.7 377.9,199.4 378.7,195.9 379.5,192.3 380.2,188.5 381.0,184.6 381.8,180.6 382.6,176.5 383.3,172.3 384.1,168.0 384.9,163.7 385.7,159.2 386.4,154.7 387.2,150.1 388.0,145.5 388.7,140.9 389.5,136.2 390.3,131.5 391.1,126.9 391.8,122.2 392.6,117.6 393.4,113.1 394.2,108.6 394.9,104.1 395.7,99.7 396.5,95.4 397.3,91.3 398.0,87.2 398.8,83.3 399.6,79.5 400.3,75.8 401.1,72.3 401.9,69.0 402.7,65.9 403.4,62.9 404.2,60.2 405.0,57.6 405.8,55.3 406.5,53.2 407.3,51.3 408.1,49.7 408.9,48.3 409.6,47.2 410.4,46.3 411.2,45.6 411.9,45.3 412.7,45.1 413.5,45.3 414.3,45.7 415.0,46.3 415.8,47.2 416.6,48.4 417.4,49.8 418.1,51.4 418.9,53.3 419.7,55.4 420.5,57.8 421.2,60.3 422.0,63.1 422.8,66.0 423.5,69.2 424.3,72.5 425.1,76.0 425.9,79.7 426.6,83.5 427.4,87.5 428.2,91.5 429.0,95.7 429.7,100.0 430.5,104.4 431.3,108.8 432.1,113.3 432.8,117.9 433.6,122.5 434.4,127.2 435.1,131.8 435.9,136.5 436.7,141.2 437.5,145.8 438.2,150.4 439.0,155.0 439.8,159.5 440.6,163.9 441.3,168.3 442.1,172.6 442.9,176.8 443.7,180.9 444.4,184.9 445.2,188.8 446.0,192.5 446.7,196.1 447.5,199.6 448.3,202.9 449.1,206.0 449.8,209.0 450.6,211.8 451.4,214.5 452.2,216.9 452.9,219.2 453.7,221.3 454.5,223.2 455.3,224.8 456.0,226.3 456.8,227.6 457.6,228.7 458.3,229.5 459.1,230.2 459.9,230.6 460.7,230.8 461.4,230.8 462.2,230.6 463.0,230.2 463.8,229.6 464.5,228.7 465.3,227.7 466.1,226.4 466.9,224.9 467.6,223.3 468.4,221.4 469.2,219.3 469.9,217.1 470.7,214.6 471.5,212.0 472.3,209.2 473.0,206.2 473.8,203.1 474.6,199.8 475.4,196.4 476.1,192.8 476.9,189.0 477.7,185.2 478.5,181.2 479.2,177.1 480.0,172.9 480.8,168.6 481.5,164.2 482.3,159.8 483.1,155.3 483.9,150.7 484.6,146.1 485.4,141.5 486.2,136.8 487.0,132.2 487.7,127.5 488.5,122.9 489.3,118.3 490.1,113.7 490.8,109.2 491.6,104.7 492.4,100.3 493.1,96.0 493.9,91.8 494.7,87.7 495.5,83.8 496.2,80.0 497.0,76.3 497.8,72.8 498.6,69.4 499.3,66.3 500.1,63.3 500.9,60.5 501.7,57.9 502.4,55.6 503.2,53.5 504.0,51.6 504.7,49.9 505.5,48.5 506.3,47.3 507.1,46.4 507.8,45.7 508.6,45.3 509.4,45.1 510.2,45.2 510.9,45.6 511.7,46.2 512.5,47.1 513.3,48.2 514.0,49.6 514.8,51.2 515.6,53.1 516.3,55.1 517.1,57.4 517.9,60.0 518.7,62.7 519.4,65.6 520.2,68.8 521.0,72.1 521.8,75.6 522.5,79.2 523.3,83.0 524.1,86.9 524.9,91.0 525.6,95.1 526.4,99.4 527.2,103.8 527.9,108.2 528.7,112.7 529.5,117.3 530.3,121.9 531.0,126.6 531.8,131.2 532.6,135.9 533.4,140.5 534.1,145.2 534.9,149.8 535.7,154.4 536.5,158.9 537.2,163.3 538.0,167.7" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">t (s)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">travel (mm)</text></svg>
</div>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="camber (°) against t (s)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.25</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-10.1</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-7.43</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-4.76</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">-2.1</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.572</text><line x1="120.4" y1="34" x2="120.4" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,45.1 74.8,45.2 75.5,45.4 76.3,45.7 77.1,46.1 77.9,46.6 78.6,47.2 79.4,47.9 80.2,48.8 81.0,49.8 81.7,50.9 82.5,52.1 83.3,53.5 84.1,55.0 84.8,56.6 85.6,58.3 86.4,60.2 87.1,62.2 87.9,64.4 88.7,66.7 89.5,69.1 90.2,71.7 91.0,74.4 91.8,77.3 92.6,80.3 93.3,83.5 94.1,86.8 94.9,90.2 95.7,93.9 96.4,97.6 97.2,101.5 98.0,105.6 98.7,109.8 99.5,114.1 100.3,118.5 101.1,123.1 101.8,127.8 102.6,132.6 103.4,137.5 104.2,142.5 104.9,147.6 105.7,152.7 106.5,157.9 107.3,163.1 108.0,168.3 108.8,173.5 109.6,178.6 110.3,183.6 111.1,188.6 111.9,193.4 112.7,198.1 113.4,202.6 114.2,206.9 115.0,210.9 115.8,214.6 116.5,218.0 117.3,221.1 118.1,223.7 118.9,226.0 119.6,227.9 120.4,229.3 121.2,230.3 121.9,230.8 122.7,230.8 123.5,230.4 124.3,229.5 125.0,228.1 125.8,226.3 126.6,224.1 127.4,221.4 128.1,218.4 128.9,215.1 129.7,211.4 130.5,207.4 131.2,203.2 132.0,198.7 132.8,194.1 133.5,189.3 134.3,184.3 135.1,179.3 135.9,174.2 136.6,169.0 137.4,163.8 138.2,158.6 139.0,153.4 139.7,148.3 140.5,143.2 141.3,138.2 142.1,133.3 142.8,128.5 143.6,123.8 144.4,119.2 145.1,114.7 145.9,110.3 146.7,106.1 147.5,102.1 148.2,98.1 149.0,94.3 149.8,90.7 150.6,87.2 151.3,83.9 152.1,80.7 152.9,77.7 153.7,74.8 154.4,72.0 155.2,69.4 156.0,67.0 156.7,64.7 157.5,62.5 158.3,60.5 159.1,58.6 159.8,56.8 160.6,55.2 161.4,53.7 162.2,52.3 162.9,51.1 163.7,49.9 164.5,48.9 165.3,48.1 166.0,47.3 166.8,46.6 167.6,46.1 168.3,45.7 169.1,45.4 169.9,45.2 170.7,45.1 171.4,45.2 172.2,45.3 173.0,45.6 173.8,46.0 174.5,46.5 175.3,47.1 176.1,47.8 176.9,48.7 177.6,49.7 178.4,50.7 179.2,52.0 179.9,53.3 180.7,54.8 181.5,56.4 182.3,58.1 183.0,60.0 183.8,61.9 184.6,64.1 185.4,66.4 186.1,68.8 186.9,71.3 187.7,74.0 188.5,76.9 189.2,79.9 190.0,83.0 190.8,86.3 191.5,89.8 192.3,93.4 193.1,97.1 193.9,101.0 194.6,105.0 195.4,109.2 196.2,113.5 197.0,117.9 197.7,122.5 198.5,127.2 199.3,132.0 200.1,136.9 200.8,141.9 201.6,146.9 202.4,152.0 203.1,157.2 203.9,162.4 204.7,167.6 205.5,172.8 206.2,177.9 207.0,183.0 207.8,188.0 208.6,192.8 209.3,197.5 210.1,202.0 210.9,206.3 211.7,210.4 212.4,214.1 213.2,217.6 214.0,220.7 214.7,223.4 215.5,225.7 216.3,227.7 217.1,229.1 217.8,230.2 218.6,230.7 219.4,230.8 220.2,230.5 220.9,229.6 221.7,228.3 222.5,226.6 223.3,224.4 224.0,221.8 224.8,218.9 225.6,215.5 226.3,211.9 227.1,208.0 227.9,203.8 228.7,199.3 229.4,194.7 230.2,189.9 231.0,185.0 231.8,180.0 232.5,174.8 233.3,169.7 234.1,164.5 234.9,159.3 235.6,154.1 236.4,149.0 237.2,143.9 237.9,138.9 238.7,133.9 239.5,129.1 240.3,124.4 241.0,119.8 241.8,115.3 242.6,110.9 243.4,106.7 244.1,102.6 244.9,98.6 245.7,94.8 246.5,91.2 247.2,87.7 248.0,84.3 248.8,81.1 249.5,78.1 250.3,75.2 251.1,72.4 251.9,69.8 252.6,67.3 253.4,65.0 254.2,62.8 255.0,60.7 255.7,58.8 256.5,57.0 257.3,55.4 258.1,53.9 258.8,52.5 259.6,51.2 260.4,50.1 261.1,49.1 261.9,48.2 262.7,47.4 263.5,46.7 264.2,46.2 265.0,45.7 265.8,45.4 266.6,45.2 267.3,45.1 268.1,45.2 268.9,45.3 269.7,45.6 270.4,45.9 271.2,46.4 272.0,47.0 272.7,47.7 273.5,48.6 274.3,49.5 275.1,50.6 275.8,51.8 276.6,53.1 277.4,54.6 278.2,56.1 278.9,57.9 279.7,59.7 280.5,61.7 281.3,63.8 282.0,66.0 282.8,68.4 283.6,71.0 284.3,73.7 285.1,76.5 285.9,79.5 286.7,82.6 287.4,85.9 288.2,89.3 289.0,92.9 289.8,96.6 290.5,100.5 291.3,104.5 292.1,108.6 292.9,112.9 293.6,117.3 294.4,121.9 295.2,126.6 295.9,131.3 296.7,136.2 297.5,141.2 298.3,146.2 299.0,151.4 299.8,156.5 300.6,161.7 301.4,166.9 302.1,172.1 302.9,177.2 303.7,182.3 304.5,187.3 305.2,192.2 306.0,196.9 306.8,201.4 307.5,205.7 308.3,209.8 309.1,213.6 309.9,217.1 310.6,220.3 311.4,223.1 312.2,225.5 313.0,227.4 313.7,229.0 314.5,230.1 315.3,230.7 316.1,230.9 316.8,230.5 317.6,229.8 318.4,228.5 319.1,226.8 319.9,224.7 320.7,222.2 321.5,219.3 322.2,216.0 323.0,212.4 323.8,208.5 324.6,204.3 325.3,199.9 326.1,195.3 326.9,190.6 327.7,185.7 328.4,180.6 329.2,175.5 330.0,170.4 330.7,165.2 331.5,160.0 332.3,154.8 333.1,149.7 333.8,144.6 334.6,139.5 335.4,134.6 336.2,129.8 336.9,125.0 337.7,120.4 338.5,115.9 339.3,111.5 340.0,107.2 340.8,103.1 341.6,99.2 342.3,95.3 343.1,91.7 343.9,88.1 344.7,84.8 345.4,81.5 346.2,78.5 347.0,75.5 347.8,72.8 348.5,70.1 349.3,67.6 350.1,65.3 350.9,63.1 351.6,61.0 352.4,59.1 353.2,57.3 353.9,55.6 354.7,54.1 355.5,52.7 356.3,51.4 357.0,50.2 357.8,49.2 358.6,48.3 359.4,47.5 360.1,46.8 360.9,46.2 361.7,45.8 362.5,45.5 363.2,45.3 364.0,45.2 364.8,45.2 365.5,45.3 366.3,45.5 367.1,45.9 367.9,46.3 368.6,46.9 369.4,47.6 370.2,48.4 371.0,49.4 371.7,50.4 372.5,51.6 373.3,52.9 374.1,54.4 374.8,55.9 375.6,57.6 376.4,59.4 377.1,61.4 377.9,63.5 378.7,65.7 379.5,68.1 380.2,70.6 381.0,73.3 381.8,76.1 382.6,79.1 383.3,82.2 384.1,85.4 384.9,88.8 385.7,92.4 386.4,96.1 387.2,99.9 388.0,103.9 388.7,108.1 389.5,112.3 390.3,116.7 391.1,121.3 391.8,125.9 392.6,130.7 393.4,135.6 394.2,140.5 394.9,145.6 395.7,150.7 396.5,155.8 397.3,161.0 398.0,166.2 398.8,171.4 399.6,176.5 400.3,181.6 401.1,186.6 401.9,191.5 402.7,196.3 403.4,200.8 404.2,205.2 405.0,209.3 405.8,213.1 406.5,216.7 407.3,219.9 408.1,222.7 408.9,225.2 409.6,227.2 410.4,228.8 411.2,229.9 411.9,230.6 412.7,230.9 413.5,230.6 414.3,229.9 415.0,228.7 415.8,227.1 416.6,225.0 417.4,222.5 418.1,219.7 418.9,216.5 419.7,212.9 420.5,209.0 421.2,204.9 422.0,200.5 422.8,196.0 423.5,191.2 424.3,186.3 425.1,181.3 425.9,176.2 426.6,171.1 427.4,165.9 428.2,160.7 429.0,155.5 429.7,150.3 430.5,145.2 431.3,140.2 432.1,135.3 432.8,130.4 433.6,125.6 434.4,121.0 435.1,116.5 435.9,112.1 436.7,107.8 437.5,103.7 438.2,99.7 439.0,95.9 439.8,92.2 440.6,88.6 441.3,85.2 442.1,82.0 442.9,78.9 443.7,75.9 444.4,73.1 445.2,70.5 446.0,68.0 446.7,65.6 447.5,63.4 448.3,61.3 449.1,59.3 449.8,57.5 450.6,55.8 451.4,54.3 452.2,52.8 452.9,51.5 453.7,50.4 454.5,49.3 455.3,48.4 456.0,47.6 456.8,46.9 457.6,46.3 458.3,45.9 459.1,45.5 459.9,45.3 460.7,45.2 461.4,45.2 462.2,45.3 463.0,45.5 463.8,45.8 464.5,46.3 465.3,46.8 466.1,47.5 466.9,48.3 467.6,49.3 468.4,50.3 469.2,51.5 469.9,52.7 470.7,54.2 471.5,55.7 472.3,57.4 473.0,59.2 473.8,61.1 474.6,63.2 475.4,65.4 476.1,67.8 476.9,70.3 477.7,72.9 478.5,75.7 479.2,78.7 480.0,81.7 480.8,85.0 481.5,88.4 482.3,91.9 483.1,95.6 483.9,99.4 484.6,103.4 485.4,107.5 486.2,111.8 487.0,116.1 487.7,120.7 488.5,125.3 489.3,130.0 490.1,134.9 490.8,139.9 491.6,144.9 492.4,150.0 493.1,155.1 493.9,160.3 494.7,165.5 495.5,170.7 496.2,175.8 497.0,180.9 497.8,186.0 498.6,190.9 499.3,195.6 500.1,200.2 500.9,204.6 501.7,208.8 502.4,212.6 503.2,216.2 504.0,219.5 504.7,222.4 505.5,224.9 506.3,226.9 507.1,228.6 507.8,229.8 508.6,230.6 509.4,230.9 510.2,230.7 510.9,230.0 511.7,228.9 512.5,227.3 513.3,225.3 514.0,222.9 514.8,220.1 515.6,216.9 516.3,213.4 517.1,209.6 517.9,205.5 518.7,201.1 519.4,196.6 520.2,191.9 521.0,187.0 521.8,182.0 522.5,176.9 523.3,171.8 524.1,166.6 524.9,161.4 525.6,156.2 526.4,151.0 527.2,145.9 527.9,140.9 528.7,135.9 529.5,131.0 530.3,126.3 531.0,121.6 531.8,117.1 532.6,112.6 533.4,108.4 534.1,104.2 534.9,100.2 535.7,96.4 536.5,92.6 537.2,89.1 538.0,85.7" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">t (s)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">camber (°)</text></svg>
</div>

At $t$ = 0.300 s: travel 211.8 mm, camber -9.450°, chassis heave -211.8 mm. With one freedom, camber is a function of travel alone, so the two curves keep step.

## 2. Index reduction: from $\Phi(q) = 0$ to one linear solve

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a state $(q, \dot q) \in \mathbb R^n \times \mathbb R^n$ with $\Phi(q) = 0$ and $\Phi_q\dot q = 0$, find $(\ddot q, \lambda) \in \mathbb R^n \times \mathbb R^m$ such that $M\ddot q + \Phi_q^{\mathsf T}\lambda = f - C$ and $\Phi_q\ddot q = \gamma$. Then, for a step $h$, integrate $(q, \dot q)$ with RK4 on these accelerations over $[0, 0.2]$ s, with and without projection, and record the residual $r(t)$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal B,\ b$ | $\{\text{chassis}, \text{lca}, \text{uca}, \text{up}\}$ | the moving bodies, and one of them |
| $n,\ m$ | $\mathbb N$ | pose coordinates (seven per body) and constraint rows |
| $q,\ \dot q,\ \ddot q$ | $\mathbb R^{n}$ | pose (m; quaternions dimensionless), its velocity and acceleration |
| $\Phi,\ \Phi_q$ | $\mathbb R^{n} \to \mathbb R^{m},\ \mathbb R^{m \times n}$ | the constraint map and its Jacobian |
| $M,\ C,\ f$ | $\mathbb R^{n \times n},\ \mathbb R^{n},\ \mathbb R^{n}$ | mass matrix (kg, kg m²), velocity-product term and applied force (N, N m) |
| $\gamma(q, \dot q)$ | $\mathbb R^{m}$ | $-(\Phi_q\dot q)_q\,\dot q$, the right side at acceleration level (m/s² for a length row) |
| $\lambda$ | $\mathbb R^{m}$ | the multipliers, unknown with $\ddot q$ (N for a length row) |
| $K$ | $\mathbb R^{(n+m) \times (n+m)}$ | the saddle-point matrix, symmetric |
| $m_b,\ a_{b,z}$ | $\mathbb R_{>0},\ \mathbb R$ | body $b$'s mass (kg) and its centre of mass's vertical acceleration (m/s²) |
| $W$ | $\mathbb R_{>0}$ | the car's weight, $g \sum_b m_b$ (N) |
| $h$ | $\{0.02, 0.01, 0.005\}$ | the RK4 step (s) |
| $r(t)$ | $\mathbb R_{\ge 0}$ | $\lVert \Phi(q(t)) \rVert_\infty$, the largest residual (m for a length row, dimensionless for a norm) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

At any admissible state $(q, \dot q)$ with $\Phi(q) = 0$ and $\Phi_q\dot q = 0$, differentiating the constraints twice yields $\Phi_q\ddot q = \gamma(q, \dot q)$ and stacks with the equations of motion into the $(n + m) \times (n + m)$ linear system $K[\ddot q;\ \lambda] = [f - C;\ \gamma]$. Solving for $(\ddot q, \lambda)$ supplies the acceleration field that RK4 integrates at step size $h$, while $\lambda$ simultaneously returns the reactions checked against the vertical force balance $W + \sum_b m_b a_{b,z}$. Monitoring $r(t) = \lVert \Phi(q(t)) \rVert_\infty$ along the unprojected and projected runs tests how closely the numerical trajectory stays on $\Phi(q) = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\gamma(q, \dot q)$ — acceleration-level right-hand side</summary>

Differentiating $\Phi_q(q)\dot q = 0$ once more in time gives $\Phi_q\ddot q + (\Phi_q\dot q)_q\dot q = 0$, so $\gamma = -(\Phi_q\dot q)_q\dot q$ is quadratic in $\dot q$ and vanishes at rest. Its units match $\ddot\Phi$ (m/s² on a length row, s$^{-2}$ on a dimensionless row).

</details>

<details class="nb-fold" markdown="1">
<summary>$K$ — the saddle-point matrix</summary>

Assembled as the block matrix $\begin{bmatrix} M & \Phi_q^{\mathsf T} \\ \Phi_q & 0 \end{bmatrix}$, $K$ is symmetric and indefinite because its lower-right $m \times m$ block is zero. It is nonsingular whenever $\Phi_q$ has full row rank and $M$ is positive definite on the tangent space $\ker(\Phi_q)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$W$, $m<em>b$ and $a</em>{b,z}$ — independent force-balance check</summary>

Here $W = g\sum_{b \in \mathcal B} m_b$ is the total weight of all moving bodies (positive in N) and $a_{b,z}$ is the vertical component of body $b$'s centre-of-mass acceleration computed from $\ddot q$. Summing $W + \sum_b m_b a_{b,z}$ uses only Newton's second law for the whole car, providing an external check on the road-contact multiplier.

</details>

<details class="nb-fold" markdown="1">
<summary>$r(t)$ — max-norm constraint residual</summary>

Defined as $\max_i \lvert \Phi_i(q(t)) \rvert$, the infinity norm combines length rows (m) and dimensionless angle or quaternion-norm rows into one non-negative scalar. Comparing $r(t)$ across $h \in \{0.02, 0.01, 0.005\}$ s tracks how the constraint residual responds to step refinement.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lambda$ — sign of a reaction multiplier</summary>

Because the equations of motion carry $-\Phi_q^{\mathsf T}\lambda$, the sign of $\lambda_i$ depends on the direction in which row $\Phi_i$ increases. A negative value on a contact row means the reaction pushes against the gradient $\nabla\Phi_i$.

</details>

</details>

</details>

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
\begin{bmatrix} M & \Phi_q^{\mathsf T} \\ \Phi_q & 0 \end{bmatrix}
\begin{bmatrix} \ddot q \\ \lambda \end{bmatrix}
=
\begin{bmatrix} f - C \\ \gamma \end{bmatrix} .
$$

Two differentiations gave an equation for $\ddot q$ that, with the dynamics, fixes
$\lambda$ algebraically; a third would give $\dot\lambda$. The original system has
**index 3**, the reduced one index 1, and an ODE solver can integrate $(q, \dot q)$ with
$\ddot q$ from this solve. otkd builds $\gamma$ without a Hessian: two Jacobian
evaluations, a central difference along $\dot q$.

**The multiplier is a force.** At the design pose the saddle matrix ($n + m =$
55) has
28 positive and 27 negative eigenvalues,
one negative per constraint (condition number 3.1e+06). At release the
contact row's multiplier is λ = -139.00. Check it with nothing but
Newton's second law for the whole car: the only vertical external forces are gravity and the
road (the chassis slide carries no vertical force), so the road pushes up with
$W + \sum_b m_b a_{b,z}$ = 139.00 N, where $W$ = 3109.8 N and
$a_{b,z}$ is each body's centre-of-mass acceleration from the same solve. The two agree:
$\lambda$ is the contact force in newtons, negative because the row's gradient points into
the road.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="force (kN) against t (s)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.16</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.32</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.48</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.64</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.674</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">2.47</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">5.61</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">8.76</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">11.9</text><polyline points="74.0,228.6 88.5,227.8 103.0,225.5 117.5,221.8 132.0,216.6 146.5,209.9 161.0,201.9 175.5,192.7 190.0,182.5 204.5,171.6 219.0,160.4 233.5,149.4 248.0,139.3 262.5,130.7 277.0,124.3 291.5,120.8 306.0,120.3 320.5,123.0 335.0,128.6 349.5,136.6 364.0,146.4 378.5,157.2 393.0,168.4 407.5,179.5 422.0,189.9 436.5,199.4 451.0,207.8 465.5,214.8 480.0,220.4 494.5,224.6 509.0,227.3 523.5,228.5 538.0,228.2" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">road on the tyre, -λ</text><polyline points="74.0,230.9 88.5,229.3 103.0,224.7 117.5,217.0 132.0,206.6 146.5,193.7 161.0,178.5 175.5,161.6 190.0,143.5 204.5,124.9 219.0,106.4 233.5,88.9 248.0,73.3 262.5,60.4 277.0,51.0 291.5,45.8 306.0,45.1 320.5,49.1 335.0,57.3 349.5,69.3 364.0,84.2 378.5,101.3 393.0,119.6 407.5,138.3 422.0,156.6 436.5,173.9 451.0,189.6 465.5,203.2 480.0,214.3 494.5,222.8 509.0,228.3 523.5,230.7 538.0,230.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="272" y1="16" x2="294" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="300" y="20" font-size="13" class="text-ink">coil, compression</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">t (s)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">force (kN)</text></svg>
</div>

Along a 20 ms run of the same model: the load at the contact patch is something the motion produces, not an input. It peaks at 6684 N at the far end of the swing, 2.15 times the car's weight, and the coil at 11228 N.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.problem.dynamics.accelerations` — `solvers/otkd/src/open_textbook/otkd/problem/dynamics.py:259`</summary>

```python
def accelerations(
    problem: Problem,
    q: np.ndarray,
    qdot: np.ndarray,
    *,
    loads: list[tuple[str, str, np.ndarray]] | None = None,
    gravity: np.ndarray | None = None,
    theta: np.ndarray | None = None,
) -> Accelerations:
    """Solve the saddle-point system for the acceleration and every reaction."""
    g = problem.numbers()
    theta = problem.theta0() if theta is None else theta
    rows = [i for i, row in enumerate(problem.rows) if row.group != SPRING]
    mass = mass_matrix(problem, q, g)
    force = forces(problem, q, qdot, g, theta, loads, gravity)
    force = force - velocity_products(problem, q, qdot, g)
    constraint, gamma = acceleration_terms(problem, q, qdot, g, theta)

    size = problem.n + len(rows)
    system = np.zeros((size, size))
    system[: problem.n, : problem.n] = mass
    system[: problem.n, problem.n :] = constraint.T
    system[problem.n :, : problem.n] = constraint
    rhs = np.concatenate([force, gamma])
    try:
        solution = np.linalg.solve(system, rhs)
    except np.linalg.LinAlgError:
        solution, *_ = np.linalg.lstsq(system, rhs, rcond=None)
    multipliers = solution[problem.n :]
    reactions = {problem.rows[index].name: float(value) for index, value in zip(rows, multipliers)}
    return Accelerations(qddot=solution[: problem.n], reactions=reactions, force=force)
```

</details>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.problem.dynamics.acceleration_terms` — `solvers/otkd/src/open_textbook/otkd/problem/dynamics.py:245`</summary>

```python
def acceleration_terms(problem: Problem, q: np.ndarray, qdot: np.ndarray, g: np.ndarray, theta: np.ndarray):
    """`Φ_q` and `γ`, the two pieces of the acceleration-level constraint."""
    rows = [i for i, row in enumerate(problem.rows) if row.group != SPRING]
    jac = problem.jacobian(q, g, theta)[rows]
    speed = float(np.linalg.norm(qdot))
    if speed == 0.0:
        return jac, np.zeros(len(rows))
    step = 1e-6 / speed
    plus = problem.jacobian(q + step * qdot, g, theta)[rows]
    minus = problem.jacobian(q - step * qdot, g, theta)[rows]
    gamma = -((plus - minus) / (2.0 * step)) @ qdot
    return jac, gamma
```

</details>

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-93c8212ab8" data-nb-payload="{&quot;id&quot;:&quot;pred-93c8212ab8&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s07 §2&quot;}" markdown="1">

**Predict first.** Integrate the index-1 system with plain RK4 for 0.2 s and never touch the constraint again. Then halve the step. The largest constraint residual at 0.2 s

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-93c8212ab8" value="0"><span>stays at round-off either way, since each solve enforces the constraint</span></label>
  <label class="nb-option"><input type="radio" name="pred-93c8212ab8" value="1"><span>is well above round-off, and barely changes when the step halves</span></label>
  <label class="nb-option"><input type="radio" name="pred-93c8212ab8" value="2"><span>is well above round-off, and falls about sixteenfold when the step halves</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Each solve enforces $\ddot\Phi = 0$, not $\Phi = 0$. An error in $\Phi$ or $\dot\Phi$ also satisfies $\ddot\Phi = 0$, so nothing removes it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A floor that ignores the step would be round-off or a modelling error. This residual is integration error, and it follows the method's order.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The residual is RK4's own global error showing through the constraint: order 4, so halving $h$ divides it by about $2^4$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: is well above round-off, and falls about sixteenfold when the step halves.** The residual is RK4's own global error showing through the constraint: order 4, so halving $h$ divides it by about $2^4$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-93c8212ab8" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="largest |Φ| against t (s)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.02</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.065</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.11</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.155</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.2</text><line x1="74" y1="240.4" x2="538" y2="240.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="244.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="182.5" x2="538" y2="182.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="186.5" text-anchor="end" font-size="13" class="text-ink">10⁻¹³</text><line x1="74" y1="124.7" x2="538" y2="124.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="128.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="66.9" x2="538" y2="66.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="70.9" text-anchor="end" font-size="13" class="text-ink">10⁻⁷</text><polyline points="74.0,78.7 125.6,66.3 177.1,59.7 228.7,55.4 280.2,52.3 331.8,50.1 383.3,48.3 434.9,46.9 486.4,45.9 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">RK4, never projected</text><polyline points="74.0,230.9 125.6,200.8 177.1,193.8 228.7,191.5 280.2,192.7 331.8,190.5 383.3,184.7 434.9,225.2 486.4,223.8 538.0,224.5" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="272" y1="16" x2="294" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="300" y="20" font-size="13" class="text-ink">RK4 + projection (otkd)</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">t (s)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">largest |Φ|</text></svg>
</div>

<!-- table:cards -->

| h (ms) | largest |Φ| at 0.2 s, unprojected | ratio to the step before | observed order | projected, largest over the run |
| --- | --- | --- | --- | --- |
| 20 | 1.34e-06 |  |  | 7.7e-14 |
| 10 | 8.61e-08 | 15.5 | 3.96 | 6.1e-16 |
| 5 | 5.46e-09 | 15.8 | 3.98 | 7.8e-16 |

**Drift.** The reduced system says $\ddot\Phi = 0$. Integrate that twice and
$\Phi(t) = \Phi(0) + t\,\dot\Phi(0)$: any error the integrator leaves in
$\Phi$ or $\dot\Phi$ is a legitimate solution of the reduced equations, so it stays
and accumulates. The residual grows through the run and falls by about $2^4$ per
halving: RK4's global error, seen through the constraint. At 20 ms it passes
$10^{-6}$ in 0.2 s (metres in a length row, a fraction in a quaternion norm),
and nothing in the reduced system stops it growing.
The projected run sits at round-off at every step (points at $10^{-17}$ are exact
zeros, clipped for the log axis). The cure is §3.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When index reduction and the saddle-point solve breaks</summary>

- **Assumes:** $\Phi_q$ has full row rank and $M$ is positive on its null space, so the saddle matrix is nonsingular
- **When it fails:** a redundant row makes it singular and the multipliers non-unique (otkd's check faults any redundancy in a dynamics study); near a toggle it is ill-conditioned; and even when it solves, it enforces only $\ddot\Phi = 0$, so $\Phi$ drifts
- **Check:** the saddle matrix's inertia ($n$ positive, $m$ negative eigenvalues) and the constraint residual along the run

</details>

## 3. RK4, projection, and the energy test

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $\dot y = F(y)$ with $y = (q, \dot q) \in \mathbb R^{2n}$, $y(0) = (q_0, 0)$, a step $h$ and a window $[0, T]$, find the RK4 iterates $y_j \approx y(jh)$, each projected by $P$ onto $\mathcal M$, and the energy drift $D(h, T) = \max_{jh \le T} \lvert E(y_j) - E(y_0) \rvert$ with its observed order $p = \log_2\big(D(h, T)/D(h/2, T)\big)$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $y$ | $\mathbb R^{2n}$ | the state: poses (m; quaternions dimensionless) and velocities |
| $F$ | $\mathbb R^{2n} \to \mathbb R^{2n}$ | $(q, \dot q) \mapsto (\dot q, \ddot q)$, with $\ddot q$ from §2's saddle-point solve |
| $q_0$ | $\mathbb R^{n}$ | the design pose, released at rest |
| $h$ | $\{0.02, 0.01, 0.005\}$ | the step (s) |
| $j$ | $\{0, 1, \dots, T/h\}$ | the step index |
| $k_1, \dots, k_4$ | $\mathbb R^{2n}$ | the RK4 stages |
| $T$ | $\{0.04, 0.06, \dots, 0.2\}$ | the end of the window (s) |
| $\mathcal M$ | $\subset \mathbb R^{2n}$ | $\{(q, \dot q) : \Phi(q) = 0,\ \Phi_q\dot q = 0\}$, the states the linkage allows |
| $P$ | $\mathbb R^{2n} \to \mathcal M$ | otkd's projection: Gauss–Newton on $\Phi$, then a linear correction of $\dot q$ |
| $E = E_k + E_p$ | $\mathbb R^{2n} \to \mathbb R$ | total energy (J): kinetic plus coil and gravity potential |
| $g_{\text{coil}}(q),\ c$ | $\mathbb R,\ \mathbb R_{>0}$ | the coil row's extension (m) and its compliance (m/N) |
| $\mathbf g,\ x_{\text{com},b}(q)$ | $\mathbb R^{3}$ | gravity (m/s²) and body $b$'s centre of mass (m) |
| $D(h, T)$ | $\mathbb R_{\ge 0}$ | the largest energy error over the window (J) |
| $p$ | $\mathbb R$ | the observed order of the energy error |
| $R(z)$ | $\mathbb C \to \mathbb C$ | RK4's amplification factor on $\dot u = \mu u$, with $z = h\mu$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Packing $(q, \dot q)$ into $y \in \mathbb R^{2n}$ turns §2's saddle-point solve into the first-order vector field $F : \mathbb R^{2n} \to \mathbb R^{2n}$, which RK4 advances from $(q_0, 0)$ in steps of $h$ using four stage vectors $k_1, \dots, k_4$. After each step, the projection $P$ maps the iterate back onto the constraint manifold $\mathcal M$ so both positions and velocities satisfy the linkage constraints. Evaluating the total energy $E = E_k + E_p$ (in J, from kinetic energy, the coil's $g_{\text{coil}}$ and $c$, and gravity $\mathbf g$ at $x_{\text{com},b}$) across $[0, T]$ gives the peak drift $D(h, T)$, whose halving ratio defines the observed order $p$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\mathcal M$ and $P$ — constraint manifold and two-stage projection</summary>

The manifold $\mathcal M$ enforces both $\Phi(q) = 0$ (position level) and $\Phi_q(q)\dot q = 0$ (velocity level). The projection $P$ restores them in order: first minimum-norm Gauss–Newton steps return $q$ to $\Phi(q) = 0$, and then one linear minimum-norm update projects $\dot q$ onto $\ker(\Phi_q(q))$ at the corrected pose.

</details>

<details class="nb-fold" markdown="1">
<summary>$E = E<em>k + E</em>p$, $g_{\text{coil}}$ and $\mathbf g$ — energy terms and datum</summary>

Potential energy sums the coil's elastic term $\tfrac12 g_{\text{coil}}(q)^2 / c$ and the gravitational term $-\sum_b m_b\,\mathbf g \cdot x_{\text{com},b}(q)$, with $\mathbf g$ pointing downwards in world coordinates. Because gravity uses the geometry file's origin as its height datum, $E(y_0)$ depends on that origin, whereas differences $E(y_j) - E(y_0)$ do not.

</details>

<details class="nb-fold" markdown="1">
<summary>$D(h, T)$ and $p$ — window drift and observed order</summary>

For a chosen end time $T$, $D(h, T)$ is the largest absolute energy discrepancy over all steps $j$ with $jh \le T$. Comparing $D(h, T)$ against $D(h/2, T)$ gives the empirical order $p = \log_2\big(D(h, T)/D(h/2, T)\big)$; very short windows $T$ include only a few steps and can sit in a pre-asymptotic regime.

</details>

<details class="nb-fold" markdown="1">
<summary>$R(z)$ — linear test-equation amplification factor</summary>

On the scalar linear test equation $\dot u = \mu u$ with dimensionless step $z = h\mu \in \mathbb C$, one RK4 step multiplies $u$ by the degree-4 polynomial $R(z) = 1 + z + z^2/2 + z^3/6 + z^4/24$. On an undamped linear oscillator $z$ is purely imaginary, so $\lvert R(z) \rvert$ measures single-step amplitude change while $\arg R(z)$ measures phase error.

</details>

<details class="nb-fold" markdown="1">
<summary>$k<em>1, \dots, k</em>4$ — stage derivatives, not states</summary>

Each stage $k_r \in \mathbb R^{2n}$ holds a time derivative $(\dot q, \ddot q)$ evaluated at an intermediate state, so $h k_r$ matches the mixed units of $y$. Computing the four stages calls §2's saddle-point solve four times per step.

</details>

</details>

</details>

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

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-7e37ae3581" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| h (ms) | projected drift (J) | projected order | unprojected drift (J) | unprojected order |
| --- | --- | --- | --- | --- |
| 20 | 2.98e-03 |  | 1.38e-03 |  |
| 10 | 1.56e-04 | 4.25 | 6.22e-05 | 4.47 |
| 5 | 8.82e-06 | 4.15 | 3.09e-06 | 4.33 |

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="largest |E(t) − E(0)| (J) against step h (s)"><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="199.1" x2="538" y2="199.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="203.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="136.8" x2="538" y2="136.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="140.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="74.6" x2="538" y2="74.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="78.6" text-anchor="end" font-size="13" class="text-ink">10⁻³</text><polyline points="74.0,202.5 306.0,124.8 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">RK4 + projection (otkd)</text><polyline points="74.0,230.9 306.0,149.7 538.0,65.8" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="296" y1="16" x2="318" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="324" y="20" font-size="13" class="text-ink">RK4, never projected</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step h (s)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">largest |E(t) − E(0)| (J)</text></svg>
</div>

**Order 4, with or without the projection.** The projection moves the state by about
the local error, $O(h^5)$ a step, so it costs no order: both columns agree. M08 §6 measured order 5 for the
energy on a *linear* oscillator. There RK4 is $R(hA)$ with
$R(z) = 1 + z + z^2/2 + z^3/6 + z^4/24$; the energy sees only the amplitude, and
$|R(\mathrm{i}h\omega)|^2 = 1 - (h\omega)^6/72 + \dots$, so $h^6$ per step and
$h^5$ over a run. Phase error costs nothing on a linear oscillator, because every
phase has the same energy. On the quarter car the coil's motion ratio and the
gravity potential vary with the pose, so the step's $O(h^5)$ error has a part
across the energy surface, and the energy inherits the order of the method.
Move $T$ down: over the first few steps the projected run's orders are erratic
and can read well above 5, the pre-asymptotic rows of M01 §3, while the
unprojected run stays between 4.3 and 4.6. Over the full 0.2 s, with real motion
in the window, both read between 4.1 and 4.5 and fall towards 4 as $h$ shrinks.

**Which energy to divide by.** $E(0)$ = 932.6 J in otkd's report, almost all
of it gravitational potential measured from $z = 0$, a datum set by the geometry
file's origin, not by the physics. The book's 3 s run at 5 ms quotes
6.3e-08 *of the starting value*, that is
5.9e-05 J. Against the energy the motion actually exchanges (the peak
kinetic energy, 174 J on the 20 ms run) it is
3.4e-07: still small, and now a number that would not
change if the road were moved.

</details>

</div>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.problem.dynamics.integrate` — `solvers/otkd/src/open_textbook/otkd/problem/dynamics.py:369`</summary>

```python
def integrate(
    problem: Problem,
    q: np.ndarray,
    qdot: np.ndarray,
    *,
    duration: float,
    steps: int,
    loads: list[tuple[str, str, np.ndarray]] | None = None,
    gravity: np.ndarray | None = None,
    theta: np.ndarray | None = None,
) -> Trajectory:
    """Classical RK4 with projection after every step.

    Projection is not an ornament: RK4 drifts off `Φ = 0` by `O(h⁴)` per step, which over a few
    hundred steps is a visible violation of a rigid link. Projecting `q` onto `Φ = 0` and `q̇` onto
    `Φ_q q̇ = 0` after each accepted step keeps the constraint error at roundoff and is what makes
    the energy test meaningful — the alternative, a Baumgarte term, trades constraint drift for
    energy drift.
    """
    if steps < 2 or duration <= 0:
        raise SolverError("an integration needs a positive duration and at least two steps")
    g = problem.numbers()
    theta = problem.theta0() if theta is None else theta
    h = duration / (steps - 1)
    q = np.array(q, dtype=float)
    qdot = np.array(qdot, dtype=float)

    def derivative(state_q, state_v):
        # A linear combination of unit quaternions is not a unit quaternion, so the intermediate
        # RK4 stages leave the gauge surface. Renormalising before evaluating the acceleration
        # keeps every stage on it; without this the constraint reaction leaks through the radial
        # direction and the energy drifts by an amount that does not shrink with the step.
        stage = state_q.copy()
        for body in problem.moving:
            start = problem._qstart[body] + 3
            norm = float(np.linalg.norm(stage[start : start + 4]))
            if norm:
                stage[start : start + 4] /= norm
        return state_v, accelerations(problem, stage, state_v, loads=loads, gravity=gravity, theta=theta).qddot

    times = np.linspace(0.0, duration, steps)
    states = np.zeros((steps, problem.n))
    velocities = np.zeros((steps, problem.n))
    energies = np.zeros(steps)
    constraints = np.zeros(steps)
    rows = [i for i, row in enumerate(problem.rows) if row.group != SPRING]

    for index, time in enumerate(times):
        if index > 0:
            k1q, k1v = derivative(q, qdot)
            k2q, k2v = derivative(q + 0.5 * h * k1q, qdot + 0.5 * h * k1v)
            k3q, k3v = derivative(q + 0.5 * h * k2q, qdot + 0.5 * h * k2v)
            k4q, k4v = derivative(q + h * k3q, qdot + h * k3v)
            q = q + (h / 6.0) * (k1q + 2.0 * k2q + 2.0 * k3q + k4q)
            qdot = qdot + (h / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v)
            q, qdot = _project(problem, q, qdot, g, theta)
        states[index] = q
        velocities[index] = qdot
        energies[index] = energy(problem, q, qdot, gravity, loads)[2]
        constraints[index] = float(np.max(np.abs(problem.evaluate(q, g, theta)[rows])))
    return Trajectory(t=times, q=states, qdot=velocities, energy=energies, constraint=constraints)
```

</details>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.problem.dynamics._project` — `solvers/otkd/src/open_textbook/otkd/problem/dynamics.py:349`</summary>

```python
def _project(problem: Problem, q: np.ndarray, qdot: np.ndarray, g: np.ndarray, theta: np.ndarray):
    """Put the state back on the manifold: `Φ(q) = 0` and `Φ_q q̇ = 0`."""
    rows = [i for i, row in enumerate(problem.rows) if row.group != SPRING]
    for _ in range(4):
        values = problem.evaluate(q, g, theta)[rows]
        if np.max(np.abs(values)) < 1e-13:
            break
        jac = problem.jacobian(q, g, theta)[rows]
        step, *_ = np.linalg.lstsq(jac, -values, rcond=None)
        q = q + step
    for _ in range(2):
        jac = problem.jacobian(q, g, theta)[rows]
        drift = jac @ qdot
        if np.max(np.abs(drift)) < 1e-13:
            break
        step, *_ = np.linalg.lstsq(jac, -drift, rcond=None)
        qdot = qdot + step
    return q, qdot
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When RK4 with projection, checked by the energy breaks</summary>

- **Assumes:** the step resolves the fastest mode and the model is conservative
- **When it fails:** above $h\omega = 2\sqrt 2$ on an undamped mode the energy grows; with a damper or a driven input the energy is not conserved, so its drift no longer measures the integration
- **Check:** halve the step: the drift should fall by about $2^4$, and the constraint stay at round-off

</details>

## 4. What the energy test cannot see

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a body $b$ with mass $m_b$ and inertia tensor $I_b$ about its centre of mass in design axes, and the 20 ms run $(q_j, \dot q_j)$, find for each $b$ the largest gap $e_b = \max_j \lvert \tfrac12\omega^{\mathsf T} I_b\,\omega - \tfrac12\omega^{\mathsf T} R I_b R^{\mathsf T}\omega \rvert$; and at the pose of largest travel, with $\dot q = 0$, the change in $\ddot q$ when $M$ becomes $M + \Delta M$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal B,\ b$ | $\{\text{chassis}, \text{lca}, \text{uca}, \text{up}\}$ | the moving bodies, and one of them |
| $\mathsf q_b$ | $S^3 \subset \mathbb R^{4}$ | body $b$'s unit quaternion, the identity at design |
| $R(\mathsf q_b)$ | $SO(3)$ | its rotation from the design orientation |
| $W(\mathsf q_b)$ | $\mathbb R^{3 \times 4}$ | the map from quaternion rates to world angular velocity |
| $\omega$ | $\mathbb R^{3}$ | world-frame angular velocity (rad/s) |
| $m_b,\ I_b$ | $\mathbb R_{>0},\ \mathbb R^{3 \times 3}$ | mass (kg) and inertia tensor, symmetric positive definite (kg m²) |
| $J_v,\ J_\omega$ | $\mathbb R^{3 \times 7}$ | derivatives of the centre of mass (m) and of $\omega$ over the body's seven pose numbers |
| $M_b$ | $\mathbb R^{7 \times 7}$ | the body's block of the mass matrix (kg, kg m²) |
| $\Delta M$ | $\mathbb R^{n \times n}$ | $J_\omega^{\mathsf T}(R I_b R^{\mathsf T} - I_b)J_\omega$ per body block, the missing rotation |
| $\theta_b$ | $[0, 180]$ | the angle body $b$ turns from design (degrees) |
| $e_b$ | $\mathbb R_{\ge 0}$ | the largest rotational-energy error (J) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

For each body $b \in \mathcal B$, its unit quaternion $\mathsf q_b \in S^3$ determines both the rotation $R(\mathsf q_b) \in SO(3)$ from the design orientation and the map $W(\mathsf q_b)$ taking quaternion rates to world-frame angular velocity $\omega \in \mathbb R^3$. Combining $m_b$, $I_b$, $J_v$ and $J_\omega$ builds the $7 \times 7$ mass-matrix block $M_b$, while rotating $I_b$ into world axes via $R I_b R^{\mathsf T}$ shifts the full mass matrix by $\Delta M$. Across the 20 ms trajectory, comparing unrotated and rotated rotational energies yields the peak discrepancy $e_b$ (J) alongside the turn angle $\theta_b$, and re-solving §2's system at rest with $M + \Delta M$ measures the effect on $\ddot q$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\mathsf q_b$ vs $q$ — one body&#x27;s quaternion vs the full pose</summary>

Sans-serif $\mathsf q_b \in S^3 \subset \mathbb R^4$ is the four-component unit quaternion of a single body $b$ (with $\lVert \mathsf q_b \rVert_2 = 1$), not the full $n$-vector of poses $q \in \mathbb R^n$. Its scalar component gives the total rotation angle $\theta_b = 2\arccos\lvert (\mathsf q_b)_0 \rvert$ from the design orientation.

</details>

<details class="nb-fold" markdown="1">
<summary>$R(\mathsf q<em>b)$ and $R I</em>b R^{\mathsf T}$ — rotating an inertia tensor</summary>

Because $I_b$ is given in body design axes, transforming it into world axes at orientation $R \in SO(3)$ uses the congruence $R I_b R^{\mathsf T}$, which preserves symmetry and positive definiteness. At the design orientation $R = I$, the two tensors coincide.

</details>

<details class="nb-fold" markdown="1">
<summary>$W(\mathsf q<em>b)$ and $J</em>\omega$ — world-frame angular velocity map</summary>

Since $\omega = W(\mathsf q_b)\dot{\mathsf q}_b$ is expressed in world axes (rad/s), it pairs directly with the world-frame inertia tensor $R I_b R^{\mathsf T}$ in $\tfrac12\omega^{\mathsf T} R I_b R^{\mathsf T}\omega$. Padding $W(\mathsf q_b)$ with a $3 \times 3$ zero block for the body's position coordinates gives $J_\omega = [\,0 \mid W(\mathsf q_b)\,] \in \mathbb R^{3 \times 7}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$M_b$ and $\Delta M$ — body block vs full-system perturbation</summary>

Each $M_b \in \mathbb R^{7 \times 7}$ is the diagonal block of $M \in \mathbb R^{n \times n}$ for body $b$'s seven coordinates. The correction $\Delta M$ is likewise block-diagonal across bodies and alters only the $4 \times 4$ quaternion sub-block of each moving body.

</details>

<details class="nb-fold" markdown="1">
<summary>$e_b$ — rotational-energy discrepancy</summary>

Measured in joules over all states $(q_j, \dot q_j)$ of the 20 ms run, $e_b$ compares otkd's unrotated rotational energy $\tfrac12\omega^{\mathsf T} I_b\omega$ against the world-frame value $\tfrac12\omega^{\mathsf T} R I_b R^{\mathsf T}\omega$ at the same pose and angular velocity. Evaluating both formulas on the same trajectory isolates the effect of omitting $R$.

</details>

</details>

</details>

otkd builds each body's 7×7 block of the mass matrix as

$$
M_b = m\,J_v^{\mathsf T}J_v + J_\omega^{\mathsf T}\,I\,J_\omega,
\qquad J_\omega = [\,0 \mid W(q)\,],\qquad \omega = W(q)\,\dot q,
$$

with $J_v$ the derivative of the centre of mass over all seven pose numbers and
$W(q)$ the map from quaternion rates to the **world-frame** angular velocity. The
rotational energy in world axes is $\tfrac12\omega^{\mathsf T} R\,I\,R^{\mathsf T}\omega$,
with $R(q)$ the body's rotation from its design pose; otkd uses $I$ as given. The two
agree when $R = I$, at the design orientation, and `.agents/todo.md` item 233 records
the gap. The question is whether it matters for the quarter car. Over the 20 ms run
the bodies turn from design by at most: chassis 0.0° (it
slides on a prismatic joint), lower arm 29.8°, upper arm
44.2°, upright 11.1°.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-1d47911f80" data-nb-payload="{&quot;id&quot;:&quot;pred-1d47911f80&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s07 §4&quot;}" markdown="1">

**Predict first.** The lower arm turns about 30° from design. With its inertia tensor left unrotated, its rotational kinetic energy over the run is wrong by

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-1d47911f80" value="0"><span>a few per cent, growing with the angle</span></label>
  <label class="nb-option"><input type="radio" name="pred-1d47911f80" value="1"><span>nothing beyond round-off</span></label>
  <label class="nb-option"><input type="radio" name="pred-1d47911f80" value="2"><span>about 13 per cent, one minus the cosine of 30 degrees</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is what happens to a body whose spin axis moves, like the upright. The arm turns about one hinge axis that the chassis carries without turning.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The arm turns about its hinge axis, and its $\omega$ lies along that axis. Then $R^{\mathsf T}\omega = \omega$ and $\omega^{\mathsf T}RIR^{\mathsf T}\omega = \omega^{\mathsf T}I\omega$ exactly.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That would hold if the whole tensor scaled with $\cos\theta$. A rotation changes which axes carry which moment; what matters is the axis of $\omega$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: nothing beyond round-off.** The arm turns about its hinge axis, and its $\omega$ lies along that axis. Then $R^{\mathsf T}\omega = \omega$ and $\omega^{\mathsf T}RIR^{\mathsf T}\omega = \omega^{\mathsf T}I\omega$ exactly.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-1d47911f80" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

**lca**: turns up to 29.8°, rotational energy up to 0.468 J, error up to 5.6e-15 J (1.2e-12 per cent).

<!-- table:cards -->

| body | largest turn (°) | largest rotational energy (J) | largest error (J) |
| --- | --- | --- | --- |
| chassis | 0.0 | 0 | 0.0e+00 |
| lca | 29.8 | 0.468 | 5.6e-15 |
| uca | 44.2 | 0.316 | 1.3e-14 |
| up | 11.1 | 0.114 | 4.8e-04 |

The chassis does not turn at all. The arms turn about hinge axes fixed in the
chassis, so their $\omega$ stays on the axis their rotation leaves alone, and the
unrotated tensor is exact for them: the error is round-off. Only the upright, whose
spin axis moves as it cambers and steers, sees the missing rotation:
4.8e-04 J, against a peak kinetic energy of
174 J for the whole car (2.7e-06).

**Does it change the motion?** At the far end of the swing, with $\dot q$ set to
zero so that only $M$ matters, solve §2's system with otkd's $M$ and again with
the rotated tensor. Chassis acceleration (upwards): 11.789636
against 11.789790 m/s²; contact force 6683.148 against
6683.195 N; largest change in any acceleration
1.3e-05 of the largest. For this model item 233 is a relative effect near
$10^{-5}$, below the precision of what §1.6 quotes (a period to the millisecond, camber
to 0.001° out of 9.5°). It would not be for a body that tumbles, or a chassis free to roll.

</details>

</div>

> **Watch out.** Reading a small energy drift as proof that the model is right.
>
> The mass matrix, the velocity-product term $C$ and the energy all use the same unrotated tensor. The integrator therefore conserves the energy of the model it was given, and the test passes whether or not $I$ was rotated. Energy drift verifies the integration; it cannot validate the equations.
>
> **Check:** compute one quantity outside the code under test, here $\tfrac12\omega^{\mathsf T}RIR^{\mathsf T}\omega$ per body, or compare with an independent model (§1.6 compares the dynamic camber with the static one).

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.problem.dynamics.mass_matrix` — `solvers/otkd/src/open_textbook/otkd/problem/dynamics.py:100`</summary>

otkd's mass matrix: `_inertia(numbers.inertia)` enters unrotated.

```python
def mass_matrix(problem: Problem, q: np.ndarray, g: np.ndarray) -> np.ndarray:
    """The 7×7 mass block per moving body, assembled into the full matrix."""
    model: Model = problem.model
    dynamics = model.geometry.dynamics
    if dynamics is None:
        raise SolverError("this model has no `dynamics:` block, so it has no mass")
    matrix = np.zeros((problem.n, problem.n))
    for body in problem.moving:
        numbers = dynamics.bodies.get(body)
        if numbers is None:
            raise SolverError(f"body {body!r} has no mass, so the model has no dynamics")
        block = _body_indices(problem, body)
        offset = _centre_of_mass(problem, numbers)
        matrix[block, block] = _body_block(offset, _inertia(numbers.inertia), float(numbers.mass), q[block])
    return matrix
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When the energy test as evidence breaks</summary>

- **Assumes:** the mass matrix, forces and energy are the physics you meant
- **When it fails:** a consistent error in the model (the unrotated tensor) is conserved as faithfully as the truth, so the test passes
- **Check:** compute one quantity independently of the code under test, here $\tfrac12\omega^{\mathsf T}RIR^{\mathsf T}\omega$ against the code's kinetic energy

</details>

## 5. What a damper would add

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given masses $m_s, m_u > 0$, rates $k_s, k_t > 0$, a damper rate $c \ge 0$ and a road step $r(t) = r_0$ for $t > 0$, find $x : [0, 4]\ \text{s} \to \mathbb R^2$ with $M\ddot x + C\dot x + Kx = (0, k_t r)^{\mathsf T}$ and $x(0) = \dot x(0) = 0$; then the eigenvalues of $A$, the overshoot $\sigma$ and the settling time $t_s$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $m_s,\ m_u$ | $\mathbb R_{>0}$ | body and wheel masses (kg), from otkd |
| $T$ | $\mathbb R_{>0}$ | otkd's swing period from §1 (s) |
| $k_s$ | $\mathbb R_{>0}$ | wheel rate, $m_s(2\pi/T)^2$ (N/m) |
| $k_t$ | $[100, 400]\ \text{kN/m}$ | tyre rate, the sketch's own (N/m) |
| $c$ | $\mathbb R_{\ge 0}$ | damper rate (N s/m) |
| $\zeta$ | $[0, 2]$ | $c/(2\sqrt{k_s m_s})$, the body's damping ratio on a rigid tyre (dimensionless) |
| $x = (x_s, x_u)$ | $\mathbb R^{2}$ | body and wheel heights from rest (m) |
| $r(t),\ r_0$ | $\mathbb R$ | road height (m); the step is 10 mm |
| $M,\ C,\ K$ | $\mathbb R^{2 \times 2}$ | mass (kg), damping (N s/m) and stiffness (N/m) matrices |
| $y,\ A,\ b$ | $\mathbb R^{4},\ \mathbb R^{4 \times 4},\ \mathbb R^{4}$ | first-order form $\dot y = Ay + b$ with $y = (x, \dot x)$ |
| $\lambda_i$ | $\mathbb C$ | eigenvalues of $A$ (1/s) |
| $\omega_i,\ \zeta_i$ | $\mathbb R_{>0},\ \mathbb R_{\ge 0}$ | a mode's natural frequency $\lvert\lambda_i\rvert$ (rad/s) and damping ratio $-\operatorname{Re}\lambda_i/\lvert\lambda_i\rvert$ |
| $\sigma$ | $\mathbb R$ | overshoot, $\max_t x_s(t)/r_0 - 1$ |
| $t_s$ | $\mathbb R_{\ge 0}$ | the time after which $x_s$ stays within 2% of $r_0$ (s) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The sprung and unsprung masses $m_s, m_u$ and §1's swing period $T$ fix the mass matrix $M$ and wheel rate $k_s$, while the sliders set the tyre rate $k_t$ and reference damping ratio $\zeta$ (hence $c$) to form $C$ and $K$. Rewriting $M\ddot x + C\dot x + Kx = (0, k_t r)^{\mathsf T}$ in first-order form $\dot y = Ay + b$ yields the eigenvalues $\lambda_i$ of $A$, giving each coupled mode's frequency $\omega_i$ and damping ratio $\zeta_i$. Advancing the response to the road step $r(t) = r_0$ over $[0, 4]$ s produces $x_s(t)$, summarised by its dimensionless overshoot $\sigma$ and 2% settling time $t_s$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\zeta$ vs $\zeta_i$ — slider parameter vs modal damping ratio</summary>

The slider value $\zeta = c/(2\sqrt{k_s m_s})$ is a dimensionless parameterisation of $c$ taken from the single-mass rigid-tyre oscillator. Once the wheel mass $m_u$ and tyre rate $k_t$ are present, each coupled mode of the $4 \times 4$ matrix $A$ has its own damping ratio $\zeta_i = -\operatorname{Re}\lambda_i / \lvert\lambda_i\rvert$, which need not match $\zeta$.

</details>

<details class="nb-fold" markdown="1">
<summary>$c$, $C$ and $K$ — symbols reused from §1–§2</summary>

In this linear sketch $c \ge 0$ is a viscous damper rate in N s/m (not §1's coil compliance in m/N), $C \in \mathbb R^{2 \times 2}$ is the constant damping matrix (not §1's velocity-product vector), and $K \in \mathbb R^{2 \times 2}$ is the stiffness matrix (not §2's saddle-point matrix).

</details>

<details class="nb-fold" markdown="1">
<summary>$y$, $A$ and $b$ — first-order state-space form</summary>

Stacking heights and velocities as $y = (x_s, x_u, \dot x_s, \dot x_u)^{\mathsf T} \in \mathbb R^4$ gives $A = \begin{bmatrix} 0 & I \\ -M^{-1}K & -M^{-1}C \end{bmatrix}$ and $b = (0, 0, 0, k_t r_0 / m_u)^{\mathsf T}$. Because $A$ is constant, the step response advances exactly by the matrix exponential $\mathrm{e}^{Ah}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lambda<em>i$ and $\omega</em>i$ — complex pairs vs real eigenvalues</summary>

Eigenvalues of the real matrix $A$ come either in complex conjugate pairs $-\zeta_i\omega_i \pm \mathrm{i}\,\omega_i\sqrt{1 - \zeta_i^2}$ (oscillatory, $0 \le \zeta_i < 1$) or as negative real numbers ($\zeta_i = 1$ in $-\operatorname{Re}\lambda_i / \lvert\lambda_i\rvert$). Their units are s$^{-1}$ (rad/s for $\omega_i = \lvert\lambda_i\rvert$).

</details>

<details class="nb-fold" markdown="1">
<summary>$\sigma$ and $t_s$ — step-response summaries</summary>

Overshoot $\sigma = \max_t x_s(t)/r_0 - 1$ is dimensionless (displayed as a percentage) and measures how far the body rises past the step $r_0$, with $\sigma = 0$ if $x_s$ never exceeds $r_0$. The settling time $t_s$ is the earliest time after which $\lvert x_s(t) - r_0 \rvert \le 0.02\,r_0$ holds to the end of the 4 s run.

</details>

</details>

</details>

otkd's quarter car has a rigid tyre and no damper, so it swings for ever. To see what
a damper does, use M05's linear two-mass chain and add one. Body $m_s$ = 300 kg
and wheel $m_u$ = 17 kg are otkd's (the arms and upright lumped at the wheel).
The wheel rate $k_s$ = 30.3 kN/m is chosen so that, on a rigid tyre, the
body's period is otkd's 0.625 s: $k_s = m_s(2\pi/T)^2$. The tyre rate $k_t$
and the damper are the sketch's own; otkd has neither. With $x = (x_s, x_u)$ and a
road height $r$,

$$
M\ddot x + C\dot x + Kx = \begin{bmatrix} 0 \\ k_t r \end{bmatrix},\qquad
C = c\begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix},\quad
K = \begin{bmatrix} k_s & -k_s \\ -k_s & k_s + k_t \end{bmatrix} .
$$

The damper's force depends on the *rate* of compression, $c(\dot x_s - \dot x_u)$.
Write it as $y = (x, \dot x)$, $\dot y = Ay + b$; the eigenvalues of $A$ are the
modes. With $c = 0$ they are $\pm\mathrm{i}\omega$ from $K v = \omega^2 M v$ (M05).
With damping each pair becomes $\lambda = -\zeta_i\omega_i \pm
\mathrm{i}\,\omega_i\sqrt{1 - \zeta_i^2}$, so a mode's own damping ratio is
$\zeta_i = -\operatorname{Re}\lambda/|\lambda|$. The slider sets
$\zeta = c/(2\sqrt{k_s m_s})$, the ratio the body alone would have on a rigid tyre.
The input is a 10 mm step in the road at $t = 0$.

:::figure nb-s07-damper

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-67d6defbb3" data-nb-payload="{&quot;id&quot;:&quot;pred-67d6defbb3&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s07 §5&quot;}" markdown="1">

**Predict first.** Raise ζ from 0.3 through 1 (critical for the body on a rigid tyre) to 2. The body's overshoot of the 10 mm road step

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-67d6defbb3" value="0"><span>falls a little, then levels off</span></label>
  <label class="nb-option"><input type="radio" name="pred-67d6defbb3" value="1"><span>falls all the way, and is zero from ζ = 1 on</span></label>
  <label class="nb-option"><input type="radio" name="pred-67d6defbb3" value="2"><span>falls to a minimum near ζ = 1, then rises again</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It does not level off. Past the minimum the body-and-wheel mode loses damping and the overshoot climbs back up.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is the one-mass oscillator driven through its spring. Here the road reaches the body through the damper too, and the wheel between them has its own mode.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A stiff damper locks body to wheel, and the pair bounces on the tyre spring, which nothing damps. The coupled mode's own damping ratio falls as $c$ grows.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: falls to a minimum near ζ = 1, then rises again.** A stiff damper locks body to wheel, and the pair bounces on the tyre spring, which nothing damps. The coupled mode's own damping ratio falls as $c$ grows.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-67d6defbb3" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="height (mm) against t (s)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.921</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">3.38</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">7.68</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">12</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">16.3</text><polyline points="74.0,230.9 74.2,230.8 74.5,230.8 74.7,230.6 74.9,230.3 75.2,229.8 75.4,229.1 75.6,228.2 75.9,227.2 76.1,226.0 76.3,224.7 76.6,223.2 76.8,221.6 77.0,219.9 77.2,218.1 77.5,216.3 77.7,214.5 77.9,212.6 78.2,210.7 78.4,208.8 78.6,206.9 78.9,205.0 79.1,203.1 79.3,201.3 79.6,199.4 79.8,197.6 80.0,195.8 80.3,193.9 80.5,192.1 80.7,190.3 81.0,188.4 81.2,186.6 81.4,184.7 81.7,182.9 81.9,181.0 82.1,179.1 82.4,177.2 82.6,175.3 82.8,173.4 83.0,171.4 83.3,169.5 83.5,167.6 83.7,165.6 84.0,163.6 84.2,161.7 84.4,159.7 84.7,157.8 84.9,155.8 85.1,153.8 85.4,151.9 85.6,149.9 85.8,147.9 86.1,146.0 86.3,144.1 86.5,142.1 86.8,140.2 87.0,138.3 87.2,136.4 87.5,134.5 87.7,132.6 87.9,130.7 88.2,128.8 88.4,126.9 88.6,125.1 88.8,123.3 89.1,121.4 89.3,119.6 89.5,117.8 89.8,116.0 90.0,114.3 90.2,112.5 90.5,110.8 90.7,109.0 90.9,107.3 91.2,105.6 91.4,103.9 91.6,102.3 91.9,100.6 92.1,99.0 92.3,97.4 92.6,95.8 92.8,94.3 93.0,92.7 93.3,91.2 93.5,89.7 93.7,88.2 94.0,86.8 94.2,85.3 94.4,83.9 94.6,82.5 94.9,81.1 95.1,79.8 95.3,78.5 95.6,77.2 95.8,75.9 96.0,74.7 96.3,73.4 96.5,72.2 96.7,71.1 97.0,69.9 97.2,68.8 97.4,67.7 97.7,66.6 97.9,65.5 98.1,64.5 98.4,63.5 98.6,62.6 98.8,61.6 99.1,60.7 99.3,59.8 99.5,58.9 99.8,58.1 100.0,57.3 100.2,56.5 100.4,55.7 100.7,55.0 100.9,54.3 101.1,53.6 101.4,53.0 101.6,52.3 101.8,51.7 102.1,51.2 102.3,50.6 102.5,50.1 102.8,49.6 103.0,49.1 103.2,48.7 103.5,48.3 103.7,47.9 103.9,47.5 104.2,47.2 104.4,46.9 104.6,46.6 104.9,46.4 105.1,46.1 105.3,45.9 105.6,45.7 105.8,45.6 106.0,45.4 106.2,45.3 106.5,45.2 106.7,45.2 106.9,45.2 107.2,45.1 107.4,45.2 107.6,45.2 107.9,45.2 108.1,45.3 108.3,45.4 108.6,45.6 108.8,45.7 109.0,45.9 109.3,46.1 109.5,46.3 109.7,46.5 110.0,46.8 110.2,47.1 110.4,47.4 110.7,47.7 110.9,48.0 111.1,48.4 111.4,48.7 111.6,49.1 111.8,49.5 112.0,50.0 112.3,50.4 112.5,50.9 112.7,51.4 113.0,51.9 113.2,52.4 113.4,52.9 113.7,53.4 113.9,54.0 114.1,54.6 114.4,55.2 114.6,55.8 114.8,56.4 115.1,57.0 115.3,57.7 115.5,58.3 115.8,59.0 116.0,59.7 116.2,60.4 116.5,61.1 116.7,61.8 116.9,62.6 117.2,63.3 117.4,64.0 117.6,64.8 117.8,65.6 118.1,66.3 118.3,67.1 118.5,67.9 118.8,68.7 119.0,69.5 119.2,70.4 119.5,71.2 119.7,72.0 119.9,72.8 120.2,73.7 120.4,74.5 120.6,75.4 120.9,76.2 121.1,77.1 121.3,78.0 121.6,78.8 121.8,79.7 122.0,80.6 122.3,81.5 122.5,82.3 122.7,83.2 123.0,84.1 123.2,85.0 123.4,85.9 123.6,86.7 123.9,87.6 124.1,88.5 124.3,89.4 124.6,90.3 124.8,91.2 125.0,92.0 125.3,92.9 125.5,93.8 125.7,94.7 126.0,95.5 126.2,96.4 126.4,97.3 126.7,98.1 126.9,99.0 127.1,99.9 127.4,100.7 127.6,101.5 127.8,102.4 128.1,103.2 128.3,104.1 128.5,104.9 128.8,105.7 129.0,106.5 129.2,107.3 129.4,108.1 129.7,108.9 129.9,109.7 130.1,110.5 130.4,111.2 130.6,112.0 130.8,112.8 131.1,113.5 131.3,114.2 131.5,115.0 131.8,115.7 132.0,116.4 132.2,117.1 132.5,117.8 132.7,118.5 132.9,119.2 133.2,119.8 133.4,120.5 133.6,121.1 133.9,121.8 134.1,122.4 134.3,123.0 134.6,123.6 134.8,124.2 135.0,124.8 135.2,125.4 135.5,125.9 135.7,126.5 135.9,127.0 136.2,127.6 136.4,128.1 136.6,128.6 136.9,129.1 137.1,129.6 137.3,130.0 137.6,130.5 137.8,130.9 138.0,131.4 138.3,131.8 138.5,132.2 138.7,132.6 139.0,133.0 139.2,133.4 139.4,133.7 139.7,134.1 139.9,134.4 140.1,134.8 140.4,135.1 140.6,135.4 140.8,135.7 141.0,135.9 141.3,136.2 141.5,136.5 141.7,136.7 142.0,136.9 142.2,137.2 142.4,137.4 142.7,137.6 142.9,137.8 143.1,137.9 143.4,138.1 143.6,138.2 143.8,138.4 144.1,138.5 144.3,138.6 144.5,138.7 144.8,138.8 145.0,138.9 145.2,139.0 145.5,139.0 145.7,139.1 145.9,139.1 146.2,139.1 146.4,139.1 146.6,139.1 146.8,139.1 147.1,139.1 147.3,139.1 147.5,139.0 147.8,139.0 148.0,138.9 148.2,138.9 148.5,138.8 148.7,138.7 148.9,138.6 149.2,138.5 149.4,138.4 149.6,138.2 149.9,138.1 150.1,138.0 150.3,137.8 150.6,137.6 150.8,137.5 151.0,137.3 151.3,137.1 151.5,136.9 151.7,136.7 152.0,136.5 152.2,136.3 152.4,136.1 152.6,135.8 152.9,135.6 153.1,135.3 153.3,135.1 153.6,134.8 153.8,134.5 154.0,134.3 154.3,134.0 154.5,133.7 154.7,133.4 155.0,133.1 155.2,132.8 155.4,132.5 155.7,132.2 155.9,131.9 156.1,131.5 156.4,131.2 156.6,130.9 156.8,130.5 157.1,130.2 157.3,129.8 157.5,129.5 157.8,129.1 158.0,128.8 158.2,128.4 158.4,128.0 158.7,127.7 158.9,127.3 159.1,126.9 159.4,126.5 159.6,126.2 159.8,125.8 160.1,125.4 160.3,125.0 160.5,124.6 160.8,124.2 161.0,123.8 161.2,123.4 161.5,123.0 161.7,122.7 161.9,122.3 162.2,121.9 162.4,121.5 162.6,121.1 162.9,120.7 163.1,120.3 163.3,119.9 163.6,119.5 163.8,119.1 164.0,118.7 164.2,118.3 164.5,117.9 164.7,117.5 164.9,117.1 165.2,116.7 165.4,116.3 165.6,115.9 165.9,115.5 166.1,115.1 166.3,114.7 166.6,114.4 166.8,114.0 167.0,113.6 167.3,113.2 167.5,112.8 167.7,112.5 168.0,112.1 168.2,111.7 168.4,111.3 168.7,111.0 168.9,110.6 169.1,110.3 169.4,109.9 169.6,109.6 169.8,109.2 170.0,108.9 170.3,108.5 170.5,108.2 170.7,107.9 171.0,107.5 171.2,107.2 171.4,106.9 171.7,106.6 171.9,106.3 172.1,106.0 172.4,105.6 172.6,105.3 172.8,105.1 173.1,104.8 173.3,104.5 173.5,104.2 173.8,103.9 174.0,103.6 174.2,103.4 174.5,103.1 174.7,102.9 174.9,102.6 175.2,102.4 175.4,102.1 175.6,101.9 175.8,101.6 176.1,101.4 176.3,101.2 176.5,101.0 176.8,100.8 177.0,100.6 177.2,100.4 177.5,100.2 177.7,100.0 177.9,99.8 178.2,99.6 178.4,99.4 178.6,99.3 178.9,99.1 179.1,98.9 179.3,98.8 179.6,98.6 179.8,98.5 180.0,98.4 180.3,98.2 180.5,98.1 180.7,98.0 181.0,97.9 181.2,97.8 181.4,97.7 181.6,97.6 181.9,97.5 182.1,97.4 182.3,97.3 182.6,97.2 182.8,97.2 183.0,97.1 183.3,97.0 183.5,97.0 183.7,96.9 184.0,96.9 184.2,96.8 184.4,96.8 184.7,96.8 184.9,96.8 185.1,96.7 185.4,96.7 185.6,96.7 185.8,96.7 186.1,96.7 186.3,96.7 186.5,96.7 186.8,96.7 187.0,96.7 187.2,96.8 187.4,96.8 187.7,96.8 187.9,96.9 188.1,96.9 188.4,97.0 188.6,97.0 188.8,97.1 189.1,97.1 189.3,97.2 189.5,97.2 189.8,97.3 190.0,97.4 190.2,97.5 190.5,97.6 190.7,97.6 190.9,97.7 191.2,97.8 191.4,97.9 191.6,98.0 191.9,98.1 192.1,98.2 192.3,98.3 192.6,98.4 192.8,98.6 193.0,98.7 193.2,98.8 193.5,98.9 193.7,99.1 193.9,99.2 194.2,99.3 194.4,99.5 194.6,99.6 194.9,99.7 195.1,99.9 195.3,100.0 195.6,100.2 195.8,100.3 196.0,100.5 196.3,100.6 196.5,100.8 196.7,100.9 197.0,101.1 197.2,101.3 197.4,101.4 197.7,101.6 197.9,101.7 198.1,101.9 198.4,102.1 198.6,102.3 198.8,102.4 199.0,102.6 199.3,102.8 199.5,102.9 199.7,103.1 200.0,103.3 200.2,103.5 200.4,103.6 200.7,103.8 200.9,104.0 201.1,104.2 201.4,104.4 201.6,104.5 201.8,104.7 202.1,104.9 202.3,105.1 202.5,105.3 202.8,105.4 203.0,105.6 203.2,105.8 203.5,106.0 203.7,106.2 203.9,106.3 204.2,106.5 204.4,106.7 204.6,106.9 204.8,107.1 205.1,107.2 205.3,107.4 205.5,107.6 205.8,107.8 206.0,107.9 206.2,108.1 206.5,108.3 206.7,108.4 206.9,108.6 207.2,108.8 207.4,109.0 207.6,109.1 207.9,109.3 208.1,109.4 208.3,109.6 208.6,109.8 208.8,109.9 209.0,110.1 209.3,110.2 209.5,110.4 209.7,110.6 210.0,110.7 210.2,110.9 210.4,111.0 210.6,111.1 210.9,111.3 211.1,111.4 211.3,111.6 211.6,111.7 211.8,111.9 212.0,112.0 212.3,112.1 212.5,112.2 212.7,112.4 213.0,112.5 213.2,112.6 213.4,112.8 213.7,112.9 213.9,113.0 214.1,113.1 214.4,113.2 214.6,113.3 214.8,113.4 215.1,113.5 215.3,113.7 215.5,113.8 215.8,113.9 216.0,113.9 216.2,114.0 216.4,114.1 216.7,114.2 216.9,114.3 217.1,114.4 217.4,114.5 217.6,114.6 217.8,114.6 218.1,114.7 218.3,114.8 218.5,114.9 218.8,114.9 219.0,115.0 219.2,115.1 219.5,115.1 219.7,115.2 219.9,115.2 220.2,115.3 220.4,115.3 220.6,115.4 220.9,115.4 221.1,115.5 221.3,115.5 221.6,115.6 221.8,115.6 222.0,115.6 222.2,115.7 222.5,115.7 222.7,115.7 222.9,115.7 223.2,115.8 223.4,115.8 223.6,115.8 223.9,115.8 224.1,115.8 224.3,115.8 224.6,115.8 224.8,115.9 225.0,115.9 225.3,115.9 225.5,115.9 225.7,115.9 226.0,115.9 226.2,115.8 226.4,115.8 226.7,115.8 226.9,115.8 227.1,115.8 227.4,115.8 227.6,115.8 227.8,115.7 228.0,115.7 228.3,115.7 228.5,115.7 228.7,115.6 229.0,115.6 229.2,115.6 229.4,115.5 229.7,115.5 229.9,115.5 230.1,115.4 230.4,115.4 230.6,115.3 230.8,115.3 231.1,115.3 231.3,115.2 231.5,115.2 231.8,115.1 232.0,115.1 232.2,115.0 232.5,115.0 232.7,114.9 232.9,114.8 233.2,114.8 233.4,114.7 233.6,114.7 233.8,114.6 234.1,114.5 234.3,114.5 234.5,114.4 234.8,114.3 235.0,114.3 235.2,114.2 235.5,114.1 235.7,114.1 235.9,114.0 236.2,113.9 236.4,113.9 236.6,113.8 236.9,113.7 237.1,113.6 237.3,113.6 237.6,113.5 237.8,113.4 238.0,113.3 238.3,113.3 238.5,113.2 238.7,113.1 239.0,113.0 239.2,112.9 239.4,112.9 239.6,112.8 239.9,112.7 240.1,112.6 240.3,112.5 240.6,112.5 240.8,112.4 241.0,112.3 241.3,112.2 241.5,112.1 241.7,112.1 242.0,112.0 242.2,111.9 242.4,111.8 242.7,111.7 242.9,111.7 243.1,111.6 243.4,111.5 243.6,111.4 243.8,111.3 244.1,111.2 244.3,111.2 244.5,111.1 244.8,111.0 245.0,110.9 245.2,110.9 245.4,110.8 245.7,110.7 245.9,110.6 246.1,110.5 246.4,110.5 246.6,110.4 246.8,110.3 247.1,110.2 247.3,110.2 247.5,110.1 247.8,110.0 248.0,109.9 248.2,109.9 248.5,109.8 248.7,109.7 248.9,109.7 249.2,109.6 249.4,109.5 249.6,109.5 249.9,109.4 250.1,109.3 250.3,109.3 250.6,109.2 250.8,109.1 251.0,109.1 251.2,109.0 251.5,108.9 251.7,108.9 251.9,108.8 252.2,108.8 252.4,108.7 252.6,108.7 252.9,108.6 253.1,108.5 253.3,108.5 253.6,108.4 253.8,108.4 254.0,108.3 254.3,108.3 254.5,108.2 254.7,108.2 255.0,108.2 255.2,108.1 255.4,108.1 255.7,108.0 255.9,108.0 256.1,107.9 256.4,107.9 256.6,107.9 256.8,107.8 257.0,107.8 257.3,107.8 257.5,107.7 257.7,107.7 258.0,107.7 258.2,107.6 258.4,107.6 258.7,107.6 258.9,107.5 259.1,107.5 259.4,107.5 259.6,107.5 259.8,107.4 260.1,107.4 260.3,107.4 260.5,107.4 260.8,107.4 261.0,107.3 261.2,107.3 261.5,107.3 261.7,107.3 261.9,107.3 262.2,107.3 262.4,107.3 262.6,107.3 262.8,107.2 263.1,107.2 263.3,107.2 263.5,107.2 263.8,107.2 264.0,107.2 264.2,107.2 264.5,107.2 264.7,107.2 264.9,107.2 265.2,107.2 265.4,107.2 265.6,107.2 265.9,107.2 266.1,107.2 266.3,107.2 266.6,107.2 266.8,107.2 267.0,107.3 267.3,107.3 267.5,107.3 267.7,107.3 268.0,107.3 268.2,107.3 268.4,107.3 268.6,107.3 268.9,107.4 269.1,107.4 269.3,107.4 269.6,107.4 269.8,107.4 270.0,107.4 270.3,107.5 270.5,107.5 270.7,107.5 271.0,107.5 271.2,107.6 271.4,107.6 271.7,107.6 271.9,107.6 272.1,107.6 272.4,107.7 272.6,107.7 272.8,107.7 273.1,107.8 273.3,107.8 273.5,107.8 273.8,107.8 274.0,107.9 274.2,107.9 274.4,107.9 274.7,108.0 274.9,108.0 275.1,108.0 275.4,108.1 275.6,108.1 275.8,108.1 276.1,108.2 276.3,108.2 276.5,108.2 276.8,108.3 277.0,108.3 277.2,108.3 277.5,108.4 277.7,108.4 277.9,108.4 278.2,108.5 278.4,108.5 278.6,108.5 278.9,108.6 279.1,108.6 279.3,108.6 279.6,108.7 279.8,108.7 280.0,108.8 280.2,108.8 280.5,108.8 280.7,108.9 280.9,108.9 281.2,108.9 281.4,109.0 281.6,109.0 281.9,109.0 282.1,109.1 282.3,109.1 282.6,109.2 282.8,109.2 283.0,109.2 283.3,109.3 283.5,109.3 283.7,109.3 284.0,109.4 284.2,109.4 284.4,109.4 284.7,109.5 284.9,109.5 285.1,109.5 285.4,109.6 285.6,109.6 285.8,109.7 286.0,109.7 286.3,109.7 286.5,109.8 286.7,109.8 287.0,109.8 287.2,109.9 287.4,109.9 287.7,109.9 287.9,110.0 288.1,110.0 288.4,110.0 288.6,110.0 288.8,110.1 289.1,110.1 289.3,110.1 289.5,110.2 289.8,110.2 290.0,110.2 290.2,110.3 290.5,110.3 290.7,110.3 290.9,110.3 291.2,110.4 291.4,110.4 291.6,110.4 291.8,110.4 292.1,110.5 292.3,110.5 292.5,110.5 292.8,110.5 293.0,110.6 293.2,110.6 293.5,110.6 293.7,110.6 293.9,110.7 294.2,110.7 294.4,110.7 294.6,110.7 294.9,110.7 295.1,110.8 295.3,110.8 295.6,110.8 295.8,110.8 296.0,110.8 296.3,110.8 296.5,110.9 296.7,110.9 297.0,110.9 297.2,110.9 297.4,110.9 297.6,110.9 297.9,110.9 298.1,111.0 298.3,111.0 298.6,111.0 298.8,111.0 299.0,111.0 299.3,111.0 299.5,111.0 299.7,111.0 300.0,111.0 300.2,111.0 300.4,111.1 300.7,111.1 300.9,111.1 301.1,111.1 301.4,111.1 301.6,111.1 301.8,111.1 302.1,111.1 302.3,111.1 302.5,111.1 302.8,111.1 303.0,111.1 303.2,111.1 303.4,111.1 303.7,111.1 303.9,111.1 304.1,111.1 304.4,111.1 304.6,111.1 304.8,111.1 305.1,111.1 305.3,111.1 305.5,111.1 305.8,111.1 306.0,111.1 306.2,111.1 306.5,111.1 306.7,111.1 306.9,111.1 307.2,111.1 307.4,111.1 307.6,111.1 307.9,111.1 308.1,111.1 308.3,111.0 308.6,111.0 308.8,111.0 309.0,111.0 309.2,111.0 309.5,111.0 309.7,111.0 309.9,111.0 310.2,111.0 310.4,111.0 310.6,111.0 310.9,110.9 311.1,110.9 311.3,110.9 311.6,110.9 311.8,110.9 312.0,110.9 312.3,110.9 312.5,110.9 312.7,110.9 313.0,110.8 313.2,110.8 313.4,110.8 313.7,110.8 313.9,110.8 314.1,110.8 314.4,110.8 314.6,110.7 314.8,110.7 315.0,110.7 315.3,110.7 315.5,110.7 315.7,110.7 316.0,110.7 316.2,110.6 316.4,110.6 316.7,110.6 316.9,110.6 317.1,110.6 317.4,110.6 317.6,110.5 317.8,110.5 318.1,110.5 318.3,110.5 318.5,110.5 318.8,110.5 319.0,110.4 319.2,110.4 319.5,110.4 319.7,110.4 319.9,110.4 320.2,110.4 320.4,110.3 320.6,110.3 320.8,110.3 321.1,110.3 321.3,110.3 321.5,110.3 321.8,110.2 322.0,110.2 322.2,110.2 322.5,110.2 322.7,110.2 322.9,110.2 323.2,110.2 323.4,110.1 323.6,110.1 323.9,110.1 324.1,110.1 324.3,110.1 324.6,110.1 324.8,110.0 325.0,110.0 325.3,110.0 325.5,110.0 325.7,110.0 326.0,110.0 326.2,109.9 326.4,109.9 326.6,109.9 326.9,109.9 327.1,109.9 327.3,109.9 327.6,109.9 327.8,109.8 328.0,109.8 328.3,109.8 328.5,109.8 328.7,109.8 329.0,109.8 329.2,109.8 329.4,109.8 329.7,109.7 329.9,109.7 330.1,109.7 330.4,109.7 330.6,109.7 330.8,109.7 331.1,109.7 331.3,109.7 331.5,109.6 331.8,109.6 332.0,109.6 332.2,109.6 332.4,109.6 332.7,109.6 332.9,109.6 333.1,109.6 333.4,109.6 333.6,109.5 333.8,109.5 334.1,109.5 334.3,109.5 334.5,109.5 334.8,109.5 335.0,109.5 335.2,109.5 335.5,109.5 335.7,109.5 335.9,109.5 336.2,109.5 336.4,109.5 336.6,109.4 336.9,109.4 337.1,109.4 337.3,109.4 337.6,109.4 337.8,109.4 338.0,109.4 338.2,109.4 338.5,109.4 338.7,109.4 338.9,109.4 339.2,109.4 339.4,109.4 339.6,109.4 339.9,109.4 340.1,109.4 340.3,109.4 340.6,109.4 340.8,109.4 341.0,109.4 341.3,109.4 341.5,109.4 341.7,109.4 342.0,109.4 342.2,109.4 342.4,109.4 342.7,109.4 342.9,109.4 343.1,109.4 343.4,109.4 343.6,109.4 343.8,109.4 344.0,109.4 344.3,109.4 344.5,109.4 344.7,109.4 345.0,109.4 345.2,109.4 345.4,109.4 345.7,109.4 345.9,109.4 346.1,109.4 346.4,109.4 346.6,109.4 346.8,109.4 347.1,109.4 347.3,109.4 347.5,109.4 347.8,109.4 348.0,109.4 348.2,109.4 348.5,109.4 348.7,109.4 348.9,109.4 349.2,109.4 349.4,109.4 349.6,109.4 349.8,109.4 350.1,109.4 350.3,109.4 350.5,109.4 350.8,109.4 351.0,109.4 351.2,109.4 351.5,109.5 351.7,109.5 351.9,109.5 352.2,109.5 352.4,109.5 352.6,109.5 352.9,109.5 353.1,109.5 353.3,109.5 353.6,109.5 353.8,109.5 354.0,109.5 354.3,109.5 354.5,109.5 354.7,109.5 355.0,109.5 355.2,109.6 355.4,109.6 355.6,109.6 355.9,109.6 356.1,109.6 356.3,109.6 356.6,109.6 356.8,109.6 357.0,109.6 357.3,109.6 357.5,109.6 357.7,109.6 358.0,109.6 358.2,109.6 358.4,109.7 358.7,109.7 358.9,109.7 359.1,109.7 359.4,109.7 359.6,109.7 359.8,109.7 360.1,109.7 360.3,109.7 360.5,109.7 360.8,109.7 361.0,109.7 361.2,109.7 361.4,109.8 361.7,109.8 361.9,109.8 362.1,109.8 362.4,109.8 362.6,109.8 362.8,109.8 363.1,109.8 363.3,109.8 363.5,109.8 363.8,109.8 364.0,109.8 364.2,109.8 364.5,109.8 364.7,109.9 364.9,109.9 365.2,109.9 365.4,109.9 365.6,109.9 365.9,109.9 366.1,109.9 366.3,109.9 366.6,109.9 366.8,109.9 367.0,109.9 367.2,109.9 367.5,109.9 367.7,109.9 367.9,109.9 368.2,110.0 368.4,110.0 368.6,110.0 368.9,110.0 369.1,110.0 369.3,110.0 369.6,110.0 369.8,110.0 370.0,110.0 370.3,110.0 370.5,110.0 370.7,110.0 371.0,110.0 371.2,110.0 371.4,110.0 371.7,110.0 371.9,110.0 372.1,110.0 372.4,110.0 372.6,110.1 372.8,110.1 373.0,110.1 373.3,110.1 373.5,110.1 373.7,110.1 374.0,110.1 374.2,110.1 374.4,110.1 374.7,110.1 374.9,110.1 375.1,110.1 375.4,110.1 375.6,110.1 375.8,110.1 376.1,110.1 376.3,110.1 376.5,110.1 376.8,110.1 377.0,110.1 377.2,110.1 377.5,110.1 377.7,110.1 377.9,110.1 378.2,110.1 378.4,110.1 378.6,110.1 378.8,110.1 379.1,110.1 379.3,110.1 379.5,110.1 379.8,110.1 380.0,110.1 380.2,110.1 380.5,110.1 380.7,110.1 380.9,110.1 381.2,110.1 381.4,110.1 381.6,110.1 381.9,110.1 382.1,110.1 382.3,110.1 382.6,110.1 382.8,110.1 383.0,110.1 383.3,110.1 383.5,110.1 383.7,110.1 384.0,110.1 384.2,110.1 384.4,110.1 384.6,110.1 384.9,110.1 385.1,110.1 385.3,110.1 385.6,110.1 385.8,110.1 386.0,110.1 386.3,110.1 386.5,110.1 386.7,110.1 387.0,110.1 387.2,110.1 387.4,110.1 387.7,110.1 387.9,110.1 388.1,110.1 388.4,110.1 388.6,110.1 388.8,110.1 389.1,110.1 389.3,110.1 389.5,110.1 389.8,110.1 390.0,110.1 390.2,110.1 390.4,110.1 390.7,110.1 390.9,110.1 391.1,110.1 391.4,110.1 391.6,110.1 391.8,110.1 392.1,110.1 392.3,110.1 392.5,110.1 392.8,110.1 393.0,110.1 393.2,110.1 393.5,110.1 393.7,110.1 393.9,110.1 394.2,110.1 394.4,110.1 394.6,110.1 394.9,110.1 395.1,110.0 395.3,110.0 395.6,110.0 395.8,110.0 396.0,110.0 396.2,110.0 396.5,110.0 396.7,110.0 396.9,110.0 397.2,110.0 397.4,110.0 397.6,110.0 397.9,110.0 398.1,110.0 398.3,110.0 398.6,110.0 398.8,110.0 399.0,110.0 399.3,110.0 399.5,110.0 399.7,110.0 400.0,110.0 400.2,110.0 400.4,110.0 400.7,110.0 400.9,110.0 401.1,110.0 401.4,110.0 401.6,110.0 401.8,110.0 402.0,109.9 402.3,109.9 402.5,109.9 402.7,109.9 403.0,109.9 403.2,109.9 403.4,109.9 403.7,109.9 403.9,109.9 404.1,109.9 404.4,109.9 404.6,109.9 404.8,109.9 405.1,109.9 405.3,109.9 405.5,109.9 405.8,109.9 406.0,109.9 406.2,109.9 406.5,109.9 406.7,109.9 406.9,109.9 407.2,109.9 407.4,109.9 407.6,109.9 407.8,109.9 408.1,109.9 408.3,109.9 408.5,109.9 408.8,109.9 409.0,109.9 409.2,109.9 409.5,109.9 409.7,109.9 409.9,109.9 410.2,109.8 410.4,109.8 410.6,109.8 410.9,109.8 411.1,109.8 411.3,109.8 411.6,109.8 411.8,109.8 412.0,109.8 412.3,109.8 412.5,109.8 412.7,109.8 413.0,109.8 413.2,109.8 413.4,109.8 413.6,109.8 413.9,109.8 414.1,109.8 414.3,109.8 414.6,109.8 414.8,109.8 415.0,109.8 415.3,109.8 415.5,109.8 415.7,109.8 416.0,109.8 416.2,109.8 416.4,109.8 416.7,109.8 416.9,109.8 417.1,109.8 417.4,109.8 417.6,109.8 417.8,109.8 418.1,109.8 418.3,109.8 418.5,109.8 418.8,109.8 419.0,109.8 419.2,109.8 419.4,109.8 419.7,109.8 419.9,109.8 420.1,109.8 420.4,109.8 420.6,109.8 420.8,109.8 421.1,109.8 421.3,109.8 421.5,109.8 421.8,109.8 422.0,109.8 422.2,109.8 422.5,109.8 422.7,109.8 422.9,109.8 423.2,109.8 423.4,109.8 423.6,109.8 423.9,109.8 424.1,109.8 424.3,109.8 424.6,109.8 424.8,109.8 425.0,109.8 425.2,109.8 425.5,109.8 425.7,109.8 425.9,109.8 426.2,109.8 426.4,109.8 426.6,109.8 426.9,109.8 427.1,109.8 427.3,109.8 427.6,109.8 427.8,109.8 428.0,109.8 428.3,109.8 428.5,109.8 428.7,109.8 429.0,109.8 429.2,109.8 429.4,109.8 429.7,109.8 429.9,109.8 430.1,109.8 430.4,109.8 430.6,109.8 430.8,109.8 431.0,109.8 431.3,109.8 431.5,109.8 431.7,109.8 432.0,109.8 432.2,109.8 432.4,109.8 432.7,109.8 432.9,109.8 433.1,109.8 433.4,109.8 433.6,109.8 433.8,109.8 434.1,109.8 434.3,109.8 434.5,109.8 434.8,109.8 435.0,109.8 435.2,109.8 435.5,109.8 435.7,109.8 435.9,109.8 436.2,109.8 436.4,109.8 436.6,109.8 436.8,109.8 437.1,109.8 437.3,109.9 437.5,109.9 437.8,109.9 438.0,109.9 438.2,109.9 438.5,109.9 438.7,109.9 438.9,109.9 439.2,109.9 439.4,109.9 439.6,109.9 439.9,109.9 440.1,109.9 440.3,109.9 440.6,109.9 440.8,109.9 441.0,109.9 441.3,109.9 441.5,109.9 441.7,109.9 442.0,109.9 442.2,109.9 442.4,109.9 442.6,109.9 442.9,109.9 443.1,109.9 443.3,109.9 443.6,109.9 443.8,109.9 444.0,109.9 444.3,109.9 444.5,109.9 444.7,109.9 445.0,109.9 445.2,109.9 445.4,109.9 445.7,109.9 445.9,109.9 446.1,109.9 446.4,109.9 446.6,109.9 446.8,109.9 447.1,109.9 447.3,109.9 447.5,109.9 447.8,109.9 448.0,109.9 448.2,109.9 448.4,109.9 448.7,109.9 448.9,109.9 449.1,109.9 449.4,109.9 449.6,109.9 449.8,109.9 450.1,109.9 450.3,109.9 450.5,109.9 450.8,109.9 451.0,109.9 451.2,109.9 451.5,109.9 451.7,109.9 451.9,109.9 452.2,109.9 452.4,109.9 452.6,109.9 452.9,109.9 453.1,109.9 453.3,109.9 453.6,109.9 453.8,109.9 454.0,109.9 454.2,109.9 454.5,109.9 454.7,109.9 454.9,109.9 455.2,109.9 455.4,109.9 455.6,109.9 455.9,109.9 456.1,109.9 456.3,109.9 456.6,109.9 456.8,109.9 457.0,109.9 457.3,109.9 457.5,109.9 457.7,109.9 458.0,109.9 458.2,109.9 458.4,109.9 458.7,109.9 458.9,109.9 459.1,109.9 459.4,109.9 459.6,109.9 459.8,109.9 460.0,109.9 460.3,110.0 460.5,110.0 460.7,110.0 461.0,110.0 461.2,110.0 461.4,110.0 461.7,110.0 461.9,110.0 462.1,110.0 462.4,110.0 462.6,110.0 462.8,110.0 463.1,110.0 463.3,109.9 463.5,109.9 463.8,109.9 464.0,109.9 464.2,109.9 464.5,109.9 464.7,109.9 464.9,109.9 465.2,109.9 465.4,109.9 465.6,109.9 465.8,109.9 466.1,109.9 466.3,109.9 466.5,109.9 466.8,109.9 467.0,109.9 467.2,109.9 467.5,109.9 467.7,109.9 467.9,109.9 468.2,109.9 468.4,109.9 468.6,109.9 468.9,109.9 469.1,109.9 469.3,109.9 469.6,109.9 469.8,109.9 470.0,109.9 470.3,109.9 470.5,109.9 470.7,109.9 471.0,109.9 471.2,109.9 471.4,109.9 471.6,109.9 471.9,109.9 472.1,109.9 472.3,109.9 472.6,109.9 472.8,109.9 473.0,109.9 473.3,109.9 473.5,109.9 473.7,109.9 474.0,109.9 474.2,109.9 474.4,109.9 474.7,109.9 474.9,109.9 475.1,109.9 475.4,109.9 475.6,109.9 475.8,109.9 476.1,109.9 476.3,109.9 476.5,109.9 476.8,109.9 477.0,109.9 477.2,109.9 477.4,109.9 477.7,109.9 477.9,109.9 478.1,109.9 478.4,109.9 478.6,109.9 478.8,109.9 479.1,109.9 479.3,109.9 479.5,109.9 479.8,109.9 480.0,109.9 480.2,109.9 480.5,109.9 480.7,109.9 480.9,109.9 481.2,109.9 481.4,109.9 481.6,109.9 481.9,109.9 482.1,109.9 482.3,109.9 482.6,109.9 482.8,109.9 483.0,109.9 483.2,109.9 483.5,109.9 483.7,109.9 483.9,109.9 484.2,109.9 484.4,109.9 484.6,109.9 484.9,109.9 485.1,109.9 485.3,109.9 485.6,109.9 485.8,109.9 486.0,109.9 486.3,109.9 486.5,109.9 486.7,109.9 487.0,109.9 487.2,109.9 487.4,109.9 487.7,109.9 487.9,109.9 488.1,109.9 488.4,109.9 488.6,109.9 488.8,109.9 489.0,109.9 489.3,109.9 489.5,109.9 489.7,109.9 490.0,109.9 490.2,109.9 490.4,109.9 490.7,109.9 490.9,109.9 491.1,109.9 491.4,109.9 491.6,109.9 491.8,109.9 492.1,109.9 492.3,109.9 492.5,109.9 492.8,109.9 493.0,109.9 493.2,109.9 493.5,109.9 493.7,109.9 493.9,109.9 494.2,109.9 494.4,109.9 494.6,109.9 494.8,109.9 495.1,109.9 495.3,109.9 495.5,109.9 495.8,109.9 496.0,109.9 496.2,109.9 496.5,109.9 496.7,109.9 496.9,109.9 497.2,109.9 497.4,109.9 497.6,109.9 497.9,109.9 498.1,109.9 498.3,109.9 498.6,109.9 498.8,109.9 499.0,109.9 499.3,109.9 499.5,109.9 499.7,109.9 500.0,109.9 500.2,109.9 500.4,109.9 500.6,109.9 500.9,109.9 501.1,109.9 501.3,109.9 501.6,109.9 501.8,109.9 502.0,109.9 502.3,109.9 502.5,109.9 502.7,109.9 503.0,109.9 503.2,109.9 503.4,109.9 503.7,109.9 503.9,109.9 504.1,109.9 504.4,109.9 504.6,109.9 504.8,109.9 505.1,109.9 505.3,109.9 505.5,109.9 505.8,109.9 506.0,109.9 506.2,109.9 506.4,109.9 506.7,109.9 506.9,109.9 507.1,109.9 507.4,109.9 507.6,109.9 507.8,109.9 508.1,109.9 508.3,109.9 508.5,109.9 508.8,109.9 509.0,109.9 509.2,109.9 509.5,109.9 509.7,109.9 509.9,109.9 510.2,109.9 510.4,109.9 510.6,109.9 510.9,109.9 511.1,109.9 511.3,109.9 511.6,109.9 511.8,109.9 512.0,109.9 512.2,109.9 512.5,109.9 512.7,109.9 512.9,109.9 513.2,109.9 513.4,109.9 513.6,109.9 513.9,109.9 514.1,109.9 514.3,109.9 514.6,109.9 514.8,109.9 515.0,109.9 515.3,109.9 515.5,109.9 515.7,109.9 516.0,109.9 516.2,109.9 516.4,109.9 516.7,109.9 516.9,109.9 517.1,109.9 517.4,109.9 517.6,109.9 517.8,109.9 518.0,109.9 518.3,109.9 518.5,109.9 518.7,109.9 519.0,109.9 519.2,109.9 519.4,109.9 519.7,109.9 519.9,109.9 520.1,109.9 520.4,109.9 520.6,109.9 520.8,109.9 521.1,109.9 521.3,109.9 521.5,109.9 521.8,109.9 522.0,109.9 522.2,109.9 522.5,109.9 522.7,109.9 522.9,109.9 523.2,109.9 523.4,109.9 523.6,109.9 523.8,109.9 524.1,109.9 524.3,109.9 524.5,109.9 524.8,109.9 525.0,109.9 525.2,109.9 525.5,109.9 525.7,109.9 525.9,109.9 526.2,109.9 526.4,109.9 526.6,109.9 526.9,109.9 527.1,109.9 527.3,109.9 527.6,109.9 527.8,109.9 528.0,109.9 528.3,109.9 528.5,109.9 528.7,109.9 529.0,109.9 529.2,109.9 529.4,109.9 529.6,109.9 529.9,109.9 530.1,109.9 530.3,109.9 530.6,109.9 530.8,109.9 531.0,109.9 531.3,109.9 531.5,109.9 531.7,109.9 532.0,109.9 532.2,109.9 532.4,109.9 532.7,109.9 532.9,109.9 533.1,109.9 533.4,109.9 533.6,109.9 533.8,109.9 534.1,109.9 534.3,109.9 534.5,109.9 534.8,109.9 535.0,109.9 535.2,109.9 535.4,109.9 535.7,109.9 535.9,109.9 536.1,109.9 536.4,109.9 536.6,109.9 536.8,109.9 537.1,109.9 537.3,109.9 537.5,109.9 537.8,109.9 538.0,109.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">body</text><polyline points="74.0,230.9 74.2,228.2 74.5,221.1 74.7,210.7 74.9,198.1 75.2,184.3 75.4,170.2 75.6,156.5 75.9,143.8 76.1,132.3 76.3,122.5 76.6,114.4 76.8,108.1 77.0,103.5 77.2,100.4 77.5,98.7 77.7,98.3 77.9,98.8 78.2,100.0 78.4,101.8 78.6,103.9 78.9,106.1 79.1,108.4 79.3,110.5 79.6,112.4 79.8,114.1 80.0,115.4 80.3,116.4 80.5,117.1 80.7,117.5 81.0,117.6 81.2,117.5 81.4,117.1 81.7,116.6 81.9,116.0 82.1,115.3 82.4,114.5 82.6,113.8 82.8,113.0 83.0,112.3 83.3,111.6 83.5,111.0 83.7,110.4 84.0,109.9 84.2,109.5 84.4,109.1 84.7,108.8 84.9,108.5 85.1,108.3 85.4,108.1 85.6,107.9 85.8,107.7 86.1,107.6 86.3,107.4 86.5,107.2 86.8,107.1 87.0,106.9 87.2,106.7 87.5,106.6 87.7,106.4 87.9,106.2 88.2,106.0 88.4,105.8 88.6,105.5 88.8,105.3 89.1,105.1 89.3,104.9 89.5,104.7 89.8,104.5 90.0,104.3 90.2,104.1 90.5,103.9 90.7,103.7 90.9,103.5 91.2,103.3 91.4,103.1 91.6,103.0 91.9,102.8 92.1,102.6 92.3,102.5 92.6,102.3 92.8,102.2 93.0,102.1 93.3,101.9 93.5,101.8 93.7,101.7 94.0,101.6 94.2,101.4 94.4,101.3 94.6,101.2 94.9,101.1 95.1,101.0 95.3,100.9 95.6,100.8 95.8,100.7 96.0,100.6 96.3,100.6 96.5,100.5 96.7,100.4 97.0,100.3 97.2,100.3 97.4,100.2 97.7,100.2 97.9,100.1 98.1,100.1 98.4,100.0 98.6,100.0 98.8,99.9 99.1,99.9 99.3,99.9 99.5,99.9 99.8,99.8 100.0,99.8 100.2,99.8 100.4,99.8 100.7,99.8 100.9,99.8 101.1,99.8 101.4,99.8 101.6,99.8 101.8,99.8 102.1,99.8 102.3,99.9 102.5,99.9 102.8,99.9 103.0,99.9 103.2,100.0 103.5,100.0 103.7,100.0 103.9,100.1 104.2,100.1 104.4,100.2 104.6,100.2 104.9,100.3 105.1,100.4 105.3,100.4 105.6,100.5 105.8,100.5 106.0,100.6 106.2,100.7 106.5,100.8 106.7,100.8 106.9,100.9 107.2,101.0 107.4,101.1 107.6,101.2 107.9,101.3 108.1,101.4 108.3,101.5 108.6,101.5 108.8,101.6 109.0,101.7 109.3,101.9 109.5,102.0 109.7,102.1 110.0,102.2 110.2,102.3 110.4,102.4 110.7,102.5 110.9,102.6 111.1,102.7 111.4,102.9 111.6,103.0 111.8,103.1 112.0,103.2 112.3,103.3 112.5,103.5 112.7,103.6 113.0,103.7 113.2,103.9 113.4,104.0 113.7,104.1 113.9,104.2 114.1,104.4 114.4,104.5 114.6,104.6 114.8,104.8 115.1,104.9 115.3,105.0 115.5,105.2 115.8,105.3 116.0,105.5 116.2,105.6 116.5,105.7 116.7,105.9 116.9,106.0 117.2,106.1 117.4,106.3 117.6,106.4 117.8,106.6 118.1,106.7 118.3,106.8 118.5,107.0 118.8,107.1 119.0,107.2 119.2,107.4 119.5,107.5 119.7,107.7 119.9,107.8 120.2,107.9 120.4,108.1 120.6,108.2 120.9,108.3 121.1,108.5 121.3,108.6 121.6,108.7 121.8,108.9 122.0,109.0 122.3,109.1 122.5,109.2 122.7,109.4 123.0,109.5 123.2,109.6 123.4,109.7 123.6,109.9 123.9,110.0 124.1,110.1 124.3,110.2 124.6,110.3 124.8,110.5 125.0,110.6 125.3,110.7 125.5,110.8 125.7,110.9 126.0,111.0 126.2,111.1 126.4,111.2 126.7,111.3 126.9,111.5 127.1,111.6 127.4,111.7 127.6,111.8 127.8,111.9 128.1,111.9 128.3,112.0 128.5,112.1 128.8,112.2 129.0,112.3 129.2,112.4 129.4,112.5 129.7,112.6 129.9,112.7 130.1,112.7 130.4,112.8 130.6,112.9 130.8,113.0 131.1,113.0 131.3,113.1 131.5,113.2 131.8,113.3 132.0,113.3 132.2,113.4 132.5,113.4 132.7,113.5 132.9,113.6 133.2,113.6 133.4,113.7 133.6,113.7 133.9,113.8 134.1,113.8 134.3,113.9 134.6,113.9 134.8,114.0 135.0,114.0 135.2,114.0 135.5,114.1 135.7,114.1 135.9,114.2 136.2,114.2 136.4,114.2 136.6,114.2 136.9,114.3 137.1,114.3 137.3,114.3 137.6,114.3 137.8,114.4 138.0,114.4 138.3,114.4 138.5,114.4 138.7,114.4 139.0,114.4 139.2,114.4 139.4,114.5 139.7,114.5 139.9,114.5 140.1,114.5 140.4,114.5 140.6,114.5 140.8,114.5 141.0,114.5 141.3,114.4 141.5,114.4 141.7,114.4 142.0,114.4 142.2,114.4 142.4,114.4 142.7,114.4 142.9,114.4 143.1,114.3 143.4,114.3 143.6,114.3 143.8,114.3 144.1,114.3 144.3,114.2 144.5,114.2 144.8,114.2 145.0,114.1 145.2,114.1 145.5,114.1 145.7,114.1 145.9,114.0 146.2,114.0 146.4,113.9 146.6,113.9 146.8,113.9 147.1,113.8 147.3,113.8 147.5,113.7 147.8,113.7 148.0,113.7 148.2,113.6 148.5,113.6 148.7,113.5 148.9,113.5 149.2,113.4 149.4,113.4 149.6,113.3 149.9,113.3 150.1,113.2 150.3,113.2 150.6,113.1 150.8,113.1 151.0,113.0 151.3,113.0 151.5,112.9 151.7,112.8 152.0,112.8 152.2,112.7 152.4,112.7 152.6,112.6 152.9,112.6 153.1,112.5 153.3,112.4 153.6,112.4 153.8,112.3 154.0,112.3 154.3,112.2 154.5,112.1 154.7,112.1 155.0,112.0 155.2,112.0 155.4,111.9 155.7,111.8 155.9,111.8 156.1,111.7 156.4,111.6 156.6,111.6 156.8,111.5 157.1,111.5 157.3,111.4 157.5,111.3 157.8,111.3 158.0,111.2 158.2,111.1 158.4,111.1 158.7,111.0 158.9,111.0 159.1,110.9 159.4,110.8 159.6,110.8 159.8,110.7 160.1,110.7 160.3,110.6 160.5,110.5 160.8,110.5 161.0,110.4 161.2,110.4 161.5,110.3 161.7,110.2 161.9,110.2 162.2,110.1 162.4,110.1 162.6,110.0 162.9,110.0 163.1,109.9 163.3,109.8 163.6,109.8 163.8,109.7 164.0,109.7 164.2,109.6 164.5,109.6 164.7,109.5 164.9,109.5 165.2,109.4 165.4,109.4 165.6,109.3 165.9,109.3 166.1,109.2 166.3,109.2 166.6,109.1 166.8,109.1 167.0,109.1 167.3,109.0 167.5,109.0 167.7,108.9 168.0,108.9 168.2,108.8 168.4,108.8 168.7,108.8 168.9,108.7 169.1,108.7 169.4,108.6 169.6,108.6 169.8,108.6 170.0,108.5 170.3,108.5 170.5,108.5 170.7,108.4 171.0,108.4 171.2,108.4 171.4,108.4 171.7,108.3 171.9,108.3 172.1,108.3 172.4,108.2 172.6,108.2 172.8,108.2 173.1,108.2 173.3,108.1 173.5,108.1 173.8,108.1 174.0,108.1 174.2,108.1 174.5,108.0 174.7,108.0 174.9,108.0 175.2,108.0 175.4,108.0 175.6,108.0 175.8,107.9 176.1,107.9 176.3,107.9 176.5,107.9 176.8,107.9 177.0,107.9 177.2,107.9 177.5,107.9 177.7,107.9 177.9,107.9 178.2,107.9 178.4,107.9 178.6,107.8 178.9,107.8 179.1,107.8 179.3,107.8 179.6,107.8 179.8,107.8 180.0,107.8 180.3,107.8 180.5,107.8 180.7,107.8 181.0,107.9 181.2,107.9 181.4,107.9 181.6,107.9 181.9,107.9 182.1,107.9 182.3,107.9 182.6,107.9 182.8,107.9 183.0,107.9 183.3,107.9 183.5,107.9 183.7,107.9 184.0,108.0 184.2,108.0 184.4,108.0 184.7,108.0 184.9,108.0 185.1,108.0 185.4,108.0 185.6,108.1 185.8,108.1 186.1,108.1 186.3,108.1 186.5,108.1 186.8,108.1 187.0,108.2 187.2,108.2 187.4,108.2 187.7,108.2 187.9,108.2 188.1,108.3 188.4,108.3 188.6,108.3 188.8,108.3 189.1,108.4 189.3,108.4 189.5,108.4 189.8,108.4 190.0,108.5 190.2,108.5 190.5,108.5 190.7,108.5 190.9,108.6 191.2,108.6 191.4,108.6 191.6,108.6 191.9,108.7 192.1,108.7 192.3,108.7 192.6,108.7 192.8,108.8 193.0,108.8 193.2,108.8 193.5,108.8 193.7,108.9 193.9,108.9 194.2,108.9 194.4,109.0 194.6,109.0 194.9,109.0 195.1,109.0 195.3,109.1 195.6,109.1 195.8,109.1 196.0,109.1 196.3,109.2 196.5,109.2 196.7,109.2 197.0,109.3 197.2,109.3 197.4,109.3 197.7,109.3 197.9,109.4 198.1,109.4 198.4,109.4 198.6,109.5 198.8,109.5 199.0,109.5 199.3,109.5 199.5,109.6 199.7,109.6 200.0,109.6 200.2,109.6 200.4,109.7 200.7,109.7 200.9,109.7 201.1,109.8 201.4,109.8 201.6,109.8 201.8,109.8 202.1,109.9 202.3,109.9 202.5,109.9 202.8,109.9 203.0,110.0 203.2,110.0 203.5,110.0 203.7,110.0 203.9,110.0 204.2,110.1 204.4,110.1 204.6,110.1 204.8,110.1 205.1,110.2 205.3,110.2 205.5,110.2 205.8,110.2 206.0,110.2 206.2,110.3 206.5,110.3 206.7,110.3 206.9,110.3 207.2,110.3 207.4,110.4 207.6,110.4 207.9,110.4 208.1,110.4 208.3,110.4 208.6,110.5 208.8,110.5 209.0,110.5 209.3,110.5 209.5,110.5 209.7,110.5 210.0,110.5 210.2,110.6 210.4,110.6 210.6,110.6 210.9,110.6 211.1,110.6 211.3,110.6 211.6,110.6 211.8,110.7 212.0,110.7 212.3,110.7 212.5,110.7 212.7,110.7 213.0,110.7 213.2,110.7 213.4,110.7 213.7,110.7 213.9,110.7 214.1,110.7 214.4,110.8 214.6,110.8 214.8,110.8 215.1,110.8 215.3,110.8 215.5,110.8 215.8,110.8 216.0,110.8 216.2,110.8 216.4,110.8 216.7,110.8 216.9,110.8 217.1,110.8 217.4,110.8 217.6,110.8 217.8,110.8 218.1,110.8 218.3,110.8 218.5,110.8 218.8,110.8 219.0,110.8 219.2,110.8 219.5,110.8 219.7,110.8 219.9,110.8 220.2,110.8 220.4,110.8 220.6,110.8 220.9,110.8 221.1,110.8 221.3,110.8 221.6,110.8 221.8,110.8 222.0,110.8 222.2,110.8 222.5,110.8 222.7,110.8 222.9,110.8 223.2,110.8 223.4,110.8 223.6,110.8 223.9,110.8 224.1,110.8 224.3,110.8 224.6,110.7 224.8,110.7 225.0,110.7 225.3,110.7 225.5,110.7 225.7,110.7 226.0,110.7 226.2,110.7 226.4,110.7 226.7,110.7 226.9,110.7 227.1,110.7 227.4,110.6 227.6,110.6 227.8,110.6 228.0,110.6 228.3,110.6 228.5,110.6 228.7,110.6 229.0,110.6 229.2,110.6 229.4,110.6 229.7,110.5 229.9,110.5 230.1,110.5 230.4,110.5 230.6,110.5 230.8,110.5 231.1,110.5 231.3,110.5 231.5,110.4 231.8,110.4 232.0,110.4 232.2,110.4 232.5,110.4 232.7,110.4 232.9,110.4 233.2,110.4 233.4,110.4 233.6,110.3 233.8,110.3 234.1,110.3 234.3,110.3 234.5,110.3 234.8,110.3 235.0,110.3 235.2,110.2 235.5,110.2 235.7,110.2 235.9,110.2 236.2,110.2 236.4,110.2 236.6,110.2 236.9,110.2 237.1,110.1 237.3,110.1 237.6,110.1 237.8,110.1 238.0,110.1 238.3,110.1 238.5,110.1 238.7,110.1 239.0,110.0 239.2,110.0 239.4,110.0 239.6,110.0 239.9,110.0 240.1,110.0 240.3,110.0 240.6,110.0 240.8,110.0 241.0,109.9 241.3,109.9 241.5,109.9 241.7,109.9 242.0,109.9 242.2,109.9 242.4,109.9 242.7,109.9 242.9,109.9 243.1,109.8 243.4,109.8 243.6,109.8 243.8,109.8 244.1,109.8 244.3,109.8 244.5,109.8 244.8,109.8 245.0,109.8 245.2,109.8 245.4,109.7 245.7,109.7 245.9,109.7 246.1,109.7 246.4,109.7 246.6,109.7 246.8,109.7 247.1,109.7 247.3,109.7 247.5,109.7 247.8,109.7 248.0,109.6 248.2,109.6 248.5,109.6 248.7,109.6 248.9,109.6 249.2,109.6 249.4,109.6 249.6,109.6 249.9,109.6 250.1,109.6 250.3,109.6 250.6,109.6 250.8,109.6 251.0,109.6 251.2,109.6 251.5,109.6 251.7,109.5 251.9,109.5 252.2,109.5 252.4,109.5 252.6,109.5 252.9,109.5 253.1,109.5 253.3,109.5 253.6,109.5 253.8,109.5 254.0,109.5 254.3,109.5 254.5,109.5 254.7,109.5 255.0,109.5 255.2,109.5 255.4,109.5 255.7,109.5 255.9,109.5 256.1,109.5 256.4,109.5 256.6,109.5 256.8,109.5 257.0,109.5 257.3,109.5 257.5,109.5 257.7,109.5 258.0,109.5 258.2,109.5 258.4,109.5 258.7,109.5 258.9,109.5 259.1,109.5 259.4,109.5 259.6,109.5 259.8,109.5 260.1,109.5 260.3,109.5 260.5,109.5 260.8,109.5 261.0,109.5 261.2,109.5 261.5,109.5 261.7,109.5 261.9,109.5 262.2,109.5 262.4,109.5 262.6,109.5 262.8,109.5 263.1,109.5 263.3,109.5 263.5,109.5 263.8,109.5 264.0,109.5 264.2,109.5 264.5,109.5 264.7,109.5 264.9,109.5 265.2,109.5 265.4,109.5 265.6,109.5 265.9,109.5 266.1,109.6 266.3,109.6 266.6,109.6 266.8,109.6 267.0,109.6 267.3,109.6 267.5,109.6 267.7,109.6 268.0,109.6 268.2,109.6 268.4,109.6 268.6,109.6 268.9,109.6 269.1,109.6 269.3,109.6 269.6,109.6 269.8,109.6 270.0,109.6 270.3,109.6 270.5,109.6 270.7,109.6 271.0,109.7 271.2,109.7 271.4,109.7 271.7,109.7 271.9,109.7 272.1,109.7 272.4,109.7 272.6,109.7 272.8,109.7 273.1,109.7 273.3,109.7 273.5,109.7 273.8,109.7 274.0,109.7 274.2,109.7 274.4,109.7 274.7,109.7 274.9,109.7 275.1,109.8 275.4,109.8 275.6,109.8 275.8,109.8 276.1,109.8 276.3,109.8 276.5,109.8 276.8,109.8 277.0,109.8 277.2,109.8 277.5,109.8 277.7,109.8 277.9,109.8 278.2,109.8 278.4,109.8 278.6,109.8 278.9,109.8 279.1,109.9 279.3,109.9 279.6,109.9 279.8,109.9 280.0,109.9 280.2,109.9 280.5,109.9 280.7,109.9 280.9,109.9 281.2,109.9 281.4,109.9 281.6,109.9 281.9,109.9 282.1,109.9 282.3,109.9 282.6,109.9 282.8,109.9 283.0,109.9 283.3,109.9 283.5,109.9 283.7,110.0 284.0,110.0 284.2,110.0 284.4,110.0 284.7,110.0 284.9,110.0 285.1,110.0 285.4,110.0 285.6,110.0 285.8,110.0 286.0,110.0 286.3,110.0 286.5,110.0 286.7,110.0 287.0,110.0 287.2,110.0 287.4,110.0 287.7,110.0 287.9,110.0 288.1,110.0 288.4,110.0 288.6,110.0 288.8,110.0 289.1,110.0 289.3,110.0 289.5,110.0 289.8,110.0 290.0,110.0 290.2,110.0 290.5,110.1 290.7,110.1 290.9,110.1 291.2,110.1 291.4,110.1 291.6,110.1 291.8,110.1 292.1,110.1 292.3,110.1 292.5,110.1 292.8,110.1 293.0,110.1 293.2,110.1 293.5,110.1 293.7,110.1 293.9,110.1 294.2,110.1 294.4,110.1 294.6,110.1 294.9,110.1 295.1,110.1 295.3,110.1 295.6,110.1 295.8,110.1 296.0,110.1 296.3,110.1 296.5,110.1 296.7,110.1 297.0,110.1 297.2,110.1 297.4,110.1 297.6,110.1 297.9,110.1 298.1,110.1 298.3,110.1 298.6,110.1 298.8,110.1 299.0,110.1 299.3,110.1 299.5,110.1 299.7,110.1 300.0,110.1 300.2,110.1 300.4,110.1 300.7,110.1 300.9,110.1 301.1,110.1 301.4,110.1 301.6,110.1 301.8,110.1 302.1,110.1 302.3,110.1 302.5,110.1 302.8,110.1 303.0,110.1 303.2,110.1 303.4,110.1 303.7,110.1 303.9,110.1 304.1,110.1 304.4,110.1 304.6,110.1 304.8,110.1 305.1,110.1 305.3,110.1 305.5,110.1 305.8,110.1 306.0,110.1 306.2,110.1 306.5,110.0 306.7,110.0 306.9,110.0 307.2,110.0 307.4,110.0 307.6,110.0 307.9,110.0 308.1,110.0 308.3,110.0 308.6,110.0 308.8,110.0 309.0,110.0 309.2,110.0 309.5,110.0 309.7,110.0 309.9,110.0 310.2,110.0 310.4,110.0 310.6,110.0 310.9,110.0 311.1,110.0 311.3,110.0 311.6,110.0 311.8,110.0 312.0,110.0 312.3,110.0 312.5,110.0 312.7,110.0 313.0,110.0 313.2,110.0 313.4,110.0 313.7,110.0 313.9,110.0 314.1,110.0 314.4,110.0 314.6,110.0 314.8,110.0 315.0,110.0 315.3,110.0 315.5,110.0 315.7,110.0 316.0,109.9 316.2,109.9 316.4,109.9 316.7,109.9 316.9,109.9 317.1,109.9 317.4,109.9 317.6,109.9 317.8,109.9 318.1,109.9 318.3,109.9 318.5,109.9 318.8,109.9 319.0,109.9 319.2,109.9 319.5,109.9 319.7,109.9 319.9,109.9 320.2,109.9 320.4,109.9 320.6,109.9 320.8,109.9 321.1,109.9 321.3,109.9 321.5,109.9 321.8,109.9 322.0,109.9 322.2,109.9 322.5,109.9 322.7,109.9 322.9,109.9 323.2,109.9 323.4,109.9 323.6,109.9 323.9,109.9 324.1,109.9 324.3,109.9 324.6,109.9 324.8,109.9 325.0,109.9 325.3,109.9 325.5,109.9 325.7,109.9 326.0,109.9 326.2,109.9 326.4,109.9 326.6,109.8 326.9,109.8 327.1,109.8 327.3,109.8 327.6,109.8 327.8,109.8 328.0,109.8 328.3,109.8 328.5,109.8 328.7,109.8 329.0,109.8 329.2,109.8 329.4,109.8 329.7,109.8 329.9,109.8 330.1,109.8 330.4,109.8 330.6,109.8 330.8,109.8 331.1,109.8 331.3,109.8 331.5,109.8 331.8,109.8 332.0,109.8 332.2,109.8 332.4,109.8 332.7,109.8 332.9,109.8 333.1,109.8 333.4,109.8 333.6,109.8 333.8,109.8 334.1,109.8 334.3,109.8 334.5,109.8 334.8,109.8 335.0,109.8 335.2,109.8 335.5,109.8 335.7,109.8 335.9,109.8 336.2,109.8 336.4,109.8 336.6,109.8 336.9,109.8 337.1,109.8 337.3,109.8 337.6,109.8 337.8,109.8 338.0,109.8 338.2,109.8 338.5,109.8 338.7,109.8 338.9,109.8 339.2,109.8 339.4,109.8 339.6,109.8 339.9,109.8 340.1,109.8 340.3,109.8 340.6,109.8 340.8,109.8 341.0,109.8 341.3,109.8 341.5,109.8 341.7,109.8 342.0,109.8 342.2,109.8 342.4,109.8 342.7,109.8 342.9,109.8 343.1,109.8 343.4,109.8 343.6,109.8 343.8,109.8 344.0,109.8 344.3,109.8 344.5,109.8 344.7,109.8 345.0,109.8 345.2,109.8 345.4,109.8 345.7,109.8 345.9,109.8 346.1,109.8 346.4,109.8 346.6,109.8 346.8,109.8 347.1,109.8 347.3,109.8 347.5,109.8 347.8,109.8 348.0,109.8 348.2,109.8 348.5,109.8 348.7,109.8 348.9,109.8 349.2,109.8 349.4,109.8 349.6,109.8 349.8,109.9 350.1,109.9 350.3,109.9 350.5,109.9 350.8,109.9 351.0,109.9 351.2,109.9 351.5,109.9 351.7,109.9 351.9,109.9 352.2,109.9 352.4,109.9 352.6,109.9 352.9,109.9 353.1,109.9 353.3,109.9 353.6,109.9 353.8,109.9 354.0,109.9 354.3,109.9 354.5,109.9 354.7,109.9 355.0,109.9 355.2,109.9 355.4,109.9 355.6,109.9 355.9,109.9 356.1,109.9 356.3,109.9 356.6,109.9 356.8,109.9 357.0,109.9 357.3,109.9 357.5,109.9 357.7,109.9 358.0,109.9 358.2,109.9 358.4,109.9 358.7,109.9 358.9,109.9 359.1,109.9 359.4,109.9 359.6,109.9 359.8,109.9 360.1,109.9 360.3,109.9 360.5,109.9 360.8,109.9 361.0,109.9 361.2,109.9 361.4,109.9 361.7,109.9 361.9,109.9 362.1,109.9 362.4,109.9 362.6,109.9 362.8,109.9 363.1,109.9 363.3,109.9 363.5,109.9 363.8,109.9 364.0,109.9 364.2,109.9 364.5,109.9 364.7,109.9 364.9,109.9 365.2,109.9 365.4,109.9 365.6,109.9 365.9,109.9 366.1,109.9 366.3,109.9 366.6,109.9 366.8,109.9 367.0,109.9 367.2,109.9 367.5,109.9 367.7,109.9 367.9,109.9 368.2,109.9 368.4,109.9 368.6,109.9 368.9,109.9 369.1,109.9 369.3,109.9 369.6,109.9 369.8,109.9 370.0,109.9 370.3,109.9 370.5,109.9 370.7,109.9 371.0,109.9 371.2,109.9 371.4,109.9 371.7,109.9 371.9,109.9 372.1,109.9 372.4,109.9 372.6,109.9 372.8,109.9 373.0,109.9 373.3,109.9 373.5,109.9 373.7,109.9 374.0,109.9 374.2,109.9 374.4,109.9 374.7,109.9 374.9,109.9 375.1,109.9 375.4,109.9 375.6,109.9 375.8,109.9 376.1,109.9 376.3,109.9 376.5,109.9 376.8,109.9 377.0,109.9 377.2,109.9 377.5,109.9 377.7,109.9 377.9,109.9 378.2,109.9 378.4,109.9 378.6,109.9 378.8,109.9 379.1,109.9 379.3,109.9 379.5,109.9 379.8,109.9 380.0,109.9 380.2,109.9 380.5,109.9 380.7,109.9 380.9,109.9 381.2,109.9 381.4,109.9 381.6,109.9 381.9,109.9 382.1,109.9 382.3,109.9 382.6,109.9 382.8,109.9 383.0,109.9 383.3,109.9 383.5,109.9 383.7,109.9 384.0,109.9 384.2,109.9 384.4,109.9 384.6,109.9 384.9,109.9 385.1,109.9 385.3,109.9 385.6,109.9 385.8,109.9 386.0,109.9 386.3,109.9 386.5,109.9 386.7,109.9 387.0,109.9 387.2,109.9 387.4,109.9 387.7,109.9 387.9,109.9 388.1,109.9 388.4,109.9 388.6,109.9 388.8,109.9 389.1,109.9 389.3,109.9 389.5,109.9 389.8,109.9 390.0,109.9 390.2,109.9 390.4,109.9 390.7,109.9 390.9,109.9 391.1,109.9 391.4,109.9 391.6,109.9 391.8,109.9 392.1,109.9 392.3,109.9 392.5,109.9 392.8,109.9 393.0,109.9 393.2,109.9 393.5,109.9 393.7,109.9 393.9,109.9 394.2,109.9 394.4,109.9 394.6,109.9 394.9,109.9 395.1,109.9 395.3,109.9 395.6,109.9 395.8,109.9 396.0,109.9 396.2,109.9 396.5,109.9 396.7,109.9 396.9,109.9 397.2,109.9 397.4,109.9 397.6,109.9 397.9,109.9 398.1,109.9 398.3,109.9 398.6,109.9 398.8,109.9 399.0,109.9 399.3,109.9 399.5,109.9 399.7,109.9 400.0,109.9 400.2,109.9 400.4,109.9 400.7,109.9 400.9,109.9 401.1,109.9 401.4,109.9 401.6,109.9 401.8,109.9 402.0,109.9 402.3,109.9 402.5,109.9 402.7,109.9 403.0,109.9 403.2,109.9 403.4,109.9 403.7,109.9 403.9,109.9 404.1,109.9 404.4,109.9 404.6,109.9 404.8,109.9 405.1,109.9 405.3,109.9 405.5,109.9 405.8,109.9 406.0,109.9 406.2,109.9 406.5,109.9 406.7,109.9 406.9,109.9 407.2,109.9 407.4,109.9 407.6,109.9 407.8,109.9 408.1,109.9 408.3,109.9 408.5,109.9 408.8,109.9 409.0,109.9 409.2,109.9 409.5,109.9 409.7,109.9 409.9,109.9 410.2,109.9 410.4,109.9 410.6,109.9 410.9,109.9 411.1,109.9 411.3,109.9 411.6,109.9 411.8,109.9 412.0,109.9 412.3,109.9 412.5,109.9 412.7,109.9 413.0,109.9 413.2,109.9 413.4,109.9 413.6,109.9 413.9,109.9 414.1,109.9 414.3,109.9 414.6,109.9 414.8,109.9 415.0,109.9 415.3,109.9 415.5,109.9 415.7,109.9 416.0,109.9 416.2,109.9 416.4,109.9 416.7,109.9 416.9,109.9 417.1,109.9 417.4,109.9 417.6,109.9 417.8,109.9 418.1,109.9 418.3,109.9 418.5,109.9 418.8,109.9 419.0,109.9 419.2,109.9 419.4,109.9 419.7,109.9 419.9,109.9 420.1,109.9 420.4,109.9 420.6,109.9 420.8,109.9 421.1,109.9 421.3,109.9 421.5,109.9 421.8,109.9 422.0,109.9 422.2,109.9 422.5,109.9 422.7,109.9 422.9,109.9 423.2,109.9 423.4,109.9 423.6,109.9 423.9,109.9 424.1,109.9 424.3,109.9 424.6,109.9 424.8,109.9 425.0,109.9 425.2,109.9 425.5,109.9 425.7,109.9 425.9,109.9 426.2,109.9 426.4,109.9 426.6,109.9 426.9,109.9 427.1,109.9 427.3,109.9 427.6,109.9 427.8,109.9 428.0,109.9 428.3,109.9 428.5,109.9 428.7,109.9 429.0,109.9 429.2,109.9 429.4,109.9 429.7,109.9 429.9,109.9 430.1,109.9 430.4,109.9 430.6,109.9 430.8,109.9 431.0,109.9 431.3,109.9 431.5,109.9 431.7,109.9 432.0,109.9 432.2,109.9 432.4,109.9 432.7,109.9 432.9,109.9 433.1,109.9 433.4,109.9 433.6,109.9 433.8,109.9 434.1,109.9 434.3,109.9 434.5,109.9 434.8,109.9 435.0,109.9 435.2,109.9 435.5,109.9 435.7,109.9 435.9,109.9 436.2,109.9 436.4,109.9 436.6,109.9 436.8,109.9 437.1,109.9 437.3,109.9 437.5,109.9 437.8,109.9 438.0,109.9 438.2,109.9 438.5,109.9 438.7,109.9 438.9,109.9 439.2,109.9 439.4,109.9 439.6,109.9 439.9,109.9 440.1,109.9 440.3,109.9 440.6,109.9 440.8,109.9 441.0,109.9 441.3,109.9 441.5,109.9 441.7,109.9 442.0,109.9 442.2,109.9 442.4,109.9 442.6,109.9 442.9,109.9 443.1,109.9 443.3,109.9 443.6,109.9 443.8,109.9 444.0,109.9 444.3,109.9 444.5,109.9 444.7,109.9 445.0,109.9 445.2,109.9 445.4,109.9 445.7,109.9 445.9,109.9 446.1,109.9 446.4,109.9 446.6,109.9 446.8,109.9 447.1,109.9 447.3,109.9 447.5,109.9 447.8,109.9 448.0,109.9 448.2,109.9 448.4,109.9 448.7,109.9 448.9,109.9 449.1,109.9 449.4,109.9 449.6,109.9 449.8,109.9 450.1,109.9 450.3,109.9 450.5,109.9 450.8,109.9 451.0,109.9 451.2,109.9 451.5,109.9 451.7,109.9 451.9,109.9 452.2,109.9 452.4,109.9 452.6,109.9 452.9,109.9 453.1,109.9 453.3,109.9 453.6,109.9 453.8,109.9 454.0,109.9 454.2,109.9 454.5,109.9 454.7,109.9 454.9,109.9 455.2,109.9 455.4,109.9 455.6,109.9 455.9,109.9 456.1,109.9 456.3,109.9 456.6,109.9 456.8,109.9 457.0,109.9 457.3,109.9 457.5,109.9 457.7,109.9 458.0,109.9 458.2,109.9 458.4,109.9 458.7,109.9 458.9,109.9 459.1,109.9 459.4,109.9 459.6,109.9 459.8,109.9 460.0,109.9 460.3,109.9 460.5,109.9 460.7,109.9 461.0,109.9 461.2,109.9 461.4,109.9 461.7,109.9 461.9,109.9 462.1,109.9 462.4,109.9 462.6,109.9 462.8,109.9 463.1,109.9 463.3,109.9 463.5,109.9 463.8,109.9 464.0,109.9 464.2,109.9 464.5,109.9 464.7,109.9 464.9,109.9 465.2,109.9 465.4,109.9 465.6,109.9 465.8,109.9 466.1,109.9 466.3,109.9 466.5,109.9 466.8,109.9 467.0,109.9 467.2,109.9 467.5,109.9 467.7,109.9 467.9,109.9 468.2,109.9 468.4,109.9 468.6,109.9 468.9,109.9 469.1,109.9 469.3,109.9 469.6,109.9 469.8,109.9 470.0,109.9 470.3,109.9 470.5,109.9 470.7,109.9 471.0,109.9 471.2,109.9 471.4,109.9 471.6,109.9 471.9,109.9 472.1,109.9 472.3,109.9 472.6,109.9 472.8,109.9 473.0,109.9 473.3,109.9 473.5,109.9 473.7,109.9 474.0,109.9 474.2,109.9 474.4,109.9 474.7,109.9 474.9,109.9 475.1,109.9 475.4,109.9 475.6,109.9 475.8,109.9 476.1,109.9 476.3,109.9 476.5,109.9 476.8,109.9 477.0,109.9 477.2,109.9 477.4,109.9 477.7,109.9 477.9,109.9 478.1,109.9 478.4,109.9 478.6,109.9 478.8,109.9 479.1,109.9 479.3,109.9 479.5,109.9 479.8,109.9 480.0,109.9 480.2,109.9 480.5,109.9 480.7,109.9 480.9,109.9 481.2,109.9 481.4,109.9 481.6,109.9 481.9,109.9 482.1,109.9 482.3,109.9 482.6,109.9 482.8,109.9 483.0,109.9 483.2,109.9 483.5,109.9 483.7,109.9 483.9,109.9 484.2,109.9 484.4,109.9 484.6,109.9 484.9,109.9 485.1,109.9 485.3,109.9 485.6,109.9 485.8,109.9 486.0,109.9 486.3,109.9 486.5,109.9 486.7,109.9 487.0,109.9 487.2,109.9 487.4,109.9 487.7,109.9 487.9,109.9 488.1,109.9 488.4,109.9 488.6,109.9 488.8,109.9 489.0,109.9 489.3,109.9 489.5,109.9 489.7,109.9 490.0,109.9 490.2,109.9 490.4,109.9 490.7,109.9 490.9,109.9 491.1,109.9 491.4,109.9 491.6,109.9 491.8,109.9 492.1,109.9 492.3,109.9 492.5,109.9 492.8,109.9 493.0,109.9 493.2,109.9 493.5,109.9 493.7,109.9 493.9,109.9 494.2,109.9 494.4,109.9 494.6,109.9 494.8,109.9 495.1,109.9 495.3,109.9 495.5,109.9 495.8,109.9 496.0,109.9 496.2,109.9 496.5,109.9 496.7,109.9 496.9,109.9 497.2,109.9 497.4,109.9 497.6,109.9 497.9,109.9 498.1,109.9 498.3,109.9 498.6,109.9 498.8,109.9 499.0,109.9 499.3,109.9 499.5,109.9 499.7,109.9 500.0,109.9 500.2,109.9 500.4,109.9 500.6,109.9 500.9,109.9 501.1,109.9 501.3,109.9 501.6,109.9 501.8,109.9 502.0,109.9 502.3,109.9 502.5,109.9 502.7,109.9 503.0,109.9 503.2,109.9 503.4,109.9 503.7,109.9 503.9,109.9 504.1,109.9 504.4,109.9 504.6,109.9 504.8,109.9 505.1,109.9 505.3,109.9 505.5,109.9 505.8,109.9 506.0,109.9 506.2,109.9 506.4,109.9 506.7,109.9 506.9,109.9 507.1,109.9 507.4,109.9 507.6,109.9 507.8,109.9 508.1,109.9 508.3,109.9 508.5,109.9 508.8,109.9 509.0,109.9 509.2,109.9 509.5,109.9 509.7,109.9 509.9,109.9 510.2,109.9 510.4,109.9 510.6,109.9 510.9,109.9 511.1,109.9 511.3,109.9 511.6,109.9 511.8,109.9 512.0,109.9 512.2,109.9 512.5,109.9 512.7,109.9 512.9,109.9 513.2,109.9 513.4,109.9 513.6,109.9 513.9,109.9 514.1,109.9 514.3,109.9 514.6,109.9 514.8,109.9 515.0,109.9 515.3,109.9 515.5,109.9 515.7,109.9 516.0,109.9 516.2,109.9 516.4,109.9 516.7,109.9 516.9,109.9 517.1,109.9 517.4,109.9 517.6,109.9 517.8,109.9 518.0,109.9 518.3,109.9 518.5,109.9 518.7,109.9 519.0,109.9 519.2,109.9 519.4,109.9 519.7,109.9 519.9,109.9 520.1,109.9 520.4,109.9 520.6,109.9 520.8,109.9 521.1,109.9 521.3,109.9 521.5,109.9 521.8,109.9 522.0,109.9 522.2,109.9 522.5,109.9 522.7,109.9 522.9,109.9 523.2,109.9 523.4,109.9 523.6,109.9 523.8,109.9 524.1,109.9 524.3,109.9 524.5,109.9 524.8,109.9 525.0,109.9 525.2,109.9 525.5,109.9 525.7,109.9 525.9,109.9 526.2,109.9 526.4,109.9 526.6,109.9 526.9,109.9 527.1,109.9 527.3,109.9 527.6,109.9 527.8,109.9 528.0,109.9 528.3,109.9 528.5,109.9 528.7,109.9 529.0,109.9 529.2,109.9 529.4,109.9 529.6,109.9 529.9,109.9 530.1,109.9 530.3,109.9 530.6,109.9 530.8,109.9 531.0,109.9 531.3,109.9 531.5,109.9 531.7,109.9 532.0,109.9 532.2,109.9 532.4,109.9 532.7,109.9 532.9,109.9 533.1,109.9 533.4,109.9 533.6,109.9 533.8,109.9 534.1,109.9 534.3,109.9 534.5,109.9 534.8,109.9 535.0,109.9 535.2,109.9 535.4,109.9 535.7,109.9 535.9,109.9 536.1,109.9 536.4,109.9 536.6,109.9 536.8,109.9 537.1,109.9 537.3,109.9 537.5,109.9 537.8,109.9 538.0,109.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="144" y1="16" x2="166" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="172" y="20" font-size="13" class="text-ink">wheel</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">t (s)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">height (mm)</text></svg>
</div>

Undamped modes (200 kN/m tyre): bounce 1.49 Hz, hop 18.5 Hz. At ζ = 0.30: overshoot **53.5%**, inside 2% of the step after **1.69 s**.

<!-- table:cards -->

| eigenvalue | frequency (Hz) | modal ζ |
| --- | --- | --- |
| -2.34 ± 9.25i | 1.52 | 0.245 |
| -53.90 ± 100.74i | 18.18 | 0.472 |

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="overshoot (%) against ζ"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">24.5</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">44.7</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">65</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">85.3</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">106</text><polyline points="74.0,45.1 97.2,101.2 120.4,139.6 143.6,167.4 143.6,167.5 166.8,188.1 190.0,203.5 213.2,215.0 236.4,223.3 259.6,228.5 282.8,230.9 306.0,230.6 329.2,228.5 352.4,225.2 375.6,221.3 398.8,217.0 422.0,212.5 445.2,208.0 468.4,203.6 491.6,199.4 514.8,195.2 538.0,191.2" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">ζ</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">overshoot (%)</text></svg>
</div>

The smallest overshoot on the sweep is 28.8% at ζ = 0.9,
not zero: even at critical damping the body overshoots, because the road reaches it
through the damper as well as the spring, and the wheel arrives with its own hop.
Past the minimum the damper is stiff enough to tie body and wheel together; set ζ = 2
and the table shows what replaces the two modes: a pair bouncing on the tyre near
$\sqrt{k_t/(m_s + m_u)}$ = 4.0 Hz,
whose own damping ratio *falls* as $c$ rises, and real (overdamped) eigenvalues.
Set ζ = 0: overshoot near 100%, the undamped swing of §1.

</details>

</div>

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

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.problem.dynamics.forces` — `solvers/otkd/src/open_textbook/otkd/problem/dynamics.py:193`</summary>

Gravity, loads, and each spring row's tension plus its damping.

```python
def forces(
    problem: Problem,
    q: np.ndarray,
    qdot: np.ndarray,
    g: np.ndarray,
    theta: np.ndarray,
    loads: list[tuple[str, str, np.ndarray]] | None = None,
    gravity: np.ndarray | None = None,
) -> np.ndarray:
    """Gravity, applied loads, and the springs and dampers' internal forces."""
    model = problem.model
    dynamics = model.geometry.dynamics
    if dynamics is None:
        raise SolverError("this model has no `dynamics:` block, so it has no forces")
    force = np.zeros(problem.n)

    weight = np.asarray(dynamics.gravity if gravity is None else gravity, dtype=float)
    for body in problem.moving:
        numbers = dynamics.bodies.get(body)
        if numbers is None:
            raise SolverError(f"body {body!r} has no mass, so the model has no dynamics")
        block = _body_indices(problem, body)
        w, x, y, z = q[block][3:7]
        jv = _point_jacobian(_centre_of_mass(problem, numbers), w, x, y, z)
        force[block] += jv.T @ (numbers.mass * weight)

    for body, point, applied in loads or []:
        point_jac, _ = problem.point_derivatives(body, point)
        force += np.asarray(point_jac(*q, *g), dtype=float).reshape(3, problem.n).T @ np.asarray(applied)
        point_jac = None

    values = problem.evaluate(q, g, theta)
    jac = problem.jacobian(q, g, theta)
    for index, row in enumerate(problem.rows):
        if row.group != SPRING:
            continue
        joint, component = row.name.split(".", 1)
        compliance = problem.compliance(g).get((joint, component), 0.0)
        gradient = jac[index]
        tension = values[index] / compliance if compliance else 0.0
        damping = _damping(model, joint, component)
        force -= (tension + damping * float(gradient @ qdot)) * gradient
    return force
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When one damping ratio per mode breaks</summary>

- **Assumes:** the modes are well separated, so each keeps its own frequency and damping
- **When it fails:** a heavy damper couples body and wheel; the modes merge into a body-on-tyre mode whose damping falls as the damper stiffens
- **Check:** the eigenvalues of the first-order system, with modal damping $-\operatorname{Re}\lambda/|\lambda|$ per mode

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:4.24956156417558,&quot;tolerance&quot;:0.05}" markdown="1">

**Practice A (steps partly filled).** The projected quarter car drifts by 2.975e-03 J over 0.2 s at $h$ = 20 ms and 1.564e-04 J at 10 ms. Ratio $= E_{20}/E_{10} = \;?$, then $p = \log_2(\text{ratio})$. Enter $p$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

Ratio $= 19.0$, so $p = \log_2 19.0 = 4.25$: order 4, settling from above as the step shrinks (§3's table).

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1800.0,&quot;tolerance&quot;:5.0}" markdown="1">

**Practice B (with a hint).** A 300 kg body sits on a 30 kN/m wheel rate on a rigid tyre. What damper rate $c$ (N s/m) gives it a damping ratio of 0.3?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1.0" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$c = 2\zeta\sqrt{km} = 2 \times 0.3 \times 3000 = 1800$ N s/m.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

The damping ratio of one mass on a spring and damper is $\zeta = c / (2\sqrt{k m})$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

$\sqrt{30000 \times 300} = 3000$, so $c = 2 \times 0.3 \times 3000$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:11.273961880158856,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C (on your own).** At the far end of the swing the road pushes on the tyre with 6684 N. The car weighs 3110 N (g = 9.81 m/s²). What is the mass-weighted mean vertical acceleration of the car's bodies, in m/s²?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

Only gravity and the road act vertically, so $\sum m_b a_{b,z} = N - W$ and $\bar a = (N - W)/(W/g) = (6684 - 3110) / 317.0 = 11.27$ m/s², upwards: the car is being stopped at the bottom of its fall. §2 used the same balance to check $\lambda$.

</details>

</div>

## Mixed practice: which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** You want the quarter car's ride height at rest under its own weight. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q0" value="0"><span>Solve the static equilibrium directly</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q0" value="1"><span>Integrate with a damper until it stops moving</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q0" value="2"><span>Find the eigenvalues of the linearised model</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

At rest the accelerations vanish, so the state solves $f - \Phi_q^{\mathsf T}\lambda = 0$ with $\Phi = 0$: Newton on the KKT system (M02, M04), no time at all.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That works, slowly, and its answer depends on the damper and the stopping rule. The rest state is a root of the static equations: solve it directly.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Eigenvalues give the frequencies about a rest state; they presume you already have that state.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** You want the camber during the first 0.5 s after the wheel hits a kerb. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q1" value="0"><span>Time stepping the index-1 system with projection</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q1" value="1"><span>Eigenvalues of the linearised model</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q1" value="2"><span>A static sweep over travel</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A transient from a given start is an initial-value problem: RK4 on the saddle-point accelerations, projected each step (M06, §3), checked by its energy.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The modes say how fast it rings, not the camber at each instant of a large, nonlinear swing.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It gives camber as a function of travel, but not the travel as a function of time: that needs the masses.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** You want the spread of the body's overshoot when the damper rate varies by 15% across production. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q2" value="0"><span>One run at the mean damper rate</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q2" value="1"><span>Monte Carlo over the damper rate</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d82989404b-q2" value="2"><span>Least squares on the overshoot curve</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The overshoot at the mean rate is not the mean overshoot when the response curves, and one run has no spread.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The overshoot is a nonlinear function of $c$ (§5's sweep has a minimum), so sample the input distribution and average (M07).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A fit summarises a curve you already have; it does not propagate an input distribution into an output one.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Solve the static equilibrium directly.** At rest the accelerations vanish, so the state solves $f - \Phi_q^{\mathsf T}\lambda = 0$ with $\Phi = 0$: Newton on the KKT system (M02, M04), no time at all.

**2. Time stepping the index-1 system with projection.** A transient from a given start is an initial-value problem: RK4 on the saddle-point accelerations, projected each step (M06, §3), checked by its energy.

**3. Monte Carlo over the damper rate.** The overshoot is a nonlinear function of $c$ (§5's sweep has a minimum), so sample the input distribution and average (M07).

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s07 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s07 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s07 §3&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s07 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s07 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s07 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s07 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s07 §3&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The quarter car is $M\ddot q = f - \Phi_q^{\mathsf T}\lambda$ with $\Phi(q) = 0$. Why can an ODE solver not take it as it stands?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q0" value="0"><span>The equations are too stiff for an explicit method</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q0" value="1"><span>The mass matrix is singular</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q0" value="2"><span>No equation fixes the multiplier until the constraint is differentiated twice</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Stiffness is a spread of time scales. The rigid tyre removed the stiff mode; the obstacle here is structural, algebraic rows with no derivative in them.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$M$ is positive on every motion the linkage allows, and the saddle-point solve uses it there. What is missing is an equation that fixes $\lambda$, not an inverse of $M$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$\Phi(q) = 0$ contains no $\lambda$ and no $\ddot q$. Differentiate it twice to $\Phi_q\ddot q = \gamma$ and, with the dynamics, the saddle-point system fixes $\ddot q$ and $\lambda$ together: index 3 reduced to index 1.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Integrated with RK4 after index reduction and never projected, the quarter car's constraint residual grows over the run. Why does it grow at all?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q1" value="0"><span>The saddle-point solve returns inaccurate accelerations</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q1" value="1"><span>Only the constraint&#x27;s second derivative is enforced, so its errors stay</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q1" value="2"><span>Round-off in evaluating the constraints accumulates</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Each solve is accurate to round-off. The trouble is what the solve enforces: the second derivative of $\Phi$, not $\Phi$ itself.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$\Phi_q\ddot q = \gamma$ says $\ddot\Phi = 0$. Any error the integrator leaves in $\Phi$ or $\dot\Phi$ satisfies that too, so it stays and accumulates: drift.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Round-off is about $10^{-16}$ a step. The residual falls about sixteenfold when the step halves, which is the integration error of an order-4 method, not round-off.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Halving the RK4 step divides the quarter car's energy drift by about 16, but on M08's linear two-mass sketch it divides it by about 32. Why the difference?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q2" value="0"><span>The projection after each step costs one order</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q2" value="1"><span>Nonlinearity turns phase error into energy error</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q2" value="2"><span>The energy formula is only fourth-order accurate</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The run without projection shows the same order, about 4. The projection moves the state by the size of the local error and leaves the order alone.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

On a linear oscillator RK4's energy error is amplitude loss only, $(h\omega)^6/72$ a step, so order 5. A nonlinear linkage turns phase error into energy error, and the energy carries the method's own order.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Energy is evaluated exactly at a given state. The error is in the state the integrator hands it.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** otkd projects onto $\Phi(q) = 0$ and $\Phi_q\dot q = 0$ after every RK4 step. What does that buy?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q3" value="0"><span>A larger stable step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q3" value="1"><span>Exact conservation of energy</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q3" value="2"><span>The constraint held to round-off, without lowering the method&#x27;s order</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Stability is set by the fastest mode through $h\omega \le 2\sqrt 2$; projection does not move any eigenvalue.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The projected run still drifts in energy, at order 4 in the step. Projection restores the constraint, not the energy.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The correction is the size of the local error, so the order stays 4, and the linkage stays a linkage: a residual near $10^{-15}$ against $10^{-6}$ unprojected.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** otkd applies each body's inertia tensor without rotating it. Why does the quarter car still pass its energy test?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q4" value="0"><span>The integrator conserves the energy of the model it is given, right or wrong</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q4" value="1"><span>The error cancels over a full swing</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q4" value="2"><span>The chassis does not rotate, so no tensor is ever wrong</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The mass matrix, the velocity term and the energy all use the same unrotated tensor, so the run is a correct integration of a slightly wrong model. Energy verifies the integration, not the model.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The test takes the largest drift over the run, not an average, and the error is in the model's kinetic energy, not an oscillating integration error.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The chassis slides without turning, but the upright turns about 11 degrees and its rotational energy is off by about 0.4 per cent.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** The lower arm turns about 30 degrees on its hinge, yet the unrotated tensor gives its rotational energy exactly. Why?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q5" value="0"><span>Its angular velocity lies along the axis the rotation leaves fixed</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q5" value="1"><span>Its inertia tensor is diagonal</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q5" value="2"><span>Its inertia is too small to matter</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

With $R\omega = \omega$, $\omega^{\mathsf T} R I R^{\mathsf T}\omega = \omega^{\mathsf T} I \omega$. A body turning about one fixed axis never sees the missing rotation.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It is not quite (it has a product of inertia), and a diagonal tensor still changes under a rotation unless the rotation leaves $\omega$ alone.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Small would make the error small. The measured error is round-off, about $10^{-14}$ J, which is a structural zero, not a small number.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** Raise the damper of a two-mass quarter car well past critical. The body's overshoot of a road step

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q6" value="0"><span>rises again, because body and wheel lock together and bounce on the tyre</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q6" value="1"><span>levels off at its minimum value</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q6" value="2"><span>falls to zero, since past critical nothing overshoots</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The body-on-tyre mode near $\sqrt{k_t/(m_s + m_u)}$ appears and its modal damping falls as the damper stiffens. The overshoot has a minimum, near critical.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It does not level off: the coupled body-and-wheel mode loses damping as the damper stiffens, and the overshoot rises past the minimum.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is the one-mass oscillator. Here the damper links body to wheel, so a very stiff damper makes them one mass on the tyre spring, which nothing damps.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="7" markdown="1">

**8.** A run reports its energy drift as a fraction of the starting energy. Why is that fraction hard to compare between models?

<fieldset class="nb-options">
<legend class="sr-only">Question 8</legend>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q7" value="0"><span>The starting energy includes gravity measured from an arbitrary height</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q7" value="1"><span>Constrained systems do not conserve energy</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ff44c2c803-q7" value="2"><span>At rest the starting energy is zero</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c7" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c7" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ff44c2c803-c7" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Move $z = 0$ and the starting energy changes, the drift does not. Divide by an energy the motion exchanges, such as the peak kinetic energy, instead.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Ideal constraints do no work, so a frictionless linkage conserves energy; the projection is the only thing that moves it, by the integration error.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The kinetic part is zero at rest; the potential part is not, and its size depends on the datum.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. No equation fixes the multiplier until the constraint is differentiated twice.** $\Phi(q) = 0$ contains no $\lambda$ and no $\ddot q$. Differentiate it twice to $\Phi_q\ddot q = \gamma$ and, with the dynamics, the saddle-point system fixes $\ddot q$ and $\lambda$ together: index 3 reduced to index 1.

**2. Only the constraint's second derivative is enforced, so its errors stay.** $\Phi_q\ddot q = \gamma$ says $\ddot\Phi = 0$. Any error the integrator leaves in $\Phi$ or $\dot\Phi$ satisfies that too, so it stays and accumulates: drift.

**3. Nonlinearity turns phase error into energy error.** On a linear oscillator RK4's energy error is amplitude loss only, $(h\omega)^6/72$ a step, so order 5. A nonlinear linkage turns phase error into energy error, and the energy carries the method's own order.

**4. The constraint held to round-off, without lowering the method's order.** The correction is the size of the local error, so the order stays 4, and the linkage stays a linkage: a residual near $10^{-15}$ against $10^{-6}$ unprojected.

**5. The integrator conserves the energy of the model it is given, right or wrong.** The mass matrix, the velocity term and the energy all use the same unrotated tensor, so the run is a correct integration of a slightly wrong model. Energy verifies the integration, not the model.

**6. Its angular velocity lies along the axis the rotation leaves fixed.** With $R\omega = \omega$, $\omega^{\mathsf T} R I R^{\mathsf T}\omega = \omega^{\mathsf T} I \omega$. A body turning about one fixed axis never sees the missing rotation.

**7. rises again, because body and wheel lock together and bounce on the tyre.** The body-on-tyre mode near $\sqrt{k_t/(m_s + m_u)}$ appears and its modal damping falls as the damper stiffens. The overshoot has a minimum, near critical.

**8. The starting energy includes gravity measured from an arbitrary height.** Move $z = 0$ and the starting energy changes, the drift does not. Divide by an energy the motion exchanges, such as the peak kinetic energy, instead.

</details>

</div>

> **Keep these:**
>
> 1. A linkage with mass is $M\ddot q = f - \Phi_q^{\mathsf T}\lambda$, $\Phi = 0$: a DAE of index 3, and each multiplier is a force you can check with Newton's law.
> 2. Differentiate the constraint twice and solve one saddle-point system per stage; the reduced system holds only $\ddot\Phi = 0$, so it drifts at the method's order.
> 3. Project after each step: the constraint returns to round-off and RK4 keeps order 4.
> 4. On a nonlinear model RK4's energy error is order 4, not the linear sketch's 5; divide it by an energy the motion exchanges, not by a datum-dependent $E(0)$.
> 5. The energy test verifies the integration of the model you wrote, so a consistent error such as an unrotated tensor passes it; for the quarter car that error is tiny.
> 6. A damper moves each mode's eigenvalue to the left, but a stiff one locks body to wheel: overshoot has a minimum near critical, and the energy test is lost.

## Your connection

Name a simulation you trust because it conserves something. Which error would that conserved quantity be blind to?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $p \approx 4.2$ from a ratio of about 19: order 4 in the step.

**Practice B.** $c = 2\zeta\sqrt{km} = 1800$ N s/m.

**Practice C.** $(N - W)/(W/g)$, about 11.3 m/s² upwards.

**Mixed practice.** static equilibrium; time stepping with projection; Monte Carlo.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§2 Index reduction and the saddle-point solve**

- [Hairer and Wanner (1996), Solving Ordinary Differential Equations II](https://doi.org/10.1007/978-3-642-05221-7): the index of a differential-algebraic system, constrained mechanical systems, index reduction and the drift it causes, and projection back onto the constraints.
- [Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems](https://doi.org/10.1017/S0962492904000212): the block system for the acceleration and the multipliers: when it is nonsingular, and its inertia.

**§3 RK4, projection and the energy test**

- [Hairer, Lubich and Wanner (2006), Geometric Numerical Integration](https://doi.org/10.1007/3-540-30666-8): projection methods, first integrals, and why a non-symplectic method's energy error grows with time.

**§4 What the energy test cannot see**

- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): the mass matrix, the velocity-product term and the integrator (`docs/dynamics.md`).

**§5 What a damper would add**

- [Milliken and Milliken (1995), Race Car Vehicle Dynamics](https://www.sae.org/publications/books/content/r-146): ride frequencies, wheel rates and dampers from the vehicle engineer's side; further reading.

</details>

---

*Compiled from `notebooks/suspension/s07_mass_and_dampers.py` — run locally with `cd notebooks && uv run marimo edit suspension/s07_mass_and_dampers.py` for live Python scratch cells.*

**Back to the book:** [1.6 Mass and dampers](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
