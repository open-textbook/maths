# Dynamics: what the config needs, and what it reuses

Motion under load, from the same model files. The topology does not change, the geometry
gains one block, and the study changes character. Code: `src/open_textbook/otkd/problem/dynamics.py`;
example: `examples/quarter-car/`. Open work: [`follow-ups.md`](follow-ups.md).

---

## 1. What dynamics adds

| need | configuration |
|---|---|
| mass, centre of mass | `geometry.dynamics.bodies.<name>.mass`, `.com` |
| inertia | `.inertia`: `[ixx, iyy, izz, ixy, ixz, iyz]` about the centre of mass, design frame |
| gravity | `geometry.dynamics.gravity` (default `[0, 0, −9.81]`) |
| elasticity, damping | `compliance` (already there) and `damping` per component |
| applied loads | `study.loads` |
| a time grid | `study.duration`, `study.steps` |

The initial state is the design pose at rest.

---

## 2. What is reused unchanged

- **Bodies, sites, joints, kinds, modes.** The hard rows become the constraints `Φ(q) = 0`.
- **The `spring` mode.** A potential in kinematics (stationarity), a force in dynamics. Same
  number, same units, same `c → 0` limit.
- **The symbolic Jacobian** `Φ_q`, and the point Jacobians used for loads.
- **Actuators.** A `position` actuator's driver row stays a constraint.

A chapter showing a mechanism at rest and one showing it moving are two studies of one
topology. **A dynamics study may not need a topology it could not have loaded for
kinematics**; if it does, the config split is wrong.

---

## 3. The extended files

### 3.1 Geometry

One optional block, ignored by kinematics. It is not a second file: a body's mass belongs with
its geometry.

```yaml
dynamics:
  gravity: [0.0, 0.0, -9.81]
  bodies:
    chassis: {mass: 300.0, com: chassis-origin, inertia: [40.0, 400.0, 400.0, 0.0, 0.0, 0.0]}
    lca:     {mass: 3.2,   com: com-lca,        inertia: [0.021, 0.140, 0.131, 0.0, 0.002, 0.0]}
    uca:     {mass: 1.8,   com: com-uca,        inertia: [0.008, 0.043, 0.041, 0.0, 0.0, 0.0]}
    up:      {mass: 12.0,  com: com-up,         inertia: [0.310, 0.180, 0.310, 0.0, 0.0, 0.0]}
joints:
  tie-rod: {compliance: 1.0e-6, damping: 4.0e-4}   # illustrative; N·s/m axial, N·m·s/rad rotational
```

The `dynamics:` block is from `examples/quarter-car/geometry.yaml`; no example declares damping.

`com` names a geometry point (or is `[x, y, z]`), so the centre of mass is findable in the
drawing. At load: an unknown body, an unknown point or a non-positive mass is a fault; a fixed
body's mass is a warning. A moving body with no mass is an error only when forces or masses
are evaluated, because a kinematics model has no business demanding masses.

### 3.2 Study

```yaml
analysis: dynamics
duration: 0.5                 # s
steps: 101                    # output grid
loads:
  - {site: wc, force: [0, 0, 0], law: {kind: constant}}
```

A load is a wrench at a site, in world axes, and stays **exogenous**: a force that depends on
the state (a tyre, a velocity-law damper, a contact) describes a vehicle, not a mechanism.
`drivers` are ignored.

---

## 4. The equations

With `q` the body poses of [`problem-mapping.md`](problem-mapping.md) §2 (seven per body):

```
M(q) q̈ + C(q, q̇) = f(q, q̇) − Φ_q(q)ᵀ λ
Φ(q) = 0                          hard rows, norm rows, driver rows (not springs)
```

- **`M` is block diagonal, 7×7 per body**, because the coordinates are each body's own pose:
  `M_b = m J_vᵀ J_v + J_ωᵀ I J_ω`, with `J_v = ∂(p + R(q) o_com)/∂q` the **full** derivative of
  the centre of mass over all seven coordinates, `J_ω = [0 | W(q)]` and world angular velocity
  `ω = W(q) q̇`,

  ```
  W(q) = 2 [ −x   w  −z   y
             −y   z   w  −x
             −z  −y   x   w ]
  ```

  `I` is applied as given. *Why the full `J_v`:* the tangent-only form `[I, −[r]× W]` disagrees
  with the potential's gradient in the radial quaternion direction, which on a rotating body is
  not orthogonal to the motion, so it leaks energy. A joint-coordinate formulation would give a
  dense `M` and far larger expressions.
- **`C = Ṁ q̇ − ∂(½ q̇ᵀ M q̇)/∂q` is not optional**: `M` depends on orientation, and with a
  quaternion even a pure rotation changes it. Computed per body by finite differences. *The
  tell* that it was missing: the energy error did not shrink when the step was refined.
- **`f`** = gravity `J_vᵀ m g` + loads `(∂x/∂q)ᵀ F` + springs and dampers
  `−(g_i/c_i + d_i ġ_i) ∇g_i`. A rotational spring row is the angle (`2 sin(θ/2)`), so `ġ_i`
  is the angular speed and `d_i` is in N·m·s/rad. Actuator efforts are not applied.
- **`λ`** is the reaction in every constrained row: the bush and ball-joint loads an engineer
  wants, so it is exposed rather than eliminated.

**Index-1 reduction.** Differentiate the constraint twice, `Φ_q q̈ = γ`, and solve the
saddle-point system

```
[ M    Φ_qᵀ ] [ q̈ ]   [ f − C ]
[ Φ_q   0   ] [ λ  ] = [   γ   ]          γ = −(dΦ_q/dt) q̇ ≈ −[(Φ_q(q + h q̇) − Φ_q(q − h q̇)) / 2h] q̇,   h = 10⁻⁶/‖q̇‖
```

`γ` costs two Jacobian evaluations along `q̇`, not 21 lambdified Hessians.

**Time stepping.** Classical RK4, then after every step project `q` onto `Φ = 0` and `|q| = 1`
and `q̇` onto `Φ_q q̇ = 0`. RK4 drifts off the constraint by `O(h⁴)` per step; projection is
what keeps a trace on the mechanism. SciPy has no DAE solver, and this is a few dozen lines
rather than a dependency.

**Energy.** `energy()` includes the loads' potential `−F·x`; without it a loaded mechanism's
energy is not conserved at all and the test would measure the load's work.

---

## 5. Entry points

```python
from open_textbook.otkd.problem import dynamics

state = dynamics.accelerations(problem, q, qdot, loads=[("up", "wc", F)], gravity=g)
state.qddot        # (n,)
state.reactions    # {"lca-ground.tx": ..., "tie-rod.length": ..., ...}
state.force        # generalised force minus C, before the constraints react

traj = dynamics.integrate(problem, q, qdot, duration=0.5, steps=101, loads=...)
traj.t, traj.q, traj.qdot, traj.energy, traj.constraint
```

Lower-level: `mass_matrix`, `velocity_products` (`C`), `forces`, `acceleration_terms`
(`Φ_q`, `γ`), `energy`. `otkd solve` on a dynamics study integrates from the design pose at
rest and prints energy and constraint residual; `--json` writes the trajectory, each step
shaped like a sweep frame (`t`, `energy`, `constraint`, points and outputs). `otkd emit
--format js` refuses it: the export contract is a sweep. `otkd check` on a dynamics study
counts springs as forces and **faults any redundancy**, which would make the equations
singular.

---

## 6. Invariants

- Rigid bodies, linear compliance; no friction (nothing dissipates except declared damping);
  no tyre model (a contact force is an input; rolling without slipping is a velocity relation).
- The topology is the kinematics topology.
- Determinism: fixed output grid and a fixed-step integrator, so a run is reproducible.

---

## 7. Tests and measurements

`tests/test_dynamics.py` (compliant corner) and `tests/test_quarter_car.py`:

| assertion | bound |
|---|---|
| `M` symmetric, positive semi-definite, positive on the motion | `‖M − Mᵀ‖ < 1e-12`, eigenvalues `> −1e-9` |
| translation-only `½ q̇ᵀ M q̇ = Σ ½ m v²` | relative `1e-12` |
| a loaded equilibrium (no gravity) has no acceleration | `‖q̈‖∞ < 1e-6`, every reaction finite |
| `γ` is the true second derivative: `Φ(q + h v + ½h² q̈)` is `< 1e-2 ×` `Φ(q + h v)` at `h = 1e-4`; the drive must move with the state | — |
| gravity is a force before the constraints react | resting `< 1e-9`, falling `> 1` |
| frictionless swing conserves energy; constraint holds | relative drift `< 1e-6`; constraint `< 1e-9` |
| a static state stays static | pose `< 1e-9`, energy `< 1e-9` relative |
| quarter car: one degree of freedom, no redundancy | mobility 1, redundancy 0 |
| released chassis conserves energy, falls and returns | drift `< 1e-6`, heave `< −1e-3` |
| **energy error shrinks with the step** (proves `C`) | fine drift `< coarse / 10` |

`examples/quarter-car/`: a chassis on a prismatic `heave` from ground, the wishbone hung from
it, a coil-over as a `distance` joint with `length: spring`, and the tyre as a `plane-gap` on
the ground. Its loads (sideways and down at the wheel centre) are declared **at zero**, so
gravity alone drives it and a compiled kernel exposes them as run-time slots
([`wasm.md`](wasm.md) §6).

The compiled dynamics kernel against Python, on the quarter car: acceleration `2.6e-8` on a
scale of `21.8`, poses `1.8e-8` at step 100, constraint `1e-15`, energy drift `5.4e-8`
(`scripts/run_kernel.py` reproduces it). A dynamics step costs about 3 ms in Python and
0.1–0.2 ms in a generated kernel.

**A four-corner model ships as a compiled kernel**: 13 moving bodies, 91 unknowns, 167 s to
derive, 11 ms per Jacobian. `examples/four-corner-multilink` is that model, with 1 min 47 s to
compile, 2 min 30 s to emit, and a 270 KB kernel. The derivation, not the integration, is still the wall;
paying it once is what makes the model interactive. `examples/four-corner-tyre-spring` is the
same corners with the contact gap compliant: four 3 kN loads at the contact patches compress
the four tyres, so the wheel height is an output rather than a measured input.
`docs/follow-ups.md` holds what neither model does yet: a compliant chassis.
