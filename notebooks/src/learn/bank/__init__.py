"""Question bank: one module per notebook (`m01.py` … for methods, `s01.py` … for the
suspension track), each with `QUIZ`, `RECALL`, `BREAKS` and `DERIVED`.

`QUIZ` closes its notebook. `RECALL` holds short retrieval items that later notebooks reuse
as a warm-up, one, two and four notebooks on, across both tracks in `ORDER`, so a method
comes back at expanding gaps and mixed with the others.
"""

from __future__ import annotations

from importlib import import_module

from learn.limits import Breaks
from learn.quiz import Question
from learn.reading import Derivation

ORDER = tuple(f"m{n:02d}" for n in range(1, 9)) + tuple(f"s{n:02d}" for n in range(1, 10))
GAPS = (1, 2, 4)


def _module(notebook: str):
    return import_module(f"learn.bank.{notebook}")


def available() -> list[str]:
    """Notebooks in `ORDER` whose bank module exists."""
    found = []
    for notebook in ORDER:
        try:
            _module(notebook)
        except ModuleNotFoundError:
            continue
        found.append(notebook)
    return found


def questions(notebook: str) -> list[Question]:
    return list(_module(notebook).QUIZ)


def recall(notebook: str) -> list[Question]:
    return list(_module(notebook).RECALL)


def derived(notebook: str) -> list[Derivation]:
    return list(_module(notebook).DERIVED)


def breaks(notebook: str, section: int) -> Breaks:
    (note,) = [b for b in _module(notebook).BREAKS if b.section == section]
    return note


def warmup(notebook: str, k: int = 3) -> list[Question]:
    """`k` recall items from the notebooks one, two and four back, rotated so repeats differ."""
    done = available()
    index = ORDER.index(notebook)
    sources = list(dict.fromkeys(ORDER[index - gap] for gap in GAPS if index - gap >= 0))
    pools = [recall(m) for m in sources if m in done]
    picked: list[Question] = []
    for round_ in range(max((len(p) for p in pools), default=0)):
        for pool in pools:
            item = pool[(index + round_) % len(pool)] if pool else None
            if item is not None and item not in picked and len(picked) < k:
                picked.append(item)
    return picked
