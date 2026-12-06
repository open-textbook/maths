---
title: "Study notes: Bushes are not rigid"
kind: study-notes
generated_from: notebooks/suspension/s06_bushes_are_not_rigid.py
source_hash: 93fe6fb690236608
chapter: 1
section: "1.5"
---

:::figure study-notes

# S06 — Bushes are not rigid

A car's joints are rubber bushes, so under load a joint gives a little and the wheel
sits somewhere the rigid linkage did not put it. With no mass and no time, where it
sits is an **equilibrium**: the pose that minimises stored energy minus the work of
the load, subject to the joints that stay rigid. That is a constrained minimisation,
its stationarity is a KKT system, and the multipliers it returns are the forces in
the joints. This notebook runs otkd's own equilibrium solver on the bushed corner
and asks what the bush does to the chapter's answer.

Book: `books/maths-applied`, Chapter 1, §1.5 *Bushes are not rigid* (Walkthrough, and
Deeper: *Why equilibrium is not a simulation*). Design: `solvers/otkd/docs/problem-mapping.md`
§5 and `config-layer.md` §3. The solver runs live here, cached after the first run.

> **The question.** Put a bush of 1 MN/m (1 kN/mm) at the upper ball joint and load the wheel centre as a front wheel is loaded braking in a corner. How much camber does the bush add, and does stiffening it always bring the answer back to the rigid model?

> **By the end you can:**
>
> - write a bushed corner as a constrained minimum, its stationarity as a KKT system in $(q, \lambda)$, and say why that system is a saddle point
> - read the joint reactions and the tie-rod force off $\lambda$, with units and sign, and check them with a force balance
> - answer the chapter's camber question with a bush, and attach a tolerance to the right quantity
> - measure the order of the stiff limit, and find where rounding ends it (the V) from the conditioning of the KKT matrix
> - decide from the rigid multipliers which components deserve compliance, and why a bush's radial and axial rates matter differently
>
> **Assumes:** M01 (order and the round-off V), M04 §6 and M08 §3 (the KKT saddle point), and the rigid double wishbone.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-4613221fb1" data-nb-payload="{&quot;id&quot;:&quot;pred-4613221fb1&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s06 §2&quot;}" markdown="1">

**Predict first.** Try first: with a 1 MN/m bush at the upper ball joint and the study's loads (3.5 kN down and 1.8 kN outboard at the wheel centre), the camber at rest moves away from the rigid value by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-4613221fb1" value="0"><span>0.002 degrees</span></label>
  <label class="nb-option"><input type="radio" name="pred-4613221fb1" value="1"><span>2 degrees</span></label>
  <label class="nb-option"><input type="radio" name="pred-4613221fb1" value="2"><span>0.2 degrees</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the 100 MN/m bush. The shift is first order in the compliance, so a hundred times stiffer gives a hundred times less.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would need the top of the upright to move about 13 mm sideways. A 1 kN/mm bush carrying about 1.2 kN moves about 1.2 mm.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The bush carries about 1.2 kN sideways and deflects about 1.2 mm; over the 0.37 m between the ball joints that is about 0.003 rad.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 0.2 degrees.** The bush carries about 1.2 kN sideways and deflects about 1.2 mm; over the 0.37 m between the ball joints that is about 0.003 rad.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s05 §6&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s04 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s02 §1&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The constraints $r(q, g) = 0$ hold for every geometry $g$ near the design. Differentiating gives $dq/dg$ =

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q0" value="0"><span>minus J_q inverse times J_g</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q0" value="1"><span>J_g divided by the residual</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q0" value="2"><span>J_q times J_g</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$J_q\,dq/dg + J_g = 0$, so $dq/dg = -J_q^{-1}J_g$: one linear solve per geometry number, with the Jacobian Newton already has.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The residual is zero at a solution; the derivative comes from differentiating the identity $r(q(g), g) = 0$, not from dividing by it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The chain rule gives $J_q\,dq/dg = -J_g$; solving it needs the inverse of $J_q$, not a product.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** A $22 \times 21$ Jacobian has rank 21. How many singular values does it have, and how many of them are zero?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q1" value="0"><span>21, and none is zero</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q1" value="1"><span>22, and one is zero: the spare row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q1" value="2"><span>21, and one is zero: the spare row</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c1" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The front view has three moving bodies and four planar pin joints, each removing two freedoms. How many degrees of freedom does it have?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q2" value="0"><span>1</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q2" value="1"><span>3</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5a6203104c-q2" value="2"><span>0</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5a6203104c-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$3 \times 3 - 4 \times 2 = 1$: fix the lower arm's angle and the rest follows, up to the choice of assembly.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Three bodies give nine freedoms before the joints; each pin takes two of them. Forgetting the joints leaves one freedom per body.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Zero is a structure that cannot move, and this one has wheel travel. Each pin removes two freedoms, not three: nine minus eight.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. minus J_q inverse times J_g.** $J_q\,dq/dg + J_g = 0$, so $dq/dg = -J_q^{-1}J_g$: one linear solve per geometry number, with the Jacobian Newton already has.

**2. 21, and none is zero.** $\min(22, 21) = 21$ values, and rank 21 leaves none at zero. The redundancy $m - r = 1$ is a column of $U$ beyond the rank, not a singular value.

**3. 1.** $3 \times 3 - 4 \times 2 = 1$: fix the lower arm's angle and the rest follows, up to the choice of assembly.

</details>

</div>

## 1. One word changes: a bush as a potential

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given rigid rows $\Phi: \mathbb{R}^{n} \to \mathbb{R}^{m}$, spring components $g_i: \mathbb{R}^{n} \to \mathbb{R}$ with compliances $c_i > 0$ ($i = 1, \dots, s$) and a load $F \in \mathbb{R}^{3}$ at the wheel centre, find $q^* \in \mathbb{R}^{n}$ that minimises $\Pi$ subject to $\Phi(q) = 0$, and $\lambda^* \in \mathbb{R}^{m}$ with $\nabla\Pi(q^*) - \Phi_q(q^*)^{\mathsf T}\lambda^* = 0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\mathbb{N}$ | pose coordinates, seven per moving body |
| $q$ | $\mathbb{R}^{n}$ | the pose (unknown): each body's position (m) and unit quaternion |
| $m$ | $\mathbb{N}$ | number of rigid rows |
| $\Phi$ | $\mathbb{R}^{n} \to \mathbb{R}^{m}$ | rigid rows: joints and tie rod (m, or $\sin(\theta/2)$ components), the driver (rad), quaternion norms |
| $s$ | $\mathbb{N}$ | number of spring components: 0, 1 or 3 here |
| $g_i$ | $\mathbb{R}^{n} \to \mathbb{R}$ | deflection of spring component $i$ (m) |
| $c_i$ | $(0, \infty)$ | compliance of component $i$ (m/N); its rate is $1/c_i$ (N/m) |
| $F$ | $\mathbb{R}^{3}$ | load at the wheel centre (N), data |
| $x$ | $\mathbb{R}^{n} \to \mathbb{R}^{3}$ | wheel-centre position (m) |
| $\Pi$ | $\mathbb{R}^{n} \to \mathbb{R}$ | potential: spring energy minus the load's work (J) |
| $\lambda$ | $\mathbb{R}^{m}$ | multipliers, one per rigid row (unknown, with $q$) |
| $L$ | $\mathbb{R}^{n} \times \mathbb{R}^{m} \to \mathbb{R}$ | Lagrangian $\Pi - \lambda^{\mathsf T}\Phi$ (J) |
| $B$ | $\mathbb{R}^{m \times n}$ | constraint Jacobian $\Phi_q$ |
| $a_i$ | $\mathbb{R}^{n}$ | gradient $\nabla g_i$ of a spring's deflection |
| $H_0$ | $\mathbb{R}^{n \times n}$ | curvature of the load and the rigid rows, symmetric (J per unit of $q$ squared) |
| $K$ | $\mathbb{R}^{(n+m) \times (n+m)}$ | KKT matrix: symmetric, indefinite |
| $r$ | $\mathbb{R}^{n+m} \to \mathbb{R}^{n+m}$ | KKT residual otkd minimises, stationarity divided by $F_{\mathrm{ref}}$ |
| $F_{\mathrm{ref}}$ | $(0, \infty)$ | load scale $\max(1, \sum \lVert F \rVert)$ (N) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Replacing $s$ locked joint components with springs moves those rows $g_i$ out of the rigid constraints $\Phi: \mathbb{R}^n \to \mathbb{R}^m$ and into the stored-energy potential $\Pi(q) = \sum_i g_i(q)^2/(2 c_i) - F \cdot x(q)$, where the load $F \in \mathbb{R}^3$ does work on the wheel centre $x(q)$. Introducing multipliers $\lambda \in \mathbb{R}^m$ forms the Lagrangian $L(q, \lambda) = \Pi(q) - \lambda^{\mathsf T}\Phi(q)$, whose stationarity equations $\nabla\Pi(q) - B^{\mathsf T}\lambda = 0$ and $\Phi(q) = 0$ define the $(n + m)$-dimensional KKT residual $r$ (with stationarity scaled by $F_{\mathrm{ref}}$). Differentiating once more assembles the symmetric indefinite KKT matrix $K$ from the constraint Jacobian $B$, the spring gradients $a_i$, the compliances $c_i$, and the curvature $H_0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\Phi$ and $B$ — rigid rows and their Jacobian</summary>

$\Phi: \mathbb{R}^n \to \mathbb{R}^m$ collects every row that stays locked: the remaining hard joint and tie-rod constraints, the driver row (rad), and the 3 unit-quaternion norms. Its Jacobian $B = \Phi_q \in \mathbb{R}^{m \times n}$ has one row per rigid constraint and one column per pose coordinate.

</details>

<details class="nb-fold" markdown="1">
<summary>$g<em>i$, $c</em>i$, and $a_i$ — compliance versus stiffness</summary>

Each compliant component has deflection $g_i(q)$ (m) and compliance $c_i > 0$ (m/N), the reciprocal of stiffness $k_i = 1/c_i$ (N/m); storing $c_i$ lets $c_i = 0$ recover the rigid row. Its gradient $a_i = \nabla g_i \in \mathbb{R}^n$ enters the energy gradient as $(g_i/c_i)a_i$ and the Hessian as $a_i a_i^{\mathsf T}/c_i$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Pi$ and $L$ — potential energy and Lagrangian</summary>

Both have units of joules (N·m): $\Pi$ subtracts the load's work $F \cdot x(q)$ from the quadratic spring energy so equilibrium is a constrained minimum. The Lagrangian $L = \Pi - \lambda^{\mathsf T}\Phi$ brings in the rigid constraints with a minus sign, matching otkd's convention.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lambda$ — multipliers and mixed units</summary>

One unknown per rigid row, solved jointly with $q \in \mathbb{R}^n$. Each $\lambda_j$ has units of joules divided by the units of row $\Phi_j$: newtons for a row in metres, newton-metres for a row in radians, and dimensionless for a quaternion norm.

</details>

<details class="nb-fold" markdown="1">
<summary>$H_0$ and $K$ — the KKT saddle-point matrix</summary>

$K \in \mathbb{R}^{(n+m) \times (n+m)}$ has blocks $H = H_0 + \sum_i a_i a_i^{\mathsf T}/c_i$ and $B$, where $H_0$ gathers the second derivatives of $-F \cdot x(q)$ and $-\lambda^{\mathsf T}\Phi(q)$. Because of the zero bottom-right block, $K$ is symmetric but indefinite: a minimum in $q$ and a maximum in $\lambda$.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$ and $F_{\mathrm{ref}}$ — otkd&#x27;s scaled KKT residual</summary>

otkd passes $r: \mathbb{R}^{n+m} \to \mathbb{R}^{n+m}$ to SciPy's `least_squares` (`trf`), dividing the $n$ stationarity equations by $F_{\mathrm{ref}} = \max(1, \sum \lVert F \rVert)$ (N) so their scale matches the unscaled rigid rows $\Phi(q)$.

</details>

</details>

</details>

The rigid corner has three moving bodies, seven pose coordinates each (a position and
a unit quaternion): $n = 21$ unknowns, and 21 rows that Newton
solves. In `double-wishbone-ubj` the upper ball joint's three translations change mode
from `locked` to `spring`, and nothing else in the model changes:

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/examples/double-wishbone-ubj/topology.yaml:28-31</summary>

```yaml
  # The three translations of a spherical joint are locked; here they are springs, which is a
  # bush at the upper ball joint and not a different kind of joint.
  - {name: uca-up, kind: spherical, a: uca, b: up, site: ubj,
     modes: {tx: spring, ty: spring, tz: spring}}
```

</details>

A spring component is not a row $g_i = 0$. It is free but resisted: it stores
$\tfrac12 g_i^2 / c_i$, where $g_i$ is its deflection and $c_i$ its **compliance** in
m/N (the rate is $1/c_i$). The load $F$ at the wheel centre $x$ does work $F \cdot x$
as the wheel moves. With no mass there is no time, and the pose minimises the
potential

$$
\Pi(q) = \sum_i \frac{g_i(q)^2}{2 c_i} - F \cdot x(q)
\quad \text{subject to} \quad \Phi(q) = 0 ,
$$

where $\Phi$ is the $m = 18$ rows that stay rigid:
14 hard rows (the joints and the tie rod), 1 driver row
(the lower arm's angle, held at its design value) and 3 quaternion
norms. The minus sign matters: a force does work when its point moves its way, so the
energy falls and the equilibrium is a minimum.

Add a multiplier per rigid row. otkd's Lagrangian is $L = \Pi - \lambda^{\mathsf T}\Phi$,
and making it stationary in $q$ and in $\lambda$ gives

$$
\nabla \Pi(q) - \Phi_q(q)^{\mathsf T} \lambda = 0, \qquad \Phi(q) = 0 :
$$

$n + m$ equations in $n + m$ unknowns, no null-space basis needed. Write
$a_i = \nabla g_i$ and $B = \Phi_q$. Differentiating once more, and flipping the sign
of $\lambda$ to make it symmetric, the Newton matrix is the **KKT matrix**

$$
K = \begin{bmatrix} H & B^{\mathsf T} \\ B & 0 \end{bmatrix}, \qquad
H = H_0 + \sum_i \frac{a_i a_i^{\mathsf T}}{c_i} ,
$$

where $H_0$ collects the curvature of the load and of the rigid rows, terms of the
size of the load. If $B$ has full row rank and $H$ is positive on the null space of
$B$, $K$ has $n$ positive and $m$ negative eigenvalues: a **saddle point**, a minimum
in $q$ and a maximum in $\lambda$. Cholesky and conjugate gradients need positive
definiteness, so otkd does neither. It hands the residual to SciPy's `least_squares`
(`trf`), which minimises $\tfrac12\|r\|^2$; the Gauss–Newton matrix $J^{\mathsf T}J$
of that is positive semidefinite whatever the signs in $J$, and the KKT point is where
the minimum is zero. Pick which components are springs; the matrices are built at the
rigid answer with $c = 10^{-6}$ m/N.

<!-- table:cards -->

| springs | rigid rows $m$ | free directions $n - m$ | otkd's class and solver | size of $K$ | eigenvalues + / − / 0 | condition number |
|---|---|---|---|---|---|---|
| 3 | 18 | 3 | equilibrium: `equilibrium` on the KKT residual | 39 | 21 / 18 / 0 | 1.96e+11 |

A spring frees a coordinate and adds an equilibrium condition, so the bushed model is the same size as its rigid twin; what changes is the class. With no spring the condition number is that of the square Jacobian $B$. Each spring removes one rigid row, and with it one negative eigenvalue of $K$: the inertia stays $(n, m, 0)$.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.equilibrium.equilibrium` — `solvers/otkd/src/open_textbook/otkd/solvers/equilibrium.py:34`</summary>

otkd's equilibrium: the KKT residual in $(q, \lambda)$, stationarity scaled by the load, solved by `trf` with a finite-difference Jacobian. Converged means rigid rows below $10^{-12}$ and stationarity below $10^{-9}$.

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
<summary>When the KKT solve breaks</summary>

- **Assumes:** $B = \Phi_q$ has full row rank at the answer, and $H$ is positive on the null space of $B$, so the KKT point is an isolated constrained minimum
- **When it fails:** a redundant rigid row makes $\lambda$ non-unique (least squares returns one member of a family); a stationary point on another branch zeroes the residual just as well
- **Check:** the rank of $B$ at the answer, the inertia $(n, m, 0)$ of the KKT matrix, and the pose against the rigid one

</details>

## 2. The chapter's question, with a bush

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the bushed corner of §1 under the study load $F$, the lower-arm angle $\theta \in \Theta$, a bush compliance $c > 0$ shared by its three components and a tolerance $\tau$, find the camber shift $\Delta\gamma_c(\theta) = \gamma_c(\theta) - \gamma_0(\theta)$ at rest and the change over the travel $\delta_c$, and the stiffness $1/c$ at which each differs from the rigid model by $\tau$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\Theta$ | $[-0.1, 0.1]$ | the travel: lower-arm angles (rad), the driver's input |
| $\theta$ | $\Theta$ | lower-arm angle (rad); at rest $\theta = 0$ |
| $c$ | $(0, \infty)$ | bush compliance in each of $x, y, z$ (m/N) |
| $k$ | $(0, \infty)$ | bush stiffness $1/c$ (N/m, quoted in MN/m) |
| $F$ | $\mathbb{R}^{3}$ | load at the wheel centre (N), from the study file |
| $u$ | $\mathbb{R}^{3}$ | bush deflection $(g_x, g_y, g_z)$ (m) |
| $\gamma_c$ | $\Theta \to \mathbb{R}$ | camber of the bushed corner (deg), positive with the top outboard |
| $\gamma_0$ | $\Theta \to \mathbb{R}$ | camber of the rigid corner (deg) |
| $\Delta\gamma_c$ | $\Theta \to \mathbb{R}$ | camber shift from the rigid model (deg) |
| $\delta_c$ | $\mathbb{R}$ | change over the travel, $\gamma_c(-0.1) - \gamma_c(0.1)$ (deg) |
| $\tau$ | $(0, \infty)$ | tolerance, a tenth of a degree (deg) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

For a fixed study load $F \in \mathbb{R}^3$ and a uniform bush compliance $c > 0$ (stiffness $k = 1/c$), solving the §1 equilibrium at every lower-arm angle $\theta \in \Theta = [-0.1, 0.1]$ rad yields a bush deflection $u \in \mathbb{R}^3$ and a bushed camber curve $\gamma_c(\theta)$. Comparing $\gamma_c$ against the rigid baseline $\gamma_0$ produces two distinct measures: the pointwise shift $\Delta\gamma_c(\theta) = \gamma_c(\theta) - \gamma_0(\theta)$ (evaluated at rest, $\theta = 0$) and the total change over the travel $\delta_c = \gamma_c(-0.1) - \gamma_c(0.1)$. Testing both measures against the tolerance $\tau = 0.1^\circ$ determines the stiffness $k$ needed for each question.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$c$ and $k$ — compliance and stiffness units</summary>

otkd parametrises each bush component by compliance $c$ in m/N, whereas engineers usually quote stiffness $k = 1/c$ in MN/m (so $1\ \text{MN/m} = 10^6\ \text{N/m} = 1\ \text{kN/mm}$ corresponds to $c = 10^{-6}$ m/N). Here all three components $x, y, z$ of the upper ball joint share one value $c$.

</details>

<details class="nb-fold" markdown="1">
<summary>$u$ — bush deflection vector</summary>

The triple $(g_x, g_y, g_z) \in \mathbb{R}^3$ of translational deflections at the upper ball joint (m; tables report $\lVert u \rVert$ in mm). At $c = 0$ (rigid), $u = 0$ identically.

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma<em>c$ and $\gamma</em>0$ — bushed versus rigid camber</summary>

Both map $\theta \in [-0.1, 0.1]$ rad to wheel camber in degrees, positive when the top of the wheel leans outboard. $\gamma_0$ is the $c = 0$ rigid sweep; $\gamma_c$ is the equilibrium sweep under the study load $F$ at compliance $c$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta\gamma<em>c$ versus $\delta</em>c$ — two different camber quantities</summary>

$\Delta\gamma_c(\theta) = \gamma_c(\theta) - \gamma_0(\theta)$ compares the bushed and rigid models at the same angle $\theta$ (e.g. at rest, $\theta = 0$). By contrast, $\delta_c = \gamma_c(-0.1) - \gamma_c(0.1)$ measures the curve's span from droop to bump, so comparing $\delta_c$ with $\delta_0$ isolates how the bush changes the slope rather than the offset.

</details>

<details class="nb-fold" markdown="1">
<summary>$\tau$ — tolerance</summary>

The target accuracy $\tau = 0.1^\circ$ from the chapter question. Attaching $\tau$ to $\lvert \Delta\gamma_c(0) \rvert$ versus $\lvert \delta_c - \delta_0 \rvert$ can require different minimum stiffnesses $k$.

</details>

</details>

</details>

The chapter asks how far the camber moves, and how little model answers it to a tenth of a
degree. Load the corner as the study file does: 3500 N down and
1800 N outboard at the wheel centre, the lower arm held at its design angle,
and solve the bushed corner with $c = 10^{-6}$ m/N in each of the three components. otkd
measures camber from the axle direction, positive when the top of the wheel leans
outboard; the rigid corner's camber at rest is 0.0°. Your prediction at
the top is answered here.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-4613221fb1" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

otkd's equilibrium, run here: camber at rest **+0.1796°** and toe +0.2633°. The bush deflects +1.198 mm in $x$, -0.098 mm in $y$ and +0.175 mm in $z$: the top of the upright is pushed outboard, and the wheel leans with it. The committed export (`double-wishbone-ubj`) gives +0.1796° at the same rung, so the live solve and the book's numbers agree. The export sweeps four stiffnesses over the travel, θ from −0.1 to 0.1 rad:

<!-- table:cards -->

| stiffness (MN/m) | deflection (mm) | shift at rest (deg) | change over travel (deg) | minus rigid change (deg) |
| --- | --- | --- | --- | --- |
| 0.2 | 6.143 | 0.9086 | 2.0828 | +0.0549 |
| 1 | 1.215 | 0.1796 | 2.0397 | +0.0118 |
| 10 | 0.121 | 0.0179 | 2.0291 | +0.0012 |
| 100 | 0.012 | 0.0018 | 2.0280 | +0.0001 |

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="camber (deg) against lower-arm angle θ (rad)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.05</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.05</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.1</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-1.26</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.641</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-0.0211</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.599</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.22</text><polyline points="74.0,60.9 79.8,62.5 85.6,64.2 91.4,65.9 97.2,67.6 103.0,69.3 108.8,71.0 114.6,72.7 120.4,74.5 126.2,76.2 132.0,78.0 137.8,79.8 143.6,81.6 149.4,83.4 155.2,85.2 161.0,87.0 166.8,88.8 172.6,90.7 178.4,92.5 184.2,94.4 190.0,96.3 195.8,98.2 201.6,100.1 207.4,102.0 213.2,103.9 219.0,105.8 224.8,107.8 230.6,109.7 236.4,111.7 242.2,113.7 248.0,115.7 253.8,117.7 259.6,119.7 265.4,121.7 271.2,123.8 277.0,125.8 282.8,127.9 288.6,129.9 294.4,132.0 300.2,134.1 306.0,136.2 311.8,138.4 317.6,140.5 323.4,142.6 329.2,144.8 335.0,147.0 340.8,149.1 346.6,151.3 352.4,153.5 358.2,155.8 364.0,158.0 369.8,160.2 375.6,162.5 381.4,164.8 387.2,167.0 393.0,169.3 398.8,171.6 404.6,174.0 410.4,176.3 416.2,178.6 422.0,181.0 427.8,183.4 433.6,185.7 439.4,188.1 445.2,190.6 451.0,193.0 456.8,195.4 462.6,197.9 468.4,200.3 474.2,202.8 480.0,205.3 485.8,207.8 491.6,210.3 497.4,212.8 503.2,215.3 509.0,217.9 514.8,220.5 520.6,223.0 526.4,225.6 532.2,228.2 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">rigid</text><polyline points="74.0,45.1 85.6,48.5 97.2,52.0 108.8,55.4 120.4,58.9 132.0,62.5 143.6,66.1 155.2,69.7 166.8,73.4 178.4,77.2 190.0,80.9 201.6,84.8 213.2,88.6 224.8,92.5 236.4,96.5 248.0,100.5 259.6,104.5 271.2,108.6 282.8,112.8 294.4,117.0 306.0,121.2 317.6,125.5 329.2,129.8 340.8,134.2 352.4,138.6 364.0,143.1 375.6,147.6 387.2,152.1 398.8,156.8 410.4,161.4 422.0,166.1 433.6,170.9 445.2,175.7 456.8,180.6 468.4,185.5 480.0,190.5 491.6,195.5 503.2,200.6 514.8,205.7 526.4,210.9 538.0,216.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="152" y1="16" x2="174" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="180" y="20" font-size="13" class="text-ink">bush, 1 MN/m</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">lower-arm angle θ (rad)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">camber (deg)</text></svg>
</div>

**The bush moves the curve more than it tilts it.** The load is constant, so the
deflection is nearly constant, and the camber changes by about the same amount
at every θ. At 1 MN/m the shift at rest is 0.180°, but the change over
the travel differs from the rigid 2.028° by
+0.012°.

So a tenth of a degree gives two answers. **Of the camber at rest**: the shift is
first order in $c = 1/k$, so it reaches 0.1° at
$k = 0.1796 / 0.1 \times 1$ MN/m $= 1.80$ MN/m.
**Of the change over the travel**: even the softest rung, 0.2 MN/m, is inside
it (+0.055°). Which stiffness
the model needs depends on which quantity the tolerance is on. The book's §1.5
ladder quotes the same magnitudes at rest.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When the tolerance comparison breaks</summary>

- **Assumes:** the effect left out is measured on the quantity the question is about, under the load the question is about
- **When it fails:** attached to a nearby quantity it gives a threshold many times off; with no load the effect is zero at any stiffness
- **Check:** write the quantity and the load next to the tolerance, and print the bush deflection to see it is not zero

</details>

## 3. What the multipliers mean

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the rigid corner (every compliance zero, so $m = n$) at the pose the driver fixes, its Jacobian $B$, the wheel-centre Jacobian $J_x$ and a load $F$, find $\lambda \in \mathbb{R}^{n}$ with $B^{\mathsf T}\lambda = -J_x^{\mathsf T}F$, and for each joint $j$ the force $f_j = (B_{R_j}^{\mathsf T}\lambda_{R_j})_U$ it puts on the upright.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\mathbb{N}$ | pose coordinates and, here, rows (21) |
| $B$ | $\mathbb{R}^{n \times n}$ | Jacobian of all rows at the rigid pose, $\Phi_q$ |
| $J_x$ | $\mathbb{R}^{3 \times n}$ | wheel-centre Jacobian $\partial x / \partial q$ |
| $F$ | $\mathbb{R}^{3}$ | load at the wheel centre (N); $F_x$ and $F_z$ are the sliders |
| $\lambda$ | $\mathbb{R}^{n}$ | multipliers: N for a row in metres, N·m for one in radians |
| $g_i, c_i$ | $\mathbb{R}, (0, \infty)$ | a spring row's deflection (m) and compliance (m/N), for comparison |
| $R_j$ | $\subset \{1, \dots, n\}$ | the rows of joint $j$ |
| $U$ | $\subset \{1, \dots, n\}$ | the upright's three position coordinates |
| $f_j$ | $\mathbb{R}^{3}$ | force of joint $j$ on the upright (N) |
| $p_k$ | $\mathbb{R}^{3}$ | a named point at the rigid pose: lbj, ubj, wc, tri, tro (m) |
| $e$ | $S^{2}$ | unit vector of the steering axis, lbj to ubj |
| $M_e$ | $\mathbb{R}$ | moment of the load about the steering axis (N·m) |
| $\ell$ | $\mathbb{R}$ | moment about that axis of a unit push along the tie rod (m) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Setting every compliance to zero turns the corner back into the square rigid system ($m = n = 21$), where the driver locks the pose and the Jacobian $B$ is independent of the load $F$. Stationarity of the Lagrangian then reduces to the single linear system $B^{\mathsf T}\lambda = -J_x^{\mathsf T}F$, mapping the wheel-centre load $F \in \mathbb{R}^3$ linearly through $J_x^{\mathsf T}$ to the multiplier vector $\lambda \in \mathbb{R}^{21}$. Extracting each joint $j$'s rows $R_j$ on the upright's position coordinates $U$ gives its physical force $f_j = (B_{R_j}^{\mathsf T}\lambda_{R_j})_U$ on the upright, which can be checked independently against the steering-axis moment balance using $e$, $M_e$, and $\ell$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$B$ and $J_x$ — how the load enters stationarity</summary>

$B = \Phi_q \in \mathbb{R}^{21 \times 21}$ is the full square constraint Jacobian at the rigid pose, and $J_x = \partial x/\partial q \in \mathbb{R}^{3 \times 21}$ maps pose variations to wheel-centre displacement. The virtual work of $F$ is $F^{\mathsf T} J_x\,\delta q$, so $-J_x^{\mathsf T} F \in \mathbb{R}^{21}$ is the generalised-force vector on the right-hand side of $B^{\mathsf T}\lambda = -J_x^{\mathsf T}F$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lambda$ and $(g<em>i, c</em>i)$ — sign and units of multipliers</summary>

Comparing a spring's energy gradient $(g_i/c_i)\nabla g_i$ against a rigid row's contribution $-\lambda_i \nabla\Phi_i$ shows that $-\lambda_i$ is row $i$'s tension. Each entry carries units of joules per unit of its row: newtons for a row in metres, newton-metres for a row in radians, and no physical force for quaternion-norm rows.

</details>

<details class="nb-fold" markdown="1">
<summary>$R<em>j$, $U$, and $f</em>j$ — projecting multipliers onto the upright</summary>

$R_j \subset \{1, \dots, 21\}$ selects the rows belonging to joint $j$ (`lca-up`, `uca-up`, or `tie-rod`), and $U \subset \{1, \dots, 21\}$ selects the upright's three translation coordinates. Restricting $B^{\mathsf T}\lambda$ to those indices gives $f_j \in \mathbb{R}^3$, the force (N) that joint $j$ exerts on the upright.

</details>

<details class="nb-fold" markdown="1">
<summary>$p_k$ and $e$ — named points and the steering axis</summary>

$p_k \in \mathbb{R}^3$ (m) denotes the world coordinates of `lbj`, `ubj`, `wc`, `tri`, or `tro` at the rigid pose. The dimensionless unit vector $e = (p_{\text{ubj}} - p_{\text{lbj}})/\lVert p_{\text{ubj}} - p_{\text{lbj}} \rVert \in S^2$ defines the steering (kingpin) axis through both ball joints.

</details>

<details class="nb-fold" markdown="1">
<summary>$M_e$ and $\ell$ — moment balance about the steering axis</summary>

$M_e = ((p_{\text{wc}} - p_{\text{lbj}}) \times F) \cdot e$ (N·m) is the moment of the load $F$ about the steering axis $e$. $\ell$ (m) is the moment about $e$ produced by a unit push along the tie rod from `tri` to `tro`, so static moment balance about $e$ determines the tie-rod force as $-M_e / \ell$.

</details>

</details>

</details>

Set every compliance to zero: the bush rows become rigid rows, and the corner is the
square rigid model again, with one multiplier per row. What is a multiplier? Compare
a spring row with a rigid one in the stationarity condition. A spring row
contributes $(g_i/c_i)\,a_i$ to $\nabla\Pi$: its tension $g_i/c_i$ times the
direction in which it stretches. A rigid row contributes $-\lambda_i a_i$ instead.
So **$-\lambda_i$ is the tension of row $i$**: the force the row must carry to keep
$g_i = 0$. Its unit is the unit of energy over the unit of the row: newtons for a
row in metres, newton-metres for a row in radians.

Because the driver row fixes the pose, $B$ does not depend on the load, and in the
rigid corner $B^{\mathsf T}\lambda = \nabla\Pi = -J_x^{\mathsf T}F$ is one linear
solve: the reactions are linear in the load. The tie rod is the row that stops the
wheel steering.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-bcd630ed40" data-nb-payload="{&quot;id&quot;:&quot;pred-bcd630ed40&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s06 §3&quot;}" markdown="1">

**Predict first.** In the rigid corner under the study's loads, the tie rod's force (its multiplier) is about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-bcd630ed40" value="0"><span>2 kN</span></label>
  <label class="nb-option"><input type="radio" name="pred-bcd630ed40" value="1"><span>500 N</span></label>
  <label class="nb-option"><input type="radio" name="pred-bcd630ed40" value="2"><span>20 N</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the size of the loads themselves. The ball joints take them; the tie rod only stops the upright turning about the line through the ball joints.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would make the tie rod a main load path. Statics does not share the load out evenly: the moment about the steering axis decides the tie rod's part.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The ball-joint forces pass through the steering axis, so only the tie rod resists a moment about it. The load's moment about that axis is small, because the wheel centre sits close to it.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 20 N.** The ball-joint forces pass through the steering axis, so only the tie rod resists a moment about it. The load's moment about that axis is small, because the wheel centre sits close to it.

</details>

</div>

:::figure nb-s06-bush

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-bcd630ed40" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

The tie rod's multiplier is **18.92** (row in metres, so newtons): 18.9 N of compression. Below, each joint's force on the upright is that joint's rows of $B^{\mathsf T}\lambda$, in the upright's position coordinates. Together with the load they balance:

<!-- table:cards -->

| force on the upright | x (N) | y (N) | z (N) |
|---|---|---|---|
| lower ball joint | -624.1 | -98.9 | 3673.7 |
| upper ball joint | -1194.8 | 99.9 | -174.2 |
| tie rod | 18.9 | -1.0 | 0.5 |
| load at the wheel centre | 1800.0 | 0.0 | -3500.0 |
| **sum** | -2.3e-13 | -8.2e-15 | 4.5e-13 |

**A second method for the tie rod.** A ball joint carries no moment, and its
force passes through its own centre, so neither ball joint has a moment about
the steering axis through them. Only the tie rod does. The load's moment about
that axis is 2.149 N·m, and a unit push along the tie rod has a lever of
-0.1136 m about it, so the tie rod pushes with 18.916 N:
the multiplier, to 6e-14 N.

The driver's multiplier is 1537 (row in radians, so N·m): the torque
the actuator holds at the lower arm's hinge. In a car the spring and damper
provide it.

**Move the load.** The reactions are linear in it; at zero load every
multiplier is zero, and a bush with no force through it has no deflection.

<!-- table:cards -->

| force on the upright | x (N) | y (N) | z (N) |
|---|---|---|---|
| lower ball joint | -624.1 | -98.9 | 3673.7 |
| upper ball joint | -1194.8 | 99.9 | -174.2 |
| tie rod | 18.9 | -1.0 | 0.5 |
| load at the wheel centre | 1800.0 | 0.0 | -3500.0 |
| **sum** | -2.3e-13 | -8.2e-15 | 4.5e-13 |

Tie-rod multiplier at this load: 18.92.

</details>

</div>

> **Watch out.** Reading every multiplier as a force in newtons.
>
> A multiplier is a force *per unit of its row*. A row in metres gives newtons and the driver's row in radians gives newton-metres. The hinges' rotation rows are $\sin(\theta/2)$ components, so the moment they carry is about $\lambda/2$. The three quaternion-norm rows hold $|q| = 1$; their multipliers are no force at all. Rescale a row by $s$ and its multiplier scales by $1/s$; the physics does not.
>
> **Check:** a force balance on one body: the load plus the reactions read from $\lambda$ sum to zero, as in the table above.

<details class="nb-breaks" markdown="1">
<summary>When reading a multiplier as a reaction breaks</summary>

- **Assumes:** the row is a displacement in metres or an angle in radians, and the rows are independent
- **When it fails:** a row in other units rescales $\lambda$ (a $\sin(\theta/2)$ row carries a moment of about $\lambda/2$; a quaternion-norm row's $\lambda$ is no force); a redundant row shares its load in any proportion
- **Check:** a force balance on one body: the load plus the reactions read from $\lambda$ sum to zero

</details>

## 4. The stiffness ladder, and where it stops

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the rigid answer $(q^0, \lambda^0)$ and the ladder $\mathcal{C}$ of bush compliances, compute for each $c \in \mathcal{C}$ the bushed equilibrium $(q_c, \lambda_c)$ and the errors $e_q(c)$ and $e_f(c)$, and find how each depends on $c$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{C}$ | $\{10^{-5}, 10^{-6}, \dots, 10^{-16}\}$ | the rungs, one per decade (m/N) |
| $c$ | $\mathcal{C}$ | compliance of each of the three bush components (m/N) |
| $q^0, q_c$ | $\mathbb{R}^{n}$ | rigid and bushed poses (m, and quaternion components) |
| $\lambda^0$ | $\mathbb{R}^{n}$ | rigid multipliers; $-\lambda^0_i$ is row $i$'s tension (N) |
| $S$ | $\subset \{1, \dots, n\}$ | the three bush rows |
| $g_i$ | $\mathbb{R}^{n} \to \mathbb{R}$ | deflection of bush row $i$ (m) |
| $e_q$ | $\mathcal{C} \to [0, \infty)$ | pose error $\max_j \lvert q_{c,j} - q^0_j \rvert$ |
| $e_f$ | $\mathcal{C} \to [0, \infty)$ | force error $\max_{i \in S} \lvert g_i(q_c)/c + \lambda^0_i \rvert$ (N) |
| $p$ | $\mathbb{R}$ | observed order per decade, $\log_{10}(e(10c)/e(c))$ |
| $\epsilon$ | $\mathbb{R}$ | machine epsilon, $2^{-52}$ |
| $K(c)$ | $\mathbb{R}^{39 \times 39}$ | §1's KKT matrix with $H = H_0 + A^{\mathsf T}A/c$ |
| $A$ | $\mathbb{R}^{3 \times n}$ | the bush rows of the Jacobian; $B$ the 18 rigid ones |
| $R(c)$ | $\mathbb{R}^{42 \times 42}$ | the same system with the spring force as an unknown |
| $\kappa$ | $[1, \infty]$ | 2-norm condition number |
| $F_{\mathrm{ref}}$ | $(0, \infty)$ | otkd's load scale (N); converged means stationarity below $10^{-9}$ of it |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Stepping compliance $c$ down through the decade ladder $\mathcal{C} = \{10^{-5}, \dots, 10^{-16}\}$ m/N produces a sequence of bushed equilibria $(q_c, \lambda_c)$ that approach the rigid reference $(q^0, \lambda^0)$ at $c = 0$. At each rung, the pose discrepancy $e_q(c)$ and the bush-force discrepancy $e_f(c)$ (comparing $g_i(q_c)/c$ against $-\lambda_i^0$ over the three bush rows $S$) are measured alongside their per-decade convergence order $p$ and machine epsilon $\epsilon$. Tracking the 2-norm condition number $\kappa$ of both otkd's eliminated KKT matrix $K(c)$ and the force-unknown formulation $R(c)$ links the ladder's accuracy and otkd's stationarity test (scaled by $F_{\mathrm{ref}}$) to linear-algebra conditioning.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$(q^0, \lambda^0)$ versus $q_c$ — rigid limit and bushed rung</summary>

$(q^0, \lambda^0)$ is the exact $c = 0$ rigid solution from §3, where all 21 rows are hard constraints. For each $c \in \mathcal{C}$, $q_c \in \mathbb{R}^{21}$ is the bushed equilibrium solved with $c_x = c_y = c_z = c$ on the three upper-ball-joint rows $S$.

</details>

<details class="nb-fold" markdown="1">
<summary>$e<em>q(c)$ versus $e</em>f(c)$ — pose error and force error</summary>

$e_q(c) = \max_j \lvert q_{c,j} - q_j^0 \rvert$ measures the maximum coordinate gap in pose space (mixed metres and quaternion components). $e_f(c) = \max_{i \in S} \lvert g_i(q_c)/c + \lambda_i^0 \rvert$ (N) compares each bush component's spring tension $g_i(q_c)/c$ with the rigid tension $-\lambda_i^0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$p$ — observed order per decade</summary>

Computed between consecutive rungs separated by a factor of 10 in compliance as $\log_{10}(e(10c)/e(c))$ (dimensionless). A value near $1$ indicates that the error falls tenfold for each decade reduction in $c$.

</details>

<details class="nb-fold" markdown="1">
<summary>$A$ and $B$ — splitting the Jacobian</summary>

The $21 \times 21$ rigid Jacobian splits into $A \in \mathbb{R}^{3 \times 21}$ for the three bush rows $S$ and $B \in \mathbb{R}^{18 \times 21}$ for the remaining 18 rigid rows. Both blocks are evaluated at the rigid pose to inspect conditioning across $\mathcal{C}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$K(c)$ versus $R(c)$ — eliminated versus force-unknown KKT</summary>

$K(c) \in \mathbb{R}^{39 \times 39}$ eliminates the spring forces analytically into $H = H_0 + A^{\mathsf T}A/c$, matching the equations otkd solves in $(q, \lambda)$. $R(c) \in \mathbb{R}^{42 \times 42}$ keeps the three bush forces $f \in \mathbb{R}^3$ as explicit unknowns with the extra rows $A\,\delta q - c\,\delta f = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa$ and $F_{\mathrm{ref}}$ — conditioning and stopping scale</summary>

$\kappa(M) = \sigma_{\max}(M)/\sigma_{\min}(M) \in [1, \infty]$ is the dimensionless 2-norm condition number of a matrix. otkd accepts a rung when the rigid rows are below $10^{-12}$ and the stationarity residual divided by $F_{\mathrm{ref}}$ (N) is below $10^{-9}$.

</details>

</details>

</details>

The rigid corner is the bushed one at $c = 0$. A program cannot reach a limit, only
approach it, so the evidence is a ladder: one rung per decade of $c$, all three
components together, each rung solved by otkd's `equilibrium` from the design pose.
Where otkd refuses a rung, the same residual is solved by `trf` from the previous
rung's answer, with no convergence test, to see what the refusal is protecting.

Two errors against the rigid answer: the **pose error**
$\max_j |q_j - q_j^{\text{rigid}}|$, and the **force error**
$\max_i |g_i/c + \lambda_i^{\text{rigid}}|$ in newtons, since by §3 a spring's tension
$g_i/c$ should tend to $-\lambda_i$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-51b5e2420d" data-nb-payload="{&quot;id&quot;:&quot;pred-51b5e2420d&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s06 §4&quot;}" markdown="1">

**Predict first.** Stiffen the bush by decades, $c = 10^{-5}$ down to $10^{-16}$ m/N, and compare each rung with the rigid answer. Which goes wrong first?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-51b5e2420d" value="0"><span>neither: compliance is stored, so the stiff limit stays well conditioned</span></label>
  <label class="nb-option"><input type="radio" name="pred-51b5e2420d" value="1"><span>the bush force: it is a deflection near rounding divided by a tiny c</span></label>
  <label class="nb-option"><input type="radio" name="pred-51b5e2420d" value="2"><span>the pose: the solver can no longer place the wheel</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Storing $c$ makes $c = 0$ the rigid row exactly. For small $c > 0$ the residual still divides by $c$, and the Newton matrix's condition number grows like $1/c$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$g$ is known to about $\epsilon$ times a length, and $g/c$ multiplies that error by $1/c$. The pose converges; the force turns round in a V.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The pose error keeps falling tenfold per decade down to the stiffest rungs. Placing the wheel is a well-posed question at every $c$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the bush force: it is a deflection near rounding divided by a tiny c.** $g$ is known to about $\epsilon$ times a length, and $g/c$ multiplies that error by $1/c$. The pose converges; the force turns round in a V.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-51b5e2420d" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="pose error against compliance c (m/N)"><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="411.5" y1="34" x2="411.5" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="411.5" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹³</text><line x1="284.9" y1="34" x2="284.9" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="284.9" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="158.4" y1="34" x2="158.4" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="158.4" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁷</text><line x1="74" y1="239.7" x2="538" y2="239.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="243.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹³</text><line x1="74" y1="189.1" x2="538" y2="189.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="193.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="138.5" x2="538" y2="138.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁷</text><line x1="74" y1="87.9" x2="538" y2="87.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="91.9" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="37.3" x2="538" y2="37.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="41.3" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="200.5" y1="34" x2="200.5" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,45.1 116.2,62.2 158.4,79.1 200.5,96.0 242.7,112.8 284.9,129.7 327.1,146.6 369.3,163.4 411.5,165.8 453.6,197.2 495.8,214.0 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">compliance c (m/N)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">pose error</text></svg>
</div>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="force error (N) against compliance c (m/N)"><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="411.5" y1="34" x2="411.5" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="411.5" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹³</text><line x1="284.9" y1="34" x2="284.9" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="284.9" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="158.4" y1="34" x2="158.4" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="158.4" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁷</text><line x1="74" y1="217.8" x2="538" y2="217.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="221.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="186.7" x2="538" y2="186.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="190.7" text-anchor="end" font-size="13" class="text-ink">10⁻³</text><line x1="74" y1="155.6" x2="538" y2="155.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="159.6" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="124.4" x2="538" y2="124.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="128.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="93.3" x2="538" y2="93.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="97.3" text-anchor="end" font-size="13" class="text-ink">10⁰</text><line x1="74" y1="62.2" x2="538" y2="62.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="66.2" text-anchor="end" font-size="13" class="text-ink">10¹</text><line x1="200.5" y1="34" x2="200.5" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,45.1 116.2,76.1 158.4,107.3 200.5,138.4 242.7,169.5 284.9,200.6 327.1,230.9 369.3,215.5 411.5,199.6 453.6,163.0 495.8,152.7 538.0,139.4" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">compliance c (m/N)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">force error (N)</text></svg>
</div>

At $c$ = 1e-08: pose error 3.33e-05, force error 3.57e-02 N, solved by otkd, scaled stationarity 2.2e-13, condition number of $K$ 2.0e+13.

<!-- table:cards -->

| c (m/N) | solved by | pose error | order | force error (N) | force order | stationarity | cond K | cond, regularised |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1e-05 | otkd | 3.45e-02 |  | 3.54e+01 |  | 1.6e-15 | 2.0e+10 | 6.1e+08 |
| 1e-06 | otkd | 3.34e-03 | 1.01 | 3.56e+00 | 1.00 | 8.9e-15 | 2.0e+11 | 5.9e+08 |
| 1e-07 | otkd | 3.33e-04 | 1.00 | 3.57e-01 | 1.00 | 5.1e-14 | 2.0e+12 | 5.8e+08 |
| 1e-08 | otkd | 3.33e-05 | 1.00 | 3.57e-02 | 1.00 | 2.2e-13 | 2.0e+13 | 5.8e+08 |
| 1e-09 | otkd | 3.33e-06 | 1.00 | 3.57e-03 | 1.00 | 3.3e-12 | 2.0e+14 | 5.8e+08 |
| 1e-10 | otkd | 3.33e-07 | 1.00 | 3.56e-04 | 1.00 | 4.5e-11 | 2.0e+15 | 5.8e+08 |
| 1e-11 | continuation | 3.33e-08 | 1.00 | 3.80e-05 | 0.97 | 9.8e-10 | 2.0e+16 | 5.8e+08 |
| 1e-12 | continuation | 3.33e-09 | 1.00 | 1.18e-04 | -0.49 | 3.1e-08 | 2.0e+17 | 5.8e+08 |
| 1e-13 | continuation | 2.42e-09 | 0.14 | 3.83e-04 | -0.51 | 1.4e-07 | 2.0e+18 | 5.8e+08 |
| 1e-14 | continuation | 3.33e-11 | 1.86 | 5.77e-03 | -1.18 | 1.8e-06 | 2.0e+19 | 5.8e+08 |
| 1e-15 | continuation | 3.33e-12 | 1.00 | 1.23e-02 | -0.33 | 3.6e-06 | 2.0e+20 | 5.8e+08 |
| 1e-16 | continuation | 3.35e-13 | 1.00 | 3.30e-02 | -0.43 | 1.3e-05 | 2.0e+21 | 5.8e+08 |

**The rate.** Expand about the rigid answer: $q(c) = q^{\text{rigid}} + c\,q' + O(c^2)$
and $g/c = -\lambda^{\text{rigid}} + O(c)$. Both errors are first order: the
pose's observed order per decade (M01's, with a decade as the step) is between
1.000 and 1.013 down to $10^{-10}$. On the stiff rungs
the force error is $C c$ with $C$ = 3.57e+06 N per m/N.

**The V.** The deflection $g$ is a difference of coordinates of order a few
tenths of a metre, so it is known only to about $\epsilon$ times that length,
whatever the solver does. Dividing by $c$ turns that into a force error $D/c$.
The soft rungs give $D$ = 5.8e-17 m, which is machine epsilon times
0.26 m. The total is M01's V,

$$
E(c) \approx C c + \frac{D}{c}, \qquad c^* = \sqrt{D / C} ,
$$

which puts the bottom at $c^*$ = 4.0e-12 m/N; the ladder's
smallest force error is at 1e-11. The pose has no $1/c$ in it: at 1e-16 its error is 3.3e-13, 1.00 times the stiff rungs' slope times $c$. The continuation at 1e-13 (pose error 2.4e-09) stops short of its answer: a failure of that solve, not of the model.

**Where otkd stops.** otkd's convergence test asks for stationarity below
$10^{-9}$ of $F_{\text{ref}}$ = 5300 N, that is 5.3e-06 N. The
stationarity column is the best the residual reaches, and it grows as $c$ shrinks.
otkd first refuses at 1e-11, where the continuation, started from the neighbouring rung's answer, reaches 9.8e-10: otkd, started from the design pose, stops on its step tolerance first. From 1e-12 even the continuation does not meet the tolerance. otkd's message: "equilibrium did not converge: `xtol` termination condition is satisfied". Within a decade of the
floor the starting point decides; beyond it the force is heading up the V.

**The conditioning.** That growth is the KKT matrix's. With $H = H_0 + A^{\mathsf T}A/c$
its condition number grows like $1/c$ (the `cond K` column). That is the matrix
`trf` differentiates: at $c$ = 1e-08, a finite-difference Jacobian of
otkd's residual has condition number 1.95e+13 with the stationarity rows
unscaled, against 1.95e+13 for $K$ built here; otkd's scaling by
$F_{\text{ref}}$ brings it to 9.3e+09, the same $1/c$ growth from a lower start.
Storing compliance makes $c = 0$ the rigid row exactly; it does not help small
$c > 0$, because the residual forms $g/c$ (otkd's design note now says so). Make the spring force $f$ an unknown
with the row $g - c f = 0$ and the Newton matrix becomes
$\begin{bmatrix} H_0 & A^{\mathsf T} & B^{\mathsf T} \\ A & -cI & 0 \\ B & 0 & 0 \end{bmatrix}$,
whose condition number (`cond, regularised`) does not grow at all: M04 §6's $-1/k$
in the corner. That is a design option, not what otkd does.

</details>

</div>

<details class="nb-source" markdown="1">
<summary>source: solvers/otkd/tests/test_stiffness_limit.py:18-28</summary>

otkd's own limit test, on the tie-rod model: camber deviation falls monotonically over three rungs. It asserts the direction, not the order, and it stops at $10^{-6}$, far above the V.

```python

def test_camber_approaches_the_rigid_curve_monotonically(compliant, wishbone):
    rigid = _camber(otkd.solve(wishbone))
    deviations = []
    for compliance in (1e-4, 1e-5, 1e-6):
        model = otkd.load(compliant.files["topology"])
        model.geometry.joints["tie-rod"].compliance["length"] = compliance
        sweep = otkd.solve(model)
        assert sweep.kind == "equilibrium"
        deviations.append(float(np.max(np.abs(_camber(sweep) - rigid))))
    assert all(later < earlier for earlier, later in zip(deviations, deviations[1:])), deviations
```

</details>

> **Watch out.** Trusting the force from the stiffest run because its pose converged.
>
> At $c$ = 1e-14 the pose error is 3.3e-11, still first order, but the force error is 5.8e-03 N, against 3.8e-05 N at 1e-11. Right displacements, wrong forces: the force carries a $1/c$ the pose does not.
>
> **Check:** plot the force error, not only the pose error, against $c$, and report the force from the bottom of the V; or read it off the rigid multiplier, which has no $1/c$.

<details class="nb-breaks" markdown="1">
<summary>When the stiffness ladder breaks</summary>

- **Assumes:** the deviation is $C c$ and rounding is negligible on every rung
- **When it fails:** below $c \approx \sqrt{D/C}$ the force is rounding, $g/c$ with $g$ known to $D$; the pose keeps converging, so a pose-only test never sees it
- **Check:** fit the order over three or more rungs, watch the force as well as the pose, and stop at the bottom of the V

</details>

## 5. Which components deserve compliance, and radial against axial

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the bushed corner at rest under the study load, with per-component compliances $c = (c_x, c_y, c_z) \in [0, \infty)^3$ built from a radial compliance $c_r$, a pin direction $a$ and a ratio $\rho$ ($c_a = \rho c_r$, the other two $c_r$), find the camber and toe shifts $\Delta\gamma(c)$ and $\Delta\psi(c)$, and which components' compliance moves them.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $c_r$ | $(0, \infty)$ | radial compliance, $10^{-6}$ m/N |
| $a$ | $\{x, y, z\}$ | the pin's direction, the bush's axial direction |
| $\rho$ | $[1, 10]$ | axial over radial compliance, dimensionless |
| $c_a$ | $(0, \infty)$ | axial compliance $\rho c_r$ (m/N) |
| $\lambda^0_i$ | $\mathbb{R}$ | rigid multiplier of bush row $i$; $f_i = -\lambda^0_i$ its tension (N) |
| $g_i$ | $\mathbb{R}$ | deflection of bush component $i$ at the answer (m) |
| $\Delta\gamma$ | $[0, \infty)^3 \to \mathbb{R}$ | camber shift from the rigid corner at rest (deg) |
| $\Delta\psi$ | $[0, \infty)^3 \to \mathbb{R}$ | toe shift from the rigid corner at rest (deg) |
| $c_t$ | $(0, \infty)$ | the tie rod's compliance in the compliant example (m/N) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

An anisotropic bush is specified by a radial compliance $c_r$, a pin axis $a \in \{x, y, z\}$, and an axial-to-radial ratio $\rho \in [1, 10]$, which together assign $c_a = \rho c_r$ along direction $a$ and $c_r$ along the other two directions to form $c = (c_x, c_y, c_z) \in [0, \infty)^3$. Under the rest load, each component's rigid tension $f_i = -\lambda_i^0$ from §3 pairs with its compliance $c_i$ to drive its deflection $g_i$ and the resulting camber and toe shifts $\Delta\gamma(c)$ and $\Delta\psi(c)$. Comparing those directional and single-component shifts against the compliant tie-rod example (compliance $c_t$) shows how joint load and bush orientation jointly govern which compliances move each wheel angle.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$c<em>r$, $\rho$, and $c</em>a$ — building the compliance triple</summary>

A bush sleeve is stiffer radially (across the pin, compliance $c_r = 10^{-6}$ m/N) than axially (along the pin, compliance $c_a = \rho c_r$ with $\rho \in [1, 10]$ dimensionless). Choosing the pin axis $a \in \{x, y, z\}$ puts $c_a$ on coordinate $a$ and $c_r$ on the other two.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lambda<em>i^0$ and $g</em>i$ — rigid tension versus compliant deflection</summary>

$\lambda_i^0$ is the rigid multiplier of bush row $i$ from §3, so $f_i = -\lambda_i^0$ (N) is the tension that component carries at $c = 0$. At non-zero compliance $c_i$ (m/N), the equilibrium deflection $g_i$ (m) responds to both the component's compliance and the load it carries.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta\gamma$ and $\Delta\psi$ — camber and toe shifts at rest</summary>

Maps from the compliance triple $c = (c_x, c_y, c_z) \in [0, \infty)^3$ to the change in rest camber and rest toe (degrees) relative to the rigid corner ($c = (0, 0, 0)$). Setting two components to zero isolates one component's contribution at a time.

</details>

<details class="nb-fold" markdown="1">
<summary>$c_t$ — tie-rod compliance</summary>

The scalar compliance (m/N) assigned to `tie-rod.length` in the separate `double-wishbone-compliant` example, where the upper ball joint stays rigid and only the tie rod is softened.

</details>

</details>

</details>

A bush is a rubber sleeve between a pin and an eye. Pushed across the pin (radially)
the rubber is squeezed; pushed along it (axially) the rubber is sheared, and the axial
rate is usually the lower. otkd gives the joint one compliance per component, in the
joint's site frame (here the world axes at the design pose), so a bush with a pin
along $y$ has a radial compliance in $x$ and $z$ and an axial one in $y$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-e661ab5678" data-nb-payload="{&quot;id&quot;:&quot;pred-e661ab5678&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s06 §5&quot;}" markdown="1">

**Predict first.** The bush's pin runs fore and aft ($y$), as a wishbone pivot's does, so $x$ and $z$ are radial and $y$ is axial. Make the axial compliance five times the radial ($c_y = 5 \times 10^{-6}$, $c_x = c_z = 10^{-6}$ m/N). The camber shift at rest

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-e661ab5678" value="0"><span>falls, because the softer axis takes load off the radial ones</span></label>
  <label class="nb-option"><input type="radio" name="pred-e661ab5678" value="1"><span>barely changes</span></label>
  <label class="nb-option"><input type="radio" name="pred-e661ab5678" value="2"><span>rises about five times</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The load path barely moves: the $y$ row carries about 100 N either way, so the $x$ deflection and the camber hardly change.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The camber shift is the $x$ deflection over the height between the ball joints. A softer $y$ changes a deflection that hardly tilts the wheel and carries little load.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Five times would follow if the camber saw the axial rate. It sees the $x$ deflection, which is radial here.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: barely changes.** The camber shift is the $x$ deflection over the height between the ball joints. A softer $y$ changes a deflection that hardly tilts the wheel and carries little load.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-e661ab5678" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

**Deflection is compliance times the rigid force.** Expand about $c = 0$:
$g_i = c_i f_i + O(c^2)$ with $f_i = -\lambda_i$ from the rigid solve (§3). So the
rigid multipliers say, before any compliant solve, which components would move
and by how much. One component at a time, each at $10^{-6}$ m/N with the other
two rigid (otkd's equilibrium each time):

<!-- table:cards -->

| component | rigid tension $-\lambda$ (N) | $c f$ (mm) | camber shift (deg) | toe shift (deg) |
|---|---|---|---|---|
| x | +1194.8 | +1.1948 | +0.175792 | +0.256202 |
| y | -99.9 | -0.0999 | +0.000017 | +0.001664 |
| z | +174.2 | +0.1742 | +0.003853 | +0.005473 |

The camber sees $x$: the top of the upright moving sideways. With all three at
$10^{-6}$ the full solve gives +0.179554°; the three single shifts
add to +0.179661°, so to this accuracy the effects superpose. With the axial
$y$ five times softer, the linear estimate is +0.179728° and the full
solve gives **+0.179209°**: the camber
barely notices the axial rate.

**Turn the pin.** The estimate below uses the single-component shifts, scaled by
each compliance; it is first order, so check one case with a full solve.

Radial compliance $10^{-6}$ m/N, axial 5 times that, pin along $y$: camber shift **+0.1797°**, toe shift +0.2700°. A pin along $x$ puts the soft direction where the camber looks.

**Which components deserve compliance.** A component that carries little load
gains little from it. The tie rod carries 18.9 N in the rigid
corner. The compliant example softens exactly that row at
$10^{-6}$ m/N: its committed export deflects it by -0.0188 mm at
rest, $c$ times the rigid force, and moves the toe by +0.0094° and the
camber by -0.0003°. The same compliance at the upper ball joint,
which carries 1195 N in $x$, moves the camber by
0.180°. Which joint you soften decides which angle moves, and the
rigid multipliers say which joints are worth softening.

The book's §1.5 tie-rod table starts from this rung, 0.009° of toe, and
its two softer rungs scale with $c$, to about 0.09° at $10^{-5}$ m/N.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When the first-order estimate $\delta = c\,f$ breaks</summary>

- **Assumes:** the deflections are small enough that the geometry, and so the load path, does not change
- **When it fails:** a soft bush moves the joint enough to change the forces it carries; otkd's design rejects solving rigidly and setting $\delta = c\lambda$ for this reason
- **Check:** compare the linear estimate with one full equilibrium solve at the softest case you care about

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.1850132220649452,&quot;tolerance&quot;:0.005}" markdown="1">

**Practice A (steps partly filled).** In the rigid corner the upper ball joint carries 1195 N in $x$. A bush of $c = 10^{-6}$ m/N there deflects $\delta_x = c f_x = \;?$ m. The ball joints are $h$ = 0.37 m apart in height, so the camber shifts by about $\delta_x / h$ radians. Enter the shift in degrees.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\delta_x$ = 1.195e-03 m, and 1.195e-03 / 0.37 = 3.229e-03 rad = 0.185°. The full solve with only $x$ compliant gives 0.176°, and with all three 0.180°: the estimate ignores that the upright turns about the lower ball joint, not about a point directly below.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1.796,&quot;tolerance&quot;:0.02}" markdown="1">

**Practice B (with a hint).** The export's camber shift at rest is 0.1796° at 1 MN/m, and it is first order in the compliance. Enter the stiffness, in MN/m, at which the shift is 0.1°.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$k = 0.1796 / 0.1 \times 1$ = 1.80 MN/m, the book's 1.8 MN/m. The export's 0.2 MN/m rung is softer than that and the 10 MN/m rung stiffer, so the ladder brackets it.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

First order in $c$ means shift $= S c = S / k$ for some constant $S$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

So $k_{0.1} = (0.1796 / 0.1) \times 1$ MN/m.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-11.395564138517988,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C (on your own).** On §4's ladder the force error is about $C c$ with C = 3.57e+06 N per m/N on the stiff rungs, and about $D / c$ with D = 5.8e-17 m on the soft ones. Enter $\log_{10}$ of the compliance at the bottom of the V.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$E(c) = Cc + D/c$ has $E'(c) = C - D/c^2 = 0$ at $c^* = \sqrt{D/C}$ = 4.02e-12 m/N, so $\log_{10} c^*$ = -11.40. It is M01's best step with $p = 1$.

</details>

</div>

## Mixed practice: which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m02 §1&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §3&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m08 §2&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s06 §4&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Find the bush stiffness at which the camber shift at rest is exactly 0.1°, with otkd's equilibrium inside. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q0" value="0"><span>Time-step the bushed corner and read the camber when it settles</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q0" value="1"><span>Gradient descent on the squared camber error over the stiffness</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q0" value="2"><span>A bracketing or secant root-finder on the stiffness, one equilibrium per evaluation</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Adding mass and waiting answers a static question with an integrator, a step and a stopping rule, each a new error. The Deeper page's trap.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It would get there, linearly (M04), on a problem a root-finder solves in a handful of evaluations.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The shift is a smooth, monotone function of one number: a scalar root (M02). Each evaluation is a KKT solve, and first-order theory gives a good bracket.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The loaded, bushed corner at one drive angle: find the pose. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q1" value="0"><span>Newton on the 21 rows, as for the rigid corner</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q1" value="1"><span>Least squares on all the rows, springs included</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q1" value="2"><span>The KKT system of the constrained minimum, solved for pose and multipliers</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The spring rows are not equations $g = 0$. Solving them as rows returns the rigid corner and ignores the load.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That drives $g$ towards zero too, weighted by units: a compromise between the rows, not a force balance.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Stationarity of the potential subject to the rigid rows: a saddle point, solved in $(q, \lambda)$ (M04 §6, M08 §3), and it returns the reactions.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Give the bushed corner a two-leg upper arm, so one rigid row is spare. What becomes of the answer?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q2" value="0"><span>Pose and multipliers are both unique if least squares converges</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q2" value="1"><span>The equilibrium no longer exists</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q2" value="2"><span>The pose is still determined, but the multipliers are not</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Convergence does not remove a null space: any multiple of a left null vector can be added to $\lambda$ with the same residual.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The spare row agrees with the others, so the mechanism is unchanged and so is its equilibrium. Only the split of the force is undetermined.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The spare row adds no restriction, so the pose is unchanged. $B^{\mathsf T}$ gains a null space (the left null space of $B$, M08 §2), and the spare row's load can be split in any proportion.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** You want the force the upper ball joint carries when it is effectively rigid, to eight significant figures. Which approach, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q3" value="0"><span>Solve at the stiffest compliance otkd accepts and read g/c</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q3" value="1"><span>Solve at the stiffest compliance that returns at all and read g/c</span></label>
  <label class="nb-option"><input type="radio" name="quiz-513c68122f-q3" value="2"><span>Read the multiplier from the rigid solve</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

At $10^{-10}$ the first-order error is about $3.6 \times 10^{-4}$ N on about 1.2 kN: fewer than eight figures.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is up the right arm of the V: at $10^{-16}$ the rounding in $g/c$ is far larger than at the bottom.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

One linear solve with no $1/c$ in it: the limit itself. With no rigid model, Richardson extrapolation of $g/c$ from first-order rungs would do (M01).

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. A bracketing or secant root-finder on the stiffness, one equilibrium per evaluation.** The shift is a smooth, monotone function of one number: a scalar root (M02). Each evaluation is a KKT solve, and first-order theory gives a good bracket.

**2. The KKT system of the constrained minimum, solved for pose and multipliers.** Stationarity of the potential subject to the rigid rows: a saddle point, solved in $(q, \lambda)$ (M04 §6, M08 §3), and it returns the reactions.

**3. The pose is still determined, but the multipliers are not.** The spare row adds no restriction, so the pose is unchanged. $B^{\mathsf T}$ gains a null space (the left null space of $B$, M08 §2), and the spare row's load can be split in any proportion.

**4. Read the multiplier from the rigid solve.** One linear solve with no $1/c$ in it: the limit itself. With no rigid model, Richardson extrapolation of $g/c$ from first-order rungs would do (M01).

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s06 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s06 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s06 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s06 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s06 §5&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s06 §2&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** In otkd's rigid corner under the study's loads, the row `tie-rod.length` (measured in metres) has multiplier $\lambda = 18.9$. What is that number?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q0" value="0"><span>The tie rod&#x27;s extension, in millimetres</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q0" value="1"><span>A bookkeeping number with no physical meaning</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q0" value="2"><span>The tie rod&#x27;s force in newtons: 18.9 N of compression in otkd&#x27;s sign</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A rigid row has no extension: $g = 0$ is what the row imposes. The multiplier is the force needed to impose it, so its unit is newtons per metre of row times metres.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is true of the quaternion-norm rows, whose $\lambda$ holds $|q| = 1$. A row that measures a length has a multiplier that is the force along that length.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A row in metres has a multiplier in newtons. otkd writes stationarity as $\nabla\Pi - \Phi_q^{\mathsf T}\lambda = 0$, so a row's tension is $-\lambda$: positive $\lambda$ is compression, and a spring in that row converges to $g/c = -\lambda$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Stiffening the bush by decades, the pose error is still first order at $c = 10^{-16}$, but the bush-force error turns up below $c \approx 10^{-11}$. Why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q1" value="0"><span>The pose has stopped converging, and the force shows it first</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q1" value="1"><span>The force is g/c: a deflection known only to about epsilon times a length, divided by c</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q1" value="2"><span>The rigid reference multiplier is inaccurate</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The pose error is still first order at $10^{-16}$. Nothing is wrong with the pose; the force is computed from it in a way that amplifies its last bit.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Model error $Cc$ falls; rounding $D/c$ with $D \approx \epsilon\ell$ rises. Their sum is M01's V, with its bottom near $\sqrt{D/C}$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It comes from one linear solve at the rigid pose and does not change along the ladder. The growth is in the compliant run's $g/c$, and it scales like $1/c$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** otkd refuses the bushed corner at $c = 10^{-11}$ m/N with "equilibrium did not converge". What does the refusal mean?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q2" value="0"><span>The KKT matrix is singular there</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q2" value="1"><span>No equilibrium exists for so stiff a bush</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q2" value="2"><span>Its force-balance tolerance is below what rounding of g/c allows at that compliance</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Its condition number is large and growing like $1/c$, but it is nonsingular. A continuation solve of the same residual returns a pose there.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The stiffer the bush, the closer the equilibrium is to the rigid one, which exists. The refusal is about the arithmetic, not the mechanics.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Converged means stationarity below $10^{-9}$ of the load, about 5 micronewtons here. The rounding in $g/c$ is about $\epsilon\ell/c$, which reaches that size near $c = 10^{-11}$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** A component of compliance $c$ carries force $f$ in the rigid solve. To first order in $c$, its deflection in the compliant model is

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q3" value="0"><span>c times f, while the deflection leaves the geometry and load path unchanged</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q3" value="1"><span>zero, because the rigid model has no deflection</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q3" value="2"><span>f divided by c</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Expanding about $c = 0$, $g = c\,f + O(c^2)$ with $f = -\lambda$ from the rigid solve. It fails when the deflection moves the geometry enough to change $f$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The rigid model has none; the compliant one has $c\,f$. The rigid multiplier is what predicts it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That has the units of force per compliance, a stiffness times a force. Deflection is compliance times force: metres per newton times newtons.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** The upper ball joint's bush has its axis fore-and-aft ($y$). Make its axial rate five times softer than the radial. The camber shift at rest

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q4" value="0"><span>barely changes</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q4" value="1"><span>falls, because the softer axis takes load off the radial one</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q4" value="2"><span>rises about five times</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The camber shift comes from the bush's $x$ deflection, a radial direction here. The $y$ component carries about 100 N and its deflection hardly tilts the wheel.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The load path barely moves: the $y$ row carries little either way, so the $x$ deflection and the camber are almost unchanged.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Five times would follow if the camber saw the axial rate. It sees the lateral ($x$) deflection, which the radial rate sets.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** A tenth of a degree, asked of the camber at rest, needs a bush stiffer than about 1.8 MN/m. Asked of the camber change over the travel, the softest bush in the export (0.2 MN/m) already meets it. Which stiffness must the model use?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q5" value="0"><span>The geometric mean of the two</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q5" value="1"><span>The one attached to the quantity the question is about</span></label>
  <label class="nb-option"><input type="radio" name="quiz-761cf6298e-q5" value="2"><span>The stiffer one, to be safe</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-761cf6298e-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Averaging two thresholds answers neither question. Each threshold is right for its own quantity.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The bush shifts the curve more than it tilts it, so the two quantities need very different stiffnesses. The tolerance belongs to one of them.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That throws away a model that answers the question asked, and the safety is illusory: a guessed stiffness is a new error, not a removed one.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. The tie rod's force in newtons: 18.9 N of compression in otkd's sign.** A row in metres has a multiplier in newtons. otkd writes stationarity as $\nabla\Pi - \Phi_q^{\mathsf T}\lambda = 0$, so a row's tension is $-\lambda$: positive $\lambda$ is compression, and a spring in that row converges to $g/c = -\lambda$.

**2. The force is g/c: a deflection known only to about epsilon times a length, divided by c.** Model error $Cc$ falls; rounding $D/c$ with $D \approx \epsilon\ell$ rises. Their sum is M01's V, with its bottom near $\sqrt{D/C}$.

**3. Its force-balance tolerance is below what rounding of g/c allows at that compliance.** Converged means stationarity below $10^{-9}$ of the load, about 5 micronewtons here. The rounding in $g/c$ is about $\epsilon\ell/c$, which reaches that size near $c = 10^{-11}$.

**4. c times f, while the deflection leaves the geometry and load path unchanged.** Expanding about $c = 0$, $g = c\,f + O(c^2)$ with $f = -\lambda$ from the rigid solve. It fails when the deflection moves the geometry enough to change $f$.

**5. barely changes.** The camber shift comes from the bush's $x$ deflection, a radial direction here. The $y$ component carries about 100 N and its deflection hardly tilts the wheel.

**6. The one attached to the quantity the question is about.** The bush shifts the curve more than it tilts it, so the two quantities need very different stiffnesses. The tolerance belongs to one of them.

</details>

</div>

> **Keep these:**
>
> 1. A bush is a potential $\tfrac12 g^2/c$, not a row. Under load the pose is a constrained minimum; its stationarity is a KKT system in $(q, \lambda)$, a saddle point with inertia $(n, m, 0)$.
> 2. $-\lambda_i$ is row $i$'s tension, per unit of the row: newtons for metres, newton-metres for radians. Check it with a force balance.
> 3. Deflection is about $c$ times the rigid force. At 1 MN/m the bush shifts the camber at rest by 0.18° but hardly tilts the curve: attach the tolerance to the quantity asked.
> 4. The stiff limit is first order in $c$. The force $g/c$ has a rounding floor $D/c$, so it turns round in a V; otkd's residual conditioning grows like $1/c$ and it refuses from $c$ = 1e-11.
> 5. The rigid multipliers say which components deserve compliance, and a bush's orientation decides which rate the answer sees.

## Your connection

Name a model you use with a parameter taken to a limit (a stiff spring, a penalty, a small step). What would its ladder look like, and which output would show the V first?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** 0.185°, against 0.176° for the full solve with only $x$ compliant.

**Practice B.** 1.80 MN/m.

**Practice C.** $\log_{10} c^*$ = -11.40, from $c^* = \sqrt{D/C}$.

**Mixed practice.** a scalar root-finder on $k$; the KKT system; pose determined, multipliers not; the rigid multiplier.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 One word changes: a bush as a potential**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): the KKT conditions, the Lagrangian and second-order conditions (ch. 12), and least-squares solvers (ch. 10).
- [Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems](https://doi.org/10.1017/S0962492904000212): the inertia of a saddle-point matrix, when it is nonsingular, and saddle-point systems with a nonzero (2,2) block, the regularised form of §4.
- [otkd, the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): the potential, the KKT residual and its convergence test (`docs/problem-mapping.md` §5); spring modes and why compliance is stored (`docs/config-layer.md` §3).

**§3 What the multipliers mean**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): Lagrange multipliers as the sensitivity of the optimum to each constraint (ch. 12).

**§4 The stiffness ladder, and where it stops**

- [Higham (2002), Accuracy and Stability of Numerical Algorithms](https://doi.org/10.1137/1.9780898718027): rounding error, conditioning, and why a backward-stable answer can still carry a large forward error (ch. 1–2).

</details>

---

*Compiled from `notebooks/suspension/s06_bushes_are_not_rigid.py` — run locally with `cd notebooks && uv run marimo edit suspension/s06_bushes_are_not_rigid.py` for live Python scratch cells.*

**Back to the book:** [1.5 Bushes are not rigid](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
