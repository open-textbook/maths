# AGENTS.md — otkd

`solvers/otkd` is **otkd**: config files in, mathematical problems out. It reads a mechanism's
topology, geometry and study, derives the residual and Jacobian symbolically, and hands them
to a solver or an emitter. A suspension corner is the first subject; nothing in the config
layer knows what a wishbone is. `solvers/AGENTS.md` covers how it sits in the repository and CI.

## Where to look

[`docs/README.md`](docs/README.md) indexes the design record. Read the document that states
the contract you are changing, and update it in the same commit:
[`config-layer.md`](docs/config-layer.md) with [`examples/constraints.yaml`](examples/constraints.yaml)
for model files and validation; [`problem-mapping.md`](docs/problem-mapping.md) for rows,
solvers and diagnostics; [`entry-points.md`](docs/entry-points.md) for layout, CLI, API and
errors; [`wasm.md`](docs/wasm.md) for kernels and the bundle; [`dynamics.md`](docs/dynamics.md);
[`follow-ups.md`](docs/follow-ups.md).

## Ground rules

- **No separate release.** The version is the collection's tag, read by `hatch-vcs` into
  `src/open_textbook/otkd/_version.py` at install; no version is written by hand. The bundle's
  `MANIFEST.json` records commit and compiler. Nothing goes to PyPI.
- **`uv` + `hatchling` + `src` layout, Python ≥ 3.12.** A dependency needs a reason in
  `pyproject.toml`.
- **No hand-differentiation.** Residual and Jacobian come from sympy; a derivative needed at
  solve time is taken numerically from the symbolic expression.
- **Emitted artefacts are reproducible.** `out.js`, `kernel.rs` and `kernel.json` are
  byte-identical on regeneration; `.wasm` is tested by behaviour. Never put a value that moves
  without a release (git version, timestamp) in an artefact.
- **Type hints everywhere; pydantic for anything written in YAML.** A configuration error lists
  every fault with file, key and expectation; never a silent default.
- **Change a contract deliberately**: the document and the code in one commit, the reason in
  the message.

## Solver findings are teaching material

A finding is finished when `books/maths-applied/` can teach it. Say in the commit whether the
book could use it (a figure, a worked step, a "how you would know" box). The best have a
**tell**: a measurement that separates two explanations (an energy error that did not shrink
when the step was quartered; a residual that did not move when the load changed a
thousandfold). Name the insight, the measurement and its source; do not write the chapter here.

## Commands

From `solvers/otkd`:

```console
$ uv sync
$ uv run pytest -q                         # this project's testpaths only
$ uv run otkd check examples/double-wishbone
$ uv run otkd emit examples/double-wishbone examples/double-wishbone/out.js
$ uv run otkd emit <model> <dir> --format wasm
$ uv run python scripts/build_release.py --version <v> --out dist [--package]
```

Run pytest from this directory: from the repository root it collects the site's tests against
this environment. `scripts/build-otkd.sh` (repository root) pins
`SETUPTOOLS_SCM_PRETEND_VERSION` to the latest tag, so the bundle carries a release version
rather than a development one; it needs the tags (`git fetch --tags`).

## End every run with this

Three short sections, no preamble: **a table** of what changed or was verified, one row each
with evidence; **issues**, one line each with the proposed fix, **decision needed** where the
author must choose, failing checks first; **remaining tasks** in order, each startable without
another conversation. A long section means the detail belongs in a document.
