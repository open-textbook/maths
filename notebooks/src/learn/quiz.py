"""Retrieval questions, predictions and checks for the maths notebooks.

Every widget asks first and explains after. The learner commits inside a form and sees
feedback only on submit: retrieving or predicting before looking is what the testing and
pretesting effects reward, and per-option feedback undoes the pull of a tempting wrong
option.
"""

from __future__ import annotations

import inspect
import random
import textwrap
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import marimo as mo

# Stated confidence, read as a probability of being right, so calibration can be scored.
CONFIDENCE: dict[str, float] = {"Guess": 0.5, "Fairly sure": 0.75, "Certain": 0.95}
CONFIDENT = 0.9


@dataclass(frozen=True)
class Question:
    """One multiple-choice item.

    `options` maps each option, written as plain text (radio labels do not render LaTeX),
    to why picking it is right or wrong. Wrong options should each name a real
    misconception, so the feedback for a wrong pick explains that misconception.
    `revisit` says where to look again, e.g. "02 §3".
    """

    prompt: str
    options: Mapping[str, str]
    answer: str
    revisit: str = ""

    def __post_init__(self) -> None:
        if self.answer not in self.options:
            raise ValueError(f"answer {self.answer!r} is not an option of {self.prompt!r}")
        if len(self.options) < 2:
            raise ValueError(f"{self.prompt!r} needs at least two options")

    def shuffled(self) -> list[str]:
        """Options in a fixed per-question order, so the answer's slot carries no cue."""
        order = list(self.options)
        random.Random(self.prompt).shuffle(order)
        return order


def _escaped(markdown: str) -> str:
    # batch() fills its slots with str.format, so literal braces (LaTeX) must be doubled
    return mo.md(markdown).text.replace("{", "{{").replace("}", "}}")


def quiz(
    questions: Sequence[Question], *, label: str = "Check answers", confidence: bool = True
) -> Any:
    """A form holding every question; its value is None until the learner submits."""
    html, elements = [], {}
    for i, question in enumerate(questions):
        elements[f"a{i}"] = mo.ui.radio(question.shuffled())
        html.append(_escaped(f"**{i + 1}.** {question.prompt}") + f"{{a{i}}}")
        if confidence:
            elements[f"c{i}"] = mo.ui.radio(
                list(CONFIDENCE), value="Fairly sure", inline=True, label="How sure?"
            )
            html.append(f"{{c{i}}}")
        html.append("<hr/>" if i < len(questions) - 1 else "")
    form = mo.Html("".join(html)).batch(**elements)
    return form.form(submit_button_label=label)


def _verdict(question: Question, pick: str | None) -> Any:
    if pick is None:
        return mo.callout(mo.md(f"_Not answered._ {question.options[question.answer]}"))
    if pick == question.answer:
        return mo.callout(mo.md(f"**Right: {pick}.** {question.options[pick]}"), kind="success")
    body = (
        f"**You picked: {pick}.** {question.options[pick]}\n\n"
        f"**Answer: {question.answer}.** {question.options[question.answer]}"
    )
    if question.revisit:
        body += f"\n\n_Revisit {question.revisit}._"
    return mo.callout(mo.md(body), kind="danger")


def _calibration(questions: Sequence[Question], answers: Mapping[str, Any]) -> str:
    stated, hits = [], []
    for i, question in enumerate(questions):
        if f"c{i}" in answers and answers.get(f"a{i}") is not None:
            stated.append(CONFIDENCE[answers[f"c{i}"]])
            hits.append(answers[f"a{i}"] == question.answer)
    if not stated:
        return ""
    brier = sum((p - h) ** 2 for p, h in zip(stated, hits, strict=True)) / len(stated)
    misses = sum(1 for p, h in zip(stated, hits, strict=True) if p >= CONFIDENT and not h)
    line = (
        f"Brier score of your confidence: **{brier:.3f}** (lower is better; "
        f"answering every item with _Guess_ scores 0.250)."
    )
    if misses:
        line += (
            f" **{misses} confident miss{'es' if misses > 1 else ''}**: these are the "
            "items most worth re-reading, because a belief you were sure of is now known wrong."
        )
    return line


def feedback(questions: Sequence[Question], answers: Mapping[str, Any] | None) -> Any:
    """Per-question explanations, the score and a calibration line, after submission."""
    if answers is None:
        return mo.callout(
            mo.md(
                "Answer every question, then press **Check answers**. Feedback waits until "
                "you commit: recalling before you look is what makes it stick."
            )
        )
    picks = [answers.get(f"a{i}") for i in range(len(questions))]
    score = sum(p == q.answer for p, q in zip(picks, questions, strict=True))
    head = mo.md(f"### {score} / {len(questions)}\n\n{_calibration(questions, answers)}")
    verdicts = [_verdict(q, p) for q, p in zip(questions, picks, strict=True)]
    return mo.vstack([head, *verdicts])


def predict(question: Question, *, label: str = "Lock in prediction") -> Any:
    """One question asked before a result is shown (predict, observe, explain)."""
    elements = {"a0": mo.ui.radio(question.shuffled())}
    html = _escaped(f"**Predict first.** {question.prompt}") + "{a0}"
    return mo.Html(html).batch(**elements).form(submit_button_label=label)


def reveal(question: Question, answers: Mapping[str, Any] | None, result: object) -> Any:
    """Hide `result` until a prediction is locked in, then show it with the explanation."""
    if answers is None or answers.get("a0") is None:
        return mo.callout(mo.md("Lock in a prediction above to see the result."), kind="info")
    return mo.vstack([_verdict(question, answers["a0"]), result])


def numeric(prompt: str, *, label: str = "Your answer", step: float = 0.001) -> Any:
    """A 'your turn' calculation the learner works out and types in."""
    html = _escaped(prompt) + "{x}"
    elements = {"x": mo.ui.number(step=step, label=label)}
    return mo.Html(html).batch(**elements).form(submit_button_label="Check")


def check(
    answers: Mapping[str, Any] | None, *, answer: float, tolerance: float, worked: str
) -> Any:
    """Mark a `numeric` form and always offer the worked solution after an attempt."""
    if answers is None or answers.get("x") is None:
        return mo.callout(mo.md("Work it out on paper or in a scratch cell, then check."))
    value = float(answers["x"])
    close = abs(value - answer) <= tolerance
    verdict = (
        mo.callout(mo.md(f"**Right:** {value:g} (exact {answer:.4g})."), kind="success")
        if close
        else mo.callout(
            mo.md(f"**Not quite:** {value:g}. Try again, or open the solution."), kind="warn"
        )
    )
    return mo.vstack([verdict, mo.accordion({"Worked solution": mo.md(worked)})])


def ordering(prompt: str, steps: Sequence[str]) -> Any:
    """A Parsons-style task: number the scrambled steps of an algorithm in order."""
    shown = list(steps)
    random.Random(prompt).shuffle(shown)
    positions = [str(n) for n in range(1, len(steps) + 1)]
    elements = {f"s{i}": mo.ui.dropdown(positions, label=step) for i, step in enumerate(shown)}
    html = _escaped(prompt) + "".join(f"<div>{{s{i}}}</div>" for i in range(len(shown)))
    return mo.Html(html).batch(**elements).form(submit_button_label="Check order")


def check_order(prompt: str, steps: Sequence[str], answers: Mapping[str, Any] | None) -> Any:
    """Mark an `ordering` form: which steps sit in the right place, then the true order."""
    if answers is None:
        return mo.callout(mo.md("Number every step, then press **Check order**."))
    shown = list(steps)
    random.Random(prompt).shuffle(shown)
    placed = {step: answers.get(f"s{i}") for i, step in enumerate(shown)}
    right = sum(placed[step] == str(n) for n, step in enumerate(steps, start=1))
    listing = "\n".join(f"{n}. {step}" for n, step in enumerate(steps, start=1))
    kind = "success" if right == len(steps) else "warn"
    return mo.callout(
        mo.md(f"**{right} / {len(steps)} in place.** The order:\n\n{listing}"), kind=kind
    )


def objectives(goals: Sequence[str], *, before: str = "") -> Any:
    """What the notebook teaches, stated up front so the learner knows what to attend to."""
    body = "**By the end you can:**\n\n" + "\n".join(f"- {g}" for g in goals)
    if before:
        body += f"\n\n**Assumes:** {before}"
    body += (
        "\n\n**How to use it:** predict before you reveal, commit before you check, and "
        "move the sliders until the equation's behaviour stops surprising you."
    )
    return mo.callout(mo.md(body), kind="info")


def takeaways(points: Sequence[str]) -> Any:
    """The few ideas worth keeping, restated at the end."""
    body = "**Keep these:**\n\n" + "\n".join(f"{n}. {p}" for n, p in enumerate(points, 1))
    return mo.callout(mo.md(body), kind="success")


REPO = Path(__file__).resolve().parents[3]


def _relative(path: str | Path) -> str:
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(REPO).as_posix()
    except ValueError:
        return resolved.name


def source(*objs: object, note: str = "") -> Any:
    """The code behind a method, folded away until wanted, with its file and line."""
    if not objs:
        raise ValueError("source() needs at least one object")
    items: dict[str, Any] = {}
    for obj in objs:
        name = obj.__name__ if inspect.ismodule(obj) else f"{obj.__module__}.{obj.__qualname__}"  # type: ignore[attr-defined]
        _, line = inspect.getsourcelines(obj)  # type: ignore[arg-type]
        where = f"{_relative(inspect.getsourcefile(obj) or '')}:{line}"  # type: ignore[arg-type]
        code = f"```python\n{textwrap.dedent(inspect.getsource(obj))}\n```"  # type: ignore[arg-type]
        items[f"source: {name} — {where}"] = mo.md(f"{note}\n\n{code}" if note and len(objs) == 1 else code)
    accordion = mo.accordion(items, multiple=len(objs) > 1)
    return mo.vstack([mo.md(note), accordion]) if note and len(objs) > 1 else accordion


def source_file(path: str, *, language: str = "rust", start: int = 1, end: int | None = None,
                note: str = "") -> Any:
    """Lines of a repository file (a Rust kernel, a model YAML), folded, read-only."""
    lines = (REPO / path).read_text(encoding="utf-8").splitlines()[start - 1 : end]
    code = f"```{language}\n" + "\n".join(lines) + "\n```"
    label = f"{path}:{start}" + (f"-{end}" if end else "")
    return mo.accordion({f"source: {label}": mo.md(f"{note}\n\n{code}" if note else code)})


def explain(prompt: str, model_answer: str) -> Any:
    """A self-explanation prompt with a model answer behind a fold."""
    return mo.vstack(
        [
            mo.md(f"**Explain it to yourself:** {prompt}"),
            mo.accordion({"Compare with a model answer": mo.md(model_answer)}),
        ]
    )
