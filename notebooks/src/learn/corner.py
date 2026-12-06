"""Where the suspension models and their committed results live, for the S track.

`example(name)` is a model directory otkd can load; `payload(name)` reads the result the book
ships for it (`out.js`, an ES module of `export const` blocks), so a notebook can show the
book's own numbers without re-solving.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from learn.quiz import REPO

EXAMPLES = REPO / "solvers" / "otkd" / "examples"
DATA = REPO / "books" / "maths-applied" / "docs" / "assets" / "data"
BUNDLE = DATA / "otkd" / "models"


def example(name: str) -> Path:
    path = EXAMPLES / name
    if not (path / "topology.yaml").is_file():
        raise FileNotFoundError(f"no otkd example {name!r} in {EXAMPLES}")
    return path


def read_payload(path: Path) -> dict:
    """The `export const NAME = …;` blocks of a payload module, as JSON values."""
    text = path.read_text(encoding="utf-8")
    blocks = {}
    for found in re.finditer(r"export const (\w+) = (.*?);\s*(?=export|\Z)", text, re.S):
        blocks[found.group(1)] = json.loads(re.sub(r",\s*([\]}])", r"\1", found.group(2)))
    return blocks


def payload(name: str) -> dict:
    """The book's committed payload for model `name`."""
    return read_payload(BUNDLE / name / "out.js")
