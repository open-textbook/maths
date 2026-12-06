"""M01, error, tolerance and order of convergence: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

EPSILON = Question(
    prompt="Machine epsilon for a double is about $2.2 \\times 10^{-16}$. What does it bound?",
    options={
        "The relative error of one correctly rounded operation": (
            "Each operation returns the exact result rounded to the nearest double, which is "
            "within a relative $\\epsilon/2$ of it. That is a statement about relative size."
        ),
        "The absolute error of any result": (
            "No: near $10^{8}$ the gap between doubles is about $10^{-8}$. Epsilon is the gap "
            "at 1, so it bounds error relative to the size of the number."
        ),
        "The error of a whole computation": (
            "A chain of operations can lose more, and a cancellation can lose almost every "
            "digit at once. Epsilon is the floor per operation, not a promise for the result."
        ),
    },
    answer="The relative error of one correctly rounded operation",
    revisit="m01 §1",
)

CANCEL = Question(
    prompt="$\\sqrt{1+x}-1$ returns 0 for $x = 10^{-16}$. What is wrong?",
    options={
        "The square root is inaccurate for small arguments": (
            "The square root is correctly rounded; its result is the double nearest the truth. "
            "The digits are lost in the subtraction that follows."
        ),
        "Doubles cannot store numbers as small as 1e-16": (
            "Doubles reach about $10^{-308}$. The trouble is not the size of $x$ but that "
            "$1 + x$ has no room for it beside the 1."
        ),
        "Subtracting two nearly equal numbers discards their shared digits": (
            "$\\sqrt{1+x}$ rounds to exactly 1, so the subtraction has nothing left to keep. "
            "Rewriting as $x/(\\sqrt{1+x}+1)$ removes the subtraction and the loss."
        ),
    },
    answer="Subtracting two nearly equal numbers discards their shared digits",
    revisit="m01 §2",
)

HALVE = Question(
    prompt="A method has order $p = 2$. You halve the step. In the asymptotic region the error",
    options={
        "falls by a factor of 2": (
            "That is first order. The order is the exponent, so halving divides by $2^p$, "
            "not by 2 for every method."
        ),
        "falls by a factor of 4": (
            "$E(h) \\approx C h^2$, so $E(h/2) \\approx C h^2 / 4$: the factor is $2^p$."
        ),
        "falls by a factor of 8": (
            "That would be order 3. The order is the exponent $p$, and the factor is $2^p$."
        ),
    },
    answer="falls by a factor of 4",
    revisit="m01 §3",
)

RICHARDSON = Question(
    prompt="You have $f_h$, $f_{h/2}$, $f_{h/4}$ but no exact answer. What can you still estimate?",
    options={
        "The observed order, from the ratio of successive differences": (
            "$f_h - f_{h/2}$ behaves like $E(h)$, so $\\log_2$ of the ratio of successive "
            "differences estimates $p$ with no exact answer."
        ),
        "Nothing: an order needs the exact error": (
            "The leading error term cancels in the differences, so three runs are enough. "
            "That is why a convergence table is evidence."
        ),
        "Only whether the method has converged, not its order": (
            "Three values give both: the order from the ratio, and an extrapolated answer from "
            "$f_{h/2} + (f_{h/2} - f_h)/(2^p - 1)$."
        ),
    },
    answer="The observed order, from the ratio of successive differences",
    revisit="m01 §4",
)

FLOOR = Question(
    prompt="Why does shrinking $h$ below about $10^{-5}$ make a central difference *worse*?",
    options={
        "The Taylor expansion stops being valid for small h": (
            "The expansion gets *more* accurate as $h$ shrinks. What fails is the arithmetic: "
            "the numerator is a cancellation divided by a tiny $h$."
        ),
        "The rounding error, about epsilon / h, grows as h shrinks": (
            "The total error is about $C h^2 + \\epsilon/h$. The first term falls, the second "
            "rises, and below $h \\sim \\epsilon^{1/3} \\approx 6 \\times 10^{-6}$ the second wins."
        ),
        "The method changes order at small h": (
            "The truncation error keeps its order. A second error, from rounding, with the "
            "opposite slope, takes over."
        ),
    },
    answer="The rounding error, about epsilon / h, grows as h shrinks",
    revisit="m01 §5",
)

CONDITION = Question(
    prompt="For $f(x) = e^x$ the condition number is $\\kappa(x) = |x|$. What does $\\kappa(10) = 10$ mean?",
    options={
        "A relative input error is amplified about tenfold, whatever method is used": (
            "Conditioning belongs to the problem. Even an exact algorithm turns a relative "
            "input error $\\delta$ into about $10\\delta$ in $e^{10}$."
        ),
        "The method for e^x loses one digit at x = 10": (
            "The loss is the problem's, not the method's. A better method cannot remove it; "
            "only a different question can."
        ),
        "The answer is wrong by a factor of 10": (
            "The factor multiplies a relative *error*, not the answer. With $\\delta = 10^{-16}$ "
            "the answer is still good to about 15 digits."
        ),
    },
    answer="A relative input error is amplified about tenfold, whatever method is used",
    revisit="m01 §1",
)

TABLE_REGION = Question(
    prompt="A convergence table shows observed orders 3.1, 2.4, 2.02, 2.00, 1.3. Which rows are trustworthy?",
    options={
        "The middle rows, where the order has settled": (
            "The first rows are pre-asymptotic (higher-order terms still matter) and the last "
            "has reached round-off. The order is the stable value in between."
        ),
        "The first row, because its step is largest and least affected by round-off": (
            "Large steps are where the $O(h^{p+1})$ term still dominates, so the first rows' "
            "order is noise."
        ),
        "The last row, because its step is smallest": (
            "A sudden drop at the smallest step is the round-off floor, not a better estimate."
        ),
    },
    answer="The middle rows, where the order has settled",
    revisit="m01 §3",
)

QUIZ = [EPSILON, CANCEL, HALVE, RICHARDSON, FLOOR, TABLE_REGION]
RECALL = [CANCEL, HALVE, RICHARDSON, FLOOR, CONDITION]

BREAKS = [
    Breaks(
        2,
        "the rewritten formula",
        "the rewrite removes the subtraction of nearly equal numbers",
        "a rewrite that only reorders the same subtraction loses the same digits",
        "compare both forms over $x$ from $10^{-1}$ to $10^{-16}$: the stable one stays at "
        "relative error near $\\epsilon$",
    ),
    Breaks(
        3,
        "the observed order",
        "the function is smooth enough for the Taylor expansion behind $C h^p$",
        "at a kink or a discontinuity the expansion does not exist and the observed order "
        "drops (a second-order method reads as first order or worse)",
        "the observed order should settle over at least two refinements",
    ),
    Breaks(
        4,
        "Richardson extrapolation",
        "the leading error term is $C h^p$ with the same $p$ at all three steps",
        "pre-asymptotic or round-off rows give an unstable $p$, and the extrapolated value "
        "is then no more accurate",
        "estimate $p$ from two different triples; extrapolate only if they agree",
    ),
    Breaks(
        5,
        "shrinking the step",
        "truncation error is the only error",
        "below $h \\sim \\epsilon^{1/(p+1)}$ rounding dominates and the error grows",
        "plot the error against $h$ on log-log axes and find where the V turns",
    ),
]

DERIVED = [
    Derivation(
        "§1 Relative error and machine epsilon",
        "Higham (2002), Accuracy and Stability of Numerical Algorithms",
        "https://doi.org/10.1137/1.9780898718027",
        "floating-point arithmetic, rounding, conditioning, forward and backward error (ch. 1–2).",
    ),
    Derivation(
        "§2 Cancellation",
        "Higham (2002), Accuracy and Stability of Numerical Algorithms",
        "https://doi.org/10.1137/1.9780898718027",
        "cancellation and how rewriting a formula avoids it (§1.7).",
    ),
    Derivation(
        "§3 Order of convergence",
        "LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations",
        "https://doi.org/10.1137/1.9780898717839",
        "the Taylor expansions behind forward and central differences, and their orders (ch. 1).",
    ),
    Derivation(
        "§4 Richardson extrapolation",
        "LeVeque (2007), Finite Difference Methods for Ordinary and Partial Differential Equations",
        "https://doi.org/10.1137/1.9780898717839",
        "measuring errors and estimating them from refined grids (appendix A).",
    ),
]
