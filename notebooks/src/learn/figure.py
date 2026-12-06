"""Mount textbook `kit.js` / WebAssembly figure modules directly inside marimo notebooks.

One `.js` module is the single source of truth for both environments:

- Inside `marimo edit` / `marimo run` (and `marimo export html`), `learn.figure(slug)`
  bundles the figure and its relative ES module imports (`./kit.js`, `./kit/*.js`, and
  any `otkd` `kernel.js` with embedded WASM) into a self-contained `mo.iframe(...)`
  with an inline `<script type="importmap">`.
- During `learn.export`, `learn.figure(slug)` is shimmed to emit `:::figure <slug>` so
  the compiled textbook page mounts the exact same `.js` module natively.
"""

from __future__ import annotations

import base64
import html as html_mod
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import marimo as mo

from learn.quiz import REPO

SHARED_FIGURES = REPO / "assets" / "figures"

# Matches ES static import/export specifiers: `from "./..."`, `from '../...'`, or bare `import "./..."`.
_ESM_SPEC_RE = re.compile(
    r"""(?P<prefix>\b(?:from|import)\s*)(?P<quote>['"])(?P<spec>\.\.?/[^'"]+)(?P=quote)"""
)

_IFRAME_CSS = """
:root {
  color-scheme: light dark;
  --tb-paper: #faf9f6;
  --tb-ink: #1e1c1a;
  --tb-ink-soft: #5c5750;
  --tb-rule: #d9d4cb;
  --tb-radius: 6px;
  --tb-fig-accent: #1d5b8c;
  --tb-fig-warn: #b44318;
  --tb-fig-good: #256f42;
  --tb-fig-grid: #8c857b;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-scheme="light"]) {
    --tb-paper: #1c1b19;
    --tb-ink: #ece8e0;
    --tb-ink-soft: #b3aca2;
    --tb-rule: #3a3733;
    --tb-fig-accent: #6eb5ea;
    --tb-fig-warn: #f08a5d;
    --tb-fig-good: #6ec98f;
    --tb-fig-grid: #7a746c;
  }
}
:root[data-scheme="dark"] {
  --tb-paper: #1c1b19;
  --tb-ink: #ece8e0;
  --tb-ink-soft: #b3aca2;
  --tb-rule: #3a3733;
  --tb-fig-accent: #6eb5ea;
  --tb-fig-warn: #f08a5d;
  --tb-fig-good: #6ec98f;
  --tb-fig-grid: #7a746c;
}
html, body {
  margin: 0;
  padding: 0;
  background: transparent;
  color: var(--tb-ink);
  font: 15px/1.5 system-ui, -apple-system, sans-serif;
}
maths-figure {
  display: block;
  box-sizing: border-box;
  width: 100%;
  max-width: 46rem;
  padding: 0.9rem 1rem;
  border: 1px solid var(--tb-rule);
  border-radius: var(--tb-radius);
  background: color-mix(in srgb, var(--tb-paper) 96%, var(--tb-ink) 4%);
}
maths-figure svg { display: block; max-width: 100%; height: auto; }
maths-figure .fig-controls { max-width: 100%; overflow-x: auto; }
maths-figure .fig-control { margin-right: 0.9rem; }
maths-figure select,
maths-figure input:not([type="range"]):not([type="checkbox"]):not([type="radio"]),
maths-figure button {
  font: inherit;
  color: var(--tb-ink);
  background-color: var(--tb-paper);
  border: 1px solid var(--tb-rule);
  border-radius: var(--tb-radius);
  padding: 0.15rem 0.4rem;
}
maths-figure input[type="range"],
maths-figure input[type="checkbox"],
maths-figure input[type="radio"] {
  accent-color: var(--tb-fig-accent);
  vertical-align: middle;
}
maths-figure label { color: var(--tb-ink); }
maths-figure .caption { font-size: 0.9rem; color: var(--tb-ink-soft); }
.fig-accent { fill: var(--tb-fig-accent); stroke: var(--tb-fig-accent); color: var(--tb-fig-accent); }
.fig-warn { fill: var(--tb-fig-warn); stroke: var(--tb-fig-warn); color: var(--tb-fig-warn); }
.fig-good { fill: var(--tb-fig-good); stroke: var(--tb-fig-good); color: var(--tb-fig-good); }
.fig-ink { fill: currentColor; stroke: currentColor; }
.fig-grid { fill: none; stroke: var(--tb-fig-grid); }
.fig-line { fill: none; stroke: var(--tb-fig-accent); stroke-width: 2; }
.text-accent { color: var(--tb-fig-accent); fill: currentColor; }
.text-warn { color: var(--tb-fig-warn); fill: currentColor; }
.text-good { color: var(--tb-fig-good); fill: currentColor; }
.text-ink { color: var(--tb-ink); fill: currentColor; }
""".strip()


@lru_cache(maxsize=64)
def find_figure(slug: str) -> Path:
    """Locate `<slug>.js` in `books/*/docs/assets/figures/` or `assets/figures/`."""
    matches = sorted((REPO / "books").glob(f"*/docs/assets/figures/{slug}.js"))
    shared = SHARED_FIGURES / f"{slug}.js"
    if shared.is_file():
        matches.append(shared)
    if not matches:
        raise FileNotFoundError(f"learn.figure: no figure module found for slug {slug!r}")
    if len(matches) > 1:
        rels = [p.relative_to(REPO).as_posix() for p in matches]
        raise ValueError(f"learn.figure: ambiguous slug {slug!r}: {rels}")
    return matches[0].resolve()


def _resolve_import(importer: Path, spec: str) -> Path:
    """Resolve a relative ES import from `importer`, falling back to shared `assets/figures/`."""
    direct = (importer.parent / spec).resolve()
    if direct.is_file():
        return direct
    shared = (SHARED_FIGURES / spec).resolve()
    if shared.is_file():
        return shared
    raise FileNotFoundError(
        f"learn.figure: cannot resolve import {spec!r} from {importer.relative_to(REPO)}"
    )


def _virtual_spec(path: Path) -> str:
    return "@ot/" + path.resolve().relative_to(REPO.resolve()).as_posix()


def _data_url(js_source: str) -> str:
    encoded = base64.b64encode(js_source.encode("utf-8")).decode("ascii")
    return f"data:text/javascript;base64,{encoded}"


@lru_cache(maxsize=64)
def _bundle_importmap(entry: Path) -> tuple[str, dict[str, str]]:
    """Collect `entry` and its relative ES module graph into an importmap of data URLs."""
    imports: dict[str, str] = {}
    queue: list[Path] = [entry.resolve()]
    visited: set[Path] = set()

    while queue:
        current = queue.pop()
        if current in visited:
            continue
        visited.add(current)
        source = current.read_text(encoding="utf-8")

        def rewrite(match: re.Match[str]) -> str:
            target = _resolve_import(current, match.group("spec"))
            if target not in visited:
                queue.append(target)
            return f'{match.group("prefix")}{match.group("quote")}{_virtual_spec(target)}{match.group("quote")}'

        rewritten = _ESM_SPEC_RE.sub(rewrite, source)
        imports[_virtual_spec(current)] = _data_url(rewritten)

    return _virtual_spec(entry), dict(sorted(imports.items()))


def render_iframe_html(slug: str) -> str:
    """Build the standalone HTML document that mounts `<slug>.js` inside a marimo iframe."""
    entry = find_figure(slug)
    entry_spec, imports = _bundle_importmap(entry)
    importmap_json = json.dumps({"imports": imports}, separators=(",", ":")).replace("</", "<\\/")
    slug_attr = html_mod.escape(slug, quote=True)
    entry_js = json.dumps(entry_spec)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{_IFRAME_CSS}</style>
<script type="importmap">{importmap_json}</script>
</head>
<body>
<maths-figure data-figure="{slug_attr}"></maths-figure>
<script type="module">
  function syncScheme() {{
    try {{
      const doc = window.parent && window.parent.document;
      if (doc && doc.documentElement) {{
        const dark = doc.documentElement.classList.contains("dark") ||
          doc.documentElement.dataset.theme === "dark";
        document.documentElement.dataset.scheme = dark ? "dark" : "light";
      }}
    }} catch {{}}
  }}
  function syncHeight() {{
    try {{
      if (window.frameElement) {{
        const h = Math.ceil(document.documentElement.scrollHeight) + 8;
        if (h > 40) window.frameElement.style.height = h + "px";
      }}
    }} catch {{}}
  }}
  syncScheme();
  const el = document.querySelector("maths-figure");
  try {{
    const mod = await import({entry_js});
    await mod.mount(el);
  }} catch (err) {{
    el.textContent = "Figure failed to load: " + (err && err.message ? err.message : String(err));
  }}
  syncHeight();
  if (typeof ResizeObserver !== "undefined") {{
    new ResizeObserver(syncHeight).observe(document.body);
  }}
</script>
</body>
</html>"""


def figure(slug: str, *, height: str = "540px") -> Any:
    """Mount a textbook `kit.js` / WASM figure module directly inside marimo."""
    return mo.iframe(render_iframe_html(slug), width="100%", height=height)
