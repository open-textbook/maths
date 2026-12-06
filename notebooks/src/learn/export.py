"""Compile marimo study notebooks into native Open.Textbook Markdown pages.

The marimo `.py` files remain the single source of truth. This module runs a
notebook with lightweight shims on `marimo` and `learn` so prose (with raw
`$...$` / `$$...$$` preserved for build-time KaTeX), `learn.setting` tables,
paired interactive prompts (`predict`/`reveal`, `quiz`/`feedback`,
`numeric`/`check`, `ordering`/`check_order`), data tables, SVGs and static
Altair charts become native themed Markdown pages. Interactive slider cells are
replaced in place by `:::figure <slug>` directives backed by live JS/WASM
modules.

Usage:
    uv run --project notebooks python -m learn.export
    uv run --project notebooks python -m learn.export --check
    uv run --project notebooks python -m learn.export s09 m01
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import html as html_mod
import importlib
import importlib.util
import inspect
import json
import math
import re
import sys
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import marimo as mo
import numpy as np
import polars as pl

import learn
from learn.limits import Breaks
from learn.quiz import CONFIDENCE, REPO, Question
from learn.reading import Derivation

NOTEBOOKS_ROOT = REPO / "notebooks"


@dataclass(frozen=True)
class Target:
    """Where a notebook exports in the textbook tree."""

    id: str
    source: Path
    output: Path
    book: str
    title: str
    back_links: tuple[tuple[str, str], ...]
    chapter: int | None = None
    section: str | None = None
    deeper_slug: str | None = None


def _deeper_path(section: str, slug: str) -> Path:
    return (
        REPO
        / "books"
        / "maths-applied"
        / "docs"
        / "Chapter 1"
        / f"Section {section}"
        / "Deeper"
        / slug
        / "index.md"
    )


TARGETS: dict[str, Target] = {
    "m01": Target(
        id="m01",
        source=NOTEBOOKS_ROOT / "methods" / "m01_error_and_order.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "error" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Error, tolerance and order of convergence",
        back_links=(
            ("Error, and what a tolerance is", "../index.md"),
            ("Convergence, and how to measure it", "../../order/index.md"),
        ),
    ),
    "m02": Target(
        id="m02",
        source=NOTEBOOKS_ROOT / "methods" / "m02_root_finding.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "root" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Root finding",
        back_links=(
            ("Root finding", "../index.md"),
            ("Why Newton is fast, and when it is not", "../order-of-newton/index.md"),
        ),
    ),
    "m03": Target(
        id="m03",
        source=NOTEBOOKS_ROOT / "methods" / "m03_linear_systems.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "linear-system" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Linear systems and conditioning",
        back_links=(
            ("Linear system", "../index.md"),
            ("One matrix, two errors", "../conditioning/index.md"),
        ),
    ),
    "m04": Target(
        id="m04",
        source=NOTEBOOKS_ROOT / "methods" / "m04_optimisation.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "optimisation" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Optimisation and descent",
        back_links=(
            ("Optimisation", "../index.md"),
            ("A step has a direction and a length", "../descent/index.md"),
        ),
    ),
    "m05": Target(
        id="m05",
        source=NOTEBOOKS_ROOT / "methods" / "m05_eigenvalues.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "eigenvalue" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Eigenvalues",
        back_links=(
            ("Eigenvalues", "../index.md"),
            ("Finding a chosen eigenvalue", "../shift-and-invert/index.md"),
        ),
    ),
    "m06": Target(
        id="m06",
        source=NOTEBOOKS_ROOT / "methods" / "m06_equation_classes.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "reading-the-class" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Elliptic, parabolic, hyperbolic",
        back_links=(
            ("Reading the class off the equation", "../index.md"),
            ("Elliptic", "../../elliptic/index.md"),
            ("Parabolic", "../../parabolic/index.md"),
            ("Hyperbolic", "../../hyperbolic/index.md"),
        ),
    ),
    "m07": Target(
        id="m07",
        source=NOTEBOOKS_ROOT / "methods" / "m07_averaging_and_monte_carlo.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "averaging" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Averaging and Monte Carlo",
        back_links=(
            ("Averaging", "../index.md"),
            ("An average, and its error bar", "../error-bars/index.md"),
        ),
    ),
    "m08": Target(
        id="m08",
        source=NOTEBOOKS_ROOT / "methods" / "m08_choosing_the_class.py",
        output=REPO / "books" / "numerical-methods" / "docs" / "worked-case" / "study-notes" / "index.md",
        book="numerical-methods",
        title="Study notes: Choosing the class",
        back_links=(
            ("The same corner, five ways", "../index.md"),
            ("The class is a choice", "../../choosing-the-class/index.md"),
        ),
    ),
    "s01": Target(
        id="s01",
        source=NOTEBOOKS_ROOT / "suspension" / "s01_corner_as_a_model.py",
        output=_deeper_path("1.1", "corner-model-notes"),
        book="maths-applied",
        title="Study notes: The corner as a model",
        back_links=(("1.1 The question", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.1",
        deeper_slug="corner-model-notes",
    ),
    "s02": Target(
        id="s02",
        source=NOTEBOOKS_ROOT / "suspension" / "s02_one_rigid_triangle.py",
        output=_deeper_path("1.2", "rigid-triangle-notes"),
        book="maths-applied",
        title="Study notes: One rigid triangle",
        back_links=(("1.2 One rigid triangle", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.2",
        deeper_slug="rigid-triangle-notes",
    ),
    "s03": Target(
        id="s03",
        source=NOTEBOOKS_ROOT / "suspension" / "s03_two_legs_least_squares.py",
        output=_deeper_path("1.3", "two-legs-notes"),
        book="maths-applied",
        title="Study notes: Two legs, one contradiction",
        back_links=(("1.3 Two legs, one contradiction", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.3",
        deeper_slug="two-legs-notes",
    ),
    "s04": Target(
        id="s04",
        source=NOTEBOOKS_ROOT / "suspension" / "s04_the_redundancy_was_ours.py",
        output=_deeper_path("1.4", "redundancy-notes"),
        book="maths-applied",
        title="Study notes: The redundancy was ours",
        back_links=(("1.4 The redundancy was ours", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.4",
        deeper_slug="redundancy-notes",
    ),
    "s05": Target(
        id="s05",
        source=NOTEBOOKS_ROOT / "suspension" / "s05_sweeping_the_travel.py",
        output=_deeper_path("1.4", "sweeping-travel-notes"),
        book="maths-applied",
        title="Study notes: Sweeping the travel",
        back_links=(("1.4 The redundancy was ours", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.4",
        deeper_slug="sweeping-travel-notes",
    ),
    "s06": Target(
        id="s06",
        source=NOTEBOOKS_ROOT / "suspension" / "s06_bushes_are_not_rigid.py",
        output=_deeper_path("1.5", "bushes-notes"),
        book="maths-applied",
        title="Study notes: Bushes are not rigid",
        back_links=(("1.5 Bushes are not rigid", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.5",
        deeper_slug="bushes-notes",
    ),
    "s07": Target(
        id="s07",
        source=NOTEBOOKS_ROOT / "suspension" / "s07_mass_and_dampers.py",
        output=_deeper_path("1.6", "mass-dampers-notes"),
        book="maths-applied",
        title="Study notes: Mass and dampers",
        back_links=(("1.6 Mass and dampers", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.6",
        deeper_slug="mass-dampers-notes",
    ),
    "s08": Target(
        id="s08",
        source=NOTEBOOKS_ROOT / "suspension" / "s08_kernels_and_the_car.py",
        output=_deeper_path("1.7", "kernels-car-notes"),
        book="maths-applied",
        title="Study notes: Kernels and the car",
        back_links=(("1.7 The full vehicle", "../../Walkthrough/index.md"), ("Chapter 1 Review", "../../../Review/index.md")),
        chapter=1,
        section="1.7",
        deeper_slug="kernels-car-notes",
    ),
    "s09": Target(
        id="s09",
        source=NOTEBOOKS_ROOT / "suspension" / "s09_four_corners.py",
        output=_deeper_path("1.7", "four-corners-notes"),
        book="maths-applied",
        title="Study notes: Four corners, and the ground that moves",
        back_links=(
            ("1.7 The full vehicle", "../../Walkthrough/index.md"),
            ("Chapter 1 Review", "../../../Review/index.md"),
        ),
        chapter=1,
        section="1.7",
        deeper_slug="four-corners-notes",
    ),
}


@dataclass
class _Node:
    kind: str
    data: Any = None
    value: Any = None


@dataclass
class _Control:
    kind: str
    label: str
    value: Any
    selected_key: Any = None

    def hstack(self, **_kw: Any) -> "_Control":
        return self

    def vstack(self, **_kw: Any) -> "_Control":
        return self


def _stable_id(prefix: str, text: str) -> str:
    return f"{prefix}-{hashlib.sha256(text.encode('utf-8')).hexdigest()[:10]}"


def _esc_attr(obj: Any) -> str:
    return html_mod.escape(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), quote=True)


def _clean_md(text: str) -> str:
    return textwrap.dedent(text).strip()


def _inline_html_md(text: str) -> str:
    """Minimal safe Markdown -> HTML for summary labels and short inline strings."""
    escaped = html_mod.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"_([^_]+)_", r"<em>\1</em>", escaped)
    return escaped


def _details(summary: str, body: str, *, cls: str = "", open_default: bool = False) -> str:
    attrs = []
    if cls:
        attrs.append(f'class="{cls}"')
    attrs.append('markdown="1"')
    if open_default:
        attrs.append("open")
    attr_str = " ".join(attrs)
    return f"<details {attr_str}>\n<summary>{summary}</summary>\n\n{body.strip()}\n\n</details>"


def _fmt_cell(val: Any) -> str:
    if val is None:
        return "—"
    if isinstance(val, bool):
        return "yes" if val else "no"
    if isinstance(val, float):
        if math.isnan(val):
            return "—"
        if val != 0 and (abs(val) < 1e-4 or abs(val) >= 1e6):
            return f"{val:.3e}"
        return f"{val:g}"
    return str(val).replace("|", r"\|").replace("\n", " ")


def _render_table(rows: Sequence[Mapping[str, Any]]) -> str:
    if not rows:
        return ""
    cols = list(rows[0].keys())
    header = "| " + " | ".join(str(c) for c in cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    body = [
        "| " + " | ".join(_fmt_cell(row.get(c)) for c in cols) + " |"
        for row in rows
    ]
    return "\n".join([header, sep, *body])


def _render_categorical_svg(
    categories: list[str],
    values: list[float],
    *,
    horizontal: bool,
    cat_title: str,
    val_title: str,
    val_log: bool,
) -> str:
    """Render a nominal/ordinal Altair bar chart as themed inline SVG (`fig-*` / `text-*`)."""
    if not categories:
        return ""
    width = 560
    if horizontal:
        row_h = 24
        top, bottom = 22, 42
        max_lbl = max(len(c) for c in categories)
        left = min(220, max(96, 18 + 7 * max_lbl))
        right = 56
        height = max(140, top + bottom + row_h * len(categories))
        pw = width - left - right
        if val_log:
            pos = [v for v in values if v > 0]
            v0 = math.log10(min(pos)) - 0.2 if pos else -16.0
            v1 = math.log10(max(pos)) + 0.2 if pos else 0.0
            if v0 == v1:
                v0, v1 = v0 - 1.0, v1 + 1.0
            lo_x = left
            bar_x = lambda v: left + (math.log10(max(v, 10**v0)) - v0) / (v1 - v0) * pw
        else:
            vmin = min(0.0, min(values))
            vmax = max(0.0, max(values))
            if vmin == vmax:
                vmax = vmin + 1.0
            bar_x = lambda v: left + (v - vmin) / (vmax - vmin) * pw
            lo_x = bar_x(0.0)
        parts = [
            f'<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {width} {height}" role="img" '
            f'aria-label="{html_mod.escape(f"{val_title} by {cat_title}")}">'
        ]
        parts.append(
            f'<line x1="{lo_x:.1f}" y1="{top}" x2="{lo_x:.1f}" y2="{height - bottom}" '
            f'class="fig-grid" stroke-width="1.2"/>'
        )
        for i, (cat, val) in enumerate(zip(categories, values)):
            cy = top + i * row_h + row_h * 0.5
            x_end = bar_x(val)
            rx = min(lo_x, x_end)
            rw = max(2.0, abs(x_end - lo_x))
            lbl = cat if len(cat) <= 28 else cat[:27] + "…"
            parts.append(
                f'<text x="{left - 8}" y="{cy + 4:.1f}" text-anchor="end" '
                f'font-size="12" class="text-ink">{html_mod.escape(lbl)}</text>'
            )
            parts.append(
                f'<rect x="{rx:.1f}" y="{cy - 7:.1f}" width="{rw:.1f}" height="14" '
                f'rx="2" class="fig-accent" fill-opacity="0.78"/>'
            )
            val_txt = f"{val:.2e}" if (val != 0 and (abs(val) < 1e-3 or abs(val) >= 1e5)) else f"{val:.3g}"
            parts.append(
                f'<text x="{max(lo_x, x_end) + 5:.1f}" y="{cy + 4:.1f}" text-anchor="start" '
                f'font-size="11" class="text-ink">{html_mod.escape(val_txt)}</text>'
            )
        parts.append(
            f'<text x="{left + pw / 2:.1f}" y="{height - 10}" text-anchor="middle" '
            f'font-size="13" class="text-ink">{html_mod.escape(val_title)}</text>'
        )
        parts.append("</svg>")
        return f'<div class="nb-svg">\n{"".join(parts)}\n</div>'

    height = 260
    left, right, top, bottom = 74, 22, 24, 56
    pw, ph = width - left - right, height - top - bottom
    vmin = min(0.0, min(values))
    vmax = max(0.0, max(values))
    if vmin == vmax:
        vmax = vmin + 1.0
    sy = lambda v: top + (1.0 - (v - vmin) / (vmax - vmin)) * ph
    y0 = sy(0.0)
    parts = [
        f'<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{html_mod.escape(f"{val_title} by {cat_title}")}">'
    ]
    parts.append(
        f'<line x1="{left}" y1="{y0:.1f}" x2="{left + pw}" y2="{y0:.1f}" '
        f'class="fig-grid" stroke-width="1.2"/>'
    )
    step = pw / max(1, len(categories))
    bw = min(44.0, step * 0.62)
    for i, (cat, val) in enumerate(zip(categories, values)):
        cx = left + (i + 0.5) * step
        ye = sy(val)
        ry = min(y0, ye)
        rh = max(2.0, abs(ye - y0))
        parts.append(
            f'<rect x="{cx - bw / 2:.1f}" y="{ry:.1f}" width="{bw:.1f}" height="{rh:.1f}" '
            f'rx="2" class="fig-accent" fill-opacity="0.78"/>'
        )
        lbl = cat if len(cat) <= 14 else cat[:13] + "…"
        parts.append(
            f'<text x="{cx:.1f}" y="{top + ph + 18}" text-anchor="middle" '
            f'font-size="12" class="text-ink">{html_mod.escape(lbl)}</text>'
        )
    parts.append(
        f'<text x="{left + pw / 2:.1f}" y="{height - 8}" text-anchor="middle" '
        f'font-size="13" class="text-ink">{html_mod.escape(cat_title)}</text>'
    )
    parts.append(
        f'<text x="18" y="{top + ph / 2:.1f}" text-anchor="middle" font-size="13" '
        f'class="text-ink" transform="rotate(-90 18 {top + ph / 2:.1f})">'
        f"{html_mod.escape(val_title)}</text>"
    )
    parts.append("</svg>")
    return f'<div class="nb-svg">\n{"".join(parts)}\n</div>'


def _to_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _render_altair_svg(chart: Any) -> str:
    """Render a static Vega-Lite / Altair line/point/rule/bar chart as themed inline SVG.

    Uses only the textbook's `fig-*` and `text-*` CSS classes (zero hardcoded colours),
    so it follows every theme bundle and light/dark scheme cleanly with scripting off.
    """
    spec = chart.to_dict()
    if "hconcat" in spec or "vconcat" in spec:
        subs = spec.get("hconcat") or spec.get("vconcat") or []
        datasets = spec.get("datasets", {})
        rendered = []
        for sub in subs:
            merged = dict(sub)
            if datasets and "datasets" not in merged:
                merged["datasets"] = datasets
            rendered.append(_render_altair_spec(merged))
        return "\n\n".join(r for r in rendered if r.strip())
    return _render_altair_spec(spec)


def _render_altair_spec(spec: dict[str, Any]) -> str:
    datasets = spec.get("datasets", {})
    data_name = spec.get("data", {}).get("name")
    layers = spec.get("layer") or [spec]

    series_map: dict[str, list[tuple[float, float]]] = {}
    vrules: list[tuple[float, str]] = []
    cat_pairs: list[tuple[str, float]] = []
    cat_horizontal = False
    x_title, y_title = "", ""
    x_log = y_log = x_rev = False

    def resolve_rows(layer: dict) -> list[dict]:
        name = layer.get("data", {}).get("name") or data_name
        if name and name in datasets:
            return datasets[name]
        return layer.get("data", {}).get("values", [])

    for layer in layers:
        enc = layer.get("encoding", {})
        mark = layer.get("mark")
        mark_type = mark["type"] if isinstance(mark, dict) else str(mark or "line")
        x_enc = enc.get("x", {})
        y_enc = enc.get("y", {})
        c_enc = enc.get("color", {})
        x_field = x_enc.get("field")
        y_field = y_enc.get("field")
        c_field = c_enc.get("field")
        if x_enc.get("title"):
            x_title = str(x_enc["title"])
        elif x_field and not x_title:
            x_title = str(x_field)
        if y_enc.get("title"):
            y_title = str(y_enc["title"])
        elif y_field and not y_title:
            y_title = str(y_field)
        if x_enc.get("scale", {}).get("type") == "log":
            x_log = True
        if x_enc.get("scale", {}).get("reverse"):
            x_rev = True
        if y_enc.get("scale", {}).get("type") == "log":
            y_log = True

        rows = resolve_rows(layer)
        if mark_type == "rule" and x_field and not y_field:
            for row in rows:
                xf = _to_float(row.get(x_field))
                if xf is not None:
                    lbl = str(row.get(c_field, "")) if c_field else ""
                    vrules.append((xf, lbl))
            continue

        if not x_field or not y_field:
            continue

        x_type = x_enc.get("type", "")
        y_type = y_enc.get("type", "")
        if x_type in ("nominal", "ordinal") or y_type in ("nominal", "ordinal"):
            if y_type in ("nominal", "ordinal"):
                cat_horizontal = True
                for row in rows:
                    val = _to_float(row.get(x_field))
                    if val is not None and row.get(y_field) is not None:
                        cat_pairs.append((str(row[y_field]), val))
            else:
                cat_horizontal = False
                for row in rows:
                    val = _to_float(row.get(y_field))
                    if val is not None and row.get(x_field) is not None:
                        cat_pairs.append((str(row[x_field]), val))
            continue

        for row in rows:
            xv, yv = row.get(x_field), row.get(y_field)
            xf, yf = _to_float(xv), _to_float(yv)
            if xf is None and yf is not None and xv is not None:
                cat_horizontal = False
                cat_pairs.append((str(xv), yf))
                continue
            if yf is None and xf is not None and yv is not None:
                cat_horizontal = True
                cat_pairs.append((str(yv), xf))
                continue
            if xf is None or yf is None:
                continue
            if (x_log and xf <= 0) or (y_log and yf <= 0):
                continue
            key = str(row.get(c_field, "series")) if c_field else "series"
            series_map.setdefault(key, []).append((xf, yf))

    if cat_pairs and not series_map:
        agg: dict[str, float] = {}
        for k, v in cat_pairs:
            agg[k] = v
        return _render_categorical_svg(
            list(agg.keys()),
            list(agg.values()),
            horizontal=cat_horizontal,
            cat_title=y_title if cat_horizontal else x_title,
            val_title=x_title if cat_horizontal else y_title,
            val_log=x_log if cat_horizontal else y_log,
        )

    all_pts = [pt for pts in series_map.values() for pt in pts]
    if not all_pts:
        return ""

    tx = (lambda v: math.log10(v)) if x_log else (lambda v: v)
    ty = (lambda v: math.log10(v)) if y_log else (lambda v: v)
    xs = [tx(p[0]) for p in all_pts] + [tx(r[0]) for r in vrules if not x_log or r[0] > 0]
    ys = [ty(p[1]) for p in all_pts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    if x0 == x1:
        x0, x1 = x0 - 1.0, x1 + 1.0
    if y0 == y1:
        y0, y1 = y0 - 1.0, y1 + 1.0
    ypad = 0.06 * (y1 - y0)
    y0 -= ypad
    y1 += ypad

    width, height = 560, 290
    left, right, top, bottom = 74, 22, 34, 48
    pw, ph = width - left - right, height - top - bottom

    def sx(v: float) -> float:
        u = (tx(v) - x0) / (x1 - x0)
        if x_rev:
            u = 1.0 - u
        return left + u * pw

    def sy(v: float) -> float:
        u = (ty(v) - y0) / (y1 - y0)
        return top + (1.0 - u) * ph

    def fmt_tick(v: float, is_log: bool) -> str:
        if is_log:
            exp = round(v)
            sup = str(exp).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
            return f"10{sup}"
        return f"{v:.3g}"

    parts = [
        f'<svg class="nb-chart" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{html_mod.escape(f"{y_title} against {x_title}")}">'
    ]

    # Grid and axes
    xticks = (
        list(range(math.ceil(x0), math.floor(x1) + 1))
        if x_log
        else [x0 + i * (x1 - x0) / 4 for i in range(5)]
    )
    if x_log and len(xticks) > 6:
        step = max(1, math.ceil(len(xticks) / 5))
        xticks = xticks[::step]
    yticks = (
        list(range(math.ceil(y0), math.floor(y1) + 1))
        if y_log
        else [y0 + i * (y1 - y0) / 4 for i in range(5)]
    )
    if y_log and len(yticks) > 6:
        step = max(1, math.ceil(len(yticks) / 5))
        yticks = yticks[::step]

    for tv in xticks:
        px = sx(10**tv if x_log else tv)
        parts.append(
            f'<line x1="{px:.1f}" y1="{top}" x2="{px:.1f}" y2="{top + ph}" '
            f'class="fig-grid" stroke-opacity="0.35" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{px:.1f}" y="{top + ph + 18}" text-anchor="middle" '
            f'font-size="13" class="text-ink">{html_mod.escape(fmt_tick(tv, x_log))}</text>'
        )
    for tv in yticks:
        py = sy(10**tv if y_log else tv)
        parts.append(
            f'<line x1="{left}" y1="{py:.1f}" x2="{left + pw}" y2="{py:.1f}" '
            f'class="fig-grid" stroke-opacity="0.35" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left - 8}" y="{py + 4:.1f}" text-anchor="end" '
            f'font-size="13" class="text-ink">{html_mod.escape(fmt_tick(tv, y_log))}</text>'
        )

    # Vertical reference rules
    for xv, _lbl in vrules:
        if x_log and xv <= 0:
            continue
        px = sx(xv)
        parts.append(
            f'<line x1="{px:.1f}" y1="{top}" x2="{px:.1f}" y2="{top + ph}" '
            f'class="fig-grid" stroke-dasharray="4 4" stroke-width="1.3"/>'
        )

    # Series polylines (distinguished by class + dash pattern, never colour alone)
    styles = (
        ("fig-line", ""),
        ("fig-warn", ' stroke-dasharray="6 3"'),
        ("fig-good", ' stroke-dasharray="2 3"'),
    )
    legend_x = left
    for idx, (name, pts) in enumerate(series_map.items()):
        cls, dash = styles[idx % len(styles)]
        pts_sorted = sorted(pts, key=lambda p: p[0], reverse=x_rev)
        d = " ".join(f"{sx(px):.1f},{sy(py):.1f}" for px, py in pts_sorted)
        parts.append(
            f'<polyline points="{d}" fill="none" class="{cls}" '
            f'style="fill:none" stroke-width="2.2"{dash}/>'
        )
        if len(series_map) > 1:
            parts.append(
                f'<line x1="{legend_x}" y1="16" x2="{legend_x + 22}" y2="16" '
                f'class="{cls}" style="fill:none" stroke-width="2.4"{dash}/>'
            )
            parts.append(
                f'<text x="{legend_x + 28}" y="20" font-size="13" class="text-ink">'
                f"{html_mod.escape(name)}</text>"
            )
            legend_x += 38 + 8 * len(name)

    parts.append(
        f'<text x="{left + pw / 2:.1f}" y="{height - 8}" text-anchor="middle" '
        f'font-size="14" class="text-ink">{html_mod.escape(x_title)}</text>'
    )
    parts.append(
        f'<text x="18" y="{top + ph / 2:.1f}" text-anchor="middle" font-size="14" '
        f'class="text-ink" transform="rotate(-90 18 {top + ph / 2:.1f})">'
        f"{html_mod.escape(y_title)}</text>"
    )
    parts.append("</svg>")
    return f'<div class="nb-svg">\n{"".join(parts)}\n</div>'


class _Collector:
    """Collects structured nodes from a single notebook run with shimmed `mo` and `learn`."""

    def __init__(self, target: Target) -> None:
        self.target = target
        self.reveals: dict[int, Any] = {}
        self.checks: dict[int, dict[str, Any]] = {}
        self.order_checks: dict[tuple[str, tuple[str, ...]], bool] = {}
        self.placed_figures: set[str] = set()
        self.controls: list[_Control] = []

    def render_obj(self, obj: Any) -> str:
        if obj is None:
            return ""
        if isinstance(obj, str):
            return _clean_md(obj)
        if isinstance(obj, _Control):
            return ""
        if isinstance(obj, _Node):
            return self._render_node(obj)
        if isinstance(obj, pl.DataFrame):
            return _render_table(obj.to_dicts())
        if hasattr(obj, "to_dict") and type(obj).__module__.startswith("altair"):
            return _render_altair_svg(obj)
        return ""

    def _render_node(self, node: _Node) -> str:
        k, d = node.kind, node.data
        if k == "md":
            return _clean_md(d)
        if k == "figure":
            return f":::figure {d}"
        if k == "html":
            raw = str(d).strip()
            if raw.startswith("<svg"):
                return f'<div class="nb-svg">\n{raw}\n</div>'
            return raw
        if k == "vstack":
            parts = [self.render_obj(child) for child in d]
            return "\n\n".join(p for p in parts if p.strip())
        if k == "table":
            return _render_table(d)
        if k == "question":
            return f"> **The question.** {d}"
        if k == "objectives":
            lines = ["**By the end you can:**", ""]
            lines += [f"- {g}" for g in d["goals"]]
            if d["before"]:
                lines += ["", f"**Assumes:** {d['before']}"]
            lines += [
                "",
                "**How to use it:** predict before you reveal, commit before you check, and "
                "move the controls until the equation's behaviour stops surprising you.",
            ]
            body = "\n".join(f"> {line}" if line else ">" for line in lines)
            return body
        if k == "setting":
            rows = "\n".join(f"| ${s}$ | ${sp}$ | {m} |" for s, sp, m in d["symbols"])
            parts = [f"**Problem.** {d['problem']}\n\n| Symbol | In | Meaning |\n|:--|:--|:--|\n{rows}"]
            if d["connects"].strip():
                parts.append(_details("How these symbols connect", d["connects"].strip(), cls="nb-fold"))
            if d["notes"]:
                note_blocks = [
                    _details(_inline_html_md(heading.strip()), body.strip(), cls="nb-fold")
                    for heading, body in d["notes"].items()
                ]
                parts.append(
                    _details("Symbol-by-symbol notes", "\n\n".join(note_blocks), cls="nb-fold")
                )
            return _details(
                "Setting: the problem, its sets and its symbols",
                "\n\n".join(parts),
                cls="nb-setting",
                open_default=True,
            )
        if k == "watch_out":
            return (
                f"> **Watch out.** {d['error']}\n>\n"
                f"> {d['contrast']}\n>\n"
                f"> **Check:** {d['check']}"
            )
        if k == "hint":
            return "\n\n".join(
                _details(f"Hint {i}", step, cls="nb-hint")
                for i, step in enumerate(d, 1)
            )
        if k == "breaks":
            b: Breaks = d
            body = (
                f"- **Assumes:** {b.assumes}\n"
                f"- **When it fails:** {b.fails}\n"
                f"- **Check:** {b.check}"
            )
            return _details(f"When {b.technique} breaks", body, cls="nb-breaks")
        if k == "takeaways":
            lines = ["> **Keep these:**", ">"]
            lines += [f"> {i}. {p}" for i, p in enumerate(d, 1)]
            return "\n".join(lines)
        if k == "connection":
            return (
                f"## Your connection\n\n{d}\n\n"
                '<div class="nb-connection" data-nb-widget="connection">\n'
                '  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)\n'
                '    <textarea rows="3"></textarea>\n'
                "  </label>\n"
                "</div>"
            )
        if k == "answers":
            body = "\n\n".join(f"**{key}.** {val}" for key, val in d.items())
            return _details("Answers", body, cls="nb-answers")
        if k == "derivations":
            lines: list[str] = []
            seen: set[str] = set()
            for item in d:
                if item.section not in seen:
                    seen.add(item.section)
                    lines.append(f"\n**{item.section}**\n")
                lines.append(f"- [{item.cite}]({item.url}): {item.covers}")
            body = (
                "Optional. These notes give the intuition and application; the sources below "
                "give the full derivations and proofs.\n" + "\n".join(lines)
            )
            return _details("Where the maths is derived", body, cls="nb-derivations")
        if k == "explain":
            return (
                f"**Explain it to yourself:** {d['prompt']}\n\n"
                + _details("Compare with a model answer", d["model_answer"], cls="nb-fold")
            )
        if k == "source":
            return "\n\n".join(
                _details(label, body, cls="nb-source") for label, body in d
            )
        if k == "predict":
            q: Question = d["question"]
            return self._render_predict(q, d["label"])
        if k == "reveal":
            q = d["question"]
            result_md = self.render_obj(d["result"])
            return self._render_reveal(q, result_md)
        if k == "quiz":
            return self._render_quiz(d["questions"], d["label"], d["confidence"])
        if k == "feedback":
            return ""
        if k == "numeric":
            return self._render_numeric(node)
        if k == "check":
            return ""
        if k == "ordering":
            return self._render_ordering(d["prompt"], d["steps"])
        if k == "check_order":
            return ""
        return ""

    def _render_predict(self, q: Question, label: str) -> str:
        qid = _stable_id("pred", q.prompt)
        opts = q.shuffled()
        ans_idx = opts.index(q.answer)
        payload = {"id": qid, "answer": ans_idx, "revisit": q.revisit}
        radios = "\n".join(
            f'  <label class="nb-option"><input type="radio" name="{qid}" value="{i}">'
            f"<span>{html_mod.escape(opt)}</span></label>"
            for i, opt in enumerate(opts)
        )
        whys = "\n".join(
            f'<div class="nb-why" data-nb-opt="{i}" hidden markdown="1">\n\n'
            f"{q.options[opt]}\n\n</div>"
            for i, opt in enumerate(opts)
        )
        fallback = f"**Answer: {q.answer}.** {q.options[q.answer]}"
        return (
            f'<div class="nb-widget nb-predict" data-nb-widget="predict" '
            f'data-nb-target="{qid}" data-nb-payload="{_esc_attr(payload)}" markdown="1">\n\n'
            f"**Predict first.** {q.prompt}\n\n"
            f'<fieldset class="nb-options">\n<legend class="sr-only">Choose a prediction</legend>\n'
            f"{radios}\n</fieldset>\n"
            f'<button type="button" class="nb-btn" data-nb-action="predict">{html_mod.escape(label)}</button>\n'
            f'<div class="nb-verdict" aria-live="polite"></div>\n\n'
            f"{whys}\n\n"
            + _details("Check answer (without scripting)", fallback, cls="nb-js-fallback")
            + "\n\n</div>"
        )

    def _render_reveal(self, q: Question, result_md: str) -> str:
        qid = _stable_id("pred", q.prompt)
        return (
            f'<div class="nb-reveal-wrap" data-nb-reveal-for="{qid}" markdown="1">\n\n'
            + _details("Reveal result (lock in your prediction above first)", result_md, cls="nb-reveal")
            + "\n\n</div>"
        )

    def _render_quiz(self, questions: Sequence[Question], label: str, confidence: bool) -> str:
        quiz_id = _stable_id("quiz", "|".join(q.prompt for q in questions))
        q_meta = []
        items_md = []
        fallback_lines = []
        for idx, q in enumerate(questions):
            opts = q.shuffled()
            ans_idx = opts.index(q.answer)
            q_meta.append({"answer": ans_idx, "revisit": q.revisit})
            name = f"{quiz_id}-q{idx}"
            radios = "\n".join(
                f'  <label class="nb-option"><input type="radio" name="{name}" value="{i}">'
                f"<span>{html_mod.escape(opt)}</span></label>"
                for i, opt in enumerate(opts)
            )
            whys = "\n".join(
                f'<div class="nb-why" data-nb-opt="{i}" hidden markdown="1">\n\n'
                f"{q.options[opt]}\n\n</div>"
                for i, opt in enumerate(opts)
            )
            conf_html = ""
            if confidence:
                cname = f"{quiz_id}-c{idx}"
                cradios = "".join(
                    f'<label class="nb-conf-opt"><input type="radio" name="{cname}" '
                    f'value="{html_mod.escape(c, quote=True)}"'
                    f'{" checked" if c == "Fairly sure" else ""}>'
                    f"<span>{html_mod.escape(c)}</span></label>"
                    for c in CONFIDENCE
                )
                conf_html = (
                    f'<div class="nb-confidence"><span class="nb-conf-label">How sure?</span>'
                    f"{cradios}</div>"
                )
            items_md.append(
                f'<div class="nb-quiz-item" data-nb-index="{idx}" markdown="1">\n\n'
                f"**{idx + 1}.** {q.prompt}\n\n"
                f'<fieldset class="nb-options">\n<legend class="sr-only">Question {idx + 1}</legend>\n'
                f"{radios}\n</fieldset>\n{conf_html}\n\n{whys}\n\n</div>"
            )
            fallback_lines.append(f"**{idx + 1}. {q.answer}.** {q.options[q.answer]}")

        payload = {"confidence": confidence, "levels": CONFIDENCE, "questions": q_meta}
        return (
            f'<div class="nb-widget nb-quiz" data-nb-widget="quiz" '
            f'data-nb-payload="{_esc_attr(payload)}" markdown="1">\n\n'
            + "\n\n".join(items_md)
            + f'\n\n<button type="button" class="nb-btn" data-nb-action="quiz">{html_mod.escape(label)}</button>\n'
            + '<div class="nb-verdict" aria-live="polite"></div>\n\n'
            + _details("Show answers and explanations", "\n\n".join(fallback_lines), cls="nb-js-fallback")
            + "\n\n</div>"
        )

    def _render_numeric(self, node: _Node) -> str:
        chk = self.checks.get(id(node))
        d = node.data
        answer = chk["answer"] if chk else 0.0
        tol = chk["tolerance"] if chk else 0.01
        worked = chk["worked"] if chk else ""
        payload = {"answer": float(answer), "tolerance": float(tol)}
        return (
            f'<div class="nb-widget nb-numeric" data-nb-widget="numeric" '
            f'data-nb-payload="{_esc_attr(payload)}" markdown="1">\n\n'
            f"{d['prompt']}\n\n"
            f'<div class="nb-numeric-row">'
            f'<label class="nb-inline-label">{html_mod.escape(d["label"])} '
            f'<input type="number" step="{d["step"]}" inputmode="decimal"></label>'
            f'<button type="button" class="nb-btn" data-nb-action="numeric">Check</button>'
            f"</div>\n"
            f'<div class="nb-verdict" aria-live="polite"></div>\n\n'
            + _details("Worked solution", worked, cls="nb-fold")
            + "\n\n</div>"
        )

    def _render_ordering(self, prompt: str, steps: Sequence[str]) -> str:
        import random

        shown = list(steps)
        random.Random(prompt).shuffle(shown)
        payload = {"steps": list(steps), "shown": shown}
        options_html = '<option value="">—</option>' + "".join(
            f'<option value="{n}">{n}</option>' for n in range(1, len(steps) + 1)
        )
        rows = "\n".join(
            f'  <label class="nb-order-row">'
            f'<select data-nb-order-pos="{i}">{options_html}</select>'
            f"<span>{html_mod.escape(step)}</span></label>"
            for i, step in enumerate(shown)
        )
        listing = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
        return (
            f'<div class="nb-widget nb-ordering" data-nb-widget="ordering" '
            f'data-nb-payload="{_esc_attr(payload)}" markdown="1">\n\n'
            f"{prompt}\n\n"
            f'<div class="nb-order-list">\n{rows}\n</div>\n'
            f'<button type="button" class="nb-btn" data-nb-action="ordering">Check order</button>\n'
            f'<div class="nb-verdict" aria-live="polite"></div>\n\n'
            + _details("Show true order", listing, cls="nb-js-fallback")
            + "\n\n</div>"
        )


def _source_hash(target: Target) -> str:
    """Deterministic digest of everything that defines a compiled study-notes page."""
    h = hashlib.sha256()
    learn_dir = NOTEBOOKS_ROOT / "src" / "learn"
    inputs = [
        target.source,
        learn_dir / "export.py",
        learn_dir / "figure.py",
        *sorted((learn_dir / "bank").glob("*.py")),
    ]
    for path in inputs:
        if path.is_file():
            h.update(path.relative_to(REPO).as_posix().encode("utf-8"))
            h.update(b"\0")
            h.update(path.read_bytes())
            h.update(b"\0")
    return h.hexdigest()[:16]


def _structural_signature(markdown: str) -> str:
    """CPU-independent structural projection for ``learn.export --check``.

    Notebooks solve ill-conditioned systems (kappa up to 1e19) and ODE
    projections near machine epsilon, where OpenBLAS/LAPACK SIMD kernels differ
    by 1 ULP across Intel Xeon and AMD EPYC CI runners. Comparing the front
    matter (which includes ``source_hash``) plus every heading, figure
    directive, widget kind, chart title, and fold summary catches every real
    source or structure drift while remaining deterministic across CPUs.
    """
    lines = markdown.splitlines()
    out: list[str] = []
    idx = 0
    if lines and lines[0] == "---":
        out.append(lines[0])
        idx = 1
        while idx < len(lines):
            out.append(lines[idx])
            if lines[idx] == "---":
                idx += 1
                break
            idx += 1
    for line in lines[idx:]:
        stripped = line.strip()
        if re.match(r"^#{1,6}\s+", stripped) or stripped.startswith(":::figure "):
            out.append(stripped)
            continue
        if "data-nb-widget=" in stripped:
            m = re.search(r'data-nb-widget="([^"]+)"', stripped)
            if m:
                out.append(f"widget:{m.group(1)}")
        if "<svg " in stripped and 'class="nb-chart"' in stripped:
            m = re.search(r'aria-label="([^"]*)"', stripped)
            out.append(f"chart:{m.group(1) if m else ''}")
        if stripped.startswith("<summary>") and stripped.endswith("</summary>"):
            out.append(stripped)
    return "\n".join(out) + "\n"


def export_notebook(target: Target) -> str:
    """Execute one notebook under the export shim and return its compiled Markdown."""
    collector = _Collector(target)

    # Save originals so export leaves marimo/learn untouched for callers and tests.
    saved_mo = {
        name: getattr(mo, name)
        for name in ("md", "Html", "vstack", "hstack", "callout", "accordion")
    }
    saved_ui = {
        name: getattr(mo.ui, name)
        for name in (
            "table", "slider", "radio", "dropdown", "checkbox", "switch", "number",
            "dictionary", "run_button",
        )
    }
    saved_learn = {
        name: getattr(learn, name)
        for name in (
            "question", "objectives", "setting", "watch_out", "hint", "predict", "reveal",
            "quiz", "feedback", "numeric", "check", "ordering", "check_order", "breaks",
            "takeaways", "connection", "answers", "derivations", "explain", "source",
            "source_file", "figure",
        )
    }

    def make_control(kind: str):
        def _ctrl(*args: Any, **kwargs: Any) -> _Control:
            label = str(kwargs.get("label", ""))
            value = kwargs.get("value")
            selected_key = value
            if kind in ("radio", "dropdown"):
                opts = args[0] if args else kwargs.get("options", [])
                if isinstance(opts, Mapping):
                    key = value if value is not None else next(iter(opts), None)
                    selected_key = key
                    value = opts[key] if key in opts else key
                elif value is None:
                    value = next(iter(opts)) if opts else None
                    selected_key = value
            elif value is None:
                if kind == "slider":
                    steps = kwargs.get("steps")
                    value = steps[0] if steps else (args[0] if args else 0)
                elif kind in ("checkbox", "switch", "run_button"):
                    value = False
                elif kind == "number":
                    value = args[0] if args else kwargs.get("start", 0)
            ctrl = _Control(kind=kind, label=label, value=value, selected_key=selected_key)
            collector.controls.append(ctrl)
            return ctrl

        return _ctrl

    try:
        learn._EXPORTING = True  # type: ignore[attr-defined]
        mo.md = lambda text: _Node("md", text)  # type: ignore[assignment]
        mo.Html = lambda text: _Node("html", text)  # type: ignore[assignment]
        mo.vstack = lambda items, **_kw: _Node("vstack", list(items))  # type: ignore[assignment]
        mo.hstack = lambda items, **_kw: _Node("vstack", list(items))  # type: ignore[assignment]
        mo.callout = lambda body, **_kw: body  # type: ignore[assignment]
        mo.accordion = lambda items, **_kw: _Node(  # type: ignore[assignment]
            "vstack",
            [_Node("md", _details(k, collector.render_obj(v), cls="nb-fold")) for k, v in items.items()],
        )
        mo.ui.table = lambda data, **_kw: _Node(  # type: ignore[assignment]
            "table", data.to_dicts() if isinstance(data, pl.DataFrame) else list(data)
        )
        for ui_name in ("slider", "radio", "dropdown", "checkbox", "switch", "number", "run_button"):
            setattr(mo.ui, ui_name, make_control(ui_name))
        mo.ui.dictionary = lambda mapping, **_kw: _Control(  # type: ignore[assignment]
            kind="dictionary",
            label="",
            value={k: getattr(v, "value", v) for k, v in mapping.items()},
        )

        learn.question = lambda text: _Node("question", text)  # type: ignore[assignment]
        learn.objectives = lambda goals, *, before="": _Node("objectives", {"goals": list(goals), "before": before})  # type: ignore[assignment]
        learn.setting = lambda problem, *symbols, connects="", notes=None: _Node(  # type: ignore[assignment]
            "setting", {"problem": problem, "symbols": list(symbols), "connects": connects, "notes": notes}
        )
        learn.watch_out = lambda error, contrast, check: _Node("watch_out", {"error": error, "contrast": contrast, "check": check})  # type: ignore[assignment]
        learn.hint = lambda *steps: _Node("hint", list(steps))  # type: ignore[assignment]
        learn.breaks = lambda b: _Node("breaks", b)  # type: ignore[assignment]
        learn.takeaways = lambda pts: _Node("takeaways", list(pts))  # type: ignore[assignment]
        learn.connection = lambda prompt: _Node("connection", prompt)  # type: ignore[assignment]
        learn.answers = lambda items: _Node("answers", dict(items))  # type: ignore[assignment]
        learn.derivations = lambda items: _Node("derivations", list(items))  # type: ignore[assignment]
        learn.explain = lambda prompt, model_answer: _Node("explain", {"prompt": prompt, "model_answer": model_answer})  # type: ignore[assignment]
        learn.figure = lambda slug, **_kw: _Node("figure", slug)  # type: ignore[assignment]

        def _predict(q: Question, *, label: str = "Lock in prediction") -> _Node:
            return _Node("predict", {"question": q, "label": label}, value={"a0": q.answer})

        def _reveal(q: Question, answers: Any, result: Any) -> _Node:
            return _Node("reveal", {"question": q, "result": result})

        def _quiz(questions: Sequence[Question], *, label: str = "Check answers", confidence: bool = True) -> _Node:
            return _Node("quiz", {"questions": list(questions), "label": label, "confidence": confidence}, value=None)

        def _feedback(questions: Sequence[Question], answers: Any) -> _Node:
            return _Node("feedback", {"questions": list(questions)})

        def _numeric(prompt: str, *, label: str = "Your answer", step: float = 0.001) -> _Node:
            node = _Node("numeric", {"prompt": prompt, "label": label, "step": step})
            node.value = {"__node_id__": id(node)}
            return node

        def _check(answers: Any, *, answer: float, tolerance: float, worked: str) -> _Node:
            if isinstance(answers, Mapping) and "__node_id__" in answers:
                collector.checks[answers["__node_id__"]] = {
                    "answer": float(answer),
                    "tolerance": float(tolerance),
                    "worked": worked,
                }
            return _Node("check", None)

        def _ordering(prompt: str, steps: Sequence[str]) -> _Node:
            return _Node("ordering", {"prompt": prompt, "steps": list(steps)}, value=None)

        def _check_order(prompt: str, steps: Sequence[str], answers: Any) -> _Node:
            collector.order_checks[(prompt, tuple(steps))] = True
            return _Node("check_order", None)

        def _source(*objs: object, note: str = "") -> _Node:
            items = []
            for obj in objs:
                name = obj.__name__ if inspect.ismodule(obj) else f"{obj.__module__}.{obj.__qualname__}"  # type: ignore[attr-defined]
                _, line = inspect.getsourcelines(obj)  # type: ignore[arg-type]
                src_file = inspect.getsourcefile(obj) or ""  # type: ignore[arg-type]
                rel = Path(src_file).resolve().relative_to(REPO).as_posix()
                code = f"```python\n{textwrap.dedent(inspect.getsource(obj)).rstrip()}\n```"  # type: ignore[arg-type]
                body = f"{note}\n\n{code}" if note and len(objs) == 1 else code
                items.append((f"source: `{name}` — `{rel}:{line}`", body))
            return _Node("source", items)

        def _source_file(
            path: str, *, language: str = "rust", start: int = 1, end: int | None = None, note: str = ""
        ) -> _Node:
            lines = (REPO / path).read_text(encoding="utf-8").splitlines()[start - 1 : end]
            code = f"```{language}\n" + "\n".join(lines) + "\n```"
            label = f"source: {path}:{start}" + (f"-{end}" if end else "")
            body = f"{note}\n\n{code}" if note else code
            return _Node("source", [(label, body)])

        learn.predict = _predict  # type: ignore[assignment]
        learn.reveal = _reveal  # type: ignore[assignment]
        learn.quiz = _quiz  # type: ignore[assignment]
        learn.feedback = _feedback  # type: ignore[assignment]
        learn.numeric = _numeric  # type: ignore[assignment]
        learn.check = _check  # type: ignore[assignment]
        learn.ordering = _ordering  # type: ignore[assignment]
        learn.check_order = _check_order  # type: ignore[assignment]
        learn.source = _source  # type: ignore[assignment]
        learn.source_file = _source_file  # type: ignore[assignment]

        spec = importlib.util.spec_from_file_location(f"export_{target.id}", target.source)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        outputs, _defs = mod.app.run()

        rendered_blocks: list[str] = []
        for out in outputs:
            text = collector.render_obj(out)
            if text.strip():
                rendered_blocks.append(text.strip())
    finally:
        learn._EXPORTING = False  # type: ignore[attr-defined]
        for name, fn in saved_mo.items():
            setattr(mo, name, fn)
        for name, fn in saved_ui.items():
            setattr(mo.ui, name, fn)
        for name, fn in saved_learn.items():
            setattr(learn, name, fn)

    rel_source = target.source.relative_to(REPO).as_posix()
    fm = [
        "---",
        f'title: "{target.title}"',
        "kind: study-notes",
        f"generated_from: {rel_source}",
        f"source_hash: {_source_hash(target)}",
    ]
    if target.chapter is not None:
        fm.append(f"chapter: {target.chapter}")
    if target.section is not None:
        fm.append(f'section: "{target.section}"')
    fm.append("---")

    back = " · ".join(f"[{label}]({href})" for label, href in target.back_links)
    footer = (
        f"---\n\n*Compiled from `{rel_source}` — run locally with "
        f"`cd notebooks && uv run marimo edit {target.source.relative_to(NOTEBOOKS_ROOT).as_posix()}` "
        f"for live Python scratch cells.*\n\n**Back to the book:** {back}\n"
    )
    body = "\n\n".join(["\n".join(fm), ":::figure study-notes", *rendered_blocks, footer])
    body = _mark_markdown_tables(body)
    return body.rstrip() + "\n"


_TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$")


def _mark_markdown_tables(markdown: str) -> str:
    """Prepend `<!-- table:cards -->` to Markdown pipe tables outside code fences.

    `textbook.pipeline.wrap_tables` turns marked tables into `.table--cards`, which
    reflow cleanly as stacked key/value records on narrow (320-480 px) screens.
    """
    lines = markdown.splitlines()
    out: list[str] = []
    in_fence = False
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append(line)
            i += 1
            continue
        if (
            not in_fence
            and i + 1 < len(lines)
            and "|" in line
            and _TABLE_SEP_RE.match(lines[i + 1])
        ):
            # Look back past blank lines to avoid duplicating the marker.
            j = len(out) - 1
            while j >= 0 and not out[j].strip():
                j -= 1
            if j < 0 or out[j].strip() != "<!-- table:cards -->":
                if out and out[-1].strip():
                    out.append("")
                out.append("<!-- table:cards -->")
                out.append("")
        out.append(line)
        i += 1
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile study notebooks into textbook Markdown.")
    parser.add_argument("ids", nargs="*", help="notebook ids to export (default: all configured)")
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if source_hash or page structure drifted from fresh export",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="with --check, require byte-for-byte identity (single-CPU exact check)",
    )
    args = parser.parse_args(argv)

    selected = [TARGETS[i] for i in (args.ids or sorted(TARGETS))]
    drift: list[tuple[str, str, str]] = []
    for target in selected:
        rendered = export_notebook(target)
        if args.check:
            current = target.output.read_text(encoding="utf-8") if target.output.is_file() else ""
            lhs = current if args.strict else _structural_signature(current)
            rhs = rendered if args.strict else _structural_signature(rendered)
            if lhs != rhs:
                drift.append((str(target.output.relative_to(REPO)), lhs, rhs))
        else:
            target.output.parent.mkdir(parents=True, exist_ok=True)
            target.output.write_text(rendered, encoding="utf-8")
            print(f"wrote {target.output.relative_to(REPO)} ({len(rendered):,} bytes)")

    if drift:
        print("learn.export: compiled notebook pages out of sync:", file=sys.stderr)
        for path, current, rendered in drift:
            print(f"  {path}", file=sys.stderr)
            diff_lines = list(
                difflib.unified_diff(
                    current.splitlines(),
                    rendered.splitlines(),
                    fromfile=f"disk:{path}",
                    tofile=f"export:{path}",
                    n=1,
                    lineterm="",
                )
            )
            for line in diff_lines[:40]:
                print(f"    {line}", file=sys.stderr)
        print("Run: uv run --project notebooks python -m learn.export", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
