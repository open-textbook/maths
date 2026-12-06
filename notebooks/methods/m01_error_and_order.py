import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import decimal
    import math

    import altair as alt
    import marimo as mo
    import numpy as np
    import polars as pl

    import learn

    return alt, decimal, learn, math, mo, np, pl


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # M01 — Error, tolerance and order of convergence

            Every number a solver returns is wrong. The useful questions are how wrong, how fast
            the error shrinks when you work harder, and when working harder stops helping. This
            notebook answers them with the smallest possible example: the derivative of $e^x$ at
            $x = 1$, whose exact value $e$ you know.

            Book pages: *Error, and what a tolerance is* and *Convergence, and how to measure it*
            in `books/numerical-methods`.
            """),
            learn.question(
                "You approximate $f'(1)$ for $f(x) = e^x$ with a difference quotient and a step "
                "$h$. Does a smaller $h$ always give a better answer?"
            ),
            learn.objectives(
                [
                    "say what machine epsilon bounds, and why relative error is the measure",
                    "spot a cancellation and remove it by rewriting the formula",
                    r"read the order $p$ off a convergence table, and say why halving $h$ "
                    r"divides the error by $2^p$",
                    "estimate the order and an improved answer with no exact solution (Richardson)",
                    r"explain the round-off floor and find the best step $h \sim \epsilon^{1/(p+1)}$",
                ],
                before="Taylor series to the third term, and logarithms base 2.",
            ),
        ]
    )


@app.cell
def _(learn):
    shrink_q = learn.Question(
        prompt="Try first: as $h$ goes from $10^{-1}$ down to $10^{-15}$, the error of the central difference",
        options={
            "falls, then rises again below some step": (
                "Truncation error $Ch^2$ falls with $h$, but rounding contributes about "
                "$\\epsilon/h$, which rises. Their sum is a V with its floor near $h = 10^{-5}$."
            ),
            "keeps falling all the way down": (
                "That would be true in exact arithmetic. In doubles the numerator "
                "$f(1+h) - f(1-h)$ is a cancellation divided by a tiny $h$."
            ),
            "stays the same once h is small": (
                "It does not level off: below the best step it grows again, roughly like $1/h$."
            ),
        },
        answer="falls, then rises again below some step",
        revisit="m01 §5",
    )
    shrink_pred = learn.predict(shrink_q)
    shrink_pred
    return shrink_pred, shrink_q


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Relative error and machine epsilon
            """),
            learn.setting(
                r"Given a true value $x \in \mathbb{R} \setminus \{0\}$ and a computed value "
                r"$\hat x \in \mathbb{F}$, measure the error of $\hat x$ on a scale that does not "
                r"depend on the magnitude of $x$; and, for the rounding map "
                r"$\mathrm{fl} : \mathbb{R} \to \mathbb{F}$, find a bound $u$ such that "
                r"$\mathrm{fl}(x) = x(1 + \delta)$ with $\lvert \delta \rvert \le u$ for every "
                r"$x$ in the range of $\mathbb{F}$.",
                ("\\mathbb{F}", "\\subset \\mathbb{R}", "the finite IEEE 754 doubles: 53 significant bits"),
                ("x", "\\mathbb{R} \\setminus \\{0\\}", "the true value (the data)"),
                ("\\hat x", "\\mathbb{F}", "the computed value"),
                ("\\mathrm{fl}", "\\mathbb{R} \\to \\mathbb{F}", "round to the nearest double"),
                ("\\lvert \\hat x - x \\rvert", "[0, \\infty)", "the absolute error, in the units of $x$"),
                ("\\lvert \\hat x - x \\rvert / \\lvert x \\rvert", "[0, \\infty)", "the relative error, dimensionless"),
                ("\\operatorname{gap}", "\\mathbb{F} \\to (0, \\infty)", "the distance from a double to the next larger one"),
                ("\\epsilon", "\\mathbb{F}", "machine epsilon: $\\operatorname{gap}(1)$"),
                ("\\delta,\\ u", "\\mathbb{R}", "the relative rounding error of one operation, and its bound (the unknown)"),
                ("k", "\\{-20, \\dots, 20\\}", "the slider: the table's $x$ is $10^k$"),
                ("\\kappa", "\\mathbb{R} \\setminus \\{0\\} \\to [0, \\infty)", "the condition number of $f$ at $x$, dimensionless"),
                ("f", "\\mathbb{R} \\to \\mathbb{R}", "the function being evaluated; here $f(x) = e^x$"),
                connects=(
                    r"A real input $x \in \mathbb{R} \setminus \{0\}$ is mapped by "
                    r"$\mathrm{fl} : \mathbb{R} \to \mathbb{F}$ to a computed double "
                    r"$\hat x = x(1 + \delta)$, giving either the absolute error "
                    r"$\lvert \hat x - x \rvert$ (in the units of $x$) or the dimensionless "
                    r"relative error $\lvert \hat x - x \rvert / \lvert x \rvert = \lvert \delta \rvert$. "
                    r"The unknown rounding bound $u$ caps $\lvert \delta \rvert$ across the range "
                    r"of $\mathbb{F}$, anchored by $\operatorname{gap}(x)$ and "
                    r"$\epsilon = \operatorname{gap}(1)$ as the slider $k$ sweeps $x = 10^k$. "
                    r"Passing $x$ into $f : \mathbb{R} \to \mathbb{R}$ then links relative input "
                    r"error to relative output error through the dimensionless condition number $\kappa(x)$."
                ),
                notes={
                    r"$\mathbb{F}$ and $\mathrm{fl}$ — finite doubles and rounding": (
                        r"$\mathbb{F}$ is a finite subset of $\mathbb{R}$ whose spacing scales with "
                        r"magnitude rather than staying uniform. The map $\mathrm{fl}$ rounds each "
                        r"real value in range to the nearest element of $\mathbb{F}$, producing $\hat x$."
                    ),
                    r"$\lvert \hat x - x \rvert$ vs $\lvert \hat x - x \rvert / \lvert x \rvert$ — absolute vs relative error": (
                        r"Absolute error keeps the units and scale of $x$, so a fixed value means "
                        r"very different accuracy at $10^{-8}$ and $10^{8}$. Dividing by $\lvert x \rvert$ "
                        r"removes the units and scale, which requires $x \ne 0$."
                    ),
                    r"$\epsilon$, $\operatorname{gap}(x)$, $\delta$ and $u$ — spacing vs rounding bound": (
                        r"$\operatorname{gap}(x)$ is the distance from a double $x$ to the next larger "
                        r"double, and $\epsilon = \operatorname{gap}(1)$ is that spacing at $1$. "
                        r"Do not confuse $\epsilon$ with $u$: $\delta$ is the signed relative error "
                        r"of one rounding, while $u$ (unit round-off) bounds $\lvert \delta \rvert$."
                    ),
                    r"$\kappa$ — condition number of $f$ at $x$": (
                        r"$\kappa(x)$ belongs to the mathematical map $f$ at $x$, not to the "
                        r"algorithm or to floating-point arithmetic. It is dimensionless because it "
                        r"compares relative output change to relative input change, and requires "
                        r"$x \ne 0$ and $f(x) \ne 0$."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            learn.figure("nb-m01-epsilon", height="460px"),
            mo.md(
                rf"""
                `0.1 + 0.2 == 0.3` is `{0.1 + 0.2 == 0.3}`: the two sides differ by
                {abs(0.1 + 0.2 - 0.3):.2e}, one gap at 0.3. Neither 0.1 nor 0.2 is a double; each
                was rounded on the way in. Compare floats with a relative tolerance, never with `==`.

                **Conditioning.** Some problems amplify an input error whoever solves them. The
                condition number $\kappa(x) = |x f'(x) / f(x)|$ is the factor: for $e^x$ it is $|x|$,
                so at $x = 10$ an input rounded by $\epsilon$ gives an answer good to about
                $10\epsilon$. That loss belongs to the question, not to the method.
                """
            ),
        ]
    )


@app.cell
def _(decimal, learn, mo, np, pl):
    _xs = np.logspace(-1, -16, 61)
    _naive = np.sqrt(1 + _xs) - 1
    _stable = _xs / (np.sqrt(1 + _xs) + 1)
    with decimal.localcontext() as _ctx:
        _ctx.prec = 50
        _exact = np.array(
            [float((decimal.Decimal(1) + decimal.Decimal.from_float(float(x))).sqrt() - 1) for x in _xs]
        )
    cancel = pl.DataFrame(
        {
            "x": np.concatenate([_xs, _xs]),
            "relative error": np.concatenate(
                [np.abs(_naive - _exact) / _exact, np.abs(_stable - _exact) / _exact]
            ).clip(float(np.finfo(float).eps), None),
            "formula": ["√(1+x) − 1"] * len(_xs) + ["x / (√(1+x) + 1)"] * len(_xs),
        }
    )
    mo.vstack(
        [
            mo.md(r"""
            ## 2. Cancellation
            """),
            learn.setting(
                r"Given $x \in \mathbb{F} \cap [10^{-16}, 10^{-1}]$ and "
                r"$g : [0, \infty) \to \mathbb{R}$, $g(x) = \sqrt{1+x} - 1$, find a formula for "
                r"$g$, equal to it in exact arithmetic, whose evaluation in $\mathbb{F}$ has a "
                r"relative error of order $\epsilon$ for every such $x$.",
                ("\\mathbb{F}", "\\subset \\mathbb{R}", "the finite doubles"),
                ("\\epsilon", "\\mathbb{F}", "machine epsilon, $2^{-52}$"),
                ("x", "\\mathbb{F} \\cap [10^{-16}, 10^{-1}]", "the argument (the data), dimensionless"),
                ("g", "[0, \\infty) \\to \\mathbb{R}", "the exact function"),
                ("\\hat g", "\\mathbb{F} \\to \\mathbb{F}", "$g$ evaluated operation by operation in doubles, for a given formula"),
                ("\\lvert \\hat g(x) - g(x) \\rvert / g(x)", "[0, \\infty)", "the relative error, against a 50-digit decimal reference for $g(x)$"),
                connects=(
                    r"Each dimensionless input $x \in \mathbb{F} \cap [10^{-16}, 10^{-1}]$ passes "
                    r"into both the exact function $g : [0, \infty) \to \mathbb{R}$ and a "
                    r"floating-point evaluation $\hat g : \mathbb{F} \to \mathbb{F}$ defined by "
                    r"a specific algebraic formula executed in $\mathbb{F}$. Two formulas that "
                    r"represent the same exact $g$ can yield very different maps $\hat g$ once "
                    r"each intermediate operation rounds. Measuring the dimensionless relative "
                    r"error $\lvert \hat g(x) - g(x) \rvert / g(x)$ tests whether a formula stays "
                    r"within order $\epsilon$ across the whole domain."
                ),
                notes={
                    r"$g$ vs $\hat g$ — exact function vs floating-point evaluation": (
                        r"$g$ is the mathematical map $x \mapsto \sqrt{1+x} - 1$, whereas $\hat g$ "
                        r"depends on the exact sequence of rounded operations in $\mathbb{F}$. "
                        r"An algebraic rewrite leaves $g$ unchanged while replacing $\hat g$ with a "
                        r"different finite-precision map."
                    ),
                    r"$x \in \mathbb{F} \cap [10^{-16}, 10^{-1}]$ — exact small inputs": (
                        r"Taking $x \in \mathbb{F}$ means the input itself needs no initial rounding, "
                        r"so every digit lost comes from evaluating the formula. The lower end "
                        r"$10^{-16}$ sits just below $\epsilon = 2^{-52} \approx 2.2 \times 10^{-16}$."
                    ),
                    r"$\lvert \hat g(x) - g(x) \rvert / g(x)$ — relative error against the reference": (
                        r"Since $g(x) > 0$ on $[10^{-16}, 10^{-1}]$, no absolute-value bars are "
                        r"needed in the denominator. Evaluating $\sqrt{1+x} - 1$ to 50 decimal "
                        r"digits supplies an exact reference for $g(x)$ independent of double-precision rounding."
                    ),
                },
            ),
            mo.md(r"""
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
    """),
        ]
    )
    return (cancel,)


@app.cell
def _(alt, cancel, learn):
    learn.style(
        alt.Chart(cancel)
        .mark_line(point=True)
        .encode(
            x=alt.X("x:Q", scale=alt.Scale(type="log", reverse=True), title="x"),
            y=alt.Y("relative error:Q", scale=alt.Scale(type="log"), title="relative error"),
            color="formula:N",
        )
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Reaching for higher precision when a subtraction loses digits.",
                "Quad precision only moves the cliff from $x \\approx 10^{-16}$ to "
                "$x \\approx 10^{-34}$; the rewritten formula has no cliff at all. Precision "
                "delays a cancellation; algebra removes it.",
                "the error of the naive form grows like $\\epsilon / x$; if halving $x$ doubles "
                "the relative error, a cancellation is the cause.",
            ),
            learn.breaks(learn.bank.breaks("m01", 2)),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            ## 3. Order of convergence
            """),
            learn.setting(
                r"Given $f \in C^3(\mathbb{R})$, here $f(x) = e^x$, the point $x = 1$, and a "
                r"difference quotient $D : (0, \infty) \to \mathbb{R}$ that approximates $f'(x)$, "
                r"find the order $p > 0$ and the constant $C$, independent of $h$, such that "
                r"$E(h) = C h^p + O(h^{p+1})$ as $h \to 0$.",
                ("f", "C^3(\\mathbb{R})", "the function differentiated; here $e^x$"),
                ("x", "\\mathbb{R}", "the point; here $1$, so $f'(x) = e$ exactly"),
                ("h", "\\{0.2 \\cdot 2^{-j}\\} \\subset (0, 0.2]", "the step"),
                ("j", "\\{0, \\dots, n - 1\\}", "the halving index"),
                ("n", "\\{3, \\dots, 12\\}", "the slider: the number of steps tabulated"),
                ("D_+(h)", "\\mathbb{R}", "the forward difference $(f(x+h) - f(x))/h$"),
                ("D_c(h)", "\\mathbb{R}", "the central difference $(f(x+h) - f(x-h))/(2h)$"),
                ("E", "(0, \\infty) \\to [0, \\infty)", "the error $\\lvert D(h) - f'(x) \\rvert$ of a quotient"),
                ("p", "(0, \\infty)", "the order (an unknown)"),
                ("C", "\\mathbb{R}", "the leading constant: depends on $f$ and $x$, not on $h$ (an unknown)"),
                connects=(
                    r"Given a smooth function $f \in C^3(\mathbb{R})$ and a fixed point $x \in \mathbb{R}$, "
                    r"each step $h = 0.2 \cdot 2^{-j}$ (for $j = 0, \dots, n - 1$) feeds into a "
                    r"difference quotient $D_+(h)$ or $D_c(h)$ to approximate $f'(x)$. Subtracting "
                    r"the exact derivative produces the error $E(h) = \lvert D(h) - f'(x) \rvert$ "
                    r"in the units of $f'(x)$. Matching $E(h)$ to $C h^p + O(h^{p+1})$ as $h$ is "
                    r"repeatedly halved yields the two unknowns: the dimensionless order $p$ and "
                    r"the leading constant $C$."
                ),
                notes={
                    r"$f \in C^3(\mathbb{R})$ — smoothness requirement": (
                        r"$C^3(\mathbb{R})$ is the set of functions with continuous first, second "
                        r"and third derivatives on $\mathbb{R}$. That smoothness ensures Taylor "
                        r"expansions around $x$ carry a well-behaved cubic remainder."
                    ),
                    r"$D_+(h)$ vs $D_c(h)$ — one-sided vs symmetric quotients": (
                        r"$D_+(h)$ samples $f$ on one side at $x$ and $x + h$, whereas $D_c(h)$ "
                        r"samples symmetrically at $x - h$ and $x + h$ across a span of $2h$. Both "
                        r"return approximations in the units of $f'(x)$."
                    ),
                    r"$E(h) = C h^p + O(h^{p+1})$ — error model, $p$ and $C$": (
                        r"$O(h^{p+1})$ collects all higher-order terms that shrink at least as fast "
                        r"as $h^{p+1}$ as $h \to 0$. The order $p > 0$ is dimensionless and sets "
                        r"how fast $E(h)$ shrinks with $h$, while $C$ depends on $f$ and $x$ (not "
                        r"$h$) and carries units of $f'(x) / h^p$."
                    ),
                    r"$h = 0.2 \cdot 2^{-j}$ — geometric step sequence": (
                        r"Each increment of $j$ halves $h$, giving a geometric sequence of step "
                        r"sizes rather than a uniform grid. Comparing errors at $h$ and $h/2$ "
                        r"eliminates $C$ once $h$ is small enough that $O(h^{p+1})$ is negligible."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            learn.figure("nb-m01-order", height="540px"),
        ]
    )


@app.cell
def _(math, pl):
    _rows = []
    for _k in range(6):
        _h = 0.2 / 2**_k
        _rows.append(
            {
                "h": _h,
                "forward": abs((math.exp(1 + _h) - math.e) / _h - math.e),
                "central": abs((math.exp(1 + _h) - math.exp(1 - _h)) / (2 * _h) - math.e),
            }
        )
    table = pl.DataFrame(_rows).with_columns(
        (pl.col("forward").shift(1) / pl.col("forward")).log(2).alias("forward order"),
        (pl.col("central").shift(1) / pl.col("central")).log(2).alias("central order"),
    )
    return (table,)


@app.cell
def _(alt, learn, mo, table):
    _long = table.select("h", "forward", "central").unpivot(
        index="h", variable_name="method", value_name="error"
    )
    _chart = (
        alt.Chart(_long)
        .mark_line(point=True)
        .encode(
            x=alt.X("h:Q", scale=alt.Scale(type="log"), title="step h"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|error|"),
            color="method:N",
        )
    )
    halve_q = learn.Question(
        prompt="In the asymptotic region, halving $h$ divides the central-difference error by about",
        options={
            "4": "Order 2: the factor is $2^2$. The central order column settles at 2.00.",
            "2": "That is the forward difference, order 1. The central one cancels the $h$ term.",
            "8": "That would be order 3. The $h^2$ term survives in the central difference.",
        },
        answer="4",
        revisit="m01 §3",
    )
    halve_pred = learn.predict(halve_q)
    halve_chart = learn.style(_chart)
    halve_pred
    return halve_chart, halve_pred, halve_q


@app.cell
def _(halve_chart, halve_pred, halve_q, learn, mo, pl, table):
    learn.reveal(
        halve_q,
        halve_pred.value,
        mo.vstack(
            [
                halve_chart,
                mo.ui.table(
                    table.with_columns(
                        pl.col("forward", "central").round_sig_figs(4),
                        pl.col("forward order", "central order").round(3),
                    ).to_dicts(),
                    selection=None,
                ),
                mo.md(
                    "The first forward order is 1.05, not 1.00: at $h = 0.1$ the $h^2$ term is "
                    "not yet negligible. That is the **pre-asymptotic** region, visible in one row."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m01", 3))


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            ## 4. Richardson: the order with no exact answer
            """),
            learn.setting(
                r"Given three computed values $f_h, f_{h/2}, f_{h/4} \in \mathbb{F}$ of a method "
                r"whose error is $f_h - f_0 = C h^p + O(h^{p+1})$, with the limit $f_0$, the order "
                r"$p$ and the constant $C$ all unknown, find estimates of $p$ and of $f_0$.",
                ("h", "[10^{-4}, 10^{-0.5}]", "the coarsest of the three steps; the slider sets $\\log_{10} h$"),
                ("f_h", "\\mathbb{F}", "the method's value at step $h$; here the central difference of $e^x$ at $1$"),
                ("f_0", "\\mathbb{R}", "the limit as $h \\to 0$ (the unknown answer; here $e$, used only to score the estimate)"),
                ("p", "(0, \\infty)", "the order (an unknown)"),
                ("C", "\\mathbb{R}", "the leading constant, independent of $h$ (an unknown)"),
                ("\\mathbb{F}", "\\subset \\mathbb{R}", "the finite doubles"),
                connects=(
                    r"From one coarsest step $h \in [10^{-4}, 10^{-0.5}]$, evaluating the method "
                    r"in $\mathbb{F}$ at the three nested steps $h$, $h/2$ and $h/4$ yields three "
                    r"computed values $f_h, f_{h/2}, f_{h/4}$, all in the units of the target limit "
                    r"$f_0$. Because all three share the expansion $f_h - f_0 = C h^p + O(h^{p+1})$ "
                    r"with unknowns $(f_0, p, C)$, pairwise differences eliminate $f_0$, their "
                    r"ratio eliminates $C$ to estimate the dimensionless order $p$, and combining "
                    r"two runs with that $p$ extrapolates $f_0$."
                ),
                notes={
                    r"$f_h$ vs $f_0$ — computed method output vs exact limit": (
                        r"Here $f_h \in \mathbb{F}$ is the numerical method's output at step $h$ "
                        r"(not §3's underlying function $f(x)$ evaluated at $h$). The subscript $0$ "
                        r"in $f_0 \in \mathbb{R}$ marks the $h \to 0$ limit that is unknown in "
                        r"practice."
                    ),
                    r"$h$, $h/2$, $h/4$ — why three nested runs are needed": (
                        r"The leading model $f_h \approx f_0 + C h^p$ contains three unknowns: "
                        r"$f_0$, $C$ and $p$. Two steps leave $p$ undetermined; a third halved step "
                        r"supplies a second difference whose ratio with the first cancels both "
                        r"$f_0$ and $C$."
                    ),
                    r"$h \in [10^{-4}, 10^{-0.5}]$ — coarsest step and slider": (
                        r"The slider sets $\log_{10} h$, so the three runs use $(h, h/2, h/4)$ "
                        r"with $h$ the coarsest of the trio. Because $f_h$ lives in $\mathbb{F}$, "
                        r"the expansion holds only where truncation error dominates both the "
                        r"$O(h^{p+1})$ remainder and floating-point rounding."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            learn.figure("nb-m01-richardson", height="480px"),
        ]
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m01", 4))


@app.cell
def _(math, np, pl):
    _hs = np.logspace(-15, -0.5, 146)
    _rows = []
    for _h in _hs:
        _rows.append({"h": _h, "method": "forward", "error": abs((math.exp(1 + _h) - math.e) / _h - math.e)})
        _rows.append(
            {"h": _h, "method": "central", "error": abs((math.exp(1 + _h) - math.exp(1 - _h)) / (2 * _h) - math.e)}
        )
    floor = pl.DataFrame(_rows).with_columns(pl.col("error").clip(1e-17, None))
    return (floor,)


@app.cell
def _(alt, floor, learn, mo, np, pl, shrink_pred, shrink_q):
    _eps = float(np.finfo(float).eps)
    _marks = pl.DataFrame({"h": [_eps ** 0.5, _eps ** (1 / 3)], "method": ["forward", "central"]})
    _chart = alt.Chart(floor).mark_line().encode(
        x=alt.X("h:Q", scale=alt.Scale(type="log"), title="step h"),
        y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|error|"),
        color="method:N",
    ) + alt.Chart(_marks).mark_rule(strokeDash=[4, 4]).encode(x="h:Q", color="method:N")
    _best = floor.group_by("method").agg(pl.all().sort_by("error").first())
    mo.vstack(
        [
            mo.md(r"""
            ## 5. The round-off floor
            """),
            learn.setting(
                r"Given $f(x) = e^x$ at $x = 1$ and the difference quotients $D_+$ and $D_c$ "
                r"evaluated in $\mathbb{F}$, where each value of $f$ carries an absolute rounding "
                r"error of about $\epsilon$, find how the total error $E(h)$ of the computed "
                r"quotient behaves as $h$ decreases over $[10^{-15}, 10^{-0.5}]$, and the step "
                r"$h^*$ at which it is smallest.",
                ("\\mathbb{F}", "\\subset \\mathbb{R}", "the finite doubles"),
                ("\\epsilon", "\\mathbb{F}", "machine epsilon, $2^{-52}$"),
                ("f", "C^3(\\mathbb{R})", "here $e^x$, evaluated at $x = 1$"),
                ("h", "[10^{-15}, 10^{-0.5}]", "the step"),
                ("D_+, D_c", "(0, \\infty) \\to \\mathbb{F}", "the forward and central differences, computed in doubles"),
                ("E", "(0, \\infty) \\to [0, \\infty)", "the total error $\\lvert D(h) - e \\rvert$: truncation and rounding together"),
                ("p,\\ C", "(0, \\infty),\\ \\mathbb{R}", "the order and leading constant of the truncation error, from §3"),
                ("h^*", "(0, \\infty)", "the step of least total error (the unknown)"),
                connects=(
                    r"Each step $h \in [10^{-15}, 10^{-0.5}]$ is passed into the finite-precision "
                    r"quotients $D_+, D_c : (0, \infty) \to \mathbb{F}$ applied to $f \in C^3(\mathbb{R})$ "
                    r"at $x = 1$. Comparing each computed value with $e$ gives the total error "
                    r"$E(h) = \lvert D(h) - e \rvert$ (in the units of $f'(1)$), which combines "
                    r"the truncation error set by $(p, C)$ with the rounding error set by $\epsilon$. "
                    r"Tracking $E(h)$ across fifteen decades of $h$ shows how those two sources "
                    r"interact and identifies the unknown optimal step $h^*$."
                ),
                notes={
                    r"$D_+, D_c : (0, \infty) \to \mathbb{F}$ — finite-precision quotients": (
                        r"Unlike §3's idealised real-valued quotients, here $D_+(h)$ and $D_c(h)$ "
                        r"land in $\mathbb{F}$, so each evaluation of $f$, subtraction and division "
                        r"rounds to a double. Because $f$ is evaluated at $x \pm h$, rounding errors "
                        r"of size about $\epsilon$ enter before the division by $h$."
                    ),
                    r"$E(h)$ — total error vs truncation error": (
                        r"In §3, $E(h)$ reflected truncation error because $h$ stayed relatively "
                        r"large. Over $[10^{-15}, 10^{-0.5}]$, $E(h) = \lvert D(h) - e \rvert$ "
                        r"measures truncation error (governed by $p$ and $C$) and rounding error "
                        r"(governed by $\epsilon$) together."
                    ),
                    r"$h^*$ — step of least total error": (
                        r"$h^*$ is the positive step, in the same units as $h$, that minimises "
                        r"$E(h)$ for a given difference quotient. Each of $D_+$ and $D_c$ has its "
                        r"own $h^*$, set by its order $p$ and by $\epsilon$."
                    ),
                },
            ),
            mo.md(rf"""
            The difference quotient subtracts two nearly equal values and divides by $h$, so an
            absolute rounding error of about $\epsilon$ in $f$ becomes about $\epsilon / h$ in the
            result. The total error is roughly

            $$
            E(h) \approx C h^p + \frac{{\epsilon}}{{h}},
            $$

            which is smallest near $h^* \sim \epsilon^{{1/(p+1)}}$: about
            {_eps ** 0.5:.1e} for the forward difference and {_eps ** (1 / 3):.1e} for the
            central one (the dashed lines). Below $h^*$, working harder makes the answer worse.
            """),
            learn.reveal(
                shrink_q,
                shrink_pred.value,
                mo.vstack(
                    [
                        learn.style(_chart),
                        mo.md(
                            "Measured best steps: "
                            + ", ".join(
                                f"{r['method']} h = {r['h']:.1e} (error {r['error']:.1e})"
                                for r in _best.sort("method").to_dicts()
                            )
                            + ". The central difference wins twice: a smaller error at every "
                            "step, and a larger best step."
                        ),
                    ]
                ),
            ),
        ]
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m01", 5))


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** A method's errors at $h$ and $h/2$ are "
        "$3.2 \\times 10^{-3}$ and $8.0 \\times 10^{-4}$. "
        "Ratio $= 3.2 \\times 10^{-3} / 8.0 \\times 10^{-4} = \\;?$, then $p = \\log_2(\\text{ratio})$. "
        "Enter $p$.",
        step=0.01,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, math):
    learn.check(
        faded_a.value,
        answer=math.log2(3.2e-3 / 8.0e-4),
        tolerance=0.05,
        worked="Ratio $= 4$, so $p = \\log_2 4 = 2$: a second-order method.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** A first-order method ($p = 1$) gives $f_h = 2.7240$ and "
        "$f_{h/2} = 2.7195$. Enter the Richardson-extrapolated value.",
        step=0.0001,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "Use $f_0 \\approx f_{h/2} + (f_{h/2} - f_h)/(2^p - 1)$.",
                "With $p = 1$ the denominator is $1$, so you add the difference once more.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn):
    learn.check(
        faded_b.value,
        answer=2.7195 + (2.7195 - 2.7240) / (2**1 - 1),
        tolerance=0.0002,
        worked="$2.7195 + (2.7195 - 2.7240)/1 = 2.7150$. (For $e^x$ at 1 the truth is 2.71828; "
        "these made-up runs were not that function.)",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** Estimate $\\log_{10}$ of the best step for the "
        "*forward* difference in double precision.",
        step=0.01,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn, math, np):
    learn.check(
        faded_c.value,
        answer=math.log10(float(np.finfo(float).eps) ** 0.5),
        tolerance=0.5,
        worked="Order $p = 1$, so $h^* \\sim \\epsilon^{1/2} = (2.2 \\times 10^{-16})^{1/2} "
        "\\approx 1.5 \\times 10^{-8}$, and $\\log_{10} h^* \\approx -7.8$. §5's chart finds "
        "the measured best step at $10^{-8}$.",
    )


@app.cell
def _(learn):
    study_steps = [
        "Run the method at three or more steps, each half the last",
        "Compute the observed order from successive differences",
        "Check the order has settled over at least two refinements",
        "Extrapolate with the settled order",
        "Stop refining before the round-off floor",
    ]
    study_prompt = "**Mixed practice.** Put the steps of a convergence study in order."
    study_order = learn.ordering(study_prompt, study_steps)
    study_order
    return study_order, study_prompt, study_steps


@app.cell
def _(learn, study_order, study_prompt, study_steps):
    learn.check_order(study_prompt, study_steps, study_order.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("m01"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("m01"), final.value),
            learn.takeaways(
                [
                    "Measure error relatively; one operation is good to about $\\epsilon/2$.",
                    "A subtraction of nearly equal numbers loses digits: rewrite the formula.",
                    "Order $p$ means halving $h$ divides the error by $2^p$; read it as a slope.",
                    "Three runs give the order and an extrapolated answer, no exact value needed.",
                    "Total error $\\approx Ch^p + \\epsilon/h$: the best step is near "
                    "$\\epsilon^{1/(p+1)}$, and smaller is worse.",
                ]
            ),
            learn.connection(
                "Name one number you rely on that comes from a computation with a step or a "
                "tolerance (a simulation, a spreadsheet, a solver). How would you check its order?"
            ),
            learn.answers(
                {
                    "Practice A": "$p = \\log_2 4 = 2$.",
                    "Practice B": "$2.7150$.",
                    "Practice C": "$\\log_{10} h^* \\approx -7.8$, from $h^* \\approx \\epsilon^{1/2}$.",
                    "Mixed practice": "run, compute the order, check it settled, extrapolate, stop before round-off.",
                }
            ),
            learn.derivations(learn.bank.derived("m01")),
        ]
    )


if __name__ == "__main__":
    app.run()
