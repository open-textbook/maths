"""S08, from SymPy to WebAssembly and from the corner to the car: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

CSE = Question(
    prompt="What does common-subexpression elimination change about the residual map $\\Phi(q, g, t)$?",
    options={
        "It approximates the map by dropping small terms": (
            "Nothing is dropped. CSE is exact algebra on the expression tree; a value can differ "
            "only in the last bits, because the operations happen in a different order."
        ),
        "It reorders the rows so the Jacobian is sparser": (
            "Sparsity is a property of which unknowns each row mentions, fixed by the derivation. "
            "CSE does not move rows; it shares work between them."
        ),
        "Only its representation: the same map, with repeated work done once": (
            "CSE names each repeated subexpression once and reuses it. The polynomial is "
            "unchanged; the program that evaluates it is a straight line with fewer operations."
        ),
    },
    answer="Only its representation: the same map, with repeated work done once",
    revisit="s08 §1",
)

TOPOLOGY = Question(
    prompt="The book's corner kernel is compiled once. Which change needs a new kernel?",
    options={
        "Moving the upper inner pivot 5 mm inboard": (
            "A pivot's coordinates are geometry numbers in the `g` block, written at run time "
            "by `pack()`. Every number is free; only the topology is fixed."
        ),
        "Adding a toe link as a new joint": (
            "A new joint is new rows and new symbols, so a new derivation. The topology is "
            "fixed at build time; a new joint or body is a re-emit."
        ),
        "Changing the tie-rod length": (
            "The tie-rod length lives in the `num` block with the other lengths, gaps and "
            "compliances, so a page can change it without rebuilding anything."
        ),
    },
    answer="Adding a toe link as a new joint",
    revisit="s08 §2",
)

STALE = Question(
    prompt="The Rust kernel and the Python engine disagree on one residual row. What is the right response?",
    options={
        "Patch the row in kernel.rs to match Python": (
            "`kernel.rs` is emitted, never maintained by hand. A hand patch makes a second "
            "implementation, and the next emission silently undoes it."
        ),
        "Widen the conformance tolerance until the test passes": (
            "The tolerances are set at `1e-12` for residuals because both sides evaluate the "
            "same derivation. A real disagreement is a bug, not noise."
        ),
        "Re-emit: the artefact is stale, because the emitter never re-derives": (
            "Kernel and engine come from one derivation, so they cannot legitimately differ. "
            "A difference means the committed artefact predates the current derivation."
        ),
    },
    answer="Re-emit: the artefact is stale, because the emitter never re-derives",
    revisit="s08 §3",
)

REPRO = Question(
    prompt="Why is `kernel.rs` compared byte for byte, but `kernel.wasm` only by its behaviour?",
    options={
        "Hashing a binary file is unreliable": (
            "A SHA-256 of a binary is as reliable as of text, and `SHA256SUMS` does hash it. "
            "The question is what a matching hash would prove across toolchains."
        ),
        "The wasm is base64-encoded, so its hash changes on every build": (
            "base64 is a fixed encoding: the same bytes give the same text. The bytes "
            "themselves change with the compiler."
        ),
        "The wasm bytes depend on the rustc version and flags; the source depends only on the derivation": (
            "Two emissions of the source are identical by construction. The binary is a "
            "toolchain artefact: a new rustc may lay it out differently and still be right."
        ),
    },
    answer="The wasm bytes depend on the rustc version and flags; the source depends only on the derivation",
    revisit="s08 §3",
)

EXACT = Question(
    prompt="A kernel declares `exact: true` and uses only $+ - \\times \\div$ and square roots. "
    "A Python replay performs the same operations in the same order. They agree",
    options={
        "only to about 1e-12, because the platforms differ": (
            "That is the rule for kernels that call `sin`, `exp` or `atan2`, whose libm may "
            "differ in the last bit. Correctly rounded operations do not."
        ),
        "bit for bit": (
            "IEEE 754 rounds each of these operations correctly, so the same inputs in the "
            "same order give the same double on any conforming platform."
        ),
        "only after enough iterations to converge": (
            "Agreement is per operation, from the first step. Convergence is about the "
            "method, not about two implementations of it."
        ),
    },
    answer="bit for bit",
    revisit="s08 §3",
)

DERIVE_COST = Question(
    prompt="One corner takes tens of seconds to derive and milliseconds per Jacobian. Where should the derivation happen?",
    options={
        "In the browser, when the page loads": (
            "That spends the slow step on every reader and every visit, and needs SymPy in "
            "the page. The derivation depends only on the topology."
        ),
        "Once at build time, shipping only the evaluation": (
            "The topology is fixed, so the derivation is the same for every reader. Do it "
            "once, emit the straight-line program, and let the page evaluate it."
        ),
        "Again whenever the reader moves a geometry slider": (
            "Geometry is an argument of the derived map, not part of it. Re-deriving per "
            "slider tick repeats work whose answer has not changed."
        ),
    },
    answer="Once at build time, shipping only the evaluation",
    revisit="s08 §4",
)

ROAD = Question(
    prompt="In a steady corner the outer wheel moves into bump and gains negative camber relative to the body. "
    "Relative to the road, its camber is",
    options={
        "the same angle, since the wheel is what moved": (
            "The corner model measures camber against its own fixed body. The body itself "
            "has rolled, and the wheel rolls with it."
        ),
        "more negative still, since bump adds negative camber twice": (
            "The roll tilts the outer wheel's top outboard, which is positive camber, not "
            "negative. Bump and roll pull the opposite ways."
        ),
        "the body-relative angle plus the roll angle, which can make it positive": (
            "Road camber is body camber plus body roll. With soft springs and no anti-roll "
            "bar the roll can overwhelm the camber gain."
        ),
    },
    answer="the body-relative angle plus the roll angle, which can make it positive",
    revisit="s08 §6",
)

BIGGER = Question(
    prompt="A full-vehicle model and the corner model agree on camber to 0.01°. What does that agreement show?",
    options={
        "That the car's camber is now known to 0.01°": (
            "Both models share the same guessed bush stiffness and tyre. An agreement can be "
            "precise and still wrong about the car."
        ),
        "That the two models do the same mathematics, not that either matches the car": (
            "Agreement between models is evidence about the mathematics. Only measurement "
            "is evidence about the suspension (Chapter 1 Review)."
        ),
        "That the corner model can now be retired": (
            "The full model calls the corner model once per wheel. It is only as good as the "
            "corner model and the stated limits around it."
        ),
    },
    answer="That the two models do the same mathematics, not that either matches the car",
    revisit="s08 §7",
)

QUIZ = [CSE, TOPOLOGY, STALE, REPRO, EXACT, ROAD, BIGGER]
RECALL = [CSE, TOPOLOGY, REPRO, DERIVE_COST, ROAD]

BREAKS = [
    Breaks(
        1,
        "common-subexpression elimination",
        "the expressions are fixed at build time and evaluated as given, with no branches",
        "a branch (a `max`, a contact that opens) has no straight-line form; and `expand` "
        "before CSE can turn a short product into a long sum that cancels",
        "evaluate the plain and the eliminated forms at random points: they should agree "
        "to a few units of $\\epsilon$ relative",
    ),
    Breaks(
        2,
        "a fixed arena",
        "the page and the module agree on every block's offset and size",
        "a fresh `kernel.json` beside a stale `.wasm` reads `jac` from the wrong slots, "
        "and the numbers look plausible",
        "the ABI string (`otkd-kernel-2`), and for `ot-solve` the FNV-1a layout hash the "
        "loader compares with the manifest",
    ),
    Breaks(
        3,
        "a selftest replay",
        "the recorded run and the replay evaluate the same operations in the same order",
        "a transcendental call (`sin`, `atan2`) or a fused multiply–add can move the last "
        "bit, so an exact comparison fails without a bug",
        "`exact` in the manifest: bit for bit when true, `1e-12` relative when false",
    ),
    Breaks(
        4,
        "deriving once and evaluating many times",
        "many evaluations per derivation: the topology stays fixed while numbers change",
        "when the topology changes often (a design study that adds joints), every change "
        "pays the derivation again",
        "count evaluations per derivation; below the break-even, a finite-difference "
        "Jacobian without a symbolic one is cheaper",
    ),
    Breaks(
        5,
        "scaling one corner to four",
        "cost grows with unknowns in a way one corner predicts",
        "symbolic work grows with the expression sizes and the Jacobian's $m \\times n$ "
        "entries, not with the unknowns, so the derivation hits a wall first",
        "measure the derivation, not just the evaluation, on the bigger model before "
        "promising an interactive page",
    ),
    Breaks(
        6,
        "steady-state load transfer",
        "a rigid body in a steady corner, all transfer through the springs, roll centre at "
        "the ground, equal front and rear shares",
        "a roll centre above the ground carries part of the transfer through the links and "
        "reduces roll; an anti-roll bar moves the share between axles; a transient overshoots",
        "at zero lateral acceleration both cambers return to the corner's own; the roll "
        "angle should scale linearly with $a_y$ while travel stays in the swept range",
    ),
]

DERIVED = [
    Derivation(
        "§1 Common subexpressions and code generation",
        "otkd, generated kernels: SymPy, Rust and WebAssembly (docs/wasm.md)",
        "https://github.com/leonpjvaughan/Open.Textbook/blob/main/solvers/otkd/docs/wasm.md",
        "the arithmetic circuit, `sympy.cse`, `rust_code` and the integer-literal trap (§1–2).",
    ),
    Derivation(
        "§2 The arena and the exports",
        "otkd, generated kernels: SymPy, Rust and WebAssembly (docs/wasm.md)",
        "https://github.com/leonpjvaughan/Open.Textbook/blob/main/solvers/otkd/docs/wasm.md",
        "the `MEM` buffer, the block layout and the compiled-in solver (§3–4).",
    ),
    Derivation(
        "§3 Conformance and reproducibility",
        "otkd — the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "`tests/test_wasm.py` and the conformance tolerances; `docs/wasm.md` §5–6 on the "
        "reproducible source and the bundle.",
    ),
    Derivation(
        "§4 What a derivative costs",
        "Nocedal and Wright (2006), Numerical Optimization",
        "https://doi.org/10.1007/978-0-387-40065-5",
        "finite-difference and exact derivatives, their errors and their costs (ch. 8).",
    ),
    Derivation(
        "§5 Four corners",
        "otkd — the model, its exports and a generated solver",
        "https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd",
        "`docs/dynamics.md` §7, the four-corner measurement, and `docs/follow-ups.md`.",
    ),
    Derivation(
        "§6 Load transfer and roll",
        "Milliken and Milliken (1995), Race Car Vehicle Dynamics",
        "https://www.sae.org/publications/books/content/r-146",
        "lateral load transfer, roll centres and roll stiffness, and the tyre that turns "
        "camber into grip.",
    ),
]
