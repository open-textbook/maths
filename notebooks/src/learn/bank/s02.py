"""S02, one rigid triangle: the front-view four-bar, its two assemblies, and the 3D corner."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

MEET = Question(
    prompt="Two circles have radii $R_B$ and $L$ and centres a distance $d$ apart. They meet in two "
    "points exactly when",
    options={
        "d is less than R_B + L": (
            "That is only the outer limit. If one circle sits inside the other, $d < |R_B - L|$, "
            "they miss as well."
        ),
        "always: the two equations are quadratics, so they have two roots": (
            "Two quadratics in two unknowns can have no real common root. Real roots need "
            "$d$ inside a window, and the window is the mechanism's range of travel."
        ),
        "the absolute difference of R_B and L is less than d, and d is less than R_B + L": (
            "Then the chord construction's $\\text{across}^2 = R_B^2 - \\text{along}^2$ is positive. "
            "At either end the two assemblies merge (a toggle); beyond, there is no assembly."
        ),
    },
    answer="the absolute difference of R_B and L is less than d, and d is less than R_B + L",
    revisit="s02 §2",
)

BASIN = Question(
    prompt="Newton on the two-circle system $|D - B|^2 = R_B^2$, $|D - C|^2 = L^2$. Which root it "
    "reaches is decided by",
    options={
        "which side of the line BC the start lies on": (
            "$f_1 - f_2$ is linear, so the first step lands on the chord line, and the coordinate "
            "across $BC$ keeps its sign every step after. The basins are two half-planes."
        ),
        "nothing predictable: the basin boundary is fractal, as for z cubed minus 1": (
            "That is Newton in general (M02 §3). This system is special: a linear combination "
            "of its rows is exactly linear, and that removes the fractal."
        ),
        "the size of the first residual: small starts converge to the design root": (
            "Both roots have zero residual, and a start can have a small residual near either. "
            "The residual measures distance to *a* root, not to the one you want."
        ),
    },
    answer="which side of the line BC the start lies on",
    revisit="s02 §3",
)

JUMP = Question(
    prompt="A camber sweep has a 20° step between two frames, and every frame's residual is "
    "about 1e-15. The most likely cause is",
    options={
        "round-off: the residual is at the floor, so the step is numerical noise": (
            "Round-off moves answers by about $10^{-15}$, not by 20°. A residual at the floor "
            "says the frame is *a* solution, not which one."
        ),
        "the solve landed on the other assembly at that frame": (
            "Both assemblies satisfy the rows to round-off. Seed each frame from the previous "
            "one and flag a frame that moves far from its seed (otkd: 0.25 rad or 0.05 m)."
        ),
        "a real feature of the mechanism, such as a toggle": (
            "At a toggle the two assemblies meet and the curve is continuous, with a steep "
            "slope. A jump between two finite values is a change of branch."
        ),
    },
    answer="the solve landed on the other assembly at that frame",
    revisit="s02 §4",
)

CENTRE = Question(
    prompt="In the front view, the upright's instant centre is",
    options={
        "where the line through the lower arm's pivot and ball joint meets the same line for "
        "the upper arm": (
            "Each ball joint moves perpendicular to its arm, so the point with zero velocity "
            "lies on both arm lines (Kennedy). Here it is 2.36 m inboard of the hub."
        ),
        "the midpoint of the two ball joints": (
            "That point moves: both ball joints have velocity. The instant centre is where the "
            "upright is momentarily *still*, which is off the upright altogether."
        ),
        "where the line through the two ball joints meets the ground": (
            "That line is the kingpin axis in the front view; its ground point gives the "
            "scrub radius, not the centre of rotation."
        ),
    },
    answer="where the line through the lower arm's pivot and ball joint meets the same line for "
    "the upper arm",
    revisit="s02 §5",
)

GAIN = Question(
    prompt="Camber gain in the front view is $1/\\ell$ radians per metre of wheel travel, with "
    "$\\ell$ the horizontal distance from the wheel centre to the instant centre. If a "
    "redesign moves the instant centre closer to the wheel, the gain",
    options={
        "falls, because a closer centre means less leverage": (
            "Leverage runs the other way: the upright turns about the centre, so a shorter "
            "radius turns it through a larger angle for the same rise."
        ),
        "is unchanged: gain depends on the arm lengths, not the centre": (
            "Arm lengths and angles fix where the centre is; the centre is the summary. "
            "Change it and the gain changes."
        ),
        "rises, because the upright turns through a larger angle per millimetre": (
            "Rise $= \\omega\\,\\ell$, so $\\omega$ per unit rise is $1/\\ell$. Halve $\\ell$ "
            "and the gain doubles; parallel equal arms put the centre at infinity and the gain at 0."
        ),
    },
    answer="rises, because the upright turns through a larger angle per millimetre",
    revisit="s02 §5",
)

DAMPED = Question(
    prompt="otkd's Newton halves its step until $\\|r\\|_\\infty$ falls. Started far from the root "
    "(a drive of 1.0 rad from the design pose) it",
    options={
        "takes several short damped steps that barely reduce the residual, then full steps "
        "that double the digits": (
            "Far away the full step overshoots, so it is cut, to as little as 1/32; near the "
            "root the full step is accepted and the convergence is quadratic again."
        ),
        "converges linearly all the way, because damping slows every step": (
            "Damping only acts when the full step fails to reduce the residual. Close to the "
            "root it never does, so the last steps are undamped and quadratic."
        ),
        "is guaranteed to stay on the design assembly": (
            "A falling residual can lead to *any* root. From the design pose to 1.5 rad it "
            "converges to a different assembly; only continuation keeps the branch."
        ),
    },
    answer="takes several short damped steps that barely reduce the residual, then full steps "
    "that double the digits",
    revisit="s02 §6",
)

COUNT = Question(
    prompt="The front view has three moving bodies and four planar pin joints, each removing two "
    "freedoms. How many degrees of freedom does it have?",
    options={
        "1": (
            "$3 \\times 3 - 4 \\times 2 = 1$: fix the lower arm's angle and the rest follows, "
            "up to the choice of assembly."
        ),
        "0": (
            "Zero is a structure that cannot move, and this one has wheel travel. Each pin "
            "removes two freedoms, not three: nine minus eight."
        ),
        "3": (
            "Three bodies give nine freedoms before the joints; each pin takes two of them. "
            "Forgetting the joints leaves one freedom per body."
        ),
    },
    answer="1",
    revisit="s02 §1",
)

TOGGLE = Question(
    prompt="At the droop limit the two circles touch and the two assemblies merge. Newton there "
    "converges",
    options={
        "quadratically, as anywhere else": (
            "Quadratic convergence needs a nonsingular Jacobian at the root. At a tangency the "
            "two rows are parallel and $J$ is singular."
        ),
        "linearly, with the error roughly halving each step": (
            "Two roots merged make a double root: as in M02 §4, Newton's ratio tends to "
            "$(m-1)/m = 1/2$."
        ),
        "not at all: Newton cannot reach a root where J is singular": (
            "It still reaches it, only slowly. The singular Jacobian costs the quadratic rate, "
            "not the convergence."
        ),
    },
    answer="linearly, with the error roughly halving each step",
    revisit="s02 §3",
)

QUIZ = [MEET, BASIN, JUMP, CENTRE, GAIN, DAMPED]
RECALL = [BASIN, JUMP, CENTRE, COUNT, TOGGLE]

BREAKS = [
    Breaks(
        2,
        "the closed form",
        "the two circles meet: $|R_B - L| \\le d \\le R_B + L$",
        "outside the window $\\text{across}^2 < 0$ and there is no assembly; near its edge "
        "$\\text{across}$ is a square root of a small number, so a tiny change in $d$ moves "
        "the answer a lot",
        "compute the margin $R_B + L - d$ at every frame and stop, naming the frame, when it "
        "goes negative",
    ),
    Breaks(
        3,
        "Newton on the two circles",
        "the start is off the line $BC$ and the two roots are distinct",
        "on $BC$ the Jacobian is singular; at the toggle the roots merge and the convergence "
        "becomes linear with ratio 1/2",
        "watch $\\det J = 4\\,(D - B) \\times (D - C)$; a ratio $e_{k+1}/e_k$ settling near 0.5 "
        "means a double root",
    ),
    Breaks(
        4,
        "continuation",
        "each frame moves the root less than its distance from the line $BC$, the "
        "$\\text{across}$ of the chord construction",
        "near a toggle $\\text{across} \\to 0$, so even a small step can cross into the other "
        "basin; a fixed seed crosses whenever $BC$ sweeps past it",
        "flag any frame whose answer moved far from its seed (otkd: 0.25 rad or 0.05 m)",
    ),
    Breaks(
        5,
        "camber gain from the instant centre",
        "the motion is planar: each arm turns about an axis perpendicular to the view",
        "otkd's arm axes tilt by a few degrees, so its front-view centre is a construction "
        "and differs from the planar one (by 20 mm here); with parallel arms the centre is at "
        "infinity and the formula reads 0",
        "compare $1/\\ell$ with a central difference of the camber curve; they agree to the "
        "difference's own error in the planar model",
    ),
    Breaks(
        6,
        "damped Newton from a far start",
        "a root of the *same* assembly lies downhill of the start in $\\|r\\|_\\infty$",
        "beyond an assembly limit there is no root and it stops after 60 steps; far from the "
        "design it can converge to another assembly with a residual of 1e-15",
        "solve by continuation from the design pose, and compare each answer with its seed",
    ),
]

DERIVED = [
    Derivation(
        "§1 The front view as a four-bar",
        "McCarthy and Soh (2011), Geometric Design of Linkages",
        "https://link.springer.com/book/10.1007/978-1-4419-7892-9",
        "mobility counts, planar four-bar linkages and their assembly configurations.",
    ),
    Derivation(
        "§2 Two circles, two assemblies",
        "McCarthy and Soh (2011), Geometric Design of Linkages",
        "https://link.springer.com/book/10.1007/978-1-4419-7892-9",
        "the four-bar's input-output equation, its two branches and the toggle positions.",
    ),
    Derivation(
        "§3 Newton on the two circles",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "Newton's method for nonlinear equations and its local quadratic convergence.",
    ),
    Derivation(
        "§5 Camber gain and the instant centre",
        "Milliken and Milliken (1995), Race Car Vehicle Dynamics",
        "https://www.sae.org/publications/books/content/r-146",
        "front-view suspension geometry: instant centre, roll centre and camber change.",
    ),
    Derivation(
        "§6 Damped Newton on the 3D corner",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "line-search globalisation of Newton's method on a merit function, and why it "
        "can still reach an unwanted root.",
    ),
    Derivation(
        "§6 Damped Newton on the 3D corner",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "the rows, the quaternion unknowns and the solver the corner is posed for "
        "(docs/problem-mapping.md).",
    ),
]
