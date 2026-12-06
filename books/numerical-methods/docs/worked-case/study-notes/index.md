---
title: "Study notes: Choosing the class"
kind: study-notes
generated_from: notebooks/methods/m08_choosing_the_class.py
source_hash: 03391a3c1100264d
---

:::figure study-notes

# M08 — Choosing the class: one suspension corner, five ways

The class of a problem is not printed on the mechanism. It is a property of how the
model was written down, and the method follows from the class. This notebook takes one
suspension corner from `solvers/otkd` and poses it five ways: a square nonlinear system,
an over-determined one, a rank-deficient one, a compliant one and a moving one. Then it
reads the symptoms of a wrong solve, and the evidence that an answer is right.

Book pages: *The class is a choice you make*, *The same corner, five ways*, *Saddle
point*, *When it goes wrong* and *Knowing the answer is right* in
`books/numerical-methods`. The solver numbers are otkd's own, run live and cached.

> **The question.** The same corner, the same parts. What decides whether you solve it with Newton, least squares, a KKT system or a time stepper, and how do you know the answer is right?

> **By the end you can:**
>
> - classify a model from its rows, unknowns and rank, and name the solve that follows
> - find a redundant row with the SVD, and say why it is not a zero singular value
> - write a compliant joint as a KKT saddle point, and trade it against a penalty
> - say why a stiff tyre spring sets an explicit time step, and what replacing it with a constraint buys
> - read a residual history as a diagnosis: linear, oscillating, stalled, singular
> - check an answer with a bound, a second method, a limit case and a conserved quantity
>
> **Assumes:** M01–M07: order, Newton, linear systems and the SVD, optimisation and KKT, eigenvalues and modes, equation classes and implicit steps, Monte Carlo.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-2ff6dd0eb2" data-nb-payload="{&quot;id&quot;:&quot;pred-2ff6dd0eb2&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §2&quot;}" markdown="1">

**Predict first.** Try first: the two-leg corner has 22 rows and 21 unknowns, and one row is redundant. Its Jacobian is a $22 \times 21$ matrix. How many of its singular values are zero?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-2ff6dd0eb2" value="0"><span>None</span></label>
  <label class="nb-option"><input type="radio" name="pred-2ff6dd0eb2" value="1"><span>One: the redundant row</span></label>
  <label class="nb-option"><input type="radio" name="pred-2ff6dd0eb2" value="2"><span>Two: one for the spare row, one for the free motion</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Rank 21 with 21 singular values leaves no zero. The spare row shows as a vector $u$ with $u^{\mathsf T} J = 0$: a combination of rows, not a singular value.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A $22 \times 21$ matrix has only $\min(22, 21) = 21$ singular values, and with rank 21 none is zero. The redundancy lives in the 22nd column of $U$, the left null space.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The free motion is closed by the driver row, so the right null space is empty too. Neither shows as a zero singular value of the full Jacobian.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: None.** Rank 21 with 21 singular values leaves no zero. The spare row shows as a vector $u$ with $u^{\mathsf T} J = 0$: a combination of rows, not a singular value.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m06 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §4&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Antithetic pairs average $f(U)$ and $f(1 - U)$. When do they reduce the variance per evaluation?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q0" value="0"><span>Always, because each pair is two samples</span></label>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q0" value="1"><span>When f is monotone, so the pair is negatively correlated</span></label>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q0" value="2"><span>When f is symmetric about one half</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A pair costs two evaluations. If $f(U)$ and $f(1-U)$ are uncorrelated the pair is exactly as good as two independent draws, no better.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The pair's variance is $\tfrac12(\sigma^2 + \mathrm{Cov})$; it beats two independent draws only when the covariance is negative, which monotone $f$ guarantees.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Then $f(1-U) = f(U)$, the correlation is $+1$, and each pair is one sample paid for twice: the variance per evaluation doubles.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** An explicit heat solve at fixed $r$ reaches $t = 1$. You halve $\Delta x$. The work grows by about

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q1" value="0"><span>a factor of 2</span></label>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q1" value="1"><span>a factor of 4</span></label>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q1" value="2"><span>a factor of 8</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That counts the doubled nodes only. The step must also shrink by four, since $\Delta t = r\,\Delta x^2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That counts the extra steps only. Each step also has twice as many nodes.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Four times the steps, because $\Delta t \propto \Delta x^2$, times twice the nodes per step.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** $A$ is $1000 \times 1000$, SPD, with only four distinct eigenvalues. In exact arithmetic conjugate gradients finishes in

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q2" value="0"><span>at most 1000 iterations, one per unknown</span></label>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q2" value="1"><span>at most 4 iterations</span></label>
  <label class="nb-option"><input type="radio" name="quiz-17048d8c2b-q2" value="2"><span>about the square root of kappa iterations</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-17048d8c2b-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the textbook guarantee, but it is loose. CG's error after $k$ steps is a degree-$k$ polynomial in $A$ applied to $e_0$, and that can vanish sooner.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A degree-4 polynomial with $P(0) = 1$ can vanish at all four eigenvalues, so the error is zero after four steps, whatever $n$ is.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The $\sqrt\kappa$ bound is for a spread-out spectrum. With four eigenvalues the finite-termination argument is sharper.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. When f is monotone, so the pair is negatively correlated.** The pair's variance is $\tfrac12(\sigma^2 + \mathrm{Cov})$; it beats two independent draws only when the covariance is negative, which monotone $f$ guarantees.

**2. a factor of 8.** Four times the steps, because $\Delta t \propto \Delta x^2$, times twice the nodes per step.

**3. at most 4 iterations.** A degree-4 polynomial with $P(0) = 1$ can vanish at all four eigenvalues, so the error is zero after four steps, whatever $n$ is.

</details>

</div>

## 1. Where is the wheel: a square system, and Newton

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the corner's rows $r(\cdot\,; \theta) : \mathbb{R}^n \to \mathbb{R}^m$ at a driver angle $\theta$, find the pose $q \in \mathbb{R}^n$ with $r(q; \theta) = 0$. In the plane, given two circles, find the upper ball joint $p \in \mathbb{R}^2$ with $F(p) = 0$, and say which of its roots Newton returns from $p_0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q$ | $\mathbb{R}^n$ | the unknowns: seven pose coordinates per moving body, a position (m) and a unit quaternion |
| $n,\ m$ | $\mathbb{N}$ | the numbers of unknowns and rows, as otkd's `check` reports them |
| $\theta$ | $\mathbb{R}$ | the driver: the lower arm's angle (rad), 0.1 here |
| $r$ | $\mathbb{R}^n \to \mathbb{R}^m$ | the rows: joint constraints, one driver row and one norm per quaternion |
| $J$ | $\mathbb{R}^{m \times n}$ | the Jacobian $\partial r/\partial q$ |
| $\text{mobility},\ \text{redundancy}$ | $\mathbb{N}$ | $n$ minus the rank of the constraint rows; rows minus rank |
| $q_k,\ \Delta q$ | $\mathbb{R}^n$ | Newton's iterates and step, $J(q_k)\,\Delta q = -r(q_k)$ |
| $e_k$ | $[0, \infty)$ | the error $\lVert q_k - q^* \rVert$ at a root $q^*$ |
| $p = (x, z)$ | $\mathbb{R}^2$ | the upper ball joint in front view (m) |
| $c_1,\ c_2$ | $\mathbb{R}^2$ | the circles' centres: the upper arm's hinge axis and the lower ball joint (m) |
| $\rho_1,\ \rho_2$ | $(0, \infty)$ | their radii (m): the upper arm, and the upright between the ball joints |
| $F$ | $\mathbb{R}^2 \to \mathbb{R}^2$ | the two rules $F_i(p) = \lVert p - c_i \rVert^2 - \rho_i^2$ (m²) |
| $p_0$ | $\mathbb{R}^2$ | the starting guess $(0.55, z_0)$, with $z_0$ on the slider |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Fixing the driver angle $\theta$ defines the 3-D residual map $r(\cdot\,; \theta) : \mathbb{R}^n \to \mathbb{R}^m$, whose Jacobian $J = \partial r/\partial q$ determines $\text{mobility}$ and $\text{redundancy}$. When $m = n$ and $J$ has full rank, Newton linearises $r(q_k + \Delta q) \approx 0$ into $J(q_k)\,\Delta q = -r(q_k)$ to reduce the error $e_k = \lVert q_k - q^* \rVert$. In the 2-D front-view slice, the same iteration maps the upper ball joint $p = (x, z)$ through the two circle equations $F(p) = 0$ set by centres $c_1, c_2$ and radii $\rho_1, \rho_2$, starting from $p_0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q$ and the quaternion norms</summary>

Each moving body carries $7$ coordinates: $3$ for position (m) and $4$ for a unit quaternion describing orientation. Because a quaternion has one extra component, $r$ includes one unit-norm row per moving body alongside the joint rows and the driver row.

</details>

<details class="nb-fold" markdown="1">
<summary>$\text{mobility}$ versus $\text{redundancy}$</summary>

$\text{mobility}$ is $n$ minus the rank of the constraint rows alone (the free motions before the driver acts). $\text{redundancy}$ is total rows minus the rank of all rows (spare equations); zero redundancy with $m = n$ makes the system square.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$ (3-D) versus $F$ (2-D)</summary>

$r : \mathbb{R}^n \to \mathbb{R}^m$ is otkd's full 3-D corner system at angle $\theta$, whereas $F : \mathbb{R}^2 \to \mathbb{R}^2$ isolates the upper ball joint $p = (x, z)$ as the intersection of two circles in front view. Writing $F_i(p) = \lVert p - c_i \rVert^2 - \rho_i^2$ avoids square roots and gives residual units of $\text{m}^2$.

</details>

<details class="nb-fold" markdown="1">
<summary>$p_0$ and multiple roots</summary>

Two intersecting circles generically meet at two distinct points, both solving $F(p) = 0$ to round-off. Which assembly Newton reaches depends on the starting guess $p_0 = (0.55, z_0)$, not on the size of the residual.

</details>

</details>

</details>

Fix the lower arm's angle. The upper ball joint must then sit on a circle about the
upper arm's hinge, and at a fixed distance from the lower ball joint. Two rules, two
unknowns: a root problem. otkd writes the same corner in three dimensions: seven pose
coordinates per moving body (a position and a unit quaternion), so $n = 21$
unknowns, and 21 rows (the joints, one driver row that sets the arm angle, and
three quaternion norms). Its `check` reports:

<!-- table:cards -->

| unknowns | rows | rank of the constraint rows | mobility $n - \text{rank}$ | actuators | redundancy |
|---|---|---|---|---|---|
| 21 | 21 | 20 | 1 | 1 | 0 |

The constraint rows leave one free motion, the actuator's driver row closes it, and no
row is spare. Rows equal rank equal $n$: **square**, so otkd calls Newton. That choice is
made from the rank of the symbolic Jacobian, never from a flag.

Newton replaces $r(q + \Delta q) = 0$ by its linearisation $r(q) + J\,\Delta q = 0$ and
solves $J\,\Delta q = -r$. Near a simple root the error obeys
$e_{k+1} \approx C e_k^2$, so the number of correct digits roughly doubles each step.

**Two circles meet twice.** In the plane, the upper ball joint is the intersection of
those two circles, with centres and radii taken from otkd's design geometry. Both
intersections are real assemblies of the same parts. Move the starting guess and watch
which one Newton returns.

Hinge centre $(0.380, 0.475)$, radius 0.3034 m; lower ball
joint $(0.720, 0.150)$, radius 0.3722 m. From
$(0.55, 0.60)$ Newton reaches $(0.6800, 0.5200)$ in
5 steps: **the design assembly**. The
residual at either answer is at round-off, so the residual cannot tell you which one you
have; only the pose, compared with the last frame, can.

**The corner itself.** otkd's Newton, driven from the design pose to a lower-arm angle of 0.1 rad. Correct digits are $-\log_{10}$ of the residual; their ratio step to step tends to the order. The last step is capped by round-off.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="max |r| against Newton step"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4</text><line x1="74" y1="237.3" x2="538" y2="237.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="241.3" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="186.1" x2="538" y2="186.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="190.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="134.8" x2="538" y2="134.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="138.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="83.6" x2="538" y2="83.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="87.6" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><polyline points="74.0,45.1 190.0,62.1 306.0,95.3 422.0,144.3 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">Newton step</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">max |r|</text></svg>
</div>

<!-- table:cards -->

| step | residual | correct digits | ratio to previous |
| --- | --- | --- | --- |
| 0 | 1.00e-01 | 1.0 |  |
| 1 | 4.71e-03 | 2.3 | 2.33 |
| 2 | 1.21e-05 | 4.9 | 2.11 |
| 3 | 1.82e-09 | 8.7 | 1.78 |
| 4 | 3.18e-16 | 15.5 | 1.77 |

Condition number of $J$ at the answer: 46.8.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.newton.newton` — `solvers/otkd/src/open_textbook/otkd/solvers/newton.py:11`</summary>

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
<summary>When Newton on the square corner breaks</summary>

- **Assumes:** the Jacobian is nonsingular near the root, and the start lies in the basin of the assembly you want
- **When it fails:** at a toggle the Jacobian is singular and convergence drops to linear or stops; from the other basin Newton returns the other assembly, with a residual just as small
- **Check:** the rank and condition of $J$ at the answer, and the pose against the previous frame (otkd flags a jump of 0.25 rad or 0.05 m as a branch change)

</details>

## 2. A spare row: least squares, and the SVD that names it

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the two-leg corner's rows $r : \mathbb{R}^n \to \mathbb{R}^m$ with $m > n$, find $q \in \mathbb{R}^n$ minimising $\phi(q) = \tfrac12 \lVert r(q) \rVert^2$, and find which rows are dependent: the vectors $u \in \mathbb{R}^m$ with $u^{\mathsf T} J = 0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q$ | $\mathbb{R}^n$ | the unknowns, as in §1: a position (m) and a unit quaternion per moving body |
| $n,\ m$ | $\mathbb{N}$ | the numbers of unknowns and rows |
| $r$ | $\mathbb{R}^n \to \mathbb{R}^m$ | §1's rows, with the upper hinge replaced by a front and a rear ball joint |
| $\phi$ | $\mathbb{R}^n \to [0, \infty)$ | the least-squares cost |
| $J$ | $\mathbb{R}^{m \times n}$ | the Jacobian $\partial r/\partial q$ at the answer |
| $\Delta q$ | $\mathbb{R}^n$ | the Gauss–Newton step, $J^{\mathsf T} J\,\Delta q = -J^{\mathsf T} r$ |
| $U,\ \Sigma,\ V$ | $\mathbb{R}^{m \times m},\ \mathbb{R}^{m \times n},\ \mathbb{R}^{n \times n}$ | the SVD $J = U \Sigma V^{\mathsf T}$: $U$, $V$ orthogonal, $\Sigma$ diagonal with the singular values $\sigma_i \ge 0$ |
| $\ker J$ | $\subseteq \mathbb{R}^n$ | the right null space: motions the rows allow |
| $u \in \ker J^{\mathsf T}$ | $\subseteq \mathbb{R}^m$ | the left null space: weights under which a sum of rows vanishes identically |
| $\text{redundancy}$ | $\mathbb{N}$ | rows minus the rank of all rows |
| $J_{-i}$ | $\mathbb{R}^{(m-1) \times n}$ | $J$ with row $i$ dropped (the dropdown) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Replacing the upper hinge with two ball joints adds rows so $m > n$; instead of solving $r(q) = 0$ directly, least squares minimises the scalar cost $\phi(q) = \tfrac12\lVert r(q)\rVert^2$ with Gauss–Newton steps $\Delta q$ built from $J = \partial r/\partial q$. At the solution, the SVD $J = U\Sigma V^{\mathsf T}$ separates $\ker J$ (allowed motions in $\mathbb{R}^n$) from $\ker J^{\mathsf T}$ (row dependencies in $\mathbb{R}^m$, counted by $\text{redundancy}$). Deleting row $i$ forms $J_{-i}$ so you can test which single row can be dropped without losing rank.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\phi$ and the Gauss–Newton step $\Delta q$</summary>

Minimising $\phi(q) = \tfrac12\lVert r(q)\rVert^2$ turns an over-determined system into an unconstrained optimisation problem. Linearising $r(q + \Delta q) \approx r(q) + J\,\Delta q$ yields the normal equations $J^{\mathsf T} J\,\Delta q = -J^{\mathsf T} r$, which remain $n \times n$ even though $J$ is $m \times n$.

</details>

<details class="nb-fold" markdown="1">
<summary>$U$, $\Sigma$ and $V$</summary>

In the full SVD $J = U\Sigma V^{\mathsf T}$, $U \in \mathbb{R}^{m \times m}$ and $V \in \mathbb{R}^{n \times n}$ are orthogonal, while $\Sigma \in \mathbb{R}^{m \times n}$ is rectangular with the non-negative singular values $\sigma_i$ on its main diagonal. Columns of $V$ span the pose space $\mathbb{R}^n$, and columns of $U$ span the row space $\mathbb{R}^m$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\ker J$ versus $\ker J^{\mathsf T}$</summary>

A vector $v \in \ker J \subseteq \mathbb{R}^n$ satisfies $J v = 0$ and represents an infinitesimal motion permitted by all rows (the right null space). A vector $u \in \ker J^{\mathsf T} \subseteq \mathbb{R}^m$ satisfies $u^{\mathsf T} J = 0$ and gives weights for a linear combination of rows that vanishes identically (the left null space).

</details>

<details class="nb-fold" markdown="1">
<summary>$J_{-i}$</summary>

$J_{-i} \in \mathbb{R}^{(m-1) \times n}$ is $J$ with row $i$ removed. Checking the rank of $J_{-i}$ across candidate rows distinguishes a redundant row from an independent constraint.

</details>

</details>

</details>

Replace the upper arm's hinge by two ball joints, a front leg and a rear leg. A body
held at two points can still turn about the line through them, so the second leg adds
rows but no new restriction: 22 rows, $n = 21$ unknowns. All rows
together have rank 21, so redundancy is
22 − 21 = 1; the constraint rows have
rank 20, so the mobility is still 1. Rows exceed rank, and rank
equals $n$: **redundant**, so otkd calls least squares and then diagnoses.

**Least squares** minimises $\tfrac12\|r(q)\|^2$. Its Gauss–Newton step solves
$J\,\Delta q \approx -r$ in the least-squares sense, $J^{\mathsf T} J\,\Delta q = -J^{\mathsf T} r$.
Because the spare row agrees with the others, the minimum is an exact solution: the
residual history is 1.0e-01, 4.7e-03, 1.2e-05, 1.8e-09, 3.7e-16, the same digits as
Newton in §1. The final cost is 1.1e-31. That says the rows are consistent, not
that the answer is right.

**The SVD** writes $J = U \Sigma V^{\mathsf T}$. Columns of $V$ with $\sigma = 0$ are
motions the rows allow (the right null space). Columns of $U$ beyond the rank satisfy
$u^{\mathsf T} J = 0$: a weighted sum of rows that vanishes identically, which is what a
dependence among rows *is* (the left null space). Your prediction at the top is answered
here.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-2ff6dd0eb2" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="σ against singular value number"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">6</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">11</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">16</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">21</text><line x1="74" y1="224.9" x2="538" y2="224.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="228.9" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="113.7" x2="538" y2="113.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="117.7" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,45.1 97.2,51.7 120.4,53.0 143.6,58.8 166.8,63.5 190.0,67.6 213.2,71.4 236.4,87.2 259.6,97.3 282.8,108.7 306.0,109.6 329.2,112.4 352.4,116.6 375.6,122.1 398.8,130.0 422.0,155.6 445.2,182.5 468.4,189.4 491.6,195.0 514.8,201.4 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">singular value number</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">σ</text></svg>
</div>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 184" role="img" aria-label="weight in the left null vector by row"><line x1="303.0" y1="22" x2="303.0" y2="142" class="fig-grid" stroke-width="1.2"/><text x="94" y="38.0" text-anchor="end" font-size="12" class="text-ink">uca-front.ty</text><rect x="102.0" y="27.0" width="201.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="308.0" y="38.0" text-anchor="start" font-size="11" class="text-ink">-0.699</text><text x="94" y="62.0" text-anchor="end" font-size="12" class="text-ink">uca-front.tz</text><rect x="293.0" y="51.0" width="10.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="308.0" y="62.0" text-anchor="start" font-size="11" class="text-ink">-0.035</text><text x="94" y="86.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.ty</text><rect x="303.0" y="75.0" width="201.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="86.0" text-anchor="start" font-size="11" class="text-ink">0.699</text><text x="94" y="110.0" text-anchor="end" font-size="12" class="text-ink">uca-rear.tz</text><rect x="303.0" y="99.0" width="10.1" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="318.0" y="110.0" text-anchor="start" font-size="11" class="text-ink">0.035</text><text x="94" y="134.0" text-anchor="end" font-size="12" class="text-ink">uca.unit</text><rect x="303.0" y="123.0" width="40.3" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="348.3" y="134.0" text-anchor="start" font-size="11" class="text-ink">0.14</text><text x="303.0" y="174" text-anchor="middle" font-size="13" class="text-ink">weight in the left null vector</text></svg>
</div>

21 singular values, the smallest 0.088: none is zero, and the condition number is 46.8. The redundancy is the one left null vector, supported on `uca-front.ty`, `uca-front.tz`, `uca-rear.ty`, `uca-rear.tz`, `uca.unit`. Between them, the two legs' $y$ and $z$ rows and the upper arm's quaternion norm say one thing twice: the arm is held at two points on its own axis.

</details>

</div>

**Which row is the spare one?** Drop one row and look at what is left.

Without `uca-front.ty`: rank 21 of $n = 21$, condition 46.8. **square again: Newton, and the same answer.** otkd's `study-square.yaml` drops `uca-front.ty`, and Newton on that square system matches least squares to 9.1e-16 in every pose coordinate.

> **Watch out.** Looking for the redundant row among the singular values of the full Jacobian.
>
> A tall $m \times n$ matrix has only $n$ singular values. With rank $n$ none is zero, however many rows are spare; the redundancy is $m - \text{rank}$ and lives in the left null space. A zero singular value of the *square* system is a different fault: a lost constraint or a toggle.
>
> **Check:** redundancy $=$ rows $-$ rank; read which rows from the left null vectors, then drop one and confirm the rank stays $n$.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.svd.diagnose` — `solvers/otkd/src/open_textbook/otkd/solvers/svd.py:23`</summary>

otkd's diagnosis: one SVD, one tolerance for the rank and for naming rows.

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
<summary>When least squares with an SVD diagnosis breaks</summary>

- **Assumes:** the redundant rows agree with each other, and the rank tolerance sits in a clear gap between the singular values
- **When it fails:** with an inconsistency, least squares returns a compromise that satisfies no row and stalls at a residual floor; a tolerance inside a cluster of small singular values names the wrong rank
- **Check:** the final residual should reach round-off (the cost is not proof); drop one named row and compare the square Newton answer

</details>

## 3. A compliant joint: constrained minimisation and the KKT saddle point

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the tie rod's compliance $c > 0$ and the loads $F$, find the pose $q \in \mathbb{R}^n$ minimising the energy $\Pi(q)$ subject to the rigid rows $\Phi(q) = 0$; equivalently, find $(q, \lambda) \in \mathbb{R}^n \times \mathbb{R}^m$ with $\nabla \Pi(q) + B^{\mathsf T} \lambda = 0$ and $\Phi(q) = 0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q$ | $\mathbb{R}^n$ | the unknowns: a position (m) and a unit quaternion per moving body |
| $\Phi$ | $\mathbb{R}^n \to \mathbb{R}^m$ | the rigid rows: joints, quaternion norms and the driver |
| $g$ | $\mathbb{R}^n \to \mathbb{R}$ | the tie rod's extension (m) |
| $c$ | $(0, \infty)$ | its compliance (m/N); the stiffness is $1/c$ |
| $F,\ x(q)$ | $\mathbb{R}^3 \text{ per load}$ | the loads (N) and the positions of the points they act at (m); $F \cdot x$ is their work (J) |
| $\Pi$ | $\mathbb{R}^n \to \mathbb{R}$ | the energy $g^2/(2c) - F \cdot x$ (J) |
| $\lambda$ | $\mathbb{R}^m$ | the multipliers: the reaction in each rigid row |
| $L$ | $\mathbb{R}^n \times \mathbb{R}^m \to \mathbb{R}$ | the Lagrangian $\Pi + \lambda^{\mathsf T} \Phi$ |
| $H$ | $\mathbb{R}^{n \times n}$ | the Hessian $\nabla_q^2 L$ |
| $B$ | $\mathbb{R}^{m \times n}$ | the rigid rows' Jacobian $\Phi_q$ |
| $a$ | $\mathbb{R}^n$ | the tie-rod row $\nabla g$ |
| $z$ | $\ker B \subseteq \mathbb{R}^n$ | a unit vector along the free motion |
| $K$ | $\mathbb{R}^{(n+m) \times (n+m)}$ | the KKT matrix, the Newton matrix of the stationarity equations |
| $k$ | $(0, \infty)$ | the penalty stiffness that replaces the multipliers (the slider) |
| $k_{\text{bush}}$ | $(0, \infty)$ | the stiffness of each bush component at the upper ball joint, swept in otkd's `double-wishbone-ubj` payload (MN/m) |
| $\kappa$ | $[1, \infty)$ | a condition number |
| $x,\ \lambda$ | $\mathbb{R}$ | in the book's smallest case only: minimise $\tfrac12 x^2 - 2x$ subject to $x = 1$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Turning the tie rod into a spring of compliance $c$ combines its extension $g(q)$ and the external work $F \cdot x(q)$ into the potential energy $\Pi(q) = g(q)^2/(2c) - F \cdot x(q)$ (J), minimised subject to the rigid rows $\Phi(q) = 0$. Pairing $\Pi$ with multipliers $\lambda$ in the Lagrangian $L = \Pi + \lambda^{\mathsf T}\Phi$ gives stationarity equations whose Newton matrix is the KKT matrix $K$, assembled from $H = \nabla_q^2 L$ and $B = \Phi_q$ (with tie-rod gradient $a = \nabla g$ and free-motion vector $z \in \ker B$). Replacing $\lambda$ by a penalty stiffness $k$ (or physical bush stiffness $k_{\text{bush}}$) gives an unconstrained formulation whose condition number $\kappa$ can be compared against $K$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$c$ versus $k$ and $k_{\text{bush}}$</summary>

Compliance $c$ has units $\text{m/N}$, the reciprocal of stiffness $1/c$ ($\text{N/m}$), and belongs to the physical tie-rod spring. By contrast, $k$ is a numerical penalty stiffness placed on the rigid rows $\Phi$, while $k_{\text{bush}}$ ($\text{MN/m}$) is the physical bush stiffness swept in otkd's `double-wishbone-ubj` payload.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lambda$ and its sign</summary>

Each entry of $\lambda \in \mathbb{R}^m$ is the Lagrange multiplier enforcing one row of $\Phi(q) = 0$, carrying units of generalised reaction force (energy per unit of that constraint row). Note that otkd's solver uses the opposite sign convention for $\lambda$ from $L = \Pi + \lambda^{\mathsf T}\Phi$.

</details>

<details class="nb-fold" markdown="1">
<summary>$H$, $B$, $a$ and $z$</summary>

$B = \Phi_q \in \mathbb{R}^{m \times n}$ linearises the rigid rows, while $a = \nabla g \in \mathbb{R}^n$ is the tie-rod gradient (giving $a a^{\mathsf T}/c$ as the Gauss–Newton part of $H$). A unit vector $z \in \ker B$ satisfies $B z = 0$, pointing along the single free motion left by the rigid rows.

</details>

<details class="nb-fold" markdown="1">
<summary>$K$ and $\kappa$</summary>

$K \in \mathbb{R}^{(n+m) \times (n+m)}$ packs $H$, $B$, $B^{\mathsf T}$ and an $m \times m$ zero block into the Newton matrix for $(q, \lambda)$. The condition number $\kappa \ge 1$ tracks linear-solve sensitivity, allowing a direct comparison between $K$ and the penalised Hessian $H + k B^{\mathsf T} B$.

</details>

<details class="nb-fold" markdown="1">
<summary>$(x, \lambda)$ in the scalar example</summary>

In the book's smallest case only, $x \in \mathbb{R}$ is a single scalar unknown (not a 3-D load application point $x(q) \in \mathbb{R}^3$) and $\lambda \in \mathbb{R}$ is the single multiplier enforcing $x = 1$.

</details>

</details>

</details>

Make the tie rod's length a spring of compliance $c = 10^{-6}$
m/N and load the wheel centre with -3500 N in $z$ and 1800 N in $x$ (the study
file's loads). Now nothing
prescribes the free motion; the energy does. The equilibrium minimises

$$
\Pi(q) = \frac{g(q)^2}{2c} - F \cdot x(q) \quad \text{subject to} \quad \Phi(q) = 0,
$$

where $g$ is the tie rod's extension and $\Phi$ the 20 rigid rows (16
joint rows, 3 norms, the driver). With $L = \Pi + \lambda^{\mathsf T}\Phi$, stationarity is
$\nabla\Pi + \Phi_q^{\mathsf T}\lambda = 0$ and $\Phi = 0$; its Newton matrix is the **KKT**
matrix

$$
K = \begin{bmatrix} H & B^{\mathsf T} \\ B & 0 \end{bmatrix},
\qquad H = \nabla^2 L, \quad B = \Phi_q .
$$

$\lambda$ is the reaction in every rigid row: the force comes out as part of the answer (otkd
uses the opposite sign for $\lambda$). The book's smallest case: minimise
$\tfrac12 x^2 - 2x$ subject to $x = 1$ gives $K = \begin{bmatrix} 1 & 1 \\ 1 & 0 \end{bmatrix}$,
solved by $x = 1$, $\lambda = 1$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-3dd9aef1dd" data-nb-payload="{&quot;id&quot;:&quot;pred-3dd9aef1dd&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m08 §3&quot;}" markdown="1">

**Predict first.** The compliant corner's KKT matrix is $41 \times 41$: 21 unknowns and 20 rigid rows. How many of its eigenvalues are negative?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-3dd9aef1dd" value="0"><span>1, for the one free motion</span></label>
  <label class="nb-option"><input type="radio" name="pred-3dd9aef1dd" value="1"><span>20, one per rigid row</span></label>
  <label class="nb-option"><input type="radio" name="pred-3dd9aef1dd" value="2"><span>None: it comes from minimising an energy</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The free motion is the one direction where $H$ must be positive. The negative eigenvalues come from the constraints, one each.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

With $B$ of full row rank and $H$ positive on the null space of $B$, the inertia is $(n, m, 0) = (21, 20, 0)$. Each constraint contributes one negative direction.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The energy's Hessian $H$ is positive where it matters, but the zero block makes the whole matrix indefinite. Minimising with constraints is a saddle in $(q, \lambda)$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 20, one per rigid row.** With $B$ of full row rank and $H$ positive on the null space of $B$, the inertia is $(n, m, 0) = (21, 20, 0)$. Each constraint contributes one negative direction.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-3dd9aef1dd" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

The book's smallest case first: its $K$ has eigenvalues -0.618 and 1.618, one of each sign. The solution is a minimum in $x$ and a maximum in $\lambda$, a **saddle point**.

Built from otkd's Jacobian at the design pose, with $H = a a^{\mathsf T}/c$ (the Gauss–Newton part of the spring's Hessian; $a$ is the tie-rod row): **21 positive, 20 negative, 0 zero**. $H$ alone has rank 1, yet $K$ is nonsingular, because $H$ is positive on the one free motion: $z^{\mathsf T} H z$ is 1.64e+04 for the unit null vector $z$ of $B$. Cholesky and conjugate gradients need positive definiteness, so the solve is a symmetric indefinite factorisation, MINRES, or (in otkd) least squares on the KKT residual.

</details>

</div>

**The other way to write it.** Drop the multipliers and replace every rigid row by a
stiff spring: minimise $\Pi(q) + \tfrac{k}{2}\|\Phi(q)\|^2$ with no constraint at all. The
Hessian becomes $H + k B^{\mathsf T} B$: symmetric, positive definite, Cholesky-ready.
The price is in two places. The rows are now met only to about force $/\,k$, and,
once $k$ is above the spring's own $1/c$, the stiff directions grow with $k$ while the
free motion does not, so the condition number grows like $k$. Move $k$.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="cond(H + k BᵀB) against penalty stiffness k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁴</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁶</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁸</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10¹⁰</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10¹²</text><line x1="74" y1="241.6" x2="538" y2="241.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="245.6" text-anchor="end" font-size="13" class="text-ink">10³</text><line x1="74" y1="175.6" x2="538" y2="175.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="179.6" text-anchor="end" font-size="13" class="text-ink">10⁵</text><line x1="74" y1="109.5" x2="538" y2="109.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="113.5" text-anchor="end" font-size="13" class="text-ink">10⁷</text><line x1="74" y1="43.4" x2="538" y2="43.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="47.4" text-anchor="end" font-size="13" class="text-ink">10⁹</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,194.2 103.0,209.7 132.0,223.0 161.0,230.9 190.0,230.1 219.0,221.7 248.0,208.5 277.0,193.2 306.0,177.1 335.0,160.7 364.0,144.2 393.0,127.7 422.0,111.2 451.0,94.7 480.0,78.2 509.0,61.7 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">penalty stiffness k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">cond(H + k BᵀB)</text></svg>
</div>

At $k = 10^{8}$ the penalised Hessian's condition number is 8.98e+04. The KKT matrix's is 2.99e+07 at every $k$, because it has no $k$. That number is not small: it mixes the spring's $1/c$ with rows of order 1, and scaling the blocks would bring it down. What matters is that it does not grow, while the penalty's passes it near $k = 10^{11}$ and keeps climbing. Below $1/c$ the penalty is not yet the rigid model at all: the curve's left arm is the rigid rows being softer than the spring.

**The bushed corner in the book is this penalty, made physical.** The upper ball joint becomes a bush (three compliant components), and otkd's committed `double-wishbone-ubj` payload sweeps its stiffness. At rest the bushed camber differs from the rigid one by:

<!-- table:cards -->

| bush stiffness (MN/m) | |camber difference from rigid| at rest (deg) |
| --- | --- |
| 0.2 | 0.9086 |
| 1 | 0.1796 |
| 10 | 0.0179 |
| 100 | 0.0018 |

Each tenfold stiffness divides the difference by 5.06, 10.03, 9.94: first order in the compliance, the $1/k$ of the penalty. The book's 1.8 MN/m is the stiffness at which that difference is a tenth of a degree.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.equilibrium.equilibrium` — `solvers/otkd/src/open_textbook/otkd/solvers/equilibrium.py:34`</summary>

otkd solves the KKT residual in $(q, \lambda)$, scaled by the load.

```python
def equilibrium(
    system: System,
    q0: np.ndarray,
    loads: LoadCase,
    *,
    tol: float = 1e-12,
) -> tuple[np.ndarray, int, list[tuple[np.ndarray, np.ndarray]]]:
    problem = system.problem
    rows = system.constrained
    springs = system.springs
    n = problem.n
    free = n - len(rows)
    if free < 1:
        raise SolverError("equilibrium needs at least one compliant degree of freedom")
    force_scale = max(1.0, float(sum(np.linalg.norm(force) for _, _, force in loads)))
    history: list[tuple[np.ndarray, np.ndarray]] = []

    def residual(x: np.ndarray) -> np.ndarray:
        q, lam = x[:n], x[n:]
        grad = problem.gradient(q, system.g, system.theta, springs)
        for body, point, force in loads:
            point_jac, _ = problem.point_derivatives(body, point)
            jacobian = np.asarray(point_jac(*q, *system.g), dtype=float).reshape(3, n)
            grad = grad - jacobian.T @ force
        stationarity = (grad - system.jacobian(q, rows).T @ lam) / force_scale
        return np.concatenate([stationarity, system.residual(q, rows)])

    def record(x: np.ndarray, *args) -> None:
        """Accepted iterates only, so `iterations[]` means what it means elsewhere."""
        history.append((np.asarray(x[:n]).copy(), residual(x)))

    start = np.concatenate([np.asarray(q0, dtype=float), np.zeros(len(rows))])
    # `max_nfev` is generous because a joint at 100 MN/m needs a few hundred evaluations on the
    # frame where the load first swings it; a well-behaved frame uses five.
    result = scipy_least_squares(
        residual,
        start,
        method="trf",
        x_scale="jac",
        callback=record,
        xtol=tol,
        ftol=tol,
        gtol=tol,
        max_nfev=1000,
    )
    # The two blocks are measured separately, because they are not the same unit: a constraint
    # left at 1e-8 is a metre of violation, which is a different claim from a force balance left
    # at 1e-8 of the load.
    constraints = float(np.max(np.abs(result.fun[n:]))) if len(rows) else 0.0
    stationarity = float(np.max(np.abs(result.fun[:n])))
    if constraints > 1e-12 or stationarity > 1e-9:
        raise SolverError(
            f"equilibrium did not converge: {result.message}",
            residual=max(constraints, stationarity),
        )
    return result.x[:n], int(result.nfev), history
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When the KKT saddle point, and the penalty that replaces it breaks</summary>

- **Assumes:** $B$ has full row rank and $H$ is positive on the null space of $B$
- **When it fails:** a redundant constraint makes the KKT matrix singular and the multipliers non-unique; a penalty leaves a constraint error near $1/k$ and a condition number near $k$; with no load the compliance is invisible and the stiffness ladder passes vacuously
- **Check:** count the inertia ($n$ positive, $m$ negative), and sweep the stiffness: the difference from the rigid model should fall tenfold per decade

</details>

## 4. A moving corner: time stepping, stiffness and modes

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the mass matrix $M$, the applied forces $f$, the rows $\Phi$ and a start $(q_0, \dot q_0)$, find $q : [0, T] \to \mathbb{R}^n$ and $\lambda : [0, T] \to \mathbb{R}^m$ with $M \ddot q = f - \Phi_q^{\mathsf T} \lambda$ and $\Phi(q(t)) = 0$ for all $t$. For the two-mass sketch, given $m_s, m_u, k_s, k_t$, find the largest step $h$ at which RK4 on $\dot y = A y$ stays bounded.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $t,\ T$ | $[0, T],\ (0, \infty)$ | time and the run's duration (s) |
| $q$ | $[0, T] \to \mathbb{R}^n$ | the pose coordinates: a position (m) and a unit quaternion per moving body |
| $M$ | $\mathbb{R}^{n \times n}$ | otkd's mass matrix (kg, and kg m² for rotations) |
| $f$ | $\mathbb{R}^n$ | the applied forces (N, and N m for moments) |
| $\Phi,\ \Phi_q$ | $\mathbb{R}^n \to \mathbb{R}^m,\ \mathbb{R}^{m \times n}$ | the rows, including the tyre's contact plane, and their Jacobian |
| $\lambda$ | $[0, T] \to \mathbb{R}^m$ | the multipliers: the constraint forces |
| $\gamma$ | $\mathbb{R}^m$ | the right side of $\Phi_q \ddot q = \gamma$, from differentiating $\Phi = 0$ twice |
| $h$ | $(0, \infty)$ | the time step (s; the slider is in ms) |
| $m_s,\ m_u$ | $(0, \infty)$ | the sketch's chassis and unsprung masses (kg), from otkd |
| $k_s,\ k_t$ | $(0, \infty)$ | the wheel rate, 25 kN/m, and the tyre rate on the slider (N/m) |
| $M,\ K$ | $\mathbb{R}^{2 \times 2}$ | in the sketch only: $\operatorname{diag}(m_s, m_u)$ (kg) and the stiffness matrix of $k_s$ and $k_t$ (N/m) |
| $y$ | $\mathbb{R}^4$ | the sketch's state: chassis and wheel displacements (m) and velocities (m/s) |
| $A$ | $\mathbb{R}^{4 \times 4}$ | the first-order system matrix, $\dot y = A y$ |
| $\omega_j,\ v_j$ | $(0, \infty),\ \mathbb{R}^2$ | the modes: $K v_j = \omega_j^2 M v_j$ (rad/s); $\omega_{\max}$ is the largest |
| $\mu$ | $\mathbb{C}$ | an eigenvalue of $A$ |
| $R$ | $\mathbb{C} \to \mathbb{C}$ | RK4's stability function: one step multiplies a mode by $R(h\mu)$ |
| $\nu$ | $\mathbb{R}$ | a real argument, $R(i\nu)$ on the imaginary axis |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

In otkd's moving corner, mass $M$, applied forces $f$ and constraints $\Phi(q) = 0$ couple into $M\ddot q = f - \Phi_q^{\mathsf T}\lambda$ over $t \in [0, T]$; differentiating $\Phi = 0$ twice gives $\Phi_q\ddot q = \gamma$ so each RK4 stage solves a linear system for $(\ddot q, \lambda)$. In the two-mass sketch, chassis and unsprung masses $(m_s, m_u)$ and spring rates $(k_s, k_t)$ build $2 \times 2$ matrices $M, K$ (with modes $\omega_j, v_j$) and the first-order system $\dot y = A y$ (with eigenvalues $\mu$). Stepping with RK4 at step $h$ scales each eigenmode by $R(h\mu)$, evaluated along the imaginary axis as $R(i\nu)$ to test boundedness.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$M$ and $K$: full corner versus sketch</summary>

In the full DAE, $M \in \mathbb{R}^{n \times n}$ is otkd's mass matrix (kg for translations, $\text{kg m}^2$ for rotations). In the two-mass sketch only, $M = \operatorname{diag}(m_s, m_u) \in \mathbb{R}^{2 \times 2}$ and $K \in \mathbb{R}^{2 \times 2}$ are the 2-DOF mass and stiffness matrices (not §3's KKT matrix).

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma$ in $\Phi_q \ddot q = \gamma$</summary>

Differentiating $\Phi(q(t)) = 0$ once gives $\Phi_q \dot q = 0$, and differentiating again gives $\Phi_q \ddot q + (\Phi_q \dot q)_q \dot q = 0$. The vector $\gamma = -(\Phi_q \dot q)_q \dot q \in \mathbb{R}^m$ collects those velocity-dependent terms on the right-hand side.

</details>

<details class="nb-fold" markdown="1">
<summary>$y$ and $A$</summary>

Stacking the chassis and wheel displacements (m) above their velocities (m/s) forms the state vector $y \in \mathbb{R}^4$. Writing the second-order sketch in first-order form $\dot y = A y$ builds the $4 \times 4$ matrix $A$ with $-M^{-1}K$ in its lower-left block and $I_2$ in its upper-right block.

</details>

<details class="nb-fold" markdown="1">
<summary>$\omega_j$ versus $\mu$ and $\nu$</summary>

Each generalised eigenpair $K v_j = \omega_j^2 M v_j$ gives a real angular frequency $\omega_j > 0$ (rad/s) and mode shape $v_j \in \mathbb{R}^2$. For an undamped sketch the eigenvalues $\mu \in \mathbb{C}$ of $A$ are purely imaginary, and $\nu \in \mathbb{R}$ is the dimensionless argument when evaluating $R(i\nu)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$h$ (s versus ms) and $R$</summary>

The time step $h$ enters $R(h\mu)$ in seconds so $h\mu$ is dimensionless, while the interactive slider displays $h$ in milliseconds. $R(z)$ is RK4's degree-4 polynomial stability function approximating $e^z$.

</details>

</details>

</details>

Give the corner mass and release it. The equations become
$M\ddot q = f - \Phi_q^{\mathsf T}\lambda$ with $\Phi(q) = 0$: a differential-algebraic
system, because the constraints have no time derivative of their own. otkd differentiates
$\Phi = 0$ twice, $\Phi_q \ddot q = \gamma$, and solves the saddle-point system for
$(\ddot q, \lambda)$ at every stage of a classical RK4 step, then projects back onto the
constraint. The class of each step is §3's; the class of the run is an initial-value problem.

The committed quarter-car run (`books/maths-applied`, 601 output steps over
3.0 s): the wheel travels from 0 to 212.8 mm and back, and
first returns at $t = 0.625$ s, about 1.6 Hz. With no damper
it repeats. Energy drift over the run: 6.3e-08 of the start; largest
constraint violation: 1.1e-15.

**In that model the tyre is a hard row**, a plane the wheel cannot leave. Write it instead as
a spring and the class changes again: a second mode appears, the wheel hopping on the tyre.
A two-mass sketch shows what it costs. The masses are otkd's: 300 kg of
chassis, and 17.0 kg of arms and upright lumped at the wheel. The wheel rate
$k_s = 25$ kN/m and the tyre rate $k_t$ are chosen for the sketch, not taken from otkd. The
modes solve $K v = \omega^2 M v$ (M05), and RK4 applied to $\dot y = A y$ multiplies each
mode by $R(h\mu)$ with $R(z) = 1 + z + z^2/2 + z^3/6 + z^4/24$. For an undamped mode
$\mu = i\omega$ and $|R(i\nu)|^2 = 1 - \nu^6/72 + \nu^8/576$, which stays at or below 1 only
while $\nu^2 \le 8$: **stable for $h\omega \le 2\sqrt2$**, for every mode at once.

:::figure nb-m08-stiff

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-7492541447" data-nb-payload="{&quot;id&quot;:&quot;pred-7492541447&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §4&quot;}" markdown="1">

**Predict first.** Make the tyre ten times stiffer. The largest step at which RK4 stays stable

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-7492541447" value="0"><span>shrinks about tenfold</span></label>
  <label class="nb-option"><input type="radio" name="pred-7492541447" value="1"><span>does not change: the body bounce sets it</span></label>
  <label class="nb-option"><input type="radio" name="pred-7492541447" value="2"><span>shrinks about threefold, the square root of 10</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The step limit is $2\sqrt2/\omega_{\max}$, and $\omega$ goes like the square root of the stiffness, not the stiffness.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The bounce barely moves; the hop speeds up. Stability is set by the fastest mode, whichever you care about.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The hop frequency is close to $\sqrt{(k_s + k_t)/m_u}$, so ten times $k_t$ gives about $\sqrt{10} \approx 3.2$ times $\omega_{\max}$ and a step that much smaller.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: shrinks about threefold, the square root of 10.** The hop frequency is close to $\sqrt{(k_s + k_t)/m_u}$, so ten times $k_t$ gives about $\sqrt{10} \approx 3.2$ times $\omega_{\max}$ and a step that much smaller.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-7492541447" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| | bounce | hop | ratio |
|---|---|---|---|
| frequency (Hz) | 1.37 | 18.3 | 13.4 |

Largest stable RK4 step: **24.60 ms**; with the tyre ten times stiffer, 8.20 ms, smaller by 3.00. Accuracy for the bounce alone would allow far more. At your $h = 10$ ms, $h\omega_{\max} = 1.15$ against the limit 2.83: **stable**.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="E(t) / E(0) against t (s)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="74" y1="202.8" x2="538" y2="202.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="206.8" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="124.0" x2="538" y2="124.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="128.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="45.1" x2="538" y2="45.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="49.1" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,45.1 76.3,46.1 78.6,47.0 81.0,47.9 83.3,48.9 85.6,49.8 87.9,50.7 90.2,51.6 92.6,52.6 94.9,53.5 97.2,54.4 99.5,55.4 101.8,56.3 104.2,57.2 106.5,58.1 108.8,59.1 111.1,60.0 113.4,60.9 115.8,61.9 118.1,62.8 120.4,63.7 122.7,64.6 125.0,65.6 127.4,66.5 129.7,67.4 132.0,68.4 134.3,69.3 136.6,70.2 139.0,71.1 141.3,72.1 143.6,73.0 145.9,73.9 148.2,74.9 150.6,75.8 152.9,76.7 155.2,77.6 157.5,78.6 159.8,79.5 162.2,80.4 164.5,81.4 166.8,82.3 169.1,83.2 171.4,84.1 173.8,85.1 176.1,86.0 178.4,86.9 180.7,87.9 183.0,88.8 185.4,89.7 187.7,90.7 190.0,91.6 192.3,92.5 194.6,93.4 197.0,94.4 199.3,95.3 201.6,96.2 203.9,97.2 206.2,98.1 208.6,99.0 210.9,99.9 213.2,100.9 215.5,101.8 217.8,102.7 220.2,103.7 222.5,104.6 224.8,105.5 227.1,106.4 229.4,107.4 231.8,108.3 234.1,109.2 236.4,110.2 238.7,111.1 241.0,112.0 243.4,112.9 245.7,113.9 248.0,114.8 250.3,115.7 252.6,116.7 255.0,117.6 257.3,118.5 259.6,119.4 261.9,120.4 264.2,121.3 266.6,122.2 268.9,123.2 271.2,124.1 273.5,125.0 275.8,125.9 278.2,126.9 280.5,127.8 282.8,128.7 285.1,129.7 287.4,130.6 289.8,131.5 292.1,132.4 294.4,133.4 296.7,134.3 299.0,135.2 301.4,136.2 303.7,137.1 306.0,138.0 308.3,138.9 310.6,139.9 313.0,140.8 315.3,141.7 317.6,142.7 319.9,143.6 322.2,144.5 324.6,145.4 326.9,146.4 329.2,147.3 331.5,148.2 333.8,149.2 336.2,150.1 338.5,151.0 340.8,151.9 343.1,152.9 345.4,153.8 347.8,154.7 350.1,155.7 352.4,156.6 354.7,157.5 357.0,158.4 359.4,159.4 361.7,160.3 364.0,161.2 366.3,162.2 368.6,163.1 371.0,164.0 373.3,164.9 375.6,165.9 377.9,166.8 380.2,167.7 382.6,168.7 384.9,169.6 387.2,170.5 389.5,171.4 391.8,172.4 394.2,173.3 396.5,174.2 398.8,175.2 401.1,176.1 403.4,177.0 405.8,177.9 408.1,178.9 410.4,179.8 412.7,180.7 415.0,181.7 417.4,182.6 419.7,183.5 422.0,184.4 424.3,185.4 426.6,186.3 429.0,187.2 431.3,188.2 433.6,189.1 435.9,190.0 438.2,190.9 440.6,191.9 442.9,192.8 445.2,193.7 447.5,194.7 449.8,195.6 452.2,196.5 454.5,197.4 456.8,198.4 459.1,199.3 461.4,200.2 463.8,201.2 466.1,202.1 468.4,203.0 470.7,203.9 473.0,204.9 475.4,205.8 477.7,206.7 480.0,207.7 482.3,208.6 484.6,209.5 487.0,210.4 489.3,211.4 491.6,212.3 493.9,213.2 496.2,214.2 498.6,215.1 500.9,216.0 503.2,216.9 505.5,217.9 507.8,218.8 510.2,219.7 512.5,220.6 514.8,221.6 517.1,222.5 519.4,223.4 521.8,224.4 524.1,225.3 526.4,226.2 528.7,227.1 531.0,228.1 533.4,229.0 535.7,229.9 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">t (s)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">E(t) / E(0)</text></svg>
</div>

The wheel starts 20 mm displaced. Below the limit RK4 loses energy slowly; above it the hop mode grows by a fixed factor every step. As $k_t \to \infty$ the hop frequency goes with it and the explicit step goes to zero. otkd's rigid tyre is that limit taken exactly: the stiff mode is replaced by a constraint and a multiplier, and a 5 ms RK4 step only has the bounce to resolve. The other cure keeps the spring and goes implicit (M06).

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When explicit time stepping breaks</summary>

- **Assumes:** $h\,\omega_{\max}$ lies inside the method's stability region for every mode
- **When it fails:** a fast mode you do not care about grows without bound, and the run blows up at a step that is far finer than accuracy needs
- **Check:** compute $\omega_{\max}$ from the eigenvalues before choosing $h$; with no damping, watch the energy

</details>

## 5. Symptoms, and the diagnosis they point to

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given rules $F : \mathbb{R}^2 \to \mathbb{R}^\ell$ and the start $p_0$, find $p^* \in \mathbb{R}^2$ with $F(p^*) = 0$, or the least-squares compromise when $\ell = 3$, by $p_{k+1} = p_k - \tilde J_k^{+} F(p_k)$. Then, from the residual history $(\eta_k)$ alone, find which fault was introduced.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $p$ | $\mathbb{R}^2$ | the upper ball joint in front view (m), as in §1 |
| $c_i,\ \rho_i$ | $\mathbb{R}^2,\ (0, \infty)$ | §1's centres and radii (m); a third rule $c_3$, $\rho_3$ comes from otkd's point `tri` |
| $\ell$ | $\{2, 3\}$ | the number of rules |
| $F$ | $\mathbb{R}^2 \to \mathbb{R}^\ell$ | $F_i(p) = \lVert p - c_i \rVert^2 - \rho_i^2$ (m²) |
| $J_F$ | $\mathbb{R}^2 \to \mathbb{R}^{\ell \times 2}$ | the true Jacobian, with rows $2(p - c_i)^{\mathsf T}$ |
| $\tilde J_k$ | $\mathbb{R}^{\ell \times 2}$ | the matrix the iteration uses at step $k$: $J_F(p_k)$ when healthy, otherwise the fault's |
| $A^{+}$ | $\mathbb{R}^{2 \times \ell}$ | the pseudo-inverse of $A$: the least-squares solve |
| $p_k$ | $\mathbb{R}^2$ | the iterates, from $p_0 = (0.60, 0.60)$ |
| $\eta_k$ | $[0, \infty)$ | the residual $\max_i \lvert F_i(p_k) \rvert$ (m²); the readout is the ratio $\eta_{k+1}/\eta_k$ |
| $\text{faults}$ | $\text{one at a time}$ | $\tilde J_k = J_F(p_0)$; $\tilde J_k = \tfrac12 J_F(p_k)$; $\rho_3$ 1 mm too long; $c_2$ moved to put the two arms in line |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The $\ell$ circle rules $F : \mathbb{R}^2 \to \mathbb{R}^\ell$ ($\ell = 2$ for the baseline corner, $\ell = 3$ when adding the third centre `tri`) have true Jacobian $J_F(p)$. Starting at $p_0 = (0.60, 0.60)$, each step advances $p_{k+1} = p_k - \tilde J_k^{+} F(p_k)$ using the possibly faulted matrix $\tilde J_k$ and its pseudo-inverse $A^{+}$. Recording the max-norm residual $\eta_k = \max_i \lvert F_i(p_k) \rvert$ and its step-to-step ratios $\eta_{k+1}/\eta_k$ produces a trace from which the active fault can be diagnosed.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$J<em>F$ versus $\tilde J</em>k$</summary>

$J_F(p) \in \mathbb{R}^{\ell \times 2}$ is the exact Jacobian of $F$ at $p$, with rows $2(p - c_i)^{\mathsf T}$. $\tilde J_k$ is the matrix actually used at step $k$: it equals $J_F(p_k)$ in the healthy run and carries a single deliberate defect otherwise.

</details>

<details class="nb-fold" markdown="1">
<summary>$A^{+}$ (the pseudo-inverse)</summary>

When $\ell = 2$ and $\tilde J_k$ is nonsingular, $\tilde J_k^{+} = \tilde J_k^{-1}$ gives the ordinary Newton step. When $\ell = 3$ (over-determined) or $\tilde J_k$ loses rank, $A^{+}$ computes the minimum-norm least-squares step (`np.linalg.lstsq`).

</details>

<details class="nb-fold" markdown="1">
<summary>$\eta<em>k$ and the ratio $\eta</em>{k+1}/\eta_k$</summary>

$\eta_k = \max_i \lvert F_i(p_k) \rvert$ has units of $\text{m}^2$ because each $F_i$ compares squared distances. The dimensionless ratio $\eta_{k+1}/\eta_k$ measures how the residual changes from one iteration to the next.

</details>

<details class="nb-fold" markdown="1">
<summary>The four faults</summary>

Each fault alters one ingredient at a time: freezing $\tilde J_k = J_F(p_0)$, dropping the factor of $2$ so $\tilde J_k = \tfrac12 J_F(p_k)$, adding an inconsistent third rule ($\ell = 3$ with $\rho_3$ lengthened by $1$ mm), or moving $c_2$ so the two circles are tangent (arms in line, a toggle).

</details>

</details>

</details>

A wrong solve has a shape, and the residual history is where it shows. The two-circle
corner from §1, started from $(0.60, 0.60)$, with one fault at a time. Pick a
fault, and predict first.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-87467b7df3" data-nb-payload="{&quot;id&quot;:&quot;pred-87467b7df3&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §5&quot;}" markdown="1">

**Predict first.** Newton on the two circles, but the Jacobian is computed once at the starting guess and reused. How does the residual fall?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-87467b7df3" value="0"><span>it does not fall at all</span></label>
  <label class="nb-option"><input type="radio" name="pred-87467b7df3" value="1"><span>quadratically, as before: the Jacobian only sets the direction</span></label>
  <label class="nb-option"><input type="radio" name="pred-87467b7df3" value="2"><span>by a roughly constant factor each step</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Near the root a frozen Jacobian is still a good approximation, so the residual falls; it just stops squaring.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Quadratic convergence needs the Jacobian at the current iterate. A frozen one is the chord method, and its error falls by a roughly constant factor.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The chord method converges linearly, at a rate set by how far $J(q_0)$ is from $J(q^*)$. Close to the root it is cheap and slow; far away it may not converge.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: by a roughly constant factor each step.** The chord method converges linearly, at a rate set by how far $J(q_0)$ is from $J(q^*)$. Close to the root it is cheap and slow; far away it may not converge.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-87467b7df3" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="max |r| (m²) against iteration"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">5.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">8.25</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">11</text><line x1="74" y1="236.0" x2="538" y2="236.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="240.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁷</text><line x1="74" y1="189.6" x2="538" y2="189.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="193.6" text-anchor="end" font-size="13" class="text-ink">10⁻¹³</text><line x1="74" y1="143.2" x2="538" y2="143.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="147.2" text-anchor="end" font-size="13" class="text-ink">10⁻⁹</text><line x1="74" y1="96.8" x2="538" y2="96.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="100.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="50.4" x2="538" y2="50.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="54.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><polyline points="74.0,51.6 116.2,60.5 158.4,75.9 200.5,105.7 242.7,165.2 284.9,230.9 327.1,230.9 369.3,230.9 411.5,230.9 453.6,230.9 495.8,230.9 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">healthy</text><polyline points="74.0,51.6 116.2,60.5 158.4,76.6 200.5,98.5 242.7,121.4 284.9,144.3 327.1,167.3 369.3,190.2 411.5,213.2 453.6,227.4 495.8,227.4 538.0,227.4" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">Jacobian frozen at the start</text><polyline points="74.0,51.6 74.0,51.6 74.0,45.1 116.2,51.4 116.2,60.0 116.2,53.6 158.4,51.6 158.4,75.9 158.4,60.5 200.5,51.4 200.5,78.5 200.5,67.5 242.7,51.6 242.7,78.5 242.7,74.5 284.9,51.4 284.9,78.5 284.9,81.5 327.1,51.6 327.1,78.5 327.1,88.5 369.3,51.4 369.3,78.5 369.3,95.5 411.5,51.6 411.5,78.5 411.5,102.4 453.6,51.4 453.6,78.5 453.6,109.4 495.8,51.6 495.8,78.5 495.8,116.4 538.0,51.4 538.0,78.5 538.0,123.4" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="430" y1="16" x2="452" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="458" y="20" font-size="13" class="text-ink">other</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">iteration</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">max |r| (m²)</text></svg>
</div>

**Jacobian frozen at the start**: successive residual ratios 0.042, 0.013, 0.011, 0.011, 0.011. A constant ratio well below 1 is linear convergence (the frozen Jacobian; the toggle, where the double root makes the ratio 1/4 in the residual). A ratio of 1 with alternating values is an overshoot. A ratio of 1 at a fixed level is a floor: least squares has found the best compromise between rules that disagree.

**Symptoms, and the first suspect for each.** The same reading extends past
the residual to the rank, the time step and the energy.

<!-- table:cards -->

| what you see | first suspect | first check |
|---|---|---|
| the residual falls by a fixed factor per step | an approximate or stale Jacobian; a singular one at the root | the Jacobian against finite differences; rank at the answer |
| the residual alternates and never settles | a step too large: a Jacobian wrong by a factor, or a fold | the Jacobian by differences; damping or a line search |
| the residual stalls at a floor | inconsistent rows, or the wrong model | the residual row by row; the SVD's dependent rows |
| the rank drops | a redundant row (left null space) or a lost constraint or toggle (right null space) | which side of the SVD the zero is on |
| the time step collapses, or the run blows up | a stiff mode and an explicit method | the eigenvalues; an implicit method or a constraint |
| energy grows with no source | a non-conservative scheme or a missing term | halve $h$: the drift must fall at the method's order |

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When reading a symptom breaks</summary>

- **Assumes:** one fault at a time, so the residual history has one signature
- **When it fails:** two faults together (a stale Jacobian near a toggle, say) give a mixed signature that looks like neither
- **Check:** change one thing at a time: the Jacobian against finite differences first, then the rank at the answer, then the consistency of the rows

</details>

## 6. Is the answer right?

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $A \in \mathbb{R}^{2 \times 2}$, $b \in \mathbb{R}^2$ and a computed $\hat x$, bound the relative error $\lVert \hat x - x \rVert / \lVert x \rVert$ by quantities known without $x$. Then, for the corner's own solves, find evidence that a computed answer is right when no exact solution is available.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $a$ | $[1, 10^8]$ | the off-diagonal entry ($\log_{10} a$ on the slider) |
| $A$ | $\mathbb{R}^{2 \times 2}$ | the matrix with rows $(1, a)$ and $(0, 1)$ |
| $b$ | $\mathbb{R}^2$ | the right side $(a, 1)$; its second entry is perturbed by $10^{-10}$ before the solve |
| $x,\ \hat x$ | $\mathbb{R}^2$ | the exact solution $(0, 1)$ and the computed one |
| $r$ | $\mathbb{R}^2$ | the residual $b - A\hat x$, against the unperturbed $b$ |
| $\lVert \cdot \rVert$ | $\mathbb{R}^2 \to [0, \infty)$ | a vector norm and the matrix norm it induces |
| $\kappa(A)$ | $[1, \infty)$ | the condition number $\lVert A \rVert\,\lVert A^{-1} \rVert$; the table uses the $\infty$-norm |
| $J,\ \kappa(J)$ | $\mathbb{R}^{m \times n},\ [1, \infty)$ | §1's Jacobian at the answer and its condition number |
| $c,\ g,\ g/c$ | $(0, \infty),\ \mathbb{R},\ \mathbb{R}$ | §3's tie-rod compliance (m/N), extension (m) and force (N) |
| $h$ | $(0, \infty)$ | the RK4 step on §4's sketch (s) |
| $E$ | $[0, T] \to [0, \infty)$ | the sketch's energy (J), conserved by the exact motion |
| $\text{order}$ | $\mathbb{R}$ | $\log_2$ of the ratio of successive errors as $h$ halves |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

For the $2 \times 2$ linear system $Ax = b$ parameterised by $a$, perturbing $b_2$ by $10^{-10}$ gives a computed vector $\hat x$ whose residual $r = b - A\hat x$ and condition number $\kappa(A) = \lVert A \rVert\,\lVert A^{-1} \rVert$ bound the unknown relative error $\lVert \hat x - x \rVert / \lVert x \rVert$ without needing $x$. The same verification discipline extends to the corner's own solves: pairing §1's residual with $\kappa(J)$, checking §3's tie-rod force $g/c$ as compliance $c \to 0$, and tracking §4's conserved energy $E$ and empirical $\text{order}$ as RK4's step $h$ halves.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$r$ versus $\hat x - x$</summary>

The residual $r = b - A\hat x$ measures how well $\hat x$ satisfies the equation (always computable), whereas $\hat x - x$ measures how close $\hat x$ is to the exact solution (unknown in practice). They are linked by $x - \hat x = A^{-1} r$, which is where $\kappa(A)$ enters.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lVert \cdot \rVert$ and $\kappa(A)$</summary>

The error bound holds for any vector norm paired with its induced matrix norm $\lVert A \rVert = \max_{v \ne 0} \lVert A v \rVert / \lVert v \rVert$. The interactive table uses the $\infty$-norm (maximum absolute entry for vectors, maximum absolute row sum for matrices), giving $\kappa_\infty(A) = \lVert A \rVert_\infty \lVert A^{-1} \rVert_\infty \ge 1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$c$, $g$ and $g/c$</summary>

In §3's compliant corner, as tie-rod compliance $c \to 0$ ($\text{m/N}$), the extension $g$ (m) shrinks towards zero while their ratio $g/c$ (N) is the elastic tie-rod force approaching the rigid reaction.

</details>

<details class="nb-fold" markdown="1">
<summary>$E$ and $\text{order}$</summary>

Along the exact undamped motion of §4's sketch, mechanical energy $E(t)$ (J) is constant, so $\lvert E(T)/E(0) - 1 \rvert$ checks accuracy without a reference solution. Halving $h$ computes the empirical $\text{order} = \log_2(\text{error}_h / \text{error}_{h/2})$ separately for position and for energy.

</details>

</details>

</details>

A residual measures the equation; an error measures the answer. For $Ax = b$ with
computed $\hat x$ and residual $r = b - A\hat x$, $x - \hat x = A^{-1} r$, so

$$
\frac{\|\hat x - x\|}{\|x\|} \le \kappa(A)\, \frac{\|r\|}{\|b\|}.
$$

The book's check: $A = \begin{bmatrix} 1 & a \\ 0 & 1 \end{bmatrix}$, $b = (a, 1)$, exact
$x = (0, 1)$, and $b_2$ perturbed by $10^{-10}$. Move $a$.

<!-- table:cards -->

| $\kappa_\infty(A)$ | relative residual | relative error | bound $\kappa \cdot$ residual |
|---|---|---|---|
| 1.0e+06 | 1.0e-13 | 1.0e-07 | 1.0e-07 |

The residual shrinks as $a$ grows while the error does not: at large $\kappa$ a tiny
residual certifies nothing until the conditioning is multiplied in.

**Four checks on the corner**, none of which needs the exact answer.

**1. The residual, with the conditioning.** §1's Newton ends at
3.2e-16 with $\kappa(J) = 47$: an error estimate
near 1e-14 in coordinates of order 1.

**2. A second, independent method.** otkd's closed-form two-circle camber against
the Newton sweep: largest difference 2e-13
degrees over 81 frames. Least squares on the
two-leg model against Newton with the spare row dropped: 9.1e-16. Two
runs of the same code would not count: they share their mistakes.

**3. A limit case that returns a trusted model.** Stiffen the compliant tie rod
towards rigid (otkd's equilibrium solver, at rest, under the study's loads). The
extension goes to zero and the force converges, each decade changing it about ten
times less than the last: first order in $c$, the §3 penalty again.

<!-- table:cards -->

| compliance (m/N) | tie-rod extension (m) | tie-rod force g/c (N) | change from previous (N) |
| --- | --- | --- | --- |
| 1e-05 | -1.778e-04 | -17.7801 |  |
| 1e-06 | -1.880e-05 | -18.7956 | -1.0155 |
| 1e-07 | -1.890e-06 | -18.9035 | -0.1079 |
| 1e-08 | -1.891e-07 | -18.9144 | -0.0109 |
| 1e-09 | -1.892e-08 | -18.9155 | -0.0011 |

**4. A conserved quantity, and a convergence table.** With no damper the energy is
conserved, so its drift is a check with no reference solution: the committed
quarter-car run drifts by 6.3e-08. On the §4 sketch (tyre $2 \times 10^5$ N/m,
one second, against the exact solution from the matrix exponential), halving $h$:

<!-- table:cards -->

| h (ms) | position error | order | energy error | energy order |
| --- | --- | --- | --- | --- |
| 8 | 9.05e-03 |  | 6.13e-01 |  |
| 4 | 8.52e-04 | 3.41 | 3.17e-02 | 4.27 |
| 2 | 5.24e-05 | 4.02 | 1.03e-03 | 4.95 |
| 1 | 3.19e-06 | 4.04 | 3.22e-05 | 4.99 |

The position settles at order 4, RK4's order. The energy error settles near 5, one higher: per step $1 - |R(i h\omega)|^2 = (h\omega)^6/72 + \dots$, and $1/h$ steps give $h^5$. A convergence table checks the order *of the quantity you measure*.

> **Watch out.** Taking 'the solver converged' as 'the answer is right'.
>
> Convergence says the iteration reached a point where its own residual is small. It says nothing about conditioning, about which of two assemblies it found, or about whether the rows are the model you meant. Verification (the equations are solved right) and validation (they are the right equations) are separate questions.
>
> **Check:** residual times condition number; an independent second method; a limit case; a conserved quantity; and the pose against the previous frame.

<details class="nb-breaks" markdown="1">
<summary>When a small residual as evidence breaks</summary>

- **Assumes:** the problem is well conditioned and the equations are the ones you meant
- **When it fails:** the conditioning multiplies the residual into the error, and a converged answer to the wrong model looks exactly like a right one
- **Check:** $\kappa$ times the relative residual, an independent second method, a limit case that returns a trusted model, and a conserved quantity

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:999.0,&quot;tolerance&quot;:1.0}" markdown="1">

**Practice A (steps partly filled).** Replace the constraint $x = 1$ in $\min \tfrac12 x^2 - 2x$ by a spring of stiffness $k$. Stationarity of $\tfrac12 x^2 - 2x + \tfrac{k}{2}(x-1)^2$ gives $x_k = (2+k)/(1+k)$, so the constraint error is $x_k - 1 = 1/(1+k)$. For an error of at most $10^{-3}$: $1 + k \ge \;?$ Enter the smallest $k$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$1/(1+k) \le 10^{-3} \Rightarrow 1 + k \ge 1000 \Rightarrow k \ge 999$. The penalty force $k(x_k - 1) = k/(1+k)$ is then $0.999$, against the KKT multiplier $\lambda = 1$ that the saddle-point solve gives exactly.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:24.585451886114367,&quot;tolerance&quot;:0.3}" markdown="1">

**Practice B (with a hint).** A wheel of 17 kg on a tyre of $2 \times 10^5$ N/m and a suspension of $2.5 \times 10^4$ N/m. Estimate the largest stable RK4 step, in milliseconds, from the wheel alone.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\omega \approx \sqrt{2.25 \times 10^5 / 17} = 115.0$ rad/s, so $h \le 2\sqrt2/\omega = 24.6$ ms. The coupled two-mass value in §4 is within a few per cent: the body barely moves in the hop mode.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

Treat the body as fixed: the wheel sits between two springs in parallel, so $\omega \approx \sqrt{(k_s + k_t)/m_u}$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

RK4 on an undamped mode is stable for $h\omega \le 2\sqrt 2$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-6.0,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C (on your own).** A solve reports a relative residual of $10^{-14}$, and the matrix has $\kappa = 10^8$. Enter $\log_{10}$ of the bound on the relative error.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\kappa \cdot \|r\|/\|b\| = 10^8 \times 10^{-14} = 10^{-6}$, so $-6$: six digits you may trust, not fourteen.

</details>

</div>

## Mixed practice: which class, which method, and why?

Name the class before you pick an option.

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;M02&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;M03&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;M06&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;M05&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;M01&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;M07&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A four-bar linkage's output angle at a given crank angle. Which class, and which method?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q0" value="0"><span>An eigenvalue problem, because the linkage moves</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q0" value="1"><span>A square nonlinear system: Newton, from the last solved position</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q0" value="2"><span>Least squares, because a mechanism always has spare rules</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Nothing is asked about frequencies. A position at one crank angle is a root.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Two loop-closure rules, two unknown angles, full rank away from a toggle. Seeding from the last frame keeps the same assembly (M02).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A planar four-bar written with two loop equations has none spare. Least squares on a square system works but hides a singular Jacobian.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Fit a three-parameter tyre curve to 200 measured points. Which class, and which method?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q1" value="0"><span>Newton on the 200 equations</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q1" value="1"><span>Over-determined and inconsistent: least squares, and read the residual</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q1" value="2"><span>Constrained minimisation with a KKT system</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Two hundred equations in three unknowns have no exact solution with real data: the system is inconsistent, and Newton needs a square one.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The residual floor is the measurement noise and the model error; it is the answer, not a fault (M03).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

There is no constraint to price. Least squares is already an unconstrained minimisation.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A heat equation in a damper's oil, with a fine mesh. Which class, and which method?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q2" value="0"><span>An eigenvalue problem for the decay rates, and nothing else</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q2" value="1"><span>A stiff initial-value problem: an implicit time stepper</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q2" value="2"><span>Explicit RK4, because it is fourth order</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The rates describe it, but the question is the temperature over time: an initial-value problem.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The fastest diffusion mode scales like $1/\Delta x^2$; an explicit step would be set by it, not by the accuracy you need (M06).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Order does not buy stability: on a stiff problem RK4's step collapses to the fastest mode.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** The body-bounce and wheel-hop frequencies of a quarter car. Which class, and which method?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q3" value="0"><span>A generalised eigenvalue problem, K v = w^2 M v</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q3" value="1"><span>Time stepping, then read the period off the trace</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q3" value="2"><span>A root problem: find where the motion stops</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Linearise about the rest position, then the modes are the eigenpairs of $(K, M)$ (M05). §4 did exactly this.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That works for one mode and needs a long run; the frequencies are a property of the linearised system, not of one trajectory.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

An undamped motion never stops. Frequencies are eigenvalues, not roots.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** A new integrator's order, with no exact solution available. What do you compute?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q4" value="0"><span>The final residual, at one step size</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q4" value="1"><span>Runs at h, h/2 and h/4, and the observed order from successive differences</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q4" value="2"><span>The energy at the end, compared with the start</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A residual at one step says nothing about how the error scales with $h$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Richardson's ratio gives the order with no exact answer (M01), and §6's table is the same check against an exact one.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Energy drift is a good check, but its order can differ from the solution's: §6 found 5 against 4.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** How far the camber at rest spreads when every pivot is placed to within 0.5 mm. Which class, and which method?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q5" value="0"><span>Least squares on the pivot tolerances</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q5" value="1"><span>Averaging: sample the pivots, solve each corner, report the spread with an error bar</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8ae6449d5c-q5" value="2"><span>Newton once, at the worst-case pivots</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-8ae6449d5c-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Nothing is being fitted. The tolerances are inputs with a distribution, and the answer is a distribution of the output.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A spread over uncertain inputs is an average; Monte Carlo's error falls like $1/\sqrt N$ whatever the dimension (M07). Each sample is still a §1 Newton solve.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A worst case is a bound, not a spread, and with several pivots the worst combination is itself an optimisation.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. A square nonlinear system: Newton, from the last solved position.** Two loop-closure rules, two unknown angles, full rank away from a toggle. Seeding from the last frame keeps the same assembly (M02).

**2. Over-determined and inconsistent: least squares, and read the residual.** The residual floor is the measurement noise and the model error; it is the answer, not a fault (M03).

**3. A stiff initial-value problem: an implicit time stepper.** The fastest diffusion mode scales like $1/\Delta x^2$; an explicit step would be set by it, not by the accuracy you need (M06).

**4. A generalised eigenvalue problem, K v = w^2 M v.** Linearise about the rest position, then the modes are the eigenpairs of $(K, M)$ (M05). §4 did exactly this.

**5. Runs at h, h/2 and h/4, and the observed order from successive differences.** Richardson's ratio gives the order with no exact answer (M01), and §6's table is the same check against an exact one.

**6. Averaging: sample the pivots, solve each corner, report the spread with an error bar.** A spread over uncertain inputs is an average; Monte Carlo's error falls like $1/\sqrt N$ whatever the dimension (M07). Each sample is still a §1 Newton solve.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m08 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m08 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §6&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m08 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A corner model has 22 rows and 21 unknowns, and all 22 rows together have rank 21. Which solve fits, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q0" value="0"><span>No solve: more equations than unknowns has no solution</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q0" value="1"><span>Newton on any 21 of the rows: the extra one is spare</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q0" value="2"><span>Least squares, then an SVD to name the redundant row</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That holds for an inconsistent system. A redundant but consistent model has an exact solution that satisfies every row to round-off.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Only a row in the dependent set is spare. Dropping an independent row leaves rank $n - 1$: you removed a constraint, not a redundancy, and the solve is under-determined.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Rows minus rank is 1, so one row is redundant. Least squares solves the consistent over-determined system; the SVD's left null space says which rows depend on each other.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The two-leg corner's Jacobian is $22 \times 21$ with rank 21. Where does its redundancy show?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q1" value="0"><span>As a zero among its singular values</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q1" value="1"><span>In the left null space: a combination of rows that sums to zero</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q1" value="2"><span>As a large condition number</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A $22 \times 21$ matrix has $\min(22, 21) = 21$ singular values, and rank 21 means none is zero. The redundancy is not in that list.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A vector $u$ with $u^{\mathsf T} J = 0$ is a dependence among rows. Its support names the rows that say the same thing.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Its condition number is about 47. Redundancy and ill-conditioning are different things: a well-conditioned matrix can have a spare row.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The compliant corner's KKT matrix has blocks $H$ and $B^{\mathsf T}$ over $B$ and $0$, with 21 unknowns and 20 constraint rows. Why not use Cholesky or conjugate gradients on it?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q2" value="0"><span>It is symmetric but indefinite, with one negative eigenvalue per constraint row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q2" value="1"><span>It is singular whenever a constraint is active</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q2" value="2"><span>It is not symmetric</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c2" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** You replace a rigid joint with a spring of stiffness $k$ to avoid the saddle point. As $k$ grows,

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q3" value="0"><span>the constraint error falls like 1/k and the condition number grows like k</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q3" value="1"><span>the answer becomes exact once k is large enough</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q3" value="2"><span>the conditioning improves, because a stiffer spring is closer to rigid</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the trade: accuracy in the rule costs conditioning in the solve. The KKT form is exact at a fixed condition number, and pays with indefiniteness instead.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The constraint error is about $1/k$ times a force: it shrinks but never reaches zero. A penalty enforces the rule to within the stiffness you picked.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The other way round. The stiffness enters the matrix as $k B^{\mathsf T} B$, so its condition number grows roughly like $k$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** A quarter car with a tyre spring has a body bounce near 1.4 Hz and a wheel hop near 18 Hz. You want the bounce. What limits an explicit step size?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q4" value="0"><span>Neither: a fourth-order method is stable at any step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q4" value="1"><span>The wheel hop, even though you do not need it</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q4" value="2"><span>The body bounce, because it carries most of the energy</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Order is about accuracy as $h \to 0$. RK4's stability region on the imaginary axis ends at $|h\omega| = 2\sqrt 2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

An explicit method must keep $h\omega$ inside its stability region for every mode. The fast mode sets $h$; that is what stiffness means.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Accuracy for the bounce would allow a far larger step. Stability is decided by the fastest mode, whatever its energy.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** Newton's residual alternates between two values and never falls. The most likely cause?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q5" value="0"><span>The model has a redundant row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q5" value="1"><span>The tolerance is set too tight</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q5" value="2"><span>A Jacobian wrong by a constant factor, so each step overshoots</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c5" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** A linear solve reports a relative residual of $10^{-13}$, and $\kappa(A) = 10^6$. What can you say about the relative error?

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q6" value="0"><span>At most about 1e-7</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q6" value="1"><span>Nothing: the residual and the error are unrelated</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q6" value="2"><span>At most about 1e-13, the size of the residual</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c6" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="7" markdown="1">

**8.** Which second answer is real evidence that the rigid corner's Newton sweep is right?

<fieldset class="nb-options">
<legend class="sr-only">Question 8</legend>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q7" value="0"><span>The closed-form two-circle solution, compared frame by frame</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q7" value="1"><span>The same run with the tolerance halved</span></label>
  <label class="nb-option"><input type="radio" name="quiz-4cb5abb2d0-q7" value="2"><span>The same Newton code run from a different start</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c7" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c7" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-4cb5abb2d0-c7" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

An independent derivation shares none of Newton's code or rows. otkd's agreement between the two is $2 \times 10^{-13}$ degrees of camber.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That checks the stopping rule only. A wrong row is solved to the new tolerance just as happily.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It shares every mistake in the rows and the Jacobian, and from a far start it may return the other assembly, which is not a check either.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Least squares, then an SVD to name the redundant row.** Rows minus rank is 1, so one row is redundant. Least squares solves the consistent over-determined system; the SVD's left null space says which rows depend on each other.

**2. In the left null space: a combination of rows that sums to zero.** A vector $u$ with $u^{\mathsf T} J = 0$ is a dependence among rows. Its support names the rows that say the same thing.

**3. It is symmetric but indefinite, with one negative eigenvalue per constraint row.** With $B$ of full row rank and $H$ positive on the null space of $B$, the inertia is 21 positive and 20 negative. Cholesky and CG need positive definiteness.

**4. the constraint error falls like 1/k and the condition number grows like k.** That is the trade: accuracy in the rule costs conditioning in the solve. The KKT form is exact at a fixed condition number, and pays with indefiniteness instead.

**5. The wheel hop, even though you do not need it.** An explicit method must keep $h\omega$ inside its stability region for every mode. The fast mode sets $h$; that is what stiffness means.

**6. A Jacobian wrong by a constant factor, so each step overshoots.** With $J/2$ in place of $J$ every step is twice the Newton step and lands as far past the root as it started. Check the Jacobian by finite differences.

**7. At most about 1e-7.** $\kappa \cdot \|r\| / \|b\| = 10^6 \times 10^{-13} = 10^{-7}$. A small residual is evidence only after the conditioning has been multiplied in.

**8. The closed-form two-circle solution, compared frame by frame.** An independent derivation shares none of Newton's code or rows. otkd's agreement between the two is $2 \times 10^{-13}$ degrees of camber.

</details>

</div>

> **Keep these:**
>
> 1. The class is a property of how the model is written: rows, unknowns and rank decide it, and the solve follows.
> 2. Square and full rank: Newton. Rows above rank, rank $n$: least squares, then the left null space names the spare rows.
> 3. A constraint with a price is a KKT saddle point, indefinite with one negative eigenvalue per row; a penalty is definite, approximate to $1/k$ and conditioned like $k$.
> 4. An explicit step is set by the fastest mode; a stiff spring can be replaced by a constraint, or kept and stepped implicitly.
> 5. Read the residual history: linear, alternating, a floor, a rank drop. Then check the answer with $\kappa \cdot$ residual, a second method, a limit case and a conserved quantity.

## Your connection

Pick a model you work with. Write down its class as you posed it, one other way you could have posed it, and which check would tell you the two agree.

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $k \ge 999$.

**Practice B.** about 24.6 ms, from $\omega \approx 115$ rad/s.

**Practice C.** $-6$.

**Mixed practice.** Newton; least squares; implicit time stepping; a generalised eigenproblem; a convergence table from three runs; Monte Carlo with an error bar.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 A square system: Newton**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): Newton's method for nonlinear equations, its quadratic convergence and line-search globalisation (ch. 11).
- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): the rows, the rank test that chooses the solver, and each example's row table (`docs/problem-mapping.md` §4 and §8).

**§2 A spare row: least squares and the SVD**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): the SVD and the subspaces it reveals (lectures 4–5) and least-squares problems (lecture 11).

**§3 A compliant joint: the KKT saddle point**

- [Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems](https://doi.org/10.1017/S0962492904000212): when a saddle-point matrix is nonsingular, its inertia, and the penalty, Schur-complement and Krylov solvers.
- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): the KKT conditions (ch. 12) and why the quadratic penalty's Hessian grows ill-conditioned (ch. 17).

**§4 A moving corner: stiffness and modes**

- [Hairer and Wanner (1996), Solving Ordinary Differential Equations II](https://doi.org/10.1007/978-3-642-05221-7): stiffness and the stability regions of explicit and implicit methods, and constrained mechanical systems as differential-algebraic equations.
- [Hairer, Lubich and Wanner (2006), Geometric Numerical Integration](https://doi.org/10.1007/3-540-30666-8): why some integrators keep the energy over long runs and general-purpose ones drift.

**§6 Is the answer right?**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): conditioning and the bound from relative residual to relative error (lecture 12).
- [LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations](https://doi.org/10.1137/1.9780898717839): measuring errors and observed orders from refined runs (appendix A).

</details>

---

*Compiled from `notebooks/methods/m08_choosing_the_class.py` — run locally with `cd notebooks && uv run marimo edit methods/m08_choosing_the_class.py` for live Python scratch cells.*

**Back to the book:** [The same corner, five ways](../index.md) · [The class is a choice](../../choosing-the-class/index.md)
