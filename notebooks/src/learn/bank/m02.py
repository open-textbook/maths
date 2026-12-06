"""M02, root finding: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

BISECT_STEPS = Question(
    prompt="Bisection starts from a bracket of width 1. About how many halvings shrink it to $10^{-6}$?",
    options={
        "6, one per decimal digit": (
            "Each halving gains one binary digit, $\\log_{10} 2 \\approx 0.3$ decimal digits, so a "
            "decimal digit costs about 3.3 halvings, not one."
        ),
        "20": (
            "The width after $k$ halvings is $2^{-k}$, and $2^{20} \\approx 1.05 \\times 10^6$: "
            "$k = \\lceil \\log_2 10^6 \\rceil = 20$."
        ),
        "about a million": (
            "That would be true if each step removed a fixed width. Each step removes half of what "
            "is left, so the count grows with the logarithm of the accuracy."
        ),
    },
    answer="20",
    revisit="m02 §1",
)

NEWTON_RATE = Question(
    prompt="Near a simple root, Newton's error is $10^{-3}$. After one more step it is about",
    options={
        "a constant times 1e-6": (
            "$e_{k+1} \\approx \\frac{f''}{2f'} e_k^2$: the error is squared, so the number of "
            "correct digits roughly doubles each step."
        ),
        "a constant times 1e-4": (
            "That is linear convergence, one fixed factor per step. Newton's factor is itself "
            "proportional to $e_k$, which is what makes it quadratic."
        ),
        "5e-4, half the error": (
            "Halving is bisection's bound, or Newton at a double root. At a simple root the "
            "error is squared."
        ),
    },
    answer="a constant times 1e-6",
    revisit="m02 §2",
)

DOUBLE_ROOT = Question(
    prompt=(
        "Newton's errors read 0.04, 0.02, 0.01, 0.005 on a function whose derivative you have "
        "checked against a central difference. The likeliest cause is"
    ),
    options={
        "the start is outside the basin of the root": (
            "A bad start lands on another root, cycles or diverges. A steady factor per step is "
            "convergence, only linear."
        ),
        "round-off has taken over": (
            "Round-off makes the error stagnate or jump near $\\epsilon$ times the scale of $x$; "
            "it does not halve a 0.04 error step after step."
        ),
        "the root is a double root": (
            "At a root of multiplicity $m$, $e_{k+1} \\approx \\frac{m-1}{m} e_k$; a ratio of "
            "$\\tfrac12$ means $m = 2$. With $m$ known, the step $m f/f'$ restores order 2."
        ),
    },
    answer="the root is a double root",
    revisit="m02 §4",
)

SECANT_ORDER = Question(
    prompt="Why is the secant method's order about 1.618 rather than Newton's 2?",
    options={
        "Its slope loses half its digits to cancellation": (
            "The difference quotient does cancel, but that touches only the last few digits near "
            "the floor. The order comes from the error recursion, not from rounding."
        ),
        "Its new error is proportional to the product of the last two errors": (
            "$e_{k+1} \\approx C e_k e_{k-1}$. Trying $e_{k+1} \\sim e_k^p$ gives "
            "$p = 1 + 1/p$, so $p = (1 + \\sqrt5)/2$."
        ),
        "It uses one function evaluation per step instead of two": (
            "That is its cost, which is why it can beat Newton per unit of work. The order "
            "per step is a separate fact."
        ),
    },
    answer="Its new error is proportional to the product of the last two errors",
    revisit="m02 §5",
)

RESCALED = Question(
    prompt=(
        "A Newton solver stops when $|f(x)| < 10^{-8}$. You change units so that $f$ is "
        "multiplied by $10^{-10}$. What happens?"
    ),
    options={
        "Nothing changes: the roots are the same": (
            "The roots are the same, but the test is not: $|f| \\approx |f'| |e|$ scales with $f$, "
            "so the same iterate now passes it."
        ),
        "It needs more steps to pass the tighter test": (
            "Wrong direction. A smaller $f$ passes a fixed tolerance more easily: §6's run "
            "from 3 on $x^2 - 2$ now stops at once, 1.6 from the root."
        ),
        "It can stop at once, far from the root": (
            "$|f|$ is now below $10^{-8}$ almost everywhere. A residual test means something "
            "only in units where the tolerance does; pair it with a relative step test."
        ),
    },
    answer="It can stop at once, far from the root",
    revisit="m02 §6",
)

BACKTRACK = Question(
    prompt="A backtracking line search halves the Newton step until $|f|$ falls. Near a simple root it",
    options={
        "halves every step, so convergence becomes linear": (
            "That is a fixed damping factor $\\alpha$, which gives $e_{k+1} \\approx (1-\\alpha) "
            "e_k$. Backtracking tries $\\alpha = 1$ first."
        ),
        "accepts the full step, so convergence stays quadratic": (
            "Near the root the full step already reduces $|f|$, so $\\alpha = 1$ is accepted and "
            "the quadratic rate survives. The search acts only far from the root."
        ),
        "rejects the step because the residual stops falling": (
            "Near a simple root the full Newton step cuts $|f|$ roughly to its square, so the "
            "decrease test passes easily."
        ),
    },
    answer="accepts the full step, so convergence stays quadratic",
    revisit="m02 §6",
)

BASIN = Question(
    prompt=(
        "Newton on $f(x) = x^3 - x$ from $x_0 = 0.5$ lands on the root at $-1$ in one step, "
        "though 0 and 1 are closer. Why?"
    ),
    options={
        "The tangent at 0.5 is shallow, so its crossing lies far away": (
            "$f(0.5) = -0.375$ and $f'(0.5) = -0.25$, so the step is $-1.5$. A small slope "
            "turns a modest residual into a long jump."
        ),
        "Newton goes to the root with the largest basin": (
            "Basins are not ranked. Which root you reach depends on where the tangents send "
            "you, and near $\\pm 1/\\sqrt3$ the basins interleave."
        ),
        "Rounding pushes the iterate across 0": (
            "In exact arithmetic the step from 0.5 lands exactly on $-1$. The jump is geometry, "
            "not rounding."
        ),
    },
    answer="The tangent at 0.5 is shallow, so its crossing lies far away",
    revisit="m02 §3",
)

QUIZ = [BISECT_STEPS, NEWTON_RATE, BASIN, DOUBLE_ROOT, SECANT_ORDER, BACKTRACK, RESCALED]
RECALL = [BISECT_STEPS, NEWTON_RATE, DOUBLE_ROOT, SECANT_ORDER, RESCALED]

BREAKS = [
    Breaks(
        1,
        "bisection",
        "$f$ is continuous on $[a, b]$ and $f(a)$, $f(b)$ have opposite signs",
        "a root of even multiplicity has no sign change, so no bracket exists; at a pole "
        "($1/x$ on $[-1, 1]$) the bracket shrinks onto the pole and reports it as a root",
        "evaluate $|f|$ at the returned point: at a pole it grows as the bracket shrinks",
    ),
    Breaks(
        2,
        "Newton's quadratic rate",
        "the root is simple and $f'$ is the true derivative at each iterate",
        "a derivative with relative error $\\delta$ still converges to the root, but linearly, "
        "with ratio $\\delta / (1 + \\delta)$",
        "the observed order from successive errors or steps should read 2; check $f'$ against "
        "a central difference (M01 §3) before blaming the start",
    ),
    Breaks(
        3,
        "Newton from a distant start",
        "$x_0$ lies in the basin of the root you want; the convergence theorem is local",
        "the iterate lands on another root, cycles ($x^3 - 2x + 2$ from 0) or diverges "
        "($\\arctan x$ from beyond about 1.39)",
        "$|f|$ should fall at every step; if it does not, damp the step (§6) or bracket "
        "the root first (§1)",
    ),
    Breaks(
        4,
        "Newton at a multiple root",
        "$f'(x^*) \\ne 0$",
        "the order drops to 1 with ratio $(m - 1)/m$, and a double root in a form that "
        "cancels can be located only to about $\\sqrt{\\epsilon}$",
        "a steady ratio $\\rho$ of successive errors or steps gives $m \\approx 1/(1 - \\rho)$; "
        "use the step $m f / f'$ with that $m$",
    ),
    Breaks(
        5,
        "the secant method",
        "the two latest points are near a simple root and $f(x_k) \\ne f(x_{k-1})$",
        "with no bracket it leaves a good region as Newton does, and equal residuals give a "
        "horizontal secant and a division by zero",
        "keep a sign-change bracket and bisect whenever the secant step leaves it, which is "
        "what Brent's method does",
    ),
    Breaks(
        6,
        "damping and the line search",
        "the Newton step is a descent direction for $|f|$, which holds whenever $f \\ne 0$ and "
        "$f'$ is right and non-zero",
        "at a local minimum of $|f|$ that is not a root, $\\alpha$ shrinks to its floor and the "
        "run stalls with $|f| > 0$",
        "watch $\\alpha$: a collapse to its floor means a residual minimum, not a root; "
        "restart elsewhere or continue from a solved case",
    ),
]

DERIVED = [
    Derivation(
        "§2 Newton's method",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "Newton's method for nonlinear equations and its local quadratic convergence, with "
        "the assumptions on the Jacobian it needs.",
    ),
    Derivation(
        "§5 The secant method",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "the secant idea in several variables: quasi-Newton (Broyden) updates and their "
        "superlinear convergence.",
    ),
    Derivation(
        "§6 Damping, line search and stopping",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "line-search globalisation of Newton's method with a merit function, and why the full "
        "step is accepted near the solution.",
    ),
    Derivation(
        "§4 Multiple roots",
        "Higham (2002), Accuracy and Stability of Numerical Algorithms",
        "https://doi.org/10.1137/1.9780898718027",
        "the rounding error of evaluating a polynomial by Horner's rule, which bounds how "
        "small a computed residual can be near a root.",
    ),
]
