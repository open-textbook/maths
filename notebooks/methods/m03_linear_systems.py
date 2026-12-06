import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import math
    from fractions import Fraction

    import altair as alt
    import marimo as mo
    import numpy as np
    import polars as pl
    import scipy.linalg as sl
    from open_textbook.otkd.solvers.svd import diagnose
    from open_textbook.otkd.solvers.system import System, left_null

    import learn

    return Fraction, System, alt, diagnose, learn, left_null, math, mo, np, pl, sl


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # M03 — Linear systems and conditioning

            Almost every solver in this repository ends in $Ax = b$: each Newton step of M02
            is one, and so is every least-squares fit. Elimination is the oldest algorithm in
            the subject, and the interesting part is not how it works but how much of the
            answer survives it. This notebook separates the two owners of the error: the
            algorithm, which pivoting and orthogonal factorisations keep honest, and the
            problem, whose condition number no algorithm can change.

            Book pages: *Linear system* and *One matrix, two errors* in
            `books/numerical-methods`.
            """),
            learn.question(
                "A solver hands back $\\hat x$ and reports a residual $\\|b - A\\hat x\\|$ at the "
                "level of rounding. How many digits of $\\hat x$ can you trust, and who decides?"
            ),
            learn.objectives(
                [
                    r"write Gaussian elimination as $A = LU$ and say why it costs $n^3/3$ "
                    r"multiply-adds",
                    "show a tiny pivot destroying an answer, and say what partial pivoting bounds",
                    r"derive $\|\hat x - x\|/\|x\| \le \kappa(A)\,\|r\|/\|b\|$ and read "
                    r"$\log_{10}\kappa$ as digits lost",
                    "separate backward error (the algorithm's) from forward error (the problem's too)",
                    "explain why the normal equations square $\\kappa$ and QR does not",
                    "read rank from singular values, and say how otkd uses it to pick its solver",
                ],
                before="M01 (relative error, machine epsilon, conditioning), M02 (Newton's "
                "linear solve), and matrix norms.",
            ),
        ]
    )


@app.cell
def _(learn):
    try_q = learn.Question(
        prompt="Try first: `np.linalg.solve` on the $12 \\times 12$ Hilbert matrix "
        "$H_{ij} = 1/(i + j - 1)$ leaves a relative residual $\\|r\\|/\\|b\\|$ near "
        "$10^{-16}$. The relative error of $\\hat x$ is about",
        options={
            "1e-16, the same as the residual": (
                "The residual says $\\hat x$ nearly satisfies the equation. How far that is "
                "from $x$ is the residual times up to $\\kappa(H_{12}) \\approx 10^{16}$."
            ),
            "1e-8: half the digits survive": (
                "Half the digits would need $\\kappa \\approx 10^{8}$, which is $H_7$. At order "
                "12 the condition number is about $10^{16}$."
            ),
            "between 1e-3 and 1: almost every digit is gone": (
                "$\\kappa(H_{12}) \\approx 1.6 \\times 10^{16}$, so a backward error of $10^{-16}$ "
                "allows a forward error of order 1. The solver is not at fault."
            ),
        },
        answer="between 1e-3 and 1: almost every digit is gone",
        revisit="m03 §3",
    )
    try_pred = learn.predict(try_q)
    try_pred
    return try_pred, try_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("m03"))
    mo.vstack([mo.md("## Warm-up: remember (closed book)"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("m03"), warm.value)


@app.cell
def _(learn, mo, np, sl):
    _A = np.array([[4.0, 1.0], [1.0, 3.0]])
    _P, _L, _U = sl.lu(_A)
    _x = sl.lu_solve(sl.lu_factor(_A), np.array([1.0, 2.0]))
    size = mo.ui.slider(2, 400, value=50, step=1, label="matrix size n")
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Gaussian elimination is LU
            """),
            learn.setting(
                r"Given a nonsingular $A \in \mathbb{R}^{n \times n}$ whose pivots are all nonzero "
                r"(no row swaps) and $b \in \mathbb{R}^{n}$, find a unit lower-triangular $L$ and an "
                r"upper-triangular $U$ with $A = LU$, then $x \in \mathbb{R}^{n}$ with $Ax = b$ by "
                r"solving $Ly = b$ and $Ux = y$; count the multiply-adds as a function of $n$.",
                ("n", r"\{2, 3, \dots, 400\}", "the number of unknowns, set by the slider"),
                ("A", r"\mathbb{R}^{n \times n}", r"the matrix, nonsingular; the example is $\begin{pmatrix} 4 & 1 \\ 1 & 3 \end{pmatrix}$"),
                (r"b,\ x", r"\mathbb{R}^{n}", r"the right-hand side (data) and the solution (unknown); the example has $b = (1, 2)$"),
                ("L", r"\mathbb{R}^{n \times n}", r"unit lower-triangular: ones on the diagonal, the multipliers $\ell_{ik}$ below it"),
                ("U", r"\mathbb{R}^{n \times n}", r"upper-triangular: the rows left after elimination; $u_{kk}$ is the $k$-th pivot"),
                (r"\ell_{ik}", r"\mathbb{R}", r"the multiplier that clears entry $(i, k)$ at step $k$, for $i > k$: that entry over the pivot $u_{kk}$"),
                ("k", r"\{1, \dots, n - 1\}", "the elimination step: column $k$ is cleared below the diagonal"),
                ("y", r"\mathbb{R}^{n}", r"the intermediate vector of the forward sweep, $y = L^{-1} b$"),
                connects=r"The data are a nonsingular matrix $A \in \mathbb{R}^{n \times n}$ and right-hand "
                r"side $b \in \mathbb{R}^{n}$; the unknown is $x \in \mathbb{R}^{n}$ satisfying $Ax = b$. "
                r"Elimination at steps $k = 1, \dots, n - 1$ clears below-diagonal entries using multipliers "
                r"$\ell_{ik}$ to factorise $A = LU$ into a unit lower-triangular $L$ and an upper-triangular "
                r"$U$. That factorisation turns the linear solve into two triangular sweeps: forward "
                r"substitution solves $Ly = b$ for the intermediate vector $y \in \mathbb{R}^{n}$, and back "
                r"substitution solves $Ux = y$ for $x$. All quantities in the example are dimensionless; "
                r"when units are present, $L$ is dimensionless, $U$ shares the units of $A$, and $y$ shares "
                r"those of $b$.",
                notes={
                    r"$L$ and $U$ — triangular factors": r"$L$ is unit lower-triangular: every diagonal entry "
                    r"is $1$, every entry above the diagonal is $0$, and the subdiagonal entry $(i, k)$ holds "
                    r"the multiplier $\ell_{ik}$. $U$ is upper-triangular, with zeros below the diagonal and "
                    r"the pivots $u_{kk}$ on it; the no-swap assumption here requires every $u_{kk} \ne 0$.",
                    r"$\ell_{ik}$ — elimination multiplier": r"Defined only for $i > k$ at step $k$: it is "
                    r"the current entry in row $i$, column $k$ divided by the pivot $u_{kk}$ of that step. Do "
                    r"not confuse $\ell_{ik}$ with the original matrix entry $a_{ik}$, because earlier steps "
                    r"$1, \dots, k - 1$ have already updated row $i$.",
                    r"$y$ — intermediate vector, not a coordinate": r"In the two-step solve $Ly = b$ then "
                    r"$Ux = y$, $y = L^{-1}b \in \mathbb{R}^{n}$ is the right-hand side after forward "
                    r"elimination. In the $2 \times 2$ scalar equations written below, the two components of "
                    r"$x$ are also called $x$ and $y$, which is distinct from this vector $y$.",
                    r"$A$ nonsingular and zero-free pivots": r"Nonsingularity guarantees a unique solution "
                    r"$x = A^{-1}b$, but $A = LU$ without row swaps is a stronger requirement: every leading "
                    r"principal submatrix must be nonsingular so no pivot $u_{kk}$ vanishes. Section 2 removes "
                    r"that restriction with row permutations.",
                },
            ),
            mo.md(rf"""
            Take the book's system $4x + y = 1$, $x + 3y = 2$. Subtract $\tfrac14$ of row 1
            from row 2: the second row becomes $\tfrac{{11}}{{4}}y = \tfrac74$. Keep the
            multiplier $\ell_{{21}} = \tfrac14$ and the reduced rows, and you have

            $$
            \begin{{pmatrix}} 4 & 1 \\ 1 & 3 \end{{pmatrix}}
            = \underbrace{{\begin{{pmatrix}} 1 & 0 \\ {_L[1, 0]:g} & 1 \end{{pmatrix}}}}_{{L}}
            \underbrace{{\begin{{pmatrix}} 4 & 1 \\ 0 & {_U[1, 1]:g} \end{{pmatrix}}}}_{{U}}.
            $$

            Elimination step $k$ is left-multiplication by a unit lower-triangular matrix
            holding the multipliers $-\ell_{{ik}}$; its inverse flips their signs, and the
            product of the inverses is $L$. So elimination *is* the factorisation $A = LU$,
            and solving is two triangular sweeps: $Ly = b$ forward, then $Ux = y$ backward.
            Here $x = ({_x[0]:.6f}, {_x[1]:.6f}) = (1/11,\ 7/11).$

            **Cost.** Step $k$ updates the trailing $(n-k) \times (n-k)$ block, one
            multiply-add per entry, so the total is

            $$
            \sum_{{k=1}}^{{n-1}} (n-k)^2 = \frac{{(n-1)\,n\,(2n-1)}}{{6}} \approx \frac{{n^3}}{{3}}
            $$

            multiply-adds ($\tfrac23 n^3$ flops). Each triangular solve is about $n^2/2$. The
            factorisation is the expensive part, and once it exists every further right-hand
            side is cheap.
            """),
            size,
        ]
    )
    return (size,)


@app.cell
def _(mo, size):
    _n = size.value
    _count = (_n - 1) * _n * (2 * _n - 1) // 6
    mo.md(
        rf"""
        | $n$ | multiply-adds in elimination | $n^3/3$ | ratio |
        |---|---|---|---|
        | {_n} | {_count:,} | {_n**3 / 3:,.0f} | {_count / (_n**3 / 3):.3f} |
        """
    )


@app.cell
def _(alt, learn, pl):
    _ns = [2**k for k in range(1, 11)]
    _rows = [{"n": n, "series": "counted", "multiply-adds": (n - 1) * n * (2 * n - 1) / 6} for n in _ns]
    _rows += [{"n": n, "series": "n³/3", "multiply-adds": n**3 / 3} for n in _ns]
    cost_chart = learn.style(
        alt.Chart(pl.DataFrame(_rows))
        .mark_line(point=True)
        .encode(
            x=alt.X("n:Q", scale=alt.Scale(type="log", base=2), title="n"),
            y=alt.Y("multiply-adds:Q", scale=alt.Scale(type="log"), title="multiply-adds"),
            color="series:N",
        )
    )
    cost_q = learn.Question(
        prompt="Doubling $n$ multiplies the work of the factorisation by about",
        options={
            "4": "That is the triangular solves, $n^2/2$ each. The factorisation is cubic.",
            "8": "The work is about $n^3/3$, so the factor is $2^3$. On log–log axes the slope is 3.",
            "2": "Linear growth would mean a fixed cost per unknown, but step $k$ touches "
            "$(n-k)^2$ entries.",
        },
        answer="8",
        revisit="m03 §1",
    )
    cost_pred = learn.predict(cost_q)
    cost_pred
    return cost_chart, cost_pred, cost_q


@app.cell
def _(cost_chart, cost_pred, cost_q, learn, mo, size):
    _n = size.value
    _count = (_n - 1) * _n * (2 * _n - 1) // 6
    _double = (2 * _n - 1) * 2 * _n * (4 * _n - 1) // 6
    learn.reveal(
        cost_q,
        cost_pred.value,
        mo.vstack(
            [
                cost_chart,
                mo.md(
                    f"At your $n = {_n}$: {_count:,} multiply-adds; at $2n = {2 * _n}$: "
                    f"{_double:,}, a factor of {_double / _count:.2f}."
                ),
                mo.md(
                    "The two lines merge: the lower-order terms vanish by $n \\approx 100$. "
                    "This is the bill M02's Newton method pays every step with a dense Jacobian: "
                    "one factorisation of $J$, then two triangular solves for $J\\,\\delta = -F$. "
                    "`np.linalg.solve` is LAPACK's `gesv`, LU with partial pivoting; "
                    "`scipy.linalg.lu_factor` and `lu_solve` split the two parts so a factor "
                    "can be reused."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m03", 1))


@app.cell
def _():
    def no_pivot(d):
        """Elimination on [[d, 1], [1, 1]] x = (1, 2) without swapping rows."""
        multiplier = 1.0 / d
        u22 = 1.0 - multiplier * 1.0
        y2 = 2.0 - multiplier * 1.0
        x2 = y2 / u22
        return (1.0 - x2) / d, x2, max(1.0, abs(u22))

    return (no_pivot,)


@app.cell
def _(learn, mo):
    tiny = mo.ui.slider(-20, -1, value=-4, step=1, label="pivot δ = 10^k, k =")
    mo.vstack(
        [
            mo.md(r"""
            ## 2. Partial pivoting
            """),
            learn.setting(
                r"Given $\delta \in (0, 1)$, the matrix $A(\delta)$ and $b$ below, find $x \in \mathbb{R}^{2}$ "
                r"with $A(\delta)x = b$ in double precision, by elimination without a row swap and by "
                r"elimination with partial pivoting ($PA = LU$); compare each computed $\hat x$ with $x$.",
                (r"\delta", r"\{10^{-20}, \dots, 10^{-1}\}", r"the (1, 1) entry, the first pivot without a swap; the slider sets $\delta = 10^{k}$"),
                (r"A(\delta)", r"\mathbb{R}^{2 \times 2}", r"$\begin{pmatrix} \delta & 1 \\ 1 & 1 \end{pmatrix}$, nonsingular for $\delta \ne 1$"),
                ("b", r"\mathbb{R}^{2}", r"the data, $(1, 2)$"),
                (r"x,\ \hat x", r"\mathbb{R}^{2}", "the exact solution and the computed one"),
                ("P", r"\{0, 1\}^{2 \times 2}", "a permutation matrix: the row swaps partial pivoting chooses"),
                (r"L,\ U", r"\mathbb{R}^{2 \times 2}", r"the triangular factors, as in §1; $u_{22}$ is the second pivot"),
                (r"y_2", r"\mathbb{R}", "the second entry of the forward sweep's $y$"),
                (r"\kappa_\infty(A)", r"[1, \infty)", r"$\lVert A \rVert_\infty \lVert A^{-1} \rVert_\infty$, with $\lVert \cdot \rVert_\infty$ the largest absolute row sum"),
                (r"\rho", r"\mathbb{R}_{>0}", r"the growth factor $\max_{ij} \lvert u_{ij} \rvert / \max_{ij} \lvert a_{ij} \rvert$"),
                (r"\epsilon", r"\mathbb{R}_{>0}", r"machine epsilon for doubles, $2^{-52} \approx 2.2 \times 10^{-16}$"),
                connects=r"Choosing $\delta \in (0, 1)$ via the slider fixes the dimensionless matrix "
                r"$A(\delta) \in \mathbb{R}^{2 \times 2}$, which together with $b = (1, 2) \in \mathbb{R}^{2}$ "
                r"defines the exact solution $x \in \mathbb{R}^{2}$ of $A(\delta)x = b$. Elimination without "
                r"swaps and elimination with partial pivoting ($PA = LU$, where $P$ records row swaps) each "
                r"produce triangular factors $L, U$, a forward-sweep entry $y_2$, and a floating-point "
                r"solution $\hat x \in \mathbb{R}^{2}$ computed in double precision (spacing scale "
                r"$\epsilon$). Comparing $\hat x$ against $x$ alongside $\kappa_\infty(A)$ and the growth "
                r"factor $\rho$ separates how sensitive the linear system is from how much intermediate "
                r"numbers grow during factorisation.",
                notes={
                    r"$P$ — permutation matrix": r"A matrix in $\{0, 1\}^{2 \times 2}$ with exactly one $1$ "
                    r"in each row and column, formed by reordering the rows of the identity matrix. "
                    r"Multiplying on the left ($PA = LU$) reorders the equations before elimination, so the "
                    r"same permutation must be applied to the right-hand side ($Ly = Pb$); $P^{\mathsf T} = P^{-1}$.",
                    r"$\kappa_\infty(A)$ — infinity-norm condition number": r"Defined as "
                    r"$\lVert A \rVert_\infty \lVert A^{-1} \rVert_\infty \ge 1$, where the matrix "
                    r"$\infty$-norm is the maximum absolute row sum $\max_i \sum_j \lvert a_{ij} \rvert$. It "
                    r"is a property of $A(\delta)$ alone, independent of whether rows are swapped, and is "
                    r"dimensionless.",
                    r"$\rho$ — growth factor": r"The dimensionless ratio "
                    r"$\max_{ij} \lvert u_{ij} \rvert / \max_{ij} \lvert a_{ij} \rvert$ comparing the largest "
                    r"entry created in $U$ with the largest entry of $A$. Unlike $\kappa_\infty(A)$, it "
                    r"depends on the pivoting strategy and measures element amplification inside elimination.",
                    r"$\delta$ vs $\epsilon$ — two small parameters": r"$\delta = 10^{k}$ is the configurable "
                    r"$(1, 1)$ entry of $A(\delta)$, whereas $\epsilon = 2^{-52} \approx 2.2 \times 10^{-16}$ "
                    r"is the fixed double-precision unit spacing at $1$. The slider lets $\delta$ cross "
                    r"$\epsilon$ so you can compare behaviour on both sides of floating-point precision.",
                },
            ),
            mo.md(r"""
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
            """),
            tiny,
        ]
    )
    return (tiny,)


@app.cell
def _(mo, no_pivot, np, sl, tiny):
    _d = 10.0**tiny.value
    _A = np.array([[_d, 1.0], [1.0, 1.0]])
    _true = np.array([1 / (1 - _d), (1 - 2 * _d) / (1 - _d)])
    _x1, _x2, _u22 = no_pivot(_d)
    _xp = np.linalg.solve(_A, np.array([1.0, 2.0]))
    _rho = np.abs(sl.lu(_A)[2]).max() / np.abs(_A).max()
    _err = lambda x: np.max(np.abs(np.asarray(x) - _true)) / np.max(np.abs(_true))
    mo.md(
        rf"""
        | $\delta$ | $\kappa_\infty(A)$ | method | $\hat x$ | relative error | growth $\rho$ |
        |---|---|---|---|---|---|
        | $10^{{{tiny.value}}}$ | {np.linalg.cond(_A, np.inf):.3f} | no swap | ({_x1:.10f}, {_x2:.10f}) | {_err([_x1, _x2]):.2e} | {_u22:.1e} |
        | | | partial pivoting | ({_xp[0]:.10f}, {_xp[1]:.10f}) | {_err(_xp):.2e} | {_rho:.1e} |
        """
    )


@app.cell
def _(alt, learn, no_pivot, np, pl):
    _rows = []
    for _k in range(-20, 0):
        _d = 10.0**_k
        _true = np.array([1 / (1 - _d), (1 - 2 * _d) / (1 - _d)])
        _A = np.array([[_d, 1.0], [1.0, 1.0]])
        for _name, _x in (("no swap", no_pivot(_d)[:2]), ("partial pivoting", np.linalg.solve(_A, [1.0, 2.0]))):
            _e = np.max(np.abs(np.asarray(_x) - _true)) / np.max(np.abs(_true))
            _rows.append({"δ": _d, "method": _name, "relative error": max(_e, 1e-17)})
    pivot_chart = learn.style(
        alt.Chart(pl.DataFrame(_rows))
        .mark_line(point=True)
        .encode(
            x=alt.X("δ:Q", scale=alt.Scale(type="log", reverse=True), title="pivot δ"),
            y=alt.Y("relative error:Q", scale=alt.Scale(type="log"), title="relative error"),
            color="method:N",
        )
    )
    pivot_q = learn.Question(
        prompt="At $\\delta = 10^{-20}$, elimination without a row swap returns $x_1 =$",
        options={
            "inf or nan: dividing by 1e-20 overflows": (
                "$10^{20}$ is far from the overflow threshold near $10^{308}$. Nothing "
                "overflows; the digits are lost to rounding first."
            ),
            "1, correct to about 16 digits": (
                "That is what partial pivoting returns. Without the swap, $u_{22}$ and $y_2$ "
                "both round to $-10^{20}$, so $x_2 = 1$ exactly and $1 - x_2 = 0$."
            ),
            "0, although the true value is about 1": (
                "$x_2$ comes out as exactly 1, then $x_1 = (1 - 1)/\\delta = 0$. A perfectly "
                "conditioned problem, and a 100 per cent error: the algorithm's fault."
            ),
        },
        answer="0, although the true value is about 1",
        revisit="m03 §2",
    )
    pivot_pred = learn.predict(pivot_q)
    pivot_pred
    return pivot_chart, pivot_pred, pivot_q


@app.cell
def _(learn, mo, pivot_chart, pivot_pred, pivot_q):
    learn.reveal(
        pivot_q,
        pivot_pred.value,
        mo.vstack(
            [
                pivot_chart,
                mo.md(
                    "Without the swap the error grows like $\\epsilon/\\delta$ and reaches 100 per "
                    "cent once $\\delta < \\epsilon$; with it, the error stays at rounding level "
                    "(points on the floor are exact). The matrix never changed its condition "
                    "number. This is the one failure in this notebook that a better algorithm "
                    "removes."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m03", 2))


@app.cell
def _(Fraction):
    def exact_solve(A, b):
        """The exact solution of the stored (already rounded) system, in rationals."""
        n = len(b)
        rows = [[Fraction(float(v)) for v in row] + [Fraction(float(c))] for row, c in zip(A, b)]
        for k in range(n):
            p = max(range(k, n), key=lambda i: abs(rows[i][k]))
            rows[k], rows[p] = rows[p], rows[k]
            for i in range(k + 1, n):
                m = rows[i][k] / rows[k][k]
                rows[i] = [a - m * c for a, c in zip(rows[i], rows[k])]
        x = [Fraction(0)] * n
        for i in reversed(range(n)):
            x[i] = (rows[i][n] - sum(rows[i][j] * x[j] for j in range(i + 1, n))) / rows[i][i]
        return x

    def exact_gap(A, x, b):
        """‖b − A x‖₂ for doubles A, x, b, with no rounding in the subtraction."""
        r = [Fraction(float(c)) - sum(Fraction(float(a)) * Fraction(float(v)) for a, v in zip(row, x)) for row, c in zip(A, b)]
        return float(sum(v * v for v in r)) ** 0.5

    return exact_gap, exact_solve


@app.cell
def _(Fraction, exact_gap, exact_solve, np, pl, sl):
    def exact_miss(x_hat, x_exact):
        """‖x̂ − x‖₂ with x̂ in doubles and x exact, with no rounding in the subtraction."""
        return float(sum((Fraction(float(a)) - c) ** 2 for a, c in zip(x_hat, x_exact))) ** 0.5

    _rows = []
    for _n in range(2, 13):
        _H = sl.hilbert(_n)
        _b = _H @ np.ones(_n)
        _xe = exact_solve(_H, _b)
        _x = np.array([float(v) for v in _xe])
        _xs = np.linalg.solve(_H, _b)
        _xi = np.linalg.inv(_H) @ _b
        _norm_h, _norm_b, _norm_x = np.linalg.norm(_H, 2), np.linalg.norm(_b), np.linalg.norm(_x)
        _rows.append(
            {
                "n": _n,
                "kappa": np.linalg.cond(_H),
                "residual": exact_gap(_H, _xs, _b) / _norm_b,
                "error": exact_miss(_xs, _xe) / _norm_x,
                "eta solve": exact_gap(_H, _xs, _b) / (_norm_h * np.linalg.norm(_xs) + _norm_b),
                "eta inverse": exact_gap(_H, _xi, _b) / (_norm_h * np.linalg.norm(_xi) + _norm_b),
                "error inverse": exact_miss(_xi, _xe) / _norm_x,
                "stored vs ones": np.linalg.norm(_x - 1) / np.sqrt(_n),
            }
        )
    hilbert = pl.DataFrame(_rows).with_columns((pl.col("kappa") * pl.col("residual")).alias("bound"))
    return (hilbert,)


@app.cell
def _(learn, mo):
    order = mo.ui.slider(2, 12, value=8, step=1, label="Hilbert order n")
    mo.vstack(
        [
            mo.md(r"""
            ## 3. The condition number: a small residual is not a small error
            """),
            learn.setting(
                r"Given a nonsingular $A \in \mathbb{R}^{n \times n}$, data $b \in \mathbb{R}^{n} \setminus \{0\}$ "
                r"and a computed $\hat x \in \mathbb{R}^{n}$, bound the relative error "
                r"$\lVert \hat x - x \rVert / \lVert x \rVert$ of $\hat x$ against $x = A^{-1}b$ by a "
                r"quantity computable from $\hat x$; then measure both on the Hilbert matrices $H_n$.",
                ("n", r"\{2, 3, \dots, 12\}", "the order, set by the slider"),
                ("A", r"\mathbb{R}^{n \times n}", "the matrix, nonsingular"),
                (r"b,\ x", r"\mathbb{R}^{n}", r"the data and the exact solution $x = A^{-1}b$, not computable"),
                (r"\hat x", r"\mathbb{R}^{n}", "the solution the solver returned"),
                ("r", r"\mathbb{R}^{n}", r"the residual $b - A\hat x$, computable"),
                (r"\lVert \cdot \rVert", r"\mathbb{R}^{n} \to [0, \infty)", r"a vector norm, and on matrices the norm it induces, $\lVert A \rVert = \max_{v \ne 0} \lVert Av \rVert / \lVert v \rVert$; the table uses the 2-norm"),
                (r"\kappa(A)", r"[1, \infty)", r"the condition number $\lVert A \rVert\,\lVert A^{-1} \rVert$; $\kappa_2$ in the 2-norm"),
                (r"\sigma_{\max},\ \sigma_{\min}", r"(0, \infty)", r"the largest and smallest singular values of $A$"),
                (r"H_n", r"\mathbb{R}^{n \times n}", r"the Hilbert matrix, $(H_n)_{ij} = 1/(i + j - 1)$ for $i, j \in \{1, \dots, n\}$; symmetric positive definite"),
                (r"\mathbf 1", r"\mathbb{R}^{n}", r"the vector of ones; the test takes $b = H_n \mathbf 1$, rounded to doubles"),
                (r"\epsilon", r"\mathbb{R}_{>0}", r"machine epsilon for doubles, $2^{-52} \approx 2.2 \times 10^{-16}$"),
                connects=r"Given a nonsingular matrix $A \in \mathbb{R}^{n \times n}$ and nonzero data "
                r"$b \in \mathbb{R}^{n}$, a solver returns $\hat x \in \mathbb{R}^{n}$ in place of the "
                r"unknown exact solution $x = A^{-1}b$. From $\hat x$ alone you can compute the residual "
                r"$r = b - A\hat x \in \mathbb{R}^{n}$, and an induced matrix norm $\lVert \cdot \rVert$ "
                r"together with $\kappa(A) = \lVert A \rVert \lVert A^{-1} \rVert$ links the computable "
                r"relative residual $\lVert r \rVert / \lVert b \rVert$ to the uncomputable relative error "
                r"$\lVert \hat x - x \rVert / \lVert x \rVert$. The experiment evaluates both ratios on the "
                r"dimensionless Hilbert family $H_n$ with $b = H_n \mathbf 1$ as the order $n$ varies from "
                r"$2$ to $12$.",
                notes={
                    r"$r$ vs $x - \hat x$ — residual against error": r"The residual $r = b - A\hat x$ lives "
                    r"in the data space (same units as $b$) and can always be computed once $\hat x$ is known. "
                    r"The error $x - \hat x$ lives in the solution space (same units as $x$) and cannot be "
                    r"computed without knowing $x$; they are linked by $r = A(x - \hat x)$.",
                    r"$\lVert \cdot \rVert$ — vector norm and induced matrix norm": r"The same notation "
                    r"denotes a norm on $\mathbb{R}^{n}$ and its operator norm "
                    r"$\lVert A \rVert = \max_{v \ne 0} \lVert Av \rVert / \lVert v \rVert$ on "
                    r"$\mathbb{R}^{n \times n}$, ensuring submultiplicativity "
                    r"$\lVert Av \rVert \le \lVert A \rVert \lVert v \rVert$. In the 2-norm, "
                    r"$\lVert A \rVert_2 = \sigma_{\max}$ and $\lVert A^{-1} \rVert_2 = 1 / \sigma_{\min}$.",
                    r"$\kappa(A)$ and $\sigma_{\max}, \sigma_{\min}$ — condition number": r"$\kappa(A) = "
                    r"\lVert A \rVert \lVert A^{-1} \rVert \in [1, \infty)$ is dimensionless and depends on "
                    r"the chosen norm, with $\kappa_2(A) = \sigma_{\max} / \sigma_{\min}$ in the 2-norm. "
                    r"Because $A$ is nonsingular, $\sigma_{\min} > 0$, so $\kappa_2(A)$ is finite, though it "
                    r"can be arbitrarily large.",
                    r"$H_n$ and $\mathbf 1$ — the Hilbert test family": r"$(H_n)_{ij} = 1 / (i + j - 1)$ uses "
                    r"1-based indices $i, j \in \{1, \dots, n\}$, giving a symmetric positive definite matrix "
                    r"whose entries are exact rationals that mostly round when stored as doubles. Taking "
                    r"$b = H_n \mathbf 1$ in doubles means the exact solution of the stored floating-point "
                    r"system already differs slightly from $\mathbf 1$.",
                },
            ),
            mo.md(r"""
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
            """),
            learn.figure("nb-m03-pivot", height="520px"),
            order,
        ]
    )
    return (order,)


@app.cell
def _(hilbert, mo, order):
    _r = hilbert.filter(hilbert["n"] == order.value).to_dicts()[0]
    mo.md(
        rf"""
        | $n$ | $\kappa_2(H)$ | $\|r\|/\|b\|$ | relative error | bound $\kappa\|r\|/\|b\|$ | rounding $H, b$ alone moved $x$ by |
        |---|---|---|---|---|---|
        | {order.value} | {_r["kappa"]:.2e} | {_r["residual"]:.2e} | {_r["error"]:.2e} | {_r["bound"]:.2e} | {_r["stored vs ones"]:.1e} |

        The last column compares the exact solution of the stored system with $\mathbf 1$,
        the solution before $H$ and $b$ were rounded to doubles. That loss happened before
        the solver ran: M01's "the loss belongs to the question".
        """
    )


@app.cell
def _(alt, hilbert, learn, mo, try_pred, try_q):
    _long = hilbert.select("n", "residual", "error", "bound").unpivot(
        index="n", variable_name="quantity", value_name="value"
    )
    _chart = (
        alt.Chart(_long)
        .mark_line(point=True)
        .encode(
            x=alt.X("n:Q", title="Hilbert order n"),
            y=alt.Y("value:Q", scale=alt.Scale(type="log"), title="relative size"),
            color=alt.Color("quantity:N", sort=["residual", "error", "bound"]),
        )
    )
    _last = hilbert.row(-1, named=True)
    learn.reveal(
        try_q,
        try_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md(
                    f"At $n = 12$: relative residual {_last['residual']:.1e}, relative error "
                    f"{_last['error']:.1e}, bound {_last['bound']:.1e}. The residual is flat at "
                    "rounding level for every $n$; the error climbs with $\\kappa$ and stays "
                    "under the bound. Both are measured in exact arithmetic, so nothing here is a "
                    "rounded zero. We stop at 12, where $\\kappa$ has passed $1/\\epsilon$: "
                    "beyond it $\\kappa$ of the stored matrix is no longer the $\\kappa$ of the "
                    "Hilbert matrix."
                ),
            ]
        ),
    )


@app.cell
def _(hilbert, learn, mo):
    _last = hilbert.row(-1, named=True)
    mo.vstack(
        [
            learn.watch_out(
                "Accepting a solve because its residual is small.",
                f"On $H_{{12}}$ the residual is {_last['residual']:.1e} of $\\|b\\|$ and the error "
                f"is {_last['error']:.1e} of $\\|x\\|$. The residual measures how well $\\hat x$ "
                "satisfies the equation; the condition number converts that into how close it is "
                "to the answer. A residual alone is a statement about the solver, not the answer.",
                "multiply the relative residual by $\\kappa$ (`np.linalg.cond`). If the product is "
                "not small, the residual has promised nothing.",
            ),
            learn.breaks(learn.bank.breaks("m03", 3)),
        ]
    )


@app.cell
def _(learn, mo):
    order4 = mo.ui.slider(2, 12, value=10, step=1, label="Hilbert order n")
    mo.vstack(
        [
            mo.md(r"""
            ## 4. Backward stability
            """),
            learn.setting(
                r"Given a nonsingular $A \in \mathbb{R}^{n \times n}$, $b \in \mathbb{R}^{n} \setminus \{0\}$ "
                r"and a computed $\hat x \in \mathbb{R}^{n} \setminus \{0\}$, find the smallest relative "
                r"perturbation $(\Delta A, \Delta b)$ of the data for which $\hat x$ is an exact solution, and "
                r"relate it to the forward error $\lVert \hat x - x \rVert / \lVert x \rVert$; compare an LU solve "
                r"with $\hat x = \mathrm{inv}(A)\,b$ on $H_n$.",
                ("n", r"\{2, 3, \dots, 12\}", "the order, set by the slider"),
                (r"A,\ b", r"\mathbb{R}^{n \times n},\ \mathbb{R}^{n}", "the data, as in §3"),
                (r"x,\ \hat x", r"\mathbb{R}^{n}", r"the exact solution $A^{-1}b$ and the computed one"),
                ("r", r"\mathbb{R}^{n}", r"the residual $b - A\hat x$"),
                (r"\Delta A,\ \Delta b", r"\mathbb{R}^{n \times n},\ \mathbb{R}^{n}", r"perturbations of the data with $(A + \Delta A)\hat x = b + \Delta b$"),
                (r"\varepsilon", r"[0, \infty)", r"a relative size: $\lVert \Delta A \rVert \le \varepsilon \lVert A \rVert$ and $\lVert \Delta b \rVert \le \varepsilon \lVert b \rVert$"),
                (r"\eta(\hat x)", r"[0, \infty)", r"the backward error: the least such $\varepsilon$"),
                (r"\kappa(A)", r"[1, \infty)", r"$\lVert A \rVert\,\lVert A^{-1} \rVert$, the 2-norm in the table"),
                (r"\mathrm{fl}", r"\mathbb{R} \to \mathbb{F}", r"rounding to the nearest double; $\mathbb{F} \subset \mathbb{R}$ is the set of doubles"),
                (r"\delta", r"\mathbb{R}", r"the relative rounding error of one operation, $\lvert \delta \rvert \le \epsilon / 2$"),
                (r"H_n", r"\mathbb{R}^{n \times n}", r"the Hilbert matrix of §3, with $b = H_n \mathbf 1$"),
                (r"\epsilon", r"\mathbb{R}_{>0}", r"machine epsilon for doubles, $2^{-52}$; not the $\varepsilon$ above"),
                connects=r"Given the linear system $Ax = b$ and a nonzero computed solution "
                r"$\hat x \in \mathbb{R}^{n}$, backward error analysis asks for perturbations "
                r"$(\Delta A, \Delta b) \in \mathbb{R}^{n \times n} \times \mathbb{R}^{n}$ so that "
                r"$(A + \Delta A)\hat x = b + \Delta b$ holds exactly. Measuring their relative size by "
                r"$\varepsilon \ge 0$ yields the backward error $\eta(\hat x)$ as the smallest admissible "
                r"$\varepsilon$, computed directly from the residual $r = b - A\hat x$ and norms of $A$, "
                r"$b$, and $\hat x$. Combining the algorithm-owned $\eta(\hat x)$ with the problem-owned "
                r"$\kappa(A)$ bounds the forward error $\lVert \hat x - x \rVert / \lVert x \rVert$, which "
                r"the experiment compares for `solve` and `inv(A) @ b` on the dimensionless family $H_n$.",
                notes={
                    r"$\varepsilon$ vs $\epsilon$ — perturbation bound against machine epsilon": r"$\varepsilon \ge 0$ "
                    r"is a dummy variable ranging over candidate relative perturbation sizes such that "
                    r"$\lVert \Delta A \rVert \le \varepsilon \lVert A \rVert$ and "
                    r"$\lVert \Delta b \rVert \le \varepsilon \lVert b \rVert$. $\epsilon = 2^{-52}$ is the "
                    r"fixed double-precision machine epsilon; an algorithm is backward stable when "
                    r"$\eta(\hat x)$ stays a modest multiple of $\epsilon$.",
                    r"$\eta(\hat x)$ — backward error": r"Defined as the minimum feasible $\varepsilon$ over "
                    r"all $(\Delta A, \Delta b)$ making $\hat x$ an exact solution; it is dimensionless and "
                    r"requires $\hat x \ne 0$ (and $b \ne 0$ for relative scaling). Do not confuse "
                    r"$\eta(\hat x)$ with the relative residual $\lVert r \rVert / \lVert b \rVert$, which "
                    r"only perturbs $b$ and omits the $\lVert A \rVert \lVert \hat x \rVert$ term in the "
                    r"denominator.",
                    r"$\Delta A$ and $\Delta b$ — data perturbations": r"$\Delta A \in \mathbb{R}^{n \times n}$ "
                    r"carries the units of $A$ and $\Delta b \in \mathbb{R}^{n}$ carries the units of $b$, so "
                    r"the ratios $\lVert \Delta A \rVert / \lVert A \rVert$ and "
                    r"$\lVert \Delta b \rVert / \lVert b \rVert$ are dimensionless. They are a "
                    r"thought-experiment device: they need not be the actual rounding errors made during "
                    r"execution.",
                    r"$\mathrm{fl}$ and $\delta$ — floating-point rounding model": r"$\mathrm{fl} : \mathbb{R} \to \mathbb{F}$ "
                    r"rounds a real number to its nearest IEEE 754 double in $\mathbb{F} \subset \mathbb{R}$, "
                    r"satisfying $\mathrm{fl}(z) = z(1 + \delta)$ with $\lvert \delta \rvert \le \epsilon / 2$ "
                    r"(away from overflow and underflow). This $\delta$ is a per-operation rounding error, "
                    r"not the $(1, 1)$ pivot of §2.",
                },
            ),
            mo.md(r"""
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
            """),
            order4,
        ]
    )
    return (order4,)


@app.cell
def _(hilbert, mo, order4):
    _r = hilbert.filter(hilbert["n"] == order4.value).to_dicts()[0]
    _m, _e = f"{_r['kappa']:.1e}".split("e")
    mo.md(
        rf"""
        | $n = {order4.value}$ | backward error $\eta$ | forward error | $\kappa\eta$ | $\kappa\epsilon$ |
        |---|---|---|---|---|
        | `np.linalg.solve(H, b)` | {_r["eta solve"]:.1e} | {_r["error"]:.1e} | {_r["kappa"] * _r["eta solve"]:.1e} | {_r["kappa"] * 2.0**-52:.1e} |
        | `np.linalg.inv(H) @ b` | {_r["eta inverse"]:.1e} | {_r["error inverse"]:.1e} | {_r["kappa"] * _r["eta inverse"]:.1e} | |

        $\kappa_2(H_{{{order4.value}}}) = {_m} \times 10^{{{int(_e)}}}$. Where $\kappa\eta \ge 1$ the
        bound says nothing; the inverse's forward error can still sit near $\kappa\epsilon$,
        which is why the defect goes unnoticed. Backward stability is the stronger promise:
        the answer is the exact answer to data you could have been given.
        """
    )


@app.cell
def _(alt, hilbert, learn, mo, np):
    _long = (
        hilbert.select("n", "eta solve", "eta inverse")
        .rename({"eta solve": "LU solve", "eta inverse": "inverse times b"})
        .unpivot(index="n", variable_name="method", value_name="backward error")
    )
    _eps = float(np.finfo(float).eps)
    _chart = alt.Chart(_long).mark_line(point=True).encode(
        x=alt.X("n:Q", title="Hilbert order n"),
        y=alt.Y("backward error:Q", scale=alt.Scale(type="log"), title="backward error η"),
        color="method:N",
    ) + alt.Chart(hilbert.select("n").with_columns(eps=_eps)).mark_rule(strokeDash=[4, 4], color="#9c9c9c").encode(
        y="eps:Q"
    )
    _last = hilbert.row(-1, named=True)
    mo.vstack(
        [
            learn.style(_chart),
            learn.watch_out(
                "Writing `x = inv(A) @ b`.",
                f"At $n = 12$ the inverse's backward error is {_last['eta inverse']:.1e} against "
                f"LU's {_last['eta solve']:.1e} (the dashed line is $\\epsilon$). Inversion also "
                "costs about $n^3$ multiply-adds against LU's $n^3/3$. The inverse is useful when "
                "you need its entries; to apply it, solve.",
                "compute $\\eta$ for your answer. Near $\\epsilon$, the solver did its job and any "
                "remaining error is $\\kappa$'s.",
            ),
            learn.breaks(learn.bank.breaks("m03", 4)),
        ]
    )


@app.cell
def _(np, pl, sl):
    _t = np.linspace(0.0, 1.0, 50)
    _eps = float(np.finfo(float).eps)
    _rows = []
    for _d in range(1, 16):
        _A = np.vander(_t, _d + 1, increasing=True)
        _x = np.ones(_d + 1)
        _b = _A @ _x
        _q, _r = np.linalg.qr(_A)
        _normal = np.linalg.solve(_A.T @ _A, _A.T @ _b)
        _qr = sl.solve_triangular(_r, _q.T @ _b)
        _k = np.linalg.cond(_A)
        _rows.append(
            {
                "degree": _d,
                "kappa": _k,
                "kappa normal": np.linalg.cond(_A.T @ _A),
                "normal equations": max(np.linalg.norm(_normal - _x) / np.linalg.norm(_x), 1e-17),
                "QR": max(np.linalg.norm(_qr - _x) / np.linalg.norm(_x), 1e-17),
                "κε": _k * _eps,
                "κ²ε": _k**2 * _eps,
            }
        )
    fits = pl.DataFrame(_rows)
    return (fits,)


@app.cell
def _(learn, mo):
    degree = mo.ui.slider(1, 15, value=6, step=1, label="polynomial degree d")
    mo.vstack(
        [
            mo.md(r"""
            ## 5. Least squares: normal equations against QR
            """),
            learn.setting(
                r"Given $A \in \mathbb{R}^{m \times (d+1)}$ with $m > d + 1$ and full column rank, and "
                r"$b \in \mathbb{R}^{m}$, find $x^* = \arg\min_{x \in \mathbb{R}^{d+1}} \lVert Ax - b \rVert_2$, "
                r"once through the normal equations and once through $A = QR$; compare each computed "
                r"$\hat x$ with $x^*$.",
                ("m", r"\mathbb{N}", r"the number of data points, $m = 50$"),
                ("d", r"\{1, 2, \dots, 15\}", "the polynomial degree, set by the slider"),
                (r"t_i", r"[0, 1]", r"the sample points, equally spaced, $i \in \{1, \dots, m\}$"),
                ("A", r"\mathbb{R}^{m \times (d+1)}", r"the Vandermonde matrix $A_{ij} = t_i^{\,j}$, $j \in \{0, \dots, d\}$; full column rank"),
                ("b", r"\mathbb{R}^{m}", r"the data, $b = A\mathbf 1$, so the fit is exact"),
                (r"x,\ x^*,\ \hat x", r"\mathbb{R}^{d+1}", r"the coefficients, the minimiser ($x^* = \mathbf 1$) and a computed one"),
                (r"A^{\mathsf T}A", r"\mathbb{R}^{(d+1) \times (d+1)}", "the Gram matrix of the normal equations, symmetric positive definite"),
                ("Q", r"\mathbb{R}^{m \times (d+1)}", r"orthonormal columns, $Q^{\mathsf T}Q = I$"),
                ("R", r"\mathbb{R}^{(d+1) \times (d+1)}", "upper-triangular and nonsingular"),
                ("U", r"\mathbb{R}^{m \times (d+1)}", r"orthonormal columns: the left factor of the thin SVD $A = U\Sigma V^{\mathsf T}$"),
                (r"\Sigma,\ V", r"\mathbb{R}^{(d+1) \times (d+1)}", r"$\Sigma = \mathrm{diag}(\sigma_1, \dots, \sigma_{d+1})$ with $\sigma_1 \ge \dots \ge \sigma_{d+1} > 0$; $V$ orthogonal"),
                (r"\kappa(\cdot)", r"[1, \infty)", r"the 2-norm condition number $\sigma_{\max} / \sigma_{\min}$ of a matrix of full column rank"),
                (r"\theta", r"[0, \pi/2]", r"the angle between $b$ and the range of $A$; here $\theta = 0$"),
                (r"\epsilon", r"\mathbb{R}_{>0}", r"machine epsilon for doubles, $2^{-52}$"),
                connects=r"Sampling $m = 50$ points $t_i \in [0, 1]$ and choosing a degree "
                r"$d \in \{1, \dots, 15\}$ builds the tall Vandermonde matrix "
                r"$A \in \mathbb{R}^{m \times (d+1)}$ of full column rank, which maps polynomial "
                r"coefficients $x \in \mathbb{R}^{d+1}$ to fitted values $Ax \in \mathbb{R}^{m}$. With data "
                r"$b = A\mathbf 1 \in \mathbb{R}^{m}$, the exact minimiser of $\lVert Ax - b \rVert_2$ is "
                r"$x^* = \mathbf 1$ (angle $\theta = 0$). Two factorisations produce computed coefficients "
                r"$\hat x \in \mathbb{R}^{d+1}$: forming the square Gram matrix $A^{\mathsf T}A$ for the "
                r"normal equations, or factorising $A = QR$ directly; the thin SVD $A = U\Sigma V^{\mathsf T}$ "
                r"defines $\kappa(\cdot)$ for comparing their conditioning in double precision ($\epsilon$). "
                r"All quantities are dimensionless.",
                notes={
                    r"$A$ — Vandermonde matrix of degree $d$": r"Has shape $m \times (d + 1)$ because a "
                    r"degree-$d$ polynomial $c_0 + c_1 t + \dots + c_d t^d$ has $d + 1$ coefficients, indexed "
                    r"$j \in \{0, \dots, d\}$ with $A_{ij} = t_i^{\,j}$. Because the $m = 50$ nodes $t_i$ are "
                    r"distinct and $m > d + 1$, $A$ has full column rank $d + 1$.",
                    r"$Q$ and $R$ — thin QR factors": r"$Q \in \mathbb{R}^{m \times (d+1)}$ is rectangular "
                    r"with orthonormal columns, so $Q^{\mathsf T}Q = I_{d+1}$ (whereas $QQ^{\mathsf T}$ is "
                    r"the $m \times m$ orthogonal projector onto the column space of $A$, not $I_m$). "
                    r"$R \in \mathbb{R}^{(d+1) \times (d+1)}$ is square, upper-triangular, and nonsingular "
                    r"whenever $A$ has full column rank.",
                    r"$U$, $\Sigma$, $V$ — thin SVD of a tall matrix": r"Like $Q$, "
                    r"$U \in \mathbb{R}^{m \times (d+1)}$ has orthonormal columns ($U^{\mathsf T}U = I_{d+1}$), "
                    r"while $\Sigma = \mathrm{diag}(\sigma_1, \dots, \sigma_{d+1})$ and "
                    r"$V \in \mathbb{R}^{(d+1) \times (d+1)}$ are square with $V^{\mathsf T}V = VV^{\mathsf T} = I_{d+1}$. "
                    r"Do not confuse this $U$ with the upper-triangular factor $U$ of LU in §§1–2.",
                    r"$\kappa(\cdot)$ for a rectangular matrix": r"For a tall matrix $A$ of full column rank, "
                    r"$A^{-1}$ does not exist, so $\kappa_2(A)$ is defined via the singular values as "
                    r"$\sigma_{\max} / \sigma_{\min} = \sigma_1 / \sigma_{d+1} \in [1, \infty)$. For a square "
                    r"SPD matrix such as $A^{\mathsf T}A$, this agrees with "
                    r"$\lVert \cdot \rVert_2 \lVert (\cdot)^{-1} \rVert_2$.",
                    r"$\theta$ — residual angle": r"The angle in $[0, \pi/2]$ between $b$ and its projection "
                    r"$Ax^*$ onto the column space of $A$, satisfying "
                    r"$\sin\theta = \lVert b - Ax^* \rVert_2 / \lVert b \rVert_2$ (when $b \ne 0$). Setting "
                    r"$b = A\mathbf 1$ makes $\theta = 0$ so the experiment isolates zero-residual behaviour.",
                },
            ),
            mo.md(r"""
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
            """),
            degree,
        ]
    )
    return (degree,)


@app.cell
def _(degree, fits, mo):
    _r = fits.filter(fits["degree"] == degree.value).to_dicts()[0]
    mo.md(
        rf"""
        | $d$ | $\kappa(A)$ | $\kappa(A^\top A)$ | $\kappa(A)^2$ | normal equations error | QR error |
        |---|---|---|---|---|---|
        | {degree.value} | {_r["kappa"]:.1e} | {_r["kappa normal"]:.1e} | {_r["kappa"] ** 2:.1e} | {_r["normal equations"]:.1e} | {_r["QR"]:.1e} |
        """
    )


@app.cell
def _(alt, fits, learn):
    _m, _e = f"{fits.filter(fits['degree'] == 11)['kappa'][0]:.1e}".split("e")
    ls_q = learn.Question(
        prompt=f"At degree 11, $\\kappa(A) = {_m} \\times 10^{{{int(_e)}}}$. The normal equations' relative error "
        "in the coefficients is about",
        options={
            "1e-8, the same as QR": (
                "QR's error is about $\\kappa\\epsilon$. The normal equations solve a system "
                "whose condition number is $\\kappa^2$."
            ),
            "1e-16, because Cholesky is backward stable": (
                "Cholesky is backward stable for $A^\\top A$, but the forward error is "
                "$\\kappa(A^\\top A)$ times that, and $\\kappa(A^\\top A) = \\kappa(A)^2$."
            ),
            "1e-1 or worse: almost every digit is gone": (
                "$\\kappa^2\\epsilon$ is of order 1. Squaring a condition number of $10^8$ "
                "uses up all sixteen digits."
            ),
        },
        answer="1e-1 or worse: almost every digit is gone",
        revisit="m03 §5",
    )
    _methods = fits.select("degree", "normal equations", "QR").unpivot(
        index="degree", variable_name="method", value_name="relative error"
    )
    _refs = fits.select("degree", "κε", "κ²ε").unpivot(
        index="degree", variable_name="reference", value_name="relative error"
    )
    _labels = _refs.filter(_refs["degree"] == 9)
    ls_chart = learn.style(
        alt.Chart(_methods).mark_line(point=True).encode(
            x=alt.X("degree:Q", title="degree d"),
            y=alt.Y("relative error:Q", scale=alt.Scale(type="log"), title="relative error"),
            color="method:N",
        )
        + alt.Chart(_refs).mark_line(strokeDash=[4, 4], color="#9c9c9c").encode(
            x="degree:Q", y="relative error:Q", detail="reference:N"
        )
        + alt.Chart(_labels).mark_text(dx=14, dy=-8, color="#9c9c9c").encode(
            x="degree:Q", y="relative error:Q", text="reference:N"
        )
    )
    ls_pred = learn.predict(ls_q)
    ls_pred
    return ls_chart, ls_pred, ls_q


@app.cell
def _(fits, learn, ls_chart, ls_pred, ls_q, mo):
    _r = fits.filter(fits["degree"] == 11).to_dicts()[0]
    mo.vstack(
        [
            learn.reveal(
                ls_q,
                ls_pred.value,
                mo.vstack(
                    [
                        ls_chart,
                        mo.md(
                            f"At degree 11 the normal equations miss by {_r['normal equations']:.1e} "
                            f"and QR by {_r['QR']:.1e}. Each method tracks its dashed line: QR "
                            "follows $\\kappa\\epsilon$, the normal equations $\\kappa^2\\epsilon$. "
                            "With a non-zero fit residual even QR picks up a "
                            "$\\kappa^2\\tan\\theta$ term, where $\\theta$ is the angle between "
                            "$b$ and the range of $A$; the normal equations pay $\\kappa^2$ "
                            "whatever $\\theta$ is. An error of exactly 0 is drawn at "
                            "$10^{-17}$, so the log axis can show it."
                        ),
                    ]
                ),
            ),
            learn.breaks(learn.bank.breaks("m03", 5)),
        ]
    )


@app.cell
def _(learn, mo):
    gap = mo.ui.slider(-16, 0, value=-4, step=0.5, label="t = 10^k, k =")
    copy_row = mo.ui.checkbox(label="add a fourth rule: a copy of row 1")
    mo.vstack(
        [
            mo.md(r"""
            ## 6. The SVD shows rank
            """),
            learn.setting(
                r"Given $A \in \mathbb{R}^{m \times n}$ and a tolerance $\mathrm{rtol} > 0$, find the "
                r"numerical rank, the number of singular values $\sigma_i > \mathrm{rtol}\,\sigma_1$, and the left "
                r"singular vectors of the discarded $\sigma_i$, which name the dependent rows; apply it to "
                r"the constraint Jacobian $J(t)$, with and without a copied row.",
                (r"m,\ n", r"\mathbb{N}", r"rows (rules) and columns (unknowns); here $n = 3$ and $m \in \{3, 4\}$"),
                (r"A,\ J(t)", r"\mathbb{R}^{m \times n}", r"a general matrix, and the example $\begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 1 & 1 & t \end{pmatrix}$, with $(1, 0, 0)$ appended as row 4 when the box is ticked"),
                ("t", r"\{10^{-16}, 10^{-15.5}, \dots, 1\}", r"how far row 3 is from the sum of rows 1 and 2; the slider sets $t = 10^{k}$"),
                (r"U,\ V", r"O(m),\ O(n)", r"orthogonal matrices of left and right singular vectors, $A = U\Sigma V^{\mathsf T}$"),
                (r"\Sigma", r"\mathbb{R}^{m \times n}", r"zero except $\Sigma_{ii} = \sigma_i$"),
                (r"\sigma_i", r"[0, \infty)", r"the singular values, $\sigma_1 \ge \sigma_2 \ge \dots \ge \sigma_{\min(m, n)}$"),
                (r"\kappa_2", r"[1, \infty]", r"$\sigma_1 / \sigma_n$ for $m \ge n$; infinite when $\sigma_n = 0$"),
                (r"\mathrm{rtol}", r"(0, 1)", r"the relative threshold; otkd uses $10^{-10}$"),
                (r"\operatorname{rank}", r"\{0, \dots, \min(m, n)\}", "the number of singular values above the threshold"),
                (r"w", r"\mathbb{R}^{m}", r"a left singular vector for a discarded $\sigma_i$: $w^{\mathsf T}A \approx 0$, and its nonzero entries are the rows in the dependence"),
                connects=r"Given any matrix $A \in \mathbb{R}^{m \times n}$ — here the constraint Jacobian "
                r"$J(t)$ with $n = 3$ unknowns and $m \in \{3, 4\}$ rows controlled by $t$ and the "
                r"duplicate-row toggle — the full SVD $A = U\Sigma V^{\mathsf T}$ separates orthogonal row "
                r"and column bases $U \in O(m)$, $V \in O(n)$ from the ordered singular values "
                r"$\sigma_1 \ge \dots \ge \sigma_{\min(m, n)} \ge 0$ in $\Sigma$. Comparing each $\sigma_i$ "
                r"against the relative cutoff $\mathrm{rtol}\,\sigma_1$ yields the numerical "
                r"$\operatorname{rank}$, while $\kappa_2 = \sigma_1 / \sigma_n$ measures conditioning when "
                r"$m \ge n$. Any discarded singular value comes with a left singular vector "
                r"$w \in \mathbb{R}^{m}$ (a column of $U$) whose nonzero components identify the dependent "
                r"rows; all entries in the example are dimensionless.",
                notes={
                    r"$U \in O(m)$ and $V \in O(n)$ — full SVD orthogonal factors": r"$O(m)$ is the group of "
                    r"square $m \times m$ orthogonal matrices ($U^{\mathsf T}U = UU^{\mathsf T} = I_m$), and "
                    r"likewise $V \in O(n)$. Unlike the thin SVD of §5, the full SVD keeps all $m$ columns of "
                    r"$U$ even when $m > n$, because the extra columns span the left null space where "
                    r"redundant-row dependencies live.",
                    r"$\Sigma$ and $\sigma_i$ — rectangular diagonal matrix and singular values": r"$\Sigma \in \mathbb{R}^{m \times n}$ "
                    r"has the same shape as $A$, holding $\sigma_1 \ge \sigma_2 \ge \dots \ge \sigma_{\min(m, n)} \ge 0$ "
                    r"on its main diagonal and zeros elsewhere. Zero singular values are allowed here (unlike "
                    r"§5's full-rank case), signalling exact rank deficiency.",
                    r"$\kappa_2 \in [1, \infty]$ — extended condition number": r"Defined as $\sigma_1 / \sigma_n$ "
                    r"for $m \ge n$, with the convention $\kappa_2 = \infty$ when $\sigma_n = 0$ (and "
                    r"$\sigma_1 > 0$). It differs from the truncated ratio "
                    r"$\sigma_1 / \sigma_{\operatorname{rank}}$ computed after discarding singular values "
                    r"below $\mathrm{rtol}\,\sigma_1$.",
                    r"$\mathrm{rtol}$ and $\operatorname{rank}$ — numerical rank": r"Exact algebraic rank "
                    r"jumps discontinuously at $\sigma_i = 0$, whereas floating-point rounding turns exact "
                    r"zeros into tiny nonzero numbers. Numerical rank counts $\sigma_i > \mathrm{rtol}\,\sigma_1$ "
                    r"using a dimensionless relative threshold (otkd sets $\mathrm{rtol} = 10^{-10}$), so "
                    r"scaling $A$ by any nonzero constant leaves the rank unchanged.",
                    r"$w$ — left singular vector for a discarded $\sigma_i$": r"A unit column of $U$ paired "
                    r"with a singular value $\sigma_i \le \mathrm{rtol}\,\sigma_1$, or with one of the extra "
                    r"$m - n$ zero rows of $\Sigma$ when $m > n$. Since $w^{\mathsf T}A = \sigma_i v_i^{\mathsf T}$, "
                    r"the linear combination $\sum_{j=1}^{m} w_j A_{j,:}$ is near zero, so the nonzero entries "
                    r"of $w$ pinpoint the rows involved in the dependence.",
                },
            ),
            mo.md(r"""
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
            """),
            mo.hstack([gap, copy_row], justify="start"),
        ]
    )
    return copy_row, gap


@app.cell
def _(alt, learn, np, pl):
    _rows = []
    for _k in np.arange(-16, 0.5, 0.5):
        _s = np.linalg.svd(np.array([[1, 0, 0], [0, 1, 0], [1, 1, 10.0**_k]]), compute_uv=False)
        _rows += [{"t": 10.0**_k, "value": _v, "series": f"σ{_i + 1}"} for _i, _v in enumerate(_s)]
        _rows.append({"t": 10.0**_k, "value": 1e-10 * _s[0], "series": "threshold"})
    _df = pl.DataFrame(_rows)
    sv_chart = learn.style(
        alt.Chart(_df.filter(_df["series"] != "threshold")).mark_line().encode(
            x=alt.X("t:Q", scale=alt.Scale(type="log", reverse=True), title="t"),
            y=alt.Y("value:Q", scale=alt.Scale(type="log"), title="singular value"),
            color="series:N",
        )
        + alt.Chart(_df.filter(_df["series"] == "threshold")).mark_line(strokeDash=[4, 4], color="#9c9c9c").encode(
            x="t:Q", y="value:Q"
        )
    )
    rank_q = learn.Question(
        prompt="At $t = 10^{-12}$, what rank does otkd's rule give $J(t)$?",
        options={
            "3: no row is exactly a combination of the others": (
                "Exactly, yes; numerically, no. $\\sigma_3 \\approx t/\\sqrt 3$ falls below "
                "$10^{-10}\\sigma_1$ near $t = 3 \\times 10^{-10}$, and the rule counts it as zero."
            ),
            "2: the smallest singular value is below the threshold": (
                "$\\sigma_3 \\approx 6 \\times 10^{-13}$ against a threshold near "
                "$1.7 \\times 10^{-10}$. A rule that is the sum of two others to twelve digits "
                "adds no information a double can hold."
            ),
            "It depends on the right-hand side": (
                "Rank is a property of the matrix alone. The right-hand side decides whether "
                "a rank-deficient system is consistent, not what the rank is."
            ),
        },
        answer="2: the smallest singular value is below the threshold",
        revisit="m03 §6",
    )
    rank_pred = learn.predict(rank_q)
    rank_pred
    return rank_pred, rank_q, sv_chart


@app.cell
def _(learn, rank_pred, rank_q, sv_chart):
    learn.reveal(rank_q, rank_pred.value, sv_chart)


@app.cell
def _(copy_row, gap, left_null, mo, np):
    _J = np.array([[1, 0, 0], [0, 1, 0], [1, 1, 10.0**gap.value]])
    if copy_row.value:
        _J = np.vstack([_J, [1, 0, 0]])
    _rank, _null, _s = left_null(_J)
    _names = [f"row {i + 1}" for i in range(_J.shape[0])]
    _dependent = [n for n, w in zip(_names, np.max(np.abs(_null), axis=1)) if w > 1e-10] if _null.shape[1] else []
    _kind = "under" if _rank < _J.shape[1] else ("square" if _J.shape[0] == _rank else "redundant")
    _solver = {"square": "Newton, an LU solve per step (§1–2)", "redundant": "least squares (§5)",
               "under": "none: refuse, a freedom is unconstrained"}[_kind]
    mo.md(
        rf"""
        | singular values | rank | rows | verdict | solver | rows in the dependence | condition as `diagnose` reports it | $\sigma_1/\sigma_{{\min}}$ |
        |---|---|---|---|---|---|---|---|
        | {", ".join(f"{v:.2e}" for v in _s)} | {_rank} | {_J.shape[0]} | **{_kind}** | {_solver} | {", ".join(_dependent) or "none"} | {_s[0] / _s[_rank - 1]:.2e} | {_s[0] / _s[-1]:.2e} |

        `diagnose` reports the condition of the part it keeps, $\sigma_1/\sigma_{{\text{{rank}}}}$:
        when the rank drops, that number falls back to order 1, because the near-dependence
        has been moved out of the conditioning and into the rank. The left singular vectors
        for the discarded $\sigma$ name the rows in the dependence: with the copied row and
        $t$ visible, rows 1 and 4.
        """
    )


@app.cell
def _(System, diagnose, learn, mo):
    mo.vstack(
        [
            mo.md(
                "This is the bridge to the S track. `System.classify` counts the rank of the "
                "constraint Jacobian at the design pose with exactly this rule and picks the "
                "solver: rank below the number of unknowns is under-determined; rank equal to the "
                "number of rows is square and goes to Newton, whose step is `np.linalg.solve` "
                "with a `lstsq` fallback; more rows than rank is redundant and goes to least "
                "squares. `diagnose` is the same SVD, kept to name the redundant rows."
            ),
            learn.source(System.classify, diagnose),
            learn.breaks(learn.bank.breaks("m03", 6)),
        ]
    )


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** The book's matrix "
        "$A = \\begin{pmatrix} 1 & 1000 \\\\ 0 & 1 \\end{pmatrix}$ has $\\|A\\|_\\infty = 1001$ "
        "(largest absolute row sum) and $A^{-1} = \\begin{pmatrix} 1 & -1000 \\\\ 0 & 1 "
        "\\end{pmatrix}$, so $\\|A^{-1}\\|_\\infty = \\;?$ Enter "
        "$\\kappa_\\infty(A) = \\|A\\|_\\infty\\|A^{-1}\\|_\\infty$.",
        step=1,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, np):
    _A = np.array([[1.0, 1000.0], [0.0, 1.0]])
    learn.check(
        faded_a.value,
        answer=np.linalg.norm(_A, np.inf) * np.linalg.norm(np.linalg.inv(_A), np.inf),
        tolerance=1,
        worked="$\\|A^{-1}\\|_\\infty = 1 + 1000 = 1001$, so $\\kappa_\\infty = 1001^2 = 1002001$: "
        "about six digits lost. That is why a $10^{-3}$ change in $b_2$ moves $x_1$ by 1.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** A least-squares fit with zero residual has "
        "$\\kappa(A) = 10^5$. You solve it with the normal equations in double precision. Enter "
        "$\\log_{10}$ of the relative error you expect.",
        step=0.01,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "What is $\\kappa(A^\\top A)$ in terms of $\\kappa(A)$?",
                "The error of a backward-stable solve is about $\\kappa\\epsilon$ for the system "
                "it actually solves, with $\\epsilon \\approx 2.2 \\times 10^{-16}$.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn, math, np):
    learn.check(
        faded_b.value,
        answer=math.log10((1e5) ** 2 * float(np.finfo(float).eps)),
        tolerance=0.5,
        worked="$\\kappa(A^\\top A) = 10^{10}$, so the error is about "
        "$10^{10} \\times 2.2 \\times 10^{-16} = 2.2 \\times 10^{-6}$, and "
        "$\\log_{10} \\approx -5.7$. QR would give about $\\kappa\\epsilon \\approx 2 \\times 10^{-11}$. "
        "§5's table at degree 7 has $\\kappa(A)$ near $10^5$: compare.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** Newton's method on $n = 2000$ unknowns with a dense "
        "Jacobian converges in 6 steps. Enter the total elimination work in units of $10^9$ "
        "multiply-adds.",
        step=0.1,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn):
    learn.check(
        faded_c.value,
        answer=6 * 2000**3 / 3 / 1e9,
        tolerance=0.5,
        worked="One factorisation per step at $n^3/3 = 2.67 \\times 10^9$, times 6 steps: "
        "$16 \\times 10^9$. The triangular solves add $6 \\times 2000^2 = 2.4 \\times 10^7$, "
        "under 0.2 per cent.",
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="Each step of a Newton solve has a dense $300 \\times 300$ Jacobian with "
            "$\\kappa \\approx 10^4$. Which method for the step?",
            options={
                "The SVD, every step": (
                    "Correct but several times the cost of LU. Keep the SVD for diagnosing rank, "
                    "not for routine well-conditioned solves."
                ),
                "LU with partial pivoting": (
                    "Square, dense and well conditioned: `np.linalg.solve`, about $n^3/3$ "
                    "multiply-adds, backward stable, and $\\kappa\\epsilon \\approx 10^{-12}$."
                ),
                "The normal equations": (
                    "There is nothing to square away: the system is square. Forming $J^\\top J$ "
                    "would only raise $\\kappa$ to $10^8$."
                ),
            },
            answer="LU with partial pivoting",
        ),
        learn.Question(
            prompt="Fit 6 coefficients to 500 measurements; the design matrix has "
            "$\\kappa \\approx 10^9$. Which method?",
            options={
                "Normal equations with Cholesky, the cheapest": (
                    "$\\kappa^2\\epsilon \\approx 10^{2}$: no digits survive. Cheap and wrong."
                ),
                "LU with partial pivoting on the 500 by 6 matrix": (
                    "LU needs a square matrix. A tall system has no exact solution, only a "
                    "least-squares one."
                ),
                "QR, or the SVD if the rank is in doubt": (
                    "QR keeps $\\kappa$ at $10^9$, so about 7 digits remain. The SVD also shows "
                    "whether a coefficient is undetermined."
                ),
            },
            answer="QR, or the SVD if the rank is in doubt",
        ),
        learn.Question(
            prompt="Evaluate $(1 - \\cos x)/x^2$ at $x = 10^{-8}$. It returns 0; the limit is "
            "$\\tfrac12$. What fixes it?",
            options={
                "Rewrite it as 2 sin squared (x/2) over x squared": (
                    "M01's cure: remove the subtraction of nearly equal numbers. The rewritten form "
                    "returns 0.5 at $x = 10^{-8}$."
                ),
                "Richardson extrapolation from larger x": (
                    "It could approximate the limit, but it treats a cancellation as a "
                    "truncation error. The formula, not the step, is the trouble."
                ),
                "Partial pivoting": (
                    "There is no matrix here. Pivoting cures a small pivot in elimination, a "
                    "different loss with the same flavour."
                ),
            },
            answer="Rewrite it as 2 sin squared (x/2) over x squared",
        ),
        learn.Question(
            prompt="A constraint Jacobian has singular values $2.1,\\ 0.9,\\ 3 \\times 10^{-15}$. "
            "Newton's iteration crawls. What next?",
            options={
                "Tighten Newton's tolerance and run more steps": (
                    "M02: at a singular Jacobian Newton loses quadratic convergence. More steps "
                    "treat the symptom; the model has a dependent rule."
                ),
                "Switch to LU with a better pivot order": (
                    "Pivoting cannot repair a matrix that is singular to working precision. The "
                    "problem, not the algorithm, owns this."
                ),
                "Read the rank from the SVD and find the dependent rows": (
                    "$\\sigma_3/\\sigma_1 \\approx 10^{-15}$ is below otkd's $10^{-10}$, so the rank "
                    "is 2. The left singular vector names the rows to fix or to fit by least squares."
                ),
            },
            answer="Read the rank from the SVD and find the dependent rows",
        ),
    ]
    mixed_form = learn.quiz(mixed, label="Check choices", confidence=False)
    mo.vstack([mo.md("**Mixed practice.** Choose the method, with M01 and M02 in the mix."), mixed_form])
    return mixed, mixed_form


@app.cell
def _(learn, mixed, mixed_form):
    learn.feedback(mixed, mixed_form.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("m03"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("m03"), final.value),
            learn.takeaways(
                [
                    "Elimination is $A = LU$: $n^3/3$ multiply-adds once, then $n^2$ per right-hand side.",
                    "Pivot: a small pivot is the algorithm's failure, and row swaps remove it.",
                    "Forward error $\\le \\kappa \\times$ backward error; $\\log_{10}\\kappa$ is the "
                    "number of digits the problem takes.",
                    "A small residual certifies the solver, not the answer. Solve; do not invert.",
                    "Normal equations square $\\kappa$; QR keeps it; the SVD shows rank, which is "
                    "how otkd chooses between Newton and least squares.",
                ]
            ),
            learn.connection(
                "Name a linear solve you rely on (a fit, a calibration, a Newton step). Do you know "
                "its condition number? Which of its digits would you defend?"
            ),
            learn.answers(
                {
                    "Practice A": "$\\kappa_\\infty = 1001 \\times 1001 = 1002001$.",
                    "Practice B": "about $-5.7$, from $\\kappa(A)^2\\epsilon = 2.2 \\times 10^{-6}$.",
                    "Practice C": "$6 \\times 2000^3/3 = 16 \\times 10^9$ multiply-adds.",
                    "Mixed practice": "LU with partial pivoting; QR (or SVD); rewrite the formula; "
                    "SVD rank and the dependent rows.",
                }
            ),
            learn.derivations(learn.bank.derived("m03")),
        ]
    )


if __name__ == "__main__":
    app.run()
