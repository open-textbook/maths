"""When a method breaks: the assumption it leans on, how that fails, and how to tell.

Each note closes the section that teaches the method.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import marimo as mo


@dataclass(frozen=True)
class Breaks:
    """One method's failure mode.

    `section` is the notebook section number; `assumes` the assumption the result needs;
    `fails` what goes wrong when it does not hold; `check` how to detect it, ideally with
    something the notebook already computes.
    """

    section: int
    technique: str
    assumes: str
    fails: str
    check: str

    def __post_init__(self) -> None:
        for name in ("technique", "assumes", "fails", "check"):
            if not getattr(self, name).strip():
                raise ValueError(f"§{self.section} note needs a non-empty {name}")


def breaks(note: Breaks) -> Any:
    body = (
        f"**When {note.technique} breaks**\n\n"
        f"- **Assumes:** {note.assumes}\n"
        f"- **When it fails:** {note.fails}\n"
        f"- **Check:** {note.check}"
    )
    return mo.callout(mo.md(body), kind="warn")
