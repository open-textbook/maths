---
title: "Study notes: Averaging and Monte Carlo"
kind: study-notes
generated_from: notebooks/methods/m07_averaging_and_monte_carlo.py
source_hash: 15590337635ca688
---

:::figure study-notes

# M07 — Averaging and Monte Carlo

Some answers are averages: an integral over many inputs, the mean of an output when
the inputs are uncertain, the slope through scattered data. Monte Carlo computes an
average by sampling, and its error falls slowly, but at a rate that is the same in
one dimension as in a hundred. This notebook measures the rate,
puts an honest bar on the answer, cuts the bar with variance reduction, reads a
least-squares fit as an average, and ends by sampling an uncertain suspension
pivot.

Book pages: *Averaging*, *An average, and its error bar* and *Fitting, and what
the fit does not say* in `books/numerical-methods`.

> **The question.** In one dimension Monte Carlo's error falls far slower than a quadrature rule's. Why is it the method of choice for integrals in many dimensions, and how do you know how wrong its answer is?

> **By the end you can:**
>
> - derive the standard error of a sample mean and measure its order with a convergence table
> - explain why a product quadrature rule's order collapses as the dimension grows and Monte Carlo's does not
> - build a confidence interval from the sample variance, and say when its coverage is not what it claims
> - use a seed to make one run repeatable, and read two seeds' disagreement
> - cut the variance with a control variate or antithetic pairs, and predict the factor $1/(1-\rho^2)$
> - read a least-squares line as a projection and a weighted average, and relate the slope to $r$
> - run a sampled sensitivity study and split an output's spread among its inputs
>
> **Assumes:** M01's convergence table; mean, variance and covariance; a 2 × 2 linear system.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-f0a79179ee" data-nb-payload="{&quot;id&quot;:&quot;pred-f0a79179ee&quot;,&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m07 §2&quot;}" markdown="1">

**Predict first.** Try first: estimate $\int_{[0,1]^8} \prod_{j=1}^{8} \tfrac{\pi}{2}\sin(\pi x_j)\,\mathrm{d}x = 1$ with $65\,536 = 4^8$ evaluations, either a product midpoint rule (4 points per axis) or plain Monte Carlo. Which is more accurate?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-f0a79179ee" value="0"><span>about the same, within a factor of two</span></label>
  <label class="nb-option"><input type="radio" name="pred-f0a79179ee" value="1"><span>the midpoint rule, by more than ten times</span></label>
  <label class="nb-option"><input type="radio" name="pred-f0a79179ee" value="2"><span>Monte Carlo, by more than ten times</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That would hold near $d = 4$, where $N^{-2/d}$ and $N^{-1/2}$ are the same rate. At $d = 8$ the rule's order has halved again.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

In one dimension it would be: its error is $O(m^{-2})$ against Monte Carlo's $O(N^{-1/2})$. But eight axes share the budget, so each gets only 4 points.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The rule's error is $O(N^{-2/d}) = O(N^{-1/4})$ at $d = 8$; Monte Carlo's is $\sigma_d/\sqrt N$ whatever $d$. §2 measures the gap.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: Monte Carlo, by more than ten times.** The rule's error is $O(N^{-2/d}) = O(N^{-1/4})$ at $d = 8$; Monte Carlo's is $\sigma_d/\sqrt N$ whatever $d$. §2 measures the gap.

</details>

</div>

## Warm-up: remember

Closed book, from earlier notebooks. Answer before you read on.

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m06 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m05 §3&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m03 §2&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The explicit heat scheme has growth factor $g(\theta) = 1 - 4r\sin^2(\theta/2)$. Which mode decides the limit $r \le 1/2$?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q0" value="0"><span>The smoothest mode, θ near 0</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q0" value="1"><span>The grid-scale sawtooth, θ = π</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q0" value="2"><span>Whichever mode the initial data contains most of</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c0" value="Certain"><span>Certain</span></label></div>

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

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Inverse iteration multiplies by $(A - \sigma I)^{-1}$. Which eigenvalue of $A$ does it find?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q1" value="0"><span>The one nearest sigma</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q1" value="1"><span>The smallest in magnitude, whatever sigma is</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q1" value="2"><span>The largest in magnitude</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c1" value="Certain"><span>Certain</span></label></div>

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

**3.** Elimination without row swaps on $\begin{pmatrix} 10^{-20} & 1 \\ 1 & 1 \end{pmatrix} x = (1, 2)$ returns $x_1 = 0$, although $\kappa_\infty(A) = 4$. Who is to blame?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q2" value="0"><span>The matrix: a tiny entry makes it ill-conditioned</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q2" value="1"><span>The algorithm: the multiplier 1e20 swamps the second row</span></label>
  <label class="nb-option"><input type="radio" name="quiz-5706b5af99-q2" value="2"><span>Floating point overflow in the division by 1e-20</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-5706b5af99-c2" value="Certain"><span>Certain</span></label></div>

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

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. The grid-scale sawtooth, θ = π.** $g(\pi) = 1 - 4r$, and $|1 - 4r| \le 1$ needs $r \le 1/2$. The mode that alternates sign from node to node is the first to grow.

**2. The one nearest sigma.** $(A - \sigma I)^{-1}$ has eigenvalues $1/(\lambda_i - \sigma)$, largest for the $\lambda_i$ nearest $\sigma$; power iteration on it converges at $|\lambda_{\text{near}} - \sigma| / |\lambda_{\text{next}} - \sigma|$.

**3. The algorithm: the multiplier 1e20 swamps the second row.** $u_{22} = 1 - 10^{20}$ rounds to $-10^{20}$, so the 1 in row 2 is lost. Partial pivoting keeps every multiplier at most 1 in size and avoids it.

</details>

</div>

## 1. Monte Carlo integration and its rate

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the probability space $(\Omega, \mathcal{F}, P)$ with $\Omega = [0,1]^2$ and $P$ uniform, an integrand $g : \Omega \to \mathbb{R}$ and i.i.d. samples $X_1, \dots, X_N \sim P$, find $I = \mathbb{E}[g(X)]$ by the sample mean $\hat I_N$, and find the order $\alpha$ such that the RMS error $e_N \approx C N^{-\alpha}$ as $N \to \infty$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $(\Omega, \mathcal{F}, P)$ | $\Omega = [0,1]^2$ | the probability space: $P$ is area on the unit square |
| $p$ | $\Omega \to [0, \infty)$ | the density of $P$; here $p = 1$ on $\Omega$ |
| $D$ | $\{(x, y) \in \Omega : x^2 + y^2 \le 1\}$ | the quarter disc, of area $\pi/4$ |
| $g$ | $\Omega \to \{0, 4\}$ | the integrand $4 \cdot \mathbf{1}_D$ |
| $I$ | $\mathbb{R}$ | the target $\int g\,p = \mathbb{E}[g(X)]$, here $\pi$ |
| $X_i$ | $\text{i.i.d. on } (\Omega, \mathcal{F}, P)$ | the sample points, $i = 1, \dots, N$ |
| $N$ | $\mathbb{N}$ | the sample size, $100 \cdot 4^k$ in row $k$ of the table |
| $\hat I_N$ | $\Omega^N \to \mathbb{R}$ | the estimator $\frac1N \sum_{i=1}^N g(X_i)$, a random variable |
| $\sigma^2$ | $[0, \infty)$ | $\operatorname{Var} g(X)$, the variance of one sample |
| $e_N$ | $[0, \infty)$ | the RMS error $\sqrt{\mathbb{E}(\hat I_N - I)^2}$, measured over 64 independent runs |
| $\alpha$ | $\mathbb{R}$ | the observed order $\log_4(e_N / e_{4N})$, the table's last column |
| $s,\ \hat p,\ n$ | $\{0, \dots, 2^{32} - 1\},\ [0, 1],\ \mathbb{N}$ | in the kernel: the generator's state, the fraction of points in $D$, and the point count |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The uniform density $p = 1$ on $\Omega = [0,1]^2$ turns the area integral of $g = 4 \cdot \mathbf{1}_D$ into the expectation $I = \mathbb{E}[g(X)]$, with single-sample variance $\sigma^2$. Drawing $N = 100 \cdot 4^k$ i.i.d. points $X_1, \dots, X_N$ produces the random estimator $\hat I_N$; repeating 64 independent runs yields the RMS error $e_N$, and successive ratios $\log_4(e_N / e_{4N})$ measure the empirical order $\alpha$. In the Rust kernel, an LCG updates state $s$ to count hits $\hat p$ out of $n$ points.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$(\Omega, \mathcal{F}, P)$ and $p$</summary>

$(\Omega, \mathcal{F}, P)$ is the probability space: sample space $\Omega = [0,1]^2$, event $\sigma$-algebra $\mathcal{F}$ and probability measure $P$. Because $P$ is uniform on the unit square of area $1$, its density is $p = 1$ on $\Omega$, so $\mathbb{E}[g(X)]$ equals the ordinary area integral $\int_\Omega g(x, y)\,\mathrm{d}x\,\mathrm{d}y$.

</details>

<details class="nb-fold" markdown="1">
<summary>$g = 4 \cdot \mathbf{1}_D$ and $\sigma^2$</summary>

The indicator $\mathbf{1}_D(x, y)$ equals $1$ inside the quarter disc $D$ and $0$ outside, so $g(X)$ takes only the values $0$ and $4$. Its variance $\sigma^2 = \operatorname{Var} g(X)$ is a fixed property of a single draw, independent of $N$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\hat I<em>N$ versus $I$ and $e</em>N$</summary>

$I$ is a fixed real number (here $\pi$), whereas $\hat I_N : \Omega^N \to \mathbb{R}$ is a random variable whose single-run error fluctuates from seed to seed. The RMS error $e_N = \sqrt{\mathbb{E}(\hat I_N - I)^2}$ averages squared errors over 64 independent runs so the scaling with $N$ can be read cleanly.

</details>

<details class="nb-fold" markdown="1">
<summary>$\alpha$ and the kernel triple $(s, \hat p, n)$</summary>

Because each table row quadruples $N$, the observed order $\alpha = \log_4(e_N / e_{4N})$ uses base $4$ so that $e_N \propto N^{-\alpha}$ reads off $\alpha$ directly. In the Rust kernel, $s$ is an unsigned 32-bit LCG state (not a sample standard deviation), $\hat p \in [0, 1]$ is the hit fraction (so $4\hat p$ estimates $\pi$), and $n$ is the point count.

</details>

</details>

</details>

Drop points uniformly in the unit square and count the fraction inside the quarter
circle $x^2 + y^2 \le 1$. That fraction estimates the area $\pi/4$, so four times it
estimates $\pi$. In general, an integral is an expectation,

$$
I = \int g(x)\,p(x)\,\mathrm{d}x = \mathbb{E}[g(X)],
\qquad
\hat I_N = \frac{1}{N}\sum_{i=1}^{N} g(X_i),
$$

with $X_i$ drawn from $p$. Here $p$ is uniform on the square and
$g = 4 \cdot \mathbf{1}\{x^2 + y^2 \le 1\}$.

A single run's error is random, so the table measures the **root-mean-square** error
over 64 independent runs at each $N$, in M01's convergence table: $N$ grows by 4 a
row, and the order column is $\log_4$ of successive error ratios. Before deriving
anything, predict how fast the error falls.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-2ee531018b" data-nb-payload="{&quot;id&quot;:&quot;pred-2ee531018b&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §1&quot;}" markdown="1">

**Predict first.** Each row has four times the samples of the one before. The RMS error shrinks by about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-2ee531018b" value="0"><span>a factor of 2</span></label>
  <label class="nb-option"><input type="radio" name="pred-2ee531018b" value="1"><span>a factor of 4</span></label>
  <label class="nb-option"><input type="radio" name="pred-2ee531018b" value="2"><span>a factor of 16</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\sigma/\sqrt{4N} = \tfrac12\,\sigma/\sqrt N$: order $\tfrac12$. The order column scatters about 0.5 because each entry is itself an estimate.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is order 1 in $N$, the rate of an average of deterministic terms. Sampling error adds in variance, so only $\sqrt 4$ comes back.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is the order-2 rate of M01's central difference, measured in $h$. Monte Carlo has no step; its order is in $N$, and it is $\tfrac12$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: a factor of 2.** $\sigma/\sqrt{4N} = \tfrac12\,\sigma/\sqrt N$: order $\tfrac12$. The order column scatters about 0.5 because each entry is itself an estimate.

</details>

</div>

**Why.** The estimator is unbiased by linearity of expectation. Independence kills the
cross terms in its variance:

$$
\operatorname{Var}\hat I_N = \frac{1}{N^2}\sum_{i=1}^{N}\operatorname{Var} g(X_i)
= \frac{\sigma^2}{N},
\qquad
\mathrm{SE} = \frac{\sigma}{\sqrt N}.
$$

So the error has order $\tfrac12$ in $N$. For the quarter circle $g$ is 4 times a coin
with $P(\text{inside}) = \pi/4$, so $\sigma = 4\sqrt{(\pi/4)(1 - \pi/4)}$. The
reveal compares the measured table with this prediction.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-2ee531018b" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="error against samples N"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10²</text><line x1="228.1" y1="34" x2="228.1" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="228.1" y="260" text-anchor="middle" font-size="13" class="text-ink">10³</text><line x1="382.3" y1="34" x2="382.3" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="382.3" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁴</text><line x1="536.4" y1="34" x2="536.4" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="536.4" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁵</text><line x1="74" y1="193.8" x2="538" y2="193.8" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="197.8" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="74.3" x2="538" y2="74.3" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="78.3" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><polyline points="74.0,45.1 166.8,83.3 259.6,117.5 352.4,161.6 445.2,191.8 538.0,230.9" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">RMS error</text><polyline points="74.0,48.6 166.8,84.6 259.6,120.5 352.4,156.6 445.2,192.3 538.0,228.8" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="184" y1="16" x2="206" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="212" y="20" font-size="13" class="text-ink">σ/√N</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">samples N</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">error</text></svg>
</div>

<!-- table:cards -->

| N | RMS error | σ/√N | observed order |
| --- | --- | --- | --- |
| 100 | 0.1755 | 0.1642 | — |
| 400 | 0.0842 | 0.0821 | 0.5293 |
| 1600 | 0.0435 | 0.0411 | 0.4759 |
| 6400 | 0.0186 | 0.0205 | 0.6119 |
| 25600 | 0.0104 | 0.0103 | 0.4197 |
| 102400 | 0.0049 | 0.0051 | 0.5499 |

Quadrupling $N$ halves the error. Here $\sigma = 1.642$. The order column wanders because each RMS is itself a 64-run estimate; a least-squares slope of $\log$ error on $\log N$ over all rows gives **0.52**. §5 says what that fit is. A random error needs a fit, or many repeats, before its order reads cleanly.

</details>

</div>

The site's browser kernel is this estimator in Rust. Its generator is a 32-bit
linear congruential generator (LCG), $s \leftarrow 1664525\,s + 1013904223 \bmod 2^{32}$,
keeping the top 24 bits; each step draws a batch of points and reports
$4\hat p$ and $4\sqrt{\hat p(1-\hat p)/n}$, the binomial form of the estimated
standard error.

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/montecarlo.rs:55-60</summary>

```rust
fn next(state: &mut u32) -> f64 {
    *state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
    // The top 24 bits are the ones with the good distribution; the low bits of an
    // LCG are the ones with the period.
    (*state >> 8) as f64 / 16_777_216.0
}
```

</details>

<details class="nb-source" markdown="1">
<summary>source: solvers/ot-solve/src/kernels/montecarlo.rs:84-108</summary>

```rust
pub fn step(a: &mut Arena<'_>) -> Status {
    let batch = a.params()[P_BATCH];
    if !batch.is_finite() || batch < 1.0 {
        return Status::BadParameter;
    }
    let batch = batch as u32;
    let (mut rng, mut n, mut inside) = {
        let state = a.state();
        (
            state[S_RNG] as u32,
            state[S_N] as u64,
            state[S_INSIDE] as u64,
        )
    };
    for _ in 0..batch {
        let x = next(&mut rng);
        let y = next(&mut rng);
        if x * x + y * y <= 1.0 {
            inside += 1;
        }
        n += 1;
    }
    let p = inside as f64 / n as f64;
    let estimate = 4.0 * p;
    let stderr = 4.0 * (p * (1.0 - p) / n as f64).sqrt();
```

</details>

<details class="nb-breaks" markdown="1">
<summary>When the $\sigma/\sqrt N$ rate breaks</summary>

- **Assumes:** independent samples from the right distribution, with finite variance
- **When it fails:** with infinite variance (a heavy tail) the error falls slower than $N^{-1/2}$ and $s$ never settles; with correlated samples the true error is larger than $s/\sqrt N$ says
- **Check:** the order column of the convergence table should settle near 0.5, and $s$ should stop drifting as $N$ grows

</details>

## 2. Dimension: Monte Carlo against a grid as the dimension grows

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a dimension $d$ and an integrand $f : [0,1]^d \to \mathbb{R}$, find $I_d = \int_{[0,1]^d} f(x)\,\mathrm{d}x$ from $N$ evaluations of $f$, and compare the error of the product midpoint rule $Q_m^d$ with that of the Monte Carlo mean $\hat I_N$ at the same $N$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $d$ | $\{1, \dots, 10\}$ | the dimension (the slider) |
| $x = (x_1, \dots, x_d)$ | $[0,1]^d$ | a point of the unit cube |
| $f$ | $[0,1]^d \to [0, \infty)$ | $f(x) = \prod_{j=1}^{d} \tfrac{\pi}{2}\sin(\pi x_j)$ |
| $I_d$ | $\mathbb{R}$ | the target $\int f$, equal to 1 for every $d$ |
| $N$ | $\mathbb{N}$ | evaluations of $f$: $N = m^d$ for the rule, any $N$ for Monte Carlo |
| $m$ | $\mathbb{N}$ | midpoint-rule points per axis |
| $Q_m^d$ | $\mathbb{R}$ | the product midpoint rule: the mean of $f$ over the $m^d$ cell centres |
| $X_i$ | $\text{i.i.d. uniform on } [0,1]^d$ | the Monte Carlo points, $i = 1, \dots, N$ |
| $\hat I_N$ | $\mathbb{R}$ | the Monte Carlo mean $\frac1N \sum_i f(X_i)$ |
| $\sigma_d^2$ | $[0, \infty)$ | $\operatorname{Var} f(X)$ for $X$ uniform on $[0,1]^d$ |
| $E_{\text{rule}},\ E_{\text{MC}}$ | $[0, \infty)$ | the rule's error $\lvert Q_m^d - I_d \rvert$, and Monte Carlo's RMS error over 16 runs |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Choosing the dimension $d$ fixes the unit cube $[0,1]^d$ and the product integrand $f$, whose exact integral is $I_d = 1$. On the grid side, placing $m$ midpoints along each axis requires $N = m^d$ evaluations and produces the deterministic rule $Q_m^d$ with error $E_{\text{rule}} = \lvert Q_m^d - I_d \rvert$. On the sampling side, $N$ i.i.d. uniform draws $X_i \in [0,1]^d$ form $\hat I_N$, whose per-sample variance is $\sigma_d^2$ and whose RMS error $E_{\text{MC}}$ is measured across 16 runs at the same evaluation budget $N$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$f$ and $I_d$</summary>

$f(x) = \prod_{j=1}^{d} \tfrac{\pi}{2}\sin(\pi x_j)$ is separable across coordinates. Each one-dimensional factor integrates to $1$ on $[0,1]$, so $I_d = 1$ in every dimension and the product rule $Q_m^d$ equals the 1-D midpoint rule raised to the power $d$.

</details>

<details class="nb-fold" markdown="1">
<summary>$m$ versus $N$</summary>

$m$ is the number of grid cells per coordinate axis, whereas $N$ is the total count of function evaluations. For the product rule they are coupled by $N = m^d$, while Monte Carlo accepts any positive integer $N$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\sigma_d^2$</summary>

$\sigma_d^2 = \operatorname{Var} f(X)$ is the variance of a single uniform draw on $[0,1]^d$. Unlike $I_d = 1$, it depends on $d$ because the product concentrates more strongly near the centre of the cube as $d$ grows.

</details>

<details class="nb-fold" markdown="1">
<summary>$E<em>{\text{rule}}$ versus $E</em>{\text{MC}}$</summary>

$E_{\text{rule}} = \lvert Q_m^d - I_d \rvert$ is deterministic and computed exactly for each $(m, d)$, whereas $E_{\text{MC}}$ is estimated as the root-mean-square error of $\hat I_N$ across 16 independent runs at each $N$.

</details>

</details>

</details>

Take $f(x) = \prod_{j=1}^{d} \tfrac{\pi}{2}\sin(\pi x_j)$ on $[0,1]^d$; each factor
integrates to 1, so $I = 1$ in every dimension. A **product midpoint rule** with $m$
points per axis uses $N = m^d$ points. Its error per axis is $O(m^{-2})$, so

$$
E_{\text{rule}} = O(m^{-2}) = O\!\left(N^{-2/d}\right),
\qquad
E_{\text{MC}} = \frac{\sigma_d}{\sqrt N},
\quad
\sigma_d^2 = \left(\tfrac{\pi^2}{8}\right)^{d} - 1.
$$

The rule's order in $N$ is $2/d$: excellent at $d = 1$, equal to Monte Carlo's at
$d = 4$, worse beyond. Because $f$ is a product, the rule's value is the 1-D rule's
value to the power $d$, so its error is computed exactly even at $10^7$ points. The
Monte Carlo points are the RMS of 16 independent runs. Move $d$ and watch the
rule's line flatten while Monte Carlo's keeps its slope.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-f0a79179ee" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

At $d = 8$ and $N = 65\,536$: the midpoint rule's error is **0.230**, Monte Carlo's standard error is **0.0082**, about **28** times smaller.

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="|error| against function evaluations N"><line x1="102.9" y1="34" x2="102.9" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="102.9" y="260" text-anchor="middle" font-size="13" class="text-ink">10¹</text><line x1="247.9" y1="34" x2="247.9" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="247.9" y="260" text-anchor="middle" font-size="13" class="text-ink">10³</text><line x1="393.0" y1="34" x2="393.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="393.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁵</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">10⁷</text><line x1="74" y1="220.7" x2="538" y2="220.7" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="224.7" text-anchor="end" font-size="13" class="text-ink">10⁻³</text><line x1="74" y1="164.4" x2="538" y2="164.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="168.4" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="108.2" x2="538" y2="108.2" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="112.2" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><line x1="74" y1="51.9" x2="538" y2="51.9" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="55.9" text-anchor="end" font-size="13" class="text-ink">10⁰</text><polyline points="205.0,45.1 307.2,71.6 379.6,87.8 435.9,99.7 481.8,109.2 520.7,117.0" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">midpoint rule</text><polyline points="74.0,56.7 117.7,61.1 161.3,85.9 205.0,109.0 248.7,114.5 292.3,148.1 336.0,149.5 379.6,166.0" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="216" y1="16" x2="238" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="244" y="20" font-size="13" class="text-ink">Monte Carlo (RMS of 16)</text><polyline points="74.0,50.8 538.0,230.9" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="438" y1="16" x2="460" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="466" y="20" font-size="13" class="text-ink">σ_d/√N</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">function evaluations N</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">|error|</text></svg>
</div>

Fitted orders at $d = 8$: midpoint rule **0.29** (theory $2/d = 0.25$), Monte Carlo **0.49** (theory 0.5). The rate is dimension-free; the constant is not. $\sigma_d$ grows with $d$, which lifts the Monte Carlo line without tilting it.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When Monte Carlo in many dimensions breaks</summary>

- **Assumes:** the integrand's standard deviation $\sigma_d$ stays moderate as $d$ grows
- **When it fails:** a product of many factors can have $\sigma_d$ growing exponentially in $d$: the rate survives but the constant does not, and rare large values dominate
- **Check:** report $s/\sqrt N$ from the run itself; if $s$ is large against the mean, a better sampler is needed, not more dimensions of grid

</details>

## 3. Error bars, coverage and seeds

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given i.i.d. real samples $X_1, \dots, X_N$ with unknown mean $\mu$ and variance $\sigma^2$, find an interval $C_N$, computed from the samples alone, that aims at $P(\mu \in C_N) = 0.95$; then measure its actual coverage $P(\mu \in C_N)$ by repetition. Separately, given a seed $\xi_0$, find the run it determines.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $X_1, \dots, X_N$ | $\text{i.i.d. on } (\Omega, \mathcal{F}, P)$ | the samples: standard normal, §1's $\pi$ indicator, or exponential with mean 1 |
| $\mu,\ \sigma^2$ | $\mathbb{R},\ (0, \infty)$ | their true mean and variance, unknown to the estimator |
| $\bar X$ | $\mathbb{R}$ | the sample mean $\frac1N \sum_i X_i$ |
| $s^2$ | $[0, \infty)$ | the sample variance, with divisor $N - 1$ |
| $z$ | $(0, \infty)$ | the normal quantile; $z = 1.96$ for a nominal 95% |
| $C_N$ | $\text{closed intervals in } \mathbb{R}$ | $\bar X \pm z\,s/\sqrt N$, random through the samples |
| $\mathrm{SE}$ | $[0, \infty)$ | the estimated standard error $s/\sqrt N$; the seed table uses the binomial form $4\sqrt{\hat p(1-\hat p)/N}$, with $\hat p$ the fraction of points in the quarter disc |
| $P(\mu \in C_N)$ | $[0, 1]$ | the coverage, estimated as the fraction of 4000 repeats whose interval contains $\mu$ |
| $\xi_k$ | $\{0, \dots, 2^{32} - 1\}$ | the generator's state; $\xi_0$ is the seed and $\xi_{k+1} = (1664525\,\xi_k + 1013904223) \bmod 2^{32}$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

From $N$ i.i.d. samples $X_1, \dots, X_N$ with unknown mean $\mu$ and variance $\sigma^2$, the sample mean $\bar X$ and sample variance $s^2$ yield the estimated standard error $\mathrm{SE} = s/\sqrt N$. Combining $\bar X$, $\mathrm{SE}$ and the normal quantile $z = 1.96$ builds the random interval $C_N$, whose empirical coverage $P(\mu \in C_N)$ is measured over 4000 repeats. Separately, choosing an initial seed $\xi_0$ drives the recurrence $\xi_{k+1}$ to generate a reproducible stream of draws and a repeatable estimate with its binomial $\mathrm{SE}$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$s^2$ versus $\sigma^2$</summary>

$\sigma^2$ is the fixed, unknown population variance of the distribution, whereas $s^2 = \tfrac{1}{N-1}\sum_{i=1}^N (X_i - \bar X)^2$ is a random estimate computed from the $N$ draws. The divisor $N - 1$ accounts for measuring deviations from $\bar X$ rather than from the unknown $\mu$.

</details>

<details class="nb-fold" markdown="1">
<summary>$C<em>N$ and $P(\mu \in C</em>N)$</summary>

The true mean $\mu$ is fixed; the interval $C_N = [\bar X - z\,\mathrm{SE},\, \bar X + z\,\mathrm{SE}]$ is the random object that shifts and changes width on every sample. Coverage $P(\mu \in C_N)$ is a frequency property of the procedure across independent repeats, estimated here from 4000 trials.

</details>

<details class="nb-fold" markdown="1">
<summary>$\mathrm{SE}$: general versus binomial form</summary>

For general real samples $\mathrm{SE} = s/\sqrt N$. In the seed table for the quarter-disc $\pi$ estimator, each draw is a Bernoulli hit scaled by $4$ with sample fraction $\hat p$, so the kernel computes $\mathrm{SE} = 4\sqrt{\hat p(1 - \hat p)/N}$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\xi<em>k$ and the seed $\xi</em>0$</summary>

This section denotes the LCG state by $\xi_k$ rather than §1's $s$ so it does not collide with the sample standard deviation $s$. Fixing the integer seed $\xi_0$ fixes the entire sequence $\xi_1, \xi_2, \dots$ deterministically.

</details>

</details>

</details>

$\sigma$ is as unknown as $I$. Replace it with the sample variance, whose $N-1$
pays for measuring deviations from $\bar X$ rather than from the true mean:

$$
s^2 = \frac{1}{N-1}\sum_{i=1}^{N}\left(X_i - \bar X\right)^2,
\qquad
\bar X \pm z\,\frac{s}{\sqrt N}.
$$

By the central limit theorem $\bar X$ is close to normal for large $N$, so
$z = 1.96$ gives a 95% interval: over many repeats, 95% of such intervals contain
the true mean. That is a claim about the procedure, and it can be tested.

**Seeds.** A pseudo-random generator is a deterministic sequence; the seed picks the
starting point. The same seed reproduces a run bit for bit, which is what makes a
Monte Carlo result checkable. Below, the kernel's generator is transcribed into
Python and run for 8000 points (16 steps of 500, the kernel's first test case).
Change the seed: the estimate moves, and it moves by about one standard error.

<!-- table:cards -->

| seed | estimate | standard error | error / SE | rerun identical |
|---|---|---|---|---|
| 1 | 3.1605 | 0.0182 | +1.04 | `True` |

At seed 1 a compiled copy of the kernel's `next` and loop gives the same 3.1605 and
0.0182, so the transcription is exact. Report the seed with the result, and the bar
with both.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-28f640e8f9" data-nb-payload="{&quot;id&quot;:&quot;pred-28f640e8f9&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §3&quot;}" markdown="1">

**Predict first.** Draw $N = 5$ values from the exponential distribution (mean 1, strongly skewed) and form $\bar X \pm 1.96\,s/\sqrt 5$. Over 4000 repeats, the interval contains 1 about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-28f640e8f9" value="0"><span>50% of the time</span></label>
  <label class="nb-option"><input type="radio" name="pred-28f640e8f9" value="1"><span>80% of the time</span></label>
  <label class="nb-option"><input type="radio" name="pred-28f640e8f9" value="2"><span>95% of the time</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Too pessimistic: the interval is short, but not that short. The undercoverage at $N = 5$ is a few times the nominal 5%, not ten times.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Five draws give a noisy $s$ that is often too small, and the skew leaves $\bar X$ far from normal. The bar is too short about one time in five.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is the nominal level, which assumes $\bar X$ is normal and $s = \sigma$. Neither holds at $N = 5$ for a skewed distribution.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 80% of the time.** Five draws give a noisy $s$ that is often too small, and the skew leaves $\bar X$ far from normal. The bar is too short about one time in five.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-28f640e8f9" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| N | normal | π indicator | exponential |
| --- | --- | --- | --- |
| 5 | 0.88 | 0.7 | 0.808 |
| 10 | 0.922 | 0.908 | 0.875 |
| 30 | 0.936 | 0.901 | 0.902 |
| 100 | 0.948 | 0.948 | 0.937 |
| 1000 | 0.95 | 0.948 | 0.955 |

Fraction of 4000 nominal-95% intervals that contain the true mean. At $N = 5$ the exponential covers **80.8%** and even the normal only **88.0%** (for a normal, the shortfall is exactly what Student's $t$ corrects). The π indicator covers **70.0%**: with probability $(\pi/4)^5 = 0.299$ all five points land inside, $s = 0$, and the bar has zero width. By $N = 1000$ all three are within sampling noise of 95%.

</details>

</div>

> **Watch out.** Quoting $\bar X \pm 1.96\,s/\sqrt N$ as a 95% interval from a handful of runs.
>
> The 95% is asymptotic. With five runs of a skewed output the table measures 81% coverage, so roughly one bar in five misses. Each run of an expensive model is a sample, and five samples is a small $N$.
>
> **Check:** rerun a case with a known answer many times and count how often the bar contains it; with few runs, widen to Student's $t$ or report the runs themselves.

<details class="nb-breaks" markdown="1">
<summary>When the 95% interval breaks</summary>

- **Assumes:** $N$ is large enough that $\bar X$ is close to normal and $s$ close to $\sigma$
- **When it fails:** at small $N$ or with a skewed or heavy-tailed output the coverage falls below 95% (81% for the exponential at $N = 5$ in §3)
- **Check:** run a coverage experiment on a case with a known answer, or compare the bar across seeds

</details>

## 4. Variance reduction

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given $U$ uniform on $[0,1]$ and $f(u) = e^u$, find an unbiased estimator of $I = \mathbb{E}[f(U)]$ with less variance per evaluation of $f$ than plain sampling: find $c^* \in \mathbb{R}$ minimising $\operatorname{Var} Y_c$, and compare $Y_{c^*}$ and the antithetic pair $Y_A$ with $f(U)$.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $U$ | $\text{uniform on } [0,1]$ | one sample, with known mean $\mathbb{E}\,U = \tfrac12$ |
| $f$ | $[0,1] \to \mathbb{R}$ | the integrand $f(u) = e^u$ |
| $I$ | $\mathbb{R}$ | the target $\int_0^1 e^x\,\mathrm{d}x = e - 1$ |
| $\sigma_f^2$ | $(0, \infty)$ | $\operatorname{Var} f(U)$, the plain estimator's variance per sample |
| $c$ | $\mathbb{R}$ | the control coefficient (the slider) |
| $Y_c$ | $\mathbb{R}$ | the control-variate sample $e^U - c\,(U - \tfrac12)$ |
| $c^*$ | $\mathbb{R}$ | the minimiser of $c \mapsto \operatorname{Var} Y_c$ |
| $\rho$ | $[-1, 1]$ | the correlation $\operatorname{Corr}(e^U, U)$ |
| $Y_A$ | $\mathbb{R}$ | the antithetic pair $\tfrac12(e^U + e^{1-U})$, which costs two evaluations |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

A uniform draw $U$ on $[0,1]$ feeds both the integrand $f(U) = e^U$ (with target mean $I$ and baseline variance $\sigma_f^2$) and the zero-mean control term $c\,(U - \tfrac12)$ to form the unbiased estimator $Y_c$. Varying $c$ traces $\operatorname{Var} Y_c$ down to its minimum at $c^*$, governed by the correlation $\rho = \operatorname{Corr}(e^U, U)$, while pairing $U$ with $1 - U$ defines the antithetic average $Y_A$ at twice the evaluation cost per sample.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$Y_c$ and $c$ versus $c^*$</summary>

Because $\mathbb{E}[U - \tfrac12] = 0$, $Y_c = e^U - c\,(U - \tfrac12)$ is unbiased for every $c \in \mathbb{R}$, not only at the optimum. The slider sweeps $c$, while $c^*$ marks the unique minimiser of $c \mapsto \operatorname{Var} Y_c$.

</details>

<details class="nb-fold" markdown="1">
<summary>$\rho$ and $\sigma_f^2$</summary>

$\sigma_f^2 = \operatorname{Var} f(U)$ is the plain estimator's variance per draw, and $\rho = \operatorname{Corr}(e^U, U) \in [-1, 1]$ is the dimensionless linear correlation between the integrand and the control variate. Both are fixed properties of $(e^U, U)$ on $[0, 1]$.

</details>

<details class="nb-fold" markdown="1">
<summary>$Y_A$ and cost per evaluation</summary>

One antithetic sample $Y_A = \tfrac12(e^U + e^{1-U})$ requires two evaluations of $f$ rather than one. Comparing $Y_A$ fairly against plain sampling or $Y_c$ accounts for that factor of two in evaluation budget, not just variance per sample.

</details>

</details>

</details>

The rate is fixed at $N^{-1/2}$; the constant $\sigma$ is not. Every halving of
$\sigma$ saves a factor of four in samples. Take $I = \int_0^1 e^x\,\mathrm{d}x = e - 1$,
with $U$ uniform on $[0,1]$.

**Control variate.** $U$ itself has known mean $\tfrac12$ and tracks $e^U$. For any
$c$, $Y_c = e^U - c\,(U - \tfrac12)$ is still unbiased, with

$$
\operatorname{Var} Y_c = \sigma_f^2 - 2c\,\operatorname{Cov}(e^U, U) + c^2 \operatorname{Var} U .
$$

A quadratic in $c$, smallest at $c^* = \operatorname{Cov}(e^U, U)/\operatorname{Var}U$,
where it equals $\sigma_f^2(1 - \rho^2)$. So the factor gained is $1/(1-\rho^2)$:
$\rho = 0.9$ buys about 5, $\rho = 0.99$ about 50.

**Antithetic pairs.** Average $e^U$ and $e^{1-U}$. A pair costs two evaluations and
has variance $\tfrac12(\sigma_f^2 + \operatorname{Cov}(e^U, e^{1-U}))$. Because $e^x$
is monotone the covariance is negative, so a pair beats two independent draws.

Move $c$: the sampled variance of $Y_c$ traces the parabola.

:::figure nb-m07-mc

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-9e79b12d55" data-nb-payload="{&quot;id&quot;:&quot;pred-9e79b12d55&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §4&quot;}" markdown="1">

**Predict first.** At the best $c$, the control variate $U$ cuts the variance of the $e^U$ estimator by a factor of about

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-9e79b12d55" value="0"><span>1000</span></label>
  <label class="nb-option"><input type="radio" name="pred-9e79b12d55" value="1"><span>60</span></label>
  <label class="nb-option"><input type="radio" name="pred-9e79b12d55" value="2"><span>2</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That would need $\rho \approx 0.9995$. The curvature of $e^x$ is what the linear control cannot remove, and it leaves $\sigma_f^2(1-\rho^2)$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$\rho(e^U, U) \approx 0.992$, so $1/(1-\rho^2) \approx 61$: the same accuracy for one sixtieth of the samples.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is what a modest correlation buys ($\rho \approx 0.7$). Over $[0,1]$ the exponential is very nearly a straight line in $U$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: 60.** $\rho(e^U, U) \approx 0.992$, so $1/(1-\rho^2) \approx 61$: the same accuracy for one sixtieth of the samples.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-9e79b12d55" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="Var of one sample against coefficient c"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">1.5</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2.25</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3</text><line x1="74" y1="189.1" x2="538" y2="189.1" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="193.1" text-anchor="end" font-size="13" class="text-ink">10⁻²</text><line x1="74" y1="85.4" x2="538" y2="85.4" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="89.4" text-anchor="end" font-size="13" class="text-ink">10⁻¹</text><polyline points="74.0,45.1 74.0,45.1 81.7,47.8 89.5,50.5 97.2,53.4 104.9,56.3 112.7,59.3 120.4,62.4 128.1,65.6 135.9,68.9 143.6,72.4 151.3,76.0 159.1,79.7 166.8,83.6 174.5,87.7 182.3,91.9 190.0,96.4 197.7,101.0 205.5,105.9 213.2,111.1 220.9,116.5 228.7,122.3 236.4,128.4 244.1,134.9 251.9,141.9 259.6,149.3 267.3,157.3 275.1,165.8 282.8,174.9 290.5,184.6 298.3,194.8 306.0,205.2 313.7,215.2 321.5,223.7 329.2,229.4 336.9,230.9 344.7,227.7 352.4,220.7 360.1,211.4 367.9,201.2 375.6,190.8 383.3,180.8 391.1,171.3 398.8,162.4 406.5,154.1 414.3,146.4 422.0,139.1 429.7,132.4 437.5,126.0 445.2,120.0 452.9,114.4 460.7,109.1 468.4,104.0 476.1,99.2 483.9,94.6 491.6,90.3 499.3,86.1 507.1,82.1 514.8,78.3 522.5,74.6 530.3,71.1 538.0,67.6" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">coefficient c</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">Var of one sample</text></svg>
</div>

<!-- table:cards -->

| estimator | variance per sample | per evaluation, against plain |
|---|---|---|
| plain $e^U$ | 0.2420 | 1 |
| control, $c = 0.00$ (sampled) | 0.24452 | 1.0 |
| control, $c^* = 1.690$ (exact) | 0.00394 | **61.4** |
| antithetic pair (exact; sampled 0.00392) | 0.00391 | **30.9** |

$\rho = 0.9918$, and $1/(1-\rho^2) = 61.4$. The
antithetic factor is per evaluation: a pair costs two. Note what $c^*$ is:
$\operatorname{Cov}/\operatorname{Var}$, the least-squares slope of $e^U$ on
$U$. The control variate subtracts a fitted line, and the residual is what is
left to average. §5 is that fit.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When variance reduction breaks</summary>

- **Assumes:** the control is strongly correlated with $f$ and its mean is known exactly; for antithetic pairs, $f$ is monotone
- **When it fails:** a weak correlation buys only $1/(1-\rho^2)$, near 1; a control with an estimated mean brings that estimate's error with it; a symmetric $f$ makes antithetic pairs cost double
- **Check:** measure the variance per evaluation of both estimators on a pilot run before committing to the long one

</details>

## 5. Regression as averaging

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given data $(x_i, y_i) \in \mathbb{R}^2$, $i = 1, \dots, n$, find $\hat\beta = (a, b) \in \mathbb{R}^2$ minimising $S(a, b) = \sum_i (y_i - a - b x_i)^2 = \lVert y - X\beta \rVert^2$. Then find the reverse fit $(a', b')$ minimising $\sum_i (x_i - a' - b' y_i)^2$, and compare the two lines in the same axes.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $n$ | $\mathbb{N}$ | the number of points, here 5 |
| $x,\ y$ | $\mathbb{R}^n$ | the data: $x = (0, 1, 2, 3, 4)$, $y = (1.1, 1.9, 3.2, 3.8, y_5)$, with $y_5$ on the slider |
| $X$ | $\mathbb{R}^{n \times 2}$ | the design matrix $[\mathbf{1}\;\, x]$ |
| $\beta = (a, b)$ | $\mathbb{R}^2$ | intercept and slope, the unknowns; $\hat\beta$ is the minimiser |
| $S$ | $\mathbb{R}^2 \to [0, \infty)$ | the sum of squared vertical residuals |
| $e$ | $\mathbb{R}^n$ | the residual $y - X\hat\beta$ |
| $\bar x,\ \bar y$ | $\mathbb{R}$ | the means of $x$ and $y$ |
| $S_{xx},\ S_{yy},\ S_{xy}$ | $\mathbb{R}$ | $\sum_i (x_i - \bar x)^2$, $\sum_i (y_i - \bar y)^2$ and $\sum_i (x_i - \bar x)(y_i - \bar y)$ |
| $m_i$ | $\mathbb{R}$ | the slope from $(\bar x, \bar y)$ to point $i$, for $x_i \ne \bar x$ |
| $r$ | $[-1, 1]$ | the correlation coefficient $S_{xy}/\sqrt{S_{xx} S_{yy}}$ |
| $s_x,\ s_y$ | $[0, \infty)$ | the standard deviations of $x$ and $y$ |
| $s,\ \mathrm{SE}(b)$ | $[0, \infty)$ | the residual standard deviation, $s^2 = \sum_i e_i^2/(n - 2)$, and the slope's standard error |
| $(a', b')$ | $\mathbb{R}^2$ | the reverse fit $x \approx a' + b' y$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The $n$ data pairs $(x_i, y_i)$ assemble into the design matrix $X = [\mathbf{1}\;\,x]$ and response vector $y$; minimising $S(a, b) = \lVert y - X\beta \rVert^2$ selects $\hat\beta = (a, b)$ and yields the residual vector $e = y - X\hat\beta$. The means $(\bar x, \bar y)$ and centred sums $S_{xx}, S_{yy}, S_{xy}$ express the fit through the pairwise slopes $m_i$, the correlation $r$ and the spreads $s_x, s_y$, while $e$ gives the residual standard deviation $s$ and slope uncertainty $\mathrm{SE}(b)$. Swapping the roles of $x$ and $y$ defines the reverse fit $(a', b')$ from horizontal residuals so both lines can be plotted together.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$X$, $\beta$ and $\hat\beta$</summary>

The design matrix $X = [\mathbf{1}\;\,x] \in \mathbb{R}^{n \times 2}$ places a column of ones beside $x$, so $X\beta$ has entries $a + b x_i$. Here $\beta = (a, b)$ is any candidate parameter pair and $\hat\beta$ is the minimiser of $S$.

</details>

<details class="nb-fold" markdown="1">
<summary>$S<em>{xx}, S</em>{yy}, S<em>{xy}$ versus $s</em>x, s_y$ and $r$</summary>

$S_{xx}, S_{yy}, S_{xy}$ are unscaled centred sums of squares and cross-products, whereas $s_x$ and $s_y$ divide by $n - 1$ before taking the square root. The correlation $r = S_{xy}/\sqrt{S_{xx} S_{yy}}$ is dimensionless because any common divisor cancels between numerator and denominator.

</details>

<details class="nb-fold" markdown="1">
<summary>$m<em>i$ and the point $x</em>i = \bar x$</summary>

Each $m_i = (y_i - \bar y)/(x_i - \bar x)$ is the slope from the mean point $(\bar x, \bar y)$ to $(x_i, y_i)$. It is undefined when $x_i = \bar x$ (here $x_3 = 2$), which carries zero weight $(x_i - \bar x)^2 = 0$ in the weighted average for $b$.

</details>

<details class="nb-fold" markdown="1">
<summary>$s$ versus $s_y$ and $\mathrm{SE}(b)$, and $(a&#x27;, b&#x27;)$</summary>

$s = \sqrt{\sum_i e_i^2/(n - 2)}$ is the residual standard deviation (with $n - 2$ degrees of freedom for two fitted parameters), not the spread $s_y$ of $y$ itself; it sets the slope standard error $\mathrm{SE}(b)$. The primed pair $(a', b')$ minimises squared horizontal residuals $x_i - a' - b' y_i$ instead of vertical ones.

</details>

</details>

</details>

The book's five points: $x = 0, 1, 2, 3, 4$ and $y = 1.1, 1.9, 3.2, 3.8, 5.1$. Fit
$y \approx a + bx$ by minimising $S(a, b) = \sum (y_i - a - bx_i)^2$. Setting both
partial derivatives to zero gives the **normal equations**, which in matrix form,
with $X = [\mathbf{1}\;\, x]$, are

$$
X^\top (y - X\hat\beta) = 0
\quad\Longleftrightarrow\quad
X^\top X\,\hat\beta = X^\top y .
$$

Read the left form geometrically: the residual is orthogonal to every column of
$X$, so $X\hat\beta$ is the **orthogonal projection** of $y$ onto the plane spanned by
$\mathbf{1}$ and $x$. The ones row says $\sum e_i = 0$, so the line passes through
$(\bar x, \bar y)$. The $x$ row then gives

$$
b = \frac{S_{xy}}{S_{xx}}
= \frac{\sum_i (x_i - \bar x)^2 \, m_i}{\sum_i (x_i - \bar x)^2},
\qquad m_i = \frac{y_i - \bar y}{x_i - \bar x}:
$$

a **weighted average** of the slopes from the mean point to each data point, the
weights favouring points far from $\bar x$. That is why one distant point can move
the line. The correlation coefficient $r = S_{xy}/\sqrt{S_{xx}S_{yy}}$ rescales the
same sum, so $b = r\,s_y/s_x$; and $\mathrm{SE}(b) = s/\sqrt{S_{xx}}$ with
$s^2 = \sum e_i^2/(n-2)$. Move the last point and watch $b$, $r$ and the bar.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-30d2b05e8d" data-nb-payload="{&quot;id&quot;:&quot;pred-30d2b05e8d&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §5&quot;}" markdown="1">

**Predict first.** Now regress $x$ on $y$ instead, minimising horizontal distances, and draw that line in the same axes. Compared with the $y$-on-$x$ line it is

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-30d2b05e8d" value="0"><span>shallower, and parallel to it</span></label>
  <label class="nb-option"><input type="radio" name="pred-30d2b05e8d" value="1"><span>steeper, and the two cross at the mean point</span></label>
  <label class="nb-option"><input type="radio" name="pred-30d2b05e8d" value="2"><span>the same line, since the data are the same</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Both lines pass through the mean point, so they cannot be parallel unless they coincide; and dividing by $r^2 < 1$ makes the swapped one steeper.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Both pass through $(\bar x, \bar y)$. In the $x$–$y$ axes the swapped line has slope $1/b' = S_{yy}/S_{xy} = b/r^2$, which is steeper when $|r| < 1$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each fit minimises a different distance. The two lines agree only when every point lies on one line, $|r| = 1$.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: steeper, and the two cross at the mean point.** Both pass through $(\bar x, \bar y)$. In the $x$–$y$ axes the swapped line has slope $1/b' = S_{yy}/S_{xy} = b/r^2$, which is steeper when $|r| < 1$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-30d2b05e8d" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<div class="nb-svg">
<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 290" role="img" aria-label="y against x"><line x1="74.0" y1="34" x2="74.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="74.0" y="260" text-anchor="middle" font-size="13" class="text-ink">-0.5</text><line x1="190.0" y1="34" x2="190.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="190.0" y="260" text-anchor="middle" font-size="13" class="text-ink">0.75</text><line x1="306.0" y1="34" x2="306.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="306.0" y="260" text-anchor="middle" font-size="13" class="text-ink">2</text><line x1="422.0" y1="34" x2="422.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="422.0" y="260" text-anchor="middle" font-size="13" class="text-ink">3.25</text><line x1="538.0" y1="34" x2="538.0" y2="242" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="538.0" y="260" text-anchor="middle" font-size="13" class="text-ink">4.5</text><line x1="74" y1="242.0" x2="538" y2="242.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="246.0" text-anchor="end" font-size="13" class="text-ink">0.291</text><line x1="74" y1="190.0" x2="538" y2="190.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="194.0" text-anchor="end" font-size="13" class="text-ink">1.45</text><line x1="74" y1="138.0" x2="538" y2="138.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="142.0" text-anchor="end" font-size="13" class="text-ink">2.6</text><line x1="74" y1="86.0" x2="538" y2="86.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="90.0" text-anchor="end" font-size="13" class="text-ink">3.75</text><line x1="74" y1="34.0" x2="538" y2="34.0" class="fig-grid" stroke-opacity="0.35" stroke-width="1"/><text x="66" y="38.0" text-anchor="end" font-size="13" class="text-ink">4.91</text><polyline points="74.0,202.2 538.0,73.8" fill="none" class="fig-line" style="fill:none" stroke-width="2.2"/><line x1="74" y1="16" x2="96" y2="16" class="fig-line" style="fill:none" stroke-width="2.4"/><text x="102" y="20" font-size="13" class="text-ink">y on x</text><polyline points="74.0,230.9 538.0,45.1" fill="none" class="fig-warn" style="fill:none" stroke-width="2.2" stroke-dasharray="6 3"/><line x1="160" y1="16" x2="182" y2="16" class="fig-warn" style="fill:none" stroke-width="2.4" stroke-dasharray="6 3"/><text x="188" y="20" font-size="13" class="text-ink">x on y</text><polyline points="120.4,205.6 213.2,169.5 306.0,111.0 398.8,83.9 491.6,120.0" fill="none" class="fig-good" style="fill:none" stroke-width="2.2" stroke-dasharray="2 3"/><line x1="246" y1="16" x2="268" y2="16" class="fig-good" style="fill:none" stroke-width="2.4" stroke-dasharray="2 3"/><text x="274" y="20" font-size="13" class="text-ink">series</text><text x="306.0" y="282" text-anchor="middle" font-size="14" class="text-ink">x</text><text x="18" y="138.0" text-anchor="middle" font-size="14" class="text-ink" transform="rotate(-90 18 138.0)">y</text></svg>
</div>

<!-- table:cards -->

| quantity | value |
|---|---|
| slope $b$, intercept $a$ | 0.5700, 1.4600 |
| weighted average of slopes to the mean point | 0.5700 |
| $r$, and $r^2$ | 0.8314, 0.6913 |
| $b \cdot b'$ (slopes of $y$ on $x$ and $x$ on $y$) | 0.6913 |
| $\mathrm{SE}(b)$, and $b/\mathrm{SE}$ | 0.2199, 2.6 |
| $\max \lvert X^\top e \rvert$ | 4.4e-15 |

At $y_5 = 3$ the scissors about the mean point is open. Slide to the book's
$y_5 = 5.1$ and $r$ is so close to 1 that the lines almost coincide; the table
then shows the page's numbers: $b = 0.99$,
$\mathrm{SE} = 0.0597$, $t = 16.6$. $X^\top e$ is zero to round-off for any data:
it checks the arithmetic, never the model. This is the bridge to M03: the
normal equations are a linear system, and forming $X^\top X$ squares the
condition number, which is why large fits use QR on $X$ instead.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When least squares breaks</summary>

- **Assumes:** the errors are independent with constant variance, and the model is linear in its parameters
- **When it fails:** correlated or heteroscedastic errors make $s/\sqrt{S_{xx}}$ too small; one high-leverage point can move the slope a long way
- **Check:** plot the residuals against $x$ and in order; $X^\top e = 0$ checks the arithmetic, never the model

</details>

## 6. A sensitivity study: an uncertain pivot

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given independent errors $\delta_A \sim N(0, \sigma_A^2)$ and $\delta_B \sim N(0, \sigma_B^2)$ in the two inner pivot heights, and the map $y$ from those heights to the camber change over $\pm 40$ mm of travel, find the distribution of $y(z_A^0 + \delta_A,\ z_B^0 + \delta_B)$ (its mean, standard deviation and 95% range) and the share of $\operatorname{Var} y$ owed to each input.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $i$ | $\{A, B\}$ | the input index: $A$ the lower arm's inner pivot, $B$ the upper arm's |
| $z_i$ | $\mathbb{R}$ | the pivot heights (m); nominal $z_A^0 = 0.155$, $z_B^0 = 0.475$ |
| $\delta_i$ | $\text{independent},\ N(0, \sigma_i^2)$ | the errors in the two heights (mm) |
| $\sigma_i$ | $[0, 5]$ | their scatter (mm), the two sliders |
| $s$ | $[-40, 40]$ | wheel travel (mm) |
| $\theta$ | $[-0.5, 0.5]$ | the lower arm's angle (rad), found by bisection so that the travel is $s$ |
| $\gamma$ | $[-40, 40] \to \mathbb{R}$ | camber (deg) as a function of travel, for one geometry |
| $y$ | $\mathbb{R}^2 \to \mathbb{R}$ | the camber change $\gamma(40) - \gamma(-40)$ (deg) as a function of $(z_A, z_B)$; $y_0$ at the nominal heights |
| $k_i$ | $\mathbb{R}$ | the sensitivity $\partial y/\partial z_i$ at the nominal heights (deg/mm) |
| $N$ | $\mathbb{N}$ | the number of sampled geometries, 2000 |
| $r_i^2$ | $[0, 1]$ | the squared sample correlation of $y$ with input $i$: its estimated share of $\operatorname{Var} y$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Independent normal errors $\delta_A, \delta_B$ (with slider spreads $\sigma_A, \sigma_B$ in mm) perturb the nominal inner pivot heights $z_A^0, z_B^0$ (converted from mm to m). For each of $N = 2000$ sampled geometries, bisection solves for the lower-arm angle $\theta$ that achieves wheel travel $s = \pm 40$ mm, evaluates camber $\gamma(s)$ (deg) and forms the camber change $y = \gamma(40) - \gamma(-40)$. Regressing the sampled outputs $y$ on each input estimates its local sensitivity $k_i = \partial y / \partial z_i$ (deg/mm) and variance share $r_i^2$.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$z<em>i$ (m) versus $\delta</em>i$ and $\sigma_i$ (mm)</summary>

Nominal pivot heights $z_A^0 = 0.155$ and $z_B^0 = 0.475$ are in metres for the front-view geometry, while the perturbations $\delta_i \sim N(0, \sigma_i^2)$ and slider spreads $\sigma_i$ are in millimetres. The solver divides $\delta_i$ by $1000$ before adding it to $z_i^0$, and reports sensitivities $k_i$ in deg/mm.

</details>

<details class="nb-fold" markdown="1">
<summary>$s$, $\theta$ and $\gamma(s)$</summary>

Wheel travel $s \in [-40, 40]$ mm is the target vertical displacement of the wheel centre, not the direct linkage input. For each geometry, bisection finds the lower-arm angle $\theta \in [-0.5, 0.5]$ rad that matches $s = \pm 40$ mm, and $\gamma(s)$ reads the upright camber in degrees.

</details>

<details class="nb-fold" markdown="1">
<summary>$y$ versus $y<em>0$ and $k</em>i$</summary>

$y(z_A, z_B) = \gamma(40) - \gamma(-40)$ is the total camber change (deg) across the $\pm 40$ mm stroke, with $y_0$ its value at the nominal heights. Each $k_i = \partial y/\partial z_i$ (deg/mm) is the local linear sensitivity at the nominal point, estimated either by finite differences or by regression slope.

</details>

<details class="nb-fold" markdown="1">
<summary>$r_i^2$ as a variance share</summary>

Because $\delta_A$ and $\delta_B$ are independent, the squared sample correlation $r_i^2$ between $y$ and input $i$ estimates the fraction of $\operatorname{Var} y$ explained linearly by input $i$ alone. For a purely linear response with independent inputs, $r_A^2 + r_B^2$ approaches $1$; any shortfall reflects nonlinearity or sampling noise.

</details>

</details>

</details>

*Maths applied* §1.2 models a double wishbone in front view: two arms turning about
inner pivots $A$ and $B$, joined by a rigid upright. Its output is the camber change
over $\pm 40$ mm of wheel travel. Suppose the two inner pivot heights are only known
to a scatter $\sigma$ each, independently. What is the spread of the camber change,
and which pivot causes it?

This is an average over the inputs, so it is Monte Carlo. Draw 2000 geometries,
solve each (two circles meet, then a bisection for the arm angle that gives
$\pm 40$ mm), and read the output's distribution. The regression of §5 then splits
the spread. Write $\delta_i$ for the error in input $i$. For a nearly linear
response $y \approx y_0 + \sum_i k_i \delta_i$ with independent inputs,
$\operatorname{Var} y = \sum_i k_i^2 \sigma_i^2$; the fitted slope on input $i$
estimates the sensitivity $k_i$, and $r_i^2$ estimates its share.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-0d70dacaf7" data-nb-payload="{&quot;id&quot;:&quot;pred-0d70dacaf7&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §6&quot;}" markdown="1">

**Predict first.** Both inner pivots scatter by the same $\sigma = 2$ mm. The lower arm is longer than the upper. Which pivot carries most of the spread in camber change?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-0d70dacaf7" value="0"><span>the upper pivot, about two thirds</span></label>
  <label class="nb-option"><input type="radio" name="pred-0d70dacaf7" value="1"><span>the lower pivot, about two thirds</span></label>
  <label class="nb-option"><input type="radio" name="pred-0d70dacaf7" value="2"><span>they share it about equally</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The shorter upper arm turns a millimetre of pivot height into more angle: $|k_B| > |k_A|$, and the shares go as $k_i^2\sigma_i^2$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A longer arm makes a given pivot error a smaller angle error, so the lower arm is the *less* sensitive of the two.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Equal input scatter gives equal shares only if the sensitivities are equal. The two arms have different lengths and angles, so they do not.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: the upper pivot, about two thirds.** The shorter upper arm turns a millimetre of pivot height into more angle: $|k_B| > |k_A|$, and the shares go as $k_i^2\sigma_i^2$.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-0d70dacaf7" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

Nominal camber runs from -0.13° to -2.08°, a
fall of **1.95°** (the book's 1.95°). Dashed: ±0.1°
around it, the chapter's tolerance.

<!-- table:cards -->

| quantity | value |
|---|---|
| mean, and its SE | 1.948°, 0.0021° |
| standard deviation (sampled; linear $\sqrt{\sum k_i^2\sigma_i^2}$) | 0.0957°; 0.0959° |
| 95% of builds between | 1.764° and 2.138° |
| builds more than 0.1° from nominal | 29.7% |
| slope on the lower pivot (finite difference) | +0.0272 °/mm (+0.0281), $r^2$ = 0.33 |
| slope on the upper pivot (finite difference) | -0.0382 °/mm (-0.0388), $r^2$ = 0.65 |

The two $r^2$ shares sum to 0.98: the response is close to linear
over this scatter, so the linear spread and the sampled one agree. The
sampling needed no derivative; it would work as well for an output with a
kink. The S track asks the same question of the full otkd model, where the
sampling and the reading are the same and each sample is a 3-D solve.

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When a sampled sensitivity study breaks</summary>

- **Assumes:** the input distributions are right, independent, and the model holds over the whole sampled range
- **When it fails:** a shared cause (one fixture drilling both pivots) correlates the inputs and the spread changes; outside the model's range the samples describe the model, not the car
- **Check:** the $r^2$ shares should sum to near 1, and the sampled spread should match $\sqrt{\sum_i (k_i \sigma_i)^2}$; if not, the response is non-linear or the inputs interact

</details>

## Practice

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:0.0392,&quot;tolerance&quot;:0.0005}" markdown="1">

**Practice A (steps partly filled).** A Monte Carlo run of $N = 10\,000$ samples has sample standard deviation $s = 2.0$. First $\mathrm{SE} = s/\sqrt N = 2.0/100 = \;?$; then the 95% half-width is $1.96 \times \mathrm{SE}$. Enter the half-width.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.0001" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$\mathrm{SE} = 2.0/100 = 0.02$; half-width $= 1.96 \times 0.02 = 0.0392$.

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:80000.0,&quot;tolerance&quot;:1.0}" markdown="1">

**Practice B (with a hint).** At $N = 5000$ your estimate's standard error is $0.012$. How many samples give a standard error of $0.003$?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$N = 5000 \times (0.012/0.003)^2 = 5000 \times 16 = 80\,000$.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

$\mathrm{SE} \propto N^{-1/2}$, so $N \propto \mathrm{SE}^{-2}$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

The error must fall by a factor of 4, so $N$ rises by $4^2$.

</details>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:10.256410256410254,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C (on your own).** A cheap model correlates with the expensive one at $\rho = 0.95$ and its mean is known exactly. Used as a control variate with the best coefficient, by what factor does it cut the number of samples for a given error bar?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.01" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

The variance becomes $\sigma^2(1-\rho^2) = 0.0975\,\sigma^2$, so the samples needed fall by $1/(1 - 0.95^2) \approx 10.3$. At $\rho = 0.99$ it would be about 50: the factor is all in the last digits of $\rho$.

</details>

</div>

**Mixed practice: which method, and why?**

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:false,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §6&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m07 §1&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A smooth integrand on $[0,1]^2$, wanted to $10^{-8}$.

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q0" value="0"><span>a product quadrature rule, checked with a convergence table</span></label>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q0" value="1"><span>Monte Carlo with antithetic pairs</span></label>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q0" value="2"><span>plain Monte Carlo with a large N</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

In two dimensions a smooth rule of order $p$ in $h$ is order $p/2$ in $N$, and Gauss or Simpson rules converge fast. M01's table confirms the order.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A constant factor off $\sigma$ does not change the $N^{-1/2}$ rate; $10^{-8}$ stays out of reach.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

At $\sigma/\sqrt N$ an error of $10^{-8}$ needs about $10^{16}\sigma^2$ samples. Sampling is for high dimension or rough integrands.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The mean camber change when twelve geometry inputs each scatter independently.

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q1" value="0"><span>one solve at the nominal geometry</span></label>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q1" value="1"><span>Monte Carlo over the inputs, with an error bar</span></label>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q1" value="2"><span>a grid over all twelve inputs</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That gives the nominal output, not its mean or spread. For a non-linear response the mean is not even the nominal value.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The rate does not depend on the twelve dimensions, and the same samples give the spread and, by regression, each input's share.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Even 5 levels per input is $5^{12} \approx 2.4 \times 10^8$ solves. The grid's cost is exponential in the dimension.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Three Monte Carlo runs at $N$, $4N$, $16N$ give RMS errors 0.040, 0.021, 0.0098. What is the observed order in $N$?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q2" value="0"><span>about 1, as for a first-order method</span></label>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q2" value="1"><span>about 2, since each ratio is about 2</span></label>
  <label class="nb-option"><input type="radio" name="quiz-81e7bf29cf-q2" value="2"><span>about one half</span></label>
</fieldset>


<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The ratios are near 2 per quadrupling, not 4: $\log_4 2 = 0.5$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The ratio is the factor for a step of 4 in $N$; the order is its base-4 logarithm, as M01's base-2 logarithm for halving $h$.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$\log_4(0.040/0.021) \approx 0.46$ and $\log_4(0.021/0.0098) \approx 0.55$: order $\tfrac12$, scattering as random errors do.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check choices</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. a product quadrature rule, checked with a convergence table.** In two dimensions a smooth rule of order $p$ in $h$ is order $p/2$ in $N$, and Gauss or Simpson rules converge fast. M01's table confirms the order.

**2. Monte Carlo over the inputs, with an error bar.** The rate does not depend on the twelve dimensions, and the same samples give the spread and, by regression, each input's share.

**3. about one half.** $\log_4(0.040/0.021) \approx 0.46$ and $\log_4(0.021/0.0098) \approx 0.55$: order $\tfrac12$, scattering as random errors do.

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §1&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;m07 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;m07 §5&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;m07 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** A Monte Carlo estimate has a standard error of $0.03$. To bring it to $0.003$ you need

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q0" value="0"><span>100 times the samples</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q0" value="1"><span>10 times the samples</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q0" value="2"><span>about 3.2 times the samples</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$\sigma/\sqrt{N}$ divided by 10 needs $\sqrt N$ multiplied by 10, so $N$ by 100: one more digit costs a hundredfold.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That treats the error as falling like $1/N$. It falls like $\sigma/\sqrt N$, so a tenfold cut costs $10^2$ times the samples.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That takes a square root the wrong way round: $\sqrt{10}$ times the samples divides the error by only $10^{1/4} \approx 1.8$.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** At equal cost in eight dimensions, plain Monte Carlo beats a product midpoint rule. Why?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q1" value="0"><span>Its constant sigma shrinks as the dimension grows</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q1" value="1"><span>Its rate in N does not depend on d; the rule&#x27;s falls to 2/d</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q1" value="2"><span>Random points cover the cube more evenly than a grid</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Usually the reverse: for the product integrand of §2, $\sigma_d^2 = (\pi^2/8)^d - 1$ grows with $d$. The rate is dimension-free; the constant is not.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The midpoint rule's error is $O(m^{-2})$ with $N = m^d$ points, so $O(N^{-2/d})$. Monte Carlo's is $\sigma/\sqrt N$ whatever $d$. Past $d = 4$ the rule's order is the smaller one.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

They do not: random points clump and leave gaps. Even coverage is what quasi-Monte Carlo buys; plain Monte Carlo wins on the rate, not the spread.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** You draw $N = 5$ values from a skewed distribution and quote $\bar X \pm 1.96\, s/\sqrt N$. Over many repeats, how often does that interval cover the true mean?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q2" value="0"><span>About 95% of the time, by construction</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q2" value="1"><span>Less than 95% of the time</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q2" value="2"><span>More than 95% of the time, because s overestimates sigma</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The 95% rests on $\bar X$ being near-normal and $s$ being near $\sigma$. At $N = 5$ neither holds; §3 measures 81% for the exponential distribution.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

With five draws $s$ is itself noisy and often too small, and the skew leaves $\bar X$ far from normal. Both shrink the coverage; the bar is honest only as $N$ grows.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

$s^2$ is unbiased for $\sigma^2$, and $s$ is biased slightly *low*, not high. Small samples make the bar too short, not too long.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** A control variate $h$ with known mean has correlation $\rho$ with the integrand $f$. At the best coefficient $c$, the variance of $f - c(h - \mathbb{E}h)$ is

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q3" value="0"><span>σ² (1 − ρ²)</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q3" value="1"><span>σ² / ρ²</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q3" value="2"><span>σ² (1 − ρ)</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

At $c^* = \mathrm{Cov}(f, h)/\mathrm{Var}(h)$ the variance is $\sigma_f^2 - \mathrm{Cov}^2/\sigma_h^2 = \sigma_f^2(1 - \rho^2)$: the residual of a regression of $f$ on $h$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That grows as the correlation weakens, which would make a weak control harmful. With $c = 0$ the variance is just $\sigma^2$, so the best $c$ cannot be worse.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The residual variance of a best linear fit loses $\rho^2$, not $\rho$, of the variance: minimise $\sigma_f^2 - 2c\,\mathrm{Cov} + c^2 \sigma_h^2$ and see.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** You fit $y$ on $x$ (slope $b$) and $x$ on $y$ (slope $b'$). The product $b\,b'$ is

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q4" value="0"><span>r squared</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q4" value="1"><span>1, since one line is the other turned round</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q4" value="2"><span>r, the correlation coefficient</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

$b = S_{xy}/S_{xx}$ and $b' = S_{xy}/S_{yy}$, so $b b' = S_{xy}^2/(S_{xx}S_{yy}) = r^2$. The two lines coincide only when $|r| = 1$.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That holds only when every point is on the line. Each fit minimises a different distance (vertical or horizontal), so the lines differ.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each slope carries one factor of $r$: $b = r s_y/s_x$ and $b' = r s_x/s_y$, so the product has two.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** In a sampled sensitivity study with independent inputs and a nearly linear response, what does $r^2$ of the output against one input estimate?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q5" value="0"><span>The sensitivity of the output to that input</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q5" value="1"><span>The probability that the output is within tolerance</span></label>
  <label class="nb-option"><input type="radio" name="quiz-d3300d3034-q5" value="2"><span>That input&#x27;s share of the output variance</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-d3300d3034-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The sensitivity is the regression *slope* $k_i$, in output units per input unit. $r^2$ is dimensionless and also depends on the other inputs' scatter.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is a count of samples inside the band, read off the output alone. $r^2$ is about how the output's variance divides among inputs.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

With $y \approx \sum_i k_i x_i$ and independent inputs, $\mathrm{Var}\,y = \sum_i k_i^2 \sigma_i^2$ and $r_i^2 = k_i^2\sigma_i^2/\mathrm{Var}\,y$.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. 100 times the samples.** $\sigma/\sqrt{N}$ divided by 10 needs $\sqrt N$ multiplied by 10, so $N$ by 100: one more digit costs a hundredfold.

**2. Its rate in N does not depend on d; the rule's falls to 2/d.** The midpoint rule's error is $O(m^{-2})$ with $N = m^d$ points, so $O(N^{-2/d})$. Monte Carlo's is $\sigma/\sqrt N$ whatever $d$. Past $d = 4$ the rule's order is the smaller one.

**3. Less than 95% of the time.** With five draws $s$ is itself noisy and often too small, and the skew leaves $\bar X$ far from normal. Both shrink the coverage; the bar is honest only as $N$ grows.

**4. σ² (1 − ρ²).** At $c^* = \mathrm{Cov}(f, h)/\mathrm{Var}(h)$ the variance is $\sigma_f^2 - \mathrm{Cov}^2/\sigma_h^2 = \sigma_f^2(1 - \rho^2)$: the residual of a regression of $f$ on $h$.

**5. r squared.** $b = S_{xy}/S_{xx}$ and $b' = S_{xy}/S_{yy}$, so $b b' = S_{xy}^2/(S_{xx}S_{yy}) = r^2$. The two lines coincide only when $|r| = 1$.

**6. That input's share of the output variance.** With $y \approx \sum_i k_i x_i$ and independent inputs, $\mathrm{Var}\,y = \sum_i k_i^2 \sigma_i^2$ and $r_i^2 = k_i^2\sigma_i^2/\mathrm{Var}\,y$.

</details>

</div>

> **Keep these:**
>
> 1. An integral is an expectation; the sample mean estimates it with $\mathrm{SE} = \sigma/\sqrt N$, order $\tfrac12$ in $N$.
> 2. That rate does not depend on dimension; a product rule's $N^{-2/d}$ does, so past $d = 4$ sampling wins. The constant $\sigma_d$ may still grow.
> 3. Estimate the bar with $s/\sqrt N$, report the seed with it, and remember the 95% is asymptotic: few or skewed samples cover less.
> 4. Variance reduction changes the constant: a control variate leaves $\sigma^2(1-\rho^2)$; antithetic pairs need a monotone integrand.
> 5. Least squares projects $y$ onto the columns of $X$; the slope is a weighted average of slopes, $b = r s_y/s_x$, and $b b' = r^2$.
> 6. A sensitivity study samples the inputs and reads the output's spread; the regression slope is the sensitivity and $r^2$ is the input's share.

## Your connection

Pick one number in your own work that depends on an input you only know to a tolerance. How many samples would you need to state its spread to two significant figures, and what would you report alongside it?

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $1.96 \times 2.0/100 = 0.0392$.

**Practice B.** $80\,000$, since the error falls by 4 and $N$ rises by 16.

**Practice C.** $1/(1-0.95^2) \approx 10.3$.

**Mixed practice.** a product quadrature rule (2-D, smooth, high accuracy); Monte Carlo over the twelve inputs; order about one half.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 Monte Carlo integration and its rate**

- [Robert and Casella (2004), Monte Carlo Statistical Methods](https://doi.org/10.1007/978-1-4757-4145-2): the Monte Carlo estimator of an integral, its variance, and the central limit theorem behind the $\sigma/\sqrt N$ error.

**§3 Error bars, coverage and seeds**

- [Robert and Casella (2004), Monte Carlo Statistical Methods](https://doi.org/10.1007/978-1-4757-4145-2): confidence intervals from the sample variance, and pseudo-random generators.

**§4 Variance reduction**

- [Robert and Casella (2004), Monte Carlo Statistical Methods](https://doi.org/10.1007/978-1-4757-4145-2): antithetic variables and control variates, and the variance each leaves.

**§5 Regression as averaging**

- [Trefethen and Bau (1997), Numerical Linear Algebra](https://doi.org/10.1137/1.9780898719574): least squares as an orthogonal projection, the normal equations, and why QR is preferred to forming $X^\top X$.

</details>

---

*Compiled from `notebooks/methods/m07_averaging_and_monte_carlo.py` — run locally with `cd notebooks && uv run marimo edit methods/m07_averaging_and_monte_carlo.py` for live Python scratch cells.*

**Back to the book:** [Averaging](../index.md) · [An average, and its error bar](../error-bars/index.md)
