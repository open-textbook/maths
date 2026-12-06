# AGENTS.md — the solvers

`solvers/` holds the code that computes a page's numbers. A figure imports a kernel built from
here and vendored under `assets/data/solvers/`. [`ABI.md`](ABI.md) is the contract.

```
solvers/
├── Cargo.toml            # the Rust workspace
├── rust-toolchain.toml   # the pinned channel and targets
├── .cargo/config.toml    # host builds: static musl, linked by rust-lld
├── ot-solve/             # the hand-written kernels
├── ot-solve-build/       # the build tool: manifest, selftest, module, sums
└── otkd/                 # the mechanism compiler, a project of its own (otkd/AGENTS.md)
```

## Two producers

- **`ot-solve`**: hand-written kernels (diffusion, waves, conjugate gradients, Newton, power
  iteration, gradient descent, Monte Carlo) under `ABI.md`, version 1.
- **`otkd`**: a model's residual and Jacobian derived with SymPy, printed as Rust and compiled.
  It has its own ABI (`otkd-kernel-2`, `otkd/docs/wasm.md`). Do not mix the two in one figure;
  unifying them is one move with a version bump, once both are used in a page.

## Rules

- **A kernel reports, it does not trap.** Every failure is a `Status`; a figure must still draw.
- **The arena is fixed**: no allocator, no growth; capacity is compile-time, and a parameter
  such as `cells` chooses how much is used.
- **Every number has a name.** Parameters and outputs are declared in Rust, the manifest is
  generated from that, and a figure reads by name. A hidden index is a defect. Never edit
  `manifest.json`: add an output or a `Param`.
- **Determinism**: no clock, no unseeded randomness, no threads; a sampler's seed is a parameter.
- **A simulated number is not a claim.** `claim()` is for arithmetic the CAS can prove; a
  number from a time step is proved by the selftest and never printed as exact.
- **One artefact per kernel**: the wasm is inlined in `kernel.js`; `kernel.wasm` is provenance.
- Figures go through the kit; `assets/AGENTS.md` binds.

## Build and vendor

```console
$ scripts/build-solvers.sh            # rebuild assets/data/solvers/
$ scripts/build-solvers.sh --check    # rebuild to a temporary directory and diff (CI)
$ scripts/build-solvers.sh --verify   # verify SHA256SUMS; no Rust needed
$ node scripts/check-solvers.mjs      # replay every selftest through the JS loader
```

The built tree is **committed**. The deploy and local gate verify it offline; CI's `solvers`
job rebuilds and compares, and never writes what ships. A difference is a red gate. The wasm
bytes depend on the compiler, so a toolchain bump is its own commit with the byte diff as
evidence.

**No C or C++ toolchain.** `wasm32-unknown-unknown` and the static host build on
`x86_64-unknown-linux-musl` both link with `rust-lld`. Rust's default
host linker is `cc`: without the `rust-lld` setting in `.cargo/config.toml` a host build
needs a C toolchain.

## otkd

A nested `uv` project with its own `uv.lock`, **not** a member of the root workspace, so NumPy
and SciPy are not installed for every site job. CI runs `otkd tests` on every ref and adds
`otkd kernels` and `otkd bundle` on `main`, all gated on `solvers/otkd/` changing. The gate and deploy run only `scripts/build-otkd.sh --verify`, which needs no
toolchain. The bundle at `books/maths-applied/docs/assets/data/otkd/` is built from
`solvers/otkd`; `--check` compares structurally (`otkd/docs/wasm.md` §6). **A rebuild that
changes a number is a reviewable change, not drift.**

## Adding a kernel

The steps are in `ABI.md`. The loader, the manifest and the selftest replay need no new code.
