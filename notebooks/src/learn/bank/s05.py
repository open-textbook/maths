"""S05, sweeping the travel: continuation, branches, outputs and sensitivity."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

WARM_START = Question(
    prompt="otkd seeds each frame of a sweep from the previous frame's solution. What does that buy?",
    options={
        "It makes each Newton iteration cheaper to compute": (
            "An iteration costs one residual, one Jacobian and one linear solve whatever the seed. "
            "The seed changes how many iterations are needed and, more importantly, which root."
        ),
        "A seed within about the step size of the answer, so Newton stays on the assembly it started on": (
            "The pose moves by about $|q'(\\theta)|\\,\\Delta\\theta$ between frames, so the seed sits "
            "deep inside the basin of the root it came from. That is branch continuity."
        ),
        "Nothing for this corner: the design pose is always a good enough seed": (
            "From the design pose Newton does find the design assembly far out (0.8 rad here), but "
            "that is luck of this geometry, and it gives no guarantee of continuity from frame to frame."
        ),
    },
    answer="A seed within about the step size of the answer, so Newton stays on the assembly it started on",
    revisit="s05 §1",
)

FLAG = Question(
    prompt="A frame of an otkd sweep has `branch_changed = True`. What do you know for certain?",
    options={
        "The solver has found the other assembly of the corner": (
            "Not for certain. The flag fires on a 0.06 rad step from design that stays on the design "
            "assembly, and on every step near the fold. It is a heuristic about distance."
        ),
        "Newton did not converge at that frame": (
            "A frame that does not converge raises `SolverError`; the sweep stops. The flag is "
            "recorded on a converged frame."
        ),
        "Some body moved more than 0.25 rad or 0.05 m from the frame's seed": (
            "That is exactly the test in `_jumped`. Whether it means a different assembly is for you "
            "to check, by refining the step or continuing back to the design pose."
        ),
    },
    answer="Some body moved more than 0.25 rad or 0.05 m from the frame's seed",
    revisit="s05 §3",
)

TOE_AT_DESIGN = Question(
    prompt="You raise the inner tie-rod point by 5 mm and re-solve the sweep. What is the toe at the design frame?",
    options={
        "About 5 mm times the bump-steer slope": (
            "That linear estimate is for frames away from design. At the design frame the pose is the "
            "design pose, and toe is measured from it."
        ),
        "Exactly zero, because toe is measured from the design heading of the same geometry": (
            "`toe` is the change of the axle's plan-view heading from the design position, so it is "
            "zero there for every geometry; its derivative with respect to any hardpoint is zero too."
        ),
        "Non-zero, because the tie rod now has the wrong length": (
            "The length defaults to the new design separation, so the design pose still assembles "
            "exactly. Only a length given explicitly in `geometry.yaml` would be wrong."
        ),
    },
    answer="Exactly zero, because toe is measured from the design heading of the same geometry",
    revisit="s05 §4",
)

IFT_COST = Question(
    prompt="You want the sensitivity of camber to 24 hardpoint coordinates at all 81 frames. "
    "Why is $dq/dg = -J_q^{-1} J_g$ cheaper than central differences of re-solved sweeps?",
    options={
        "One factorisation of J_q per frame serves every coordinate; differences need two sweeps per coordinate": (
            "Central differences cost $2 \\times 24$ re-solved sweeps. The implicit-function route "
            "factorises the Jacobian Newton already has once per frame and back-solves 24 times."
        ),
        "It never needs the Jacobian J_q": (
            "It needs exactly $J_q$, at the solved pose. That is why it is cheap: Newton built it."
        ),
        "It is exact, while central differences are only first order": (
            "Central differences are second order, and here they agree with the implicit route to "
            "about eight significant figures. Accuracy is not the reason; cost is."
        ),
    },
    answer="One factorisation of J_q per frame serves every coordinate; differences need two sweeps per coordinate",
    revisit="s05 §6",
)

FD_STEP = Question(
    prompt="You difference a re-solved output with respect to a hardpoint height in metres. "
    "Newton converges to round-off. Which step is most accurate?",
    options={
        "Around 1e-6 to 1e-5 m": (
            "M01's balance: truncation $\\propto h^2$ against noise $\\propto \\epsilon/h$, best near "
            "$\\epsilon^{1/3}$ times the scale of the input. The scan in §5 bottoms out there."
        ),
        "As small as possible, say 1e-12 m": (
            "Below about $10^{-7}$ m the difference of two re-solved outputs is mostly rounding "
            "noise divided by a tiny $h$: the error grows again."
        ),
        "1 mm, because a physically meaningful step is the honest one": (
            "A 1 mm step is accurate to about $10^{-7}$ relative here, which is plenty for design, "
            "but its truncation error is still over a hundred times the floor the smaller steps reach."
        ),
    },
    answer="Around 1e-6 to 1e-5 m",
    revisit="s05 §5",
)

RIDE = Question(
    prompt="The `ride-height` model drives the road instead of the lower arm. At the same wheel-centre "
    "height, which output differs from the arm-driven model?",
    options={
        "Camber, because the road adds a body and seven unknowns": (
            "The extra body changes the problem's size, not the mechanism. Camber agrees to the "
            "payload's rounding, about $10^{-4}$ degrees."
        ),
        "None: they are one mechanism, so every output agrees": (
            "The poses agree, but two outputs are not functions of the pose alone: they depend on how "
            "the contact point is defined, and the two models define it differently."
        ),
        "Track change, by about r sin(camber), because the contact point is defined differently": (
            "The arm-driven model takes the lowest point of a rim of radius $r$ in the wheel plane; "
            "the road model takes the foot of the axle centre on the road. Their gap is $r\\sin\\gamma$."
        ),
    },
    answer="Track change, by about r sin(camber), because the contact point is defined differently",
    revisit="s05 §7",
)

LCAR = Question(
    prompt="In otkd's `double-wishbone` example, you raise `lcar`, the lower arm's rear pivot, by 1 mm. "
    "Camber at full bump changes by",
    options={
        "about the same as raising lcaf": (
            "That is what the hardware would do, because two pivots set the hinge line. In this model "
            "the hinge line is `lcaf` plus the direction `axes.lca-axis`, so `lcar` is not used."
        ),
        "exactly nothing": (
            "No row of the model contains `lcar`: its column of $J_g$ is zero. Move the axis "
            "direction in `axes` to move the hinge."
        ),
        "about half as much as raising lcaf": (
            "A real arm would tilt about the front pivot, but this model never reads `lcar`. Its "
            "column of $J_g$ is exactly zero."
        ),
    },
    answer="exactly nothing",
    revisit="s05 §6",
)

QUIZ = [WARM_START, FLAG, TOE_AT_DESIGN, IFT_COST, FD_STEP, RIDE, LCAR]

RECALL = [
    Question(
        prompt="Natural-parameter continuation solves a sweep by",
        options={
            "stepping the input and seeding each solve from the previous solution": (
                "Each frame starts within about one step of its answer, so Newton converges in a few "
                "iterations and stays on the same branch."
            ),
            "solving every frame from the same design pose": (
                "That is `seed: design`: it can find a different assembly at each frame, which is "
                "the opposite of continuity."
            ),
            "fitting one polynomial through all the poses at once": (
                "That is collocation, a different method. Continuation solves one frame at a time."
            ),
        },
        answer="stepping the input and seeding each solve from the previous solution",
        revisit="s05 §1",
    ),
    Question(
        prompt="The constraints $r(q, g) = 0$ hold for every geometry $g$ near the design. Differentiating gives $dq/dg$ =",
        options={
            "minus J_q inverse times J_g": (
                "$J_q\\,dq/dg + J_g = 0$, so $dq/dg = -J_q^{-1}J_g$: one linear solve per geometry "
                "number, with the Jacobian Newton already has."
            ),
            "J_g divided by the residual": (
                "The residual is zero at a solution; the derivative comes from differentiating the "
                "identity $r(q(g), g) = 0$, not from dividing by it."
            ),
            "J_q times J_g": (
                "The chain rule gives $J_q\\,dq/dg = -J_g$; solving it needs the inverse of $J_q$, "
                "not a product."
            ),
        },
        answer="minus J_q inverse times J_g",
        revisit="s05 §6",
    ),
    Question(
        prompt="otkd's `branch_changed` flag compares each frame's solution with",
        options={
            "the design pose": (
                "It compares with the frame's seed, which is the previous frame. Every body is far "
                "from the design pose at the end of the travel, with no branch change."
            ),
            "its seed, the previous frame, against 0.25 rad and 0.05 m per body": (
                "Any body that turned more than 0.25 rad or moved more than 0.05 m since the seed "
                "raises the flag. It is recorded, never raised as an error."
            ),
            "the closed-form construction in analytic.py": (
                "That comparison is the agreement panel, a separate check. The flag only looks at "
                "how far the pose moved in one step."
            ),
        },
        answer="its seed, the previous frame, against 0.25 rad and 0.05 m per body",
        revisit="s05 §3",
    ),
    Question(
        prompt="In otkd the roll centre is",
        options={
            "the instant centre itself": (
                "The instant centre is the front-view pole of the upright, beyond the centreline for this "
                "corner. The roll centre is built from it and the contact point."
            ),
            "where the line from the contact point through the instant centre crosses x = 0": (
                "That is `_roll_centre`: it assumes the opposite corner is the mirror image, so the "
                "two lines meet on the centreline."
            ),
            "the point midway between the two inner pivots": (
                "The pivots set the instant centre, not the roll centre directly; the contact point "
                "is the other half of the construction."
            ),
        },
        answer="where the line from the contact point through the instant centre crosses x = 0",
        revisit="s05 §4",
    ),
]

BREAKS = [
    Breaks(
        section=1,
        technique="natural-parameter continuation",
        assumes="the pose is a smooth function of the drive with $J_q$ nonsingular along the path, "
        "and the step is small next to the distance to the nearest other root.",
        fails="at a fold, where $J_q$ turns singular and the path turns back: past about 1.23 rad of "
        "arm angle there is no solution to step to, and Newton stops converging.",
        check="read `frame.singular_values[-1]` along the sweep; a smallest singular value falling "
        "towards zero, and iteration counts rising, say a fold is near.",
    ),
    Breaks(
        section=3,
        technique="the branch test",
        assumes="a step on one assembly moves every body less than 0.25 rad and 0.05 m, and a switch "
        "to another assembly moves some body more.",
        fails="a coarse step (0.06 rad from design) or any step near a fold trips it on the same "
        "assembly; two assemblies that are close, near a fold, can swap without tripping it.",
        check="refine the step and see whether the flag goes; or continue back to the design drive "
        "and see whether the design pose comes back.",
    ),
    Breaks(
        section=4,
        technique="the front-view instant centre",
        assumes="both hinge axes are perpendicular to the front view, so each arm's motion is a "
        "rotation in that view.",
        fails="with tilted axes it is an approximation of order the tilt; with parallel lines there "
        "is no intersection and `ic` and `rc` are `None`.",
        check="look at the hinge directions in `geometry.yaml`, and treat `None` as a result: the "
        "arms are parallel in front view at that frame.",
    ),
    Breaks(
        section=5,
        technique="a finite-difference sensitivity",
        assumes="both re-solves converge to the same assembly, tightly, so the output noise is near "
        "round-off and the response is smooth over $\\pm h$.",
        fails="too small an $h$ divides solver noise by $h$; too large an $h$ adds $O(h^2)$ "
        "truncation and can cross a branch or a fold.",
        check="scan $h$ over decades and use the plateau; check one value against the "
        "implicit-function derivative.",
    ),
    Breaks(
        section=6,
        technique="the implicit-function derivative",
        assumes="a square, nonsingular $J_q$ at the solved pose, and outputs that are smooth in $q$.",
        fails="near a fold $J_q$ is nearly singular and $dq/dg$ blows up; a redundant model has a "
        "non-square $J_q$, and the inverse must become a least-squares solve.",
        check="watch the smallest singular value of $J_q$, and compare one column with a finite "
        "difference of re-solved sweeps.",
    ),
]

DERIVED = [
    Derivation(
        section="§1 Continuation",
        cite="McCarthy and Soh (2011), Geometric Design of Linkages",
        url="https://link.springer.com/book/10.1007/978-1-4419-7892-9",
        covers="kinematic theory of linkages: assembly branches and singular configurations.",
    ),
    Derivation(
        section="§3 The branch test",
        cite="otkd, the package and its design documents",
        url="https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        covers="branch continuity and its thresholds (`docs/problem-mapping.md` §7, "
        "`solvers/sweep.py`), and the outputs' sign conventions (`analysis/outputs.py`).",
    ),
    Derivation(
        section="§4 The outputs",
        cite="SAE J670, Vehicle Dynamics Terminology",
        url="https://www.sae.org/standards/content/j670_202208/",
        covers="the standard vocabulary for camber, toe, instant centre and roll centre.",
    ),
    Derivation(
        section="§4 The outputs",
        cite="Milliken and Milliken (1995), Race Car Vehicle Dynamics",
        url="https://www.sae.org/publications/books/content/r-146",
        covers="why camber and the roll centre matter to the tyre and the car.",
    ),
    Derivation(
        section="§5 Finite differences",
        cite="Nocedal and Wright (2006), Numerical Optimization",
        url="https://doi.org/10.1007/978-0-387-40065-5",
        covers="finite-difference derivative approximations and how to choose the step.",
    ),
    Derivation(
        section="§6 The implicit-function derivative",
        cite="Trefethen and Bau (1997), Numerical Linear Algebra",
        url="https://doi.org/10.1137/1.9780898719574",
        covers="LU factorisation reused for many right-hand sides, and the conditioning that "
        "bounds a linear solve's accuracy.",
    ),
]
