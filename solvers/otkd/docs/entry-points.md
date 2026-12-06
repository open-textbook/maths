# Entry points: names, files, CLI, API, errors

The package has no model, library or state of its own. It reads four files you supply,
derives the problem, and writes one artefact where you ask. `examples/` is documentation: one
library and six models to copy.

---

## 1. Names and layout

Distribution `open-textbook-otkd`, import `open_textbook.otkd`, command `otkd` (*open textbook
kinematics and dynamics*). Version: the collection's git tag via `hatch-vcs`; nothing is
published to PyPI. One distribution, divided along the seams a split would use:

```
src/open_textbook/otkd/
  __init__.py      load, check, compile, solve, emit
  errors.py        ConfigError (a list of faults), SolverError
  report.py        check: design residual, rank, redundancy, mobility
  config/          what a model is: kinds, topology, geometry, study, model (resolution, rules)
  problem/         config → mathematics: compile.py (symbols, rows, Jacobian, cache), dynamics.py
  solvers/         mathematics → numbers: system, newton, least_squares, equilibrium, svd, sweep
  analysis/        numbers → quantities: outputs.py (camber, toe, ic, rc, track, contact), analytic.py
  emitters/        numbers → artefacts: js.py (payload, ES module), wasm.py (kernel)
  cli/main.py      check, compile, solve, emit, kinds
```

**No module may share a name with a verb**: `otkd/solve.py` and the function `otkd.solve()`
would shadow each other. Hence `solvers/`, `emitters/`, `report.py`.

---

## 2. What you provide

```
my-corner/
  topology.yaml       bodies, sites, joints, actuators; no numbers
  geometry.yaml       every number
  study.yaml          drivers and laws, loads, axes, drop
  constraints.yaml    what the kinds mean (may live elsewhere and be shared)
```

`topology.constraints` defaults to `constraints.yaml` beside the topology and is resolved
**relative to the topology file**, never the working directory. A missing library is an error
naming the path tried. Each file may carry `version: 1`; any other value is refused.

---

## 3. Command line

| command | does |
|---|---|
| `otkd check <model> [--study FILE] [--quiet]` | every row's design residual, then unknowns, rank, redundancy, mobility, verdict |
| `otkd compile <model> [--study FILE] [--format text\|latex\|json]` | the rows themselves: name, group, expression (`latex` prints the book's equations; `json` lists rows, units and actuators) |
| `otkd solve <model> [--study FILE] [--at VALUE] [--json FILE] [--csv FILE] [--quiet]` | run the study: a sweep, or a trajectory for `analysis: dynamics`; `--at` solves one frame |
| `otkd emit <model> <out> [--study FILE] [--format js\|json\|wasm] [--quiet]` | write the artefact; `js` (default) is the book's payload, `wasm` a kernel directory ([`wasm.md`](wasm.md)) |
| `otkd kinds <model>` | the kinds the model's library defines, with each component's mode |
| `otkd --version` | the installed version |

`--study` defaults to `<model>/study.yaml`, so a second study file in the same directory is a
second question with no new command.

```console
$ otkd check examples/double-wishbone
dw-1dof
  constraints   …/examples/constraints.yaml (10 kinds)
  bodies        4 (3 moving; fixed: ground)
  rows
    lca-ground.tx            hard     +0.000e+00 m
    …
    tie-rod.length           hard     +0.000e+00 m
    lca-ground.rz            driver   +0.000e+00 rad
    lca.unit                 norm     +0.000e+00 -
    uca.unit                 norm     +0.000e+00 -
    up.unit                  norm     +0.000e+00 -
  jacobian      21 unknowns, 21 rows
  rank          20   redundancy 0
  mobility      1   actuators 1   ok

$ otkd solve examples/double-wishbone
lca-drive     camber       toe     track  ic                rc
   -0.1000   +0.8992   +0.6514  -0.00295  [-2.289, 0.443]    [ 0.000, 0.172]
   …
```

`solve --json` writes the same object `emit --format js` wraps as an ES module: a terminal and
a figure cannot disagree. A dynamics study's `--json` is a trajectory whose steps are shaped
like sweep frames. `emit --format js` refuses a dynamics study.

**Exit codes:** `0` success; `1` configuration error (report printed, nothing written); `2`
solver failure.

---

## 4. Python API

| name | takes | gives |
|---|---|---|
| `load(path, *, study=None)` | a model directory or topology path | `Model` |
| `check(model)` | `Model` | `Report` (`mobility`, `redundancy`, …); raises `ConfigError` |
| `compile(model)` | `Model` | `Problem`: rows and Jacobian with geometry as arguments, cached by topology and library |
| `solve(model)` | `Model` | `Sweep`: `frames[]` with `q`, `points`, `outputs`, `branch_changed`, `history`; `kinds`, the solve of each axis pass, and `kind`, theirs if they agree and `mixed` if not |
| `emit(model, path)` | `Model`, path | writes the payload |
| `Problem.solve(geometry, study=None)` | a `Geometry` | a `Sweep`, reusing the derivation |
| `Model.with_geometry(geometry)` | a `Geometry` | the same model, other numbers |

```python
import open_textbook.otkd as otkd

model = otkd.load("examples/double-wishbone")
report = otkd.check(model)
sweep = otkd.solve(model)
print(sweep.frames[-1].outputs.camber)

problem = otkd.compile(model)               # the derivation: seconds (~16 s here), once
for design in designs:                      # Geometry objects
    print(problem.solve(design).frames[-1].outputs.camber)
```

**`compile` is separate from `load`** because geometry is a parameter of the derived
functions: one topology, many geometries, one derivation.

Lower level: `Problem.evaluate(q, g, θ)` and `.jacobian(q, g, θ)`, `solvers.system.System`,
`solvers.newton.newton`, `solvers.least_squares.least_squares`, `solvers.svd.diagnose`
([`problem-mapping.md`](problem-mapping.md) §4–§6), and `problem.dynamics`
([`dynamics.md`](dynamics.md) §5). Public so a reader can step the solver by hand.

---

## 5. When a file is wrong

The loader refuses rather than repairs. Every fault names file, key and expectation, and all
faults are reported at once:

```
geometry.yaml: joints.tie-rod.length = 0.371000: the design position puts the two sites 0.370675 apart; fix the length or delete it to default
```

`ConfigError` carries structured records (`file`, `key`, `message`). `SolverError` is a
different type and exit code: "malformed" and "no solution here" are different problems. The
rules are [`config-layer.md`](config-layer.md) §9.

---

## 6. Deliberately not entry points

- **No plugin system.** A new *family* is code; a new *kind* is data in `constraints.yaml`.
- **No `--set` overrides.** A study file is reviewable in a diff; a shell override is not.
  Programmatic sweeps use the API.
- **No server, UI, notebook magic, Pyodide build, scaffolding command or short aliases.**
  Copying `examples/<name>/` is the scaffold, and it already validates.
