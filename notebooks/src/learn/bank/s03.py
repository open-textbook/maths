"""S03, two legs and one contradiction: least squares on a redundant corner. Questions and recall."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

MINIMISES = Question(
    prompt="otkd's `least_squares` hands SciPy the residual $r(q)$ of the two-leg corner. What does "
    "it minimise, and when does it stop?",
    options={
        "The largest row of r; it stops when every row is below the tolerance": (
            "That is a minimax fit, a different compromise with no projection property. Least "
            "squares sums squares, and its stopping test is on the gradient."
        ),
        "The length of r; it stops when r reaches zero": (
            "A floor above zero is a legitimate least-squares answer: the gradient vanishes there. "
            "SciPy stops on its gradient, step and cost tolerances; otkd then refuses any floor above "
            "$10^{-8}$."
        ),
        "Half the squared length of r; it stops when the gradient J^T r vanishes": (
            "$S(q) = \\tfrac12\\|r\\|^2$ has gradient $J^{\\mathsf T} r$. A minimum is where no "
            "move reduces $S$, which is not the same as $r = 0$."
        ),
    },
    answer="Half the squared length of r; it stops when the gradient J^T r vanishes",
    revisit="s03 §2",
)

GAUSS_NEWTON_RATE = Question(
    prompt="Gauss–Newton drops the term $\\sum_i r_i \\nabla^2 r_i$ from the Hessian of "
    "$\\tfrac12\\|r\\|^2$. On which problems does that cost it its fast convergence?",
    options={
        "Problems with more rows than unknowns": (
            "The row count is not the issue: the consistent 22-row corner converges as fast as "
            "Newton on the square one."
        ),
        "Problems whose residual at the answer is large": (
            "The dropped term is weighted by the residual. At a zero residual it vanishes and "
            "Gauss–Newton is as fast as Newton; with a large floor it converges only linearly."
        ),
        "Problems with an ill-conditioned Jacobian": (
            "Conditioning limits the accuracy of each step (and is squared by the normal "
            "equations), but the rate is set by the size of the neglected residual term."
        ),
    },
    answer="Problems whose residual at the answer is large",
    revisit="s03 §2",
)

SHARED_POINT = Question(
    prompt="You move `ucar` 2 mm in the two-leg corner's `geometry.yaml`. What happens to the "
    "least-squares residual floor?",
    options={
        "It rises by about 2 mm, in the rear leg's rows": (
            "That would need the frame's pivot and the arm's pivot to differ. In otkd one number "
            "places both, so the arm is redrawn to meet the pivot."
        ),
        "It stays at round-off: both bodies' copies of the point move together": (
            "Every joint row uses one site origin for both bodies, so the design pose satisfies "
            "every row exactly, whatever the numbers. The model is a different mechanism, not an "
            "inconsistent one."
        ),
        "It rises a little, by a second-order amount": (
            "Second-order floors appear when the arm and the frame disagree off the axis. Moving "
            "a shared point creates no disagreement at all: the residual at the design pose is zero."
        ),
    },
    answer="It stays at round-off: both bodies' copies of the point move together",
    revisit="s03 §3",
)

FLOOR_DIRECTION = Question(
    prompt="The frame's rear pivot is 1 mm out, the arm's is not. Which direction of error raises "
    "the floor in proportion to the error?",
    options={
        "Any direction: every millimetre of misfit shows in the residual": (
            "Only the component that changes the pivot-to-pivot distance contradicts the rigid arm. "
            "Across the axis the arm swings to meet the pivot, and the pose moves instead."
        ),
        "Along the line between the two pivots, the arm's axis": (
            "The left null vector's weights are the axis direction: the floor is $|u^{\\mathsf T} e|$, "
            "about 0.70 per unit error along the axis and nearly zero across it."
        ),
        "Across the arm's axis, because that bends the arm": (
            "A rigid arm held at two points can rotate about them. An error across the axis is "
            "absorbed by that rotation to first order; the floor grows only like the error squared."
        ),
    },
    answer="Along the line between the two pivots, the arm's axis",
    revisit="s03 §3",
)

WEIGHTS = Question(
    prompt="A consistent redundant model is solved with different row weights. What changes?",
    options={
        "The solution, because the weights move the compromise": (
            "With a consistent model there is no compromise: the exact solution makes every row "
            "zero, and zero times any weight is zero."
        ),
        "Nothing that matters: the same pose, perhaps a different iteration path": (
            "The zero-residual point is the minimum for every positive weighting. Weights change "
            "the conditioning and the path, not where the iteration ends."
        ),
        "Only the residual floor, which scales with the weights": (
            "The floor is round-off in every weighting, because the rows can all be met."
        ),
    },
    answer="Nothing that matters: the same pose, perhaps a different iteration path",
    revisit="s03 §4",
)

UNITS = Question(
    prompt="The two-leg corner's residual mixes metres (joint rows), radians (the driver) and pure "
    "numbers (quaternion norms). Rewrite the joint rows in millimetres. With a 1 mm contradiction, "
    "where does the misfit go?",
    options={
        "Into the upper arm's quaternion norm: the arm changes size instead of the legs": (
            "Millimetre rows are a thousand times dearer, and $R(q)$ scales with $|q|^2$, so the "
            "cheapest compromise denormalises the quaternion: about a 0.5 % change of size, and a camber "
            "shift forty times larger than in metres."
        ),
        "Nowhere new: units only rescale the residual": (
            "They rescale rows *relative to each other*, which is a change of weights. With a "
            "contradiction, weights decide the answer."
        ),
        "Into the driver row, so the arm angle shifts": (
            "The driver row is not in the dependent set (its weight in the left null vector is "
            "zero), so it cannot take a share of this misfit."
        ),
    },
    answer="Into the upper arm's quaternion norm: the arm changes size instead of the legs",
    revisit="s03 §4",
)

WHICH_LEG = Question(
    prompt="With one redundancy, a contradicted least-squares residual has a pattern over the rows. "
    "Does it say which leg's pivot is wrong?",
    options={
        "Yes: the largest residual sits in the faulty row": (
            "To first order the residual is $u u^{\\mathsf T} e$: always the left null vector's "
            "pattern, scaled. The front and the rear leg give the same pattern with opposite sign."
        ),
        "No: it names the dependent set, not the faulty member": (
            "The residual is the projection of the error onto the left null space, which is one "
            "fixed direction. Any row in the dependent set could carry the error."
        ),
        "Yes, if you weight the rows by their units first": (
            "Weights move the compromise between the rows; they cannot recover information the "
            "projection threw away."
        ),
    },
    answer="No: it names the dependent set, not the faulty member",
    revisit="s03 §5",
)

RIGHT_OR_SMALL = Question(
    prompt="When is a contradicted least-squares pose the physically right one?",
    options={
        "When the residual floor is small compared with the tolerances": (
            "Small says the arithmetic did its best with these rows. The pose still depends on "
            "the weights, so a small floor with arbitrary weights is an arbitrary answer."
        ),
        "Never: a contradicted model has no right answer": (
            "A real corner with a mislocated bracket does settle somewhere: where its compliant "
            "joints share the strain. That place is a weighted least-squares answer."
        ),
        "When each weight is the square root of that row's stiffness and the rigid rows are hard": (
            "Then $\\tfrac12\\|W r\\|^2$ is the elastic energy, and its minimum is the equilibrium. "
            "Unit weights, or a soft quaternion norm, are not physics."
        ),
    },
    answer="When each weight is the square root of that row's stiffness and the rigid rows are hard",
    revisit="s03 §5",
)

FINITE_JACOBIAN = Question(
    prompt="otkd's `least_squares` passes no Jacobian to SciPy. What does that cost on the "
    "21-unknown corner?",
    options={
        "Nothing: SciPy derives the Jacobian symbolically": (
            "SciPy never differentiates symbolically. With no `jac` it uses forward differences: "
            "one residual call per unknown for every Jacobian."
        ),
        "About 21 extra residual calls per Jacobian, and a Jacobian good to about 8 digits": (
            "Forward differences cost $n$ calls and have error near $\\sqrt{\\epsilon}$. Here the "
            "solve made 116 residual calls for 5 counted evaluations, and still reached round-off."
        ),
        "It cannot converge below the finite-difference error": (
            "An approximate Jacobian slows the iteration but does not move the answer: the "
            "residual is still evaluated exactly, and it reaches round-off."
        ),
    },
    answer="About 21 extra residual calls per Jacobian, and a Jacobian good to about 8 digits",
    revisit="s03 §2",
)

QUIZ = [MINIMISES, GAUSS_NEWTON_RATE, SHARED_POINT, FLOOR_DIRECTION, WEIGHTS, UNITS, WHICH_LEG, RIGHT_OR_SMALL]
RECALL = [MINIMISES, FLOOR_DIRECTION, WEIGHTS, WHICH_LEG, FINITE_JACOBIAN]

BREAKS = [
    Breaks(
        2,
        "Gauss–Newton and the trust region",
        "the residual at the answer is small, so the neglected $\\sum r_i \\nabla^2 r_i$ is too",
        "with a large floor the step is wrong in the curvature and convergence is linear, or the "
        "trust region shrinks step after step; a rank-deficient $J$ makes the step itself undefined",
        "watch $\\|J^{\\mathsf T} r\\|$ and $\\|r\\|$ separately: the first must fall to round-off, "
        "the second tells you whether the rows agree",
    ),
    Breaks(
        3,
        "reading the residual floor",
        "the floor is measured against round-off for the size of the rows",
        "an error across the dependent direction raises the floor only quadratically, so a "
        "millimetre of misplacement can hide below a tolerance of $10^{-5}$ while the pose moves",
        "compare the floor with $|u^{\\mathsf T} e|$ for the errors you can imagine, and look at "
        "the pose, not just the residual",
    ),
    Breaks(
        4,
        "a weighted residual",
        "the weights say how much a unit of misfit in each row costs, in one common currency",
        "rows in different units are weighted by accident; a weak row (here the quaternion norm) "
        "absorbs the contradiction and the model stops being the mechanism",
        "solve with two different, defensible weightings: a consistent model gives the same pose, "
        "a contradicted one does not",
    ),
    Breaks(
        5,
        "dropping a dependent row",
        "the model is consistent, so every member of the dependent set says the same thing",
        "with a contradiction each drop gives a different pose, and a row with a small weight in "
        "the left null vector gives an ill-conditioned square system that moves the pose far",
        "drop each member of the dependent set in turn; agreement to round-off is consistency",
    ),
]

DERIVED = [
    Derivation(
        "§2 What least squares minimises, and how otkd does it",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "trust-region methods (ch. 4), and Gauss–Newton, Levenberg–Marquardt and the "
        "large-residual case (ch. 10).",
    ),
    Derivation(
        "§3 A consistent redundancy against a contradiction",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "least squares as an orthogonal projection, and the SVD's four fundamental subspaces.",
    ),
    Derivation(
        "§4 Weights and units",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "scaling of variables and of the trust region (ch. 4), and the least-squares problem "
        "with its weights (ch. 10).",
    ),
]
