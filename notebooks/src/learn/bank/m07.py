"""M07, averaging and Monte Carlo: questions and retrieval items."""

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

RATE = Question(
    prompt="A Monte Carlo estimate has a standard error of $0.03$. To bring it to $0.003$ you need",
    options={
        "10 times the samples": (
            "That treats the error as falling like $1/N$. It falls like $\\sigma/\\sqrt N$, so a "
            "tenfold cut costs $10^2$ times the samples."
        ),
        "about 3.2 times the samples": (
            "That takes a square root the wrong way round: $\\sqrt{10}$ times the samples "
            "divides the error by only $10^{1/4} \\approx 1.8$."
        ),
        "100 times the samples": (
            "$\\sigma/\\sqrt{N}$ divided by 10 needs $\\sqrt N$ multiplied by 10, so $N$ by 100: "
            "one more digit costs a hundredfold."
        ),
    },
    answer="100 times the samples",
    revisit="m07 §1",
)

DIMENSION = Question(
    prompt="At equal cost in eight dimensions, plain Monte Carlo beats a product midpoint rule. Why?",
    options={
        "Its rate in N does not depend on d; the rule's falls to 2/d": (
            "The midpoint rule's error is $O(m^{-2})$ with $N = m^d$ points, so $O(N^{-2/d})$. "
            "Monte Carlo's is $\\sigma/\\sqrt N$ whatever $d$. Past $d = 4$ the rule's order is "
            "the smaller one."
        ),
        "Random points cover the cube more evenly than a grid": (
            "They do not: random points clump and leave gaps. Even coverage is what "
            "quasi-Monte Carlo buys; plain Monte Carlo wins on the rate, not the spread."
        ),
        "Its constant sigma shrinks as the dimension grows": (
            "Usually the reverse: for the product integrand of §2, $\\sigma_d^2 = (\\pi^2/8)^d - 1$ "
            "grows with $d$. The rate is dimension-free; the constant is not."
        ),
    },
    answer="Its rate in N does not depend on d; the rule's falls to 2/d",
    revisit="m07 §2",
)

COVERAGE = Question(
    prompt=(
        "You draw $N = 5$ values from a skewed distribution and quote $\\bar X \\pm 1.96\\, s/\\sqrt N$. "
        "Over many repeats, how often does that interval cover the true mean?"
    ),
    options={
        "About 95% of the time, by construction": (
            "The 95% rests on $\\bar X$ being near-normal and $s$ being near $\\sigma$. At $N = 5$ "
            "neither holds; §3 measures 81% for the exponential distribution."
        ),
        "More than 95% of the time, because s overestimates sigma": (
            "$s^2$ is unbiased for $\\sigma^2$, and $s$ is biased slightly *low*, not high. "
            "Small samples make the bar too short, not too long."
        ),
        "Less than 95% of the time": (
            "With five draws $s$ is itself noisy and often too small, and the skew leaves "
            "$\\bar X$ far from normal. Both shrink the coverage; the bar is honest only as "
            "$N$ grows."
        ),
    },
    answer="Less than 95% of the time",
    revisit="m07 §3",
)

SEED = Question(
    prompt=(
        "Two runs of the π estimator with different seeds give 3.1605 (SE 0.018) and 3.1395 "
        "(SE 0.013). What do you conclude?"
    ),
    options={
        "There is a bug: a correct program gives one answer": (
            "A Monte Carlo answer is a random variable. Two seeds must differ; the seed is "
            "there to make *one* run repeatable, not to make all runs agree."
        ),
        "Nothing is wrong: they differ by about one standard error of the difference": (
            "The difference is $0.021$; its standard error is "
            "$\\sqrt{0.018^2 + 0.013^2} \\approx 0.022$. Disagreement inside the bars is what "
            "sampling looks like."
        ),
        "Keep the run nearer to π and report that one": (
            "Choosing among seeds by the answer is selection bias, and with no known answer "
            "you could not do it anyway. Pool the runs or report each with its bar."
        ),
    },
    answer="Nothing is wrong: they differ by about one standard error of the difference",
    revisit="m07 §3",
)

CONTROL = Question(
    prompt=(
        "A control variate $h$ with known mean has correlation $\\rho$ with the integrand $f$. "
        "At the best coefficient $c$, the variance of $f - c(h - \\mathbb{E}h)$ is"
    ),
    options={
        "σ² (1 − ρ²)": (
            "At $c^* = \\mathrm{Cov}(f, h)/\\mathrm{Var}(h)$ the variance is "
            "$\\sigma_f^2 - \\mathrm{Cov}^2/\\sigma_h^2 = \\sigma_f^2(1 - \\rho^2)$: the residual "
            "of a regression of $f$ on $h$."
        ),
        "σ² (1 − ρ)": (
            "The residual variance of a best linear fit loses $\\rho^2$, not $\\rho$, of the "
            "variance: minimise $\\sigma_f^2 - 2c\\,\\mathrm{Cov} + c^2 \\sigma_h^2$ and see."
        ),
        "σ² / ρ²": (
            "That grows as the correlation weakens, which would make a weak control harmful. "
            "With $c = 0$ the variance is just $\\sigma^2$, so the best $c$ cannot be worse."
        ),
    },
    answer="σ² (1 − ρ²)",
    revisit="m07 §4",
)

ANTITHETIC = Question(
    prompt="Antithetic pairs average $f(U)$ and $f(1 - U)$. When do they reduce the variance per evaluation?",
    options={
        "When f is monotone, so the pair is negatively correlated": (
            "The pair's variance is $\\tfrac12(\\sigma^2 + \\mathrm{Cov})$; it beats two independent "
            "draws only when the covariance is negative, which monotone $f$ guarantees."
        ),
        "Always, because each pair is two samples": (
            "A pair costs two evaluations. If $f(U)$ and $f(1-U)$ are uncorrelated the pair "
            "is exactly as good as two independent draws, no better."
        ),
        "When f is symmetric about one half": (
            "Then $f(1-U) = f(U)$, the correlation is $+1$, and each pair is one sample paid "
            "for twice: the variance per evaluation doubles."
        ),
    },
    answer="When f is monotone, so the pair is negatively correlated",
    revisit="m07 §4",
)

ORTHOGONAL = Question(
    prompt="In a least-squares fit $X\\hat\\beta \\approx y$, the residual $e = y - X\\hat\\beta$ is orthogonal to",
    options={
        "the data vector y": (
            "Then $\\|y\\|^2$ would equal the residual's norm plus nothing. The residual is "
            "orthogonal to the column space; $y$ is generally not in it."
        ),
        "every column of X, ones included": (
            "$X^\\top(y - X\\hat\\beta) = 0$ is the normal equations. The fit is the orthogonal "
            "projection of $y$ onto the columns of $X$."
        ),
        "the x column only, not the column of ones": (
            "The normal equations hold row by row: $\\sum e_i = 0$ from the ones column is the "
            "first of them, and it is why the line passes through the mean point."
        ),
    },
    answer="every column of X, ones included",
    revisit="m07 §5",
)

SWAP = Question(
    prompt="You fit $y$ on $x$ (slope $b$) and $x$ on $y$ (slope $b'$). The product $b\\,b'$ is",
    options={
        "1, since one line is the other turned round": (
            "That holds only when every point is on the line. Each fit minimises a different "
            "distance (vertical or horizontal), so the lines differ."
        ),
        "r, the correlation coefficient": (
            "Each slope carries one factor of $r$: $b = r s_y/s_x$ and $b' = r s_x/s_y$, so the "
            "product has two."
        ),
        "r squared": (
            "$b = S_{xy}/S_{xx}$ and $b' = S_{xy}/S_{yy}$, so $b b' = S_{xy}^2/(S_{xx}S_{yy}) = r^2$. "
            "The two lines coincide only when $|r| = 1$."
        ),
    },
    answer="r squared",
    revisit="m07 §5",
)

SHARE = Question(
    prompt=(
        "In a sampled sensitivity study with independent inputs and a nearly linear response, "
        "what does $r^2$ of the output against one input estimate?"
    ),
    options={
        "The probability that the output is within tolerance": (
            "That is a count of samples inside the band, read off the output alone. $r^2$ is "
            "about how the output's variance divides among inputs."
        ),
        "That input's share of the output variance": (
            "With $y \\approx \\sum_i k_i x_i$ and independent inputs, "
            "$\\mathrm{Var}\\,y = \\sum_i k_i^2 \\sigma_i^2$ and $r_i^2 = k_i^2\\sigma_i^2/\\mathrm{Var}\\,y$."
        ),
        "The sensitivity of the output to that input": (
            "The sensitivity is the regression *slope* $k_i$, in output units per input unit. "
            "$r^2$ is dimensionless and also depends on the other inputs' scatter."
        ),
    },
    answer="That input's share of the output variance",
    revisit="m07 §6",
)

QUIZ = [RATE, DIMENSION, COVERAGE, CONTROL, SWAP, SHARE]
RECALL = [RATE, SEED, ANTITHETIC, ORTHOGONAL, DIMENSION]

BREAKS = [
    Breaks(
        1,
        "the $\\sigma/\\sqrt N$ rate",
        "independent samples from the right distribution, with finite variance",
        "with infinite variance (a heavy tail) the error falls slower than $N^{-1/2}$ and $s$ "
        "never settles; with correlated samples the true error is larger than $s/\\sqrt N$ says",
        "the order column of the convergence table should settle near 0.5, and $s$ should "
        "stop drifting as $N$ grows",
    ),
    Breaks(
        2,
        "Monte Carlo in many dimensions",
        "the integrand's standard deviation $\\sigma_d$ stays moderate as $d$ grows",
        "a product of many factors can have $\\sigma_d$ growing exponentially in $d$: the rate "
        "survives but the constant does not, and rare large values dominate",
        "report $s/\\sqrt N$ from the run itself; if $s$ is large against the mean, a better "
        "sampler is needed, not more dimensions of grid",
    ),
    Breaks(
        3,
        "the 95% interval",
        "$N$ is large enough that $\\bar X$ is close to normal and $s$ close to $\\sigma$",
        "at small $N$ or with a skewed or heavy-tailed output the coverage falls below 95% "
        "(81% for the exponential at $N = 5$ in §3)",
        "run a coverage experiment on a case with a known answer, or compare the bar across "
        "seeds",
    ),
    Breaks(
        4,
        "variance reduction",
        "the control is strongly correlated with $f$ and its mean is known exactly; for "
        "antithetic pairs, $f$ is monotone",
        "a weak correlation buys only $1/(1-\\rho^2)$, near 1; a control with an estimated mean "
        "brings that estimate's error with it; a symmetric $f$ makes antithetic pairs cost "
        "double",
        "measure the variance per evaluation of both estimators on a pilot run before "
        "committing to the long one",
    ),
    Breaks(
        5,
        "least squares",
        "the errors are independent with constant variance, and the model is linear in its "
        "parameters",
        "correlated or heteroscedastic errors make $s/\\sqrt{S_{xx}}$ too small; one "
        "high-leverage point can move the slope a long way",
        "plot the residuals against $x$ and in order; $X^\\top e = 0$ checks the arithmetic, "
        "never the model",
    ),
    Breaks(
        6,
        "a sampled sensitivity study",
        "the input distributions are right, independent, and the model holds over the whole "
        "sampled range",
        "a shared cause (one fixture drilling both pivots) correlates the inputs and the "
        "spread changes; outside the model's range the samples describe the model, not the car",
        "the $r^2$ shares should sum to near 1, and the sampled spread should match "
        "$\\sqrt{\\sum_i (k_i \\sigma_i)^2}$; if not, the response is non-linear or the inputs "
        "interact",
    ),
]

DERIVED = [
    Derivation(
        "§1 Monte Carlo integration and its rate",
        "Robert and Casella (2004), Monte Carlo Statistical Methods",
        "https://doi.org/10.1007/978-1-4757-4145-2",
        "the Monte Carlo estimator of an integral, its variance, and the central limit theorem "
        "behind the $\\sigma/\\sqrt N$ error.",
    ),
    Derivation(
        "§3 Error bars, coverage and seeds",
        "Robert and Casella (2004), Monte Carlo Statistical Methods",
        "https://doi.org/10.1007/978-1-4757-4145-2",
        "confidence intervals from the sample variance, and pseudo-random generators.",
    ),
    Derivation(
        "§4 Variance reduction",
        "Robert and Casella (2004), Monte Carlo Statistical Methods",
        "https://doi.org/10.1007/978-1-4757-4145-2",
        "antithetic variables and control variates, and the variance each leaves.",
    ),
    Derivation(
        "§5 Regression as averaging",
        "Trefethen and Bau (1997), Numerical Linear Algebra",
        "https://doi.org/10.1137/1.9780898719574",
        "least squares as an orthogonal projection, the normal equations, and why QR is "
        "preferred to forming $X^\\top X$.",
    ),
]
