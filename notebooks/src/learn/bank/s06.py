"""S06, bushes are not rigid: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

MULTIPLIER = Question(
    prompt="In otkd's rigid corner under the study's loads, the row `tie-rod.length` (measured in "
    "metres) has multiplier $\\lambda = 18.9$. What is that number?",
    options={
        "The tie rod's force in newtons: 18.9 N of compression in otkd's sign": (
            "A row in metres has a multiplier in newtons. otkd writes stationarity as "
            "$\\nabla\\Pi - \\Phi_q^{\\mathsf T}\\lambda = 0$, so a row's tension is $-\\lambda$: "
            "positive $\\lambda$ is compression, and a spring in that row converges to $g/c = -\\lambda$."
        ),
        "The tie rod's extension, in millimetres": (
            "A rigid row has no extension: $g = 0$ is what the row imposes. The multiplier is the "
            "force needed to impose it, so its unit is newtons per metre of row times metres."
        ),
        "A bookkeeping number with no physical meaning": (
            "That is true of the quaternion-norm rows, whose $\\lambda$ holds $|q| = 1$. A row that "
            "measures a length has a multiplier that is the force along that length."
        ),
    },
    answer="The tie rod's force in newtons: 18.9 N of compression in otkd's sign",
    revisit="s06 §3",
)

FORCE_FIRST = Question(
    prompt="Stiffening the bush by decades, the pose error is still first order at "
    "$c = 10^{-16}$, but the bush-force error turns up below $c \\approx 10^{-11}$. Why?",
    options={
        "The pose has stopped converging, and the force shows it first": (
            "The pose error is still first order at $10^{-16}$. Nothing is wrong with the pose; "
            "the force is computed from it in a way that amplifies its last bit."
        ),
        "The force is g/c: a deflection known only to about epsilon times a length, divided by c": (
            "Model error $Cc$ falls; rounding $D/c$ with $D \\approx \\epsilon\\ell$ rises. Their sum "
            "is M01's V, with its bottom near $\\sqrt{D/C}$."
        ),
        "The rigid reference multiplier is inaccurate": (
            "It comes from one linear solve at the rigid pose and does not change along the ladder. "
            "The growth is in the compliant run's $g/c$, and it scales like $1/c$."
        ),
    },
    answer="The force is g/c: a deflection known only to about epsilon times a length, divided by c",
    revisit="s06 §4",
)

REFUSAL = Question(
    prompt="otkd refuses the bushed corner at $c = 10^{-11}$ m/N with \"equilibrium did not "
    "converge\". What does the refusal mean?",
    options={
        "The KKT matrix is singular there": (
            "Its condition number is large and growing like $1/c$, but it is nonsingular. A "
            "continuation solve of the same residual returns a pose there."
        ),
        "Its force-balance tolerance is below what rounding of g/c allows at that compliance": (
            "Converged means stationarity below $10^{-9}$ of the load, about 5 micronewtons here. "
            "The rounding in $g/c$ is about $\\epsilon\\ell/c$, which reaches that size near "
            "$c = 10^{-11}$."
        ),
        "No equilibrium exists for so stiff a bush": (
            "The stiffer the bush, the closer the equilibrium is to the rigid one, which exists. "
            "The refusal is about the arithmetic, not the mechanics."
        ),
    },
    answer="Its force-balance tolerance is below what rounding of g/c allows at that compliance",
    revisit="s06 §4",
)

FIRST_ORDER = Question(
    prompt="A component of compliance $c$ carries force $f$ in the rigid solve. To first order in "
    "$c$, its deflection in the compliant model is",
    options={
        "c times f, while the deflection leaves the geometry and load path unchanged": (
            "Expanding about $c = 0$, $g = c\\,f + O(c^2)$ with $f = -\\lambda$ from the rigid "
            "solve. It fails when the deflection moves the geometry enough to change $f$."
        ),
        "zero, because the rigid model has no deflection": (
            "The rigid model has none; the compliant one has $c\\,f$. The rigid multiplier is what "
            "predicts it."
        ),
        "f divided by c": (
            "That has the units of force per compliance, a stiffness times a force. Deflection is "
            "compliance times force: metres per newton times newtons."
        ),
    },
    answer="c times f, while the deflection leaves the geometry and load path unchanged",
    revisit="s06 §5",
)

AXIAL = Question(
    prompt="The upper ball joint's bush has its axis fore-and-aft ($y$). Make its axial rate five "
    "times softer than the radial. The camber shift at rest",
    options={
        "rises about five times": (
            "Five times would follow if the camber saw the axial rate. It sees the lateral ($x$) "
            "deflection, which the radial rate sets."
        ),
        "barely changes": (
            "The camber shift comes from the bush's $x$ deflection, a radial direction here. The "
            "$y$ component carries about 100 N and its deflection hardly tilts the wheel."
        ),
        "falls, because the softer axis takes load off the radial one": (
            "The load path barely moves: the $y$ row carries little either way, so the $x$ "
            "deflection and the camber are almost unchanged."
        ),
    },
    answer="barely changes",
    revisit="s06 §5",
)

NO_LOAD = Question(
    prompt="A compliant model is solved with no load at a ladder of stiffnesses, and every rung "
    "matches the rigid answer exactly. What does that show?",
    options={
        "That the compliant model reduces to the rigid one, as it should": (
            "With no load the spring force is zero and so is every deflection, at any stiffness. "
            "The test passes vacuously; it would pass for a wrong spring too."
        ),
        "Nothing: with no load every deflection is zero at any stiffness": (
            "Stationarity gives $g = 0$ when $F = 0$, so the ladder is flat. A limit test needs a "
            "load, and a deflection you can see."
        ),
        "That the bush is stiff enough to ignore": (
            "Stiffness was never tested: no force passed through the bush. Under load the same "
            "bush may move the camber by a tenth of a degree."
        ),
    },
    answer="Nothing: with no load every deflection is zero at any stiffness",
    revisit="s06 §2",
)

QUANTITY = Question(
    prompt="A tenth of a degree, asked of the camber at rest, needs a bush stiffer than about "
    "1.8 MN/m. Asked of the camber change over the travel, the softest bush in the export "
    "(0.2 MN/m) already meets it. Which stiffness must the model use?",
    options={
        "The stiffer one, to be safe": (
            "That throws away a model that answers the question asked, and the safety is "
            "illusory: a guessed stiffness is a new error, not a removed one."
        ),
        "The one attached to the quantity the question is about": (
            "The bush shifts the curve more than it tilts it, so the two quantities need very "
            "different stiffnesses. The tolerance belongs to one of them."
        ),
        "The geometric mean of the two": (
            "Averaging two thresholds answers neither question. Each threshold is right for its "
            "own quantity."
        ),
    },
    answer="The one attached to the quantity the question is about",
    revisit="s06 §2",
)

COMPLIANCE_STORED = Question(
    prompt="otkd stores compliance $c$ rather than stiffness $k = 1/c$. What does that buy?",
    options={
        "c = 0 is the rigid row exactly, but for small c > 0 the residual still divides by c": (
            "The spring term $g/c$ is in the stationarity rows, so the Newton matrix carries "
            "$a a^{\\mathsf T}/c$ and its condition number grows like $1/c$."
        ),
        "A Newton matrix that stays bounded as c goes to zero": (
            "That would need the spring force as an unknown, with the row $g - c f = 0$. otkd's "
            "residual forms $g/c$ instead, and its conditioning grows like $1/c$."
        ),
        "Nothing: the two are the same number": (
            "They are reciprocal, and that matters at the end point: $c = 0$ is representable and "
            "is the rigid row exactly, while $k = \\infty$ is not."
        ),
    },
    answer="c = 0 is the rigid row exactly, but for small c > 0 the residual still divides by c",
    revisit="s06 §4",
)

QUIZ = [MULTIPLIER, FORCE_FIRST, REFUSAL, FIRST_ORDER, AXIAL, QUANTITY]
RECALL = [MULTIPLIER, FIRST_ORDER, NO_LOAD, COMPLIANCE_STORED]

BREAKS = [
    Breaks(
        1,
        "the KKT solve",
        "$B = \\Phi_q$ has full row rank at the answer, and $H$ is positive on the null space of "
        "$B$, so the KKT point is an isolated constrained minimum",
        "a redundant rigid row makes $\\lambda$ non-unique (least squares returns one member of a "
        "family); a stationary point on another branch zeroes the residual just as well",
        "the rank of $B$ at the answer, the inertia $(n, m, 0)$ of the KKT matrix, and the pose "
        "against the rigid one",
    ),
    Breaks(
        2,
        "the tolerance comparison",
        "the effect left out is measured on the quantity the question is about, under the load "
        "the question is about",
        "attached to a nearby quantity it gives a threshold many times off; with no load the "
        "effect is zero at any stiffness",
        "write the quantity and the load next to the tolerance, and print the bush deflection "
        "to see it is not zero",
    ),
    Breaks(
        3,
        "reading a multiplier as a reaction",
        "the row is a displacement in metres or an angle in radians, and the rows are independent",
        "a row in other units rescales $\\lambda$ (a $\\sin(\\theta/2)$ row carries a moment of "
        "about $\\lambda/2$; a quaternion-norm row's $\\lambda$ is no force); a redundant row "
        "shares its load in any proportion",
        "a force balance on one body: the load plus the reactions read from $\\lambda$ sum to zero",
    ),
    Breaks(
        4,
        "the stiffness ladder",
        "the deviation is $C c$ and rounding is negligible on every rung",
        "below $c \\approx \\sqrt{D/C}$ the force is rounding, $g/c$ with $g$ known to $D$; the "
        "pose keeps converging, so a pose-only test never sees it",
        "fit the order over three or more rungs, watch the force as well as the pose, and stop "
        "at the bottom of the V",
    ),
    Breaks(
        5,
        "the first-order estimate $\\delta = c\\,f$",
        "the deflections are small enough that the geometry, and so the load path, does not change",
        "a soft bush moves the joint enough to change the forces it carries; otkd's design rejects "
        "solving rigidly and setting $\\delta = c\\lambda$ for this reason",
        "compare the linear estimate with one full equilibrium solve at the softest case you "
        "care about",
    ),
]

DERIVED = [
    Derivation(
        "§1 One word changes: a bush as a potential",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "the KKT conditions, the Lagrangian and second-order conditions (ch. 12), and "
        "least-squares solvers (ch. 10).",
    ),
    Derivation(
        "§1 One word changes: a bush as a potential",
        "Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems",
        "https://doi.org/10.1017/S0962492904000212",
        "the inertia of a saddle-point matrix, when it is nonsingular, and saddle-point systems "
        "with a nonzero (2,2) block, the regularised form of §4.",
    ),
    Derivation(
        "§1 One word changes: a bush as a potential",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "the potential, the KKT residual and its convergence test (`docs/problem-mapping.md` §5); "
        "spring modes and why compliance is stored (`docs/config-layer.md` §3).",
    ),
    Derivation(
        "§3 What the multipliers mean",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "Lagrange multipliers as the sensitivity of the optimum to each constraint (ch. 12).",
    ),
    Derivation(
        "§4 The stiffness ladder, and where it stops",
        "Higham (2002), Accuracy and Stability of Numerical Algorithms",
        "https://doi.org/10.1137/1.9780898718027",
        "rounding error, conditioning, and why a backward-stable answer can still carry a large "
        "forward error (ch. 1–2).",
    ),
]
