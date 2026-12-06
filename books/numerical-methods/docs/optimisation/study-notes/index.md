---
title: "Study notes: Optimisation and descent"
kind: study-notes
generated_from: notebooks/methods/m04_optimisation.py
source_hash: 93d595a66e5b9b57
---

:::figure study-notes

# M04 — Optimisation and descent

Minimising $f(x) = \tfrac12 x^{\mathsf T} A x - b^{\mathsf T} x$ and solving
$Ax = b$ are the same problem. Walking downhill is the cheapest way to do either
when $A$ is large and sparse, and the shape of the bowl decides whether the walk
takes ten steps or ten thousand. This notebook derives that speed, fixes it with
conjugate gradients and with curvature (Newton), and ends where the S track
starts: a fit to data, and a minimum with a constraint attached.

Book pages: *Optimisation*, *A step has a direction and a length* and *Saddle
point* in `books/numerical-methods`.

> **The question.** Gradient descent and conjugate gradients both only ever multiply by $A$. Why does one need hundreds of times more of those products than the other, and what number predicts it?

> **By the end you can:**
>
> - show that minimising a quadratic is solving $Ax = b$, and read the condition number $\kappa$ off the shape of its level sets
> - derive the stable window $0 < t < 2/\lambda_{\max}$ for a fixed step from the error rule $e_{k+1} = (I - tA)e_k$
> - predict and measure the speed of steepest descent, $(\kappa-1)/(\kappa+1)$ per step, and explain the zig-zag
> - say why conjugate gradients finish in at most $n$ steps, and use the $(\sqrt\kappa-1)/(\sqrt\kappa+1)$ bound
> - use Newton and Gauss–Newton, and say what each needs and when each slows
> - write a constrained minimum as a KKT system, and treat a stiff spring as its compliant approximation
>
> **Assumes:** M01 (measuring a rate) and M03 (the condition number); eigenvalues of a symmetric matrix; the gradient and Hessian of a function of several variables.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-ee0b93c856" data-nb-payload="{&quot;id&quot;:&quot;pred-ee0b93c856&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §3&quot;}" markdown="1">

**Predict first.** Try first: steepest descent with an exact line search on an SPD quadratic with $\kappa = 100$, from the worst start. How many steps to cut the error by $10^{6}$?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-ee0b93c856" value="0"><span>about 7</span></label>
  <label class="nb-option"><input type="radio" name="pred-ee0b93c856" value="1"><span>about 700</span></label>
  <label class="nb-option"><input type="radio" name="pred-ee0b93c856" value="2"><span>about 70</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That would need a factor of about $0.14$ per step. An exact line search picks the best length along the gradient, but the gradient points across the valley.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The factor per step is $(\kappa-1)/(\kappa+1) = 99/101$, so $\ln 10^6 / \ln(101/99) \approx 690$ steps. A line search does not rescue a narrow valley.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is conjugate gradients: its factor $(\sqrt\kappa-1)/(\sqrt\kappa+1) = 9/11$ needs about 69 steps. Steepest descent's factor uses $\kappa$, not $\sqrt\kappa$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: about 700.** The factor per step is $(\kappa-1)/(\kappa+1) = 99/101$, so $\ln 10^6 / \ln(101/99) \approx 690$ steps. A line search does not rescue a narrow valley.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m03 §6&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m03 §4&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The singular values of a Jacobian are $1.7,\ 1.0,\ 6 \times 10^{-13}$. otkd counts those above $10^{-10}\sigma_1$. What does it report?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q0" value="0"><span>Full rank 3, with condition number about 3e12</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q0" value="1"><span>Rank 1, because only one singular value exceeds 1</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q0" value="2"><span>Rank 2: one rule is numerically a combination of the others</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c0" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Why is the secant method's order about 1.618 rather than Newton's 2?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q1" value="0"><span>Its new error is proportional to the product of the last two errors</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q1" value="1"><span>Its slope loses half its digits to cancellation</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q1" value="2"><span>It uses one function evaluation per step instead of two</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c1" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Why solve $Ax = b$ with LU rather than form $A^{-1}$ and multiply?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q2" value="0"><span>An inverse does not exist for most matrices</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q2" value="1"><span>The inverse gives the same answer but is slower</span></label>
  <label class="nb-option"><input type="radio" name="quiz-3849403371-q2" value="2"><span>The inverse is not backward stable for x, and costs about three times as much</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-3849403371-c2" value="Certain"><span>Certain</span></label></div>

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

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Rank 2: one rule is numerically a combination of the others.** The smallest singular value is below $10^{-10}\sigma_1$, so it counts as zero. The left singular vector for it names the rows in the dependence.

**2. Its new error is proportional to the product of the last two errors.** $e_{k+1} \approx C e_k e_{k-1}$. Trying $e_{k+1} \sim e_k^p$ gives $p = 1 + 1/p$, so $p = (1 + \sqrt5)/2$.

**3. The inverse is not backward stable for x, and costs about three times as much.** $\hat x = \mathrm{fl}(A^{-1})b$ can have a backward error near $\kappa\epsilon$; LU's stays near $\epsilon$. Inversion also costs about $n^3$ against $n^3/3$.

</details>

</div>

## 1. A minimum is a linear solve

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a symmetric positive definite $A \in \mathbb{R}^{n \times n}$ and $b \in \mathbb{R}^{n}$, find $x^* = \arg\min_{x \in \mathbb{R}^{n}} f(x)$ for the quadratic $f$ below, and relate $f(x) - f(x^*)$, $\nabla f(x)$ and the shape of the level sets of $f$ to $A$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\mathbb{N}$ | the number of unknowns; the picture has $n = 2$ |
| $A$ | $\mathbb{R}^{n \times n}$ | symmetric positive definite (SPD): $A = A^{\mathsf T}$ and $v^{\mathsf T}Av > 0$ for $v \ne 0$ |
| $b$ | $\mathbb{R}^{n}$ | the data |
| $f$ | $\mathbb{R}^{n} \to \mathbb{R}$ | $f(x) = \tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$ |
| $\nabla f,\ \nabla^2 f$ | $\mathbb{R}^{n} \to \mathbb{R}^{n},\ \mathbb{R}^{n \times n}$ | the gradient map and the (constant) Hessian |
| $x,\ x^*$ | $\mathbb{R}^{n}$ | a point and the minimiser (the unknown) |
| $x_0$ | $\mathbb{R}^{2}$ | the start in the picture, $x^* + (-1.5, 0.8)$ with $x^* = (1, 1)$ |
| $e$ | $\mathbb{R}^{n}$ | the error $x - x^*$ |
| $r$ | $\mathbb{R}^{n}$ | the residual $b - Ax$ |
| $\lVert \cdot \rVert_A$ | $\mathbb{R}^{n} \to [0, \infty)$ | the $A$-norm, $\lVert v \rVert_A = \sqrt{v^{\mathsf T}Av}$ |
| $\lambda_i,\ v_i$ | $(0, \infty),\ \mathbb{R}^{n}$ | the eigenvalues of $A$ and orthonormal eigenvectors, $Av_i = \lambda_i v_i$ |
| $\kappa$ | $[1, \infty)$ | the condition number $\lambda_{\max} / \lambda_{\min}$; the slider sets it in $\{1, \dots, 50\}$ |
| $c$ | $(0, \infty)$ | a level: the level set is $\{x : f(x) - f(x^*) = c\}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given an SPD matrix $A \in \mathbb{R}^{n \times n}$ and data $b \in \mathbb{R}^{n}$, the quadratic $f : \mathbb{R}^{n} \to \mathbb{R}$ defines both a minimisation problem for $x^* \in \mathbb{R}^{n}$ and a linear system through its gradient $\nabla f : \mathbb{R}^{n} \to \mathbb{R}^{n}$ and constant Hessian $\nabla^2 f \in \mathbb{R}^{n \times n}$. Measuring any point $x \in \mathbb{R}^{n}$ against $x^*$ defines the error $e = x - x^*$ and residual $r = b - Ax$, while $A$ itself induces the energy norm $\lVert \cdot \rVert_A$ and eigenpairs $(\lambda_i, v_i)$ whose extreme ratio is $\kappa$. Setting a level $c > 0$ traces the bowl's level set around $x^*$, which the $n = 2$ plot draws from $x_0$ as the slider varies $\kappa$; all quantities are dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$A$ SPD — symmetric positive definite</summary>

Symmetry ($A = A^{\mathsf T}$) guarantees real eigenvalues $\lambda_i$ and a complete orthonormal basis of eigenvectors $v_i$. Positive definiteness ($v^{\mathsf T}Av > 0$ for every $v \ne 0$) guarantees every $\lambda_i > 0$, making $A$ invertible and $f$ strictly convex with a unique global minimiser.

</details>

<details class="nb-fold" markdown="1">
<summary>$\nabla f$ and $\nabla^2 f$ — gradient and Hessian</summary>

$\nabla f(x) \in \mathbb{R}^{n}$ is the vector of first partial derivatives $(\partial f / \partial x_j)$, pointing in the direction of steepest ascent of $f$. $\nabla^2 f \in \mathbb{R}^{n \times n}$ is the symmetric matrix of second partial derivatives $(\partial^2 f / \partial x_i \partial x_j)$, which is constant across $\mathbb{R}^{n}$ for a quadratic.

</details>

<details class="nb-fold" markdown="1">
<summary>$e$ vs $r$ — error against residual</summary>

The error $e = x - x^*$ measures displacement from the unknown minimiser, whereas the residual $r = b - Ax$ measures how far $x$ misses the equation $Ax = b$. Notice the sign: $r = b - Ax = -\nabla f(x)$, so the downhill direction $-\nabla f(x)$ equals $+r$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lVert \cdot \rVert_A$ — the $A$-norm</summary>

Defined by $\lVert v \rVert_A = \sqrt{v^{\mathsf T}Av}$ for $v \in \mathbb{R}^{n}$; positive definiteness of $A$ is exactly what makes this a valid norm (strictly positive for $v \ne 0$). It weights each eigenvector component by $\sqrt{\lambda_i}$, unlike the Euclidean 2-norm which weights every direction equally.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa$ and $c$ — condition number and level sets</summary>

Because $A$ is SPD, its singular values equal its eigenvalues, so $\kappa = \lambda_{\max} / \lambda_{\min}$ is identical to M03's 2-norm condition number $\kappa_2(A)$. Each $c > 0$ selects a single contour $\{x \in \mathbb{R}^{n} : f(x) - f(x^*) = c\}$ around $x^*$.

</details>

</details>

</details>

Take $A$ symmetric positive definite (SPD) and
$f(x) = \tfrac12 x^{\mathsf T} A x - b^{\mathsf T} x$. Its gradient and Hessian are

$$
\nabla f(x) = Ax - b, \qquad \nabla^2 f = A .
$$

The gradient vanishes only at $x^* = A^{-1}b$, and $A$ positive definite makes that
the unique minimum. So a minimiser of $f$ is a linear solver, and every linear SPD
solver is a minimiser. Write $e = x - x^*$ and use $b = Ax^*$:

$$
f(x) - f(x^*) = \tfrac12 e^{\mathsf T} A e = \tfrac12 \|e\|_A^2,
\qquad \nabla f(x) = A e = -r .
$$

The gap to the minimum is the error in the **$A$-norm**, and the gradient is minus
the residual. A level set $\tfrac12 e^{\mathsf T}Ae = c$ is an ellipse whose
semi-axes along the eigenvectors are $\sqrt{2c/\lambda_i}$, so the ratio of its
axes is $\sqrt{\lambda_{\max}/\lambda_{\min}} = \sqrt\kappa$: the condition number
of M03 is the bowl's narrowness. Move $\kappa$ and watch the steepest direction
(orange) turn away from the direction to the minimum (green).

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="y against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.817</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.0915</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.91</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.82</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-2.14</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.571</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">1</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">2.57</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">4.14</text><polyline points="74.0,67.2 74.0,64.2 74.6,70.5 74.7,61.3 75.8,73.9 76.0,58.7 77.7,77.5 78.0,56.3 80.2,81.3 80.6,54.1 83.3,85.2 83.7,52.1 87.0,89.3 87.5,50.4 91.3,93.5 91.9,48.9 96.2,97.8 96.9,47.6 101.7,102.2 102.5,46.6 107.7,106.8 108.6,45.9 114.3,111.4 115.2,45.4 121.4,116.1 122.4,45.1 129.0,120.8 130.1,45.2 137.1,125.6 138.3,45.4 142.0,87.9 142.0,85.8 142.4,90.2 142.5,83.8 143.2,92.7 143.4,81.9 144.5,95.2 144.8,80.2 145.6,130.5 146.3,97.9 146.6,78.6 146.9,45.9 148.5,100.7 148.8,77.3 151.1,103.5 151.5,76.0 154.2,106.5 154.6,75.0 154.6,135.3 155.9,46.7 157.6,109.6 158.2,74.1 161.5,112.7 162.1,73.4 164.1,140.2 165.4,47.7 165.8,115.9 166.4,72.9 170.4,119.2 171.1,72.5 173.9,145.0 175.3,49.0 175.5,122.5 176.2,72.3 180.8,125.9 181.6,72.3 184.0,149.9 185.5,50.5 186.6,129.3 187.4,72.5 192.6,132.7 193.5,72.9 194.5,154.7 196.0,52.3 199.0,136.1 199.9,73.5 202.2,106.3 202.3,105.0 202.5,107.8 202.6,103.7 203.1,109.3 203.2,102.5 203.9,110.9 204.0,101.4 205.0,112.6 205.2,100.5 205.3,159.4 205.6,139.5 206.4,114.4 206.6,74.2 206.6,99.6 206.9,54.3 208.0,116.2 208.3,98.8 210.0,118.1 210.3,98.1 212.2,120.0 212.5,97.6 212.6,143.0 213.6,75.1 214.6,122.0 215.0,97.1 216.4,164.1 217.3,124.0 217.7,96.8 218.0,56.5 219.7,146.4 220.3,126.1 220.7,96.6 220.8,76.1 223.4,128.2 223.9,96.5 226.8,130.3 227.2,149.8 227.3,96.5 227.7,168.8 228.2,77.4 229.3,58.9 230.5,132.5 231.0,96.6 234.3,134.6 234.8,153.2 234.8,96.8 235.9,78.8 238.3,136.8 238.9,97.2 239.3,173.3 240.9,61.6 242.5,139.0 242.6,156.5 243.1,97.6 243.8,80.4 246.9,141.1 247.5,98.2 250.7,159.8 251.0,177.8 251.5,143.3 251.8,82.1 252.1,98.9 252.7,64.5 254.1,122.2 254.1,121.5 254.3,122.9 254.3,120.9 254.5,123.7 254.6,120.3 254.9,124.5 255.0,119.7 255.5,125.3 255.6,119.2 256.1,145.5 256.2,126.2 256.3,118.8 256.8,99.7 257.0,127.1 257.2,118.4 258.0,128.0 258.1,118.1 258.8,163.0 259.1,129.0 259.2,117.8 260.0,84.0 260.3,130.0 260.5,117.6 261.0,147.6 261.7,131.0 261.7,100.6 261.9,117.4 262.9,182.1 263.1,132.0 263.3,117.3 264.5,67.5 264.7,133.1 264.9,117.2 265.9,149.7 266.4,134.2 266.6,101.5 266.7,117.2 267.1,166.1 268.2,135.2 268.3,86.0 268.5,117.3 270.1,136.3 270.4,117.4 271.0,151.8 271.7,102.6 272.2,137.4 272.4,117.6 274.3,138.5 274.6,117.8 274.9,186.3 275.5,169.2 276.2,153.8 276.5,139.6 276.6,70.8 276.7,88.2 276.8,118.1 276.9,103.8 278.7,140.7 279.1,118.4 281.1,141.7 281.4,155.8 281.4,118.8 282.1,105.1 283.5,142.8 283.8,119.3 284.0,172.2 285.2,90.5 286.0,143.8 286.3,119.8 286.7,157.7 286.9,190.4 287.5,106.5 288.5,144.9 288.6,74.2 288.9,120.3 291.1,145.9 291.4,120.9 292.1,159.6 292.5,175.1 292.8,107.9 293.7,146.9 293.7,92.9 294.1,121.6 296.4,147.9 296.7,122.2 297.5,161.4 298.2,109.5 299.0,148.8 299.1,194.3 299.4,123.0 300.8,77.9 301.1,177.8 301.7,149.7 302.1,123.7 302.3,95.5 302.9,163.2 303.7,111.1 304.5,150.6 304.8,124.6 307.2,151.4 307.5,125.4 308.3,164.9 309.1,112.8 309.7,180.5 309.9,152.3 310.3,126.3 310.9,98.2 311.2,198.1 312.6,153.0 312.9,81.7 313.0,127.2 313.8,166.5 314.5,114.6 315.3,153.8 315.6,128.1 317.9,154.4 318.3,183.1 318.3,129.1 319.2,168.1 319.5,100.9 319.9,116.4 320.6,155.1 320.9,130.1 323.1,155.7 323.4,201.8 323.5,131.1 324.5,169.5 325.1,85.6 325.3,118.3 325.7,156.2 326.0,132.2 326.8,185.5 328.0,103.8 328.2,156.7 328.5,133.2 329.9,170.9 330.6,157.2 330.6,120.2 330.9,134.3 332.9,157.6 333.3,135.3 335.1,172.2 335.2,157.9 335.3,187.8 335.4,205.2 335.5,136.4 335.8,122.2 336.5,106.8 337.1,89.7 337.4,158.2 337.7,137.5 339.6,158.4 339.8,138.6 340.3,173.4 341.0,124.2 341.6,158.6 341.9,139.7 343.5,158.7 343.7,190.0 343.8,140.8 344.9,109.9 345.3,158.8 345.4,174.5 345.6,141.8 346.1,126.3 347.1,158.8 347.3,142.9 347.5,208.5 348.7,158.7 348.9,144.0 349.1,93.9 350.1,158.6 350.3,175.4 350.3,145.0 351.0,128.4 351.5,158.4 351.5,158.4 351.7,146.0 352.0,192.0 352.8,158.2 352.9,147.0 353.2,113.0 353.9,157.9 354.0,148.0 354.8,157.6 355.0,148.9 355.2,176.3 355.7,157.2 355.8,149.8 355.9,130.5 356.4,156.8 356.5,150.7 357.0,156.3 357.1,151.5 357.4,155.7 357.5,152.3 357.7,155.1 357.7,153.1 357.9,154.5 357.9,153.8 359.3,211.5 359.9,177.1 360.2,193.9 360.5,132.7 361.0,98.2 361.3,116.2 364.5,177.8 365.1,134.9 368.2,195.6 368.9,178.4 369.4,119.5 369.5,137.0 371.1,214.4 372.7,102.7 373.1,178.8 373.7,139.2 376.1,197.2 377.2,179.2 377.2,122.8 377.7,141.4 381.0,179.4 381.5,143.5 382.7,217.1 383.8,198.6 384.3,107.2 384.7,179.5 384.8,126.2 385.2,145.7 388.1,179.5 388.6,147.8 391.2,199.9 391.3,179.4 391.7,149.9 392.3,129.6 394.0,219.5 394.3,179.2 394.7,152.0 395.6,111.9 397.0,178.9 397.0,178.9 397.4,154.0 398.4,200.9 399.4,133.0 399.5,178.4 399.8,156.0 401.7,177.9 402.0,157.9 403.7,177.2 404.0,159.8 405.1,221.7 405.4,176.4 405.4,201.8 405.6,161.6 406.4,136.5 406.7,116.6 406.8,175.5 407.0,163.4 408.0,174.6 408.1,165.1 408.8,173.5 408.9,166.7 409.4,172.3 409.5,168.2 409.7,171.0 409.8,169.7 412.1,202.5 413.0,139.9 416.0,223.7 417.5,121.3 418.5,203.1 419.4,143.3 424.6,203.5 425.4,146.7 426.5,225.5 428.0,126.1 430.4,203.7 431.2,150.1 435.8,203.7 436.5,153.5 436.7,227.0 438.1,131.0 440.9,203.5 441.6,156.8 445.6,203.1 446.2,160.1 446.6,228.3 447.9,135.8 449.9,202.6 449.9,202.6 450.5,163.3 453.8,201.9 454.4,166.4 456.1,229.3 457.4,140.7 457.4,201.0 457.8,169.5 460.5,200.0 460.9,172.5 463.2,198.7 463.5,175.3 465.1,230.1 465.4,197.4 465.7,178.1 466.4,145.5 467.2,195.8 467.5,180.8 468.6,194.1 468.8,183.3 469.5,192.2 469.6,185.8 470.0,190.2 470.0,188.1 473.7,230.6 474.9,150.4 481.9,230.8 483.0,155.2 489.6,230.9 490.6,159.9 496.8,230.6 497.7,164.6 503.4,230.1 504.3,169.2 509.5,229.4 509.5,229.4 510.3,173.8 515.1,228.4 515.8,178.2 520.1,227.1 520.7,182.5 524.5,225.6 525.0,186.7 528.3,223.9 528.7,190.8 531.4,221.9 531.8,194.7 534.0,219.7 534.3,198.5 536.0,217.3 536.2,202.1 537.3,214.7 537.4,205.5 538.0,211.8 538.0,208.8" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">series</text><polyline points="114.5,111.5 233.8,99.7" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="160" y1="16" x2="182" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="188" y="20" font-size="13" class="text-ink">steepest descent</text><polyline points="114.5,111.5 306.0,138.0" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="326" y1="16" x2="348" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="354" y="20" font-size="13" class="text-ink">to the minimum</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">y</text></svg>
</div>

<!-- table:cards -->

| $\kappa$ | axis ratio $\sqrt\kappa$ | angle between $-\nabla f$ and $x^* - x_0$ |
|---|---|---|
| 10 | 3.16 | 49.0° |

At $\kappa = 1$ the bowl is round and the gradient points at the minimum. As
$\kappa$ grows the gradient points across the valley, at nearly a right angle to
where you want to go. Every method below is a different answer to that.

<details class="nb-breaks" markdown="1">
<summary>When minimising by solving $Ax = b$ breaks</summary>

- **Assumes:** $A$ is symmetric positive definite, so the stationary point is a minimum
- **When it fails:** with a negative eigenvalue the stationary point is a saddle and $f$ has no minimum; a descent method then runs off to $-\infty$ along that eigenvector
- **Check:** a Cholesky factorisation succeeds exactly when $A$ is SPD; it is the cheapest test

</details>

## 2. Gradient descent and the step window

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f(x) = \tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$ with $A$ SPD, a start $x_0$ and a fixed step $t > 0$, find the set of $t$ for which the iterates $x_{k+1} = x_k - t\,\nabla f(x_k)$ converge to $x^*$ from every $x_0$, and the error factor per step as a function of $t$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\mathbb{N}$ | the number of unknowns; the example has $n = 2$ |
| $A,\ b$ | $\mathbb{R}^{n \times n},\ \mathbb{R}^{n}$ | SPD matrix and data, as in §1; the example is $A = \mathrm{diag}(10, 2)$, $b = 0$, so in coordinates $f(x, y) = 5x^2 + y^2$ |
| $\nabla f$ | $\mathbb{R}^{n} \to \mathbb{R}^{n}$ | the gradient, $\nabla f(x) = Ax - b$ |
| $t$ | $(0, \infty)$ | the fixed step length; the slider sets it in $[0.01, 0.25]$ |
| $k$ | $\mathbb{N}_0$ | the iteration count |
| $x_k,\ x^*$ | $\mathbb{R}^{n}$ | the $k$-th iterate and the minimiser; the example starts at $x_0 = (1, 1)$ |
| $e_k$ | $\mathbb{R}^{n}$ | the error $x_k - x^*$ |
| $I$ | $\mathbb{R}^{n \times n}$ | the identity |
| $\lambda_i$ | $(0, \infty)$ | the eigenvalues of $A$, with $\lambda_{\min}$ and $\lambda_{\max}$ the extremes |
| $v_i$ | $\mathbb{R}^{n}$ | orthonormal eigenvectors, $Av_i = \lambda_i v_i$: the modes of the error |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Starting from $x_0 \in \mathbb{R}^{n}$ on the SPD quadratic defined by $A \in \mathbb{R}^{n \times n}$ and $b \in \mathbb{R}^{n}$, fixed-step gradient descent applies the update $x_{k+1} = x_k - t\,\nabla f(x_k)$ for $k \in \mathbb{N}_0$ using a single scalar step length $t > 0$. Subtracting the minimiser $x^*$ turns that recurrence into a linear map on the errors $e_k = x_k - x^*$ involving $I$, $t$, and $A$. Expanding $e_k$ in the orthonormal eigenvectors $v_i$ decouples the update into scalar recurrences controlled by the eigenvalues $\lambda_i \in [\lambda_{\min}, \lambda_{\max}]$, which determines both which values of $t$ converge and the per-step error factor. All quantities are dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$t$ — fixed step length</summary>

A constant positive scalar reused at every iteration $k$, independent of the current point $x_k$. Because $x_{k+1} = x_k - t\,\nabla f(x_k)$ adds $-t\,\nabla f(x_k)$ to $x_k$, if $A$ carries units (such as stiffness), $t$ carries the reciprocal units of $A$ so $tA$ is dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>$x_k$ vs $x, y$ — iterate vectors against coordinates</summary>

Subscripts $k \in \mathbb{N}_0 = \{0, 1, 2, \dots\}$ index iterations, so $x_k \in \mathbb{R}^{n}$ is a full vector and $e_k = x_k - x^*$ is its error vector. In the $n = 2$ example $f(x, y) = 5x^2 + y^2$, the unsubscripted letters $x$ and $y$ denote the two scalar coordinates of a point.

</details>

<details class="nb-fold" markdown="1">
<summary>$(\lambda<em>i, v</em>i)$ — error modes</summary>

Because $A$ is symmetric positive definite, its eigenvectors $v_1, \dots, v_n$ form an orthonormal basis of $\mathbb{R}^{n}$ with positive eigenvalues $\lambda_1, \dots, \lambda_n$. Writing $e_k$ in this basis separates the iteration into $n$ independent scalar components (modes), with $\lambda_{\min}$ the softest curvature and $\lambda_{\max}$ the stiffest.

</details>

<details class="nb-fold" markdown="1">
<summary>$I$ — identity matrix</summary>

The $n \times n$ identity in $\mathbb{R}^{n \times n}$, which leaves every eigenvector $v_i$ unchanged ($Iv_i = v_i$). It pairs with $-tA$ when rewriting the vector update $e_{k+1} = e_k - tAe_k$ as a single matrix product.

</details>

</details>

</details>

Gradient descent takes $x_{k+1} = x_k - t\,\nabla f(x_k)$ with a fixed step $t$.
Subtract the fixed point $x^* = x^* - t\,\nabla f(x^*)$ and use $\nabla f = Ae$:

$$
e_{k+1} = (I - tA)\,e_k .
$$

The error is multiplied by the same matrix every step. Along eigenvector $i$ it is
multiplied by $1 - t\lambda_i$, so every mode decays only if
$|1 - t\lambda_i| < 1$ for all $i$:

$$
0 < t < \frac{2}{\lambda_{\max}} .
$$

The largest curvature sets the limit. The speed is set by the worst factor,
$\max_i |1 - t\lambda_i|$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-19ff056c99" data-nb-payload="{&quot;id&quot;:&quot;pred-19ff056c99&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §2&quot;}" markdown="1">

**Predict first.** On $f = 5x^2 + y^2$ (so $A = \mathrm{diag}(10, 2)$, window $t < 0.2$), which fixed step converges fastest: $0.05$, $1/6$ or $0.19$?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-19ff056c99" value="0"><span>0.19, the largest step inside the window</span></label>
  <label class="nb-option"><input type="radio" name="pred-19ff056c99" value="1"><span>1/6, which balances the two modes</span></label>
  <label class="nb-option"><input type="radio" name="pred-19ff056c99" value="2"><span>0.05, the cautious step</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Large is not fast. At $t = 0.19$ the stiff mode is multiplied by $1 - 1.9 = -0.9$ each step: it oscillates and decays slowly.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$t = 2/(\lambda_{\min} + \lambda_{\max}) = 1/6$ makes the two factors $1 - 10/6 = -2/3$ and $1 - 2/6 = 2/3$ equal in size, the smallest possible worst case.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

At $t = 0.05$ the soft mode is multiplied by $1 - 0.1 = 0.9$: it crawls. It ties with $0.19$, whose stiff mode decays by $0.9$ in size too.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 1/6, which balances the two modes.** $t = 2/(\lambda_{\min} + \lambda_{\max}) = 1/6$ makes the two factors $1 - 10/6 = -2/3$ and $1 - 2/6 = 2/3$ equal in size, the smallest possible worst case.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-19ff056c99" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|e_k| against iteration k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">15</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">30</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">45</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">60</text><line x1="74" y1="241.1" x2="538" y2="241.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="245.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹¹</text><line x1="74" y1="188.4" x2="538" y2="188.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="192.4" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="135.7" x2="538" y2="135.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="139.7" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="82.9" x2="538" y2="82.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="86.9" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,45.1 81.7,47.6 89.5,49.0 97.2,50.1 104.9,51.0 112.7,51.8 120.4,52.6 128.1,53.4 135.9,54.2 143.6,55.0 151.3,55.8 159.1,56.6 166.8,57.4 174.5,58.2 182.3,59.0 190.0,59.9 197.7,60.7 205.5,61.5 213.2,62.3 220.9,63.1 228.7,63.9 236.4,64.7 244.1,65.5 251.9,66.3 259.6,67.1 267.3,67.9 275.1,68.7 282.8,69.5 290.5,70.3 298.3,71.1 306.0,71.9 313.7,72.7 321.5,73.5 329.2,74.3 336.9,75.1 344.7,75.9 352.4,76.7 360.1,77.5 367.9,78.4 375.6,79.2 383.3,80.0 391.1,80.8 398.8,81.6 406.5,82.4 414.3,83.2 422.0,84.0 429.7,84.8 437.5,85.6 445.2,86.4 452.9,87.2 460.7,88.0 468.4,88.8 476.1,89.6 483.9,90.4 491.6,91.2 499.3,92.0 507.1,92.8 514.8,93.6 522.5,94.4 530.3,95.2 538.0,96.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">t = 0.05</text><polyline points="74.0,45.1 81.7,48.2 89.5,51.3 97.2,54.4 104.9,57.5 112.7,60.6 120.4,63.7 128.1,66.8 135.9,69.9 143.6,73.0 151.3,76.1 159.1,79.2 166.8,82.3 174.5,85.4 182.3,88.5 190.0,91.6 197.7,94.7 205.5,97.8 213.2,100.9 220.9,104.0 228.7,107.0 236.4,110.1 244.1,113.2 251.9,116.3 259.6,119.4 267.3,122.5 275.1,125.6 282.8,128.7 290.5,131.8 298.3,134.9 306.0,138.0 313.7,141.1 321.5,144.2 329.2,147.3 336.9,150.4 344.7,153.5 352.4,156.6 360.1,159.7 367.9,162.8 375.6,165.9 383.3,169.0 391.1,172.0 398.8,175.1 406.5,178.2 414.3,181.3 422.0,184.4 429.7,187.5 437.5,190.6 445.2,193.7 452.9,196.8 460.7,199.9 468.4,203.0 476.1,206.1 483.9,209.2 491.6,212.3 499.3,215.4 507.1,218.5 514.8,221.6 522.5,224.7 530.3,227.8 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="176" y1="16" x2="198" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="204" y="20" font-size="13" class="text-ink">t = 1/6</text><polyline points="74.0,45.1 81.7,47.1 89.5,48.6 97.2,49.8 104.9,50.8 112.7,51.7 120.4,52.6 128.1,53.4 135.9,54.2 143.6,55.0 151.3,55.8 159.1,56.6 166.8,57.4 174.5,58.2 182.3,59.0 190.0,59.9 197.7,60.7 205.5,61.5 213.2,62.3 220.9,63.1 228.7,63.9 236.4,64.7 244.1,65.5 251.9,66.3 259.6,67.1 267.3,67.9 275.1,68.7 282.8,69.5 290.5,70.3 298.3,71.1 306.0,71.9 313.7,72.7 321.5,73.5 329.2,74.3 336.9,75.1 344.7,75.9 352.4,76.7 360.1,77.5 367.9,78.4 375.6,79.2 383.3,80.0 391.1,80.8 398.8,81.6 406.5,82.4 414.3,83.2 422.0,84.0 429.7,84.8 437.5,85.6 445.2,86.4 452.9,87.2 460.7,88.0 468.4,88.8 476.1,89.6 483.9,90.4 491.6,91.2 499.3,92.0 507.1,92.8 514.8,93.6 522.5,94.4 530.3,95.2 538.0,96.0" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="270" y1="16" x2="292" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="298" y="20" font-size="13" class="text-ink">t = 0.19</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">iteration k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|e_k|</text></svg>
</div>

Factors per step: $t = 0.05$ gives $\max(0.5, 0.9) = 0.9$, $t = 0.19$ gives $\max(0.9, 0.62) = 0.9$, and $t = 1/6$ gives $2/3$. The worst factor is smallest when the two extreme factors are equal and opposite, $t^* = 2/(\lambda_{\min} + \lambda_{\max}) = 1/6$. The $0.05$ and $0.19$ lines lie on top of each other (the dashed one is $0.19$): the same rate, with the slow mode on opposite axes. Now move the step and watch the path.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="y against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-1.1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.548</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.548</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.1</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-2.74</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-1.37</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">1.37</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">2.74</text><polyline points="74.0,138.0 74.3,133.1 74.3,142.9 75.3,147.7 75.3,128.3 76.9,123.5 76.9,152.5 79.1,118.7 79.1,157.3 81.9,114.0 81.9,162.0 85.4,109.3 85.4,166.7 89.4,104.7 89.4,171.3 94.1,100.2 94.1,175.8 99.3,95.8 99.3,180.2 105.1,91.6 105.1,184.4 111.4,87.4 111.4,188.6 118.3,83.4 118.3,192.6 125.7,79.6 125.7,196.4 133.6,75.9 133.6,200.1 142.0,72.3 142.0,138.0 142.0,203.7 142.2,134.6 142.2,141.4 142.8,131.1 142.8,144.9 144.0,127.7 144.0,148.3 145.5,124.3 145.5,151.7 147.5,121.0 147.5,155.0 150.0,117.7 150.0,158.3 150.8,69.0 150.8,207.0 152.8,114.5 152.8,161.5 156.1,111.3 156.1,164.7 159.8,108.2 159.8,167.8 160.0,65.8 160.0,210.2 163.9,105.2 163.9,170.8 168.4,102.2 168.4,173.8 169.6,62.9 169.6,213.1 173.3,99.4 173.3,176.6 178.5,96.7 178.5,179.3 179.6,60.1 179.6,215.9 184.1,94.1 184.1,181.9 190.0,57.6 190.0,91.6 190.0,184.4 190.0,218.4 196.2,89.2 196.2,186.8 200.7,55.3 200.7,220.7 202.8,87.0 202.8,189.0 209.6,84.9 209.6,191.1 211.3,138.0 211.4,136.0 211.4,140.0 211.6,53.2 211.6,222.8 211.8,134.0 211.8,142.0 212.5,143.9 212.5,132.1 213.4,130.1 213.4,145.9 214.5,128.2 214.5,147.8 215.9,126.3 215.9,149.7 216.7,82.9 216.7,193.1 217.6,124.4 217.6,151.6 219.5,122.6 219.5,153.4 221.6,120.8 221.6,155.2 222.9,51.3 222.9,224.7 224.0,81.1 224.0,119.0 224.0,157.0 224.0,194.9 226.6,117.4 226.6,158.6 229.4,115.7 229.4,160.3 231.5,79.5 231.5,196.5 232.4,114.1 232.4,161.9 234.3,49.7 234.3,226.3 235.6,112.6 235.6,163.4 239.0,111.2 239.0,164.8 239.3,78.0 239.3,198.0 242.6,109.8 242.6,166.2 246.0,48.3 246.0,227.7 246.4,108.5 246.4,167.5 247.2,76.7 247.2,199.3 250.3,107.3 250.3,168.7 254.1,138.0 254.2,136.9 254.2,139.1 254.4,135.8 254.4,140.2 254.4,106.2 254.4,169.8 254.8,141.2 254.8,134.8 255.3,133.7 255.3,142.3 255.3,75.6 255.3,200.4 255.9,132.6 255.9,143.4 256.7,131.6 256.7,144.4 257.6,130.6 257.6,145.4 257.8,47.2 257.8,228.8 258.6,129.6 258.6,146.4 258.6,105.2 258.6,170.8 259.8,128.6 259.8,147.4 261.1,127.6 261.1,148.4 262.5,126.7 262.5,149.3 263.0,104.2 263.0,171.8 263.5,74.6 263.5,201.4 264.0,125.8 264.0,150.2 265.7,124.9 265.7,151.1 267.4,124.1 267.4,151.9 267.5,103.4 267.5,172.6 269.3,123.3 269.3,152.7 269.7,46.3 269.7,229.7 271.3,122.6 271.3,153.4 271.9,73.8 271.9,202.2 272.1,102.6 272.1,173.4 273.4,121.9 273.4,154.1 275.5,121.2 275.5,154.8 276.7,101.9 276.7,174.1 277.7,120.6 277.7,155.4 280.1,120.0 280.1,156.0 280.3,73.1 280.3,202.9 281.5,101.4 281.5,174.6 281.7,45.7 281.7,230.3 282.4,119.5 282.4,156.5 284.8,138.0 284.9,137.6 284.9,138.4 284.9,119.0 284.9,157.0 284.9,137.1 284.9,138.9 285.1,136.7 285.1,139.3 285.3,136.2 285.3,139.8 285.5,135.8 285.5,140.2 285.9,135.4 285.9,140.6 286.2,135.0 286.2,141.0 286.3,100.9 286.3,175.1 286.7,134.6 286.7,141.4 287.1,134.2 287.1,141.8 287.4,118.6 287.4,157.4 287.7,133.8 287.7,142.2 288.2,133.4 288.2,142.6 288.9,72.7 288.9,203.3 288.9,133.0 288.9,143.0 289.5,132.7 289.5,143.3 290.0,118.3 290.0,157.7 290.3,132.3 290.3,143.7 291.0,132.0 291.0,144.0 291.2,100.6 291.2,175.4 291.8,131.7 291.8,144.3 292.6,117.9 292.6,158.1 292.7,131.4 292.7,144.6 293.6,131.1 293.6,144.9 293.9,45.3 293.9,230.7 294.5,130.9 294.5,145.1 295.2,117.7 295.2,158.3 295.4,130.7 295.4,145.3 296.1,100.3 296.1,175.7 296.4,130.4 296.4,145.6 297.4,130.3 297.4,145.7 297.4,72.4 297.4,203.6 297.9,117.5 297.9,158.5 298.4,130.1 298.4,145.9 299.5,129.9 299.5,146.1 300.5,129.8 300.5,146.2 300.6,117.4 300.6,158.6 301.0,100.1 301.0,175.9 301.6,129.7 301.6,146.3 302.7,129.6 302.7,146.4 303.3,117.3 303.3,158.7 303.8,129.6 303.8,146.4 304.9,129.5 304.9,146.5 306.0,45.1 306.0,72.3 306.0,100.1 306.0,117.2 306.0,129.5 306.0,129.5 306.0,117.2 306.0,100.1 306.0,72.3 306.0,45.1 306.0,146.5 306.0,158.8 306.0,175.9 306.0,203.7 306.0,230.9 306.0,136.4 306.0,136.2 306.0,136.0 306.0,135.8 306.0,135.6 306.0,135.3 306.0,135.0 306.0,134.6 306.0,134.3 306.0,133.9 306.0,133.4 306.0,132.9 306.0,132.3 306.0,131.7 306.0,131.0 306.0,130.2 306.0,129.3 306.0,128.4 306.1,127.3 306.1,126.1 306.2,124.8 306.4,123.3 306.8,121.7 307.1,129.5 307.1,146.5 307.7,119.9 308.2,129.6 308.2,146.4 308.7,117.3 308.7,158.7 309.3,117.9 309.3,129.6 309.3,146.4 310.4,129.7 310.4,146.3 311.0,100.1 311.0,175.9 311.4,117.4 311.4,158.6 311.5,129.8 311.5,146.2 312.5,129.9 312.5,146.1 312.6,115.6 313.6,130.1 313.6,145.9 314.1,117.5 314.1,158.5 314.6,72.4 314.6,203.6 314.6,130.3 314.6,145.7 315.6,130.4 315.6,145.6 315.9,100.3 315.9,175.7 316.6,130.7 316.6,145.3 316.8,117.7 316.8,158.3 317.5,130.9 317.5,145.1 318.1,45.3 318.1,230.7 318.4,131.1 318.4,144.9 319.2,113.1 319.3,131.4 319.3,144.6 319.4,117.9 319.4,158.1 320.2,131.7 320.2,144.3 320.8,100.6 320.8,175.4 321.0,132.0 321.0,144.0 321.7,132.3 321.7,143.7 322.0,118.3 322.0,157.7 322.5,132.7 322.5,143.3 323.1,133.0 323.1,143.0 323.1,72.7 323.1,203.3 323.8,133.4 323.8,142.6 324.3,133.8 324.3,142.2 324.6,118.6 324.6,157.4 324.9,134.2 324.9,141.8 325.3,134.6 325.3,141.4 325.7,100.9 325.7,175.1 325.8,135.0 325.8,141.0 326.1,135.4 326.1,140.6 326.5,135.8 326.5,140.2 326.7,136.2 326.7,139.8 326.9,136.7 326.9,139.3 327.1,137.1 327.1,138.9 327.1,119.0 327.1,157.0 327.1,137.6 327.1,138.4 327.2,138.0 329.6,119.5 329.6,156.5 330.3,45.7 330.3,230.3 330.5,101.4 330.5,174.6 331.7,73.1 331.7,202.9 331.9,120.0 331.9,156.0 332.5,110.4 334.3,120.6 334.3,155.4 335.3,101.9 335.3,174.1 336.5,121.2 336.5,154.8 338.6,121.9 338.6,154.1 339.9,102.6 339.9,173.4 340.1,73.8 340.1,202.2 340.7,122.6 340.7,153.4 342.3,46.3 342.3,229.7 342.7,123.3 342.7,152.7 344.5,103.4 344.5,172.6 344.6,124.1 344.6,151.9 346.3,124.9 346.3,151.1 348.0,125.8 348.0,150.2 348.5,74.6 348.5,201.4 349.0,104.2 349.0,171.8 349.5,126.7 349.5,149.3 350.9,127.6 350.9,148.4 352.2,128.6 352.2,147.4 353.4,105.2 353.4,170.8 353.4,129.6 353.4,146.4 354.2,47.2 354.2,228.8 354.4,130.6 354.4,145.4 355.3,131.6 355.3,144.4 356.1,132.6 356.1,143.4 356.7,75.6 356.7,200.4 356.7,133.7 356.7,142.3 357.2,134.8 357.2,141.2 357.6,106.2 357.6,169.8 357.6,135.8 357.6,140.2 357.8,136.9 357.8,139.1 357.9,138.0 358.9,107.3 361.7,107.3 361.7,168.7 364.8,76.7 364.8,199.3 365.6,108.5 365.6,167.5 366.0,48.3 366.0,227.7 369.4,109.8 369.4,166.2 372.7,78.0 372.7,198.0 373.0,111.2 373.0,164.8 376.4,112.6 376.4,163.4 377.7,49.7 377.7,226.3 379.6,114.1 379.6,161.9 380.5,79.5 380.5,196.5 382.6,115.7 382.6,160.3 385.4,117.4 385.4,158.6 388.0,119.0 388.0,81.1 388.0,157.0 388.0,194.9 389.1,51.3 389.1,224.7 390.4,120.8 390.4,155.2 392.5,122.6 392.5,153.4 394.4,124.4 394.4,151.6 395.3,82.9 395.3,193.1 396.1,126.3 396.1,149.7 397.5,128.2 397.5,147.8 398.6,130.1 398.6,145.9 399.5,132.1 399.5,143.9 400.2,134.0 400.2,142.0 400.4,53.2 400.4,222.8 400.6,136.0 400.6,140.0 400.7,138.0 402.4,84.9 402.4,191.1 409.2,87.0 409.2,189.0 411.3,55.3 411.3,220.7 411.9,103.9 415.8,89.2 415.8,186.8 422.0,57.6 422.0,91.6 422.0,184.4 422.0,218.4 427.9,94.1 427.9,181.9 432.4,60.1 432.4,215.9 433.5,96.7 433.5,179.3 438.7,99.4 438.7,176.6 442.4,62.9 442.4,213.1 443.6,102.2 443.6,173.8 448.1,105.2 448.1,170.8 452.0,65.8 452.0,210.2 452.2,108.2 452.2,167.8 455.9,111.3 455.9,164.7 459.2,114.5 459.2,161.5 461.2,69.0 461.2,207.0 462.0,117.7 462.0,158.3 464.5,121.0 464.5,155.0 466.5,124.3 466.5,151.7 468.0,127.7 468.0,148.3 469.2,131.1 469.2,144.9 469.8,134.6 469.8,141.4 470.0,72.3 470.0,138.0 470.0,203.7 478.4,75.9 478.4,200.1 486.3,79.6 486.3,196.4 493.7,83.4 493.7,192.6 500.6,87.4 500.6,188.6 506.9,91.6 506.9,184.4 512.7,95.8 512.7,180.2 517.8,100.1 517.9,100.2 517.9,175.8 522.6,104.7 522.6,171.3 526.6,109.3 526.6,166.7 530.1,114.0 530.1,162.0 532.9,118.7 532.9,157.3 535.1,123.5 535.1,152.5 536.7,128.3 536.7,147.7 537.7,133.1 537.7,142.9 538.0,138.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">y</text></svg>
</div>

<!-- table:cards -->

| step $t$ | stiff mode $\lvert 1 - 10t\rvert$ | soft mode $\lvert 1 - 2t\rvert$ | error after 30 steps |
|---|---|---|---|
| 0.050 | 0.500 | 0.900 | 4.24e-02 |

Above $t = 0.2$ the stiff factor passes 1 and the $x$ coordinate grows
while it flips sign each step.

</details>

</div>

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/gradient.rs:95-126</summary>

The browser kernel behind the book's gradient figure: one-dimensional, $f = \tfrac12 a x^2 - bx$, so the window is $0 < t < 2/a$. The step is two lines (`grad`, `next`); it flags `Unstable` once $|x| > 10^6$.

```rust
pub fn step(a: &mut Arena<'_>) -> Status {
    let curvature = a.params()[P_A];
    let target = a.params()[P_B];
    let step = a.params()[P_STEP];
    if !curvature.is_finite() || curvature <= 0.0 || step <= 0.0 {
        return Status::BadParameter;
    }
    let iteration = a.diag()[D_ITER] as usize;
    let x = a.state()[S_X];
    let grad = curvature * x - target;
    let next = x - step * grad;
    let state = a.state_mut();
    state[S_X] = next;
    let slot = (iteration + 1).min(HISTORY - 1);
    let value = objective(curvature, target, next);
    let out = a.out_mut();
    out[O_X + slot] = next;
    out[O_F + slot] = value;
    let diag = a.diag_mut();
    diag[D_ITER] += 1.0;
    diag[D_F] = value;
    diag[D_GRAD] = curvature * next - target;
    diag[D_CONVERGED] = if (curvature * next - target).abs() < 1.0e-9 {
        1.0
    } else {
        0.0
    };
    if !next.is_finite() || next.abs() > 1.0e6 {
        return Status::Unstable;
    }
    Status::Ok
}
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When a fixed step breaks</summary>

- **Assumes:** a known bound on the largest curvature $\lambda_{\max}$
- **When it fails:** a step above $2/\lambda_{\max}$ multiplies the stiffest mode by more than 1 in size each step; the run looks plausible for a while, then overflows
- **Check:** watch $f$: a fixed-step run whose $f$ ever rises on a convex problem has left the window

</details>

## 3. Conditioning sets the speed

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f(x) = \tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$ with $A$ SPD of condition number $\kappa$, find the worst-case factor by which steepest descent reduces the error per step, at the best fixed step and with an exact line search, and the number of steps $N$ that reduces $\lVert e \rVert_A$ by a factor $1/\varepsilon$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $A,\ b$ | $\mathbb{R}^{n \times n},\ \mathbb{R}^{n}$ | SPD matrix and data, as in §1; the runs use $A = \mathrm{diag}(\kappa, 1)$, $b = 0$ |
| $\lambda_{\min},\ \lambda_{\max}$ | $(0, \infty)$ | the extreme eigenvalues of $A$ |
| $\kappa$ | $[1, \infty)$ | $\lambda_{\max} / \lambda_{\min}$; the slider sets it in $\{2, \dots, 200\}$ |
| $t^*$ | $(0, \infty)$ | the fixed step that minimises the worst factor over all modes (§2) |
| $x_k,\ x^*$ | $\mathbb{R}^{n}$ | the $k$-th iterate and the minimiser |
| $e_k$ | $\mathbb{R}^{n}$ | the error $x_k - x^*$ |
| $g_k$ | $\mathbb{R}^{n}$ | the gradient $\nabla f(x_k) = Ax_k - b$ |
| $t_k$ | $(0, \infty)$ | the exact line-search step, $t_k = \arg\min_{t > 0} f(x_k - t g_k)$ |
| $\lVert \cdot \rVert_A$ | $\mathbb{R}^{n} \to [0, \infty)$ | the $A$-norm, $\sqrt{v^{\mathsf T}Av}$ |
| $\varepsilon$ | $(0, 1)$ | the target: stop once $\lVert e_N \rVert_A \le \varepsilon \lVert e_0 \rVert_A$; the try-first question uses $10^{-6}$ |
| $N$ | $\mathbb{N}$ | the number of steps to reach the target |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

For an SPD quadratic defined by $A \in \mathbb{R}^{n \times n}$ and $b \in \mathbb{R}^{n}$, the extreme eigenvalues $\lambda_{\min}, \lambda_{\max} > 0$ set the condition number $\kappa = \lambda_{\max} / \lambda_{\min}$ (varied by the slider on $A = \mathrm{diag}(\kappa, 1)$). At each iterate $x_k \in \mathbb{R}^{n}$ with gradient $g_k = \nabla f(x_k)$, steepest descent moves along $-g_k$ either with the optimal fixed step $t^*$ from §2 or with a step-dependent exact line-search length $t_k > 0$. Measuring the error $e_k = x_k - x^*$ in the $A$-norm $\lVert \cdot \rVert_A$ lets us link $\kappa$ to the worst-case contraction factor per step and to the step count $N$ needed to meet the relative target $\varepsilon \in (0, 1)$; all quantities are dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$t^*$ vs $t_k$ — best fixed step against exact line search</summary>

$t^* > 0$ is a single constant chosen once from the extreme eigenvalues of $A$ and held fixed for every step. $t_k > 0$ is recomputed at every iteration $k$ by minimising the one-dimensional function $t \mapsto f(x_k - t g_k)$ along the current gradient $g_k$, requiring no advance knowledge of $\lambda_{\min}$ or $\lambda_{\max}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$g_k$ — gradient at iterate $k$</summary>

Shorthand for $\nabla f(x_k) = Ax_k - b \in \mathbb{R}^{n}$, which equals $Ae_k$ and is minus the residual $r_k$ of §1. The subscript $k$ marks the iteration, not a vector component.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lVert \cdot \rVert_A$ — why the $A$-norm is measured</summary>

Because $f(x_k) - f(x^*) = \tfrac12 \lVert e_k \rVert_A^2$, reducing $\lVert e_k \rVert_A$ is equivalent to reducing the objective value $f(x_k)$. Every step of exact line search decreases $f$, so $\lVert e_k \rVert_A$ decreases monotonically even when the Euclidean error $\lVert e_k \rVert_2$ may not.

</details>

<details class="nb-fold" markdown="1">
<summary>$\varepsilon$ and $N$ — stopping target and step count</summary>

$\varepsilon \in (0, 1)$ is a user-chosen dimensionless reduction factor ($\lVert e_N \rVert_A \le \varepsilon \lVert e_0 \rVert_A$), not machine epsilon $\epsilon$ from M03. $N \in \mathbb{N}$ is the smallest iteration index at which that reduction is achieved.

</details>

</details>

</details>

At the best fixed step the worst factor is

$$
|1 - t^*\lambda_{\min}| = 1 - \frac{2\lambda_{\min}}{\lambda_{\min} + \lambda_{\max}}
= \frac{\kappa - 1}{\kappa + 1}.
$$

So the step count to cut the error by $1/\varepsilon$ is about
$\ln(1/\varepsilon) / \ln\frac{\kappa+1}{\kappa-1} \approx \tfrac{\kappa}{2}\ln(1/\varepsilon)$:
linear in $\kappa$.

**Exact line search.** Choose $t$ each step to minimise $f(x_k - t g_k)$ along
$g_k = \nabla f(x_k)$. Setting the derivative in $t$ to zero,
$-g_k^{\mathsf T}(A(x_k - tg_k) - b) = 0$, gives

$$
t_k = \frac{g_k^{\mathsf T} g_k}{g_k^{\mathsf T} A g_k},
\qquad g_{k+1}^{\mathsf T} g_k = 0 .
$$

The second equation is the same condition read at the new point: each new gradient
is perpendicular to the last step, which in a narrow bowl is a zig-zag. The
Kantorovich inequality bounds the $A$-norm error by the same
$(\kappa-1)/(\kappa+1)$ per step, and the start $x_0 \propto (1/\lambda_1, 1/\lambda_2)$
attains it. The line search removes the need to know $\lambda_{\max}$; it does not
remove the dependence on $\kappa$.

:::figure nb-m04-descent

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-ee0b93c856" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

Measured at $\kappa = 100$: **691 steps** to cut the $A$-norm error by $10^6$; the factor predicts 691. Conjugate gradients' factor predicts 69 (§4). Move $\kappa$ to see the zig-zag and the rate.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="y against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.224</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.112</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.112</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.224</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-1.12</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-0.56</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">0</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">0.56</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">1.12</text><polyline points="74.0,138.0 74.3,133.1 74.3,142.9 75.3,128.3 75.3,147.7 76.9,152.5 76.9,123.5 79.1,118.7 79.1,157.3 81.9,114.0 81.9,162.0 85.4,109.3 85.4,166.7 89.4,104.7 89.4,171.3 94.1,100.2 94.1,175.8 99.3,95.8 99.3,180.2 105.1,91.6 105.1,184.4 111.4,87.4 111.4,188.6 118.3,83.4 118.3,192.6 125.7,79.6 125.7,196.4 126.3,138.0 126.5,134.2 126.5,141.8 127.3,145.5 127.3,130.5 128.5,149.3 128.5,126.7 130.2,123.0 130.2,153.0 132.4,119.4 132.4,156.6 133.6,75.9 133.6,200.1 135.1,160.2 135.1,115.8 138.2,112.2 138.2,163.8 141.8,108.7 141.8,167.3 142.0,72.3 142.0,203.7 145.9,105.3 145.9,170.7 150.4,102.0 150.4,174.0 150.8,69.0 150.8,207.0 155.3,98.8 155.3,177.2 160.0,65.8 160.0,210.2 160.6,95.7 160.6,180.3 166.3,92.7 166.3,183.3 169.6,62.9 169.6,213.1 172.5,89.9 172.5,186.1 178.9,87.1 178.9,138.0 178.9,188.9 179.1,135.3 179.1,140.7 179.6,132.7 179.6,143.3 179.6,60.1 179.6,215.9 180.5,146.0 180.5,130.0 181.7,127.4 181.7,148.6 183.3,124.8 183.3,151.2 185.1,122.3 185.1,153.7 185.8,84.5 185.8,191.5 187.4,119.8 187.4,156.2 189.9,117.3 189.9,158.7 190.0,57.6 190.0,218.4 192.8,114.9 192.8,161.1 192.9,82.1 192.9,193.9 196.0,112.6 196.0,163.4 199.4,110.3 199.4,165.7 200.4,79.8 200.4,196.2 200.7,55.3 200.7,220.7 203.2,108.1 203.2,167.9 207.2,106.0 207.2,170.0 208.1,77.7 208.1,198.3 211.6,104.0 211.6,172.0 211.6,53.2 211.6,222.8 216.1,75.7 216.1,102.0 216.1,174.0 216.1,200.3 221.0,100.2 221.0,175.8 222.9,51.3 222.9,224.7 224.4,73.9 224.4,202.1 226.0,98.5 226.0,177.5 231.3,96.9 231.3,179.1 232.6,138.0 232.7,136.5 232.7,139.5 232.9,72.3 232.9,203.7 233.0,141.1 233.0,134.9 233.5,133.4 233.5,142.6 234.2,131.9 234.2,144.1 234.3,49.7 234.3,226.3 235.1,130.4 235.1,145.6 236.2,147.1 236.2,128.9 236.8,95.3 236.8,180.7 237.5,127.5 237.5,148.5 239.0,126.1 239.0,149.9 240.6,124.7 240.6,151.3 241.6,70.9 241.6,205.1 242.5,94.0 242.5,123.3 242.5,152.7 242.5,182.0 244.5,122.0 244.5,154.0 246.0,48.3 246.0,227.7 246.6,120.7 246.6,155.3 248.3,92.7 248.3,183.3 249.0,119.5 249.0,156.5 250.5,69.6 250.5,206.4 251.5,118.4 251.5,157.6 254.1,117.2 254.1,158.8 254.3,91.5 254.3,184.5 256.9,116.2 256.9,159.8 257.8,47.2 257.8,228.8 259.1,54.0 259.5,68.5 259.5,207.5 259.8,115.2 259.8,160.8 260.5,90.5 260.5,185.5 262.9,114.2 262.9,161.8 266.0,113.4 266.0,162.6 266.7,89.6 266.7,186.4 267.6,69.2 268.6,67.6 268.6,208.4 269.3,112.6 269.3,163.4 269.7,46.3 269.7,229.7 272.7,111.8 272.7,164.2 273.1,88.9 273.1,187.1 273.2,138.0 273.2,138.7 273.2,137.3 273.4,139.4 273.4,136.6 273.6,135.9 273.6,140.1 273.9,135.3 273.9,140.7 274.3,134.6 274.3,141.4 274.5,81.7 274.8,133.9 274.8,142.1 275.4,133.3 275.4,142.7 276.0,132.7 276.0,143.3 276.2,111.2 276.2,164.8 276.8,132.0 276.8,144.0 277.6,131.4 277.6,144.6 277.9,67.0 277.9,209.0 278.5,130.8 278.5,145.2 279.5,130.3 279.5,145.7 279.6,88.3 279.6,187.7 279.7,110.6 279.7,165.4 280.3,91.9 280.5,129.7 280.5,146.3 281.6,129.2 281.6,146.8 281.7,45.7 281.7,230.3 282.8,128.7 282.8,147.3 283.3,110.1 283.3,165.9 284.0,128.2 284.0,147.8 284.9,100.3 285.4,127.8 285.4,148.2 286.1,87.8 286.1,188.2 286.7,127.4 286.7,148.6 287.0,109.6 287.0,166.4 287.2,66.5 287.2,209.5 288.1,127.0 288.1,149.0 288.7,107.1 289.6,126.6 289.6,149.4 290.7,109.3 290.7,166.7 291.1,126.3 291.1,149.7 291.9,112.7 292.7,126.0 292.7,150.0 292.7,87.4 292.7,188.6 293.9,45.3 293.9,230.7 294.2,125.7 294.2,150.3 294.4,117.3 294.5,109.0 294.5,167.0 295.9,125.5 295.9,150.5 296.5,121.1 296.6,66.2 296.6,209.8 297.5,125.3 297.5,150.7 298.3,124.1 298.3,108.8 298.3,167.2 299.2,125.2 299.2,150.8 299.3,87.2 299.3,188.8 299.7,126.6 300.8,128.7 300.9,125.0 300.9,151.0 301.8,130.4 302.2,108.7 302.2,167.3 302.5,131.8 302.6,124.9 302.6,151.1 303.2,132.9 303.7,133.8 304.1,134.6 304.3,124.9 304.3,151.1 304.4,135.2 304.7,135.7 305.0,136.1 306.0,45.1 306.0,66.1 306.0,87.1 306.0,108.6 306.0,124.9 306.0,124.9 306.0,108.6 306.0,87.1 306.0,66.1 306.0,45.1 306.0,151.1 306.0,167.4 306.0,188.9 306.0,209.9 306.0,230.9 306.9,136.3 307.2,135.9 307.4,135.5 307.7,124.9 307.7,151.1 307.7,134.9 308.1,134.2 308.6,133.4 309.1,132.4 309.4,124.9 309.4,151.1 309.8,108.7 309.8,167.3 309.8,131.1 310.7,129.6 311.1,125.0 311.1,151.0 311.7,127.7 312.7,87.2 312.7,188.8 312.8,125.2 312.8,150.8 313.0,125.5 313.7,108.8 313.7,167.2 314.5,125.3 314.5,150.7 314.6,122.7 315.4,66.2 315.4,209.8 316.1,125.5 316.1,150.5 316.5,119.3 317.5,109.0 317.5,167.0 317.8,125.7 317.8,150.3 318.1,45.3 318.1,230.7 318.8,115.1 319.3,87.4 319.3,188.6 319.3,126.0 319.3,150.0 320.9,126.3 320.9,149.7 321.3,109.3 321.3,166.7 321.6,110.1 322.4,126.6 322.4,149.4 323.9,127.0 323.9,149.0 324.8,66.5 324.8,209.5 325.0,109.6 325.0,166.4 325.1,103.9 325.3,127.4 325.3,148.6 325.9,87.8 325.9,188.2 326.6,127.8 326.6,148.2 328.0,128.2 328.0,147.8 328.7,110.1 328.7,165.9 329.2,128.7 329.2,147.3 329.3,96.3 330.3,45.7 330.3,230.3 330.4,129.2 330.4,146.8 331.5,129.7 331.5,146.3 332.3,110.6 332.3,165.4 332.4,88.3 332.4,187.7 332.5,130.3 332.5,145.7 333.5,130.8 333.5,145.2 334.1,67.0 334.1,209.0 334.4,131.4 334.4,144.6 334.5,87.1 335.2,132.0 335.2,144.0 335.8,111.2 335.8,164.8 336.0,132.7 336.0,143.3 336.6,133.3 336.6,142.7 337.2,133.9 337.2,142.1 337.7,134.6 337.7,141.4 338.1,135.3 338.1,140.7 338.4,135.9 338.4,140.1 338.6,136.6 338.6,139.4 338.8,137.3 338.8,138.7 338.8,138.0 338.9,88.9 338.9,187.1 339.3,111.8 339.3,164.2 340.8,75.8 342.3,46.3 342.3,229.7 342.7,112.6 342.7,163.4 343.4,67.6 343.4,208.4 345.3,89.6 345.3,186.4 346.0,113.4 346.0,162.6 348.5,62.0 349.1,114.2 349.1,161.8 351.5,90.5 351.5,185.5 352.2,115.2 352.2,160.8 352.5,68.5 352.5,207.5 354.2,47.2 354.2,228.8 355.1,116.2 355.1,159.8 357.7,91.5 357.7,184.5 357.9,117.2 357.9,158.8 357.9,45.1 360.5,118.4 360.5,157.6 361.5,69.6 361.5,206.4 363.0,119.5 363.0,156.5 363.7,92.7 363.7,183.3 365.4,120.7 365.4,155.3 366.0,48.3 366.0,227.7 367.5,122.0 367.5,154.0 369.5,94.0 369.5,123.3 369.5,152.7 369.5,182.0 370.4,70.9 370.4,205.1 371.4,124.7 371.4,151.3 373.0,126.1 373.0,149.9 374.5,127.5 374.5,148.5 375.2,95.3 375.2,180.7 375.8,128.9 375.8,147.1 376.9,130.4 376.9,145.6 377.7,49.7 377.7,226.3 377.8,131.9 377.8,144.1 378.5,133.4 378.5,142.6 379.0,134.9 379.0,141.1 379.1,72.3 379.1,203.7 379.3,136.5 379.3,139.5 379.4,138.0 380.7,96.9 380.7,179.1 386.0,98.5 386.0,177.5 387.6,73.9 387.6,202.1 389.1,51.3 389.1,224.7 391.0,100.2 391.0,175.8 395.9,102.0 395.9,75.7 395.9,174.0 395.9,200.3 400.4,53.2 400.4,222.8 400.4,104.0 400.4,172.0 403.9,77.7 403.9,198.3 404.8,106.0 404.8,170.0 408.8,108.1 408.8,167.9 411.3,55.3 411.3,220.7 411.6,79.8 411.6,196.2 412.6,110.3 412.6,165.7 416.0,112.6 416.0,163.4 419.1,82.1 419.1,193.9 419.2,114.9 419.2,161.1 422.0,57.6 422.0,218.4 422.1,117.3 422.1,158.7 424.6,119.8 424.6,156.2 426.2,84.5 426.2,191.5 426.9,122.3 426.9,153.7 428.7,124.8 428.7,151.2 430.3,127.4 430.3,148.6 431.5,130.0 431.5,146.0 432.4,60.1 432.4,215.9 432.4,132.7 432.4,143.3 432.9,135.3 432.9,140.7 433.1,138.0 433.1,87.1 433.1,188.9 439.5,89.9 439.5,186.1 442.4,62.9 442.4,213.1 445.7,92.7 445.7,183.3 451.4,95.7 451.4,180.3 452.0,65.8 452.0,210.2 456.7,98.8 456.7,177.2 461.2,69.0 461.2,207.0 461.6,102.0 461.6,174.0 466.1,105.3 466.1,170.7 470.0,72.3 470.0,203.7 470.2,108.7 470.2,167.3 473.8,112.2 473.8,163.8 476.9,115.8 476.9,160.2 478.4,75.9 478.4,200.1 479.6,119.4 479.6,156.6 481.8,123.0 481.8,153.0 483.5,126.7 483.5,149.3 484.7,130.5 484.7,145.5 485.5,134.2 485.5,141.8 485.7,138.0 486.3,79.6 486.3,196.4 493.7,83.4 493.7,192.6 500.6,87.4 500.6,188.6 506.9,91.6 506.9,184.4 512.7,95.8 512.7,180.2 517.9,100.2 517.9,175.8 522.6,104.7 522.6,171.3 526.6,109.3 526.6,166.7 530.1,114.0 530.1,162.0 532.9,118.7 532.9,157.3 535.1,123.5 535.1,152.5 536.7,128.3 536.7,147.7 537.7,133.1 537.7,142.9 538.0,138.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">y</text></svg>
</div>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="A-norm error against iteration k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">20</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">30</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">40</text><line x1="74" y1="153.1" x2="538" y2="153.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="157.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="46.3" x2="538" y2="46.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="50.3" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,45.1 85.6,49.8 97.2,54.4 108.8,59.1 120.4,63.7 132.0,68.4 143.6,73.0 155.2,77.6 166.8,82.3 178.4,86.9 190.0,91.6 201.6,96.2 213.2,100.9 224.8,105.5 236.4,110.1 248.0,114.8 259.6,119.4 271.2,124.1 282.8,128.7 294.4,133.4 306.0,138.0 317.6,142.6 329.2,147.3 340.8,151.9 352.4,156.6 364.0,161.2 375.6,165.9 387.2,170.5 398.8,175.1 410.4,179.8 422.0,184.4 433.6,189.1 445.2,193.7 456.8,198.4 468.4,203.0 480.0,207.6 491.6,212.3 503.2,216.9 514.8,221.6 526.4,226.2 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">iteration k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">A-norm error</text></svg>
</div>

<!-- table:cards -->

| $\kappa$ | predicted factor $\frac{\kappa-1}{\kappa+1}$ | measured factor (20 steps) | steps to $10^{-6}$ |
|---|---|---|---|
| 20 | 0.9048 | 0.9048 | 139 |

The measured factor is M01's observed rate: the slope of $\log$ error
against $k$, read over 20 steps. From the worst start it equals the bound.

</details>

</div>

> **Watch out.** Stopping when the gradient is small, and reading that as a small error.
>
> The gradient is $Ae$, so $\|e\| \le \|\nabla f\| / \lambda_{\min}$. Along the floor of a narrow valley $\lambda_{\min}$ is small, and a tiny gradient sits beside a large error. Since also $\|e\| \ge \|\nabla f\| / \lambda_{\max}$, one gradient size can mean errors a factor $\kappa$ apart. A residual in M03 behaves the same way.
>
> **Check:** divide the gradient tolerance by an estimate of $\lambda_{\min}$, or confirm with the observed rate that the run is still contracting rather than stalled.

<details class="nb-breaks" markdown="1">
<summary>When steepest descent with a line search breaks</summary>

- **Assumes:** a moderate condition number, since the factor per step is $(\kappa-1)/(\kappa+1)$
- **When it fails:** at $\kappa = 10^4$ the error falls by about $2 \times 10^{-4}$ of itself per step; the run looks converged because $f$ barely changes, while the error is still large
- **Check:** measure the rate as in M01: the slope of $\log$ error per iteration against $\log\frac{\kappa-1}{\kappa+1}$

</details>

## 4. Conjugate gradients

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given an SPD $A \in \mathbb{R}^{n \times n}$, $b \in \mathbb{R}^{n}$ and $x_0$, find iterates $x_k \in x_0 + \mathcal{K}_k$ that minimise $f$ over that affine space, with $A$-conjugate directions $p_k$; bound the number of steps to the exact answer and the error $\lVert e_k \rVert_A / \lVert e_0 \rVert_A$ after $k$ steps.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $A,\ b$ | $\mathbb{R}^{n \times n},\ \mathbb{R}^{n}$ | SPD matrix and data, $f(x) = \tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$ as in §1; the runs take $A = T$ and the constant load $b = h^2\mathbf 1$ |
| $x_k,\ e_k$ | $\mathbb{R}^{n}$ | the $k$-th iterate and its error $x_k - x^*$, from $x_0 = 0$ in the runs |
| $r_k$ | $\mathbb{R}^{n}$ | the residual $b - Ax_k = -\nabla f(x_k)$ |
| $p_k$ | $\mathbb{R}^{n}$ | the search directions, $A$-conjugate: $p_i^{\mathsf T}Ap_j = 0$ for $i \ne j$ |
| $\alpha_k,\ \beta_k$ | $\mathbb{R}$ | the step length along $p_k$ and the weight of $p_k$ in $p_{k+1}$ |
| $\mathcal{K}_k$ | $\text{subspace of } \mathbb{R}^{n}$ | the Krylov space $\operatorname{span}\{r_0, Ar_0, \dots, A^{k-1}r_0\}$ |
| $P_k$ | $\mathbb{R}[\lambda]$ | a real polynomial of degree at most $k$ with $P_k(0) = 1$ |
| $m$ | $\{1, \dots, n\}$ | the number of distinct eigenvalues of $A$ whose eigenvectors $e_0$ has a component along |
| $\lambda_{\min},\ \lambda_{\max},\ \kappa$ | $(0, \infty),\ (0, \infty),\ [1, \infty)$ | the extreme eigenvalues of $A$ and $\kappa = \lambda_{\max} / \lambda_{\min}$ |
| $N$ | $\{8, 16, 32, 64\}$ | the number of cells, set by the menu; $h = 1/(N - 1)$ is the grid spacing |
| $T$ | $\mathbb{R}^{n \times n}$ | the Poisson matrix, tridiagonal with $2$ on the diagonal and $-1$ beside it, $n = N - 2$; SPD |
| $\tau$ | $(0, 1)$ | the stopping tolerance $\lVert r_k \rVert_2 / \lVert b \rVert_2 \le \tau$; the runs use $\tau = 10^{-9}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given an SPD matrix $A \in \mathbb{R}^{n \times n}$, right-hand side $b \in \mathbb{R}^{n}$, and start $x_0$, conjugate gradients updates iterates $x_k$, residuals $r_k = b - Ax_k$, and $A$-conjugate search directions $p_k$ using scalar weights $\alpha_k, \beta_k \in \mathbb{R}$. Each $x_k$ minimises $f$ over the affine Krylov space $x_0 + \mathcal{K}_k$, which links the error $e_k = x_k - x^*$ to degree-$k$ polynomials $P_k \in \mathbb{R}[\lambda]$ evaluated at $A$, and hence to both the active-eigenvalue count $m$ and the condition number $\kappa = \lambda_{\max} / \lambda_{\min}$. The test runs apply this on the $N$-cell Poisson matrix $T$ with $n = N - 2$ unknowns and $b = h^2 \mathbf 1$ until the relative residual falls to $\tau = 10^{-9}$; all quantities are dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$p_k$ and $A$-conjugacy</summary>

Two nonzero vectors $p_i, p_j \in \mathbb{R}^{n}$ are $A$-conjugate (or $A$-orthogonal) when $p_i^{\mathsf T} A p_j = 0$, meaning they are orthogonal in the inner product $\langle u, v \rangle_A = u^{\mathsf T}Av$ that induces $\lVert \cdot \rVert_A$. Do not confuse this with Euclidean orthogonality $p_i^{\mathsf T} p_j = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal{K}_k$ — Krylov subspace</summary>

$\mathcal{K}_k = \operatorname{span}\{r_0, Ar_0, \dots, A^{k-1}r_0\} \subseteq \mathbb{R}^{n}$ grows by at most one dimension per step as $k$ increases. Since every vector in $\mathcal{K}_k$ is a degree-$(k-1)$ polynomial in $A$ applied to $r_0$, minimising over $x_0 + \mathcal{K}_k$ restricts $e_k$ to the form $P_k(A)e_0$ with $P_k(0) = 1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$P_k \in \mathbb{R}[\lambda]$ and $m$ — polynomial space and active eigenvalues</summary>

$\mathbb{R}[\lambda]$ denotes the ring of real polynomials in one scalar variable $\lambda$; the constraint $P_k(0) = 1$ fixes the constant term so $P_k(A)e_0$ stays compatible with $x_k - x_0 \in \mathcal{K}_k$. The integer $m \in \{1, \dots, n\}$ counts only the distinct eigenvalues of $A$ whose eigenvectors have a nonzero projection in $e_0$, so $m$ can be strictly less than $n$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\alpha<em>k$ and $\beta</em>k$ — step length and direction weight</summary>

$\alpha_k$ scales how far $x_k$ moves along $p_k$ (exact line search along $p_k$), while $\beta_k$ blends the previous direction $p_k$ into the new residual $r_{k+1}$ to keep $p_{k+1}$ $A$-conjugate to earlier directions. Only $\alpha_k$ carries the reciprocal units of $A$ when $A$ is dimensional; $\beta_k$ is always dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>$N$, $n$, $h$, and $T$ — the 1D Poisson test grid</summary>

A grid of $N \in \{8, 16, 32, 64\}$ cells with two fixed boundary nodes leaves $n = N - 2$ interior unknowns spaced by $h = 1 / (N - 1)$. The matrix $T \in \mathbb{R}^{n \times n}$ has $2$ on its main diagonal and $-1$ on its first off-diagonals; it is symmetric positive definite and sparse.

</details>

</details>

</details>

Steepest descent forgets: a later step can undo progress along an earlier direction.
Choose instead directions that are **$A$-conjugate**, $p_i^{\mathsf T} A p_j = 0$ for
$i \ne j$. Then an exact line search along $p_k$ leaves the error's components along
earlier directions untouched, so after $k$ steps $x_k$ minimises $f$ over the whole
Krylov space $x_0 + \operatorname{span}\{r_0, Ar_0, \dots, A^{k-1}r_0\}$. Each new
direction needs only the last one,
$p_{k+1} = r_{k+1} + \beta_k p_k$ with $\beta_k = r_{k+1}^{\mathsf T}r_{k+1}/r_k^{\mathsf T}r_k$,
so the cost per step is one product with $A$, as for steepest descent.

Minimising over a Krylov space means the error is $e_k = P_k(A)e_0$ for the best
polynomial of degree $k$ with $P_k(0) = 1$. Two consequences:

- **Finite termination.** If $e_0$ involves $m$ distinct eigenvalues, a degree-$m$
  polynomial vanishes on all of them, so CG is exact after at most $m \le n$ steps.
- **The rate.** A Chebyshev polynomial on $[\lambda_{\min}, \lambda_{\max}]$ gives

$$
\frac{\|e_k\|_A}{\|e_0\|_A} \le 2\left(\frac{\sqrt\kappa - 1}{\sqrt\kappa + 1}\right)^{k}.
$$

The square root is the whole gain: $\kappa = 10^4$ costs steepest descent about
$5000$ steps per factor $e$ and CG about $50$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-7313293f74" data-nb-payload="{&quot;id&quot;:&quot;pred-7313293f74&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m04 §4&quot;}" markdown="1">

**Predict first.** CG on the book's Poisson kernel with 64 cells: 62 unknowns, $\kappa \approx 1600$, constant load. How many iterations to cut the residual by $10^9$?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-7313293f74" value="0"><span>62, one per unknown</span></label>
  <label class="nb-option"><input type="radio" name="pred-7313293f74" value="1"><span>about 430, from the square-root-of-kappa bound</span></label>
  <label class="nb-option"><input type="radio" name="pred-7313293f74" value="2"><span>31</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is the general guarantee in exact arithmetic. This load is symmetric about the midpoint, so it only touches half of the eigenvectors.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The bound $2\big((\sqrt\kappa-1)/(\sqrt\kappa+1)\big)^k$ holds for any right-hand side, so it is pessimistic for this one. Finite termination comes first.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

CG finishes in as many steps as there are distinct eigenvalues present in the starting residual. A constant load is symmetric, so only the 31 symmetric sine modes appear.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 31.** CG finishes in as many steps as there are distinct eigenvalues present in the starting residual. A constant load is symmetric, so only the 31 symmetric sine modes appear.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-7313293f74" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="relative residual against iteration k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">31.8</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">63.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">95.2</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">127</text><line x1="74" y1="236.2" x2="538" y2="236.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="240.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="190.6" x2="538" y2="190.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.6" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="144.9" x2="538" y2="144.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="148.9" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="99.2" x2="538" y2="99.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="103.2" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="53.6" x2="538" y2="53.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="57.6" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,53.6 77.7,45.1 81.3,45.3 85.0,45.5 88.6,45.7 92.3,45.8 95.9,46.0 99.6,46.2 103.2,46.4 106.9,46.7 110.5,46.9 114.2,47.1 117.8,47.4 121.5,47.6 125.1,47.9 128.8,48.2 132.5,48.5 136.1,48.8 139.8,49.2 143.4,49.6 147.1,50.0 150.7,50.4 154.4,50.9 158.0,51.5 161.7,52.1 165.3,52.8 169.0,53.7 172.6,54.7 176.3,55.9 180.0,57.6 183.6,60.4 187.3,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">conjugate gradients</text><polyline points="74.0,53.6 77.7,45.1 81.3,48.5 85.0,49.9 88.6,50.8 92.3,51.3 95.9,51.7 99.6,51.9 103.2,52.1 106.9,52.2 110.5,52.4 114.2,52.4 117.8,52.5 121.5,52.5 125.1,52.6 128.8,52.6 132.5,52.7 136.1,52.7 139.8,52.7 143.4,52.7 147.1,52.8 150.7,52.7 154.4,52.8 158.0,52.8 161.7,52.8 165.3,52.8 169.0,52.8 172.6,52.8 176.3,52.9 180.0,52.8 183.6,52.9 187.3,52.9 190.9,52.9 194.6,52.9 198.2,52.9 201.9,52.9 205.5,52.9 209.2,52.9 212.8,53.0 216.5,52.9 220.1,53.0 223.8,52.9 227.4,53.0 231.1,53.0 234.8,53.0 238.4,53.0 242.1,53.0 245.7,53.0 249.4,53.0 253.0,53.0 256.7,53.0 260.3,53.0 264.0,53.1 267.6,53.0 271.3,53.1 274.9,53.0 278.6,53.1 282.3,53.1 285.9,53.1 289.6,53.1 293.2,53.1 296.9,53.1 300.5,53.1 304.2,53.1 307.8,53.1 311.5,53.1 315.1,53.1 318.8,53.1 322.4,53.2 326.1,53.1 329.7,53.2 333.4,53.1 337.1,53.2 340.7,53.2 344.4,53.2 348.0,53.2 351.7,53.2 355.3,53.2 359.0,53.2 362.6,53.2 366.3,53.2 369.9,53.2 373.6,53.3 377.2,53.2 380.9,53.3 384.6,53.2 388.2,53.3 391.9,53.2 395.5,53.3 399.2,53.3 402.8,53.3 406.5,53.3 410.1,53.3 413.8,53.3 417.4,53.3 421.1,53.3 424.7,53.3 428.4,53.3 432.0,53.4 435.7,53.3 439.4,53.4 443.0,53.3 446.7,53.4 450.3,53.3 454.0,53.4 457.6,53.4 461.3,53.4 464.9,53.4 468.6,53.4 472.2,53.4 475.9,53.4 479.5,53.4 483.2,53.4 486.9,53.4 490.5,53.5 494.2,53.4 497.8,53.5 501.5,53.4 505.1,53.5 508.8,53.4 512.4,53.5 516.1,53.5 519.7,53.5 523.4,53.5 527.0,53.5 530.7,53.5 534.3,53.5 538.0,53.5" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="264" y1="16" x2="286" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="292" y="20" font-size="13" class="text-ink">steepest descent</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">iteration k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">relative residual</text></svg>
</div>

<!-- table:cards -->

| cells | unknowns | $\kappa$ | modes in $b$ | CG steps | $\sqrt\kappa$ bound | steepest descent steps |
|---|---|---|---|---|---|---|
| 64 | 62 | 1608 | 31 | **31** | 429 | 16776 |

CG stops when it has used one step per mode present in the load, here
half the unknowns, long before the bound bites. Steepest descent is
shown for four times as many steps and has barely started. Doubling the
cells roughly quadruples $\kappa$, so steepest descent's count grows
about fourfold and CG's bound about twofold: change the cells to compare.

</details>

</div>

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/cg.rs:139-157</summary>

One CG iteration in the browser kernel: one product with the Laplacian, two dot products ($p^{\mathsf T}Ap$ and $r^{\mathsf T}r$), two vector updates, and the new direction $p = r + \beta p$. It stops at a relative residual of $10^{-9}$.

```rust
        laplacian(&p_block[..cells], &mut ap_block[..cells], cells);
        let p_ap = dot(&p_block[..cells], &ap_block[..cells]);
        if !p_ap.is_finite() || p_ap <= 0.0 {
            return Status::Unstable;
        }
        let rs_old = dot(&r_block[..cells], &r_block[..cells]);
        let alpha = rs_old / p_ap;
        for index in 0..cells {
            u_block[index] += alpha * p_block[index];
            r_block[index] -= alpha * ap_block[index];
        }
        let rs_new = dot(&r_block[..cells], &r_block[..cells]);
        let beta = rs_new / rs_old;
        for index in 0..cells {
            p_block[index] = r_block[index] + beta * p_block[index];
        }
        let mut field = [0.0f64; CAP];
        field[..cells].copy_from_slice(&u_block[..cells]);
        (rs_new.sqrt(), rs_new.sqrt() < TOLERANCE * initial, field)
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When conjugate gradients breaks</summary>

- **Assumes:** $A$ symmetric positive definite, and enough precision that the directions stay conjugate
- **When it fails:** in floating point the directions lose conjugacy, so finite termination is lost and the $\sqrt\kappa$ rate is what you get; an indefinite or non-symmetric $A$ breaks it outright
- **Check:** the residual should fall at least as fast as the $\sqrt\kappa$ bound; a stall means lost conjugacy, a non-SPD matrix, or a preconditioner that is not SPD

</details>

## 5. Newton and Gauss–Newton

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a twice continuously differentiable $f: \mathbb{R}^{n} \to \mathbb{R}$ with a local minimiser $x^*$ at which $\nabla^2 f(x^*)$ is positive definite, and a start $x_0$, find $x^*$ by Newton steps $H_k s_k = -g_k$ and measure the order of convergence. Then, for $f = \tfrac12 \lVert r \rVert_2^2$ with a residual map $r: \mathbb{R}^{n} \to \mathbb{R}^{m}$, $m > n$, whose Jacobian has full column rank, find $x^*$ by Gauss–Newton steps $J_k^{\mathsf T}J_k\, s_k = -J_k^{\mathsf T}r(x_k)$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n,\ m$ | $\mathbb{N}$ | unknowns and residuals; the examples have $n = 2$ and $m = 9$ |
| $f$ | $\mathbb{R}^{n} \to \mathbb{R}$ | the objective, twice continuously differentiable; Newton's example is $e^{x+3y-0.1} + e^{x-3y-0.1} + e^{-x-0.1}$ from $(2, 0.5)$, and the warning uses Rosenbrock's $(1 - x)^2 + 100(y - x^2)^2$ from $(-1.2, 1)$ |
| $x_k,\ x^*$ | $\mathbb{R}^{n}$ | the $k$-th iterate and the minimiser |
| $g_k,\ H_k$ | $\mathbb{R}^{n},\ \mathbb{R}^{n \times n}$ | the gradient $\nabla f(x_k)$ and the Hessian $\nabla^2 f(x_k)$ |
| $s_k$ | $\mathbb{R}^{n}$ | the step, $x_{k+1} = x_k + s_k$ |
| $e_k$ | $\mathbb{R}^{n}$ | the error $x_k - x^*$, measured in the 2-norm |
| $p_k$ | $\mathbb{R}$ | the observed order $\log(\lVert e_k \rVert / \lVert e_{k-1} \rVert) / \log(\lVert e_{k-1} \rVert / \lVert e_{k-2} \rVert)$, for $k \ge 2$ |
| $C$ | $(0, \infty)$ | a constant, independent of $k$ |
| $r$ | $\mathbb{R}^{n} \to \mathbb{R}^{m}$ | the residuals $r_i(x) = \text{model}_i(x) - \text{data}_i$ |
| $J_k$ | $\mathbb{R}^{m \times n}$ | the Jacobian $\partial r / \partial x$ at $x_k$, full column rank |
| $c,\ \lambda$ | $\mathbb{R}$ | the fitted parameters of $y = c\,e^{\lambda t}$, so $x = (c, \lambda)$; start $(1, 0)$ |
| $t_i,\ y_i$ | $[0, 4],\ \mathbb{R}$ | the nine sample times, equally spaced, and the data $2e^{-0.5 t_i}$ plus the misfit |
| $s$ | $[0, 5]$ | the size of the fixed misfit pattern added to the data, set by the slider |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given a smooth objective $f : \mathbb{R}^{n} \to \mathbb{R}$ and a start $x_0 \in \mathbb{R}^{n}$, Newton's method evaluates the gradient $g_k = \nabla f(x_k)$ and Hessian $H_k = \nabla^2 f(x_k)$, solves $H_k s_k = -g_k$ for the step $s_k \in \mathbb{R}^{n}$, and tracks the error $e_k = x_k - x^*$ and its observed order $p_k$. When $f(x) = \tfrac12 \lVert r(x) \rVert_2^2$ comes from a nonlinear residual map $r : \mathbb{R}^{n} \to \mathbb{R}^{m}$ ($m > n$) with Jacobian $J_k \in \mathbb{R}^{m \times n}$, Gauss–Newton replaces $H_k$ with $J_k^{\mathsf T}J_k$ and solves $J_k^{\mathsf T}J_k\,s_k = -J_k^{\mathsf T}r(x_k)$ at each step. In the exponential-fit example, the parameters $x = (c, \lambda)$ are fitted to nine samples $(t_i, y_i)$ with misfit amplitude $s$ controlled by the slider; all quantities are dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$s_k$ vs $s$ — Newton step against misfit scale</summary>

$s_k \in \mathbb{R}^{n}$ is the vector update $x_{k+1} - x_k$ computed at iteration $k$. The unsubscripted scalar $s \in [0, 5]$ is an unrelated parameter set by the Gauss–Newton slider to scale the fixed misfit pattern added to the data $y_i$.

</details>

<details class="nb-fold" markdown="1">
<summary>$p_k$ — observed convergence order</summary>

Defined for $k \ge 2$ as $\log(\lVert e_k \rVert / \lVert e_{k-1} \rVert) / \log(\lVert e_{k-1} \rVert / \lVert e_{k-2} \rVert)$, estimating the exponent $p$ in $\lVert e_{k+1} \rVert \approx C \lVert e_k \rVert^p$ directly from three consecutive errors. Do not confuse this scalar $p_k$ with the search-direction vector $p_k$ of §4.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$ and $J_k$ — residual map and its Jacobian</summary>

$r : \mathbb{R}^{n} \to \mathbb{R}^{m}$ maps the $n$ model parameters to the $m$ discrepancies $r_i(x) = \text{model}_i(x) - \text{data}_i$, and $J_k \in \mathbb{R}^{m \times n}$ has entries $(J_k)_{ij} = \partial r_i / \partial x_j$ evaluated at $x_k$. Requiring $J_k$ to have full column rank ($m > n$) makes $J_k^{\mathsf T}J_k \in \mathbb{R}^{n \times n}$ symmetric positive definite.

</details>

<details class="nb-fold" markdown="1">
<summary>$H<em>k$ vs $J</em>k^{\mathsf T}J_k$ — exact Hessian against Gauss–Newton approximation</summary>

For $f = \tfrac12 \lVert r \rVert_2^2$, the exact Hessian is $H_k = J_k^{\mathsf T}J_k + \sum_{i=1}^{m} r_i(x_k)\nabla^2 r_i(x_k)$. Gauss–Newton keeps only the first-derivative term $J_k^{\mathsf T}J_k$, avoiding the $m$ second-derivative matrices $\nabla^2 r_i$ while matching $H_k$ whenever $r(x^*) = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$c$, $\lambda$, and $(t<em>i, y</em>i)$ — the exponential-fit data</summary>

Here $x = (c, \lambda) \in \mathbb{R}^{2}$ parameterises the curve $y(t) = c\,e^{\lambda t}$, so $\lambda$ is a decay rate (not an eigenvalue of a Hessian as in §§1–4). The nine sample times $t_i \in [0, 4]$ and noisy measurements $y_i$ are fixed data; changing $s$ changes the target $y_i$ and therefore shifts the best-fit minimiser $x^*$.

</details>

</details>

</details>

Descent methods use the slope only. Newton also uses the curvature: minimise the
quadratic model $f(x_k) + g_k^{\mathsf T} s + \tfrac12 s^{\mathsf T} H_k s$, whose
minimiser solves

$$
H_k\, s_k = -\nabla f(x_k), \qquad x_{k+1} = x_k + s_k .
$$

On the quadratic of §1, $H = A$ and $s_0 = -A^{-1}(Ax_0 - b)$, so
$x_1 = A^{-1}b$ in one step: the Newton step **is** the linear solve, and its cost is
the solve. On a general smooth $f$ the model is exact to second order, and near a
minimum with $H$ positive definite the error obeys $\|e_{k+1}\| \le C\|e_k\|^2$.

Measure it as in M01. Below, Newton on the convex function
$f(x, y) = e^{x+3y-0.1} + e^{x-3y-0.1} + e^{-x-0.1}$, minimum at
$(-\tfrac12\ln 2, 0)$, from $(2, 0.5)$. The observed order is
$p_k = \log(\|e_k\|/\|e_{k-1}\|) / \log(\|e_{k-1}\|/\|e_{k-2}\|)$.

<!-- table:cards -->

| $k$ | error $\|x_k - x^*\|$ | observed order |
|---|---|---|
| 0 | 2.40e+00 | — |
| 1 | 1.47e+00 | — |
| 2 | 7.59e-01 | 1.36 |
| 3 | 3.91e-01 | 1.00 |
| 4 | 1.26e-01 | 1.72 |
| 5 | 1.32e-02 | 1.98 |
| 6 | 1.47e-04 | 2.00 |
| 7 | 1.79e-08 | 2.01 |

The first rows are pre-asymptotic, far enough away that the model is poor. Then the order settles at 2: each step doubles the number of correct digits, until the error meets the floor of double precision.

> **Watch out.** Taking the full Newton step far from the minimum, as if it always went downhill.
>
> On Rosenbrock's function from $(-1.2, 1)$ the pure Newton steps take $f$ from 24.2 to 4.73 and then up to 1412. The model is only trusted near its centre; far away it predicts a minimum that is not there, and where $H$ is not positive definite the step heads for a saddle or a maximum.
>
> **Check:** accept a Newton step only if $f$ falls enough (a backtracking line search), or limit its length (a trust region). Close to the minimum the full step is accepted and the quadratic rate returns.

**Gauss–Newton.** A fit is a minimum of $f(x) = \tfrac12\|r(x)\|^2$, with
residuals $r_i = \text{model}_i(x) - \text{data}_i$ and Jacobian $J = \partial r/\partial x$.
Differentiating twice,

$$
\nabla f = J^{\mathsf T} r, \qquad
\nabla^2 f = J^{\mathsf T} J + \textstyle\sum_i r_i \nabla^2 r_i .
$$

Gauss–Newton drops the second term, which needs second derivatives and is small
when the residuals are, and solves $J^{\mathsf T}J\,s = -J^{\mathsf T}r$. Those are
the normal equations of the linear least-squares problem
$\min_s \|Js + r\|$, and $\kappa(J^{\mathsf T}J) = \kappa(J)^2$ (M03), so a careful
code solves that problem by QR on $J$ instead of forming $J^{\mathsf T}J$. With a
zero residual at the fit the dropped term vanishes there and the rate is Newton's;
with a misfit it is linear. Fitting a tyre model to rig data, a system the book's
optimisation page lists, is this problem.

Below: fit $y = c\,e^{\lambda t}$ to nine points from $c = 2$, $\lambda = -0.5$,
plus a fixed misfit pattern you can scale, starting at $c = 1$, $\lambda = 0$.

<!-- table:cards -->

| $k$ | error to the fit | ratio $\lVert e_k \rVert / \lVert e_{k-1} \rVert$ |
|---|---|---|
| 0 | 1.13e+00 | — |
| 1 | 2.93e-01 | 2.6e-01 |
| 2 | 6.75e-03 | 2.3e-02 |
| 3 | 1.49e-05 | 2.2e-03 |
| 4 | 2.88e-08 | 1.9e-03 |
| 5 | 1.98e-10 | 6.9e-03 |
| 6 | 1.36e-12 | 6.9e-03 |
| 7 | 9.24e-15 | — |
| 8 | 0.00e+00 | — |

Fit $c = 2.0144$, $\lambda = -0.5045$, with residual
$\tfrac12\|r\|^2$ = 1.30e-02; $\kappa(J) = 3.19$ and
$\kappa(J^{\mathsf T}J) = 10.16$. At zero misfit the
ratio itself collapses towards zero: quadratic. With a misfit it levels off at a
constant, which is linear convergence, and the constant grows with the misfit.

<details class="nb-breaks" markdown="1">
<summary>When Newton and Gauss–Newton breaks</summary>

- **Assumes:** a start close enough that the quadratic model is good, and a Hessian (or $J^{\mathsf T}J$) that is positive definite there
- **When it fails:** far from the minimum the pure Newton step can raise $f$ or head for a saddle; Gauss–Newton slows to linear when the residual at the fit is large
- **Check:** check $f$ falls at every step (else damp it with a line search), and measure the observed order: 2 for Newton, less for Gauss–Newton on a misfit

</details>

## 6. Constraints: the KKT system and the compliant spring

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given an SPD $K \in \mathbb{R}^{n \times n}$, $f \in \mathbb{R}^{n}$, a constraint matrix $B \in \mathbb{R}^{m \times n}$ of full row rank ($m < n$) and $g \in \mathbb{R}^{m}$, find $u \in \mathbb{R}^{n}$ minimising $\tfrac12 u^{\mathsf T}Ku - f^{\mathsf T}u$ subject to $Bu = g$, with its multipliers $p \in \mathbb{R}^{m}$. Then, for each stiffness $k > 0$, find the unconstrained minimiser $u_k$ of $E_k$, and how the distance $d(k)$ behaves in doubles as $k$ grows.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n,\ m$ | $\mathbb{N}$ | unknowns and constraints; the example has $n = 2$, $m = 1$ |
| $u$ | $\mathbb{R}^{n}$ | the displacements; the example is dimensionless, so no quantity in this section carries units |
| $K$ | $\mathbb{R}^{n \times n}$ | the stiffness matrix, SPD; the example is $\mathrm{diag}(2, 3)$ |
| $f$ | $\mathbb{R}^{n}$ | the applied loads; the example is $(1, 1)$ |
| $B,\ g$ | $\mathbb{R}^{m \times n},\ \mathbb{R}^{m}$ | the rule $Bu = g$; full row rank; the example is $B = (1\ \ 1)$, $g = 0.84$ |
| $p$ | $\mathbb{R}^{m}$ | the Lagrange multipliers; $B^{\mathsf T}p$ is the reaction force |
| $\mathcal L$ | $\mathbb{R}^{n} \times \mathbb{R}^{m} \to \mathbb{R}$ | the Lagrangian $\tfrac12 u^{\mathsf T}Ku - f^{\mathsf T}u + p^{\mathsf T}(Bu - g)$ |
| $k$ | $(0, \infty)$ | the bush stiffness; the slider sets $\log_{10} k \in [0, 16]$ |
| $E_k$ | $\mathbb{R}^{n} \to \mathbb{R}$ | the penalised energy $\tfrac12 u^{\mathsf T}Ku - f^{\mathsf T}u + \tfrac{k}{2}\lVert Bu - g \rVert_2^2$ |
| $u_k,\ p_k$ | $\mathbb{R}^{n},\ \mathbb{R}^{m}$ | the minimiser of $E_k$ and the bush force $k(Bu_k - g)$ |
| $d(k)$ | $[0, \infty)$ | the distance $\lVert u_k - u \rVert_2$ from the rigid answer, computed in doubles |
| $\kappa(\cdot)$ | $[1, \infty)$ | the 2-norm condition number of an SPD matrix |
| $\epsilon$ | $\mathbb{R}_{>0}$ | machine epsilon for doubles, $2^{-52}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given an SPD stiffness matrix $K \in \mathbb{R}^{n \times n}$, loads $f \in \mathbb{R}^{n}$, and linear constraint $Bu = g$ ($B \in \mathbb{R}^{m \times n}$ of full row rank, $g \in \mathbb{R}^{m}$), introducing multipliers $p \in \mathbb{R}^{m}$ builds the Lagrangian $\mathcal L(u, p)$ whose stationary conditions give the rigid displacement $u \in \mathbb{R}^{n}$ and reaction $p$. Replacing the hard constraint with a penalty term weighted by stiffness $k > 0$ forms the unconstrained energy $E_k : \mathbb{R}^{n} \to \mathbb{R}$, yielding a compliant displacement $u_k \in \mathbb{R}^{n}$ and bush force $p_k = k(Bu_k - g) \in \mathbb{R}^{m}$. Comparing $u_k$ with $u$ in double precision ($\epsilon$) gives the distance $d(k) = \lVert u_k - u \rVert_2$, alongside the condition number $\kappa(\cdot)$ of the penalised Hessian; the example is dimensionless.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$B$ and $g$ — full-row-rank linear constraints</summary>

$B \in \mathbb{R}^{m \times n}$ has fewer rows than columns ($m < n$) and full row rank $m$, meaning the $m$ scalar constraints in $Bu = g$ are linearly independent and leave $n - m$ free degrees of freedom. If rows of $B$ were dependent, the constraint would be either redundant or inconsistent.

</details>

<details class="nb-fold" markdown="1">
<summary>$p$ and $B^{\mathsf T}p$ — Lagrange multipliers and reaction force</summary>

$p \in \mathbb{R}^{m}$ has one entry per constraint row, while $B^{\mathsf T}p \in \mathbb{R}^{n}$ maps those multipliers back into the load space of $f$ as the generalised reaction force enforcing $Bu = g$. Do not confuse this multiplier $p$ with the convergence order $p_k$ of §5 or the search direction $p_k$ of §4.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathcal L(u, p)$ — the Lagrangian and its saddle point</summary>

$\mathcal L$ takes both the primal unknown $u \in \mathbb{R}^{n}$ and the dual unknown $p \in \mathbb{R}^{m}$, so its stationary point is found by setting both $\nabla_u \mathcal L = 0$ and $\nabla_p \mathcal L = 0$. Because $p$ enters linearly, $\mathcal L$ is unbounded below in $p$ and its stationary point is a saddle point rather than a minimum.

</details>

<details class="nb-fold" markdown="1">
<summary>$k$, $E<em>k$, and $(u</em>k, p_k)$ — the compliant penalty model</summary>

Here $k > 0$ is a continuous real stiffness parameter (not an iteration index as in §§2–5), and $E_k(u)$ adds the quadratic penalty $\tfrac{k}{2}\lVert Bu - g \rVert_2^2$ to the unconstrained energy. Its minimiser $u_k$ satisfies $Bu_k \ne g$ in general, and $p_k = k(Bu_k - g)$ is the resulting spring force that plays the role of $p$.

</details>

<details class="nb-fold" markdown="1">
<summary>$d(k)$ and $\kappa(\cdot)$ — rigid-limit error and conditioning</summary>

$d(k) = \lVert u_k - u \rVert_2$ measures the Euclidean distance between the double-precision compliant solution $u_k$ and the rigid KKT solution $u$ as $k$ sweeps from $10^0$ to $10^{16}$. Note that $\kappa(\cdot)$ is evaluated on the SPD Hessian of $E_k$, not on the indefinite KKT matrix.

</details>

</details>

</details>

Minimise $\tfrac12 u^{\mathsf T}Ku - f^{\mathsf T}u$ subject to $Bu = g$. Add a
multiplier $p$ per constraint and make the Lagrangian
$\mathcal L = \tfrac12 u^{\mathsf T}Ku - f^{\mathsf T}u + p^{\mathsf T}(Bu - g)$
stationary in both:

$$
\begin{pmatrix} K & B^{\mathsf T} \\ B & 0 \end{pmatrix}
\begin{pmatrix} u \\ p \end{pmatrix}
= \begin{pmatrix} f \\ g \end{pmatrix} .
$$

This is the **KKT system**, and $B^{\mathsf T}p$ is the force the rule exerts:
$p$ is the reaction. The book's example, $K = \mathrm{diag}(2, 3)$,
$f = (1, 1)$, $B = (1\ \ 1)$, $g = 0.84$, gives $u = (0.504, 0.336)$
and $p = -0.008$. The matrix is symmetric but its eigenvalues are
-0.651, 2.274, 3.377: **indefinite**. The solution is a saddle
point of $\mathcal L$, not a minimum, so CG does not apply; MINRES, a
Schur-complement method or a direct factorisation with pivoting does.

**The compliant version.** Replace the rigid rule by a stiff bush of stiffness $k$:
$E_k(u) = \tfrac12 u^{\mathsf T}Ku - f^{\mathsf T}u + \tfrac{k}{2}\|Bu - g\|^2$.
Its minimum solves the SPD system $(K + kB^{\mathsf T}B)u = f + kB^{\mathsf T}g$,
and the bush force $p_k = k(Bu_k - g)$ is the multiplier. Writing
$Bu_k - p_k/k = g$ gives the regularised KKT system with $-1/k$ in the corner:
rigid is compliance zero. This is the S track's bushed suspension, and its
stiffness ladder is the test below.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-2f23d12f8e" data-nb-payload="{&quot;id&quot;:&quot;pred-2f23d12f8e&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m04 §6&quot;}" markdown="1">

**Predict first.** Replace the rigid rule by a bush of stiffness $k$ and raise $k$ from $10^4$ to $10^{14}$. The distance from the rigid answer

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-2f23d12f8e" value="0"><span>keeps falling like 1/k</span></label>
  <label class="nb-option"><input type="radio" name="pred-2f23d12f8e" value="1"><span>falls like 1/k, then levels off at machine epsilon</span></label>
  <label class="nb-option"><input type="radio" name="pred-2f23d12f8e" value="2"><span>falls like 1/k, then grows again</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

In exact arithmetic it would. In doubles the Hessian $K + kB^{\mathsf T}B$ has condition number about $k$, and its rounding error grows with it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A floor would need the rounding to stay fixed. It grows with $\kappa$, which grows with $k$, so the curve turns up rather than flattening.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Model error about $C/k$ plus rounding about $\epsilon\,\kappa \propto \epsilon k$. The sum is M01's V: a best stiffness, and worse on both sides of it.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: falls like 1/k, then grows again.** Model error about $C/k$ plus rounding about $\epsilon\,\kappa \propto \epsilon k$. The sum is M01's V: a best stiffness, and worse on both sides of it.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-2f23d12f8e" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="distance from the rigid answer against bush stiffness k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁰</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁴</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁸</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10¹²</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10¹⁶</text><line x1="74" y1="228.4" x2="538" y2="228.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="232.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="189.5" x2="538" y2="189.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="193.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="150.5" x2="538" y2="150.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="154.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="111.5" x2="538" y2="111.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="115.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="72.6" x2="538" y2="72.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="76.6" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,83.9 81.2,86.5 88.5,89.7 95.8,93.5 103.0,97.7 110.2,102.1 117.5,106.8 124.8,111.5 132.0,116.3 139.2,121.1 146.5,126.0 153.8,130.8 161.0,135.7 168.2,140.6 175.5,145.4 182.8,150.3 190.0,155.2 197.2,160.0 204.5,164.9 211.8,169.8 219.0,174.6 226.2,179.5 233.5,184.4 240.8,189.3 248.0,194.1 255.2,199.0 262.5,203.9 269.8,208.7 277.0,213.0 284.2,218.1 291.5,221.6 298.8,224.3 306.0,217.0 313.2,230.9 320.5,213.2 327.8,204.5 335.0,186.9 342.2,187.3 349.5,215.7 356.8,174.5 364.0,163.1 371.2,179.1 378.5,162.2 385.8,162.1 393.0,148.8 400.2,145.0 407.5,137.9 414.8,136.2 422.0,130.6 429.2,130.0 436.5,116.7 443.8,113.5 451.0,108.2 458.2,130.0 465.5,106.4 472.8,104.6 480.0,100.2 487.2,82.0 494.5,102.8 501.8,74.2 509.0,69.9 516.2,68.5 523.5,57.7 530.8,63.2 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">bush stiffness k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">distance from the rigid answer</text></svg>
</div>

<!-- table:cards -->

| $k$ | $u_k$ | bush force $p_k$ | rigid $p$ | $\kappa(K + kB^{\mathsf T}B)$ |
|---|---|---|---|---|
| $10^{4}$ | (0.504000, 0.336000) | -0.007999 | -0.008000 | 8.0e+03 |

The distance falls tenfold per decade of $k$ and is smallest near
$k = 10^{8.25}$; above that the conditioning, about $k$,
costs more than the bush's softness. The force $p_k$ loses its digits first,
because it is $k$ times a tiny violation $Bu_k - g$: the multiplier page's
"right displacements, wrong forces". A ladder of stiffnesses that keeps
falling is the evidence; one very stiff run is not.

<details class="nb-breaks" markdown="1">
<summary>When the KKT system and its compliant version breaks</summary>

- **Assumes:** the constraint rows $B$ are independent, and for the compliant form a stiffness far above the structure's
- **When it fails:** redundant rows make the KKT matrix singular; a bush that is too soft gives the wrong answer, and one that is too stiff gives a Hessian too ill-conditioned to solve
- **Check:** run a ladder of stiffnesses and require the distance to the rigid answer to fall steadily; a turn upwards is the round-off floor

</details>

</details>

</div>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.8823529411764706,&quot;tolerance&quot;:0.002}" markdown="1">

**Practice A (steps partly filled).** A quadratic's Hessian has eigenvalues $0.5$ and $8$. Then $\kappa = 8 / 0.5 = \;?$, and steepest descent at the best fixed step contracts the error by $(\kappa - 1)/(\kappa + 1)$ per step. Enter that factor.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\kappa = 16$, so the factor is $15/17 \approx 0.882$, reached at $t^* = 2/(0.5 + 8) \approx 0.235$.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:145.0,&quot;tolerance&quot;:1.0}" markdown="1">

**Practice B (with a hint).** An SPD system has $\kappa = 400$. Using the CG bound $2\big((\sqrt\kappa - 1)/(\sqrt\kappa + 1)\big)^k \le 10^{-6}$, enter the smallest whole number of iterations $k$ that guarantees a $10^{-6}$ reduction in the $A$-norm.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\ln(2 \times 10^6) \approx 14.51$ and $\ln(21/19) \approx 0.1001$, so $k \ge 144.97$: **145** iterations. Steepest descent's factor $399/401$ would need about 2760.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

$\sqrt{400} = 20$, so the factor is $19/21$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

Take logs: $k \ge \ln(2 \times 10^{6}) / \ln(21/19)$, then round up.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-0.20000000000000004,&quot;tolerance&quot;:0.002}" markdown="1">

**Practice C (on your own).** With $K = \mathrm{diag}(2, 3)$, $f = (1, 1)$ and the rule $u_1 + u_2 = 1$, solve the KKT system and enter the multiplier $p$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

From the first two rows $u_1 = (1 - p)/2$ and $u_2 = (1 - p)/3$. The rule gives $(1 - p)(1/2 + 1/3) = 1$, so $1 - p = 6/5$ and $p = -0.2$, with $u = (0.6, 0.4)$. That is the Schur complement $S = BK^{-1}B^{\mathsf T} = 5/6$ at work.

</details>

</div>

**Mixed practice.** Which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §4&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m01 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m04 §5&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A sparse SPD system with $10^6$ unknowns and $\kappa \approx 10^4$. Which method, and why?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q0" value="0"><span>Newton&#x27;s method, because it converges quadratically</span></label>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q0" value="1"><span>Conjugate gradients, preconditioned: about the square root of kappa steps</span></label>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q0" value="2"><span>Gradient descent at the best fixed step</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

On a quadratic Newton's step is the solve itself, so it only renames the problem: you still need a solver for $Ax = b$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

One sparse product per step and $\sqrt{\kappa} = 100$ sets the scale; a preconditioner shrinks the effective $\kappa$ further.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Its count grows like $\kappa$: about $5000$ steps per factor $e$, a hundred times CG's.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** An unknown solver's error goes $10^{-2}, 10^{-4}, 10^{-8}$ over three steps. Which is it most likely?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q1" value="0"><span>Gradient descent on a well-conditioned problem</span></label>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q1" value="1"><span>Conjugate gradients at its bound</span></label>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q1" value="2"><span>Newton&#x27;s method near the minimum</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

A linear method multiplies by a fixed factor: $10^{-2}, 10^{-4}, 10^{-6}$. Here the exponent doubles.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The CG bound is a fixed factor per step too, so it is linear in the M01 sense.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

M01's observed order: $\log(10^{-8}/10^{-4})/\log(10^{-4}/10^{-2}) = 2$, the signature of Newton.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A Gauss–Newton fit has $\kappa(J) = 10^5$. How should each step's linear least-squares problem be solved?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q2" value="0"><span>By QR on J, because the normal equations square the condition number</span></label>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q2" value="1"><span>By Cholesky on the normal equations, because J-transpose-J is SPD</span></label>
  <label class="nb-option"><input type="radio" name="quiz-44258856e4-q2" value="2"><span>By gradient descent on the sum of squares</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\kappa(J^{\mathsf T}J) = 10^{10}$ would leave about six digits in doubles; QR works with $\kappa(J)$ and keeps about eleven (M03).

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It is SPD, but forming it squares $\kappa$ to $10^{10}$ and throws away digits before the solve starts.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Its step count grows like $\kappa(J^{\mathsf T}J) = 10^{10}$; it would never finish.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Conjugate gradients, preconditioned: about the square root of kappa steps.** One sparse product per step and $\sqrt{\kappa} = 100$ sets the scale; a preconditioner shrinks the effective $\kappa$ further.

**2. Newton's method near the minimum.** M01's observed order: $\log(10^{-8}/10^{-4})/\log(10^{-4}/10^{-2}) = 2$, the signature of Newton.

**3. By QR on J, because the normal equations square the condition number.** $\kappa(J^{\mathsf T}J) = 10^{10}$ would leave about six digits in doubles; QR works with $\kappa(J)$ and keeps about eleven (M03).

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m04 §1&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §2&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m04 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m04 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m04 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m04 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m04 §6&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m04 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** $A$ is symmetric positive definite. Where is the minimum of $f(x) = \tfrac12 x^{\mathsf T} A x - b^{\mathsf T} x$?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q0" value="0"><span>Where Ax = b, because the gradient is Ax - b</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q0" value="1"><span>Where Ax = 0, the null space of A</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q0" value="2"><span>Wherever the residual b - Ax is smallest in size, which may not be zero</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\nabla f = Ax - b$ vanishes only at $x^* = A^{-1}b$, and the Hessian $A$ is positive definite, so that stationary point is the unique minimum.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That forgets the linear term. $A$ positive definite has no null space beyond 0, and the $-b^{\mathsf T}x$ term moves the bottom to $A^{-1}b$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is least squares for a non-square system. For a square SPD $A$ the residual reaches exactly zero at the minimum.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Gradient descent with a fixed step $t$ on a quadratic whose Hessian has eigenvalues 2 and 50. Which steps converge?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q1" value="0"><span>0 &lt; t &lt; 0.02, one over the largest eigenvalue</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q1" value="1"><span>0 &lt; t &lt; 0.04, two over the largest eigenvalue</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q1" value="2"><span>0 &lt; t &lt; 1, two over the smallest eigenvalue</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c1" value="Certain"><span>Certain</span></label></div>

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

**3.** The condition number $\kappa$ of $A$ grows a hundredfold. Roughly how do the iteration counts of steepest descent and of conjugate gradients change?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q2" value="0"><span>Both grow a hundredfold</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q2" value="1"><span>Neither changes: a line search adapts the step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q2" value="2"><span>Steepest descent a hundredfold, conjugate gradients tenfold</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

True of steepest descent, whose factor $(\kappa-1)/(\kappa+1)$ makes the count grow like $\kappa$. CG's factor uses $\sqrt\kappa$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A line search fixes the length, not the direction. On a narrow valley the direction is the slow part, and it still zig-zags.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Steepest descent needs about $\tfrac{\kappa}{2}\ln(1/\varepsilon)$ steps; CG's bound $(\sqrt\kappa-1)/(\sqrt\kappa+1)$ gives about $\tfrac{\sqrt\kappa}{2}\ln(2/\varepsilon)$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** Steepest descent with an exact line search zig-zags across a narrow valley. Why?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q3" value="0"><span>Rounding error deflects each step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q3" value="1"><span>Each new gradient is orthogonal to the last step, so the path turns a right angle every time</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q3" value="2"><span>The step is too large and overshoots the valley floor</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

It zig-zags in exact arithmetic too. The geometry does it, not the floating point.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

At the exact minimum along $g_k$ the slope along $g_k$ is zero, so $g_{k+1}^{\mathsf T} g_k = 0$. In an elongated bowl that means short, perpendicular hops.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The exact step is the best one along the line, so it cannot overshoot along it. The trouble is the direction, which points across the valley rather than along it.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** $A$ is $1000 \times 1000$, SPD, with only four distinct eigenvalues. In exact arithmetic conjugate gradients finishes in

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q4" value="0"><span>at most 1000 iterations, one per unknown</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q4" value="1"><span>at most 4 iterations</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q4" value="2"><span>about the square root of kappa iterations</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c4" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** Newton's method $x_{k+1} = x_k - H^{-1}\nabla f(x_k)$ on $f(x) = \tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$, from any start:

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q5" value="0"><span>lands on the minimum in one step</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q5" value="1"><span>converges quadratically, in a handful of steps</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q5" value="2"><span>needs a line search, or it may diverge</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$H = A$ and $\nabla f = Ax_0 - b$, so $x_1 = x_0 - A^{-1}(Ax_0 - b) = A^{-1}b$. The Newton step on a quadratic is the linear solve.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Quadratic convergence is what Newton does on a general smooth $f$ near the minimum. On a quadratic it is better than that.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

On a quadratic the Newton model is the function itself, so the full step is exact. The line search is for a non-quadratic $f$ far from the minimum.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** For $f = \tfrac12\|r(x)\|^2$ the Hessian is $J^{\mathsf T}J + \sum_i r_i \nabla^2 r_i$. What does Gauss–Newton drop, and when does that cost speed?

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q6" value="0"><span>The residual-weighted second derivatives; it costs speed when the residuals at the fit stay large</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q6" value="1"><span>The J-transpose-J term; it costs speed when J is ill-conditioned</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q6" value="2"><span>The off-diagonal terms; it costs speed when parameters are correlated</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

With zero residual at the answer the dropped term vanishes there and Gauss–Newton is as fast as Newton. A misfit leaves it linear, with a factor that grows with the misfit.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$J^{\mathsf T}J$ is the part kept: it needs only first derivatives. Ill-conditioning hurts the solve, not the model.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Nothing is diagonalised. Gauss–Newton keeps the full $J^{\mathsf T}J$ and drops the second derivatives of the residuals.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="7" markdown="1">

**8.** Why can conjugate gradients not be applied straight to the KKT matrix $\begin{pmatrix}K & B^{\mathsf T}\\ B & 0\end{pmatrix}$?

<fieldset class="nb-options">
<legend class="sr-only">Question 8</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q7" value="0"><span>It is singular because of the zero block</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q7" value="1"><span>It is not symmetric</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q7" value="2"><span>It is indefinite: it has negative as well as positive eigenvalues</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c7" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c7" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c7" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="8" markdown="1">

**9.** A rigid constraint is replaced by a bush of stiffness $k$. As $k$ rises, the distance from the rigid answer

<fieldset class="nb-options">
<legend class="sr-only">Question 9</legend>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q8" value="0"><span>falls like 1/k for ever, so a huge k is the best approximation</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q8" value="1"><span>is zero once k exceeds the other stiffnesses</span></label>
  <label class="nb-option"><input type="radio" name="quiz-9720d67796-q8" value="2"><span>falls like 1/k, then grows again once the conditioning costs more than the model error</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c8" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c8" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-9720d67796-c8" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

In exact arithmetic, yes. In doubles the Hessian $K + kB^{\mathsf T}B$ has condition number growing like $k$, and its rounding error eventually wins.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A finite $k$ always leaves a deflection $p/k$ at the constraint; only the limit is rigid.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Model error about $C/k$ plus rounding about $\epsilon\kappa \propto \epsilon k$: the same V as a finite difference's round-off floor.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Where Ax = b, because the gradient is Ax - b.** $\nabla f = Ax - b$ vanishes only at $x^* = A^{-1}b$, and the Hessian $A$ is positive definite, so that stationary point is the unique minimum.

**2. 0 < t < 0.04, two over the largest eigenvalue.** Each mode is multiplied by $1 - t\lambda_i$; all shrink only if $|1 - t\lambda_i| < 1$ for every $i$, so $t < 2/50$.

**3. Steepest descent a hundredfold, conjugate gradients tenfold.** Steepest descent needs about $\tfrac{\kappa}{2}\ln(1/\varepsilon)$ steps; CG's bound $(\sqrt\kappa-1)/(\sqrt\kappa+1)$ gives about $\tfrac{\sqrt\kappa}{2}\ln(2/\varepsilon)$.

**4. Each new gradient is orthogonal to the last step, so the path turns a right angle every time.** At the exact minimum along $g_k$ the slope along $g_k$ is zero, so $g_{k+1}^{\mathsf T} g_k = 0$. In an elongated bowl that means short, perpendicular hops.

**5. at most 4 iterations.** A degree-4 polynomial with $P(0) = 1$ can vanish at all four eigenvalues, so the error is zero after four steps, whatever $n$ is.

**6. lands on the minimum in one step.** $H = A$ and $\nabla f = Ax_0 - b$, so $x_1 = x_0 - A^{-1}(Ax_0 - b) = A^{-1}b$. The Newton step on a quadratic is the linear solve.

**7. The residual-weighted second derivatives; it costs speed when the residuals at the fit stay large.** With zero residual at the answer the dropped term vanishes there and Gauss–Newton is as fast as Newton. A misfit leaves it linear, with a factor that grows with the misfit.

**8. It is indefinite: it has negative as well as positive eigenvalues.** CG minimises $\tfrac12 z^{\mathsf T}Mz - c^{\mathsf T}z$, which has no minimum when $M$ has a negative eigenvalue. The solution is a saddle point; use MINRES, a block preconditioner or a direct solve.

**9. falls like 1/k, then grows again once the conditioning costs more than the model error.** Model error about $C/k$ plus rounding about $\epsilon\kappa \propto \epsilon k$: the same V as a finite difference's round-off floor.

</details>

</div>

> **Keep these:**
>
> 1. Minimising $\tfrac12 x^{\mathsf T}Ax - b^{\mathsf T}x$ with $A$ SPD is solving $Ax = b$; the gap to the minimum is $\tfrac12\|e\|_A^2$.
> 2. A fixed step needs $0 < t < 2/\lambda_{\max}$; the best one contracts by $(\kappa - 1)/(\kappa + 1)$, so the step count grows like $\kappa$.
> 3. A line search fixes the length, not the direction: steepest descent still zig-zags at the same rate.
> 4. CG makes each direction $A$-conjugate: exact after as many steps as there are eigenvalues in play, and about $\sqrt\kappa$ steps per factor otherwise.
> 5. Newton adds the curvature and converges with order 2; Gauss–Newton drops the residual term and is as fast only when the fit is exact.
> 6. A constraint adds a multiplier and an indefinite KKT matrix; a stiff spring approximates it with error $\sim 1/k$ until conditioning $\sim k$ wins.

## Your connection

Pick one minimisation you have run or relied on (a fit, a training run, a solver's equilibrium). What was its condition number likely to be, and what told you it had converged?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $\kappa = 16$, factor $15/17 \approx 0.882$.

**Practice B.** $k = 145$.

**Practice C.** $p = -0.2$, $u = (0.6, 0.4)$.

**Mixed practice.** preconditioned CG; Newton (order 2); QR on $J$.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 A minimum is a linear solve**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): first- and second-order optimality conditions for unconstrained problems (ch. 2).

**§2 The step window**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): line search methods, the Wolfe conditions, and the rate of steepest descent (ch. 3).

**§3 Conditioning sets the speed**

- [Boyd and Vandenberghe (2004), Convex Optimization](https://doi.org/10.1017/CBO9780511804441): gradient descent with exact and backtracking line search, and its convergence in terms of the condition number (ch. 9).

**§4 Conjugate gradients**

- [Saad (2003), Iterative Methods for Sparse Linear Systems](https://doi.org/10.1137/1.9780898718003): CG as a Krylov method, its optimality in the A-norm, and the Chebyshev bound (ch. 6).
- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): CG as polynomial approximation, and why a clustered spectrum converges fast.

**§5 Newton and Gauss–Newton**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): Newton's quadratic convergence (ch. 3) and Gauss–Newton for least squares (ch. 10).

**§6 Constraints and the KKT system**

- [Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems](https://doi.org/10.1017/S0962492904000212): the indefinite KKT matrix, its eigenvalues, the Schur complement, and penalty and regularised formulations.
- [Boyd and Vandenberghe (2004), Convex Optimization](https://doi.org/10.1017/CBO9780511804441): Lagrange multipliers, the KKT conditions, and equality-constrained Newton (ch. 5 and 10).

</details>

---

*Compiled from `notebooks/methods/m04_optimisation.py` — run locally with `cd notebooks && uv run marimo edit methods/m04_optimisation.py` for live Python scratch cells.*

**Back to the book:** [Optimisation](../index.md) · [A step has a direction and a length](../descent/index.md)
