import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import math

    import altair as alt
    import marimo as mo
    import numpy as np
    import polars as pl

    import learn

    return alt, learn, math, mo, np, pl


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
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
            """),
            learn.question(
                "In one dimension Monte Carlo's error falls far slower than a quadrature rule's. "
                "Why is it the method of choice for integrals in many dimensions, and how do you "
                "know how wrong its answer is?"
            ),
            learn.objectives(
                [
                    "derive the standard error of a sample mean and measure its order with a "
                    "convergence table",
                    "explain why a product quadrature rule's order collapses as the dimension "
                    "grows and Monte Carlo's does not",
                    "build a confidence interval from the sample variance, and say when its "
                    "coverage is not what it claims",
                    "use a seed to make one run repeatable, and read two seeds' disagreement",
                    "cut the variance with a control variate or antithetic pairs, and predict "
                    r"the factor $1/(1-\rho^2)$",
                    "read a least-squares line as a projection and a weighted average, and "
                    "relate the slope to $r$",
                    "run a sampled sensitivity study and split an output's spread among its "
                    "inputs",
                ],
                before="M01's convergence table; mean, variance and covariance; a 2 × 2 linear system.",
            ),
        ]
    )


@app.cell
def _(learn):
    dim_q = learn.Question(
        prompt=(
            "Try first: estimate $\\int_{[0,1]^8} \\prod_{j=1}^{8} \\tfrac{\\pi}{2}\\sin(\\pi x_j)\\,"
            "\\mathrm{d}x = 1$ with $65\\,536 = 4^8$ evaluations, either a product midpoint rule "
            "(4 points per axis) or plain Monte Carlo. Which is more accurate?"
        ),
        options={
            "the midpoint rule, by more than ten times": (
                "In one dimension it would be: its error is $O(m^{-2})$ against Monte Carlo's "
                "$O(N^{-1/2})$. But eight axes share the budget, so each gets only 4 points."
            ),
            "about the same, within a factor of two": (
                "That would hold near $d = 4$, where $N^{-2/d}$ and $N^{-1/2}$ are the same rate. "
                "At $d = 8$ the rule's order has halved again."
            ),
            "Monte Carlo, by more than ten times": (
                "The rule's error is $O(N^{-2/d}) = O(N^{-1/4})$ at $d = 8$; Monte Carlo's is "
                "$\\sigma_d/\\sqrt N$ whatever $d$. §2 measures the gap."
            ),
        },
        answer="Monte Carlo, by more than ten times",
        revisit="m07 §2",
    )
    dim_pred = learn.predict(dim_q)
    dim_pred
    return dim_pred, dim_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("m07"))
    mo.vstack(
        [
            mo.md(
                "## Warm-up: remember\n\nClosed book, from earlier notebooks. Answer before "
                "you read on."
            ),
            warm,
        ]
    )
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("m07"), warm.value)


@app.cell
def _(learn, mo):
    pi_rows = mo.ui.slider(3, 6, value=6, step=1, label="rows of the table (N = 100, 400, 1600, …)")
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Monte Carlo integration and its rate
            """),
            learn.setting(
                r"Given the probability space $(\Omega, \mathcal{F}, P)$ with $\Omega = [0,1]^2$ and "
                r"$P$ uniform, an integrand $g : \Omega \to \mathbb{R}$ and i.i.d. samples "
                r"$X_1, \dots, X_N \sim P$, find $I = \mathbb{E}[g(X)]$ by the sample mean "
                r"$\hat I_N$, and find the order $\alpha$ such that the RMS error "
                r"$e_N \approx C N^{-\alpha}$ as $N \to \infty$.",
                (r"(\Omega, \mathcal{F}, P)", r"\Omega = [0,1]^2", "the probability space: $P$ is area on the unit square"),
                (r"p", r"\Omega \to [0, \infty)", "the density of $P$; here $p = 1$ on $\\Omega$"),
                (r"D", r"\{(x, y) \in \Omega : x^2 + y^2 \le 1\}", "the quarter disc, of area $\\pi/4$"),
                (r"g", r"\Omega \to \{0, 4\}", "the integrand $4 \\cdot \\mathbf{1}_D$"),
                (r"I", r"\mathbb{R}", "the target $\\int g\\,p = \\mathbb{E}[g(X)]$, here $\\pi$"),
                (r"X_i", r"\text{i.i.d. on } (\Omega, \mathcal{F}, P)", "the sample points, $i = 1, \\dots, N$"),
                (r"N", r"\mathbb{N}", "the sample size, $100 \\cdot 4^k$ in row $k$ of the table"),
                (r"\hat I_N", r"\Omega^N \to \mathbb{R}", "the estimator $\\frac1N \\sum_{i=1}^N g(X_i)$, a random variable"),
                (r"\sigma^2", r"[0, \infty)", "$\\operatorname{Var} g(X)$, the variance of one sample"),
                (r"e_N", r"[0, \infty)", "the RMS error $\\sqrt{\\mathbb{E}(\\hat I_N - I)^2}$, measured over 64 independent runs"),
                (r"\alpha", r"\mathbb{R}", "the observed order $\\log_4(e_N / e_{4N})$, the table's last column"),
                (r"s,\ \hat p,\ n", r"\{0, \dots, 2^{32} - 1\},\ [0, 1],\ \mathbb{N}", "in the kernel: the generator's state, the fraction of points in $D$, and the point count"),
                connects=r"The uniform density $p = 1$ on $\Omega = [0,1]^2$ turns the area integral of $g = 4 \cdot \mathbf{1}_D$ into the expectation $I = \mathbb{E}[g(X)]$, with single-sample variance $\sigma^2$. Drawing $N = 100 \cdot 4^k$ i.i.d. points $X_1, \dots, X_N$ produces the random estimator $\hat I_N$; repeating 64 independent runs yields the RMS error $e_N$, and successive ratios $\log_4(e_N / e_{4N})$ measure the empirical order $\alpha$. In the Rust kernel, an LCG updates state $s$ to count hits $\hat p$ out of $n$ points.",
                notes={
                    r"$(\Omega, \mathcal{F}, P)$ and $p$": (
                        r"$(\Omega, \mathcal{F}, P)$ is the probability space: sample space $\Omega = [0,1]^2$, "
                        r"event $\sigma$-algebra $\mathcal{F}$ and probability measure $P$. Because $P$ is "
                        r"uniform on the unit square of area $1$, its density is $p = 1$ on $\Omega$, so "
                        r"$\mathbb{E}[g(X)]$ equals the ordinary area integral $\int_\Omega g(x, y)\,\mathrm{d}x\,\mathrm{d}y$."
                    ),
                    r"$g = 4 \cdot \mathbf{1}_D$ and $\sigma^2$": (
                        r"The indicator $\mathbf{1}_D(x, y)$ equals $1$ inside the quarter disc $D$ and $0$ "
                        r"outside, so $g(X)$ takes only the values $0$ and $4$. Its variance "
                        r"$\sigma^2 = \operatorname{Var} g(X)$ is a fixed property of a single draw, "
                        r"independent of $N$."
                    ),
                    r"$\hat I_N$ versus $I$ and $e_N$": (
                        r"$I$ is a fixed real number (here $\pi$), whereas $\hat I_N : \Omega^N \to \mathbb{R}$ "
                        r"is a random variable whose single-run error fluctuates from seed to seed. The RMS "
                        r"error $e_N = \sqrt{\mathbb{E}(\hat I_N - I)^2}$ averages squared errors over 64 "
                        r"independent runs so the scaling with $N$ can be read cleanly."
                    ),
                    r"$\alpha$ and the kernel triple $(s, \hat p, n)$": (
                        r"Because each table row quadruples $N$, the observed order "
                        r"$\alpha = \log_4(e_N / e_{4N})$ uses base $4$ so that $e_N \propto N^{-\alpha}$ "
                        r"reads off $\alpha$ directly. In the Rust kernel, $s$ is an unsigned 32-bit LCG "
                        r"state (not a sample standard deviation), $\hat p \in [0, 1]$ is the hit fraction "
                        r"(so $4\hat p$ estimates $\pi$), and $n$ is the point count."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            pi_rows,
        ]
    )
    return (pi_rows,)


@app.cell
def _(math, np, pi_rows, pl):
    _rng = np.random.default_rng(7)
    pi_sigma = 4 * math.sqrt(math.pi / 4 * (1 - math.pi / 4))
    _rows = []
    for _k in range(pi_rows.value):
        _n = 100 * 4**_k
        _est = [4 * np.mean((_rng.random((_n, 2)) ** 2).sum(axis=1) <= 1) for _ in range(64)]
        _rms = float(np.sqrt(np.mean((np.array(_est) - math.pi) ** 2)))
        _rows.append({"N": _n, "RMS error": _rms, "σ/√N": pi_sigma / math.sqrt(_n)})
    pi_table = pl.DataFrame(_rows).with_columns(
        ((pl.col("RMS error").shift(1) / pl.col("RMS error")).log(4)).alias("observed order")
    ).with_columns(pl.exclude("N").round(4)).with_columns(pl.col("observed order").cast(pl.String).fill_null("—"))
    pi_slope = -np.polyfit(np.log(pi_table["N"].to_numpy()), np.log(pi_table["RMS error"].to_numpy()), 1)[0]
    return pi_sigma, pi_slope, pi_table


@app.cell
def _(alt, learn, pi_table):
    quad_q = learn.Question(
        prompt="Each row has four times the samples of the one before. The RMS error shrinks by about",
        options={
            "a factor of 4": (
                "That is order 1 in $N$, the rate of an average of deterministic terms. Sampling "
                "error adds in variance, so only $\\sqrt 4$ comes back."
            ),
            "a factor of 2": (
                "$\\sigma/\\sqrt{4N} = \\tfrac12\\,\\sigma/\\sqrt N$: order $\\tfrac12$. The order "
                "column scatters about 0.5 because each entry is itself an estimate."
            ),
            "a factor of 16": (
                "That is the order-2 rate of M01's central difference, measured in $h$. Monte "
                "Carlo has no step; its order is in $N$, and it is $\\tfrac12$."
            ),
        },
        answer="a factor of 2",
        revisit="m07 §1",
    )
    quad_pred = learn.predict(quad_q)
    _long = pi_table.select("N", "RMS error", "σ/√N").unpivot(
        index="N", variable_name="series", value_name="error"
    )
    pi_chart = learn.style(
        alt.Chart(_long)
        .mark_line(point=True)
        .encode(
            x=alt.X("N:Q", scale=alt.Scale(type="log"), title="samples N"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="error"),
            color="series:N",
        )
    )
    quad_pred
    return pi_chart, quad_pred, quad_q


@app.cell
def _(mo):
    mo.md(r"""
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
    """)


@app.cell
def _(learn, mo, pi_chart, pi_sigma, pi_slope, pi_table, quad_pred, quad_q):
    learn.reveal(
        quad_q,
        quad_pred.value,
        mo.vstack(
            [
                pi_chart,
                mo.ui.table(pi_table.to_dicts(), selection=None),
                mo.md(
                    f"Quadrupling $N$ halves the error. Here $\\sigma = {pi_sigma:.3f}$. The order column wanders because each RMS "
                    f"is itself a 64-run estimate; a least-squares slope of $\\log$ error on "
                    f"$\\log N$ over all rows gives **{pi_slope:.2f}**. §5 says what that fit is. "
                    "A random error needs a fit, or many repeats, before its order reads cleanly."
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            The site's browser kernel is this estimator in Rust. Its generator is a 32-bit
            linear congruential generator (LCG), $s \leftarrow 1664525\,s + 1013904223 \bmod 2^{32}$,
            keeping the top 24 bits; each step draws a batch of points and reports
            $4\hat p$ and $4\sqrt{\hat p(1-\hat p)/n}$, the binomial form of the estimated
            standard error.
            """),
            learn.source_file("solvers/ot-solve/src/kernels/montecarlo.rs", start=55, end=60),
            learn.source_file("solvers/ot-solve/src/kernels/montecarlo.rs", start=84, end=108),
            learn.breaks(learn.bank.breaks("m07", 1)),
        ]
    )


@app.cell
def _(learn, mo):
    dim = mo.ui.slider(1, 10, value=8, step=1, label="dimension d")
    mo.vstack(
        [
            mo.md(r"""
            ## 2. Dimension: Monte Carlo against a grid as the dimension grows
            """),
            learn.setting(
                r"Given a dimension $d$ and an integrand $f : [0,1]^d \to \mathbb{R}$, find "
                r"$I_d = \int_{[0,1]^d} f(x)\,\mathrm{d}x$ from $N$ evaluations of $f$, and compare "
                r"the error of the product midpoint rule $Q_m^d$ with that of the Monte Carlo mean "
                r"$\hat I_N$ at the same $N$.",
                (r"d", r"\{1, \dots, 10\}", "the dimension (the slider)"),
                (r"x = (x_1, \dots, x_d)", r"[0,1]^d", "a point of the unit cube"),
                (r"f", r"[0,1]^d \to [0, \infty)", "$f(x) = \\prod_{j=1}^{d} \\tfrac{\\pi}{2}\\sin(\\pi x_j)$"),
                (r"I_d", r"\mathbb{R}", "the target $\\int f$, equal to 1 for every $d$"),
                (r"N", r"\mathbb{N}", "evaluations of $f$: $N = m^d$ for the rule, any $N$ for Monte Carlo"),
                (r"m", r"\mathbb{N}", "midpoint-rule points per axis"),
                (r"Q_m^d", r"\mathbb{R}", "the product midpoint rule: the mean of $f$ over the $m^d$ cell centres"),
                (r"X_i", r"\text{i.i.d. uniform on } [0,1]^d", "the Monte Carlo points, $i = 1, \\dots, N$"),
                (r"\hat I_N", r"\mathbb{R}", "the Monte Carlo mean $\\frac1N \\sum_i f(X_i)$"),
                (r"\sigma_d^2", r"[0, \infty)", "$\\operatorname{Var} f(X)$ for $X$ uniform on $[0,1]^d$"),
                (r"E_{\text{rule}},\ E_{\text{MC}}", r"[0, \infty)", "the rule's error $\\lvert Q_m^d - I_d \\rvert$, and Monte Carlo's RMS error over 16 runs"),
                connects=r"Choosing the dimension $d$ fixes the unit cube $[0,1]^d$ and the product integrand $f$, whose exact integral is $I_d = 1$. On the grid side, placing $m$ midpoints along each axis requires $N = m^d$ evaluations and produces the deterministic rule $Q_m^d$ with error $E_{\text{rule}} = \lvert Q_m^d - I_d \rvert$. On the sampling side, $N$ i.i.d. uniform draws $X_i \in [0,1]^d$ form $\hat I_N$, whose per-sample variance is $\sigma_d^2$ and whose RMS error $E_{\text{MC}}$ is measured across 16 runs at the same evaluation budget $N$.",
                notes={
                    r"$f$ and $I_d$": (
                        r"$f(x) = \prod_{j=1}^{d} \tfrac{\pi}{2}\sin(\pi x_j)$ is separable across coordinates. "
                        r"Each one-dimensional factor integrates to $1$ on $[0,1]$, so $I_d = 1$ in every "
                        r"dimension and the product rule $Q_m^d$ equals the 1-D midpoint rule raised to the power $d$."
                    ),
                    r"$m$ versus $N$": (
                        r"$m$ is the number of grid cells per coordinate axis, whereas $N$ is the total count "
                        r"of function evaluations. For the product rule they are coupled by $N = m^d$, while "
                        r"Monte Carlo accepts any positive integer $N$."
                    ),
                    r"$\sigma_d^2$": (
                        r"$\sigma_d^2 = \operatorname{Var} f(X)$ is the variance of a single uniform draw on "
                        r"$[0,1]^d$. Unlike $I_d = 1$, it depends on $d$ because the product concentrates more "
                        r"strongly near the centre of the cube as $d$ grows."
                    ),
                    r"$E_{\text{rule}}$ versus $E_{\text{MC}}$": (
                        r"$E_{\text{rule}} = \lvert Q_m^d - I_d \rvert$ is deterministic and computed exactly "
                        r"for each $(m, d)$, whereas $E_{\text{MC}}$ is estimated as the root-mean-square "
                        r"error of $\hat I_N$ across 16 independent runs at each $N$."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            dim,
        ]
    )
    return (dim,)


@app.cell
def _(dim, math, np, pl):
    def midpoint_1d(m):
        _x = (np.arange(m) + 0.5) / m
        return float(np.mean(math.pi / 2 * np.sin(math.pi * _x)))

    def mc_rms(d, n, runs, rng):
        _est = [np.prod(math.pi / 2 * np.sin(math.pi * rng.random((n, d))), axis=1).mean() for _ in range(runs)]
        return float(np.sqrt(np.mean((np.array(_est) - 1) ** 2)))

    _rng = np.random.default_rng(11)
    _d = dim.value
    _rule = [
        {"N": float(m**_d), "error": abs(midpoint_1d(m) ** _d - 1), "series": "midpoint rule"}
        for m in range(2, 65)
        if m**_d <= 1e7
    ]
    _sig = math.sqrt((math.pi**2 / 8) ** _d - 1)
    _mc = [{"N": float(4**k), "error": mc_rms(_d, 4**k, 16, _rng), "series": "Monte Carlo (RMS of 16)"} for k in range(1, 9)]
    _line = [{"N": n, "error": _sig / math.sqrt(n), "series": "σ_d/√N"} for n in (4.0, 1e7)]
    dim_frame = pl.DataFrame(_rule + _mc + _line)
    dim_orders = {
        name: -np.polyfit(np.log([r["N"] for r in rows]), np.log([r["error"] for r in rows]), 1)[0]
        for name, rows in (("midpoint rule", _rule), ("Monte Carlo", _mc))
    }
    dim8_rule = abs(midpoint_1d(4) ** 8 - 1)
    dim8_mc = math.sqrt((math.pi**2 / 8) ** 8 - 1) / math.sqrt(4**8)
    return dim8_mc, dim8_rule, dim_frame, dim_orders


@app.cell
def _(alt, dim, dim8_mc, dim8_rule, dim_frame, dim_orders, dim_pred, dim_q, learn, mo):
    _chart = (
        alt.Chart(dim_frame)
        .mark_line(point=True)
        .encode(
            x=alt.X("N:Q", scale=alt.Scale(type="log"), title="function evaluations N"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|error|"),
            color="series:N",
        )
    )
    learn.reveal(
        dim_q,
        dim_pred.value,
        mo.vstack(
            [
                mo.md(
                    f"At $d = 8$ and $N = 65\\,536$: the midpoint rule's error is "
                    f"**{dim8_rule:.3f}**, Monte Carlo's standard error is **{dim8_mc:.4f}**, "
                    f"about **{dim8_rule / dim8_mc:.0f}** times smaller."
                ),
                learn.style(_chart),
                mo.md(
                    f"Fitted orders at $d = {dim.value}$: midpoint rule **{dim_orders['midpoint rule']:.2f}** "
                    f"(theory $2/d = {2 / dim.value:.2f}$), Monte Carlo "
                    f"**{dim_orders['Monte Carlo']:.2f}** (theory 0.5). The rate is "
                    "dimension-free; the constant is not. $\\sigma_d$ grows with $d$, which lifts "
                    "the Monte Carlo line without tilting it."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m07", 2))


@app.cell
def _(learn, mo):
    seed = mo.ui.number(start=1, stop=1_000_000, step=1, value=1, label="seed")
    mo.vstack(
        [
            mo.md(r"""
            ## 3. Error bars, coverage and seeds
            """),
            learn.setting(
                r"Given i.i.d. real samples $X_1, \dots, X_N$ with unknown mean $\mu$ and variance "
                r"$\sigma^2$, find an interval $C_N$, computed from the samples alone, that aims at "
                r"$P(\mu \in C_N) = 0.95$; then measure its actual coverage $P(\mu \in C_N)$ by "
                r"repetition. Separately, given a seed $\xi_0$, find the run it determines.",
                (r"X_1, \dots, X_N", r"\text{i.i.d. on } (\Omega, \mathcal{F}, P)", "the samples: standard normal, §1's $\\pi$ indicator, or exponential with mean 1"),
                (r"\mu,\ \sigma^2", r"\mathbb{R},\ (0, \infty)", "their true mean and variance, unknown to the estimator"),
                (r"\bar X", r"\mathbb{R}", "the sample mean $\\frac1N \\sum_i X_i$"),
                (r"s^2", r"[0, \infty)", "the sample variance, with divisor $N - 1$"),
                (r"z", r"(0, \infty)", "the normal quantile; $z = 1.96$ for a nominal 95%"),
                (r"C_N", r"\text{closed intervals in } \mathbb{R}", "$\\bar X \\pm z\\,s/\\sqrt N$, random through the samples"),
                (r"\mathrm{SE}", r"[0, \infty)", "the estimated standard error $s/\\sqrt N$; the seed table uses the binomial form $4\\sqrt{\\hat p(1-\\hat p)/N}$, with $\\hat p$ the fraction of points in the quarter disc"),
                (r"P(\mu \in C_N)", r"[0, 1]", "the coverage, estimated as the fraction of 4000 repeats whose interval contains $\\mu$"),
                (r"\xi_k", r"\{0, \dots, 2^{32} - 1\}", "the generator's state; $\\xi_0$ is the seed and $\\xi_{k+1} = (1664525\\,\\xi_k + 1013904223) \\bmod 2^{32}$"),
                connects=r"From $N$ i.i.d. samples $X_1, \dots, X_N$ with unknown mean $\mu$ and variance $\sigma^2$, the sample mean $\bar X$ and sample variance $s^2$ yield the estimated standard error $\mathrm{SE} = s/\sqrt N$. Combining $\bar X$, $\mathrm{SE}$ and the normal quantile $z = 1.96$ builds the random interval $C_N$, whose empirical coverage $P(\mu \in C_N)$ is measured over 4000 repeats. Separately, choosing an initial seed $\xi_0$ drives the recurrence $\xi_{k+1}$ to generate a reproducible stream of draws and a repeatable estimate with its binomial $\mathrm{SE}$.",
                notes={
                    r"$s^2$ versus $\sigma^2$": (
                        r"$\sigma^2$ is the fixed, unknown population variance of the distribution, whereas "
                        r"$s^2 = \tfrac{1}{N-1}\sum_{i=1}^N (X_i - \bar X)^2$ is a random estimate computed "
                        r"from the $N$ draws. The divisor $N - 1$ accounts for measuring deviations from "
                        r"$\bar X$ rather than from the unknown $\mu$."
                    ),
                    r"$C_N$ and $P(\mu \in C_N)$": (
                        r"The true mean $\mu$ is fixed; the interval $C_N = [\bar X - z\,\mathrm{SE},\, "
                        r"\bar X + z\,\mathrm{SE}]$ is the random object that shifts and changes width on "
                        r"every sample. Coverage $P(\mu \in C_N)$ is a frequency property of the procedure "
                        r"across independent repeats, estimated here from 4000 trials."
                    ),
                    r"$\mathrm{SE}$: general versus binomial form": (
                        r"For general real samples $\mathrm{SE} = s/\sqrt N$. In the seed table for the "
                        r"quarter-disc $\pi$ estimator, each draw is a Bernoulli hit scaled by $4$ with "
                        r"sample fraction $\hat p$, so the kernel computes "
                        r"$\mathrm{SE} = 4\sqrt{\hat p(1 - \hat p)/N}$."
                    ),
                    r"$\xi_k$ and the seed $\xi_0$": (
                        r"This section denotes the LCG state by $\xi_k$ rather than §1's $s$ so it does not "
                        r"collide with the sample standard deviation $s$. Fixing the integer seed $\xi_0$ "
                        r"fixes the entire sequence $\xi_1, \xi_2, \dots$ deterministically."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            seed,
        ]
    )
    return (seed,)


@app.cell
def _(math, mo, seed):
    def kernel_pi(start, n):
        _s, _inside = int(start), 0
        for _ in range(n):
            _s = (_s * 1664525 + 1013904223) & 0xFFFFFFFF
            _x = (_s >> 8) / 16777216
            _s = (_s * 1664525 + 1013904223) & 0xFFFFFFFF
            _y = (_s >> 8) / 16777216
            _inside += _x * _x + _y * _y <= 1.0
        _p = _inside / n
        return 4 * _p, 4 * math.sqrt(_p * (1 - _p) / n)

    _est, _se = kernel_pi(seed.value, 8000)
    _again, _ = kernel_pi(seed.value, 8000)
    mo.md(
        rf"""
        | seed | estimate | standard error | error / SE | rerun identical |
        |---|---|---|---|---|
        | {seed.value} | {_est:.4f} | {_se:.4f} | {(_est - math.pi) / _se:+.2f} | `{_est == _again}` |

        At seed 1 a compiled copy of the kernel's `next` and loop gives the same 3.1605 and
        0.0182, so the transcription is exact. Report the seed with the result, and the bar
        with both.
        """
    )


@app.cell
def _(learn):
    cover_q = learn.Question(
        prompt=(
            "Draw $N = 5$ values from the exponential distribution (mean 1, strongly skewed) and "
            "form $\\bar X \\pm 1.96\\,s/\\sqrt 5$. Over 4000 repeats, the interval contains 1 about"
        ),
        options={
            "95% of the time": (
                "That is the nominal level, which assumes $\\bar X$ is normal and $s = \\sigma$. "
                "Neither holds at $N = 5$ for a skewed distribution."
            ),
            "80% of the time": (
                "Five draws give a noisy $s$ that is often too small, and the skew leaves "
                "$\\bar X$ far from normal. The bar is too short about one time in five."
            ),
            "50% of the time": (
                "Too pessimistic: the interval is short, but not that short. The undercoverage "
                "at $N = 5$ is a few times the nominal 5%, not ten times."
            ),
        },
        answer="80% of the time",
        revisit="m07 §3",
    )
    cover_pred = learn.predict(cover_q)
    cover_pred
    return cover_pred, cover_q


@app.cell
def _(math, np, pl):
    def coverage(draws, mean):
        _m, _s = draws.mean(axis=1), draws.std(axis=1, ddof=1)
        return float(np.mean(np.abs(_m - mean) <= 1.96 * _s / math.sqrt(draws.shape[1])))

    _rng = np.random.default_rng(3)
    _rows = []
    for _n in (5, 10, 30, 100, 1000):
        _rows.append(
            {
                "N": _n,
                "normal": coverage(_rng.standard_normal((4000, _n)), 0.0),
                "π indicator": coverage(4.0 * ((_rng.random((4000, _n, 2)) ** 2).sum(axis=2) <= 1), math.pi),
                "exponential": coverage(_rng.exponential(1.0, (4000, _n)), 1.0),
            }
        )
    cover_table = pl.DataFrame(_rows).with_columns(pl.exclude("N").round(3))
    return (cover_table,)


@app.cell
def _(cover_pred, cover_q, cover_table, learn, math, mo):
    learn.reveal(
        cover_q,
        cover_pred.value,
        mo.vstack(
            [
                mo.ui.table(cover_table.to_dicts(), selection=None),
                mo.md(
                    f"Fraction of 4000 nominal-95% intervals that contain the true mean. At "
                    f"$N = 5$ the exponential covers **{cover_table['exponential'][0]:.1%}** and "
                    f"even the normal only **{cover_table['normal'][0]:.1%}** (for a normal, the "
                    f"shortfall is exactly what Student's $t$ corrects). The π indicator covers "
                    f"**{cover_table['π indicator'][0]:.1%}**: with probability "
                    f"$(\\pi/4)^5 = {(math.pi / 4) ** 5:.3f}$ all five points land inside, $s = 0$, and "
                    "the bar has zero width. By $N = 1000$ all three are within sampling noise of 95%."
                ),
            ]
        ),
    )


@app.cell
def _(cover_table, learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Quoting $\\bar X \\pm 1.96\\,s/\\sqrt N$ as a 95% interval from a handful of runs.",
                f"The 95% is asymptotic. With five runs of a skewed output the table measures "
                f"{cover_table['exponential'][0]:.0%} coverage, so roughly one bar in five misses. "
                "Each run of an expensive model is a sample, and five samples is a small $N$.",
                "rerun a case with a known answer many times and count how often the bar "
                "contains it; with few runs, widen to Student's $t$ or report the runs themselves.",
            ),
            learn.breaks(learn.bank.breaks("m07", 3)),
        ]
    )


@app.cell
def _(learn, mo):
    cv_c = mo.ui.slider(0.0, 3.0, value=0.0, step=0.05, label="control coefficient c")
    mo.vstack(
        [
            mo.md(r"""
            ## 4. Variance reduction
            """),
            learn.setting(
                r"Given $U$ uniform on $[0,1]$ and $f(u) = e^u$, find an unbiased estimator of "
                r"$I = \mathbb{E}[f(U)]$ with less variance per evaluation of $f$ than plain "
                r"sampling: find $c^* \in \mathbb{R}$ minimising $\operatorname{Var} Y_c$, and "
                r"compare $Y_{c^*}$ and the antithetic pair $Y_A$ with $f(U)$.",
                (r"U", r"\text{uniform on } [0,1]", "one sample, with known mean $\\mathbb{E}\\,U = \\tfrac12$"),
                (r"f", r"[0,1] \to \mathbb{R}", "the integrand $f(u) = e^u$"),
                (r"I", r"\mathbb{R}", "the target $\\int_0^1 e^x\\,\\mathrm{d}x = e - 1$"),
                (r"\sigma_f^2", r"(0, \infty)", "$\\operatorname{Var} f(U)$, the plain estimator's variance per sample"),
                (r"c", r"\mathbb{R}", "the control coefficient (the slider)"),
                (r"Y_c", r"\mathbb{R}", "the control-variate sample $e^U - c\\,(U - \\tfrac12)$"),
                (r"c^*", r"\mathbb{R}", "the minimiser of $c \\mapsto \\operatorname{Var} Y_c$"),
                (r"\rho", r"[-1, 1]", "the correlation $\\operatorname{Corr}(e^U, U)$"),
                (r"Y_A", r"\mathbb{R}", "the antithetic pair $\\tfrac12(e^U + e^{1-U})$, which costs two evaluations"),
                connects=r"A uniform draw $U$ on $[0,1]$ feeds both the integrand $f(U) = e^U$ (with target mean $I$ and baseline variance $\sigma_f^2$) and the zero-mean control term $c\,(U - \tfrac12)$ to form the unbiased estimator $Y_c$. Varying $c$ traces $\operatorname{Var} Y_c$ down to its minimum at $c^*$, governed by the correlation $\rho = \operatorname{Corr}(e^U, U)$, while pairing $U$ with $1 - U$ defines the antithetic average $Y_A$ at twice the evaluation cost per sample.",
                notes={
                    r"$Y_c$ and $c$ versus $c^*$": (
                        r"Because $\mathbb{E}[U - \tfrac12] = 0$, $Y_c = e^U - c\,(U - \tfrac12)$ is unbiased "
                        r"for every $c \in \mathbb{R}$, not only at the optimum. The slider sweeps $c$, while "
                        r"$c^*$ marks the unique minimiser of $c \mapsto \operatorname{Var} Y_c$."
                    ),
                    r"$\rho$ and $\sigma_f^2$": (
                        r"$\sigma_f^2 = \operatorname{Var} f(U)$ is the plain estimator's variance per draw, "
                        r"and $\rho = \operatorname{Corr}(e^U, U) \in [-1, 1]$ is the dimensionless linear "
                        r"correlation between the integrand and the control variate. Both are fixed properties "
                        r"of $(e^U, U)$ on $[0, 1]$."
                    ),
                    r"$Y_A$ and cost per evaluation": (
                        r"One antithetic sample $Y_A = \tfrac12(e^U + e^{1-U})$ requires two evaluations of "
                        r"$f$ rather than one. Comparing $Y_A$ fairly against plain sampling or $Y_c$ accounts "
                        r"for that factor of two in evaluation budget, not just variance per sample."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            learn.figure("nb-m07-mc", height="520px"),
            cv_c,
        ]
    )
    return (cv_c,)


@app.cell
def _(math, np):
    _e = math.e
    vr_var_f = (_e**2 - 1) / 2 - (_e - 1) ** 2
    _cov_fu = 1 - (_e - 1) / 2
    vr_c_star = _cov_fu / (1 / 12)
    vr_var_cv = vr_var_f - _cov_fu**2 * 12
    vr_var_anti = (vr_var_f + (_e - (_e - 1) ** 2)) / 2
    vr_rho = _cov_fu / math.sqrt(vr_var_f / 12)
    _u = np.random.default_rng(5).random(20_000)
    vr_f = np.exp(_u)
    vr_u = _u
    vr_anti_sample = float(np.var((np.exp(_u) + np.exp(1 - _u)) / 2, ddof=1))
    return vr_anti_sample, vr_c_star, vr_f, vr_rho, vr_u, vr_var_anti, vr_var_cv, vr_var_f


@app.cell
def _(learn):
    cv_q = learn.Question(
        prompt=(
            "At the best $c$, the control variate $U$ cuts the variance of the $e^U$ estimator by "
            "a factor of about"
        ),
        options={
            "60": (
                "$\\rho(e^U, U) \\approx 0.992$, so $1/(1-\\rho^2) \\approx 61$: the same accuracy "
                "for one sixtieth of the samples."
            ),
            "2": (
                "That is what a modest correlation buys ($\\rho \\approx 0.7$). Over $[0,1]$ the "
                "exponential is very nearly a straight line in $U$."
            ),
            "1000": (
                "That would need $\\rho \\approx 0.9995$. The curvature of $e^x$ is what the "
                "linear control cannot remove, and it leaves $\\sigma_f^2(1-\\rho^2)$."
            ),
        },
        answer="60",
        revisit="m07 §4",
    )
    cv_pred = learn.predict(cv_q)
    cv_pred
    return cv_pred, cv_q


@app.cell
def _(
    alt,
    cv_c,
    cv_pred,
    cv_q,
    learn,
    mo,
    np,
    pl,
    vr_anti_sample,
    vr_c_star,
    vr_f,
    vr_rho,
    vr_u,
    vr_var_anti,
    vr_var_cv,
    vr_var_f,
):
    _cs = np.linspace(0, 3, 61)
    _curve = pl.DataFrame(
        {"c": _cs, "variance": [float(np.var(vr_f - c * (vr_u - 0.5), ddof=1)) for c in _cs]}
    )
    _here = pl.DataFrame({"c": [cv_c.value], "variance": [float(np.var(vr_f - cv_c.value * (vr_u - 0.5), ddof=1))]})
    _chart = alt.Chart(_curve).mark_line().encode(
        x=alt.X("c:Q", title="coefficient c"),
        y=alt.Y("variance:Q", scale=alt.Scale(type="log"), title="Var of one sample"),
    ) + alt.Chart(_here).mark_point(size=120, filled=True, color="#f47230").encode(x="c:Q", y="variance:Q")
    learn.reveal(
        cv_q,
        cv_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md(
                    rf"""
                    | estimator | variance per sample | per evaluation, against plain |
                    |---|---|---|
                    | plain $e^U$ | {vr_var_f:.4f} | 1 |
                    | control, $c = {cv_c.value:.2f}$ (sampled) | {float(np.var(vr_f - cv_c.value * (vr_u - 0.5), ddof=1)):.5f} | {vr_var_f / float(np.var(vr_f - cv_c.value * (vr_u - 0.5), ddof=1)):.1f} |
                    | control, $c^* = {vr_c_star:.3f}$ (exact) | {vr_var_cv:.5f} | **{vr_var_f / vr_var_cv:.1f}** |
                    | antithetic pair (exact; sampled {vr_anti_sample:.5f}) | {vr_var_anti:.5f} | **{vr_var_f / (2 * vr_var_anti):.1f}** |

                    $\rho = {vr_rho:.4f}$, and $1/(1-\rho^2) = {1 / (1 - vr_rho**2):.1f}$. The
                    antithetic factor is per evaluation: a pair costs two. Note what $c^*$ is:
                    $\operatorname{{Cov}}/\operatorname{{Var}}$, the least-squares slope of $e^U$ on
                    $U$. The control variate subtracts a fitted line, and the residual is what is
                    left to average. §5 is that fit.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m07", 4))


@app.cell
def _(learn, mo):
    last_y = mo.ui.slider(3.0, 8.0, value=3.0, step=0.1, label="y of the last point (book: 5.1)")
    mo.vstack(
        [
            mo.md(r"""
            ## 5. Regression as averaging
            """),
            learn.setting(
                r"Given data $(x_i, y_i) \in \mathbb{R}^2$, $i = 1, \dots, n$, find "
                r"$\hat\beta = (a, b) \in \mathbb{R}^2$ minimising "
                r"$S(a, b) = \sum_i (y_i - a - b x_i)^2 = \lVert y - X\beta \rVert^2$. Then find the "
                r"reverse fit $(a', b')$ minimising $\sum_i (x_i - a' - b' y_i)^2$, and compare the "
                r"two lines in the same axes.",
                (r"n", r"\mathbb{N}", "the number of points, here 5"),
                (r"x,\ y", r"\mathbb{R}^n", "the data: $x = (0, 1, 2, 3, 4)$, $y = (1.1, 1.9, 3.2, 3.8, y_5)$, with $y_5$ on the slider"),
                (r"X", r"\mathbb{R}^{n \times 2}", "the design matrix $[\\mathbf{1}\\;\\, x]$"),
                (r"\beta = (a, b)", r"\mathbb{R}^2", "intercept and slope, the unknowns; $\\hat\\beta$ is the minimiser"),
                (r"S", r"\mathbb{R}^2 \to [0, \infty)", "the sum of squared vertical residuals"),
                (r"e", r"\mathbb{R}^n", "the residual $y - X\\hat\\beta$"),
                (r"\bar x,\ \bar y", r"\mathbb{R}", "the means of $x$ and $y$"),
                (r"S_{xx},\ S_{yy},\ S_{xy}", r"\mathbb{R}", "$\\sum_i (x_i - \\bar x)^2$, $\\sum_i (y_i - \\bar y)^2$ and $\\sum_i (x_i - \\bar x)(y_i - \\bar y)$"),
                (r"m_i", r"\mathbb{R}", "the slope from $(\\bar x, \\bar y)$ to point $i$, for $x_i \\ne \\bar x$"),
                (r"r", r"[-1, 1]", "the correlation coefficient $S_{xy}/\\sqrt{S_{xx} S_{yy}}$"),
                (r"s_x,\ s_y", r"[0, \infty)", "the standard deviations of $x$ and $y$"),
                (r"s,\ \mathrm{SE}(b)", r"[0, \infty)", "the residual standard deviation, $s^2 = \\sum_i e_i^2/(n - 2)$, and the slope's standard error"),
                (r"(a', b')", r"\mathbb{R}^2", "the reverse fit $x \\approx a' + b' y$"),
                connects=r"The $n$ data pairs $(x_i, y_i)$ assemble into the design matrix $X = [\mathbf{1}\;\,x]$ and response vector $y$; minimising $S(a, b) = \lVert y - X\beta \rVert^2$ selects $\hat\beta = (a, b)$ and yields the residual vector $e = y - X\hat\beta$. The means $(\bar x, \bar y)$ and centred sums $S_{xx}, S_{yy}, S_{xy}$ express the fit through the pairwise slopes $m_i$, the correlation $r$ and the spreads $s_x, s_y$, while $e$ gives the residual standard deviation $s$ and slope uncertainty $\mathrm{SE}(b)$. Swapping the roles of $x$ and $y$ defines the reverse fit $(a', b')$ from horizontal residuals so both lines can be plotted together.",
                notes={
                    r"$X$, $\beta$ and $\hat\beta$": (
                        r"The design matrix $X = [\mathbf{1}\;\,x] \in \mathbb{R}^{n \times 2}$ places a "
                        r"column of ones beside $x$, so $X\beta$ has entries $a + b x_i$. Here $\beta = (a, b)$ "
                        r"is any candidate parameter pair and $\hat\beta$ is the minimiser of $S$."
                    ),
                    r"$S_{xx}, S_{yy}, S_{xy}$ versus $s_x, s_y$ and $r$": (
                        r"$S_{xx}, S_{yy}, S_{xy}$ are unscaled centred sums of squares and cross-products, "
                        r"whereas $s_x$ and $s_y$ divide by $n - 1$ before taking the square root. The "
                        r"correlation $r = S_{xy}/\sqrt{S_{xx} S_{yy}}$ is dimensionless because any common "
                        r"divisor cancels between numerator and denominator."
                    ),
                    r"$m_i$ and the point $x_i = \bar x$": (
                        r"Each $m_i = (y_i - \bar y)/(x_i - \bar x)$ is the slope from the mean point "
                        r"$(\bar x, \bar y)$ to $(x_i, y_i)$. It is undefined when $x_i = \bar x$ (here "
                        r"$x_3 = 2$), which carries zero weight $(x_i - \bar x)^2 = 0$ in the weighted "
                        r"average for $b$."
                    ),
                    r"$s$ versus $s_y$ and $\mathrm{SE}(b)$, and $(a', b')$": (
                        r"$s = \sqrt{\sum_i e_i^2/(n - 2)}$ is the residual standard deviation (with $n - 2$ "
                        r"degrees of freedom for two fitted parameters), not the spread $s_y$ of $y$ itself; "
                        r"it sets the slope standard error $\mathrm{SE}(b)$. The primed pair $(a', b')$ "
                        r"minimises squared horizontal residuals $x_i - a' - b' y_i$ instead of vertical ones."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            last_y,
        ]
    )
    return (last_y,)


@app.cell
def _(last_y, np):
    reg_x = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
    reg_y = np.array([1.1, 1.9, 3.2, 3.8, last_y.value])
    _X = np.column_stack([np.ones_like(reg_x), reg_x])
    reg_a, reg_b = np.linalg.solve(_X.T @ _X, _X.T @ reg_y)
    _res = reg_y - _X @ np.array([reg_a, reg_b])
    _dx, _dy = reg_x - reg_x.mean(), reg_y - reg_y.mean()
    _sxx, _syy, _sxy = (_dx**2).sum(), (_dy**2).sum(), (_dx * _dy).sum()
    reg_r = _sxy / np.sqrt(_sxx * _syy)
    reg_b_swap = _sxy / _syy
    reg_se = np.sqrt((_res**2).sum() / (len(reg_x) - 2) / _sxx)
    reg_orth = float(np.abs(_X.T @ _res).max())
    _keep = _dx != 0
    reg_weighted = float(((_dx[_keep] ** 2) * (_dy[_keep] / _dx[_keep])).sum() / (_dx[_keep] ** 2).sum())
    return reg_a, reg_b, reg_b_swap, reg_orth, reg_r, reg_se, reg_weighted, reg_x, reg_y


@app.cell
def _(learn):
    swap_q = learn.Question(
        prompt=(
            "Now regress $x$ on $y$ instead, minimising horizontal distances, and draw that line "
            "in the same axes. Compared with the $y$-on-$x$ line it is"
        ),
        options={
            "the same line, since the data are the same": (
                "Each fit minimises a different distance. The two lines agree only when every "
                "point lies on one line, $|r| = 1$."
            ),
            "steeper, and the two cross at the mean point": (
                "Both pass through $(\\bar x, \\bar y)$. In the $x$–$y$ axes the swapped line has "
                "slope $1/b' = S_{yy}/S_{xy} = b/r^2$, which is steeper when $|r| < 1$."
            ),
            "shallower, and parallel to it": (
                "Both lines pass through the mean point, so they cannot be parallel unless they "
                "coincide; and dividing by $r^2 < 1$ makes the swapped one steeper."
            ),
        },
        answer="steeper, and the two cross at the mean point",
        revisit="m07 §5",
    )
    swap_pred = learn.predict(swap_q)
    swap_pred
    return swap_pred, swap_q


@app.cell
def _(
    alt,
    learn,
    mo,
    np,
    pl,
    reg_a,
    reg_b,
    reg_b_swap,
    reg_orth,
    reg_r,
    reg_se,
    reg_weighted,
    reg_x,
    reg_y,
    swap_pred,
    swap_q,
):
    _xs = np.linspace(-0.5, 4.5, 2)
    _mx, _my = reg_x.mean(), reg_y.mean()
    _lines = pl.DataFrame(
        {
            "x": np.concatenate([_xs, _xs]),
            "y": np.concatenate([reg_a + reg_b * _xs, _my + (_xs - _mx) / reg_b_swap]),
            "fit": ["y on x"] * 2 + ["x on y"] * 2,
        }
    )
    _points = pl.DataFrame({"x": reg_x, "y": reg_y})
    _chart = alt.Chart(_lines).mark_line().encode(x="x:Q", y="y:Q", color="fit:N") + alt.Chart(
        _points
    ).mark_point(filled=True, size=70, color="#4a4a4a").encode(x="x:Q", y="y:Q")
    learn.reveal(
        swap_q,
        swap_pred.value,
        mo.vstack(
            [
                learn.style(_chart, height=300),
                mo.md(
                    rf"""
                    | quantity | value |
                    |---|---|
                    | slope $b$, intercept $a$ | {reg_b:.4f}, {reg_a:.4f} |
                    | weighted average of slopes to the mean point | {reg_weighted:.4f} |
                    | $r$, and $r^2$ | {reg_r:.4f}, {reg_r**2:.4f} |
                    | $b \cdot b'$ (slopes of $y$ on $x$ and $x$ on $y$) | {reg_b * reg_b_swap:.4f} |
                    | $\mathrm{{SE}}(b)$, and $b/\mathrm{{SE}}$ | {reg_se:.4f}, {reg_b / reg_se:.1f} |
                    | $\max \lvert X^\top e \rvert$ | {reg_orth:.1e} |

                    At $y_5 = 3$ the scissors about the mean point is open. Slide to the book's
                    $y_5 = 5.1$ and $r$ is so close to 1 that the lines almost coincide; the table
                    then shows the page's numbers: $b = 0.99$,
                    $\mathrm{{SE}} = 0.0597$, $t = 16.6$. $X^\top e$ is zero to round-off for any data:
                    it checks the arithmetic, never the model. This is the bridge to M03: the
                    normal equations are a linear system, and forming $X^\top X$ squares the
                    condition number, which is why large fits use QR on $X$ instead.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m07", 5))


@app.cell
def _(learn, mo):
    sigma_lower = mo.ui.slider(0.0, 5.0, value=2.0, step=0.5, label="σ of the lower inner pivot height (mm)")
    sigma_upper = mo.ui.slider(0.0, 5.0, value=2.0, step=0.5, label="σ of the upper inner pivot height (mm)")
    mo.vstack(
        [
            mo.md(r"""
            ## 6. A sensitivity study: an uncertain pivot
            """),
            learn.setting(
                r"Given independent errors $\delta_A \sim N(0, \sigma_A^2)$ and "
                r"$\delta_B \sim N(0, \sigma_B^2)$ in the two inner pivot heights, and the map $y$ "
                r"from those heights to the camber change over $\pm 40$ mm of travel, find the "
                r"distribution of $y(z_A^0 + \delta_A,\ z_B^0 + \delta_B)$ (its mean, standard "
                r"deviation and 95% range) and the share of $\operatorname{Var} y$ owed to each input.",
                (r"i", r"\{A, B\}", "the input index: $A$ the lower arm's inner pivot, $B$ the upper arm's"),
                (r"z_i", r"\mathbb{R}", "the pivot heights (m); nominal $z_A^0 = 0.155$, $z_B^0 = 0.475$"),
                (r"\delta_i", r"\text{independent},\ N(0, \sigma_i^2)", "the errors in the two heights (mm)"),
                (r"\sigma_i", r"[0, 5]", "their scatter (mm), the two sliders"),
                (r"s", r"[-40, 40]", "wheel travel (mm)"),
                (r"\theta", r"[-0.5, 0.5]", "the lower arm's angle (rad), found by bisection so that the travel is $s$"),
                (r"\gamma", r"[-40, 40] \to \mathbb{R}", "camber (deg) as a function of travel, for one geometry"),
                (r"y", r"\mathbb{R}^2 \to \mathbb{R}", "the camber change $\\gamma(40) - \\gamma(-40)$ (deg) as a function of $(z_A, z_B)$; $y_0$ at the nominal heights"),
                (r"k_i", r"\mathbb{R}", "the sensitivity $\\partial y/\\partial z_i$ at the nominal heights (deg/mm)"),
                (r"N", r"\mathbb{N}", "the number of sampled geometries, 2000"),
                (r"r_i^2", r"[0, 1]", "the squared sample correlation of $y$ with input $i$: its estimated share of $\\operatorname{Var} y$"),
                connects=r"Independent normal errors $\delta_A, \delta_B$ (with slider spreads $\sigma_A, \sigma_B$ in mm) perturb the nominal inner pivot heights $z_A^0, z_B^0$ (converted from mm to m). For each of $N = 2000$ sampled geometries, bisection solves for the lower-arm angle $\theta$ that achieves wheel travel $s = \pm 40$ mm, evaluates camber $\gamma(s)$ (deg) and forms the camber change $y = \gamma(40) - \gamma(-40)$. Regressing the sampled outputs $y$ on each input estimates its local sensitivity $k_i = \partial y / \partial z_i$ (deg/mm) and variance share $r_i^2$.",
                notes={
                    r"$z_i$ (m) versus $\delta_i$ and $\sigma_i$ (mm)": (
                        r"Nominal pivot heights $z_A^0 = 0.155$ and $z_B^0 = 0.475$ are in metres for the "
                        r"front-view geometry, while the perturbations $\delta_i \sim N(0, \sigma_i^2)$ and "
                        r"slider spreads $\sigma_i$ are in millimetres. The solver divides $\delta_i$ by "
                        r"$1000$ before adding it to $z_i^0$, and reports sensitivities $k_i$ in deg/mm."
                    ),
                    r"$s$, $\theta$ and $\gamma(s)$": (
                        r"Wheel travel $s \in [-40, 40]$ mm is the target vertical displacement of the wheel "
                        r"centre, not the direct linkage input. For each geometry, bisection finds the "
                        r"lower-arm angle $\theta \in [-0.5, 0.5]$ rad that matches $s = \pm 40$ mm, and "
                        r"$\gamma(s)$ reads the upright camber in degrees."
                    ),
                    r"$y$ versus $y_0$ and $k_i$": (
                        r"$y(z_A, z_B) = \gamma(40) - \gamma(-40)$ is the total camber change (deg) across "
                        r"the $\pm 40$ mm stroke, with $y_0$ its value at the nominal heights. Each "
                        r"$k_i = \partial y/\partial z_i$ (deg/mm) is the local linear sensitivity at the "
                        r"nominal point, estimated either by finite differences or by regression slope."
                    ),
                    r"$r_i^2$ as a variance share": (
                        r"Because $\delta_A$ and $\delta_B$ are independent, the squared sample correlation "
                        r"$r_i^2$ between $y$ and input $i$ estimates the fraction of $\operatorname{Var} y$ "
                        r"explained linearly by input $i$ alone. For a purely linear response with "
                        r"independent inputs, $r_A^2 + r_B^2$ approaches $1$; any shortfall reflects "
                        r"nonlinearity or sampling noise."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            sigma_lower,
            sigma_upper,
        ]
    )
    return sigma_lower, sigma_upper


@app.cell
def _(math, np):
    _c0, _d0, _w0 = (0.72, 0.15), (0.68, 0.52), (0.76, 0.32)
    _len = math.hypot(_d0[0] - _c0[0], _d0[1] - _c0[1])
    _u0 = ((_d0[0] - _c0[0]) / _len, (_d0[1] - _c0[1]) / _len)
    _lw = (
        (_w0[0] - _c0[0]) * _u0[0] + (_w0[1] - _c0[1]) * _u0[1],
        -(_w0[0] - _c0[0]) * _u0[1] + (_w0[1] - _c0[1]) * _u0[0],
    )
    pivot_az, pivot_bz = 0.155, 0.475

    def front_pose(theta, az, bz):
        _ra, _rb = np.hypot(_c0[0] - 0.3, _c0[1] - az), np.hypot(_d0[0] - 0.38, _d0[1] - bz)
        _pa = np.arctan2(_c0[1] - az, _c0[0] - 0.3)
        _cx, _cz = 0.3 + _ra * np.cos(_pa + theta), az + _ra * np.sin(_pa + theta)
        _d = np.hypot(_cx - 0.38, _cz - bz)
        _ux, _uz = (_cx - 0.38) / _d, (_cz - bz) / _d
        _along = (_rb**2 - _len**2 + _d**2) / (2 * _d)
        _across = np.sqrt(np.maximum(_rb**2 - _along**2, 0))
        _ex = (0.38 + _along * _ux - _across * _uz - _cx) / _len
        _ez = (bz + _along * _uz + _across * _ux - _cz) / _len
        _travel = 1000 * (_cz + _lw[0] * _ez + _lw[1] * _ex - _w0[1])
        return _travel, -1 - np.degrees(np.arctan2(_ez, _ex) - math.atan2(_u0[1], _u0[0]))

    def camber_at(travel, az, bz):
        _lo, _hi = np.full_like(az, -0.5), np.full_like(az, 0.5)
        for _ in range(50):
            _mid = (_lo + _hi) / 2
            _below = front_pose(_mid, az, bz)[0] < travel
            _lo, _hi = np.where(_below, _mid, _lo), np.where(_below, _hi, _mid)
        return front_pose((_lo + _hi) / 2, az, bz)[1]

    def camber_change(az, bz):
        return camber_at(-40.0, az, bz) - camber_at(40.0, az, bz)

    _one = np.ones(1)
    nominal_ends = [float(camber_at(t, pivot_az * _one, pivot_bz * _one)[0]) for t in (-40.0, 40.0)]
    nominal_change = nominal_ends[0] - nominal_ends[1]
    return camber_change, nominal_change, nominal_ends, pivot_az, pivot_bz


@app.cell
def _(camber_change, math, np, pivot_az, pivot_bz, sigma_lower, sigma_upper):
    _rng = np.random.default_rng(2026)
    sens_az = pivot_az + sigma_lower.value / 1000 * _rng.standard_normal(2000)
    sens_bz = pivot_bz + sigma_upper.value / 1000 * _rng.standard_normal(2000)
    sens_out = camber_change(sens_az, sens_bz)
    _h = 1e-4 * np.ones(1)
    _base = (pivot_az * np.ones(1), pivot_bz * np.ones(1))
    sens_k = [
        float((camber_change(_base[0] + _h, _base[1]) - camber_change(_base[0] - _h, _base[1]))[0] / 0.2),
        float((camber_change(_base[0], _base[1] + _h) - camber_change(_base[0], _base[1] - _h))[0] / 0.2),
    ]
    sens_linear_sd = math.hypot(sens_k[0] * sigma_lower.value, sens_k[1] * sigma_upper.value)
    return sens_az, sens_bz, sens_k, sens_linear_sd, sens_out


@app.cell
def _(learn):
    share_q = learn.Question(
        prompt=(
            "Both inner pivots scatter by the same $\\sigma = 2$ mm. The lower arm is longer than "
            "the upper. Which pivot carries most of the spread in camber change?"
        ),
        options={
            "they share it about equally": (
                "Equal input scatter gives equal shares only if the sensitivities are equal. The "
                "two arms have different lengths and angles, so they do not."
            ),
            "the lower pivot, about two thirds": (
                "A longer arm makes a given pivot error a smaller angle error, so the lower arm "
                "is the *less* sensitive of the two."
            ),
            "the upper pivot, about two thirds": (
                "The shorter upper arm turns a millimetre of pivot height into more angle: "
                "$|k_B| > |k_A|$, and the shares go as $k_i^2\\sigma_i^2$."
            ),
        },
        answer="the upper pivot, about two thirds",
        revisit="m07 §6",
    )
    share_pred = learn.predict(share_q)
    share_pred
    return share_pred, share_q


@app.cell
def _(
    alt,
    learn,
    mo,
    nominal_change,
    nominal_ends,
    np,
    pl,
    sens_az,
    sens_bz,
    sens_k,
    sens_linear_sd,
    sens_out,
    share_pred,
    share_q,
):
    def slope_and_r2(inp, out):
        if np.std(inp) == 0:
            return 0.0, 0.0
        return float(np.polyfit(inp * 1000, out, 1)[0]), float(np.corrcoef(inp, out)[0, 1] ** 2)

    _ka, _ra2 = slope_and_r2(sens_az, sens_out)
    _kb, _rb2 = slope_and_r2(sens_bz, sens_out)
    _sd = float(np.std(sens_out, ddof=1))
    _lo, _hi = np.percentile(sens_out, [2.5, 97.5])
    _outside = float(np.mean(np.abs(sens_out - nominal_change) > 0.1))
    _hist = alt.Chart(pl.DataFrame({"camber change (deg)": sens_out})).mark_bar(color="#257de0").encode(
        x=alt.X("camber change (deg):Q", bin=alt.Bin(maxbins=40), title="camber change over ±40 mm (deg)"),
        y=alt.Y("count():Q", title="samples"),
    )
    _band = alt.Chart(pl.DataFrame({"x": [nominal_change - 0.1, nominal_change + 0.1]})).mark_rule(
        strokeDash=[4, 4], color="#4a4a4a"
    ).encode(x=alt.X("x:Q", title="camber change over ±40 mm (deg)"))
    learn.reveal(
        share_q,
        share_pred.value,
        mo.vstack(
            [
                learn.style(_hist + _band),
                mo.md(
                    rf"""
                    Nominal camber runs from {nominal_ends[0]:.2f}° to {nominal_ends[1]:.2f}°, a
                    fall of **{nominal_change:.2f}°** (the book's 1.95°). Dashed: ±0.1°
                    around it, the chapter's tolerance.

                    | quantity | value |
                    |---|---|
                    | mean, and its SE | {float(np.mean(sens_out)):.3f}°, {_sd / np.sqrt(len(sens_out)):.4f}° |
                    | standard deviation (sampled; linear $\sqrt{{\sum k_i^2\sigma_i^2}}$) | {_sd:.4f}°; {sens_linear_sd:.4f}° |
                    | 95% of builds between | {_lo:.3f}° and {_hi:.3f}° |
                    | builds more than 0.1° from nominal | {_outside:.1%} |
                    | slope on the lower pivot (finite difference) | {_ka:+.4f} °/mm ({sens_k[0]:+.4f}), $r^2$ = {_ra2:.2f} |
                    | slope on the upper pivot (finite difference) | {_kb:+.4f} °/mm ({sens_k[1]:+.4f}), $r^2$ = {_rb2:.2f} |

                    The two $r^2$ shares sum to {_ra2 + _rb2:.2f}: the response is close to linear
                    over this scatter, so the linear spread and the sampled one agree. The
                    sampling needed no derivative; it would work as well for an output with a
                    kink. The S track asks the same question of the full otkd model, where the
                    sampling and the reading are the same and each sample is a 3-D solve.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m07", 6))


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** A Monte Carlo run of $N = 10\\,000$ samples has "
        "sample standard deviation $s = 2.0$. First $\\mathrm{SE} = s/\\sqrt N = 2.0/100 = \\;?$; then "
        "the 95% half-width is $1.96 \\times \\mathrm{SE}$. Enter the half-width.",
        step=0.0001,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, math):
    learn.check(
        faded_a.value,
        answer=1.96 * 2.0 / math.sqrt(10_000),
        tolerance=0.0005,
        worked="$\\mathrm{SE} = 2.0/100 = 0.02$; half-width $= 1.96 \\times 0.02 = 0.0392$.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** At $N = 5000$ your estimate's standard error is $0.012$. "
        "How many samples give a standard error of $0.003$?",
        step=1,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "$\\mathrm{SE} \\propto N^{-1/2}$, so $N \\propto \\mathrm{SE}^{-2}$.",
                "The error must fall by a factor of 4, so $N$ rises by $4^2$.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn):
    learn.check(
        faded_b.value,
        answer=5000 * (0.012 / 0.003) ** 2,
        tolerance=1,
        worked="$N = 5000 \\times (0.012/0.003)^2 = 5000 \\times 16 = 80\\,000$.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** A cheap model correlates with the expensive one at "
        "$\\rho = 0.95$ and its mean is known exactly. Used as a control variate with the best "
        "coefficient, by what factor does it cut the number of samples for a given error bar?",
        step=0.01,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn):
    learn.check(
        faded_c.value,
        answer=1 / (1 - 0.95**2),
        tolerance=0.1,
        worked="The variance becomes $\\sigma^2(1-\\rho^2) = 0.0975\\,\\sigma^2$, so the samples "
        "needed fall by $1/(1 - 0.95^2) \\approx 10.3$. At $\\rho = 0.99$ it would be about 50: "
        "the factor is all in the last digits of $\\rho$.",
    )


@app.cell
def _(learn, mo):
    mixed_items = [
        learn.Question(
            prompt="A smooth integrand on $[0,1]^2$, wanted to $10^{-8}$.",
            options={
                "plain Monte Carlo with a large N": (
                    "At $\\sigma/\\sqrt N$ an error of $10^{-8}$ needs about $10^{16}\\sigma^2$ "
                    "samples. Sampling is for high dimension or rough integrands."
                ),
                "a product quadrature rule, checked with a convergence table": (
                    "In two dimensions a smooth rule of order $p$ in $h$ is order $p/2$ in $N$, "
                    "and Gauss or Simpson rules converge fast. M01's table confirms the order."
                ),
                "Monte Carlo with antithetic pairs": (
                    "A constant factor off $\\sigma$ does not change the $N^{-1/2}$ rate; "
                    "$10^{-8}$ stays out of reach."
                ),
            },
            answer="a product quadrature rule, checked with a convergence table",
            revisit="m07 §2",
        ),
        learn.Question(
            prompt="The mean camber change when twelve geometry inputs each scatter independently.",
            options={
                "a grid over all twelve inputs": (
                    "Even 5 levels per input is $5^{12} \\approx 2.4 \\times 10^8$ solves. The "
                    "grid's cost is exponential in the dimension."
                ),
                "one solve at the nominal geometry": (
                    "That gives the nominal output, not its mean or spread. For a non-linear "
                    "response the mean is not even the nominal value."
                ),
                "Monte Carlo over the inputs, with an error bar": (
                    "The rate does not depend on the twelve dimensions, and the same samples "
                    "give the spread and, by regression, each input's share."
                ),
            },
            answer="Monte Carlo over the inputs, with an error bar",
            revisit="m07 §6",
        ),
        learn.Question(
            prompt=(
                "Three Monte Carlo runs at $N$, $4N$, $16N$ give RMS errors 0.040, 0.021, 0.0098. "
                "What is the observed order in $N$?"
            ),
            options={
                "about 1, as for a first-order method": (
                    "The ratios are near 2 per quadrupling, not 4: $\\log_4 2 = 0.5$."
                ),
                "about 2, since each ratio is about 2": (
                    "The ratio is the factor for a step of 4 in $N$; the order is its base-4 "
                    "logarithm, as M01's base-2 logarithm for halving $h$."
                ),
                "about one half": (
                    "$\\log_4(0.040/0.021) \\approx 0.46$ and $\\log_4(0.021/0.0098) \\approx 0.55$: "
                    "order $\\tfrac12$, scattering as random errors do."
                ),
            },
            answer="about one half",
            revisit="m07 §1",
        ),
    ]
    mixed = learn.quiz(mixed_items, label="Check choices", confidence=False)
    mo.vstack([mo.md("**Mixed practice: which method, and why?**"), mixed])
    return mixed, mixed_items


@app.cell
def _(learn, mixed, mixed_items):
    learn.feedback(mixed_items, mixed.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("m07"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("m07"), final.value),
            learn.takeaways(
                [
                    "An integral is an expectation; the sample mean estimates it with "
                    "$\\mathrm{SE} = \\sigma/\\sqrt N$, order $\\tfrac12$ in $N$.",
                    "That rate does not depend on dimension; a product rule's $N^{-2/d}$ does, so "
                    "past $d = 4$ sampling wins. The constant $\\sigma_d$ may still grow.",
                    "Estimate the bar with $s/\\sqrt N$, report the seed with it, and remember "
                    "the 95% is asymptotic: few or skewed samples cover less.",
                    "Variance reduction changes the constant: a control variate leaves "
                    "$\\sigma^2(1-\\rho^2)$; antithetic pairs need a monotone integrand.",
                    "Least squares projects $y$ onto the columns of $X$; the slope is a weighted "
                    "average of slopes, $b = r s_y/s_x$, and $b b' = r^2$.",
                    "A sensitivity study samples the inputs and reads the output's spread; the "
                    "regression slope is the sensitivity and $r^2$ is the input's share.",
                ]
            ),
            learn.connection(
                "Pick one number in your own work that depends on an input you only know to a "
                "tolerance. How many samples would you need to state its spread to two "
                "significant figures, and what would you report alongside it?"
            ),
            learn.answers(
                {
                    "Practice A": "$1.96 \\times 2.0/100 = 0.0392$.",
                    "Practice B": "$80\\,000$, since the error falls by 4 and $N$ rises by 16.",
                    "Practice C": "$1/(1-0.95^2) \\approx 10.3$.",
                    "Mixed practice": "a product quadrature rule (2-D, smooth, high accuracy); "
                    "Monte Carlo over the twelve inputs; order about one half.",
                }
            ),
            learn.derivations(learn.bank.derived("m07")),
        ]
    )


if __name__ == "__main__":
    app.run()
