"""M06, elliptic, parabolic and hyperbolic: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

CLASSIFY = Question(
    prompt="$u_{xx} + 4u_{xy} + 3u_{yy} = 0$. Which class?",
    options={
        "Elliptic, because every coefficient is positive": (
            "The signs of the coefficients do not decide it; the discriminant does. "
            "$B^2 - 4AC = 16 - 12 = 4 > 0$."
        ),
        "Hyperbolic, because B² exceeds 4AC": (
            "$B^2 - 4AC = 16 - 12 = 4 > 0$: two real characteristic directions through every "
            "point, so hyperbolic."
        ),
        "Parabolic, because there is a mixed derivative": (
            "A mixed term changes the arithmetic, not the rule. Parabolic needs "
            "$B^2 - 4AC = 0$ exactly; here it is 4."
        ),
    },
    answer="Hyperbolic, because B² exceeds 4AC",
    revisit="m06 §1",
)

SIGN = Question(
    prompt="Laplace's equation written as $u_{xx} = -u_{yy}$ is read as $A = 1$, $C = -1$. What has gone wrong?",
    options={
        "Nothing: the class is then hyperbolic": (
            "Moving a term across the equals sign cannot change the physics. The coefficients "
            "must be read with every term on one side: $u_{xx} + u_{yy} = 0$ gives $C = +1$."
        ),
        "The coefficients were read before moving every term to one side": (
            "With $u_{xx} + u_{yy} = 0$, $A = C = 1$ and $B^2 - 4AC = -4$: elliptic. One sign "
            "slip flips it to $+4$, hyperbolic."
        ),
        "B should be 1, not 0": (
            "$B$ multiplies $u_{xy}$, and there is no mixed derivative. The error is the sign "
            "of $C$, from reading a term on the wrong side."
        ),
    },
    answer="The coefficients were read before moving every term to one side",
    revisit="m06 §1",
)

FTCS_LIMIT = Question(
    prompt="The explicit heat scheme has growth factor $g(\\theta) = 1 - 4r\\sin^2(\\theta/2)$. Which mode decides the limit $r \\le 1/2$?",
    options={
        "The smoothest mode, θ near 0": (
            "There $g \\to 1$ from below, which is safe for every $r$. The danger is at the "
            "other end of the spectrum."
        ),
        "The grid-scale sawtooth, θ = π": (
            "$g(\\pi) = 1 - 4r$, and $|1 - 4r| \\le 1$ needs $r \\le 1/2$. The mode that "
            "alternates sign from node to node is the first to grow."
        ),
        "Whichever mode the initial data contains most of": (
            "Stability is about every mode, including the ones present only at round-off "
            "level. A smooth start still blows up: rounding seeds the sawtooth."
        ),
    },
    answer="The grid-scale sawtooth, θ = π",
    revisit="m06 §2",
)

IMPLICIT = Question(
    prompt="Backward Euler for the heat equation is stable for every $r$. What does a very large $r$ cost you?",
    options={
        "Nothing: stable means accurate": (
            "Stability bounds the growth; it says nothing about the size of the error. At "
            "$r = 20$ on §3's grid the error is 28 times that at $r = 0.4$."
        ),
        "Accuracy: the step is too long to follow the decay": (
            "The time error is $O(\\Delta t)$, and $\\Delta t = r\\,\\Delta x^2$ grows with $r$. "
            "Stability lets you take the step; accuracy decides whether you should."
        ),
        "Stability: it fails above r = 1/2 like the explicit scheme": (
            "Backward Euler's factor $1/(1 + 4r\\sin^2(\\theta/2))$ lies in $(0, 1]$ for every "
            "$r > 0$. There is no limit to cross."
        ),
    },
    answer="Accuracy: the step is too long to follow the decay",
    revisit="m06 §3",
)

COST = Question(
    prompt="An explicit heat solve at fixed $r$ reaches $t = 1$. You halve $\\Delta x$. The work grows by about",
    options={
        "a factor of 2": (
            "That counts the doubled nodes only. The step must also shrink by four, since "
            "$\\Delta t = r\\,\\Delta x^2$."
        ),
        "a factor of 4": (
            "That counts the extra steps only. Each step also has twice as many nodes."
        ),
        "a factor of 8": (
            "Four times the steps, because $\\Delta t \\propto \\Delta x^2$, times twice the "
            "nodes per step."
        ),
    },
    answer="a factor of 8",
    revisit="m06 §2",
)

CFL = Question(
    prompt="Leapfrog for $u_{tt} = c^2 u_{xx}$ runs at Courant number $\\nu = c\\,\\Delta t/\\Delta x = 1.05$. Why does it fail?",
    options={
        "The time step is too large for second-order accuracy": (
            "Accuracy degrades gradually; this is an instability. At $\\nu = 1$ the scheme is "
            "exact on the grid, and just past it the shortest modes grow geometrically."
        ),
        "The wave speed is too high for the grid to resolve": (
            "Any speed is fine if $\\Delta t$ shrinks with it. The condition is on the "
            "ratio $c\\,\\Delta t/\\Delta x$, not on $c$."
        ),
        "The scheme cannot see the data the exact answer depends on": (
            "After $n$ steps the scheme reads $n\\Delta x = ct/\\nu$ either side, which is less "
            "than the physical $ct$ when $\\nu > 1$. Von Neumann gives the same line: "
            "$|g| > 1$ for the shortest waves."
        ),
    },
    answer="The scheme cannot see the data the exact answer depends on",
    revisit="m06 §5",
)

JACOBI = Question(
    prompt="Jacobi on the five-point Laplacian has spectral radius $\\rho = \\cos(\\pi h)$. Halve $h$: the iterations to a fixed tolerance grow by about",
    options={
        "a factor of 4": (
            "Iterations $\\approx \\ln(\\text{tol})/\\ln\\rho \\approx 2\\ln(1/\\text{tol})/(\\pi^2 h^2)$, "
            "so halving $h$ multiplies them by four. §6 measures 4.0."
        ),
        "a factor of 2": (
            "That would hold if $1 - \\rho$ were proportional to $h$. It is $\\pi^2 h^2/2$, "
            "so the count scales like $h^{-2}$."
        ),
        "nothing: Jacobi's rate does not depend on the mesh": (
            "That is multigrid's property, not Jacobi's. A sweep moves information one cell, "
            "and the mesh gets wider in cells as $h$ shrinks."
        ),
    },
    answer="a factor of 4",
    revisit="m06 §6",
)

ORDER_SIXTH = Question(
    prompt="The explicit heat scheme at fixed $r$ shows observed order 2 in $\\Delta x$. Why 2, when the time step is only first order?",
    options={
        "Because Δt = r Δx², so O(Δt) is O(Δx²)": (
            "The time error $O(\\Delta t)$ and the space error $O(\\Delta x^2)$ are the same "
            "size when $\\Delta t$ is tied to $\\Delta x^2$. At $r = 1/6$ their leading terms "
            "even cancel."
        ),
        "Because the time error is negligible on any grid": (
            "It is not negligible: it is the same order as the space error. At $r = 1/6$ the "
            "two cancel, and the table shows order 4."
        ),
        "Because a convergence table only measures the space error": (
            "The table measures the total error against the exact solution. It cannot tell "
            "the two sources apart unless you vary them separately."
        ),
    },
    answer="Because Δt = r Δx², so O(Δt) is O(Δx²)",
    revisit="m06 §4",
)

QUIZ = [CLASSIFY, FTCS_LIMIT, IMPLICIT, ORDER_SIXTH, CFL, JACOBI]
RECALL = [SIGN, FTCS_LIMIT, COST, CFL, JACOBI]

BREAKS = [
    Breaks(
        1,
        "the discriminant test",
        "a linear second-order equation in two variables, read at one point",
        "with variable coefficients the class can change across the region "
        "($u_{yy} - x\\,u_{xx}$ has $\\Delta = 4x$); with three or more variables a single "
        "discriminant no longer exists",
        "evaluate $B^2 - 4AC$ over the whole region, or the signs of the coefficient "
        "matrix's eigenvalues in more variables",
    ),
    Breaks(
        2,
        "the explicit limit r ≤ 1/2",
        "constant $\\alpha$ on a uniform mesh, so one $r$ describes every node",
        "a variable $\\alpha$ or a stretched mesh has a local $r$; the largest one decides, "
        "and a single hot spot over the limit grows a sawtooth there",
        "compute $\\max_i \\alpha_i\\,\\Delta t/\\Delta x_i^2$, and watch $\\max|u|$: a diffusing "
        "answer never exceeds its initial maximum",
    ),
    Breaks(
        3,
        "an implicit step",
        "a long step is still short next to the time scale you care about",
        "past that, it is stable and wrong: backward Euler over-damps, and Crank–Nicolson keeps "
        "$g(\\pi)$ near $-1$, so a kink rings instead of smoothing",
        "halve $\\Delta t$ and compare; if the answer moves by more than the tolerance, the "
        "step is set by accuracy, not stability",
    ),
    Breaks(
        4,
        "a measured order",
        "every error source shrinks with the refinement you make, at a known rate",
        "tying $\\Delta t$ to $\\Delta x$ mixes the time and space errors, so the table can show "
        "order 2 or 4 for the same spatial stencil",
        "refine $\\Delta x$ with $\\Delta t$ held tiny to isolate the space error, then the other "
        "way round",
    ),
    Breaks(
        5,
        "the CFL condition",
        "one known, constant wave speed $c$",
        "with a variable speed or a system, the fastest local wave decides; with a nonlinear "
        "equation the speed depends on the answer and can grow during the run",
        "compute $\\nu$ from the largest speed on the grid at every step; a conserved energy "
        "that drifts upwards is an instability starting",
    ),
    Breaks(
        6,
        "Jacobi iteration",
        "a spectral radius below one, which irreducible diagonal dominance guarantees here",
        "$\\rho = \\cos(\\pi h) \\to 1$ as the mesh refines, so the smooth error modes barely "
        "move and the count grows like $h^{-2}$",
        "plot the error or residual on a log scale: a straight line of slope $\\ln\\rho$; "
        "if the count quadruples when $h$ halves, use CG or multigrid",
    ),
]

DERIVED = [
    Derivation(
        "§1 Reading the class",
        "Herman, Introduction to Partial Differential Equations, 2.6: Classification of Second Order PDEs",
        "https://math.libretexts.org/Bookshelves/Differential_Equations/Introduction_to_Partial_Differential_Equations_(Herman)/02%3A_Second_Order_Partial_Differential_Equations/2.06%3A_Classification_of_Second_Order_PDEs",
        "the discriminant, characteristic directions and canonical forms for each class.",
    ),
    Derivation(
        "§2 The explicit heat scheme",
        "LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations",
        "https://doi.org/10.1137/1.9780898717839",
        "the method of lines for diffusion, von Neumann analysis and the limit $r \\le 1/2$ "
        "(the chapter on diffusion equations).",
    ),
    Derivation(
        "§3 Implicit schemes",
        "LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations",
        "https://doi.org/10.1137/1.9780898717839",
        "backward Euler and Crank–Nicolson for the heat equation, unconditional stability, "
        "and stiffness.",
    ),
    Derivation(
        "§5 The wave equation and the CFL condition",
        "LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations",
        "https://doi.org/10.1137/1.9780898717839",
        "the CFL condition, domains of dependence and von Neumann analysis for hyperbolic "
        "problems (the chapter on advection equations and hyperbolic systems).",
    ),
    Derivation(
        "§6 Jacobi on the Laplacian",
        "Briggs, Henson and McCormick (2000), A Multigrid Tutorial",
        "https://doi.org/10.1137/1.9780898719505",
        "Jacobi on the model problem, the eigenvalues of its iteration matrix, and why the "
        "smooth modes converge slowly.",
    ),
]
