"""S04, the redundancy was ours: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

ZERO_SHAPE = Question(
    prompt="A $22 \\times 21$ Jacobian has rank 21. How many singular values does it have, and how "
    "many of them are zero?",
    options={
        "22, and one is zero: the spare row": (
            "An $m \\times n$ matrix has $\\min(m, n)$ singular values. The spare row is real, but "
            "it lives in the left null space, $m - r = 1$, not in the list of $\\sigma$."
        ),
        "21, and none is zero": (
            "$\\min(22, 21) = 21$ values, and rank 21 leaves none at zero. The redundancy "
            "$m - r = 1$ is a column of $U$ beyond the rank, not a singular value."
        ),
        "21, and one is zero: the spare row": (
            "With 21 values and rank 21 every one is above the tolerance. A zero in the list "
            "means $r < \\min(m, n)$, which is not this matrix."
        ),
    },
    answer="21, and none is zero",
    revisit="s04 §2",
)

LEFT_RIGHT = Question(
    prompt="Which null space of the constraint Jacobian $J$ holds the motions the joints allow?",
    options={
        "The right null space: motions dq with J dq = 0": (
            "A motion that changes no row to first order is a vector $v$ with $Jv = 0$. Its "
            "dimension $n - r$ is the mobility."
        ),
        "The left null space: combinations u of rows with u J = 0": (
            "That space is over the rows: a weighted sum of equations that says nothing. Its "
            "dimension $m - r$ is the redundancy, not the mobility."
        ),
        "Neither: a free motion shows as a zero singular value": (
            "Only if the matrix is square or wide enough to list it. The $20 \\times 21$ hinge "
            "matrix has one free motion and no zero singular value."
        ),
    },
    answer="The right null space: motions dq with J dq = 0",
    revisit="s04 §2",
)

GAP = Question(
    prompt="otkd counts singular values above $10^{-10}\\sigma_1$. When is that rank decision trustworthy?",
    options={
        "When the tolerance sits inside a wide gap between kept and discarded values": (
            "Then moving the tolerance by decades changes nothing. The two-leg constraint rows "
            "have about fifteen decades between $\\sigma_{20}$ and $\\sigma_{21}$."
        ),
        "When the tolerance is as small as possible, near machine epsilon": (
            "A tolerance at $\\epsilon$ counts round-off as rank: an exact zero computes as "
            "about $10^{-17}$, and the rank then depends on rounding."
        ),
        "Whenever the smallest singular value is below the tolerance": (
            "That is the decision, not its reliability. With values decaying smoothly through "
            "the tolerance, a slightly different threshold gives a different rank."
        ),
    },
    answer="When the tolerance sits inside a wide gap between kept and discarded values",
    revisit="s04 §2",
)

WEIGHT = Question(
    prompt="The two-leg corner's left null vector weights `uca-front.ty` about 0.70 and "
    "`uca-front.tz` about 0.035. Drop one of them to make the system square. Which leaves the "
    "better-conditioned system?",
    options={
        "Either: the answer is the same, so the conditioning is the same": (
            "The solution is the same in exact arithmetic; the matrices are not. What remains "
            "after a drop still contains the rest of the dependence."
        ),
        "uca-front.tz, the smaller weight, because it matters less": (
            "Small weight means the row hardly takes part in the dependence, so deleting it "
            "leaves the strongly dependent rows behind: $\\sigma_{\\min} \\le |u_i|\\,\\|j_i\\| / "
            "\\sqrt{1 - u_i^2}$ is small."
        ),
        "uca-front.ty, the larger weight": (
            "Deleting row $i$ leaves $u' = u$ without entry $i$, with $u'^{\\mathsf T} J' = "
            "-u_i\\,j_i^{\\mathsf T}$. A large $|u_i|$ keeps that bound loose; a small one forces a "
            "small singular value."
        ),
    },
    answer="uca-front.ty, the larger weight",
    revisit="s04 §3",
)

BUSH = Question(
    prompt="The bushed corner has 18 rigid rows of rank 18 and 21 unknowns. Why does "
    "`System.classify` not call it under-determined?",
    options={
        "The rank test counts the spring rows as constraints": (
            "`classify` ranks only `constrained` rows, which leave the springs out; that rank "
            "is 18. The springs are tested before the rank, not inside it."
        ),
        "It checks for springs first: the energy closes the three free motions": (
            "`if self.springs: return \"equilibrium\"` runs before any rank. The three bush "
            "translations are fixed by minimising the energy, not by equations."
        ),
        "A bush removes three unknowns, so n drops to 18": (
            "The unknowns are the same 21 pose coordinates. A bush changes three rows from "
            "equations into springs; it does not change $q$."
        ),
    },
    answer="It checks for springs first: the energy closes the three free motions",
    revisit="s04 §4",
)

TOGGLE = Question(
    prompt="Drive a square mechanism towards a fold, where the drive angle reaches its limit. "
    "With $\\delta$ the distance to the fold, the smallest singular value of $J$ falls like",
    options={
        "delta squared": (
            "That would need the solution curve to be flatter still. Near a fold $\\delta$ "
            "grows like the square of the distance along the curve, not the fourth power."
        ),
        "delta": (
            "The singular value is linear in the distance $s$ along the solution curve, and "
            "$\\delta \\propto s^2$ at a fold. So it is linear in $s$, not in $\\delta$."
        ),
        "the square root of delta": (
            "$\\delta \\approx c s^2$ at a fold and $\\sigma_{\\min} \\propto s$, so "
            "$\\sigma_{\\min} \\propto \\sqrt\\delta$ and $\\kappa \\propto \\delta^{-1/2}$."
        ),
    },
    answer="the square root of delta",
    revisit="s04 §5",
)

OURS = Question(
    prompt="The two-leg corner and the hinge corner, solved at the same drive, agree to about "
    "$3 \\times 10^{-12}$ in every pose coordinate. What does that say about the spare row?",
    options={
        "It is a real over-constraint, which least squares averages away": (
            "An over-constraint that disagreed would leave a residual floor; this one reaches "
            "round-off, and the poses match the hinge model's."
        ),
        "The two agree only because the drive angle is small": (
            "The redundancy is structural: two pins on one rigid arm restate its length at "
            "every pose. The left null vector is the same at the design pose and at 0.1 rad."
        ),
        "It is in the equations, not in the mechanism: both models describe one motion": (
            "Two ball joints on a rigid arm allow exactly the hinge's rotation. The extra row "
            "restates the arm's rigidity, which the unit quaternion already says."
        ),
    },
    answer="It is in the equations, not in the mechanism: both models describe one motion",
    revisit="s04 §3",
)

DENSE = Question(
    prompt="At the toggle the left singular vector of the smallest $\\sigma$ has weight on every "
    "row, yet Newton reaches round-off there. What follows?",
    options={
        "A dense left null vector does not by itself mean the rows conflict": (
            "Consistency is decided by the residual. At a fold the rows are consistent and "
            "merely dependent to first order; the density reflects coordinates, not conflict."
        ),
        "The rows conflict, so the round-off residual is a coincidence": (
            "A conflict leaves a residual floor that no pose removes. Newton reached "
            "round-off, so a pose satisfies every row."
        ),
        "The spare row is the one with the largest weight": (
            "There is no spare row: at the fold the square system loses a rank only at that "
            "pose. Dropping a row would make it under-determined everywhere else."
        ),
    },
    answer="A dense left null vector does not by itself mean the rows conflict",
    revisit="s04 §5",
)

QUIZ = [ZERO_SHAPE, WEIGHT, BUSH, TOGGLE, OURS, DENSE]
RECALL = [LEFT_RIGHT, ZERO_SHAPE, GAP, TOGGLE]

BREAKS = [
    Breaks(
        2,
        "a rank read from singular values",
        "a clear gap between the last kept and the first discarded singular value, with the "
        "tolerance inside it",
        "near a toggle, or with badly scaled rows, the values decay with no gap and the rank "
        "flips as the tolerance moves; a zero can also be forced by the shape alone",
        "move the tolerance a few decades each way and see the rank stay put; report $m - r$ "
        "and $n - r$, never a count of zeros",
    ),
    Breaks(
        3,
        "naming the spare row from the left null vector",
        "the rows are consistent and the left null space is one-dimensional, so its vector is "
        "unique up to sign",
        "with two spare rows any basis mixes the two dependences, so weights are not row by "
        "row; with an inconsistency the residual stalls and least squares averages rows that "
        "disagree",
        "$u^{\\mathsf T} J$ and the final residual at round-off; drop the largest-weight row and "
        "compare square Newton with least squares",
    ),
    Breaks(
        4,
        "`System.classify`",
        "the rank at the design pose is the rank everywhere the sweep goes",
        "a toggle inside the travel makes the square system singular there, and `classify`, "
        "which looks once at $q_0$, cannot see it",
        "track $\\sigma_{\\min}/\\sigma_1$, or Newton's step count, across the sweep",
    ),
    Breaks(
        5,
        "Newton near a toggle",
        "the Jacobian is nonsingular at the root",
        "at a fold the root is double: convergence goes linear, $\\kappa$ grows like "
        "$\\delta^{-1/2}$, and past the fold Newton stalls at a residual floor and raises",
        "a residual ratio near 1/4 per step in the slow phase, and $\\sigma_{\\min}$ halving for "
        "every factor of four in $\\delta$",
    ),
]

DERIVED = [
    Derivation(
        "§2 Singular values, and the two null spaces",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "the SVD, the subspaces it reveals, rank, and low-rank approximation (lectures 4–5).",
    ),
    Derivation(
        "§3 Naming the spare row",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "`diagnose`, and the two-leg corner's rows and dependent set (`docs/problem-mapping.md` "
        "§6 and §8).",
    ),
    Derivation(
        "§4 Choosing the solve",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "`System.classify` and the solver each class calls (`docs/problem-mapping.md` §4.1).",
    ),
    Derivation(
        "§5 A toggle",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "Newton's method for nonlinear equations, and the nonsingular Jacobian its quadratic "
        "convergence needs (ch. 11).",
    ),
    Derivation(
        "§5 A toggle",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "conditioning and the bound from relative residual to relative error (lecture 12).",
    ),
]
