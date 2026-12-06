"""Each notebook carries the study spine, its bank entries line up, and it runs headless."""

import ast
import html as html_mod
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from learn import bank
from tests.rules import ROOT, notebook_id, notebooks

BOOKS = {notebook_id(p): p for p in notebooks()}
ALL = [(n, item) for n in bank.available() for item in bank.questions(n) + bank.recall(n)]

SPINE = (
    "learn.question(",
    "learn.objectives(",
    "learn.predict(",
    "learn.reveal(",
    "learn.watch_out(",
    "learn.hint(",
    "learn.numeric(",
    "learn.connection(",
    "learn.answers(",
    "learn.takeaways(",
)


def test_every_notebook_has_a_bank_module_and_every_module_a_notebook():
    assert set(BOOKS) == set(bank.available())


@pytest.mark.parametrize("n", sorted(BOOKS))
def test_notebook_carries_the_study_spine(n):
    text = BOOKS[n].read_text(encoding="utf-8")
    missing = [piece for piece in SPINE if piece not in text]
    assert not missing, f"{n} lacks {missing}"
    assert f'learn.bank.questions("{n}")' in text
    assert f'learn.bank.derived("{n}")' in text
    if bank.ORDER.index(n) > 0:
        assert f'learn.bank.warmup("{n}")' in text
    for ask, respond in (
        ("learn.predict(", "learn.reveal("),
        ("learn.numeric(", "learn.check("),
        ("learn.quiz(", "learn.feedback("),
        ("learn.ordering(", "learn.check_order("),
    ):
        assert text.count(ask) == text.count(respond), (
            f"{n}: {ask} ({text.count(ask)}) != {respond} ({text.count(respond)})"
        )


@pytest.mark.parametrize("n", sorted(BOOKS))
def test_bank_sizes(n):
    assert len(bank.questions(n)) >= 5, f"{n} quiz"
    assert len(bank.recall(n)) >= 3, f"{n} recall"
    assert bank.derived(n), f"{n} has no derivation sources"


@pytest.mark.parametrize(("n", "item"), ALL, ids=lambda x: str(x)[:40])
def test_every_option_explains_itself(n, item):
    assert len(item.options) >= 3
    assert all(len(why) > 20 for why in item.options.values())


@pytest.mark.parametrize("n", sorted(BOOKS))
def test_answers_are_not_cued_by_their_position(n):
    items = bank.questions(n) + bank.recall(n)
    slots = Counter(item.shuffled().index(item.answer) for item in items)
    assert max(slots.values()) <= 0.6 * len(items), f"{n}: reorder some options dicts; slots {dict(slots)}"


@pytest.mark.parametrize(("n", "item"), ALL, ids=lambda x: str(x)[:40])
def test_option_labels_are_plain_text(n, item):
    assert not [o for o in item.options if "$" in o or "\\" in o], "radio labels do not render LaTeX"


def test_warmup_draws_only_from_earlier_notebooks_without_repeats():
    done = bank.available()
    for n in done:
        items = bank.warmup(n)
        earlier = [x for m in bank.ORDER[: bank.ORDER.index(n)] if m in done for x in bank.recall(m)]
        assert all(x in earlier for x in items)
        assert len({x.prompt for x in items}) == len(items)
        if earlier:
            assert items, f"{n} has earlier notebooks but no warm-up"


def _sections(text):
    marks = list(re.finditer(r"^\s*## (\d+)\. ", text, flags=re.MULTILINE))
    ends = [m.start() for m in marks[1:]] + [len(text)]
    return {int(m.group(1)): text[m.start() : end] for m, end in zip(marks, ends, strict=True)}


@pytest.mark.parametrize("n", sorted(BOOKS))
def test_every_section_states_its_setting_before_it_asks_anything(n):
    text = BOOKS[n].read_text(encoding="utf-8")
    for k, body in _sections(text).items():
        start = body.find("learn.setting(")
        assert start >= 0, f"{n} §{k} has no learn.setting(...)"
        asks = [body.find(c) for c in ("learn.predict(", "learn.numeric(", "learn.reveal(")]
        assert all(i < 0 or start < i for i in asks), f"{n} §{k}: setting after a question"
    calls = [
        node
        for node in ast.walk(ast.parse(text))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "setting"
    ]
    assert len(calls) == len(_sections(text)), f"{n}: setting call count != section count"
    for call in calls:
        kw = {k.arg: k.value for k in call.keywords}
        assert "connects" in kw, f"{n} line {call.lineno}: learn.setting() lacks connects="
        assert isinstance(kw["connects"], ast.Constant) and str(kw["connects"].value).strip(), (
            f"{n} line {call.lineno}: connects= must be a non-empty string"
        )


@pytest.mark.parametrize("n", sorted(BOOKS))
def test_breaks_notes_and_sources_point_at_real_sections(n):
    text = BOOKS[n].read_text(encoding="utf-8")
    sections = _sections(text)
    noted = {b.section for b in bank._module(n).BREAKS}
    assert noted, f"{n} has no 'when it breaks' notes"
    assert noted <= set(sections), f"notes for missing sections {noted - set(sections)}"
    for k, body in sections.items():
        placed = f'learn.bank.breaks("{n}", {k})' in body
        assert placed == (k in noted), f"{n} §{k}: note placed {placed}"
    for d in bank.derived(n):
        number = re.match(r"§(\d+) ", d.section)
        assert number and int(number.group(1)) in sections, d.section


_RENDER_AUDIT = """
import html as html_mod, importlib, importlib.util, json, re, sys
from pathlib import Path
import marimo as mo
import learn

quiz_mod = importlib.import_module("learn.quiz")
learn.reveal = lambda q, a, r: mo.vstack([quiz_mod._verdict(q, q.answer), r])

path = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(path.stem, path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
outputs, _ = mod.app.run()

tex_items = []
issues = []

def scan_html(label, text):
    for m in re.finditer(r"<marimo-tex[^>]*>(.*?)</marimo-tex>", text, flags=re.S):
        raw = html_mod.unescape(m.group(1))
        if "<" in raw and ("marimo-" in raw or "span" in raw):
            continue
        display = raw.startswith("$$") or raw.startswith("\\\\[")
        tex = raw
        for left, right in (("$$", "$$"), ("$", "$"), ("\\\\[", "\\\\]"), ("\\\\(", "\\\\)")):
            if tex.startswith(left) and tex.endswith(right):
                tex = tex[len(left) : -len(right)]
                break
        if re.search(r"\\d(?:\\.\\d+)?e[+-]\\d+", tex):
            issues.append(f"{label}: scientific notation in math mode: {tex[:60]!r}")
        tex_items.append({"label": label, "display": display, "tex": tex})
    for m in re.finditer(r"data-labels='([^']+)'", text):
        try:
            labels = json.loads(html_mod.unescape(m.group(1)))
            for item in labels:
                if isinstance(item, str) and "<marimo-tex" in item:
                    scan_html(label + ":label", item)
        except Exception:
            pass

for i, out in enumerate(outputs):
    if out is None:
        continue
    rendered = (
        out.text
        if hasattr(out, "text") and isinstance(out.text, str)
        else (out._repr_html_() if hasattr(out, "_repr_html_") else "")
    )
    if not rendered:
        continue
    if "marimo-error" in rendered:
        issues.append(f"cell {i}: marimo-error in output")
    scan_html(f"cell{i}", rendered)
    stripped = re.sub(r"<(marimo-tex|code|pre|script|style)[^>]*>.*?</\\1>", "", rendered, flags=re.S)
    stripped = re.sub(r"<[^>]+>", " ", stripped)
    plain = html_mod.unescape(stripped)
    if "Traceback" in plain:
        issues.append(f"cell {i}: Traceback in output")
    if "$" in plain:
        for m in re.finditer(r".{0,25}\\$.{0,25}", plain):
            issues.append(f"cell {i}: stray '$' in rendered prose: {m.group(0).strip()!r}")

print(json.dumps({"tex": tex_items, "issues": issues}))
"""

_KATEX_CHECK = """
const fs = require('fs');
const katex = require('./node_modules/katex');
const items = JSON.parse(fs.readFileSync(0, 'utf8'));
const errs = [];
for (const item of items) {
  try {
    katex.renderToString(item.tex, { displayMode: item.display, throwOnError: true, strict: false });
  } catch (e) {
    errs.push(`${item.label}: ${e.message} | ${item.tex.slice(0, 80)}`);
  }
}
process.stdout.write(JSON.stringify(errs));
"""


def _check_katex(items: list[dict]) -> list[str]:
    repo = ROOT.parent
    assert (repo / "node_modules" / "katex").is_dir(), (
        "node_modules/katex is required to validate notebook maths; run npm install at repo root"
    )
    proc = subprocess.run(
        ["node", "-e", _KATEX_CHECK],
        cwd=repo,
        input=json.dumps(items),
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return json.loads(proc.stdout)


@pytest.mark.parametrize("n", sorted(BOOKS))
def test_notebook_runs_headless(n):
    run = subprocess.run(
        [sys.executable, "-c", _RENDER_AUDIT, str(BOOKS[n])],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert run.returncode == 0, run.stderr[-3000:]
    assert "Traceback" not in run.stderr, run.stderr[-3000:]
    report = json.loads(run.stdout.splitlines()[-1])
    assert not report["issues"], f"{n} render issues: {report['issues'][:10]}"
    assert report["tex"], f"{n} produced no rendered maths"
    katex_errors = _check_katex(report["tex"])
    assert not katex_errors, f"{n} KaTeX errors: {katex_errors[:10]}"


def test_bank_math_renders_in_katex():
    items = []
    for path in sorted((ROOT / "src" / "learn" / "bank").glob("[ms]*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and "$" in node.value:
                clean = re.sub(r"```.*?```", "", node.value, flags=re.S)
                clean = re.sub(r"`[^`\n]+`", "", clean)
                for match in re.finditer(r"\$\$(.*?)\$\$", clean, flags=re.S):
                    items.append({"label": f"{path.name}:{node.lineno}", "display": True, "tex": match.group(1)})
                no_disp = re.sub(r"\$\$.*?\$\$", "", clean, flags=re.S)
                for match in re.finditer(r"(?<!\\)\$([^$\n]+?)(?<!\\)\$", no_disp):
                    items.append({"label": f"{path.name}:{node.lineno}", "display": False, "tex": match.group(1)})
    assert items, "no bank math expressions found"
    katex_errors = _check_katex(items)
    assert not katex_errors, f"bank KaTeX errors: {katex_errors[:10]}"


def test_marimo_check_passes():
    run = subprocess.run(
        [sys.executable, "-m", "marimo", "check", *map(str, BOOKS.values())],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )
    assert run.returncode == 0 and not run.stdout.strip(), run.stdout + run.stderr


def _cited_urls() -> set[str]:
    books = ROOT.parent / "books"
    return {
        url
        for path in books.glob("*/sources.yaml")
        for url in re.findall(r"url:\s*(\S+)", path.read_text(encoding="utf-8"))
    }


@pytest.mark.parametrize("n", sorted(BOOKS))
def test_every_source_is_one_the_books_already_cite(n):
    cited = _cited_urls()
    unknown = [d.url for d in bank.derived(n) if d.url not in cited]
    assert not unknown, f"{n} cites URLs no books/*/sources.yaml has checked: {unknown}"
