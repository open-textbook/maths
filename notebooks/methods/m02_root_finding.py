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
    from scipy import optimize

    import learn
    from open_textbook.otkd.solvers.newton import newton as otkd_newton

    return alt, learn, math, mo, np, optimize, otkd_newton, pl


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # M02 — Root finding

            A rule has to hold at a point: $f(x) = 0$. When the rule cannot be rearranged, you
            iterate, and three questions decide whether the answer can be trusted: does the
            iteration reach a root at all, which root, and how fast. This notebook answers them
            for bisection, Newton's method and the secant method, and measures each rate with
            the observed-order tool from M01.

            Book pages: *Root finding* and *Why Newton is fast, and when it is not* in
            `books/numerical-methods`.
            """),
            learn.question(
                "You need a root of $f$. Which method finds it, how fast does it get there, "
                "and how do you know when to stop?"
            ),
            learn.objectives(
                [
                    "say what bisection guarantees and count its steps before running it",
                    r"derive Newton's step from the tangent, and its squared error "
                    r"$e_{k+1} \approx \frac{f''}{2f'} e_k^2$",
                    "measure an iteration's order from successive errors or steps",
                    "explain why a start can land on a distant root, cycle or diverge",
                    "recognise a multiple root from a constant error ratio, and restore order 2",
                    "choose between Newton and the secant method by cost per digit",
                    "make Newton safe with a line search, and pick a stopping test that means something",
                ],
                before="M01 (relative error, observed order, the round-off floor), and Taylor's "
                "theorem with the remainder.",
            ),
        ]
    )


@app.cell
def _(learn, math):
    _halvings = math.ceil(math.log2(1 / 1e-15))
    race_q = learn.Question(
        prompt=(
            f"Try first: bisection on $[1, 2]$ needs {_halvings} halvings to trap $\\sqrt2$ in "
            "a bracket of width $10^{-15}$. Newton's method on $f(x) = x^2 - 2$ from $x_0 = 1$ "
            "gets within $10^{-15}$ of $\\sqrt2$ in about"
        ),
        options={
            "25 steps, twice as fast as bisection": (
                "That treats Newton as linear with a better factor. Its factor is itself "
                "proportional to the error, so each step gains more than the last."
            ),
            "5 steps": (
                "Each step squares the error: $0.41$, $0.086$, $0.0025$, $2.1 \\times 10^{-6}$, "
                "$1.6 \\times 10^{-12}$, then the round-off floor. Digits double per step."
            ),
            "50 steps, since both are limited by the same arithmetic": (
                "Round-off limits how close either gets, not how fast. Bisection uses only the "
                "sign of $f$, one bit per step; Newton uses its value and slope."
            ),
        },
        answer="5 steps",
        revisit="m02 §2",
    )
    race_pred = learn.predict(race_q)
    race_pred
    return race_pred, race_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("m02"))
    mo.vstack([mo.md("## Warm-up: remember M01 (closed book)"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("m02"), warm.value)


@app.cell
def _(math):
    def newton_path(f, df, x0, n, alpha=1.0):
        xs = [x0]
        for _ in range(n):
            x = xs[-1]
            if f(x) == 0 or df(x) == 0 or abs(x) > 1e6:
                break
            xs.append(x - alpha * f(x) / df(x))
        return xs

    def bisect_path(f, a, b, n):
        rows = []
        for _ in range(n):
            m = 0.5 * (a + b)
            rows.append((a, b, m))
            if f(a) * f(m) <= 0:
                b = m
            else:
                a = m
        return rows

    def secant_path(f, x0, x1, n):
        xs = [x0, x1]
        for _ in range(n):
            a, b = xs[-2], xs[-1]
            if f(b) == f(a):
                break
            xs.append(b - f(b) * (b - a) / (f(b) - f(a)))
        return xs

    def backtrack_path(f, df, x0, n):
        xs, alphas = [x0], []
        for _ in range(n):
            x = xs[-1]
            if f(x) == 0 or abs(x) > 1e6:
                break
            d, a = -f(x) / df(x), 1.0
            while abs(f(x + a * d)) >= abs(f(x)) and a > 1e-8:
                a *= 0.5
            xs.append(x + a * d)
            alphas.append(a)
        return xs, alphas

    def orders(errors):
        out = [None] * len(errors)
        for k in range(1, len(errors) - 1):
            a, b, c = errors[k - 1 : k + 2]
            if min(a, b, c) > 1e-14 and a != b:
                out[k + 1] = math.log(c / b) / math.log(b / a)
        return out

    def to_zero(errors):
        return errors[: errors.index(0.0)] if 0.0 in errors else errors

    def fmt(value, spec=".2e"):
        return "" if value is None else format(value, spec)

    return backtrack_path, bisect_path, fmt, newton_path, orders, secant_path, to_zero


@app.cell
def _(learn, mo):
    tol_exp = mo.ui.slider(1, 15, value=10, step=1, label="tolerance τ = 10^-n, n =")
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Bisection: one bit per step
            """),
            learn.setting(
                r"Given $f \in C([a, b])$ with $f(a) f(b) < 0$ and a tolerance $\tau > 0$, find "
                r"a bracket $[a_k, b_k] \subseteq [a, b]$ with $f(a_k) f(b_k) \le 0$ and "
                r"$b_k - a_k \le \tau$, and the number of halvings $k$ it takes.",
                ("f", "C([a, b])", "the continuous function whose root we seek; here $x^2 - 2$"),
                ("[a, b]", "\\subset \\mathbb{R}", "the starting bracket; here $[1, 2]$"),
                ("x^*", "(a, b)", "a root, $f(x^*) = 0$; here $\\sqrt2$"),
                ("\\tau", "(0, \\infty)", "the tolerance on the bracket width, in the units of $x$"),
                ("n", "\\{1, \\dots, 15\\}", "the slider: $\\tau = 10^{-n}$"),
                ("k", "\\mathbb{N}", "the number of halvings (the unknown)"),
                ("[a_k, b_k]", "\\subseteq [a, b]", "the bracket after $k$ halvings"),
                ("m_k", "[a_k, b_k]", "its midpoint, the estimate of $x^*$"),
                ("\\lvert m_k - x^* \\rvert", "[0, \\infty)", "the error of the estimate; bounded by $(b_k - a_k)/2$"),
                connects=(
                    r"Given a continuous map $f \in C([a, b])$ whose endpoint values satisfy "
                    r"$f(a) f(b) < 0$, the intermediate value theorem guarantees a root "
                    r"$x^* \in (a, b)$. Each halving evaluates $f$ at the midpoint $m_k$ of "
                    r"$[a_k, b_k]$ and retains the half preserving the sign change until "
                    r"$b_k - a_k \le \tau$ (where $\tau = 10^{-n}$ carries the units of $x$). "
                    r"The unknown step count $k \in \mathbb{N}$ follows directly from the "
                    r"dimensionless ratio $(b - a)/\tau$, and the estimate error "
                    r"$\lvert m_k - x^* \rvert$ (in the units of $x$) is always bounded by half "
                    r"the bracket width."
                ),
                notes={
                    r"$f \in C([a, b])$ and $f(a) f(b) < 0$ — continuity and sign change": (
                        r"$C([a, b])$ is the space of functions continuous on the closed interval "
                        r"$[a, b]$; no derivative is needed. The strict inequality $f(a) f(b) < 0$ "
                        r"means the endpoints have opposite signs, forcing at least one root into "
                        r"the open interval $(a, b)$."
                    ),
                    r"$[a_k, b_k]$ and $f(a_k) f(b_k) \le 0$ — nested brackets": (
                        r"The brackets form a nested chain $[a, b] = [a_0, b_0] \supset [a_1, b_1] \supset \dots$ "
                        r"whose widths halve every step. Using $\le 0$ rather than $< 0$ handles "
                        r"the edge case where a midpoint lands exactly on a root, giving "
                        r"$f(a_k) f(b_k) = 0$."
                    ),
                    r"$m_k$ vs $\lvert m_k - x^* \rvert$ — midpoint estimate vs error bound": (
                        r"Because both $x^*$ and the midpoint $m_k = (a_k + b_k)/2$ lie inside "
                        r"$[a_k, b_k]$, $\lvert m_k - x^* \rvert$ is at most $(b_k - a_k)/2$. "
                        r"The true error $\lvert m_k - x^* \rvert$ can jump up on an individual "
                        r"step even though the half-width bound shrinks strictly."
                    ),
                    r"$\tau$ and $k$ — width tolerance and step count": (
                        r"$\tau > 0$ bounds the bracket width $b_k - a_k$ in the units of $x$, "
                        r"not the function value $\lvert f(m_k) \rvert$. Because every step halves "
                        r"the width independently of $f$, the integer $k$ is known before running "
                        r"a single iteration."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            tol_exp,
        ]
    )
    return (tol_exp,)


@app.cell
def _(alt, bisect_path, learn, math, mo, pl, tol_exp):
    _tau = 10.0 ** -tol_exp.value
    _k = math.ceil(math.log2(1 / _tau))
    _rows = bisect_path(lambda x: x * x - 2, 1.0, 2.0, _k + 1)
    _err = [abs(m - math.sqrt(2)) for *_, m in _rows]
    _ratios = [b / a for a, b in zip(_err, _err[1:]) if a > 1e-15 and b > 1e-15]
    _a, _b, _m = _rows[-1]
    _long = pl.DataFrame(
        {
            "step": list(range(len(_rows))) * 2,
            "value": [(b - a) / 2 for a, b, _ in _rows] + _err,
            "series": ["bound: half the bracket"] * len(_rows) + ["|midpoint − √2|"] * len(_rows),
        }
    ).filter(pl.col("value") > 0)
    _chart = (
        alt.Chart(_long)
        .mark_line(point=True)
        .encode(
            x=alt.X("step:Q", title="halvings k"),
            y=alt.Y("value:Q", scale=alt.Scale(type="log"), title="error"),
            color="series:N",
        )
    )
    mo.vstack(
        [
            mo.md(
                f"$\\tau = 10^{{-{tol_exp.value}}}$ needs $k = {_k}$ halvings. They leave the "
                f"bracket $[{_a:.16f},\\ {_b:.16f}]$ of width {_b - _a:.2e}; its midpoint is "
                f"{abs(_m - math.sqrt(2)):.1e} from $\\sqrt2$.\n\n"
                f"The error itself is not monotone: {_err[0]:.3f} at step 0, {_err[1]:.3f} at "
                f"step 1. The ratio of successive errors, M01's raw material, wanders from "
                f"{min(_ratios):.3f} to {max(_ratios):.1f} over this run. Only the bound halves "
                "cleanly, so bisection's order is read from the bound: 1, with ratio $\\tfrac12$."
            ),
            learn.style(_chart),
        ]
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m02", 1))


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            ## 2. Newton: the tangent, and a squared error
            """),
            learn.setting(
                r"Given $f \in C^2(\mathbb{R})$ with a simple root $x^*$ ($f(x^*) = 0$, "
                r"$f'(x^*) \ne 0$) and a start $x_0 \in \mathbb{R}$, find iterates "
                r"$(x_k)_{k \in \mathbb{N}} \subset \mathbb{R}$ with $x_k \to x^*$, and the order "
                r"$p$ and constant $C$ such that $\lvert e_{k+1} \rvert \approx C \lvert e_k \rvert^p$.",
                ("f", "C^2(\\mathbb{R})", "the function whose root we seek; here $x^2 - 2$"),
                ("f'", "C^1(\\mathbb{R})", "its derivative; here $2x$"),
                ("x^*", "\\mathbb{R}", "the simple root; here $\\sqrt2$"),
                ("x_k", "\\mathbb{R}", "the $k$-th iterate; $x_0 = 1$"),
                ("k", "\\mathbb{N}", "the iteration index"),
                ("e_k", "\\mathbb{R}", "the error $x_k - x^*$"),
                ("\\xi", "\\mathbb{R}", "a point between $x_k$ and $x^*$, from Taylor's theorem"),
                ("p", "(0, \\infty)", "the order (an unknown)"),
                ("C", "[0, \\infty)", "the asymptotic constant (an unknown)"),
                ("s_k", "[0, \\infty)", "the step $\\lvert x_{k+1} - x_k \\rvert$, a stand-in for $\\lvert e_k \\rvert$"),
                ("\\delta", "\\mathbb{R}", "the relative error in the derivative: the solver uses $(1 + \\delta) f'$"),
                connects=(
                    r"Given $f \in C^2(\mathbb{R})$, its derivative $f' \in C^1(\mathbb{R})$, "
                    r"and a starting value $x_0 \in \mathbb{R}$, each iterate $x_k$ produces "
                    r"$x_{k+1}$ from the zero of the tangent line at $(x_k, f(x_k))$, generating "
                    r"errors $e_k = x_k - x^*$ in the units of $x$. Taylor's theorem at $x_k$ "
                    r"with remainder point $\xi$ between $x_k$ and $x^*$ links $e_{k+1}$ to $e_k$ "
                    r"and determines the unknown order $p$ and asymptotic constant $C$ in "
                    r"$\lvert e_{k+1} \rvert \approx C \lvert e_k \rvert^p$. When $x^*$ is unknown, "
                    r"the observable step $s_k = \lvert x_{k+1} - x_k \rvert$ stands in for "
                    r"$\lvert e_k \rvert$, and the dimensionless perturbation $\delta$ tests how "
                    r"an inexact derivative affects that rate."
                ),
                notes={
                    r"$x^*$ — simple root ($f(x^*) = 0$, $f'(x^*) \ne 0$)": (
                        r"A root is simple when the graph crosses the axis with non-zero slope, "
                        r"so $f'(x^*) \ne 0$. Requiring $f \in C^2(\mathbb{R})$ keeps $f'$ and "
                        r"$f''$ continuous near $x^*$, ensuring division by $f'(x_k)$ stays "
                        r"well-defined close to the root."
                    ),
                    r"$e_k$ vs $s_k$ — true error vs observable step": (
                        r"$e_k = x_k - x^*$ is signed and requires knowing $x^*$, whereas "
                        r"$s_k = \lvert x_{k+1} - x_k \rvert$ is non-negative and computed purely "
                        r"from consecutive iterates. Both share the units of $x$, and $s_k$ "
                        r"replaces $\lvert e_k \rvert$ when measuring $p$ without an exact root."
                    ),
                    r"$\xi$ — Taylor remainder point": (
                        r"$\xi$ is an unspecified real number strictly between $x_k$ and $x^*$ "
                        r"supplied by Taylor's theorem, and it changes at every step $k$. Only "
                        r"the fact that $\xi \to x^*$ as $x_k \to x^*$ is needed."
                    ),
                    r"$p$ and $C$ — iteration order and asymptotic constant": (
                        r"Unlike M01 §3's step-size error $C h^p$, here error decays from one "
                        r"iterate to the next via $\lvert e_{k+1} \rvert \approx C \lvert e_k \rvert^p$. "
                        r"The order $p > 0$ is dimensionless, while $C$ carries units of $x^{1-p}$ "
                        r"so both sides have the units of $x$."
                    ),
                    r"$\delta$ — relative error in $f'$": (
                        r"$\delta$ is dimensionless and models replacing $f'(x_k)$ with "
                        r"$(1 + \delta) f'(x_k)$, as from a finite-difference derivative or a "
                        r"coding slip. Setting $\delta = 0$ recovers exact Newton; $\delta = -1$ "
                        r"would zero out the denominator."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
        ]
    )


@app.cell
def _(
    alt,
    bisect_path,
    fmt,
    learn,
    math,
    mo,
    newton_path,
    orders,
    pl,
    race_pred,
    race_q,
    to_zero,
):
    _root = math.sqrt(2)
    _xs = newton_path(lambda x: x * x - 2, lambda x: 2 * x, 1.0, 7)
    _e = [abs(x - _root) for x in _xs]
    _s = [abs(b - a) for a, b in zip(_xs, _xs[1:])]
    _ratio = [None] + [b / a**2 if min(a, b) > 1e-14 else None for a, b in zip(_e, _e[1:])]
    _p_err = orders(_e)
    _p_step = orders(_s) + [None]
    _newton_table = [
        {
            "k": k,
            "x_k": f"{x:.15f}",
            "e_k": f"{e:.2e}",
            "e_k / e_(k-1)^2": fmt(r, ".4f"),
            "order from errors": fmt(p, ".3f"),
            "order from steps": fmt(q, ".3f"),
        }
        for k, (x, e, r, p, q) in enumerate(zip(_xs, _e, _ratio, _p_err, _p_step))
    ]
    _bis = [abs(m - _root) for *_, m in bisect_path(lambda x: x * x - 2, 1.0, 2.0, 52)]
    _race = pl.DataFrame(
        {
            "step": list(range(len(_bis))) + list(range(len(to_zero(_e)))),
            "error": _bis + to_zero(_e),
            "method": ["bisection"] * len(_bis) + ["Newton"] * len(to_zero(_e)),
        }
    ).filter(pl.col("error") > 0)
    _chart = (
        alt.Chart(_race)
        .mark_line(point=True)
        .encode(
            x=alt.X("step:Q", title="step k"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|x_k − √2|"),
            color="method:N",
        )
    )
    _first = next(k for k, e in enumerate(_e) if e < 1e-15)
    learn.reveal(
        race_q,
        race_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.ui.table(_newton_table, selection=None, page_size=15),
                mo.md(
                    f"Newton is within $10^{{-15}}$ after **{_first} steps**. After the first row, "
                    "taken from a distant start, the ratio column climbs to the predicted "
                    f"$1/(2\\sqrt2) = {1 / (2 * _root):.4f}$ from below: $\\xi$ is still "
                    "travelling towards the root on the early steps. The observed "
                    "order reads 2 within three rows, and the order from steps agrees with no "
                    "root in hand. The last rows sit on the round-off floor (M01 §5): an error of "
                    "0 or one spacing, where an order means nothing; the chart stops a run at its "
                    "first exact zero, which a log axis cannot show. Bisection's points scatter "
                    "under §1's bound, which falls by a factor of 2 per step."
                ),
            ]
        ),
    )


@app.cell
def _(mo):
    delta = mo.ui.dropdown(
        {
            "0 (exact)": 0.0,
            "1e-8 (a good forward difference)": 1e-8,
            "1e-3": 1e-3,
            "0.1": 0.1,
            "1 (f′ doubled)": 1.0,
        },
        value="0.1",
        label="relative error δ in f′",
    )
    mo.vstack(
        [
            mo.md(r"""
            **A derivative that is slightly wrong.** Multiply $f'$ by $(1 + \delta)$, as a coding
            slip or a difference quotient does. Near the root $f(x_k) \approx f'(x^*)\, e_k$, so the
            step removes $e_k / (1 + \delta)$ and leaves

            $$
            e_{k+1} \approx \frac{\delta}{1 + \delta}\, e_k .
            $$

            The order falls to 1. The limit does not move: the step is still zero only where
            $f$ is. Choose $\delta$ and watch the ratio column settle.
            """),
            delta,
        ]
    )
    return (delta,)


@app.cell
def _(delta, fmt, math, mo, newton_path, orders):
    _root = math.sqrt(2)
    _d = delta.value
    _xs = newton_path(lambda x: x * x - 2, lambda x: 2 * x * (1 + _d), 1.0, 60)
    _e = [abs(x - _root) for x in _xs]
    _ratio = [None] + [b / a if a > 0 else None for a, b in zip(_e, _e[1:])]
    _p = orders(_e)
    _visible = [(k, r) for k, (r, e) in enumerate(zip(_ratio, _e)) if k < 12 and r is not None and e > 1e-13]
    _rows = [
        {"k": k, "e_k": f"{e:.2e}", "e_k / e_(k-1)": fmt(r, ".4f"), "observed order": fmt(p, ".3f")}
        for k, (e, r, p) in enumerate(zip(_e, _ratio, _p))
        if k < 12
    ]
    mo.vstack(
        [
            mo.ui.table(_rows, selection=None, page_size=15),
            mo.md(
                f"Predicted ratio $\\delta/(1+\\delta) = {_d / (1 + _d):.3g}$; the last ratio "
                f"above $10^{{-13}}$ in the table, row {_visible[-1][0]}, is {_visible[-1][1]:.4f}. A factor near $10^{{-8}}$ is too small "
                "to see before the floor, which is why a difference-quotient Jacobian is usually "
                "harmless. A factor of 0.1 is a linear method dressed as Newton."
                if _visible
                else "No step stayed above $10^{-13}$."
            ),
        ]
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m02", 2))


@app.cell
def _(learn, mo):
    basin_q = learn.Question(
        prompt=(
            "Newton on $f(x) = x^3 - x$ (roots $-1$, $0$, $1$) starts at $x_0 = 0.5$, halfway "
            "between the roots 0 and 1. It converges to"
        ),
        options={
            "the root at 0": (
                "Nearest is not what decides it. The tangent at 0.5 is shallow, so its crossing "
                "is far from 0.5."
            ),
            "the root at −1": (
                "$f(0.5) = -0.375$, $f'(0.5) = -0.25$, so the step is $-1.5$ and lands exactly on "
                "$-1$. The basin of $-1$ reaches across the other two roots."
            ),
            "the root at 1": (
                "Moving towards the root on the side the curve bends away from is intuition for "
                "a convex curve. Here $f'(0.5) < 0$ and the step goes left."
            ),
            "none: it cycles or diverges": (
                "Some starts do: near $\\pm 1/\\sqrt5$ Newton maps $x$ to $-x$. From 0.5 it lands "
                "on a root in one step."
            ),
        },
        answer="the root at −1",
        revisit="m02 §3",
    )
    basin_pred = learn.predict(basin_q)
    mo.vstack(
        [
            mo.md(r"""
            ## 3. Far from the root: basins, cycles and divergence
            """),
            learn.setting(
                r"Given a differentiable $f : \mathbb{R} \to \mathbb{R}$ with roots "
                r"$Z = f^{-1}(0)$, and a start $x_0 \in \mathbb{R}$, find whether the Newton "
                r"sequence $x_{k+1} = N(x_k)$ converges, and to which root; that is, find the basin "
                r"$B(r) = \{x_0 \in \mathbb{R} : x_k \to r\}$ of each $r \in Z$.",
                ("f", "\\mathbb{R} \\to \\mathbb{R}", "here $x^3 - x$; later $x^3 - 2x + 2$ and $\\arctan x$"),
                ("Z", "\\subset \\mathbb{R}", "the roots of $f$; for $x^3 - x$, $\\{-1, 0, 1\\}$"),
                ("N", "\\{x : f'(x) \\ne 0\\} \\to \\mathbb{R}", "the Newton map $x - f(x)/f'(x)$"),
                ("x_0", "[-2, 2]", "the start; the slider sets it"),
                ("x_k", "\\mathbb{R}", "the $k$-th iterate, $N$ applied $k$ times to $x_0$"),
                ("B(r)", "\\subset \\mathbb{R}", "the basin of attraction of the root $r$ (the unknown)"),
                ("x_c", "(1, 2)", "for $\\arctan x$: the start that $N$ maps to $-x_c$"),
                connects=(
                    r"A differentiable map $f : \mathbb{R} \to \mathbb{R}$ defines both its zero "
                    r"set $Z = f^{-1}(0)$ and the Newton iteration map $N(x) = x - f(x)/f'(x)$ "
                    r"wherever $f'(x) \ne 0$. Choosing a start $x_0 \in [-2, 2]$ and applying $N$ "
                    r"repeatedly generates the sequence $x_k = N^k(x_0)$ in the units of $x$. "
                    r"Classifying starts by their limit divides $\mathbb{R}$ into the unknown "
                    r"basins of attraction $B(r)$ for each $r \in Z$, alongside starts that hit "
                    r"$f'(x) = 0$, cycle (such as $\pm x_c$ for $\arctan x$), or diverge."
                ),
                notes={
                    r"$Z = f^{-1}(0)$ — zero set (pre-image of $0$)": (
                        r"$f^{-1}(0)$ means the pre-image $\{x \in \mathbb{R} : f(x) = 0\}$, not "
                        r"an inverse function of $f$. Every root $r \in Z$ with $f'(r) \ne 0$ is "
                        r"a fixed point of $N$, because $N(r) = r - 0/f'(r) = r$."
                    ),
                    r"$N : \{x : f'(x) \ne 0\} \to \mathbb{R}$ — the Newton map and its domain": (
                        r"$N$ is undefined at stationary points where $f'(x) = 0$, because a "
                        r"horizontal tangent never meets the axis. Iterating $N$ composes it with "
                        r"itself ($x_1 = N(x_0)$, $x_2 = N(N(x_0))$, …) as long as no iterate "
                        r"lands where $f' = 0$."
                    ),
                    r"$B(r)$ — basin of attraction": (
                        r"For each root $r \in Z$, $B(r)$ collects every start $x_0 \in \mathbb{R}$ "
                        r"whose iterates $x_k$ converge to $r$. Basins of distinct roots cannot "
                        r"overlap, and their union need not cover all of $\mathbb{R}$ because "
                        r"some starts fail to converge."
                    ),
                    r"$x_c$ — symmetric 2-cycle threshold for $\arctan x$": (
                        r"For the odd function $f(x) = \arctan x$, $x_c \in (1, 2)$ is the "
                        r"positive start satisfying $N(x_c) = -x_c$; by symmetry $N(-x_c) = x_c$, "
                        r"so starting at $x_c$ bounces between $x_c$ and $-x_c$ forever. It marks "
                        r"a boundary between different long-term behaviours of $N$ on $\arctan x$."
                    ),
                },
            ),
            mo.md(r"""
            §2's rate is local: it needs $x_k$ and $\xi$ near $x^*$. Far away the tangent can
            point anywhere. Take $f(x) = x^3 - x$, with roots $-1$, 0 and 1. Each root has a
            **basin of attraction**, the set of starts from which Newton reaches it.
            """),
            basin_pred,
        ]
    )
    return basin_pred, basin_q


@app.cell
def _(alt, basin_pred, basin_q, learn, math, mo, newton_path, np, pl):
    _f = lambda x: x**3 - x
    _df = lambda x: 3 * x * x - 1
    _starts = np.linspace(-2, 2, 801)
    _landed = []
    for _x0 in _starts:
        _end = newton_path(_f, _df, float(_x0), 60)[-1]
        _landed.append(f"{round(_end):d}" if abs(_f(_end)) < 1e-10 else "none")
    _strip = pl.DataFrame({"x": _starts, "y": [-2.6] * len(_starts), "root reached": _landed})
    _grid = np.linspace(-2, 2, 201)
    _curve = pl.DataFrame({"x": _grid, "f(x)": _grid**3 - _grid}).filter(pl.col("f(x)").abs() <= 3)
    _chart = alt.Chart(_curve).mark_line(color="#9c9c9c").encode(
        x=alt.X("x:Q", title="start x0"),
        y=alt.Y("f(x):Q", scale=alt.Scale(domain=[-3, 3]), title="f(x) = x³ − x"),
    ) + alt.Chart(_strip).mark_tick(thickness=2, size=24).encode(
        x="x:Q", y="y:Q", color=alt.Color("root reached:N", sort=["-1", "0", "1"])
    )
    _counts = {r: _landed.count(r) for r in ("-1", "0", "1", "none")}
    learn.reveal(
        basin_q,
        basin_pred.value,
        mo.vstack(
            [
                learn.style(_chart, height=300),
                mo.md(
                    f"The strip colours each of {len(_starts)} starts by the root it reaches: "
                    f"{_counts['-1']} reach $-1$, {_counts['0']} reach 0, {_counts['1']} reach 1, "
                    f"{_counts['none']} none. Between $1/\\sqrt5 \\approx {1 / math.sqrt(5):.3f}$, "
                    "where Newton maps $x$ to $-x$ (a 2-cycle), and "
                    f"$1/\\sqrt3 \\approx {1 / math.sqrt(3):.3f}$, where $f' = 0$, the basins "
                    "interleave in ever thinner bands, and the same happens on the negative side. "
                    "A start there is a coin toss."
                ),
            ]
        ),
    )


@app.cell
def _(mo):
    x_start = mo.ui.slider(-2.0, 2.0, value=0.55, step=0.01, label="start x0 for x³ − x")
    x_start
    return (x_start,)


@app.cell
def _(mo, newton_path, x_start):
    _xs = newton_path(lambda x: x**3 - x, lambda x: 3 * x * x - 1, x_start.value, 12)
    mo.ui.table(
        [{"k": k, "x_k": f"{x:.10f}", "f(x_k)": f"{x**3 - x:.2e}"} for k, x in enumerate(_xs)],
        selection=None,
        page_size=15,
    )


@app.cell
def _(bisect_path, learn, math, mo, newton_path, optimize):
    _cycle = newton_path(lambda x: x**3 - 2 * x + 2, lambda x: 3 * x * x - 2, 0.0, 5)
    _real = optimize.brentq(lambda x: x**3 - 2 * x + 2, -3.0, 0.0)
    _g = lambda x: 2 * x - (1 + x * x) * math.atan(x)
    _xc = bisect_path(_g, 1.0, 2.0, 50)[-1][2]
    _run = newton_path(math.atan, lambda x: 1 / (1 + x * x), 1.5, 5)
    mo.vstack(
        [
            mo.md(
                "**Cycles and divergence.** Newton on $x^3 - 2x + 2$ from 0 visits "
                + ", ".join(f"{x:g}" for x in _cycle)
                + f": a 2-cycle that never converges, though a real root lies at {_real:.4f}.\n\n"
                "Newton on $\\arctan x$ maps $x \\mapsto x - (1 + x^2) \\arctan x$. A start that "
                "maps to its own negative bounces for ever; it solves $2x = (1 + x^2) \\arctan x$, "
                f"and bisection (§1) on $[1, 2]$ gives $x_c = {_xc:.7f}$. Inside $x_c$ the iterates "
                "shrink; outside they grow. From 1.5: "
                + ", ".join(f"{x:.4g}" for x in _run)
                + ". The residual $|\\arctan x_k|$ climbs towards $\\pi/2$ the whole time, which "
                "is the warning sign §6 acts on."
            ),
            learn.breaks(learn.bank.breaks("m02", 3)),
        ]
    )


@app.cell
def _(learn, mo):
    mult_q = learn.Question(
        prompt=(
            "Newton on $f(x) = (x - 1)^2 (x + 2)$ from $x_0 = 2$. Close to the double root at 1, "
            "each step multiplies the error by about"
        ),
        options={
            "1/4": (
                "That would need a factor $(m-1)/m$ with $m = 4/3$. Multiplicity is a whole "
                "number; for $m = 2$ the factor is $\\tfrac12$."
            ),
            "a factor that shrinks with the error, as at any root": (
                "That is the simple-root result, which divides by $f'(x^*)$. Here "
                "$f'(1) = 0$, and the squared-error argument fails."
            ),
            "1/2": (
                "$f/f' \\approx e_k/2$ at a double root, so each step removes half the error: "
                "linear convergence with ratio $(m-1)/m = \\tfrac12$."
            ),
        },
        answer="1/2",
        revisit="m02 §4",
    )
    mult_pred = learn.predict(mult_q)
    mo.vstack(
        [
            mo.md(r"""
            ## 4. Multiple roots: Newton goes linear
            """),
            learn.setting(
                r"Given $f(x) = (x - x^*)^m g(x)$ with $g$ smooth, $g(x^*) \ne 0$ and $m \ge 1$ "
                r"(a multiple root when $m \ge 2$), "
                r"and Newton's iterates $x_k$ from $x_0$, find how $e_{k+1}$ depends on $e_k$ near "
                r"$x^*$, and the limiting ratio $\rho$ where one exists.",
                ("f", "C^\\infty(\\mathbb{R})", "here $(x - 1)^m (x + 2)$"),
                ("x^*", "\\mathbb{R}", "the multiple root; here $1$"),
                ("m", "\\{1, 2, 3, 4\\}", "the multiplicity of $x^*$; the slider sets it"),
                ("g", "C^\\infty(\\mathbb{R})", "the factor left after removing $(x - x^*)^m$; here $x + 2$"),
                ("x_k", "\\mathbb{R}", "the $k$-th iterate; $x_0 = 2$"),
                ("e_k", "\\mathbb{R}", "the error $x_k - x^*$"),
                ("\\rho", "[0, 1]", "the limit of $\\lvert e_{k+1} \\rvert / \\lvert e_k \\rvert$ (the unknown)"),
                ("\\epsilon", "\\mathbb{F}", "machine epsilon, $2^{-52}$, for the floor in the reveal"),
                connects=(
                    r"Factoring $f \in C^\infty(\mathbb{R})$ near a root $x^*$ as "
                    r"$f(x) = (x - x^*)^m g(x)$ with $g(x^*) \ne 0$ separates the integer "
                    r"multiplicity $m$ from the non-vanishing smooth factor $g$. Running Newton "
                    r"from $x_0 = 2$ generates iterates $x_k$ and errors $e_k = x_k - x^*$ (in the "
                    r"units of $x$), whose dimensionless ratios $\lvert e_{k+1} \rvert / \lvert e_k \rvert$ "
                    r"determine the unknown limiting ratio $\rho \in [0, 1]$. Comparing exact "
                    r"behaviour against double-precision evaluation then shows how machine "
                    r"epsilon $\epsilon$ limits how close $x_k$ can get to $x^*$."
                ),
                notes={
                    r"$m$ and $g$ — multiplicity and the non-vanishing factor": (
                        r"$m \in \{1, 2, 3, 4\}$ is the highest power of $(x - x^*)$ dividing "
                        r"$f(x)$, and $g(x^*) \ne 0$ ensures no extra factor of $(x - x^*)$ is "
                        r"hidden inside $g$. When $m = 1$ the root is simple ($f'(x^*) \ne 0$); "
                        r"when $m \ge 2$ both $f(x^*)$ and $f'(x^*)$ vanish."
                    ),
                    r"$C^\infty(\mathbb{R})$ — infinitely differentiable functions": (
                        r"Polynomials such as $(x - 1)^m (x + 2)$ have continuous derivatives of "
                        r"all orders on $\mathbb{R}$, placing $f$ and $g$ in $C^\infty(\mathbb{R})$. "
                        r"This guarantees every derivative needed around $x^*$ exists and is continuous."
                    ),
                    r"$\rho \in [0, 1]$ — limiting error ratio": (
                        r"$\rho = \lim_{k \to \infty} \lvert e_{k+1} \rvert / \lvert e_k \rvert$ "
                        r"is dimensionless. A limit $\rho = 0$ means the step-to-step reduction "
                        r"factor shrinks to zero with the error (as at §2's simple root), whereas "
                        r"$0 < \rho < 1$ means each step multiplies the error by a constant factor $\rho$."
                    ),
                    r"$\epsilon$ — floating-point floor near a multiple root": (
                        r"Although the iterates are analysed in $\mathbb{R}$, evaluating an "
                        r"expanded polynomial in doubles $\mathbb{F}$ adds rounding errors of "
                        r"size proportional to $\epsilon$. Because $(x - x^*)^m$ flattens near "
                        r"$x^*$, rounding noise can swamp $f(x)$ well before $\lvert e_k \rvert$ "
                        r"reaches $\epsilon$."
                    ),
                },
            ),
            mo.md(r"""
            §2 divided by $f'(x^*)$. At a root where the curve touches the axis instead of
            crossing it, $f'(x^*) = 0$ too. Take $f(x) = (x-1)^2(x+2)$, which touches zero at 1.
            """),
            learn.figure("nb-m02-newton", height="520px"),
            mult_pred,
        ]
    )
    return mult_pred, mult_q


@app.cell
def _(mo):
    mult = mo.ui.slider(1, 4, value=2, step=1, label="multiplicity m in f(x) = (x − 1)^m (x + 2)")
    mult
    return (mult,)


@app.cell
def _(alt, learn, math, mo, mult, mult_pred, mult_q, newton_path, pl):
    _m = mult.value
    _f = lambda x: (x - 1) ** _m * (x + 2)
    _df = lambda x: _m * (x - 1) ** (_m - 1) * (x + 2) + (x - 1) ** _m
    _plain = [abs(x - 1) for x in newton_path(_f, _df, 2.0, 80)]
    _fixed = [abs(x - 1) for x in newton_path(_f, _df, 2.0, 80, alpha=_m)]
    _runs = pl.DataFrame(
        {
            "step": list(range(len(_plain))) + list(range(len(_fixed))),
            "error": _plain + _fixed,
            "step rule": ["Newton, f/f′"] * len(_plain) + [f"modified, {_m} f/f′"] * len(_fixed),
        }
    ).filter(pl.col("error") > 0)
    _chart = (
        alt.Chart(_runs)
        .mark_line(point=True)
        .encode(
            x=alt.X("step:Q", title="step k"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|x_k − 1|"),
            color="step rule:N",
        )
    )
    _ratios = [b / a for a, b in zip(_plain, _plain[1:]) if b > 1e-12 and a > 0]
    _expanded = newton_path(lambda x: x**3 - 3 * x + 2, lambda x: 3 * x * x - 3, 2.0, 100)
    _eps = 2.0**-52
    learn.reveal(
        mult_q,
        mult_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md(
                    f"With $m = {_m}$ the last ratio $e_{{k+1}}/e_k$ above $10^{{-12}}$ is "
                    f"**{_ratios[-1]:.4f}**, against $(m-1)/m = {(_m - 1) / _m:.4f}$. The "
                    f"modified step $m f/f'$ reaches {min(_fixed):.1e} in {len(_fixed) - 1} steps.\n\n"
                    "**How close can you get?** Written as $x^3 - 3x + 2$, the same $m = 2$ "
                    f"function evaluates to exactly 0 at $x = {_expanded[-1]:.12f}$, "
                    f"{abs(_expanded[-1] - 1):.1e} from the root, and Newton stops there after "
                    f"{len(_expanded) - 1} steps. Near a double root $f \\approx 3e^2$, while the "
                    "sum $x^3 - 3x + 2$ cancels terms of size about 2 and carries a rounding "
                    "error of a few $\\epsilon$ (M01 §2). Once $3e^2$ is below that, the computed "
                    f"$f$ is noise: $e \\lesssim \\sqrt{{\\epsilon}}$, about {math.sqrt(_eps):.1e}. "
                    "The factored form has no cancellation, which is why it keeps converging."
                    if _ratios
                    else f"With $m = {_m}$ the error is below $10^{{-12}}$ almost at once."
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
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
            """),
            learn.breaks(learn.bank.breaks("m02", 4)),
        ]
    )


@app.cell
def _(learn, mo):
    secant_q = learn.Question(
        prompt=(
            "The secant method replaces $f'(x_k)$ by the slope through the last two iterates. "
            "On $x^2 - 2$ its observed order settles near"
        ),
        options={
            "1, since the slope is only approximate": (
                "An approximate slope costs order only if its error stays fixed, as in §2's "
                "$\\delta$. The secant slope improves as the iterates close in."
            ),
            "2, as for Newton": (
                "The secant slope lags one step behind the tangent, so the new error is "
                "$e_k e_{k-1}$, not $e_k^2$."
            ),
            "1.6": (
                "$e_{k+1} \\approx C e_k e_{k-1}$ gives $p = 1 + 1/p$, the golden ratio "
                "$(1+\\sqrt5)/2 \\approx 1.618$."
            ),
        },
        answer="1.6",
        revisit="m02 §5",
    )
    secant_pred = learn.predict(secant_q)
    mo.vstack(
        [
            mo.md(r"""
            ## 5. The secant method: no derivative
            """),
            learn.setting(
                r"Given $f \in C^2(\mathbb{R})$ with a simple root $x^*$ and two starts "
                r"$x_0, x_1$, using values of $f$ only, find iterates $x_k \to x^*$, the order "
                r"$p$ of the iteration, and which of it and Newton reaches a given error with less "
                r"work $W$.",
                ("f", "C^2(\\mathbb{R})", "here $x^2 - 2$"),
                ("x^*", "\\mathbb{R}", "the simple root; here $\\sqrt2$"),
                ("x_0, x_1", "\\mathbb{R}", "the two starts; here $1$ and $2$"),
                ("x_k", "\\mathbb{R}", "the $k$-th iterate"),
                ("e_k", "\\mathbb{R}", "the error $x_k - x^*$"),
                ("p", "(0, \\infty)", "the observed order (the unknown)"),
                ("c", "[0, 2]", "the cost of one $f'$, in evaluations of $f$; the slider sets it"),
                ("W", "[0, \\infty)", "the work so far, in evaluations of $f$"),
                ("[a, b]", "\\subset \\mathbb{R}", "a bracket with $f(a) f(b) < 0$, for Brent's method; here $[1, 2]$"),
                connects=(
                    r"Using only values of $f \in C^2(\mathbb{R})$ and two starts "
                    r"$x_0, x_1 \in \mathbb{R}$, the secant rule constructs $x_{k+1}$ from the "
                    r"line through $(x_{k-1}, f(x_{k-1}))$ and $(x_k, f(x_k))$, producing errors "
                    r"$e_k = x_k - x^*$ in the units of $x$. Those errors give the unknown "
                    r"dimensionless order $p$ and let us plot error against work $W$ (measured "
                    r"in evaluations of $f$), with the slider $c$ pricing one Newton derivative "
                    r"$f'$ relative to $f$. Pairing a sign-change bracket $[a, b]$ with "
                    r"derivative-free interpolation then leads to Brent's method."
                ),
                notes={
                    r"$x_0, x_1$ — why two starts are needed": (
                        r"Replacing $f'(x_k)$ with the secant slope "
                        r"$(f(x_k) - f(x_{k-1})) / (x_k - x_{k-1})$ needs two distinct starts "
                        r"$x_0 \ne x_1$ with $f(x_0) \ne f(x_1)$ before the first step. Unlike "
                        r"bisection's $[a, b]$, $x_0$ and $x_1$ do not have to bracket the root."
                    ),
                    r"$c$ and $W$ — relative derivative cost and total work": (
                        r"Both $c$ and $W$ are measured in units of one evaluation of $f$, "
                        r"putting methods with different step costs on a common axis. Each secant "
                        r"step reuses $f(x_{k-1})$ and adds $1$ to $W$, whereas each Newton step "
                        r"computes both $f$ and $f'$ and adds $1 + c$."
                    ),
                    r"$p$ — observed order of the secant iteration": (
                        r"As in §2, $p > 0$ is dimensionless and estimated from three successive "
                        r"errors by $\log(\lvert e_{k+1} \rvert / \lvert e_k \rvert) / \log(\lvert e_k \rvert / \lvert e_{k-1} \rvert)$. "
                        r"It measures convergence speed per iteration, before weighting by work $W$."
                    ),
                    r"$[a, b]$ — sign-change bracket for Brent's method": (
                        r"Plain secant iterates can wander off without a bracket, just like plain "
                        r"Newton. Brent's method starts from $[a, b]$ with $f(a) f(b) < 0$ (as in "
                        r"§1) so every step stays inside a shrinking enclosure of $x^*$."
                    ),
                },
            ),
            mo.md(r"""
            Newton needs $f'$. Replace it by the slope of the line through the last two iterates:

            $$
            x_{k+1} = x_k - f(x_k)\, \frac{x_k - x_{k-1}}{f(x_k) - f(x_{k-1})}.
            $$

            Each step costs one new evaluation of $f$ and no derivative. Start from $x_0 = 1$,
            $x_1 = 2$.
            """),
            secant_pred,
        ]
    )
    return secant_pred, secant_q


@app.cell
def _(mo):
    cost = mo.ui.slider(0.0, 2.0, value=1.0, step=0.05, label="cost of f′ relative to f, c =")
    mo.vstack(
        [
            mo.md(
                "Per step Newton costs one $f$ and one $f'$; count an $f'$ as $c$ evaluations "
                "of $f$. The chart in the reveal plots error against total work."
            ),
            cost,
        ]
    )
    return (cost,)


@app.cell
def _(
    alt,
    cost,
    fmt,
    learn,
    math,
    mo,
    newton_path,
    orders,
    pl,
    secant_path,
    secant_pred,
    secant_q,
    to_zero,
):
    _root = math.sqrt(2)
    _sec = [abs(x - _root) for x in secant_path(lambda x: x * x - 2, 1.0, 2.0, 8)]
    _new = [abs(x - _root) for x in newton_path(lambda x: x * x - 2, lambda x: 2 * x, 1.0, 6)]
    _p = orders(_sec)
    _rows = [
        {"k": k, "e_k": f"{e:.2e}", "observed order": fmt(p, ".3f")} for k, (e, p) in enumerate(zip(_sec, _p))
    ]
    _c = cost.value
    _sec, _new = to_zero(_sec), to_zero(_new)
    _work = pl.DataFrame(
        {
            "evaluations": [float(k + 1) for k in range(len(_sec))] + [(1 + _c) * (k + 1) for k in range(len(_new))],
            "error": _sec + _new,
            "method": ["secant"] * len(_sec) + ["Newton"] * len(_new),
        }
    ).filter(pl.col("error") > 0)
    _chart = (
        alt.Chart(_work)
        .mark_line(point=True)
        .encode(
            x=alt.X("evaluations:Q", title="work, in evaluations of f"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|x − √2|"),
            color="method:N",
        )
    )
    _phi = (1 + math.sqrt(5)) / 2
    _cut = math.log(2) / math.log(_phi) - 1
    learn.reveal(
        secant_q,
        secant_pred.value,
        mo.vstack(
            [
                mo.ui.table(_rows, selection=None, page_size=15),
                mo.md(
                    r"""
                    The first two orders are pre-asymptotic ($x_1 = 2$ is further from the root
                    than $x_0$); then they swing about $1.618$ until the floor. The reason: the
                    same Taylor argument as §2, with the secant's slope, gives
                    $e_{k+1} \approx \frac{f''}{2f'}\, e_k e_{k-1}$. Put $e_{k+1} \approx A e_k^p$
                    and $e_{k-1} \approx (e_k / A)^{1/p}$; matching powers of $e_k$ gives
                    $p = 1 + 1/p$, so $p^2 = p + 1$ and $p = (1 + \sqrt5)/2$.
                    """
                ),
                learn.style(_chart),
                mo.md(
                    f"**Order per unit of work.** One Newton step multiplies the digits by 2 for "
                    f"$1 + c$ evaluations, so per evaluation by $2^{{1/(1+c)}} = "
                    f"{2 ** (1 / (1 + _c)):.3f}$; the secant method multiplies them by "
                    f"$\\varphi = {_phi:.3f}$. Newton wins only when $c < \\ln 2 / \\ln \\varphi - 1 "
                    f"= {_cut:.2f}$: its derivative must cost less than about half an $f$."
                ),
            ]
        ),
    )


@app.cell
def _(learn, math, mo, optimize):
    _root, _info = optimize.brentq(lambda x: x * x - 2, 1.0, 2.0, xtol=1e-15, full_output=True)
    mo.vstack(
        [
            mo.md(
                "**Keep the bracket.** The secant method has no bracket, so a poor pair of starts "
                "can send it away just as Newton is sent. Brent's method keeps a sign-change "
                "bracket and takes a secant or inverse-quadratic step when it lands inside, "
                "bisecting otherwise: bisection's guarantee at nearly the secant's speed. "
                f"`scipy.optimize.brentq` on $[1, 2]$ with `xtol=1e-15` takes {_info.iterations} "
                f"iterations and {_info.function_calls} evaluations of $f$, error "
                f"{abs(_root - math.sqrt(2)):.1e}."
            ),
            learn.breaks(learn.bank.breaks("m02", 5)),
        ]
    )


@app.cell
def _(mo):
    atan_x0 = mo.ui.slider(0.5, 4.0, value=1.5, step=0.1, label="start x0 for arctan x")
    mo.vstack(
        [
            mo.md(r"""
            ## 6. Safeguards and stopping
            """),
            learn.setting(
                r"Given a differentiable $f : \mathbb{R} \to \mathbb{R}$ and a start $x_0$ from "
                r"which plain Newton may diverge, find step lengths $\alpha_k \in (0, 1]$ such that "
                r"$\lvert f(x_k + \alpha_k d_k) \rvert < \lvert f(x_k) \rvert$ at every step; and find "
                r"a stopping test, in tolerances $\tau_f$, $\tau_x$ and a cap $K$, that bounds the "
                r"error and not only the residual.",
                ("f", "\\mathbb{R} \\to \\mathbb{R}", "here $\\arctan x$, root $0$; then $f_s$"),
                ("x_0", "[0.5, 4]", "the start for $\\arctan x$; the slider sets it"),
                ("d_k", "\\mathbb{R}", "the Newton direction $-f(x_k)/f'(x_k)$"),
                ("\\alpha_k", "(0, 1]", "the step length; $x_{k+1} = x_k + \\alpha_k d_k$"),
                ("x_c", "(1, 2)", "§3's critical start for $\\arctan x$"),
                ("f_s", "\\mathbb{R} \\to \\mathbb{R}", "the rescaled $10^s (x^2 - 2)$, run from $x_0 = 3$"),
                ("s", "\\{-10, \\dots, 10\\}", "the scale exponent; the slider sets it"),
                ("\\tau_f", "(0, \\infty)", "the residual tolerance, in the units of $f$"),
                ("\\tau_x", "(0, \\infty)", "the relative step tolerance, dimensionless"),
                ("K", "\\mathbb{N}", "the cap on the number of steps; here $60$"),
                ("\\rho", "[0, 1)", "the ratio $\\lvert e_{k+1} \\rvert / \\lvert e_k \\rvert$ of a linearly convergent run"),
                ("r", "\\mathbb{R}^n \\to \\mathbb{R}^n", "in otkd: the residual vector, root at $r = 0$"),
                ("J,\\ \\delta", "\\mathbb{R}^{n \\times n},\\ \\mathbb{R}^n", "in otkd: the Jacobian of $r$, and the Newton step solving $J \\delta = -r$"),
                connects=(
                    r"From a start $x_0$ (including beyond §3's threshold $x_c$ for $\arctan x$), "
                    r"each step computes the Newton direction $d_k = -f(x_k)/f'(x_k)$ in the units "
                    r"of $x$ and scales it by a dimensionless step length $\alpha_k \in (0, 1]$ "
                    r"so $x_{k+1} = x_k + \alpha_k d_k$ reduces $\lvert f \rvert$; in otkd's "
                    r"vector solver, the residual $r : \mathbb{R}^n \to \mathbb{R}^n$ and its "
                    r"Jacobian $J \in \mathbb{R}^{n \times n}$ define the Newton step "
                    r"$\delta \in \mathbb{R}^n$ via $J \delta = -r$. For stopping, the rescaled "
                    r"family $f_s(x) = 10^s(x^2 - 2)$ contrasts a residual test in $\tau_f$ "
                    r"(units of $f$) against a dimensionless relative step test in $\tau_x$, both "
                    r"bounded by the step cap $K$ and adjusted by $\rho$ when convergence is linear."
                ),
                notes={
                    r"$d_k$ and $\alpha_k$ — Newton direction vs step length": (
                        r"$d_k = -f(x_k)/f'(x_k)$ is the full tangent step in the units of $x$, "
                        r"while $\alpha_k \in (0, 1]$ is a dimensionless scaling factor. Taking "
                        r"$\alpha_k = 1$ gives plain Newton; reducing $\alpha_k$ keeps the same "
                        r"descent direction while preventing overshoot."
                    ),
                    r"$f_s$ and $s$ — rescaled test function": (
                        r"Multiplying $x^2 - 2$ by $10^s$ leaves the roots $\pm \sqrt2$ and every "
                        r"Newton direction $d_k = -f_s(x_k)/f_s'(x_k)$ unchanged because $10^s$ "
                        r"cancels in the quotient. Sweeping $s \in \{-10, \dots, 10\}$ mimics "
                        r"changing the units of $f$ across twenty orders of magnitude."
                    ),
                    r"$\tau_f$ vs $\tau_x$ — residual tolerance vs relative step tolerance": (
                        r"$\tau_f$ is compared against $\lvert f(x_k) \rvert$, so it carries the "
                        r"units of $f$ and shifts whenever $f$ is rescaled. $\tau_x$ is "
                        r"dimensionless and tests $\lvert x_{k+1} - x_k \rvert < \tau_x (1 + \lvert x_{k+1} \rvert)$, "
                        r"acting as an absolute tolerance near $0$ and a relative one for large $\lvert x \rvert$."
                    ),
                    r"$K$ and $\rho$ — iteration cap and linear-rate correction": (
                        r"$K \in \mathbb{N}$ ensures the solver always terminates even when a "
                        r"tolerance is unreachable due to scaling or rounding noise. When errors "
                        r"shrink linearly with ratio $\rho \in [0, 1)$, a single step "
                        r"$\lvert x_{k+1} - x_k \rvert$ underestimates the remaining error "
                        r"whenever $\rho$ is close to $1$."
                    ),
                    r"$r$, $J$ and $\delta$ — multidimensional Newton in otkd": (
                        r"In $n$ unknowns, the scalar function $f$ becomes a vector residual "
                        r"$r : \mathbb{R}^n \to \mathbb{R}^n$, the derivative $f'$ becomes the "
                        r"$n \times n$ Jacobian matrix $J$, and dividing by $f'$ becomes solving "
                        r"$J \delta = -r$ for the vector step $\delta \in \mathbb{R}^n$. Do not "
                        r"confuse this vector step $\delta$ with §2's scalar derivative error."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            atan_x0,
        ]
    )
    return (atan_x0,)


@app.cell
def _(alt, atan_x0, backtrack_path, learn, math, mo, newton_path, pl):
    _df = lambda x: 1 / (1 + x * x)
    _plain = newton_path(math.atan, _df, atan_x0.value, 20)
    _damped = newton_path(math.atan, _df, atan_x0.value, 20, alpha=0.5)
    _search, _alphas = backtrack_path(math.atan, _df, atan_x0.value, 20)
    _runs = [("plain Newton", _plain), ("fixed α = 0.5", _damped), ("backtracking", _search)]
    _data = pl.DataFrame(
        {
            "step": [k for _, xs in _runs for k in range(len(xs))],
            "error": [min(abs(x), 1e7) for _, xs in _runs for x in xs],
            "strategy": [name for name, xs in _runs for _ in xs],
        }
    ).filter(pl.col("error") > 0)
    _chart = (
        alt.Chart(_data)
        .mark_line(point=True)
        .encode(
            x=alt.X("step:Q", title="step k"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="|x_k| (the root is 0)"),
            color="strategy:N",
        )
    )
    mo.vstack(
        [
            learn.style(_chart),
            mo.md(
                f"Plain Newton ends at x = {_plain[-1]:.3g} after {len(_plain) - 1} steps. "
                "Backtracking chose $\\alpha$ = "
                + ", ".join(f"{a:g}" for a in _alphas)
                + ": short steps while far away, then 1 and a quadratic finish. Fixed damping "
                f"is still at {abs(_damped[-1]):.1e} after {len(_damped) - 1} steps, halving "
                "each time."
            ),
        ]
    )


@app.cell
def _(learn, mo, otkd_newton):
    mo.vstack(
        [
            mo.md("The two solvers this repository ships make the two choices."),
            learn.source(
                otkd_newton,
                note=(
                    "otkd's `newton` solves $J \\delta = -r$ (least squares if $J$ is singular), "
                    "then backtracks: $\\alpha$ halves until $\\max |r|$ falls, and once "
                    "$\\alpha < 10^{-8}$ it takes the step anyway. It stops on the residual "
                    "alone, $\\max |r| < 10^{-12}$ by default, which is safe only if the rows "
                    "are scaled so that $10^{-12}$ means something."
                ),
            ),
            learn.source_file(
                "solvers/ot-solve/src/kernels/newton.rs",
                start=90,
                end=125,
                note=(
                    "The browser kernel solves $x^3 - 2x - 5 = 0$ with a **fixed** damping factor "
                    "from a slider (0.1 to 1.5). It flags convergence at $|f| < 10^{-12}$ and "
                    "reports `Unstable` once $|x| > 10^6$. A factor above 1 overshoots: "
                    "$e_{k+1} \\approx (1 - \\alpha) e_k$ changes sign every step."
                ),
            ),
        ]
    )


@app.cell
def _(mo):
    scale = mo.ui.slider(-10, 10, value=-10, step=1, label="f(x) = 10^s (x² − 2), s =")
    mo.vstack(
        [
            mo.md(r"""
            **Stopping.** Three tests are in use: the residual $|f(x_k)| < \tau_f$, the step
            $|x_{k+1} - x_k| < \tau_x (1 + |x_{k+1}|)$, and a cap on the number of steps. The
            residual reads $|f| \approx |f'(x^*)|\, |e_k|$, the error times the slope, so its
            meaning changes with the units of $f$. The step measures $x$ itself. For Newton
            $|x_{k+1} - x_k| \approx |e_k|$, which overstates the error of $x_{k+1}$ (about
            $C e_k^2$), so the step test is safe. At a linear rate $\rho$ the error left is
            $\frac{\rho}{1 - \rho}$ steps, so a slow run needs a tighter step test.

            Rescale $f$ and run Newton from 3 with $\tau_f = \tau_x = 10^{-8}$ and a cap of 60.
            """),
            scale,
        ]
    )
    return (scale,)


@app.cell
def _(math, mo, scale):
    _s = 10.0**scale.value
    _f = lambda x: _s * (x * x - 2)
    _x, _n = 3.0, 0
    while abs(_f(_x)) >= 1e-8 and _n < 60:
        _x, _n = _x - (_x * _x - 2) / (2 * _x), _n + 1
    _y, _m = 3.0, 0
    while _m < 60:
        _next = _y - (_y * _y - 2) / (2 * _y)
        _m, _done, _y = _m + 1, abs(_next - _y) < 1e-8 * (1 + abs(_next)), _next
        if _done:
            break
    mo.md(
        f"""
        | test | steps | error at stop |
        |---|---|---|
        | residual $\\lvert f\\rvert < 10^{{-8}}$ | {_n}{" (hit the cap)" if _n == 60 else ""} | {abs(_x - math.sqrt(2)):.2e} |
        | relative step $< 10^{{-8}}$ | {_m} | {abs(_y - math.sqrt(2)):.2e} |

        The step test does not notice the units. The residual test stops at once when $f$ is
        small everywhere, and never when $f$ is so large that one spacing of $x$ at the root
        moves it by more than $10^{{-8}}$.
        """
    )


@app.cell
def _(learn, math, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Stopping when $|f(x)| < \\tau$ and reporting the root as accurate to $\\tau$.",
                "The residual is the error times the slope. At $s = -10$ above, the test passes "
                "at the start, 1.6 from the root; at $s = 10$ it never passes in doubles. For "
                "§4's double root $f \\approx 3e^2$, so $|f| < 10^{-12}$ allows an error of "
                f"about {math.sqrt(1e-12 / 3):.1e}.",
                "stop on a relative step, and also require a residual in units where the "
                "tolerance means something; at a linear rate, divide the step by $1 - \\rho$.",
            ),
            learn.breaks(learn.bank.breaks("m02", 6)),
        ]
    )


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** Bisection shrinks a bracket of width 1 to width "
        "$10^{-6}$. After $k$ halvings the width is $2^{-k}$, so you need "
        "$k \\ge \\log_2 10^6 = 6 \\log_2 10 \\approx \\;?$, rounded up. Enter $k$.",
        step=1,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, math):
    learn.check(
        faded_a.value,
        answer=math.ceil(math.log2(1e6)),
        tolerance=0.5,
        worked=f"$\\log_2 10^6 \\approx {math.log2(1e6):.2f}$, so $k = 20$, and "
        f"$2^{{-20}} \\approx {2.0**-20:.2e} \\le 10^{{-6}}$.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** The browser kernel's cubic is $f(x) = x^3 - 2x - 5$. "
        "Take one Newton step from $x_0 = 2$. Enter $x_1$.",
        step=0.0001,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "$x_1 = x_0 - f(x_0)/f'(x_0)$, with $f'(x) = 3x^2 - 2$.",
                "$f(2) = 8 - 4 - 5$ and $f'(2) = 12 - 2$.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn, optimize):
    _f = lambda x: x**3 - 2 * x - 5
    _x1 = 2 - _f(2) / (3 * 2**2 - 2)
    _root = optimize.brentq(_f, 2.0, 3.0, xtol=1e-15)
    learn.check(
        faded_b.value,
        answer=_x1,
        tolerance=0.001,
        worked=f"$f(2) = -1$, $f'(2) = 10$, so $x_1 = 2 + 0.1 = {_x1:g}$. The root is "
        f"{_root:.10f}: the error fell from {abs(2 - _root):.4f} to {abs(_x1 - _root):.4f}.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** On a smooth $f$ with a checked derivative, Newton's "
        "successive errors settle into a constant ratio $e_{k+1}/e_k = 0.75$. Enter the "
        "multiplicity $m$ of the root.",
        step=1,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn):
    learn.check(
        faded_c.value,
        answer=1 / (1 - 0.75),
        tolerance=0.1,
        worked="$(m - 1)/m = 0.75$ gives $m = 1/(1 - 0.75) = 4$. The step $4 f/f'$ restores "
        "order 2.",
    )


@app.cell
def _(learn, mo):
    mix_qs = [
        learn.Question(
            prompt=(
                "$f$ is the output of a simulation that takes a minute per call. There is no "
                "derivative; you know $f(0) < 0 < f(1)$ and need six digits you can rely on. Use"
            ),
            options={
                "Newton with a central-difference derivative": (
                    "Each step costs three calls (M01 §3), and nothing keeps it inside $[0, 1]$: "
                    "a slow method with no guarantee."
                ),
                "Brent's method on the bracket": (
                    "It keeps the sign change, so it cannot lose the root, and takes secant or "
                    "inverse-quadratic steps when they land inside: certainty at nearly secant speed."
                ),
                "bisection": (
                    "Certain, but one bit per call: 20 calls for six digits. Brent keeps the "
                    "same guarantee and usually needs far fewer."
                ),
            },
            answer="Brent's method on the bracket",
            revisit="m02 §5",
        ),
        learn.Question(
            prompt=(
                "Your Newton solver's error ratios $e_{k+1}/e_k$ read 0.09, 0.09, 0.09. "
                "What do you check first?"
            ),
            options={
                "the derivative code, against a central difference": (
                    "A steady ratio $\\delta/(1+\\delta) = 0.09$ means $\\delta \\approx 0.1$: "
                    "$f'$ is off by about 10%. M01's central difference checks it in one line."
                ),
                "whether the root is a double root": (
                    "Multiplicity $m$ gives a ratio $(m-1)/m$: 0.5, 0.67, 0.75. A ratio of 0.09 "
                    "matches no whole $m$."
                ),
                "whether the run has hit the round-off floor": (
                    "The floor shows as stagnation or jitter near $\\epsilon$, not a steady factor "
                    "at errors far above it."
                ),
            },
            answer="the derivative code, against a central difference",
            revisit="m02 §2",
        ),
        learn.Question(
            prompt=(
                "You want to confirm a new root solver is quadratic, but you have no exact "
                "root. What do you compute?"
            ),
            options={
                "the residual at the final iterate": (
                    "That says how small $f$ got, in $f$'s units, not how fast the error fell."
                ),
                "Richardson extrapolation in a step size h": (
                    "An iteration has no $h$ to refine. The iteration count plays that role, "
                    "and successive steps stand in for the errors."
                ),
                "the observed order from successive step sizes": (
                    "$s_k = |x_{k+1} - x_k|$ tracks $e_k$, so "
                    "$\\log(s_{k+1}/s_k) / \\log(s_k/s_{k-1})$ estimates $p$, as M01 §4 used "
                    "differences between runs."
                ),
            },
            answer="the observed order from successive step sizes",
            revisit="m02 §2",
        ),
    ]
    mix = learn.quiz(mix_qs, label="Check choices")
    mo.vstack([mo.md("## Mixed practice: which method, and why?"), mix])
    return mix, mix_qs


@app.cell
def _(learn, mix, mix_qs):
    learn.feedback(mix_qs, mix.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("m02"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("m02"), final.value),
            learn.takeaways(
                [
                    "Bisection is certain given a sign change: $\\lceil \\log_2((b-a)/\\tau) "
                    "\\rceil$ steps, one bit each, whatever $f$ is.",
                    "Newton squares the error near a simple root, $e_{k+1} \\approx "
                    "\\frac{f''}{2f'} e_k^2$; measure $p$ from successive errors or steps.",
                    "Newton's convergence is local: a start can land on a far root, cycle or "
                    "diverge, so $|f|$ should fall at every step.",
                    "A root of multiplicity $m$ makes Newton linear with ratio $(m-1)/m$; the "
                    "step $m f/f'$ restores order 2.",
                    "The secant method has order $1.618$ for one $f$ per step, and beats Newton "
                    "when $f'$ costs more than about $0.44$ of an $f$.",
                    "Backtracking keeps Newton safe far away and quadratic near the root; stop on "
                    "a relative step and a residual in units that mean something.",
                ]
            ),
            learn.connection(
                "Where does a root finder run in something you use or maintain (otkd's assembly "
                "solve, a spreadsheet's goal seek, a CAD sketch)? What does it stop on, and what "
                "would a double root do to it?"
            ),
            learn.answers(
                {
                    "Practice A": "$k = 20$.",
                    "Practice B": "$x_1 = 2.1$.",
                    "Practice C": "$m = 4$.",
                    "Mixed practice": "Brent's method; the derivative code; the observed order "
                    "from successive steps.",
                }
            ),
            learn.derivations(learn.bank.derived("m02")),
        ]
    )


if __name__ == "__main__":
    app.run()
