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
    import scipy.linalg as sl

    import learn

    return alt, learn, math, mo, np, pl, sl


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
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
            """),
            learn.question(
                "Power iteration's vector converges at the rate $|\\lambda_2/\\lambda_1|$. How "
                "fast does its eigenvalue estimate converge, how do you reach an eigenvalue that "
                "is not the largest, and why does everyone call `eigh` instead?"
            ),
            learn.objectives(
                [
                    r"derive power iteration's rate $|\lambda_2/\lambda_1|$ and measure it as "
                    r"an observed ratio of successive errors",
                    "explain why the Rayleigh quotient of a symmetric matrix has twice the digits",
                    r"aim inverse iteration at any eigenvalue with a shift, and predict its rate",
                    "state what symmetry guarantees, and why a non-symmetric eigenvalue can "
                    "move by the square root of a perturbation",
                    "say what `eigh` does (tridiagonal reduction, shifted QR) and when it lies",
                    r"set up $Kx = \omega^2 Mx$ for a mass–spring chain and read its modes",
                ],
                before="M01 (observed rates and orders), M03 (LU, condition number), M04 "
                "(gradient descent); eigenvectors from a first linear-algebra course.",
            ),
        ]
    )


@app.cell
def _(learn):
    square_q = learn.Question(
        prompt="Try first: power iteration on $A$ multiplies the vector's error by about $0.634$ "
        "per step. The Rayleigh-quotient estimate $v^{\\mathsf T}Av$ of $\\lambda_1$ has its "
        "error multiplied per step by about",
        options={
            "0.63, the same as the vector": (
                "That is true for a non-symmetric matrix. For a symmetric one the quotient is "
                "stationary at the eigenvector, so its error is the square of the vector's."
            ),
            "0.40, the square of the vector's rate": (
                "$0.634^2 = 0.402$. The quotient's gradient vanishes at an eigenvector, so a "
                "vector error $\\varepsilon$ gives an eigenvalue error of order $\\varepsilon^2$."
            ),
            "0.80, the square root": (
                "The eigenvalue is a quadratic form in the vector, which squares an error "
                "rather than taking its root."
            ),
        },
        answer="0.40, the square of the vector's rate",
        revisit="m05 §2",
    )
    square_pred = learn.predict(square_q)
    square_pred
    return square_pred, square_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("m05"))
    mo.vstack([mo.md("## Warm-up: remember (closed book)"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("m05"), warm.value)


@app.cell
def _(np):
    def chase(A, u, lam, v, steps):
        u = u / np.linalg.norm(u)
        v = v / np.linalg.norm(v)
        vec, val = [], []
        for _ in range(steps):
            vec.append(np.linalg.norm(v - np.sign(v @ u) * u))
            val.append(abs(v @ A @ v - lam) / abs(lam))
            v = A @ v
            v = v / np.linalg.norm(v)
        return np.array(vec), np.array(val)

    def observed_rate(errors, floor=1e-11):
        ok = np.flatnonzero(errors[1:] > floor)
        k = int(ok[-1]) if len(ok) else 0
        return float(errors[k + 1] / errors[k])

    def steps_to(errors, tol):
        hit = np.flatnonzero(errors < tol)
        return int(hit[0]) if len(hit) else None

    A = np.array([[2.0, 1.0, 0.0], [1.0, 3.0, 1.0], [0.0, 1.0, 4.0]])
    lam_A, U_A = np.linalg.eigh(A)
    return A, U_A, chase, lam_A, observed_rate, steps_to


@app.cell
def _(A, learn, mo, np):
    _v = np.ones(3)
    _rows = ["| $k$ | $A^k v_0$ | $\\lVert A^{k+1}v_0 \\rVert / \\lVert A^k v_0 \\rVert$ |", "|---|---|---|"]
    for _k in range(5):
        _w = A @ _v
        _rows.append(
            f"| {_k} | ({_v[0]:.0f}, {_v[1]:.0f}, {_v[2]:.0f}) | "
            f"{np.linalg.norm(_w) / np.linalg.norm(_v):.4f} |"
        )
        _v = _w
    ratio = mo.ui.slider(0.1, 0.98, value=0.75, step=0.01, label="your ratio r = λ₂/λ₁")
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Power iteration
            """),
            learn.setting(
                r"Given a symmetric $A \in \mathbb{R}^{n \times n}$ whose eigenvalues satisfy "
                r"$\lvert\lambda_1\rvert > \lvert\lambda_2\rvert \ge \dots \ge \lvert\lambda_n\rvert$, "
                r"and a start $v_0 \in \mathbb{R}^n$ with $c_1 \ne 0$, find the dominant eigenpair "
                r"$(\lambda_1, u_1)$, $Au_1 = \lambda_1 u_1$, as the limit of "
                r"$v_{k+1} = Av_k / \lVert Av_k \rVert$; and find how many steps $k$ bring the "
                r"error $e_k$ below a tolerance.",
                ("A", r"\mathbb{R}^{n \times n}", "the matrix, symmetric; the running example has $n = 3$"),
                (r"\lambda_i,\ u_i", r"\mathbb{R},\ \mathbb{R}^n", r"eigenpairs, $Au_i = \lambda_i u_i$, "
                 r"$\lVert u_i \rVert = 1$, $i = 1, \dots, n$, by decreasing $\lvert\lambda_i\rvert$"),
                ("v_0", r"\mathbb{R}^n \setminus \{0\}", "the start; $(1, 1, 1)$ in the table"),
                ("c_i", r"\mathbb{R}", r"coordinates of the start in the eigenvectors, $v_0 = \sum_i c_i u_i$"),
                ("v_k", r"\mathbb{R}^n", r"the normalised iterate after $k \in \mathbb{N}$ steps, $\lVert v_k \rVert = 1$"),
                ("r", "[0, 1)", r"the gap ratio $\lvert\lambda_2/\lambda_1\rvert$; the slider sets it in a "
                 r"$4 \times 4$ symmetric test matrix with eigenvalues $1, r, r/2, r/4$"),
                ("e_k", r"[0, \sqrt 2]", r"the vector error $\lVert v_k \mp u_1 \rVert$, sign chosen to match"),
                (r"m,\ d", r"\mathbb{R}", "the browser kernel's `mix` and `ratio`, entries of its "
                 r"symmetric $2 \times 2$ matrix"),
                connects=(
                    r"Given a symmetric $A \in \mathbb{R}^{n \times n}$, its eigenpairs "
                    r"$(\lambda_i, u_i)$ form an orthonormal basis in which any non-zero start "
                    r"$v_0$ has coordinates $c_i$. Repeatedly applying $A$ and normalising maps "
                    r"$v_k \mapsto v_{k+1} = Av_k / \lVert Av_k \rVert$ on the unit sphere, "
                    r"driving the vector error $e_k$ toward zero whenever $c_1 \ne 0$ and the gap "
                    r"ratio $r = \lvert\lambda_2/\lambda_1\rvert < 1$. All quantities are "
                    r"dimensionless; the slider sets $r$ for a $4 \times 4$ test family to see how "
                    r"the step count $k$ responds, while $m$ and $d$ parameterise the browser "
                    r"kernel's $2 \times 2$ symmetric matrix."
                ),
                notes={
                    r"$\lambda_i,\ u_i$ — ordering and unit length": (
                        r"Eigenpairs are indexed by decreasing magnitude "
                        r"$\lvert\lambda_1\rvert > \lvert\lambda_2\rvert \ge \dots \ge "
                        r"\lvert\lambda_n\rvert$, not by algebraic value (a large negative "
                        r"eigenvalue can be $\lambda_1$). Fixing $\lVert u_i \rVert = 1$ pins "
                        r"the length of each eigenvector but still leaves its sign $\pm u_i$ free."
                    ),
                    r"$c_i$ — eigenbasis coordinates of $v_0$": (
                        r"Because $A$ is symmetric, the $u_i$ are orthonormal and "
                        r"$c_i = u_i^{\mathsf T}v_0$. The requirement $c_1 \ne 0$ says that the "
                        r"start $v_0$ is not orthogonal to the dominant eigenvector $u_1$."
                    ),
                    r"$e_k$ — sign-aligned vector error": (
                        r"Both $+u_1$ and $-u_1$ are valid unit eigenvectors, and $v_k$ flips sign "
                        r"every step whenever $\lambda_1 < 0$. Choosing the sign in "
                        r"$\lVert v_k \mp u_1 \rVert$ to match $v_k$'s side of $u_1$ keeps $e_k$ "
                        r"in $[0, \sqrt{2}]$ instead of jumping to $2$ on a sign flip."
                    ),
                    r"$r$ vs $m,\ d$ — two test families": (
                        r"The slider's $r \in [0, 1)$ is the spectral ratio "
                        r"$\lvert\lambda_2/\lambda_1\rvert$ built directly into the $4 \times 4$ "
                        r"benchmark matrix with eigenvalues $1, r, r/2, r/4$. By contrast, $m$ "
                        r"(`mix`) and $d$ (`ratio`) are raw entries of the browser kernel's "
                        r"$2 \times 2$ matrix $\begin{bmatrix} 1 & m \\ m & d \end{bmatrix}$, "
                        r"not its eigenvalue ratio directly."
                    ),
                },
            ),
            mo.md(r"""
            Start with $v_0 = (1, 1, 1)$ and keep multiplying by $A$. The entries grow, but
            their *proportions* settle, and the stretch factor $\|Av\| / \|v\|$ settles on the
            largest eigenvalue, $3 + \sqrt 3 \approx 4.7321$:
            """),
            mo.md("\n".join(_rows)),
            mo.md(r"""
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
            """),
            learn.figure("nb-m05-eigen", height="520px"),
            ratio,
        ]
    )
    return (ratio,)


@app.cell
def _(chase, np, observed_rate, pl, ratio, steps_to):
    _Q = np.linalg.qr(np.random.default_rng(5).standard_normal((4, 4)))[0]
    _frames, _summary = [], []
    for _label, _r in (("r = 0.5", 0.5), ("r = 0.9", 0.9), ("your r", ratio.value)):
        _B = _Q @ np.diag([1.0, _r, _r / 2, _r / 4]) @ _Q.T
        _vec, _ = chase(_B, _Q[:, 0], 1.0, _Q @ np.full(4, 0.5), 1200)
        _frames.append(
            pl.DataFrame({"step": np.arange(250), "vector error": _vec[:250].clip(1e-17, None), "run": _label})
        )
        _summary.append(
            {"run": _label, "r": _r, "observed rate": round(observed_rate(_vec), 4), "steps to 1e-8": steps_to(_vec, 1e-8)}
        )
    family = pl.concat(_frames)
    family_summary = pl.DataFrame(_summary)
    return family, family_summary


@app.cell
def _(alt, family, learn):
    gap_q = learn.Question(
        prompt="Moving $|\\lambda_2/\\lambda_1|$ from $0.5$ to $0.9$ multiplies the number of "
        "steps to a fixed accuracy by about",
        options={
            "1.8, the ratio of the two rates": (
                "Steps scale as $1/(-\\log r)$, not as $r$: $\\ln 0.5 / \\ln 0.9 = 6.6$."
            ),
            "6.6": (
                "Steps to reach $\\varepsilon$ are about $\\ln\\varepsilon / \\ln r$, so the factor "
                "is $\\ln 0.5 / \\ln 0.9 = 6.6$. Near $r = 1$ it grows like $1/(1-r)$."
            ),
            "0.6, fewer steps because 0.9 is a larger eigenvalue ratio": (
                "A ratio near 1 means the wrong components hardly shrink. Larger $r$ is slower."
            ),
        },
        answer="6.6",
        revisit="m05 §1",
    )
    gap_pred = learn.predict(gap_q)
    gap_chart = learn.style(
        alt.Chart(family)
        .mark_line()
        .encode(
            x=alt.X("step:Q", title="step k"),
            y=alt.Y("vector error:Q", scale=alt.Scale(type="log"), title="‖v_k ∓ u₁‖"),
            color="run:N",
        )
    )
    gap_pred
    return gap_chart, gap_pred, gap_q


@app.cell
def _(family_summary, gap_chart, gap_pred, gap_q, learn, mo):
    _s = {r["run"]: r for r in family_summary.to_dicts()}
    learn.reveal(
        gap_q,
        gap_pred.value,
        mo.vstack(
            [
                gap_chart,
                mo.ui.table(family_summary.to_dicts(), selection=None),
                mo.md(
                    f"Measured: {_s['r = 0.5']['steps to 1e-8']} steps at $r = 0.5$ and "
                    f"{_s['r = 0.9']['steps to 1e-8']} at $r = 0.9$, a factor of "
                    f"{_s['r = 0.9']['steps to 1e-8'] / _s['r = 0.5']['steps to 1e-8']:.1f}. The "
                    "observed rate settles on $r$ exactly: on log axes each run is a straight "
                    "line of slope $\\log_{10} r$."
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            **The browser's kernel.** The book's figure runs this Rust step on the symmetric
            $2 \times 2$ matrix $\begin{bmatrix} 1 & m \\ m & d \end{bmatrix}$ (`mix` $= m$,
            `ratio` $= d$). It multiplies, normalises, and reports $\|Av_k\|$ as the
            eigenvalue: for a unit $v_k$ that is $\sqrt{v_k^{\mathsf T}A^2v_k}$, the Rayleigh
            quotient of $A^2$, so it converges as fast as §2's estimate but returns only
            $|\lambda_1|$. Its angle error compares with one eigenvector angle and ignores the
            sign, so a start with $c_1 < 0$ settles on $-u_1$ and reports an error of $\pi$.
            """),
            learn.source_file("solvers/ot-solve/src/kernels/power.rs", start=57, end=139),
            learn.breaks(learn.bank.breaks("m05", 1)),
        ]
    )


@app.cell
def _(learn, mo):
    eps_slider = mo.ui.slider(-8, -1, value=-3, step=0.5, label="log10 ε, the vector error")
    mo.vstack(
        [
            mo.md(r"""
            ## 2. The Rayleigh quotient
            """),
            learn.setting(
                r"Given a matrix $A \in \mathbb{R}^{n \times n}$, an eigenpair $(\lambda_1, u_1)$ and "
                r"an approximate eigenvector $x = u_1 + \varepsilon w$, find the eigenvalue estimate "
                r"$s \in \mathbb{R}$ that minimises $\lVert Ax - sx \rVert$, and how its error "
                r"$\lvert \rho(x) - \lambda_1 \rvert$ depends on $\varepsilon$, for symmetric $A$ and "
                r"for a non-symmetric $B$.",
                ("A", r"\mathbb{R}^{n \times n}", "symmetric, $A = A^{\\mathsf T}$; the running example, $n = 3$"),
                ("B", r"\mathbb{R}^{3 \times 3}", r"non-symmetric, $B = S\Lambda S^{-1}$ with the same "
                 r"eigenvalues as $A$ and a fixed invertible $S$"),
                (r"\lambda_1,\ u_1", r"\mathbb{R},\ \mathbb{R}^n", r"the eigenpair estimated, "
                 r"$\lVert u_1 \rVert = 1$"),
                ("x", r"\mathbb{R}^n \setminus \{0\}", "the approximate eigenvector"),
                ("w", r"\mathbb{R}^n", r"the direction of the error, $w \perp u_1$, $\lVert w \rVert = 1$"),
                (r"\varepsilon", r"\mathbb{R}_{>0}", r"the size of the vector error; the slider sets "
                 r"$\log_{10}\varepsilon$"),
                (r"\rho", r"\mathbb{R}^n \setminus \{0\} \to \mathbb{R}", r"the Rayleigh quotient, "
                 r"$\rho(x) = x^{\mathsf T}Ax / x^{\mathsf T}x$"),
                (r"\nabla \rho", r"\mathbb{R}^n \setminus \{0\} \to \mathbb{R}^n", "its gradient"),
                connects=(
                    r"Starting from an eigenpair $(\lambda_1, u_1)$ of $A$ (symmetric) or $B$ "
                    r"(non-symmetric with the same spectrum), perturbing $u_1$ by $\varepsilon w$ "
                    r"along a unit orthogonal direction $w \perp u_1$ gives an approximate "
                    r"eigenvector $x \in \mathbb{R}^n \setminus \{0\}$. Evaluating the Rayleigh "
                    r"quotient $\rho : \mathbb{R}^n \setminus \{0\} \to \mathbb{R}$ maps $x$ to "
                    r"the scalar $s$ minimising $\lVert Ax - sx \rVert$, while its gradient "
                    r"$\nabla\rho(x) \in \mathbb{R}^n$ measures how sensitive $\rho$ is to small "
                    r"moves of $x$. Every symbol is dimensionless; the slider sweeps "
                    r"$\log_{10}\varepsilon$ so we can compare $\lvert\rho(x) - \lambda_1\rvert$ "
                    r"for $A$ and $B$ as $\varepsilon$ shrinks."
                ),
                notes={
                    r"$\rho(x)$ — scale-invariant Rayleigh quotient": (
                        r"Defined on $\mathbb{R}^n \setminus \{0\}$ by "
                        r"$\rho(x) = x^{\mathsf T}Ax / x^{\mathsf T}x$ (and likewise with $B$). "
                        r"Rescaling $x \mapsto \alpha x$ ($\alpha \ne 0$) cancels between "
                        r"numerator and denominator, so $\rho(x)$ depends only on the direction "
                        r"of $x$ and simplifies to $x^{\mathsf T}Ax$ when $\lVert x \rVert = 1$."
                    ),
                    r"$w$ and $\varepsilon$ — decomposed vector error": (
                        r"Writing $x = u_1 + \varepsilon w$ with $w \perp u_1$ and "
                        r"$\lVert w \rVert = 1$ isolates the directional error from any harmless "
                        r"rescaling along $u_1$. Orthogonality gives "
                        r"$\lVert x \rVert^2 = 1 + \varepsilon^2$."
                    ),
                    r"$B = S\Lambda S^{-1}$ — same eigenvalues, no symmetry": (
                        r"A similarity transform leaves the spectrum $\Lambda$ unchanged, so $B$ "
                        r"has the exact same eigenvalues as $A$. Because $S$ is invertible but "
                        r"not orthogonal ($S^{-1} \ne S^{\mathsf T}$), $B^{\mathsf T} \ne B$ and "
                        r"its eigenvectors are not mutually orthogonal."
                    ),
                    r"$\nabla \rho(x)$ — gradient in $\mathbb{R}^n$": (
                        r"The map $\nabla\rho : \mathbb{R}^n \setminus \{0\} \to \mathbb{R}^n$ "
                        r"collects the partial derivatives of the scalar $\rho(x)$ with respect "
                        r"to the $n$ coordinates of $x$. Its behaviour at $x = u_1$ governs how "
                        r"$\lvert\rho(x) - \lambda_1\rvert$ responds to $\varepsilon$."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            eps_slider,
        ]
    )
    return (eps_slider,)


@app.cell
def _(A, U_A, eps_slider, lam_A, mo, np):
    _S = np.array([[1.0, 0.6, 0.0], [0.0, 1.0, 0.5], [0.3, 0.0, 1.0]])
    B_ns = _S @ np.diag(lam_A) @ np.linalg.inv(_S)
    _eps = 10.0**eps_slider.value
    _u, _w = U_A[:, 2], U_A[:, 1]
    _x = _u + _eps * _w
    _sym = abs(_x @ A @ _x / (_x @ _x) - lam_A[2])
    _ub = _S[:, 2] / np.linalg.norm(_S[:, 2])
    _wb = np.linalg.qr(np.column_stack([_ub, np.ones(3)]))[0][:, 1]
    _xb = _ub + _eps * _wb
    _ns = abs(_xb @ B_ns @ _xb / (_xb @ _xb) - lam_A[2])
    mo.md(
        rf"""
        | $\varepsilon$ | error of $\rho$, symmetric $A$ | error of $\rho$, non-symmetric $B$ |
        |---|---|---|
        | {_eps:.1e} | {_sym:.2e} | {_ns:.2e} |
        """
    )
    return (B_ns,)


@app.cell
def _(A, B_ns, U_A, alt, chase, lam_A, learn, mo, np, observed_rate, pl, square_pred, square_q):
    _vec, _val = chase(A, U_A[:, 2], lam_A[2], np.ones(3), 40)
    _w, _V = np.linalg.eig(B_ns)
    _i = int(np.argmax(np.abs(_w)))
    _bvec, _bval = chase(B_ns, _V[:, _i].real, _w[_i].real, np.ones(3), 40)
    _rates = {
        "vector, A": observed_rate(_vec),
        "quotient, A": observed_rate(_val),
        "quotient, B": observed_rate(_bval),
    }
    _long = pl.DataFrame(
        {
            "step": np.tile(np.arange(40), 3),
            "error": np.concatenate([_vec, _val, _bval]).clip(1e-17, None),
            "series": np.repeat(list(_rates), 40),
        }
    )
    _chart = (
        alt.Chart(_long)
        .mark_line(point=True)
        .encode(
            x=alt.X("step:Q", title="step k"),
            y=alt.Y("error:Q", scale=alt.Scale(type="log"), title="error (eigenvalue error is relative)"),
            color="series:N",
        )
    )
    learn.reveal(
        square_q,
        square_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md(
                    "Observed rates: "
                    + ", ".join(f"{k} **{v:.3f}**" for k, v in _rates.items())
                    + f". The square of the vector's rate is {_rates['vector, A'] ** 2:.3f}. "
                    "The symmetric eigenvalue reaches rounding in about half the steps the "
                    "vector needs."
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Expecting the doubled digits from any matrix.",
                "The squaring needs $A = A^{\\mathsf T}$. For the non-symmetric $B$, with the same "
                "eigenvalues, the quotient's error falls at the vector's rate, $0.634$, not "
                "$0.402$. (The right estimate there uses the left eigenvector as well: "
                "$y^{\\mathsf T}Bx / y^{\\mathsf T}x$.)",
                "log the eigenvalue's successive differences; their ratio should be the square "
                "of the vector's ratio, and if it equals it, the matrix is not symmetric.",
            ),
            learn.breaks(learn.bank.breaks("m05", 2)),
        ]
    )


@app.cell
def _(learn, mo):
    shift = mo.ui.slider(0.05, 5.95, value=2.55, step=0.1, label="shift σ")
    mo.vstack(
        [
            mo.md(r"""
            ## 3. Inverse iteration and shifts
            """),
            learn.setting(
                r"Given a symmetric $A \in \mathbb{R}^{n \times n}$ and a shift $\sigma \in \mathbb{R}$ "
                r"that is not an eigenvalue of $A$, find the eigenpair $(\lambda, u)$ of $A$ whose "
                r"$\lambda$ is nearest $\sigma$, by power iteration on $(A - \sigma I)^{-1}$ without "
                r"forming the inverse, and find its rate.",
                ("A", r"\mathbb{R}^{n \times n}", r"symmetric; the running example, eigenvalues "
                 r"$3 - \sqrt 3,\ 3,\ 3 + \sqrt 3$"),
                (r"\sigma", r"\mathbb{R} \setminus \{\lambda_1, \dots, \lambda_n\}", "the shift, set by the slider"),
                (r"\mu", r"\mathbb{R}", r"an eigenvalue of $(A - \sigma I)^{-1}$; $\lambda = \sigma + 1/\mu$"),
                (r"\lambda_{\text{near}},\ \lambda_{\text{next}}", r"\mathbb{R}", r"the eigenvalues of $A$ "
                 r"nearest and next nearest $\sigma$"),
                ("P,\\ L,\\ U", r"\mathbb{R}^{n \times n}", r"permutation, unit lower and upper "
                 r"triangular factors, $P(A - \sigma I) = LU$, computed once"),
                (r"v_k,\ w", r"\mathbb{R}^n", r"the iterate and the solve's result, "
                 r"$(A - \sigma I)w = v_k$, $v_{k+1} = w / \lVert w \rVert$"),
                (r"\kappa(A - \sigma I)", r"[1, \infty)", r"the 2-norm condition number (M03)"),
                (r"\rho_k", r"\mathbb{R}", r"Rayleigh quotient iteration's shift at step $k$, "
                 r"$\rho_k = \rho(v_k)$, the Rayleigh quotient of §2"),
                connects=(
                    r"Choosing a shift $\sigma \in \mathbb{R}$ away from the spectrum of symmetric "
                    r"$A$ defines the invertible shifted matrix $A - \sigma I$, whose eigenvalues "
                    r"$\lambda_i - \sigma$ invert to $\mu_i = 1/(\lambda_i - \sigma)$ under "
                    r"$(A - \sigma I)^{-1}$. Factorising $P(A - \sigma I) = LU$ once lets each "
                    r"step solve $(A - \sigma I)w = v_k$ and normalise "
                    r"$v_{k+1} = w/\lVert w \rVert$, targeting the eigenvalue $\lambda_{\text{near}}$ "
                    r"closest to $\sigma$ against its runner-up $\lambda_{\text{next}}$. All "
                    r"quantities are dimensionless; $\kappa(A - \sigma I)$ tracks the shifted "
                    r"matrix's conditioning as $\sigma$ nears an eigenvalue, and "
                    r"$\rho_k = \rho(v_k)$ lets the shift update at every step."
                ),
                notes={
                    r"$\sigma$ and $\mu$ — shifting and inverting the spectrum": (
                        r"Excluding $\{\lambda_1, \dots, \lambda_n\}$ keeps $A - \sigma I$ "
                        r"non-singular so $(A - \sigma I)^{-1}$ exists. An eigenpair $(\mu, u)$ "
                        r"of $(A - \sigma I)^{-1}$ maps back to $A$ via $\lambda = \sigma + 1/\mu$ "
                        r"with the exact same eigenvector $u$."
                    ),
                    r"$\lambda_{\text{near}},\ \lambda_{\text{next}}$ — ordered by distance to $\sigma$": (
                        r"Unlike §1, where eigenvalues were ordered by $\lvert\lambda_i\rvert$, "
                        r"here they are ordered by $\lvert\lambda_i - \sigma\rvert$: "
                        r"$\lambda_{\text{near}}$ minimises that distance and "
                        r"$\lambda_{\text{next}}$ is second closest. Dragging the $\sigma$ slider "
                        r"across the spectrum swaps which eigenvalues of $A$ play each role."
                    ),
                    r"$P,\ L,\ U$ and $w$ — solve without forming the inverse": (
                        r"The LU factorisation $P(A - \sigma I) = LU$ (M03) is computed once for "
                        r"a fixed $\sigma$, then reused to solve $(A - \sigma I)w = v_k$ in "
                        r"$O(n^2)$ work per step. Note $w$ is the unnormalised solve result before "
                        r"rescaling to $v_{k+1} = w/\lVert w \rVert$."
                    ),
                    r"$\kappa(A - \sigma I)$ and $\rho_k$ — near-singular and moving shifts": (
                        r"For symmetric $A$, $\kappa(A - \sigma I) = "
                        r"\max_i\lvert\lambda_i - \sigma\rvert / "
                        r"\min_i\lvert\lambda_i - \sigma\rvert$, which grows arbitrarily large as "
                        r"$\sigma$ approaches $\lambda_{\text{near}}$. Rayleigh quotient iteration "
                        r"replaces the fixed $\sigma$ with $\rho_k = \rho(v_k)$ from §2 at each "
                        r"step $k$, so $A - \rho_k I$ changes and requires a fresh factorisation "
                        r"every step."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            shift,
        ]
    )
    return (shift,)


@app.cell
def _(A, U_A, alt, chase, lam_A, learn, mo, np, observed_rate, pl, shift, sl):
    def inverse_errors(sigma, v, steps):
        lu = sl.lu_factor(A - sigma * np.eye(3))
        u = U_A[:, int(np.argmin(np.abs(lam_A - sigma)))]
        v = v / np.linalg.norm(v)
        errors = []
        for _ in range(steps):
            v = sl.lu_solve(lu, v)
            v = v / np.linalg.norm(v)
            errors.append(np.linalg.norm(v - np.sign(v @ u) * u))
        return np.array(errors), float(v @ A @ v)

    _inv, _found = inverse_errors(shift.value, np.array([1.0, -1.0, 1.0]), 40)
    _pow, _ = chase(A, U_A[:, 2], lam_A[2], np.array([1.0, -1.0, 1.0]), 40)
    _d = np.sort(np.abs(lam_A - shift.value))
    _long = pl.DataFrame(
        {
            "step": np.tile(np.arange(1, 41), 2),
            "vector error": np.concatenate([_inv, _pow]).clip(1e-17, None),
            "method": ["inverse iteration at σ"] * 40 + ["power iteration on A"] * 40,
        }
    )
    mo.vstack(
        [
            learn.style(
                alt.Chart(_long)
                .mark_line(point=True)
                .encode(
                    x=alt.X("step:Q", title="step k"),
                    y=alt.Y("vector error:Q", scale=alt.Scale(type="log")),
                    color="method:N",
                )
            ),
            mo.md(
                rf"""
                | $\sigma$ | eigenvalue found | predicted rate | observed rate |
                |---|---|---|---|
                | {shift.value:.2f} | {_found:.10f} | {_d[0] / _d[1]:.4f} | {observed_rate(_inv):.4f} |
                """
            ),
        ]
    )
    return (inverse_errors,)


@app.cell
def _(learn):
    near_q = learn.Question(
        prompt="Put $\\sigma = 3 + 10^{-10}$, a hair from the eigenvalue 3. Now "
        "$A - \\sigma I$ has condition number about $10^{10}$ (M03: expect to lose ten digits "
        "in the solve). After one step of inverse iteration the eigenvector's error is about",
        options={
            "1, noise: the solve has lost ten digits": (
                "The solve's error is huge, but it points along the eigenvector you want, and "
                "normalising throws away the length. The direction is accurate."
            ),
            "1e-6, six digits left after losing ten": (
                "That treats $\\kappa(A - \\sigma I)$ as a loss in every direction. The lost digits are all in "
                "the length along $u$, which the method discards."
            ),
            "1e-10, then rounding level a step later": (
                "The wanted component grows by $10^{10}$ and the rest by about 1, so one step "
                "leaves a relative error near $10^{-10}$."
            ),
        },
        answer="1e-10, then rounding level a step later",
        revisit="m05 §3",
    )
    near_pred = learn.predict(near_q)
    near_pred
    return near_pred, near_q


@app.cell
def _(A, inverse_errors, lam_A, learn, mo, near_pred, near_q, np):
    _sigma = 3.0 + 1e-10
    _errs, _found = inverse_errors(_sigma, np.array([1.0, -1.0, 1.0]), 3)
    _kappa = np.linalg.cond(A - _sigma * np.eye(3))
    _v = np.ones(3) / np.sqrt(3.0)
    _rqi = ["| step | shift $\\rho_k$ | error of $\\rho_k$ |", "|---|---|---|"]
    for _k in range(5):
        _rho = float(_v @ A @ _v)
        _rqi.append(f"| {_k} | {_rho:.15f} | {np.min(np.abs(lam_A - _rho)):.1e} |")
        if _k < 4:
            _v = np.linalg.solve(A - _rho * np.eye(3), _v)
            _v = _v / np.linalg.norm(_v)
    learn.reveal(
        near_q,
        near_pred.value,
        mo.vstack(
            [
                mo.md(
                    rf"""
                    $\kappa(A - \sigma I)$ = {_kappa:.2e}. Eigenvector errors after steps 1,
                    2, 3: {", ".join(f"{e:.1e}" for e in _errs)}; the eigenvalue found is
                    {_found:.15f}. The near-singularity is the *point* of the method, not a
                    hazard: the closer the shift, the faster it converges. Only an exactly zero
                    pivot fails (at $\sigma = 3$ exactly, LU of this matrix has one), and moving
                    $\sigma$ by $\epsilon\|A\|$ cures it.

                    **Rayleigh quotient iteration** takes this to its end: use the current
                    Rayleigh quotient as the shift at every step. The rate then tends to zero,
                    and for symmetric $A$ the error is cubed each step: the digits roughly
                    triple. From $v_0 = (1,1,1)$:
                    """
                ),
                mo.md("\n".join(_rqi)),
                mo.md(
                    "The price: a new factorisation every step, since the shift moves, and no "
                    "control over *which* eigenvalue it lands on."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m05", 3))


@app.cell
def _(learn, mo):
    delta = mo.ui.slider(-14, -2, value=-10, step=1, label="log10 δ, the size of the perturbation")
    negative = mo.ui.switch(label="perturb by −δ instead of +δ")
    mo.vstack(
        [
            mo.md(r"""
            ## 4. What symmetry guarantees
            """),
            learn.setting(
                r"Given $A \in \mathbb{R}^{n \times n}$ and a perturbation $E \in \mathbb{R}^{n \times n}$ "
                r"with $\lVert E \rVert_2 = \delta$, bound the distance from each eigenvalue of $A + E$ "
                r"to the nearest eigenvalue of $A$: for symmetric $A$, for diagonalisable "
                r"$A = V\Lambda V^{-1}$, and for the defective Jordan block $J$.",
                ("A", r"\mathbb{R}^{n \times n}", r"the matrix; when symmetric, $A = Q\Lambda Q^{\mathsf T}$, "
                 "as for the running example"),
                ("Q", r"\mathbb{R}^{n \times n}", r"orthogonal, $Q^{\mathsf T}Q = I$; its columns are eigenvectors"),
                (r"\Lambda", r"\mathbb{C}^{n \times n}", "diagonal, the eigenvalues"),
                ("V", r"\mathbb{C}^{n \times n}", r"invertible eigenvector matrix of a diagonalisable matrix"),
                (r"\kappa(V)", r"[1, \infty)", r"$\lVert V \rVert_2 \lVert V^{-1} \rVert_2$, M03's condition number"),
                ("E", r"\mathbb{R}^{n \times n}", r"the perturbation: $\pm\delta$ in $A$'s $(1,3)$ and $(3,1)$ "
                 r"entries, or in $J$'s $(2,1)$ entry"),
                (r"\delta", r"\mathbb{R}_{>0}", r"its size; the slider sets $\log_{10}\delta$, the switch its sign"),
                ("J", r"\mathbb{R}^{2 \times 2}", "the Jordan block below: one eigenvalue, one eigenvector"),
                ("e_j", r"\mathbb{R}^n", r"the $j$-th standard basis vector"),
                (r"\kappa(A)", r"[1, \infty)", r"in the M04 aside, $A$'s condition number, "
                 r"$\lambda_{\max}/\lambda_{\min}$ for symmetric positive definite $A$"),
                connects=(
                    r"Adding a perturbation $E \in \mathbb{R}^{n \times n}$ of 2-norm $\delta$ to "
                    r"$A$ (or to the $2 \times 2$ Jordan block $J$) shifts its eigenvalues in "
                    r"$\mathbb{C}$ by an amount governed by the matrix's eigendecomposition. For "
                    r"diagonalisable $A = V\Lambda V^{-1}$, the eigenvector condition number "
                    r"$\kappa(V)$ enters the bound — collapsing to $\kappa(Q) = 1$ when $A$ is "
                    r"symmetric ($V = Q$ orthogonal) — whereas $J$ has no invertible $V$ at all. "
                    r"Every quantity is dimensionless; the slider sets $\log_{10}\delta$ and the "
                    r"switch flips the sign of $E$, while $\kappa(A)$ ties the spectrum back to "
                    r"M04's gradient-descent rate."
                ),
                notes={
                    r"$Q$ vs $V$ — orthogonal versus general eigenbasis": (
                        r"For real symmetric $A$, $Q \in \mathbb{R}^{n \times n}$ satisfies "
                        r"$Q^{\mathsf T}Q = I$, so $Q^{-1} = Q^{\mathsf T}$ and $\kappa(Q) = 1$. "
                        r"For a general diagonalisable matrix, $V \in \mathbb{C}^{n \times n}$ "
                        r"need only be invertible; nearly parallel columns can make $\kappa(V)$ "
                        r"arbitrarily large."
                    ),
                    r"$\Lambda$ in $\mathbb{C}^{n \times n}$": (
                        r"Even when $A$ and $E$ have purely real entries, non-symmetric matrices "
                        r"can have complex eigenvalues, so $\Lambda$ and $V$ live over "
                        r"$\mathbb{C}$ in general. Symmetry restricts both $\Lambda$ and $Q$ to "
                        r"$\mathbb{R}^{n \times n}$."
                    ),
                    r"$\kappa(V)$ vs $\kappa(A)$ — two different condition numbers": (
                        r"$\kappa(V) = \lVert V \rVert_2 \lVert V^{-1} \rVert_2$ measures how "
                        r"non-orthogonal the eigenvectors are and controls eigenvalue sensitivity "
                        r"under perturbations $E$. By contrast, "
                        r"$\kappa(A) = \lambda_{\max}/\lambda_{\min}$ (for SPD $A$) measures the "
                        r"spread of the eigenvalues themselves and governs linear-solve and "
                        r"gradient-descent behaviour (M03, M04)."
                    ),
                    r"$J$ and $e_j$ — a defective matrix and its perturbation": (
                        r"The $2 \times 2$ Jordan block $J = \begin{bmatrix} 1 & 1 \\ 0 & 1 "
                        r"\end{bmatrix}$ has repeated eigenvalue $1$ with only a one-dimensional "
                        r"eigenspace, so no invertible $V$ satisfies $J = V\Lambda V^{-1}$. Its "
                        r"perturbation $E = \pm\delta e_2 e_1^{\mathsf T}$ places $\pm\delta$ in "
                        r"the $(2, 1)$ entry, where $e_j$ is the $j$-th standard basis vector."
                    ),
                    r"$\delta$ and $E$ — magnitude and sign": (
                        r"$\delta > 0$ is the 2-norm $\lVert E \rVert_2$ set by the "
                        r"$\log_{10}\delta$ slider. The switch toggles the sign of the perturbed "
                        r"entry (or symmetric corner pair in $A$) between $+\delta$ and $-\delta$."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
        ]
    )
    return delta, negative


@app.cell
def _(A, alt, lam_A, learn, np, pl):
    _ds = np.logspace(-14, -2, 25)
    _rows = []
    for _d in _ds:
        _E = np.zeros((3, 3))
        _E[0, 2] = _E[2, 0] = _d
        _rows.append({"δ": _d, "matrix": "A (symmetric)", "move": float(np.max(np.abs(np.linalg.eigvalsh(A + _E) - lam_A)))})
        _rows.append(
            {"δ": _d, "matrix": "J (Jordan block)", "move": float(np.max(np.abs(np.linalg.eigvals(np.array([[1.0, 1.0], [_d, 1.0]])) - 1.0)))}
        )
    moves = pl.DataFrame(_rows).with_columns(pl.col("move").clip(1e-17, None))
    jordan_q = learn.Question(
        prompt="Perturb one entry of $J$ by $\\delta = 10^{-10}$. Its eigenvalues move by about",
        options={
            "1e-10, the size of the perturbation": (
                "That is the symmetric guarantee. $J$ has no eigenbasis, and its eigenvalues "
                "move by $\\sqrt{\\delta} = 10^{-5}$."
            ),
            "1e-5": (
                "The characteristic polynomial is $(1-\\lambda)^2 - \\delta$, so "
                "$\\lambda = 1 \\pm \\sqrt\\delta$: a perturbation in the tenth digit moves the "
                "eigenvalue in the fifth."
            ),
            "1e-20, the square of the perturbation": (
                "Squaring is what the Rayleigh quotient does to a vector error. Here the root "
                "of the characteristic polynomial takes a square root instead."
            ),
        },
        answer="1e-5",
        revisit="m05 §4",
    )
    jordan_pred = learn.predict(jordan_q)
    jordan_chart = learn.style(
        alt.Chart(moves)
        .mark_line(point=True)
        .encode(
            x=alt.X(
                "δ:Q",
                scale=alt.Scale(type="log"),
                axis=alt.Axis(values=[1e-14, 1e-11, 1e-8, 1e-5, 1e-2], format="~e"),
                title="perturbation δ",
            ),
            y=alt.Y("move:Q", scale=alt.Scale(type="log"), title="largest eigenvalue move"),
            color="matrix:N",
        )
    )
    jordan_pred
    return jordan_chart, jordan_pred, jordan_q


@app.cell
def _(A, delta, jordan_chart, jordan_pred, jordan_q, lam_A, learn, mo, negative, np):
    _kappa = lam_A[2] / lam_A[0]
    _d = (-1.0 if negative.value else 1.0) * 10.0**delta.value
    _E = np.zeros((3, 3))
    _E[0, 2] = _E[2, 0] = _d
    _sym = np.linalg.eigvalsh(A + _E)
    _jordan = np.linalg.eigvals(np.array([[1.0, 1.0], [_d, 1.0]])).astype(complex)
    _table = "\n".join(
        [
            "| matrix | computed eigenvalues | largest move |",
            "|---|---|---|",
            f"| $A + \\delta$ (symmetric) | {', '.join(f'{x:.12f}' for x in _sym)} | "
            f"{np.max(np.abs(_sym - lam_A)):.1e} |",
            f"| $J + \\delta$ | {', '.join(f'{x.real:.8f} {x.imag:+.8f}i' for x in _jordan)} | "
            f"{np.max(np.abs(_jordan - 1.0)):.1e} |",
        ]
    )
    learn.reveal(
        jordan_q,
        jordan_pred.value,
        mo.vstack(
            [
                mo.md(r"""
                The characteristic polynomial of $J + \delta e_2e_1^{\mathsf T}$ is
                $(1 - \lambda)^2 - \delta$, so its eigenvalues are $1 \pm \sqrt\delta$.

                **Real stays real, for symmetric matrices only.** With $-\delta$ instead, they
                become $1 \pm i\sqrt{\delta}$: a real matrix, nudged in its tenth digit, with
                complex eigenvalues. A symmetric matrix cannot do that. Below, $A$ gets $\delta$
                in its two corner entries (staying symmetric) and $J$ gets it in one.
                """),
                delta,
                negative,
                mo.md(_table),
                jordan_chart,
                mo.md(
                    rf"""
                    Read the slopes as M01 read an order: slope 1 for the symmetric matrix, slope
                    $\tfrac12$ for the Jordan block. A defective eigenvalue has a square-root
                    sensitivity, and no algorithm can remove it: it belongs to the problem.

                    **M04 again.** Gradient descent on $\tfrac12 x^{{\mathsf T}}Ax - b^{{\mathsf T}}x$
                    with the best fixed step contracts by $(\kappa(A) - 1)/(\kappa(A) + 1)$ per step,
                    where $\kappa(A) = \lambda_{{\max}}/\lambda_{{\min}}$. Here
                    $\kappa(A)$ = {_kappa:.4f}, rate {(_kappa - 1) / (_kappa + 1):.4f}, and the
                    step must stay below $2/\lambda_{{\max}}$ = {2 / lam_A[2]:.4f}. Both ends of
                    the spectrum decide an optimiser's speed; power iteration finds the top one
                    cheaply, and inverse iteration at $\sigma = 0$ finds the bottom one.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    qr_steps = mo.ui.slider(0, 30, value=6, step=1, label="QR steps taken")
    mo.vstack(
        [
            mo.md(r"""
            ## 5. What you actually call: `eigh` and the QR algorithm
            """),
            learn.setting(
                r"Given a dense symmetric $A \in \mathbb{R}^{n \times n}$, find every eigenpair at "
                r"once: an orthogonal $V$ and a real diagonal $\Lambda$ with $AV = V\Lambda$, by "
                r"orthogonal similarity transforms in $O(n^3)$ flops.",
                ("A", r"\mathbb{R}^{n \times n}", r"symmetric and dense; the running example is already "
                 r"tridiagonal, and a random $n = 200$ matrix tests `eigh`"),
                ("Q", r"\mathbb{R}^{n \times n}", r"orthogonal, a product of Householder reflections"),
                ("T", r"\mathbb{R}^{n \times n}", r"symmetric tridiagonal, $T = Q^{\mathsf T}AQ$"),
                (r"T_k,\ A_k", r"\mathbb{R}^{n \times n}", r"the QR algorithm's iterate after "
                 r"$k \in \mathbb{N}$ steps; $A_k$ when it starts from $A$"),
                (r"Q_k,\ R_k", r"\mathbb{R}^{n \times n}", r"orthogonal and upper triangular, "
                 r"$T_k = Q_kR_k$, $T_{k+1} = R_kQ_k$"),
                (r"\mu", r"\mathbb{R}", "the shift, the iterate's bottom-right entry"),
                (r"V,\ \Lambda", r"\mathbb{R}^{n \times n}", r"`eigh`'s output: eigenvectors $v_i$ as "
                 r"columns, eigenvalues $\lambda_i$ on the diagonal"),
                ("E", r"\mathbb{R}^{n \times n}", r"the backward error: the computed eigenvalues are exact "
                 r"for $A + E$"),
                (r"\epsilon", r"\mathbb{R}_{>0}", r"machine precision, about $10^{-16}$ in double"),
                connects=(
                    r"Given a dense symmetric $A \in \mathbb{R}^{n \times n}$, `eigh` first "
                    r"applies an orthogonal similarity $T = Q^{\mathsf T}AQ$ to produce a "
                    r"symmetric tridiagonal $T$ with the same eigenvalues, then runs shifted QR "
                    r"steps $T_k - \mu I = Q_k R_k$, $T_{k+1} = R_k Q_k + \mu I$ until the "
                    r"off-diagonal entries vanish. Accumulating the orthogonal transforms yields "
                    r"the computed eigenpairs $(V, \Lambda)$ with $AV \approx V\Lambda$, exact "
                    r"for a perturbed matrix $A + E$ whose backward error $E$ scales with machine "
                    r"precision $\epsilon$. All quantities are dimensionless; the slider steps $k$ "
                    r"through unshifted QR iterates $A_k$ on the already-tridiagonal running "
                    r"example $A$."
                ),
                notes={
                    r"$Q$ vs $Q_k$ — initial reduction versus QR step": (
                        r"$Q$ is the single product of Householder reflections that reduces dense "
                        r"$A$ to tridiagonal $T = Q^{\mathsf T}AQ$ in $O(n^3)$ flops before "
                        r"iteration begins. Each $Q_k$ is the orthogonal factor from one QR "
                        r"factorisation $T_k = Q_k R_k$ (or shifted step) inside the iteration."
                    ),
                    r"$T_k$ vs $A_k$ — iterate notation": (
                        r"Both denote the matrix after $k$ QR steps: $T_k$ emphasises that a dense "
                        r"matrix is first reduced to tridiagonal form (which QR preserves), "
                        r"whereas $A_k$ appears in the display below because the running example "
                        r"$A$ is already tridiagonal so $T = A$."
                    ),
                    r"$\mu$ — the QR shift": (
                        r"Unlike §3, where $\mu$ stood for an eigenvalue of $(A - \sigma I)^{-1}$, "
                        r"here $\mu \in \mathbb{R}$ is the scalar shift subtracted before "
                        r"factorising — taken as the iterate's bottom-right entry in the shifted "
                        r"loop below."
                    ),
                    r"$E$ and $\epsilon$ — backward error and machine precision": (
                        r"Backward stability guarantees that the computed eigenvalues in $\Lambda$ "
                        r"are exact for some $A + E$ with $\lVert E \rVert_2$ of order "
                        r"$\epsilon\lVert A \rVert_2$, where $\epsilon \approx 2.2 \times 10^{-16}$ "
                        r"is double-precision machine epsilon (M01). Combined with §4's symmetric "
                        r"bound, that turns directly into an eigenvalue accuracy guarantee."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            qr_steps,
        ]
    )
    return (qr_steps,)


@app.cell
def _(A, alt, lam_A, learn, mo, np, pl, qr_steps):
    _plain, _shifted = A.copy(), A.copy()
    _rows, _snap = [], A.copy()
    for _k in range(1, 31):
        _q, _r = np.linalg.qr(_plain)
        _plain = _r @ _q
        _mu = _shifted[2, 2]
        _q, _r = np.linalg.qr(_shifted - _mu * np.eye(3))
        _shifted = _r @ _q + _mu * np.eye(3)
        _rows += [
            {"step": _k, "entry": "|a₂₁|, no shift", "size": abs(_plain[1, 0])},
            {"step": _k, "entry": "|a₃₂|, no shift", "size": abs(_plain[2, 1])},
            {"step": _k, "entry": "|a₃₂|, shifted", "size": abs(_shifted[2, 1])},
        ]
        if _k == qr_steps.value:
            _snap = _plain.copy()
    _qr = pl.DataFrame(_rows).with_columns(pl.col("size").clip(1e-17, None))
    _a21 = _qr.filter(pl.col("entry") == "|a₂₁|, no shift")["size"].to_numpy()
    _a32 = _qr.filter(pl.col("entry") == "|a₃₂|, no shift")["size"].to_numpy()
    _matrix = "\\\\ ".join(" & ".join(f"{x:.6f}" for x in row) for row in np.round(_snap, 6) + 0.0)
    mo.vstack(
        [
            learn.style(
                alt.Chart(_qr)
                .mark_line(point=True)
                .encode(
                    x=alt.X("step:Q", title="QR step"),
                    y=alt.Y("size:Q", scale=alt.Scale(type="log"), title="off-diagonal entry"),
                    color="entry:N",
                )
            ),
            mo.md(
                rf"""
                $$A_{{{qr_steps.value}}} = \begin{{bmatrix}} {_matrix} \end{{bmatrix}}$$

                Observed rates at step 10: $|a_{{21}}|$ {_a21[10] / _a21[9]:.4f} against
                $\lambda_2/\lambda_1$ = {lam_A[1] / lam_A[2]:.4f}; $|a_{{32}}|$
                {_a32[10] / _a32[9]:.4f} against $\lambda_3/\lambda_2$ = {lam_A[0] / lam_A[1]:.4f}.
                The diagonal sorts itself largest first. The shifted corner entry needs a
                handful of steps, not dozens.
                """
            ),
        ]
    )


@app.cell
def _(np):
    _G = np.random.default_rng(0).standard_normal((200, 200))
    _S = (_G + _G.T) / 2
    _w, _V = np.linalg.eigh(_S)
    eigh_residual = float(np.max(np.linalg.norm(_S @ _V - _V * _w, axis=0)) / np.linalg.norm(_S, 2))
    eigh_orthogonality = float(np.max(np.abs(_V.T @ _V - np.eye(200))))
    _B = np.array([[2.0, 5.0, 0.0], [1.0, 3.0, 1.0], [0.0, 1.0, 4.0]])
    triangle_eigh = np.linalg.eigh(_B)[0]
    triangle_true = np.sort(np.linalg.eigvals(_B).real)
    return eigh_orthogonality, eigh_residual, triangle_eigh, triangle_true


@app.cell
def _(eigh_orthogonality, eigh_residual, learn, mo, triangle_eigh, triangle_true):
    mo.vstack(
        [
            mo.md(
                rf"""
                On a random symmetric $200 \times 200$ matrix, `eigh` returns
                $\max_i \|Av_i - \lambda_i v_i\| / \|A\|$ = {eigh_residual:.1e} and
                $\max |V^{{\mathsf T}}V - I|$ = {eigh_orthogonality:.1e}: residual and
                orthogonality both at rounding level, every pair at once, no rate to wait on.
                Power iteration is still what you write when the matrix is too large to store
                and you can only multiply by it; `scipy.sparse.linalg.eigsh` (Lanczos) is the
                grown-up form, and its `sigma=` argument is §3's shift-invert.

                **The trap.** Change $A$'s $(1,2)$ entry from 1 to 5, making it non-symmetric,
                and call `eigh`: it returns {", ".join(f"{x:.4f}" for x in triangle_eigh)},
                which are $A$'s eigenvalues, because `eigh` read only the lower triangle. The
                true eigenvalues are {", ".join(f"{x:.4f}" for x in triangle_true)}.
                """
            ),
            learn.breaks(learn.bank.breaks("m05", 5)),
        ]
    )


@app.cell
def _(learn, mo):
    tyre = mo.ui.slider(100, 400, value=200, step=10, label="tyre stiffness k_t (kN/m)")
    unsprung = mo.ui.slider(20, 80, value=35, step=5, label="unsprung mass m_u (kg)")
    mo.vstack(
        [
            mo.md(r"""
            ## 6. Natural frequencies and mode shapes
            """),
            learn.setting(
                r"Given masses $m_s, m_u > 0$ and stiffnesses $k_s, k_t > 0$, find every pair "
                r"$(\omega^2, \hat x) \in \mathbb{R} \times (\mathbb{R}^2 \setminus \{0\})$ with "
                r"$K\hat x = \omega^2 M\hat x$, so that $x(t) = \hat x \cos\omega t$ solves "
                r"$M\ddot x + Kx = 0$: the natural frequencies and mode shapes of the quarter car.",
                (r"m_s,\ m_u", r"\mathbb{R}_{>0}", "body (sprung) and wheel (unsprung) masses, kg; "
                 "$m_s = 250$ kg, $m_u$ by slider"),
                (r"k_s,\ k_t", r"\mathbb{R}_{>0}", "suspension and tyre stiffnesses, N/m; "
                 "$k_s = 20$ kN/m, $k_t$ by slider"),
                ("t", r"\mathbb{R}_{\ge 0}", "time, s"),
                ("x", r"C^2(\mathbb{R}_{\ge 0}, \mathbb{R}^2)", "displacements of body and wheel from rest, m"),
                (r"M,\ K", r"\mathbb{R}^{2 \times 2}", "mass (kg) and stiffness (N/m) matrices, symmetric, "
                 "$M$ positive definite"),
                (r"\omega_1,\ \omega_2", r"\mathbb{R}_{\ge 0}", r"natural angular frequencies, rad/s, "
                 r"$\omega_1 \le \omega_2$; $f = \omega/2\pi$ in Hz"),
                (r"\hat x", r"\mathbb{R}^2 \setminus \{0\}", "a mode shape: body and wheel amplitudes, "
                 "defined up to scale"),
                ("X", r"\mathbb{R}^{2 \times 2}", r"the mode shapes as columns, scaled so $X^{\mathsf T}MX = I$"),
                ("L", r"\mathbb{R}^{2 \times 2}", r"lower triangular Cholesky factor, $M = LL^{\mathsf T}$"),
                ("y", r"\mathbb{R}^2", r"$y = L^{\mathsf T}\hat x$, the symmetric problem's eigenvector"),
                connects=(
                    r"The physical parameters — body and wheel masses $m_s, m_u$ (kg) and "
                    r"suspension and tyre stiffnesses $k_s, k_t$ (N/m) — assemble into the "
                    r"symmetric $2 \times 2$ mass matrix $M$ (kg) and stiffness matrix $K$ (N/m) "
                    r"in Newton's law $M\ddot x(t) + Kx(t) = 0$ for the displacements $x(t)$ (m). "
                    r"Substituting $x(t) = \hat x\cos\omega t$ converts the differential equation "
                    r"into the generalised eigenproblem $K\hat x = \omega^2 M\hat x$, where "
                    r"$\omega^2$ has units $(\text{N/m})/\text{kg} = \text{s}^{-2}$ ($\omega$ in "
                    r"rad/s, $f = \omega/2\pi$ in Hz). Factorising $M = LL^{\mathsf T}$ and "
                    r"setting $y = L^{\mathsf T}\hat x$ reduces it to a standard symmetric "
                    r"eigenproblem for $L^{-1}KL^{-\mathsf T}$, whose orthonormal eigenvectors map "
                    r"back to the $M$-orthogonal mode-shape matrix $X$."
                ),
                notes={
                    r"$x(t)$ vs $\hat x$ — motion versus mode shape": (
                        r"$x : \mathbb{R}_{\ge 0} \to \mathbb{R}^2$ is the time-varying vertical "
                        r"displacement vector (body first, wheel second, in m) from static "
                        r"equilibrium. $\hat x \in \mathbb{R}^2 \setminus \{0\}$ is a "
                        r"time-independent amplitude pattern (defined up to non-zero scale) in "
                        r"which both masses oscillate at the same frequency $\omega$."
                    ),
                    r"$\omega_1,\ \omega_2$ vs $f$ — angular and ordinary frequency": (
                        r"The eigenvalue of $K\hat x = \omega^2 M\hat x$ is $\omega^2$ in "
                        r"$(\text{rad/s})^2$, ordered $0 \le \omega_1 \le \omega_2$. Taking "
                        r"$\sqrt{\omega^2}$ gives angular frequency $\omega$ in rad/s, and "
                        r"dividing by $2\pi$ converts to $f$ in Hz (cycles per second)."
                    ),
                    r"$X$ — $M$-orthogonal mode shapes": (
                        r"The columns of $X$ are the two mode shapes $\hat x_1, \hat x_2$, scaled "
                        r"by `scipy.linalg.eigh(K, M)` so that $X^{\mathsf T}MX = I$ (giving $X$ "
                        r"units of $\text{kg}^{-1/2}$). They are orthogonal in the mass-weighted "
                        r"inner product $\hat x_1^{\mathsf T}M\hat x_2 = 0$, not in the ordinary "
                        r"Euclidean dot product $\hat x_1^{\mathsf T}\hat x_2$."
                    ),
                    r"$L$ and $y$ — symmetrising the generalised problem": (
                        r"Because $M$ is symmetric positive definite, it has a unique "
                        r"lower-triangular Cholesky factor $L$ with positive diagonal "
                        r"($M = LL^{\mathsf T}$; for diagonal $M$ here, "
                        r"$L = \operatorname{diag}(\sqrt{m_s}, \sqrt{m_u})$). Changing variables "
                        r"to $y = L^{\mathsf T}\hat x$ yields the symmetric eigenproblem "
                        r"$(L^{-1}KL^{-\mathsf T})y = \omega^2 y$ without forming $M^{-1}K$."
                    ),
                    r"$k_s,\ k_t$ — kN/m on the slider, N/m in $K$": (
                        r"The tyre slider is in kN/m ($10^3\text{ N/m}$) and "
                        r"$k_s = 20\text{ kN/m} = 2 \times 10^4\text{ N/m}$. Converting to N/m "
                        r"before assembling $K$ ensures $K/M$ has units $\text{s}^{-2}$ rather "
                        r"than $10^3\,\text{s}^{-2}$."
                    ),
                },
            ),
            mo.md(r"""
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
            """),
            tyre,
            unsprung,
        ]
    )
    return tyre, unsprung


@app.cell
def _(learn):
    mode_q = learn.Question(
        prompt="In the lower mode (body bounce, near 1.4 Hz), the wheel moves",
        options={
            "about as far as the body, in the opposite direction": (
                "Opposite motion is the upper mode, wheel hop, where the body is almost still "
                "and the wheel works the stiff tyre."
            ),
            "much further than the body": (
                "That would load the stiff tyre heavily at a low frequency. In body bounce the "
                "soft suspension spring takes the deflection."
            ),
            "the same way as the body, but much less": (
                "The tyre is ten times stiffer than the suspension spring, so it deflects about "
                "a tenth as much: the wheel follows the body at roughly 9% of its travel."
            ),
        },
        answer="the same way as the body, but much less",
        revisit="m05 §6",
    )
    mode_pred = learn.predict(mode_q)
    mode_pred
    return mode_pred, mode_q


@app.cell
def _(alt, learn, math, mo, mode_pred, mode_q, np, pl, sl, tyre, unsprung):
    _ms, _ks = 250.0, 20e3
    _mu, _kt = float(unsprung.value), tyre.value * 1e3
    _M = np.diag([_ms, _mu])
    _K = np.array([[_ks, -_ks], [-_ks, _ks + _kt]])
    _w2, _X = sl.eigh(_K, _M)
    _hz = np.sqrt(_w2) / (2 * math.pi)
    _shapes = _X / _X[np.argmax(np.abs(_X), axis=0), [0, 1]]
    _modes = pl.DataFrame(
        {
            "mass": ["body", "wheel"] * 2,
            "amplitude": _shapes.T.ravel(),
            "mode": [f"bounce, {_hz[0]:.2f} Hz"] * 2 + [f"wheel hop, {_hz[1]:.2f} Hz"] * 2,
        }
    )
    _ride = _ks * _kt / (_ks + _kt)
    _lu = sl.lu_factor(_K)
    _v, _inv = np.ones(2), []
    for _ in range(3):
        _v = sl.lu_solve(_lu, _M @ _v)
        _v = _v / np.linalg.norm(_v)
        _inv.append(abs((_v @ _K @ _v) / (_v @ _M @ _v) - _w2[0]) / _w2[0])
    _cos = _X[:, 0] @ _X[:, 1] / (np.linalg.norm(_X[:, 0]) * np.linalg.norm(_X[:, 1]))
    learn.reveal(
        mode_q,
        mode_pred.value,
        mo.vstack(
            [
                learn.style(
                    alt.Chart(_modes)
                    .mark_bar()
                    .encode(
                        x=alt.X("mass:N", title=None, axis=alt.Axis(labelAngle=0)),
                        xOffset="mode:N",
                        y=alt.Y("amplitude:Q", title="mode shape (largest entry = 1)"),
                        color="mode:N",
                    ),
                    height=220,
                ),
                mo.md(
                    rf"""
                    | | bounce | wheel hop |
                    |---|---|---|
                    | `eigh(K, M)`, Hz | {_hz[0]:.4f} | {_hz[1]:.4f} |
                    | one-mass estimate, Hz | {math.sqrt(_ride / _ms) / (2 * math.pi):.4f} | {math.sqrt((_ks + _kt) / _mu) / (2 * math.pi):.4f} |
                    | wheel / body amplitude | {_X[1, 0] / _X[0, 0]:.4f} | {_X[1, 1] / _X[0, 1]:.2f} |

                    The one-mass estimates treat bounce as the body on the springs in series,
                    $k_sk_t/(k_s + k_t)$, and hop as the wheel between both springs with the body
                    still; they are close because the two frequencies are far apart. The modes
                    satisfy $x_1^{{\mathsf T}}Mx_2$ = {_X[:, 0] @ _M @ _X[:, 1]:.1e}, but their
                    plain cosine is {_cos:.4f}: orthogonal in mass, not in space.

                    **The methods, on the physics.** Power iteration on $M^{{-1}}K$ finds wheel
                    hop, the largest. Ride engineers want bounce, the smallest, so §3 at
                    $\sigma = 0$: solve $Kw = Mv$ each step. Its vector rate is
                    $\omega_1^2/\omega_2^2$ = {_w2[0] / _w2[1]:.4f}, and the Rayleigh quotient
                    $v^{{\mathsf T}}Kv / v^{{\mathsf T}}Mv$ squares it: relative errors after three
                    steps from $(1, 1)$ are {", ".join(f"{e:.1e}" for e in _inv)}.
                    """
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Calling `numpy.linalg.eig(numpy.linalg.inv(M) @ K)`.",
                "$M^{-1}K$ is not symmetric, so the general solver gives up every guarantee of "
                "§4: it may return complex values with tiny imaginary parts, eigenvectors that "
                "are not $M$-orthogonal, and it forms an inverse. `scipy.linalg.eigh(K, M)` keeps "
                "the symmetry through the Cholesky factor and returns real $\\omega^2$ with "
                "$X^{\\mathsf T}MX = I$.",
                "after any generalised solve, $X^{\\mathsf T}MX$ should be the identity and "
                "$X^{\\mathsf T}KX$ the diagonal of $\\omega^2$.",
            ),
            mo.md(
                "This chain is the bridge to the S track: the quarter car there has these two "
                "modes, and the compliant corner adds bush stiffnesses to $K$, which moves both."
            ),
            learn.breaks(learn.bank.breaks("m05", 6)),
        ]
    )


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** A symmetric matrix has eigenvalues $10$, $9$ and "
        "$2$. Power iteration's rate is $r = 9/10$; the steps to cut the vector error by $10^{6}$ "
        "are $k = \\ln(10^{-6}) / \\ln r = \\;?$ Enter $k$.",
        step=0.1,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn, math):
    learn.check(
        faded_a.value,
        answer=math.log(1e-6) / math.log(9 / 10),
        tolerance=1.5,
        worked="$k = \\ln(10^{-6})/\\ln 0.9 = -13.82 / -0.1054 \\approx 131$. Each step gains "
        "only $0.046$ digits; a shift is the cure.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** Inverse iteration on the book's $A$ (eigenvalues "
        "$1.268$, $3$, $4.732$) with shift $\\sigma = 2.5$. Enter the rate at which the vector "
        "error falls per step.",
        step=0.001,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "The iteration's eigenvalues are $1/(\\lambda_i - \\sigma)$; the rate is the "
                "second largest magnitude over the largest.",
                "Equivalently $|\\lambda_{\\text{near}} - \\sigma| / |\\lambda_{\\text{next}} - "
                "\\sigma|$: which eigenvalue is nearest 2.5, and which is next?",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, lam_A, learn, np):
    _d = np.sort(np.abs(lam_A - 2.5))
    learn.check(
        faded_b.value,
        answer=float(_d[0] / _d[1]),
        tolerance=0.005,
        worked="Distances from 2.5: $|3 - 2.5| = 0.5$, $|1.268 - 2.5| = 1.232$, "
        "$|4.732 - 2.5| = 2.232$. It converges to 3 at rate $0.5 / 1.232 = 0.406$, slower "
        "than §3's $\\sigma = 2.9$ because the shift sits nearer the halfway point.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** A quarter car has $m_s = 300$ kg, $m_u = 40$ kg, "
        "$k_s = 30$ kN/m and $k_t = 250$ kN/m. Enter its body-bounce frequency in Hz.",
        step=0.001,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn, math, np, sl):
    _M = np.diag([300.0, 40.0])
    _K = np.array([[30e3, -30e3], [-30e3, 280e3]])
    _w2 = sl.eigh(_K, _M, eigvals_only=True)
    learn.check(
        faded_c.value,
        answer=float(math.sqrt(_w2[0]) / (2 * math.pi)),
        tolerance=0.02,
        worked="$\\det(K - \\omega^2 M) = 0$ is a quadratic in $\\omega^2$: "
        "$m_sm_u\\omega^4 - (m_s(k_s+k_t) + m_uk_s)\\omega^2 + k_sk_t = 0$. Its smaller root "
        f"is $\\omega_1^2 = {_w2[0]:.2f}$, so $f = \\sqrt{{\\omega_1^2}}/2\\pi = "
        f"{math.sqrt(_w2[0]) / (2 * math.pi):.3f}$ Hz (`scipy.linalg.eigh(K, M)` agrees). The "
        "one-mass estimate with the springs in series gives almost the same.",
    )


@app.cell
def _(learn, mo):
    choice = [
        learn.Question(
            prompt="You need the three lowest natural frequencies of a sparse finite-element "
            "model with $10^5$ unknowns. Which method?",
            options={
                "eigh on the dense matrices": (
                    "Dense storage is $10^{10}$ entries and $O(n^3)$ work: far too much, and it "
                    "computes $10^5$ modes you do not want."
                ),
                "Lanczos with shift-invert about zero (eigsh with sigma=0), one sparse factorisation": (
                    "The lowest are the ones nearest 0, so shift-invert makes them dominant; "
                    "a sparse LU (M03) is factored once and reused every step."
                ),
                "power iteration on the stiffness matrix": (
                    "That converges to the *highest* frequency, and slowly, since the top of a "
                    "fine mesh's spectrum is crowded."
                ),
            },
            answer="Lanczos with shift-invert about zero (eigsh with sigma=0), one sparse factorisation",
            revisit="m05 §3",
        ),
        learn.Question(
            prompt="Gradient descent on $\\tfrac12 x^{\\mathsf T}Ax - b^{\\mathsf T}x$ crawls. "
            "Which number predicts the crawl?",
            options={
                "the ratio of the two largest eigenvalues": (
                    "That is power iteration's rate. Gradient descent is limited by both ends "
                    "of the spectrum at once."
                ),
                "the largest eigenvalue alone": (
                    "It bounds the step size, $2/\\lambda_{\\max}$, but the speed depends on how "
                    "small $\\lambda_{\\min}$ is relative to it."
                ),
                "the condition number, largest over smallest eigenvalue": (
                    "M04: the rate is $(\\kappa(A) - 1)/(\\kappa(A) + 1)$, near 1 when "
                    "$\\kappa(A) = \\lambda_{\\max}/\\lambda_{\\min}$ is large."
                ),
            },
            answer="the condition number, largest over smallest eigenvalue",
            revisit="m05 §4",
        ),
        learn.Question(
            prompt="Your power iteration has no exact eigenvalue to compare with. How do you "
            "measure its rate?",
            options={
                "ratio of successive differences of the estimate": (
                    "M01's idea: $\\lambda_{k+1} - \\lambda_k$ carries the same geometric factor "
                    "as the error, so the ratio of successive differences is the rate."
                ),
                "you cannot without the exact answer": (
                    "Differences of computed values carry the leading error term, as M01's "
                    "Richardson section showed. No exact answer is needed."
                ),
                "the size of the last change": (
                    "One difference is a size, not a rate. You need two to see the factor "
                    "between them."
                ),
            },
            answer="ratio of successive differences of the estimate",
            revisit="m01 §4",
        ),
    ]
    choice_form = learn.quiz(choice, confidence=False)
    mo.vstack(
        [mo.md("## Mixed practice: which method, and why?"), choice_form]
    )
    return choice, choice_form


@app.cell
def _(choice, choice_form, learn):
    learn.feedback(choice, choice_form.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("m05"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("m05"), final.value),
            learn.takeaways(
                [
                    "Power iteration converges linearly at $|\\lambda_2/\\lambda_1|$; measure it as "
                    "the ratio of successive errors, or of successive differences.",
                    "For symmetric $A$ the Rayleigh quotient is stationary at eigenvectors: "
                    "eigenvalue error is the square of the vector error.",
                    "Inverse iteration with shift $\\sigma$ finds the eigenvalue nearest "
                    "$\\sigma$ at rate $|\\lambda_{\\text{near}} - \\sigma|/|\\lambda_{\\text{next}} "
                    "- \\sigma|$; factor once, solve per step. A near-singular shift is good.",
                    "Symmetry gives real eigenvalues, orthonormal vectors, and eigenvalues that "
                    "move no more than the perturbation; a defective matrix moves by its root.",
                    "For a dense symmetric matrix call `eigh` (tridiagonalise, shifted QR); check "
                    "symmetry first, because it reads one triangle.",
                    "$Kx = \\omega^2Mx$: squared natural frequencies and $M$-orthogonal mode "
                    "shapes, solved by `scipy.linalg.eigh(K, M)`.",
                ]
            ),
            learn.connection(
                "Name a system you know that rings, sways or hums. What are its masses and "
                "stiffnesses, which mode would you want, and which method in this notebook "
                "would you aim at it?"
            ),
            learn.answers(
                {
                    "Practice A": "$k = \\ln(10^{-6})/\\ln 0.9 \\approx 131$ steps.",
                    "Practice B": "$0.5/1.232 \\approx 0.406$, converging to the eigenvalue 3.",
                    "Practice C": "about $1.50$ Hz, from the smaller root of "
                    "$\\det(K - \\omega^2M) = 0$.",
                    "Mixed practice": "shift-invert Lanczos about 0; the condition number; the "
                    "ratio of successive differences.",
                }
            ),
            learn.derivations(learn.bank.derived("m05")),
        ]
    )


if __name__ == "__main__":
    app.run()
