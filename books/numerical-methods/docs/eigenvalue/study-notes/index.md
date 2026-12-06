---
title: "Study notes: Eigenvalues"
kind: study-notes
generated_from: notebooks/methods/m05_eigenvalues.py
source_hash: 3328a9c83beedfb2
---

:::figure study-notes

# M05 — Eigenvalues

An eigenvalue problem asks which patterns a matrix returns unchanged, scaled by a
number. The cheap method is to keep multiplying by the matrix; it always finds the
largest eigenvalue, at a speed set by the gap to the next one. This notebook
measures that speed, doubles it for free, aims it at any eigenvalue you name, and
ends on the natural frequencies of a quarter car.

Book pages: *Eigenvalues* and *Finding a chosen eigenvalue* in
`books/numerical-methods`. The running example is the book's matrix

$$
A = \begin{bmatrix} 2 & 1 & 0 \\ 1 & 3 & 1 \\ 0 & 1 & 4 \end{bmatrix},
\qquad \lambda = 3 - \sqrt 3,\ 3,\ 3 + \sqrt 3 .
$$

> **The question.** Power iteration's vector converges at the rate $|\lambda_2/\lambda_1|$. How fast does its eigenvalue estimate converge, how do you reach an eigenvalue that is not the largest, and why does everyone call `eigh` instead?

> **By the end you can:**
>
> - derive power iteration's rate $|\lambda_2/\lambda_1|$ and measure it as an observed ratio of successive errors
> - explain why the Rayleigh quotient of a symmetric matrix has twice the digits
> - aim inverse iteration at any eigenvalue with a shift, and predict its rate
> - state what symmetry guarantees, and why a non-symmetric eigenvalue can move by the square root of a perturbation
> - say what `eigh` does (tridiagonal reduction, shifted QR) and when it lies
> - set up $Kx = \omega^2 Mx$ for a mass–spring chain and read its modes
>
> **Assumes:** M01 (observed rates and orders), M03 (LU, condition number), M04 (gradient descent); eigenvectors from a first linear-algebra course.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-eb49b928a3" data-nb-payload="{&quot;id&quot;:&quot;pred-eb49b928a3&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m05 §2&quot;}" markdown="1">

**Predict first.** Try first: power iteration on $A$ multiplies the vector's error by about $0.634$ per step. The Rayleigh-quotient estimate $v^{\mathsf T}Av$ of $\lambda_1$ has its error multiplied per step by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-eb49b928a3" value="0"><span>0.40, the square of the vector&#x27;s rate</span></label>
  <label class="nb-option"><input type="radio" name="pred-eb49b928a3" value="1"><span>0.80, the square root</span></label>
  <label class="nb-option"><input type="radio" name="pred-eb49b928a3" value="2"><span>0.63, the same as the vector</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$0.634^2 = 0.402$. The quotient's gradient vanishes at an eigenvector, so a vector error $\varepsilon$ gives an eigenvalue error of order $\varepsilon^2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The eigenvalue is a quadratic form in the vector, which squares an error rather than taking its root.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is true for a non-symmetric matrix. For a symmetric one the quotient is stationary at the eigenvector, so its error is the square of the vector's.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 0.40, the square of the vector's rate.** $0.634^2 = 0.402$. The quotient's gradient vanishes at an eigenvector, so a vector error $\varepsilon$ gives an eigenvalue error of order $\varepsilon^2$.

</details>

</div>

## Warm-up: remember (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m04 §6&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m03 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m01 §1&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Why can conjugate gradients not be applied straight to the KKT matrix $\begin{pmatrix}K & B^{\mathsf T}\\ B & 0\end{pmatrix}$?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q0" value="0"><span>It is singular because of the zero block</span></label>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q0" value="1"><span>It is not symmetric</span></label>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q0" value="2"><span>It is indefinite: it has negative as well as positive eigenvalues</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A zero block does not make it singular: with $K$ SPD and $B$ of full row rank the matrix is invertible. It is indefinite.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It is symmetric: the off-diagonal blocks are $B^{\mathsf T}$ and $B$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

CG minimises $\tfrac12 z^{\mathsf T}Mz - c^{\mathsf T}z$, which has no minimum when $M$ has a negative eigenvalue. The solution is a saddle point; use MINRES, a block preconditioner or a direct solve.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Why solve $Ax = b$ with LU rather than form $A^{-1}$ and multiply?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q1" value="0"><span>An inverse does not exist for most matrices</span></label>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q1" value="1"><span>The inverse gives the same answer but is slower</span></label>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q1" value="2"><span>The inverse is not backward stable for x, and costs about three times as much</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A random square matrix is invertible with probability one. The objection is accuracy and cost, not existence.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

On the Hilbert matrix of order 12 the inverse's backward error is about $10^{-2}$ against LU's, below $10^{-16}$. Speed is the smaller reason.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$\hat x = \mathrm{fl}(A^{-1})b$ can have a backward error near $\kappa\epsilon$; LU's stays near $\epsilon$. Inversion also costs about $n^3$ against $n^3/3$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** For $f(x) = e^x$ the condition number is $\kappa(x) = |x|$. What does $\kappa(10) = 10$ mean?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q2" value="0"><span>The answer is wrong by a factor of 10</span></label>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q2" value="1"><span>The method for e^x loses one digit at x = 10</span></label>
  <label class="nb-option"><input type="radio" name="quiz-42c01a4ced-q2" value="2"><span>A relative input error is amplified about tenfold, whatever method is used</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-42c01a4ced-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The factor multiplies a relative *error*, not the answer. With $\delta = 10^{-16}$ the answer is still good to about 15 digits.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The loss is the problem's, not the method's. A better method cannot remove it; only a different question can.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Conditioning belongs to the problem. Even an exact algorithm turns a relative input error $\delta$ into about $10\delta$ in $e^{10}$.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. It is indefinite: it has negative as well as positive eigenvalues.** CG minimises $\tfrac12 z^{\mathsf T}Mz - c^{\mathsf T}z$, which has no minimum when $M$ has a negative eigenvalue. The solution is a saddle point; use MINRES, a block preconditioner or a direct solve.

**2. The inverse is not backward stable for x, and costs about three times as much.** $\hat x = \mathrm{fl}(A^{-1})b$ can have a backward error near $\kappa\epsilon$; LU's stays near $\epsilon$. Inversion also costs about $n^3$ against $n^3/3$.

**3. A relative input error is amplified about tenfold, whatever method is used.** Conditioning belongs to the problem. Even an exact algorithm turns a relative input error $\delta$ into about $10\delta$ in $e^{10}$.

</details>

</div>

## 1. Power iteration

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a symmetric $A \in \mathbb{R}^{n \times n}$ whose eigenvalues satisfy $\lvert\lambda_1\rvert > \lvert\lambda_2\rvert \ge \dots \ge \lvert\lambda_n\rvert$, and a start $v_0 \in \mathbb{R}^n$ with $c_1 \ne 0$, find the dominant eigenpair $(\lambda_1, u_1)$, $Au_1 = \lambda_1 u_1$, as the limit of $v_{k+1} = Av_k / \lVert Av_k \rVert$; and find how many steps $k$ bring the error $e_k$ below a tolerance.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $A$ | $\mathbb{R}^{n \times n}$ | the matrix, symmetric; the running example has $n = 3$ |
| $\lambda_i,\ u_i$ | $\mathbb{R},\ \mathbb{R}^n$ | eigenpairs, $Au_i = \lambda_i u_i$, $\lVert u_i \rVert = 1$, $i = 1, \dots, n$, by decreasing $\lvert\lambda_i\rvert$ |
| $v_0$ | $\mathbb{R}^n \setminus \{0\}$ | the start; $(1, 1, 1)$ in the table |
| $c_i$ | $\mathbb{R}$ | coordinates of the start in the eigenvectors, $v_0 = \sum_i c_i u_i$ |
| $v_k$ | $\mathbb{R}^n$ | the normalised iterate after $k \in \mathbb{N}$ steps, $\lVert v_k \rVert = 1$ |
| $r$ | $[0, 1)$ | the gap ratio $\lvert\lambda_2/\lambda_1\rvert$; the slider sets it in a $4 \times 4$ symmetric test matrix with eigenvalues $1, r, r/2, r/4$ |
| $e_k$ | $[0, \sqrt 2]$ | the vector error $\lVert v_k \mp u_1 \rVert$, sign chosen to match |
| $m,\ d$ | $\mathbb{R}$ | the browser kernel's `mix` and `ratio`, entries of its symmetric $2 \times 2$ matrix |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given a symmetric $A \in \mathbb{R}^{n \times n}$, its eigenpairs $(\lambda_i, u_i)$ form an orthonormal basis in which any non-zero start $v_0$ has coordinates $c_i$. Repeatedly applying $A$ and normalising maps $v_k \mapsto v_{k+1} = Av_k / \lVert Av_k \rVert$ on the unit sphere, driving the vector error $e_k$ toward zero whenever $c_1 \ne 0$ and the gap ratio $r = \lvert\lambda_2/\lambda_1\rvert < 1$. All quantities are dimensionless; the slider sets $r$ for a $4 \times 4$ test family to see how the step count $k$ responds, while $m$ and $d$ parameterise the browser kernel's $2 \times 2$ symmetric matrix.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\lambda<em>i,\ u</em>i$ — ordering and unit length</summary>

Eigenpairs are indexed by decreasing magnitude $\lvert\lambda_1\rvert > \lvert\lambda_2\rvert \ge \dots \ge \lvert\lambda_n\rvert$, not by algebraic value (a large negative eigenvalue can be $\lambda_1$). Fixing $\lVert u_i \rVert = 1$ pins the length of each eigenvector but still leaves its sign $\pm u_i$ free.

</details>

<details class="nb-fold" markdown="1">
<summary>$c<em>i$ — eigenbasis coordinates of $v</em>0$</summary>

Because $A$ is symmetric, the $u_i$ are orthonormal and $c_i = u_i^{\mathsf T}v_0$. The requirement $c_1 \ne 0$ says that the start $v_0$ is not orthogonal to the dominant eigenvector $u_1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$e_k$ — sign-aligned vector error</summary>

Both $+u_1$ and $-u_1$ are valid unit eigenvectors, and $v_k$ flips sign every step whenever $\lambda_1 < 0$. Choosing the sign in $\lVert v_k \mp u_1 \rVert$ to match $v_k$'s side of $u_1$ keeps $e_k$ in $[0, \sqrt{2}]$ instead of jumping to $2$ on a sign flip.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$ vs $m,\ d$ — two test families</summary>

The slider's $r \in [0, 1)$ is the spectral ratio $\lvert\lambda_2/\lambda_1\rvert$ built directly into the $4 \times 4$ benchmark matrix with eigenvalues $1, r, r/2, r/4$. By contrast, $m$ (`mix`) and $d$ (`ratio`) are raw entries of the browser kernel's $2 \times 2$ matrix $\begin{bmatrix} 1 & m \\ m & d \end{bmatrix}$, not its eigenvalue ratio directly.

</details>

</details>

</details>

Start with $v_0 = (1, 1, 1)$ and keep multiplying by $A$. The entries grow, but
their *proportions* settle, and the stretch factor $\|Av\| / \|v\|$ settles on the
largest eigenvalue, $3 + \sqrt 3 \approx 4.7321$:

<!-- table:cards -->

| $k$ | $A^k v_0$ | $\lVert A^{k+1}v_0 \rVert / \lVert A^k v_0 \rVert$ |
|---|---|---|
| 0 | (1, 1, 1) | 4.4347 |
| 1 | (3, 5, 5) | 4.6487 |
| 2 | (11, 23, 25) | 4.7012 |
| 3 | (45, 105, 123) | 4.7198 |
| 4 | (195, 483, 597) | 4.7271 |

**Why.** Write $v_0 = \sum_i c_i u_i$ in the eigenvectors. Each product multiplies
the $i$-th component by $\lambda_i$, so

$$
A^k v_0 = \lambda_1^k \Big( c_1 u_1 + \sum_{i>1} c_i
\Big(\frac{\lambda_i}{\lambda_1}\Big)^k u_i \Big).
$$

Every ratio has magnitude below 1, so after normalising, $v_k \to \pm u_1$ and the
slowest wrong component shrinks by $r = |\lambda_2/\lambda_1|$ per step. The error
$e_k = \|v_k \mp u_1\|$ obeys $e_{k+1} \approx r\, e_k$: **linear convergence**.

M01 read an order off the ratio of successive errors; here the same ratio,
$e_{k+1}/e_k$, *is* the rate, and each step gains $-\log_{10} r$ digits. Below,
a $4 \times 4$ symmetric matrix has eigenvalues $1, r, r/2, r/4$; set $r$ and
compare it with $0.5$ and $0.9$.

:::figure nb-m05-eigen

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-9e8fab07ca" data-nb-payload="{&quot;id&quot;:&quot;pred-9e8fab07ca&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m05 §1&quot;}" markdown="1">

**Predict first.** Moving $|\lambda_2/\lambda_1|$ from $0.5$ to $0.9$ multiplies the number of steps to a fixed accuracy by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-9e8fab07ca" value="0"><span>6.6</span></label>
  <label class="nb-option"><input type="radio" name="pred-9e8fab07ca" value="1"><span>1.8, the ratio of the two rates</span></label>
  <label class="nb-option"><input type="radio" name="pred-9e8fab07ca" value="2"><span>0.6, fewer steps because 0.9 is a larger eigenvalue ratio</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Steps to reach $\varepsilon$ are about $\ln\varepsilon / \ln r$, so the factor is $\ln 0.5 / \ln 0.9 = 6.6$. Near $r = 1$ it grows like $1/(1-r)$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Steps scale as $1/(-\log r)$, not as $r$: $\ln 0.5 / \ln 0.9 = 6.6$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A ratio near 1 means the wrong components hardly shrink. Larger $r$ is slower.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 6.6.** Steps to reach $\varepsilon$ are about $\ln\varepsilon / \ln r$, so the factor is $\ln 0.5 / \ln 0.9 = 6.6$. Near $r = 1$ it grows like $1/(1-r)$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-9e8fab07ca" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="‖v_k ∓ u₁‖ against step k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">62.2</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">124</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">187</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">249</text><line x1="74" y1="232.0" x2="538" y2="232.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="236.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="185.3" x2="538" y2="185.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="189.3" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="138.5" x2="538" y2="138.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="91.8" x2="538" y2="91.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="95.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="45.1" x2="538" y2="45.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="49.1" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,45.1 75.9,48.5 77.7,52.1 79.6,55.7 81.5,59.2 83.3,62.7 85.2,66.2 87.0,69.7 88.9,73.3 90.8,76.8 92.6,80.3 94.5,83.8 96.4,87.3 98.2,90.8 100.1,94.3 102.0,97.9 103.8,101.4 105.7,104.9 107.5,108.4 109.4,111.9 111.3,115.4 113.1,119.0 115.0,122.5 116.9,126.0 118.7,129.5 120.6,133.0 122.4,136.5 124.3,140.0 126.2,143.6 128.0,147.1 129.9,150.6 131.8,154.1 133.6,157.6 135.5,161.1 137.4,164.6 139.2,168.2 141.1,171.7 142.9,175.2 144.8,178.7 146.7,182.2 148.5,185.7 150.4,189.2 152.3,192.8 154.1,196.3 156.0,199.8 157.9,203.3 159.7,206.8 161.6,210.3 163.4,213.8 165.3,217.6 167.2,221.5 169.0,226.1 170.9,226.9 172.8,229.4 174.6,228.4 176.5,230.9 178.4,230.9 180.2,230.9 182.1,230.9 183.9,230.9 185.8,230.9 187.7,230.9 189.5,230.9 191.4,230.9 193.3,230.9 195.1,230.9 197.0,230.9 198.9,230.9 200.7,230.9 202.6,230.9 204.4,230.9 206.3,230.9 208.2,230.9 210.0,230.9 211.9,230.9 213.8,230.9 215.6,230.9 217.5,230.9 219.3,230.9 221.2,230.9 223.1,230.9 224.9,230.9 226.8,230.9 228.7,230.9 230.5,230.9 232.4,230.9 234.3,230.9 236.1,230.9 238.0,230.9 239.8,230.9 241.7,230.9 243.6,230.9 245.4,230.9 247.3,230.9 249.2,230.9 251.0,230.9 252.9,230.9 254.8,230.9 256.6,230.9 258.5,230.9 260.3,230.9 262.2,230.9 264.1,230.9 265.9,230.9 267.8,230.9 269.7,230.9 271.5,230.9 273.4,230.9 275.3,230.9 277.1,230.9 279.0,230.9 280.8,230.9 282.7,230.9 284.6,230.9 286.4,230.9 288.3,230.9 290.2,230.9 292.0,230.9 293.9,230.9 295.8,230.9 297.6,230.9 299.5,230.9 301.3,230.9 303.2,230.9 305.1,230.9 306.9,230.9 308.8,230.9 310.7,230.9 312.5,230.9 314.4,230.9 316.2,230.9 318.1,230.9 320.0,230.9 321.8,230.9 323.7,230.9 325.6,230.9 327.4,230.9 329.3,230.9 331.2,230.9 333.0,230.9 334.9,230.9 336.7,230.9 338.6,230.9 340.5,230.9 342.3,230.9 344.2,230.9 346.1,230.9 347.9,230.9 349.8,230.9 351.7,230.9 353.5,230.9 355.4,230.9 357.2,230.9 359.1,230.9 361.0,230.9 362.8,230.9 364.7,230.9 366.6,230.9 368.4,230.9 370.3,230.9 372.2,230.9 374.0,230.9 375.9,230.9 377.7,230.9 379.6,230.9 381.5,230.9 383.3,230.9 385.2,230.9 387.1,230.9 388.9,230.9 390.8,230.9 392.7,230.9 394.5,230.9 396.4,230.9 398.2,230.9 400.1,230.9 402.0,230.9 403.8,230.9 405.7,230.9 407.6,230.9 409.4,230.9 411.3,230.9 413.1,230.9 415.0,230.9 416.9,230.9 418.7,230.9 420.6,230.9 422.5,230.9 424.3,230.9 426.2,230.9 428.1,230.9 429.9,230.9 431.8,230.9 433.6,230.9 435.5,230.9 437.4,230.9 439.2,230.9 441.1,230.9 443.0,230.9 444.8,230.9 446.7,230.9 448.6,230.9 450.4,230.9 452.3,230.9 454.1,230.9 456.0,230.9 457.9,230.9 459.7,230.9 461.6,230.9 463.5,230.9 465.3,230.9 467.2,230.9 469.1,230.9 470.9,230.9 472.8,230.9 474.6,230.9 476.5,230.9 478.4,230.9 480.2,230.9 482.1,230.9 484.0,230.9 485.8,230.9 487.7,230.9 489.6,230.9 491.4,230.9 493.3,230.9 495.1,230.9 497.0,230.9 498.9,230.9 500.7,230.9 502.6,230.9 504.5,230.9 506.3,230.9 508.2,230.9 510.0,230.9 511.9,230.9 513.8,230.9 515.6,230.9 517.5,230.9 519.4,230.9 521.2,230.9 523.1,230.9 525.0,230.9 526.8,230.9 528.7,230.9 530.5,230.9 532.4,230.9 534.3,230.9 536.1,230.9 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">r = 0.5</text><polyline points="74.0,45.1 75.9,46.4 77.7,47.1 79.6,47.5 81.5,48.0 83.3,48.4 85.2,48.8 87.0,49.3 88.9,49.7 90.8,50.2 92.6,50.7 94.5,51.2 96.4,51.7 98.2,52.2 100.1,52.7 102.0,53.2 103.8,53.8 105.7,54.3 107.5,54.8 109.4,55.3 111.3,55.9 113.1,56.4 115.0,56.9 116.9,57.4 118.7,58.0 120.6,58.5 122.4,59.0 124.3,59.6 126.2,60.1 128.0,60.6 129.9,61.2 131.8,61.7 133.6,62.2 135.5,62.8 137.4,63.3 139.2,63.8 141.1,64.4 142.9,64.9 144.8,65.4 146.7,66.0 148.5,66.5 150.4,67.0 152.3,67.6 154.1,68.1 156.0,68.6 157.9,69.2 159.7,69.7 161.6,70.3 163.4,70.8 165.3,71.3 167.2,71.9 169.0,72.4 170.9,72.9 172.8,73.5 174.6,74.0 176.5,74.5 178.4,75.1 180.2,75.6 182.1,76.1 183.9,76.7 185.8,77.2 187.7,77.7 189.5,78.3 191.4,78.8 193.3,79.3 195.1,79.9 197.0,80.4 198.9,80.9 200.7,81.5 202.6,82.0 204.4,82.5 206.3,83.1 208.2,83.6 210.0,84.1 211.9,84.7 213.8,85.2 215.6,85.7 217.5,86.3 219.3,86.8 221.2,87.3 223.1,87.9 224.9,88.4 226.8,89.0 228.7,89.5 230.5,90.0 232.4,90.6 234.3,91.1 236.1,91.6 238.0,92.2 239.8,92.7 241.7,93.2 243.6,93.8 245.4,94.3 247.3,94.8 249.2,95.4 251.0,95.9 252.9,96.4 254.8,97.0 256.6,97.5 258.5,98.0 260.3,98.6 262.2,99.1 264.1,99.6 265.9,100.2 267.8,100.7 269.7,101.2 271.5,101.8 273.4,102.3 275.3,102.8 277.1,103.4 279.0,103.9 280.8,104.4 282.7,105.0 284.6,105.5 286.4,106.0 288.3,106.6 290.2,107.1 292.0,107.6 293.9,108.2 295.8,108.7 297.6,109.3 299.5,109.8 301.3,110.3 303.2,110.9 305.1,111.4 306.9,111.9 308.8,112.5 310.7,113.0 312.5,113.5 314.4,114.1 316.2,114.6 318.1,115.1 320.0,115.7 321.8,116.2 323.7,116.7 325.6,117.3 327.4,117.8 329.3,118.3 331.2,118.9 333.0,119.4 334.9,119.9 336.7,120.5 338.6,121.0 340.5,121.5 342.3,122.1 344.2,122.6 346.1,123.1 347.9,123.7 349.8,124.2 351.7,124.7 353.5,125.3 355.4,125.8 357.2,126.3 359.1,126.9 361.0,127.4 362.8,128.0 364.7,128.5 366.6,129.0 368.4,129.6 370.3,130.1 372.2,130.6 374.0,131.2 375.9,131.7 377.7,132.2 379.6,132.8 381.5,133.3 383.3,133.8 385.2,134.4 387.1,134.9 388.9,135.4 390.8,136.0 392.7,136.5 394.5,137.0 396.4,137.6 398.2,138.1 400.1,138.6 402.0,139.2 403.8,139.7 405.7,140.2 407.6,140.8 409.4,141.3 411.3,141.8 413.1,142.4 415.0,142.9 416.9,143.4 418.7,144.0 420.6,144.5 422.5,145.0 424.3,145.6 426.2,146.1 428.1,146.6 429.9,147.2 431.8,147.7 433.6,148.3 435.5,148.8 437.4,149.3 439.2,149.9 441.1,150.4 443.0,150.9 444.8,151.5 446.7,152.0 448.6,152.5 450.4,153.1 452.3,153.6 454.1,154.1 456.0,154.7 457.9,155.2 459.7,155.7 461.6,156.3 463.5,156.8 465.3,157.3 467.2,157.9 469.1,158.4 470.9,158.9 472.8,159.5 474.6,160.0 476.5,160.5 478.4,161.1 480.2,161.6 482.1,162.1 484.0,162.7 485.8,163.2 487.7,163.7 489.6,164.3 491.4,164.8 493.3,165.3 495.1,165.9 497.0,166.4 498.9,167.0 500.7,167.5 502.6,168.0 504.5,168.6 506.3,169.1 508.2,169.6 510.0,170.2 511.9,170.7 513.8,171.2 515.6,171.8 517.5,172.3 519.4,172.8 521.2,173.4 523.1,173.9 525.0,174.4 526.8,175.0 528.7,175.5 530.5,176.0 532.4,176.6 534.3,177.1 536.1,177.6 538.0,178.2" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">r = 0.9</text><polyline points="74.0,45.1 75.9,47.0 77.7,48.5 79.6,49.8 81.5,51.2 83.3,52.5 85.2,54.0 87.0,55.4 88.9,56.8 90.8,58.3 92.6,59.7 94.5,61.2 96.4,62.6 98.2,64.1 100.1,65.6 102.0,67.0 103.8,68.5 105.7,69.9 107.5,71.4 109.4,72.9 111.3,74.3 113.1,75.8 115.0,77.2 116.9,78.7 118.7,80.2 120.6,81.6 122.4,83.1 124.3,84.5 126.2,86.0 128.0,87.4 129.9,88.9 131.8,90.4 133.6,91.8 135.5,93.3 137.4,94.7 139.2,96.2 141.1,97.7 142.9,99.1 144.8,100.6 146.7,102.0 148.5,103.5 150.4,105.0 152.3,106.4 154.1,107.9 156.0,109.3 157.9,110.8 159.7,112.2 161.6,113.7 163.4,115.2 165.3,116.6 167.2,118.1 169.0,119.5 170.9,121.0 172.8,122.5 174.6,123.9 176.5,125.4 178.4,126.8 180.2,128.3 182.1,129.7 183.9,131.2 185.8,132.7 187.7,134.1 189.5,135.6 191.4,137.0 193.3,138.5 195.1,140.0 197.0,141.4 198.9,142.9 200.7,144.3 202.6,145.8 204.4,147.3 206.3,148.7 208.2,150.2 210.0,151.6 211.9,153.1 213.8,154.5 215.6,156.0 217.5,157.5 219.3,158.9 221.2,160.4 223.1,161.8 224.9,163.3 226.8,164.8 228.7,166.2 230.5,167.7 232.4,169.1 234.3,170.6 236.1,172.1 238.0,173.5 239.8,175.0 241.7,176.4 243.6,177.9 245.4,179.3 247.3,180.8 249.2,182.3 251.0,183.7 252.9,185.2 254.8,186.6 256.6,188.1 258.5,189.6 260.3,191.0 262.2,192.5 264.1,193.9 265.9,195.4 267.8,196.9 269.7,198.3 271.5,199.8 273.4,201.2 275.3,202.7 277.1,204.1 279.0,205.6 280.8,207.1 282.7,208.5 284.6,210.0 286.4,211.6 288.3,213.1 290.2,214.6 292.0,216.2 293.9,217.7 295.8,219.0 297.6,220.8 299.5,222.7 301.3,223.6 303.2,225.1 305.1,226.9 306.9,226.4 308.8,227.8 310.7,229.4 312.5,230.9 314.4,229.7 316.2,229.4 318.1,230.9 320.0,229.7 321.8,229.4 323.7,230.9 325.6,229.7 327.4,229.4 329.3,230.9 331.2,229.7 333.0,229.4 334.9,230.9 336.7,229.7 338.6,229.4 340.5,230.9 342.3,229.7 344.2,229.4 346.1,230.9 347.9,229.7 349.8,229.4 351.7,230.9 353.5,229.7 355.4,229.4 357.2,230.9 359.1,229.7 361.0,229.4 362.8,230.9 364.7,229.7 366.6,229.4 368.4,230.9 370.3,229.7 372.2,229.4 374.0,230.9 375.9,229.7 377.7,229.4 379.6,230.9 381.5,229.7 383.3,229.4 385.2,230.9 387.1,229.7 388.9,229.4 390.8,230.9 392.7,229.7 394.5,229.4 396.4,230.9 398.2,229.7 400.1,229.4 402.0,230.9 403.8,229.7 405.7,229.4 407.6,230.9 409.4,229.7 411.3,229.4 413.1,230.9 415.0,229.7 416.9,229.4 418.7,230.9 420.6,229.7 422.5,229.4 424.3,230.9 426.2,229.7 428.1,229.4 429.9,230.9 431.8,229.7 433.6,229.4 435.5,230.9 437.4,229.7 439.2,229.4 441.1,230.9 443.0,229.7 444.8,229.4 446.7,230.9 448.6,229.7 450.4,229.4 452.3,230.9 454.1,229.7 456.0,229.4 457.9,230.9 459.7,229.7 461.6,229.4 463.5,230.9 465.3,229.7 467.2,229.4 469.1,230.9 470.9,229.7 472.8,229.4 474.6,230.9 476.5,229.7 478.4,229.4 480.2,230.9 482.1,229.7 484.0,229.4 485.8,230.9 487.7,229.7 489.6,229.4 491.4,230.9 493.3,229.7 495.1,229.4 497.0,230.9 498.9,229.7 500.7,229.4 502.6,230.9 504.5,229.7 506.3,229.4 508.2,230.9 510.0,229.7 511.9,229.4 513.8,230.9 515.6,229.7 517.5,229.4 519.4,230.9 521.2,229.7 523.1,229.4 525.0,230.9 526.8,229.7 528.7,229.4 530.5,230.9 532.4,229.7 534.3,229.4 536.1,230.9 538.0,229.7" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="262" y1="16" x2="284" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="290" y="20" font-size="13" class="text-ink">your r</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">‖v_k ∓ u₁‖</text></svg>
</div>

<!-- table:cards -->

| run | r | observed rate | steps to 1e-8 |
| --- | --- | --- | --- |
| r = 0.5 | 0.5 | 0.5 | 27 |
| r = 0.9 | 0.9 | 0.9 | 175 |
| your r | 0.75 | 0.75 | 65 |

Measured: 27 steps at $r = 0.5$ and 175 at $r = 0.9$, a factor of 6.5. The observed rate settles on $r$ exactly: on log axes each run is a straight line of slope $\log_{10} r$.

</details>

</div>

**The browser's kernel.** The book's figure runs this Rust step on the symmetric
$2 \times 2$ matrix $\begin{bmatrix} 1 & m \\ m & d \end{bmatrix}$ (`mix` $= m$,
`ratio` $= d$). It multiplies, normalises, and reports $\|Av_k\|$ as the
eigenvalue: for a unit $v_k$ that is $\sqrt{v_k^{\mathsf T}A^2v_k}$, the Rayleigh
quotient of $A^2$, so it converges as fast as §2's estimate but returns only
$|\lambda_1|$. Its angle error compares with one eigenvector angle and ignores the
sign, so a start with $c_1 < 0$ settles on $-u_1$ and reports an error of $\pi$.

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/power.rs:57-139</summary>

```rust
/// The largest eigenvalue and its eigenvector angle, in closed form.
fn dominant(ratio: f64, mix: f64) -> (f64, f64) {
    let mean = 0.5 * (1.0 + ratio);
    let radius = (0.25 * (1.0 - ratio) * (1.0 - ratio) + mix * mix).sqrt();
    let lambda = mean + radius;
    let angle = (lambda - 1.0).atan2(mix);
    (lambda, angle)
}

fn multiply(x: f64, y: f64, ratio: f64, mix: f64) -> (f64, f64) {
    (x + mix * y, mix * x + ratio * y)
}

pub fn init(a: &mut Arena<'_>) -> Status {
    let ratio = a.params()[P_RATIO];
    let mix = a.params()[P_MIX];
    let angle = a.params()[P_ANGLE];
    if !ratio.is_finite() || !mix.is_finite() || !angle.is_finite() {
        return Status::BadParameter;
    }
    if ratio <= 0.0 || ratio >= 1.0 || mix.abs() >= 1.0 {
        return Status::BadParameter;
    }
    let (lambda_exact, angle_exact) = dominant(ratio, mix);
    let state = a.state_mut();
    state[S_X] = angle.cos();
    state[S_Y] = angle.sin();
    let x = state[S_X];
    let y = state[S_Y];
    let rayleigh = x * (x + mix * y) + y * (mix * x + ratio * y);
    let out = a.out_mut();
    for value in out.iter_mut() {
        *value = 0.0;
    }
    out[O_ANGLE] = angle;
    out[O_LAMBDA] = rayleigh;
    out[O_REFERENCE] = angle_exact;
    out[O_REFERENCE + 1] = lambda_exact;
    let diag = a.diag_mut();
    diag[D_ITER] = 0.0;
    diag[D_LAMBDA] = rayleigh;
    diag[D_ANGLE] = angle;
    diag[D_ERROR] = (angle - angle_exact).abs();
    Status::Ok
}

pub fn step(a: &mut Arena<'_>) -> Status {
    let ratio = a.params()[P_RATIO];
    let mix = a.params()[P_MIX];
    if !ratio.is_finite() || !mix.is_finite() {
        return Status::BadParameter;
    }
    let iteration = a.diag()[D_ITER] as usize;
    let (_, angle_exact) = dominant(ratio, mix);
    let (x, y) = {
        let state = a.state();
        (state[S_X], state[S_Y])
    };
    let (mut next_x, mut next_y) = multiply(x, y, ratio, mix);
    let norm = (next_x * next_x + next_y * next_y).sqrt();
    if !norm.is_finite() || norm == 0.0 {
        return Status::Unstable;
    }
    next_x /= norm;
    next_y /= norm;
    let angle = next_y.atan2(next_x);
    let state = a.state_mut();
    state[S_X] = next_x;
    state[S_Y] = next_y;
    let slot = (iteration + 1).min(HISTORY - 1);
    let out = a.out_mut();
    out[O_ANGLE + slot] = angle;
    out[O_LAMBDA + slot] = norm;
    let diag = a.diag_mut();
    diag[D_ITER] += 1.0;
    diag[D_LAMBDA] = norm;
    diag[D_ANGLE] = angle;
    diag[D_ERROR] = (angle - angle_exact).abs();
    if !next_x.is_finite() || !next_y.is_finite() {
        return Status::Unstable;
    }
    Status::Ok
}
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When power iteration breaks</summary>

- **Assumes:** a strictly dominant eigenvalue, $|\lambda_1| > |\lambda_2|$, and a start vector with $c_1 \ne 0$
- **When it fails:** with $|\lambda_1| = |\lambda_2|$ (a pair $\pm\lambda$, or a complex pair) the iterate never settles; with a ratio near 1 it crawls, about $2.3/(1 - r)$ steps per digit
- **Check:** measure the observed rate from successive differences of the estimate; if it sits near 1 or does not settle, switch to a shift

</details>

## 2. The Rayleigh quotient

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a matrix $A \in \mathbb{R}^{n \times n}$, an eigenpair $(\lambda_1, u_1)$ and an approximate eigenvector $x = u_1 + \varepsilon w$, find the eigenvalue estimate $s \in \mathbb{R}$ that minimises $\lVert Ax - sx \rVert$, and how its error $\lvert \rho(x) - \lambda_1 \rvert$ depends on $\varepsilon$, for symmetric $A$ and for a non-symmetric $B$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $A$ | $\mathbb{R}^{n \times n}$ | symmetric, $A = A^{\mathsf T}$; the running example, $n = 3$ |
| $B$ | $\mathbb{R}^{3 \times 3}$ | non-symmetric, $B = S\Lambda S^{-1}$ with the same eigenvalues as $A$ and a fixed invertible $S$ |
| $\lambda_1,\ u_1$ | $\mathbb{R},\ \mathbb{R}^n$ | the eigenpair estimated, $\lVert u_1 \rVert = 1$ |
| $x$ | $\mathbb{R}^n \setminus \{0\}$ | the approximate eigenvector |
| $w$ | $\mathbb{R}^n$ | the direction of the error, $w \perp u_1$, $\lVert w \rVert = 1$ |
| $\varepsilon$ | $\mathbb{R}_{>0}$ | the size of the vector error; the slider sets $\log_{10}\varepsilon$ |
| $\rho$ | $\mathbb{R}^n \setminus \{0\} \to \mathbb{R}$ | the Rayleigh quotient, $\rho(x) = x^{\mathsf T}Ax / x^{\mathsf T}x$ |
| $\nabla \rho$ | $\mathbb{R}^n \setminus \{0\} \to \mathbb{R}^n$ | its gradient |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Starting from an eigenpair $(\lambda_1, u_1)$ of $A$ (symmetric) or $B$ (non-symmetric with the same spectrum), perturbing $u_1$ by $\varepsilon w$ along a unit orthogonal direction $w \perp u_1$ gives an approximate eigenvector $x \in \mathbb{R}^n \setminus \{0\}$. Evaluating the Rayleigh quotient $\rho : \mathbb{R}^n \setminus \{0\} \to \mathbb{R}$ maps $x$ to the scalar $s$ minimising $\lVert Ax - sx \rVert$, while its gradient $\nabla\rho(x) \in \mathbb{R}^n$ measures how sensitive $\rho$ is to small moves of $x$. Every symbol is dimensionless; the slider sweeps $\log_{10}\varepsilon$ so we can compare $\lvert\rho(x) - \lambda_1\rvert$ for $A$ and $B$ as $\varepsilon$ shrinks.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\rho(x)$ — scale-invariant Rayleigh quotient</summary>

Defined on $\mathbb{R}^n \setminus \{0\}$ by $\rho(x) = x^{\mathsf T}Ax / x^{\mathsf T}x$ (and likewise with $B$). Rescaling $x \mapsto \alpha x$ ($\alpha \ne 0$) cancels between numerator and denominator, so $\rho(x)$ depends only on the direction of $x$ and simplifies to $x^{\mathsf T}Ax$ when $\lVert x \rVert = 1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$w$ and $\varepsilon$ — decomposed vector error</summary>

Writing $x = u_1 + \varepsilon w$ with $w \perp u_1$ and $\lVert w \rVert = 1$ isolates the directional error from any harmless rescaling along $u_1$. Orthogonality gives $\lVert x \rVert^2 = 1 + \varepsilon^2$.

</details>

<details class="nb-fold" markdown="1">
<summary>$B = S\Lambda S^{-1}$ — same eigenvalues, no symmetry</summary>

A similarity transform leaves the spectrum $\Lambda$ unchanged, so $B$ has the exact same eigenvalues as $A$. Because $S$ is invertible but not orthogonal ($S^{-1} \ne S^{\mathsf T}$), $B^{\mathsf T} \ne B$ and its eigenvectors are not mutually orthogonal.

</details>

<details class="nb-fold" markdown="1">
<summary>$\nabla \rho(x)$ — gradient in $\mathbb{R}^n$</summary>

The map $\nabla\rho : \mathbb{R}^n \setminus \{0\} \to \mathbb{R}^n$ collects the partial derivatives of the scalar $\rho(x)$ with respect to the $n$ coordinates of $x$. Its behaviour at $x = u_1$ governs how $\lvert\rho(x) - \lambda_1\rvert$ responds to $\varepsilon$.

</details>

</details>

</details>

Given an approximate eigenvector $x$, the best eigenvalue estimate in the
least-squares sense, $\min_{s \in \mathbb{R}} \|Ax - sx\|$, is the **Rayleigh quotient**

$$
\rho(x) = \frac{x^{\mathsf T}Ax}{x^{\mathsf T}x}.
$$

For symmetric $A$ its gradient is $\nabla \rho = \frac{2}{x^{\mathsf T}x}(Ax - \rho(x)\,x)$,
which is zero exactly at the eigenvectors. Near a stationary point a function moves
quadratically: with $x = u_1 + \varepsilon w$, $w \perp u_1$, $\|w\| = 1$,

$$
\rho(x) - \lambda_1 = \frac{\varepsilon^2 (w^{\mathsf T}Aw - \lambda_1)}{1 + \varepsilon^2}
= O(\varepsilon^2).
$$

For a non-symmetric $B$ the cross term $\varepsilon\, u_1^{\mathsf T}Bw$ survives,
and the error is $O(\varepsilon)$. Move $\varepsilon$: the symmetric error falls two
decades per decade, the non-symmetric one only one. The non-symmetric $B$ below has
the same eigenvalues as $A$.

<!-- table:cards -->

| $\varepsilon$ | error of $\rho$, symmetric $A$ | error of $\rho$, non-symmetric $B$ |
|---|---|---|
| 1.0e-03 | 1.73e-06 | 9.69e-04 |

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-eb49b928a3" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="error (eigenvalue error is relative) against step k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">9.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">19.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">29.2</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">39</text><line x1="74" y1="234.2" x2="538" y2="234.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="238.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="185.8" x2="538" y2="185.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="189.8" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="137.4" x2="538" y2="137.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="141.4" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="89.0" x2="538" y2="89.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="93.0" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="40.6" x2="538" y2="40.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="44.6" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,45.1 85.9,48.2 97.8,50.7 109.7,53.1 121.6,55.5 133.5,57.9 145.4,60.3 157.3,62.7 169.2,65.1 181.1,67.4 193.0,69.8 204.9,72.2 216.8,74.6 228.7,77.0 240.6,79.4 252.5,81.8 264.4,84.2 276.3,86.6 288.2,89.0 300.1,91.4 311.9,93.8 323.8,96.2 335.7,98.6 347.6,101.0 359.5,103.4 371.4,105.8 383.3,108.1 395.2,110.5 407.1,112.9 419.0,115.3 430.9,117.7 442.8,120.1 454.7,122.5 466.6,124.9 478.5,127.3 490.4,129.7 502.3,132.1 514.2,134.5 526.1,136.9 538.0,139.3" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">vector, A</text><polyline points="74.0,53.6 85.9,60.6 97.8,66.0 109.7,70.8 121.6,75.6 133.5,80.4 145.4,85.2 157.3,90.0 169.2,94.8 181.1,99.6 193.0,104.3 204.9,109.1 216.8,113.9 228.7,118.7 240.6,123.5 252.5,128.3 264.4,133.1 276.3,137.9 288.2,142.7 300.1,147.4 311.9,152.2 323.8,157.0 335.7,161.8 347.6,166.6 359.5,171.4 371.4,176.2 383.3,181.0 395.2,185.7 407.1,190.5 419.0,195.3 430.9,200.1 442.8,204.9 454.7,209.4 466.6,213.9 478.5,218.3 490.4,222.4 502.3,225.1 514.2,230.9 526.1,227.2 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="184" y1="16" x2="206" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="212" y="20" font-size="13" class="text-ink">quotient, A</text><polyline points="74.0,46.6 85.9,50.6 97.8,54.4 109.7,57.7 121.6,60.7 133.5,63.5 145.4,66.2 157.3,68.8 169.2,71.3 181.1,73.7 193.0,76.2 204.9,78.6 216.8,81.0 228.7,83.4 240.6,85.8 252.5,88.2 264.4,90.6 276.3,93.0 288.2,95.4 300.1,97.8 311.9,100.2 323.8,102.6 335.7,105.0 347.6,107.4 359.5,109.8 371.4,112.2 383.3,114.6 395.2,116.9 407.1,119.3 419.0,121.7 430.9,124.1 442.8,126.5 454.7,128.9 466.6,131.3 478.5,133.7 490.4,136.1 502.3,138.5 514.2,140.9 526.1,143.3 538.0,145.7" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="310" y1="16" x2="332" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="338" y="20" font-size="13" class="text-ink">quotient, B</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">error (eigenvalue error is relative)</text></svg>
</div>

Observed rates: vector, A **0.634**, quotient, A **0.402**, quotient, B **0.634**. The square of the vector's rate is 0.402. The symmetric eigenvalue reaches rounding in about half the steps the vector needs.

</details>

</div>

> **Watch out.** Expecting the doubled digits from any matrix.
>
> The squaring needs $A = A^{\mathsf T}$. For the non-symmetric $B$, with the same eigenvalues, the quotient's error falls at the vector's rate, $0.634$, not $0.402$. (The right estimate there uses the left eigenvector as well: $y^{\mathsf T}Bx / y^{\mathsf T}x$.)
>
> **Check:** log the eigenvalue's successive differences; their ratio should be the square of the vector's ratio, and if it equals it, the matrix is not symmetric.

<details class="nb-breaks" markdown="1">
<summary>When the Rayleigh quotient breaks</summary>

- **Assumes:** a symmetric matrix, so the quotient is stationary at every eigenvector
- **When it fails:** for a non-symmetric matrix the error is first order: no doubled digits, and the eigenvalue converges only as fast as the vector
- **Check:** compare the eigenvalue's observed rate with the vector's: it should be the square

</details>

## 3. Inverse iteration and shifts

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a symmetric $A \in \mathbb{R}^{n \times n}$ and a shift $\sigma \in \mathbb{R}$ that is not an eigenvalue of $A$, find the eigenpair $(\lambda, u)$ of $A$ whose $\lambda$ is nearest $\sigma$, by power iteration on $(A - \sigma I)^{-1}$ without forming the inverse, and find its rate.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $A$ | $\mathbb{R}^{n \times n}$ | symmetric; the running example, eigenvalues $3 - \sqrt 3,\ 3,\ 3 + \sqrt 3$ |
| $\sigma$ | $\mathbb{R} \setminus \{\lambda_1, \dots, \lambda_n\}$ | the shift, set by the slider |
| $\mu$ | $\mathbb{R}$ | an eigenvalue of $(A - \sigma I)^{-1}$; $\lambda = \sigma + 1/\mu$ |
| $\lambda_{\text{near}},\ \lambda_{\text{next}}$ | $\mathbb{R}$ | the eigenvalues of $A$ nearest and next nearest $\sigma$ |
| $P,\ L,\ U$ | $\mathbb{R}^{n \times n}$ | permutation, unit lower and upper triangular factors, $P(A - \sigma I) = LU$, computed once |
| $v_k,\ w$ | $\mathbb{R}^n$ | the iterate and the solve's result, $(A - \sigma I)w = v_k$, $v_{k+1} = w / \lVert w \rVert$ |
| $\kappa(A - \sigma I)$ | $[1, \infty)$ | the 2-norm condition number (M03) |
| $\rho_k$ | $\mathbb{R}$ | Rayleigh quotient iteration's shift at step $k$, $\rho_k = \rho(v_k)$, the Rayleigh quotient of §2 |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Choosing a shift $\sigma \in \mathbb{R}$ away from the spectrum of symmetric $A$ defines the invertible shifted matrix $A - \sigma I$, whose eigenvalues $\lambda_i - \sigma$ invert to $\mu_i = 1/(\lambda_i - \sigma)$ under $(A - \sigma I)^{-1}$. Factorising $P(A - \sigma I) = LU$ once lets each step solve $(A - \sigma I)w = v_k$ and normalise $v_{k+1} = w/\lVert w \rVert$, targeting the eigenvalue $\lambda_{\text{near}}$ closest to $\sigma$ against its runner-up $\lambda_{\text{next}}$. All quantities are dimensionless; $\kappa(A - \sigma I)$ tracks the shifted matrix's conditioning as $\sigma$ nears an eigenvalue, and $\rho_k = \rho(v_k)$ lets the shift update at every step.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\sigma$ and $\mu$ — shifting and inverting the spectrum</summary>

Excluding $\{\lambda_1, \dots, \lambda_n\}$ keeps $A - \sigma I$ non-singular so $(A - \sigma I)^{-1}$ exists. An eigenpair $(\mu, u)$ of $(A - \sigma I)^{-1}$ maps back to $A$ via $\lambda = \sigma + 1/\mu$ with the exact same eigenvector $u$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lambda<em>{\text{near}},\ \lambda</em>{\text{next}}$ — ordered by distance to $\sigma$</summary>

Unlike §1, where eigenvalues were ordered by $\lvert\lambda_i\rvert$, here they are ordered by $\lvert\lambda_i - \sigma\rvert$: $\lambda_{\text{near}}$ minimises that distance and $\lambda_{\text{next}}$ is second closest. Dragging the $\sigma$ slider across the spectrum swaps which eigenvalues of $A$ play each role.

</details>

<details class="nb-fold" markdown="1">
<summary>$P,\ L,\ U$ and $w$ — solve without forming the inverse</summary>

The LU factorisation $P(A - \sigma I) = LU$ (M03) is computed once for a fixed $\sigma$, then reused to solve $(A - \sigma I)w = v_k$ in $O(n^2)$ work per step. Note $w$ is the unnormalised solve result before rescaling to $v_{k+1} = w/\lVert w \rVert$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa(A - \sigma I)$ and $\rho_k$ — near-singular and moving shifts</summary>

For symmetric $A$, $\kappa(A - \sigma I) = \max_i\lvert\lambda_i - \sigma\rvert / \min_i\lvert\lambda_i - \sigma\rvert$, which grows arbitrarily large as $\sigma$ approaches $\lambda_{\text{near}}$. Rayleigh quotient iteration replaces the fixed $\sigma$ with $\rho_k = \rho(v_k)$ from §2 at each step $k$, so $A - \rho_k I$ changes and requires a fresh factorisation every step.

</details>

</details>

</details>

Power iteration only reaches the largest $|\lambda|$. To reach another, change the
matrix, not the method. If $Au = \lambda u$ then

$$
(A - \sigma I)^{-1} u = \frac{1}{\lambda - \sigma}\, u,
$$

so the eigenvectors are unchanged and the eigenvalue **nearest** $\sigma$ becomes
the largest. Power iteration on $(A - \sigma I)^{-1}$ therefore finds it, at the rate

$$
\frac{|\lambda_{\text{near}} - \sigma|}{|\lambda_{\text{next}} - \sigma|},
$$

and $\lambda = \sigma + 1/\mu$ recovers it from the iteration's eigenvalue $\mu$.
The inverse is never formed: each step solves $(A - \sigma I)\,w = v$. That is M03:
factor once, $P(A - \sigma I) = LU$ for $O(n^3)$, then two triangular solves,
$O(n^2)$, per step. Move $\sigma$ across the spectrum $1.27,\ 3,\ 4.73$.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="vector error against step k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10.8</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">20.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">30.2</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">40</text><line x1="74" y1="234.2" x2="538" y2="234.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="238.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="187.2" x2="538" y2="187.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="191.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="140.2" x2="538" y2="140.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="144.2" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="93.2" x2="538" y2="93.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="97.2" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="46.2" x2="538" y2="46.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="50.2" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,47.7 85.9,51.9 97.8,57.1 109.7,62.4 121.6,67.8 133.5,73.1 145.4,78.5 157.3,83.8 169.2,89.2 181.1,94.5 193.0,99.8 204.9,105.2 216.8,110.5 228.7,115.9 240.6,121.2 252.5,126.5 264.4,131.9 276.3,137.2 288.2,142.6 300.1,147.9 311.9,153.3 323.8,158.6 335.7,163.9 347.6,169.3 359.5,174.6 371.4,180.0 383.3,185.3 395.2,190.7 407.1,196.0 419.0,201.4 430.9,206.6 442.8,212.2 454.7,217.2 466.6,224.1 478.5,225.9 490.4,230.9 502.3,227.8 514.2,229.6 526.1,227.8 538.0,229.6" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">inverse iteration at σ</text><polyline points="74.0,45.1 85.9,46.8 97.8,49.3 109.7,51.7 121.6,54.0 133.5,56.3 145.4,58.6 157.3,60.9 169.2,63.2 181.1,65.5 193.0,67.9 204.9,70.2 216.8,72.5 228.7,74.8 240.6,77.2 252.5,79.5 264.4,81.8 276.3,84.1 288.2,86.5 300.1,88.8 311.9,91.1 323.8,93.4 335.7,95.8 347.6,98.1 359.5,100.4 371.4,102.7 383.3,105.1 395.2,107.4 407.1,109.7 419.0,112.0 430.9,114.4 442.8,116.7 454.7,119.0 466.6,121.4 478.5,123.7 490.4,126.0 502.3,128.3 514.2,130.7 526.1,133.0 538.0,135.3" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="288" y1="16" x2="310" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="316" y="20" font-size="13" class="text-ink">power iteration on A</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">vector error</text></svg>
</div>

<!-- table:cards -->

| $\sigma$ | eigenvalue found | predicted rate | observed rate |
|---|---|---|---|
| 2.55 | 3.0000000000 | 0.3510 | 0.3510 |

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-389403f906" data-nb-payload="{&quot;id&quot;:&quot;pred-389403f906&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §3&quot;}" markdown="1">

**Predict first.** Put $\sigma = 3 + 10^{-10}$, a hair from the eigenvalue 3. Now $A - \sigma I$ has condition number about $10^{10}$ (M03: expect to lose ten digits in the solve). After one step of inverse iteration the eigenvector's error is about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-389403f906" value="0"><span>1, noise: the solve has lost ten digits</span></label>
  <label class="nb-option"><input type="radio" name="pred-389403f906" value="1"><span>1e-10, then rounding level a step later</span></label>
  <label class="nb-option"><input type="radio" name="pred-389403f906" value="2"><span>1e-6, six digits left after losing ten</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The solve's error is huge, but it points along the eigenvector you want, and normalising throws away the length. The direction is accurate.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The wanted component grows by $10^{10}$ and the rest by about 1, so one step leaves a relative error near $10^{-10}$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That treats $\kappa(A - \sigma I)$ as a loss in every direction. The lost digits are all in the length along $u$, which the method discards.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 1e-10, then rounding level a step later.** The wanted component grows by $10^{10}$ and the rest by about 1, so one step leaves a relative error near $10^{-10}$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-389403f906" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

$\kappa(A - \sigma I)$ = 1.73e+10. Eigenvector errors after steps 1,
2, 3: 1.6e-10, 3.5e-16, 3.5e-16; the eigenvalue found is
3.000000000000001. The near-singularity is the *point* of the method, not a
hazard: the closer the shift, the faster it converges. Only an exactly zero
pivot fails (at $\sigma = 3$ exactly, LU of this matrix has one), and moving
$\sigma$ by $\epsilon\|A\|$ cures it.

**Rayleigh quotient iteration** takes this to its end: use the current
Rayleigh quotient as the shift at every step. The rate then tends to zero,
and for symmetric $A$ the error is cubed each step: the digits roughly
triple. From $v_0 = (1,1,1)$:

<!-- table:cards -->

| step | shift $\rho_k$ | error of $\rho_k$ |
|---|---|---|
| 0 | 4.333333333333335 | 4.0e-01 |
| 1 | 4.707417179712695 | 2.5e-02 |
| 2 | 4.732046272438820 | 4.5e-06 |
| 3 | 4.732050807568878 | 8.9e-16 |
| 4 | 4.732050807568877 | 1.8e-15 |

The price: a new factorisation every step, since the shift moves, and no control over *which* eigenvalue it lands on.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When inverse iteration breaks</summary>

- **Assumes:** a shift strictly nearer the wanted eigenvalue than any other, and a factorisation with no exactly zero pivot
- **When it fails:** a shift midway between two eigenvalues gives a rate of 1 and no convergence; a shift exactly on an eigenvalue gives a zero pivot and infinities
- **Check:** watch the residual $\|Av - \rho v\|$ fall; on a zero pivot, move $\sigma$ by about $\epsilon\|A\|$

</details>

## 4. What symmetry guarantees

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $A \in \mathbb{R}^{n \times n}$ and a perturbation $E \in \mathbb{R}^{n \times n}$ with $\lVert E \rVert_2 = \delta$, bound the distance from each eigenvalue of $A + E$ to the nearest eigenvalue of $A$: for symmetric $A$, for diagonalisable $A = V\Lambda V^{-1}$, and for the defective Jordan block $J$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $A$ | $\mathbb{R}^{n \times n}$ | the matrix; when symmetric, $A = Q\Lambda Q^{\mathsf T}$, as for the running example |
| $Q$ | $\mathbb{R}^{n \times n}$ | orthogonal, $Q^{\mathsf T}Q = I$; its columns are eigenvectors |
| $\Lambda$ | $\mathbb{C}^{n \times n}$ | diagonal, the eigenvalues |
| $V$ | $\mathbb{C}^{n \times n}$ | invertible eigenvector matrix of a diagonalisable matrix |
| $\kappa(V)$ | $[1, \infty)$ | $\lVert V \rVert_2 \lVert V^{-1} \rVert_2$, M03's condition number |
| $E$ | $\mathbb{R}^{n \times n}$ | the perturbation: $\pm\delta$ in $A$'s $(1,3)$ and $(3,1)$ entries, or in $J$'s $(2,1)$ entry |
| $\delta$ | $\mathbb{R}_{>0}$ | its size; the slider sets $\log_{10}\delta$, the switch its sign |
| $J$ | $\mathbb{R}^{2 \times 2}$ | the Jordan block below: one eigenvalue, one eigenvector |
| $e_j$ | $\mathbb{R}^n$ | the $j$-th standard basis vector |
| $\kappa(A)$ | $[1, \infty)$ | in the M04 aside, $A$'s condition number, $\lambda_{\max}/\lambda_{\min}$ for symmetric positive definite $A$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Adding a perturbation $E \in \mathbb{R}^{n \times n}$ of 2-norm $\delta$ to $A$ (or to the $2 \times 2$ Jordan block $J$) shifts its eigenvalues in $\mathbb{C}$ by an amount governed by the matrix's eigendecomposition. For diagonalisable $A = V\Lambda V^{-1}$, the eigenvector condition number $\kappa(V)$ enters the bound — collapsing to $\kappa(Q) = 1$ when $A$ is symmetric ($V = Q$ orthogonal) — whereas $J$ has no invertible $V$ at all. Every quantity is dimensionless; the slider sets $\log_{10}\delta$ and the switch flips the sign of $E$, while $\kappa(A)$ ties the spectrum back to M04's gradient-descent rate.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$Q$ vs $V$ — orthogonal versus general eigenbasis</summary>

For real symmetric $A$, $Q \in \mathbb{R}^{n \times n}$ satisfies $Q^{\mathsf T}Q = I$, so $Q^{-1} = Q^{\mathsf T}$ and $\kappa(Q) = 1$. For a general diagonalisable matrix, $V \in \mathbb{C}^{n \times n}$ need only be invertible; nearly parallel columns can make $\kappa(V)$ arbitrarily large.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Lambda$ in $\mathbb{C}^{n \times n}$</summary>

Even when $A$ and $E$ have purely real entries, non-symmetric matrices can have complex eigenvalues, so $\Lambda$ and $V$ live over $\mathbb{C}$ in general. Symmetry restricts both $\Lambda$ and $Q$ to $\mathbb{R}^{n \times n}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa(V)$ vs $\kappa(A)$ — two different condition numbers</summary>

$\kappa(V) = \lVert V \rVert_2 \lVert V^{-1} \rVert_2$ measures how non-orthogonal the eigenvectors are and controls eigenvalue sensitivity under perturbations $E$. By contrast, $\kappa(A) = \lambda_{\max}/\lambda_{\min}$ (for SPD $A$) measures the spread of the eigenvalues themselves and governs linear-solve and gradient-descent behaviour (M03, M04).

</details>

<details class="nb-fold" markdown="1">
<summary>$J$ and $e_j$ — a defective matrix and its perturbation</summary>

The $2 \times 2$ Jordan block $J = \begin{bmatrix} 1 & 1 \\ 0 & 1 \end{bmatrix}$ has repeated eigenvalue $1$ with only a one-dimensional eigenspace, so no invertible $V$ satisfies $J = V\Lambda V^{-1}$. Its perturbation $E = \pm\delta e_2 e_1^{\mathsf T}$ places $\pm\delta$ in the $(2, 1)$ entry, where $e_j$ is the $j$-th standard basis vector.

</details>

<details class="nb-fold" markdown="1">
<summary>$\delta$ and $E$ — magnitude and sign</summary>

$\delta > 0$ is the 2-norm $\lVert E \rVert_2$ set by the $\log_{10}\delta$ slider. The switch toggles the sign of the perturbed entry (or symmetric corner pair in $A$) between $+\delta$ and $-\delta$.

</details>

</details>

</details>

For real $A = A^{\mathsf T}$ the **spectral theorem** gives $A = Q\Lambda Q^{\mathsf T}$
with $Q$ orthogonal and $\Lambda$ real: real eigenvalues, and an orthonormal set of
eigenvectors even when eigenvalues repeat.

**Eigenvalues are well conditioned.** For any diagonalisable $A = V\Lambda V^{-1}$
and a perturbation $E$, each eigenvalue of $A + E$ lies within
$\kappa(V)\,\|E\|_2$ of an eigenvalue of $A$ (Bauer–Fike). The condition number is
M03's, applied to the eigenvector matrix. Symmetric means $V = Q$, $\kappa(Q) = 1$:
an eigenvalue moves no more than the perturbation. A non-symmetric matrix can have
$\kappa(V)$ huge, or no eigenbasis at all, like the Jordan block and its perturbation

$$
J = \begin{bmatrix} 1 & 1 \\ 0 & 1 \end{bmatrix},
\qquad
J + \begin{bmatrix} 0 & 0 \\ \delta & 0 \end{bmatrix}.
$$

Bauer–Fike says nothing here, since $J$ has no $V$. Predict before you compute.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-2350b8a7e0" data-nb-payload="{&quot;id&quot;:&quot;pred-2350b8a7e0&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §4&quot;}" markdown="1">

**Predict first.** Perturb one entry of $J$ by $\delta = 10^{-10}$. Its eigenvalues move by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-2350b8a7e0" value="0"><span>1e-10, the size of the perturbation</span></label>
  <label class="nb-option"><input type="radio" name="pred-2350b8a7e0" value="1"><span>1e-5</span></label>
  <label class="nb-option"><input type="radio" name="pred-2350b8a7e0" value="2"><span>1e-20, the square of the perturbation</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the symmetric guarantee. $J$ has no eigenbasis, and its eigenvalues move by $\sqrt{\delta} = 10^{-5}$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The characteristic polynomial is $(1-\lambda)^2 - \delta$, so $\lambda = 1 \pm \sqrt\delta$: a perturbation in the tenth digit moves the eigenvalue in the fifth.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Squaring is what the Rayleigh quotient does to a vector error. Here the root of the characteristic polynomial takes a square root instead.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 1e-5.** The characteristic polynomial is $(1-\lambda)^2 - \delta$, so $\lambda = 1 \pm \sqrt\delta$: a perturbation in the tenth digit moves the eigenvalue in the fifth.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-2350b8a7e0" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

The characteristic polynomial of $J + \delta e_2e_1^{\mathsf T}$ is
$(1 - \lambda)^2 - \delta$, so its eigenvalues are $1 \pm \sqrt\delta$.

**Real stays real, for symmetric matrices only.** With $-\delta$ instead, they
become $1 \pm i\sqrt{\delta}$: a real matrix, nudged in its tenth digit, with
complex eigenvalues. A symmetric matrix cannot do that. Below, $A$ gets $\delta$
in its two corner entries (staying symmetric) and $J$ gets it in one.

<!-- table:cards -->

| matrix | computed eigenvalues | largest move |
|---|---|---|
| $A + \delta$ (symmetric) | 1.267949192464, 2.999999999933, 4.732050807602 | 6.7e-11 |
| $J + \delta$ | 1.00001000 +0.00000000i, 0.99999000 +0.00000000i | 1.0e-05 |

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="largest eigenvalue move against perturbation δ"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁴</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹¹</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁸</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁵</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="228.4" x2="538" y2="228.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="232.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁴</text><line x1="74" y1="186.1" x2="538" y2="186.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="190.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹¹</text><line x1="74" y1="143.8" x2="538" y2="143.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="147.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="101.5" x2="538" y2="101.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="105.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="59.2" x2="538" y2="59.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="63.2" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,230.9 93.3,224.0 112.7,216.8 132.0,209.7 151.3,202.7 170.7,195.6 190.0,188.6 209.3,181.5 228.7,174.5 248.0,167.4 267.3,160.4 286.7,153.3 306.0,146.3 325.3,139.2 344.7,132.2 364.0,125.1 383.3,118.1 402.7,111.0 422.0,104.0 441.3,97.0 460.7,89.9 480.0,82.9 499.3,75.8 518.7,68.8 538.0,61.7" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">A (symmetric)</text><polyline points="74.0,129.7 93.3,126.2 112.7,122.7 132.0,119.1 151.3,115.6 170.7,112.1 190.0,108.6 209.3,105.0 228.7,101.5 248.0,98.0 267.3,94.5 286.7,90.9 306.0,87.4 325.3,83.9 344.7,80.4 364.0,76.9 383.3,73.3 402.7,69.8 422.0,66.3 441.3,62.8 460.7,59.2 480.0,55.7 499.3,52.2 518.7,48.7 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="216" y1="16" x2="238" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="244" y="20" font-size="13" class="text-ink">J (Jordan block)</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">perturbation δ</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">largest eigenvalue move</text></svg>
</div>

Read the slopes as M01 read an order: slope 1 for the symmetric matrix, slope
$\tfrac12$ for the Jordan block. A defective eigenvalue has a square-root
sensitivity, and no algorithm can remove it: it belongs to the problem.

**M04 again.** Gradient descent on $\tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$
with the best fixed step contracts by $(\kappa(A) - 1)/(\kappa(A) + 1)$ per step,
where $\kappa(A) = \lambda_{\max}/\lambda_{\min}$. Here
$\kappa(A)$ = 3.7321, rate 0.5774, and the
step must stay below $2/\lambda_{\max}$ = 0.4226. Both ends of
the spectrum decide an optimiser's speed; power iteration finds the top one
cheaply, and inverse iteration at $\sigma = 0$ finds the bottom one.

</details>

</div>

## 5. What you actually call: `eigh` and the QR algorithm

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a dense symmetric $A \in \mathbb{R}^{n \times n}$, find every eigenpair at once: an orthogonal $V$ and a real diagonal $\Lambda$ with $AV = V\Lambda$, by orthogonal similarity transforms in $O(n^3)$ flops.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $A$ | $\mathbb{R}^{n \times n}$ | symmetric and dense; the running example is already tridiagonal, and a random $n = 200$ matrix tests `eigh` |
| $Q$ | $\mathbb{R}^{n \times n}$ | orthogonal, a product of Householder reflections |
| $T$ | $\mathbb{R}^{n \times n}$ | symmetric tridiagonal, $T = Q^{\mathsf T}AQ$ |
| $T_k,\ A_k$ | $\mathbb{R}^{n \times n}$ | the QR algorithm's iterate after $k \in \mathbb{N}$ steps; $A_k$ when it starts from $A$ |
| $Q_k,\ R_k$ | $\mathbb{R}^{n \times n}$ | orthogonal and upper triangular, $T_k = Q_kR_k$, $T_{k+1} = R_kQ_k$ |
| $\mu$ | $\mathbb{R}$ | the shift, the iterate's bottom-right entry |
| $V,\ \Lambda$ | $\mathbb{R}^{n \times n}$ | `eigh`'s output: eigenvectors $v_i$ as columns, eigenvalues $\lambda_i$ on the diagonal |
| $E$ | $\mathbb{R}^{n \times n}$ | the backward error: the computed eigenvalues are exact for $A + E$ |
| $\epsilon$ | $\mathbb{R}_{>0}$ | machine precision, about $10^{-16}$ in double |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given a dense symmetric $A \in \mathbb{R}^{n \times n}$, `eigh` first applies an orthogonal similarity $T = Q^{\mathsf T}AQ$ to produce a symmetric tridiagonal $T$ with the same eigenvalues, then runs shifted QR steps $T_k - \mu I = Q_k R_k$, $T_{k+1} = R_k Q_k + \mu I$ until the off-diagonal entries vanish. Accumulating the orthogonal transforms yields the computed eigenpairs $(V, \Lambda)$ with $AV \approx V\Lambda$, exact for a perturbed matrix $A + E$ whose backward error $E$ scales with machine precision $\epsilon$. All quantities are dimensionless; the slider steps $k$ through unshifted QR iterates $A_k$ on the already-tridiagonal running example $A$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$Q$ vs $Q_k$ — initial reduction versus QR step</summary>

$Q$ is the single product of Householder reflections that reduces dense $A$ to tridiagonal $T = Q^{\mathsf T}AQ$ in $O(n^3)$ flops before iteration begins. Each $Q_k$ is the orthogonal factor from one QR factorisation $T_k = Q_k R_k$ (or shifted step) inside the iteration.

</details>

<details class="nb-fold" markdown="1">
<summary>$T<em>k$ vs $A</em>k$ — iterate notation</summary>

Both denote the matrix after $k$ QR steps: $T_k$ emphasises that a dense matrix is first reduced to tridiagonal form (which QR preserves), whereas $A_k$ appears in the display below because the running example $A$ is already tridiagonal so $T = A$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mu$ — the QR shift</summary>

Unlike §3, where $\mu$ stood for an eigenvalue of $(A - \sigma I)^{-1}$, here $\mu \in \mathbb{R}$ is the scalar shift subtracted before factorising — taken as the iterate's bottom-right entry in the shifted loop below.

</details>

<details class="nb-fold" markdown="1">
<summary>$E$ and $\epsilon$ — backward error and machine precision</summary>

Backward stability guarantees that the computed eigenvalues in $\Lambda$ are exact for some $A + E$ with $\lVert E \rVert_2$ of order $\epsilon\lVert A \rVert_2$, where $\epsilon \approx 2.2 \times 10^{-16}$ is double-precision machine epsilon (M01). Combined with §4's symmetric bound, that turns directly into an eigenvalue accuracy guarantee.

</details>

</details>

</details>

Power iteration finds one eigenpair at a speed set by a gap you do not control.
For a dense symmetric matrix, `numpy.linalg.eigh` (LAPACK) finds all of them:

1. **Reduce to tridiagonal form** $T = Q^{\mathsf T}AQ$ with Householder
   reflections, about $\tfrac43 n^3$ flops. A similarity transform keeps the
   eigenvalues; orthogonal $Q$ keeps the conditioning.
2. **Iterate on $T$.** The QR algorithm factors $T_k = Q_kR_k$ and forms
   $T_{k+1} = R_kQ_k = Q_k^{\mathsf T}T_kQ_k$, another similarity. Each step is
   power iteration on all columns at once (and inverse iteration on the last), so
   the subdiagonal entry $(i+1, i)$ shrinks by $|\lambda_{i+1}/\lambda_i|$ per step.
3. **Shift.** With a shift taken from the bottom corner (the Rayleigh quotient of
   the last column), that last step is Rayleigh quotient iteration, and the corner
   entry falls cubically. Deflate, repeat on the smaller block.

The result is **backward stable**: the computed eigenvalues are exact for some
$A + E$ with $\|E\| \approx \epsilon\|A\|$, and §4's symmetric bound turns that
into an absolute eigenvalue error of about $\epsilon\|A\|$. Move the slider to
run unshifted QR on $A$ (already tridiagonal).

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="off-diagonal entry against QR step"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">8.25</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">15.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">22.8</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">30</text><line x1="74" y1="241.7" x2="538" y2="241.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="245.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁸</text><line x1="74" y1="198.3" x2="538" y2="198.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="202.3" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁴</text><line x1="74" y1="155.0" x2="538" y2="155.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="159.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="111.6" x2="538" y2="111.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="115.6" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="68.2" x2="538" y2="68.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="72.2" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,46.1 90.0,46.7 106.0,47.4 122.0,48.6 138.0,50.3 154.0,52.2 170.0,54.3 186.0,56.4 202.0,58.5 218.0,60.7 234.0,62.8 250.0,65.0 266.0,67.1 282.0,69.3 298.0,71.4 314.0,73.5 330.0,75.7 346.0,77.8 362.0,80.0 378.0,82.1 394.0,84.3 410.0,86.4 426.0,88.6 442.0,90.7 458.0,92.9 474.0,95.0 490.0,97.2 506.0,99.3 522.0,101.4 538.0,103.6" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">|a₂₁|, no shift</text><polyline points="74.0,45.1 90.0,46.7 106.0,50.7 122.0,55.0 138.0,59.3 154.0,63.5 170.0,67.6 186.0,71.6 202.0,75.7 218.0,79.8 234.0,83.8 250.0,87.9 266.0,91.9 282.0,96.0 298.0,100.0 314.0,104.1 330.0,108.2 346.0,112.2 362.0,116.3 378.0,120.3 394.0,124.4 410.0,128.4 426.0,132.5 442.0,136.5 458.0,140.6 474.0,144.6 490.0,148.7 506.0,152.8 522.0,156.8 538.0,160.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="232" y1="16" x2="254" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="260" y="20" font-size="13" class="text-ink">|a₃₂|, no shift</text><polyline points="74.0,47.9 90.0,52.7 106.0,69.8 122.0,121.4 138.0,230.9 154.0,230.9 170.0,230.9 186.0,230.9 202.0,230.9 218.0,230.9 234.0,230.9 250.0,230.9 266.0,230.9 282.0,230.9 298.0,230.9 314.0,230.9 330.0,230.9 346.0,230.9 362.0,230.9 378.0,230.9 394.0,230.9 410.0,230.9 426.0,230.9 442.0,230.9 458.0,230.9 474.0,230.9 490.0,230.9 506.0,230.9 522.0,230.9 538.0,230.9" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="390" y1="16" x2="412" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="418" y="20" font-size="13" class="text-ink">|a₃₂|, shifted</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">QR step</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">off-diagonal entry</text></svg>
</div>

$$A_{6} = \begin{bmatrix} 4.679207 & 0.297905 & 0.000000\\ 0.297905 & 3.052418 & 0.027388\\ 0.000000 & 0.027388 & 1.268376 \end{bmatrix}$$

Observed rates at step 10: $|a_{21}|$ 0.6343 against
$\lambda_2/\lambda_1$ = 0.6340; $|a_{32}|$
0.4225 against $\lambda_3/\lambda_2$ = 0.4226.
The diagonal sorts itself largest first. The shifted corner entry needs a
handful of steps, not dozens.

On a random symmetric $200 \times 200$ matrix, `eigh` returns
$\max_i \|Av_i - \lambda_i v_i\| / \|A\|$ = 1.6e-15 and
$\max |V^{\mathsf T}V - I|$ = 2.7e-15: residual and
orthogonality both at rounding level, every pair at once, no rate to wait on.
Power iteration is still what you write when the matrix is too large to store
and you can only multiply by it; `scipy.sparse.linalg.eigsh` (Lanczos) is the
grown-up form, and its `sigma=` argument is §3's shift-invert.

**The trap.** Change $A$'s $(1,2)$ entry from 1 to 5, making it non-symmetric,
and call `eigh`: it returns 1.2679, 3.0000, 4.7321,
which are $A$'s eigenvalues, because `eigh` read only the lower triangle. The
true eigenvalues are 0.1049, 3.6027, 5.2924.

<details class="nb-breaks" markdown="1">
<summary>When `eigh` breaks</summary>

- **Assumes:** the matrix really is symmetric; `eigh` reads only one triangle
- **When it fails:** a non-symmetric input returns the eigenvalues of a different matrix, silently
- **Check:** `np.allclose(A, A.T)` before the call, and the residual $\|AV - V\Lambda\|$ after it

</details>

## 6. Natural frequencies and mode shapes

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given masses $m_s, m_u > 0$ and stiffnesses $k_s, k_t > 0$, find every pair $(\omega^2, \hat x) \in \mathbb{R} \times (\mathbb{R}^2 \setminus \{0\})$ with $K\hat x = \omega^2 M\hat x$, so that $x(t) = \hat x \cos\omega t$ solves $M\ddot x + Kx = 0$: the natural frequencies and mode shapes of the quarter car.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $m_s,\ m_u$ | $\mathbb{R}_{>0}$ | body (sprung) and wheel (unsprung) masses, kg; $m_s = 250$ kg, $m_u$ by slider |
| $k_s,\ k_t$ | $\mathbb{R}_{>0}$ | suspension and tyre stiffnesses, N/m; $k_s = 20$ kN/m, $k_t$ by slider |
| $t$ | $\mathbb{R}_{\ge 0}$ | time, s |
| $x$ | $C^2(\mathbb{R}_{\ge 0}, \mathbb{R}^2)$ | displacements of body and wheel from rest, m |
| $M,\ K$ | $\mathbb{R}^{2 \times 2}$ | mass (kg) and stiffness (N/m) matrices, symmetric, $M$ positive definite |
| $\omega_1,\ \omega_2$ | $\mathbb{R}_{\ge 0}$ | natural angular frequencies, rad/s, $\omega_1 \le \omega_2$; $f = \omega/2\pi$ in Hz |
| $\hat x$ | $\mathbb{R}^2 \setminus \{0\}$ | a mode shape: body and wheel amplitudes, defined up to scale |
| $X$ | $\mathbb{R}^{2 \times 2}$ | the mode shapes as columns, scaled so $X^{\mathsf T}MX = I$ |
| $L$ | $\mathbb{R}^{2 \times 2}$ | lower triangular Cholesky factor, $M = LL^{\mathsf T}$ |
| $y$ | $\mathbb{R}^2$ | $y = L^{\mathsf T}\hat x$, the symmetric problem's eigenvector |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The physical parameters — body and wheel masses $m_s, m_u$ (kg) and suspension and tyre stiffnesses $k_s, k_t$ (N/m) — assemble into the symmetric $2 \times 2$ mass matrix $M$ (kg) and stiffness matrix $K$ (N/m) in Newton's law $M\ddot x(t) + Kx(t) = 0$ for the displacements $x(t)$ (m). Substituting $x(t) = \hat x\cos\omega t$ converts the differential equation into the generalised eigenproblem $K\hat x = \omega^2 M\hat x$, where $\omega^2$ has units $(\text{N/m})/\text{kg} = \text{s}^{-2}$ ($\omega$ in rad/s, $f = \omega/2\pi$ in Hz). Factorising $M = LL^{\mathsf T}$ and setting $y = L^{\mathsf T}\hat x$ reduces it to a standard symmetric eigenproblem for $L^{-1}KL^{-\mathsf T}$, whose orthonormal eigenvectors map back to the $M$-orthogonal mode-shape matrix $X$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$x(t)$ vs $\hat x$ — motion versus mode shape</summary>

$x : \mathbb{R}_{\ge 0} \to \mathbb{R}^2$ is the time-varying vertical displacement vector (body first, wheel second, in m) from static equilibrium. $\hat x \in \mathbb{R}^2 \setminus \{0\}$ is a time-independent amplitude pattern (defined up to non-zero scale) in which both masses oscillate at the same frequency $\omega$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\omega<em>1,\ \omega</em>2$ vs $f$ — angular and ordinary frequency</summary>

The eigenvalue of $K\hat x = \omega^2 M\hat x$ is $\omega^2$ in $(\text{rad/s})^2$, ordered $0 \le \omega_1 \le \omega_2$. Taking $\sqrt{\omega^2}$ gives angular frequency $\omega$ in rad/s, and dividing by $2\pi$ converts to $f$ in Hz (cycles per second).

</details>

<details class="nb-fold" markdown="1">
<summary>$X$ — $M$-orthogonal mode shapes</summary>

The columns of $X$ are the two mode shapes $\hat x_1, \hat x_2$, scaled by `scipy.linalg.eigh(K, M)` so that $X^{\mathsf T}MX = I$ (giving $X$ units of $\text{kg}^{-1/2}$). They are orthogonal in the mass-weighted inner product $\hat x_1^{\mathsf T}M\hat x_2 = 0$, not in the ordinary Euclidean dot product $\hat x_1^{\mathsf T}\hat x_2$.

</details>

<details class="nb-fold" markdown="1">
<summary>$L$ and $y$ — symmetrising the generalised problem</summary>

Because $M$ is symmetric positive definite, it has a unique lower-triangular Cholesky factor $L$ with positive diagonal ($M = LL^{\mathsf T}$; for diagonal $M$ here, $L = \operatorname{diag}(\sqrt{m_s}, \sqrt{m_u})$). Changing variables to $y = L^{\mathsf T}\hat x$ yields the symmetric eigenproblem $(L^{-1}KL^{-\mathsf T})y = \omega^2 y$ without forming $M^{-1}K$.

</details>

<details class="nb-fold" markdown="1">
<summary>$k<em>s,\ k</em>t$ — kN/m on the slider, N/m in $K$</summary>

The tyre slider is in kN/m ($10^3\text{ N/m}$) and $k_s = 20\text{ kN/m} = 2 \times 10^4\text{ N/m}$. Converting to N/m before assembling $K$ ensures $K/M$ has units $\text{s}^{-2}$ rather than $10^3\,\text{s}^{-2}$.

</details>

</details>

</details>

A quarter car, linearised, is a two-mass chain: the road, the tyre spring $k_t$,
the wheel $m_u$, the suspension spring $k_s$, the body $m_s$. With $x$ the
displacements of body and wheel from rest, Newton's law for each mass gives

$$
M\ddot x + Kx = 0, \qquad
M = \begin{bmatrix} m_s & 0 \\ 0 & m_u \end{bmatrix}, \quad
K = \begin{bmatrix} k_s & -k_s \\ -k_s & k_s + k_t \end{bmatrix}.
$$

Try $x(t) = \hat x \cos \omega t$: then $\ddot x = -\omega^2 x$ and

$$
K\hat x = \omega^2 M\hat x,
$$

the **generalised eigenproblem**. Each eigenvalue is a squared natural frequency,
each eigenvector a mode shape: a pattern in which every mass moves in step. Both
matrices are symmetric and $M$ is positive definite, so with $M = LL^{\mathsf T}$
(Cholesky) and $y = L^{\mathsf T}\hat x$ it becomes the symmetric
$L^{-1}KL^{-\mathsf T}y = \omega^2 y$, and §4's guarantees apply: real
$\omega^2 \ge 0$, modes orthogonal in the $M$ inner product. That is what
`scipy.linalg.eigh(K, M)` does. The body is $m_s = 250$ kg on $k_s = 20$ kN/m; set
the tyre and the wheel.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-c5659fa144" data-nb-payload="{&quot;id&quot;:&quot;pred-c5659fa144&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m05 §6&quot;}" markdown="1">

**Predict first.** In the lower mode (body bounce, near 1.4 Hz), the wheel moves

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-c5659fa144" value="0"><span>much further than the body</span></label>
  <label class="nb-option"><input type="radio" name="pred-c5659fa144" value="1"><span>about as far as the body, in the opposite direction</span></label>
  <label class="nb-option"><input type="radio" name="pred-c5659fa144" value="2"><span>the same way as the body, but much less</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That would load the stiff tyre heavily at a low frequency. In body bounce the soft suspension spring takes the deflection.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Opposite motion is the upper mode, wheel hop, where the body is almost still and the wheel works the stiff tyre.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The tyre is ten times stiffer than the suspension spring, so it deflects about a tenth as much: the wheel follows the body at roughly 9% of its travel.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the same way as the body, but much less.** The tyre is ten times stiffer than the suspension spring, so it deflects about a tenth as much: the wheel follows the body at roughly 9% of its travel.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-c5659fa144" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 260" role="img" aria-label="mode shape (largest entry = 1) by mass"><line x1="74" y1="201.7" x2="538" y2="201.7" class="fig-grid" stroke-width="1.2"/><rect x="168.0" y="201.7" width="44.0" height="2.3" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="190.0" y="222" text-anchor="middle" font-size="12" class="text-ink">body</text><rect x="400.0" y="24.0" width="44.0" height="177.7" rx="2" class="fig-accent" fill-opacity="0.78"/><text x="422.0" y="222" text-anchor="middle" font-size="12" class="text-ink">wheel</text><text x="306.0" y="252" text-anchor="middle" font-size="13" class="text-ink">mass</text><text x="18" y="114.0" text-anchor="middle" font-size="13" class="text-ink" transform="rotate(-90 18 114.0)">mode shape (largest entry = 1)</text></svg>
</div>

<!-- table:cards -->

| | bounce | wheel hop |
|---|---|---|
| `eigh(K, M)`, Hz | 1.3565 | 12.6256 |
| one-mass estimate, Hz | 1.3573 | 12.6182 |
| wheel / body amplitude | 0.0920 | -77.66 |

The one-mass estimates treat bounce as the body on the springs in series,
$k_sk_t/(k_s + k_t)$, and hop as the wheel between both springs with the body
still; they are close because the two frequencies are far apart. The modes
satisfy $x_1^{\mathsf T}Mx_2$ = 2.6e-19, but their
plain cosine is -0.0788: orthogonal in mass, not in space.

**The methods, on the physics.** Power iteration on $M^{-1}K$ finds wheel
hop, the largest. Ride engineers want bounce, the smallest, so §3 at
$\sigma = 0$: solve $Kw = Mv$ each step. Its vector rate is
$\omega_1^2/\omega_2^2$ = 0.0115, and the Rayleigh quotient
$v^{\mathsf T}Kv / v^{\mathsf T}Mv$ squares it: relative errors after three
steps from $(1, 1)$ are 1.3e-03, 1.7e-07, 2.3e-11.

</details>

</div>

> **Watch out.** Calling `numpy.linalg.eig(numpy.linalg.inv(M) @ K)`.
>
> $M^{-1}K$ is not symmetric, so the general solver gives up every guarantee of §4: it may return complex values with tiny imaginary parts, eigenvectors that are not $M$-orthogonal, and it forms an inverse. `scipy.linalg.eigh(K, M)` keeps the symmetry through the Cholesky factor and returns real $\omega^2$ with $X^{\mathsf T}MX = I$.
>
> **Check:** after any generalised solve, $X^{\mathsf T}MX$ should be the identity and $X^{\mathsf T}KX$ the diagonal of $\omega^2$.

This chain is the bridge to the S track: the quarter car there has these two modes, and the compliant corner adds bush stiffnesses to $K$, which moves both.

<details class="nb-breaks" markdown="1">
<summary>When the generalised problem $Kx = \omega^2 Mx$ breaks</summary>

- **Assumes:** $K$ symmetric and $M$ symmetric positive definite, so a Cholesky factor of $M$ exists
- **When it fails:** a massless degree of freedom makes $M$ singular: the Cholesky step fails and the problem has infinite eigenvalues (a constraint, in the book's words)
- **Check:** `scipy.linalg.eigh(K, M)` raises `LinAlgError` when $M$ is not positive definite; after it, $X^{\mathsf T}MX$ should be the identity

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:131.126071960697,&quot;tolerance&quot;:1.5}" markdown="1">

**Practice A (steps partly filled).** A symmetric matrix has eigenvalues $10$, $9$ and $2$. Power iteration's rate is $r = 9/10$; the steps to cut the vector error by $10^{6}$ are $k = \ln(10^{-6}) / \ln r = \;?$ Enter $k$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$k = \ln(10^{-6})/\ln 0.9 = -13.82 / -0.1054 \approx 131$. Each step gains only $0.046$ digits; a shift is the cure.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.40582741955797774,&quot;tolerance&quot;:0.005}" markdown="1">

**Practice B (with a hint).** Inverse iteration on the book's $A$ (eigenvalues $1.268$, $3$, $4.732$) with shift $\sigma = 2.5$. Enter the rate at which the vector error falls per step.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

Distances from 2.5: $|3 - 2.5| = 0.5$, $|1.268 - 2.5| = 1.232$, $|4.732 - 2.5| = 2.232$. It converges to 3 at rate $0.5 / 1.232 = 0.406$, slower than §3's $\sigma = 2.9$ because the shift sits nearer the halfway point.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

The iteration's eigenvalues are $1/(\lambda_i - \sigma)$; the rate is the second largest magnitude over the largest.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

Equivalently $|\lambda_{\text{near}} - \sigma| / |\lambda_{\text{next}} - \sigma|$: which eigenvalue is nearest 2.5, and which is next?

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:1.5027084389875989,&quot;tolerance&quot;:0.02}" markdown="1">

**Practice C (on your own).** A quarter car has $m_s = 300$ kg, $m_u = 40$ kg, $k_s = 30$ kN/m and $k_t = 250$ kN/m. Enter its body-bounce frequency in Hz.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\det(K - \omega^2 M) = 0$ is a quadratic in $\omega^2$: $m_sm_u\omega^4 - (m_s(k_s+k_t) + m_uk_s)\omega^2 + k_sk_t = 0$. Its smaller root is $\omega_1^2 = 89.15$, so $f = \sqrt{\omega_1^2}/2\pi = 1.503$ Hz (`scipy.linalg.eigh(K, M)` agrees). The one-mass estimate with the springs in series gives almost the same.

</details>

</div>

## Mixed practice: which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §4&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m01 §4&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** You need the three lowest natural frequencies of a sparse finite-element model with $10^5$ unknowns. Which method?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q0" value="0"><span>eigh on the dense matrices</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q0" value="1"><span>Lanczos with shift-invert about zero (eigsh with sigma=0), one sparse factorisation</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q0" value="2"><span>power iteration on the stiffness matrix</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Dense storage is $10^{10}$ entries and $O(n^3)$ work: far too much, and it computes $10^5$ modes you do not want.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The lowest are the ones nearest 0, so shift-invert makes them dominant; a sparse LU (M03) is factored once and reused every step.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That converges to the *highest* frequency, and slowly, since the top of a fine mesh's spectrum is crowded.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Gradient descent on $\tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$ crawls. Which number predicts the crawl?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q1" value="0"><span>the largest eigenvalue alone</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q1" value="1"><span>the condition number, largest over smallest eigenvalue</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q1" value="2"><span>the ratio of the two largest eigenvalues</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It bounds the step size, $2/\lambda_{\max}$, but the speed depends on how small $\lambda_{\min}$ is relative to it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

M04: the rate is $(\kappa(A) - 1)/(\kappa(A) + 1)$, near 1 when $\kappa(A) = \lambda_{\max}/\lambda_{\min}$ is large.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is power iteration's rate. Gradient descent is limited by both ends of the spectrum at once.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Your power iteration has no exact eigenvalue to compare with. How do you measure its rate?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q2" value="0"><span>the size of the last change</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q2" value="1"><span>ratio of successive differences of the estimate</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ab4eae6627-q2" value="2"><span>you cannot without the exact answer</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

One difference is a size, not a rate. You need two to see the factor between them.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

M01's idea: $\lambda_{k+1} - \lambda_k$ carries the same geometric factor as the error, so the ratio of successive differences is the rate.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Differences of computed values carry the leading error term, as M01's Richardson section showed. No exact answer is needed.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Lanczos with shift-invert about zero (eigsh with sigma=0), one sparse factorisation.** The lowest are the ones nearest 0, so shift-invert makes them dominant; a sparse LU (M03) is factored once and reused every step.

**2. the condition number, largest over smallest eigenvalue.** M04: the rate is $(\kappa(A) - 1)/(\kappa(A) + 1)$, near 1 when $\kappa(A) = \lambda_{\max}/\lambda_{\min}$ is large.

**3. ratio of successive differences of the estimate.** M01's idea: $\lambda_{k+1} - \lambda_k$ carries the same geometric factor as the error, so the ratio of successive differences is the rate.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m05 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m05 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m05 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m05 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m05 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Why does the Rayleigh quotient $x^{\mathsf T}Ax/x^{\mathsf T}x$ of a symmetric $A$ carry about twice as many correct digits as the vector $x$?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q0" value="0"><span>It averages the entries of Ax, and averaging cancels errors</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q0" value="1"><span>Its gradient is zero at every eigenvector, so a first-order error in x moves it only to second order</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q0" value="2"><span>It divides by the norm, which removes the error</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Averaging does not square an error. The squaring comes from symmetry: for a non-symmetric matrix the same quotient is only first-order accurate.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$\nabla r = 2(Ax - r x)/x^{\mathsf T}x$ vanishes at an eigenvector. Near a stationary point a function changes quadratically, so an $O(\varepsilon)$ vector gives an $O(\varepsilon^2)$ eigenvalue.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The norm only fixes the scale, which the quotient ignores anyway. The second-order accuracy needs $A = A^{\mathsf T}$, not the division.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Inverse iteration multiplies by $(A - \sigma I)^{-1}$. Which eigenvalue of $A$ does it find?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q1" value="0"><span>The one nearest sigma</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q1" value="1"><span>The smallest in magnitude, whatever sigma is</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q1" value="2"><span>The largest in magnitude</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$(A - \sigma I)^{-1}$ has eigenvalues $1/(\lambda_i - \sigma)$, largest for the $\lambda_i$ nearest $\sigma$; power iteration on it converges at $|\lambda_{\text{near}} - \sigma| / |\lambda_{\text{next}} - \sigma|$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Only with $\sigma = 0$. The shift moves the target: it is the eigenvalue nearest $\sigma$, wherever $\sigma$ sits in the spectrum.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is plain power iteration. The inverse turns $\lambda$ into $1/(\lambda - \sigma)$, which is largest where $\lambda$ is *nearest* $\sigma$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** The shift is within $10^{-10}$ of an eigenvalue, so $A - \sigma I$ has a condition number near $10^{10}$. One step of inverse iteration gives

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q2" value="0"><span>noise, because the solve has lost ten digits</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q2" value="1"><span>an eigenvector accurate to about the shift&#x27;s distance, 1e-10</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q2" value="2"><span>nothing useful until the shift is moved away from the eigenvalue</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The solve's error is large, but it lies almost entirely along the eigenvector you want. Normalising removes it; the direction is accurate.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The wanted component is amplified by $10^{10}$ and the rest by about 1, so one step leaves an error near $10^{-10}$, and the next reaches rounding level.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Moving the shift away slows the method. Only an *exactly* zero pivot is a problem, and nudging $\sigma$ by $\epsilon\|A\|$ cures that.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** Which of these does $A = A^{\mathsf T}$ (real) guarantee?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q3" value="0"><span>Real eigenvalues, orthonormal eigenvectors, and eigenvalues that move no more than the size of a perturbation</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q3" value="1"><span>Positive eigenvalues</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q3" value="2"><span>Distinct eigenvalues</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The spectral theorem gives the first two; with $\kappa(V) = 1$ the Bauer–Fike bound becomes $|\delta\lambda| \le \|E\|_2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That needs positive definiteness as well. $\begin{bmatrix}0&1\\1&0\end{bmatrix}$ is symmetric with eigenvalues $\pm 1$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The identity is symmetric with one eigenvalue repeated $n$ times. Symmetry gives an orthonormal eigenbasis even then, which a defective matrix lacks.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** You need every eigenvalue of a dense symmetric $300 \times 300$ matrix. Why call `numpy.linalg.eigh` rather than write power iteration with deflation?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q4" value="0"><span>It reduces to tridiagonal form and runs shifted QR: all pairs, backward stable, at a cost that does not depend on the gaps</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q4" value="1"><span>It is cheaper per step than a matrix-vector product</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q4" value="2"><span>It is power iteration, only compiled</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

About $\tfrac{4}{3}n^3$ flops for the reduction, then a fast tridiagonal solve. The answer is exact for some $A + E$ with $\|E\| \approx \epsilon\|A\|$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It is $O(n^3)$, far more than one product. It wins because it finishes in a predictable number of steps and finds all pairs at once.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The QR algorithm contains simultaneous power iteration, but its shifts make it cubically convergent; plain power iteration crawls at close eigenvalues.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** For $Kx = \omega^2 M x$ with $K$ symmetric and $M$ symmetric positive definite, two mode shapes $x_1$, $x_2$ with different frequencies satisfy

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q5" value="0"><span>x1 and x2 are parallel, scaled by the frequency ratio</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q5" value="1"><span>x1 and x2 are orthogonal</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d380fbf913-q5" value="2"><span>x1 and x2 are orthogonal in the mass inner product, x1 M x2 = 0</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d380fbf913-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Different eigenvalues of a symmetric pencil never share a direction; parallel vectors would have the same Rayleigh quotient.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Only when $M$ is a multiple of the identity. In general they are orthogonal in the mass inner product, and their plain dot product is not zero.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$x_2^{\mathsf T}Kx_1 = \omega_1^2 x_2^{\mathsf T}Mx_1$ and, by symmetry, $= \omega_2^2 x_2^{\mathsf T}Mx_1$; with $\omega_1 \ne \omega_2$ that forces $x_2^{\mathsf T}Mx_1 = 0$.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Its gradient is zero at every eigenvector, so a first-order error in x moves it only to second order.** $\nabla r = 2(Ax - r x)/x^{\mathsf T}x$ vanishes at an eigenvector. Near a stationary point a function changes quadratically, so an $O(\varepsilon)$ vector gives an $O(\varepsilon^2)$ eigenvalue.

**2. The one nearest sigma.** $(A - \sigma I)^{-1}$ has eigenvalues $1/(\lambda_i - \sigma)$, largest for the $\lambda_i$ nearest $\sigma$; power iteration on it converges at $|\lambda_{\text{near}} - \sigma| / |\lambda_{\text{next}} - \sigma|$.

**3. an eigenvector accurate to about the shift's distance, 1e-10.** The wanted component is amplified by $10^{10}$ and the rest by about 1, so one step leaves an error near $10^{-10}$, and the next reaches rounding level.

**4. Real eigenvalues, orthonormal eigenvectors, and eigenvalues that move no more than the size of a perturbation.** The spectral theorem gives the first two; with $\kappa(V) = 1$ the Bauer–Fike bound becomes $|\delta\lambda| \le \|E\|_2$.

**5. It reduces to tridiagonal form and runs shifted QR: all pairs, backward stable, at a cost that does not depend on the gaps.** About $\tfrac{4}{3}n^3$ flops for the reduction, then a fast tridiagonal solve. The answer is exact for some $A + E$ with $\|E\| \approx \epsilon\|A\|$.

**6. x1 and x2 are orthogonal in the mass inner product, x1 M x2 = 0.** $x_2^{\mathsf T}Kx_1 = \omega_1^2 x_2^{\mathsf T}Mx_1$ and, by symmetry, $= \omega_2^2 x_2^{\mathsf T}Mx_1$; with $\omega_1 \ne \omega_2$ that forces $x_2^{\mathsf T}Mx_1 = 0$.

</details>

</div>

> **Keep these:**
>
> 1. Power iteration converges linearly at $|\lambda_2/\lambda_1|$; measure it as the ratio of successive errors, or of successive differences.
> 2. For symmetric $A$ the Rayleigh quotient is stationary at eigenvectors: eigenvalue error is the square of the vector error.
> 3. Inverse iteration with shift $\sigma$ finds the eigenvalue nearest $\sigma$ at rate $|\lambda_{\text{near}} - \sigma|/|\lambda_{\text{next}} - \sigma|$; factor once, solve per step. A near-singular shift is good.
> 4. Symmetry gives real eigenvalues, orthonormal vectors, and eigenvalues that move no more than the perturbation; a defective matrix moves by its root.
> 5. For a dense symmetric matrix call `eigh` (tridiagonalise, shifted QR); check symmetry first, because it reads one triangle.
> 6. $Kx = \omega^2Mx$: squared natural frequencies and $M$-orthogonal mode shapes, solved by `scipy.linalg.eigh(K, M)`.

## Your connection

Name a system you know that rings, sways or hums. What are its masses and stiffnesses, which mode would you want, and which method in this notebook would you aim at it?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $k = \ln(10^{-6})/\ln 0.9 \approx 131$ steps.

**Practice B.** $0.5/1.232 \approx 0.406$, converging to the eigenvalue 3.

**Practice C.** about $1.50$ Hz, from the smaller root of $\det(K - \omega^2M) = 0$.

**Mixed practice.** shift-invert Lanczos about 0; the condition number; the ratio of successive differences.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 Power iteration**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): power iteration and its convergence at $|\lambda_2/\lambda_1|$ (Lecture 27).

**§2 The Rayleigh quotient**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): the Rayleigh quotient as a stationary point, and its quadratic accuracy (Lecture 27).

**§3 Inverse iteration and shifts**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): inverse iteration, why an ill-conditioned solve does no harm, and the cubic convergence of Rayleigh quotient iteration (Lecture 27).

**§4 What symmetry guarantees**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): eigenvalue decompositions, and unitary diagonalisation of a hermitian matrix (Lecture 24).

**§5 What you actually call**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): reduction to tridiagonal form (Lecture 26) and the QR algorithm without and with shifts (Lectures 28–29).

**§6 Natural frequencies and mode shapes**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): the Cholesky factorisation (Lecture 23) that turns $Kx = \omega^2Mx$ into a standard symmetric problem.
- [SciPy user guide](https://docs.scipy.org/doc/scipy/tutorial/index.html): the `scipy.linalg` tutorial, including the generalised eigenvalue problem that `eigh(K, M)` solves.

</details>

---

*Compiled from `notebooks/methods/m05_eigenvalues.py` — run locally with `cd notebooks && uv run marimo edit methods/m05_eigenvalues.py` for live Python scratch cells.*

**Back to the book:** [Eigenvalues](../index.md) · [Finding a chosen eigenvalue](../shift-and-invert/index.md)
