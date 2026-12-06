---
title: "Study notes: Error, tolerance and order of convergence"
kind: study-notes
generated_from: notebooks/methods/m01_error_and_order.py
source_hash: 32b4c0ef99648310
---

:::figure study-notes

# M01 — Error, tolerance and order of convergence

Every number a solver returns is wrong. The useful questions are how wrong, how fast
the error shrinks when you work harder, and when working harder stops helping. This
notebook answers them with the smallest possible example: the derivative of $e^x$ at
$x = 1$, whose exact value $e$ you know.

Book pages: *Error, and what a tolerance is* and *Convergence, and how to measure it*
in `books/numerical-methods`.

> **The question.** You approximate $f'(1)$ for $f(x) = e^x$ with a difference quotient and a step $h$. Does a smaller $h$ always give a better answer?

> **By the end you can:**
>
> - say what machine epsilon bounds, and why relative error is the measure
> - spot a cancellation and remove it by rewriting the formula
> - read the order $p$ off a convergence table, and say why halving $h$ divides the error by $2^p$
> - estimate the order and an improved answer with no exact solution (Richardson)
> - explain the round-off floor and find the best step $h \sim \epsilon^{1/(p+1)}$
>
> **Assumes:** Taylor series to the third term, and logarithms base 2.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-f45ef92766" data-nb-payload="{&quot;id&quot;:&quot;pred-f45ef92766&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m01 §5&quot;}" markdown="1">

**Predict first.** Try first: as $h$ goes from $10^{-1}$ down to $10^{-15}$, the error of the central difference

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-f45ef92766" value="0"><span>falls, then rises again below some step</span></label>
  <label class="nb-option"><input type="radio" name="pred-f45ef92766" value="1"><span>keeps falling all the way down</span></label>
  <label class="nb-option"><input type="radio" name="pred-f45ef92766" value="2"><span>stays the same once h is small</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Truncation error $Ch^2$ falls with $h$, but rounding contributes about $\epsilon/h$, which rises. Their sum is a V with its floor near $h = 10^{-5}$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would be true in exact arithmetic. In doubles the numerator $f(1+h) - f(1-h)$ is a cancellation divided by a tiny $h$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It does not level off: below the best step it grows again, roughly like $1/h$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: falls, then rises again below some step.** Truncation error $Ch^2$ falls with $h$, but rounding contributes about $\epsilon/h$, which rises. Their sum is a V with its floor near $h = 10^{-5}$.

</details>

</div>

## 1. Relative error and machine epsilon

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a true value $x \in \mathbb{R} \setminus \{0\}$ and a computed value $\hat x \in \mathbb{F}$, measure the error of $\hat x$ on a scale that does not depend on the magnitude of $x$; and, for the rounding map $\mathrm{fl} : \mathbb{R} \to \mathbb{F}$, find a bound $u$ such that $\mathrm{fl}(x) = x(1 + \delta)$ with $\lvert \delta \rvert \le u$ for every $x$ in the range of $\mathbb{F}$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathbb{F}$ | $\subset \mathbb{R}$ | the finite IEEE 754 doubles: 53 significant bits |
| $x$ | $\mathbb{R} \setminus \{0\}$ | the true value (the data) |
| $\hat x$ | $\mathbb{F}$ | the computed value |
| $\mathrm{fl}$ | $\mathbb{R} \to \mathbb{F}$ | round to the nearest double |
| $\lvert \hat x - x \rvert$ | $[0, \infty)$ | the absolute error, in the units of $x$ |
| $\lvert \hat x - x \rvert / \lvert x \rvert$ | $[0, \infty)$ | the relative error, dimensionless |
| $\operatorname{gap}$ | $\mathbb{F} \to (0, \infty)$ | the distance from a double to the next larger one |
| $\epsilon$ | $\mathbb{F}$ | machine epsilon: $\operatorname{gap}(1)$ |
| $\delta,\ u$ | $\mathbb{R}$ | the relative rounding error of one operation, and its bound (the unknown) |
| $k$ | $\{-20, \dots, 20\}$ | the slider: the table's $x$ is $10^k$ |
| $\kappa$ | $\mathbb{R} \setminus \{0\} \to [0, \infty)$ | the condition number of $f$ at $x$, dimensionless |
| $f$ | $\mathbb{R} \to \mathbb{R}$ | the function being evaluated; here $f(x) = e^x$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

A real input $x \in \mathbb{R} \setminus \{0\}$ is mapped by $\mathrm{fl} : \mathbb{R} \to \mathbb{F}$ to a computed double $\hat x = x(1 + \delta)$, giving either the absolute error $\lvert \hat x - x \rvert$ (in the units of $x$) or the dimensionless relative error $\lvert \hat x - x \rvert / \lvert x \rvert = \lvert \delta \rvert$. The unknown rounding bound $u$ caps $\lvert \delta \rvert$ across the range of $\mathbb{F}$, anchored by $\operatorname{gap}(x)$ and $\epsilon = \operatorname{gap}(1)$ as the slider $k$ sweeps $x = 10^k$. Passing $x$ into $f : \mathbb{R} \to \mathbb{R}$ then links relative input error to relative output error through the dimensionless condition number $\kappa(x)$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$\mathbb{F}$ and $\mathrm{fl}$ — finite doubles and rounding</summary>

$\mathbb{F}$ is a finite subset of $\mathbb{R}$ whose spacing scales with magnitude rather than staying uniform. The map $\mathrm{fl}$ rounds each real value in range to the nearest element of $\mathbb{F}$, producing $\hat x$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lvert \hat x - x \rvert$ vs $\lvert \hat x - x \rvert / \lvert x \rvert$ — absolute vs relative error</summary>

Absolute error keeps the units and scale of $x$, so a fixed value means very different accuracy at $10^{-8}$ and $10^{8}$. Dividing by $\lvert x \rvert$ removes the units and scale, which requires $x \ne 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\epsilon$, $\operatorname{gap}(x)$, $\delta$ and $u$ — spacing vs rounding bound</summary>

$\operatorname{gap}(x)$ is the distance from a double $x$ to the next larger double, and $\epsilon = \operatorname{gap}(1)$ is that spacing at $1$. Do not confuse $\epsilon$ with $u$: $\delta$ is the signed relative error of one rounding, while $u$ (unit round-off) bounds $\lvert \delta \rvert$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\kappa$ — condition number of $f$ at $x$</summary>

$\kappa(x)$ belongs to the mathematical map $f$ at $x$, not to the algorithm or to floating-point arithmetic. It is dimensionless because it compares relative output change to relative input change, and requires $x \ne 0$ and $f(x) \ne 0$.

</details>

</details>

</details>

Write the true value as $x$ and the computed value as $\hat x$. The absolute error
$|\hat x - x|$ is no verdict on its own: $10^{-8}$ is large next to $10^{-8}$ and
tiny next to $10^{8}$. The measure that travels is the **relative error**

$$
\frac{|\hat x - x|}{|x|}.
$$

A double keeps 53 binary digits. The gap between 1 and the next double is
$\epsilon = 2^{-52} \approx 2.2 \times 10^{-16}$, **machine epsilon**. Each
arithmetic operation returns the exact result rounded to a double, so it is within a
relative $\epsilon/2$ of the truth. The gap itself scales with the number: move the
slider and watch the absolute gap change while the relative gap stays put.

:::figure nb-m01-epsilon

`0.1 + 0.2 == 0.3` is `False`: the two sides differ by
5.55e-17, one gap at 0.3. Neither 0.1 nor 0.2 is a double; each
was rounded on the way in. Compare floats with a relative tolerance, never with `==`.

**Conditioning.** Some problems amplify an input error whoever solves them. The
condition number $\kappa(x) = |x f'(x) / f(x)|$ is the factor: for $e^x$ it is $|x|$,
so at $x = 10$ an input rounded by $\epsilon$ gives an answer good to about
$10\epsilon$. That loss belongs to the question, not to the method.

## 2. Cancellation

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $x \in \mathbb{F} \cap [10^{-16}, 10^{-1}]$ and $g : [0, \infty) \to \mathbb{R}$, $g(x) = \sqrt{1+x} - 1$, find a formula for $g$, equal to it in exact arithmetic, whose evaluation in $\mathbb{F}$ has a relative error of order $\epsilon$ for every such $x$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathbb{F}$ | $\subset \mathbb{R}$ | the finite doubles |
| $\epsilon$ | $\mathbb{F}$ | machine epsilon, $2^{-52}$ |
| $x$ | $\mathbb{F} \cap [10^{-16}, 10^{-1}]$ | the argument (the data), dimensionless |
| $g$ | $[0, \infty) \to \mathbb{R}$ | the exact function |
| $\hat g$ | $\mathbb{F} \to \mathbb{F}$ | $g$ evaluated operation by operation in doubles, for a given formula |
| $\lvert \hat g(x) - g(x) \rvert / g(x)$ | $[0, \infty)$ | the relative error, against a 50-digit decimal reference for $g(x)$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Each dimensionless input $x \in \mathbb{F} \cap [10^{-16}, 10^{-1}]$ passes into both the exact function $g : [0, \infty) \to \mathbb{R}$ and a floating-point evaluation $\hat g : \mathbb{F} \to \mathbb{F}$ defined by a specific algebraic formula executed in $\mathbb{F}$. Two formulas that represent the same exact $g$ can yield very different maps $\hat g$ once each intermediate operation rounds. Measuring the dimensionless relative error $\lvert \hat g(x) - g(x) \rvert / g(x)$ tests whether a formula stays within order $\epsilon$ across the whole domain.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$g$ vs $\hat g$ — exact function vs floating-point evaluation</summary>

$g$ is the mathematical map $x \mapsto \sqrt{1+x} - 1$, whereas $\hat g$ depends on the exact sequence of rounded operations in $\mathbb{F}$. An algebraic rewrite leaves $g$ unchanged while replacing $\hat g$ with a different finite-precision map.

</details>

<details class="nb-fold" markdown="1">
<summary>$x \in \mathbb{F} \cap [10^{-16}, 10^{-1}]$ — exact small inputs</summary>

Taking $x \in \mathbb{F}$ means the input itself needs no initial rounding, so every digit lost comes from evaluating the formula. The lower end $10^{-16}$ sits just below $\epsilon = 2^{-52} \approx 2.2 \times 10^{-16}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\lvert \hat g(x) - g(x) \rvert / g(x)$ — relative error against the reference</summary>

Since $g(x) > 0$ on $[10^{-16}, 10^{-1}]$, no absolute-value bars are needed in the denominator. Evaluating $\sqrt{1+x} - 1$ to 50 decimal digits supplies an exact reference for $g(x)$ independent of double-precision rounding.

</details>

</details>

</details>

Compute $\sqrt{1+x} - 1$ at $x = 10^{-16}$. The true value is about $5 \times 10^{-17}$.
But $1 + 10^{-16}$ rounds to exactly 1, its square root is 1, and the subtraction
returns 0. Each operand was accurate to $\epsilon$; their *difference* kept none of
their digits.

The cure is algebra, not more precision. Multiply by the conjugate:

$$
\sqrt{1+x} - 1 = \frac{x}{\sqrt{1+x} + 1}.
$$

The right side divides two numbers of size about 1 and $x$, with no subtraction of
nearly equal values. The chart compares both against a 50-digit decimal reference,
with values below machine epsilon clipped to the floor $\epsilon$.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="relative error against x"><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="414.3" y1="34" x2="414.3" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="414.3" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹²</text><line x1="290.5" y1="34" x2="290.5" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="290.5" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁸</text><line x1="166.8" y1="34" x2="166.8" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="166.8" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="235.0" x2="538" y2="235.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="239.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="187.5" x2="538" y2="187.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="191.5" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="140.1" x2="538" y2="140.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="144.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="92.6" x2="538" y2="92.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="96.6" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="45.1" x2="538" y2="45.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="49.1" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,220.4 81.7,230.9 89.5,216.3 97.2,212.8 104.9,209.0 112.7,207.6 120.4,211.8 128.1,198.7 135.9,219.7 143.6,192.1 151.3,192.6 159.1,188.3 166.8,184.0 174.5,188.5 182.3,183.0 190.0,178.4 197.7,178.1 205.5,178.1 213.2,165.6 220.9,188.2 228.7,163.0 236.4,159.9 244.1,156.3 251.9,152.2 259.6,151.2 267.3,146.7 275.1,150.0 282.8,142.2 290.5,145.4 298.3,141.0 306.0,133.8 313.7,130.8 321.5,129.2 329.2,129.9 336.9,117.0 344.7,124.9 352.4,129.2 360.1,129.9 367.9,112.1 375.6,106.1 383.3,129.2 391.1,102.1 398.8,99.6 406.5,93.6 414.3,93.2 422.0,88.5 429.7,91.9 437.5,80.3 445.2,81.9 452.9,72.5 460.7,75.2 468.4,80.3 476.1,64.6 483.9,60.3 491.6,66.1 499.3,80.3 507.1,56.4 514.8,53.2 522.5,45.1 530.3,45.1 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">√(1+x) − 1</text><polyline points="74.0,230.9 81.7,230.9 89.5,230.9 97.2,230.9 104.9,230.9 112.7,230.9 120.4,230.9 128.1,230.9 135.9,230.9 143.6,230.9 151.3,230.9 159.1,230.9 166.8,230.9 174.5,230.9 182.3,230.9 190.0,230.9 197.7,230.9 205.5,230.9 213.2,230.9 220.9,230.9 228.7,230.9 236.4,230.9 244.1,230.9 251.9,230.9 259.6,230.9 267.3,230.9 275.1,230.9 282.8,230.9 290.5,230.9 298.3,230.9 306.0,230.9 313.7,230.9 321.5,230.9 329.2,230.9 336.9,230.9 344.7,230.9 352.4,230.9 360.1,230.9 367.9,230.9 375.6,230.9 383.3,230.9 391.1,230.9 398.8,230.9 406.5,230.9 414.3,230.9 422.0,230.9 429.7,230.9 437.5,230.9 445.2,230.9 452.9,230.9 460.7,230.9 468.4,230.9 476.1,230.9 483.9,230.9 491.6,230.9 499.3,230.9 507.1,230.9 514.8,230.9 522.5,230.9 530.3,230.9 538.0,230.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="192" y1="16" x2="214" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="220" y="20" font-size="13" class="text-ink">x / (√(1+x) + 1)</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">relative error</text></svg>
</div>

> **Watch out.** Reaching for higher precision when a subtraction loses digits.
>
> Quad precision only moves the cliff from $x \approx 10^{-16}$ to $x \approx 10^{-34}$; the rewritten formula has no cliff at all. Precision delays a cancellation; algebra removes it.
>
> **Check:** the error of the naive form grows like $\epsilon / x$; if halving $x$ doubles the relative error, a cancellation is the cause.

<details class="nb-breaks" markdown="1">
<summary>When the rewritten formula breaks</summary>

- **Assumes:** the rewrite removes the subtraction of nearly equal numbers
- **When it fails:** a rewrite that only reorders the same subtraction loses the same digits
- **Check:** compare both forms over $x$ from $10^{-1}$ to $10^{-16}$: the stable one stays at relative error near $\epsilon$

</details>

## 3. Order of convergence

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f \in C^3(\mathbb{R})$, here $f(x) = e^x$, the point $x = 1$, and a difference quotient $D : (0, \infty) \to \mathbb{R}$ that approximates $f'(x)$, find the order $p > 0$ and the constant $C$, independent of $h$, such that $E(h) = C h^p + O(h^{p+1})$ as $h \to 0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $C^3(\mathbb{R})$ | the function differentiated; here $e^x$ |
| $x$ | $\mathbb{R}$ | the point; here $1$, so $f'(x) = e$ exactly |
| $h$ | $\{0.2 \cdot 2^{-j}\} \subset (0, 0.2]$ | the step |
| $j$ | $\{0, \dots, n - 1\}$ | the halving index |
| $n$ | $\{3, \dots, 12\}$ | the slider: the number of steps tabulated |
| $D_+(h)$ | $\mathbb{R}$ | the forward difference $(f(x+h) - f(x))/h$ |
| $D_c(h)$ | $\mathbb{R}$ | the central difference $(f(x+h) - f(x-h))/(2h)$ |
| $E$ | $(0, \infty) \to [0, \infty)$ | the error $\lvert D(h) - f'(x) \rvert$ of a quotient |
| $p$ | $(0, \infty)$ | the order (an unknown) |
| $C$ | $\mathbb{R}$ | the leading constant: depends on $f$ and $x$, not on $h$ (an unknown) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given a smooth function $f \in C^3(\mathbb{R})$ and a fixed point $x \in \mathbb{R}$, each step $h = 0.2 \cdot 2^{-j}$ (for $j = 0, \dots, n - 1$) feeds into a difference quotient $D_+(h)$ or $D_c(h)$ to approximate $f'(x)$. Subtracting the exact derivative produces the error $E(h) = \lvert D(h) - f'(x) \rvert$ in the units of $f'(x)$. Matching $E(h)$ to $C h^p + O(h^{p+1})$ as $h$ is repeatedly halved yields the two unknowns: the dimensionless order $p$ and the leading constant $C$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$f \in C^3(\mathbb{R})$ — smoothness requirement</summary>

$C^3(\mathbb{R})$ is the set of functions with continuous first, second and third derivatives on $\mathbb{R}$. That smoothness ensures Taylor expansions around $x$ carry a well-behaved cubic remainder.

</details>

<details class="nb-fold" markdown="1">
<summary>$D<em>+(h)$ vs $D</em>c(h)$ — one-sided vs symmetric quotients</summary>

$D_+(h)$ samples $f$ on one side at $x$ and $x + h$, whereas $D_c(h)$ samples symmetrically at $x - h$ and $x + h$ across a span of $2h$. Both return approximations in the units of $f'(x)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$E(h) = C h^p + O(h^{p+1})$ — error model, $p$ and $C$</summary>

$O(h^{p+1})$ collects all higher-order terms that shrink at least as fast as $h^{p+1}$ as $h \to 0$. The order $p > 0$ is dimensionless and sets how fast $E(h)$ shrinks with $h$, while $C$ depends on $f$ and $x$ (not $h$) and carries units of $f'(x) / h^p$.

</details>

<details class="nb-fold" markdown="1">
<summary>$h = 0.2 \cdot 2^{-j}$ — geometric step sequence</summary>

Each increment of $j$ halves $h$, giving a geometric sequence of step sizes rather than a uniform grid. Comparing errors at $h$ and $h/2$ eliminates $C$ once $h$ is small enough that $O(h^{p+1})$ is negligible.

</details>

</details>

</details>

Write the error after a step $h$ as

$$
E(h) = C h^p + O(h^{p+1}).
$$

$p$ is the **order**; $C$ depends on the problem but not on $h$. Halving $h$
divides the leading term by $2^p$, so with errors at $h$ and $h/2$

$$
p \approx \log_2 \frac{E(h)}{E(h/2)}.
$$

Taylor's theorem gives the two classic orders. The forward difference
$\frac{f(x+h) - f(x)}{h} = f'(x) + \frac{h}{2} f''(x) + O(h^2)$ has $p = 1$. In the
central difference $\frac{f(x+h) - f(x-h)}{2h}$ the even terms cancel, leaving
$-\frac{h^2}{6} f'''(x)$, so $p = 2$. On log–log axes an error $C h^p$ is a straight
line of slope $p$.

:::figure nb-m01-order

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-0804e676f5" data-nb-payload="{&quot;id&quot;:&quot;pred-0804e676f5&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m01 §3&quot;}" markdown="1">

**Predict first.** In the asymptotic region, halving $h$ divides the central-difference error by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-0804e676f5" value="0"><span>4</span></label>
  <label class="nb-option"><input type="radio" name="pred-0804e676f5" value="1"><span>2</span></label>
  <label class="nb-option"><input type="radio" name="pred-0804e676f5" value="2"><span>8</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Order 2: the factor is $2^2$. The central order column settles at 2.00.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is the forward difference, order 1. The central one cancels the $h$ term.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That would be order 3. The $h^2$ term survives in the central difference.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 4.** Order 2: the factor is $2^2$. The central order column settles at 2.00.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-0804e676f5" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|error| against step h"><line x1="136.9" y1="34" x2="136.9" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="136.9" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻²</text><line x1="445.2" y1="34" x2="445.2" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="445.2" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="241.8" x2="538" y2="241.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="245.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="197.7" x2="538" y2="197.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="201.7" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="153.7" x2="538" y2="153.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="157.7" text-anchor="end" font-size="13" class="text-ink">10⁻³</text><line x1="74" y1="109.6" x2="538" y2="109.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="113.6" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="65.6" x2="538" y2="65.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="69.6" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><polyline points="74.0,112.7 166.8,99.4 259.6,86.1 352.4,72.6 445.2,59.1 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">forward</text><polyline points="74.0,230.9 166.8,204.3 259.6,177.8 352.4,151.3 445.2,124.8 538.0,98.2" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">central</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step h</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|error|</text></svg>
</div>

<!-- table:cards -->

| h | forward | central | forward order | central order |
| --- | --- | --- | --- | --- |
| 0.2 | 0.2909 | 0.01816 | — | — |
| 0.1 | 0.1406 | 0.004533 | 1.049 | 2.002 |
| 0.05 | 0.0691 | 0.001133 | 1.024 | 2.001 |
| 0.025 | 0.03426 | 0.0002832 | 1.012 | 2 |
| 0.0125 | 0.01706 | 7.079e-05 | 1.006 | 2 |
| 0.00625 | 0.008512 | 1.770e-05 | 1.003 | 2 |

The first forward order is 1.05, not 1.00: at $h = 0.1$ the $h^2$ term is not yet negligible. That is the **pre-asymptotic** region, visible in one row.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When the observed order breaks</summary>

- **Assumes:** the function is smooth enough for the Taylor expansion behind $C h^p$
- **When it fails:** at a kink or a discontinuity the expansion does not exist and the observed order drops (a second-order method reads as first order or worse)
- **Check:** the observed order should settle over at least two refinements

</details>

## 4. Richardson: the order with no exact answer

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given three computed values $f_h, f_{h/2}, f_{h/4} \in \mathbb{F}$ of a method whose error is $f_h - f_0 = C h^p + O(h^{p+1})$, with the limit $f_0$, the order $p$ and the constant $C$ all unknown, find estimates of $p$ and of $f_0$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $h$ | $[10^{-4}, 10^{-0.5}]$ | the coarsest of the three steps; the slider sets $\log_{10} h$ |
| $f_h$ | $\mathbb{F}$ | the method's value at step $h$; here the central difference of $e^x$ at $1$ |
| $f_0$ | $\mathbb{R}$ | the limit as $h \to 0$ (the unknown answer; here $e$, used only to score the estimate) |
| $p$ | $(0, \infty)$ | the order (an unknown) |
| $C$ | $\mathbb{R}$ | the leading constant, independent of $h$ (an unknown) |
| $\mathbb{F}$ | $\subset \mathbb{R}$ | the finite doubles |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

From one coarsest step $h \in [10^{-4}, 10^{-0.5}]$, evaluating the method in $\mathbb{F}$ at the three nested steps $h$, $h/2$ and $h/4$ yields three computed values $f_h, f_{h/2}, f_{h/4}$, all in the units of the target limit $f_0$. Because all three share the expansion $f_h - f_0 = C h^p + O(h^{p+1})$ with unknowns $(f_0, p, C)$, pairwise differences eliminate $f_0$, their ratio eliminates $C$ to estimate the dimensionless order $p$, and combining two runs with that $p$ extrapolates $f_0$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$f<em>h$ vs $f</em>0$ — computed method output vs exact limit</summary>

Here $f_h \in \mathbb{F}$ is the numerical method's output at step $h$ (not §3's underlying function $f(x)$ evaluated at $h$). The subscript $0$ in $f_0 \in \mathbb{R}$ marks the $h \to 0$ limit that is unknown in practice.

</details>

<details class="nb-fold" markdown="1">
<summary>$h$, $h/2$, $h/4$ — why three nested runs are needed</summary>

The leading model $f_h \approx f_0 + C h^p$ contains three unknowns: $f_0$, $C$ and $p$. Two steps leave $p$ undetermined; a third halved step supplies a second difference whose ratio with the first cancels both $f_0$ and $C$.

</details>

<details class="nb-fold" markdown="1">
<summary>$h \in [10^{-4}, 10^{-0.5}]$ — coarsest step and slider</summary>

The slider sets $\log_{10} h$, so the three runs use $(h, h/2, h/4)$ with $h$ the coarsest of the trio. Because $f_h$ lives in $\mathbb{F}$, the expansion holds only where truncation error dominates both the $O(h^{p+1})$ remainder and floating-point rounding.

</details>

</details>

</details>

In real work the exact answer is the thing you do not have, so $E(h)$ is unknown.
But differences of computed values carry the same leading term:
$f_h - f_{h/2} \approx C h^p (1 - 2^{-p})$. Three runs give

$$
p \approx \log_2 \frac{|f_h - f_{h/2}|}{|f_{h/2} - f_{h/4}|},
\qquad
f_0 \approx f_{h/2} + \frac{f_{h/2} - f_h}{2^p - 1}.
$$

The second formula **extrapolates**: it subtracts the estimated leading error and
gains an order for free. Move $h$: the estimate is good in the asymptotic region
and falls apart near round-off.

:::figure nb-m01-richardson

<details class="nb-breaks" markdown="1">
<summary>When Richardson extrapolation breaks</summary>

- **Assumes:** the leading error term is $C h^p$ with the same $p$ at all three steps
- **When it fails:** pre-asymptotic or round-off rows give an unstable $p$, and the extrapolated value is then no more accurate
- **Check:** estimate $p$ from two different triples; extrapolate only if they agree

</details>

## 5. The round-off floor

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f(x) = e^x$ at $x = 1$ and the difference quotients $D_+$ and $D_c$ evaluated in $\mathbb{F}$, where each value of $f$ carries an absolute rounding error of about $\epsilon$, find how the total error $E(h)$ of the computed quotient behaves as $h$ decreases over $[10^{-15}, 10^{-0.5}]$, and the step $h^*$ at which it is smallest.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $\mathbb{F}$ | $\subset \mathbb{R}$ | the finite doubles |
| $\epsilon$ | $\mathbb{F}$ | machine epsilon, $2^{-52}$ |
| $f$ | $C^3(\mathbb{R})$ | here $e^x$, evaluated at $x = 1$ |
| $h$ | $[10^{-15}, 10^{-0.5}]$ | the step |
| $D_+, D_c$ | $(0, \infty) \to \mathbb{F}$ | the forward and central differences, computed in doubles |
| $E$ | $(0, \infty) \to [0, \infty)$ | the total error $\lvert D(h) - e \rvert$: truncation and rounding together |
| $p,\ C$ | $(0, \infty),\ \mathbb{R}$ | the order and leading constant of the truncation error, from §3 |
| $h^*$ | $(0, \infty)$ | the step of least total error (the unknown) |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Each step $h \in [10^{-15}, 10^{-0.5}]$ is passed into the finite-precision quotients $D_+, D_c : (0, \infty) \to \mathbb{F}$ applied to $f \in C^3(\mathbb{R})$ at $x = 1$. Comparing each computed value with $e$ gives the total error $E(h) = \lvert D(h) - e \rvert$ (in the units of $f'(1)$), which combines the truncation error set by $(p, C)$ with the rounding error set by $\epsilon$. Tracking $E(h)$ across fifteen decades of $h$ shows how those two sources interact and identifies the unknown optimal step $h^*$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$D<em>+, D</em>c : (0, \infty) \to \mathbb{F}$ — finite-precision quotients</summary>

Unlike §3's idealised real-valued quotients, here $D_+(h)$ and $D_c(h)$ land in $\mathbb{F}$, so each evaluation of $f$, subtraction and division rounds to a double. Because $f$ is evaluated at $x \pm h$, rounding errors of size about $\epsilon$ enter before the division by $h$.

</details>

<details class="nb-fold" markdown="1">
<summary>$E(h)$ — total error vs truncation error</summary>

In §3, $E(h)$ reflected truncation error because $h$ stayed relatively large. Over $[10^{-15}, 10^{-0.5}]$, $E(h) = \lvert D(h) - e \rvert$ measures truncation error (governed by $p$ and $C$) and rounding error (governed by $\epsilon$) together.

</details>

<details class="nb-fold" markdown="1">
<summary>$h^*$ — step of least total error</summary>

$h^*$ is the positive step, in the same units as $h$, that minimises $E(h)$ for a given difference quotient. Each of $D_+$ and $D_c$ has its own $h^*$, set by its order $p$ and by $\epsilon$.

</details>

</details>

</details>

The difference quotient subtracts two nearly equal values and divides by $h$, so an
absolute rounding error of about $\epsilon$ in $f$ becomes about $\epsilon / h$ in the
result. The total error is roughly

$$
E(h) \approx C h^p + \frac{\epsilon}{h},
$$

which is smallest near $h^* \sim \epsilon^{1/(p+1)}$: about
1.5e-08 for the forward difference and 6.1e-06 for the
central one (the dashed lines). Below $h^*$, working harder makes the answer worse.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-f45ef92766" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|error| against step h"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹⁵</text><line x1="170.0" y1="34" x2="170.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="170.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻¹²</text><line x1="266.0" y1="34" x2="266.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="266.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁹</text><line x1="362.0" y1="34" x2="362.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="362.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻⁶</text><line x1="458.0" y1="34" x2="458.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="458.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁻³</text><line x1="74" y1="240.2" x2="538" y2="240.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="244.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="190.1" x2="538" y2="190.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁹</text><line x1="74" y1="140.0" x2="538" y2="140.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="144.0" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="89.9" x2="538" y2="89.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="93.9" text-anchor="end" font-size="13" class="text-ink">10⁻³</text><line x1="74" y1="39.8" x2="538" y2="39.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="43.8" text-anchor="end" font-size="13" class="text-ink">10⁰</text><line x1="303.5" y1="34" x2="303.5" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><line x1="387.0" y1="34" x2="387.0" y2="242" class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/><polyline points="74.0,46.6 77.2,56.2 80.4,57.8 83.6,52.4 86.8,59.5 90.0,61.5 93.2,59.0 96.4,55.4 99.6,62.5 102.8,67.8 106.0,73.7 109.2,64.5 112.4,98.0 115.6,68.4 118.8,79.2 122.0,74.9 125.2,80.7 128.4,85.0 131.6,87.0 134.8,79.1 138.0,95.6 141.2,87.2 144.4,83.3 147.6,86.7 150.8,91.3 154.0,94.8 157.2,101.7 160.4,101.8 163.6,93.3 166.8,110.5 170.0,96.0 173.2,96.9 176.4,100.5 179.6,101.2 182.8,105.3 186.0,107.7 189.2,116.0 192.4,109.1 195.6,109.6 198.8,133.8 202.0,114.7 205.2,115.4 208.4,125.4 211.6,123.0 214.8,129.7 218.0,134.8 221.2,126.9 224.4,124.4 227.6,133.7 230.8,131.4 234.0,136.8 237.2,137.2 240.4,140.7 243.6,141.7 246.8,138.9 250.0,143.2 253.2,143.6 256.4,143.9 259.6,149.9 262.8,156.4 266.0,151.1 269.2,160.2 272.4,159.1 275.6,156.4 278.8,156.9 282.0,160.8 285.2,160.5 288.4,163.2 291.6,162.4 294.8,175.3 298.0,176.4 301.2,166.4 304.4,163.2 307.6,163.9 310.8,162.6 314.0,161.0 317.2,162.0 320.4,158.8 323.6,157.6 326.8,156.1 330.0,154.2 333.2,152.7 336.4,151.2 339.6,149.4 342.8,147.7 346.0,146.1 349.2,144.4 352.4,142.8 355.6,141.1 358.8,139.4 362.0,137.8 365.2,136.1 368.4,134.4 371.6,132.8 374.8,131.1 378.0,129.4 381.2,127.7 384.4,126.1 387.6,124.4 390.8,122.7 394.0,121.1 397.2,119.4 400.4,117.7 403.6,116.1 406.8,114.4 410.0,112.7 413.2,111.0 416.4,109.4 419.6,107.7 422.8,106.0 426.0,104.4 429.2,102.7 432.4,101.0 435.6,99.4 438.8,97.7 442.0,96.0 445.2,94.3 448.4,92.7 451.6,91.0 454.8,89.3 458.0,87.7 461.2,86.0 464.4,84.3 467.6,82.7 470.8,81.0 474.0,79.3 477.2,77.6 480.4,76.0 483.6,74.3 486.8,72.6 490.0,70.9 493.2,69.3 496.4,67.6 499.6,65.9 502.8,64.2 506.0,62.5 509.2,60.9 512.4,59.2 515.6,57.5 518.8,55.8 522.0,54.0 525.2,52.3 528.4,50.5 531.6,48.8 534.8,47.0 538.0,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">forward</text><polyline points="74.0,52.7 77.2,58.8 80.4,60.7 83.6,59.8 86.8,59.5 90.0,61.5 93.2,70.4 96.4,65.6 99.6,62.5 102.8,67.8 106.0,73.7 109.2,84.6 112.4,98.0 115.6,74.6 118.8,79.0 122.0,74.9 125.2,80.7 128.4,83.4 131.6,87.0 134.8,86.4 138.0,95.6 141.2,98.1 144.4,89.4 147.6,96.0 150.8,91.3 154.0,101.8 157.2,101.7 160.4,100.0 163.6,99.2 166.8,110.5 170.0,101.2 173.2,115.4 176.4,107.2 179.6,106.6 182.8,115.0 186.0,119.8 189.2,116.0 192.4,116.1 195.6,115.2 198.8,133.8 202.0,123.0 205.2,121.9 208.4,126.4 211.6,141.7 214.8,129.7 218.0,134.8 221.2,144.9 224.4,148.6 227.6,139.0 230.8,145.7 234.0,142.9 237.2,148.9 240.4,140.7 243.6,141.7 246.8,149.4 250.0,160.8 253.2,143.6 256.4,154.4 259.6,149.9 262.8,156.4 266.0,176.4 269.2,155.7 272.4,159.1 275.6,175.4 278.8,174.2 282.0,160.8 285.2,180.7 288.4,163.2 291.6,173.1 294.8,168.3 298.0,176.4 301.2,174.1 304.4,171.6 307.6,180.9 310.8,209.4 314.0,176.8 317.2,185.4 320.4,180.8 323.6,201.0 326.8,192.6 330.0,210.7 333.2,187.3 336.4,188.8 339.6,201.3 342.8,209.4 346.0,213.9 349.2,200.4 352.4,195.2 355.6,201.0 358.8,204.5 362.0,203.2 365.2,205.6 368.4,208.3 371.6,205.4 374.8,209.4 378.0,214.8 381.2,214.0 384.4,230.9 387.6,216.7 390.8,216.9 394.0,210.7 397.2,210.6 400.4,204.9 403.6,202.5 406.8,199.3 410.0,195.7 413.2,192.5 416.4,189.1 419.6,185.8 422.8,182.5 426.0,179.1 429.2,175.8 432.4,172.4 435.6,169.1 438.8,165.8 442.0,162.4 445.2,159.1 448.4,155.7 451.6,152.4 454.8,149.1 458.0,145.7 461.2,142.4 464.4,139.1 467.6,135.7 470.8,132.4 474.0,129.0 477.2,125.7 480.4,122.4 483.6,119.0 486.8,115.7 490.0,112.3 493.2,109.0 496.4,105.7 499.6,102.3 502.8,99.0 506.0,95.6 509.2,92.3 512.4,89.0 515.6,85.6 518.8,82.3 522.0,78.9 525.2,75.6 528.4,72.3 531.6,68.9 534.8,65.6 538.0,62.2" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="168" y1="16" x2="190" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="196" y="20" font-size="13" class="text-ink">central</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step h</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|error|</text></svg>
</div>

Measured best steps: central h = 5.0e-06 (error 3.6e-12), forward h = 1.0e-08 (error 6.6e-09). The central difference wins twice: a smaller error at every step, and a larger best step.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When shrinking the step breaks</summary>

- **Assumes:** truncation error is the only error
- **When it fails:** below $h \sim \epsilon^{1/(p+1)}$ rounding dominates and the error grows
- **Check:** plot the error against $h$ on log-log axes and find where the V turns

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:2.0,&quot;tolerance&quot;:0.05}" markdown="1">

**Practice A (steps partly filled).** A method's errors at $h$ and $h/2$ are $3.2 \times 10^{-3}$ and $8.0 \times 10^{-4}$. Ratio $= 3.2 \times 10^{-3} / 8.0 \times 10^{-4} = \;?$, then $p = \log_2(\text{ratio})$. Enter $p$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

Ratio $= 4$, so $p = \log_2 4 = 2$: a second-order method.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:2.715,&quot;tolerance&quot;:0.0002}" markdown="1">

**Practice B (with a hint).** A first-order method ($p = 1$) gives $f_h = 2.7240$ and $f_{h/2} = 2.7195$. Enter the Richardson-extrapolated value.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$2.7195 + (2.7195 - 2.7240)/1 = 2.7150$. (For $e^x$ at 1 the truth is 2.71828; these made-up runs were not that function.)

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

Use $f_0 \approx f_{h/2} + (f_{h/2} - f_h)/(2^p - 1)$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

With $p = 1$ the denominator is $1$, so you add the difference once more.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:-7.826779887263511,&quot;tolerance&quot;:0.5}" markdown="1">

**Practice C (on your own).** Estimate $\log_{10}$ of the best step for the *forward* difference in double precision.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

Order $p = 1$, so $h^* \sim \epsilon^{1/2} = (2.2 \times 10^{-16})^{1/2} \approx 1.5 \times 10^{-8}$, and $\log_{10} h^* \approx -7.8$. §5's chart finds the measured best step at $10^{-8}$.

</details>

</div>

<div class="nb-widget nb-ordering" data-nb-widget="ordering" data-nb-payload="{&quot;steps&quot;:[&quot;Run the method at three or more steps, each half the last&quot;,&quot;Compute the observed order from successive differences&quot;,&quot;Check the order has settled over at least two refinements&quot;,&quot;Extrapolate with the settled order&quot;,&quot;Stop refining before the round-off floor&quot;],&quot;shown&quot;:[&quot;Compute the observed order from successive differences&quot;,&quot;Run the method at three or more steps, each half the last&quot;,&quot;Stop refining before the round-off floor&quot;,&quot;Check the order has settled over at least two refinements&quot;,&quot;Extrapolate with the settled order&quot;]}" markdown="1">

**Mixed practice.** Put the steps of a convergence study in order.

<div class="nb-order-list">
  <label class="nb-order-row"><select data-nb-order-pos="0"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Compute the observed order from successive differences</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="1"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Run the method at three or more steps, each half the last</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="2"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Stop refining before the round-off floor</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="3"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Check the order has settled over at least two refinements</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="4"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Extrapolate with the settled order</span></label>
</div>
<button type="button" class="nb-btn" data-nb-action="ordering">Check order</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show true order</summary>

1. Run the method at three or more steps, each half the last
2. Compute the observed order from successive differences
3. Check the order has settled over at least two refinements
4. Extrapolate with the settled order
5. Stop refining before the round-off floor

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m01 §1&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m01 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m01 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m01 §4&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m01 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m01 §3&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Machine epsilon for a double is about $2.2 \times 10^{-16}$. What does it bound?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q0" value="0"><span>The absolute error of any result</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q0" value="1"><span>The relative error of one correctly rounded operation</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q0" value="2"><span>The error of a whole computation</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

No: near $10^{8}$ the gap between doubles is about $10^{-8}$. Epsilon is the gap at 1, so it bounds error relative to the size of the number.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Each operation returns the exact result rounded to the nearest double, which is within a relative $\epsilon/2$ of it. That is a statement about relative size.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A chain of operations can lose more, and a cancellation can lose almost every digit at once. Epsilon is the floor per operation, not a promise for the result.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** $\sqrt{1+x}-1$ returns 0 for $x = 10^{-16}$. What is wrong?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q1" value="0"><span>Subtracting two nearly equal numbers discards their shared digits</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q1" value="1"><span>Doubles cannot store numbers as small as 1e-16</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q1" value="2"><span>The square root is inaccurate for small arguments</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\sqrt{1+x}$ rounds to exactly 1, so the subtraction has nothing left to keep. Rewriting as $x/(\sqrt{1+x}+1)$ removes the subtraction and the loss.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Doubles reach about $10^{-308}$. The trouble is not the size of $x$ but that $1 + x$ has no room for it beside the 1.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The square root is correctly rounded; its result is the double nearest the truth. The digits are lost in the subtraction that follows.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** A method has order $p = 2$. You halve the step. In the asymptotic region the error

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q2" value="0"><span>falls by a factor of 4</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q2" value="1"><span>falls by a factor of 8</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q2" value="2"><span>falls by a factor of 2</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$E(h) \approx C h^2$, so $E(h/2) \approx C h^2 / 4$: the factor is $2^p$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would be order 3. The order is the exponent $p$, and the factor is $2^p$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is first order. The order is the exponent, so halving divides by $2^p$, not by 2 for every method.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** You have $f_h$, $f_{h/2}$, $f_{h/4}$ but no exact answer. What can you still estimate?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q3" value="0"><span>Only whether the method has converged, not its order</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q3" value="1"><span>The observed order, from the ratio of successive differences</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q3" value="2"><span>Nothing: an order needs the exact error</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c3" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** Why does shrinking $h$ below about $10^{-5}$ make a central difference *worse*?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q4" value="0"><span>The method changes order at small h</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q4" value="1"><span>The rounding error, about epsilon / h, grows as h shrinks</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q4" value="2"><span>The Taylor expansion stops being valid for small h</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The truncation error keeps its order. A second error, from rounding, with the opposite slope, takes over.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The total error is about $C h^2 + \epsilon/h$. The first term falls, the second rises, and below $h \sim \epsilon^{1/3} \approx 6 \times 10^{-6}$ the second wins.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The expansion gets *more* accurate as $h$ shrinks. What fails is the arithmetic: the numerator is a cancellation divided by a tiny $h$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** A convergence table shows observed orders 3.1, 2.4, 2.02, 2.00, 1.3. Which rows are trustworthy?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q5" value="0"><span>The first row, because its step is largest and least affected by round-off</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q5" value="1"><span>The last row, because its step is smallest</span></label>
  <label class="nb-option"><input type="radio" name="quiz-82d0cf4f8c-q5" value="2"><span>The middle rows, where the order has settled</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-82d0cf4f8c-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Large steps are where the $O(h^{p+1})$ term still dominates, so the first rows' order is noise.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A sudden drop at the smallest step is the round-off floor, not a better estimate.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The first rows are pre-asymptotic (higher-order terms still matter) and the last has reached round-off. The order is the stable value in between.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. The relative error of one correctly rounded operation.** Each operation returns the exact result rounded to the nearest double, which is within a relative $\epsilon/2$ of it. That is a statement about relative size.

**2. Subtracting two nearly equal numbers discards their shared digits.** $\sqrt{1+x}$ rounds to exactly 1, so the subtraction has nothing left to keep. Rewriting as $x/(\sqrt{1+x}+1)$ removes the subtraction and the loss.

**3. falls by a factor of 4.** $E(h) \approx C h^2$, so $E(h/2) \approx C h^2 / 4$: the factor is $2^p$.

**4. The observed order, from the ratio of successive differences.** $f_h - f_{h/2}$ behaves like $E(h)$, so $\log_2$ of the ratio of successive differences estimates $p$ with no exact answer.

**5. The rounding error, about epsilon / h, grows as h shrinks.** The total error is about $C h^2 + \epsilon/h$. The first term falls, the second rises, and below $h \sim \epsilon^{1/3} \approx 6 \times 10^{-6}$ the second wins.

**6. The middle rows, where the order has settled.** The first rows are pre-asymptotic (higher-order terms still matter) and the last has reached round-off. The order is the stable value in between.

</details>

</div>

> **Keep these:**
>
> 1. Measure error relatively; one operation is good to about $\epsilon/2$.
> 2. A subtraction of nearly equal numbers loses digits: rewrite the formula.
> 3. Order $p$ means halving $h$ divides the error by $2^p$; read it as a slope.
> 4. Three runs give the order and an extrapolated answer, no exact value needed.
> 5. Total error $\approx Ch^p + \epsilon/h$: the best step is near $\epsilon^{1/(p+1)}$, and smaller is worse.

## Your connection

Name one number you rely on that comes from a computation with a step or a tolerance (a simulation, a spreadsheet, a solver). How would you check its order?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $p = \log_2 4 = 2$.

**Practice B.** $2.7150$.

**Practice C.** $\log_{10} h^* \approx -7.8$, from $h^* \approx \epsilon^{1/2}$.

**Mixed practice.** run, compute the order, check it settled, extrapolate, stop before round-off.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 Relative error and machine epsilon**

- [Higham (2002), Accuracy and Stability of Numerical Algorithms](https://doi.org/10.1137/1.9780898718027): floating-point arithmetic, rounding, conditioning, forward and backward error (ch. 1–2).

**§2 Cancellation**

- [Higham (2002), Accuracy and Stability of Numerical Algorithms](https://doi.org/10.1137/1.9780898718027): cancellation and how rewriting a formula avoids it (§1.7).

**§3 Order of convergence**

- [LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations](https://doi.org/10.1137/1.9780898717839): the Taylor expansions behind forward and central differences, and their orders (ch. 1).

**§4 Richardson extrapolation**

- [LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations](https://doi.org/10.1137/1.9780898717839): measuring errors and estimating them from refined grids (appendix A).

</details>

---

*Compiled from `notebooks/methods/m01_error_and_order.py` — run locally with `cd notebooks && uv run marimo edit methods/m01_error_and_order.py` for live Python scratch cells.*

**Back to the book:** [Error, and what a tolerance is](../index.md) · [Convergence, and how to measure it](../../order/index.md)
