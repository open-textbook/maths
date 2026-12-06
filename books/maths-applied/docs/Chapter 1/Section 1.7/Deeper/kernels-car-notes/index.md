---
title: "Study notes: Kernels and the car"
kind: study-notes
generated_from: notebooks/suspension/s08_kernels_and_the_car.py
source_hash: 2defd746e41e28e4
chapter: 1
section: "1.7"
---

:::figure study-notes

# S08 — From SymPy to WebAssembly, and from the corner to the car

The capstone of the S track, in two parts. Part one follows the corner from its
symbolic derivation to the WebAssembly kernel the book runs in the browser: what is
compiled, what stays free, how the browser is shown to agree with Python, and what the
derivation costs against the evaluation. Part two steps back from the corner to the
car: what a four-corner model costs, what roll and load transfer add, and what a
bigger model still cannot answer. It closes the track with a method-choice review.

Sources: `solvers/otkd/docs/wasm.md` and `solvers/ABI.md` (the two kernel ABIs), the
committed bundle under `books/maths-applied/docs/assets/data/otkd/`, and §1.7 *The
full vehicle* with the Chapter 1 Review in `books/maths-applied`. The solver numbers
are otkd's own, run live and cached.

> **The question.** The book solves the corner in a browser with every geometry number free. What was compiled once, what is left free, how do we know the browser and Python agree, and why does the same trick not simply scale to the whole car?

> **By the end you can:**
>
> - run the derive → CSE → print pipeline on a toy, and say what CSE changes and what it does not
> - read a committed kernel's arena layout and find any Jacobian entry in `MEM`
> - replay a selftest and say when agreement must be bit for bit and when to a tolerance
> - say why the source is byte-reproducible but the `.wasm` is tested by behaviour
> - weigh derivation time against evaluation time, and say where the derivation belongs
> - estimate load transfer and roll, and turn the corner's camber into camber to the road
> - for a suspension question, name the model, the method and the check
>
> **Assumes:** M01–M08 and S01–S07: Newton, least squares and the SVD, energy minimisation, time stepping, Monte Carlo, and the corner models of `books/maths-applied` Chapter 1.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-1f1a4165dd" data-nb-payload="{&quot;id&quot;:&quot;pred-1f1a4165dd&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s08 §5&quot;}" markdown="1">

**Predict first.** Try first: a car with four of these corners and a body has 91 unknowns instead of 21. What stops the book shipping it as an interactive browser kernel, the way it ships one corner?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-1f1a4165dd" value="0"><span>Evaluating it: a 91 by 91 Jacobian is too slow for a slider</span></label>
  <label class="nb-option"><input type="radio" name="pred-1f1a4165dd" value="1"><span>Downloading it: the wasm would be too large to ship</span></label>
  <label class="nb-option"><input type="radio" name="pred-1f1a4165dd" value="2"><span>Deriving it: the symbolic step takes minutes for each topology</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Evaluation grows, but it is the cheap side: dynamics.md measured milliseconds per Jacobian even in Python, and a straight-line kernel is faster still. It is not what the measurement names as the wall.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Size grows with the program, but wasm.md lists `opt-level=z` and `libm` as levers if size ever matters. Nobody measured size as the limit.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

dynamics.md §7 measured the derivation at minutes and names it, not the integration, as the wall. Every change of topology pays it again, before CSE and rustc have even started.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: Deriving it: the symbolic step takes minutes for each topology.** dynamics.md §7 measured the derivation at minutes and names it, not the integration, as the wall. Every change of topology pays it again, before CSE and rustc have even started.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s07 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s06 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s04 §5&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The quarter car is $M\ddot q = f - \Phi_q^{\mathsf T}\lambda$ with $\Phi(q) = 0$. Why can an ODE solver not take it as it stands?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q0" value="0"><span>The equations are too stiff for an explicit method</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q0" value="1"><span>The mass matrix is singular</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q0" value="2"><span>No equation fixes the multiplier until the constraint is differentiated twice</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c0" value="Certain"><span>Certain</span></label></div>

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

**2.** otkd stores compliance $c$ rather than stiffness $k = 1/c$. What does that buy?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q1" value="0"><span>c = 0 is the rigid row exactly, but for small c &gt; 0 the residual still divides by c</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q1" value="1"><span>A Newton matrix that stays bounded as c goes to zero</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q1" value="2"><span>Nothing: the two are the same number</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The spring term $g/c$ is in the stationarity rows, so the Newton matrix carries $a a^{\mathsf T}/c$ and its condition number grows like $1/c$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would need the spring force as an unknown, with the row $g - c f = 0$. otkd's residual forms $g/c$ instead, and its conditioning grows like $1/c$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

They are reciprocal, and that matters at the end point: $c = 0$ is representable and is the rigid row exactly, while $k = \infty$ is not.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Drive a square mechanism towards a fold, where the drive angle reaches its limit. With $\delta$ the distance to the fold, the smallest singular value of $J$ falls like

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q2" value="0"><span>delta</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q2" value="1"><span>delta squared</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7c87ee6437-q2" value="2"><span>the square root of delta</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-7c87ee6437-c2" value="Certain"><span>Certain</span></label></div>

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

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. No equation fixes the multiplier until the constraint is differentiated twice.** $\Phi(q) = 0$ contains no $\lambda$ and no $\ddot q$. Differentiate it twice to $\Phi_q\ddot q = \gamma$ and, with the dynamics, the saddle-point system fixes $\ddot q$ and $\lambda$ together: index 3 reduced to index 1.

**2. c = 0 is the rigid row exactly, but for small c > 0 the residual still divides by c.** The spring term $g/c$ is in the stationarity rows, so the Newton matrix carries $a a^{\mathsf T}/c$ and its condition number grows like $1/c$.

**3. the square root of delta.** $\delta \approx c s^2$ at a fold and $\sigma_{\min} \propto s$, so $\sigma_{\min} \propto \sqrt\delta$ and $\kappa \propto \delta^{-1/2}$.

</details>

</div>

## 1. The same steps on a toy: derive, eliminate, print

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $k \in \mathbb{N}_{\ge 1}$ links with lengths $L \in \mathbb{R}^{k}_{>0}$ and a target $(X, Y) \in \mathbb{R}^2$, take the residual $\Phi : \mathbb{R}^k \to \mathbb{R}^2$ and its Jacobian $J = \partial\Phi/\partial\theta \in \mathbb{R}^{2 \times k}$. Find a straight-line program $w_1, \dots, w_r$ that evaluates every entry of $E = (\Phi, J)$ exactly, and compare its operation count $c$ with that of $E$ as written.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $k$ | $\mathbb{N}_{\ge 1}$ | number of links (data) |
| $\theta$ | $\mathbb{R}^{k}$ | relative link angles, rad (the unknowns) |
| $L$ | $\mathbb{R}^{k}_{>0}$ | link lengths, m (data) |
| $(X, Y)$ | $\mathbb{R}^{2}$ | target for the tip, m (data) |
| $x, y$ | $\mathbb{R}^{k} \to \mathbb{R}$ | tip coordinates as functions of $\theta$, m |
| $\Phi$ | $\mathbb{R}^{k} \to \mathbb{R}^{2}$ | residual $(x - X,\ y - Y)$, m |
| $J$ | $\mathbb{R}^{2 \times k}$ | $\partial\Phi/\partial\theta$, m/rad |
| $E$ | $\text{expressions}^{2 + 2k}$ | the residual rows followed by the Jacobian entries |
| $w_1, \dots, w_r$ | $\mathbb{R}$ | CSE replacements, assigned in evaluation order; $r \in \mathbb{N}$ |
| $c$ | $\text{expressions} \to \mathbb{N}$ | operation count, SymPy's `count_ops` |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given the data $k$, $L \in \mathbb{R}^{k}_{>0}$ and $(X, Y) \in \mathbb{R}^2$, the planar chain maps the relative angles $\theta \in \mathbb{R}^k$ to tip coordinates $(x(\theta), y(\theta))$, yielding the residual $\Phi(\theta) \in \mathbb{R}^2$ (m) and its Jacobian $J(\theta) \in \mathbb{R}^{2 \times k}$ (m/rad). Collecting all $2 + 2k$ symbolic entries into $E$ lets common-subexpression elimination extract shared subtrees into $r$ ordered temporaries $w_1, \dots, w_r$ without changing the numerical map, and the counter $c$ compares the operation counts before and after elimination.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\theta$ — relative, not world, angles</summary>

Each entry $\theta_j$ is the angle of link $j$ relative to link $j - 1$ (with $\theta_1$ measured from the $x$-axis), in radians. The orientation of link $j$ in the plane is therefore the cumulative sum $\sum_{i \le j} \theta_i$, so every earlier angle enters every later link's sine and cosine.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Phi$ and $J$ — residual and Jacobian units</summary>

The residual $\Phi(\theta) = (x(\theta) - X,\ y(\theta) - Y)$ is in metres and vanishes when the tip reaches $(X, Y)$. Differentiating with respect to angles in radians gives $J = \partial\Phi/\partial\theta$ in m/rad, the units of a lever arm.

</details>

<details class="nb-fold" markdown="1">
<summary>$E$ — symbolic expressions, not floating-point arrays</summary>

Rather than numbers at a single pose, $E$ is a flat list of $2 + 2k$ SymPy expression trees (the two residual rows followed by the $2k$ entries of $J$). Passing $\Phi$ and $J$ together into CSE allows repeated subtrees to be shared across residual and derivative entries alike.

</details>

<details class="nb-fold" markdown="1">
<summary>$w<em>1, \dots, w</em>r$ — straight-line CSE temporaries</summary>

Each $w_i$ names a repeated subexpression built from the inputs $(\theta, L, X, Y)$ and earlier temporaries $w_1, \dots, w_{i-1}$, with no loops or branches. Evaluating $w_1, \dots, w_r$ in sequence and then the reduced outputs computes the exact same mathematical map as $E$.

</details>

<details class="nb-fold" markdown="1">
<summary>$c$ — SymPy&#x27;s operation count</summary>

SymPy's `count_ops` tallies arithmetic operators and elementary function calls across an expression tree. After CSE, the total count sums `count_ops` over all $r$ replacement definitions plus the reduced outputs, so each shared subtree is counted once.

</details>

</details>

</details>

otkd turns a model into a kernel in four steps:

```
topology + geometry ─► Φ(q, g, t), J = ∂Φ/∂q ─► CSE ─► Rust ─► wasm32 ─► kernel.js
                         (SymPy, once)        circuit  source  module   (base64)
```

Take a planar chain of $k$ links of lengths $L_j$ at relative angles $\theta_j$. The
tip sits at

$$
x = \sum_{j=1}^{k} L_j \cos\Big(\sum_{i \le j} \theta_i\Big), \qquad
y = \sum_{j=1}^{k} L_j \sin\Big(\sum_{i \le j} \theta_i\Big),
$$

and the residual asks it to reach a target: $\Phi = (x - X,\ y - Y)$. Differentiating
gives $\partial x / \partial \theta_m = -\sum_{j \ge m} L_j \sin(\cdot)$, a tail sum of
the same sines that $y$ uses, so the $2k$ Jacobian entries repeat one another's work.

**Common-subexpression elimination** (CSE) walks the expression trees, gives each
repeated subtree a name, and returns `(replacements, reduced)`: assignments
`x0 = …, x1 = …` in evaluation order, then the outputs in terms of them. The map is
unchanged; only the program that evaluates it is. `sympy.printing.rust_code` then
prints each line as Rust.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-6be550bcf7" data-nb-payload="{&quot;id&quot;:&quot;pred-6be550bcf7&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s08 §1&quot;}" markdown="1">

**Predict first.** With 8 links, the two residual rows and their $2 \times 8$ Jacobian take 648 operations as SymPy writes them. After CSE, about how many?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-6be550bcf7" value="0"><span>about 300</span></label>
  <label class="nb-option"><input type="radio" name="pred-6be550bcf7" value="1"><span>about 600</span></label>
  <label class="nb-option"><input type="radio" name="pred-6be550bcf7" value="2"><span>about 60</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Halving is what you would get from sharing within each row. CSE shares across rows and entries too: each angle sum, sine and cosine is computed once.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That assumes each entry is independent work. The Jacobian entries are partial sums of the same sines and cosines, so almost everything is shared.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The cost after CSE grows linearly in the links, about eight operations per link, while the written-out form grows like the square.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: about 60.** The cost after CSE grows linearly in the links, about eight operations per link, while the written-out form grows like the square.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-6be550bcf7" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="operations against links k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">6.25</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">8</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-31.5</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">148</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">328</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">507</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">686</text><polyline points="74.0,229.7 140.3,223.0 206.6,211.7 272.9,194.6 339.1,170.6 405.4,138.4 471.7,97.0 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">before CSE</text><polyline points="74.0,230.9 140.3,228.5 206.6,226.2 272.9,223.9 339.1,221.6 405.4,219.3 471.7,217.0 538.0,214.6" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="192" y1="16" x2="214" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="220" y="20" font-size="13" class="text-ink">after CSE</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">links k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">operations</text></svg>
</div>

<!-- table:cards -->

| links | before CSE | after CSE |
| --- | --- | --- |
| 1 | 11 | 7 |
| 2 | 34 | 15 |
| 3 | 73 | 23 |
| 4 | 132 | 31 |
| 5 | 215 | 39 |
| 6 | 326 | 47 |
| 7 | 469 | 55 |
| 8 | 648 | 63 |

With $k = 2$: 34 operations before, 15 after, in 5 assignments. At a random point the two forms agree exactly: the same map, evaluated in a different order.

```rust
let x0 = theta0 + theta1;
let x1 = L1*x0.cos();
let x2 = L0*theta0.cos() + x1;
let x3 = L1*x0.sin();
let x4 = L0*theta0.sin() + x3;
out[0] = -X + x2;
out[1] = -Y + x4;
out[2] = -x4;
out[3] = -x3;
out[4] = x2;
out[5] = x1;
```

**The integer-literal trap.** SymPy prints `2*x`; Rust refuses `{integer} * f64`. otkd's printer prints every integer as `2.0` except a `.powi(…)` exponent; array indices live in symbol names and never reach it. On $2\theta_0 + \sqrt{\theta_0^2 + Y^2}$:

```rust
rust_code: 2*theta0 + (Y.powi(2) + theta0.powi(2)).sqrt()
otkd:      2.0*theta0 + (Y.powi(2) + theta0.powi(2)).sqrt()
```

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.emitters.wasm._cse_block` — `solvers/otkd/src/open_textbook/otkd/emitters/wasm.py:687`</summary>

```python
def _cse_block(problem: Problem, n: int, rows: int) -> tuple[list[str], list[str]]:
    mapping = _symbol_map(problem)
    # Row-major: jac[row*N + col]. The two-leg model has more rows than unknowns, so the
    # iteration order matters and the square case must use the same layout.
    flat = [problem.jacobian_expr[i, j] for i in range(rows) for j in range(n)]
    exprs = [expression.xreplace(mapping) for expression in [*problem._exprs, *flat]]
    replacements, reduced = cse(exprs, optimizations="basic")
    body = [f"    let {symbol} = {_rust(expression)};" for symbol, expression in replacements]
    out = [f"    out[{i}] = {_rust(reduced[i])};" for i in range(rows)]
    out += [f"    jac[{k}] = {_rust(reduced[rows + k])};" for k in range(n * rows)]
    return body, out
```

</details>

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.emitters.wasm._rust` — `solvers/otkd/src/open_textbook/otkd/emitters/wasm.py:751`</summary>

```python
def _rust(expression) -> str:
    return _Printer().doprint(expression)
```

</details>

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When common-subexpression elimination breaks</summary>

- **Assumes:** the expressions are fixed at build time and evaluated as given, with no branches
- **When it fails:** a branch (a `max`, a contact that opens) has no straight-line form; and `expand` before CSE can turn a short product into a long sum that cancels
- **Check:** evaluate the plain and the eliminated forms at random points: they should agree to a few units of $\epsilon$ relative

</details>

## 2. The real kernel, read from the committed bundle

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the committed kernel's blocks $b \in B$ with sizes $s_b \in \mathbb{N}$, laid end to end in the arena $\mathcal{A} \in \mathbb{R}^{N}$, find each offset $o_b$, the arena index of any Jacobian entry $J_{ij}$, and the set $S \subseteq \{0, \dots, mn - 1\}$ of entries the kernel computes as other than a literal zero.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $B$ | $\text{finite set}$ | blocks `q, g, t, out, jac, met, world, pts, axs, num`, in order |
| $s_b$ | $\mathbb{N}$ | size of block $b$, in f64 slots |
| $o_b$ | $\mathbb{N}$ | offset of block $b$: the sum of the sizes before it, slots |
| $\mathcal{A}$ | $\mathbb{R}^{N}$ | the arena `MEM`, $N = \sum_b s_b$ f64 slots |
| $n, m$ | $\mathbb{N}$ | unknowns (seven per moving body) and residual rows |
| $q$ | $\mathbb{R}^{n}$ | pose: positions in m, unit quaternions dimensionless (unknowns) |
| $g$ | $\mathbb{R}^{G}$ | geometry numbers: m, unit axes, compliances in m/N (data) |
| $t$ | $\mathbb{R}^{A}$ | drive values, rad (data) |
| $\Phi$ | $\mathbb{R}^{n} \times \mathbb{R}^{G} \times \mathbb{R}^{A} \to \mathbb{R}^{m}$ | residual, m or dimensionless by row |
| $J$ | $\mathbb{R}^{m \times n}$ | $\partial\Phi/\partial q$, stored row-major: entry $(i, j)$ at $o_{\mathrm{jac}} + i n + j$ |
| $S$ | $\{0, \dots, mn - 1\}$ | flat indices of the computed entries |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The ten blocks $b \in B$ sit end to end in one contiguous `f64` arena $\mathcal{A} \in \mathbb{R}^N$, where each block's slot count $s_b$ fixes the next block's starting offset $o_b$ and the total length $N = \sum_b s_b$. A host page writes inputs into `q`, `g` (via `pack()` from `pts`, `axs`, `num`) and `t`, then calls `compute()` to write $\Phi(q, g, t)$ into `out` and $J = \partial\Phi/\partial q$ row-major into `jac`. Comparing the flat indices $S \subseteq \{0, \dots, mn - 1\}$ computed in `kernel.rs` against Python's symbolic Jacobian ties the compiled arena layout directly to the linkage topology.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$s<em>b$, $o</em>b$ and $\mathcal{A}$ — f64 slots vs byte offsets</summary>

Every size $s_b$ and offset $o_b$ in `kernel.json` counts 64-bit floating-point (`f64`) slots, not bytes. WebAssembly exports `MEM.value` as a byte address, so JavaScript divides by 8 before indexing slot $o_b$ in a `Float64Array` view.

</details>

<details class="nb-fold" markdown="1">
<summary>$q$, $g$ and $t$ — unknowns, free geometry and drives</summary>

The unknown vector $q \in \mathbb{R}^n$ holds seven pose numbers per moving body (three positions in m and a dimensionless unit quaternion), $g \in \mathbb{R}^G$ holds the resolved geometry parameters (coordinates, unit axes, compliances), and $t \in \mathbb{R}^A$ holds drive values in radians. Keeping $g$ and $t$ in the arena lets a page move pivots or drives without recompiling.

</details>

<details class="nb-fold" markdown="1">
<summary><code>pts</code>, <code>axs</code>, <code>num</code> vs <code>g</code> — raw inputs and <code>pack()</code></summary>

The blocks `pts`, `axs` and `num` receive raw editable points, axes and scalar numbers from the page, while `g` stores the completed internal representation (such as orthonormal site frames) that `compute()` reads. Calling `pack()` fills `g` from those raw blocks using the same rules as the Python loader.

</details>

<details class="nb-fold" markdown="1">
<summary>$J$ and $o_{\mathrm{jac}} + in + j$ — row-major indexing</summary>

With 0-based row index $i \in \{0, \dots, m - 1\}$ and column index $j \in \{0, \dots, n - 1\}$, entry $J_{ij} = \partial\Phi_i/\partial q_j$ sits at flat index $in + j$ within `jac`, and therefore at slot $o_{\mathrm{jac}} + in + j$ in $\mathcal{A}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$S$ — structurally computed Jacobian slots</summary>

The set $S \subseteq \{0, \dots, mn - 1\}$ lists the flat indices $in + j$ for which `kernel.rs` emits a computed expression rather than the literal constant `0.0`. Its membership is fixed at build time by which bodies each constraint row couples.

</details>

</details>

</details>

The book ships one kernel per model under `models/<name>/kernel/`. For the wishbone
(`dw-1dof`, ABI `otkd-kernel-2`, solver `square`):

<!-- table:cards -->

| file | bytes |
| --- | --- |
| kernel.js | 110377 |
| kernel.json | 3686 |
| kernel.rs | 186480 |
| kernel.wasm | 76476 |
| provenance.json | 1046 |

`kernel.json` is the contract a page reads. The whole state is **one `f64` array**,
`MEM`, exported as a global holding its byte address; offsets are indices into `MEM`,
so JavaScript starts at `instance.exports.MEM.value / 8`. Nothing is allocated, and the
sizes are fixed when the kernel is emitted:

<!-- table:cards -->

| block | offset | size | offset = sum of sizes before |
| --- | --- | --- | --- |
| q | 0 | 21 | 0 |
| g | 21 | 67 | 21 |
| t | 88 | 1 | 88 |
| out | 89 | 21 | 89 |
| jac | 110 | 441 | 110 |
| met | 551 | 10 | 551 |
| world | 561 | 30 | 561 |
| pts | 591 | 30 | 591 |
| axs | 621 | 6 | 621 |
| num | 627 | 1 | 627 |

Every offset is the sum of the sizes before it: **True**. `q` holds the
21 pose unknowns (seven per moving body), `g` the 67 resolved
geometry numbers, `t` the drive. The page writes raw points into `pts` and `axs` and
calls `pack()`, which completes each site's frame and fills `g` with the same rules as
the Python loader. So the module is **topology-scoped, not geometry-scoped**: move any
pivot and the same kernel solves it; add a joint and it is a new kernel.

The exports are `design`, `pack`, `compute` (residual into `out`, Jacobian into `jac`),
`solve(iters)` (Newton, compiled in, returning $\|r\|_\infty$ or $-1$ if singular),
`metrics` and `world`.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-e80431873d" data-nb-payload="{&quot;id&quot;:&quot;pred-e80431873d&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s08 §2&quot;}" markdown="1">

**Predict first.** The `jac` block holds all 21 × 21 = 441 entries of $\partial\Phi/\partial q$, row-major. How many does the generated kernel compute as something other than a literal zero?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-e80431873d" value="0"><span>about a third</span></label>
  <label class="nb-option"><input type="radio" name="pred-e80431873d" value="1"><span>only the 21 on the diagonal</span></label>
  <label class="nb-option"><input type="radio" name="pred-e80431873d" value="2"><span>all of them</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A joint row touches one or two bodies of seven coordinates each, and a norm row touches four. The pattern is known at build time, from the derivation.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A joint couples two bodies, so a row has entries in up to fourteen columns; nothing about the derivation makes the Jacobian diagonal.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each row mentions only the bodies its joint connects, so most entries are zero symbolically, and the emitter writes them as the constant 0.0.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: about a third.** A joint row touches one or two bodies of seven coordinates each, and a norm row touches four. The pattern is known at build time, from the derivation.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-e80431873d" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 568" role="img" aria-label="unknown (column) by row"><line x1="96.0" y1="22" x2="96.0" y2="526" class="fig-grid" stroke-width="1.2"/><text x="88" y="38.0" text-anchor="end" font-size="12" class="text-ink">0</text><rect x="96.0" y="27.0" width="122.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="223.4" y="38.0" text-anchor="start" font-size="11" class="text-ink">6</text><text x="88" y="62.0" text-anchor="end" font-size="12" class="text-ink">1</text><rect x="96.0" y="51.0" width="122.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="223.4" y="62.0" text-anchor="start" font-size="11" class="text-ink">6</text><text x="88" y="86.0" text-anchor="end" font-size="12" class="text-ink">2</text><rect x="96.0" y="75.0" width="122.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="223.4" y="86.0" text-anchor="start" font-size="11" class="text-ink">6</text><text x="88" y="110.0" text-anchor="end" font-size="12" class="text-ink">3</text><rect x="96.0" y="99.0" width="122.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="223.4" y="110.0" text-anchor="start" font-size="11" class="text-ink">6</text><text x="88" y="134.0" text-anchor="end" font-size="12" class="text-ink">4</text><rect x="96.0" y="123.0" width="122.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="223.4" y="134.0" text-anchor="start" font-size="11" class="text-ink">6</text><text x="88" y="158.0" text-anchor="end" font-size="12" class="text-ink">5</text><rect x="96.0" y="147.0" width="265.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="366.2" y="158.0" text-anchor="start" font-size="11" class="text-ink">13</text><text x="88" y="182.0" text-anchor="end" font-size="12" class="text-ink">6</text><rect x="96.0" y="171.0" width="265.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="366.2" y="182.0" text-anchor="start" font-size="11" class="text-ink">13</text><text x="88" y="206.0" text-anchor="end" font-size="12" class="text-ink">7</text><rect x="96.0" y="195.0" width="265.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="366.2" y="206.0" text-anchor="start" font-size="11" class="text-ink">13</text><text x="88" y="230.0" text-anchor="end" font-size="12" class="text-ink">8</text><rect x="96.0" y="219.0" width="265.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="366.2" y="230.0" text-anchor="start" font-size="11" class="text-ink">13</text><text x="88" y="254.0" text-anchor="end" font-size="12" class="text-ink">9</text><rect x="96.0" y="243.0" width="265.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="366.2" y="254.0" text-anchor="start" font-size="11" class="text-ink">13</text><text x="88" y="278.0" text-anchor="end" font-size="12" class="text-ink">10</text><rect x="96.0" y="267.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="278.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="88" y="302.0" text-anchor="end" font-size="12" class="text-ink">11</text><rect x="96.0" y="291.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="302.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="88" y="326.0" text-anchor="end" font-size="12" class="text-ink">12</text><rect x="96.0" y="315.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="326.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="88" y="350.0" text-anchor="end" font-size="12" class="text-ink">13</text><rect x="96.0" y="339.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="350.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="88" y="374.0" text-anchor="end" font-size="12" class="text-ink">14</text><rect x="96.0" y="363.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="374.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="88" y="398.0" text-anchor="end" font-size="12" class="text-ink">15</text><rect x="96.0" y="387.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="398.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="88" y="422.0" text-anchor="end" font-size="12" class="text-ink">16</text><rect x="96.0" y="411.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="422.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="88" y="446.0" text-anchor="end" font-size="12" class="text-ink">17</text><rect x="96.0" y="435.0" width="122.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="223.4" y="446.0" text-anchor="start" font-size="11" class="text-ink">6</text><text x="88" y="470.0" text-anchor="end" font-size="12" class="text-ink">18</text><rect x="96.0" y="459.0" width="122.4" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="223.4" y="470.0" text-anchor="start" font-size="11" class="text-ink">6</text><text x="88" y="494.0" text-anchor="end" font-size="12" class="text-ink">19</text><rect x="96.0" y="483.0" width="265.2" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="366.2" y="494.0" text-anchor="start" font-size="11" class="text-ink">13</text><text x="88" y="518.0" text-anchor="end" font-size="12" class="text-ink">20</text><rect x="96.0" y="507.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="518.0" text-anchor="start" font-size="11" class="text-ink">20</text><text x="300.0" y="558" text-anchor="middle" font-size="13" class="text-ink">unknown (column)</text></svg>
</div>

161 of 441 entries are computed; 280 are the literal `0.0`. Python's symbolic Jacobian has its non-zeros in exactly the same places: **True**. The block structure is the topology: rows of a joint between ground and one arm touch that arm's seven columns, the knuckle's rows touch two bodies, the norm rows touch four quaternion columns. Before those outputs, `compute_inner` runs 1239 straight-line assignments, the CSE replacements in evaluation order.

<details class="nb-source" markdown="1">
<summary>source: books/maths-applied/docs/assets/data/otkd/models/double-wishbone/kernel/kernel.rs:308-318</summary>

The first CSE assignments.

```rust
fn compute_inner(q: &[f64; N], g: &[f64; G], t: &[f64; A], out: &mut [f64; M], jac: &mut [f64; N*M]) {
    let x0 = g[39]*g[3];
    let x1 = g[42]*g[4];
    let x2 = g[45]*g[5];
    let x3 = q[3].powi(2);
    let x4 = q[4].powi(2);
    let x5 = q[5].powi(2);
    let x6 = q[6].powi(2);
    let x7 = 2.0*q[3];
    let x8 = g[39]*q[6];
    let x9 = g[4]*x8;
```

</details>

<details class="nb-source" markdown="1">
<summary>source: books/maths-applied/docs/assets/data/otkd/models/double-wishbone/kernel/kernel.rs:2013-2022</summary>

The export a page calls: copy in, evaluate, copy out.

```rust
pub extern "C" fn compute() {
    let q: [f64; N] = read(O_Q);
    let g: [f64; G] = read(O_G);
    let t: [f64; A] = read(O_T);
    let mut out = [0.0f64; M];
    let mut jac = [0.0f64; N*M];
    compute_inner(&q, &g, &t, &mut out, &mut jac);
    write(O_OUT, &out);
    write(O_JAC, &jac);
}
```

</details>

</details>

</div>

**Provenance.** `provenance.json` records the generator, rustc, and the SHA-256 of the four config files and the wasm at emission time. Recomputed now:

<!-- table:cards -->

| model | sources matching provenance | differs | wasm matches provenance |
| --- | --- | --- | --- |
| double-wishbone | 4 / 4 | — | yes |
| double-wishbone-compliant | 4 / 4 | — | yes |
| double-wishbone-two-leg | 4 / 4 | — | yes |
| double-wishbone-ubj | 4 / 4 | — | yes |
| four-corner-multilink | 4 / 4 | — | yes |
| four-corner-tyre-spring | 4 / 4 | — | yes |
| quarter-car | 4 / 4 | — | yes |
| ride-height | 4 / 4 | — | yes |

Every shipped source matches the digest recorded when its kernel was emitted.

<details class="nb-breaks" markdown="1">
<summary>When a fixed arena breaks</summary>

- **Assumes:** the page and the module agree on every block's offset and size
- **When it fails:** a fresh `kernel.json` beside a stale `.wasm` reads `jac` from the wrong slots, and the numbers look plausible
- **Check:** the ABI string (`otkd-kernel-2`), and for `ot-solve` the FNV-1a layout hash the loader compares with the manifest

</details>

## 3. Proving the browser and Python agree

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a recorded native run of `newton-root` (parameters $x_0, \lambda$, step count $K$, recorded outputs $y^{*} \in \mathbb{R}^{M}$), compute a replay $y \in \mathbb{R}^{M}$ by the same operations in the same order and find $\max_i \lvert y_i - y^{*}_i \rvert$; also compute the layout hash $h(s)$ of the block sizes. For an otkd kernel, find whether $\lVert \Phi_{\mathrm{wasm}} - \Phi_{\mathrm{py}} \rVert_\infty \le \tau$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $\mathbb{R} \to \mathbb{R}$ | $f(x) = x^3 - 2x - 5$, dimensionless |
| $x_0$ | $[-4, 4]$ | starting value (parameter) |
| $\lambda$ | $[0.1, 1.5]$ | damping factor, dimensionless (parameter) |
| $x_k$ | $\mathbb{R}$ | iterates, $k = 0, \dots, K$ |
| $K$ | $\mathbb{N}$ | steps recorded in the case |
| $y^{*}, y$ | $\mathbb{R}^{M}$ | the `out` and `diag` blocks, recorded and replayed; $M$ slots |
| $\mathbb{F}$ | $\subset \mathbb{R}$ | the IEEE 754 doubles; each operation rounds into it |
| $s$ | $\mathbb{N}^{4}$ | sizes of `params, state, out, diag`, slots |
| $h$ | $\mathbb{N}^{4} \to \{0, \dots, 2^{32} - 1\}$ | FNV-1a over the sizes' little-endian bytes |
| $\Phi_{\mathrm{wasm}}, \Phi_{\mathrm{py}}$ | $\mathbb{R}^{m}$ | an otkd residual from the kernel and from Python |
| $\tau$ | $\mathbb{R}_{>0}$ | a conformance tolerance, in the row's units |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

For `newton-root`, the parameters $(x_0, \lambda)$ and step count $K$ run damped Newton iteration on $f(x) = x^3 - 2x - 5$ in IEEE 754 double precision $\mathbb{F}$, filling the $M$ slots of `out` and `diag` so the Python replay $y$ can be compared against the recorded native run $y^{*}$. Alongside this numerical replay, hashing the four block sizes $s \in \mathbb{N}^4$ through $h(s)$ verifies that the manifest and binary agree on the arena layout. For an otkd kernel, conformance is checked by comparing $\Phi_{\mathrm{wasm}}$ against the Python reference $\Phi_{\mathrm{py}}$ in the infinity norm against a tolerance $\tau$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\lambda$ — damping factor, not a Lagrange multiplier</summary>

In `newton-root`, $\lambda \in [0.1, 1.5]$ scales each Newton step, $x_{k+1} = x_k - \lambda f(x_k)/f'(x_k)$: $\lambda = 1$ is full Newton, $\lambda < 1$ under-relaxes and $\lambda > 1$ over-relaxes. It is dimensionless and unrelated to the constraint multipliers of S07.

</details>

<details class="nb-fold" markdown="1">
<summary>$y^{*}$ and $y$ — concatenated <code>out</code> and <code>diag</code> slots</summary>

Each selftest case packs the kernel's `out` block (iterate history, residual history and sampled curve points) together with its `diag` block (step count, last residual and convergence flag) into one vector of $M$ floats. Checking $\max_i \lvert y_i - y^{*}_i \rvert$ compares every recorded slot, not only the final iterate $x_K$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathbb{F}$ — IEEE 754 binary64 doubles</summary>

The set $\mathbb{F} \subset \mathbb{R}$ consists of 64-bit IEEE 754 floating-point numbers (`f64` in Rust and WebAssembly, `float` in CPython). Because each operation rounds back into $\mathbb{F}$, the replayed vector $y$ depends on both the operations executed and their exact evaluation order.

</details>

<details class="nb-fold" markdown="1">
<summary>$s$ and $h(s)$ — 32-bit FNV-1a layout hash</summary>

The four-tuple $s$ lists the slot counts of `params`, `state`, `out` and `diag` in order, each encoded as a 4-byte little-endian unsigned integer before hashing with FNV-1a. The resulting 32-bit digest $h(s)$ guards the ABI boundary so a fresh manifest cannot silently drive a stale binary.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Phi<em>{\mathrm{wasm}}$, $\Phi</em>{\mathrm{py}}$ and $\tau$ — tolerance-based conformance</summary>

For an otkd kernel, $\Phi_{\mathrm{wasm}}$ is evaluated in WebAssembly and $\Phi_{\mathrm{py}}$ in Python at the same inputs $(q, g, t)$. The conformance check verifies that their worst-case component discrepancy stays within $\tau$, measured in each residual row's units.

</details>

</details>

</details>

The repository has **two** kernel ABIs. otkd's (`otkd-kernel-2`, above) is generated
from a derivation. `solvers/ABI.md` (version 1) is the hand-written
`ot-solve` family behind `books/numerical-methods`: an arena of four blocks
`params | state | out | diag`, seven exports, and a status code instead of a trap.
Its `manifest.json` names every output by block and offset, and `selftest.json`
records native runs that `scripts/check-solvers.mjs` replays through the page's own
loader, catching a stale artefact, a wrong offset, the wrong endianness or a broken
base64 string.

`newton-root` iterates $x \leftarrow x - \lambda f(x)/f'(x)$ on
$f(x) = x^3 - 2x - 5$. Its blocks: params 2, state
3, out 384, diag 4;
2 recorded cases. A Python replay of `init` and `step` is
below; the question is how closely it must match.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-21392c2375" data-nb-payload="{&quot;id&quot;:&quot;pred-21392c2375&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s08 §3&quot;}" markdown="1">

**Predict first.** `newton-root` is marked `exact: true`. Replaying its selftest cases in Python, with the same operations in the same order, how closely should the outputs match the recorded run?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-21392c2375" value="0"><span>bit for bit, every slot</span></label>
  <label class="nb-option"><input type="radio" name="pred-21392c2375" value="1"><span>to about 1e-12 relative</span></label>
  <label class="nb-option"><input type="radio" name="pred-21392c2375" value="2"><span>only in the converged root, not the iterates</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Its only operations are $+ - \times \div$, each correctly rounded by IEEE 754. Same inputs, same order, same doubles, on any conforming platform.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is the rule when `exact` is false: `sin`, `exp` or `atan2` come from a libm that may differ in the last bit. This kernel calls none of them.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each iterate is a fixed sequence of rounded operations, so it is reproducible too. Agreement does not wait for convergence.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: bit for bit, every slot.** Its only operations are $+ - \times \div$, each correctly rounded by IEEE 754. Same inputs, same order, same doubles, on any conforming platform.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-21392c2375" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| case | slots compared | identical | largest |difference| | root |
| --- | --- | --- | --- | --- |
| from 3, undamped | 388 | 388 | 0.0e+00 | 2.094551481542347 |
| from -3, undamped | 388 | 388 | 0.0e+00 | 2.094551481542327 |

The layout hash, FNV-1a over the four block sizes, is 4224630315 here and 4224630315 in the manifest: **True**. A page refuses a module whose hash differs, so a fresh manifest beside a stale wasm cannot be mixed silently.

</details>

</div>

**otkd's conformance is behavioural.** `tests/test_wasm.py` runs each otkd kernel under
node against the Python engine, with tolerances wasm.md §5 states: poses `1e-9`,
residual and Jacobian `< 1e-12`, looser for compliant and dynamics kernels. These
kernels call `sqrt` and `atan2` and evaluate a CSE-reordered program, so they agree to
a tolerance, not to the bit. Python is the reference: **the emitter never re-derives**.
It prints the same SymPy expressions the engine lambdifies, so a disagreement cannot be
a second opinion. It means the committed artefact is stale.

**The source is reproducible; the binary is tested by behaviour.** Two emissions of
`kernel.rs` and `kernel.json` are byte-identical, because they depend only on the
derivation and the printer. The `.wasm` depends on rustc's version and flags, so its
hash would prove only which toolchain built it; its behaviour is what is tested. Here
the emitter re-ran in memory for the `world()` and `metrics()` blocks of the wishbone
(120 lines): found verbatim in the committed file,
**True**.

**What CSE bought on the real corner.** Written out, the 21 rows take
11,313 operations and the Jacobian 29,653 (SymPy's
`count_ops`), 40,966 in all. The committed `compute_inner` has about
23,675 arithmetic operators and calls, counted in its text. wasm.md §1 quotes
about 7 000 operations after CSE, which this count does not reproduce;
its "1 350 nodes" is the size of the replacement list before otkd renames
the symbols.

> **Watch out.** Reading a matching SHA-256 of `kernel.wasm` as proof the kernel is right.
>
> A digest proves the bytes are the ones that were built. It says nothing about whether they compute the derivation: a module emitted from a stale model hashes perfectly. Correctness is the replay against the reference, at the tolerance the operations allow.
>
> **Check:** `SHA256SUMS` and provenance answer *which bytes*; the selftest or `tests/test_wasm.py` answers *which map*. Ask both questions.

_Press the button to re-emit and compare every byte._

<details class="nb-breaks" markdown="1">
<summary>When a selftest replay breaks</summary>

- **Assumes:** the recorded run and the replay evaluate the same operations in the same order
- **When it fails:** a transcendental call (`sin`, `atan2`) or a fused multiply–add can move the last bit, so an exact comparison fails without a bug
- **Check:** `exact` in the manifest: bit for bit when true, `1e-12` relative when false

</details>

## 4. Derivation once, evaluation many times

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the wishbone's derivation time $T_d$ and per-call costs $t_\Phi, t_J, t_{\mathrm{FD}}, t_{\mathrm{frame}}$, find the cost $C(N) = T_d + N\,t_{\mathrm{frame}}$ of solving $N$ frames, and compare $J$ with the forward difference $J^{\mathrm{FD}}_{:,j} = (\Phi(q + h e_j) - \Phi(q))/h$, $j = 1, \dots, n$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $N$ | $\mathbb{N}$ | frames solved (the slider) |
| $T_d$ | $\mathbb{R}_{>0}$ | derivation: SymPy, symbolic Jacobian, lambdify, s per topology |
| $t_\Phi, t_J, t_{\mathrm{FD}}$ | $\mathbb{R}_{>0}$ | one residual, symbolic Jacobian, forward-difference Jacobian, s |
| $t_{\mathrm{frame}}$ | $\mathbb{R}_{>0}$ | one Newton frame from the neighbouring pose, s |
| $t_{\mathrm{kernel}}$ | $\mathbb{R}_{>0}$ | one kernel frame, s, as wasm.md §1 reports it |
| $C$ | $\mathbb{N} \to \mathbb{R}_{>0}$ | total time for $N$ frames, s |
| $q$ | $\mathbb{R}^{n}$ | pose, $n$ unknowns |
| $\Phi$ | $\mathbb{R}^{n} \to \mathbb{R}^{m}$ | residual at fixed $g, t$ |
| $J, J^{\mathrm{FD}}$ | $\mathbb{R}^{m \times n}$ | exact and forward-difference Jacobians |
| $h$ | $\mathbb{R}_{>0}$ | difference step, $10^{-7}$ in each coordinate's units |
| $e_j$ | $\mathbb{R}^{n}$ | $j$-th unit vector |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The cost model separates the one-off per-topology derivation time $T_d$ (s) from the per-frame evaluation cost $t_{\mathrm{frame}}$ (s, or $t_{\mathrm{kernel}}$ in WebAssembly), combining them into the affine total $C(N) = T_d + N\,t_{\mathrm{frame}}$ over $N$ solved frames. Inside a Newton frame at pose $q \in \mathbb{R}^n$, one residual $\Phi(q)$ costs $t_\Phi$, while forming the $m \times n$ Jacobian costs either $t_J$ via the lambdified symbolic expression $J$ or $t_{\mathrm{FD}}$ via forward differences $J^{\mathrm{FD}}$ using step $h$ along each unit vector $e_j$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$T<em>d$ vs $t</em>{\mathrm{frame}}$ and $t_{\mathrm{kernel}}$ — fixed vs marginal cost</summary>

Derivation time $T_d$ covers building $\Phi$, differentiating symbolically to obtain $J$, and lambdifying both, paid once per topology regardless of $N$. By contrast, $t_{\mathrm{frame}}$ (Python) and $t_{\mathrm{kernel}}$ (WebAssembly) are paid on every slider tick, giving an amortised cost per frame of $C(N)/N = T_d/N + t_{\mathrm{frame}}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$t<em>\Phi$, $t</em>J$ and $t_{\mathrm{FD}}$ — per-call Jacobian timings</summary>

All three timings are measured in seconds per call at the same solved pose $q$ with fixed $(g, t)$. While $t_J$ times one call to the lambdified symbolic Jacobian, $t_{\mathrm{FD}}$ times evaluating $\Phi(q)$ once plus $\Phi(q + h e_j)$ for each $j = 1, \dots, n$ ($n + 1$ residual evaluations in total).

</details>

<details class="nb-fold" markdown="1">
<summary>$J^{\mathrm{FD}}$, $h$ and $e_j$ — column-by-column finite differences</summary>

Adding $h e_j$ perturbs only coordinate $q_j$ by $h = 10^{-7}$ (in metres for a position coordinate, dimensionless for a quaternion entry). Dividing $\Phi(q + h e_j) - \Phi(q)$ by $h$ approximates column $j$ of $J$ with step size $h$.

</details>

<details class="nb-fold" markdown="1">
<summary>$N$ — logarithmic slider scale</summary>

The slider sets $\log_{10} N$ from $0$ to $7$, spanning $N = 1$ frame up to $10^7$ frames so both short sweeps and long interactive sessions appear on one log–log plot.

</details>

</details>

</details>

Two costs with different shapes. The **derivation** (SymPy builds $\Phi$, forms
$J = \partial\Phi/\partial q$ symbolically, and lambdifies both) is paid once per
topology. The **evaluation** is paid on every call: a residual, a Jacobian, a Newton
frame of a few iterations. A slider sweep is a few hundred frames; an evening of
dragging is many thousands. Measured here on the wishbone, cached after the first run.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-ff694f7d6c" data-nb-payload="{&quot;id&quot;:&quot;pred-ff694f7d6c&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s08 §4&quot;}" markdown="1">

**Predict first.** Per Jacobian of the corner in Python, which is cheaper: the lambdified symbolic Jacobian, or forward differences, which call the lambdified residual $n + 1$ times?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-ff694f7d6c" value="0"><span>about the same, since both evaluate the same expressions</span></label>
  <label class="nb-option"><input type="radio" name="pred-ff694f7d6c" value="1"><span>the symbolic Jacobian, and it is exact as well</span></label>
  <label class="nb-option"><input type="radio" name="pred-ff694f7d6c" value="2"><span>forward differences, because the residual is cheap to evaluate</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

They do not: the symbolic Jacobian evaluates the derivative expressions once; forward differences evaluate the residual expressions 22 times.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

One call returns every entry, with no step size to choose; forward differences make $n + 1$ calls and carry an error of order $\sqrt{\epsilon}$ relative (M01).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

One residual is cheap, but forward differences need $n + 1 = 22$ of them, each paying Python's call overhead. The symbolic Jacobian is one call.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the symbolic Jacobian, and it is exact as well.** One call returns every entry, with no step size to choose; forward differences make $n + 1$ calls and carry an error of order $\sqrt{\epsilon}$ relative (M01).

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-ff694f7d6c" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| cost | seconds | per |
| --- | --- | --- |
| derive (SymPy, Jacobian, lambdify) | 4.1 | topology |
| residual Φ | 2.20e-04 | call |
| symbolic Jacobian J | 4.50e-04 | call |
| forward-difference J (22 residuals) | 4.80e-03 | call |
| Newton frame (3 iterations) | 3.00e-03 | slider tick |

The symbolic Jacobian is 11× cheaper than forward differences here, and exact; the forward-difference one is off by up to 3.6e-07 on entries of size up to 2.0. The derivation costs as much as 1,367 Python frames. wasm.md §1 times one kernel frame at 0.09 ms (and Python at 7 ms on its machine).

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="seconds against frames solved N"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁰</text><line x1="206.6" y1="34" x2="206.6" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="206.6" y="260" text-anchor="middle" font-size="13" class="text-ink">10²</text><line x1="339.1" y1="34" x2="339.1" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="339.1" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁴</text><line x1="471.7" y1="34" x2="471.7" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="471.7" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁶</text><line x1="74" y1="229.9" x2="538" y2="229.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="233.9" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="186.3" x2="538" y2="186.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="190.3" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="142.7" x2="538" y2="142.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="146.7" text-anchor="end" font-size="13" class="text-ink">10⁰</text><line x1="74" y1="99.1" x2="538" y2="99.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="103.1" text-anchor="end" font-size="13" class="text-ink">10²</text><line x1="74" y1="55.5" x2="538" y2="55.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="59.5" text-anchor="end" font-size="13" class="text-ink">10⁴</text><polyline points="74.0,129.3 90.6,129.3 107.1,129.3 123.7,129.3 140.3,129.3 156.9,129.3 173.4,129.3 190.0,129.3 206.6,129.3 223.1,129.3 239.7,129.3 256.3,129.3 272.9,129.3 289.4,129.3 306.0,129.3 322.6,129.3 339.1,129.3 355.7,129.3 372.3,129.3 388.9,129.3 405.4,129.3 422.0,129.3 438.6,129.3 455.1,129.3 471.7,129.3 488.3,129.3 504.9,129.3 521.4,129.3 538.0,129.3" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">derivation, once</text><polyline points="74.0,197.7 90.6,192.2 107.1,186.8 123.7,181.3 140.3,175.9 156.9,170.4 173.4,165.0 190.0,159.5 206.6,154.1 223.1,148.6 239.7,143.2 256.3,137.8 272.9,132.3 289.4,126.9 306.0,121.4 322.6,116.0 339.1,110.5 355.7,105.1 372.3,99.6 388.9,94.2 405.4,88.7 422.0,83.3 438.6,77.8 455.1,72.4 471.7,66.9 488.3,61.5 504.9,56.0 521.4,50.6 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="240" y1="16" x2="262" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="268" y="20" font-size="13" class="text-ink">Python frames</text><polyline points="74.0,230.9 90.6,225.4 107.1,220.0 123.7,214.5 140.3,209.1 156.9,203.6 173.4,198.2 190.0,192.7 206.6,187.3 223.1,181.8 239.7,176.4 256.3,170.9 272.9,165.5 289.4,160.0 306.0,154.6 322.6,149.1 339.1,143.7 355.7,138.2 372.3,132.8 388.9,127.4 405.4,121.9 422.0,116.5 438.6,111.0 455.1,105.6 471.7,100.1 488.3,94.7 504.9,89.2 521.4,83.8 538.0,78.3" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="382" y1="16" x2="404" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="410" y="20" font-size="13" class="text-ink">kernel frames (wasm.md)</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">frames solved N</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">seconds</text></svg>
</div>

At $N = 1,000$ frames: Python evaluation 3.0 s, kernel evaluation 0.09 s, derivation 4.1 s. The derivation depends only on the topology, so it belongs at build time, once for every reader; the page ships only the evaluation.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When deriving once and evaluating many times breaks</summary>

- **Assumes:** many evaluations per derivation: the topology stays fixed while numbers change
- **When it fails:** when the topology changes often (a design study that adds joints), every change pays the derivation again
- **Check:** count evaluations per derivation; below the break-even, a finite-difference Jacobian without a symbolic one is cheaper

</details>

## 5. The corner is not the car: what four corners cost

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $b_c$ moving bodies per corner, $b_0$ for the chassis and seven pose coordinates per body, find the four-corner unknown count $n_4 = 7(4 b_c + b_0)$, and compare the four-corner derivation and Jacobian costs with one corner's.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $b_c, b_0$ | $\mathbb{N}$ | moving bodies per corner, and in the chassis |
| $n_1, n_4$ | $\mathbb{N}$ | unknowns for one corner and for four corners |
| $n^2$ | $\mathbb{N}$ | entries of a square Jacobian with $n$ unknowns |
| $T_d^{(1)}, T_d^{(4)}$ | $\mathbb{R}_{>0}$ | derivation times, s (one: measured here; four: dynamics.md §7) |
| $t_J^{(1)}, t_J^{(4)}$ | $\mathbb{R}_{>0}$ | one Jacobian evaluation, s |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Counting the moving bodies per corner $b_c$ and the chassis body $b_0$ determines the unknown counts $n_1 = 7 b_c$ for one fixed-chassis corner and $n_4 = 7(4 b_c + b_0)$ for a four-corner car, along with the dense square Jacobian sizes $n_1^2$ and $n_4^2$. Placing the single-corner timings $(T_d^{(1)}, t_J^{(1)})$ measured in §4 beside the four-corner figures $(T_d^{(4)}, t_J^{(4)})$ from `dynamics.md` §7 compares how derivation time and per-call Jacobian evaluation scale with problem size.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$b<em>c$, $b</em>0$ and the factor of $7$</summary>

Each moving rigid body contributes seven entries to $q$ (three position coordinates in m and four unit-quaternion components). The single-corner kinematic model fixes the chassis so $n_1 = 7 b_c$, whereas a full car frees the chassis ($b_0 = 1$) alongside all four corners, giving $n_4 = 7(4 b_c + b_0)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$n^2$ — dense Jacobian entry count</summary>

A square system of $n$ constraint rows and $n$ unknowns has $n^2$ entries in its full Jacobian, growing quadratically in $n$. The ratio $n_4^2 / n_1^2$ gives a geometric baseline for how much larger the four-corner derivative matrix is before sparsity is taken into account.

</details>

<details class="nb-fold" markdown="1">
<summary>$T<em>d^{(1)}, T</em>d^{(4)}$ vs $t<em>J^{(1)}, t</em>J^{(4)}$ — cross-machine comparison</summary>

Superscripts $(1)$ and $(4)$ label one-corner and four-corner models rather than powers. Because $(T_d^{(1)}, t_J^{(1)})$ are timed live on this machine while $(T_d^{(4)}, t_J^{(4)})$ are quoted from `dynamics.md` §7, their ratios are order-of-magnitude comparisons rather than exact scaling laws.

</details>

</details>

</details>

Part two. §1.7 of the book is an outline of the whole car, and says so. Count first.
The wishbone has 3 moving bodies (two arms and the knuckle); the quarter car
adds 1 (the chassis). Four corners on one body: $4 \times 3 + 1
= 13$ moving bodies, at seven coordinates each $n = 91$.
`solvers/otkd/docs/dynamics.md` §7 (and `follow-ups.md`, which points to it) records a
four-corner model that was **measured, not shipped**. What did it run into?

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-1f1a4165dd" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

The measurement: 13 moving bodies, 91 unknowns
(the count above agrees: **True**),
167 s to derive, 11 ms per Jacobian. The file does
not say where the Jacobian was timed.

<!-- table:cards -->

| | one corner (measured here) | four corners (dynamics.md §7) | ratio |
|:---|:---|:---|:---|
| unknowns | 21 | 91 | 4.3 |
| Jacobian entries, square | 441 | 8,281 | 18.8 |
| derivation | 4.1 s | 167 s | 40.7 |
| one Jacobian | 0.45 ms | 11 ms | 24.4 |

The derivation here was timed on this machine under whatever else it was running, so
the ratios are orders of magnitude, not laws.

dynamics.md's verdict: usable for a precomputed figure, not an interactive one;
**the derivation, not the integration, is the wall**. The evaluation is
milliseconds, and a straight-line kernel would cut it further. The derivation is
minutes, paid again for every change of topology, and the CSE and rustc steps
for a kernel come on top. The follow-up item's *done means* is a four-corner
example CI can afford to load, or a measured reason it cannot.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When scaling one corner to four breaks</summary>

- **Assumes:** cost grows with unknowns in a way one corner predicts
- **When it fails:** symbolic work grows with the expression sizes and the Jacobian's $m \times n$ entries, not with the unknowns, so the derivation hits a wall first
- **Check:** measure the derivation, not just the evaluation, on the bigger model before promising an interactive page

</details>

## 6. What roll and load transfer add

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a car of mass $m$, centre-of-gravity height $h$, track $t$, wheel rate $k$, the corner's camber curve $\gamma$ and a steady lateral acceleration $a_y$, find the load transfer per wheel $\Delta F$, the travel $\Delta z$, the roll $\varphi$, and the outer and inner cambers relative to the road, $\gamma_o^{\mathrm{road}}, \gamma_i^{\mathrm{road}}$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $a_y$ | $[0, 0.6]\,g$ | steady lateral acceleration (the slider) |
| $g$ | $\mathbb{R}_{>0}$ | $9.81$ m/s² |
| $m_c, m$ | $\mathbb{R}_{>0}$ | sprung mass per corner and of the car, kg |
| $h$ | $\mathbb{R}_{>0}$ | centre-of-gravity height, m (assumed) |
| $t$ | $\mathbb{R}_{>0}$ | track, m (assumed) |
| $k$ | $\mathbb{R}_{>0}$ | wheel rate, N/m, from the quarter car's static sag $s$ in m |
| $z$ | $[z_{\min}, z_{\max}]$ | wheel-centre travel relative to the body, mm; bump positive |
| $\gamma$ | $[z_{\min}, z_{\max}] \to \mathbb{R}$ | camber relative to the body, deg; positive when the top leans outboard |
| $\Delta F$ | $\mathbb{R}_{\ge 0}$ | vertical load gained by an outer wheel and lost by an inner one, N |
| $\Delta z$ | $\mathbb{R}_{\ge 0}$ | spring deflection each side, m |
| $\varphi$ | $\mathbb{R}_{\ge 0}$ | body roll angle, deg |
| $\gamma_o^{\mathrm{road}}, \gamma_i^{\mathrm{road}}$ | $\mathbb{R}$ | outer and inner camber relative to the road, deg |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given the car mass $m = 4 m_c$, centre-of-gravity height $h$, track $t$ and steady lateral acceleration $a_y$, static moment equilibrium produces the per-wheel load transfer $\Delta F$ (N). Dividing $\Delta F$ by the wheel rate $k$ (N/m) gives the equal and opposite suspension deflections $\pm\Delta z$ (m), which fix both the body roll angle $\varphi$ (deg) across the track $t$ and the lookup travels $\pm 1000\,\Delta z$ (mm) on the single-corner camber curve $\gamma(z)$. Combining the body-relative cambers with the body roll $\varphi$ yields the road-relative cambers $\gamma_o^{\mathrm{road}}$ and $\gamma_i^{\mathrm{road}}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$a_y$ and $g$ — multiples of $g$ vs m/s²</summary>

The slider sets lateral acceleration as a dimensionless multiple of $g$ (up to $0.6\,g$). Multiplying by $g = 9.81\text{ m/s}^2$ converts $a_y$ to m/s² so the lateral force $m a_y$ lands in newtons.

</details>

<details class="nb-fold" markdown="1">
<summary>$t$, $h$ and $k$ — reused symbols and wheel rate</summary>

Here $t$ is the vehicle track in metres (not time or §2's drive vector), and $h$ is the centre-of-gravity height in metres (not §4's finite-difference step). The wheel rate $k = m_c g / s$ (N/m) comes from dividing one corner's sprung weight by the quarter car's static sag $s$ (m).

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta F$ vs $\Delta F_z$ — per-wheel vs total load transfer</summary>

Total side-to-side load transfer across the car is $\Delta F_z = m a_y h / t$ (N). Assuming equal front and rear roll-stiffness shares splits this evenly across the two axles, so each outer wheel gains and each inner wheel loses $\Delta F = \Delta F_z / 2$.

</details>

<details class="nb-fold" markdown="1">
<summary>$z$, $\Delta z$ and $\varphi$ — mm, m and radians to degrees</summary>

Spring deflection $\Delta z = \Delta F / k$ is in metres, so the small-angle roll $2\Delta z / t$ is in radians and multiplies by $180/\pi$ to give $\varphi$ in degrees. Evaluating $\gamma(z)$ converts $\Delta z$ to millimetres ($1000\,\Delta z$) to match the wishbone sweep's domain $[z_{\min}, z_{\max}]$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\gamma$ vs $\gamma<em>o^{\mathrm{road}}, \gamma</em>i^{\mathrm{road}}$ — sign convention and frame</summary>

The corner model's curve $\gamma(z)$ reports camber relative to the chassis, positive when the top of the wheel leans outboard (the opposite of S07's sign convention). The road-relative angles $\gamma_o^{\mathrm{road}}$ and $\gamma_i^{\mathrm{road}}$ instead measure each wheel's lean against the flat road once body roll $\varphi$ is included.

</details>

</details>

</details>

A full vehicle model calls the corner model once per wheel. What it adds is the body
the corners share. In a steady corner at lateral acceleration $a_y$, the body's
weight acts at the centre of gravity, height $h$, while the tyres push sideways at the
ground. Take moments about the outer contact patch for a car of mass $m$ and track $t$:
the inner wheels lose and the outer wheels gain

$$
\Delta F_z = \frac{m\, a_y\, h}{t}
$$

in total, half per wheel with equal front and rear shares. With wheel rate $k$ each
side moves $\Delta z = \Delta F_z / (2k)$, the outer into bump and the inner into
droop, so the body rolls by $\varphi \approx 2\,\Delta z / t$. The corner model gives
camber relative to the body; the road sees that **plus** the roll on the outer wheel
and minus it on the inner (camber is positive when the top of the wheel leans
outboard).

The numbers, and where each comes from:

<!-- table:cards -->

| input | value | source |
|:---|:---|:---|
| sprung mass per corner | 300 kg | the quarter car's chassis |
| car mass $m$ | 1200 kg | four of those, unsprung mass ignored |
| wheel rate $k$ | 27.7 N/mm | $m_{\text{corner}}\, g$ over the quarter car's static sag, 106.4 mm, the midpoint of its undamped bounce |
| camber against travel | -42 to +43 mm | the wishbone's committed sweep |
| track $t$ | 1.52 m | assumed: twice the wheel centre's lateral coordinate |
| centre of gravity $h$ | 0.5 m | assumed |

Two of these are guesses, and a four-corner model needs real values for both. It also
needs the front–rear share, which comes from the roll stiffness at each axle, and an
anti-roll bar changes it. Pitch under braking is the same calculation about the other
axis, with the wheelbase in place of the track.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-52a4f74d80" data-nb-payload="{&quot;id&quot;:&quot;pred-52a4f74d80&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s08 §6&quot;}" markdown="1">

**Predict first.** At 0.4 g, with the assumptions above, the outer wheel moves 28 mm into bump and the corner model gives it -0.72° of camber relative to the body. Relative to the road, its camber is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-52a4f74d80" value="0"><span>more negative: bump and roll both lean the wheel in</span></label>
  <label class="nb-option"><input type="radio" name="pred-52a4f74d80" value="1"><span>positive: the roll more than cancels the camber gain</span></label>
  <label class="nb-option"><input type="radio" name="pred-52a4f74d80" value="2"><span>about the same: the corner model already says where the wheel points</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Roll leans the outer wheel's top outboard, which is positive camber. Bump and roll pull in opposite directions.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Road camber is body camber plus roll. With soft springs, no anti-roll bar and a roll centre at the ground, the roll here exceeds the gain.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The corner model measures against its own fixed body. In a corner the body rolls, and the wheel rolls with it.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: positive: the roll more than cancels the camber gain.** Road camber is body camber plus roll. With soft springs, no anti-roll bar and a roll centre at the ground, the roll here exceeds the gain.

</details>

</div>

:::figure nb-s08-roll

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-52a4f74d80" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="camber (°) against lateral acceleration (g)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.15</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.3</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.45</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.6</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-2.54</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-1.32</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-0.111</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">1.1</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">2.31</text><polyline points="74.0,133.3 112.7,136.8 151.3,140.5 190.0,144.2 228.7,148.0 267.3,151.9 306.0,155.8 344.7,159.8 383.3,163.9 422.0,168.1 460.7,172.3 499.3,176.6 538.0,181.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">outer to body</text><polyline points="74.0,133.3 112.7,125.5 151.3,117.9 190.0,110.3 228.7,102.8 267.3,95.3 306.0,87.9 344.7,80.6 383.3,73.4 422.0,66.2 460.7,59.1 499.3,52.1 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="216" y1="16" x2="238" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="244" y="20" font-size="13" class="text-ink">outer to road</text><polyline points="74.0,133.3 112.7,141.0 151.3,148.9 190.0,156.8 228.7,164.8 267.3,172.8 306.0,181.0 344.7,189.1 383.3,197.3 422.0,205.6 460.7,214.0 499.3,222.4 538.0,230.9" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="358" y1="16" x2="380" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="386" y="20" font-size="13" class="text-ink">inner to road</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">lateral acceleration (g)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">camber (°)</text></svg>
</div>

<!-- table:cards -->

| g | transfer per wheel (N) | travel (mm) | roll (°) | outer to body | outer to road | inner to body | inner to road |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.30 | 581 | 21.00 | 1.58 | -0.53 | 1.06 | 0.47 | -1.11 |

At 0.30 g the outer wheel is at -0.53° to the body and 1.06° to the road; the body has rolled 1.58°. Camber gain in bump is what a designer adds to fight exactly this, and an anti-roll bar or a higher roll centre reduces the roll. None of those decisions can be made from one corner.

</details>

</div>

> **Watch out.** Reading the corner model's camber as the camber the tyre sees.
>
> The corner model measures camber against its own body, which it holds fixed. On a car the body rolls, so the road sees body camber plus roll on the outer wheel and minus roll on the inner. The sign can flip.
>
> **Check:** at zero lateral acceleration body and road camber must agree; as $a_y$ grows the difference should be the roll angle, growing linearly.

<details class="nb-breaks" markdown="1">
<summary>When steady-state load transfer breaks</summary>

- **Assumes:** a rigid body in a steady corner, all transfer through the springs, roll centre at the ground, equal front and rear shares
- **When it fails:** a roll centre above the ground carries part of the transfer through the links and reduces roll; an anti-roll bar moves the share between axles; a transient overshoots
- **Check:** at zero lateral acceleration both cambers return to the corner's own; the roll angle should scale linearly with $a_y$ while travel stays in the swept range

</details>

## 7. What a bigger model still cannot answer, and the track in one table

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a question $Q \in \mathcal{Q}$ about the suspension with a tolerance $\tau_Q$, choose a model $M \in \mathcal{M}$, a method $S \in \mathcal{S}$ and a check $c \in \mathcal{C}$ such that $c$ could show the answer wrong by more than $\tau_Q$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathcal{Q}$ | $\text{set}$ | questions: a pose, a spread, a ringing, a browser page, a car |
| $\tau_Q$ | $\mathbb{R}_{>0}$ | tolerance the question asks for, in its own units (deg, mm, J) |
| $\mathcal{M}$ | $\text{set}$ | models: rigid square, over-determined, compliant, moving, sampled, generated kernel, four corners |
| $\mathcal{S}$ | $\text{set}$ | methods: Newton, least squares and SVD, energy minimisation, time stepping, Monte Carlo, convergence study |
| $\mathcal{C}$ | $\text{set}$ | checks: residual, rank, gradient, energy drift, $1/\sqrt{N}$, observed order, replay, measurement |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Every modelling task starts from a concrete question $Q \in \mathcal{Q}$ together with an acceptable error scale $\tau_Q$ in that question's own units. Answering $Q$ requires choosing a matching triple: a model $M \in \mathcal{M}$ whose assumptions cover the relevant physics, a numerical method $S \in \mathcal{S}$ suited to $M$'s mathematical structure, and a check $c \in \mathcal{C}$ capable of catching an error larger than $\tau_Q$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\tau_Q$ — question-driven tolerance</summary>

The tolerance $\tau_Q$ carries the units of the quantity the question asks for (degrees of camber, millimetres of travel, or joules of energy) rather than a generic solver threshold. A check is useful only when it can resolve errors smaller than $\tau_Q$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{M}$ vs $\mathcal{S}$ — formulation vs solver</summary>

A model $M \in \mathcal{M}$ states the equations and idealisations (rigid constraints, compliant energy, DAE dynamics, or sampled parameters), whereas a method $S \in \mathcal{S}$ is the algorithm that solves them. The same model can require different methods depending on $Q$, such as static equilibrium versus time stepping on one linkage.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{C}$ — verification vs validation</summary>

Internal checks in $\mathcal{C}$ (residuals, rank, energy drift, observed order, selftest replay) verify that $S$ solved $M$ accurately, whereas physical measurement validates whether $M$ describes the real car. Passing every internal check never substitutes for measurement when the question is about the vehicle itself.

</details>

</details>

</details>

A four-corner model adds a body with mass and inertia, a tyre model that turns slip and
camber into force, a road and air. It does **not** add truth. A full vehicle model with a
wrong tyre and a guessed bush stiffness answers its own question precisely and may still
be wrong about the car. The limits Chapter 1 established travel with the corner model
into every larger model that calls it: the model is kinematic, so a load changes the
answer only through a bush; the bush stiffness must be measured or assumed; nothing
bends or wears; the tyre is a black box. And every comparison in the chapter is between
two models of the same mechanism. Agreement between models is evidence about the
mathematics; only measurement is evidence about the suspension.

The whole track, as the decision a modeller actually makes:

<!-- table:cards -->

| question | model | method | check |
|:---|:---|:---|:---|
| where is the wheel at this arm angle? | rigid corner, square | Newton (M02) | residual at round-off; the closed form of §1.2 |
| the same, with a spare leg | over-determined, consistent | least squares, then the SVD (M03, M08) | rank, the left null vector names the spare row |
| how far does a bush let it move under load? | compliant, energy | minimise energy / KKT (M04) | gradient zero; the stiffness ladder tends to rigid |
| how does it ring after a bump? | moving, a DAE | stepping with projection (M06); modes (M05) | energy drift shrinks with the step; constraint stays at round-off |
| the bush is known only to ±30 % | the compliant model, sampled | Monte Carlo (M07) | error falls like $1/\sqrt{N}$; two seeds agree |
| is the step or tolerance small enough? | any of the above | convergence study (M01) | observed order settles; Richardson |
| the reader drags a pivot in the browser | the generated kernel (S08) | the derivation, compiled once | selftest replay; Python as the reference |
| what does the car do in a corner? | four corners and a body | the corner model, called per wheel | measurement of the car, not agreement of models |

## Mixed practice: which method, and why?

Each item names a question from either track.

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07; maths-applied §1.5&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03, m08; maths-applied §1.3–1.4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m01, m06; maths-applied §1.6&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s08 §2–3&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A bush stiffness is known only to ±30 %. You want the spread of rest camber it causes. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q0" value="0"><span>Monte Carlo over the stiffness, an equilibrium solve per sample</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q0" value="1"><span>Least squares over all stiffnesses at once</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q0" value="2"><span>Newton once, at the mean stiffness</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Sample the stiffness, solve the compliant model for each, and read the spread; check it by doubling N, which should shrink the error by about 1.4.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Least squares fits one answer to inconsistent rows. Here every stiffness is its own consistent problem with its own answer.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

One solve gives one camber, not a spread, and the response is nonlinear, so the camber at the mean stiffness is not the mean camber.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** A corner model has 22 rows, 21 unknowns and stalls with a rank-21 Jacobian. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q1" value="0"><span>More Newton iterations with a tighter tolerance</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q1" value="1"><span>Least squares, then the SVD to name the spare row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q1" value="2"><span>A smaller drive step, so each frame starts closer</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Newton needs a square system. The stall is structural, a spare row, and more iterations do not change the shape of the problem.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Rows exceed rank: least squares solves it as posed, and the left null vector names which rows are dependent, so one can be dropped.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A better start helps a nonlinear solve; it does not remove a row that says the same thing twice.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The quarter car's energy drifts. You want to know whether the integrator, not the model, is at fault. Which check?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q2" value="0"><span>Halve the time step and see whether the drift shrinks at the method&#x27;s order</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q2" value="1"><span>Compare with the static sweep&#x27;s camber curve</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q2" value="2"><span>Tighten the Newton tolerance on the pose</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A convergence study separates discretisation error from model error: the integrator's drift falls by about 2^p per halving; a model error does not.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Agreement with a static model says nothing about energy in a moving one. It is a different question.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The pose solve is already at round-off; the drift comes from the time discretisation, which the Newton tolerance does not touch.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** A page must re-solve the corner as the reader drags a pivot point. Which approach, and which check?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q3" value="0"><span>A precomputed table of sweeps, checked against Python</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q3" value="1"><span>The generated kernel, checked by replay against the Python engine</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e5c16a9b83-q3" value="2"><span>Calling a Python server on each drag</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e5c16a9b83-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A table fixes the geometry; a dragged pivot is a geometry the table never saw. It is right for a fixed sweep, not for free numbers.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The kernel is topology-scoped, so any pivot position is a number written into `g`; the conformance replay shows it computes the same map.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The books are static and backend-free. A server adds what the kernel was built to remove, and it is no more correct.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Monte Carlo over the stiffness, an equilibrium solve per sample.** Sample the stiffness, solve the compliant model for each, and read the spread; check it by doubling N, which should shrink the error by about 1.4.

**2. Least squares, then the SVD to name the spare row.** Rows exceed rank: least squares solves it as posed, and the left null vector names which rows are dependent, so one can be dropped.

**3. Halve the time step and see whether the drift shrinks at the method's order.** A convergence study separates discretisation error from model error: the integrator's drift falls by about 2^p per halving; a model error does not.

**4. The generated kernel, checked by replay against the Python engine.** The kernel is topology-scoped, so any pivot position is a number written into `g`; the conformance replay shows it computes the same map.

</details>

</div>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:157.0,&quot;tolerance&quot;:0.5}" markdown="1">

**Practice A (steps partly filled).** In the wishbone kernel the blocks run `q`, `g`, `t`, `out`, `jac` with sizes 21, 67, 1, 21, … and `jac` is row-major with 21 columns. The offset of `jac` is 21 + 67 + 1 + 21 = ?; entry (row 2, column 5), counting from 0, is at that offset $+ \, 2 \times 21 + 5$. Enter its index in `MEM`.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

Offset $= 110$; index $= 110 + 2 \times 21 + 5 = 157$. A page reads it as `mem[MEM.value / 8 + 157]`.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1666.6666666666665,&quot;tolerance&quot;:5.0}" markdown="1">

**Practice B (with a hint).** A derivation takes 30 s. Afterwards a symbolic Jacobian costs 2 ms; without it, a forward-difference Jacobian costs 20 ms. After how many Jacobians has the derivation paid for itself?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$30 = (0.020 - 0.002)N$, so $N = 30 / 0.018 \approx 1667$ Jacobians: a few hundred Newton frames. A book's slider passes that in minutes, and every reader after the first pays nothing if the derivation happens at build time.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

Write the total time of each route as a function of the number of Jacobians $N$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

Set $30 + 0.002N = 0.020N$ and solve for $N$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1962.0,&quot;tolerance&quot;:5.0}" markdown="1">

**Practice C (on your own).** A 1200 kg car with its centre of gravity 0.5 m high and a 1.5 m track corners steadily at 0.5 g. Take $g = 9.81$ m/s². Enter the total lateral load transfer, in newtons.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\Delta F_z = m a_y h / t = 1200 \times 0.5 \times 9.81 \times 0.5 / 1.5 = 1962$ N, about 981 N per wheel with equal axle shares: a sixth of the car's weight moved from the inside to the outside.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s08 §1&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s08 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s08 §3&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s08 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s08 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s08 §6&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s08 §7&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** What does common-subexpression elimination change about the residual map $\Phi(q, g, t)$?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q0" value="0"><span>It reorders the rows so the Jacobian is sparser</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q0" value="1"><span>It approximates the map by dropping small terms</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q0" value="2"><span>Only its representation: the same map, with repeated work done once</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Sparsity is a property of which unknowns each row mentions, fixed by the derivation. CSE does not move rows; it shares work between them.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Nothing is dropped. CSE is exact algebra on the expression tree; a value can differ only in the last bits, because the operations happen in a different order.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

CSE names each repeated subexpression once and reuses it. The polynomial is unchanged; the program that evaluates it is a straight line with fewer operations.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The book's corner kernel is compiled once. Which change needs a new kernel?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q1" value="0"><span>Changing the tie-rod length</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q1" value="1"><span>Adding a toe link as a new joint</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q1" value="2"><span>Moving the upper inner pivot 5 mm inboard</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The tie-rod length lives in the `num` block with the other lengths, gaps and compliances, so a page can change it without rebuilding anything.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A new joint is new rows and new symbols, so a new derivation. The topology is fixed at build time; a new joint or body is a re-emit.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A pivot's coordinates are geometry numbers in the `g` block, written at run time by `pack()`. Every number is free; only the topology is fixed.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The Rust kernel and the Python engine disagree on one residual row. What is the right response?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q2" value="0"><span>Re-emit: the artefact is stale, because the emitter never re-derives</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q2" value="1"><span>Patch the row in kernel.rs to match Python</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q2" value="2"><span>Widen the conformance tolerance until the test passes</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Kernel and engine come from one derivation, so they cannot legitimately differ. A difference means the committed artefact predates the current derivation.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

`kernel.rs` is emitted, never maintained by hand. A hand patch makes a second implementation, and the next emission silently undoes it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The tolerances are set at `1e-12` for residuals because both sides evaluate the same derivation. A real disagreement is a bug, not noise.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** Why is `kernel.rs` compared byte for byte, but `kernel.wasm` only by its behaviour?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q3" value="0"><span>The wasm is base64-encoded, so its hash changes on every build</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q3" value="1"><span>Hashing a binary file is unreliable</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q3" value="2"><span>The wasm bytes depend on the rustc version and flags; the source depends only on the derivation</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

base64 is a fixed encoding: the same bytes give the same text. The bytes themselves change with the compiler.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A SHA-256 of a binary is as reliable as of text, and `SHA256SUMS` does hash it. The question is what a matching hash would prove across toolchains.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Two emissions of the source are identical by construction. The binary is a toolchain artefact: a new rustc may lay it out differently and still be right.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** A kernel declares `exact: true` and uses only $+ - \times \div$ and square roots. A Python replay performs the same operations in the same order. They agree

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q4" value="0"><span>bit for bit</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q4" value="1"><span>only after enough iterations to converge</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q4" value="2"><span>only to about 1e-12, because the platforms differ</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

IEEE 754 rounds each of these operations correctly, so the same inputs in the same order give the same double on any conforming platform.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Agreement is per operation, from the first step. Convergence is about the method, not about two implementations of it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is the rule for kernels that call `sin`, `exp` or `atan2`, whose libm may differ in the last bit. Correctly rounded operations do not.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** In a steady corner the outer wheel moves into bump and gains negative camber relative to the body. Relative to the road, its camber is

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q5" value="0"><span>the same angle, since the wheel is what moved</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q5" value="1"><span>the body-relative angle plus the roll angle, which can make it positive</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q5" value="2"><span>more negative still, since bump adds negative camber twice</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The corner model measures camber against its own fixed body. The body itself has rolled, and the wheel rolls with it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Road camber is body camber plus body roll. With soft springs and no anti-roll bar the roll can overwhelm the camber gain.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The roll tilts the outer wheel's top outboard, which is positive camber, not negative. Bump and roll pull the opposite ways.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** A full-vehicle model and the corner model agree on camber to 0.01°. What does that agreement show?

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q6" value="0"><span>That the corner model can now be retired</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q6" value="1"><span>That the car&#x27;s camber is now known to 0.01°</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e9442ba041-q6" value="2"><span>That the two models do the same mathematics, not that either matches the car</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e9442ba041-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The full model calls the corner model once per wheel. It is only as good as the corner model and the stated limits around it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Both models share the same guessed bush stiffness and tyre. An agreement can be precise and still wrong about the car.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Agreement between models is evidence about the mathematics. Only measurement is evidence about the suspension (Chapter 1 Review).

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Only its representation: the same map, with repeated work done once.** CSE names each repeated subexpression once and reuses it. The polynomial is unchanged; the program that evaluates it is a straight line with fewer operations.

**2. Adding a toe link as a new joint.** A new joint is new rows and new symbols, so a new derivation. The topology is fixed at build time; a new joint or body is a re-emit.

**3. Re-emit: the artefact is stale, because the emitter never re-derives.** Kernel and engine come from one derivation, so they cannot legitimately differ. A difference means the committed artefact predates the current derivation.

**4. The wasm bytes depend on the rustc version and flags; the source depends only on the derivation.** Two emissions of the source are identical by construction. The binary is a toolchain artefact: a new rustc may lay it out differently and still be right.

**5. bit for bit.** IEEE 754 rounds each of these operations correctly, so the same inputs in the same order give the same double on any conforming platform.

**6. the body-relative angle plus the roll angle, which can make it positive.** Road camber is body camber plus body roll. With soft springs and no anti-roll bar the roll can overwhelm the camber gain.

**7. That the two models do the same mathematics, not that either matches the car.** Agreement between models is evidence about the mathematics. Only measurement is evidence about the suspension (Chapter 1 Review).

</details>

</div>

> **Keep these:**
>
> 1. Derive once, symbolically; CSE turns the map into a straight-line program without changing it.
> 2. A kernel is topology-scoped: every number is free in one `f64` arena, a new joint is a re-emit.
> 3. Source is reproducible byte for byte; a binary is tested by behaviour against the reference.
> 4. Exact operations replay bit for bit; transcendental ones agree to a stated tolerance.
> 5. The derivation is the wall for bigger models; evaluation is the cheap side.
> 6. Road camber is body camber plus roll: the car adds what the corner cannot see.
> 7. Agreement between models is evidence about the mathematics; only measurement is evidence about the car.

## Your connection

Pick one question you would want a full-vehicle model to answer. Which corner-model limit from Chapter 1 would its answer inherit, and what measurement would test it?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $110 + 2 \times 21 + 5 = 157$.

**Practice B.** $N = 30 / 0.018 \approx 1667$ Jacobians.

**Practice C.** $\Delta F_z = 1962$ N in total.

**Mixed practice.** Monte Carlo with an equilibrium solve per sample; least squares then the SVD; a time-step convergence study; the generated kernel with a replay check.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 Common subexpressions and code generation**

- [otkd, generated kernels: SymPy, Rust and WebAssembly (docs/wasm.md)](https://github.com/leonpjvaughan/Open.Textbook/blob/main/solvers/otkd/docs/wasm.md): the arithmetic circuit, `sympy.cse`, `rust_code` and the integer-literal trap (§1–2).

**§2 The arena and the exports**

- [otkd, generated kernels: SymPy, Rust and WebAssembly (docs/wasm.md)](https://github.com/leonpjvaughan/Open.Textbook/blob/main/solvers/otkd/docs/wasm.md): the `MEM` buffer, the block layout and the compiled-in solver (§3–4).

**§3 Conformance and reproducibility**

- [otkd — the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): `tests/test_wasm.py` and the conformance tolerances; `docs/wasm.md` §5–6 on the reproducible source and the bundle.

**§4 What a derivative costs**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): finite-difference and exact derivatives, their errors and their costs (ch. 8).

**§5 Four corners**

- [otkd — the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): `docs/dynamics.md` §7, the four-corner measurement, and `docs/follow-ups.md`.

**§6 Load transfer and roll**

- [Milliken and Milliken (1995), Race Car Vehicle Dynamics](https://www.sae.org/publications/books/content/r-146): lateral load transfer, roll centres and roll stiffness, and the tyre that turns camber into grip.

</details>

---

*Compiled from `notebooks/suspension/s08_kernels_and_the_car.py` — run locally with `cd notebooks && uv run marimo edit suspension/s08_kernels_and_the_car.py` for live Python scratch cells.*

**Back to the book:** [1.7 The full vehicle](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
