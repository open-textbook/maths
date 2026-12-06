"""Where each notebook's maths is derived, kept out of the main text.

The notebooks teach intuition and application; proofs and derivations live in the sources
listed here, shown in one fold at the end of each notebook.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import marimo as mo


@dataclass(frozen=True)
class Derivation:
    """One source that derives a technique the notebook uses.

    `section` names the notebook section ("§3 Proper scoring rules"), `cite` the source
    as author (year), title; `url` is a DOI or a free copy; `covers` says what is derived
    there, so the reader knows whether it answers their question before following it.
    """

    section: str
    cite: str
    url: str
    covers: str

    def __post_init__(self) -> None:
        if not self.url.startswith("https://"):
            raise ValueError(f"{self.cite!r} needs an https URL, got {self.url!r}")


def derivations(items: Sequence[Derivation]) -> Any:
    """A folded list of sources that derive the notebook's maths, grouped by section."""
    if not items:
        raise ValueError("derivations() needs at least one source")
    lines: list[str] = []
    seen: set[str] = set()
    for d in items:
        if d.section not in seen:
            seen.add(d.section)
            lines.append(f"\n**{d.section}**\n")
        lines.append(f"- [{d.cite}]({d.url}): {d.covers}")
    body = (
        "Optional. The notebook gives the intuition and the application; these sources "
        "give the full derivations and proofs.\n" + "\n".join(lines)
    )
    return mo.accordion({"Where the maths is derived": mo.md(body)})
