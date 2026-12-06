"""S07, mass and dampers: the quarter car as a constrained mechanical system."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

INDEX = Question(
    prompt="The quarter car is $M\\ddot q = f - \\Phi_q^{\\mathsf T}\\lambda$ with $\\Phi(q) = 0$. "
    "Why can an ODE solver not take it as it stands?",
    options={
        "The mass matrix is singular": (
            "$M$ is positive on every motion the linkage allows, and the saddle-point solve uses "
            "it there. What is missing is an equation that fixes $\\lambda$, not an inverse of $M$."
        ),
        "No equation fixes the multiplier until the constraint is differentiated twice": (
            "$\\Phi(q) = 0$ contains no $\\lambda$ and no $\\ddot q$. Differentiate it twice to "
            "$\\Phi_q\\ddot q = \\gamma$ and, with the dynamics, the saddle-point system fixes "
            "$\\ddot q$ and $\\lambda$ together: index 3 reduced to index 1."
        ),
        "The equations are too stiff for an explicit method": (
            "Stiffness is a spread of time scales. The rigid tyre removed the stiff mode; the "
            "obstacle here is structural, algebraic rows with no derivative in them."
        ),
    },
    answer="No equation fixes the multiplier until the constraint is differentiated twice",
    revisit="s07 §2",
)

DRIFT = Question(
    prompt="Integrated with RK4 after index reduction and never projected, the quarter car's "
    "constraint residual grows over the run. Why does it grow at all?",
    options={
        "Round-off in evaluating the constraints accumulates": (
            "Round-off is about $10^{-16}$ a step. The residual falls about sixteenfold when the "
            "step halves, which is the integration error of an order-4 method, not round-off."
        ),
        "The saddle-point solve returns inaccurate accelerations": (
            "Each solve is accurate to round-off. The trouble is what the solve enforces: the "
            "second derivative of $\\Phi$, not $\\Phi$ itself."
        ),
        "Only the constraint's second derivative is enforced, so its errors stay": (
            "$\\Phi_q\\ddot q = \\gamma$ says $\\ddot\\Phi = 0$. Any error the integrator leaves in "
            "$\\Phi$ or $\\dot\\Phi$ satisfies that too, so it stays and accumulates: drift."
        ),
    },
    answer="Only the constraint's second derivative is enforced, so its errors stay",
    revisit="s07 §2",
)

ENERGY_ORDER = Question(
    prompt="Halving the RK4 step divides the quarter car's energy drift by about 16, but on M08's "
    "linear two-mass sketch it divides it by about 32. Why the difference?",
    options={
        "The projection after each step costs one order": (
            "The run without projection shows the same order, about 4. The projection moves the "
            "state by the size of the local error and leaves the order alone."
        ),
        "Nonlinearity turns phase error into energy error": (
            "On a linear oscillator RK4's energy error is amplitude loss only, "
            "$(h\\omega)^6/72$ a step, so order 5. A nonlinear linkage turns phase error into "
            "energy error, and the energy carries the method's own order."
        ),
        "The energy formula is only fourth-order accurate": (
            "Energy is evaluated exactly at a given state. The error is in the state the "
            "integrator hands it."
        ),
    },
    answer="Nonlinearity turns phase error into energy error",
    revisit="s07 §3",
)

PROJECTION = Question(
    prompt="otkd projects onto $\\Phi(q) = 0$ and $\\Phi_q\\dot q = 0$ after every RK4 step. "
    "What does that buy?",
    options={
        "Exact conservation of energy": (
            "The projected run still drifts in energy, at order 4 in the step. Projection restores "
            "the constraint, not the energy."
        ),
        "The constraint held to round-off, without lowering the method's order": (
            "The correction is the size of the local error, so the order stays 4, and the "
            "linkage stays a linkage: a residual near $10^{-15}$ against $10^{-6}$ unprojected."
        ),
        "A larger stable step": (
            "Stability is set by the fastest mode through $h\\omega \\le 2\\sqrt 2$; projection "
            "does not move any eigenvalue."
        ),
    },
    answer="The constraint held to round-off, without lowering the method's order",
    revisit="s07 §3",
)

ENERGY_BLIND = Question(
    prompt="otkd applies each body's inertia tensor without rotating it. Why does the quarter car "
    "still pass its energy test?",
    options={
        "The chassis does not rotate, so no tensor is ever wrong": (
            "The chassis slides without turning, but the upright turns about 11 degrees and its "
            "rotational energy is off by about 0.4 per cent."
        ),
        "The error cancels over a full swing": (
            "The test takes the largest drift over the run, not an average, and the error is in "
            "the model's kinetic energy, not an oscillating integration error."
        ),
        "The integrator conserves the energy of the model it is given, right or wrong": (
            "The mass matrix, the velocity term and the energy all use the same unrotated tensor, "
            "so the run is a correct integration of a slightly wrong model. Energy verifies the "
            "integration, not the model."
        ),
    },
    answer="The integrator conserves the energy of the model it is given, right or wrong",
    revisit="s07 §4",
)

FIXED_AXIS = Question(
    prompt="The lower arm turns about 30 degrees on its hinge, yet the unrotated tensor gives its "
    "rotational energy exactly. Why?",
    options={
        "Its angular velocity lies along the axis the rotation leaves fixed": (
            "With $R\\omega = \\omega$, $\\omega^{\\mathsf T} R I R^{\\mathsf T}\\omega = "
            "\\omega^{\\mathsf T} I \\omega$. A body turning about one fixed axis never sees the "
            "missing rotation."
        ),
        "Its inertia is too small to matter": (
            "Small would make the error small. The measured error is round-off, about "
            "$10^{-14}$ J, which is a structural zero, not a small number."
        ),
        "Its inertia tensor is diagonal": (
            "It is not quite (it has a product of inertia), and a diagonal tensor still changes "
            "under a rotation unless the rotation leaves $\\omega$ alone."
        ),
    },
    answer="Its angular velocity lies along the axis the rotation leaves fixed",
    revisit="s07 §4",
)

OVERDAMPED = Question(
    prompt="Raise the damper of a two-mass quarter car well past critical. The body's overshoot "
    "of a road step",
    options={
        "falls to zero, since past critical nothing overshoots": (
            "That is the one-mass oscillator. Here the damper links body to wheel, so a very "
            "stiff damper makes them one mass on the tyre spring, which nothing damps."
        ),
        "rises again, because body and wheel lock together and bounce on the tyre": (
            "The body-on-tyre mode near $\\sqrt{k_t/(m_s + m_u)}$ appears and its modal damping "
            "falls as the damper stiffens. The overshoot has a minimum, near critical."
        ),
        "levels off at its minimum value": (
            "It does not level off: the coupled body-and-wheel mode loses damping as the damper "
            "stiffens, and the overshoot rises past the minimum."
        ),
    },
    answer="rises again, because body and wheel lock together and bounce on the tyre",
    revisit="s07 §5",
)

DATUM = Question(
    prompt="A run reports its energy drift as a fraction of the starting energy. Why is that "
    "fraction hard to compare between models?",
    options={
        "The starting energy includes gravity measured from an arbitrary height": (
            "Move $z = 0$ and the starting energy changes, the drift does not. Divide by an "
            "energy the motion exchanges, such as the peak kinetic energy, instead."
        ),
        "Constrained systems do not conserve energy": (
            "Ideal constraints do no work, so a frictionless linkage conserves energy; the "
            "projection is the only thing that moves it, by the integration error."
        ),
        "At rest the starting energy is zero": (
            "The kinetic part is zero at rest; the potential part is not, and its size depends "
            "on the datum."
        ),
    },
    answer="The starting energy includes gravity measured from an arbitrary height",
    revisit="s07 §3",
)

QUIZ = [INDEX, DRIFT, ENERGY_ORDER, PROJECTION, ENERGY_BLIND, FIXED_AXIS, OVERDAMPED, DATUM]
RECALL = [INDEX, DRIFT, ENERGY_ORDER, FIXED_AXIS, OVERDAMPED]

BREAKS = [
    Breaks(
        2,
        "index reduction and the saddle-point solve",
        "$\\Phi_q$ has full row rank and $M$ is positive on its null space, so the saddle matrix "
        "is nonsingular",
        "a redundant row makes it singular and the multipliers non-unique (otkd's check faults "
        "any redundancy in a dynamics study); near a toggle it is ill-conditioned; and even when "
        "it solves, it enforces only $\\ddot\\Phi = 0$, so $\\Phi$ drifts",
        "the saddle matrix's inertia ($n$ positive, $m$ negative eigenvalues) and the constraint "
        "residual along the run",
    ),
    Breaks(
        3,
        "RK4 with projection, checked by the energy",
        "the step resolves the fastest mode and the model is conservative",
        "above $h\\omega = 2\\sqrt 2$ on an undamped mode the energy grows; with a damper or a "
        "driven input the energy is not conserved, so its drift no longer measures the integration",
        "halve the step: the drift should fall by about $2^4$, and the constraint stay at round-off",
    ),
    Breaks(
        4,
        "the energy test as evidence",
        "the mass matrix, forces and energy are the physics you meant",
        "a consistent error in the model (the unrotated tensor) is conserved as faithfully as the "
        "truth, so the test passes",
        "compute one quantity independently of the code under test, here "
        "$\\tfrac12\\omega^{\\mathsf T}RIR^{\\mathsf T}\\omega$ against the code's kinetic energy",
    ),
    Breaks(
        5,
        "one damping ratio per mode",
        "the modes are well separated, so each keeps its own frequency and damping",
        "a heavy damper couples body and wheel; the modes merge into a body-on-tyre mode whose "
        "damping falls as the damper stiffens",
        "the eigenvalues of the first-order system, with modal damping $-\\operatorname{Re}\\lambda/|\\lambda|$ per mode",
    ),
]

DERIVED = [
    Derivation(
        "§2 Index reduction and the saddle-point solve",
        "Hairer and Wanner (1996), Solving Ordinary Differential Equations II",
        "https://doi.org/10.1007/978-3-642-05221-7",
        "the index of a differential-algebraic system, constrained mechanical systems, index "
        "reduction and the drift it causes, and projection back onto the constraints.",
    ),
    Derivation(
        "§2 Index reduction and the saddle-point solve",
        "Benzi, Golub and Liesen (2005), Numerical solution of saddle point problems",
        "https://doi.org/10.1017/S0962492904000212",
        "the block system for the acceleration and the multipliers: when it is nonsingular, and "
        "its inertia.",
    ),
    Derivation(
        "§3 RK4, projection and the energy test",
        "Hairer, Lubich and Wanner (2006), Geometric Numerical Integration",
        "https://doi.org/10.1007/3-540-30666-8",
        "projection methods, first integrals, and why a non-symplectic method's energy error "
        "grows with time.",
    ),
    Derivation(
        "§4 What the energy test cannot see",
        "otkd, the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "the mass matrix, the velocity-product term and the integrator (`docs/dynamics.md`).",
    ),
    Derivation(
        "§5 What a damper would add",
        "Milliken and Milliken (1995), Race Car Vehicle Dynamics",
        "https://www.sae.org/publications/books/content/r-146",
        "ride frequencies, wheel rates and dampers from the vehicle engineer's side; further reading.",
    ),
]
