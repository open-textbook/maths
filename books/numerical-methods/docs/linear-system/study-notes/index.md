---
title: "Study notes: Linear systems and conditioning"
kind: study-notes
generated_from: notebooks/methods/m03_linear_systems.py
source_hash: 9ae72451de8639ab
---

:::figure study-notes

# M03 — Linear systems and conditioning

Almost every solver in this repository ends in $Ax = b$: each Newton step of M02
is one, and so is every least-squares fit. Elimination is the oldest algorithm in
the subject, and the interesting part is not how it works but how much of the
answer survives it. This notebook separates the two owners of the error: the
algorithm, which pivoting and orthogonal factorisations keep honest, and the
problem, whose condition number no algorithm can change.

Book pages: *Linear system* and *One matrix, two errors* in
`books/numerical-methods`.

> **The question.** A solver hands back $\hat x$ and reports a residual $\|b - A\hat x\|$ at the level of rounding. How many digits of $\hat x$ can you trust, and who decides?

> **By the end you can:**
>
> - write Gaussian elimination as $A = LU$ and say why it costs $n^3/3$ multiply-adds
> - show a tiny pivot destroying an answer, and say what partial pivoting bounds
> - derive $\|\hat x - x\|/\|x\| \le \kappa(A)\,\|r\|/\|b\|$ and read $\log_{10}\kappa$ as digits lost
> - separate backward error (the algorithm's) from forward error (the problem's too)
> - explain why the normal equations square $\kappa$ and QR does not
> - read rank from singular values, and say how otkd uses it to pick its solver
>
> **Assumes:** M01 (relative error, machine epsilon, conditioning), M02 (Newton's linear solve), and matrix norms.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-b500b3d52b" data-nb-payload="{&quot;id&quot;:&quot;pred-b500b3d52b&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m03 §3&quot;}" markdown="1">

**Predict first.** Try first: `np.linalg.solve` on the $12 \times 12$ Hilbert matrix $H_{ij} = 1/(i + j - 1)$ leaves a relative residual $\|r\|/\|b\|$ near $10^{-16}$. The relative error of $\hat x$ is about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-b500b3d52b" value="0"><span>between 1e-3 and 1: almost every digit is gone</span></label>
  <label class="nb-option"><input type="radio" name="pred-b500b3d52b" value="1"><span>1e-16, the same as the residual</span></label>
  <label class="nb-option"><input type="radio" name="pred-b500b3d52b" value="2"><span>1e-8: half the digits survive</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\kappa(H_{12}) \approx 1.6 \times 10^{16}$, so a backward error of $10^{-16}$ allows a forward error of order 1. The solver is not at fault.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The residual says $\hat x$ nearly satisfies the equation. How far that is from $x$ is the residual times up to $\kappa(H_{12}) \approx 10^{16}$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Half the digits would need $\kappa \approx 10^{8}$, which is $H_7$. At order 12 the condition number is about $10^{16}$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: between 1e-3 and 1: almost every digit is gone.** $\kappa(H_{12}) \approx 1.6 \times 10^{16}$, so a backward error of $10^{-16}$ allows a forward error of order 1. The solver is not at fault.

</details>

</div>

## Warm-up: remember (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m02 §4&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m01 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02 §5&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Newton's errors read 0.04, 0.02, 0.01, 0.005 on a function whose derivative you have checked against a central difference. The likeliest cause is

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q0" value="0"><span>round-off has taken over</span></label>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q0" value="1"><span>the root is a double root</span></label>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q0" value="2"><span>the start is outside the basin of the root</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Round-off makes the error stagnate or jump near $\epsilon$ times the scale of $x$; it does not halve a 0.04 error step after step.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

At a root of multiplicity $m$, $e_{k+1} \approx \frac{m-1}{m} e_k$; a ratio of $\tfrac12$ means $m = 2$. With $m$ known, the step $m f/f'$ restores order 2.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A bad start lands on another root, cycles or diverges. A steady factor per step is convergence, only linear.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** You have $f_h$, $f_{h/2}$, $f_{h/4}$ but no exact answer. What can you still estimate?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q1" value="0"><span>Only whether the method has converged, not its order</span></label>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q1" value="1"><span>The observed order, from the ratio of successive differences</span></label>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q1" value="2"><span>Nothing: an order needs the exact error</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Three values give both: the order from the ratio, and an extrapolated answer from $f_{h/2} + (f_{h/2} - f_h)/(2^p - 1)$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$f_h - f_{h/2}$ behaves like $E(h)$, so $\log_2$ of the ratio of successive differences estimates $p$ with no exact answer.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The leading error term cancels in the differences, so three runs are enough. That is why a convergence table is evidence.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Why is the secant method's order about 1.618 rather than Newton's 2?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q2" value="0"><span>Its new error is proportional to the product of the last two errors</span></label>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q2" value="1"><span>Its slope loses half its digits to cancellation</span></label>
  <label class="nb-option"><input type="radio" name="quiz-f8573183b1-q2" value="2"><span>It uses one function evaluation per step instead of two</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-f8573183b1-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$e_{k+1} \approx C e_k e_{k-1}$. Trying $e_{k+1} \sim e_k^p$ gives $p = 1 + 1/p$, so $p = (1 + \sqrt5)/2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The difference quotient does cancel, but that touches only the last few digits near the floor. The order comes from the error recursion, not from rounding.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is its cost, which is why it can beat Newton per unit of work. The order per step is a separate fact.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. the root is a double root.** At a root of multiplicity $m$, $e_{k+1} \approx \frac{m-1}{m} e_k$; a ratio of $\tfrac12$ means $m = 2$. With $m$ known, the step $m f/f'$ restores order 2.

**2. The observed order, from the ratio of successive differences.** $f_h - f_{h/2}$ behaves like $E(h)$, so $\log_2$ of the ratio of successive differences estimates $p$ with no exact answer.

**3. Its new error is proportional to the product of the last two errors.** $e_{k+1} \approx C e_k e_{k-1}$. Trying $e_{k+1} \sim e_k^p$ gives $p = 1 + 1/p$, so $p = (1 + \sqrt5)/2$.

</details>

</div>

## 1. Gaussian elimination is LU

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a nonsingular $A \in \mathbb{R}^{n \times n}$ whose pivots are all nonzero (no row swaps) and $b \in \mathbb{R}^{n}$, find a unit lower-triangular $L$ and an upper-triangular $U$ with $A = LU$, then $x \in \mathbb{R}^{n}$ with $Ax = b$ by solving $Ly = b$ and $Ux = y$; count the multiply-adds as a function of $n$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\{2, 3, \dots, 400\}$ | the number of unknowns, set by the slider |
| $A$ | $\mathbb{R}^{n \times n}$ | the matrix, nonsingular; the example is $\begin{pmatrix} 4 & 1 \\ 1 & 3 \end{pmatrix}$ |
| $b,\ x$ | $\mathbb{R}^{n}$ | the right-hand side (data) and the solution (unknown); the example has $b = (1, 2)$ |
| $L$ | $\mathbb{R}^{n \times n}$ | unit lower-triangular: ones on the diagonal, the multipliers $\ell_{ik}$ below it |
| $U$ | $\mathbb{R}^{n \times n}$ | upper-triangular: the rows left after elimination; $u_{kk}$ is the $k$-th pivot |
| $\ell_{ik}$ | $\mathbb{R}$ | the multiplier that clears entry $(i, k)$ at step $k$, for $i > k$: that entry over the pivot $u_{kk}$ |
| $k$ | $\{1, \dots, n - 1\}$ | the elimination step: column $k$ is cleared below the diagonal |
| $y$ | $\mathbb{R}^{n}$ | the intermediate vector of the forward sweep, $y = L^{-1} b$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The data are a nonsingular matrix $A \in \mathbb{R}^{n \times n}$ and right-hand side $b \in \mathbb{R}^{n}$; the unknown is $x \in \mathbb{R}^{n}$ satisfying $Ax = b$. Elimination at steps $k = 1, \dots, n - 1$ clears below-diagonal entries using multipliers $\ell_{ik}$ to factorise $A = LU$ into a unit lower-triangular $L$ and an upper-triangular $U$. That factorisation turns the linear solve into two triangular sweeps: forward substitution solves $Ly = b$ for the intermediate vector $y \in \mathbb{R}^{n}$, and back substitution solves $Ux = y$ for $x$. All quantities in the example are dimensionless; when units are present, $L$ is dimensionless, $U$ shares the units of $A$, and $y$ shares those of $b$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$L$ and $U$ — triangular factors</summary>

$L$ is unit lower-triangular: every diagonal entry is $1$, every entry above the diagonal is $0$, and the subdiagonal entry $(i, k)$ holds the multiplier $\ell_{ik}$. $U$ is upper-triangular, with zeros below the diagonal and the pivots $u_{kk}$ on it; the no-swap assumption here requires every $u_{kk} \ne 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\ell_{ik}$ — elimination multiplier</summary>

Defined only for $i > k$ at step $k$: it is the current entry in row $i$, column $k$ divided by the pivot $u_{kk}$ of that step. Do not confuse $\ell_{ik}$ with the original matrix entry $a_{ik}$, because earlier steps $1, \dots, k - 1$ have already updated row $i$.

</details>

<details class="nb-fold" markdown="1">
<summary>$y$ — intermediate vector, not a coordinate</summary>

In the two-step solve $Ly = b$ then $Ux = y$, $y = L^{-1}b \in \mathbb{R}^{n}$ is the right-hand side after forward elimination. In the $2 \times 2$ scalar equations written below, the two components of $x$ are also called $x$ and $y$, which is distinct from this vector $y$.

</details>

<details class="nb-fold" markdown="1">
<summary>$A$ nonsingular and zero-free pivots</summary>

Nonsingularity guarantees a unique solution $x = A^{-1}b$, but $A = LU$ without row swaps is a stronger requirement: every leading principal submatrix must be nonsingular so no pivot $u_{kk}$ vanishes. Section 2 removes that restriction with row permutations.

</details>

</details>

</details>

Take the book's system $4x + y = 1$, $x + 3y = 2$. Subtract $\tfrac14$ of row 1
from row 2: the second row becomes $\tfrac{11}{4}y = \tfrac74$. Keep the
multiplier $\ell_{21} = \tfrac14$ and the reduced rows, and you have

$$
\begin{pmatrix} 4 & 1 \\ 1 & 3 \end{pmatrix}
= \underbrace{\begin{pmatrix} 1 & 0 \\ 0.25 & 1 \end{pmatrix}}_{L}
\underbrace{\begin{pmatrix} 4 & 1 \\ 0 & 2.75 \end{pmatrix}}_{U}.
$$

Elimination step $k$ is left-multiplication by a unit lower-triangular matrix
holding the multipliers $-\ell_{ik}$; its inverse flips their signs, and the
product of the inverses is $L$. So elimination *is* the factorisation $A = LU$,
and solving is two triangular sweeps: $Ly = b$ forward, then $Ux = y$ backward.
Here $x = (0.090909, 0.636364) = (1/11,\ 7/11).$

**Cost.** Step $k$ updates the trailing $(n-k) \times (n-k)$ block, one
multiply-add per entry, so the total is

$$
\sum_{k=1}^{n-1} (n-k)^2 = \frac{(n-1)\,n\,(2n-1)}{6} \approx \frac{n^3}{3}
$$

multiply-adds ($\tfrac23 n^3$ flops). Each triangular solve is about $n^2/2$. The
factorisation is the expensive part, and once it exists every further right-hand
side is cheap.

<!-- table:cards -->

| $n$ | multiply-adds in elimination | $n^3/3$ | ratio |
|---|---|---|---|
| 50 | 40,425 | 41,667 | 0.970 |

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-fd0ce97af8" data-nb-payload="{&quot;id&quot;:&quot;pred-fd0ce97af8&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m03 §1&quot;}" markdown="1">

**Predict first.** Doubling $n$ multiplies the work of the factorisation by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-fd0ce97af8" value="0"><span>4</span></label>
  <label class="nb-option"><input type="radio" name="pred-fd0ce97af8" value="1"><span>2</span></label>
  <label class="nb-option"><input type="radio" name="pred-fd0ce97af8" value="2"><span>8</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the triangular solves, $n^2/2$ each. The factorisation is cubic.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Linear growth would mean a fixed cost per unknown, but step $k$ touches $(n-k)^2$ entries.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The work is about $n^3/3$, so the factor is $2^3$. On log–log axes the slope is 3.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 8.** The work is about $n^3/3$, so the factor is $2^3$. On log–log axes the slope is 3.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-fd0ce97af8" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="multiply-adds against n"><line x1="193.7" y1="34" x2="193.7" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="193.7" y="260" text-anchor="middle" font-size="13" class="text-ink">10¹</text><line x1="365.0" y1="34" x2="365.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="365.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10²</text><line x1="536.2" y1="34" x2="536.2" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="536.2" y="260" text-anchor="middle" font-size="13" class="text-ink">10³</text><line x1="74" y1="230.9" x2="538" y2="230.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="234.9" text-anchor="end" font-size="13" class="text-ink">10⁰</text><line x1="74" y1="187.4" x2="538" y2="187.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="191.4" text-anchor="end" font-size="13" class="text-ink">10²</text><line x1="74" y1="144.0" x2="538" y2="144.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="148.0" text-anchor="end" font-size="13" class="text-ink">10⁴</text><line x1="74" y1="100.6" x2="538" y2="100.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="104.6" text-anchor="end" font-size="13" class="text-ink">10⁶</text><line x1="74" y1="57.2" x2="538" y2="57.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="61.2" text-anchor="end" font-size="13" class="text-ink">10⁸</text><polyline points="74.0,230.9 125.6,206.0 177.1,184.3 228.7,163.7 280.2,143.6 331.8,123.8 383.3,104.1 434.9,84.4 486.4,64.8 538.0,45.2" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">counted</text><polyline points="74.0,221.6 125.6,202.0 177.1,182.4 228.7,162.8 280.2,143.2 331.8,123.6 383.3,104.0 434.9,84.4 486.4,64.8 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">n³/3</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">n</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">multiply-adds</text></svg>
</div>

At your $n = 50$: 40,425 multiply-adds; at $2n = 100$: 328,350, a factor of 8.12.

The two lines merge: the lower-order terms vanish by $n \approx 100$. This is the bill M02's Newton method pays every step with a dense Jacobian: one factorisation of $J$, then two triangular solves for $J\,\delta = -F$. `np.linalg.solve` is LAPACK's `gesv`, LU with partial pivoting; `scipy.linalg.lu_factor` and `lu_solve` split the two parts so a factor can be reused.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When LU factorisation breaks</summary>

- **Assumes:** every pivot $u_{kk}$ met on the way is non-zero, which holds for a non-singular matrix once rows may be swapped
- **When it fails:** a zero pivot stops elimination without row swaps even when $A$ is invertible (try $\begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix}$), and a dense factor of a large sparse matrix fills in and runs out of memory
- **Check:** the factor reports its pivots; `scipy.linalg.lu_factor` warns on an exactly zero one

</details>

## 2. Partial pivoting

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $\delta \in (0, 1)$, the matrix $A(\delta)$ and $b$ below, find $x \in \mathbb{R}^{2}$ with $A(\delta)x = b$ in double precision, by elimination without a row swap and by elimination with partial pivoting ($PA = LU$); compare each computed $\hat x$ with $x$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\delta$ | $\{10^{-20}, \dots, 10^{-1}\}$ | the (1, 1) entry, the first pivot without a swap; the slider sets $\delta = 10^{k}$ |
| $A(\delta)$ | $\mathbb{R}^{2 \times 2}$ | $\begin{pmatrix} \delta & 1 \\ 1 & 1 \end{pmatrix}$, nonsingular for $\delta \ne 1$ |
| $b$ | $\mathbb{R}^{2}$ | the data, $(1, 2)$ |
| $x,\ \hat x$ | $\mathbb{R}^{2}$ | the exact solution and the computed one |
| $P$ | $\{0, 1\}^{2 \times 2}$ | a permutation matrix: the row swaps partial pivoting chooses |
| $L,\ U$ | $\mathbb{R}^{2 \times 2}$ | the triangular factors, as in §1; $u_{22}$ is the second pivot |
| $y_2$ | $\mathbb{R}$ | the second entry of the forward sweep's $y$ |
| $\kappa_\infty(A)$ | $[1, \infty)$ | $\lVert A \rVert_\infty \lVert A^{-1} \rVert_\infty$, with $\lVert \cdot \rVert_\infty$ the largest absolute row sum |
| $\rho$ | $\mathbb{R}_{>0}$ | the growth factor $\max_{ij} \lvert u_{ij} \rvert / \max_{ij} \lvert a_{ij} \rvert$ |
| $\epsilon$ | $\mathbb{R}_{>0}$ | machine epsilon for doubles, $2^{-52} \approx 2.2 \times 10^{-16}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Choosing $\delta \in (0, 1)$ via the slider fixes the dimensionless matrix $A(\delta) \in \mathbb{R}^{2 \times 2}$, which together with $b = (1, 2) \in \mathbb{R}^{2}$ defines the exact solution $x \in \mathbb{R}^{2}$ of $A(\delta)x = b$. Elimination without swaps and elimination with partial pivoting ($PA = LU$, where $P$ records row swaps) each produce triangular factors $L, U$, a forward-sweep entry $y_2$, and a floating-point solution $\hat x \in \mathbb{R}^{2}$ computed in double precision (spacing scale $\epsilon$). Comparing $\hat x$ against $x$ alongside $\kappa_\infty(A)$ and the growth factor $\rho$ separates how sensitive the linear system is from how much intermediate numbers grow during factorisation.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$P$ — permutation matrix</summary>

A matrix in $\{0, 1\}^{2 \times 2}$ with exactly one $1$ in each row and column, formed by reordering the rows of the identity matrix. Multiplying on the left ($PA = LU$) reorders the equations before elimination, so the same permutation must be applied to the right-hand side ($Ly = Pb$); $P^{\mathsf T} = P^{-1}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa_\infty(A)$ — infinity-norm condition number</summary>

Defined as $\lVert A \rVert_\infty \lVert A^{-1} \rVert_\infty \ge 1$, where the matrix $\infty$-norm is the maximum absolute row sum $\max_i \sum_j \lvert a_{ij} \rvert$. It is a property of $A(\delta)$ alone, independent of whether rows are swapped, and is dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>$\rho$ — growth factor</summary>

The dimensionless ratio $\max_{ij} \lvert u_{ij} \rvert / \max_{ij} \lvert a_{ij} \rvert$ comparing the largest entry created in $U$ with the largest entry of $A$. Unlike $\kappa_\infty(A)$, it depends on the pivoting strategy and measures element amplification inside elimination.

</details>

<details class="nb-fold" markdown="1">
<summary>$\delta$ vs $\epsilon$ — two small parameters</summary>

$\delta = 10^{k}$ is the configurable $(1, 1)$ entry of $A(\delta)$, whereas $\epsilon = 2^{-52} \approx 2.2 \times 10^{-16}$ is the fixed double-precision unit spacing at $1$. The slider lets $\delta$ cross $\epsilon$ so you can compare behaviour on both sides of floating-point precision.

</details>

</details>

</details>

Solve

$$
\begin{pmatrix} \delta & 1 \\ 1 & 1 \end{pmatrix} x = \begin{pmatrix} 1 \\ 2 \end{pmatrix},
\qquad x = \Big(\tfrac{1}{1-\delta},\ \tfrac{1-2\delta}{1-\delta}\Big) \approx (1, 1).
$$

The matrix is as well conditioned as matrices get: $\kappa_\infty = 4$ for every
small $\delta$. Eliminate without swapping rows. The multiplier is $1/\delta$, so

$$
u_{22} = 1 - \tfrac{1}{\delta}, \qquad y_2 = 2 - \tfrac{1}{\delta}, \qquad
x_2 = y_2 / u_{22}, \qquad x_1 = (1 - x_2)/\delta .
$$

Once $1/\delta$ exceeds $1/\epsilon$, both $1 - 1/\delta$ and $2 - 1/\delta$ round to
$-1/\delta$: the second row's own entries have been swamped. Before that point,
$1 - x_2$ is M01's cancellation (two numbers near 1) divided by a tiny $\delta$, the
same shape as the difference quotient's round-off floor.

**Partial pivoting** swaps rows so the pivot is the largest entry in its column.
Here the multiplier becomes $\delta$, $u_{22} = 1 - \delta$, and nothing is
swamped. Every multiplier is at most 1 in size, which keeps the **growth factor**
$\rho = \max|u_{ij}| / \max|a_{ij}|$ small, and the error bound of elimination is a
modest multiple of $\rho\,\epsilon$.

<!-- table:cards -->

| $\delta$ | $\kappa_\infty(A)$ | method | $\hat x$ | relative error | growth $\rho$ |
|---|---|---|---|---|---|
| $10^{-4}$ | 4.000 | no swap | (1.0001000100, 0.9998999900) | 2.81e-13 | 1.0e+04 |
| | | partial pivoting | (1.0001000100, 0.9998999900) | 2.22e-16 | 1.0e+00 |

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-ba32fb0d59" data-nb-payload="{&quot;id&quot;:&quot;pred-ba32fb0d59&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03 §2&quot;}" markdown="1">

**Predict first.** At $\delta = 10^{-20}$, elimination without a row swap returns $x_1 =$

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-ba32fb0d59" value="0"><span>1, correct to about 16 digits</span></label>
  <label class="nb-option"><input type="radio" name="pred-ba32fb0d59" value="1"><span>0, although the true value is about 1</span></label>
  <label class="nb-option"><input type="radio" name="pred-ba32fb0d59" value="2"><span>inf or nan: dividing by 1e-20 overflows</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is what partial pivoting returns. Without the swap, $u_{22}$ and $y_2$ both round to $-10^{20}$, so $x_2 = 1$ exactly and $1 - x_2 = 0$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$x_2$ comes out as exactly 1, then $x_1 = (1 - 1)/\delta = 0$. A perfectly conditioned problem, and a 100 per cent error: the algorithm's fault.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$10^{20}$ is far from the overflow threshold near $10^{308}$. Nothing overflows; the digits are lost to rounding first.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 0, although the true value is about 1.** $x_2$ comes out as exactly 1, then $x_1 = (1 - 1)/\delta = 0$. A perfectly conditioned problem, and a 100 per cent error: the algorithm's fault.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-ba32fb0d59" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="relative error against pivot δ"><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻²⁰</text><line x1="440.3" y1="34" x2="440.3" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="440.3" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="342.6" y1="34" x2="342.6" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="342.6" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹²</text><line x1="244.9" y1="34" x2="244.9" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="244.9" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁸</text><line x1="147.3" y1="34" x2="147.3" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="147.3" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="241.7" x2="538" y2="241.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="245.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁸</text><line x1="74" y1="198.2" x2="538" y2="198.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="202.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁴</text><line x1="74" y1="154.8" x2="538" y2="154.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="158.8" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="111.3" x2="538" y2="111.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="115.3" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="67.8" x2="538" y2="67.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="71.8" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,213.4 98.4,201.9 122.8,194.4 147.3,182.5 171.7,170.2 196.1,168.4 220.5,147.1 244.9,136.3 269.4,128.0 293.8,123.1 318.2,123.1 342.6,96.7 367.1,84.2 391.5,79.7 415.9,79.7 440.3,45.1 464.7,46.1 489.2,46.1 513.6,46.1 538.0,46.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">no swap</text><polyline points="74.0,230.9 98.4,216.3 122.8,230.9 147.3,216.2 171.7,230.9 196.1,216.2 220.5,230.9 244.9,216.2 269.4,230.9 293.8,230.9 318.2,230.9 342.6,230.9 367.1,216.2 391.5,230.9 415.9,216.2 440.3,216.2 464.7,230.9 489.2,230.9 513.6,230.9 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">partial pivoting</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">pivot δ</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">relative error</text></svg>
</div>

Without the swap the error grows like $\epsilon/\delta$ and reaches 100 per cent once $\delta < \epsilon$; with it, the error stays at rounding level (points on the floor are exact). The matrix never changed its condition number. This is the one failure in this notebook that a better algorithm removes.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When partial pivoting breaks</summary>

- **Assumes:** the growth factor $\rho = \max|u_{ij}| / \max|a_{ij}|$ stays modest
- **When it fails:** it can reach $2^{n-1}$ (Wilkinson's example: 1 on the diagonal and in the last column, $-1$ below the diagonal), though it is rare in practice
- **Check:** compute $\rho$ from `scipy.linalg.lu`; a large one says the backward error may be large too

</details>

## 3. The condition number: a small residual is not a small error

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a nonsingular $A \in \mathbb{R}^{n \times n}$, data $b \in \mathbb{R}^{n} \setminus \{0\}$ and a computed $\hat x \in \mathbb{R}^{n}$, bound the relative error $\lVert \hat x - x \rVert / \lVert x \rVert$ of $\hat x$ against $x = A^{-1}b$ by a quantity computable from $\hat x$; then measure both on the Hilbert matrices $H_n$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\{2, 3, \dots, 12\}$ | the order, set by the slider |
| $A$ | $\mathbb{R}^{n \times n}$ | the matrix, nonsingular |
| $b,\ x$ | $\mathbb{R}^{n}$ | the data and the exact solution $x = A^{-1}b$, not computable |
| $\hat x$ | $\mathbb{R}^{n}$ | the solution the solver returned |
| $r$ | $\mathbb{R}^{n}$ | the residual $b - A\hat x$, computable |
| $\lVert \cdot \rVert$ | $\mathbb{R}^{n} \to [0, \infty)$ | a vector norm, and on matrices the norm it induces, $\lVert A \rVert = \max_{v \ne 0} \lVert Av \rVert / \lVert v \rVert$; the table uses the 2-norm |
| $\kappa(A)$ | $[1, \infty)$ | the condition number $\lVert A \rVert\,\lVert A^{-1} \rVert$; $\kappa_2$ in the 2-norm |
| $\sigma_{\max},\ \sigma_{\min}$ | $(0, \infty)$ | the largest and smallest singular values of $A$ |
| $H_n$ | $\mathbb{R}^{n \times n}$ | the Hilbert matrix, $(H_n)_{ij} = 1/(i + j - 1)$ for $i, j \in \{1, \dots, n\}$; symmetric positive definite |
| $\mathbf 1$ | $\mathbb{R}^{n}$ | the vector of ones; the test takes $b = H_n \mathbf 1$, rounded to doubles |
| $\epsilon$ | $\mathbb{R}_{>0}$ | machine epsilon for doubles, $2^{-52} \approx 2.2 \times 10^{-16}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given a nonsingular matrix $A \in \mathbb{R}^{n \times n}$ and nonzero data $b \in \mathbb{R}^{n}$, a solver returns $\hat x \in \mathbb{R}^{n}$ in place of the unknown exact solution $x = A^{-1}b$. From $\hat x$ alone you can compute the residual $r = b - A\hat x \in \mathbb{R}^{n}$, and an induced matrix norm $\lVert \cdot \rVert$ together with $\kappa(A) = \lVert A \rVert \lVert A^{-1} \rVert$ links the computable relative residual $\lVert r \rVert / \lVert b \rVert$ to the uncomputable relative error $\lVert \hat x - x \rVert / \lVert x \rVert$. The experiment evaluates both ratios on the dimensionless Hilbert family $H_n$ with $b = H_n \mathbf 1$ as the order $n$ varies from $2$ to $12$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$r$ vs $x - \hat x$ — residual against error</summary>

The residual $r = b - A\hat x$ lives in the data space (same units as $b$) and can always be computed once $\hat x$ is known. The error $x - \hat x$ lives in the solution space (same units as $x$) and cannot be computed without knowing $x$; they are linked by $r = A(x - \hat x)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lVert \cdot \rVert$ — vector norm and induced matrix norm</summary>

The same notation denotes a norm on $\mathbb{R}^{n}$ and its operator norm $\lVert A \rVert = \max_{v \ne 0} \lVert Av \rVert / \lVert v \rVert$ on $\mathbb{R}^{n \times n}$, ensuring submultiplicativity $\lVert Av \rVert \le \lVert A \rVert \lVert v \rVert$. In the 2-norm, $\lVert A \rVert_2 = \sigma_{\max}$ and $\lVert A^{-1} \rVert_2 = 1 / \sigma_{\min}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa(A)$ and $\sigma<em>{\max}, \sigma</em>{\min}$ — condition number</summary>

$\kappa(A) = \lVert A \rVert \lVert A^{-1} \rVert \in [1, \infty)$ is dimensionless and depends on the chosen norm, with $\kappa_2(A) = \sigma_{\max} / \sigma_{\min}$ in the 2-norm. Because $A$ is nonsingular, $\sigma_{\min} > 0$, so $\kappa_2(A)$ is finite, though it can be arbitrarily large.

</details>

<details class="nb-fold" markdown="1">
<summary>$H_n$ and $\mathbf 1$ — the Hilbert test family</summary>

$(H_n)_{ij} = 1 / (i + j - 1)$ uses 1-based indices $i, j \in \{1, \dots, n\}$, giving a symmetric positive definite matrix whose entries are exact rationals that mostly round when stored as doubles. Taking $b = H_n \mathbf 1$ in doubles means the exact solution of the stored floating-point system already differs slightly from $\mathbf 1$.

</details>

</details>

</details>

Let $x$ solve $Ax = b$ and let $\hat x$ be what came back. The **residual**
$r = b - A\hat x$ is computable; the **error** $x - \hat x$ is not, since it needs
$x$. Subtract $A\hat x = b - r$ from $Ax = b$:

$$
x - \hat x = A^{-1} r \;\Rightarrow\; \|x - \hat x\| \le \|A^{-1}\|\,\|r\|,
\qquad \|b\| \le \|A\|\,\|x\| \;\Rightarrow\; \frac{1}{\|x\|} \le \frac{\|A\|}{\|b\|}.
$$

Multiply the two:

$$
\frac{\|\hat x - x\|}{\|x\|} \le \underbrace{\|A\|\,\|A^{-1}\|}_{\kappa(A)}\,
\frac{\|r\|}{\|b\|}.
$$

This is M01's $\kappa(x) = |x f'(x)/f(x)|$ grown up: the worst-case amplification of
a relative perturbation, owned by the problem. In the 2-norm
$\kappa_2 = \sigma_{\max}/\sigma_{\min}$, and with rounding-level data the relative
error is about $\kappa\epsilon$: you lose about $\log_{10}\kappa$ of the 16 digits.

The **Hilbert matrix** $H_{ij} = 1/(i+j-1)$ is the classic ill-conditioned family.
Take $b = H\mathbf 1$, solve with `np.linalg.solve`, and measure against the exact
solution of the *stored* system, computed in rational arithmetic, so both the
residual and the error below are free of rounding.

:::figure nb-m03-pivot

<!-- table:cards -->

| $n$ | $\kappa_2(H)$ | $\|r\|/\|b\|$ | relative error | bound $\kappa\|r\|/\|b\|$ | rounding $H, b$ alone moved $x$ by |
|---|---|---|---|---|---|
| 8 | 1.53e+10 | 1.57e-16 | 2.12e-09 | 2.39e-06 | 7.0e-08 |

The last column compares the exact solution of the stored system with $\mathbf 1$,
the solution before $H$ and $b$ were rounded to doubles. That loss happened before
the solver ran: M01's "the loss belongs to the question".

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-b500b3d52b" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="relative size against Hilbert order n"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">7</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">9.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">12</text><line x1="74" y1="233.7" x2="538" y2="233.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="237.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁷</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹³</text><line x1="74" y1="146.3" x2="538" y2="146.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="150.3" text-anchor="end" font-size="13" class="text-ink">10⁻⁹</text><line x1="74" y1="102.5" x2="538" y2="102.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="106.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="58.8" x2="538" y2="58.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="62.8" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><polyline points="74.0,224.3 120.4,228.8 166.8,230.9 213.2,225.8 259.6,222.0 306.0,223.4 352.4,220.6 398.8,227.4 445.2,220.9 491.6,225.6 538.0,222.3" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">residual</text><polyline points="74.0,223.9 120.4,211.4 166.8,191.4 213.2,187.1 259.6,159.5 306.0,142.9 352.4,142.7 398.8,113.9 445.2,94.2 491.6,84.6 538.0,71.0" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="176" y1="16" x2="198" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="204" y="20" font-size="13" class="text-ink">error</text><polyline points="74.0,210.3 120.4,199.1 166.8,185.1 213.2,163.7 259.6,143.6 306.0,128.5 352.4,109.3 398.8,99.6 445.2,76.5 491.6,64.8 538.0,45.1" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="254" y1="16" x2="276" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="282" y="20" font-size="13" class="text-ink">bound</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">Hilbert order n</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">relative size</text></svg>
</div>

At $n = 12$: relative residual 1.1e-16, relative error 7.8e-03, bound 1.8e+00. The residual is flat at rounding level for every $n$; the error climbs with $\kappa$ and stays under the bound. Both are measured in exact arithmetic, so nothing here is a rounded zero. We stop at 12, where $\kappa$ has passed $1/\epsilon$: beyond it $\kappa$ of the stored matrix is no longer the $\kappa$ of the Hilbert matrix.

</details>

</div>

> **Watch out.** Accepting a solve because its residual is small.
>
> On $H_{12}$ the residual is 1.1e-16 of $\|b\|$ and the error is 7.8e-03 of $\|x\|$. The residual measures how well $\hat x$ satisfies the equation; the condition number converts that into how close it is to the answer. A residual alone is a statement about the solver, not the answer.
>
> **Check:** multiply the relative residual by $\kappa$ (`np.linalg.cond`). If the product is not small, the residual has promised nothing.

<details class="nb-breaks" markdown="1">
<summary>When the error bound breaks</summary>

- **Assumes:** you know $\kappa(A)$ in the norm you measure the error in
- **When it fails:** $\kappa$ needs $\|A^{-1}\|$; beyond $\kappa \approx 1/\epsilon$ it is no longer well defined in doubles: for the Hilbert matrix of order 13 the exact $\kappa_2$ is $5.6 \times 10^{17}$, the copy rounded to doubles has $2.2 \times 10^{18}$, and numpy reports $4.7 \times 10^{17}$
- **Check:** `np.linalg.cond`, or a LAPACK estimate from the factors; treat $\kappa\epsilon$ near 1 as no digits

</details>

## 4. Backward stability

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a nonsingular $A \in \mathbb{R}^{n \times n}$, $b \in \mathbb{R}^{n} \setminus \{0\}$ and a computed $\hat x \in \mathbb{R}^{n} \setminus \{0\}$, find the smallest relative perturbation $(\Delta A, \Delta b)$ of the data for which $\hat x$ is an exact solution, and relate it to the forward error $\lVert \hat x - x \rVert / \lVert x \rVert$; compare an LU solve with $\hat x = \mathrm{inv}(A)\,b$ on $H_n$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\{2, 3, \dots, 12\}$ | the order, set by the slider |
| $A,\ b$ | $\mathbb{R}^{n \times n},\ \mathbb{R}^{n}$ | the data, as in §3 |
| $x,\ \hat x$ | $\mathbb{R}^{n}$ | the exact solution $A^{-1}b$ and the computed one |
| $r$ | $\mathbb{R}^{n}$ | the residual $b - A\hat x$ |
| $\Delta A,\ \Delta b$ | $\mathbb{R}^{n \times n},\ \mathbb{R}^{n}$ | perturbations of the data with $(A + \Delta A)\hat x = b + \Delta b$ |
| $\varepsilon$ | $[0, \infty)$ | a relative size: $\lVert \Delta A \rVert \le \varepsilon \lVert A \rVert$ and $\lVert \Delta b \rVert \le \varepsilon \lVert b \rVert$ |
| $\eta(\hat x)$ | $[0, \infty)$ | the backward error: the least such $\varepsilon$ |
| $\kappa(A)$ | $[1, \infty)$ | $\lVert A \rVert\,\lVert A^{-1} \rVert$, the 2-norm in the table |
| $\mathrm{fl}$ | $\mathbb{R} \to \mathbb{F}$ | rounding to the nearest double; $\mathbb{F} \subset \mathbb{R}$ is the set of doubles |
| $\delta$ | $\mathbb{R}$ | the relative rounding error of one operation, $\lvert \delta \rvert \le \epsilon / 2$ |
| $H_n$ | $\mathbb{R}^{n \times n}$ | the Hilbert matrix of §3, with $b = H_n \mathbf 1$ |
| $\epsilon$ | $\mathbb{R}_{>0}$ | machine epsilon for doubles, $2^{-52}$; not the $\varepsilon$ above |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given the linear system $Ax = b$ and a nonzero computed solution $\hat x \in \mathbb{R}^{n}$, backward error analysis asks for perturbations $(\Delta A, \Delta b) \in \mathbb{R}^{n \times n} \times \mathbb{R}^{n}$ so that $(A + \Delta A)\hat x = b + \Delta b$ holds exactly. Measuring their relative size by $\varepsilon \ge 0$ yields the backward error $\eta(\hat x)$ as the smallest admissible $\varepsilon$, computed directly from the residual $r = b - A\hat x$ and norms of $A$, $b$, and $\hat x$. Combining the algorithm-owned $\eta(\hat x)$ with the problem-owned $\kappa(A)$ bounds the forward error $\lVert \hat x - x \rVert / \lVert x \rVert$, which the experiment compares for `solve` and `inv(A) @ b` on the dimensionless family $H_n$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\varepsilon$ vs $\epsilon$ — perturbation bound against machine epsilon</summary>

$\varepsilon \ge 0$ is a dummy variable ranging over candidate relative perturbation sizes such that $\lVert \Delta A \rVert \le \varepsilon \lVert A \rVert$ and $\lVert \Delta b \rVert \le \varepsilon \lVert b \rVert$. $\epsilon = 2^{-52}$ is the fixed double-precision machine epsilon; an algorithm is backward stable when $\eta(\hat x)$ stays a modest multiple of $\epsilon$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\eta(\hat x)$ — backward error</summary>

Defined as the minimum feasible $\varepsilon$ over all $(\Delta A, \Delta b)$ making $\hat x$ an exact solution; it is dimensionless and requires $\hat x \ne 0$ (and $b \ne 0$ for relative scaling). Do not confuse $\eta(\hat x)$ with the relative residual $\lVert r \rVert / \lVert b \rVert$, which only perturbs $b$ and omits the $\lVert A \rVert \lVert \hat x \rVert$ term in the denominator.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta A$ and $\Delta b$ — data perturbations</summary>

$\Delta A \in \mathbb{R}^{n \times n}$ carries the units of $A$ and $\Delta b \in \mathbb{R}^{n}$ carries the units of $b$, so the ratios $\lVert \Delta A \rVert / \lVert A \rVert$ and $\lVert \Delta b \rVert / \lVert b \rVert$ are dimensionless. They are a thought-experiment device: they need not be the actual rounding errors made during execution.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathrm{fl}$ and $\delta$ — floating-point rounding model</summary>

$\mathrm{fl} : \mathbb{R} \to \mathbb{F}$ rounds a real number to its nearest IEEE 754 double in $\mathbb{F} \subset \mathbb{R}$, satisfying $\mathrm{fl}(z) = z(1 + \delta)$ with $\lvert \delta \rvert \le \epsilon / 2$ (away from overflow and underflow). This $\delta$ is a per-operation rounding error, not the $(1, 1)$ pivot of §2.

</details>

</details>

</details>

§3 split the error into two factors. The algorithm owns $\|r\|/\|b\|$, the problem
owns $\kappa$. Make the algorithm's share precise: the **backward error** of
$\hat x$ is the smallest relative change to the data that $\hat x$ solves exactly.
For perturbations of both $A$ and $b$ it has a closed form (Rigal and Gaches):

$$
\eta(\hat x) = \min\{\varepsilon : (A + \Delta A)\hat x = b + \Delta b,\
\|\Delta A\| \le \varepsilon\|A\|,\ \|\Delta b\| \le \varepsilon\|b\|\}
= \frac{\|r\|}{\|A\|\,\|\hat x\| + \|b\|}.
$$

An algorithm is **backward stable** if $\eta$ is a modest multiple of $\epsilon$ for
every input. You met the idea in M01 without the name: a correctly rounded
$\mathrm{fl}(a + b) = (a + b)(1 + \delta)$ is the *exact* sum of
$a(1+\delta)$ and $b(1+\delta)$. Then perturbation theory finishes the job: when
$\kappa\eta < 1$,

$$
\frac{\|\hat x - x\|}{\|x\|} \le \frac{2\kappa\eta}{1 - \kappa\eta}
\approx 2\kappa\eta .
$$

Forward error $\approx$ condition number $\times$ backward error. LU with partial
pivoting is backward stable in practice ($\rho$ small). Multiplying by a computed
inverse is not, even though $A^{-1}$ itself is computed well. Move $n$ and compare.

<!-- table:cards -->

| $n = 10$ | backward error $\eta$ | forward error | $\kappa\eta$ | $\kappa\epsilon$ |
|---|---|---|---|---|
| `np.linalg.solve(H, b)` | 6.9e-17 | 5.8e-05 | 1.1e-03 | 3.6e-03 |
| `np.linalg.inv(H) @ b` | 1.6e-05 | 2.4e-03 | 2.5e+08 | |

$\kappa_2(H_{10}) = 1.6 \times 10^{13}$. Where $\kappa\eta \ge 1$ the
bound says nothing; the inverse's forward error can still sit near $\kappa\epsilon$,
which is why the defect goes unnoticed. Backward stability is the stronger promise:
the answer is the exact answer to data you could have been given.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="backward error η against Hilbert order n"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">7</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">9.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">12</text><line x1="74" y1="239.6" x2="538" y2="239.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="243.6" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁸</text><line x1="74" y1="191.1" x2="538" y2="191.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="195.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁴</text><line x1="74" y1="142.5" x2="538" y2="142.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="146.5" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="93.9" x2="538" y2="93.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="97.9" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="45.3" x2="538" y2="45.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="49.3" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,220.8 120.4,225.9 166.8,228.2 213.2,222.6 259.6,218.5 306.0,220.1 352.4,217.0 398.8,224.6 445.2,217.3 491.6,222.7 538.0,219.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">LU solve</text><polyline points="74.0,230.9 120.4,197.3 166.8,183.9 213.2,178.5 259.6,159.7 306.0,134.8 352.4,117.0 398.8,94.7 445.2,79.4 491.6,65.7 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="176" y1="16" x2="198" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="204" y="20" font-size="13" class="text-ink">inverse times b</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">Hilbert order n</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">backward error η</text></svg>
</div>

> **Watch out.** Writing `x = inv(A) @ b`.
>
> At $n = 12$ the inverse's backward error is 1.0e-02 against LU's 5.0e-17 (the dashed line is $\epsilon$). Inversion also costs about $n^3$ multiply-adds against LU's $n^3/3$. The inverse is useful when you need its entries; to apply it, solve.
>
> **Check:** compute $\eta$ for your answer. Near $\epsilon$, the solver did its job and any remaining error is $\kappa$'s.

<details class="nb-breaks" markdown="1">
<summary>When backward stability breaks</summary>

- **Assumes:** the answer is judged by the data it exactly solves, and that data was itself only known to about $\epsilon$
- **When it fails:** a backward-stable answer to an ill-conditioned problem can still be wrong in every digit; stability bounds the algorithm's share, not the problem's
- **Check:** compute $\eta = \|r\| / (\|A\|\|\hat x\| + \|b\|)$; near $\epsilon$ means the solver did its job

</details>

## 5. Least squares: normal equations against QR

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $A \in \mathbb{R}^{m \times (d+1)}$ with $m > d + 1$ and full column rank, and $b \in \mathbb{R}^{m}$, find $x^* = \arg\min_{x \in \mathbb{R}^{d+1}} \lVert Ax - b \rVert_2$, once through the normal equations and once through $A = QR$; compare each computed $\hat x$ with $x^*$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $m$ | $\mathbb{N}$ | the number of data points, $m = 50$ |
| $d$ | $\{1, 2, \dots, 15\}$ | the polynomial degree, set by the slider |
| $t_i$ | $[0, 1]$ | the sample points, equally spaced, $i \in \{1, \dots, m\}$ |
| $A$ | $\mathbb{R}^{m \times (d+1)}$ | the Vandermonde matrix $A_{ij} = t_i^{\,j}$, $j \in \{0, \dots, d\}$; full column rank |
| $b$ | $\mathbb{R}^{m}$ | the data, $b = A\mathbf 1$, so the fit is exact |
| $x,\ x^*,\ \hat x$ | $\mathbb{R}^{d+1}$ | the coefficients, the minimiser ($x^* = \mathbf 1$) and a computed one |
| $A^{\mathsf T}A$ | $\mathbb{R}^{(d+1) \times (d+1)}$ | the Gram matrix of the normal equations, symmetric positive definite |
| $Q$ | $\mathbb{R}^{m \times (d+1)}$ | orthonormal columns, $Q^{\mathsf T}Q = I$ |
| $R$ | $\mathbb{R}^{(d+1) \times (d+1)}$ | upper-triangular and nonsingular |
| $U$ | $\mathbb{R}^{m \times (d+1)}$ | orthonormal columns: the left factor of the thin SVD $A = U\Sigma V^{\mathsf T}$ |
| $\Sigma,\ V$ | $\mathbb{R}^{(d+1) \times (d+1)}$ | $\Sigma = \mathrm{diag}(\sigma_1, \dots, \sigma_{d+1})$ with $\sigma_1 \ge \dots \ge \sigma_{d+1} > 0$; $V$ orthogonal |
| $\kappa(\cdot)$ | $[1, \infty)$ | the 2-norm condition number $\sigma_{\max} / \sigma_{\min}$ of a matrix of full column rank |
| $\theta$ | $[0, \pi/2]$ | the angle between $b$ and the range of $A$; here $\theta = 0$ |
| $\epsilon$ | $\mathbb{R}_{>0}$ | machine epsilon for doubles, $2^{-52}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Sampling $m = 50$ points $t_i \in [0, 1]$ and choosing a degree $d \in \{1, \dots, 15\}$ builds the tall Vandermonde matrix $A \in \mathbb{R}^{m \times (d+1)}$ of full column rank, which maps polynomial coefficients $x \in \mathbb{R}^{d+1}$ to fitted values $Ax \in \mathbb{R}^{m}$. With data $b = A\mathbf 1 \in \mathbb{R}^{m}$, the exact minimiser of $\lVert Ax - b \rVert_2$ is $x^* = \mathbf 1$ (angle $\theta = 0$). Two factorisations produce computed coefficients $\hat x \in \mathbb{R}^{d+1}$: forming the square Gram matrix $A^{\mathsf T}A$ for the normal equations, or factorising $A = QR$ directly; the thin SVD $A = U\Sigma V^{\mathsf T}$ defines $\kappa(\cdot)$ for comparing their conditioning in double precision ($\epsilon$). All quantities are dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$A$ — Vandermonde matrix of degree $d$</summary>

Has shape $m \times (d + 1)$ because a degree-$d$ polynomial $c_0 + c_1 t + \dots + c_d t^d$ has $d + 1$ coefficients, indexed $j \in \{0, \dots, d\}$ with $A_{ij} = t_i^{\,j}$. Because the $m = 50$ nodes $t_i$ are distinct and $m > d + 1$, $A$ has full column rank $d + 1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$Q$ and $R$ — thin QR factors</summary>

$Q \in \mathbb{R}^{m \times (d+1)}$ is rectangular with orthonormal columns, so $Q^{\mathsf T}Q = I_{d+1}$ (whereas $QQ^{\mathsf T}$ is the $m \times m$ orthogonal projector onto the column space of $A$, not $I_m$). $R \in \mathbb{R}^{(d+1) \times (d+1)}$ is square, upper-triangular, and nonsingular whenever $A$ has full column rank.

</details>

<details class="nb-fold" markdown="1">
<summary>$U$, $\Sigma$, $V$ — thin SVD of a tall matrix</summary>

Like $Q$, $U \in \mathbb{R}^{m \times (d+1)}$ has orthonormal columns ($U^{\mathsf T}U = I_{d+1}$), while $\Sigma = \mathrm{diag}(\sigma_1, \dots, \sigma_{d+1})$ and $V \in \mathbb{R}^{(d+1) \times (d+1)}$ are square with $V^{\mathsf T}V = VV^{\mathsf T} = I_{d+1}$. Do not confuse this $U$ with the upper-triangular factor $U$ of LU in §§1–2.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa(\cdot)$ for a rectangular matrix</summary>

For a tall matrix $A$ of full column rank, $A^{-1}$ does not exist, so $\kappa_2(A)$ is defined via the singular values as $\sigma_{\max} / \sigma_{\min} = \sigma_1 / \sigma_{d+1} \in [1, \infty)$. For a square SPD matrix such as $A^{\mathsf T}A$, this agrees with $\lVert \cdot \rVert_2 \lVert (\cdot)^{-1} \rVert_2$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta$ — residual angle</summary>

The angle in $[0, \pi/2]$ between $b$ and its projection $Ax^*$ onto the column space of $A$, satisfying $\sin\theta = \lVert b - Ax^* \rVert_2 / \lVert b \rVert_2$ (when $b \ne 0$). Setting $b = A\mathbf 1$ makes $\theta = 0$ so the experiment isolates zero-residual behaviour.

</details>

</details>

</details>

Fit a polynomial of degree $d$ to 50 points $t_i$ in $[0, 1]$: the matrix
$A_{ij} = t_i^{\,j}$ is $50 \times (d+1)$, more rules than unknowns, so solve
$\min_x \|Ax - b\|_2$. To isolate the algorithms, take $b = A\mathbf 1$: the fit is
exact and the right coefficients are all ones.

**Normal equations.** The gradient of $\|Ax - b\|^2$ is $2A^\top(Ax - b)$; set it to
zero: $A^\top A x = A^\top b$, a square SPD system for Cholesky. With
$A = U\Sigma V^\top$, $A^\top A = V\Sigma^2 V^\top$, so its singular values are
$\sigma_i^2$ and

$$
\kappa(A^\top A) = \kappa(A)^2 .
$$

Forming $A^\top A$ has already thrown away what a $\kappa^2\epsilon$ error throws
away, however good the solver after it.

**QR.** Write $A = QR$ with orthonormal columns in $Q$. An orthogonal map keeps
lengths, so minimising $\|Ax - b\|$ reduces to $Rx = Q^\top b$, and
$\kappa(R) = \kappa(A)$. Householder QR is backward stable, so the error is
about $\kappa\epsilon$. The price is about twice the flops of the normal equations
when the matrix is tall.

<!-- table:cards -->

| $d$ | $\kappa(A)$ | $\kappa(A^\top A)$ | $\kappa(A)^2$ | normal equations error | QR error |
|---|---|---|---|---|---|
| 6 | 2.0e+04 | 3.9e+08 | 3.9e+08 | 2.7e-09 | 6.1e-14 |

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-3b84a21c14" data-nb-payload="{&quot;id&quot;:&quot;pred-3b84a21c14&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03 §5&quot;}" markdown="1">

**Predict first.** At degree 11, $\kappa(A) = 1.2 \times 10^{8}$. The normal equations' relative error in the coefficients is about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-3b84a21c14" value="0"><span>1e-8, the same as QR</span></label>
  <label class="nb-option"><input type="radio" name="pred-3b84a21c14" value="1"><span>1e-1 or worse: almost every digit is gone</span></label>
  <label class="nb-option"><input type="radio" name="pred-3b84a21c14" value="2"><span>1e-16, because Cholesky is backward stable</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

QR's error is about $\kappa\epsilon$. The normal equations solve a system whose condition number is $\kappa^2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$\kappa^2\epsilon$ is of order 1. Squaring a condition number of $10^8$ uses up all sixteen digits.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Cholesky is backward stable for $A^\top A$, but the forward error is $\kappa(A^\top A)$ times that, and $\kappa(A^\top A) = \kappa(A)^2$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 1e-1 or worse: almost every digit is gone.** $\kappa^2\epsilon$ is of order 1. Squaring a condition number of $10^8$ uses up all sixteen digits.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-3b84a21c14" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="relative error against degree d"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">8</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">11.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">15</text><line x1="74" y1="238.7" x2="538" y2="238.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="242.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁸</text><line x1="74" y1="191.6" x2="538" y2="191.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="195.6" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="144.4" x2="538" y2="144.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="148.4" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="97.2" x2="538" y2="97.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="101.2" text-anchor="end" font-size="13" class="text-ink">10⁰</text><line x1="74" y1="50.1" x2="538" y2="50.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="54.1" text-anchor="end" font-size="13" class="text-ink">10⁶</text><polyline points="74.0,230.9 107.1,205.0 140.3,192.2 173.4,183.7 206.6,172.2 239.7,164.5 272.9,149.1 306.0,140.0 339.1,125.7 372.3,120.8 405.4,104.9 438.6,88.9 471.7,87.4 504.9,91.1 538.0,94.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">normal equations</text><polyline points="74.0,221.5 107.1,215.2 140.3,212.9 173.4,204.0 206.6,196.5 239.7,201.1 272.9,192.9 306.0,181.6 339.1,178.6 372.3,170.1 405.4,161.1 438.6,160.7 471.7,151.3 504.9,151.6 538.0,139.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="240" y1="16" x2="262" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="268" y="20" font-size="13" class="text-ink">QR</text><polyline points="74.0,215.3 74.0,210.3 107.1,209.7 107.1,199.2 140.3,204.0 140.3,187.7 173.4,198.2 173.4,176.1 206.6,192.4 206.6,164.5 239.7,186.5 239.7,152.7 272.9,180.6 272.9,141.0 306.0,174.7 306.0,129.1 339.1,168.8 339.1,117.3 339.1,168.8 339.1,117.3 372.3,162.8 372.3,105.4 405.4,156.8 405.4,93.4 438.6,150.8 438.6,81.4 471.7,144.8 471.7,69.4 504.9,138.8 504.9,57.3 538.0,132.7 538.0,45.1" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="294" y1="16" x2="316" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="322" y="20" font-size="13" class="text-ink">series</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">degree d</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">relative error</text></svg>
</div>

At degree 11 the normal equations miss by 1.1e-01 and QR by 7.5e-09. Each method tracks its dashed line: QR follows $\kappa\epsilon$, the normal equations $\kappa^2\epsilon$. With a non-zero fit residual even QR picks up a $\kappa^2\tan\theta$ term, where $\theta$ is the angle between $b$ and the range of $A$; the normal equations pay $\kappa^2$ whatever $\theta$ is. An error of exactly 0 is drawn at $10^{-17}$, so the log axis can show it.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When QR least squares breaks</summary>

- **Assumes:** $A$ has full column rank and the fit residual is small
- **When it fails:** with rank deficiency $R$ has a near-zero diagonal and the coefficients are arbitrary in the null direction; with a large residual even QR's sensitivity carries a $\kappa^2 \tan\theta$ term
- **Check:** look at $|r_{kk}|$ or the singular values; switch to the SVD when the smallest is near $\epsilon\sigma_1$

</details>

## 6. The SVD shows rank

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $A \in \mathbb{R}^{m \times n}$ and a tolerance $\mathrm{rtol} > 0$, find the numerical rank, the number of singular values $\sigma_i > \mathrm{rtol}\,\sigma_1$, and the left singular vectors of the discarded $\sigma_i$, which name the dependent rows; apply it to the constraint Jacobian $J(t)$, with and without a copied row.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $m,\ n$ | $\mathbb{N}$ | rows (rules) and columns (unknowns); here $n = 3$ and $m \in \{3, 4\}$ |
| $A,\ J(t)$ | $\mathbb{R}^{m \times n}$ | a general matrix, and the example $\begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 1 & 1 & t \end{pmatrix}$, with $(1, 0, 0)$ appended as row 4 when the box is ticked |
| $t$ | $\{10^{-16}, 10^{-15.5}, \dots, 1\}$ | how far row 3 is from the sum of rows 1 and 2; the slider sets $t = 10^{k}$ |
| $U,\ V$ | $O(m),\ O(n)$ | orthogonal matrices of left and right singular vectors, $A = U\Sigma V^{\mathsf T}$ |
| $\Sigma$ | $\mathbb{R}^{m \times n}$ | zero except $\Sigma_{ii} = \sigma_i$ |
| $\sigma_i$ | $[0, \infty)$ | the singular values, $\sigma_1 \ge \sigma_2 \ge \dots \ge \sigma_{\min(m, n)}$ |
| $\kappa_2$ | $[1, \infty]$ | $\sigma_1 / \sigma_n$ for $m \ge n$; infinite when $\sigma_n = 0$ |
| $\mathrm{rtol}$ | $(0, 1)$ | the relative threshold; otkd uses $10^{-10}$ |
| $\operatorname{rank}$ | $\{0, \dots, \min(m, n)\}$ | the number of singular values above the threshold |
| $w$ | $\mathbb{R}^{m}$ | a left singular vector for a discarded $\sigma_i$: $w^{\mathsf T}A \approx 0$, and its nonzero entries are the rows in the dependence |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given any matrix $A \in \mathbb{R}^{m \times n}$ — here the constraint Jacobian $J(t)$ with $n = 3$ unknowns and $m \in \{3, 4\}$ rows controlled by $t$ and the duplicate-row toggle — the full SVD $A = U\Sigma V^{\mathsf T}$ separates orthogonal row and column bases $U \in O(m)$, $V \in O(n)$ from the ordered singular values $\sigma_1 \ge \dots \ge \sigma_{\min(m, n)} \ge 0$ in $\Sigma$. Comparing each $\sigma_i$ against the relative cutoff $\mathrm{rtol}\,\sigma_1$ yields the numerical $\operatorname{rank}$, while $\kappa_2 = \sigma_1 / \sigma_n$ measures conditioning when $m \ge n$. Any discarded singular value comes with a left singular vector $w \in \mathbb{R}^{m}$ (a column of $U$) whose nonzero components identify the dependent rows; all entries in the example are dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$U \in O(m)$ and $V \in O(n)$ — full SVD orthogonal factors</summary>

$O(m)$ is the group of square $m \times m$ orthogonal matrices ($U^{\mathsf T}U = UU^{\mathsf T} = I_m$), and likewise $V \in O(n)$. Unlike the thin SVD of §5, the full SVD keeps all $m$ columns of $U$ even when $m > n$, because the extra columns span the left null space where redundant-row dependencies live.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Sigma$ and $\sigma_i$ — rectangular diagonal matrix and singular values</summary>

$\Sigma \in \mathbb{R}^{m \times n}$ has the same shape as $A$, holding $\sigma_1 \ge \sigma_2 \ge \dots \ge \sigma_{\min(m, n)} \ge 0$ on its main diagonal and zeros elsewhere. Zero singular values are allowed here (unlike §5's full-rank case), signalling exact rank deficiency.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa_2 \in [1, \infty]$ — extended condition number</summary>

Defined as $\sigma_1 / \sigma_n$ for $m \ge n$, with the convention $\kappa_2 = \infty$ when $\sigma_n = 0$ (and $\sigma_1 > 0$). It differs from the truncated ratio $\sigma_1 / \sigma_{\operatorname{rank}}$ computed after discarding singular values below $\mathrm{rtol}\,\sigma_1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathrm{rtol}$ and $\operatorname{rank}$ — numerical rank</summary>

Exact algebraic rank jumps discontinuously at $\sigma_i = 0$, whereas floating-point rounding turns exact zeros into tiny nonzero numbers. Numerical rank counts $\sigma_i > \mathrm{rtol}\,\sigma_1$ using a dimensionless relative threshold (otkd sets $\mathrm{rtol} = 10^{-10}$), so scaling $A$ by any nonzero constant leaves the rank unchanged.

</details>

<details class="nb-fold" markdown="1">
<summary>$w$ — left singular vector for a discarded $\sigma_i$</summary>

A unit column of $U$ paired with a singular value $\sigma_i \le \mathrm{rtol}\,\sigma_1$, or with one of the extra $m - n$ zero rows of $\Sigma$ when $m > n$. Since $w^{\mathsf T}A = \sigma_i v_i^{\mathsf T}$, the linear combination $\sum_{j=1}^{m} w_j A_{j,:}$ is near zero, so the nonzero entries of $w$ pinpoint the rows involved in the dependence.

</details>

</details>

</details>

Every matrix factors as $A = U\Sigma V^\top$ with orthogonal $U, V$ and
$\sigma_1 \ge \sigma_2 \ge \dots \ge 0$ on the diagonal of $\Sigma$. Two facts make
it the diagnostic of last resort. $\kappa_2 = \sigma_1/\sigma_n$, so §3's
condition number is a ratio of singular values. And $\sigma_n$ is the 2-norm
distance from $A$ to the nearest singular matrix: $1/\kappa_2$ is how far, in
relative terms, the problem is from having no unique answer.

So **rank** in floating point is a decision with a tolerance: count the
$\sigma_i > \text{rtol}\cdot\sigma_1$. otkd uses $\text{rtol} = 10^{-10}$ on the
Jacobian of a mechanism's constraint rows. Take three rules in three unknowns,
the third nearly the sum of the first two:

$$
J(t) = \begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 1 & 1 & t \end{pmatrix}.
$$

For $t \ne 0$ it is invertible in exact arithmetic. Move $t$, and add a duplicated
rule, and watch the verdict otkd would reach.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-06412fe060" data-nb-payload="{&quot;id&quot;:&quot;pred-06412fe060&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03 §6&quot;}" markdown="1">

**Predict first.** At $t = 10^{-12}$, what rank does otkd's rule give $J(t)$?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-06412fe060" value="0"><span>It depends on the right-hand side</span></label>
  <label class="nb-option"><input type="radio" name="pred-06412fe060" value="1"><span>2: the smallest singular value is below the threshold</span></label>
  <label class="nb-option"><input type="radio" name="pred-06412fe060" value="2"><span>3: no row is exactly a combination of the others</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Rank is a property of the matrix alone. The right-hand side decides whether a rank-deficient system is consistent, not what the rank is.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$\sigma_3 \approx 6 \times 10^{-13}$ against a threshold near $1.7 \times 10^{-10}$. A rule that is the sum of two others to twelve digits adds no information a double can hold.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Exactly, yes; numerically, no. $\sigma_3 \approx t/\sqrt 3$ falls below $10^{-10}\sigma_1$ near $t = 3 \times 10^{-10}$, and the rule counts it as zero.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 2: the smallest singular value is below the threshold.** $\sigma_3 \approx 6 \times 10^{-13}$ against a threshold near $1.7 \times 10^{-10}$. A rule that is the sum of two others to twelve digits adds no information a double can hold.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-06412fe060" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="singular value against t"><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹²</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁸</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁴</text><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁰</text><line x1="74" y1="239.4" x2="538" y2="239.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="243.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁷</text><line x1="74" y1="194.5" x2="538" y2="194.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="198.5" text-anchor="end" font-size="13" class="text-ink">10⁻¹³</text><line x1="74" y1="149.5" x2="538" y2="149.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="153.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁹</text><line x1="74" y1="104.6" x2="538" y2="104.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="108.6" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="59.6" x2="538" y2="59.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="63.6" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><polyline points="74.0,45.1 88.5,45.6 103.0,45.7 117.5,45.7 132.0,45.7 146.5,45.7 161.0,45.7 175.5,45.7 190.0,45.7 204.5,45.7 219.0,45.7 233.5,45.7 248.0,45.7 262.5,45.7 277.0,45.7 291.5,45.7 306.0,45.7 320.5,45.7 335.0,45.7 349.5,45.7 364.0,45.7 378.5,45.7 393.0,45.7 407.5,45.7 422.0,45.7 436.5,45.7 451.0,45.7 465.5,45.7 480.0,45.7 494.5,45.7 509.0,45.7 523.5,45.7 538.0,45.7" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">σ1</text><polyline points="74.0,48.4 88.5,48.4 103.0,48.4 117.5,48.4 132.0,48.4 146.5,48.4 161.0,48.4 175.5,48.4 190.0,48.4 204.5,48.4 219.0,48.4 233.5,48.4 248.0,48.4 262.5,48.4 277.0,48.4 291.5,48.4 306.0,48.4 320.5,48.4 335.0,48.4 349.5,48.4 364.0,48.4 378.5,48.4 393.0,48.4 407.5,48.4 422.0,48.4 436.5,48.4 451.0,48.4 465.5,48.4 480.0,48.4 494.5,48.4 509.0,48.4 523.5,48.4 538.0,48.4" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="128" y1="16" x2="150" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="156" y="20" font-size="13" class="text-ink">σ2</text><polyline points="74.0,51.6 88.5,56.7 103.0,62.3 117.5,67.9 132.0,73.5 146.5,79.1 161.0,84.8 175.5,90.4 190.0,96.0 204.5,101.6 219.0,107.2 233.5,112.9 248.0,118.5 262.5,124.1 277.0,129.7 291.5,135.3 306.0,140.9 320.5,146.6 335.0,152.2 349.5,157.8 364.0,163.4 378.5,169.0 393.0,174.7 407.5,180.3 422.0,185.9 436.5,191.5 451.0,197.1 465.5,202.8 480.0,208.4 494.5,214.0 509.0,219.6 523.5,225.2 538.0,230.9" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="182" y1="16" x2="204" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="210" y="20" font-size="13" class="text-ink">σ3</text><polyline points="74.0,157.5 88.5,158.0 103.0,158.1 117.5,158.1 132.0,158.1 146.5,158.1 161.0,158.1 175.5,158.1 190.0,158.1 204.5,158.1 219.0,158.1 233.5,158.1 248.0,158.1 262.5,158.1 277.0,158.1 291.5,158.1 306.0,158.1 320.5,158.1 335.0,158.1 349.5,158.1 364.0,158.1 378.5,158.1 393.0,158.1 407.5,158.1 422.0,158.1 436.5,158.1 451.0,158.1 465.5,158.1 480.0,158.1 494.5,158.1 509.0,158.1 523.5,158.1 538.0,158.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="236" y1="16" x2="258" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="264" y="20" font-size="13" class="text-ink">series</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">t</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">singular value</text></svg>
</div>

</details>

</div>

<!-- table:cards -->

| singular values | rank | rows | verdict | solver | rows in the dependence | condition as `diagnose` reports it | $\sigma_1/\sigma_{\min}$ |
|---|---|---|---|---|---|---|---|
| 1.73e+00, 1.00e+00, 5.77e-05 | 3 | 3 | **square** | Newton, an LU solve per step (§1–2) | none | 3.00e+04 | 3.00e+04 |

`diagnose` reports the condition of the part it keeps, $\sigma_1/\sigma_{\text{rank}}$:
when the rank drops, that number falls back to order 1, because the near-dependence
has been moved out of the conditioning and into the rank. The left singular vectors
for the discarded $\sigma$ name the rows in the dependence: with the copied row and
$t$ visible, rows 1 and 4.

This is the bridge to the S track. `System.classify` counts the rank of the constraint Jacobian at the design pose with exactly this rule and picks the solver: rank below the number of unknowns is under-determined; rank equal to the number of rows is square and goes to Newton, whose step is `np.linalg.solve` with a `lstsq` fallback; more rows than rank is redundant and goes to least squares. `diagnose` is the same SVD, kept to name the redundant rows.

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
<summary>source: `open_textbook.otkd.solvers.svd.diagnose` — `solvers/otkd/src/open_textbook/otkd/solvers/svd.py:23`</summary>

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
<summary>When a rank decision breaks</summary>

- **Assumes:** a gap in the singular values separates the zero ones from the rest
- **When it fails:** with no gap the rank depends on `rtol`, and a change of tolerance changes otkd's verdict between square, redundant and under-determined
- **Check:** print the singular values beside the threshold $10^{-10}\sigma_1$ and look for several orders of magnitude of daylight

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1002001.0,&quot;tolerance&quot;:1.0}" markdown="1">

**Practice A (steps partly filled).** The book's matrix $A = \begin{pmatrix} 1 & 1000 \\ 0 & 1 \end{pmatrix}$ has $\|A\|_\infty = 1001$ (largest absolute row sum) and $A^{-1} = \begin{pmatrix} 1 & -1000 \\ 0 & 1 \end{pmatrix}$, so $\|A^{-1}\|_\infty = \;?$ Enter $\kappa_\infty(A) = \|A\|_\infty\|A^{-1}\|_\infty$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\|A^{-1}\|_\infty = 1 + 1000 = 1001$, so $\kappa_\infty = 1001^2 = 1002001$: about six digits lost. That is why a $10^{-3}$ change in $b_2$ moves $x_1$ by 1.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-5.6535597745270225,&quot;tolerance&quot;:0.5}" markdown="1">

**Practice B (with a hint).** A least-squares fit with zero residual has $\kappa(A) = 10^5$. You solve it with the normal equations in double precision. Enter $\log_{10}$ of the relative error you expect.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\kappa(A^\top A) = 10^{10}$, so the error is about $10^{10} \times 2.2 \times 10^{-16} = 2.2 \times 10^{-6}$, and $\log_{10} \approx -5.7$. QR would give about $\kappa\epsilon \approx 2 \times 10^{-11}$. §5's table at degree 7 has $\kappa(A)$ near $10^5$: compare.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

What is $\kappa(A^\top A)$ in terms of $\kappa(A)$?

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

The error of a backward-stable solve is about $\kappa\epsilon$ for the system it actually solves, with $\epsilon \approx 2.2 \times 10^{-16}$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:16.0,&quot;tolerance&quot;:0.5}" markdown="1">

**Practice C (on your own).** Newton's method on $n = 2000$ unknowns with a dense Jacobian converges in 6 steps. Enter the total elimination work in units of $10^9$ multiply-adds.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

One factorisation per step at $n^3/3 = 2.67 \times 10^9$, times 6 steps: $16 \times 10^9$. The triangular solves add $6 \times 2000^2 = 2.4 \times 10^7$, under 0.2 per cent.

</details>

</div>

**Mixed practice.** Choose the method, with M01 and M02 in the mix.

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Each step of a Newton solve has a dense $300 \times 300$ Jacobian with $\kappa \approx 10^4$. Which method for the step?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q0" value="0"><span>LU with partial pivoting</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q0" value="1"><span>The SVD, every step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q0" value="2"><span>The normal equations</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Square, dense and well conditioned: `np.linalg.solve`, about $n^3/3$ multiply-adds, backward stable, and $\kappa\epsilon \approx 10^{-12}$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Correct but several times the cost of LU. Keep the SVD for diagnosing rank, not for routine well-conditioned solves.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

There is nothing to square away: the system is square. Forming $J^\top J$ would only raise $\kappa$ to $10^8$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Fit 6 coefficients to 500 measurements; the design matrix has $\kappa \approx 10^9$. Which method?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q1" value="0"><span>LU with partial pivoting on the 500 by 6 matrix</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q1" value="1"><span>QR, or the SVD if the rank is in doubt</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q1" value="2"><span>Normal equations with Cholesky, the cheapest</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

LU needs a square matrix. A tall system has no exact solution, only a least-squares one.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

QR keeps $\kappa$ at $10^9$, so about 7 digits remain. The SVD also shows whether a coefficient is undetermined.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$\kappa^2\epsilon \approx 10^{2}$: no digits survive. Cheap and wrong.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Evaluate $(1 - \cos x)/x^2$ at $x = 10^{-8}$. It returns 0; the limit is $\tfrac12$. What fixes it?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q2" value="0"><span>Partial pivoting</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q2" value="1"><span>Richardson extrapolation from larger x</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q2" value="2"><span>Rewrite it as 2 sin squared (x/2) over x squared</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

There is no matrix here. Pivoting cures a small pivot in elimination, a different loss with the same flavour.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It could approximate the limit, but it treats a cancellation as a truncation error. The formula, not the step, is the trouble.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

M01's cure: remove the subtraction of nearly equal numbers. The rewritten form returns 0.5 at $x = 10^{-8}$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** A constraint Jacobian has singular values $2.1,\ 0.9,\ 3 \times 10^{-15}$. Newton's iteration crawls. What next?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q3" value="0"><span>Switch to LU with a better pivot order</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q3" value="1"><span>Tighten Newton&#x27;s tolerance and run more steps</span></label>
  <label class="nb-option"><input type="radio" name="quiz-8fe612425a-q3" value="2"><span>Read the rank from the SVD and find the dependent rows</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Pivoting cannot repair a matrix that is singular to working precision. The problem, not the algorithm, owns this.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

M02: at a singular Jacobian Newton loses quadratic convergence. More steps treat the symptom; the model has a dependent rule.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$\sigma_3/\sigma_1 \approx 10^{-15}$ is below otkd's $10^{-10}$, so the rank is 2. The left singular vector names the rows to fix or to fit by least squares.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. LU with partial pivoting.** Square, dense and well conditioned: `np.linalg.solve`, about $n^3/3$ multiply-adds, backward stable, and $\kappa\epsilon \approx 10^{-12}$.

**2. QR, or the SVD if the rank is in doubt.** QR keeps $\kappa$ at $10^9$, so about 7 digits remain. The SVD also shows whether a coefficient is undetermined.

**3. Rewrite it as 2 sin squared (x/2) over x squared.** M01's cure: remove the subtraction of nearly equal numbers. The rewritten form returns 0.5 at $x = 10^{-8}$.

**4. Read the rank from the SVD and find the dependent rows.** $\sigma_3/\sigma_1 \approx 10^{-15}$ is below otkd's $10^{-10}$, so the rank is 2. The left singular vector names the rows to fix or to fit by least squares.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m03 §1&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m03 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m03 §6&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m03 §3&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Dense LU on $n$ unknowns takes 0.1 s. About how long for $2n$?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q0" value="0"><span>About 0.8 s</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q0" value="1"><span>About 0.2 s</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q0" value="2"><span>About 0.4 s</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Elimination does about $n^3/3$ multiply-add pairs, so doubling $n$ multiplies the work by $2^3 = 8$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Linear growth would hold if each unknown needed a fixed amount of work. Each elimination step updates a whole trailing block, $(n-k)^2$ entries.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is quadratic growth, the cost of the two triangular solves once $L$ and $U$ exist. The factorisation itself is cubic.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Elimination without row swaps on $\begin{pmatrix} 10^{-20} & 1 \\ 1 & 1 \end{pmatrix} x = (1, 2)$ returns $x_1 = 0$, although $\kappa_\infty(A) = 4$. Who is to blame?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q1" value="0"><span>The matrix: a tiny entry makes it ill-conditioned</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q1" value="1"><span>The algorithm: the multiplier 1e20 swamps the second row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q1" value="2"><span>Floating point overflow in the division by 1e-20</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\kappa_\infty = 4$: the problem is benign. Swapping the rows gives $x_1 = 1$ to full precision, so the loss is the algorithm's.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$u_{22} = 1 - 10^{20}$ rounds to $-10^{20}$, so the 1 in row 2 is lost. Partial pivoting keeps every multiplier at most 1 in size and avoids it.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$10^{20}$ is far below the overflow threshold near $10^{308}$. Nothing overflows; digits are lost to rounding.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A solve returns $\hat x$ with $\|r\|/\|b\| = 10^{-16}$, and $\kappa(A) = 10^{12}$. What can you say about $\|\hat x - x\|/\|x\|$?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q2" value="0"><span>Nothing: the residual carries no information about the error</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q2" value="1"><span>It is at most about 1e-4</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q2" value="2"><span>It is about 1e-16, the same as the residual</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It does, through the bound $\|\hat x - x\|/\|x\| \le \kappa \|r\|/\|b\|$. A small residual is useful exactly when $\kappa$ is known.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Forward error $\le \kappa \cdot \|r\|/\|b\| = 10^{12} \times 10^{-16}$. Twelve of sixteen digits may be gone.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The residual measures how well $\hat x$ satisfies the equation, not how close it is to $x$. The condition number stands between the two.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** Gaussian elimination with partial pivoting is *backward stable*. What does that promise?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q3" value="0"><span>The method never divides by a small number</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q3" value="1"><span>The computed answer exactly solves a nearby system</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q3" value="2"><span>The computed answer is accurate to about machine epsilon</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Pivoting picks the largest available pivot, but that can still be small. The guarantee is about the perturbation the answer solves exactly.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$(A + \Delta A)\hat x = b$ with $\|\Delta A\|/\|A\|$ a modest multiple of $\epsilon$. The forward error is then at most about $\kappa$ times that.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is a forward-error claim, and on an ill-conditioned matrix it is false. The Hilbert matrix of order 12 loses most of its digits to a backward-stable solve.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** Why do the normal equations $A^\top A x = A^\top b$ lose more digits than QR?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q4" value="0"><span>Forming A-transpose-A squares the condition number</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q4" value="1"><span>Cholesky is less stable than Householder QR</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q4" value="2"><span>They solve a different least-squares problem</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The singular values of $A^\top A$ are $\sigma_i^2$, so $\kappa(A^\top A) = \kappa(A)^2$. QR solves $Rx = Q^\top b$ with $\kappa(R) = \kappa(A)$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Cholesky is backward stable for an SPD matrix. The damage is done before it starts, when $A^\top A$ is formed and its condition squared.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

In exact arithmetic they give the same minimiser as QR. The difference is how much rounding each formulation amplifies.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** The singular values of a Jacobian are $1.7,\ 1.0,\ 6 \times 10^{-13}$. otkd counts those above $10^{-10}\sigma_1$. What does it report?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q5" value="0"><span>Full rank 3, with condition number about 3e12</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q5" value="1"><span>Rank 1, because only one singular value exceeds 1</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q5" value="2"><span>Rank 2: one rule is numerically a combination of the others</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Every singular value is non-zero, but $6 \times 10^{-13}$ is below the threshold $1.7 \times 10^{-10}$. Rank is a decision with a tolerance.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The threshold is relative to $\sigma_1$, not absolute. $1.0$ is well above $10^{-10} \times 1.7$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The smallest singular value is below $10^{-10}\sigma_1$, so it counts as zero. The left singular vector for it names the rows in the dependence.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** Each Newton step solves $J\,\delta = -F$. What does an ill-conditioned $J$ at the root cost?

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q6" value="0"><span>The step is only good to about kappa times epsilon, and near a singular J convergence slows</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q6" value="1"><span>Nothing: Newton&#x27;s quadratic convergence absorbs any error in the step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-46810d241b-q6" value="2"><span>Newton cannot run unless J is well conditioned</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-46810d241b-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The step is a linear solve, so it inherits $\kappa(J)\epsilon$. A singular $J$ at the root is the $n$-dimensional double root of M02.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Quadratic convergence assumes the step is accurate and $J$ non-singular at the root. As $J$ approaches singularity the convergence degrades towards linear.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It runs, and otkd falls back to least squares if the solve fails. The price is accuracy and speed, not whether a step can be taken.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. About 0.8 s.** Elimination does about $n^3/3$ multiply-add pairs, so doubling $n$ multiplies the work by $2^3 = 8$.

**2. The algorithm: the multiplier 1e20 swamps the second row.** $u_{22} = 1 - 10^{20}$ rounds to $-10^{20}$, so the 1 in row 2 is lost. Partial pivoting keeps every multiplier at most 1 in size and avoids it.

**3. It is at most about 1e-4.** Forward error $\le \kappa \cdot \|r\|/\|b\| = 10^{12} \times 10^{-16}$. Twelve of sixteen digits may be gone.

**4. The computed answer exactly solves a nearby system.** $(A + \Delta A)\hat x = b$ with $\|\Delta A\|/\|A\|$ a modest multiple of $\epsilon$. The forward error is then at most about $\kappa$ times that.

**5. Forming A-transpose-A squares the condition number.** The singular values of $A^\top A$ are $\sigma_i^2$, so $\kappa(A^\top A) = \kappa(A)^2$. QR solves $Rx = Q^\top b$ with $\kappa(R) = \kappa(A)$.

**6. Rank 2: one rule is numerically a combination of the others.** The smallest singular value is below $10^{-10}\sigma_1$, so it counts as zero. The left singular vector for it names the rows in the dependence.

**7. The step is only good to about kappa times epsilon, and near a singular J convergence slows.** The step is a linear solve, so it inherits $\kappa(J)\epsilon$. A singular $J$ at the root is the $n$-dimensional double root of M02.

</details>

</div>

> **Keep these:**
>
> 1. Elimination is $A = LU$: $n^3/3$ multiply-adds once, then $n^2$ per right-hand side.
> 2. Pivot: a small pivot is the algorithm's failure, and row swaps remove it.
> 3. Forward error $\le \kappa \times$ backward error; $\log_{10}\kappa$ is the number of digits the problem takes.
> 4. A small residual certifies the solver, not the answer. Solve; do not invert.
> 5. Normal equations square $\kappa$; QR keeps it; the SVD shows rank, which is how otkd chooses between Newton and least squares.

## Your connection

Name a linear solve you rely on (a fit, a calibration, a Newton step). Do you know its condition number? Which of its digits would you defend?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $\kappa_\infty = 1001 \times 1001 = 1002001$.

**Practice B.** about $-5.7$, from $\kappa(A)^2\epsilon = 2.2 \times 10^{-6}$.

**Practice C.** $6 \times 2000^3/3 = 16 \times 10^9$ multiply-adds.

**Mixed practice.** LU with partial pivoting; QR (or SVD); rewrite the formula; SVD rank and the dependent rows.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 Gaussian elimination is LU**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): elimination as $A = LU$ and its $\tfrac{2}{3}n^3$ flop count, in the lectures on systems of equations.

**§2 Partial pivoting**

- [Higham (2002), Accuracy and Stability of Numerical Algorithms](https://doi.org/10.1137/1.9780898718027): the backward error of LU in terms of the growth factor, and the cases where pivoting's growth is large.

**§3 Condition number and the error bound**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): condition numbers of problems and of matrices, and the bound $\|\delta x\|/\|x\| \le \kappa\|\delta b\|/\|b\|$ (Lecture 12).

**§4 Backward stability**

- [Higham (2002), Accuracy and Stability of Numerical Algorithms](https://doi.org/10.1137/1.9780898718027): forward and backward error, the normwise backward error of a computed solution (Rigal and Gaches), and why inverting is not backward stable for $x$.

**§5 Least squares: normal equations against QR**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): least squares by normal equations, QR and SVD, and the conditioning and stability of each.

**§6 The SVD shows rank**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): the SVD, rank as the number of non-zero singular values, and $\sigma_{\min}$ as the distance to the nearest rank-deficient matrix.

</details>

---

*Compiled from `notebooks/methods/m03_linear_systems.py` — run locally with `cd notebooks && uv run marimo edit methods/m03_linear_systems.py` for live Python scratch cells.*

**Back to the book:** [Linear system](../index.md) · [One matrix, two errors](../conditioning/index.md)
