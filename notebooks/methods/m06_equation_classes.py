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
    import scipy.sparse as sparse
    import sympy as sp
    from scipy.linalg import solve_banded
    from scipy.sparse.linalg import spsolve

    import learn

    return alt, learn, math, mo, np, pl, solve_banded, sp, sparse, spsolve


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            mo.md(r"""
            # M06 — Elliptic, parabolic, hyperbolic

            A second-order equation carries its class in three coefficients, and the class
            decides what a solver must respect: an equilibrium that is settled everywhere at
            once, a diffusion that forgets its start, or a wave that arrives at a finite speed.
            Each class brings its own failure: a time step tied to $\Delta x^2$, a time step tied
            to $\Delta x$, or an iteration count that grows with the mesh.

            Book pages: *Reading the class off the equation*, *Elliptic*, *Parabolic* (and
            *Why the time step is tied to the square of the mesh*), *Hyperbolic* (and *The
            condition a wave equation imposes*) in `books/numerical-methods`.
            """),
            learn.question(
                "Why does an explicit heat solver need $\\Delta t \\propto \\Delta x^2$, an explicit "
                "wave solver only $\\Delta t \\propto \\Delta x$, and a steady (elliptic) solve no "
                "time step at all, yet still slows down as the mesh is refined?"
            ),
            learn.objectives(
                [
                    r"classify a second-order equation from $B^2 - 4AC$, and say what each class "
                    r"means physically",
                    r"derive the explicit heat limit $r = \alpha\Delta t/\Delta x^2 \le \tfrac12$ "
                    r"from the von Neumann growth factor, and recognise the blow-up",
                    "explain why an implicit step is stable for every $r$, and what it still costs",
                    "measure a scheme's order with a convergence table, and say what it mixes",
                    r"state the CFL condition $c\,\Delta t/\Delta x \le 1$ as a domain-of-dependence "
                    r"argument",
                    r"predict Jacobi's iteration count on Laplace's equation from its spectral radius",
                ],
                before="M01 (convergence tables), M03 (linear systems), M05 (eigenvalues and "
                "spectral radius), and Taylor series.",
            ),
        ]
    )


@app.cell
def _(learn):
    blow_q = learn.Question(
        prompt=(
            "Try first: the explicit heat scheme runs at $r = 0.55$, just above the textbook "
            "limit of $\\tfrac12$, from a smooth triangle on 21 nodes. After 60 steps the "
            "largest $|u|$ is"
        ),
        options={
            "over 100, as a sawtooth that keeps growing": (
                "The grid-scale mode has growth factor $1 - 4r \\approx -1.2$ per step. It starts "
                "small in a triangle, but sixty multiplications by 1.2 are enough."
            ),
            "a little below the start, smoothing slightly less accurately": (
                "That is what $r = 0.5$ or less does. Above the limit the error does not just "
                "get larger; one mode grows geometrically."
            ),
            "about 1, bounded but wobbling from node to node": (
                "That is exactly $r = 0.5$, where the sawtooth's factor is $-1$ and it never "
                "decays. Above it the factor's size exceeds one."
            ),
        },
        answer="over 100, as a sawtooth that keeps growing",
        revisit="m06 §2",
    )
    blow_pred = learn.predict(blow_q)
    blow_pred
    return blow_pred, blow_q


@app.cell
def _(learn, mo):
    warm = learn.quiz(learn.bank.warmup("m06"))
    mo.vstack([mo.md("## Warm-up: from earlier notebooks (closed book)"), warm])
    return (warm,)


@app.cell
def _(learn, warm):
    learn.feedback(learn.bank.warmup("m06"), warm.value)


@app.cell
def _(learn, mo):
    coef_a = mo.ui.slider(-3, 3, value=1, step=0.5, label="A (multiplies u_xx)")
    coef_b = mo.ui.slider(-6, 6, value=0, step=0.25, label="B (multiplies u_xy)")
    coef_c = mo.ui.slider(-3, 3, value=1, step=0.5, label="C (multiplies u_yy)")
    mo.vstack(
        [
            mo.md(r"""
            ## 1. Reading the class
            """),
            learn.setting(
                r"Given an open $\Omega \subseteq \mathbb{R}^2$ and coefficients $A, B, C : \Omega \to "
                r"\mathbb{R}$, not all zero, of a linear equation $Au_{xx} + Bu_{xy} + Cu_{yy} + "
                r"(\text{lower-order terms}) = 0$ for $u \in C^2(\Omega)$, find at each point its "
                r"class and its characteristic slopes $m \in \mathbb{R}$, the real roots of "
                r"$Am^2 - Bm + C = 0$.",
                (r"x,\ y", r"\Omega \subseteq \mathbb{R}^2", r"the independent variables; $y$ is $t$ for "
                 "heat and wave"),
                ("u", r"C^2(\Omega)", "the unknown"),
                (r"A,\ B,\ C", r"\Omega \to \mathbb{R}", r"the coefficients of $u_{xx}$, $u_{xy}$, $u_{yy}$; "
                 "constants on the sliders"),
                ("m", r"\mathbb{R}", r"a characteristic slope $\mathrm{d}y/\mathrm{d}x$"),
                (r"\Delta", r"\Omega \to \mathbb{R}", r"the discriminant $B^2 - 4AC$"),
                (r"p,\ q", r"\mathbb{R}", r"exponents of the trial $u = e^{px + qy}$ in the sympy classifier"),
                connects=(
                    r"On an open region $\Omega \subseteq \mathbb{R}^2$, the second-order "
                    r"coefficients $A, B, C : \Omega \to \mathbb{R}$ of "
                    r"$Au_{xx} + Bu_{xy} + Cu_{yy} + (\text{lower-order terms}) = 0$ define, at "
                    r"each point $(x, y)$, the quadratic $Am^2 - Bm + C = 0$ for characteristic "
                    r"slopes $m = \mathrm{d}y/\mathrm{d}x$. Its discriminant "
                    r"$\Delta(x, y) = B^2 - 4AC$ counts the real roots — two, one, or none — and "
                    r"assigns the equation's class at that point, independent of lower-order "
                    r"terms. Substituting the exponential trial $u = e^{px + qy}$ reads off "
                    r"$A, B, C$ automatically as the coefficients of $p^2, pq, q^2$."
                ),
                notes={
                    r"$x,\ y$ — space–space or space–time": (
                        r"Both independent variables live in $\Omega \subseteq \mathbb{R}^2$ and "
                        r"enter the same classification algebra, whether $(x, y)$ are two spatial "
                        r"coordinates (Laplace) or space and time $(x, t)$ (heat and wave)."
                    ),
                    r"$A,\ B,\ C$ — pointwise functions, all on one side": (
                        r"In general $A, B, C$ can vary with $(x, y)$ so the class can change "
                        r"across $\Omega$, although the sliders fix constant values. Move every "
                        r"second-order term to the same side of the equals sign before reading "
                        r"$A, B, C$, or a sign slip in $A$ or $C$ flips the sign of $-4AC$."
                    ),
                    r"$m$ and $\Delta$ — characteristic slopes and discriminant": (
                        r"A characteristic slope $m = \mathrm{d}y/\mathrm{d}x$ solves "
                        r"$Am^2 - Bm + C = 0$ (vertical characteristics occur when $A = 0$). The "
                        r"sign of $\Delta = B^2 - 4AC$ counts the real slopes at $(x, y)$: "
                        r"positive gives two (hyperbolic), zero gives one (parabolic), and "
                        r"negative gives none (elliptic)."
                    ),
                    r"$p,\ q$ — symbolic probe exponents": (
                        r"Used only inside the SymPy helper `classify`: differentiating "
                        r"$u = e^{px + qy}$ pulls down $p$ for each $\partial_x$ and $q$ for each "
                        r"$\partial_y$. Dividing out $e^{px + qy}$ leaves a polynomial whose "
                        r"degree-2 coefficients are $A, B, C$."
                    ),
                },
            ),
            mo.md(r"""
            Move every term to the left of a linear second-order equation in two variables:

            $$
            A\,u_{xx} + B\,u_{xy} + C\,u_{yy} + (\text{lower-order terms}) = 0.
            $$

            A **characteristic** is a direction along which the equation does not fix the
            second derivative across it, so a disturbance can travel there. Its slope
            $m = \mathrm{d}y/\mathrm{d}x$ solves $A m^2 - B m + C = 0$, a quadratic, so the
            number of real directions is decided by its discriminant

            $$
            \Delta = B^2 - 4AC: \qquad
            \Delta > 0 \text{ hyperbolic (two)}, \quad
            \Delta = 0 \text{ parabolic (one)}, \quad
            \Delta < 0 \text{ elliptic (none)}.
            $$

            Physically: two directions means signals **travel** both ways at a finite speed
            (waves); one means the answer **marches** forward and smooths (diffusion);
            none means nothing travels, and every point feels every boundary at once
            (equilibrium). Start at Laplace ($A = C = 1$, $B = 0$) and find the $B$ at which a
            direction first appears.
            """),
            learn.figure("discriminant", height="520px"),
            mo.hstack([coef_a, coef_b, coef_c], justify="start"),
        ]
    )
    return coef_a, coef_b, coef_c


@app.cell
def _(np):
    def directions(a, b, c):
        if a != 0:
            roots = np.roots([a, -b, c])
            return sorted({round(m.real, 9) for m in roots if abs(m.imag) < 1e-12})
        if b != 0:
            return [c / b, np.inf]
        return [np.inf] if c != 0 else []

    return (directions,)


@app.cell
def _(alt, coef_a, coef_b, coef_c, directions, learn, mo, np, pl):
    _a, _b, _c = coef_a.value, coef_b.value, coef_c.value
    _delta = _b**2 - 4 * _a * _c
    _kind = "hyperbolic" if _delta > 0 else "parabolic" if _delta == 0 else "elliptic"
    _slopes = directions(_a, _b, _c) if (_a, _b, _c) != (0, 0, 0) else []
    _rows = []
    for _k, _m in enumerate(_slopes):
        _d = np.array([0.0, 1.0]) if np.isinf(_m) else np.array([1.0, _m]) / np.hypot(1.0, _m)
        _rows += [{"x": -_d[0], "y": -_d[1], "line": _k}, {"x": _d[0], "y": _d[1], "line": _k}]
    _frame = pl.DataFrame(_rows or [{"x": 0.0, "y": 0.0, "line": 0}])
    _chart = alt.Chart(_frame).mark_line(point=not _rows).encode(
        x=alt.X("x:Q", scale=alt.Scale(domain=[-1, 1]), title="x"),
        y=alt.Y("y:Q", scale=alt.Scale(domain=[-1, 1]), title="y"),
        detail="line:N",
    )
    _shown = ", ".join("vertical" if np.isinf(m) else f"{m:.3g}" for m in _slopes) or "none"
    mo.hstack(
        [
            mo.md(
                rf"""
                | quantity | value |
                |---|---|
                | $\Delta = B^2 - 4AC$ | {_delta:g} |
                | class | **{_kind}** |
                | real slopes $\mathrm{{d}}y/\mathrm{{d}}x$ | {_shown} |
                """
            ),
            learn.style(_chart, width=240, height=240),
        ],
        justify="start",
        gap=2,
    )


@app.cell
def _(sp):
    def classify(pde, u, a, b):
        p, q = sp.symbols("p q")
        trial = sp.exp(p * a + q * b)
        form = sp.expand(sp.simplify(pde.subs(u, trial).doit() / trial))
        delta = sp.factor(form.coeff(p * q) ** 2 - 4 * form.coeff(p, 2) * form.coeff(q, 2))
        if delta.is_positive:
            return delta, "hyperbolic"
        if delta.is_zero:
            return delta, "parabolic"
        if delta.is_negative:
            return delta, "elliptic"
        return delta, "depends on position"

    return (classify,)


@app.cell
def _(classify, learn, mo, sp):
    _x, _y, _t = sp.symbols("x y t")
    _u = sp.Function("u")
    _d = sp.diff
    _cases = [
        ("Laplace", r"u_{xx} + u_{yy}", _d(_u(_x, _y), _x, 2) + _d(_u(_x, _y), _y, 2), _u(_x, _y), _x, _y),
        ("Heat", r"u_{xx} - u_t", _d(_u(_x, _t), _x, 2) - _d(_u(_x, _t), _t), _u(_x, _t), _x, _t),
        ("Wave", r"u_{tt} - u_{xx}", _d(_u(_x, _t), _t, 2) - _d(_u(_x, _t), _x, 2), _u(_x, _t), _x, _t),
        ("Cross", r"u_{xx} + 4u_{xy} + 3u_{yy}",
         _d(_u(_x, _y), _x, 2) + 4 * _d(_u(_x, _y), _x, _y) + 3 * _d(_u(_x, _y), _y, 2), _u(_x, _y), _x, _y),
        ("Mixed", r"u_{yy} - x\,u_{xx}", _d(_u(_x, _y), _y, 2) - _x * _d(_u(_x, _y), _x, 2), _u(_x, _y), _x, _y),
    ]
    _lines = ["| equation $= 0$ | $\\Delta$ | class |", "|---|---|---|"]
    for _name, _tex, _pde, _unk, _v1, _v2 in _cases:
        _delta, _verdict = classify(_pde, _unk, _v1, _v2)
        _lines.append(f"| {_name}: ${_tex}$ | ${sp.latex(_delta)}$ | {_verdict} |")
    mo.vstack(
        [
            mo.md(
                "**Let the computer read the coefficients.** Substitute $u = e^{px + qy}$: each "
                "second derivative returns a factor $p^2$, $pq$ or $q^2$, so $A$, $B$, $C$ are the "
                "coefficients of those monomials, and lower-order terms land at lower degree and "
                "are ignored. The sympy helper above does exactly that.\n\n" + "\n".join(_lines)
                + "\n\nThe last row has $\\Delta = 4x$: hyperbolic for $x > 0$, parabolic on "
                "$x = 0$, elliptic for $x < 0$. The class is a property of a point, not of an "
                "equation."
            ),
            learn.watch_out(
                "Reading the coefficients before moving every term to one side.",
                "Laplace written as $u_{xx} = -u_{yy}$ and read off naively gives $C = -1$, "
                "$\\Delta = +4$: a steady equation classed as a wave. With everything on the left, "
                "$u_{xx} + u_{yy} = 0$, $C = +1$ and $\\Delta = -4$.",
                "the classes of Laplace, heat and wave are $-4$, $0$, $+4$ (unit coefficients); "
                "any other sign for those three is a bookkeeping slip.",
            ),
            learn.breaks(learn.bank.breaks("m06", 1)),
        ]
    )


@app.cell
def _(np, solve_banded):
    def ftcs(u, r, steps):
        v = u.copy()
        for _ in range(steps):
            v[1:-1] = v[1:-1] + r * (v[:-2] - 2 * v[1:-1] + v[2:])
        return v

    def ftcs_peaks(u, r, steps):
        v, peaks = u.copy(), [np.abs(u).max()]
        for _ in range(steps):
            v[1:-1] = v[1:-1] + r * (v[:-2] - 2 * v[1:-1] + v[2:])
            peaks.append(np.abs(v).max())
        return peaks

    def backward_euler(u, r, steps):
        n = len(u) - 2
        bands = np.vstack([np.full(n, -r), np.full(n, 1 + 2 * r), np.full(n, -r)])
        v = u.copy()
        for _ in range(steps):
            v[1:-1] = solve_banded((1, 1), bands, v[1:-1])
        return v

    return backward_euler, ftcs, ftcs_peaks


@app.cell
def _():
    def tidy(rows):
        return [
            {k: f"{v:.4g}" if isinstance(v, float) else "—" if v is None else v for k, v in row.items()}
            for row in rows
        ]

    return (tidy,)


@app.cell
def _(np):
    heat_x = np.linspace(0.0, 1.0, 21)
    triangle = 1.0 - np.abs(2.0 * heat_x - 1.0)
    return heat_x, triangle


@app.cell
def _(heat_x, learn, mo):
    r_heat = mo.ui.slider(0.1, 0.7, value=0.55, step=0.01, label="r = α Δt / Δx²")
    n_heat = mo.ui.slider(0, 120, value=60, step=1, label="steps")
    mo.vstack(
        [
            mo.md(r"""
            ## 2. Parabolic: the explicit heat scheme and its limit
            """),
            learn.setting(
                r"Given a diffusivity $\alpha > 0$, a start $u_0 : [0, 1] \to \mathbb{R}$ with "
                r"$u_0(0) = u_0(1) = 0$ and a horizon $T > 0$, find "
                r"$u : [0, 1] \times [0, T] \to \mathbb{R}$ with $u_t = \alpha u_{xx}$, "
                r"$u(x, 0) = u_0(x)$ and $u(0, t) = u(1, t) = 0$, approximated by FTCS on a grid; and "
                r"find the mesh ratios $r$ for which the grid values stay bounded as $n \to \infty$.",
                ("u", r"[0, 1] \times [0, T] \to \mathbb{R}", "the temperature, the unknown; dimensionless here"),
                (r"\alpha", r"\mathbb{R}_{>0}", r"diffusivity, m$^2$/s; $\alpha = 1$ here"),
                ("u_0", r"[0, 1] \to \mathbb{R}", r"the start: the triangle $1 - \lvert 2x - 1 \rvert$"),
                (r"\Delta x,\ \Delta t", r"\mathbb{R}_{>0}", r"mesh spacing $1/N$ with $N = 20$ (21 nodes), "
                 "and time step"),
                (r"x_i,\ t_n", r"[0, 1],\ [0, T]", r"nodes $x_i = i\Delta x$, $i = 0, \dots, N$; "
                 r"times $t_n = n\Delta t$, $n \in \mathbb{N}$"),
                (r"u_i^n", r"\mathbb{R}", r"the scheme's value at $(x_i, t_n)$, held at zero for $i = 0, N$"),
                ("r", r"\mathbb{R}_{>0}", r"the mesh ratio $\alpha\Delta t/\Delta x^2$, set by the slider"),
                (r"\theta", r"[0, \pi]", r"phase per cell of a Fourier mode $u_i^n = g^n e^{\mathrm{i}\theta i}$"),
                ("g", r"[0, \pi] \to \mathbb{R}", r"the growth factor per step of the mode with phase $\theta$"),
                connects=(
                    r"Given diffusivity $\alpha > 0$ ($\text{m}^2/\text{s}$) and initial profile "
                    r"$u_0$ on $[0, 1]$ with zero endpoints, the continuous problem seeks the "
                    r"temperature $u(x, t)$ solving $u_t = \alpha u_{xx}$ up to $t = T$. "
                    r"Discretising $[0, 1] \times [0, T]$ onto nodes $x_i = i\Delta x$ and times "
                    r"$t_n = n\Delta t$ produces grid values $u_i^n$ updated explicitly by FTCS, "
                    r"where $\alpha$, $\Delta x$ and $\Delta t$ enter only through the "
                    r"dimensionless mesh ratio $r = \alpha\Delta t/\Delta x^2$. Testing a single "
                    r"Fourier mode of cell phase $\theta \in [0, \pi]$ gives its per-step growth "
                    r"factor $g(\theta)$, which decides whether $u_i^n$ remains bounded as $n$ "
                    r"grows."
                ),
                notes={
                    r"$u_i^n$ — superscript is time level, not a power": (
                        r"The subscript $i \in \{0, \dots, N\}$ indexes space $x_i = i\Delta x$ "
                        r"and the superscript $n \in \mathbb{N}$ indexes time $t_n = n\Delta t$ "
                        r"(not an exponent). The endpoints $u_0^n = u_N^n = 0$ stay fixed, so "
                        r"only the $N - 1$ interior values are updated."
                    ),
                    r"$r = \alpha\Delta t/\Delta x^2$ — dimensionless mesh ratio": (
                        r"With $\alpha$ in $\text{m}^2/\text{s}$, $\Delta t$ in $\text{s}$ and "
                        r"$\Delta x$ in $\text{m}$, the units cancel so $r$ is dimensionless. "
                        r"Because $\Delta x$ is squared in the denominator, holding $r$ fixed "
                        r"ties $\Delta t$ quadratically to $\Delta x$."
                    ),
                    r"$\theta$ — phase per grid cell": (
                        r"A discrete spatial wave $e^{\mathrm{i}\theta i}$ advances in phase by "
                        r"$\theta$ radians from node $i$ to node $i + 1$. The interval "
                        r"$[0, \pi]$ covers every grid-resolvable wavelength by symmetry, from a "
                        r"flat mode ($\theta = 0$) to the shortest node-to-node alternating mode "
                        r"($\theta = \pi$, where $e^{\mathrm{i}\pi i} = (-1)^i$)."
                    ),
                    r"$g(\theta)$ — per-step amplification factor": (
                        r"Substituting $u_i^n = g^n e^{\mathrm{i}\theta i}$ into the linear "
                        r"update multiplies each mode by $g(\theta)$ per step, so after $n$ steps "
                        r"its amplitude scales by $\lvert g(\theta)\rvert^n$. A negative "
                        r"$g(\theta)$ flips the mode's sign every step, while "
                        r"$\lvert g(\theta)\rvert > 1$ drives geometric growth."
                    ),
                    r"$u_0$ — the triangle initial profile": (
                        r"$u_0(x) = 1 - \lvert 2x - 1\rvert$ rises linearly from $0$ at $x = 0$ "
                        r"to $1$ at $x = 0.5$ and returns to $0$ at $x = 1$. Its corner at the "
                        r"midpoint gives it a non-zero (though small) component in every "
                        r"high-$\theta$ Fourier mode."
                    ),
                },
            ),
            mo.md(
                rf"""
                Take $u_t = \alpha u_{{xx}}$ on $[0, 1]$ with $u = 0$ at both ends. Forward in time,
                centred in space (FTCS):

                $$
                \frac{{u_i^{{n+1}} - u_i^n}}{{\Delta t}} = \alpha\,\frac{{u_{{i+1}}^n - 2u_i^n + u_{{i-1}}^n}}{{\Delta x^2}}
                \quad\Longrightarrow\quad
                u_i^{{n+1}} = u_i^n + r\,(u_{{i+1}}^n - 2u_i^n + u_{{i-1}}^n),
                \qquad r = \frac{{\alpha\,\Delta t}}{{\Delta x^2}}.
                $$

                The scheme sees $\Delta t$ and $\Delta x$ only through $r$. **Von Neumann:** try
                one Fourier mode, $u_i^n = g^n e^{{\mathrm{{i}}\theta i}}$, with $\theta$ the phase
                per cell. The bracket becomes $e^{{\mathrm{{i}}\theta}} - 2 + e^{{-\mathrm{{i}}\theta}} =
                -4\sin^2(\theta/2)$, so

                $$
                g(\theta) = 1 - 4r\sin^2(\theta/2).
                $$

                Stability needs $|g| \le 1$ for every $\theta$. Smooth modes ($\theta \to 0$) have
                $g \to 1$ and are safe. The grid-scale sawtooth ($\theta = \pi$, signs alternating
                node to node) has $g = 1 - 4r$, and $1 - 4r \ge -1$ gives $r \le \tfrac12$. With
                $\Delta x = {heat_x[1]:.2f}$ and $\alpha = 1$ that is $\Delta t \le {heat_x[1] ** 2 / 2:g}$.
                Halve $\Delta x$ and the step quarters: four times the steps, each over twice the
                nodes, so eight times the work to reach the same time.

                The start is a triangle on 21 nodes. Physically it should only smooth and decay:
                a diffusing answer never exceeds its initial maximum.
                """
            ),
            learn.figure("nb-m06-pde", height="520px"),
            mo.hstack([r_heat, n_heat], justify="start"),
        ]
    )
    return n_heat, r_heat


@app.cell
def _(
    alt,
    blow_pred,
    blow_q,
    ftcs,
    ftcs_peaks,
    heat_x,
    learn,
    mo,
    n_heat,
    np,
    pl,
    r_heat,
    triangle,
):
    _u = ftcs(triangle, r_heat.value, n_heat.value)
    _profile = pl.DataFrame(
        {
            "x": np.concatenate([heat_x, heat_x]),
            "u": np.concatenate([triangle, _u]),
            "curve": ["start"] * len(heat_x) + [f"after {n_heat.value} steps"] * len(heat_x),
        }
    )
    _profile_chart = alt.Chart(_profile).mark_line(point=True).encode(
        x="x:Q", y=alt.Y("u:Q", title="u"), color=alt.Color("curve:N", sort=["start"])
    )
    _growth = pl.concat(
        pl.DataFrame({"step": np.arange(121), "max |u|": ftcs_peaks(triangle, _r, 120), "r": f"r = {_r}"})
        for _r in (0.5, 0.55, 0.6)
    )
    _growth_chart = alt.Chart(_growth).mark_line().encode(
        x="step:Q", y=alt.Y("max |u|:Q", scale=alt.Scale(type="log")), color="r:N"
    )
    _g = 1 - 4 * r_heat.value
    mo.vstack(
        [
            mo.md("### What the explicit scheme does"),
            learn.reveal(
                blow_q,
                blow_pred.value,
                mo.vstack(
                    [
                        learn.style(_profile_chart),
                        mo.md(
                            f"At $r = {r_heat.value:.2f}$: $g(\\pi) = 1 - 4r = {_g:.2f}$; after "
                            f"{n_heat.value} steps $\\max|u| = {np.abs(_u).max():.3g}$. "
                            "The growth curves below, at three values of $r$, are straight lines "
                            "on a log axis once the sawtooth dominates: geometric growth."
                        ),
                        learn.style(_growth_chart, height=220),
                        mo.md(
                            f"At $r = 0.55$ step 60 reaches {ftcs_peaks(triangle, 0.55, 60)[-1]:.0f}. "
                            "The triangle's sawtooth component is only about 0.005 at the start "
                            "(the kink is the only non-smooth part), which is why the growth "
                            "takes a few dozen steps to show. Run it longer and even $r = 0.51$ "
                            f"blows up: {ftcs_peaks(triangle, 0.51, 300)[-1]:.0f} after 300 steps."
                        ),
                    ]
                ),
            ),
        ]
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.source_file(
                "solvers/ot-solve/src/kernels/heat.rs",
                start=100,
                end=113,
                note="The browser kernel's step is the same line: `next = u + r(u[i-1] - 2u[i] + "
                "u[i+1])`, ends held at zero. It reports `Unstable` once max|u| passes $10^6$.",
            ),
            learn.breaks(learn.bank.breaks("m06", 2)),
        ]
    )


@app.cell
def _(learn, mo):
    r_imp = mo.ui.slider(0.1, 10.0, value=2.0, step=0.1, label="r")
    mo.vstack(
        [
            mo.md(r"""
            ## 3. Parabolic: an implicit step
            """),
            learn.setting(
                r"Given §2's heat problem and grid and any mesh ratio $r > 0$, find "
                r"$u^{n+1} \in \mathbb{R}^{N-1}$ with $(I - rL)\,u^{n+1} = u^n$ (backward Euler), and "
                r"decide for which $r$ the step is stable and how accurate it is.",
                ("u", r"[0, 1] \times [0, T] \to \mathbb{R}", r"the solution of $u_t = \alpha u_{xx}$, "
                 r"$u = 0$ at $x = 0, 1$; $\alpha = 1$"),
                ("N", r"\mathbb{N}", r"cells, $N = 20$, so $\Delta x = 1/N$"),
                ("u^n", r"\mathbb{R}^{N-1}", r"interior values $(u_1^n, \dots, u_{N-1}^n)$ at $t_n = n\Delta t$"),
                ("L", r"\mathbb{R}^{(N-1) \times (N-1)}", r"the second difference: tridiagonal, $-2$ on the "
                 r"diagonal, $1$ beside it"),
                ("r", r"\mathbb{R}_{>0}", r"$\alpha\Delta t/\Delta x^2$, set by the slider up to 10"),
                (r"\theta", r"[0, \pi]", "phase per cell of a Fourier mode"),
                (r"g_{\text{BE}},\ g_{\text{CN}}", r"[0, \pi] \to \mathbb{R}", "growth factors per step of "
                 "backward Euler and Crank–Nicolson"),
                connects=(
                    r"On §2's grid of $N$ cells ($\Delta x = 1/N$) and dimensionless mesh ratio "
                    r"$r = \alpha\Delta t/\Delta x^2$, stacking the $N - 1$ interior unknowns "
                    r"into a vector $u^n \in \mathbb{R}^{N-1}$ expresses the spatial second "
                    r"difference as the tridiagonal matrix $L$. Backward Euler evaluates that "
                    r"difference at the new time level, replacing the explicit update with the "
                    r"linear system $(I - rL)\,u^{n+1} = u^n$ at every step. Substituting a "
                    r"Fourier mode of cell phase $\theta \in [0, \pi]$ defines the per-step "
                    r"growth factors $g_{\text{BE}}(\theta)$ and $g_{\text{CN}}(\theta)$ that "
                    r"govern stability and damping across all $r > 0$."
                ),
                notes={
                    r"$u^n$ — interior-node vector in $\mathbb{R}^{N-1}$": (
                        r"Because $u_0^n = u_N^n = 0$ are fixed by the boundary conditions, they "
                        r"are omitted from $u^n = (u_1^n, \dots, u_{N-1}^n)^{\mathsf T}$. As in "
                        r"§2, the superscript $n$ marks time level $t_n = n\Delta t$, not a power."
                    ),
                    r"$L$ — discrete second-difference matrix": (
                        r"$L \in \mathbb{R}^{(N-1) \times (N-1)}$ has $-2$ on the main diagonal "
                        r"and $1$ on the two adjacent diagonals, so "
                        r"$(Lu)_i = u_{i-1} - 2u_i + u_{i+1}$ with $u_0 = u_N = 0$ built in. The "
                        r"system matrix $I - rL$ is symmetric and tridiagonal, so solving "
                        r"$(I - rL)\,u^{n+1} = u^n$ takes $O(N)$ operations per step."
                    ),
                    r"$g_{\text{BE}}$ vs $g_{\text{CN}}$ — two implicit schemes": (
                        r"Both are per-step Fourier amplification factors over $\theta \in [0, \pi]$, "
                        r"analogous to $g(\theta)$ in §2. Backward Euler evaluates the space "
                        r"difference solely at $t_{n+1}$, while Crank–Nicolson averages the "
                        r"levels $t_n$ and $t_{n+1}$ equally."
                    ),
                    r"$r$ — slider range past the explicit limit": (
                        r"$r = \alpha\Delta t/\Delta x^2$ is the same dimensionless ratio as in "
                        r"§2, with the slider extended up to $r = 10$ to probe implicit behaviour "
                        r"far beyond FTCS's stability boundary."
                    ),
                },
            ),
            mo.md(r"""
            Evaluate the space difference at the **new** time level instead (backward Euler):

            $$
            u_i^{n+1} - r\,(u_{i+1}^{n+1} - 2u_i^{n+1} + u_{i-1}^{n+1}) = u_i^n .
            $$

            Each step is now a tridiagonal linear system, $(I - rL)\,u^{n+1} = u^n$ (M03): $O(N)$
            operations by elimination, so not much dearer than an explicit step. Crank–Nicolson
            averages the explicit and implicit differences and is second order in time. Before
            substituting a Fourier mode, predict what the implicit step does past the explicit
            limit.
            """),
        ]
    )
    return (r_imp,)


@app.cell
def _(alt, learn, np, pl, r_imp):
    _theta = np.linspace(0, np.pi, 121)
    _s = np.sin(_theta / 2) ** 2
    _r = r_imp.value
    _factors = pl.DataFrame(
        {
            "theta": np.tile(_theta, 3),
            "g": np.concatenate([1 - 4 * _r * _s, 1 / (1 + 4 * _r * _s), (1 - 2 * _r * _s) / (1 + 2 * _r * _s)]),
            "scheme": ["explicit (FTCS)"] * 121 + ["backward Euler"] * 121 + ["Crank–Nicolson"] * 121,
        }
    )
    _band = alt.Chart(pl.DataFrame({"lo": [-1.0], "hi": [1.0]})).mark_rect(opacity=0.12).encode(
        y="lo:Q", y2="hi:Q"
    )
    _lines = alt.Chart(_factors).mark_line().encode(
        x=alt.X("theta:Q", title="θ (phase per cell)"),
        y=alt.Y("g:Q", scale=alt.Scale(domain=[-3, 1.1], clamp=True), title="growth factor g"),
        color=alt.Color("scheme:N", sort=["explicit (FTCS)", "backward Euler"]),
    )
    factor_chart = learn.style(_band + _lines.transform_filter("datum.g >= -3"), height=240)
    return (factor_chart,)


@app.cell
def _(learn):
    imp_q = learn.Question(
        prompt=(
            "Backward Euler at $r = 5$, ten times the explicit limit, on the same triangle. "
            "After 20 steps the profile is"
        ),
        options={
            "a growing sawtooth, just more slowly than the explicit one": (
                "$g_{\\text{BE}}$ lies in $(0, 1]$ for every mode, so nothing can grow, and "
                "since $g > 0$ nothing flips sign from step to step either."
            ),
            "smooth and decaying": (
                "Every mode is damped, the sawtooth most of all ($g(\\pi) = 1/21$). The profile "
                "smooths at once and decays: stable, though not necessarily accurate."
            ),
            "bounded but oscillating from node to node": (
                "That is Crank–Nicolson at large $r$: $g_{\\text{CN}}(\\pi) = -9/11$, so a "
                "sawtooth decays slowly while flipping sign. Backward Euler's factor is positive."
            ),
        },
        answer="smooth and decaying",
        revisit="m06 §3",
    )
    imp_pred = learn.predict(imp_q)
    imp_pred
    return imp_pred, imp_q


@app.cell
def _(
    alt,
    backward_euler,
    factor_chart,
    heat_x,
    imp_pred,
    imp_q,
    learn,
    math,
    mo,
    np,
    pl,
    r_imp,
    tidy,
    triangle,
):
    _snaps = pl.concat(
        pl.DataFrame({"x": heat_x, "u": backward_euler(triangle, 5.0, _n), "after": f"{_n} steps"})
        for _n in (0, 5, 20)
    )
    _chart = alt.Chart(_snaps).mark_line(point=True).encode(
        x="x:Q", y="u:Q", color=alt.Color("after:N", sort=["0 steps", "5 steps"])
    )
    _xs = np.linspace(0, 1, 21)
    _h, _end = _xs[1], 0.05
    _rows = []
    for _r in (0.4, 1.0, 5.0, 20.0):
        _n = round(_end / (_r * _h**2))
        _exact = math.exp(-math.pi**2 * _end) * np.sin(math.pi * _xs)
        _err = np.abs(backward_euler(np.sin(math.pi * _xs), _r, _n) - _exact).max()
        _rows.append({"r": _r, "Δt": float(_r * _h**2), "steps to t = 0.05": _n, "backward Euler error": float(_err)})
    accuracy = pl.DataFrame(_rows)
    learn.reveal(
        imp_q,
        imp_pred.value,
        mo.vstack(
            [
                learn.style(_chart),
                mo.md(r"""
                The same Fourier substitution as in §2 gives

                $$
                g_{\text{BE}}(\theta) = \frac{1}{1 + 4r\sin^2(\theta/2)} \in (0, 1]
                \quad\text{for every } r > 0,
                \qquad
                g_{\text{CN}}(\theta) = \frac{1 - 2r\sin^2(\theta/2)}{1 + 2r\sin^2(\theta/2)}.
                $$

                Both satisfy $|g| \le 1$ for every $r$: **unconditionally stable**. Backward
                Euler's factor is also positive, so nothing flips sign. Move $r$ and watch where
                each factor sits in the band $|g| \le 1$.
                """),
                r_imp,
                factor_chart,
                mo.md(
                    "**Stable is not accurate.** Start from $\\sin\\pi x$ (exact solution "
                    "$e^{-\\pi^2 t}\\sin\\pi x$) and reach $t = 0.05$ on the same 21-node grid "
                    "with backward Euler. Every run is stable; the error grows with the step: "
                    f"at $r = 20$ it is {accuracy['backward Euler error'][3] / accuracy['backward Euler error'][0]:.0f} "
                    "times its value at $r = 0.4$."
                ),
                mo.ui.table(tidy(accuracy.to_dicts()), selection=None),
            ]
        ),
    )
    return (accuracy,)


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.watch_out(
                "Reading “unconditionally stable” as “any step will do”.",
                "Stability bounds growth; accuracy is a separate question. Backward Euler's time "
                "error is $O(\\Delta t)$ whatever $r$ is, so a long step decays the solution at "
                "the wrong rate (the table above). Crank–Nicolson is second order, but at large "
                "$r$ its $g(\\pi) \\to -1$, so a sharp start rings rather than smooths.",
                "halve $\\Delta t$; if the answer moves by more than your tolerance, the step "
                "was set by stability alone and is too long.",
            ),
            learn.breaks(learn.bank.breaks("m06", 3)),
        ]
    )


@app.cell
def _(learn, mo):
    levels = mo.ui.slider(3, 5, value=4, step=1, label="number of grids (Δx = 1/10, 1/20, …)")
    mo.vstack(
        [
            mo.md(r"""
            ## 4. Measuring the order of a scheme
            """),
            learn.setting(
                r"Given the heat problem $u_t = u_{xx}$ on $[0, 1]$, $u = 0$ at both ends, "
                r"$u(x, 0) = \sin\pi x$, with exact solution $u$, and FTCS at a fixed mesh ratio $r$ on "
                r"grids $\Delta x = 1/10, 1/20, \dots$, find the observed order $p$ such that the "
                r"error at $t = 0.1$ behaves like $E(\Delta x) \approx C\,\Delta x^p$.",
                ("u", r"[0, 1] \times [0, 0.1] \to \mathbb{R}", r"the exact solution, $e^{-\pi^2 t}\sin\pi x$"),
                (r"\Delta x", r"\{1/10,\ 1/20,\ \dots\}", "mesh spacing, halved per grid; the slider "
                 "sets how many grids"),
                (r"\Delta t", r"\mathbb{R}_{>0}", r"time step $r\,\Delta x^2$, so it shrinks with the mesh"),
                ("r", r"\{0.4,\ 0.25,\ 1/6\}", "the fixed mesh ratio, one table column each"),
                (r"u_i^n", r"\mathbb{R}", r"FTCS's value at $(x_i, t_n)$, with $t_n = 0.1$ at the last step"),
                ("E", r"\mathbb{R}_{>0} \to \mathbb{R}_{\ge 0}", r"the error "
                 r"$\max_i \lvert u_i^n - u(x_i, 0.1) \rvert$ as a function of $\Delta x$"),
                (r"p,\ C", r"\mathbb{R}", r"observed order, $p = \log_2(E_{\Delta x}/E_{\Delta x/2})$, "
                 "and the error constant"),
                connects=(
                    r"For $u_t = u_{xx}$ on $[0, 1]$ with exact solution "
                    r"$u(x, t) = e^{-\pi^2 t}\sin\pi x$, fixing a mesh ratio "
                    r"$r \in \{0.4, 0.25, 1/6\}$ and halving the spacing "
                    r"$\Delta x \in \{1/10, 1/20, \dots\}$ shrinks the time step via "
                    r"$\Delta t = r\,\Delta x^2$. Running FTCS to $t_n = 0.1$ yields grid values "
                    r"$u_i^n$, whose largest nodal discrepancy against $u(x_i, 0.1)$ defines the "
                    r"total error $E(\Delta x)$. Fitting $E(\Delta x) \approx C\,\Delta x^p$ "
                    r"across consecutive grid halvings produces the observed order $p$ for each "
                    r"column $r$."
                ),
                notes={
                    r"$\Delta t = r\,\Delta x^2$ — coupled refinement": (
                        r"With $r$ held fixed down each column of the table, halving $\Delta x$ "
                        r"quarters $\Delta t$ and quadruples the number of steps to $t = 0.1$. "
                        r"The measured error therefore combines spatial and temporal "
                        r"discretisation errors into a single function of $\Delta x$."
                    ),
                    r"$E(\Delta x)$ — maximum nodal error at $t = 0.1$": (
                        r"$E(\Delta x) = \max_i\lvert u_i^n - u(x_i, 0.1)\rvert$ is the "
                        r"$\infty$-norm error over all grid nodes at the final time $t = 0.1$ "
                        r"(dimensionless here, matching $u$). Comparing against the exact "
                        r"solution isolates discretisation error directly."
                    ),
                    r"$p$ and $C$ — observed order and error constant": (
                        r"If $E(\Delta x) \approx C\,\Delta x^p$, taking consecutive rows where "
                        r"$\Delta x$ halves gives $p = \log_2(E_{\Delta x}/E_{\Delta x/2})$, as "
                        r"in M01. The leading constant $C$ can depend on the chosen $r$ and on "
                        r"$u$, not on $\Delta x$."
                    ),
                    r"$r \in \{0.4,\ 0.25,\ 1/6\}$ — three stable columns": (
                        r"All three ratios sit below §2's explicit stability bound $r \le \tfrac12$, "
                        r"so every run is stable and the table measures convergence order rather "
                        r"than blow-up."
                    ),
                },
            ),
            mo.md(r"""
            M01's convergence table works on a PDE exactly as on a derivative: run the scheme on
            grids $\Delta x, \Delta x/2, \Delta x/4, \dots$, take the error against an exact
            solution, and read $p = \log_2(E_{\Delta x}/E_{\Delta x/2})$. Here the exact solution
            is $u = e^{-\pi^2 t}\sin\pi x$ at $t = 0.1$, and the scheme is FTCS at a fixed $r$,
            so $\Delta t = r\,\Delta x^2$ shrinks with the mesh.
            """),
            levels,
        ]
    )
    return (levels,)


@app.cell
def _(learn):
    order_q = learn.Question(
        prompt="The table runs FTCS at $r = 0.4$, $0.25$ and $1/6$. At $r = 1/6$ the observed order in $\\Delta x$ is",
        options={
            "2, the same as at any other r": (
                "The order is 2 for a general $r$, but the leading coefficient is "
                "$r/2 - 1/12$, which vanishes at $r = 1/6$."
            ),
            "1, because forward Euler in time is first order": (
                "The time error is $O(\\Delta t) = O(r\\Delta x^2)$: first order in $\\Delta t$ "
                "is second order in $\\Delta x$ once the two are tied."
            ),
            "4": (
                "At $r = 1/6$ the time and space errors cancel at leading order, "
                "$r/2 - 1/12 = 0$, and the next term is $O(\\Delta x^4)$."
            ),
        },
        answer="4",
        revisit="m06 §4",
    )
    order_pred = learn.predict(order_q)
    order_pred
    return order_pred, order_q


@app.cell
def _(ftcs, levels, math, np, pl):
    _rows = []
    for _k in range(levels.value):
        _n_cells = 10 * 2**_k
        _xs = np.linspace(0.0, 1.0, _n_cells + 1)
        _row = {"Δx": 1 / _n_cells}
        for _label, _r in (("0.4", 0.4), ("0.25", 0.25), ("1/6", 1 / 6)):
            _steps = round(0.1 / (_r / _n_cells**2))
            _u = ftcs(np.sin(math.pi * _xs), _r, _steps)
            _row[f"error r={_label}"] = float(np.abs(_u - math.exp(-math.pi**2 * 0.1) * np.sin(math.pi * _xs)).max())
        _rows.append(_row)
    order_table = pl.DataFrame(_rows).with_columns(
        (pl.col(c).shift(1) / pl.col(c)).log(2).alias(c.replace("error", "order"))
        for c in ("error r=0.4", "error r=0.25", "error r=1/6")
    )
    return (order_table,)


@app.cell
def _(learn, mo, order_pred, order_q, order_table, tidy):
    learn.reveal(
        order_q,
        order_pred.value,
        mo.vstack(
            [
                mo.ui.table(tidy(order_table.to_dicts()), selection=None),
                mo.md(r"""
                Taylor's theorem explains it. The centred second difference is
                $u_{xx} + \tfrac{\Delta x^2}{12} u_{xxxx} + O(\Delta x^4)$, the forward time
                difference is $u_t + \tfrac{\Delta t}{2} u_{tt} + O(\Delta t^2)$. With
                $\Delta t = r\Delta x^2$ both errors are $O(\Delta x^2)$. Since $u_{tt} = u_{xxxx}$
                for the heat equation (with $\alpha = 1$), the leading error is
                $\Delta x^2 \left(\tfrac{r}{2} - \tfrac{1}{12}\right) u_{xxxx}$, which vanishes
                at $r = 1/6$ and leaves $O(\Delta x^4)$.
                """),
                mo.md(
                    "The same stencil reads as order 2 or order 4 depending on how $\\Delta t$ "
                    "is tied to $\\Delta x$. A convergence table measures the **total** error, "
                    "so a claim about the spatial order alone needs the time error made "
                    "negligible (or cancelled) first. The $r = 1/6$ trick is specific to this "
                    "scheme and this equation; do not expect it elsewhere."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m06", 4))


@app.cell
def _(np):
    def pulse(x):
        s = np.mod(x, 2.0)
        bump = lambda z: np.exp(-(((z - 0.5) / 0.08) ** 2))
        return np.where(s <= 1.0, bump(s), -bump(2.0 - s))

    def leapfrog(u0, nu, steps, taylor_start=True):
        u = u0.copy()
        prev = u.copy()
        if taylor_start:
            prev[1:-1] = u[1:-1] + 0.5 * nu**2 * (u[:-2] - 2 * u[1:-1] + u[2:])
        for _ in range(steps):
            nxt = np.zeros_like(u)
            nxt[1:-1] = 2 * u[1:-1] - prev[1:-1] + nu**2 * (u[:-2] - 2 * u[1:-1] + u[2:])
            prev, u = u, nxt
        return u

    return leapfrog, pulse


@app.cell
def _(learn, mo):
    nu_wave = mo.ui.slider(0.5, 1.1, value=0.9, step=0.01, label="Courant number ν = c Δt / Δx")
    n_wave = mo.ui.slider(0, 100, value=20, step=1, label="steps")
    mo.vstack(
        [
            mo.md(r"""
            ## 5. Hyperbolic: the wave equation and the CFL condition
            """),
            learn.setting(
                r"Given a wave speed $c > 0$, a start $f : \mathbb{R} \to \mathbb{R}$, zero initial "
                r"velocity and $u = 0$ at $x = 0, 1$, find $u : [0, 1] \times [0, T] \to \mathbb{R}$ "
                r"with $u_{tt} = c^2u_{xx}$, $u(x, 0) = f(x)$, $u_t(x, 0) = 0$, approximated by "
                r"leapfrog; and find how the Courant number $\nu$ decides whether the grid values "
                r"stay bounded and how accurate they are.",
                ("u", r"[0, 1] \times [0, T] \to \mathbb{R}", "the displacement, the unknown"),
                ("c", r"\mathbb{R}_{>0}", "wave speed; $c = 1$ here"),
                ("f", r"\mathbb{R} \to \mathbb{R}", r"the start: a Gaussian pulse of width 0.08 at "
                 r"$x = 0.5$, extended odd and 2-periodic, so d'Alembert's formula meets the fixed ends"),
                (r"D(x, t)", r"[x - ct,\ x + ct]", r"the domain of dependence of $(x, t)$"),
                (r"\Delta x,\ \Delta t", r"\mathbb{R}_{>0}", r"mesh spacing $1/80$ and time step"),
                (r"x_i,\ t_n", r"[0, 1],\ [0, T]", r"nodes $x_i = i\Delta x$, $i = 0, \dots, 80$; "
                 r"times $t_n = n\Delta t$, $n \in \mathbb{N}$"),
                (r"u_i^n", r"\mathbb{R}", r"leapfrog's value at $(x_i, t_n)$; $u^{-1}$ is a fictitious "
                 "level that encodes the zero velocity"),
                (r"\nu", r"\mathbb{R}_{>0}", r"the Courant number $c\,\Delta t/\Delta x$, set by the slider"),
                (r"\theta,\ g", r"[0, \pi],\ \mathbb{C}", r"phase per cell of a Fourier mode and its "
                 "growth factor per step"),
                (r"\delta^2", r"\mathbb{R}^{81} \to \mathbb{R}^{81}", r"the second difference, "
                 r"$(\delta^2 u)_i = u_{i+1} - 2u_i + u_{i-1}$"),
                connects=(
                    r"The wave equation $u_{tt} = c^2 u_{xx}$ (wave speed $c > 0$, initial shape "
                    r"$f$, zero initial velocity, fixed ends $u = 0$) carries information from the "
                    r"initial interval $D(x, t) = [x - ct, x + ct]$ to the displacement $u(x, t)$. "
                    r"On the grid $(x_i, t_n)$ with $\Delta x = 1/80$ and time step $\Delta t$, "
                    r"leapfrog advances $u^n$ and $u^{n-1}$ using the spatial second difference "
                    r"$\delta^2$ weighted by $\nu^2$, where $\nu = c\,\Delta t/\Delta x$ is the "
                    r"dimensionless Courant number. Comparing the stencil's reach with $D(x, t)$ "
                    r"— alongside a Fourier mode's phase $\theta$ and complex growth factor $g$ — "
                    r"shows how $\nu$ governs boundedness and accuracy."
                ),
                notes={
                    r"$f$ — odd, 2-periodic extension": (
                        r"Although the physical domain is $[0, 1]$ with $u(0, t) = u(1, t) = 0$, "
                        r"$f$ is extended to all of $\mathbb{R}$ by reflecting the Gaussian pulse "
                        r"oddly across $x = 0$ and $x = 1$ (period $2$). That extension makes "
                        r"d'Alembert's formula vanish identically at both endpoints, encoding "
                        r"inverted reflections."
                    ),
                    r"$D(x, t)$ — physical domain of dependence": (
                        r"The closed interval $[x - ct, x + ct]$ on the initial line $t = 0$ "
                        r"contains all initial data that can physically reach $(x, t)$ at speed "
                        r"$c$. Changing $f$ outside $D(x, t)$ has no effect on $u(x, t)$."
                    ),
                    r"$\nu = c\,\Delta t/\Delta x$ — Courant number": (
                        r"With $c$ in $\text{m/s}$, $\Delta t$ in $\text{s}$ and $\Delta x$ in "
                        r"$\text{m}$, $\nu$ is dimensionless and counts how many grid cells a wave "
                        r"travels per time step. Notice $\Delta x$ enters linearly here, unlike "
                        r"$r = \alpha\Delta t/\Delta x^2$ for heat in §2."
                    ),
                    r"$u^{-1}$ — fictitious level for zero initial velocity": (
                        r"Because leapfrog is a two-step recurrence needing both $u^n$ and "
                        r"$u^{n-1}$ to compute $u^{n+1}$, starting at $n = 0$ requires an extra "
                        r"level $u^{-1}$ built from $u^0$ and the initial condition "
                        r"$u_t(x, 0) = 0$."
                    ),
                    r"$\theta,\ g \in \mathbb{C}$ and $\delta^2$": (
                        r"Because leapfrog spans two previous time levels, substituting a Fourier "
                        r"mode of phase $\theta$ yields a quadratic in $g$, so $g$ can be complex "
                        r"(capturing wave phase advance as well as amplitude). The discrete "
                        r"operator $\delta^2$ acts at interior nodes by "
                        r"$(\delta^2 u)_i = u_{i+1} - 2u_i + u_{i-1}$."
                    ),
                },
            ),
            mo.md(r"""
            $u_{tt} = c^2 u_{xx}$ with zero velocity at the start has d'Alembert's solution
            $u = \tfrac12\left[f(x - ct) + f(x + ct)\right]$: the start splits into two halves
            that travel at speed $c$ and keep their shape. The value at $(x, t)$ depends only on
            the start in $[x - ct,\ x + ct]$, its **domain of dependence**. Nothing outside that
            interval can affect it, however long you wait.

            Centred differences in both time and space give leapfrog:

            $$
            u_i^{n+1} = 2u_i^n - u_i^{n-1} + \nu^2\,(u_{i+1}^n - 2u_i^n + u_{i-1}^n),
            \qquad \nu = \frac{c\,\Delta t}{\Delta x}.
            $$

            After $n$ steps node $i$ has read nodes $i - n$ to $i + n$: an interval of half-width
            $n\Delta x = ct/\nu$. The exact answer needs half-width $ct$, so the scheme can see
            what it must only if $\nu \le 1$. That is the **CFL condition**: a scheme cannot be
            right where it cannot see. Von Neumann agrees: the factor solves
            $g^2 - 2\left(1 - 2\nu^2\sin^2\tfrac\theta2\right)g + 1 = 0$, whose roots have
            product one, so $|g| = 1$ exactly when $\nu\sin(\theta/2) \le 1$ for every
            $\theta$, i.e. $\nu \le 1$. Past it, $|g| > 1$ for the shortest waves.

            Here $c = 1$, $\Delta x = 1/80$, a Gaussian pulse of width 0.08 at $x = 0.5$, and the
            ends held at zero (the exact solution reflects with a sign change).
            """),
            mo.hstack([nu_wave, n_wave], justify="start"),
        ]
    )
    return n_wave, nu_wave


@app.cell
def _(learn):
    cfl_q = learn.Question(
        prompt=(
            "Run leapfrog to $t = 0.25$ at $\\nu = 0.5$, $0.9$ and $1.0$. Which Courant number "
            "gives the smallest error?"
        ),
        options={
            "0.5, because the smallest time step is the most accurate": (
                "Smaller steps usually help, but here the time and space errors have opposite "
                "signs and cancel completely at $\\nu = 1$. At 0.5 the space error is left alone."
            ),
            "1.0, the largest stable step": (
                "At $\\nu = 1$ the update is $u_i^{n+1} = u_{i-1}^n + u_{i+1}^n - u_i^{n-1}$, "
                "which is d'Alembert's formula on the grid: exact to rounding."
            ),
            "0.9, a safety margin below the limit": (
                "The margin buys robustness when the speed is uncertain, not accuracy. At "
                "0.9 the dispersion error is smaller than at 0.5 but not zero."
            ),
        },
        answer="1.0, the largest stable step",
        revisit="m06 §5",
    )
    cfl_pred = learn.predict(cfl_q)
    cfl_pred
    return cfl_pred, cfl_q


@app.cell
def _(
    alt,
    cfl_pred,
    cfl_q,
    leapfrog,
    learn,
    mo,
    n_wave,
    np,
    nu_wave,
    pl,
    pulse,
    tidy,
):
    _xs = np.linspace(0.0, 1.0, 81)
    _h, _nu, _n = _xs[1], nu_wave.value, n_wave.value
    _t = _n * _nu * _h
    _u = leapfrog(pulse(_xs), _nu, _n)
    _true = 0.5 * (pulse(_xs - _t) + pulse(_xs + _t))
    _gap = float(np.abs(_u - _true).max())
    _profile = pl.DataFrame(
        {"x": np.tile(_xs, 2), "u": np.concatenate([_u, _true]),
         "curve": ["leapfrog (nodes)"] * 81 + ["exact (d'Alembert)"] * 81}
    )
    _y = alt.Y("u:Q", scale=alt.Scale(domain=[-1.1, 1.1], clamp=True))
    _base = alt.Chart(_profile).encode(x="x:Q", y=_y, color="curve:N")
    _wave = _base.mark_line().transform_filter("datum.curve != 'leapfrog (nodes)'") + _base.mark_point(
        filled=True, size=28
    ).transform_filter("datum.curve == 'leapfrog (nodes)'")
    _cone = pl.DataFrame(
        {"x": [0.5 - _t, 0.5, 0.5 + _t, 0.5 - _n * _h, 0.5, 0.5 + _n * _h],
         "t": [0.0, _t, 0.0, 0.0, _t, 0.0], "k": [0, 1, 2] * 2, "cone": ["physical"] * 3 + ["scheme"] * 3}
    )
    _cone_chart = alt.Chart(_cone).mark_line(point=True).encode(
        x=alt.X("x:Q", scale=alt.Scale(domain=[-0.5, 1.5])), y="t:Q", color="cone:N", order="k:Q"
    )
    _rows = []
    for _v in (0.5, 0.8, 0.9, 1.0):
        _k = round(0.25 / (_v * _h))
        _exact = 0.5 * (pulse(_xs - _k * _v * _h) + pulse(_xs + _k * _v * _h))
        _rows.append({"ν": _v, "steps": _k, "error": float(np.abs(leapfrog(pulse(_xs), _v, _k) - _exact).max()),
                      "error, kernel's start": float(np.abs(leapfrog(pulse(_xs), _v, _k, False) - _exact).max())})
    learn.reveal(
        cfl_q,
        cfl_pred.value,
        mo.vstack(
            [
                learn.style(_wave, height=220),
                mo.md(f"$\\nu = {_nu:.2f}$, $t = {_t:.3f}$, $\\max|u| = {np.abs(_u).max():.3g}$. "
                      f"The leapfrog nodes sit on the exact curve: the largest gap is {_gap:.1e}, "
                      "too small to see at this scale, and at $\\nu = 1$ the two coincide to "
                      "rounding (the table's last row). "
                      "Below, the domain of dependence of $(0.5, t)$: the scheme's cone must "
                      "contain the physical one."),
                learn.style(_cone_chart, height=160),
                mo.ui.table(tidy(_rows), selection=None),
                mo.md(
                    "The first error column starts with the Taylor step "
                    "$u^{-1} = u^0 + \\tfrac12\\nu^2\\delta^2 u^0$ (zero velocity, second order). "
                    "The kernel instead copies the start into the previous level, a first-order "
                    "start, and that alone leaves the error in the last column at every $\\nu$. "
                    "Now set $\\nu = 1.05$ and 100 steps: the shortest waves, present only at "
                    "rounding level, have $|g(\\pi)| \\approx 1.88$ and take over."
                ),
            ]
        ),
    )


@app.cell
def _(learn, mo):
    mo.vstack(
        [
            learn.source_file(
                "solvers/ot-solve/src/kernels/wave.rs",
                start=115,
                end=135,
                note="The kernel's leapfrog step, with `c2` the squared Courant number, and the "
                "rotation of the three time levels.",
            ),
            learn.breaks(learn.bank.breaks("m06", 5)),
        ]
    )


@app.cell
def _(np, sparse, spsolve):
    def laplace_system(n):
        ones = np.ones(n)
        line = sparse.diags([-ones[1:], 2 * ones, -ones[1:]], [-1, 0, 1])
        eye = sparse.identity(n)
        matrix = (sparse.kron(eye, line) + sparse.kron(line, eye)).tocsr()
        xs = np.linspace(0.0, 1.0, n + 2)
        rhs = np.zeros((n, n))
        rhs[-1, :] = np.sin(np.pi * xs[1:-1])
        return matrix, spsolve(matrix, rhs.ravel()).reshape(n, n), xs

    def jacobi(n, sweeps):
        xs = np.linspace(0.0, 1.0, n + 2)
        u = np.zeros((n + 2, n + 2))
        u[-1, :] = np.sin(np.pi * xs)
        history = [u[1:-1, 1:-1].copy()]
        for _ in range(sweeps):
            u[1:-1, 1:-1] = 0.25 * (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:])
            history.append(u[1:-1, 1:-1].copy())
        return history

    return jacobi, laplace_system


@app.cell
def _(learn, mo):
    sweeps = mo.ui.slider(0, 700, value=60, step=10, label="Jacobi sweeps (15 × 15 interior nodes)")
    mo.vstack(
        [
            mo.md(r"""
            ## 6. Elliptic: Laplace's equation by Jacobi iteration
            """),
            learn.setting(
                r"Given $\Omega = (0, 1)^2$ and boundary data $g : \partial\Omega \to \mathbb{R}$, find "
                r"$u \in C^2(\Omega) \cap C(\bar\Omega)$ with $u_{xx} + u_{yy} = 0$ in $\Omega$ and "
                r"$u = g$ on $\partial\Omega$. Discretised: find $\mathbf u \in \mathbb{R}^{n^2}$ with "
                r"$A\mathbf u = \mathbf b$ by Jacobi iteration, and the number of sweeps $k$ that cuts "
                r"the error by $10^6$.",
                (r"\Omega", r"(0, 1)^2 \subset \mathbb{R}^2", r"the unit square, with boundary $\partial\Omega$"),
                ("u", r"C^2(\Omega) \cap C(\bar\Omega)", "the steady temperature, the unknown"),
                ("g", r"\partial\Omega \to \mathbb{R}", r"$\sin\pi x$ on the top edge ($y = 1$), zero on the other three"),
                ("n", r"\mathbb{N}", r"interior nodes per side; $n = 15$ on the slider"),
                ("h", r"\mathbb{R}_{>0}", r"mesh spacing $1/(n + 1)$"),
                (r"u_{i,j}", r"\mathbb{R}", r"the value at $(ih, jh)$, $i, j = 1, \dots, n$"),
                (r"A", r"\mathbb{R}^{n^2 \times n^2}", r"the five-point matrix times $h^2$: $4$ on the "
                 r"diagonal, $-1$ per neighbour; sparse and symmetric"),
                (r"\mathbf b", r"\mathbb{R}^{n^2}", "the boundary values moved to the right-hand side"),
                ("D", r"\mathbb{R}^{n^2 \times n^2}", r"Jacobi's splitting, the diagonal $4I$"),
                ("M", r"\mathbb{R}^{n^2 \times n^2}", r"the iteration matrix $I - D^{-1}A$"),
                (r"\mathbf e^k", r"\mathbb{R}^{n^2}", r"the error after $k \in \mathbb{N}$ sweeps, "
                 r"$\mathbf e^{k+1} = M\mathbf e^k$"),
                (r"\rho(M)", r"[0, \infty)", r"the spectral radius, the largest eigenvalue modulus (M05)"),
                connects=(
                    r"Laplace's equation $u_{xx} + u_{yy} = 0$ on $\Omega = (0, 1)^2$ with "
                    r"boundary data $g$ on $\partial\Omega$ has no time variable: discretising on "
                    r"an $n \times n$ interior grid of spacing $h = 1/(n + 1)$ couples all $n^2$ "
                    r"unknowns $u_{i,j}$ at once in $A\mathbf u = \mathbf b$, with known boundary "
                    r"values from $g$ moved into $\mathbf b$. Jacobi iteration splits out the "
                    r"diagonal $D = 4I$ of $A$ and sweeps repeatedly across the grid, so the "
                    r"error vector $\mathbf e^k$ after $k$ sweeps obeys "
                    r"$\mathbf e^{k+1} = M\mathbf e^k$ with iteration matrix $M = I - D^{-1}A$. "
                    r"The spectral radius $\rho(M)$ (M05) sets the asymptotic per-sweep decay "
                    r"factor and determines how many sweeps $k$ cut the error by $10^6$."
                ),
                notes={
                    r"$n$ vs $h$ — interior nodes and mesh spacing": (
                        r"With $n$ interior nodes per side plus $2$ boundary nodes, each edge of "
                        r"the unit square is split into $n + 1$ cells, so $h = 1/(n + 1)$ (not "
                        r"$1/n$). Stacking the interior grid gives $n^2$ unknowns, so $A$, $D$ "
                        r"and $M$ are $n^2 \times n^2$ matrices."
                    ),
                    r"$u \in C^2(\Omega) \cap C(\bar\Omega)$ and $g$": (
                        r"The solution $u$ is twice continuously differentiable in the open "
                        r"interior $\Omega$ (so $u_{xx} + u_{yy}$ exists) and continuous up to "
                        r"the closed square $\bar\Omega = [0, 1]^2$ to match $g$ on "
                        r"$\partial\Omega$. Here $g$ is boundary data, unrelated to the growth "
                        r"factors $g(\theta)$ in §2–§5."
                    ),
                    r"$A$ and $\mathbf b$ — five-point stencil times $h^2$": (
                        r"Multiplying the discrete equation "
                        r"$(4u_{i,j} - u_{i\pm 1,j} - u_{i,j\pm 1})/h^2 = 0$ by $h^2$ leaves $4$ "
                        r"on the diagonal of $A$ and $-1$ at each interior neighbour. Whenever a "
                        r"neighbour lies on $\partial\Omega$, its known value from $g$ moves into "
                        r"the right-hand side $\mathbf b$."
                    ),
                    r"$D$ and $M = I - D^{-1}A$ — Jacobi's splitting": (
                        r"$D = 4I$ is the diagonal of $A$, so $M = I - D^{-1}A$ has zeros on its "
                        r"diagonal and $\tfrac14$ at each interior neighbour. One application of "
                        r"$M$ replaces every interior value with the average of its four "
                        r"neighbours."
                    ),
                    r"$\mathbf e^k$ and $\rho(M)$ — error vector and spectral radius": (
                        r"$\mathbf e^k = \mathbf u^k - \mathbf u$ is the algebraic error against "
                        r"the discrete solution $\mathbf u = A^{-1}\mathbf b$ after $k$ sweeps "
                        r"(not the discretisation error against continuous $u$), with superscript "
                        r"$k$ indexing sweeps. Its asymptotic contraction factor per sweep is "
                        r"$\rho(M) = \max_i\lvert\lambda_i(M)\rvert$ (M05), which must lie below "
                        r"$1$ for Jacobi to converge."
                    ),
                },
            ),
            mo.md(r"""
            Steady heat in the unit square: $u_{xx} + u_{yy} = 0$, $u = \sin\pi x$ on the top
            edge and $0$ on the others. The exact solution is
            $u = \sin(\pi x)\sinh(\pi y)/\sinh\pi$. The five-point stencil
            $4u_{i,j} - u_{i\pm1,j} - u_{i,j\pm1} = 0$ (times $1/h^2$) turns it into one linear
            system $A\mathbf u = \mathbf b$ (M03), with no time in it: every unknown is coupled
            to every other through the matrix.

            **Jacobi** splits $A = D - (D - A)$ with $D = 4I$ and iterates
            $\mathbf u^{k+1} = D^{-1}\big(\mathbf b + (D - A)\mathbf u^k\big)$: each node becomes
            the average of its four neighbours. The error obeys
            $\mathbf e^{k+1} = M\mathbf e^k$ with $M = I - D^{-1}A$, so it shrinks like
            $\rho(M)^k$, the spectral radius (M05). For this matrix the eigenvalues are
            $\tfrac12(\cos p\pi h + \cos q\pi h)$, and the largest, from the smoothest mode, is

            $$
            \rho = \cos\pi h.
            $$

            Information moves one cell per sweep. Move the slider: the boundary value creeps down from the top edge.
            """),
            sweeps,
        ]
    )
    return (sweeps,)


@app.cell
def _(alt, jacobi, laplace_system, learn, mo, np, pl, sweeps):
    _, _direct, _xs = laplace_system(15)
    _u = jacobi(15, sweeps.value)[-1]
    _gx, _gy = np.meshgrid(np.round(_xs[1:-1], 3), np.round(_xs[1:-1], 3))
    _cells = pl.DataFrame({"x": _gx.ravel(), "y": _gy.ravel(), "u": _u.ravel()})
    _map = alt.Chart(_cells, title=f"u after {sweeps.value} Jacobi sweeps (top edge u = sin πx)").mark_rect().encode(
        x=alt.X("x:O", title="x", axis=alt.Axis(values=[0.25, 0.5, 0.75], labelAngle=0)),
        y=alt.Y("y:O", sort="descending", title="y", axis=alt.Axis(values=[0.25, 0.5, 0.75])),
        color=alt.Color("u:Q", scale=alt.Scale(scheme=learn.charts.SEQUENTIAL, domain=[0, 1])),
    )
    mo.hstack(
        [
            learn.style(_map, width=260, height=260),
            mo.md(
                f"After **{sweeps.value}** sweeps the largest error against the direct solve "
                f"is {np.abs(_u - _direct).max():.2e} (it starts at {np.abs(_direct).max():.2f}). "
                f"$\\rho = \\cos(\\pi/16) = {np.cos(np.pi / 16):.4f}$, so one sweep removes only "
                f"{100 * (1 - np.cos(np.pi / 16)):.1f}% of the slowest error."
            ),
        ],
        justify="start",
        gap=2,
    )


@app.cell
def _(learn):
    jac_q = learn.Question(
        prompt=(
            "Jacobi needs some number of sweeps to cut the error by $10^6$ on a $7 \\times 7$ "
            "interior grid ($h = 1/8$). On $31 \\times 31$ ($h = 1/32$) it needs about"
        ),
        options={
            "4 times as many": (
                "That tracks the width of the grid in cells, $1/h$. The rate depends on "
                "$1 - \\rho \\approx \\pi^2 h^2/2$, which goes with $h^2$."
            ),
            "16 times as many": (
                "$k \\propto h^{-2}$, and $h$ shrank by four, so the count grows sixteenfold. "
                "The direct solve did not care."
            ),
            "64 times as many": (
                "That counts unknowns times something. The count per sweep is set by $\\rho$, "
                "which depends on $h$, not on the number of unknowns."
            ),
        },
        answer="16 times as many",
        revisit="m06 §6",
    )
    jac_pred = learn.predict(jac_q)
    jac_pred
    return jac_pred, jac_q


@app.cell
def _(laplace_system, math, np, pl):
    _rows = []
    for _n in (7, 15, 31):
        _matrix, _direct, _xs = laplace_system(_n)
        _gx, _gy = np.meshgrid(_xs[1:-1], _xs[1:-1])
        _exact = np.sin(np.pi * _gx) * np.sinh(np.pi * _gy) / np.sinh(np.pi)
        _u = np.zeros((_n + 2, _n + 2))
        _u[-1, :] = np.sin(np.pi * _xs)
        _start, _k = np.abs(_direct).max(), 0
        while np.abs(_u[1:-1, 1:-1] - _direct).max() > 1e-6 * _start:
            _u[1:-1, 1:-1] = 0.25 * (_u[:-2, 1:-1] + _u[2:, 1:-1] + _u[1:-1, :-2] + _u[1:-1, 2:])
            _k += 1
        _rho = math.cos(math.pi / (_n + 1))
        _row = {"interior n": _n, "h": 1 / (_n + 1), "ρ = cos πh": _rho,
                "predicted sweeps": math.log(1e-6) / math.log(_rho), "measured sweeps": _k,
                "discretisation error": float(np.abs(_direct - _exact).max())}
        if _n <= 15:
            _row["ρ from eigenvalues"] = float(np.abs(np.linalg.eigvals(np.eye(_n * _n) - _matrix.toarray() / 4)).max())
        _rows.append(_row)
    jacobi_table = pl.DataFrame(_rows).with_columns(
        (pl.col("discretisation error").shift(1) / pl.col("discretisation error")).log(2).alias("order")
    )
    return (jacobi_table,)


@app.cell
def _(jac_pred, jac_q, jacobi_table, learn, mo, tidy):
    _k = jacobi_table["measured sweeps"]
    learn.reveal(
        jac_q,
        jac_pred.value,
        mo.vstack(
            [
                mo.ui.table(tidy(jacobi_table.to_dicts()), selection=None),
                mo.md(r"""
                Since $\rho = \cos\pi h \approx 1 - \pi^2 h^2/2$, the error falls like $\rho^k$ and

                $$
                k \approx \frac{\ln(\text{tol})}{\ln\rho} \approx \frac{2\ln(1/\text{tol})}{\pi^2 h^2}:
                $$

                sweeps grow like $h^{-2}$. The smooth error needs many one-cell crossings to drain out.
                """),
                mo.md(
                    f"Measured ratio {_k[2] / _k[0]:.1f} from $h = 1/8$ to $1/32$, step ratios "
                    f"{_k[1] / _k[0]:.2f} and {_k[2] / _k[1]:.2f}. The measured counts sit a "
                    "little below $\\ln(10^{-6})/\\ln\\rho$ because the starting error is not "
                    "purely the slowest mode. The spectral radius from the eigenvalues of "
                    "$I - D^{-1}A$ matches $\\cos\\pi h$ to rounding, and the discretisation "
                    "error has order 2 (M01's table again). The cure is not more sweeps: "
                    "conjugate gradients needs $O(1/h)$ iterations, multigrid $O(1)$."
                ),
            ]
        ),
    )


@app.cell
def _(learn):
    learn.breaks(learn.bank.breaks("m06", 6))


@app.cell
def _(learn, mo):
    faded_a = learn.numeric(
        "**Practice A (steps partly filled).** An explicit heat solve has $\\alpha = 0.01$, "
        "$\\Delta x = 0.05$ and $\\Delta t = 0.15$. First $r = \\alpha\\Delta t/\\Delta x^2 = "
        "0.01 \\times 0.15 / 0.0025 = \\;?$, then $g(\\pi) = 1 - 4r$. Enter $g(\\pi)$.",
        step=0.01,
    )
    mo.vstack([mo.md("## Practice"), faded_a])
    return (faded_a,)


@app.cell
def _(faded_a, learn):
    learn.check(
        faded_a.value,
        answer=1 - 4 * (0.01 * 0.15 / 0.05**2),
        tolerance=0.01,
        worked="$r = 0.0015/0.0025 = 0.6$, so $g(\\pi) = 1 - 2.4 = -1.4$. Since $|g| > 1$ the "
        "sawtooth grows by 1.4 each step: unstable. The largest stable step is "
        "$\\Delta t = \\Delta x^2/(2\\alpha) = 0.125$.",
    )


@app.cell
def _(learn, mo):
    faded_b = learn.numeric(
        "**Practice B (with a hint).** Sound in air, $c = 340$ m/s, on a mesh with "
        "$\\Delta x = 0.5$ m, stepped by leapfrog. Enter the largest stable $\\Delta t$ in "
        "milliseconds.",
        step=0.001,
    )
    mo.vstack(
        [
            faded_b,
            learn.hint(
                "The CFL condition is $\\nu = c\\,\\Delta t/\\Delta x \\le 1$.",
                "So $\\Delta t \\le \\Delta x / c$; convert seconds to milliseconds at the end.",
            ),
        ]
    )
    return (faded_b,)


@app.cell
def _(faded_b, learn):
    learn.check(
        faded_b.value,
        answer=1000 * 0.5 / 340,
        tolerance=0.01,
        worked="$\\Delta t \\le 0.5/340 = 1.47 \\times 10^{-3}$ s $= 1.47$ ms. Halving "
        "$\\Delta x$ halves it: the hyperbolic limit is linear in the mesh.",
    )


@app.cell
def _(learn):
    faded_c = learn.numeric(
        "**Practice C (on your own).** Jacobi on the one-dimensional model problem "
        "$-u'' = f$ with $h = 1/50$ has $\\rho = \\cos\\pi h$. About how many sweeps cut the "
        "error by $10^6$?",
        step=1,
    )
    faded_c
    return (faded_c,)


@app.cell
def _(faded_c, learn, math):
    learn.check(
        faded_c.value,
        answer=math.log(1e-6) / math.log(math.cos(math.pi / 50)),
        tolerance=100,
        worked="$\\cos(\\pi/50) = 0.99803$, $\\ln\\rho = -0.001975$, and "
        "$k = \\ln(10^{-6})/\\ln\\rho = 13.82/0.001975 \\approx 6990$. The shortcut "
        "$2\\ln(10^6)/(\\pi^2 h^2) = 27.6 \\times 2500/9.87 \\approx 7000$ agrees.",
    )


@app.cell
def _(learn, mo):
    mixed = [
        learn.Question(
            prompt="Steady temperature in a plate with fixed edge temperatures, $10^5$ unknowns. Which approach first?",
            options={
                "March the heat equation explicitly until it stops changing": (
                    "That is a Jacobi-like iteration with $r \\le 1/2$: its sweep count grows "
                    "like $h^{-2}$ (§6). The steady problem is elliptic; solve it as one."
                ),
                "Assemble the sparse system and solve it with CG or multigrid": (
                    "Elliptic means one linear system (M03). A Krylov method or multigrid "
                    "beats Jacobi because its count grows slowly or not at all with the mesh."
                ),
                "Choose the time step from the CFL condition": (
                    "Nothing travels in an equilibrium problem, so there is no wave speed. "
                    "CFL is the hyperbolic class's constraint."
                ),
            },
            answer="Assemble the sparse system and solve it with CG or multigrid",
        ),
        learn.Question(
            prompt="An implicit heat code is refined in $\\Delta x$ with $\\Delta t$ held fixed. The observed order falls from 2 towards 0, with errors near $10^{-4}$. Why?",
            options={
                "The round-off floor has been reached": (
                    "The round-off floor sits near $10^{-12}$ or below for a scheme like this, "
                    "not at $10^{-4}$ (M01 §5). Something else stopped shrinking."
                ),
                "The fixed time error now dominates the total": (
                    "The total is $O(\\Delta t) + O(\\Delta x^2)$; with $\\Delta t$ fixed the "
                    "first term is a floor, and the table measures it (§4, M01 §3)."
                ),
                "The implicit scheme went unstable on the fine grid": (
                    "Backward Euler is stable for every $r$, and instability shows as growth, "
                    "not as an error that stops falling."
                ),
            },
            answer="The fixed time error now dominates the total",
        ),
        learn.Question(
            prompt="An explicit diffusion code is stable on a coarse mesh and blows up on a fine one with the same $\\Delta t$. What should you compute?",
            options={
                "The largest r = α Δt / Δx² on the fine mesh": (
                    "$r$ quadruples when $\\Delta x$ halves at fixed $\\Delta t$, so a stable "
                    "$r = 0.4$ becomes $1.6$. The growth factor's size at $\\theta = \\pi$ "
                    "(an eigenvalue question, M05) says the rest."
                ),
                "The condition number of the initial data": (
                    "Conditioning (M01) bounds how input errors propagate in the problem; it "
                    "does not change with $\\Delta x$ in a way that makes a scheme grow."
                ),
                "The Courant number c Δt / Δx": (
                    "That is the hyperbolic limit, linear in $\\Delta x$. Diffusion's limit "
                    "goes with $\\Delta x^2$."
                ),
            },
            answer="The largest r = α Δt / Δx² on the fine mesh",
        ),
    ]
    mixed_quiz = learn.quiz(mixed, confidence=False)
    mo.vstack(
        [
            mo.md("**Mixed practice: which method, and why?** These mix this notebook with M01, M03 and M05."),
            mixed_quiz,
        ]
    )
    return mixed, mixed_quiz


@app.cell
def _(learn, mixed, mixed_quiz):
    learn.feedback(mixed, mixed_quiz.value)


@app.cell
def _(learn, mo):
    final = learn.quiz(learn.bank.questions("m06"))
    mo.vstack([mo.md("## Check yourself (closed book)"), final])
    return (final,)


@app.cell
def _(final, learn, mo):
    mo.vstack(
        [
            learn.feedback(learn.bank.questions("m06"), final.value),
            learn.takeaways(
                [
                    "$B^2 - 4AC$, read with every term on one side, gives the class at a point: "
                    "waves travel, diffusion forgets, equilibrium is settled everywhere at once.",
                    "Explicit diffusion: $g(\\pi) = 1 - 4r$, so $r \\le 1/2$ and "
                    "$\\Delta t \\propto \\Delta x^2$; just above the limit a sawtooth grows "
                    "geometrically.",
                    "Implicit steps remove the limit for the price of a linear solve per step; "
                    "they do not remove the time error.",
                    "A convergence table measures the total error: tie $\\Delta t$ to $\\Delta x$ "
                    "and you measure both at once.",
                    "CFL: the scheme's domain of dependence must contain the physical one, "
                    "$c\\,\\Delta t/\\Delta x \\le 1$.",
                    "Jacobi converges like $\\rho^k$ with $\\rho = \\cos\\pi h$: sweeps grow like "
                    "$h^{-2}$, which is why elliptic solvers are Krylov or multigrid.",
                ]
            ),
            learn.connection(
                "Pick a model you know (a part heating, a signal on a line, a field at "
                "equilibrium). Which class is it, which limit would an explicit solver hit, and "
                "how would you notice?"
            ),
            learn.answers(
                {
                    "Practice A": "$r = 0.6$, $g(\\pi) = -1.4$: unstable.",
                    "Practice B": "$\\Delta t \\le 1.47$ ms.",
                    "Practice C": "about 6990 sweeps.",
                    "Mixed practice": "solve the sparse system with CG or multigrid; the fixed "
                    "time error dominates; compute the largest $r$ on the fine mesh.",
                }
            ),
            learn.derivations(learn.bank.derived("m06")),
        ]
    )


if __name__ == "__main__":
    app.run()
