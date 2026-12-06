---
title: "Study notes: Elliptic, parabolic, hyperbolic"
kind: study-notes
generated_from: notebooks/methods/m06_equation_classes.py
source_hash: 08e03643e736f7f9
---

:::figure study-notes

# M06 — Elliptic, parabolic, hyperbolic

A second-order equation carries its class in three coefficients, and the class
decides what a solver must respect: an equilibrium that is settled everywhere at
once, a diffusion that forgets its start, or a wave that arrives at a finite speed.
Each class brings its own failure: a time step tied to $\Delta x^2$, a time step tied
to $\Delta x$, or an iteration count that grows with the mesh.

Book pages: *Reading the class off the equation*, *Elliptic*, *Parabolic* (and
*Why the time step is tied to the square of the mesh*), *Hyperbolic* (and *The
condition a wave equation imposes*) in `books/numerical-methods`.

> **The question.** Why does an explicit heat solver need $\Delta t \propto \Delta x^2$, an explicit wave solver only $\Delta t \propto \Delta x$, and a steady (elliptic) solve no time step at all, yet still slows down as the mesh is refined?

> **By the end you can:**
>
> - classify a second-order equation from $B^2 - 4AC$, and say what each class means physically
> - derive the explicit heat limit $r = \alpha\Delta t/\Delta x^2 \le \tfrac12$ from the von Neumann growth factor, and recognise the blow-up
> - explain why an implicit step is stable for every $r$, and what it still costs
> - measure a scheme's order with a convergence table, and say what it mixes
> - state the CFL condition $c\,\Delta t/\Delta x \le 1$ as a domain-of-dependence argument
> - predict Jacobi's iteration count on Laplace's equation from its spectral radius
>
> **Assumes:** M01 (convergence tables), M03 (linear systems), M05 (eigenvalues and spectral radius), and Taylor series.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-18efc7486d" data-nb-payload="{&quot;id&quot;:&quot;pred-18efc7486d&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m06 §2&quot;}" markdown="1">

**Predict first.** Try first: the explicit heat scheme runs at $r = 0.55$, just above the textbook limit of $\tfrac12$, from a smooth triangle on 21 nodes. After 60 steps the largest $|u|$ is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-18efc7486d" value="0"><span>over 100, as a sawtooth that keeps growing</span></label>
  <label class="nb-option"><input type="radio" name="pred-18efc7486d" value="1"><span>about 1, bounded but wobbling from node to node</span></label>
  <label class="nb-option"><input type="radio" name="pred-18efc7486d" value="2"><span>a little below the start, smoothing slightly less accurately</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The grid-scale mode has growth factor $1 - 4r \approx -1.2$ per step. It starts small in a triangle, but sixty multiplications by 1.2 are enough.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is exactly $r = 0.5$, where the sawtooth's factor is $-1$ and it never decays. Above it the factor's size exceeds one.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is what $r = 0.5$ or less does. Above the limit the error does not just get larger; one mode grows geometrically.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: over 100, as a sawtooth that keeps growing.** The grid-scale mode has growth factor $1 - 4r \approx -1.2$ per step. It starts small in a triangle, but sixty multiplications by 1.2 are enough.

</details>

</div>

## Warm-up: from earlier notebooks (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m05 §1&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m02 §1&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Power iteration on a symmetric matrix with $|\lambda_2/\lambda_1| = 0.9$. Per step, the error in the vector is multiplied by about

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q0" value="0"><span>0.81</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q0" value="1"><span>0.1</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q0" value="2"><span>0.9</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the rate of the Rayleigh-quotient *eigenvalue* estimate, which squares the vector's rate for a symmetric matrix. The vector itself gains only $0.9$ per step.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That reads the gap $1 - 0.9$ as the rate. A small gap means a rate near 1 and a slow iteration, not a fast one.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$A^k v_0 = \lambda_1^k(c_1 u_1 + \sum_{i>1} c_i (\lambda_i/\lambda_1)^k u_i)$: the slowest wrong component shrinks by $|\lambda_2/\lambda_1|$ each step.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Gradient descent with a fixed step $t$ on a quadratic whose Hessian has eigenvalues 2 and 50. Which steps converge?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q1" value="0"><span>0 &lt; t &lt; 0.02, one over the largest eigenvalue</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q1" value="1"><span>0 &lt; t &lt; 0.04, two over the largest eigenvalue</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q1" value="2"><span>0 &lt; t &lt; 1, two over the smallest eigenvalue</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$1/\lambda_{\max}$ is the step that kills the stiffest mode in one go; the window is twice as wide, because $|1 - t\lambda| < 1$ allows overshoot.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Each mode is multiplied by $1 - t\lambda_i$; all shrink only if $|1 - t\lambda_i| < 1$ for every $i$, so $t < 2/50$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The smallest eigenvalue sets the speed, not the limit. At $t = 0.5$ the stiff mode is multiplied by $1 - 25 = -24$ every step.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Bisection starts from a bracket of width 1. About how many halvings shrink it to $10^{-6}$?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q2" value="0"><span>about a million</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q2" value="1"><span>20</span></label>
  <label class="nb-option"><input type="radio" name="quiz-b55a6a8d7f-q2" value="2"><span>6, one per decimal digit</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-b55a6a8d7f-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That would be true if each step removed a fixed width. Each step removes half of what is left, so the count grows with the logarithm of the accuracy.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The width after $k$ halvings is $2^{-k}$, and $2^{20} \approx 1.05 \times 10^6$: $k = \lceil \log_2 10^6 \rceil = 20$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each halving gains one binary digit, $\log_{10} 2 \approx 0.3$ decimal digits, so a decimal digit costs about 3.3 halvings, not one.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. 0.9.** $A^k v_0 = \lambda_1^k(c_1 u_1 + \sum_{i>1} c_i (\lambda_i/\lambda_1)^k u_i)$: the slowest wrong component shrinks by $|\lambda_2/\lambda_1|$ each step.

**2. 0 < t < 0.04, two over the largest eigenvalue.** Each mode is multiplied by $1 - t\lambda_i$; all shrink only if $|1 - t\lambda_i| < 1$ for every $i$, so $t < 2/50$.

**3. 20.** The width after $k$ halvings is $2^{-k}$, and $2^{20} \approx 1.05 \times 10^6$: $k = \lceil \log_2 10^6 \rceil = 20$.

</details>

</div>

## 1. Reading the class

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given an open $\Omega \subseteq \mathbb{R}^2$ and coefficients $A, B, C : \Omega \to \mathbb{R}$, not all zero, of a linear equation $Au_{xx} + Bu_{xy} + Cu_{yy} + (\text{lower-order terms}) = 0$ for $u \in C^2(\Omega)$, find at each point its class and its characteristic slopes $m \in \mathbb{R}$, the real roots of $Am^2 - Bm + C = 0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $x,\ y$ | $\Omega \subseteq \mathbb{R}^2$ | the independent variables; $y$ is $t$ for heat and wave |
| $u$ | $C^2(\Omega)$ | the unknown |
| $A,\ B,\ C$ | $\Omega \to \mathbb{R}$ | the coefficients of $u_{xx}$, $u_{xy}$, $u_{yy}$; constants on the sliders |
| $m$ | $\mathbb{R}$ | a characteristic slope $\mathrm{d}y/\mathrm{d}x$ |
| $\Delta$ | $\Omega \to \mathbb{R}$ | the discriminant $B^2 - 4AC$ |
| $p,\ q$ | $\mathbb{R}$ | exponents of the trial $u = e^{px + qy}$ in the sympy classifier |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

On an open region $\Omega \subseteq \mathbb{R}^2$, the second-order coefficients $A, B, C : \Omega \to \mathbb{R}$ of $Au_{xx} + Bu_{xy} + Cu_{yy} + (\text{lower-order terms}) = 0$ define, at each point $(x, y)$, the quadratic $Am^2 - Bm + C = 0$ for characteristic slopes $m = \mathrm{d}y/\mathrm{d}x$. Its discriminant $\Delta(x, y) = B^2 - 4AC$ counts the real roots — two, one, or none — and assigns the equation's class at that point, independent of lower-order terms. Substituting the exponential trial $u = e^{px + qy}$ reads off $A, B, C$ automatically as the coefficients of $p^2, pq, q^2$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$x,\ y$ — space–space or space–time</summary>

Both independent variables live in $\Omega \subseteq \mathbb{R}^2$ and enter the same classification algebra, whether $(x, y)$ are two spatial coordinates (Laplace) or space and time $(x, t)$ (heat and wave).

</details>

<details class="nb-fold" markdown="1">
<summary>$A,\ B,\ C$ — pointwise functions, all on one side</summary>

In general $A, B, C$ can vary with $(x, y)$ so the class can change across $\Omega$, although the sliders fix constant values. Move every second-order term to the same side of the equals sign before reading $A, B, C$, or a sign slip in $A$ or $C$ flips the sign of $-4AC$.

</details>

<details class="nb-fold" markdown="1">
<summary>$m$ and $\Delta$ — characteristic slopes and discriminant</summary>

A characteristic slope $m = \mathrm{d}y/\mathrm{d}x$ solves $Am^2 - Bm + C = 0$ (vertical characteristics occur when $A = 0$). The sign of $\Delta = B^2 - 4AC$ counts the real slopes at $(x, y)$: positive gives two (hyperbolic), zero gives one (parabolic), and negative gives none (elliptic).

</details>

<details class="nb-fold" markdown="1">
<summary>$p,\ q$ — symbolic probe exponents</summary>

Used only inside the SymPy helper `classify`: differentiating $u = e^{px + qy}$ pulls down $p$ for each $\partial_x$ and $q$ for each $\partial_y$. Dividing out $e^{px + qy}$ leaves a polynomial whose degree-2 coefficients are $A, B, C$.

</details>

</details>

</details>

Move every term to the left of a linear second-order equation in two variables:

$$
A\,u_{xx} + B\,u_{xy} + C\,u_{yy} + (\text{lower-order terms}) = 0.
$$

A **characteristic** is a direction along which the equation does not fix the
second derivative across it, so a disturbance can travel there. Its slope
$m = \mathrm{d}y/\mathrm{d}x$ solves $A m^2 - B m + C = 0$, a quadratic, so the
number of real directions is decided by its discriminant

$$
\Delta = B^2 - 4AC: \qquad
\Delta > 0 \text{ hyperbolic (two)}, \quad
\Delta = 0 \text{ parabolic (one)}, \quad
\Delta < 0 \text{ elliptic (none)}.
$$

Physically: two directions means signals **travel** both ways at a finite speed
(waves); one means the answer **marches** forward and smooths (diffusion);
none means nothing travels, and every point feels every boundary at once
(equilibrium). Start at Laplace ($A = C = 1$, $B = 0$) and find the $B$ at which a
direction first appears.

:::figure discriminant

<!-- table:cards -->

| quantity | value |
|---|---|
| $\Delta = B^2 - 4AC$ | -4 |
| class | **elliptic** |
| real slopes $\mathrm{d}y/\mathrm{d}x$ | none |

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="y against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-1.12</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.56</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.56</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.12</text><polyline points="306.0,138.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">y</text></svg>
</div>

**Let the computer read the coefficients.** Substitute $u = e^{px + qy}$: each second derivative returns a factor $p^2$, $pq$ or $q^2$, so $A$, $B$, $C$ are the coefficients of those monomials, and lower-order terms land at lower degree and are ignored. The sympy helper above does exactly that.

<!-- table:cards -->

| equation $= 0$ | $\Delta$ | class |
|---|---|---|
| Laplace: $u_{xx} + u_{yy}$ | $-4$ | elliptic |
| Heat: $u_{xx} - u_t$ | $0$ | parabolic |
| Wave: $u_{tt} - u_{xx}$ | $4$ | hyperbolic |
| Cross: $u_{xx} + 4u_{xy} + 3u_{yy}$ | $4$ | hyperbolic |
| Mixed: $u_{yy} - x\,u_{xx}$ | $4 x$ | depends on position |

The last row has $\Delta = 4x$: hyperbolic for $x > 0$, parabolic on $x = 0$, elliptic for $x < 0$. The class is a property of a point, not of an equation.

> **Watch out.** Reading the coefficients before moving every term to one side.
>
> Laplace written as $u_{xx} = -u_{yy}$ and read off naively gives $C = -1$, $\Delta = +4$: a steady equation classed as a wave. With everything on the left, $u_{xx} + u_{yy} = 0$, $C = +1$ and $\Delta = -4$.
>
> **Check:** the classes of Laplace, heat and wave are $-4$, $0$, $+4$ (unit coefficients); any other sign for those three is a bookkeeping slip.

<details class="nb-breaks" markdown="1">
<summary>When the discriminant test breaks</summary>

- **Assumes:** a linear second-order equation in two variables, read at one point
- **When it fails:** with variable coefficients the class can change across the region ($u_{yy} - x\,u_{xx}$ has $\Delta = 4x$); with three or more variables a single discriminant no longer exists
- **Check:** evaluate $B^2 - 4AC$ over the whole region, or the signs of the coefficient matrix's eigenvalues in more variables

</details>

## 2. Parabolic: the explicit heat scheme and its limit

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a diffusivity $\alpha > 0$, a start $u_0 : [0, 1] \to \mathbb{R}$ with $u_0(0) = u_0(1) = 0$ and a horizon $T > 0$, find $u : [0, 1] \times [0, T] \to \mathbb{R}$ with $u_t = \alpha u_{xx}$, $u(x, 0) = u_0(x)$ and $u(0, t) = u(1, t) = 0$, approximated by FTCS on a grid; and find the mesh ratios $r$ for which the grid values stay bounded as $n \to \infty$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $u$ | $[0, 1] \times [0, T] \to \mathbb{R}$ | the temperature, the unknown; dimensionless here |
| $\alpha$ | $\mathbb{R}_{>0}$ | diffusivity, m$^2$/s; $\alpha = 1$ here |
| $u_0$ | $[0, 1] \to \mathbb{R}$ | the start: the triangle $1 - \lvert 2x - 1 \rvert$ |
| $\Delta x,\ \Delta t$ | $\mathbb{R}_{>0}$ | mesh spacing $1/N$ with $N = 20$ (21 nodes), and time step |
| $x_i,\ t_n$ | $[0, 1],\ [0, T]$ | nodes $x_i = i\Delta x$, $i = 0, \dots, N$; times $t_n = n\Delta t$, $n \in \mathbb{N}$ |
| $u_i^n$ | $\mathbb{R}$ | the scheme's value at $(x_i, t_n)$, held at zero for $i = 0, N$ |
| $r$ | $\mathbb{R}_{>0}$ | the mesh ratio $\alpha\Delta t/\Delta x^2$, set by the slider |
| $\theta$ | $[0, \pi]$ | phase per cell of a Fourier mode $u_i^n = g^n e^{\mathrm{i}\theta i}$ |
| $g$ | $[0, \pi] \to \mathbb{R}$ | the growth factor per step of the mode with phase $\theta$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given diffusivity $\alpha > 0$ ($\text{m}^2/\text{s}$) and initial profile $u_0$ on $[0, 1]$ with zero endpoints, the continuous problem seeks the temperature $u(x, t)$ solving $u_t = \alpha u_{xx}$ up to $t = T$. Discretising $[0, 1] \times [0, T]$ onto nodes $x_i = i\Delta x$ and times $t_n = n\Delta t$ produces grid values $u_i^n$ updated explicitly by FTCS, where $\alpha$, $\Delta x$ and $\Delta t$ enter only through the dimensionless mesh ratio $r = \alpha\Delta t/\Delta x^2$. Testing a single Fourier mode of cell phase $\theta \in [0, \pi]$ gives its per-step growth factor $g(\theta)$, which decides whether $u_i^n$ remains bounded as $n$ grows.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$u_i^n$ — superscript is time level, not a power</summary>

The subscript $i \in \{0, \dots, N\}$ indexes space $x_i = i\Delta x$ and the superscript $n \in \mathbb{N}$ indexes time $t_n = n\Delta t$ (not an exponent). The endpoints $u_0^n = u_N^n = 0$ stay fixed, so only the $N - 1$ interior values are updated.

</details>

<details class="nb-fold" markdown="1">
<summary>$r = \alpha\Delta t/\Delta x^2$ — dimensionless mesh ratio</summary>

With $\alpha$ in $\text{m}^2/\text{s}$, $\Delta t$ in $\text{s}$ and $\Delta x$ in $\text{m}$, the units cancel so $r$ is dimensionless. Because $\Delta x$ is squared in the denominator, holding $r$ fixed ties $\Delta t$ quadratically to $\Delta x$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta$ — phase per grid cell</summary>

A discrete spatial wave $e^{\mathrm{i}\theta i}$ advances in phase by $\theta$ radians from node $i$ to node $i + 1$. The interval $[0, \pi]$ covers every grid-resolvable wavelength by symmetry, from a flat mode ($\theta = 0$) to the shortest node-to-node alternating mode ($\theta = \pi$, where $e^{\mathrm{i}\pi i} = (-1)^i$).

</details>

<details class="nb-fold" markdown="1">
<summary>$g(\theta)$ — per-step amplification factor</summary>

Substituting $u_i^n = g^n e^{\mathrm{i}\theta i}$ into the linear update multiplies each mode by $g(\theta)$ per step, so after $n$ steps its amplitude scales by $\lvert g(\theta)\rvert^n$. A negative $g(\theta)$ flips the mode's sign every step, while $\lvert g(\theta)\rvert > 1$ drives geometric growth.

</details>

<details class="nb-fold" markdown="1">
<summary>$u_0$ — the triangle initial profile</summary>

$u_0(x) = 1 - \lvert 2x - 1\rvert$ rises linearly from $0$ at $x = 0$ to $1$ at $x = 0.5$ and returns to $0$ at $x = 1$. Its corner at the midpoint gives it a non-zero (though small) component in every high-$\theta$ Fourier mode.

</details>

</details>

</details>

Take $u_t = \alpha u_{xx}$ on $[0, 1]$ with $u = 0$ at both ends. Forward in time,
centred in space (FTCS):

$$
\frac{u_i^{n+1} - u_i^n}{\Delta t} = \alpha\,\frac{u_{i+1}^n - 2u_i^n + u_{i-1}^n}{\Delta x^2}
\quad\Longrightarrow\quad
u_i^{n+1} = u_i^n + r\,(u_{i+1}^n - 2u_i^n + u_{i-1}^n),
\qquad r = \frac{\alpha\,\Delta t}{\Delta x^2}.
$$

The scheme sees $\Delta t$ and $\Delta x$ only through $r$. **Von Neumann:** try
one Fourier mode, $u_i^n = g^n e^{\mathrm{i}\theta i}$, with $\theta$ the phase
per cell. The bracket becomes $e^{\mathrm{i}\theta} - 2 + e^{-\mathrm{i}\theta} =
-4\sin^2(\theta/2)$, so

$$
g(\theta) = 1 - 4r\sin^2(\theta/2).
$$

Stability needs $|g| \le 1$ for every $\theta$. Smooth modes ($\theta \to 0$) have
$g \to 1$ and are safe. The grid-scale sawtooth ($\theta = \pi$, signs alternating
node to node) has $g = 1 - 4r$, and $1 - 4r \ge -1$ gives $r \le \tfrac12$. With
$\Delta x = 0.05$ and $\alpha = 1$ that is $\Delta t \le 0.00125$.
Halve $\Delta x$ and the step quarters: four times the steps, each over twice the
nodes, so eight times the work to reach the same time.

The start is a triangle on 21 nodes. Physically it should only smooth and decay:
a diffusing answer never exceeds its initial maximum.

:::figure nb-m06-pde

### What the explicit scheme does

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-18efc7486d" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="u against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.25</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-159</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-78.9</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">1.27</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">81.4</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">162</text><polyline points="74.0,138.8 97.2,138.8 120.4,138.7 143.6,138.6 166.8,138.6 190.0,138.5 213.2,138.4 236.4,138.4 259.6,138.3 282.8,138.2 306.0,138.2 329.2,138.2 352.4,138.3 375.6,138.4 398.8,138.4 422.0,138.5 445.2,138.6 468.4,138.6 491.6,138.7 514.8,138.8 538.0,138.8" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">start</text><polyline points="74.0,138.8 97.2,153.2 120.4,110.3 143.6,180.6 166.8,84.3 190.0,204.2 213.2,63.4 236.4,221.6 259.6,49.9 282.8,230.9 306.0,45.1 329.2,230.9 352.4,49.9 375.6,221.6 398.8,63.4 422.0,204.2 445.2,84.3 468.4,180.6 491.6,110.3 514.8,153.2 538.0,138.8" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="152" y1="16" x2="174" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="180" y="20" font-size="13" class="text-ink">after 60 steps</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">u</text></svg>
</div>

At $r = 0.55$: $g(\pi) = 1 - 4r = -1.20$; after 60 steps $\max|u| = 144$. The growth curves below, at three values of $r$, are straight lines on a log axis once the sawtooth dominates: geometric growth.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="max |u| against step"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">30</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">60</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">90</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">120</text><line x1="74" y1="234.1" x2="538" y2="234.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="238.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="185.9" x2="538" y2="185.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="189.9" text-anchor="end" font-size="13" class="text-ink">10³</text><line x1="74" y1="137.7" x2="538" y2="137.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="141.7" text-anchor="end" font-size="13" class="text-ink">10⁷</text><line x1="74" y1="89.5" x2="538" y2="89.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="93.5" text-anchor="end" font-size="13" class="text-ink">10¹¹</text><line x1="74" y1="41.3" x2="538" y2="41.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="45.3" text-anchor="end" font-size="13" class="text-ink">10¹⁵</text><polyline points="74.0,222.0 77.9,222.6 81.7,222.6 85.6,222.9 89.5,222.9 93.3,223.1 97.2,223.1 101.1,223.3 104.9,223.3 108.8,223.5 112.7,223.5 116.5,223.7 120.4,223.7 124.3,223.8 128.1,223.8 132.0,224.0 135.9,224.0 139.7,224.1 143.6,224.1 147.5,224.3 151.3,224.3 155.2,224.4 159.1,224.4 162.9,224.6 166.8,224.6 170.7,224.7 174.5,224.7 178.4,224.9 182.3,224.9 186.1,225.0 190.0,225.0 193.9,225.1 197.7,225.1 201.6,225.3 205.5,225.3 209.3,225.4 213.2,225.4 217.1,225.5 220.9,225.5 224.8,225.7 228.7,225.7 232.5,225.8 236.4,225.8 240.3,225.9 244.1,225.9 248.0,226.1 251.9,226.1 255.7,226.2 259.6,226.2 263.5,226.3 267.3,226.3 271.2,226.4 275.1,226.4 278.9,226.6 282.8,226.6 286.7,226.7 290.5,226.7 294.4,226.8 298.3,226.8 302.1,227.0 306.0,227.0 309.9,227.1 313.7,227.1 317.6,227.2 321.5,227.2 325.3,227.4 329.2,227.4 333.1,227.5 336.9,227.5 340.8,227.6 344.7,227.6 348.5,227.7 352.4,227.7 356.3,227.9 360.1,227.9 364.0,228.0 367.9,228.0 371.7,228.1 375.6,228.1 379.5,228.3 383.3,228.3 387.2,228.4 391.1,228.4 394.9,228.5 398.8,228.5 402.7,228.7 406.5,228.7 410.4,228.8 414.3,228.8 418.1,228.9 422.0,228.9 425.9,229.0 429.7,229.0 433.6,229.2 437.5,229.2 441.3,229.3 445.2,229.3 449.1,229.4 452.9,229.4 456.8,229.6 460.7,229.6 464.5,229.7 468.4,229.7 472.3,229.8 476.1,229.8 480.0,229.9 483.9,229.9 487.7,230.1 491.6,230.1 495.5,230.2 499.3,230.2 503.2,230.3 507.1,230.3 510.9,230.5 514.8,230.5 518.7,230.6 522.5,230.6 526.4,230.7 530.3,230.7 534.1,230.9 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">r = 0.5</text><polyline points="74.0,222.0 77.9,222.6 81.7,222.6 85.6,222.9 89.5,222.9 93.3,223.1 97.2,223.1 101.1,223.3 104.9,223.2 108.8,223.4 112.7,223.4 116.5,223.5 120.4,223.4 124.3,223.6 128.1,223.5 132.0,223.6 135.9,223.5 139.7,223.5 143.6,223.4 147.5,223.4 151.3,223.2 155.2,223.1 159.1,222.9 162.9,222.7 166.8,222.4 170.7,222.2 174.5,221.8 178.4,221.5 182.3,221.0 186.1,220.7 190.0,220.1 193.9,219.7 197.7,219.0 201.6,218.5 205.5,217.7 209.3,217.1 213.2,216.4 217.1,215.7 220.9,214.9 224.8,214.2 228.7,213.3 232.5,212.6 236.4,211.7 240.3,210.9 244.1,210.0 248.0,209.3 251.9,208.3 255.7,207.5 259.6,206.6 263.5,205.8 267.3,204.9 271.2,204.1 275.1,203.1 278.9,202.3 282.8,201.3 286.7,200.5 290.5,199.6 294.4,198.7 298.3,197.8 302.1,196.9 306.0,196.0 309.9,195.1 313.7,194.2 317.6,193.4 321.5,192.4 325.3,191.6 329.2,190.7 333.1,189.8 336.9,188.9 340.8,188.0 344.7,187.1 348.5,186.2 352.4,185.3 356.3,184.4 360.1,183.5 364.0,182.6 367.9,181.7 371.7,180.8 375.6,179.9 379.5,179.0 383.3,178.2 387.2,177.3 391.1,176.4 394.9,175.5 398.8,174.6 402.7,173.7 406.5,172.8 410.4,171.9 414.3,171.0 418.1,170.1 422.0,169.2 425.9,168.3 429.7,167.4 433.6,166.5 437.5,165.6 441.3,164.7 445.2,163.8 449.1,163.0 452.9,162.1 456.8,161.2 460.7,160.3 464.5,159.4 468.4,158.5 472.3,157.6 476.1,156.7 480.0,155.8 483.9,154.9 487.7,154.0 491.6,153.1 495.5,152.2 499.3,151.3 503.2,150.4 507.1,149.5 510.9,148.6 514.8,147.7 518.7,146.9 522.5,146.0 526.4,145.1 530.3,144.2 534.1,143.3 538.0,142.4" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">r = 0.55</text><polyline points="74.0,222.0 77.9,222.6 81.7,222.6 85.6,222.8 89.5,222.8 93.3,223.0 97.2,222.9 101.1,223.0 104.9,222.8 108.8,222.8 112.7,222.5 116.5,222.3 120.4,221.8 124.3,221.4 128.1,220.6 132.0,219.9 135.9,218.9 139.7,218.0 143.6,216.6 147.5,215.5 151.3,214.0 155.2,212.7 159.1,211.1 162.9,209.6 166.8,207.9 170.7,206.5 174.5,204.7 178.4,203.2 182.3,201.5 186.1,199.9 190.0,198.2 193.9,196.5 197.7,194.8 201.6,193.2 205.5,191.5 209.3,189.8 213.2,188.1 217.1,186.4 220.9,184.7 224.8,183.0 228.7,181.4 232.5,179.7 236.4,178.0 240.3,176.3 244.1,174.6 248.0,172.9 251.9,171.2 255.7,169.5 259.6,167.8 263.5,166.1 267.3,164.4 271.2,162.7 275.1,161.0 278.9,159.3 282.8,157.6 286.7,155.9 290.5,154.2 294.4,152.5 298.3,150.8 302.1,149.1 306.0,147.4 309.9,145.7 313.7,144.0 317.6,142.3 321.5,140.6 325.3,138.9 329.2,137.2 333.1,135.5 336.9,133.8 340.8,132.1 344.7,130.4 348.5,128.7 352.4,127.0 356.3,125.3 360.1,123.6 364.0,121.8 367.9,120.1 371.7,118.4 375.6,116.7 379.5,115.0 383.3,113.3 387.2,111.6 391.1,109.9 394.9,108.2 398.8,106.5 402.7,104.8 406.5,103.1 410.4,101.4 414.3,99.7 418.1,98.0 422.0,96.3 425.9,94.6 429.7,92.9 433.6,91.2 437.5,89.5 441.3,87.8 445.2,86.1 449.1,84.4 452.9,82.6 456.8,80.9 460.7,79.2 464.5,77.5 468.4,75.8 472.3,74.1 476.1,72.4 480.0,70.7 483.9,69.0 487.7,67.3 491.6,65.6 495.5,63.9 499.3,62.2 503.2,60.5 507.1,58.8 510.9,57.1 514.8,55.4 518.7,53.7 522.5,52.0 526.4,50.3 530.3,48.6 534.1,46.8 538.0,45.1" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="270" y1="16" x2="292" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="298" y="20" font-size="13" class="text-ink">r = 0.6</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">max |u|</text></svg>
</div>

At $r = 0.55$ step 60 reaches 144. The triangle's sawtooth component is only about 0.005 at the start (the kink is the only non-smooth part), which is why the growth takes a few dozen steps to show. Run it longer and even $r = 0.51$ blows up: 17 after 300 steps.

</details>

</div>

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/heat.rs:100-113</summary>

The browser kernel's step is the same line: `next = u + r(u[i-1] - 2u[i] + u[i+1])`, ends held at zero. It reports `Unstable` once max|u| passes $10^6$.

```rust
    let mut field = [0.0f64; CAP];
    let norm = {
        let state = a.state_mut();
        let (u, rest) = state.split_at_mut(CAP);
        let next = &mut rest[..CAP];
        for index in 1..cells - 1 {
            next[index] = u[index] + r * (u[index - 1] - 2.0 * u[index] + u[index + 1]);
        }
        next[0] = 0.0;
        next[cells - 1] = 0.0;
        u[..cells].copy_from_slice(&next[..cells]);
        field[..cells].copy_from_slice(&next[..cells]);
        grid::max_abs(&next[..cells])
    };
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When the explicit limit r ≤ 1/2 breaks</summary>

- **Assumes:** constant $\alpha$ on a uniform mesh, so one $r$ describes every node
- **When it fails:** a variable $\alpha$ or a stretched mesh has a local $r$; the largest one decides, and a single hot spot over the limit grows a sawtooth there
- **Check:** compute $\max_i \alpha_i\,\Delta t/\Delta x_i^2$, and watch $\max|u|$: a diffusing answer never exceeds its initial maximum

</details>

## 3. Parabolic: an implicit step

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given §2's heat problem and grid and any mesh ratio $r > 0$, find $u^{n+1} \in \mathbb{R}^{N-1}$ with $(I - rL)\,u^{n+1} = u^n$ (backward Euler), and decide for which $r$ the step is stable and how accurate it is.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $u$ | $[0, 1] \times [0, T] \to \mathbb{R}$ | the solution of $u_t = \alpha u_{xx}$, $u = 0$ at $x = 0, 1$; $\alpha = 1$ |
| $N$ | $\mathbb{N}$ | cells, $N = 20$, so $\Delta x = 1/N$ |
| $u^n$ | $\mathbb{R}^{N-1}$ | interior values $(u_1^n, \dots, u_{N-1}^n)$ at $t_n = n\Delta t$ |
| $L$ | $\mathbb{R}^{(N-1) \times (N-1)}$ | the second difference: tridiagonal, $-2$ on the diagonal, $1$ beside it |
| $r$ | $\mathbb{R}_{>0}$ | $\alpha\Delta t/\Delta x^2$, set by the slider up to 10 |
| $\theta$ | $[0, \pi]$ | phase per cell of a Fourier mode |
| $g_{\text{BE}},\ g_{\text{CN}}$ | $[0, \pi] \to \mathbb{R}$ | growth factors per step of backward Euler and Crank–Nicolson |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

On §2's grid of $N$ cells ($\Delta x = 1/N$) and dimensionless mesh ratio $r = \alpha\Delta t/\Delta x^2$, stacking the $N - 1$ interior unknowns into a vector $u^n \in \mathbb{R}^{N-1}$ expresses the spatial second difference as the tridiagonal matrix $L$. Backward Euler evaluates that difference at the new time level, replacing the explicit update with the linear system $(I - rL)\,u^{n+1} = u^n$ at every step. Substituting a Fourier mode of cell phase $\theta \in [0, \pi]$ defines the per-step growth factors $g_{\text{BE}}(\theta)$ and $g_{\text{CN}}(\theta)$ that govern stability and damping across all $r > 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$u^n$ — interior-node vector in $\mathbb{R}^{N-1}$</summary>

Because $u_0^n = u_N^n = 0$ are fixed by the boundary conditions, they are omitted from $u^n = (u_1^n, \dots, u_{N-1}^n)^{\mathsf T}$. As in §2, the superscript $n$ marks time level $t_n = n\Delta t$, not a power.

</details>

<details class="nb-fold" markdown="1">
<summary>$L$ — discrete second-difference matrix</summary>

$L \in \mathbb{R}^{(N-1) \times (N-1)}$ has $-2$ on the main diagonal and $1$ on the two adjacent diagonals, so $(Lu)_i = u_{i-1} - 2u_i + u_{i+1}$ with $u_0 = u_N = 0$ built in. The system matrix $I - rL$ is symmetric and tridiagonal, so solving $(I - rL)\,u^{n+1} = u^n$ takes $O(N)$ operations per step.

</details>

<details class="nb-fold" markdown="1">
<summary>$g<em>{\text{BE}}$ vs $g</em>{\text{CN}}$ — two implicit schemes</summary>

Both are per-step Fourier amplification factors over $\theta \in [0, \pi]$, analogous to $g(\theta)$ in §2. Backward Euler evaluates the space difference solely at $t_{n+1}$, while Crank–Nicolson averages the levels $t_n$ and $t_{n+1}$ equally.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$ — slider range past the explicit limit</summary>

$r = \alpha\Delta t/\Delta x^2$ is the same dimensionless ratio as in §2, with the slider extended up to $r = 10$ to probe implicit behaviour far beyond FTCS's stability boundary.

</details>

</details>

</details>

Evaluate the space difference at the **new** time level instead (backward Euler):

$$
u_i^{n+1} - r\,(u_{i+1}^{n+1} - 2u_i^{n+1} + u_{i-1}^{n+1}) = u_i^n .
$$

Each step is now a tridiagonal linear system, $(I - rL)\,u^{n+1} = u^n$ (M03): $O(N)$
operations by elimination, so not much dearer than an explicit step. Crank–Nicolson
averages the explicit and implicit differences and is second order in time. Before
substituting a Fourier mode, predict what the implicit step does past the explicit
limit.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-1afe94e6a4" data-nb-payload="{&quot;id&quot;:&quot;pred-1afe94e6a4&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m06 §3&quot;}" markdown="1">

**Predict first.** Backward Euler at $r = 5$, ten times the explicit limit, on the same triangle. After 20 steps the profile is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-1afe94e6a4" value="0"><span>bounded but oscillating from node to node</span></label>
  <label class="nb-option"><input type="radio" name="pred-1afe94e6a4" value="1"><span>a growing sawtooth, just more slowly than the explicit one</span></label>
  <label class="nb-option"><input type="radio" name="pred-1afe94e6a4" value="2"><span>smooth and decaying</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is Crank–Nicolson at large $r$: $g_{\text{CN}}(\pi) = -9/11$, so a sawtooth decays slowly while flipping sign. Backward Euler's factor is positive.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$g_{\text{BE}}$ lies in $(0, 1]$ for every mode, so nothing can grow, and since $g > 0$ nothing flips sign from step to step either.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Every mode is damped, the sawtooth most of all ($g(\pi) = 1/21$). The profile smooths at once and decays: stable, though not necessarily accurate.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: smooth and decaying.** Every mode is damped, the sawtooth most of all ($g(\pi) = 1/21$). The profile smooths at once and decays: stable, though not necessarily accurate.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-1afe94e6a4" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="u against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.25</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.06</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.22</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.5</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.78</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.06</text><polyline points="74.0,230.9 97.2,212.3 120.4,193.7 143.6,175.1 166.8,156.6 190.0,138.0 213.2,119.4 236.4,100.9 259.6,82.3 282.8,63.7 306.0,45.1 329.2,63.7 352.4,82.3 375.6,100.9 398.8,119.4 422.0,138.0 445.2,156.6 468.4,175.1 491.6,193.7 514.8,212.3 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">0 steps</text><polyline points="74.0,230.9 97.2,217.8 120.4,205.1 143.6,193.0 166.8,181.6 190.0,171.5 213.2,162.7 236.4,155.6 259.6,150.3 282.8,147.1 306.0,146.0 329.2,147.1 352.4,150.3 375.6,155.6 398.8,162.7 422.0,171.5 445.2,181.6 468.4,193.0 491.6,205.1 514.8,217.8 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">5 steps</text><polyline points="74.0,230.9 97.2,228.5 120.4,226.3 143.6,224.1 166.8,222.2 190.0,220.4 213.2,218.9 236.4,217.7 259.6,216.8 282.8,216.2 306.0,216.1 329.2,216.2 352.4,216.8 375.6,217.7 398.8,218.9 422.0,220.4 445.2,222.2 468.4,224.1 491.6,226.3 514.8,228.5 538.0,230.9" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="262" y1="16" x2="284" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="290" y="20" font-size="13" class="text-ink">20 steps</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">u</text></svg>
</div>

The same Fourier substitution as in §2 gives

$$
g_{\text{BE}}(\theta) = \frac{1}{1 + 4r\sin^2(\theta/2)} \in (0, 1]
\quad\text{for every } r > 0,
\qquad
g_{\text{CN}}(\theta) = \frac{1 - 2r\sin^2(\theta/2)}{1 + 2r\sin^2(\theta/2)}.
$$

Both satisfy $|g| \le 1$ for every $r$: **unconditionally stable**. Backward
Euler's factor is also positive, so nothing flips sign. Move $r$ and watch where
each factor sits in the band $|g| \le 1$.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="growth factor g against θ (phase per cell)"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.785</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.57</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.36</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3.14</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-7.48</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-5.24</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">-3</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">-0.76</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.48</text><polyline points="74.0,45.1 77.9,45.2 81.7,45.3 85.6,45.4 89.5,45.7 93.3,45.9 97.2,46.3 101.1,46.7 104.9,47.2 108.8,47.7 112.7,48.3 116.5,49.0 120.4,49.7 124.3,50.5 128.1,51.3 132.0,52.2 135.9,53.2 139.7,54.2 143.6,55.3 147.5,56.4 151.3,57.6 155.2,58.8 159.1,60.1 162.9,61.5 166.8,62.9 170.7,64.3 174.5,65.8 178.4,67.4 182.3,69.0 186.1,70.6 190.0,72.3 193.9,74.1 197.7,75.9 201.6,77.7 205.5,79.6 209.3,81.5 213.2,83.4 217.1,85.4 220.9,87.4 224.8,89.5 228.7,91.6 232.5,93.7 236.4,95.8 240.3,98.0 244.1,100.2 248.0,102.5 251.9,104.7 255.7,107.0 259.6,109.3 263.5,111.6 267.3,114.0 271.2,116.3 275.1,118.7 278.9,121.1 282.8,123.5 286.7,125.9 290.5,128.3 294.4,130.7 298.3,133.1 302.1,135.6 306.0,138.0 309.9,140.4 313.7,142.9 317.6,145.3 321.5,147.7 325.3,150.1 329.2,152.5 333.1,154.9 336.9,157.3 340.8,159.7 344.7,162.0 348.5,164.4 352.4,166.7 356.3,169.0 360.1,171.3 364.0,173.5 367.9,175.8 371.7,178.0 375.6,180.2 379.5,182.3 383.3,184.4 387.2,186.5 391.1,188.6 394.9,190.6 398.8,192.6 402.7,194.5 406.5,196.4 410.4,198.3 414.3,200.1 418.1,201.9 422.0,203.7 425.9,205.4 429.7,207.0 433.6,208.6 437.5,210.2 441.3,211.7 445.2,213.1 449.1,214.5 452.9,215.9 456.8,217.2 460.7,218.4 464.5,219.6 468.4,220.7 472.3,221.8 476.1,222.8 480.0,223.8 483.9,224.7 487.7,225.5 491.6,226.3 495.5,227.0 499.3,227.7 503.2,228.3 507.1,228.8 510.9,229.3 514.8,229.7 518.7,230.1 522.5,230.3 526.4,230.6 530.3,230.7 534.1,230.8 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">explicit (FTCS)</text><polyline points="74.0,45.1 77.9,45.2 81.7,45.3 85.6,45.4 89.5,45.6 93.3,45.9 97.2,46.2 101.1,46.6 104.9,47.0 108.8,47.5 112.7,47.9 116.5,48.4 120.4,48.9 124.3,49.5 128.1,50.0 132.0,50.6 135.9,51.1 139.7,51.7 143.6,52.2 147.5,52.7 151.3,53.2 155.2,53.8 159.1,54.2 162.9,54.7 166.8,55.2 170.7,55.6 174.5,56.1 178.4,56.5 182.3,56.9 186.1,57.3 190.0,57.7 193.9,58.0 197.7,58.4 201.6,58.7 205.5,59.0 209.3,59.3 213.2,59.6 217.1,59.9 220.9,60.1 224.8,60.4 228.7,60.6 232.5,60.8 236.4,61.1 240.3,61.3 244.1,61.5 248.0,61.7 251.9,61.8 255.7,62.0 259.6,62.2 263.5,62.3 267.3,62.5 271.2,62.6 275.1,62.8 278.9,62.9 282.8,63.1 286.7,63.2 290.5,63.3 294.4,63.4 298.3,63.5 302.1,63.6 306.0,63.7 309.9,63.8 313.7,63.9 317.6,64.0 321.5,64.1 325.3,64.2 329.2,64.2 333.1,64.3 336.9,64.4 340.8,64.4 344.7,64.5 348.5,64.6 352.4,64.6 356.3,64.7 360.1,64.7 364.0,64.8 367.9,64.9 371.7,64.9 375.6,65.0 379.5,65.0 383.3,65.0 387.2,65.1 391.1,65.1 394.9,65.2 398.8,65.2 402.7,65.2 406.5,65.3 410.4,65.3 414.3,65.3 418.1,65.4 422.0,65.4 425.9,65.4 429.7,65.4 433.6,65.5 437.5,65.5 441.3,65.5 445.2,65.5 449.1,65.6 452.9,65.6 456.8,65.6 460.7,65.6 464.5,65.6 468.4,65.6 472.3,65.7 476.1,65.7 480.0,65.7 483.9,65.7 487.7,65.7 491.6,65.7 495.5,65.7 499.3,65.7 503.2,65.7 507.1,65.8 510.9,65.8 514.8,65.8 518.7,65.8 522.5,65.8 526.4,65.8 530.3,65.8 534.1,65.8 538.0,65.8" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="232" y1="16" x2="254" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="260" y="20" font-size="13" class="text-ink">backward Euler</text><polyline points="74.0,45.1 77.9,45.2 81.7,45.3 85.6,45.4 89.5,45.6 93.3,45.9 97.2,46.3 101.1,46.6 104.9,47.1 108.8,47.6 112.7,48.1 116.5,48.7 120.4,49.3 124.3,49.9 128.1,50.6 132.0,51.3 135.9,52.0 139.7,52.7 143.6,53.5 147.5,54.2 151.3,55.0 155.2,55.7 159.1,56.5 162.9,57.2 166.8,58.0 170.7,58.7 174.5,59.5 178.4,60.2 182.3,60.9 186.1,61.6 190.0,62.3 193.9,63.0 197.7,63.6 201.6,64.3 205.5,64.9 209.3,65.5 213.2,66.1 217.1,66.7 220.9,67.3 224.8,67.8 228.7,68.4 232.5,68.9 236.4,69.4 240.3,69.9 244.1,70.3 248.0,70.8 251.9,71.2 255.7,71.7 259.6,72.1 263.5,72.5 267.3,72.9 271.2,73.2 275.1,73.6 278.9,74.0 282.8,74.3 286.7,74.6 290.5,74.9 294.4,75.2 298.3,75.5 302.1,75.8 306.0,76.1 309.9,76.4 313.7,76.6 317.6,76.9 321.5,77.1 325.3,77.3 329.2,77.6 333.1,77.8 336.9,78.0 340.8,78.2 344.7,78.4 348.5,78.6 352.4,78.7 356.3,78.9 360.1,79.1 364.0,79.2 367.9,79.4 371.7,79.5 375.6,79.7 379.5,79.8 383.3,80.0 387.2,80.1 391.1,80.2 394.9,80.3 398.8,80.5 402.7,80.6 406.5,80.7 410.4,80.8 414.3,80.9 418.1,81.0 422.0,81.1 425.9,81.1 429.7,81.2 433.6,81.3 437.5,81.4 441.3,81.4 445.2,81.5 449.1,81.6 452.9,81.6 456.8,81.7 460.7,81.8 464.5,81.8 468.4,81.9 472.3,81.9 476.1,82.0 480.0,82.0 483.9,82.0 487.7,82.1 491.6,82.1 495.5,82.1 499.3,82.2 503.2,82.2 507.1,82.2 510.9,82.2 514.8,82.2 518.7,82.3 522.5,82.3 526.4,82.3 530.3,82.3 534.1,82.3 538.0,82.3" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="382" y1="16" x2="404" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="410" y="20" font-size="13" class="text-ink">Crank–Nicolson</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">θ (phase per cell)</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">growth factor g</text></svg>
</div>

**Stable is not accurate.** Start from $\sin\pi x$ (exact solution $e^{-\pi^2 t}\sin\pi x$) and reach $t = 0.05$ on the same 21-node grid with backward Euler. Every run is stable; the error grows with the step: at $r = 20$ it is 28 times its value at $r = 0.4$.

<!-- table:cards -->

| r | Δt | steps to t = 0.05 | backward Euler error |
| --- | --- | --- | --- |
| 0.4 | 0.001 | 50 | 0.002093 |
| 1 | 0.0025 | 20 | 0.004276 |
| 5 | 0.0125 | 4 | 0.018 |
| 20 | 0.05 | 1 | 0.05953 |

</details>

</div>

> **Watch out.** Reading “unconditionally stable” as “any step will do”.
>
> Stability bounds growth; accuracy is a separate question. Backward Euler's time error is $O(\Delta t)$ whatever $r$ is, so a long step decays the solution at the wrong rate (the table above). Crank–Nicolson is second order, but at large $r$ its $g(\pi) \to -1$, so a sharp start rings rather than smooths.
>
> **Check:** halve $\Delta t$; if the answer moves by more than your tolerance, the step was set by stability alone and is too long.

<details class="nb-breaks" markdown="1">
<summary>When an implicit step breaks</summary>

- **Assumes:** a long step is still short next to the time scale you care about
- **When it fails:** past that, it is stable and wrong: backward Euler over-damps, and Crank–Nicolson keeps $g(\pi)$ near $-1$, so a kink rings instead of smoothing
- **Check:** halve $\Delta t$ and compare; if the answer moves by more than the tolerance, the step is set by accuracy, not stability

</details>

## 4. Measuring the order of a scheme

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the heat problem $u_t = u_{xx}$ on $[0, 1]$, $u = 0$ at both ends, $u(x, 0) = \sin\pi x$, with exact solution $u$, and FTCS at a fixed mesh ratio $r$ on grids $\Delta x = 1/10, 1/20, \dots$, find the observed order $p$ such that the error at $t = 0.1$ behaves like $E(\Delta x) \approx C\,\Delta x^p$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $u$ | $[0, 1] \times [0, 0.1] \to \mathbb{R}$ | the exact solution, $e^{-\pi^2 t}\sin\pi x$ |
| $\Delta x$ | $\{1/10,\ 1/20,\ \dots\}$ | mesh spacing, halved per grid; the slider sets how many grids |
| $\Delta t$ | $\mathbb{R}_{>0}$ | time step $r\,\Delta x^2$, so it shrinks with the mesh |
| $r$ | $\{0.4,\ 0.25,\ 1/6\}$ | the fixed mesh ratio, one table column each |
| $u_i^n$ | $\mathbb{R}$ | FTCS's value at $(x_i, t_n)$, with $t_n = 0.1$ at the last step |
| $E$ | $\mathbb{R}_{>0} \to \mathbb{R}_{\ge 0}$ | the error $\max_i \lvert u_i^n - u(x_i, 0.1) \rvert$ as a function of $\Delta x$ |
| $p,\ C$ | $\mathbb{R}$ | observed order, $p = \log_2(E_{\Delta x}/E_{\Delta x/2})$, and the error constant |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

For $u_t = u_{xx}$ on $[0, 1]$ with exact solution $u(x, t) = e^{-\pi^2 t}\sin\pi x$, fixing a mesh ratio $r \in \{0.4, 0.25, 1/6\}$ and halving the spacing $\Delta x \in \{1/10, 1/20, \dots\}$ shrinks the time step via $\Delta t = r\,\Delta x^2$. Running FTCS to $t_n = 0.1$ yields grid values $u_i^n$, whose largest nodal discrepancy against $u(x_i, 0.1)$ defines the total error $E(\Delta x)$. Fitting $E(\Delta x) \approx C\,\Delta x^p$ across consecutive grid halvings produces the observed order $p$ for each column $r$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\Delta t = r\,\Delta x^2$ — coupled refinement</summary>

With $r$ held fixed down each column of the table, halving $\Delta x$ quarters $\Delta t$ and quadruples the number of steps to $t = 0.1$. The measured error therefore combines spatial and temporal discretisation errors into a single function of $\Delta x$.

</details>

<details class="nb-fold" markdown="1">
<summary>$E(\Delta x)$ — maximum nodal error at $t = 0.1$</summary>

$E(\Delta x) = \max_i\lvert u_i^n - u(x_i, 0.1)\rvert$ is the $\infty$-norm error over all grid nodes at the final time $t = 0.1$ (dimensionless here, matching $u$). Comparing against the exact solution isolates discretisation error directly.

</details>

<details class="nb-fold" markdown="1">
<summary>$p$ and $C$ — observed order and error constant</summary>

If $E(\Delta x) \approx C\,\Delta x^p$, taking consecutive rows where $\Delta x$ halves gives $p = \log_2(E_{\Delta x}/E_{\Delta x/2})$, as in M01. The leading constant $C$ can depend on the chosen $r$ and on $u$, not on $\Delta x$.

</details>

<details class="nb-fold" markdown="1">
<summary>$r \in \{0.4,\ 0.25,\ 1/6\}$ — three stable columns</summary>

All three ratios sit below §2's explicit stability bound $r \le \tfrac12$, so every run is stable and the table measures convergence order rather than blow-up.

</details>

</details>

</details>

M01's convergence table works on a PDE exactly as on a derivative: run the scheme on
grids $\Delta x, \Delta x/2, \Delta x/4, \dots$, take the error against an exact
solution, and read $p = \log_2(E_{\Delta x}/E_{\Delta x/2})$. Here the exact solution
is $u = e^{-\pi^2 t}\sin\pi x$ at $t = 0.1$, and the scheme is FTCS at a fixed $r$,
so $\Delta t = r\,\Delta x^2$ shrinks with the mesh.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-23b8dd1de0" data-nb-payload="{&quot;id&quot;:&quot;pred-23b8dd1de0&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m06 §4&quot;}" markdown="1">

**Predict first.** The table runs FTCS at $r = 0.4$, $0.25$ and $1/6$. At $r = 1/6$ the observed order in $\Delta x$ is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-23b8dd1de0" value="0"><span>2, the same as at any other r</span></label>
  <label class="nb-option"><input type="radio" name="pred-23b8dd1de0" value="1"><span>4</span></label>
  <label class="nb-option"><input type="radio" name="pred-23b8dd1de0" value="2"><span>1, because forward Euler in time is first order</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The order is 2 for a general $r$, but the leading coefficient is $r/2 - 1/12$, which vanishes at $r = 1/6$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

At $r = 1/6$ the time and space errors cancel at leading order, $r/2 - 1/12 = 0$, and the next term is $O(\Delta x^4)$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The time error is $O(\Delta t) = O(r\Delta x^2)$: first order in $\Delta t$ is second order in $\Delta x$ once the two are tied.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 4.** At $r = 1/6$ the time and space errors cancel at leading order, $r/2 - 1/12 = 0$, and the next term is $O(\Delta x^4)$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-23b8dd1de0" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| Δx | error r=0.4 | error r=0.25 | error r=1/6 | order r=0.4 | order r=0.25 | order r=1/6 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 | 0.004294 | 0.00152 | 6.694e-06 | — | — | — |
| 0.05 | 0.001063 | 0.0003786 | 4.156e-07 | 2.015 | 2.005 | 4.01 |
| 0.025 | 0.0002649 | 9.457e-05 | 2.593e-08 | 2.004 | 2.001 | 4.002 |
| 0.0125 | 6.62e-05 | 2.364e-05 | 1.62e-09 | 2.001 | 2 | 4.001 |

Taylor's theorem explains it. The centred second difference is
$u_{xx} + \tfrac{\Delta x^2}{12} u_{xxxx} + O(\Delta x^4)$, the forward time
difference is $u_t + \tfrac{\Delta t}{2} u_{tt} + O(\Delta t^2)$. With
$\Delta t = r\Delta x^2$ both errors are $O(\Delta x^2)$. Since $u_{tt} = u_{xxxx}$
for the heat equation (with $\alpha = 1$), the leading error is
$\Delta x^2 \left(\tfrac{r}{2} - \tfrac{1}{12}\right) u_{xxxx}$, which vanishes
at $r = 1/6$ and leaves $O(\Delta x^4)$.

The same stencil reads as order 2 or order 4 depending on how $\Delta t$ is tied to $\Delta x$. A convergence table measures the **total** error, so a claim about the spatial order alone needs the time error made negligible (or cancelled) first. The $r = 1/6$ trick is specific to this scheme and this equation; do not expect it elsewhere.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When a measured order breaks</summary>

- **Assumes:** every error source shrinks with the refinement you make, at a known rate
- **When it fails:** tying $\Delta t$ to $\Delta x$ mixes the time and space errors, so the table can show order 2 or 4 for the same spatial stencil
- **Check:** refine $\Delta x$ with $\Delta t$ held tiny to isolate the space error, then the other way round

</details>

## 5. Hyperbolic: the wave equation and the CFL condition

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a wave speed $c > 0$, a start $f : \mathbb{R} \to \mathbb{R}$, zero initial velocity and $u = 0$ at $x = 0, 1$, find $u : [0, 1] \times [0, T] \to \mathbb{R}$ with $u_{tt} = c^2u_{xx}$, $u(x, 0) = f(x)$, $u_t(x, 0) = 0$, approximated by leapfrog; and find how the Courant number $\nu$ decides whether the grid values stay bounded and how accurate they are.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $u$ | $[0, 1] \times [0, T] \to \mathbb{R}$ | the displacement, the unknown |
| $c$ | $\mathbb{R}_{>0}$ | wave speed; $c = 1$ here |
| $f$ | $\mathbb{R} \to \mathbb{R}$ | the start: a Gaussian pulse of width 0.08 at $x = 0.5$, extended odd and 2-periodic, so d'Alembert's formula meets the fixed ends |
| $D(x, t)$ | $[x - ct,\ x + ct]$ | the domain of dependence of $(x, t)$ |
| $\Delta x,\ \Delta t$ | $\mathbb{R}_{>0}$ | mesh spacing $1/80$ and time step |
| $x_i,\ t_n$ | $[0, 1],\ [0, T]$ | nodes $x_i = i\Delta x$, $i = 0, \dots, 80$; times $t_n = n\Delta t$, $n \in \mathbb{N}$ |
| $u_i^n$ | $\mathbb{R}$ | leapfrog's value at $(x_i, t_n)$; $u^{-1}$ is a fictitious level that encodes the zero velocity |
| $\nu$ | $\mathbb{R}_{>0}$ | the Courant number $c\,\Delta t/\Delta x$, set by the slider |
| $\theta,\ g$ | $[0, \pi],\ \mathbb{C}$ | phase per cell of a Fourier mode and its growth factor per step |
| $\delta^2$ | $\mathbb{R}^{81} \to \mathbb{R}^{81}$ | the second difference, $(\delta^2 u)_i = u_{i+1} - 2u_i + u_{i-1}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The wave equation $u_{tt} = c^2 u_{xx}$ (wave speed $c > 0$, initial shape $f$, zero initial velocity, fixed ends $u = 0$) carries information from the initial interval $D(x, t) = [x - ct, x + ct]$ to the displacement $u(x, t)$. On the grid $(x_i, t_n)$ with $\Delta x = 1/80$ and time step $\Delta t$, leapfrog advances $u^n$ and $u^{n-1}$ using the spatial second difference $\delta^2$ weighted by $\nu^2$, where $\nu = c\,\Delta t/\Delta x$ is the dimensionless Courant number. Comparing the stencil's reach with $D(x, t)$ — alongside a Fourier mode's phase $\theta$ and complex growth factor $g$ — shows how $\nu$ governs boundedness and accuracy.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$f$ — odd, 2-periodic extension</summary>

Although the physical domain is $[0, 1]$ with $u(0, t) = u(1, t) = 0$, $f$ is extended to all of $\mathbb{R}$ by reflecting the Gaussian pulse oddly across $x = 0$ and $x = 1$ (period $2$). That extension makes d'Alembert's formula vanish identically at both endpoints, encoding inverted reflections.

</details>

<details class="nb-fold" markdown="1">
<summary>$D(x, t)$ — physical domain of dependence</summary>

The closed interval $[x - ct, x + ct]$ on the initial line $t = 0$ contains all initial data that can physically reach $(x, t)$ at speed $c$. Changing $f$ outside $D(x, t)$ has no effect on $u(x, t)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\nu = c\,\Delta t/\Delta x$ — Courant number</summary>

With $c$ in $\text{m/s}$, $\Delta t$ in $\text{s}$ and $\Delta x$ in $\text{m}$, $\nu$ is dimensionless and counts how many grid cells a wave travels per time step. Notice $\Delta x$ enters linearly here, unlike $r = \alpha\Delta t/\Delta x^2$ for heat in §2.

</details>

<details class="nb-fold" markdown="1">
<summary>$u^{-1}$ — fictitious level for zero initial velocity</summary>

Because leapfrog is a two-step recurrence needing both $u^n$ and $u^{n-1}$ to compute $u^{n+1}$, starting at $n = 0$ requires an extra level $u^{-1}$ built from $u^0$ and the initial condition $u_t(x, 0) = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta,\ g \in \mathbb{C}$ and $\delta^2$</summary>

Because leapfrog spans two previous time levels, substituting a Fourier mode of phase $\theta$ yields a quadratic in $g$, so $g$ can be complex (capturing wave phase advance as well as amplitude). The discrete operator $\delta^2$ acts at interior nodes by $(\delta^2 u)_i = u_{i+1} - 2u_i + u_{i-1}$.

</details>

</details>

</details>

$u_{tt} = c^2 u_{xx}$ with zero velocity at the start has d'Alembert's solution
$u = \tfrac12\left[f(x - ct) + f(x + ct)\right]$: the start splits into two halves
that travel at speed $c$ and keep their shape. The value at $(x, t)$ depends only on
the start in $[x - ct,\ x + ct]$, its **domain of dependence**. Nothing outside that
interval can affect it, however long you wait.

Centred differences in both time and space give leapfrog:

$$
u_i^{n+1} = 2u_i^n - u_i^{n-1} + \nu^2\,(u_{i+1}^n - 2u_i^n + u_{i-1}^n),
\qquad \nu = \frac{c\,\Delta t}{\Delta x}.
$$

After $n$ steps node $i$ has read nodes $i - n$ to $i + n$: an interval of half-width
$n\Delta x = ct/\nu$. The exact answer needs half-width $ct$, so the scheme can see
what it must only if $\nu \le 1$. That is the **CFL condition**: a scheme cannot be
right where it cannot see. Von Neumann agrees: the factor solves
$g^2 - 2\left(1 - 2\nu^2\sin^2\tfrac\theta2\right)g + 1 = 0$, whose roots have
product one, so $|g| = 1$ exactly when $\nu\sin(\theta/2) \le 1$ for every
$\theta$, i.e. $\nu \le 1$. Past it, $|g| > 1$ for the shortest waves.

Here $c = 1$, $\Delta x = 1/80$, a Gaussian pulse of width 0.08 at $x = 0.5$, and the
ends held at zero (the exact solution reflects with a sign change).

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-208b24e746" data-nb-payload="{&quot;id&quot;:&quot;pred-208b24e746&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m06 §5&quot;}" markdown="1">

**Predict first.** Run leapfrog to $t = 0.25$ at $\nu = 0.5$, $0.9$ and $1.0$. Which Courant number gives the smallest error?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-208b24e746" value="0"><span>1.0, the largest stable step</span></label>
  <label class="nb-option"><input type="radio" name="pred-208b24e746" value="1"><span>0.5, because the smallest time step is the most accurate</span></label>
  <label class="nb-option"><input type="radio" name="pred-208b24e746" value="2"><span>0.9, a safety margin below the limit</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

At $\nu = 1$ the update is $u_i^{n+1} = u_{i-1}^n + u_{i+1}^n - u_i^{n-1}$, which is d'Alembert's formula on the grid: exact to rounding.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Smaller steps usually help, but here the time and space errors have opposite signs and cancel completely at $\nu = 1$. At 0.5 the space error is left alone.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The margin buys robustness when the speed is uncertain, not accuracy. At 0.9 the dispersion error is smaller than at 0.5 but not zero.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 1.0, the largest stable step.** At $\nu = 1$ the update is $u_i^{n+1} = u_{i-1}^n + u_{i+1}^n - u_i^{n-1}$, which is d'Alembert's formula on the grid: exact to rounding.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-208b24e746" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="u against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.25</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.03</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.11</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.25</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.39</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.53</text><polyline points="74.0,230.9 74.0,230.9 79.8,230.9 79.8,230.9 85.6,230.8 85.6,230.8 91.4,230.8 91.4,230.8 97.2,230.8 97.2,230.8 103.0,230.7 103.0,230.7 108.8,230.5 108.8,230.5 114.6,230.1 114.6,230.1 120.4,229.3 120.4,229.3 126.2,227.8 126.2,227.8 132.0,225.2 132.0,225.2 137.8,221.1 137.8,221.1 143.6,214.6 143.6,214.6 149.4,205.1 149.4,205.1 155.2,191.9 155.2,191.9 161.0,174.8 161.0,174.8 166.8,153.9 166.8,153.9 172.6,130.3 172.6,130.3 178.4,105.6 178.4,105.6 184.2,82.2 184.2,82.2 190.0,62.7 190.0,62.7 195.8,49.8 195.8,49.8 201.6,45.1 201.6,45.1 207.4,49.4 207.4,49.4 213.2,62.1 213.2,62.1 219.0,81.4 219.0,81.4 224.8,104.8 224.8,104.8 230.6,129.7 230.6,129.7 236.4,153.5 236.4,153.5 242.2,174.6 242.2,174.6 248.0,191.9 248.0,191.9 253.8,205.2 253.8,205.2 259.6,214.8 259.6,214.8 265.4,221.3 265.4,221.3 271.2,225.4 271.2,225.4 277.0,227.9 277.0,227.9 282.8,229.4 282.8,229.4 288.6,230.1 288.6,230.1 294.4,230.5 294.4,230.5 300.2,230.7 300.2,230.7 306.0,230.7 306.0,230.7 311.8,230.7 311.8,230.7 317.6,230.5 317.6,230.5 323.4,230.1 323.4,230.1 329.2,229.4 329.2,229.4 335.0,227.9 335.0,227.9 340.8,225.4 340.8,225.4 346.6,221.3 346.6,221.3 352.4,214.8 352.4,214.8 358.2,205.2 358.2,205.2 364.0,191.9 364.0,191.9 369.8,174.6 369.8,174.6 375.6,153.5 375.6,153.5 381.4,129.7 381.4,129.7 387.2,104.8 387.2,104.8 393.0,81.4 393.0,81.4 398.8,62.1 398.8,62.1 404.6,49.4 404.6,49.4 410.4,45.1 410.4,45.1 416.2,49.8 416.2,49.8 422.0,62.7 422.0,62.7 427.8,82.2 427.8,82.2 433.6,105.6 433.6,105.6 439.4,130.3 439.4,130.3 445.2,153.9 445.2,153.9 451.0,174.8 451.0,174.8 456.8,191.9 456.8,191.9 462.6,205.1 462.6,205.1 468.4,214.6 468.4,214.6 474.2,221.1 474.2,221.1 480.0,225.2 480.0,225.2 485.8,227.8 485.8,227.8 491.6,229.3 491.6,229.3 497.4,230.1 497.4,230.1 503.2,230.5 503.2,230.5 509.0,230.7 509.0,230.7 514.8,230.8 514.8,230.8 520.6,230.8 520.6,230.8 526.4,230.8 526.4,230.8 532.2,230.9 532.2,230.9 538.0,230.9 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">leapfrog (nodes)</text><polyline points="74.0,230.9 74.0,230.9 79.8,230.9 79.8,230.9 85.6,230.8 85.6,230.8 91.4,230.8 91.4,230.8 97.2,230.8 97.2,230.8 103.0,230.7 103.0,230.7 108.8,230.5 108.8,230.5 114.6,230.1 114.6,230.1 120.4,229.3 120.4,229.3 126.2,227.9 126.2,227.9 132.0,225.3 132.0,225.3 137.8,221.2 137.8,221.2 143.6,214.7 143.6,214.7 149.4,205.2 149.4,205.2 155.2,191.9 155.2,191.9 161.0,174.7 161.0,174.7 166.8,153.7 166.8,153.7 172.6,130.0 172.6,130.0 178.4,105.2 178.4,105.2 184.2,81.8 184.2,81.8 190.0,62.4 190.0,62.4 195.8,49.6 195.8,49.6 201.6,45.1 201.6,45.1 207.4,49.6 207.4,49.6 213.2,62.4 213.2,62.4 219.0,81.8 219.0,81.8 224.8,105.2 224.8,105.2 230.6,130.0 230.6,130.0 236.4,153.7 236.4,153.7 242.2,174.7 242.2,174.7 248.0,191.9 248.0,191.9 253.8,205.2 253.8,205.2 259.6,214.7 259.6,214.7 265.4,221.2 265.4,221.2 271.2,225.3 271.2,225.3 277.0,227.9 277.0,227.9 282.8,229.3 282.8,229.3 288.6,230.1 288.6,230.1 294.4,230.5 294.4,230.5 300.2,230.7 300.2,230.7 306.0,230.7 306.0,230.7 311.8,230.7 311.8,230.7 317.6,230.5 317.6,230.5 323.4,230.1 323.4,230.1 329.2,229.3 329.2,229.3 335.0,227.9 335.0,227.9 340.8,225.3 340.8,225.3 346.6,221.2 346.6,221.2 352.4,214.7 352.4,214.7 358.2,205.2 358.2,205.2 364.0,191.9 364.0,191.9 369.8,174.7 369.8,174.7 375.6,153.7 375.6,153.7 381.4,130.0 381.4,130.0 387.2,105.2 387.2,105.2 393.0,81.8 393.0,81.8 398.8,62.4 398.8,62.4 404.6,49.6 404.6,49.6 410.4,45.1 410.4,45.1 416.2,49.6 416.2,49.6 422.0,62.4 422.0,62.4 427.8,81.8 427.8,81.8 433.6,105.2 433.6,105.2 439.4,130.0 439.4,130.0 445.2,153.7 445.2,153.7 451.0,174.7 451.0,174.7 456.8,191.9 456.8,191.9 462.6,205.2 462.6,205.2 468.4,214.7 468.4,214.7 474.2,221.2 474.2,221.2 480.0,225.3 480.0,225.3 485.8,227.9 485.8,227.9 491.6,229.3 491.6,229.3 497.4,230.1 497.4,230.1 503.2,230.5 503.2,230.5 509.0,230.7 509.0,230.7 514.8,230.8 514.8,230.8 520.6,230.8 520.6,230.8 526.4,230.8 526.4,230.8 532.2,230.9 532.2,230.9 538.0,230.9 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="240" y1="16" x2="262" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="268" y="20" font-size="13" class="text-ink">exact (d&#x27;Alembert)</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">u</text></svg>
</div>

$\nu = 0.90$, $t = 0.225$, $\max|u| = 0.5$. The leapfrog nodes sit on the exact curve: the largest gap is 1.1e-03, too small to see at this scale, and at $\nu = 1$ the two coincide to rounding (the table's last row). Below, the domain of dependence of $(0.5, t)$: the scheme's cone must contain the physical one.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="t against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.25</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.375</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.625</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-0.0135</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">0.0495</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0.113</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.175</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">0.238</text><polyline points="97.2,230.9 306.0,45.1 514.8,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">physical</text><polyline points="74.0,230.9 306.0,45.1 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="176" y1="16" x2="198" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="204" y="20" font-size="13" class="text-ink">scheme</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">t</text></svg>
</div>

<!-- table:cards -->

| ν | steps | error | error, kernel's start |
| --- | --- | --- | --- |
| 0.5 | 40 | 0.004621 | 0.01313 |
| 0.8 | 25 | 0.002237 | 0.02507 |
| 0.9 | 22 | 0.00118 | 0.02936 |
| 1 | 20 | 6.661e-16 | 0.03339 |

The first error column starts with the Taylor step $u^{-1} = u^0 + \tfrac12\nu^2\delta^2 u^0$ (zero velocity, second order). The kernel instead copies the start into the previous level, a first-order start, and that alone leaves the error in the last column at every $\nu$. Now set $\nu = 1.05$ and 100 steps: the shortest waves, present only at rounding level, have $|g(\pi)| \approx 1.88$ and take over.

</details>

</div>

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/wave.rs:115-135</summary>

The kernel's leapfrog step, with `c2` the squared Courant number, and the rotation of the three time levels.

```rust
    let c2 = courant * courant;
    let mut field = [0.0f64; CAP];
    let (norm, total) = {
        let state = a.state_mut();
        let (prev_block, rest) = state.split_at_mut(CAP);
        let (u, rest) = rest.split_at_mut(CAP);
        let next = &mut rest[..CAP];
        for index in 1..cells - 1 {
            next[index] = 2.0 * u[index] - prev_block[index]
                + c2 * (u[index - 1] - 2.0 * u[index] + u[index + 1]);
        }
        next[0] = 0.0;
        next[cells - 1] = 0.0;
        // Rotate the three time levels: prev <- u, u <- next.
        prev_block[..cells].copy_from_slice(&u[..cells]);
        u[..cells].copy_from_slice(&next[..cells]);
        field[..cells].copy_from_slice(&next[..cells]);
        let norm = grid::max_abs(&next[..cells]);
        let total = energy(&u[..cells], &prev_block[..cells], cells, courant);
        (norm, total)
    };
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When the CFL condition breaks</summary>

- **Assumes:** one known, constant wave speed $c$
- **When it fails:** with a variable speed or a system, the fastest local wave decides; with a nonlinear equation the speed depends on the answer and can grow during the run
- **Check:** compute $\nu$ from the largest speed on the grid at every step; a conserved energy that drifts upwards is an instability starting

</details>

## 6. Elliptic: Laplace's equation by Jacobi iteration

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $\Omega = (0, 1)^2$ and boundary data $g : \partial\Omega \to \mathbb{R}$, find $u \in C^2(\Omega) \cap C(\bar\Omega)$ with $u_{xx} + u_{yy} = 0$ in $\Omega$ and $u = g$ on $\partial\Omega$. Discretised: find $\mathbf u \in \mathbb{R}^{n^2}$ with $A\mathbf u = \mathbf b$ by Jacobi iteration, and the number of sweeps $k$ that cuts the error by $10^6$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\Omega$ | $(0, 1)^2 \subset \mathbb{R}^2$ | the unit square, with boundary $\partial\Omega$ |
| $u$ | $C^2(\Omega) \cap C(\bar\Omega)$ | the steady temperature, the unknown |
| $g$ | $\partial\Omega \to \mathbb{R}$ | $\sin\pi x$ on the top edge ($y = 1$), zero on the other three |
| $n$ | $\mathbb{N}$ | interior nodes per side; $n = 15$ on the slider |
| $h$ | $\mathbb{R}_{>0}$ | mesh spacing $1/(n + 1)$ |
| $u_{i,j}$ | $\mathbb{R}$ | the value at $(ih, jh)$, $i, j = 1, \dots, n$ |
| $A$ | $\mathbb{R}^{n^2 \times n^2}$ | the five-point matrix times $h^2$: $4$ on the diagonal, $-1$ per neighbour; sparse and symmetric |
| $\mathbf b$ | $\mathbb{R}^{n^2}$ | the boundary values moved to the right-hand side |
| $D$ | $\mathbb{R}^{n^2 \times n^2}$ | Jacobi's splitting, the diagonal $4I$ |
| $M$ | $\mathbb{R}^{n^2 \times n^2}$ | the iteration matrix $I - D^{-1}A$ |
| $\mathbf e^k$ | $\mathbb{R}^{n^2}$ | the error after $k \in \mathbb{N}$ sweeps, $\mathbf e^{k+1} = M\mathbf e^k$ |
| $\rho(M)$ | $[0, \infty)$ | the spectral radius, the largest eigenvalue modulus (M05) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Laplace's equation $u_{xx} + u_{yy} = 0$ on $\Omega = (0, 1)^2$ with boundary data $g$ on $\partial\Omega$ has no time variable: discretising on an $n \times n$ interior grid of spacing $h = 1/(n + 1)$ couples all $n^2$ unknowns $u_{i,j}$ at once in $A\mathbf u = \mathbf b$, with known boundary values from $g$ moved into $\mathbf b$. Jacobi iteration splits out the diagonal $D = 4I$ of $A$ and sweeps repeatedly across the grid, so the error vector $\mathbf e^k$ after $k$ sweeps obeys $\mathbf e^{k+1} = M\mathbf e^k$ with iteration matrix $M = I - D^{-1}A$. The spectral radius $\rho(M)$ (M05) sets the asymptotic per-sweep decay factor and determines how many sweeps $k$ cut the error by $10^6$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$n$ vs $h$ — interior nodes and mesh spacing</summary>

With $n$ interior nodes per side plus $2$ boundary nodes, each edge of the unit square is split into $n + 1$ cells, so $h = 1/(n + 1)$ (not $1/n$). Stacking the interior grid gives $n^2$ unknowns, so $A$, $D$ and $M$ are $n^2 \times n^2$ matrices.

</details>

<details class="nb-fold" markdown="1">
<summary>$u \in C^2(\Omega) \cap C(\bar\Omega)$ and $g$</summary>

The solution $u$ is twice continuously differentiable in the open interior $\Omega$ (so $u_{xx} + u_{yy}$ exists) and continuous up to the closed square $\bar\Omega = [0, 1]^2$ to match $g$ on $\partial\Omega$. Here $g$ is boundary data, unrelated to the growth factors $g(\theta)$ in §2–§5.

</details>

<details class="nb-fold" markdown="1">
<summary>$A$ and $\mathbf b$ — five-point stencil times $h^2$</summary>

Multiplying the discrete equation $(4u_{i,j} - u_{i\pm 1,j} - u_{i,j\pm 1})/h^2 = 0$ by $h^2$ leaves $4$ on the diagonal of $A$ and $-1$ at each interior neighbour. Whenever a neighbour lies on $\partial\Omega$, its known value from $g$ moves into the right-hand side $\mathbf b$.

</details>

<details class="nb-fold" markdown="1">
<summary>$D$ and $M = I - D^{-1}A$ — Jacobi&#x27;s splitting</summary>

$D = 4I$ is the diagonal of $A$, so $M = I - D^{-1}A$ has zeros on its diagonal and $\tfrac14$ at each interior neighbour. One application of $M$ replaces every interior value with the average of its four neighbours.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathbf e^k$ and $\rho(M)$ — error vector and spectral radius</summary>

$\mathbf e^k = \mathbf u^k - \mathbf u$ is the algebraic error against the discrete solution $\mathbf u = A^{-1}\mathbf b$ after $k$ sweeps (not the discretisation error against continuous $u$), with superscript $k$ indexing sweeps. Its asymptotic contraction factor per sweep is $\rho(M) = \max_i\lvert\lambda_i(M)\rvert$ (M05), which must lie below $1$ for Jacobi to converge.

</details>

</details>

</details>

Steady heat in the unit square: $u_{xx} + u_{yy} = 0$, $u = \sin\pi x$ on the top
edge and $0$ on the others. The exact solution is
$u = \sin(\pi x)\sinh(\pi y)/\sinh\pi$. The five-point stencil
$4u_{i,j} - u_{i\pm1,j} - u_{i,j\pm1} = 0$ (times $1/h^2$) turns it into one linear
system $A\mathbf u = \mathbf b$ (M03), with no time in it: every unknown is coupled
to every other through the matrix.

**Jacobi** splits $A = D - (D - A)$ with $D = 4I$ and iterates
$\mathbf u^{k+1} = D^{-1}\big(\mathbf b + (D - A)\mathbf u^k\big)$: each node becomes
the average of its four neighbours. The error obeys
$\mathbf e^{k+1} = M\mathbf e^k$ with $M = I - D^{-1}A$, so it shrinks like
$\rho(M)^k$, the spectral radius (M05). For this matrix the eigenvalues are
$\tfrac12(\cos p\pi h + \cos q\pi h)$, and the largest, from the smoothest mode, is

$$
\rho = \cos\pi h.
$$

Information moves one cell per sweep. Move the slider: the boundary value creeps down from the top edge.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 424" role="img" aria-label="x by y"><line x1="96.0" y1="22" x2="96.0" y2="382" class="fig-grid" stroke-width="1.2"/><text x="88" y="38.0" text-anchor="end" font-size="12" class="text-ink">0.062</text><rect x="96.0" y="27.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="38.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="62.0" text-anchor="end" font-size="12" class="text-ink">0.125</text><rect x="96.0" y="51.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="62.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="86.0" text-anchor="end" font-size="12" class="text-ink">0.188</text><rect x="96.0" y="75.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="86.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="110.0" text-anchor="end" font-size="12" class="text-ink">0.25</text><rect x="96.0" y="99.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="110.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="134.0" text-anchor="end" font-size="12" class="text-ink">0.312</text><rect x="96.0" y="123.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="134.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="158.0" text-anchor="end" font-size="12" class="text-ink">0.375</text><rect x="96.0" y="147.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="158.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="182.0" text-anchor="end" font-size="12" class="text-ink">0.438</text><rect x="96.0" y="171.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="182.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="206.0" text-anchor="end" font-size="12" class="text-ink">0.5</text><rect x="96.0" y="195.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="206.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="230.0" text-anchor="end" font-size="12" class="text-ink">0.562</text><rect x="96.0" y="219.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="230.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="254.0" text-anchor="end" font-size="12" class="text-ink">0.625</text><rect x="96.0" y="243.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="254.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="278.0" text-anchor="end" font-size="12" class="text-ink">0.688</text><rect x="96.0" y="267.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="278.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="302.0" text-anchor="end" font-size="12" class="text-ink">0.75</text><rect x="96.0" y="291.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="302.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="326.0" text-anchor="end" font-size="12" class="text-ink">0.812</text><rect x="96.0" y="315.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="326.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="350.0" text-anchor="end" font-size="12" class="text-ink">0.875</text><rect x="96.0" y="339.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="350.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="88" y="374.0" text-anchor="end" font-size="12" class="text-ink">0.938</text><rect x="96.0" y="363.0" width="408.0" height="14" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="509.0" y="374.0" text-anchor="start" font-size="11" class="text-ink">0.938</text><text x="300.0" y="414" text-anchor="middle" font-size="13" class="text-ink">x</text></svg>
</div>

After **60** sweeps the largest error against the direct solve is 1.02e-01 (it starts at 0.82). $\rho = \cos(\pi/16) = 0.9808$, so one sweep removes only 1.9% of the slowest error.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-ee42061c17" data-nb-payload="{&quot;id&quot;:&quot;pred-ee42061c17&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m06 §6&quot;}" markdown="1">

**Predict first.** Jacobi needs some number of sweeps to cut the error by $10^6$ on a $7 \times 7$ interior grid ($h = 1/8$). On $31 \times 31$ ($h = 1/32$) it needs about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-ee42061c17" value="0"><span>16 times as many</span></label>
  <label class="nb-option"><input type="radio" name="pred-ee42061c17" value="1"><span>64 times as many</span></label>
  <label class="nb-option"><input type="radio" name="pred-ee42061c17" value="2"><span>4 times as many</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$k \propto h^{-2}$, and $h$ shrank by four, so the count grows sixteenfold. The direct solve did not care.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That counts unknowns times something. The count per sweep is set by $\rho$, which depends on $h$, not on the number of unknowns.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That tracks the width of the grid in cells, $1/h$. The rate depends on $1 - \rho \approx \pi^2 h^2/2$, which goes with $h^2$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 16 times as many.** $k \propto h^{-2}$, and $h$ shrank by four, so the count grows sixteenfold. The direct solve did not care.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-ee42061c17" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| interior n | h | ρ = cos πh | predicted sweeps | measured sweeps | discretisation error | ρ from eigenvalues | order |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 7 | 0.125 | 0.9239 | 174.5 | 165 | 0.004322 | 0.9239 | — |
| 15 | 0.0625 | 0.9808 | 712.1 | 664 | 0.001109 | 0.9808 | 1.963 |
| 31 | 0.03125 | 0.9952 | 2862 | 2646 | 0.000278 | — | 1.996 |

Since $\rho = \cos\pi h \approx 1 - \pi^2 h^2/2$, the error falls like $\rho^k$ and

$$
k \approx \frac{\ln(\text{tol})}{\ln\rho} \approx \frac{2\ln(1/\text{tol})}{\pi^2 h^2}:
$$

sweeps grow like $h^{-2}$. The smooth error needs many one-cell crossings to drain out.

Measured ratio 16.0 from $h = 1/8$ to $1/32$, step ratios 4.02 and 3.98. The measured counts sit a little below $\ln(10^{-6})/\ln\rho$ because the starting error is not purely the slowest mode. The spectral radius from the eigenvalues of $I - D^{-1}A$ matches $\cos\pi h$ to rounding, and the discretisation error has order 2 (M01's table again). The cure is not more sweeps: conjugate gradients needs $O(1/h)$ iterations, multigrid $O(1)$.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When Jacobi iteration breaks</summary>

- **Assumes:** a spectral radius below one, which irreducible diagonal dominance guarantees here
- **When it fails:** $\rho = \cos(\pi h) \to 1$ as the mesh refines, so the smooth error modes barely move and the count grows like $h^{-2}$
- **Check:** plot the error or residual on a log scale: a straight line of slope $\ln\rho$; if the count quadruples when $h$ halves, use CG or multigrid

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-1.3999999999999995,&quot;tolerance&quot;:0.01}" markdown="1">

**Practice A (steps partly filled).** An explicit heat solve has $\alpha = 0.01$, $\Delta x = 0.05$ and $\Delta t = 0.15$. First $r = \alpha\Delta t/\Delta x^2 = 0.01 \times 0.15 / 0.0025 = \;?$, then $g(\pi) = 1 - 4r$. Enter $g(\pi)$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$r = 0.0015/0.0025 = 0.6$, so $g(\pi) = 1 - 2.4 = -1.4$. Since $|g| > 1$ the sawtooth grows by 1.4 each step: unstable. The largest stable step is $\Delta t = \Delta x^2/(2\alpha) = 0.125$.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1.4705882352941178,&quot;tolerance&quot;:0.01}" markdown="1">

**Practice B (with a hint).** Sound in air, $c = 340$ m/s, on a mesh with $\Delta x = 0.5$ m, stepped by leapfrog. Enter the largest stable $\Delta t$ in milliseconds.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\Delta t \le 0.5/340 = 1.47 \times 10^{-3}$ s $= 1.47$ ms. Halving $\Delta x$ halves it: the hyperbolic limit is linear in the mesh.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

The CFL condition is $\nu = c\,\Delta t/\Delta x \le 1$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

So $\Delta t \le \Delta x / c$; convert seconds to milliseconds at the end.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:6994.412422120958,&quot;tolerance&quot;:100.0}" markdown="1">

**Practice C (on your own).** Jacobi on the one-dimensional model problem $-u'' = f$ with $h = 1/50$ has $\rho = \cos\pi h$. About how many sweeps cut the error by $10^6$?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\cos(\pi/50) = 0.99803$, $\ln\rho = -0.001975$, and $k = \ln(10^{-6})/\ln\rho = 13.82/0.001975 \approx 6990$. The shortcut $2\ln(10^6)/(\pi^2 h^2) = 27.6 \times 2500/9.87 \approx 7000$ agrees.

</details>

</div>

**Mixed practice: which method, and why?** These mix this notebook with M01, M03 and M05.

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Steady temperature in a plate with fixed edge temperatures, $10^5$ unknowns. Which approach first?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q0" value="0"><span>Assemble the sparse system and solve it with CG or multigrid</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q0" value="1"><span>Choose the time step from the CFL condition</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q0" value="2"><span>March the heat equation explicitly until it stops changing</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Elliptic means one linear system (M03). A Krylov method or multigrid beats Jacobi because its count grows slowly or not at all with the mesh.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Nothing travels in an equilibrium problem, so there is no wave speed. CFL is the hyperbolic class's constraint.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is a Jacobi-like iteration with $r \le 1/2$: its sweep count grows like $h^{-2}$ (§6). The steady problem is elliptic; solve it as one.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** An implicit heat code is refined in $\Delta x$ with $\Delta t$ held fixed. The observed order falls from 2 towards 0, with errors near $10^{-4}$. Why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q1" value="0"><span>The round-off floor has been reached</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q1" value="1"><span>The fixed time error now dominates the total</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q1" value="2"><span>The implicit scheme went unstable on the fine grid</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The round-off floor sits near $10^{-12}$ or below for a scheme like this, not at $10^{-4}$ (M01 §5). Something else stopped shrinking.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The total is $O(\Delta t) + O(\Delta x^2)$; with $\Delta t$ fixed the first term is a floor, and the table measures it (§4, M01 §3).

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Backward Euler is stable for every $r$, and instability shows as growth, not as an error that stops falling.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** An explicit diffusion code is stable on a coarse mesh and blows up on a fine one with the same $\Delta t$. What should you compute?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q2" value="0"><span>The Courant number c Δt / Δx</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q2" value="1"><span>The condition number of the initial data</span></label>
  <label class="nb-option"><input type="radio" name="quiz-7e75839666-q2" value="2"><span>The largest r = α Δt / Δx² on the fine mesh</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the hyperbolic limit, linear in $\Delta x$. Diffusion's limit goes with $\Delta x^2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Conditioning (M01) bounds how input errors propagate in the problem; it does not change with $\Delta x$ in a way that makes a scheme grow.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$r$ quadruples when $\Delta x$ halves at fixed $\Delta t$, so a stable $r = 0.4$ becomes $1.6$. The growth factor's size at $\theta = \pi$ (an eigenvalue question, M05) says the rest.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Assemble the sparse system and solve it with CG or multigrid.** Elliptic means one linear system (M03). A Krylov method or multigrid beats Jacobi because its count grows slowly or not at all with the mesh.

**2. The fixed time error now dominates the total.** The total is $O(\Delta t) + O(\Delta x^2)$; with $\Delta t$ fixed the first term is a floor, and the table measures it (§4, M01 §3).

**3. The largest r = α Δt / Δx² on the fine mesh.** $r$ quadruples when $\Delta x$ halves at fixed $\Delta t$, so a stable $r = 0.4$ becomes $1.6$. The growth factor's size at $\theta = \pi$ (an eigenvalue question, M05) says the rest.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m06 §1&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m06 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m06 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m06 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m06 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m06 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** $u_{xx} + 4u_{xy} + 3u_{yy} = 0$. Which class?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q0" value="0"><span>Hyperbolic, because B² exceeds 4AC</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q0" value="1"><span>Parabolic, because there is a mixed derivative</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q0" value="2"><span>Elliptic, because every coefficient is positive</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$B^2 - 4AC = 16 - 12 = 4 > 0$: two real characteristic directions through every point, so hyperbolic.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A mixed term changes the arithmetic, not the rule. Parabolic needs $B^2 - 4AC = 0$ exactly; here it is 4.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The signs of the coefficients do not decide it; the discriminant does. $B^2 - 4AC = 16 - 12 = 4 > 0$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The explicit heat scheme has growth factor $g(\theta) = 1 - 4r\sin^2(\theta/2)$. Which mode decides the limit $r \le 1/2$?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q1" value="0"><span>The smoothest mode, θ near 0</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q1" value="1"><span>The grid-scale sawtooth, θ = π</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q1" value="2"><span>Whichever mode the initial data contains most of</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

There $g \to 1$ from below, which is safe for every $r$. The danger is at the other end of the spectrum.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$g(\pi) = 1 - 4r$, and $|1 - 4r| \le 1$ needs $r \le 1/2$. The mode that alternates sign from node to node is the first to grow.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Stability is about every mode, including the ones present only at round-off level. A smooth start still blows up: rounding seeds the sawtooth.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Backward Euler for the heat equation is stable for every $r$. What does a very large $r$ cost you?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q2" value="0"><span>Stability: it fails above r = 1/2 like the explicit scheme</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q2" value="1"><span>Accuracy: the step is too long to follow the decay</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q2" value="2"><span>Nothing: stable means accurate</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Backward Euler's factor $1/(1 + 4r\sin^2(\theta/2))$ lies in $(0, 1]$ for every $r > 0$. There is no limit to cross.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The time error is $O(\Delta t)$, and $\Delta t = r\,\Delta x^2$ grows with $r$. Stability lets you take the step; accuracy decides whether you should.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Stability bounds the growth; it says nothing about the size of the error. At $r = 20$ on §3's grid the error is 28 times that at $r = 0.4$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** The explicit heat scheme at fixed $r$ shows observed order 2 in $\Delta x$. Why 2, when the time step is only first order?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q3" value="0"><span>Because Δt = r Δx², so O(Δt) is O(Δx²)</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q3" value="1"><span>Because the time error is negligible on any grid</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q3" value="2"><span>Because a convergence table only measures the space error</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The time error $O(\Delta t)$ and the space error $O(\Delta x^2)$ are the same size when $\Delta t$ is tied to $\Delta x^2$. At $r = 1/6$ their leading terms even cancel.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It is not negligible: it is the same order as the space error. At $r = 1/6$ the two cancel, and the table shows order 4.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The table measures the total error against the exact solution. It cannot tell the two sources apart unless you vary them separately.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** Leapfrog for $u_{tt} = c^2 u_{xx}$ runs at Courant number $\nu = c\,\Delta t/\Delta x = 1.05$. Why does it fail?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q4" value="0"><span>The wave speed is too high for the grid to resolve</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q4" value="1"><span>The time step is too large for second-order accuracy</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q4" value="2"><span>The scheme cannot see the data the exact answer depends on</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Any speed is fine if $\Delta t$ shrinks with it. The condition is on the ratio $c\,\Delta t/\Delta x$, not on $c$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Accuracy degrades gradually; this is an instability. At $\nu = 1$ the scheme is exact on the grid, and just past it the shortest modes grow geometrically.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

After $n$ steps the scheme reads $n\Delta x = ct/\nu$ either side, which is less than the physical $ct$ when $\nu > 1$. Von Neumann gives the same line: $|g| > 1$ for the shortest waves.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** Jacobi on the five-point Laplacian has spectral radius $\rho = \cos(\pi h)$. Halve $h$: the iterations to a fixed tolerance grow by about

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q5" value="0"><span>a factor of 4</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q5" value="1"><span>a factor of 2</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e78af601b1-q5" value="2"><span>nothing: Jacobi&#x27;s rate does not depend on the mesh</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e78af601b1-c5" value="Certain"><span>Certain</span></label></div>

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

**1. Hyperbolic, because B² exceeds 4AC.** $B^2 - 4AC = 16 - 12 = 4 > 0$: two real characteristic directions through every point, so hyperbolic.

**2. The grid-scale sawtooth, θ = π.** $g(\pi) = 1 - 4r$, and $|1 - 4r| \le 1$ needs $r \le 1/2$. The mode that alternates sign from node to node is the first to grow.

**3. Accuracy: the step is too long to follow the decay.** The time error is $O(\Delta t)$, and $\Delta t = r\,\Delta x^2$ grows with $r$. Stability lets you take the step; accuracy decides whether you should.

**4. Because Δt = r Δx², so O(Δt) is O(Δx²).** The time error $O(\Delta t)$ and the space error $O(\Delta x^2)$ are the same size when $\Delta t$ is tied to $\Delta x^2$. At $r = 1/6$ their leading terms even cancel.

**5. The scheme cannot see the data the exact answer depends on.** After $n$ steps the scheme reads $n\Delta x = ct/\nu$ either side, which is less than the physical $ct$ when $\nu > 1$. Von Neumann gives the same line: $|g| > 1$ for the shortest waves.

**6. a factor of 4.** Iterations $\approx \ln(\text{tol})/\ln\rho \approx 2\ln(1/\text{tol})/(\pi^2 h^2)$, so halving $h$ multiplies them by four. §6 measures 4.0.

</details>

</div>

> **Keep these:**
>
> 1. $B^2 - 4AC$, read with every term on one side, gives the class at a point: waves travel, diffusion forgets, equilibrium is settled everywhere at once.
> 2. Explicit diffusion: $g(\pi) = 1 - 4r$, so $r \le 1/2$ and $\Delta t \propto \Delta x^2$; just above the limit a sawtooth grows geometrically.
> 3. Implicit steps remove the limit for the price of a linear solve per step; they do not remove the time error.
> 4. A convergence table measures the total error: tie $\Delta t$ to $\Delta x$ and you measure both at once.
> 5. CFL: the scheme's domain of dependence must contain the physical one, $c\,\Delta t/\Delta x \le 1$.
> 6. Jacobi converges like $\rho^k$ with $\rho = \cos\pi h$: sweeps grow like $h^{-2}$, which is why elliptic solvers are Krylov or multigrid.

## Your connection

Pick a model you know (a part heating, a signal on a line, a field at equilibrium). Which class is it, which limit would an explicit solver hit, and how would you notice?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $r = 0.6$, $g(\pi) = -1.4$: unstable.

**Practice B.** $\Delta t \le 1.47$ ms.

**Practice C.** about 6990 sweeps.

**Mixed practice.** solve the sparse system with CG or multigrid; the fixed time error dominates; compute the largest $r$ on the fine mesh.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 Reading the class**

- [Herman, Introduction to Partial Differential Equations, 2.6: Classification of Second Order PDEs](https://math.libretexts.org/Bookshelves/Differential_Equations/Introduction_to_Partial_Differential_Equations_(Herman)/02%3A_Second_Order_Partial_Differential_Equations/2.06%3A_Classification_of_Second_Order_PDEs): the discriminant, characteristic directions and canonical forms for each class.

**§2 The explicit heat scheme**

- [LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations](https://doi.org/10.1137/1.9780898717839): the method of lines for diffusion, von Neumann analysis and the limit $r \le 1/2$ (the chapter on diffusion equations).

**§3 Implicit schemes**

- [LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations](https://doi.org/10.1137/1.9780898717839): backward Euler and Crank–Nicolson for the heat equation, unconditional stability, and stiffness.

**§5 The wave equation and the CFL condition**

- [LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations](https://doi.org/10.1137/1.9780898717839): the CFL condition, domains of dependence and von Neumann analysis for hyperbolic problems (the chapter on advection equations and hyperbolic systems).

**§6 Jacobi on the Laplacian**

- [Briggs, Henson and McCormick (2000), A Multigrid Tutorial](https://doi.org/10.1137/1.9780898719505): Jacobi on the model problem, the eigenvalues of its iteration matrix, and why the smooth modes converge slowly.

</details>

---

*Compiled from `notebooks/methods/m06_equation_classes.py` — run locally with `cd notebooks && uv run marimo edit methods/m06_equation_classes.py` for live Python scratch cells.*

**Back to the book:** [Reading the class off the equation](../index.md) · [Elliptic](../../elliptic/index.md) · [Parabolic](../../parabolic/index.md) · [Hyperbolic](../../hyperbolic/index.md)
