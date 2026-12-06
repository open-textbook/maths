"""M08, choosing the class: one suspension corner, five ways. Questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

RANK_PICKS = Question(
    prompt="A corner model has 22 rows and 21 unknowns, and all 22 rows together have rank 21. "
    "Which solve fits, and why?",
    options={
        "Newton on any 21 of the rows: the extra one is spare": (
            "Only a row in the dependent set is spare. Dropping an independent row leaves rank "
            "$n - 1$: you removed a constraint, not a redundancy, and the solve is under-determined."
        ),
        "Least squares, then an SVD to name the redundant row": (
            "Rows minus rank is 1, so one row is redundant. Least squares solves the consistent "
            "over-determined system; the SVD's left null space says which rows depend on each other."
        ),
        "No solve: more equations than unknowns has no solution": (
            "That holds for an inconsistent system. A redundant but consistent model has an exact "
            "solution that satisfies every row to round-off."
        ),
    },
    answer="Least squares, then an SVD to name the redundant row",
    revisit="m08 §2",
)

LEFT_NULL = Question(
    prompt="The two-leg corner's Jacobian is $22 \\times 21$ with rank 21. Where does its redundancy show?",
    options={
        "As a zero among its singular values": (
            "A $22 \\times 21$ matrix has $\\min(22, 21) = 21$ singular values, and rank 21 means "
            "none is zero. The redundancy is not in that list."
        ),
        "As a large condition number": (
            "Its condition number is about 47. Redundancy and ill-conditioning are different "
            "things: a well-conditioned matrix can have a spare row."
        ),
        "In the left null space: a combination of rows that sums to zero": (
            "A vector $u$ with $u^{\\mathsf T} J = 0$ is a dependence among rows. Its support names "
            "the rows that say the same thing."
        ),
    },
    answer="In the left null space: a combination of rows that sums to zero",
    revisit="m08 §2",
)

INDEFINITE = Question(
    prompt="The compliant corner's KKT matrix has blocks $H$ and $B^{\\mathsf T}$ over $B$ and $0$, "
    "with 21 unknowns and 20 constraint rows. Why not use Cholesky or conjugate gradients on it?",
    options={
        "It is not symmetric": (
            "It is symmetric: the off-diagonal blocks are $B$ and $B^{\\mathsf T}$. Symmetry is not "
            "the obstacle."
        ),
        "It is symmetric but indefinite, with one negative eigenvalue per constraint row": (
            "With $B$ of full row rank and $H$ positive on the null space of $B$, the inertia is "
            "21 positive and 20 negative. Cholesky and CG need positive definiteness."
        ),
        "It is singular whenever a constraint is active": (
            "It is nonsingular when $B$ has full row rank and $H$ is positive on the null space of "
            "$B$. A redundant constraint, not an active one, makes it singular."
        ),
    },
    answer="It is symmetric but indefinite, with one negative eigenvalue per constraint row",
    revisit="m08 §3",
)

PENALTY = Question(
    prompt="You replace a rigid joint with a spring of stiffness $k$ to avoid the saddle point. As $k$ grows,",
    options={
        "the answer becomes exact once k is large enough": (
            "The constraint error is about $1/k$ times a force: it shrinks but never reaches zero. "
            "A penalty enforces the rule to within the stiffness you picked."
        ),
        "the conditioning improves, because a stiffer spring is closer to rigid": (
            "The other way round. The stiffness enters the matrix as $k B^{\\mathsf T} B$, so its "
            "condition number grows roughly like $k$."
        ),
        "the constraint error falls like 1/k and the condition number grows like k": (
            "That is the trade: accuracy in the rule costs conditioning in the solve. The KKT form "
            "is exact at a fixed condition number, and pays with indefiniteness instead."
        ),
    },
    answer="the constraint error falls like 1/k and the condition number grows like k",
    revisit="m08 §3",
)

STIFF = Question(
    prompt="A quarter car with a tyre spring has a body bounce near 1.4 Hz and a wheel hop near "
    "18 Hz. You want the bounce. What limits an explicit step size?",
    options={
        "The wheel hop, even though you do not need it": (
            "An explicit method must keep $h\\omega$ inside its stability region for every mode. "
            "The fast mode sets $h$; that is what stiffness means."
        ),
        "The body bounce, because it carries most of the energy": (
            "Accuracy for the bounce would allow a far larger step. Stability is decided by the "
            "fastest mode, whatever its energy."
        ),
        "Neither: a fourth-order method is stable at any step": (
            "Order is about accuracy as $h \\to 0$. RK4's stability region on the imaginary axis "
            "ends at $|h\\omega| = 2\\sqrt 2$."
        ),
    },
    answer="The wheel hop, even though you do not need it",
    revisit="m08 §4",
)

OSCILLATES = Question(
    prompt="Newton's residual alternates between two values and never falls. The most likely cause?",
    options={
        "The tolerance is set too tight": (
            "A tolerance decides when to stop, not where the iterate goes. A residual that "
            "alternates is a step that is wrong in size."
        ),
        "A Jacobian wrong by a constant factor, so each step overshoots": (
            "With $J/2$ in place of $J$ every step is twice the Newton step and lands as far past "
            "the root as it started. Check the Jacobian by finite differences."
        ),
        "The model has a redundant row": (
            "A consistent redundant model still converges under least squares. Redundancy shows "
            "in the rank, not as an oscillating residual."
        ),
    },
    answer="A Jacobian wrong by a constant factor, so each step overshoots",
    revisit="m08 §5",
)

SMALL_RESIDUAL = Question(
    prompt="A linear solve reports a relative residual of $10^{-13}$, and $\\kappa(A) = 10^6$. "
    "What can you say about the relative error?",
    options={
        "Nothing: the residual and the error are unrelated": (
            "They are related through $A^{-1}$: the relative error is at most $\\kappa$ times the "
            "relative residual. The bound needs no exact answer."
        ),
        "At most about 1e-13, the size of the residual": (
            "That reads the residual as the error. The residual measures the equation; the error "
            "is the residual passed through $A^{-1}$."
        ),
        "At most about 1e-7": (
            "$\\kappa \\cdot \\|r\\| / \\|b\\| = 10^6 \\times 10^{-13} = 10^{-7}$. A small residual "
            "is evidence only after the conditioning has been multiplied in."
        ),
    },
    answer="At most about 1e-7",
    revisit="m08 §6",
)

SECOND_METHOD = Question(
    prompt="Which second answer is real evidence that the rigid corner's Newton sweep is right?",
    options={
        "The closed-form two-circle solution, compared frame by frame": (
            "An independent derivation shares none of Newton's code or rows. otkd's agreement "
            "between the two is $2 \\times 10^{-13}$ degrees of camber."
        ),
        "The same Newton code run from a different start": (
            "It shares every mistake in the rows and the Jacobian, and from a far start it may "
            "return the other assembly, which is not a check either."
        ),
        "The same run with the tolerance halved": (
            "That checks the stopping rule only. A wrong row is solved to the new tolerance just "
            "as happily."
        ),
    },
    answer="The closed-form two-circle solution, compared frame by frame",
    revisit="m08 §6",
)

QUIZ = [RANK_PICKS, LEFT_NULL, INDEFINITE, PENALTY, STIFF, OSCILLATES, SMALL_RESIDUAL, SECOND_METHOD]
RECALL = [RANK_PICKS, INDEFINITE, STIFF, OSCILLATES, SMALL_RESIDUAL]

BREAKS = [
    Breaks(
        1,
        "Newton on the square corner",
        "the Jacobian is nonsingular near the root, and the start lies in the basin of the "
        "assembly you want",
        "at a toggle the Jacobian is singular and convergence drops to linear or stops; from the "
        "other basin Newton returns the other assembly, with a residual just as small",
        "the rank and condition of $J$ at the answer, and the pose against the previous frame "
        "(otkd flags a jump of 0.25 rad or 0.05 m as a branch change)",
    ),
    Breaks(
        2,
        "least squares with an SVD diagnosis",
        "the redundant rows agree with each other, and the rank tolerance sits in a clear gap "
        "between the singular values",
        "with an inconsistency, least squares returns a compromise that satisfies no row and "
        "stalls at a residual floor; a tolerance inside a cluster of small singular values "
        "names the wrong rank",
        "the final residual should reach round-off (the cost is not proof); drop one named row "
        "and compare the square Newton answer",
    ),
    Breaks(
        3,
        "the KKT saddle point, and the penalty that replaces it",
        "$B$ has full row rank and $H$ is positive on the null space of $B$",
        "a redundant constraint makes the KKT matrix singular and the multipliers non-unique; a "
        "penalty leaves a constraint error near $1/k$ and a condition number near $k$; with no "
        "load the compliance is invisible and the stiffness ladder passes vacuously",
        "count the inertia ($n$ positive, $m$ negative), and sweep the stiffness: the difference "
        "from the rigid model should fall tenfold per decade",
    ),
    Breaks(
        4,
        "explicit time stepping",
        "$h\\,\\omega_{\\max}$ lies inside the method's stability region for every mode",
        "a fast mode you do not care about grows without bound, and the run blows up at a step "
        "that is far finer than accuracy needs",
        "compute $\\omega_{\\max}$ from the eigenvalues before choosing $h$; with no damping, watch "
        "the energy",
    ),
    Breaks(
        5,
        "reading a symptom",
        "one fault at a time, so the residual history has one signature",
        "two faults together (a stale Jacobian near a toggle, say) give a mixed signature that "
        "looks like neither",
        "change one thing at a time: the Jacobian against finite differences first, then the "
        "rank at the answer, then the consistency of the rows",
    ),
    Breaks(
        6,
        "a small residual as evidence",
        "the problem is well conditioned and the equations are the ones you meant",
        "the conditioning multiplies the residual into the error, and a converged answer to the "
        "wrong model looks exactly like a right one",
        "$\\kappa$ times the relative residual, an independent second method, a limit case that "
        "returns a trusted model, and a conserved quantity",
    ),
]

DERIVED = [
    Derivation(
        "§1 A square system: Newton",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "Newton's method for nonlinear equations, its quadratic convergence and line-search "
        "globalisation (ch. 11).",
    ),
    Derivation(
        "§1 A square system: Newton",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "the rows, the rank test that chooses the solver, and each example's row table "
        "(`docs/problem-mapping.md` §4 and §8).",
    ),
    Derivation(
        "§2 A spare row: least squares and the SVD",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "the SVD and the subspaces it reveals (lectures 4–5) and least-squares problems (lecture 11).",
    ),
    Derivation(
        "§3 A compliant joint: the KKT saddle point",
        "Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems",
        "https://doi.org/10.1017/S0962492904000212",
        "when a saddle-point matrix is nonsingular, its inertia, and the penalty, Schur-complement "
        "and Krylov solvers.",
    ),
    Derivation(
        "§3 A compliant joint: the KKT saddle point",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "the KKT conditions (ch. 12) and why the quadratic penalty's Hessian grows "
        "ill-conditioned (ch. 17).",
    ),
    Derivation(
        "§4 A moving corner: stiffness and modes",
        "Hairer and Wanner (1996), Solving Ordinary Differential Equations II",
        "https://doi.org/10.1007/978-3-642-05221-7",
        "stiffness and the stability regions of explicit and implicit methods, and constrained "
        "mechanical systems as differential-algebraic equations.",
    ),
    Derivation(
        "§4 A moving corner: stiffness and modes",
        "Hairer, Lubich and Wanner (2006), Geometric Numerical Integration",
        "https://doi.org/10.1007/3-540-30666-8",
        "why some integrators keep the energy over long runs and general-purpose ones drift.",
    ),
    Derivation(
        "§6 Is the answer right?",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "conditioning and the bound from relative residual to relative error (lecture 12).",
    ),
    Derivation(
        "§6 Is the answer right?",
        "LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations",
        "https://doi.org/10.1137/1.9780898717839",
        "measuring errors and observed orders from refined runs (appendix A).",
    ),
]
