"""M05, eigenvalues: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

RATE = Question(
    prompt="Power iteration on a symmetric matrix with $|\\lambda_2/\\lambda_1| = 0.9$. Per step, "
    "the error in the vector is multiplied by about",
    options={
        "0.9": (
            "$A^k v_0 = \\lambda_1^k(c_1 u_1 + \\sum_{i>1} c_i (\\lambda_i/\\lambda_1)^k u_i)$: "
            "the slowest wrong component shrinks by $|\\lambda_2/\\lambda_1|$ each step."
        ),
        "0.81": (
            "That is the rate of the Rayleigh-quotient *eigenvalue* estimate, which squares the "
            "vector's rate for a symmetric matrix. The vector itself gains only $0.9$ per step."
        ),
        "0.1": (
            "That reads the gap $1 - 0.9$ as the rate. A small gap means a rate near 1 and a "
            "slow iteration, not a fast one."
        ),
    },
    answer="0.9",
    revisit="m05 §1",
)

RQ_SQUARE = Question(
    prompt="Why does the Rayleigh quotient $x^{\\mathsf T}Ax/x^{\\mathsf T}x$ of a symmetric $A$ "
    "carry about twice as many correct digits as the vector $x$?",
    options={
        "Its gradient is zero at every eigenvector, so a first-order error in x moves it only to second order": (
            "$\\nabla r = 2(Ax - r x)/x^{\\mathsf T}x$ vanishes at an eigenvector. Near a "
            "stationary point a function changes quadratically, so an $O(\\varepsilon)$ vector "
            "gives an $O(\\varepsilon^2)$ eigenvalue."
        ),
        "It averages the entries of Ax, and averaging cancels errors": (
            "Averaging does not square an error. The squaring comes from symmetry: for a "
            "non-symmetric matrix the same quotient is only first-order accurate."
        ),
        "It divides by the norm, which removes the error": (
            "The norm only fixes the scale, which the quotient ignores anyway. The second-order "
            "accuracy needs $A = A^{\\mathsf T}$, not the division."
        ),
    },
    answer="Its gradient is zero at every eigenvector, so a first-order error in x moves it only to second order",
    revisit="m05 §2",
)

SHIFT = Question(
    prompt="Inverse iteration multiplies by $(A - \\sigma I)^{-1}$. Which eigenvalue of $A$ does it find?",
    options={
        "The largest in magnitude": (
            "That is plain power iteration. The inverse turns $\\lambda$ into "
            "$1/(\\lambda - \\sigma)$, which is largest where $\\lambda$ is *nearest* $\\sigma$."
        ),
        "The smallest in magnitude, whatever sigma is": (
            "Only with $\\sigma = 0$. The shift moves the target: it is the eigenvalue nearest "
            "$\\sigma$, wherever $\\sigma$ sits in the spectrum."
        ),
        "The one nearest sigma": (
            "$(A - \\sigma I)^{-1}$ has eigenvalues $1/(\\lambda_i - \\sigma)$, largest for the "
            "$\\lambda_i$ nearest $\\sigma$; power iteration on it converges at "
            "$|\\lambda_{\\text{near}} - \\sigma| / |\\lambda_{\\text{next}} - \\sigma|$."
        ),
    },
    answer="The one nearest sigma",
    revisit="m05 §3",
)

NEAR_SINGULAR = Question(
    prompt="The shift is within $10^{-10}$ of an eigenvalue, so $A - \\sigma I$ has a condition "
    "number near $10^{10}$. One step of inverse iteration gives",
    options={
        "noise, because the solve has lost ten digits": (
            "The solve's error is large, but it lies almost entirely along the eigenvector you "
            "want. Normalising removes it; the direction is accurate."
        ),
        "an eigenvector accurate to about the shift's distance, 1e-10": (
            "The wanted component is amplified by $10^{10}$ and the rest by about 1, so one "
            "step leaves an error near $10^{-10}$, and the next reaches rounding level."
        ),
        "nothing useful until the shift is moved away from the eigenvalue": (
            "Moving the shift away slows the method. Only an *exactly* zero pivot is a problem, "
            "and nudging $\\sigma$ by $\\epsilon\\|A\\|$ cures that."
        ),
    },
    answer="an eigenvector accurate to about the shift's distance, 1e-10",
    revisit="m05 §3",
)

SYMMETRIC = Question(
    prompt="Which of these does $A = A^{\\mathsf T}$ (real) guarantee?",
    options={
        "Real eigenvalues, orthonormal eigenvectors, and eigenvalues that move no more than the size of a perturbation": (
            "The spectral theorem gives the first two; with $\\kappa(V) = 1$ the Bauer–Fike "
            "bound becomes $|\\delta\\lambda| \\le \\|E\\|_2$."
        ),
        "Positive eigenvalues": (
            "That needs positive definiteness as well. $\\begin{bmatrix}0&1\\\\1&0\\end{bmatrix}$ "
            "is symmetric with eigenvalues $\\pm 1$."
        ),
        "Distinct eigenvalues": (
            "The identity is symmetric with one eigenvalue repeated $n$ times. Symmetry gives "
            "an orthonormal eigenbasis even then, which a defective matrix lacks."
        ),
    },
    answer="Real eigenvalues, orthonormal eigenvectors, and eigenvalues that move no more than the size of a perturbation",
    revisit="m05 §4",
)

EIGH = Question(
    prompt="You need every eigenvalue of a dense symmetric $300 \\times 300$ matrix. Why call "
    "`numpy.linalg.eigh` rather than write power iteration with deflation?",
    options={
        "It reduces to tridiagonal form and runs shifted QR: all pairs, backward stable, at a cost that does not depend on the gaps": (
            "About $\\tfrac{4}{3}n^3$ flops for the reduction, then a fast tridiagonal solve. "
            "The answer is exact for some $A + E$ with $\\|E\\| \\approx \\epsilon\\|A\\|$."
        ),
        "It is power iteration, only compiled": (
            "The QR algorithm contains simultaneous power iteration, but its shifts make it "
            "cubically convergent; plain power iteration crawls at close eigenvalues."
        ),
        "It is cheaper per step than a matrix-vector product": (
            "It is $O(n^3)$, far more than one product. It wins because it finishes in a "
            "predictable number of steps and finds all pairs at once."
        ),
    },
    answer="It reduces to tridiagonal form and runs shifted QR: all pairs, backward stable, at a cost that does not depend on the gaps",
    revisit="m05 §5",
)

TRIANGLE = Question(
    prompt="You pass a non-symmetric matrix to `numpy.linalg.eigh`. What happens?",
    options={
        "It raises an error": (
            "It does not check. It reads one triangle and assumes the other mirrors it."
        ),
        "It returns the eigenvalues of the matrix built from its lower triangle, with no warning": (
            "`eigh` reads only the lower triangle by default, so the answer belongs to a "
            "different, symmetric matrix. Check `np.allclose(A, A.T)` first."
        ),
        "It returns the real parts of the true eigenvalues": (
            "Its answer has nothing to do with the true eigenvalues: it solves the symmetric "
            "matrix its triangle describes."
        ),
    },
    answer="It returns the eigenvalues of the matrix built from its lower triangle, with no warning",
    revisit="m05 §5",
)

MODES = Question(
    prompt="For $Kx = \\omega^2 M x$ with $K$ symmetric and $M$ symmetric positive definite, two "
    "mode shapes $x_1$, $x_2$ with different frequencies satisfy",
    options={
        "x1 and x2 are orthogonal": (
            "Only when $M$ is a multiple of the identity. In general they are orthogonal in "
            "the mass inner product, and their plain dot product is not zero."
        ),
        "x1 and x2 are orthogonal in the mass inner product, x1 M x2 = 0": (
            "$x_2^{\\mathsf T}Kx_1 = \\omega_1^2 x_2^{\\mathsf T}Mx_1$ and, by symmetry, "
            "$= \\omega_2^2 x_2^{\\mathsf T}Mx_1$; with $\\omega_1 \\ne \\omega_2$ that forces "
            "$x_2^{\\mathsf T}Mx_1 = 0$."
        ),
        "x1 and x2 are parallel, scaled by the frequency ratio": (
            "Different eigenvalues of a symmetric pencil never share a direction; parallel "
            "vectors would have the same Rayleigh quotient."
        ),
    },
    answer="x1 and x2 are orthogonal in the mass inner product, x1 M x2 = 0",
    revisit="m05 §6",
)

QUIZ = [RQ_SQUARE, SHIFT, NEAR_SINGULAR, SYMMETRIC, EIGH, MODES]
RECALL = [RATE, SHIFT, RQ_SQUARE, TRIANGLE, MODES]

BREAKS = [
    Breaks(
        1,
        "power iteration",
        "a strictly dominant eigenvalue, $|\\lambda_1| > |\\lambda_2|$, and a start vector "
        "with $c_1 \\ne 0$",
        "with $|\\lambda_1| = |\\lambda_2|$ (a pair $\\pm\\lambda$, or a complex pair) the "
        "iterate never settles; with a ratio near 1 it crawls, about $2.3/(1 - r)$ steps per "
        "digit",
        "measure the observed rate from successive differences of the estimate; if it sits "
        "near 1 or does not settle, switch to a shift",
    ),
    Breaks(
        2,
        "the Rayleigh quotient",
        "a symmetric matrix, so the quotient is stationary at every eigenvector",
        "for a non-symmetric matrix the error is first order: no doubled digits, and the "
        "eigenvalue converges only as fast as the vector",
        "compare the eigenvalue's observed rate with the vector's: it should be the square",
    ),
    Breaks(
        3,
        "inverse iteration",
        "a shift strictly nearer the wanted eigenvalue than any other, and a factorisation "
        "with no exactly zero pivot",
        "a shift midway between two eigenvalues gives a rate of 1 and no convergence; a shift "
        "exactly on an eigenvalue gives a zero pivot and infinities",
        "watch the residual $\\|Av - \\rho v\\|$ fall; on a zero pivot, move $\\sigma$ by "
        "about $\\epsilon\\|A\\|$",
    ),
    Breaks(
        5,
        "`eigh`",
        "the matrix really is symmetric; `eigh` reads only one triangle",
        "a non-symmetric input returns the eigenvalues of a different matrix, silently",
        "`np.allclose(A, A.T)` before the call, and the residual $\\|AV - V\\Lambda\\|$ after it",
    ),
    Breaks(
        6,
        "the generalised problem $Kx = \\omega^2 Mx$",
        "$K$ symmetric and $M$ symmetric positive definite, so a Cholesky factor of $M$ exists",
        "a massless degree of freedom makes $M$ singular: the Cholesky step fails and the "
        "problem has infinite eigenvalues (a constraint, in the book's words)",
        "`scipy.linalg.eigh(K, M)` raises `LinAlgError` when $M$ is not positive definite; "
        "after it, $X^{\\mathsf T}MX$ should be the identity",
    ),
]

TB = "Trefethen and Bau (1997), Numerical Linear Algebra"
TB_URL = "https://doi.org/10.1137/1.9780898719574"

DERIVED = [
    Derivation(
        "§1 Power iteration",
        TB,
        TB_URL,
        "power iteration and its convergence at $|\\lambda_2/\\lambda_1|$ (Lecture 27).",
    ),
    Derivation(
        "§2 The Rayleigh quotient",
        TB,
        TB_URL,
        "the Rayleigh quotient as a stationary point, and its quadratic accuracy (Lecture 27).",
    ),
    Derivation(
        "§3 Inverse iteration and shifts",
        TB,
        TB_URL,
        "inverse iteration, why an ill-conditioned solve does no harm, and the cubic "
        "convergence of Rayleigh quotient iteration (Lecture 27).",
    ),
    Derivation(
        "§4 What symmetry guarantees",
        TB,
        TB_URL,
        "eigenvalue decompositions, and unitary diagonalisation of a hermitian matrix (Lecture 24).",
    ),
    Derivation(
        "§5 What you actually call",
        TB,
        TB_URL,
        "reduction to tridiagonal form (Lecture 26) and the QR algorithm without and with "
        "shifts (Lectures 28–29).",
    ),
    Derivation(
        "§6 Natural frequencies and mode shapes",
        TB,
        TB_URL,
        "the Cholesky factorisation (Lecture 23) that turns $Kx = \\omega^2Mx$ into a standard "
        "symmetric problem.",
    ),
    Derivation(
        "§6 Natural frequencies and mode shapes",
        "SciPy user guide",
        "https://docs.scipy.org/doc/scipy/tutorial/index.html",
        "the `scipy.linalg` tutorial, including the generalised eigenvalue problem that "
        "`eigh(K, M)` solves.",
    ),
]
