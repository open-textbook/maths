# Security policy: otkd

otkd builds a numerical engine and its generated artefacts. It has no server, no network
access at solve time, and no secrets.

## Reporting

Use GitHub private reporting on the repository: **Security** → **Advisories** → **Report a
vulnerability**. Do not open a public issue for a security problem. Include the model files or
a minimal reproduction, `otkd --version`, and what an attacker gains. A crash on malformed input
is in scope: the loader must refuse, not repair.

## In scope

- The loader and validator (`src/open_textbook/otkd/config/`): untrusted YAML, path resolution
  for the constraint library, and the guarantee that a bad file produces a fault, not a solve.
- The derivation and solvers (`problem/`, `solvers/`).
- The emitters (`emitters/`), including generated Rust: a model file must not be able to emit
  code that escapes the fixed-size buffer.
- The command line and `scripts/build_release.py`.

## Not in scope

- Numerical results: an unexpected pose is a modelling question; use an ordinary issue.
- Vulnerabilities in dependencies: report them upstream.
- The example geometry: illustrative, not a real car.
