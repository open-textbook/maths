"""M04, optimisation and descent: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

QUADRATIC = Question(
    prompt="$A$ is symmetric positive definite. Where is the minimum of $f(x) = \\tfrac12 x^{\\mathsf T} A x - b^{\\mathsf T} x$?",
    options={
        "Where Ax = b, because the gradient is Ax - b": (
            "$\\nabla f = Ax - b$ vanishes only at $x^* = A^{-1}b$, and the Hessian $A$ is "
            "positive definite, so that stationary point is the unique minimum."
        ),
        "Where Ax = 0, the null space of A": (
            "That forgets the linear term. $A$ positive definite has no null space beyond 0, "
            "and the $-b^{\\mathsf T}x$ term moves the bottom to $A^{-1}b$."
        ),
        "Wherever the residual b - Ax is smallest in size, which may not be zero": (
            "That is least squares for a non-square system. For a square SPD $A$ the residual "
            "reaches exactly zero at the minimum."
        ),
    },
    answer="Where Ax = b, because the gradient is Ax - b",
    revisit="m04 §1",
)

WINDOW = Question(
    prompt="Gradient descent with a fixed step $t$ on a quadratic whose Hessian has eigenvalues 2 and 50. Which steps converge?",
    options={
        "0 < t < 0.02, one over the largest eigenvalue": (
            "$1/\\lambda_{\\max}$ is the step that kills the stiffest mode in one go; the "
            "window is twice as wide, because $|1 - t\\lambda| < 1$ allows overshoot."
        ),
        "0 < t < 1, two over the smallest eigenvalue": (
            "The smallest eigenvalue sets the speed, not the limit. At $t = 0.5$ the stiff "
            "mode is multiplied by $1 - 25 = -24$ every step."
        ),
        "0 < t < 0.04, two over the largest eigenvalue": (
            "Each mode is multiplied by $1 - t\\lambda_i$; all shrink only if "
            "$|1 - t\\lambda_i| < 1$ for every $i$, so $t < 2/50$."
        ),
    },
    answer="0 < t < 0.04, two over the largest eigenvalue",
    revisit="m04 §2",
)

SPEED = Question(
    prompt="The condition number $\\kappa$ of $A$ grows a hundredfold. Roughly how do the iteration counts of steepest descent and of conjugate gradients change?",
    options={
        "Both grow a hundredfold": (
            "True of steepest descent, whose factor $(\\kappa-1)/(\\kappa+1)$ makes the count "
            "grow like $\\kappa$. CG's factor uses $\\sqrt\\kappa$."
        ),
        "Steepest descent a hundredfold, conjugate gradients tenfold": (
            "Steepest descent needs about $\\tfrac{\\kappa}{2}\\ln(1/\\varepsilon)$ steps; "
            "CG's bound $(\\sqrt\\kappa-1)/(\\sqrt\\kappa+1)$ gives about "
            "$\\tfrac{\\sqrt\\kappa}{2}\\ln(2/\\varepsilon)$."
        ),
        "Neither changes: a line search adapts the step": (
            "A line search fixes the length, not the direction. On a narrow valley the "
            "direction is the slow part, and it still zig-zags."
        ),
    },
    answer="Steepest descent a hundredfold, conjugate gradients tenfold",
    revisit="m04 §3",
)

ZIGZAG = Question(
    prompt="Steepest descent with an exact line search zig-zags across a narrow valley. Why?",
    options={
        "Rounding error deflects each step": (
            "It zig-zags in exact arithmetic too. The geometry does it, not the floating point."
        ),
        "Each new gradient is orthogonal to the last step, so the path turns a right angle every time": (
            "At the exact minimum along $g_k$ the slope along $g_k$ is zero, so "
            "$g_{k+1}^{\\mathsf T} g_k = 0$. In an elongated bowl that means short, perpendicular hops."
        ),
        "The step is too large and overshoots the valley floor": (
            "The exact step is the best one along the line, so it cannot overshoot along it. "
            "The trouble is the direction, which points across the valley rather than along it."
        ),
    },
    answer="Each new gradient is orthogonal to the last step, so the path turns a right angle every time",
    revisit="m04 §3",
)

FINITE = Question(
    prompt="$A$ is $1000 \\times 1000$, SPD, with only four distinct eigenvalues. In exact arithmetic conjugate gradients finishes in",
    options={
        "at most 1000 iterations, one per unknown": (
            "That is the textbook guarantee, but it is loose. CG's error after $k$ steps is a "
            "degree-$k$ polynomial in $A$ applied to $e_0$, and that can vanish sooner."
        ),
        "at most 4 iterations": (
            "A degree-4 polynomial with $P(0) = 1$ can vanish at all four eigenvalues, so the "
            "error is zero after four steps, whatever $n$ is."
        ),
        "about the square root of kappa iterations": (
            "The $\\sqrt\\kappa$ bound is for a spread-out spectrum. With four eigenvalues "
            "the finite-termination argument is sharper."
        ),
    },
    answer="at most 4 iterations",
    revisit="m04 §4",
)

NEWTON = Question(
    prompt="Newton's method $x_{k+1} = x_k - H^{-1}\\nabla f(x_k)$ on $f(x) = \\tfrac12 x^{\\mathsf T}Ax - b^{\\mathsf T}x$, from any start:",
    options={
        "converges quadratically, in a handful of steps": (
            "Quadratic convergence is what Newton does on a general smooth $f$ near the "
            "minimum. On a quadratic it is better than that."
        ),
        "lands on the minimum in one step": (
            "$H = A$ and $\\nabla f = Ax_0 - b$, so $x_1 = x_0 - A^{-1}(Ax_0 - b) = A^{-1}b$. "
            "The Newton step on a quadratic is the linear solve."
        ),
        "needs a line search, or it may diverge": (
            "On a quadratic the Newton model is the function itself, so the full step is exact. "
            "The line search is for a non-quadratic $f$ far from the minimum."
        ),
    },
    answer="lands on the minimum in one step",
    revisit="m04 §5",
)

GAUSS_NEWTON = Question(
    prompt="For $f = \\tfrac12\\|r(x)\\|^2$ the Hessian is $J^{\\mathsf T}J + \\sum_i r_i \\nabla^2 r_i$. What does Gauss–Newton drop, and when does that cost speed?",
    options={
        "The residual-weighted second derivatives; it costs speed when the residuals at the fit stay large": (
            "With zero residual at the answer the dropped term vanishes there and Gauss–Newton "
            "is as fast as Newton. A misfit leaves it linear, with a factor that grows with the misfit."
        ),
        "The J-transpose-J term; it costs speed when J is ill-conditioned": (
            "$J^{\\mathsf T}J$ is the part kept: it needs only first derivatives. "
            "Ill-conditioning hurts the solve, not the model."
        ),
        "The off-diagonal terms; it costs speed when parameters are correlated": (
            "Nothing is diagonalised. Gauss–Newton keeps the full $J^{\\mathsf T}J$ and drops "
            "the second derivatives of the residuals."
        ),
    },
    answer="The residual-weighted second derivatives; it costs speed when the residuals at the fit stay large",
    revisit="m04 §5",
)

KKT = Question(
    prompt="Why can conjugate gradients not be applied straight to the KKT matrix $\\begin{pmatrix}K & B^{\\mathsf T}\\\\ B & 0\\end{pmatrix}$?",
    options={
        "It is singular because of the zero block": (
            "A zero block does not make it singular: with $K$ SPD and $B$ of full row rank "
            "the matrix is invertible. It is indefinite."
        ),
        "It is not symmetric": (
            "It is symmetric: the off-diagonal blocks are $B^{\\mathsf T}$ and $B$."
        ),
        "It is indefinite: it has negative as well as positive eigenvalues": (
            "CG minimises $\\tfrac12 z^{\\mathsf T}Mz - c^{\\mathsf T}z$, which has no "
            "minimum when $M$ has a negative eigenvalue. The solution is a saddle point; "
            "use MINRES, a block preconditioner or a direct solve."
        ),
    },
    answer="It is indefinite: it has negative as well as positive eigenvalues",
    revisit="m04 §6",
)

PENALTY = Question(
    prompt="A rigid constraint is replaced by a bush of stiffness $k$. As $k$ rises, the distance from the rigid answer",
    options={
        "falls like 1/k for ever, so a huge k is the best approximation": (
            "In exact arithmetic, yes. In doubles the Hessian $K + kB^{\\mathsf T}B$ has "
            "condition number growing like $k$, and its rounding error eventually wins."
        ),
        "falls like 1/k, then grows again once the conditioning costs more than the model error": (
            "Model error about $C/k$ plus rounding about $\\epsilon\\kappa \\propto \\epsilon k$: "
            "the same V as a finite difference's round-off floor."
        ),
        "is zero once k exceeds the other stiffnesses": (
            "A finite $k$ always leaves a deflection $p/k$ at the constraint; only the limit is rigid."
        ),
    },
    answer="falls like 1/k, then grows again once the conditioning costs more than the model error",
    revisit="m04 §6",
)

QUIZ = [QUADRATIC, WINDOW, SPEED, ZIGZAG, FINITE, NEWTON, GAUSS_NEWTON, KKT, PENALTY]
RECALL = [WINDOW, SPEED, FINITE, NEWTON, KKT]

BREAKS = [
    Breaks(
        1,
        "minimising by solving $Ax = b$",
        "$A$ is symmetric positive definite, so the stationary point is a minimum",
        "with a negative eigenvalue the stationary point is a saddle and $f$ has no minimum; "
        "a descent method then runs off to $-\\infty$ along that eigenvector",
        "a Cholesky factorisation succeeds exactly when $A$ is SPD; it is the cheapest test",
    ),
    Breaks(
        2,
        "a fixed step",
        "a known bound on the largest curvature $\\lambda_{\\max}$",
        "a step above $2/\\lambda_{\\max}$ multiplies the stiffest mode by more than 1 in size "
        "each step; the run looks plausible for a while, then overflows",
        "watch $f$: a fixed-step run whose $f$ ever rises on a convex problem has left the window",
    ),
    Breaks(
        3,
        "steepest descent with a line search",
        "a moderate condition number, since the factor per step is $(\\kappa-1)/(\\kappa+1)$",
        "at $\\kappa = 10^4$ the error falls by about $2 \\times 10^{-4}$ of itself per step; "
        "the run looks converged because $f$ barely changes, while the error is still large",
        "measure the rate as in M01: the slope of $\\log$ error per iteration against "
        "$\\log\\frac{\\kappa-1}{\\kappa+1}$",
    ),
    Breaks(
        4,
        "conjugate gradients",
        "$A$ symmetric positive definite, and enough precision that the directions stay conjugate",
        "in floating point the directions lose conjugacy, so finite termination is lost and the "
        "$\\sqrt\\kappa$ rate is what you get; an indefinite or non-symmetric $A$ breaks it outright",
        "the residual should fall at least as fast as the $\\sqrt\\kappa$ bound; a stall means "
        "lost conjugacy, a non-SPD matrix, or a preconditioner that is not SPD",
    ),
    Breaks(
        5,
        "Newton and Gauss–Newton",
        "a start close enough that the quadratic model is good, and a Hessian (or "
        "$J^{\\mathsf T}J$) that is positive definite there",
        "far from the minimum the pure Newton step can raise $f$ or head for a saddle; "
        "Gauss–Newton slows to linear when the residual at the fit is large",
        "check $f$ falls at every step (else damp it with a line search), and measure the "
        "observed order: 2 for Newton, less for Gauss–Newton on a misfit",
    ),
    Breaks(
        6,
        "the KKT system and its compliant version",
        "the constraint rows $B$ are independent, and for the compliant form a stiffness far "
        "above the structure's",
        "redundant rows make the KKT matrix singular; a bush that is too soft gives the wrong "
        "answer, and one that is too stiff gives a Hessian too ill-conditioned to solve",
        "run a ladder of stiffnesses and require the distance to the rigid answer to fall "
        "steadily; a turn upwards is the round-off floor",
    ),
]

DERIVED = [
    Derivation(
        "§1 A minimum is a linear solve",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "first- and second-order optimality conditions for unconstrained problems (ch. 2).",
    ),
    Derivation(
        "§2 The step window",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "line search methods, the Wolfe conditions, and the rate of steepest descent (ch. 3).",
    ),
    Derivation(
        "§3 Conditioning sets the speed",
        "Boyd and Vandenberghe (2004), Convex Optimization",
        "https://doi.org/10.1017/CBO9780511804441",
        "gradient descent with exact and backtracking line search, and its convergence in "
        "terms of the condition number (ch. 9).",
    ),
    Derivation(
        "§4 Conjugate gradients",
        "Saad (2003), Iterative Methods for Sparse Linear Systems",
        "https://doi.org/10.1137/1.9780898718003",
        "CG as a Krylov method, its optimality in the A-norm, and the Chebyshev bound (ch. 6).",
    ),
    Derivation(
        "§4 Conjugate gradients",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "CG as polynomial approximation, and why a clustered spectrum converges fast.",
    ),
    Derivation(
        "§5 Newton and Gauss–Newton",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "Newton's quadratic convergence (ch. 3) and Gauss–Newton for least squares (ch. 10).",
    ),
    Derivation(
        "§6 Constraints and the KKT system",
        "Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems",
        "https://doi.org/10.1017/S0962492904000212",
        "the indefinite KKT matrix, its eigenvalues, the Schur complement, and penalty and "
        "regularised formulations.",
    ),
    Derivation(
        "§6 Constraints and the KKT system",
        "Boyd and Vandenberghe (2004), Convex Optimization",
        "https://doi.org/10.1017/CBO9780511804441",
        "Lagrange multipliers, the KKT conditions, and equality-constrained Newton (ch. 5 and 10).",
    ),
]
