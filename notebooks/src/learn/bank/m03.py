"""M03, linear systems and conditioning: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

COST = Question(
    prompt="Dense LU on $n$ unknowns takes 0.1 s. About how long for $2n$?",
    options={
        "About 0.4 s": (
            "That is quadratic growth, the cost of the two triangular solves once $L$ and $U$ "
            "exist. The factorisation itself is cubic."
        ),
        "About 0.8 s": (
            "Elimination does about $n^3/3$ multiply-add pairs, so doubling $n$ multiplies the "
            "work by $2^3 = 8$."
        ),
        "About 0.2 s": (
            "Linear growth would hold if each unknown needed a fixed amount of work. Each "
            "elimination step updates a whole trailing block, $(n-k)^2$ entries."
        ),
    },
    answer="About 0.8 s",
    revisit="m03 §1",
)

PIVOT = Question(
    prompt=(
        "Elimination without row swaps on $\\begin{pmatrix} 10^{-20} & 1 \\\\ 1 & 1 \\end{pmatrix} x "
        "= (1, 2)$ returns $x_1 = 0$, although $\\kappa_\\infty(A) = 4$. Who is to blame?"
    ),
    options={
        "The matrix: a tiny entry makes it ill-conditioned": (
            "$\\kappa_\\infty = 4$: the problem is benign. Swapping the rows gives $x_1 = 1$ to "
            "full precision, so the loss is the algorithm's."
        ),
        "The algorithm: the multiplier 1e20 swamps the second row": (
            "$u_{22} = 1 - 10^{20}$ rounds to $-10^{20}$, so the 1 in row 2 is lost. Partial "
            "pivoting keeps every multiplier at most 1 in size and avoids it."
        ),
        "Floating point overflow in the division by 1e-20": (
            "$10^{20}$ is far below the overflow threshold near $10^{308}$. Nothing overflows; "
            "digits are lost to rounding."
        ),
    },
    answer="The algorithm: the multiplier 1e20 swamps the second row",
    revisit="m03 §2",
)

RESIDUAL = Question(
    prompt=(
        "A solve returns $\\hat x$ with $\\|r\\|/\\|b\\| = 10^{-16}$, and $\\kappa(A) = 10^{12}$. "
        "What can you say about $\\|\\hat x - x\\|/\\|x\\|$?"
    ),
    options={
        "It is about 1e-16, the same as the residual": (
            "The residual measures how well $\\hat x$ satisfies the equation, not how close it "
            "is to $x$. The condition number stands between the two."
        ),
        "Nothing: the residual carries no information about the error": (
            "It does, through the bound $\\|\\hat x - x\\|/\\|x\\| \\le \\kappa \\|r\\|/\\|b\\|$. "
            "A small residual is useful exactly when $\\kappa$ is known."
        ),
        "It is at most about 1e-4": (
            "Forward error $\\le \\kappa \\cdot \\|r\\|/\\|b\\| = 10^{12} \\times 10^{-16}$. "
            "Twelve of sixteen digits may be gone."
        ),
    },
    answer="It is at most about 1e-4",
    revisit="m03 §3",
)

BACKWARD = Question(
    prompt="Gaussian elimination with partial pivoting is *backward stable*. What does that promise?",
    options={
        "The computed answer exactly solves a nearby system": (
            "$(A + \\Delta A)\\hat x = b$ with $\\|\\Delta A\\|/\\|A\\|$ a modest multiple of "
            "$\\epsilon$. The forward error is then at most about $\\kappa$ times that."
        ),
        "The computed answer is accurate to about machine epsilon": (
            "That is a forward-error claim, and on an ill-conditioned matrix it is false. The "
            "Hilbert matrix of order 12 loses most of its digits to a backward-stable solve."
        ),
        "The method never divides by a small number": (
            "Pivoting picks the largest available pivot, but that can still be small. The "
            "guarantee is about the perturbation the answer solves exactly."
        ),
    },
    answer="The computed answer exactly solves a nearby system",
    revisit="m03 §4",
)

NORMAL = Question(
    prompt="Why do the normal equations $A^\\top A x = A^\\top b$ lose more digits than QR?",
    options={
        "Forming A-transpose-A squares the condition number": (
            "The singular values of $A^\\top A$ are $\\sigma_i^2$, so $\\kappa(A^\\top A) = "
            "\\kappa(A)^2$. QR solves $Rx = Q^\\top b$ with $\\kappa(R) = \\kappa(A)$."
        ),
        "They solve a different least-squares problem": (
            "In exact arithmetic they give the same minimiser as QR. The difference is "
            "how much rounding each formulation amplifies."
        ),
        "Cholesky is less stable than Householder QR": (
            "Cholesky is backward stable for an SPD matrix. The damage is done before it "
            "starts, when $A^\\top A$ is formed and its condition squared."
        ),
    },
    answer="Forming A-transpose-A squares the condition number",
    revisit="m03 §5",
)

RANK = Question(
    prompt=(
        "The singular values of a Jacobian are $1.7,\\ 1.0,\\ 6 \\times 10^{-13}$. otkd counts "
        "those above $10^{-10}\\sigma_1$. What does it report?"
    ),
    options={
        "Full rank 3, with condition number about 3e12": (
            "Every singular value is non-zero, but $6 \\times 10^{-13}$ is below the "
            "threshold $1.7 \\times 10^{-10}$. Rank is a decision with a tolerance."
        ),
        "Rank 2: one rule is numerically a combination of the others": (
            "The smallest singular value is below $10^{-10}\\sigma_1$, so it counts as zero. "
            "The left singular vector for it names the rows in the dependence."
        ),
        "Rank 1, because only one singular value exceeds 1": (
            "The threshold is relative to $\\sigma_1$, not absolute. $1.0$ is well above "
            "$10^{-10} \\times 1.7$."
        ),
    },
    answer="Rank 2: one rule is numerically a combination of the others",
    revisit="m03 §6",
)

NEWTON = Question(
    prompt="Each Newton step solves $J\\,\\delta = -F$. What does an ill-conditioned $J$ at the root cost?",
    options={
        "Nothing: Newton's quadratic convergence absorbs any error in the step": (
            "Quadratic convergence assumes the step is accurate and $J$ non-singular at the "
            "root. As $J$ approaches singularity the convergence degrades towards linear."
        ),
        "Newton cannot run unless J is well conditioned": (
            "It runs, and otkd falls back to least squares if the solve fails. The price is "
            "accuracy and speed, not whether a step can be taken."
        ),
        "The step is only good to about kappa times epsilon, and near a singular J convergence slows": (
            "The step is a linear solve, so it inherits $\\kappa(J)\\epsilon$. A singular $J$ at "
            "the root is the $n$-dimensional double root of M02."
        ),
    },
    answer="The step is only good to about kappa times epsilon, and near a singular J convergence slows",
    revisit="m03 §3",
)

INVERSE = Question(
    prompt="Why solve $Ax = b$ with LU rather than form $A^{-1}$ and multiply?",
    options={
        "The inverse is not backward stable for x, and costs about three times as much": (
            "$\\hat x = \\mathrm{fl}(A^{-1})b$ can have a backward error near $\\kappa\\epsilon$; "
            "LU's stays near $\\epsilon$. Inversion also costs about $n^3$ against $n^3/3$."
        ),
        "The inverse gives the same answer but is slower": (
            "On the Hilbert matrix of order 12 the inverse's backward error is about $10^{-2}$ "
            "against LU's, below $10^{-16}$. Speed is the smaller reason."
        ),
        "An inverse does not exist for most matrices": (
            "A random square matrix is invertible with probability one. The objection is "
            "accuracy and cost, not existence."
        ),
    },
    answer="The inverse is not backward stable for x, and costs about three times as much",
    revisit="m03 §4",
)

QUIZ = [COST, PIVOT, RESIDUAL, BACKWARD, NORMAL, RANK, NEWTON]
RECALL = [RESIDUAL, PIVOT, NORMAL, RANK, INVERSE]

BREAKS = [
    Breaks(
        1,
        "LU factorisation",
        "every pivot $u_{kk}$ met on the way is non-zero, which holds for a non-singular "
        "matrix once rows may be swapped",
        "a zero pivot stops elimination without row swaps even when $A$ is invertible "
        "(try $\\begin{pmatrix} 0 & 1 \\\\ 1 & 0 \\end{pmatrix}$), and a dense factor of a "
        "large sparse matrix fills in and runs out of memory",
        "the factor reports its pivots; `scipy.linalg.lu_factor` warns on an exactly zero one",
    ),
    Breaks(
        2,
        "partial pivoting",
        "the growth factor $\\rho = \\max|u_{ij}| / \\max|a_{ij}|$ stays modest",
        "it can reach $2^{n-1}$ (Wilkinson's example: 1 on the diagonal and in the last "
        "column, $-1$ below the diagonal), though it is rare in practice",
        "compute $\\rho$ from `scipy.linalg.lu`; a large one says the backward error may be "
        "large too",
    ),
    Breaks(
        3,
        "the error bound",
        "you know $\\kappa(A)$ in the norm you measure the error in",
        "$\\kappa$ needs $\\|A^{-1}\\|$; beyond $\\kappa \\approx 1/\\epsilon$ it is no longer "
        "well defined in doubles: for the Hilbert matrix of order 13 the exact $\\kappa_2$ is "
        "$5.6 \\times 10^{17}$, the copy rounded to doubles has $2.2 \\times 10^{18}$, and "
        "numpy reports $4.7 \\times 10^{17}$",
        "`np.linalg.cond`, or a LAPACK estimate from the factors; treat $\\kappa\\epsilon$ "
        "near 1 as no digits",
    ),
    Breaks(
        4,
        "backward stability",
        "the answer is judged by the data it exactly solves, and that data was itself only "
        "known to about $\\epsilon$",
        "a backward-stable answer to an ill-conditioned problem can still be wrong in every "
        "digit; stability bounds the algorithm's share, not the problem's",
        "compute $\\eta = \\|r\\| / (\\|A\\|\\|\\hat x\\| + \\|b\\|)$; near $\\epsilon$ means "
        "the solver did its job",
    ),
    Breaks(
        5,
        "QR least squares",
        "$A$ has full column rank and the fit residual is small",
        "with rank deficiency $R$ has a near-zero diagonal and the coefficients are "
        "arbitrary in the null direction; with a large residual even QR's sensitivity "
        "carries a $\\kappa^2 \\tan\\theta$ term",
        "look at $|r_{kk}|$ or the singular values; switch to the SVD when the smallest is "
        "near $\\epsilon\\sigma_1$",
    ),
    Breaks(
        6,
        "a rank decision",
        "a gap in the singular values separates the zero ones from the rest",
        "with no gap the rank depends on `rtol`, and a change of tolerance changes otkd's "
        "verdict between square, redundant and under-determined",
        "print the singular values beside the threshold $10^{-10}\\sigma_1$ and look for "
        "several orders of magnitude of daylight",
    ),
]

DERIVED = [
    Derivation(
        "§1 Gaussian elimination is LU",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "elimination as $A = LU$ and its $\\tfrac{2}{3}n^3$ flop count, in the lectures on "
        "systems of equations.",
    ),
    Derivation(
        "§2 Partial pivoting",
        "Higham (2002), Accuracy and Stability of Numerical Algorithms",
        "https://doi.org/10.1137/1.9780898718027",
        "the backward error of LU in terms of the growth factor, and the cases where "
        "pivoting's growth is large.",
    ),
    Derivation(
        "§3 Condition number and the error bound",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "condition numbers of problems and of matrices, and the bound "
        "$\\|\\delta x\\|/\\|x\\| \\le \\kappa\\|\\delta b\\|/\\|b\\|$ (Lecture 12).",
    ),
    Derivation(
        "§4 Backward stability",
        "Higham (2002), Accuracy and Stability of Numerical Algorithms",
        "https://doi.org/10.1137/1.9780898718027",
        "forward and backward error, the normwise backward error of a computed solution "
        "(Rigal and Gaches), and why inverting is not backward stable for $x$.",
    ),
    Derivation(
        "§5 Least squares: normal equations against QR",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "least squares by normal equations, QR and SVD, and the conditioning and "
        "stability of each.",
    ),
    Derivation(
        "§6 The SVD shows rank",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "the SVD, rank as the number of non-zero singular values, and "
        "$\\sigma_{\\min}$ as the distance to the nearest rank-deficient matrix.",
    ),
]
