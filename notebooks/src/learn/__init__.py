"""Teaching widgets for the notebooks in `notebooks/`.

`quiz` asks first and explains after; `spine` holds the rest of a notebook's structure;
`bank` holds each notebook's end quiz, the recall items later notebooks reuse as warm-ups,
its "when it breaks" notes and its sources. Imports only marimo, so notebooks stay thin.
"""

from learn import bank, charts, corner
from learn.charts import style
from learn.figure import figure
from learn.limits import Breaks, breaks
from learn.quiz import (
    REPO,
    Question,
    check,
    check_order,
    explain,
    feedback,
    numeric,
    objectives,
    ordering,
    predict,
    quiz,
    reveal,
    source,
    source_file,
    takeaways,
)
from learn.reading import Derivation, derivations
from learn.spine import answers, connection, hint, question, setting, watch_out

__all__ = [
    "REPO", "Breaks", "Derivation", "Question", "answers", "bank", "breaks", "charts", "corner", "check",
    "check_order", "connection", "derivations", "explain", "feedback", "figure", "hint", "numeric",
    "objectives", "ordering", "predict", "question", "quiz", "reveal", "setting", "source",
    "source_file", "style", "takeaways", "watch_out",
]
