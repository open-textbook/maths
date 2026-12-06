# Generated kernels: sympy → Rust → WebAssembly

`otkd emit <model> <dir> --format wasm` turns the derived residual and Jacobian into a
straight-line Rust program, compiles it to WebAssembly and wraps it in an ES module. A page
then solves the mechanism with no server, no Python and no network, and it is the same model,
because the kernel is generated from the same derivation. Code: `emitters/wasm.py`; tests:
`tests/test_wasm.py`.

```
topology ─┐
geometry ─┼─► Problem ─► Φ(q,g,t), J = ∂Φ/∂q ─► CSE ─► Rust ─► wasm ─► kernel.js
study    ─┤   (sympy)       expressions        circuit  source  module  (base64 inlined)
library  ─┘                                       └── one f64 buffer, no allocator
```

This ABI (`otkd-kernel-2`) is otkd's own, separate from [`../../ABI.md`](../../ABI.md).

---

## 1. What a kernel is, mathematically

The compiled problem is a map and its derivative:

```
Φ : Rⁿ × R^G × R^A → R^m          Φ(q, g, t) = 0
J = ∂Φ/∂q : Rⁿ × R^G × R^A → R^{m×n}
```

For the wishbone `n = m = 21` (three bodies × 7), `G = 67` geometry numbers, `A = 1` drive.
Apart from the distance row's `sqrt` and the driver row's `atan2`, both maps are polynomial.

A kernel treats them as an **arithmetic circuit**. Common-subexpression elimination rewrites
the polynomials as a sequence of scalar assignments in evaluation order:

```
w₀ = x·y
w₁ = w₀·y            // x·y²
w₂ = √w₀
r₁ = w₀ + w₁ + w₂
r₂ = w₁ − 3
```

The map is unchanged; the representation is a straight line with no allocation, interpreter
or branches. Measured on the wishbone:

| | as expressions | after CSE |
|---|---|---|
| residual `Φ`, 21 rows | 11 313 operations | **~1 350 nodes, ~7 000 operations** (both maps) |
| Jacobian `J`, 441 entries | 29 653 operations | included above |
| non-zero Jacobian entries | — | **161 of 441** |

| compiled | value |
|---|---|
| `kernel.rs` | ~186 KB of source |
| `kernel.wasm` | ~77 KB, ~35 KB gzipped |
| **one Newton frame** | **~0.09 ms** (Python: ~7 ms) |
| Jacobian agreement with Python | `< 1e-12` (measured exact) |

The speed is removed overhead (21-element NumPy calls cost microseconds in dispatch), not less
arithmetic; the kernel also touches only the 161 non-zero Jacobian entries.

---

## 2. sympy → Rust

sympy's `RustCodePrinter` prints `sqrt`, `atan2` and integer powers as `f64` methods
(`(x.powi(2) + y.powi(2)).sqrt() + y.atan2(x)`). CSE is `sympy.simplify.cse_main.cse`, which
returns `(replacements, reduced)` with replacements already in evaluation order. The emitter
prints statements itself; `codegen`/`autowrap` target f2py and Cython, not WebAssembly.

**The integer-literal trap.** sympy prints `2*x`; Rust refuses `{integer} * f64` (`E0277`).
`emitters/wasm.py` subclasses the printer so every integer prints as `2.0` and an integer
power as `.powi(2)`; array indices are inside symbol names (`q[3]`) and never reach it. A
string walk did this before and broke `1.0e-7` into `1.0e-7.0`.

**Generated and fixed code.** Only what depends on the model is printed from Python: the
constants, `design`, `pack`, `compute_inner`, `world`, `metrics` and, for a kernel with loads,
`applied` (`Σ J_pᵀ F` over the study's loads). Everything else is plain Rust in
`emitters/runtime/` (`common`, `newton`, `least_squares`, `equilibrium`, `dynamics`), read with
`importlib.resources` and pasted into `kernel.rs` after the constants it names.

---

## 3. Rust → WebAssembly

One `rustc` call, no Cargo project, no crates:

```console
$ rustc --target wasm32-unknown-unknown --crate-type cdylib --edition 2021 \
        -O -C panic=abort -C strip=symbols -C lto=fat -C codegen-units=1 kernel.rs -o kernel.wasm
```

- **No `wasm-bindgen`, no Emscripten, no allocator.** Sizes are fixed at generation time;
  JavaScript writes into the exported static buffer.
- **`std` for arithmetic only.** `wasm32-unknown-unknown` provides `f64::sqrt`, `atan2`, `powi`,
  so no libm or wasi-sdk is needed and the module imports nothing.
- Without `rustc` on `PATH`, `kernel.rs` is written and `kernel.wasm` is not.

### The buffer

`MEM` is one `f64` array exported as a global holding its byte address. Offsets are **indices
into `MEM`, not into linear memory**: start from `instance.exports.MEM.value / 8`.

Wishbone layout (`kernel.json → layout`):

| block | offset | size | contents |
|---|---|---|---|
| `q` | 0 | 21 | pose unknowns; solved in place |
| `g` | 21 | 67 | resolved geometry, written by `pack()` |
| `t` | 88 | 1 | drive value(s) |
| `out` | 89 | 21 | residual `Φ` |
| `jac` | 110 | 441 | `∂Φ/∂q`, row-major |
| `met` | 551 | 10 | camber, toe, track, contact, instant centre, roll centre |
| `world` | 561 | 30 | world positions of every geometry point |
| `pts` | 591 | 30 | raw input points |
| `axs` | 621 | 6 | raw input axes |
| `num` | 627 | 1 | lengths, gaps, compliances (`NaN` = default) |

A dynamics kernel appends `v`, `acc`, `traj`, `trajv` (velocity, acceleration, trajectory
buffers). A dynamics or equilibrium kernel also appends `ld` (loads, three per study load). The
blocks are additive, so the ABI string is unchanged and the kinematic modules are unaffected.

```rust
#[no_mangle] pub static mut MEM: [f64; TOTAL];
#[no_mangle] pub extern "C" fn design();              // q ← design pose
#[no_mangle] pub extern "C" fn pack() -> i32;         // raw geometry → g; 0, 1 or 2
#[no_mangle] pub extern "C" fn compute();             // Φ, J → out, jac
#[no_mangle] pub extern "C" fn solve(iters: i32) -> f64;   // from current q; ‖r‖∞, negative or NaN on failure
#[no_mangle] pub extern "C" fn metrics();             // → met
#[no_mangle] pub extern "C" fn world();               // → world
// dynamics kernels only:
#[no_mangle] pub extern "C" fn accelerations() -> f64;
#[no_mangle] pub extern "C" fn integrate(steps: i32) -> f64;
```

`pack()` makes a module **topology-scoped, not geometry-scoped**: it completes each site's axes
into an orthonormal frame, defaults a missing length to the design separation and reads the
compliances, with the same rules as the Python loader. It returns `0`, `1` for an axis that
cannot complete a frame, or `2` for a length, gap or compliance that is not finite, or a
compliance that is not positive. Python reads `c = 0` as the rigid row and re-classifies the
model; a kernel's solver is fixed when it is emitted, so it refuses instead of dividing by zero.

**A residual that is not a number has not converged.** Every infinity norm in the kernel is
NaN when any entry is, so `solve` cannot report a NaN pose as `0`; `integrate(steps)` returns
`-1` for `steps < 2` or a state that left the numbers. A dynamics kernel's pose solve is Newton
when its rows are square and Levenberg–Marquardt otherwise, and Newton refuses a non-square
system with `-1` rather than reading past the Jacobian.

### The solver compiled in

`kernel.json → solver` is chosen by the same classification as Python
([`problem-mapping.md`](problem-mapping.md) §4.1):

| `solver` | `solve()` is |
|---|---|
| `square` | damped Newton |
| `redundant` | Levenberg–Marquardt on the normal equations, `(JᵀJ + λ diag) δ = −Jᵀ r` |
| `equilibrium` | Newton on the KKT residual `[(∇Π − Φ_qᵀ λ)/F_ref ; Φ] = 0` in `(q, λ)`, Jacobian differentiated numerically, as in Python; the load laws must be constant, but their magnitudes are slots |
| `dynamics` | pose solve plus `accelerations()` and `integrate()`: `M` and `C` per body, the saddle-point acceleration, RK4 with projection after each step |

---

## 4. What the emitter writes

```console
$ otkd emit examples/double-wishbone out/wishbone --format wasm
```

| file | role |
|---|---|
| `kernel.js` | the only file a page imports: wasm inlined as base64, plus the API |
| `kernel.json` | the ABI: layout, point/axis/number order, row names and units, metric names, `solver`, `default_geometry`, for dynamics `integration`, and for dynamics and equilibrium `loads` |
| `kernel.rs` | generated Rust (provenance) |
| `kernel.wasm` | the module (provenance; already inlined) |
| `provenance.json` | model id, otkd and rustc versions, sha256 of each input and of the wasm |
| `source/` | the four config files that produced it |

`kernel.js` has no imports and no fetch, so it works offline in any static build:

```js
import kernel from "./wishbone/kernel.js";
const { status, residual, q, points, metrics } = await kernel.frame(geometry, drive);
```

For interaction, set the geometry once and solve per slider tick: `ready`, `design`,
`setGeometry`, `setDrive`, `solve(iterations = 40)`, `pose`, `evaluate`, `metrics`, `world`.
`solve` returns the residual and leaves the pose in the buffer. A dynamics or equilibrium kernel
adds `setLoads(values)`, three numbers per load in the model's order. Dynamics kernels add
`setVelocity`, `velocity`, `accelerations`, `integrate(steps)`, `trajectory` and `velocities`;
check `manifest.solver === "dynamics"` before calling them.

- **`default_geometry`** is the model's own points, axes and numbers, including points only a
  dynamics model has. `setGeometry` merges what it is given over it, as `learn.wasm.Kernel`
  does: `setGeometry({ numbers })` changes the numbers, and a call without `numbers` restores
  the model's rather than keeping the last call's.
- **A load's direction is the model's; its magnitude is a slot.** `setGeometry` writes the
  study's loads into `ld`; `setLoads([...])` overrides them. Against Python at 1× and 2× the
  corner's load, a dynamics kernel's peak heave agrees to `1e-6` m and an equilibrium kernel's
  pose to `1e-8` (test bounds; the measured agreement is tighter).

---

## 5. Conformance

- **Python is the reference.** `tests/test_wasm.py` runs each kernel under node against the
  Python engine: square and redundant poses `1e-9`, residual `0 ≤ r < 1e-12` (a negative
  status must fail), Jacobian `< 1e-12`,
  metrics `1e-9`; compliant poses `1e-8`, metrics `1e-7`; dynamics acceleration `1e-6 × scale`,
  trajectory `1e-6`, constraint `< 1e-9`, energy drift `1e-6` relative.
- **The source is reproducible**: two emissions of `kernel.rs`/`kernel.json` are byte-identical.
- **The binary is a toolchain artefact**: `.wasm` bytes depend on rustc, so it is tested by
  behaviour, never by hash.
- **The emitter never re-derives.** If Rust and Python disagree, the artefact is stale.

---

## 6. The bundle

`scripts/build-otkd.sh` (repository root) runs `scripts/build_release.py` over every example
and writes `books/maths-applied/docs/assets/data/otkd/`. The collection's git tag is the
version (`SETUPTOOLS_SCM_PRETEND_VERSION` pins it for the build).

```
MANIFEST.json      bundle "otkd-bundle-2": generator, version, git commit, python and rustc,
                   per-model status, each model's four config digests
SHA256SUMS         every file's digest
README.md          hand-written
models/<name>/out.js                 the static payload (none for quarter-car: a trajectory is not a sweep)
models/<name>/source/*.yaml          the four config files
models/<name>/kernel/                the files of §4
```

Eight models: seven pose solvers and one integrator. The manifest says *why* a payload or kernel
is missing rather than leaving a hole.

| command | does |
|---|---|
| `scripts/build-otkd.sh` | rebuild the committed bundle |
| `scripts/build-otkd.sh --check` | rebuild to a temporary directory and compare **structurally**: every byte must match except a float's last bits (a different BLAS moves them); stamps (`git`, `python`, `provenance.json`) are excluded |
| `scripts/build-otkd.sh --verify` | check `SHA256SUMS` offline; what the gate and deploy run |

`build_release.py --package` also builds the wheel and sdist, with `--source-date-epoch` for
reproducibility.

---

## 7. Limits

- **Topology is fixed at build time**; every number is free. A new joint or body is a re-emit.
- **The emitter refuses** an under-determined model: a kernel that solved the wrong equations
  would be worse than none. A load's `torque` or non-constant law is refused earlier, at load.
- **No allocator, threads or I/O**; no imports, so it runs anywhere `WebAssembly.Module` does.
- **Size**: `-C opt-level=z` and `libm` instead of `std` are the levers if ~77 KB ever matters.
- **Not a second implementation**: `kernel.rs` is emitted; nothing in it is maintained by hand.

---

## References

- sympy `cse`: <https://docs.sympy.org/latest/modules/simplify/simplify.html#sympy.simplify.cse_main.cse>
- sympy code printers: <https://docs.sympy.org/latest/modules/printing.html>
- rustc `wasm32-unknown-unknown`: <https://doc.rust-lang.org/rustc/platform-support/wasm32-unknown-unknown.html>
- MDN, WebAssembly JavaScript interface: <https://developer.mozilla.org/en-US/docs/WebAssembly/JavaScript_interface>
