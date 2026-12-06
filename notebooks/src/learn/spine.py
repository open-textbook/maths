"""The parts of a study notebook the quiz widgets do not cover.

A notebook follows one spine: the question, try first, warm-up, the idea, a worked example,
common errors, faded practice, mixed practice, a closed-book check, your connection, and the
answers folded at the end. These helpers are the pieces of that spine.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import marimo as mo


def question(text: str) -> Any:
    """The notebook's driving question, stated before anything is taught."""
    return mo.callout(mo.md(f"**The question.** {text}"), kind="neutral")


def setting(
    problem: str,
    *symbols: tuple[str, str, str],
    connects: str = "",
    notes: Mapping[str, str] | None = None,
) -> Any:
    """A section's problem stated formally, with every set, map and symbol it uses, up front.

    Each symbol is `(symbol, space, meaning)`: the first two are LaTeX without dollars, the
    meaning is Markdown and carries the units. A `|` would end a table cell: use `\\lvert`.
    Optional `connects` explains how the symbols hook together; optional `notes` maps short
    headings (Markdown/LaTeX allowed) to deeper per-symbol explanations, nested in a second fold.
    """
    if not problem.strip() or not symbols:
        raise ValueError("a setting needs a problem statement and at least one symbol")
    if any(len(row) != 3 or "|" in "".join(row) for row in symbols):
        raise ValueError("each symbol is (symbol, space, meaning), with no '|' in any cell")
    if not isinstance(connects, str):
        raise ValueError("connects must be a Markdown string")
    rows = "\n".join(f"| ${s}$ | ${space}$ | {meaning} |" for s, space, meaning in symbols)
    table = mo.md(f"**Problem.** {problem}\n\n| Symbol | In | Meaning |\n|:--|:--|:--|\n{rows}")
    folds: dict[str, Any] = {}
    if connects.strip():
        folds["How these symbols connect"] = mo.md(connects.strip())
    if notes is not None:
        if not notes or any(
            not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip()
            for k, v in notes.items()
        ):
            raise ValueError("notes must map non-empty headings to non-empty Markdown explanations")
        folds["Symbol-by-symbol notes"] = mo.accordion(
            {k.strip(): mo.md(v.strip()) for k, v in notes.items()},
            multiple=True,
        )
    body = mo.vstack([table, mo.accordion(folds, multiple=True)]) if folds else table
    return mo.accordion({"Setting: the problem, its sets and its symbols": body}, expanded=True)


def watch_out(error: str, contrast: str, check: str) -> Any:
    """A common error: state it, show the contrast with the right reasoning, give a check."""
    body = f"**Watch out.** {error}\n\n{contrast}\n\n**Check:** {check}"
    return mo.callout(mo.md(body), kind="warn")


def hint(*steps: str) -> Any:
    """Hints revealed one fold at a time, least help first."""
    return mo.accordion({f"Hint {n}": mo.md(step) for n, step in enumerate(steps, 1)})


def connection(prompt: str) -> Any:
    """Where the learner writes their own link to the idea; kept in the session only."""
    return mo.vstack(
        [
            mo.md(f"## Your connection\n\n{prompt}"),
            mo.ui.text_area(placeholder="Write it in your own words.", full_width=True, rows=4),
        ]
    )


def answers(items: Mapping[str, str]) -> Any:
    """Every practice answer in one fold at the end, never beside its question."""
    return mo.accordion({"Answers": mo.md("\n\n".join(f"**{k}.** {v}" for k, v in items.items()))})
