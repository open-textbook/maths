import ast
import warnings

import pytest

from tests.rules import ROOT, _latex_string_violations, notebooks, violations


def test_there_are_notebooks_to_check():
    assert notebooks()


@pytest.mark.parametrize("path", notebooks(), ids=lambda p: p.name)
def test_notebook_obeys_the_rules(path):
    assert violations(path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("path", sorted((ROOT / "src" / "learn" / "bank").glob("[ms]*.py")), ids=lambda p: p.name)
def test_bank_has_no_latex_escape_defects(path):
    source = path.read_text(encoding="utf-8")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", SyntaxWarning)
        tree = ast.parse(source)
        compile(tree, str(path), "exec")
    assert not caught, [f"line {w.lineno}: {w.message}" for w in caught]
    found = [v for node in ast.walk(tree) if isinstance(node, ast.Constant) for v in _latex_string_violations(node)]
    assert found == []


@pytest.mark.parametrize(
    "snippet",
    [
        "import requests",
        "import pandas as pd",
        "class Thing: pass",
        "open('x.txt', 'w')",
        "from pathlib import Path\nPath('x').write_text('y')",
        "fig.savefig('x.png')",
        "learn.Question(prompt='p', options={'once $h$ is small': 'why'}, answer='x')",
        "def long():\n" + "\n".join("    x = 1" for _ in range(25)),
        "@app.cell\ndef _(mo):\n    mo.md('a heading marimo never shows')\n    mo.vstack([])\n",
        r'x = r"double backslash $\\mathrm{wc}$"',
        'x = "$4 \\times 10^{-6}$"',
        'x = "$\\delta$ invalid escape"',
        'learn.setting("Find $x$.", ("$x$", "\\\\mathbb{R}", "stray dollar"))',
        'x = "error is $1.5e-06$"',
        "learn.check(faded.value, answer=2.715, tolerance=0.001)",
        "learn.check(faded.value, answer=-0.5)",
    ],
)
def test_rules_catch_each_violation(snippet):
    assert violations(snippet)


def test_rules_allow_the_intended_surface():
    ok = (
        "import marimo as mo\nimport numpy as np\nimport sympy as sp\nfrom scipy import linalg\n"
        "import learn\nfrom open_textbook import otkd\nopen('x.txt').read()\n"
        "learn.check(faded.value, answer=2.7195 + (2.7195 - 2.7240) / (2**1 - 1))\n"
        "@app.cell\ndef _():\n" + "\n".join("    y = 2" for _ in range(40))
    )
    assert violations(ok) == []


def test_rules_read_the_notebooks_folder():
    assert all(p.is_relative_to(ROOT) for p in notebooks())
