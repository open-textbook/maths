"""S01, the corner as a model: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

COUNT_VS_RANK = Question(
    prompt="The two-leg corner has 21 unknowns and 21 constraint rows (18 hard, 3 norm), so Grübler's "
    "count gives mobility 0. What is its mobility?",
    options={
        "0, because the rows match the unknowns": (
            "That is the count, and it assumes every row is independent. Two ball joints on one arm "
            "write six rows of which only five are independent, so the count is one short."
        ),
        "2, because the upper arm can also spin about the line through its two legs": (
            "That spin is the arm's swing about its pivots, the very motion the hinge model allowed. "
            "It is the mechanism's one freedom, not an extra one."
        ),
        "1, because one row depends on the others": (
            "The rank of the 21 constraint rows is 20, so mobility $= n - \\text{rank} = 1$ and one "
            "row is redundant. The count only bounds the mobility from below."
        ),
    },
    answer="1, because one row depends on the others",
    revisit="s01 §5",
)

NORM_ROW = Question(
    prompt="Why does otkd add the row $q_w^2 + q_x^2 + q_y^2 + q_z^2 - 1 = 0$ for every moving body?",
    options={
        "Four numbers describe three rotations, and the row removes the spare one": (
            "$R(q)$ is $|q|^2$ times a rotation, so without the row the body may grow or shrink. "
            "Drop one norm row from the corner and the rank falls by one: mobility 2."
        ),
        "It is needed only once a body has turned far from the design pose": (
            "It is needed at the design pose too: dropping it there already lowers the rank. "
            "The quaternion has no singular pose, but it always has one spare number."
        ),
        "It keeps the Jacobian square, so Newton can be used": (
            "Squareness is a consequence, not the purpose. The row pins the quaternion's length; "
            "a redundant model has more rows than unknowns whatever the norm rows do."
        ),
    },
    answer="Four numbers describe three rotations, and the row removes the spare one",
    revisit="s01 §4",
)

FREE_NOT_ROW = Question(
    prompt="A spherical joint locks $t_x, t_y, t_z$ and frees $r_x, r_y, r_z$. How many rows does it write?",
    options={
        "Six: one per component, with the free ones set to zero": (
            "A free component writes nothing: setting a free rotation to zero would lock it. "
            "Only locked components become rows."
        ),
        "Three, plus three new unknowns for the joint's angles": (
            "Joints add no unknowns in otkd. The unknowns are the bodies' poses; the joint's "
            "angles are whatever those poses imply."
        ),
        "Three: one for each locked translation": (
            "Each locked component is one row $d_i = 0$ in the site frame. The free rotations "
            "are coordinates the mechanism may use, not equations."
        ),
    },
    answer="Three: one for each locked translation",
    revisit="s01 §3",
)

SOLVER_FROM_RANK = Question(
    prompt="otkd has no `solver:` key. What decides whether a kinematic study is solved by Newton "
    "or by least squares?",
    options={
        "The joint kinds: any pair of sphericals on one body means least squares": (
            "No solver knows a kind by name. Two sphericals on one body happen to be redundant; "
            "the rank says so, the kind names do not."
        ),
        "The rank of the Jacobian at the design pose, against n and the row count": (
            "Rows $=$ rank $= n$ is square: Newton. Rows $>$ rank $= n$ is redundant: least "
            "squares and a diagnosis. Rank $< n$ is refused."
        ),
        "The study chooses, and Newton is the default": (
            "A study can only remove rows. A model asking for least squares that is not "
            "redundant should not be trusted; a redundant one asking for Newton cannot be."
        ),
    },
    answer="The rank of the Jacobian at the design pose, against n and the row count",
    revisit="s01 §5",
)

GEOMETRY_ONLY = Question(
    prompt="You move the lower ball joint 5 mm outboard. Which file changes, and what does otkd "
    "derive again?",
    options={
        "geometry.yaml only, and nothing: the rows take the numbers as arguments": (
            "Coordinates are symbols in the compiled rows, so a new geometry is a new argument "
            "vector. The derivation is keyed on topology and kinds, which did not change."
        ),
        "topology.yaml, because a joint moved, and then every row": (
            "The topology says which bodies are joined by which kinds; it holds no coordinates. "
            "Moving a joint is a geometry edit."
        ),
        "geometry.yaml, and every row, because the rows contain the coordinates": (
            "They contain symbols for the coordinates, not their values. One topology compiles "
            "once and then solves any number of geometries."
        ),
    },
    answer="geometry.yaml only, and nothing: the rows take the numbers as arguments",
    revisit="s01 §2",
)

ACTUATOR = Question(
    prompt="Why may an actuator not drive a rotation of a spherical joint?",
    options={
        "Only translations can be prescribed": (
            "Rotations can be driven: the corner's actuator drives the lower arm's hinge "
            "rotation. The restriction is about how many rotations are free."
        ),
        "Its three rotations are all free, so there is no single angle to prescribe": (
            "A rotational driver reads the angle about one site axis. With three free rotations "
            "that is not a coordinate of the joint, so otkd requires exactly one."
        ),
        "A spherical joint writes no rows, so there is nothing to drive": (
            "It writes three rows, its locked translations. An actuator acts on a free "
            "component, never on a row."
        ),
    },
    answer="Its three rotations are all free, so there is no single angle to prescribe",
    revisit="s01 §3",
)

CAMBER_SIGN = Question(
    prompt="The axle's outboard unit vector has $n_z = -0.0157$. With otkd's convention "
    "$\\text{camber} = \\arcsin(-n_z)$, the camber is",
    options={
        "about +0.9 degrees: the top of the wheel leans out": (
            "$\\arcsin(0.0157) = 0.90°$. The outboard end of the axle dips, so the wheel plane "
            "tips its top outboard: positive camber."
        ),
        "about -0.9 degrees: the top of the wheel leans in": (
            "The sign is the trap. A dipping outboard axle end tips the top of the wheel out, "
            "which this chapter calls positive."
        ),
        "about 89 degrees, the angle between the axle and the vertical": (
            "Camber is the wheel plane's tilt from vertical, which equals the axle's tilt from "
            "horizontal, a small angle near zero."
        ),
    },
    answer="about +0.9 degrees: the top of the wheel leans out",
    revisit="s01 §1",
)

SPRING_COUNT = Question(
    prompt="The tie rod's `length` changes from `locked` to `spring`. What happens to the row "
    "count and the mobility?",
    options={
        "Neither changes: one coordinate is freed and one balance condition closes it": (
            "A spring component is free but resisted: force balance replaces $g = 0$. The model "
            "is the same size as its rigid twin, and only the solve changes."
        ),
        "Mobility rises by one, so a second actuator is needed": (
            "The spring's coordinate is closed by equilibrium under the study's load, so it is "
            "not a free motion the study must drive."
        ),
        "One row is lost, so the model becomes under-determined": (
            "The row stays, as a spring row in the potential $\\tfrac12 g^2/c$. In kinematics "
            "check counts it towards the rank."
        ),
    },
    answer="Neither changes: one coordinate is freed and one balance condition closes it",
    revisit="s01 §4",
)

QUIZ = [COUNT_VS_RANK, NORM_ROW, FREE_NOT_ROW, SOLVER_FROM_RANK, GEOMETRY_ONLY, ACTUATOR]
RECALL = [FREE_NOT_ROW, NORM_ROW, CAMBER_SIGN, SPRING_COUNT, COUNT_VS_RANK]

BREAKS = [
    Breaks(
        3,
        "the component model of a joint",
        "every component is exactly locked, free or linearly compliant, in the site's fixed frame",
        "a joint with play, an end stop, or a coupling such as a screw ($d_z$ tied to $\\theta_z$) "
        "is not a mode map; forced into one it gives a row set that still passes `check` but "
        "describes a different part",
        "go through the six components of each joint and ask what the real part allows along "
        "each; a coupling needs a new family, not a new kind",
    ),
    Breaks(
        4,
        "the quaternion pose",
        "every moving body has its norm row, and its design frame is the world frame so the "
        "seed $q = (1, 0, 0, 0)$ is exact",
        "without the norm row the quaternion's length is a free direction and $R(q)$ stops "
        "being a rotation; a design authored with per-body frames would seed far from the root",
        "`check` lists one `<body>.unit` row per moving body, and every row's design residual "
        "is zero to $10^{-9}$",
    ),
    Breaks(
        5,
        "counting by rank",
        "the design pose is a generic configuration, so the rank there is the rank nearby",
        "at a toggle or a singular pose the Jacobian loses rank: the count shows a freedom the "
        "mechanism does not have, or a smallest singular value near the tolerance makes the "
        "rank depend on $10^{-10}$",
        "read the ratio of the smallest to the largest singular value of the constraint rows; "
        "far above $10^{-10}$ the count is safe",
    ),
]

DERIVED = [
    Derivation(
        "§1 The question, the parts, and the two angles",
        "SAE J670, Vehicle Dynamics Terminology",
        "https://www.sae.org/standards/content/j670_202208/",
        "the standard definitions of camber and toe; check its sign wording against the book's own.",
    ),
    Derivation(
        "§1 The question, the parts, and the two angles",
        "Milliken and Milliken (1995), Race Car Vehicle Dynamics",
        "https://www.sae.org/publications/books/content/r-146",
        "why camber matters: how the tyre turns the angle into grip.",
    ),
    Derivation(
        "§2 Three files and a library",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "the file split and the compile cache (docs/config-layer.md §1, docs/entry-points.md §4).",
    ),
    Derivation(
        "§3 Bodies, sites, and a joint as six components",
        "McCarthy and Soh (2011), Geometric Design of Linkages",
        "https://link.springer.com/book/10.1007/978-1-4419-7892-9",
        "joints as constraints on relative motion, and spatial linkages built from them.",
    ),
    Derivation(
        "§4 Unknowns and rows",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "the quaternion unknowns, the norm row and every row shape (docs/problem-mapping.md §2–§3).",
    ),
    Derivation(
        "§5 Counting: Grübler against the rank",
        "McCarthy and Soh (2011), Geometric Design of Linkages",
        "https://link.springer.com/book/10.1007/978-1-4419-7892-9",
        "mobility of a linkage, and why a count of constraints can disagree with it.",
    ),
    Derivation(
        "§5 Counting: Grübler against the rank",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "rank from the singular value decomposition, and why a tolerance is needed to read it.",
    ),
]
