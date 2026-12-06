import ast
import re
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_IMPORT_ROOTS = {"marimo", "altair", "polars", "numpy", "scipy", "sympy", "learn", "open_textbook"}
WRITE_NAMES = ("write_", "sink_", "savefig", "to_csv", "to_json")
MAX_FUNCTION_LINES = 20

_LATEX_COMMANDS = (
    "mathrm|mathbb|mathcal|mathbf|text|operatorname|frac|sqrt|sum|prod|int|lim|sin|cos|tan|"
    "arcsin|arccos|arctan|log|ln|exp|min|max|arg|alpha|beta|gamma|delta|epsilon|varepsilon|"
    "zeta|eta|theta|vartheta|iota|kappa|lambda|mu|nu|xi|pi|rho|sigma|tau|upsilon|phi|varphi|"
    "chi|psi|omega|Gamma|Delta|Theta|Lambda|Xi|Pi|Sigma|Phi|Psi|Omega|ell|infty|partial|nabla|"
    "times|cdot|pm|mp|le|ge|leq|geq|neq|approx|sim|equiv|propto|to|mapsto|in|notin|subset|"
    "subseteq|cup|cap|forall|exists|lVert|rVert|lvert|rvert|langle|rangle|left|right|hat|bar|"
    "tilde|vec|dot|ddot|overline|underline|quad|qquad|dots|cdots|ldots|vdots|ddots"
)
_DOUBLE_BACKSLASH_LATEX = re.compile(rf"\\\\({_LATEX_COMMANDS})\b")
_ESCAPED_LATEX_CONTROL = re.compile(
    r"(\t(?:imes|heta|au|ext|o\b|an\b|ilde|riangle)"
    r"|\f(?:rac|orall)"
    r"|\x08(?:eta|ig|ar|oldsymbol|inom)"
    r"|\r(?:ho|ight|Vert|angle)"
    r"|\x07(?:lpha|pprox|rc|ngle)"
    r"|\x0b(?:ec|arepsilon|dots|ert))"
)
_INLINE_MATH = re.compile(r"(?<!\\)\$([^$\n]+?)(?<!\\)\$")
_SCI_NOTATION = re.compile(r"\d(?:\.\d+)?e[+-]\d+")


def notebooks() -> list[Path]:
    return sorted(path for folder in ("methods", "suspension") for path in (ROOT / folder).glob("[ms][0-9][0-9]_*.py"))


def notebook_id(path: Path) -> str:
    return path.name[:3]


def _is_cell(node: ast.FunctionDef) -> bool:
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if isinstance(target, ast.Attribute) and target.attr == "cell":
            return True
    return False


def _dotted(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dotted(node.value)}.{node.attr}"
    return ""


def _import_violation(module: str) -> list[str]:
    root = module.split(".")[0]
    if root in ALLOWED_IMPORT_ROOTS or root in sys.stdlib_module_names:
        return []
    return [f"unlisted import {module}"]


def _discarded_outputs(cell: ast.FunctionDef) -> list[str]:
    """marimo shows only a cell's last expression; an earlier bare mo.*/learn.* call is lost."""
    body = [stmt for stmt in cell.body if not isinstance(stmt, ast.Return)]
    found = []
    for stmt in body[:-1]:
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            name = _dotted(stmt.value.func)
            if name.split(".")[0] in ("mo", "learn") and name != "mo.stop":
                found.append(f"discarded output {name}() at line {stmt.lineno}")
    return found


def _call_violations(node: ast.Call) -> list[str]:
    name = _dotted(node.func)
    if name == "open":
        modes = [a.value for a in node.args[1:2] if isinstance(a, ast.Constant)]
        modes += [k.value.value for k in node.keywords if k.arg == "mode" and isinstance(k.value, ast.Constant)]
        if any(flag in str(m) for m in modes for flag in "wax+"):
            return ["open() for writing"]
    if name.rsplit(".", 1)[-1].startswith(WRITE_NAMES) or name.endswith(("write_text", "write_bytes")):
        return [f"write call {name}"]
    return []


def _typed_answer(node: ast.Call) -> list[str]:
    """A practice answer is computed from the question's values, never typed as its result."""
    if not _dotted(node.func).endswith("check"):
        return []
    found = []
    for keyword in node.keywords:
        value = keyword.value
        if isinstance(value, ast.UnaryOp):
            value = value.operand
        if keyword.arg == "answer" and isinstance(value, ast.Constant) and isinstance(value.value, (int, float)):
            found.append(f"typed answer {ast.unparse(keyword.value)} at line {keyword.lineno}")
    return found


def _latex_labels(node: ast.Call) -> list[str]:
    """Radio labels do not render LaTeX, so a Question's option keys must be plain text."""
    if not _dotted(node.func).endswith("Question"):
        return []
    options = [k.value for k in node.keywords if k.arg == "options" and isinstance(k.value, ast.Dict)]
    keys = [key.value for d in options for key in d.keys if isinstance(key, ast.Constant)]
    return [f"LaTeX in option label {key!r}" for key in keys if "$" in str(key) or "\\" in str(key)]


def _setting_dollars(node: ast.Call) -> list[str]:
    """learn.setting() wraps symbol and space cells in $...$, so callers pass bare LaTeX."""
    if not _dotted(node.func).endswith("setting"):
        return []
    found = []
    for arg in node.args[1:]:
        if isinstance(arg, ast.Tuple) and len(arg.elts) == 3:
            for idx, elt in enumerate(arg.elts[:2]):
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str) and "$" in elt.value:
                    found.append(f"setting() cell {idx} contains '$' at line {elt.lineno}: {elt.value!r}")
    return found


def _latex_string_violations(node: ast.Constant) -> list[str]:
    if not isinstance(node.value, str):
        return []
    val = node.value
    found = []
    for match in _DOUBLE_BACKSLASH_LATEX.finditer(val):
        found.append(f"double backslash LaTeX command {match.group(0)!r} at line {node.lineno}")
    for match in _ESCAPED_LATEX_CONTROL.finditer(val):
        found.append(f"accidental control escape {match.group(0)!r} at line {node.lineno} (missing raw string?)")
    clean = re.sub(r"```.*?```", "", val, flags=re.S)
    clean = re.sub(r"`[^`\n]+`", "", clean)
    clean = re.sub(r"\$\$.*?\$\$", "", clean, flags=re.S)
    for match in _INLINE_MATH.finditer(clean):
        if _SCI_NOTATION.search(match.group(1)):
            found.append(f"scientific notation in math mode ${match.group(1)}$ at line {node.lineno}")
    return found


def violations(source: str) -> list[str]:
    found: list[str] = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", SyntaxWarning)
        tree = ast.parse(source)
        compile(tree, "<notebook>", "exec")
    for warning in caught:
        found.append(f"SyntaxWarning at line {warning.lineno}: {warning.message}")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found += _import_violation(alias.name)
        elif isinstance(node, ast.ImportFrom):
            found += _import_violation(node.module or "")
        elif isinstance(node, ast.ClassDef):
            found.append(f"class {node.name}")
        elif isinstance(node, ast.FunctionDef) and _is_cell(node):
            found += _discarded_outputs(node)
        elif isinstance(node, ast.FunctionDef):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNCTION_LINES:
                found.append(f"function {node.name} has {length} lines")
        elif isinstance(node, ast.Call):
            found += _call_violations(node) + _latex_labels(node) + _setting_dollars(node) + _typed_answer(node)
        elif isinstance(node, ast.Constant):
            found += _latex_string_violations(node)
    return found
