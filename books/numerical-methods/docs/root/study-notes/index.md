---
title: "Study notes: Root finding"
kind: study-notes
generated_from: notebooks/methods/m02_root_finding.py
source_hash: c43c043557ca2bae
---

:::figure study-notes

# M02 — Root finding

A rule has to hold at a point: $f(x) = 0$. When the rule cannot be rearranged, you
iterate, and three questions decide whether the answer can be trusted: does the
iteration reach a root at all, which root, and how fast. This notebook answers them
for bisection, Newton's method and the secant method, and measures each rate with
the observed-order tool from M01.

Book pages: *Root finding* and *Why Newton is fast, and when it is not* in
`books/numerical-methods`.

> **The question.** You need a root of $f$. Which method finds it, how fast does it get there, and how do you know when to stop?

> **By the end you can:**
>
> - say what bisection guarantees and count its steps before running it
> - derive Newton's step from the tangent, and its squared error $e_{k+1} \approx \frac{f''}{2f'} e_k^2$
> - measure an iteration's order from successive errors or steps
> - explain why a start can land on a distant root, cycle or diverge
> - recognise a multiple root from a constant error ratio, and restore order 2
> - choose between Newton and the secant method by cost per digit
> - make Newton safe with a line search, and pick a stopping test that means something
>
> **Assumes:** M01 (relative error, observed order, the round-off floor), and Taylor's theorem with the remainder.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-1b43e284d4" data-nb-payload="{&quot;id&quot;:&quot;pred-1b43e284d4&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m02 §2&quot;}" markdown="1">

**Predict first.** Try first: bisection on $[1, 2]$ needs 50 halvings to trap $\sqrt2$ in a bracket of width $10^{-15}$. Newton's method on $f(x) = x^2 - 2$ from $x_0 = 1$ gets within $10^{-15}$ of $\sqrt2$ in about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-1b43e284d4" value="0"><span>25 steps, twice as fast as bisection</span></label>
  <label class="nb-option"><input type="radio" name="pred-1b43e284d4" value="1"><span>5 steps</span></label>
  <label class="nb-option"><input type="radio" name="pred-1b43e284d4" value="2"><span>50 steps, since both are limited by the same arithmetic</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That treats Newton as linear with a better factor. Its factor is itself proportional to the error, so each step gains more than the last.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Each step squares the error: $0.41$, $0.086$, $0.0025$, $2.1 \times 10^{-6}$, $1.6 \times 10^{-12}$, then the round-off floor. Digits double per step.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Round-off limits how close either gets, not how fast. Bisection uses only the sign of $f$, one bit per step; Newton uses its value and slope.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 5 steps.** Each step squares the error: $0.41$, $0.086$, $0.0025$, $2.1 \times 10^{-6}$, $1.6 \times 10^{-12}$, then the round-off floor. Digits double per step.

</details>

</div>

## Warm-up: remember M01 (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m01 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m01 §4&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m01 §5&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A method has order $p = 2$. You halve the step. In the asymptotic region the error

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q0" value="0"><span>falls by a factor of 4</span></label>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q0" value="1"><span>falls by a factor of 8</span></label>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q0" value="2"><span>falls by a factor of 2</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c0" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** You have $f_h$, $f_{h/2}$, $f_{h/4}$ but no exact answer. What can you still estimate?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q1" value="0"><span>Only whether the method has converged, not its order</span></label>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q1" value="1"><span>The observed order, from the ratio of successive differences</span></label>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q1" value="2"><span>Nothing: an order needs the exact error</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c1" value="Certain"><span>Certain</span></label></div>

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

**3.** Why does shrinking $h$ below about $10^{-5}$ make a central difference *worse*?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q2" value="0"><span>The method changes order at small h</span></label>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q2" value="1"><span>The rounding error, about epsilon / h, grows as h shrinks</span></label>
  <label class="nb-option"><input type="radio" name="quiz-990a64ec84-q2" value="2"><span>The Taylor expansion stops being valid for small h</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-990a64ec84-c2" value="Certain"><span>Certain</span></label></div>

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

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. falls by a factor of 4.** $E(h) \approx C h^2$, so $E(h/2) \approx C h^2 / 4$: the factor is $2^p$.

**2. The observed order, from the ratio of successive differences.** $f_h - f_{h/2}$ behaves like $E(h)$, so $\log_2$ of the ratio of successive differences estimates $p$ with no exact answer.

**3. The rounding error, about epsilon / h, grows as h shrinks.** The total error is about $C h^2 + \epsilon/h$. The first term falls, the second rises, and below $h \sim \epsilon^{1/3} \approx 6 \times 10^{-6}$ the second wins.

</details>

</div>

## 1. Bisection: one bit per step

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f \in C([a, b])$ with $f(a) f(b) < 0$ and a tolerance $\tau > 0$, find a bracket $[a_k, b_k] \subseteq [a, b]$ with $f(a_k) f(b_k) \le 0$ and $b_k - a_k \le \tau$, and the number of halvings $k$ it takes.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $C([a, b])$ | the continuous function whose root we seek; here $x^2 - 2$ |
| $[a, b]$ | $\subset \mathbb{R}$ | the starting bracket; here $[1, 2]$ |
| $x^*$ | $(a, b)$ | a root, $f(x^*) = 0$; here $\sqrt2$ |
| $\tau$ | $(0, \infty)$ | the tolerance on the bracket width, in the units of $x$ |
| $n$ | $\{1, \dots, 15\}$ | the slider: $\tau = 10^{-n}$ |
| $k$ | $\mathbb{N}$ | the number of halvings (the unknown) |
| $[a_k, b_k]$ | $\subseteq [a, b]$ | the bracket after $k$ halvings |
| $m_k$ | $[a_k, b_k]$ | its midpoint, the estimate of $x^*$ |
| $\lvert m_k - x^* \rvert$ | $[0, \infty)$ | the error of the estimate; bounded by $(b_k - a_k)/2$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given a continuous map $f \in C([a, b])$ whose endpoint values satisfy $f(a) f(b) < 0$, the intermediate value theorem guarantees a root $x^* \in (a, b)$. Each halving evaluates $f$ at the midpoint $m_k$ of $[a_k, b_k]$ and retains the half preserving the sign change until $b_k - a_k \le \tau$ (where $\tau = 10^{-n}$ carries the units of $x$). The unknown step count $k \in \mathbb{N}$ follows directly from the dimensionless ratio $(b - a)/\tau$, and the estimate error $\lvert m_k - x^* \rvert$ (in the units of $x$) is always bounded by half the bracket width.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$f \in C([a, b])$ and $f(a) f(b) &lt; 0$ — continuity and sign change</summary>

$C([a, b])$ is the space of functions continuous on the closed interval $[a, b]$; no derivative is needed. The strict inequality $f(a) f(b) < 0$ means the endpoints have opposite signs, forcing at least one root into the open interval $(a, b)$.

</details>

<details class="nb-fold" markdown="1">
<summary>$[a<em>k, b</em>k]$ and $f(a<em>k) f(b</em>k) \le 0$ — nested brackets</summary>

The brackets form a nested chain $[a, b] = [a_0, b_0] \supset [a_1, b_1] \supset \dots$ whose widths halve every step. Using $\le 0$ rather than $< 0$ handles the edge case where a midpoint lands exactly on a root, giving $f(a_k) f(b_k) = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$m<em>k$ vs $\lvert m</em>k - x^* \rvert$ — midpoint estimate vs error bound</summary>

Because both $x^*$ and the midpoint $m_k = (a_k + b_k)/2$ lie inside $[a_k, b_k]$, $\lvert m_k - x^* \rvert$ is at most $(b_k - a_k)/2$. The true error $\lvert m_k - x^* \rvert$ can jump up on an individual step even though the half-width bound shrinks strictly.

</details>

<details class="nb-fold" markdown="1">
<summary>$\tau$ and $k$ — width tolerance and step count</summary>

$\tau > 0$ bounds the bracket width $b_k - a_k$ in the units of $x$, not the function value $\lvert f(m_k) \rvert$. Because every step halves the width independently of $f$, the integer $k$ is known before running a single iteration.

</details>

</details>

</details>

Take $f(x) = x^2 - 2$ on $[1, 2]$. $f$ is continuous and $f(1) = -1 < 0 < 2 = f(2)$,
so a root lies between (the intermediate value theorem). The midpoint gives
$f(1.5) = 0.25 > 0$, so the root is in $[1, 1.5]$. Repeat.

Each step keeps the half whose ends differ in sign, so the root never leaves the
bracket. After $k$ halvings the width is $(b - a)/2^k$, and making it at most a
tolerance $\tau$ takes

$$
k = \left\lceil \log_2 \frac{b - a}{\tau} \right\rceil
$$

steps, whatever $f$ is. That is linear convergence with ratio $\tfrac12$: one binary
digit per step, or $\log_{10} 2 \approx 0.30$ decimal digits, about 3.3 steps per
digit. The price of the guarantee is that bisection reads only the *sign* of $f$,
never its size.

$\tau = 10^{-10}$ needs $k = 34$ halvings. They leave the bracket $[1.4142135623260401,\ 1.4142135623842478]$ of width 5.82e-11; its midpoint is 1.8e-11 from $\sqrt2$.

The error itself is not monotone: 0.086 at step 0, 0.164 at step 1. The ratio of successive errors, M01's raw material, wanders from 0.006 to 82.5 over this run. Only the bound halves cleanly, so bisection's order is read from the bound: 1, with ratio $\tfrac12$.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="error against halvings k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">8.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">17</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">25.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">34</text><line x1="74" y1="231.7" x2="538" y2="231.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="235.7" text-anchor="end" font-size="13" class="text-ink">10⁻¹¹</text><line x1="74" y1="179.4" x2="538" y2="179.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="183.4" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="127.1" x2="538" y2="127.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="131.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁵</text><line x1="74" y1="74.8" x2="538" y2="74.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="78.8" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><polyline points="74.0,45.1 87.6,50.4 101.3,55.6 114.9,60.9 128.6,66.1 142.2,71.4 155.9,76.6 169.5,81.9 183.2,87.1 196.8,92.4 210.5,97.6 224.1,102.9 237.8,108.1 251.4,113.4 265.1,118.6 278.7,123.9 292.4,129.1 306.0,134.4 319.6,139.6 333.3,144.9 346.9,150.1 360.6,155.4 374.2,160.6 387.9,165.9 401.5,171.1 415.2,176.4 428.8,181.6 442.5,186.9 456.1,192.1 469.8,197.4 483.4,202.6 497.1,207.8 510.7,213.1 524.4,218.3 538.0,223.6" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">bound: half the bracket</text><polyline points="74.0,58.5 87.6,53.6 101.3,64.4 114.9,68.4 128.6,76.5 142.2,76.8 155.9,106.5 169.5,82.2 183.2,87.7 196.8,93.7 210.5,100.4 224.1,110.2 237.8,119.0 251.4,118.3 265.1,141.3 278.7,124.7 292.4,130.8 306.0,138.2 319.6,151.8 333.3,148.7 346.9,162.3 360.6,159.2 374.2,172.7 387.9,169.8 401.5,183.8 415.2,179.9 428.8,192.1 442.5,192.1 456.1,230.9 469.8,197.4 483.4,202.8 497.1,208.2 510.7,213.9 524.4,220.0 538.0,227.3" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="296" y1="16" x2="318" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="324" y="20" font-size="13" class="text-ink">|midpoint − √2|</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">halvings k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">error</text></svg>
</div>

<details class="nb-breaks" markdown="1">
<summary>When bisection breaks</summary>

- **Assumes:** $f$ is continuous on $[a, b]$ and $f(a)$, $f(b)$ have opposite signs
- **When it fails:** a root of even multiplicity has no sign change, so no bracket exists; at a pole ($1/x$ on $[-1, 1]$) the bracket shrinks onto the pole and reports it as a root
- **Check:** evaluate $|f|$ at the returned point: at a pole it grows as the bracket shrinks

</details>

## 2. Newton: the tangent, and a squared error

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f \in C^2(\mathbb{R})$ with a simple root $x^*$ ($f(x^*) = 0$, $f'(x^*) \ne 0$) and a start $x_0 \in \mathbb{R}$, find iterates $(x_k)_{k \in \mathbb{N}} \subset \mathbb{R}$ with $x_k \to x^*$, and the order $p$ and constant $C$ such that $\lvert e_{k+1} \rvert \approx C \lvert e_k \rvert^p$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $C^2(\mathbb{R})$ | the function whose root we seek; here $x^2 - 2$ |
| $f'$ | $C^1(\mathbb{R})$ | its derivative; here $2x$ |
| $x^*$ | $\mathbb{R}$ | the simple root; here $\sqrt2$ |
| $x_k$ | $\mathbb{R}$ | the $k$-th iterate; $x_0 = 1$ |
| $k$ | $\mathbb{N}$ | the iteration index |
| $e_k$ | $\mathbb{R}$ | the error $x_k - x^*$ |
| $\xi$ | $\mathbb{R}$ | a point between $x_k$ and $x^*$, from Taylor's theorem |
| $p$ | $(0, \infty)$ | the order (an unknown) |
| $C$ | $[0, \infty)$ | the asymptotic constant (an unknown) |
| $s_k$ | $[0, \infty)$ | the step $\lvert x_{k+1} - x_k \rvert$, a stand-in for $\lvert e_k \rvert$ |
| $\delta$ | $\mathbb{R}$ | the relative error in the derivative: the solver uses $(1 + \delta) f'$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Given $f \in C^2(\mathbb{R})$, its derivative $f' \in C^1(\mathbb{R})$, and a starting value $x_0 \in \mathbb{R}$, each iterate $x_k$ produces $x_{k+1}$ from the zero of the tangent line at $(x_k, f(x_k))$, generating errors $e_k = x_k - x^*$ in the units of $x$. Taylor's theorem at $x_k$ with remainder point $\xi$ between $x_k$ and $x^*$ links $e_{k+1}$ to $e_k$ and determines the unknown order $p$ and asymptotic constant $C$ in $\lvert e_{k+1} \rvert \approx C \lvert e_k \rvert^p$. When $x^*$ is unknown, the observable step $s_k = \lvert x_{k+1} - x_k \rvert$ stands in for $\lvert e_k \rvert$, and the dimensionless perturbation $\delta$ tests how an inexact derivative affects that rate.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$x^*$ — simple root ($f(x^*) = 0$, $f&#x27;(x^*) \ne 0$)</summary>

A root is simple when the graph crosses the axis with non-zero slope, so $f'(x^*) \ne 0$. Requiring $f \in C^2(\mathbb{R})$ keeps $f'$ and $f''$ continuous near $x^*$, ensuring division by $f'(x_k)$ stays well-defined close to the root.

</details>

<details class="nb-fold" markdown="1">
<summary>$e<em>k$ vs $s</em>k$ — true error vs observable step</summary>

$e_k = x_k - x^*$ is signed and requires knowing $x^*$, whereas $s_k = \lvert x_{k+1} - x_k \rvert$ is non-negative and computed purely from consecutive iterates. Both share the units of $x$, and $s_k$ replaces $\lvert e_k \rvert$ when measuring $p$ without an exact root.

</details>

<details class="nb-fold" markdown="1">
<summary>$\xi$ — Taylor remainder point</summary>

$\xi$ is an unspecified real number strictly between $x_k$ and $x^*$ supplied by Taylor's theorem, and it changes at every step $k$. Only the fact that $\xi \to x^*$ as $x_k \to x^*$ is needed.

</details>

<details class="nb-fold" markdown="1">
<summary>$p$ and $C$ — iteration order and asymptotic constant</summary>

Unlike M01 §3's step-size error $C h^p$, here error decays from one iterate to the next via $\lvert e_{k+1} \rvert \approx C \lvert e_k \rvert^p$. The order $p > 0$ is dimensionless, while $C$ carries units of $x^{1-p}$ so both sides have the units of $x$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\delta$ — relative error in $f&#x27;$</summary>

$\delta$ is dimensionless and models replacing $f'(x_k)$ with $(1 + \delta) f'(x_k)$, as from a finite-difference derivative or a coding slip. Setting $\delta = 0$ recovers exact Newton; $\delta = -1$ would zero out the denominator.

</details>

</details>

</details>

Bisection ignores the size of $f$. At $x_0 = 1$, $f(1) = -1$ and $f'(1) = 2$: the curve is
one unit below the axis and climbing at slope 2, so the straight line that matches it there
reaches zero half a unit to the right, at 1.5. That line is the tangent

$$
y = f(x_k) + f'(x_k)(x - x_k),
$$

and setting $y = 0$ gives **Newton's step**

$$
x_{k+1} = x_k - \frac{f(x_k)}{f'(x_k)}.
$$

**Why it is fast.** Write $e_k = x_k - x^*$. Taylor's theorem about $x_k$, evaluated at the
root, gives $0 = f(x_k) - f'(x_k)\, e_k + \tfrac12 f''(\xi)\, e_k^2$ for some $\xi$ between
$x_k$ and $x^*$. Divide by $f'(x_k)$ and subtract from the step:

$$
e_{k+1} = \frac{f''(\xi)}{2 f'(x_k)}\, e_k^2 \;\longrightarrow\; \frac{f''(x^*)}{2 f'(x^*)}\, e_k^2 .
$$

For $x^2 - 2$ the constant is $2 / (2 \cdot 2\sqrt2) = 1/(2\sqrt2)$.

**Measuring the order of an iteration.** If $e_{k+1} \approx C e_k^p$, then
$\log e_{k+1} = \log C + p \log e_k$; subtract the same line one step earlier and $C$ goes:

$$
p \approx \frac{\log (e_{k+1} / e_k)}{\log (e_k / e_{k-1})}.
$$

This is M01 §3 with the iteration count in place of halving $h$. With no exact root, use the
steps $s_k = |x_{k+1} - x_k|$ in place of $e_k$, as M01 §4 used differences between runs.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-1b43e284d4" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|x_k − √2| against step k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">12.5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">25</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">37.5</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">50</text><line x1="74" y1="235.1" x2="538" y2="235.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="239.1" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="186.4" x2="538" y2="186.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="190.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="137.8" x2="538" y2="137.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="141.8" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="89.1" x2="538" y2="89.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="93.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="40.5" x2="538" y2="40.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="44.5" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,53.5 83.3,50.0 92.6,57.6 101.8,60.3 111.1,66.0 120.4,66.2 129.7,87.0 139.0,70.0 148.2,73.9 157.5,78.0 166.8,82.7 176.1,89.5 185.4,95.7 194.6,95.1 203.9,111.2 213.2,99.6 222.5,103.9 231.8,109.1 241.0,118.5 250.3,116.4 259.6,125.9 268.9,123.7 278.2,133.1 287.4,131.1 296.7,140.8 306.0,138.2 315.3,146.7 324.6,146.6 333.8,173.7 343.1,150.4 352.4,154.1 361.7,157.9 371.0,161.8 380.2,166.1 389.5,171.2 398.8,180.0 408.1,179.3 417.4,194.0 426.6,184.0 435.9,188.5 445.2,194.5 454.5,210.1 463.8,198.5 473.0,202.7 482.3,207.9 491.6,217.3 500.9,215.3 510.2,225.1 519.4,222.4 528.7,230.9 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">bisection</text><polyline points="74.0,45.1 83.3,53.5 92.6,72.2 101.8,109.5 111.1,184.0" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="184" y1="16" x2="206" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="212" y="20" font-size="13" class="text-ink">Newton</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|x_k − √2|</text></svg>
</div>

<!-- table:cards -->

| k | x_k | e_k | e_k / e_(k-1)^2 | order from errors | order from steps |
| --- | --- | --- | --- | --- | --- |
| 0 | 1.000000000000000 | 4.14e-01 |  |  |  |
| 1 | 1.500000000000000 | 8.58e-02 | 0.5000 |  |  |
| 2 | 1.416666666666667 | 2.45e-03 | 0.3333 | 2.258 | 1.968 |
| 3 | 1.414215686274510 | 2.12e-06 | 0.3529 | 1.984 | 2.000 |
| 4 | 1.414213562374690 | 1.59e-12 | 0.3535 | 2.000 | 2.000 |
| 5 | 1.414213562373095 | 0.00e+00 |  |  |  |
| 6 | 1.414213562373095 | 2.22e-16 |  |  |  |
| 7 | 1.414213562373095 | 0.00e+00 |  |  |  |

Newton is within $10^{-15}$ after **5 steps**. After the first row, taken from a distant start, the ratio column climbs to the predicted $1/(2\sqrt2) = 0.3536$ from below: $\xi$ is still travelling towards the root on the early steps. The observed order reads 2 within three rows, and the order from steps agrees with no root in hand. The last rows sit on the round-off floor (M01 §5): an error of 0 or one spacing, where an order means nothing; the chart stops a run at its first exact zero, which a log axis cannot show. Bisection's points scatter under §1's bound, which falls by a factor of 2 per step.

</details>

</div>

**A derivative that is slightly wrong.** Multiply $f'$ by $(1 + \delta)$, as a coding
slip or a difference quotient does. Near the root $f(x_k) \approx f'(x^*)\, e_k$, so the
step removes $e_k / (1 + \delta)$ and leaves

$$
e_{k+1} \approx \frac{\delta}{1 + \delta}\, e_k .
$$

The order falls to 1. The limit does not move: the step is still zero only where
$f$ is. Choose $\delta$ and watch the ratio column settle.

<!-- table:cards -->

| k | e_k | e_k / e_(k-1) | observed order |
| --- | --- | --- | --- |
| 0 | 4.14e-01 |  |  |
| 1 | 4.03e-02 | 0.0974 |  |
| 2 | 4.17e-03 | 0.1035 | 0.974 |
| 3 | 3.85e-04 | 0.0922 | 1.051 |
| 4 | 3.51e-05 | 0.0910 | 1.006 |
| 5 | 3.19e-06 | 0.0909 | 1.001 |
| 6 | 2.90e-07 | 0.0909 | 1.000 |
| 7 | 2.63e-08 | 0.0909 | 1.000 |
| 8 | 2.39e-09 | 0.0909 | 1.000 |
| 9 | 2.18e-10 | 0.0909 | 1.000 |
| 10 | 1.98e-11 | 0.0909 | 1.000 |
| 11 | 1.80e-12 | 0.0909 | 1.000 |

Predicted ratio $\delta/(1+\delta) = 0.0909$; the last ratio above $10^{-13}$ in the table, row 11, is 0.0909. A factor near $10^{-8}$ is too small to see before the floor, which is why a difference-quotient Jacobian is usually harmless. A factor of 0.1 is a linear method dressed as Newton.

<details class="nb-breaks" markdown="1">
<summary>When Newton's quadratic rate breaks</summary>

- **Assumes:** the root is simple and $f'$ is the true derivative at each iterate
- **When it fails:** a derivative with relative error $\delta$ still converges to the root, but linearly, with ratio $\delta / (1 + \delta)$
- **Check:** the observed order from successive errors or steps should read 2; check $f'$ against a central difference (M01 §3) before blaming the start

</details>

## 3. Far from the root: basins, cycles and divergence

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a differentiable $f : \mathbb{R} \to \mathbb{R}$ with roots $Z = f^{-1}(0)$, and a start $x_0 \in \mathbb{R}$, find whether the Newton sequence $x_{k+1} = N(x_k)$ converges, and to which root; that is, find the basin $B(r) = \{x_0 \in \mathbb{R} : x_k \to r\}$ of each $r \in Z$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $\mathbb{R} \to \mathbb{R}$ | here $x^3 - x$; later $x^3 - 2x + 2$ and $\arctan x$ |
| $Z$ | $\subset \mathbb{R}$ | the roots of $f$; for $x^3 - x$, $\{-1, 0, 1\}$ |
| $N$ | $\{x : f'(x) \ne 0\} \to \mathbb{R}$ | the Newton map $x - f(x)/f'(x)$ |
| $x_0$ | $[-2, 2]$ | the start; the slider sets it |
| $x_k$ | $\mathbb{R}$ | the $k$-th iterate, $N$ applied $k$ times to $x_0$ |
| $B(r)$ | $\subset \mathbb{R}$ | the basin of attraction of the root $r$ (the unknown) |
| $x_c$ | $(1, 2)$ | for $\arctan x$: the start that $N$ maps to $-x_c$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

A differentiable map $f : \mathbb{R} \to \mathbb{R}$ defines both its zero set $Z = f^{-1}(0)$ and the Newton iteration map $N(x) = x - f(x)/f'(x)$ wherever $f'(x) \ne 0$. Choosing a start $x_0 \in [-2, 2]$ and applying $N$ repeatedly generates the sequence $x_k = N^k(x_0)$ in the units of $x$. Classifying starts by their limit divides $\mathbb{R}$ into the unknown basins of attraction $B(r)$ for each $r \in Z$, alongside starts that hit $f'(x) = 0$, cycle (such as $\pm x_c$ for $\arctan x$), or diverge.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$Z = f^{-1}(0)$ — zero set (pre-image of $0$)</summary>

$f^{-1}(0)$ means the pre-image $\{x \in \mathbb{R} : f(x) = 0\}$, not an inverse function of $f$. Every root $r \in Z$ with $f'(r) \ne 0$ is a fixed point of $N$, because $N(r) = r - 0/f'(r) = r$.

</details>

<details class="nb-fold" markdown="1">
<summary>$N : \{x : f&#x27;(x) \ne 0\} \to \mathbb{R}$ — the Newton map and its domain</summary>

$N$ is undefined at stationary points where $f'(x) = 0$, because a horizontal tangent never meets the axis. Iterating $N$ composes it with itself ($x_1 = N(x_0)$, $x_2 = N(N(x_0))$, …) as long as no iterate lands where $f' = 0$.

</details>

<details class="nb-fold" markdown="1">
<summary>$B(r)$ — basin of attraction</summary>

For each root $r \in Z$, $B(r)$ collects every start $x_0 \in \mathbb{R}$ whose iterates $x_k$ converge to $r$. Basins of distinct roots cannot overlap, and their union need not cover all of $\mathbb{R}$ because some starts fail to converge.

</details>

<details class="nb-fold" markdown="1">
<summary>$x_c$ — symmetric 2-cycle threshold for $\arctan x$</summary>

For the odd function $f(x) = \arctan x$, $x_c \in (1, 2)$ is the positive start satisfying $N(x_c) = -x_c$; by symmetry $N(-x_c) = x_c$, so starting at $x_c$ bounces between $x_c$ and $-x_c$ forever. It marks a boundary between different long-term behaviours of $N$ on $\arctan x$.

</details>

</details>

</details>

§2's rate is local: it needs $x_k$ and $\xi$ near $x^*$. Far away the tangent can
point anywhere. Take $f(x) = x^3 - x$, with roots $-1$, 0 and 1. Each root has a
**basin of attraction**, the set of starts from which Newton reaches it.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-9a9102c700" data-nb-payload="{&quot;id&quot;:&quot;pred-9a9102c700&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m02 §3&quot;}" markdown="1">

**Predict first.** Newton on $f(x) = x^3 - x$ (roots $-1$, $0$, $1$) starts at $x_0 = 0.5$, halfway between the roots 0 and 1. It converges to

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-9a9102c700" value="0"><span>the root at 0</span></label>
  <label class="nb-option"><input type="radio" name="pred-9a9102c700" value="1"><span>none: it cycles or diverges</span></label>
  <label class="nb-option"><input type="radio" name="pred-9a9102c700" value="2"><span>the root at −1</span></label>
  <label class="nb-option"><input type="radio" name="pred-9a9102c700" value="3"><span>the root at 1</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Nearest is not what decides it. The tangent at 0.5 is shallow, so its crossing is far from 0.5.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Some starts do: near $\pm 1/\sqrt5$ Newton maps $x$ to $-x$. From 0.5 it lands on a root in one step.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$f(0.5) = -0.375$, $f'(0.5) = -0.25$, so the step is $-1.5$ and lands exactly on $-1$. The basin of $-1$ reaches across the other two roots.

</div>
<div class="nb-why" data-nb-opt="3" hidden markdown="1">

Moving towards the root on the side the curve bends away from is intuition for a convex curve. Here $f'(0.5) < 0$ and the step goes left.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the root at −1.** $f(0.5) = -0.375$, $f'(0.5) = -0.25$, so the step is $-1.5$ and lands exactly on $-1$. The basin of $-1$ reaches across the other two roots.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-9a9102c700" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="f(x) = x³ − x against start x0"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-2</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-1</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">-3.26</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">-1.63</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">8.88e-16</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">1.63</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">3.26</text><polyline points="113.4,230.9 115.8,226.3 118.1,221.8 120.4,217.5 122.7,213.3 125.0,209.3 127.4,205.3 129.7,201.5 132.0,197.7 134.3,194.1 136.6,190.6 139.0,187.3 141.3,184.0 143.6,180.8 145.9,177.8 148.2,174.8 150.6,172.0 152.9,169.2 155.2,166.6 157.5,164.0 159.8,161.6 162.2,159.2 164.5,157.0 166.8,154.8 169.1,152.8 171.4,150.8 173.8,148.9 176.1,147.1 178.4,145.4 180.7,143.7 183.0,142.2 185.4,140.7 187.7,139.3 190.0,138.0 192.3,136.8 194.6,135.6 197.0,134.5 199.3,133.5 201.6,132.6 203.9,131.7 206.2,130.9 208.6,130.1 210.9,129.4 213.2,128.8 215.5,128.3 217.8,127.8 220.2,127.3 222.5,127.0 224.8,126.6 227.1,126.4 229.4,126.1 231.8,126.0 234.1,125.8 236.4,125.8 238.7,125.7 241.0,125.8 243.4,125.8 245.7,125.9 248.0,126.1 250.3,126.2 252.6,126.4 255.0,126.7 257.3,127.0 259.6,127.3 261.9,127.6 264.2,128.0 266.6,128.4 268.9,128.8 271.2,129.3 273.5,129.8 275.8,130.3 278.2,130.8 280.5,131.3 282.8,131.9 285.1,132.5 287.4,133.0 289.8,133.6 292.1,134.2 294.4,134.8 296.7,135.5 299.0,136.1 301.4,136.7 303.7,137.4 306.0,138.0 308.3,138.6 310.6,139.3 313.0,139.9 315.3,140.5 317.6,141.2 319.9,141.8 322.2,142.4 324.6,143.0 326.9,143.5 329.2,144.1 331.5,144.7 333.8,145.2 336.2,145.7 338.5,146.2 340.8,146.7 343.1,147.2 345.4,147.6 347.8,148.0 350.1,148.4 352.4,148.7 354.7,149.0 357.0,149.3 359.4,149.6 361.7,149.8 364.0,149.9 366.3,150.1 368.6,150.2 371.0,150.2 373.3,150.3 375.6,150.2 377.9,150.2 380.2,150.0 382.6,149.9 384.9,149.6 387.2,149.4 389.5,149.0 391.8,148.7 394.2,148.2 396.5,147.7 398.8,147.2 401.1,146.6 403.4,145.9 405.8,145.1 408.1,144.3 410.4,143.4 412.7,142.5 415.0,141.5 417.4,140.4 419.7,139.2 422.0,138.0 424.3,136.7 426.6,135.3 429.0,133.8 431.3,132.3 433.6,130.6 435.9,128.9 438.2,127.1 440.6,125.2 442.9,123.2 445.2,121.2 447.5,119.0 449.8,116.8 452.2,114.4 454.5,112.0 456.8,109.4 459.1,106.8 461.4,104.0 463.8,101.2 466.1,98.2 468.4,95.2 470.7,92.0 473.0,88.7 475.4,85.4 477.7,81.9 480.0,78.3 482.3,74.5 484.6,70.7 487.0,66.7 489.3,62.7 491.6,58.5 493.9,54.2 496.2,49.7 498.6,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">series</text><polyline points="74.0,220.8 74.6,220.8 75.2,220.8 75.7,220.8 76.3,220.8 76.9,220.8 77.5,220.8 78.1,220.8 78.6,220.8 79.2,220.8 79.8,220.8 80.4,220.8 81.0,220.8 81.5,220.8 82.1,220.8 82.7,220.8 83.3,220.8 83.9,220.8 84.4,220.8 85.0,220.8 85.6,220.8 86.2,220.8 86.8,220.8 87.3,220.8 87.9,220.8 88.5,220.8 89.1,220.8 89.7,220.8 90.2,220.8 90.8,220.8 91.4,220.8 92.0,220.8 92.6,220.8 93.1,220.8 93.7,220.8 94.3,220.8 94.9,220.8 95.5,220.8 96.0,220.8 96.6,220.8 97.2,220.8 97.8,220.8 98.4,220.8 98.9,220.8 99.5,220.8 100.1,220.8 100.7,220.8 101.3,220.8 101.8,220.8 102.4,220.8 103.0,220.8 103.6,220.8 104.2,220.8 104.7,220.8 105.3,220.8 105.9,220.8 106.5,220.8 107.1,220.8 107.6,220.8 108.2,220.8 108.8,220.8 109.4,220.8 110.0,220.8 110.5,220.8 111.1,220.8 111.7,220.8 112.3,220.8 112.9,220.8 113.4,220.8 114.0,220.8 114.6,220.8 115.2,220.8 115.8,220.8 116.3,220.8 116.9,220.8 117.5,220.8 118.1,220.8 118.7,220.8 119.2,220.8 119.8,220.8 120.4,220.8 121.0,220.8 121.6,220.8 122.1,220.8 122.7,220.8 123.3,220.8 123.9,220.8 124.5,220.8 125.0,220.8 125.6,220.8 126.2,220.8 126.8,220.8 127.4,220.8 127.9,220.8 128.5,220.8 129.1,220.8 129.7,220.8 130.3,220.8 130.8,220.8 131.4,220.8 132.0,220.8 132.6,220.8 133.2,220.8 133.7,220.8 134.3,220.8 134.9,220.8 135.5,220.8 136.1,220.8 136.6,220.8 137.2,220.8 137.8,220.8 138.4,220.8 139.0,220.8 139.5,220.8 140.1,220.8 140.7,220.8 141.3,220.8 141.9,220.8 142.4,220.8 143.0,220.8 143.6,220.8 144.2,220.8 144.8,220.8 145.3,220.8 145.9,220.8 146.5,220.8 147.1,220.8 147.7,220.8 148.2,220.8 148.8,220.8 149.4,220.8 150.0,220.8 150.6,220.8 151.1,220.8 151.7,220.8 152.3,220.8 152.9,220.8 153.5,220.8 154.0,220.8 154.6,220.8 155.2,220.8 155.8,220.8 156.4,220.8 156.9,220.8 157.5,220.8 158.1,220.8 158.7,220.8 159.3,220.8 159.8,220.8 160.4,220.8 161.0,220.8 161.6,220.8 162.2,220.8 162.7,220.8 163.3,220.8 163.9,220.8 164.5,220.8 165.1,220.8 165.6,220.8 166.2,220.8 166.8,220.8 167.4,220.8 168.0,220.8 168.5,220.8 169.1,220.8 169.7,220.8 170.3,220.8 170.9,220.8 171.4,220.8 172.0,220.8 172.6,220.8 173.2,220.8 173.8,220.8 174.3,220.8 174.9,220.8 175.5,220.8 176.1,220.8 176.7,220.8 177.2,220.8 177.8,220.8 178.4,220.8 179.0,220.8 179.6,220.8 180.1,220.8 180.7,220.8 181.3,220.8 181.9,220.8 182.5,220.8 183.0,220.8 183.6,220.8 184.2,220.8 184.8,220.8 185.4,220.8 185.9,220.8 186.5,220.8 187.1,220.8 187.7,220.8 188.3,220.8 188.8,220.8 189.4,220.8 190.0,220.8 190.6,220.8 191.2,220.8 191.7,220.8 192.3,220.8 192.9,220.8 193.5,220.8 194.1,220.8 194.6,220.8 195.2,220.8 195.8,220.8 196.4,220.8 197.0,220.8 197.5,220.8 198.1,220.8 198.7,220.8 199.3,220.8 199.9,220.8 200.4,220.8 201.0,220.8 201.6,220.8 202.2,220.8 202.8,220.8 203.3,220.8 203.9,220.8 204.5,220.8 205.1,220.8 205.7,220.8 206.2,220.8 206.8,220.8 207.4,220.8 208.0,220.8 208.6,220.8 209.1,220.8 209.7,220.8 210.3,220.8 210.9,220.8 211.5,220.8 212.0,220.8 212.6,220.8 213.2,220.8 213.8,220.8 214.4,220.8 214.9,220.8 215.5,220.8 216.1,220.8 216.7,220.8 217.3,220.8 217.8,220.8 218.4,220.8 219.0,220.8 219.6,220.8 220.2,220.8 220.7,220.8 221.3,220.8 221.9,220.8 222.5,220.8 223.1,220.8 223.6,220.8 224.2,220.8 224.8,220.8 225.4,220.8 226.0,220.8 226.5,220.8 227.1,220.8 227.7,220.8 228.3,220.8 228.9,220.8 229.4,220.8 230.0,220.8 230.6,220.8 231.2,220.8 231.8,220.8 232.3,220.8 232.9,220.8 233.5,220.8 234.1,220.8 234.7,220.8 235.2,220.8 235.8,220.8 236.4,220.8 237.0,220.8 237.6,220.8 238.1,220.8 238.7,220.8 252.1,220.8 252.6,220.8 253.2,220.8 358.2,220.8 360.5,220.8 361.1,220.8 361.7,220.8 362.3,220.8 362.8,220.8 363.4,220.8 364.0,220.8 364.6,220.8 365.2,220.8 365.7,220.8 366.3,220.8 366.9,220.8 367.5,220.8 368.1,220.8 368.6,220.8 369.2,220.8 369.8,220.8 370.4,220.8 371.0,220.8 371.5,220.8 372.1,220.8 372.7,220.8" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="160" y1="16" x2="182" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="188" y="20" font-size="13" class="text-ink">-1</text><polyline points="239.3,220.8 239.9,220.8 240.5,220.8 241.0,220.8 241.6,220.8 242.2,220.8 242.8,220.8 243.4,220.8 243.9,220.8 244.5,220.8 245.1,220.8 245.7,220.8 246.3,220.8 246.8,220.8 247.4,220.8 248.0,220.8 248.6,220.8 249.2,220.8 249.7,220.8 250.3,220.8 250.9,220.8 251.5,220.8 253.8,220.8 358.8,220.8 359.4,220.8 359.9,220.8 373.3,220.8 373.9,220.8 374.4,220.8 375.0,220.8 375.6,220.8 376.2,220.8 376.8,220.8 377.3,220.8 377.9,220.8 378.5,220.8 379.1,220.8 379.7,220.8 380.2,220.8 380.8,220.8 381.4,220.8 382.0,220.8 382.6,220.8 383.1,220.8 383.7,220.8 384.3,220.8 384.9,220.8 385.5,220.8 386.0,220.8 386.6,220.8 387.2,220.8 387.8,220.8 388.4,220.8 388.9,220.8 389.5,220.8 390.1,220.8 390.7,220.8 391.3,220.8 391.8,220.8 392.4,220.8 393.0,220.8 393.6,220.8 394.2,220.8 394.7,220.8 395.3,220.8 395.9,220.8 396.5,220.8 397.1,220.8 397.6,220.8 398.2,220.8 398.8,220.8 399.4,220.8 400.0,220.8 400.5,220.8 401.1,220.8 401.7,220.8 402.3,220.8 402.9,220.8 403.4,220.8 404.0,220.8 404.6,220.8 405.2,220.8 405.8,220.8 406.3,220.8 406.9,220.8 407.5,220.8 408.1,220.8 408.7,220.8 409.2,220.8 409.8,220.8 410.4,220.8 411.0,220.8 411.6,220.8 412.1,220.8 412.7,220.8 413.3,220.8 413.9,220.8 414.5,220.8 415.0,220.8 415.6,220.8 416.2,220.8 416.8,220.8 417.4,220.8 417.9,220.8 418.5,220.8 419.1,220.8 419.7,220.8 420.3,220.8 420.8,220.8 421.4,220.8 422.0,220.8 422.6,220.8 423.2,220.8 423.7,220.8 424.3,220.8 424.9,220.8 425.5,220.8 426.1,220.8 426.6,220.8 427.2,220.8 427.8,220.8 428.4,220.8 429.0,220.8 429.5,220.8 430.1,220.8 430.7,220.8 431.3,220.8 431.9,220.8 432.4,220.8 433.0,220.8 433.6,220.8 434.2,220.8 434.8,220.8 435.3,220.8 435.9,220.8 436.5,220.8 437.1,220.8 437.7,220.8 438.2,220.8 438.8,220.8 439.4,220.8 440.0,220.8 440.6,220.8 441.1,220.8 441.7,220.8 442.3,220.8 442.9,220.8 443.5,220.8 444.0,220.8 444.6,220.8 445.2,220.8 445.8,220.8 446.4,220.8 446.9,220.8 447.5,220.8 448.1,220.8 448.7,220.8 449.3,220.8 449.8,220.8 450.4,220.8 451.0,220.8 451.6,220.8 452.2,220.8 452.7,220.8 453.3,220.8 453.9,220.8 454.5,220.8 455.1,220.8 455.6,220.8 456.2,220.8 456.8,220.8 457.4,220.8 458.0,220.8 458.5,220.8 459.1,220.8 459.7,220.8 460.3,220.8 460.9,220.8 461.4,220.8 462.0,220.8 462.6,220.8 463.2,220.8 463.8,220.8 464.3,220.8 464.9,220.8 465.5,220.8 466.1,220.8 466.7,220.8 467.2,220.8 467.8,220.8 468.4,220.8 469.0,220.8 469.6,220.8 470.1,220.8 470.7,220.8 471.3,220.8 471.9,220.8 472.5,220.8 473.0,220.8 473.6,220.8 474.2,220.8 474.8,220.8 475.4,220.8 475.9,220.8 476.5,220.8 477.1,220.8 477.7,220.8 478.3,220.8 478.8,220.8 479.4,220.8 480.0,220.8 480.6,220.8 481.2,220.8 481.7,220.8 482.3,220.8 482.9,220.8 483.5,220.8 484.1,220.8 484.6,220.8 485.2,220.8 485.8,220.8 486.4,220.8 487.0,220.8 487.5,220.8 488.1,220.8 488.7,220.8 489.3,220.8 489.9,220.8 490.4,220.8 491.0,220.8 491.6,220.8 492.2,220.8 492.8,220.8 493.3,220.8 493.9,220.8 494.5,220.8 495.1,220.8 495.7,220.8 496.2,220.8 496.8,220.8 497.4,220.8 498.0,220.8 498.6,220.8 499.1,220.8 499.7,220.8 500.3,220.8 500.9,220.8 501.5,220.8 502.0,220.8 502.6,220.8 503.2,220.8 503.8,220.8 504.4,220.8 504.9,220.8 505.5,220.8 506.1,220.8 506.7,220.8 507.3,220.8 507.8,220.8 508.4,220.8 509.0,220.8 509.6,220.8 510.2,220.8 510.7,220.8 511.3,220.8 511.9,220.8 512.5,220.8 513.1,220.8 513.6,220.8 514.2,220.8 514.8,220.8 515.4,220.8 516.0,220.8 516.5,220.8 517.1,220.8 517.7,220.8 518.3,220.8 518.9,220.8 519.4,220.8 520.0,220.8 520.6,220.8 521.2,220.8 521.8,220.8 522.3,220.8 522.9,220.8 523.5,220.8 524.1,220.8 524.7,220.8 525.2,220.8 525.8,220.8 526.4,220.8 527.0,220.8 527.6,220.8 528.1,220.8 528.7,220.8 529.3,220.8 529.9,220.8 530.5,220.8 531.0,220.8 531.6,220.8 532.2,220.8 532.8,220.8 533.4,220.8 533.9,220.8 534.5,220.8 535.1,220.8 535.7,220.8 536.3,220.8 536.8,220.8 537.4,220.8 538.0,220.8" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="214" y1="16" x2="236" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="242" y="20" font-size="13" class="text-ink">1</text><polyline points="254.4,220.8 255.0,220.8 255.5,220.8 256.1,220.8 256.7,220.8 257.3,220.8 257.9,220.8 258.4,220.8 259.0,220.8 259.6,220.8 260.2,220.8 260.8,220.8 261.3,220.8 261.9,220.8 262.5,220.8 263.1,220.8 263.7,220.8 264.2,220.8 264.8,220.8 265.4,220.8 266.0,220.8 266.6,220.8 267.1,220.8 267.7,220.8 268.3,220.8 268.9,220.8 269.5,220.8 270.0,220.8 270.6,220.8 271.2,220.8 271.8,220.8 272.4,220.8 272.9,220.8 273.5,220.8 274.1,220.8 274.7,220.8 275.3,220.8 275.8,220.8 276.4,220.8 277.0,220.8 277.6,220.8 278.2,220.8 278.7,220.8 279.3,220.8 279.9,220.8 280.5,220.8 281.1,220.8 281.6,220.8 282.2,220.8 282.8,220.8 283.4,220.8 284.0,220.8 284.5,220.8 285.1,220.8 285.7,220.8 286.3,220.8 286.9,220.8 287.4,220.8 288.0,220.8 288.6,220.8 289.2,220.8 289.8,220.8 290.3,220.8 290.9,220.8 291.5,220.8 292.1,220.8 292.7,220.8 293.2,220.8 293.8,220.8 294.4,220.8 295.0,220.8 295.6,220.8 296.1,220.8 296.7,220.8 297.3,220.8 297.9,220.8 298.5,220.8 299.0,220.8 299.6,220.8 300.2,220.8 300.8,220.8 301.4,220.8 301.9,220.8 302.5,220.8 303.1,220.8 303.7,220.8 304.3,220.8 304.8,220.8 305.4,220.8 306.0,220.8 306.6,220.8 307.2,220.8 307.7,220.8 308.3,220.8 308.9,220.8 309.5,220.8 310.1,220.8 310.6,220.8 311.2,220.8 311.8,220.8 312.4,220.8 313.0,220.8 313.5,220.8 314.1,220.8 314.7,220.8 315.3,220.8 315.9,220.8 316.4,220.8 317.0,220.8 317.6,220.8 318.2,220.8 318.8,220.8 319.3,220.8 319.9,220.8 320.5,220.8 321.1,220.8 321.7,220.8 322.2,220.8 322.8,220.8 323.4,220.8 324.0,220.8 324.6,220.8 325.1,220.8 325.7,220.8 326.3,220.8 326.9,220.8 327.5,220.8 328.0,220.8 328.6,220.8 329.2,220.8 329.8,220.8 330.4,220.8 330.9,220.8 331.5,220.8 332.1,220.8 332.7,220.8 333.3,220.8 333.8,220.8 334.4,220.8 335.0,220.8 335.6,220.8 336.2,220.8 336.7,220.8 337.3,220.8 337.9,220.8 338.5,220.8 339.1,220.8 339.6,220.8 340.2,220.8 340.8,220.8 341.4,220.8 342.0,220.8 342.5,220.8 343.1,220.8 343.7,220.8 344.3,220.8 344.9,220.8 345.4,220.8 346.0,220.8 346.6,220.8 347.2,220.8 347.8,220.8 348.3,220.8 348.9,220.8 349.5,220.8 350.1,220.8 350.7,220.8 351.2,220.8 351.8,220.8 352.4,220.8 353.0,220.8 353.6,220.8 354.1,220.8 354.7,220.8 355.3,220.8 355.9,220.8 356.5,220.8 357.0,220.8 357.6,220.8" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="260" y1="16" x2="282" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="288" y="20" font-size="13" class="text-ink">0</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">start x0</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">f(x) = x³ − x</text></svg>
</div>

The strip colours each of 801 starts by the root it reaches: 311 reach $-1$, 179 reach 0, 311 reach 1, 0 none. Between $1/\sqrt5 \approx 0.447$, where Newton maps $x$ to $-x$ (a 2-cycle), and $1/\sqrt3 \approx 0.577$, where $f' = 0$, the basins interleave in ever thinner bands, and the same happens on the negative side. A start there is a coin toss.

</details>

</div>

<!-- table:cards -->

| k | x_k | f(x_k) |
| --- | --- | --- |
| 0 | 0.5500000000 | -3.84e-01 |
| 1 | -3.5972972973 | -4.30e+01 |
| 2 | -2.4616062888 | -1.25e+01 |
| 3 | -1.7366012767 | -3.50e+00 |
| 4 | -1.3015994195 | -9.04e-01 |
| 5 | -1.0802832289 | -1.80e-01 |
| 6 | -1.0081450681 | -1.65e-02 |
| 7 | -1.0000976576 | -1.95e-04 |
| 8 | -1.0000000143 | -2.86e-08 |
| 9 | -1.0000000000 | -4.44e-16 |
| 10 | -1.0000000000 | 0.00e+00 |

**Cycles and divergence.** Newton on $x^3 - 2x + 2$ from 0 visits 0, 1, 0, 1, 0, 1: a 2-cycle that never converges, though a real root lies at -1.7693.

Newton on $\arctan x$ maps $x \mapsto x - (1 + x^2) \arctan x$. A start that maps to its own negative bounces for ever; it solves $2x = (1 + x^2) \arctan x$, and bisection (§1) on $[1, 2]$ gives $x_c = 1.3917452$. Inside $x_c$ the iterates shrink; outside they grow. From 1.5: 1.5, -1.694, 2.321, -5.114, 32.3, -1575. The residual $|\arctan x_k|$ climbs towards $\pi/2$ the whole time, which is the warning sign §6 acts on.

<details class="nb-breaks" markdown="1">
<summary>When Newton from a distant start breaks</summary>

- **Assumes:** $x_0$ lies in the basin of the root you want; the convergence theorem is local
- **When it fails:** the iterate lands on another root, cycles ($x^3 - 2x + 2$ from 0) or diverges ($\arctan x$ from beyond about 1.39)
- **Check:** $|f|$ should fall at every step; if it does not, damp the step (§6) or bracket the root first (§1)

</details>

## 4. Multiple roots: Newton goes linear

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f(x) = (x - x^*)^m g(x)$ with $g$ smooth, $g(x^*) \ne 0$ and $m \ge 1$ (a multiple root when $m \ge 2$), and Newton's iterates $x_k$ from $x_0$, find how $e_{k+1}$ depends on $e_k$ near $x^*$, and the limiting ratio $\rho$ where one exists.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $C^\infty(\mathbb{R})$ | here $(x - 1)^m (x + 2)$ |
| $x^*$ | $\mathbb{R}$ | the multiple root; here $1$ |
| $m$ | $\{1, 2, 3, 4\}$ | the multiplicity of $x^*$; the slider sets it |
| $g$ | $C^\infty(\mathbb{R})$ | the factor left after removing $(x - x^*)^m$; here $x + 2$ |
| $x_k$ | $\mathbb{R}$ | the $k$-th iterate; $x_0 = 2$ |
| $e_k$ | $\mathbb{R}$ | the error $x_k - x^*$ |
| $\rho$ | $[0, 1]$ | the limit of $\lvert e_{k+1} \rvert / \lvert e_k \rvert$ (the unknown) |
| $\epsilon$ | $\mathbb{F}$ | machine epsilon, $2^{-52}$, for the floor in the reveal |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Factoring $f \in C^\infty(\mathbb{R})$ near a root $x^*$ as $f(x) = (x - x^*)^m g(x)$ with $g(x^*) \ne 0$ separates the integer multiplicity $m$ from the non-vanishing smooth factor $g$. Running Newton from $x_0 = 2$ generates iterates $x_k$ and errors $e_k = x_k - x^*$ (in the units of $x$), whose dimensionless ratios $\lvert e_{k+1} \rvert / \lvert e_k \rvert$ determine the unknown limiting ratio $\rho \in [0, 1]$. Comparing exact behaviour against double-precision evaluation then shows how machine epsilon $\epsilon$ limits how close $x_k$ can get to $x^*$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$m$ and $g$ — multiplicity and the non-vanishing factor</summary>

$m \in \{1, 2, 3, 4\}$ is the highest power of $(x - x^*)$ dividing $f(x)$, and $g(x^*) \ne 0$ ensures no extra factor of $(x - x^*)$ is hidden inside $g$. When $m = 1$ the root is simple ($f'(x^*) \ne 0$); when $m \ge 2$ both $f(x^*)$ and $f'(x^*)$ vanish.

</details>

<details class="nb-fold" markdown="1">
<summary>$C^\infty(\mathbb{R})$ — infinitely differentiable functions</summary>

Polynomials such as $(x - 1)^m (x + 2)$ have continuous derivatives of all orders on $\mathbb{R}$, placing $f$ and $g$ in $C^\infty(\mathbb{R})$. This guarantees every derivative needed around $x^*$ exists and is continuous.

</details>

<details class="nb-fold" markdown="1">
<summary>$\rho \in [0, 1]$ — limiting error ratio</summary>

$\rho = \lim_{k \to \infty} \lvert e_{k+1} \rvert / \lvert e_k \rvert$ is dimensionless. A limit $\rho = 0$ means the step-to-step reduction factor shrinks to zero with the error (as at §2's simple root), whereas $0 < \rho < 1$ means each step multiplies the error by a constant factor $\rho$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\epsilon$ — floating-point floor near a multiple root</summary>

Although the iterates are analysed in $\mathbb{R}$, evaluating an expanded polynomial in doubles $\mathbb{F}$ adds rounding errors of size proportional to $\epsilon$. Because $(x - x^*)^m$ flattens near $x^*$, rounding noise can swamp $f(x)$ well before $\lvert e_k \rvert$ reaches $\epsilon$.

</details>

</details>

</details>

§2 divided by $f'(x^*)$. At a root where the curve touches the axis instead of
crossing it, $f'(x^*) = 0$ too. Take $f(x) = (x-1)^2(x+2)$, which touches zero at 1.

:::figure nb-m02-newton

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-6eb1b48481" data-nb-payload="{&quot;id&quot;:&quot;pred-6eb1b48481&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02 §4&quot;}" markdown="1">

**Predict first.** Newton on $f(x) = (x - 1)^2 (x + 2)$ from $x_0 = 2$. Close to the double root at 1, each step multiplies the error by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-6eb1b48481" value="0"><span>1/2</span></label>
  <label class="nb-option"><input type="radio" name="pred-6eb1b48481" value="1"><span>1/4</span></label>
  <label class="nb-option"><input type="radio" name="pred-6eb1b48481" value="2"><span>a factor that shrinks with the error, as at any root</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$f/f' \approx e_k/2$ at a double root, so each step removes half the error: linear convergence with ratio $(m-1)/m = \tfrac12$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That would need a factor $(m-1)/m$ with $m = 4/3$. Multiplicity is a whole number; for $m = 2$ the factor is $\tfrac12$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is the simple-root result, which divides by $f'(x^*)$. Here $f'(1) = 0$, and the squared-error argument fails.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 1/2.** $f/f' \approx e_k/2$ at a double root, so each step removes half the error: linear convergence with ratio $(m-1)/m = \tfrac12$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-6eb1b48481" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|x_k − 1| against step k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">13.2</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">26.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">39.8</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">53</text><line x1="74" y1="235.0" x2="538" y2="235.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="239.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="187.5" x2="538" y2="187.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="191.5" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="140.1" x2="538" y2="140.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="144.1" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="92.6" x2="538" y2="92.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="96.6" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="45.1" x2="538" y2="45.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="49.1" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,45.1 82.8,48.2 91.5,51.4 100.3,54.7 109.0,58.2 117.8,61.7 126.5,65.2 135.3,68.8 144.0,72.3 152.8,75.9 161.5,79.5 170.3,83.1 179.1,86.6 187.8,90.2 196.6,93.8 205.3,97.3 214.1,100.9 222.8,104.5 231.6,108.1 240.3,111.6 249.1,115.2 257.8,118.8 266.6,122.3 275.4,125.9 284.1,129.5 292.9,133.1 301.6,136.6 310.4,140.2 319.1,143.8 327.9,147.3 336.6,150.9 345.4,154.5 354.2,158.1 362.9,161.6 371.7,165.2 380.4,168.8 389.2,172.3 397.9,175.9 406.7,179.5 415.4,183.1 424.2,186.6 432.9,190.2 441.7,193.8 450.5,197.3 459.2,200.9 468.0,204.5 476.7,208.0 485.5,211.6 494.2,215.2 503.0,218.5 511.7,221.6 520.5,225.2 529.2,227.3 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">Newton, f/f′</text><polyline points="74.0,45.1 82.8,56.5 91.5,77.3 100.3,118.7 109.0,201.5" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="208" y1="16" x2="230" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="236" y="20" font-size="13" class="text-ink">modified, 2 f/f′</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|x_k − 1|</text></svg>
</div>

With $m = 2$ the last ratio $e_{k+1}/e_k$ above $10^{-12}$ is **0.5000**, against $(m-1)/m = 0.5000$. The modified step $m f/f'$ reaches 0.0e+00 in 5 steps.

**How close can you get?** Written as $x^3 - 3x + 2$, the same $m = 2$ function evaluates to exactly 0 at $x = 1.000000007685$, 7.7e-09 from the root, and Newton stops there after 28 steps. Near a double root $f \approx 3e^2$, while the sum $x^3 - 3x + 2$ cancels terms of size about 2 and carries a rounding error of a few $\epsilon$ (M01 §2). Once $3e^2$ is below that, the computed $f$ is noise: $e \lesssim \sqrt{\epsilon}$, about 1.5e-08. The factored form has no cancellation, which is why it keeps converging.

</details>

</div>

**Why the ratio is $(m-1)/m$.** At a root of multiplicity $m$,
$f(x) = (x - x^*)^m g(x)$ with $g(x^*) \ne 0$. Then
$f' = m (x - x^*)^{m-1} g + (x - x^*)^m g'$, and

$$
\frac{f(x_k)}{f'(x_k)} = \frac{e_k\, g}{m g + e_k g'} \approx \frac{e_k}{m},
\qquad
e_{k+1} \approx \left(1 - \frac1m\right) e_k .
$$

The step $x_{k+1} = x_k - m f(x_k)/f'(x_k)$ removes all of $e_k$ to first order,
and order 2 returns. The catch is that $m$ must be known; a steady ratio $\rho$
estimates it as $m \approx 1/(1 - \rho)$.

<details class="nb-breaks" markdown="1">
<summary>When Newton at a multiple root breaks</summary>

- **Assumes:** $f'(x^*) \ne 0$
- **When it fails:** the order drops to 1 with ratio $(m - 1)/m$, and a double root in a form that cancels can be located only to about $\sqrt{\epsilon}$
- **Check:** a steady ratio $\rho$ of successive errors or steps gives $m \approx 1/(1 - \rho)$; use the step $m f / f'$ with that $m$

</details>

## 5. The secant method: no derivative

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $f \in C^2(\mathbb{R})$ with a simple root $x^*$ and two starts $x_0, x_1$, using values of $f$ only, find iterates $x_k \to x^*$, the order $p$ of the iteration, and which of it and Newton reaches a given error with less work $W$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $C^2(\mathbb{R})$ | here $x^2 - 2$ |
| $x^*$ | $\mathbb{R}$ | the simple root; here $\sqrt2$ |
| $x_0, x_1$ | $\mathbb{R}$ | the two starts; here $1$ and $2$ |
| $x_k$ | $\mathbb{R}$ | the $k$-th iterate |
| $e_k$ | $\mathbb{R}$ | the error $x_k - x^*$ |
| $p$ | $(0, \infty)$ | the observed order (the unknown) |
| $c$ | $[0, 2]$ | the cost of one $f'$, in evaluations of $f$; the slider sets it |
| $W$ | $[0, \infty)$ | the work so far, in evaluations of $f$ |
| $[a, b]$ | $\subset \mathbb{R}$ | a bracket with $f(a) f(b) < 0$, for Brent's method; here $[1, 2]$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Using only values of $f \in C^2(\mathbb{R})$ and two starts $x_0, x_1 \in \mathbb{R}$, the secant rule constructs $x_{k+1}$ from the line through $(x_{k-1}, f(x_{k-1}))$ and $(x_k, f(x_k))$, producing errors $e_k = x_k - x^*$ in the units of $x$. Those errors give the unknown dimensionless order $p$ and let us plot error against work $W$ (measured in evaluations of $f$), with the slider $c$ pricing one Newton derivative $f'$ relative to $f$. Pairing a sign-change bracket $[a, b]$ with derivative-free interpolation then leads to Brent's method.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$x<em>0, x</em>1$ — why two starts are needed</summary>

Replacing $f'(x_k)$ with the secant slope $(f(x_k) - f(x_{k-1})) / (x_k - x_{k-1})$ needs two distinct starts $x_0 \ne x_1$ with $f(x_0) \ne f(x_1)$ before the first step. Unlike bisection's $[a, b]$, $x_0$ and $x_1$ do not have to bracket the root.

</details>

<details class="nb-fold" markdown="1">
<summary>$c$ and $W$ — relative derivative cost and total work</summary>

Both $c$ and $W$ are measured in units of one evaluation of $f$, putting methods with different step costs on a common axis. Each secant step reuses $f(x_{k-1})$ and adds $1$ to $W$, whereas each Newton step computes both $f$ and $f'$ and adds $1 + c$.

</details>

<details class="nb-fold" markdown="1">
<summary>$p$ — observed order of the secant iteration</summary>

As in §2, $p > 0$ is dimensionless and estimated from three successive errors by $\log(\lvert e_{k+1} \rvert / \lvert e_k \rvert) / \log(\lvert e_k \rvert / \lvert e_{k-1} \rvert)$. It measures convergence speed per iteration, before weighting by work $W$.

</details>

<details class="nb-fold" markdown="1">
<summary>$[a, b]$ — sign-change bracket for Brent&#x27;s method</summary>

Plain secant iterates can wander off without a bracket, just like plain Newton. Brent's method starts from $[a, b]$ with $f(a) f(b) < 0$ (as in §1) so every step stays inside a shrinking enclosure of $x^*$.

</details>

</details>

</details>

Newton needs $f'$. Replace it by the slope of the line through the last two iterates:

$$
x_{k+1} = x_k - f(x_k)\, \frac{x_k - x_{k-1}}{f(x_k) - f(x_{k-1})}.
$$

Each step costs one new evaluation of $f$ and no derivative. Start from $x_0 = 1$,
$x_1 = 2$.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-83ecc37ffb" data-nb-payload="{&quot;id&quot;:&quot;pred-83ecc37ffb&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m02 §5&quot;}" markdown="1">

**Predict first.** The secant method replaces $f'(x_k)$ by the slope through the last two iterates. On $x^2 - 2$ its observed order settles near

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-83ecc37ffb" value="0"><span>1, since the slope is only approximate</span></label>
  <label class="nb-option"><input type="radio" name="pred-83ecc37ffb" value="1"><span>1.6</span></label>
  <label class="nb-option"><input type="radio" name="pred-83ecc37ffb" value="2"><span>2, as for Newton</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

An approximate slope costs order only if its error stays fixed, as in §2's $\delta$. The secant slope improves as the iterates close in.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$e_{k+1} \approx C e_k e_{k-1}$ gives $p = 1 + 1/p$, the golden ratio $(1+\sqrt5)/2 \approx 1.618$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The secant slope lags one step behind the tangent, so the new error is $e_k e_{k-1}$, not $e_k^2$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 1.6.** $e_{k+1} \approx C e_k e_{k-1}$ gives $p = 1 + 1/p$, the golden ratio $(1+\sqrt5)/2 \approx 1.618$.

</details>

</div>

Per step Newton costs one $f$ and one $f'$; count an $f'$ as $c$ evaluations of $f$. The chart in the reveal plots error against total work.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-83ecc37ffb" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| k | e_k | observed order |
| --- | --- | --- |
| 0 | 4.14e-01 |  |
| 1 | 5.86e-01 |  |
| 2 | 8.09e-02 | -5.713 |
| 3 | 1.42e-02 | 0.878 |
| 4 | 4.21e-04 | 2.025 |
| 5 | 2.12e-06 | 1.502 |
| 6 | 3.16e-10 | 1.667 |
| 7 | 2.22e-16 |  |
| 8 | 0.00e+00 |  |
| 9 | 2.22e-16 |  |

The first two orders are pre-asymptotic ($x_1 = 2$ is further from the root
than $x_0$); then they swing about $1.618$ until the floor. The reason: the
same Taylor argument as §2, with the secant's slope, gives
$e_{k+1} \approx \frac{f''}{2f'}\, e_k e_{k-1}$. Put $e_{k+1} \approx A e_k^p$
and $e_{k-1} \approx (e_k / A)^{1/p}$; matching powers of $e_k$ gives
$p = 1 + 1/p$, so $p^2 = p + 1$ and $p = (1 + \sqrt5)/2$.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|x − √2| against work, in evaluations of f"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3.25</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">5.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">7.75</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10</text><line x1="74" y1="235.0" x2="538" y2="235.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="239.0" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁶</text><line x1="74" y1="186.9" x2="538" y2="186.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="190.9" text-anchor="end" font-size="13" class="text-ink">10⁻¹²</text><line x1="74" y1="138.7" x2="538" y2="138.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.7" text-anchor="end" font-size="13" class="text-ink">10⁻⁸</text><line x1="74" y1="90.5" x2="538" y2="90.5" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="94.5" text-anchor="end" font-size="13" class="text-ink">10⁻⁴</text><line x1="74" y1="42.3" x2="538" y2="42.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="46.3" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="74.0,47.0 125.6,45.1 177.1,55.5 228.7,64.6 280.2,83.0 331.8,110.7 383.3,156.8 434.9,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">secant</text><polyline points="125.6,47.0 228.7,55.2 331.8,73.8 434.9,110.7 538.0,184.4" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="160" y1="16" x2="182" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="188" y="20" font-size="13" class="text-ink">Newton</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">work, in evaluations of f</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|x − √2|</text></svg>
</div>

**Order per unit of work.** One Newton step multiplies the digits by 2 for $1 + c$ evaluations, so per evaluation by $2^{1/(1+c)} = 1.414$; the secant method multiplies them by $\varphi = 1.618$. Newton wins only when $c < \ln 2 / \ln \varphi - 1 = 0.44$: its derivative must cost less than about half an $f$.

</details>

</div>

**Keep the bracket.** The secant method has no bracket, so a poor pair of starts can send it away just as Newton is sent. Brent's method keeps a sign-change bracket and takes a secant or inverse-quadratic step when it lands inside, bisecting otherwise: bisection's guarantee at nearly the secant's speed. `scipy.optimize.brentq` on $[1, 2]$ with `xtol=1e-15` takes 8 iterations and 9 evaluations of $f$, error 2.2e-16.

<details class="nb-breaks" markdown="1">
<summary>When the secant method breaks</summary>

- **Assumes:** the two latest points are near a simple root and $f(x_k) \ne f(x_{k-1})$
- **When it fails:** with no bracket it leaves a good region as Newton does, and equal residuals give a horizontal secant and a division by zero
- **Check:** keep a sign-change bracket and bisect whenever the secant step leaves it, which is what Brent's method does

</details>

## 6. Safeguards and stopping

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a differentiable $f : \mathbb{R} \to \mathbb{R}$ and a start $x_0$ from which plain Newton may diverge, find step lengths $\alpha_k \in (0, 1]$ such that $\lvert f(x_k + \alpha_k d_k) \rvert < \lvert f(x_k) \rvert$ at every step; and find a stopping test, in tolerances $\tau_f$, $\tau_x$ and a cap $K$, that bounds the error and not only the residual.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $f$ | $\mathbb{R} \to \mathbb{R}$ | here $\arctan x$, root $0$; then $f_s$ |
| $x_0$ | $[0.5, 4]$ | the start for $\arctan x$; the slider sets it |
| $d_k$ | $\mathbb{R}$ | the Newton direction $-f(x_k)/f'(x_k)$ |
| $\alpha_k$ | $(0, 1]$ | the step length; $x_{k+1} = x_k + \alpha_k d_k$ |
| $x_c$ | $(1, 2)$ | §3's critical start for $\arctan x$ |
| $f_s$ | $\mathbb{R} \to \mathbb{R}$ | the rescaled $10^s (x^2 - 2)$, run from $x_0 = 3$ |
| $s$ | $\{-10, \dots, 10\}$ | the scale exponent; the slider sets it |
| $\tau_f$ | $(0, \infty)$ | the residual tolerance, in the units of $f$ |
| $\tau_x$ | $(0, \infty)$ | the relative step tolerance, dimensionless |
| $K$ | $\mathbb{N}$ | the cap on the number of steps; here $60$ |
| $\rho$ | $[0, 1)$ | the ratio $\lvert e_{k+1} \rvert / \lvert e_k \rvert$ of a linearly convergent run |
| $r$ | $\mathbb{R}^n \to \mathbb{R}^n$ | in otkd: the residual vector, root at $r = 0$ |
| $J,\ \delta$ | $\mathbb{R}^{n \times n},\ \mathbb{R}^n$ | in otkd: the Jacobian of $r$, and the Newton step solving $J \delta = -r$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

From a start $x_0$ (including beyond §3's threshold $x_c$ for $\arctan x$), each step computes the Newton direction $d_k = -f(x_k)/f'(x_k)$ in the units of $x$ and scales it by a dimensionless step length $\alpha_k \in (0, 1]$ so $x_{k+1} = x_k + \alpha_k d_k$ reduces $\lvert f \rvert$; in otkd's vector solver, the residual $r : \mathbb{R}^n \to \mathbb{R}^n$ and its Jacobian $J \in \mathbb{R}^{n \times n}$ define the Newton step $\delta \in \mathbb{R}^n$ via $J \delta = -r$. For stopping, the rescaled family $f_s(x) = 10^s(x^2 - 2)$ contrasts a residual test in $\tau_f$ (units of $f$) against a dimensionless relative step test in $\tau_x$, both bounded by the step cap $K$ and adjusted by $\rho$ when convergence is linear.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$d<em>k$ and $\alpha</em>k$ — Newton direction vs step length</summary>

$d_k = -f(x_k)/f'(x_k)$ is the full tangent step in the units of $x$, while $\alpha_k \in (0, 1]$ is a dimensionless scaling factor. Taking $\alpha_k = 1$ gives plain Newton; reducing $\alpha_k$ keeps the same descent direction while preventing overshoot.

</details>

<details class="nb-fold" markdown="1">
<summary>$f_s$ and $s$ — rescaled test function</summary>

Multiplying $x^2 - 2$ by $10^s$ leaves the roots $\pm \sqrt2$ and every Newton direction $d_k = -f_s(x_k)/f_s'(x_k)$ unchanged because $10^s$ cancels in the quotient. Sweeping $s \in \{-10, \dots, 10\}$ mimics changing the units of $f$ across twenty orders of magnitude.

</details>

<details class="nb-fold" markdown="1">
<summary>$\tau<em>f$ vs $\tau</em>x$ — residual tolerance vs relative step tolerance</summary>

$\tau_f$ is compared against $\lvert f(x_k) \rvert$, so it carries the units of $f$ and shifts whenever $f$ is rescaled. $\tau_x$ is dimensionless and tests $\lvert x_{k+1} - x_k \rvert < \tau_x (1 + \lvert x_{k+1} \rvert)$, acting as an absolute tolerance near $0$ and a relative one for large $\lvert x \rvert$.

</details>

<details class="nb-fold" markdown="1">
<summary>$K$ and $\rho$ — iteration cap and linear-rate correction</summary>

$K \in \mathbb{N}$ ensures the solver always terminates even when a tolerance is unreachable due to scaling or rounding noise. When errors shrink linearly with ratio $\rho \in [0, 1)$, a single step $\lvert x_{k+1} - x_k \rvert$ underestimates the remaining error whenever $\rho$ is close to $1$.

</details>

<details class="nb-fold" markdown="1">
<summary>$r$, $J$ and $\delta$ — multidimensional Newton in otkd</summary>

In $n$ unknowns, the scalar function $f$ becomes a vector residual $r : \mathbb{R}^n \to \mathbb{R}^n$, the derivative $f'$ becomes the $n \times n$ Jacobian matrix $J$, and dividing by $f'$ becomes solving $J \delta = -r$ for the vector step $\delta \in \mathbb{R}^n$. Do not confuse this vector step $\delta$ with §2's scalar derivative error.

</details>

</details>

</details>

Far from the root Newton's *direction* is still right when its *length* is not.
Along $d = -f(x)/f'(x)$,

$$
\frac{\mathrm d}{\mathrm d\alpha} f(x + \alpha d)^2 \Big|_{\alpha = 0}
= 2 f(x) f'(x)\, d = -2 f(x)^2 < 0,
$$

so some step $x + \alpha d$ with $0 < \alpha \le 1$ makes $|f|$ smaller, unless $f$ is
already zero. Two ways to use that:

- **Fixed damping**, $x_{k+1} = x_k - \alpha f/f'$ with a constant $\alpha < 1$. Near
  the root $e_{k+1} \approx (1 - \alpha)\, e_k$: safe, but linear.
- **Backtracking line search**: try $\alpha = 1$, and halve it until $|f|$ falls. Far
  away it shortens the step; near the root the full step passes, and the rate stays
  quadratic.

The test is $\arctan x$ from §3, where plain Newton diverges from beyond $x_c$.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|x_k| (the root is 0) against step k"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">5</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">15</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">20</text><line x1="74" y1="232.8" x2="538" y2="232.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="236.8" text-anchor="end" font-size="13" class="text-ink">10⁻¹⁰</text><line x1="74" y1="187.6" x2="538" y2="187.6" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="191.6" text-anchor="end" font-size="13" class="text-ink">10⁻⁶</text><line x1="74" y1="142.3" x2="538" y2="142.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="146.3" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="97.1" x2="538" y2="97.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="101.1" text-anchor="end" font-size="13" class="text-ink">10²</text><line x1="74" y1="51.8" x2="538" y2="51.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="55.8" text-anchor="end" font-size="13" class="text-ink">10⁶</text><polyline points="74.0,117.7 97.2,117.1 120.4,115.6 143.6,111.7 166.8,102.6 190.0,83.5 213.2,45.1" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">plain Newton</text><polyline points="74.0,117.7 97.2,131.2 120.4,134.6 143.6,138.0 166.8,141.4 190.0,144.8 213.2,148.2 236.4,151.6 259.6,155.1 282.8,158.5 306.0,161.9 329.2,165.3 352.4,168.7 375.6,172.1 398.8,175.5 422.0,178.9 445.2,182.3 468.4,185.7 491.6,189.1 514.8,192.5 538.0,195.9" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="208" y1="16" x2="230" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="236" y="20" font-size="13" class="text-ink">fixed α = 0.5</text><polyline points="74.0,117.7 97.2,131.2 120.4,156.1 143.6,230.9" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="350" y1="16" x2="372" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="378" y="20" font-size="13" class="text-ink">backtracking</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">step k</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|x_k| (the root is 0)</text></svg>
</div>

Plain Newton ends at x = 3.89e+06 after 6 steps. Backtracking chose $\alpha$ = 0.5, 1, 1, 1: short steps while far away, then 1 and a quadratic finish. Fixed damping is still at 1.8e-07 after 20 steps, halving each time.

The two solvers this repository ships make the two choices.

<details class="nb-source" markdown="1">
<summary>source: `open_textbook.otkd.solvers.newton.newton` — `solvers/otkd/src/open_textbook/otkd/solvers/newton.py:11`</summary>

otkd's `newton` solves $J \delta = -r$ (least squares if $J$ is singular), then backtracks: $\alpha$ halves until $\max |r|$ falls, and once $\alpha < 10^{-8}$ it takes the step anyway. It stops on the residual alone, $\max |r| < 10^{-12}$ by default, which is safe only if the rows are scaled so that $10^{-12}$ means something.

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

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/newton.rs:90-125</summary>

The browser kernel solves $x^3 - 2x - 5 = 0$ with a **fixed** damping factor from a slider (0.1 to 1.5). It flags convergence at $|f| < 10^{-12}$ and reports `Unstable` once $|x| > 10^6$. A factor above 1 overshoots: $e_{k+1} \approx (1 - \alpha) e_k$ changes sign every step.

```rust
pub fn step(a: &mut Arena<'_>) -> Status {
    let damping = a.params()[P_DAMPING];
    if !damping.is_finite() || damping <= 0.0 {
        return Status::BadParameter;
    }
    let iteration = a.diag()[D_ITER] as usize;
    let converged = a.diag()[D_CONVERGED] > 0.0;
    if converged {
        return Status::Ok;
    }
    let (x, f, df) = {
        let state = a.state();
        (state[S_X], state[S_F], state[S_DF])
    };
    if df == 0.0 || !df.is_finite() {
        return Status::NotConverged;
    }
    let next = x - damping * f / df;
    let (next_f, next_df) = evaluate(next);
    let state = a.state_mut();
    state[S_X] = next;
    state[S_F] = next_f;
    state[S_DF] = next_df;
    let slot = (iteration + 1).min(HISTORY - 1);
    let out = a.out_mut();
    out[O_X + slot] = next;
    out[O_F + slot] = next_f;
    let diag = a.diag_mut();
    diag[D_ITER] += 1.0;
    diag[D_RESIDUAL] = next_f;
    diag[D_CONVERGED] = if next_f.abs() < 1.0e-12 { 1.0 } else { 0.0 };
    if !next.is_finite() || next.abs() > 1.0e6 {
        return Status::Unstable;
    }
    Status::Ok
}
```

</details>

**Stopping.** Three tests are in use: the residual $|f(x_k)| < \tau_f$, the step
$|x_{k+1} - x_k| < \tau_x (1 + |x_{k+1}|)$, and a cap on the number of steps. The
residual reads $|f| \approx |f'(x^*)|\, |e_k|$, the error times the slope, so its
meaning changes with the units of $f$. The step measures $x$ itself. For Newton
$|x_{k+1} - x_k| \approx |e_k|$, which overstates the error of $x_{k+1}$ (about
$C e_k^2$), so the step test is safe. At a linear rate $\rho$ the error left is
$\frac{\rho}{1 - \rho}$ steps, so a slow run needs a tighter step test.

Rescale $f$ and run Newton from 3 with $\tau_f = \tau_x = 10^{-8}$ and a cap of 60.

<!-- table:cards -->

| test | steps | error at stop |
|---|---|---|
| residual $\lvert f\rvert < 10^{-8}$ | 0 | 1.59e+00 |
| relative step $< 10^{-8}$ | 6 | 2.22e-16 |

The step test does not notice the units. The residual test stops at once when $f$ is
small everywhere, and never when $f$ is so large that one spacing of $x$ at the root
moves it by more than $10^{-8}$.

> **Watch out.** Stopping when $|f(x)| < \tau$ and reporting the root as accurate to $\tau$.
>
> The residual is the error times the slope. At $s = -10$ above, the test passes at the start, 1.6 from the root; at $s = 10$ it never passes in doubles. For §4's double root $f \approx 3e^2$, so $|f| < 10^{-12}$ allows an error of about 5.8e-07.
>
> **Check:** stop on a relative step, and also require a residual in units where the tolerance means something; at a linear rate, divide the step by $1 - \rho$.

<details class="nb-breaks" markdown="1">
<summary>When damping and the line search breaks</summary>

- **Assumes:** the Newton step is a descent direction for $|f|$, which holds whenever $f \ne 0$ and $f'$ is right and non-zero
- **When it fails:** at a local minimum of $|f|$ that is not a root, $\alpha$ shrinks to its floor and the run stalls with $|f| > 0$
- **Check:** watch $\alpha$: a collapse to its floor means a residual minimum, not a root; restart elsewhere or continue from a solved case

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:20.0,&quot;tolerance&quot;:0.5}" markdown="1">

**Practice A (steps partly filled).** Bisection shrinks a bracket of width 1 to width $10^{-6}$. After $k$ halvings the width is $2^{-k}$, so you need $k \ge \log_2 10^6 = 6 \log_2 10 \approx \;?$, rounded up. Enter $k$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\log_2 10^6 \approx 19.93$, so $k = 20$, and $2^{-20} \approx 9.54e-07 \le 10^{-6}$.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:2.1,&quot;tolerance&quot;:0.001}" markdown="1">

**Practice B (with a hint).** The browser kernel's cubic is $f(x) = x^3 - 2x - 5$. Take one Newton step from $x_0 = 2$. Enter $x_1$.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$f(2) = -1$, $f'(2) = 10$, so $x_1 = 2 + 0.1 = 2.1$. The root is 2.0945514815: the error fell from 0.0946 to 0.0054.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

$x_1 = x_0 - f(x_0)/f'(x_0)$, with $f'(x) = 3x^2 - 2$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

$f(2) = 8 - 4 - 5$ and $f'(2) = 12 - 2$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:4.0,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C (on your own).** On a smooth $f$ with a checked derivative, Newton's successive errors settle into a constant ratio $e_{k+1}/e_k = 0.75$. Enter the multiplicity $m$ of the root.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$(m - 1)/m = 0.75$ gives $m = 1/(1 - 0.75) = 4$. The step $4 f/f'$ restores order 2.

</details>

</div>

## Mixed practice: which method, and why?

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m02 §5&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m02 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02 §2&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** $f$ is the output of a simulation that takes a minute per call. There is no derivative; you know $f(0) < 0 < f(1)$ and need six digits you can rely on. Use

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q0" value="0"><span>Newton with a central-difference derivative</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q0" value="1"><span>bisection</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q0" value="2"><span>Brent&#x27;s method on the bracket</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Each step costs three calls (M01 §3), and nothing keeps it inside $[0, 1]$: a slow method with no guarantee.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Certain, but one bit per call: 20 calls for six digits. Brent keeps the same guarantee and usually needs far fewer.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

It keeps the sign change, so it cannot lose the root, and takes secant or inverse-quadratic steps when they land inside: certainty at nearly secant speed.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Your Newton solver's error ratios $e_{k+1}/e_k$ read 0.09, 0.09, 0.09. What do you check first?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q1" value="0"><span>whether the run has hit the round-off floor</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q1" value="1"><span>the derivative code, against a central difference</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q1" value="2"><span>whether the root is a double root</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The floor shows as stagnation or jitter near $\epsilon$, not a steady factor at errors far above it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A steady ratio $\delta/(1+\delta) = 0.09$ means $\delta \approx 0.1$: $f'$ is off by about 10%. M01's central difference checks it in one line.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Multiplicity $m$ gives a ratio $(m-1)/m$: 0.5, 0.67, 0.75. A ratio of 0.09 matches no whole $m$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** You want to confirm a new root solver is quadratic, but you have no exact root. What do you compute?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q2" value="0"><span>the observed order from successive step sizes</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q2" value="1"><span>Richardson extrapolation in a step size h</span></label>
  <label class="nb-option"><input type="radio" name="quiz-1b94d67ed8-q2" value="2"><span>the residual at the final iterate</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-1b94d67ed8-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$s_k = |x_{k+1} - x_k|$ tracks $e_k$, so $\log(s_{k+1}/s_k) / \log(s_k/s_{k-1})$ estimates $p$, as M01 §4 used differences between runs.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

An iteration has no $h$ to refine. The iteration count plays that role, and successive steps stand in for the errors.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That says how small $f$ got, in $f$'s units, not how fast the error fell.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Brent's method on the bracket.** It keeps the sign change, so it cannot lose the root, and takes secant or inverse-quadratic steps when they land inside: certainty at nearly secant speed.

**2. the derivative code, against a central difference.** A steady ratio $\delta/(1+\delta) = 0.09$ means $\delta \approx 0.1$: $f'$ is off by about 10%. M01's central difference checks it in one line.

**3. the observed order from successive step sizes.** $s_k = |x_{k+1} - x_k|$ tracks $e_k$, so $\log(s_{k+1}/s_k) / \log(s_k/s_{k-1})$ estimates $p$, as M01 §4 used differences between runs.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m02 §1&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m02 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m02 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m02 §6&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m02 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** Bisection starts from a bracket of width 1. About how many halvings shrink it to $10^{-6}$?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q0" value="0"><span>about a million</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q0" value="1"><span>20</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q0" value="2"><span>6, one per decimal digit</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c0" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Near a simple root, Newton's error is $10^{-3}$. After one more step it is about

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q1" value="0"><span>a constant times 1e-4</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q1" value="1"><span>5e-4, half the error</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q1" value="2"><span>a constant times 1e-6</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is linear convergence, one fixed factor per step. Newton's factor is itself proportional to $e_k$, which is what makes it quadratic.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Halving is bisection's bound, or Newton at a double root. At a simple root the error is squared.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$e_{k+1} \approx \frac{f''}{2f'} e_k^2$: the error is squared, so the number of correct digits roughly doubles each step.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Newton on $f(x) = x^3 - x$ from $x_0 = 0.5$ lands on the root at $-1$ in one step, though 0 and 1 are closer. Why?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q2" value="0"><span>The tangent at 0.5 is shallow, so its crossing lies far away</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q2" value="1"><span>Rounding pushes the iterate across 0</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q2" value="2"><span>Newton goes to the root with the largest basin</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$f(0.5) = -0.375$ and $f'(0.5) = -0.25$, so the step is $-1.5$. A small slope turns a modest residual into a long jump.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

In exact arithmetic the step from 0.5 lands exactly on $-1$. The jump is geometry, not rounding.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Basins are not ranked. Which root you reach depends on where the tangents send you, and near $\pm 1/\sqrt3$ the basins interleave.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** Newton's errors read 0.04, 0.02, 0.01, 0.005 on a function whose derivative you have checked against a central difference. The likeliest cause is

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q3" value="0"><span>round-off has taken over</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q3" value="1"><span>the root is a double root</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q3" value="2"><span>the start is outside the basin of the root</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c3" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** Why is the secant method's order about 1.618 rather than Newton's 2?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q4" value="0"><span>Its new error is proportional to the product of the last two errors</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q4" value="1"><span>Its slope loses half its digits to cancellation</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q4" value="2"><span>It uses one function evaluation per step instead of two</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c4" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** A backtracking line search halves the Newton step until $|f|$ falls. Near a simple root it

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q5" value="0"><span>accepts the full step, so convergence stays quadratic</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q5" value="1"><span>halves every step, so convergence becomes linear</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q5" value="2"><span>rejects the step because the residual stops falling</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Near the root the full step already reduces $|f|$, so $\alpha = 1$ is accepted and the quadratic rate survives. The search acts only far from the root.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is a fixed damping factor $\alpha$, which gives $e_{k+1} \approx (1-\alpha) e_k$. Backtracking tries $\alpha = 1$ first.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Near a simple root the full Newton step cuts $|f|$ roughly to its square, so the decrease test passes easily.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** A Newton solver stops when $|f(x)| < 10^{-8}$. You change units so that $f$ is multiplied by $10^{-10}$. What happens?

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q6" value="0"><span>Nothing changes: the roots are the same</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q6" value="1"><span>It needs more steps to pass the tighter test</span></label>
  <label class="nb-option"><input type="radio" name="quiz-2a79dc3a82-q6" value="2"><span>It can stop at once, far from the root</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-2a79dc3a82-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The roots are the same, but the test is not: $|f| \approx |f'| |e|$ scales with $f$, so the same iterate now passes it.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Wrong direction. A smaller $f$ passes a fixed tolerance more easily: §6's run from 3 on $x^2 - 2$ now stops at once, 1.6 from the root.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$|f|$ is now below $10^{-8}$ almost everywhere. A residual test means something only in units where the tolerance does; pair it with a relative step test.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. 20.** The width after $k$ halvings is $2^{-k}$, and $2^{20} \approx 1.05 \times 10^6$: $k = \lceil \log_2 10^6 \rceil = 20$.

**2. a constant times 1e-6.** $e_{k+1} \approx \frac{f''}{2f'} e_k^2$: the error is squared, so the number of correct digits roughly doubles each step.

**3. The tangent at 0.5 is shallow, so its crossing lies far away.** $f(0.5) = -0.375$ and $f'(0.5) = -0.25$, so the step is $-1.5$. A small slope turns a modest residual into a long jump.

**4. the root is a double root.** At a root of multiplicity $m$, $e_{k+1} \approx \frac{m-1}{m} e_k$; a ratio of $\tfrac12$ means $m = 2$. With $m$ known, the step $m f/f'$ restores order 2.

**5. Its new error is proportional to the product of the last two errors.** $e_{k+1} \approx C e_k e_{k-1}$. Trying $e_{k+1} \sim e_k^p$ gives $p = 1 + 1/p$, so $p = (1 + \sqrt5)/2$.

**6. accepts the full step, so convergence stays quadratic.** Near the root the full step already reduces $|f|$, so $\alpha = 1$ is accepted and the quadratic rate survives. The search acts only far from the root.

**7. It can stop at once, far from the root.** $|f|$ is now below $10^{-8}$ almost everywhere. A residual test means something only in units where the tolerance does; pair it with a relative step test.

</details>

</div>

> **Keep these:**
>
> 1. Bisection is certain given a sign change: $\lceil \log_2((b-a)/\tau) \rceil$ steps, one bit each, whatever $f$ is.
> 2. Newton squares the error near a simple root, $e_{k+1} \approx \frac{f''}{2f'} e_k^2$; measure $p$ from successive errors or steps.
> 3. Newton's convergence is local: a start can land on a far root, cycle or diverge, so $|f|$ should fall at every step.
> 4. A root of multiplicity $m$ makes Newton linear with ratio $(m-1)/m$; the step $m f/f'$ restores order 2.
> 5. The secant method has order $1.618$ for one $f$ per step, and beats Newton when $f'$ costs more than about $0.44$ of an $f$.
> 6. Backtracking keeps Newton safe far away and quadratic near the root; stop on a relative step and a residual in units that mean something.

## Your connection

Where does a root finder run in something you use or maintain (otkd's assembly solve, a spreadsheet's goal seek, a CAD sketch)? What does it stop on, and what would a double root do to it?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $k = 20$.

**Practice B.** $x_1 = 2.1$.

**Practice C.** $m = 4$.

**Mixed practice.** Brent's method; the derivative code; the observed order from successive steps.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§2 Newton's method**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): Newton's method for nonlinear equations and its local quadratic convergence, with the assumptions on the Jacobian it needs.

**§5 The secant method**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): the secant idea in several variables: quasi-Newton (Broyden) updates and their superlinear convergence.

**§6 Damping, line search and stopping**

- [Nocedal and Wright (2006), Numerical Optimization](https://doi.org/10.1007/978-0-387-40065-5): line-search globalisation of Newton's method with a merit function, and why the full step is accepted near the solution.

**§4 Multiple roots**

- [Higham (2002), Accuracy and Stability of Numerical Algorithms](https://doi.org/10.1137/1.9780898718027): the rounding error of evaluating a polynomial by Horner's rule, which bounds how small a computed residual can be near a root.

</details>

---

*Compiled from `notebooks/methods/m02_root_finding.py` — run locally with `cd notebooks && uv run marimo edit methods/m02_root_finding.py` for live Python scratch cells.*

**Back to the book:** [Root finding](../index.md) · [Why Newton is fast, and when it is not](../order-of-newton/index.md)
