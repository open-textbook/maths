# otkd

**Open textbook kinematics and dynamics.** Config files in, mathematical problems out.

A mechanism is three files and a library: `topology.yaml` (bodies, joints, actuators; no
numbers), `geometry.yaml` (every number), `study.yaml` (what is driven or loaded, over what),
and a `constraints.yaml` of your own saying what `spherical`, `revolute` or `plane-gap` mean.
otkd derives the residual and its Jacobian symbolically and hands them to a solver or an
emitter. One topology sweeps over many geometries, so a design study is a loop over numbers.

It serves `books/maths-applied/`, a book about modelling a suspension corner: a rigid
triangle, the same wishbone as two legs (redundant), the SVD that diagnoses it, a bush where a
rigid constraint was, and the corner with mass. The numbers those pages draw come from here,
as static ES modules and WebAssembly kernels built by `scripts/build-otkd.sh`. The version is
the collection's tag (`hatch-vcs`).

## Using it

```console
$ otkd check examples/double-wishbone                          # names, design position, rank, mobility
$ otkd compile examples/double-wishbone --format latex         # the derived rows
$ otkd solve examples/double-wishbone --json out.json
$ otkd emit examples/double-wishbone out.js                    # the static payload
$ otkd emit examples/double-wishbone out/kernel --format wasm  # a solver for a page
$ otkd kinds examples/double-wishbone                          # what your library means
$ uv run python scripts/run_kernel.py examples/quarter-car     # run a dynamics kernel under node
```

```python
import open_textbook.otkd as otkd

model = otkd.load("examples/double-wishbone")
otkd.check(model)
sweep = otkd.solve(model)
problem = otkd.compile(model)          # derive once
for design in designs:
    problem.solve(design)              # many geometries
```

## The examples

| directory | demonstrates |
|---|---|
| `double-wishbone` | one rigid body per arm, one degree of freedom, square Newton, agreeing with a closed form |
| `double-wishbone-two-leg` | the upper arm as two legs: redundant by one, least squares, the SVD; `study-square.yaml` drops the dependent row |
| `double-wishbone-compliant` | the tie rod as a compliance under load; the stiffness ladder converges to rigid |
| `double-wishbone-ubj` | the compliance at the upper ball joint, its stiffness swept in one run |
| `ride-height` | the chassis inertial and the road driven, so the input is ride height |
| `quarter-car` | dynamics: a heaving chassis, a coil-over, the tyre on a road plane |
| `four-corner-multilink` | four corners, four moving roads and one rack: 13 bodies, 91 unknowns, a compiled kernel |
| `four-corner-tyre-spring` | the same corners with the tyre as a spring: a load at the contact patch compresses each gap, so the wheel height is an output |

## Conventions

Metres, x lateral (positive outboard for the corner modelled), y forward, z up, at the design
position; every body's local frame is the world frame at design.

- **camber**, degrees: positive when the top of the wheel leans outboard, `asin(−n_z)` from the
  axle `n`.
- **toe**, degrees: change in the axle's plan-view heading from design, positive for toe-in.
- **track**, metres: lateral movement of the contact patch, outboard positive.
- **instant centre**: front-view intersection of the lines through each ball joint and its
  arm's inner pivot; `null` when parallel.
- **roll centre**: where the line from the contact patch through the instant centre crosses the
  centreline; `null` when undefined.

## Limits

Rigid bodies and linear compliance; no friction, no tyre model, no state-dependent force. It
answers where a linkage is and how a chosen model earns its place, not how a car behaves.

## Design record

[`docs/`](docs/README.md). Licence: MIT ([`LICENSE`](LICENSE)).
