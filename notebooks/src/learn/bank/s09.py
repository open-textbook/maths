"""S09, four corners and the ground that moves: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

FRONT = Question(
    prompt="The rear corner is a five-link; the front corner is a double wishbone with a track rod. "
    "Why can the front not be the same five-link with a rack?",
    options={
        "A fifth link removes the steering degree of freedom the rack must drive": (
            "Five distances locate the upright. Moving one link's inner end then steers it only "
            "through a small range before the five links lock, which is the toggle S09 measures."
        ),
        "A five-link cannot carry a wheel this wide": (
            "Width is geometry, not topology. The five-link locates the rear upright of the same "
            "wheel perfectly well; the difference is the degree of freedom, not the size."
        ),
        "A rack can only drive a revolute joint, never a distance": (
            "The rack drives its own prismatic slide, and the track rod is the distance link. The "
            "joint kind is not the obstacle."
        ),
    },
    answer="A fifth link removes the steering degree of freedom the rack must drive",
    revisit="s09 §1",
)

GROUND = Question(
    prompt="The chassis is fixed and each road is a body on a vertical slide. What is the input "
    "that moves one corner?",
    options={
        "The road height under that wheel": (
            "The contact row holds the wheel centre one tyre radius above its own road patch, so "
            "raising the patch lifts the wheel and the corner follows."
        ),
        "The chassis ride height": (
            "The chassis is the inertial reference in this model. It does not move; the road does, "
            "which is the convention a moving-ground CFD run uses."
        ),
        "The wheel load at that corner": (
            "A kinematic study has no load path. Load changes the answer only through a bush, and "
            "this model has no springs or masses."
        ),
    },
    answer="The road height under that wheel",
    revisit="s09 §1",
)

YAW = Question(
    prompt="Yaw the whole car by ten degrees about the vertical, with every road height and the "
    "rack held. What happens to camber and toe at the four corners?",
    options={
        "Nothing: a rigid rotation changes no link length or angle between links": (
            "Camber and toe are measured from the upright's axle in the car's own frame. Yawing "
            "the car and its ground together is a change of coordinates, not a mechanism input."
        ),
        "Camber changes but toe does not, because camber is out of plane": (
            "Camber is the axle's tilt about the car's forward axis; a yaw about the vertical "
            "leaves that tilt unchanged. Both are measured in the rotating frame."
        ),
        "Both change, because the contact patches move on the ground": (
            "The patches move in world coordinates, but each patch moves with its own road body, "
            "and the contact row is unchanged. Slip would matter to a tyre model, not to this one."
        ),
    },
    answer="Nothing: a rigid rotation changes no link length or angle between links",
    revisit="s09 §4",
)

ROLL = Question(
    prompt="Positive roll raises the left-hand roads over the right. Which front corner gains the "
    "most negative camber?",
    options={
        "The left, because its road rises and the corner is compressed": (
            "Raising the patch lifts the wheel into bump. In bump this corner's camber goes "
            "negative, which is the curve S05 measured against travel."
        ),
        "The right, because its road falls and the corner extends": (
            "Droop moves camber the other way. The right corner does move, but its camber becomes "
            "less negative."
        ),
        "Neither: camber depends only on the rack": (
            "The rack controls toe. Camber follows the upright's rotation about the fore-aft axis, "
            "which bump and droop change."
        ),
    },
    answer="The left, because its road rises and the corner is compressed",
    revisit="s09 §3",
)

WASM = Question(
    prompt="The committed kernel is generated from the same derivation as the Python engine. At "
    "the five reference poses, how closely do the two agree?",
    options={
        "To about 1e-13 m on the world points": (
            "The kernel calls `sqrt` and `atan2` and evaluates a CSE-reordered program, so it "
            "agrees to a tolerance, not bit for bit. Measured: $1.1 \\times 10^{-13}$ m."
        ),
        "Bit for bit, because both use IEEE doubles": (
            "Same operations in a different order round differently. `exact: true` is for kernels "
            "with only $+ - \\times \\div$; this one is not one of those."
        ),
        "To about 1e-3 m, the scale of a suspension": (
            "That is a millimetre, which would be a visible mechanism error. The measured gap is "
            "ten orders of magnitude smaller."
        ),
    },
    answer="To about 1e-13 m on the world points",
    revisit="s09 §2",
)

DERIVE = Question(
    prompt="The notebook runs the committed kernel and never derives the 91-unknown model. Why?",
    options={
        "The symbolic derivation takes about two minutes; the kernel is the artefact derived once": (
            "S09 measured 1 min 47 s to compile and 2 min 30 s to emit. A notebook that did that "
            "on every run would fail the ten-second rule, and the page could not do it at all."
        ),
        "The derivation is impossible for more than three bodies": (
            "It is possible: otkd compiled and emitted this model. The cost, not a limit, is the "
            "reason the result is committed."
        ),
        "The kernel is more accurate than the Python engine": (
            "Python is the reference; the kernel is checked against it. The kernel is faster and "
            "ships, not more correct."
        ),
    },
    answer="The symbolic derivation takes about two minutes; the kernel is the artefact derived once",
    revisit="s09 §2",
)

TYRE = Question(
    prompt="Two models of the same corner: one takes the measured wheel height, the other a "
    "tyre spring and a corner load. At the same wheel height, what differs in the pose?",
    options={
        "Nothing: the tyre model changes which quantity is data, not the mechanism": (
            "Both solve the same links at the same upright pose. The measured model is given the "
            "height; the spring model derives it from the load and the compliance."
        ),
        "The spring model adds a constraint, so its camber is different": (
            "The spring is a force, not a row. It selects one pose among the mechanism's free "
            "ones; at the same pose the link geometry is identical."
        ),
        "The measured model is stiffer, so its wheel sits lower": (
            "The measured model has no stiffness at all: the wheel height is data. The spring "
            "model's stiffness is the compliance number."
        ),
    },
    answer="Nothing: the tyre model changes which quantity is data, not the mechanism",
    revisit="s09 §5",
)

CALIBRATE = Question(
    prompt="A linear tyre spring is fitted to five load-deflection points and the residuals run "
    "from +1 mm at low load to -1 mm at high load. What does that pattern mean?",
    options={
        "The linear model is a local fit to a curved tyre, not the tyre's law": (
            "The residuals cross zero, so the points lie on a curve the line cuts. A small RMS "
            "alone would hide it; the sign change is the tell."
        ),
        "The rig has a one-millimetre offset": (
            "An offset would shift every residual the same way. A sign change is a slope or "
            "curvature error, not a constant bias."
        ),
        "The fit is wrong and a second-order polynomial is the true model": (
            "A polynomial may fit better, but the data does not name it. The point is that the "
            "linear model has a range, and the residuals show where it ends."
        ),
    },
    answer="The linear model is a local fit to a curved tyre, not the tyre's law",
    revisit="s09 §6",
)

QUIZ = [FRONT, GROUND, YAW, ROLL, WASM, DERIVE, TYRE, CALIBRATE]

RECALL = [
    Question(
        prompt="A kinematic constraint row is differentiated twice to reach the accelerations. "
        "What does the second derivative add that the position row did not have?",
        options={
            "The multiplier and the acceleration appear together": (
                "The position row has neither $\\lambda$ nor $\\ddot q$. Differentiating twice "
                "gives $\\Phi_q\\ddot q = \\gamma$, which closes the saddle-point system."
            ),
            "It makes the constraint linear in the pose": (
                "It does not: $\\Phi_q$ still depends on $q$. It adds the acceleration, not "
                "linearity."
            ),
            "It removes the need to project the pose": (
                "Projection is still needed. The differentiated row enforces the second "
                "derivative, not the position itself."
            ),
        },
        answer="The multiplier and the acceleration appear together",
        revisit="s07 §2",
    ),
    Question(
        prompt="A generated kernel and the Python engine disagree. What does that mean?",
        options={
            "The committed artefact is stale, because the emitter never re-derives": (
                "Both come from the same SymPy expressions. A disagreement cannot be a second "
                "opinion, so the artefact no longer matches its derivation."
            ),
            "The wasm has a rounding mode the host lacks": (
                "Both use IEEE binary64. The tolerances already allow the last bits; a real gap is "
                "a stale artefact or a wrong offset."
            ),
            "Python is wrong and the kernel is right": (
                "Python is the reference by contract. The kernel is generated from it, so the "
                "comparison is one-way."
            ),
        },
        answer="The committed artefact is stale, because the emitter never re-derives",
        revisit="s08 §3",
    ),
    Question(
        prompt="In a quarter car, why does the chassis heave settle even though nothing is declared "
        "as damping in the study?",
        options={
            "The tyre contact and the coil compliance are not the only terms; the model has no "
            "damping, so it does not settle": (
                "The quarter car is released from rest and conserves energy; the trace keeps its "
                "amplitude. A settling trace would need a declared damper."
            ),
            "The projection step removes energy": (
                "Projection moves the state by the local error, not by a chosen fraction of the "
                "velocity; it does not make a conservative model dissipative."
            ),
            "Gravity is a damping force": (
                "Gravity is a constant force. It shifts the equilibrium; it does not remove energy "
                "from the motion about it."
            ),
        },
        answer="The tyre contact and the coil compliance are not the only terms; the model has no "
        "damping, so it does not settle",
        revisit="s07 §4",
    ),
    Question(
        prompt="A sweep solves frame $k+1$ from the pose at frame $k$. What does the warm start buy?",
        options={
            "Fewer iterations and a better chance of the same assembly": (
                "A neighbouring pose is a good seed, so Newton converges in a few steps and stays "
                "on the branch the previous frame found."
            ),
            "An exact answer without a Jacobian": (
                "Newton still needs the Jacobian each step. The seed changes the path, not the "
                "equations."
            ),
            "A proof that the mechanism has one assembly": (
                "It finds one branch, not all of them. A mechanism can have several, and a cold "
                "start is how you meet another."
            ),
        },
        answer="Fewer iterations and a better chance of the same assembly",
        revisit="s05 §1",
    ),
]

BREAKS = [
    Breaks(
        2,
        "the compiled kernel",
        "it is the same derivation as the Python engine",
        "the two disagree",
        "re-emit the model and compare `kernel.rs` byte for byte; a difference means the bundle "
        "was built from an older derivation, not that wasm arithmetic is wrong.",
    ),
    Breaks(
        3,
        "a Newton solve from a warm pose",
        "the seed is on the assembly the slider is exploring",
        "a large jump lands on another assembly, or the residual stays negative",
        "move in small steps from the design pose; a page's slider should call `solve` without "
        "`design` between ticks.",
    ),
]

DERIVED = [
    Derivation(
        "§1 The four-corner model",
        "otkd — the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "`docs/config-layer.md` for bodies, roles and joints; `docs/dynamics.md` §7 for the "
        "four-corner measurement this example makes shippable.",
    ),
    Derivation(
        "§3 Roll and the moving ground",
        "Milliken and Milliken (1995), Race Car Vehicle Dynamics",
        "https://www.sae.org/publications/books/content/r-146",
        "roll, camber change and the tyre that turns the angle into grip (ch. 1 and 16).",
    ),
]
