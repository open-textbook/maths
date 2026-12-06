# notebooks/ — marimo notebooks for learning the methods and the solver

For the maintainer's own study, not the reader of the books: the textbook voice rules (reading
age, `cannot`, tier words) do not apply; UK English and the global no-comments rule do.

```bash
cd notebooks && uv sync
uv run marimo edit methods/                 # open a track
uv run python -m pytest -q -n 4             # rules, bank, spine, every notebook headless
```

A separate uv project, so marimo and SciPy stay out of the site's toolchain; otkd is an
editable path dependency, so a notebook always runs the solver as it is on this branch.

## Layout

- `methods/mNN_<slug>.py`: the M track, following `books/numerical-methods`.
- `suspension/sNN_<slug>.py`: the S track, following `books/maths-applied` Chapter 1 and otkd.
- `src/learn/`: the widgets (`quiz.py`, `spine.py`, `limits.py`, `reading.py`, `charts.py`).
- `src/learn/bank/<id>.py`: one per notebook, with `QUIZ` (≥5), `RECALL` (≥3), `BREAKS`,
  `DERIVED`. Warm-ups draw `RECALL` from one, two and four notebooks back in `bank.ORDER`
  (M then S), so methods return inside the suspension track.

## The spine every notebook follows (enforced in `notebooks/tests/test_notebooks.py`)

1. Title, `learn.question(...)`, `learn.objectives(..., before=...)`.
2. Try first: one `learn.predict(...)` on the driving question, revealed where it is answered.
3. Warm-up: `learn.quiz(learn.bank.warmup("<id>"))` + `learn.feedback`, except the first.
4. Numbered sections `## 1. …`, each opening with
   `learn.setting(problem, *symbols, connects=..., notes=...)`: the section's problem stated
   formally (given …, find … such that …) and every set, map and symbol it uses, with units,
   before any prediction or practice. Every section passes `connects` (a nested fold explaining
   how the spaces, maps, unknowns and units link together) and, where symbols are composite,
   non-obvious or easily confused, `notes` (a second nested fold with per-symbol folds). A
   setting defines and links notation; it never states a result a later prediction asks for.
   Then a concrete case, every formula derived in a line or two, one interactive control the
   learner moves, a predict → reveal where the result is surprising, `learn.source(...)` or
   `learn.source_file(...)` when real code implements it. Each section that teaches a method
   closes with `learn.breaks(learn.bank.breaks("<id>", k))`.
5. At least one `learn.watch_out(error, contrast, check)`.
6. Practice: three `learn.numeric` + `learn.check` items, faded (steps partly filled; with
   `learn.hint`; bare). `check`'s `answer=` is **computed in the cell** from the question's own
   values, never typed as the result: a bare number there fails `tests/rules.py`.
7. Mixed practice: a method-choice question or `learn.ordering` that mixes earlier notebooks.
8. `learn.quiz(learn.bank.questions("<id>"))`, then feedback, `learn.takeaways`,
   `learn.connection`, `learn.answers` (all practice answers, folded), and
   `learn.derivations(learn.bank.derived("<id>"))`.

## Rules (enforced)

- Imports: stdlib, `marimo`, `numpy`, `scipy`, `sympy`, `altair`, `polars`, `learn`,
  `open_textbook`. No writes, no classes, helpers ≤ 20 lines; logic that grows goes in `learn`.
- marimo shows only a cell's last expression: an earlier bare `mo.*`/`learn.*` call is lost.
- Option labels are plain text (radio labels do not render LaTeX); put maths in the prompt
  and the explanations. Each option's explanation names the misconception it catches.
- The answer's shuffled slot must not cue it: if the slot test fails, reorder an options dict.
- Every `Derivation.url` must already appear in a `books/*/sources.yaml` (those were resolved
  and title-checked). Cite a section or chapter only if you have checked it.
- Every number stated in prose is either computed in the notebook or checked by code before
  it is written down.
- Keep a notebook under about ten seconds headless; cache anything slower with
  `mo.persistent_cache` (otkd's `check`/`compile` take 15–30 s).

## Checking a notebook looks right

The tests prove it runs, not that it reads well, and an export hides everything behind a
prediction. Review a copy with every reveal forced open:

```bash
sed 's/^    import learn$/    import learn\n    learn.reveal = lambda q, a, r: r/' \
    methods/m01_error_and_order.py > /tmp/m01_open.py
uv run marimo export html --no-include-code /tmp/m01_open.py -o /tmp/m01.html
```

Find the repository with `learn.REPO`, never relative to the notebook, so a copy still runs.
Look for: a raw `$…$` or a number in maths mode (`5.0e − 06`); a wrapped Markdown line that
starts with `0.` or `-` and became a list; long floats in a table; a log axis with exact zeros;
and, most often, **the answer printed above its own prediction** (a formula, a table column,
or a sentence that settles it). Everything that answers a prediction goes inside its reveal.
