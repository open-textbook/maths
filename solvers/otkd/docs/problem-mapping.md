# From a model to a problem, and from a problem to a solver

What is *built* from a model and how it is solved. The vocabulary (body, site, component,
mode, row, actuator, driver) is defined in [`config-layer.md`](config-layer.md).

---

## 1. The pipeline

```
topology.yaml ─┐
geometry.yaml ─┼─► load + validate ─► resolve modes ─► symbolic rows ─► J = ∂rows/∂q
study.yaml    ─┤                                        (sympy)         (sympy)
constraints ──┘                                                            │
                                     lambdify ─► Problem ─► System (one frame's partition)
                                                              │
                                     newton / least_squares / equilibrium / diagnose
```

One `Problem` per (topology, library). **Geometry is not baked in**: points, axes, lengths,
gaps and compliances are symbols, so the compiled functions take `(q, g, θ)` with `g` the
geometry numbers and `θ` the drive values. A design study compiles once and solves many
geometries; a stiffness ladder changes one entry of `g`. The symbolic build is cached
in-process on the topology and its kinds, so models sharing them reuse it; nothing is cached
across processes. No solver knows a joint kind by name.

---

## 2. Unknowns

Seven per moving body: position and a unit quaternion, scalar first, plus one normalisation
row per body.

```
q_body = (p_x, p_y, p_z, q_w, q_x, q_y, q_z)      R = R(q),   q_w² + q_x² + q_y² + q_z² − 1 = 0
```

**Why a quaternion, not a rotation vector.** The exponential map's derivative is `0/0` at
zero rotation, which is the design pose every model is assembled, checked and first solved
at. Guarding it needs hand-supplied derivatives, which this package forbids. With a quaternion
every row is polynomial, the Jacobian is exact everywhere, and there is no singularity; the
cost is one unknown and one row per body.

- **The design pose is exact**: `p = 0`, `q = (1, 0, 0, 0)` per body, because every body's
  design frame is the world frame.
- **No trigonometry except the driven rotation row.**
- **`n = 7 × #moving bodies`**, a property of the topology. Mobility is derived and checked,
  never assumed.

A body with no constraint parses and is rejected by the rank check with its free direction
named.

---

## 3. Rows

`C` site orientation, `o` site origin (both world at design), `d = Cᵀ R_Aᵀ (x_B − x_A)`, and the
relative quaternion `q_A⁻¹ q_B = (w, v)` with

```
w = w_A w_B + v_A·v_B
V = Cᵀ (w_A v_B − w_B v_A − v_A × v_B)
```

### 3.1 Hard rows (`locked`)

| component | expression | unit |
|---|---|---|
| `tx`, `ty`, `tz` | `d_i` | m |
| `rx`, `ry`, `rz` | `V_i` | — (`sin(θ/2)·axis_i`) |

`V` is polynomial and zero exactly when the site frames are aligned, so locking `rx, ry` on a
revolute is two rows that vanish if and only if the only rotation left is about the site's z.

### 3.2 Driver rows (`position` actuator)

| actuated component | expression | unit |
|---|---|---|
| `tx`/`ty`/`tz` | `d_i − θ` | m |
| a rotation | `2·atan2(V_i, w) − θ` | rad |

`2·atan2(V_i, w)` is the signed angle of the relative rotation about the site axis, in
`(−π, π]`; near design it is `≈ 2V_i`, smooth through zero. **A positive driven value rotates
`b` positively about the site axis relative to `a`.** Only `frame` joints can be driven, and a
rotation only on a joint with exactly one free rotation.

### 3.3 Axial rows

| component | expression | unit |
|---|---|---|
| `length` | `|x_B − x_A| − L` | m |

`L` is `geometry.joints.<joint>.length`, defaulting to the design separation.

### 3.4 Plane rows

| component | expression | unit |
|---|---|---|
| `gap` | `n · (x_B − x_A) − g` | m |

`n` is the `from` site's z in world (the plane normal), `x_A` the `from` site on the plane,
`x_B` the `to` point, `g` the gap. For a wheel: the road's normal, a point on the road, the
wheel centre, and `g` the tyre radius; one row, signed, which is why `g` can be a radius. A
`spring` gap is a compliant tyre. **Rolling without slipping is a velocity relation**, not a
position constraint, so the contact point slides freely in a kinematic model.

### 3.5 Spring rows

A `spring` component's expression is its `locked` form, but it enters the potential of §5
rather than the equation `g_i = 0`. A rotation is the one exception: its spring row is `2V_i`
(unit rad), which is the angle to third order, so `½ g²/c` has stiffness `1/c` at small angles
and `c` is in rad/(N·m). With `V_i` itself the stiffness would be `1/(4c)`, and a damper on the
row `d/4`.

### 3.6 Names, order, groups

- Row name `<joint>.<component>` (`lca-ground.tx`, `tie-rod.length`); a driver row is named
  after its joint and component (`lca-ground.rz`); a norm row is `<body>.unit`.
- Order: joint rows in topology order (components `tx ty tz rx ry rz`, then `length` or `gap`),
  then driver rows in actuator order, then one norm row per moving body. The export's
  `iterations[].residual` is positional in this order.
- Groups: `hard`, `spring`, `driver`, `norm`. Every row carries its unit, because a residual of
  `1e-3` is a millimetre in one row and a dimensionless `V` in another.

---

## 4. The numeric problem

`Problem` (`problem/compile.py`) exposes, among others:

| member | meaning |
|---|---|
| `n`, `rows`, `row_index` | unknown count; `Row(name, unit, group)` list; name → index |
| `hard`, `driver`, `spring` | row indices by group (`hard` includes the norm rows) |
| `numbers()`, `number_names` | the geometry vector `g` and its names (`point.lcaf.2`, `compliance.uca-up.tx`, …) |
| `q0()`, `theta_for({actuator: value})` | the design pose; a drive vector |
| `evaluate(q, g, θ)`, `jacobian(q, g, θ)` | rows and `∂rows/∂q` |
| `gradient(q, g, θ)` | `∇Π` of the springs (§5) |
| `solve(geometry, study=None)` | a `Sweep` against new numbers, reusing the derivation |

`System` (`solvers` package, `system.py`) is one frame: a `Problem`, `g`, `θ`, and the `drop` list. It
refuses a drop that names no row or names a spring row.

### 4.1 Choosing the solve, from the Jacobian

`System.classify()` at the design pose, rank with `rtol = 1e-10`:

| condition | class | solver |
|---|---|---|
| any `spring` row | `equilibrium` | `equilibrium` (§5); with no load, `newton` on the non-spring rows |
| `rank < n` | `under` | refuse |
| `#rows == rank == n` | `square` | `newton` |
| `#rows > rank == n` | `redundant` | `least_squares`, plus `diagnose` |

There is no `solver:` key. A model that asks for least squares but is not redundant should
not be trusted; one that is redundant and asks for Newton cannot be. The study can only
*remove* rows; dropping an independent row makes the system `under`, which is refused.

---

## 5. Compliance: stationarity of a potential

A `spring` component is free but resisted. Its force `f_i` is an internal reaction that
depends on the whole load path, so `g_i = c_i f_i` cannot be written as a row before solving.
**Do not** solve rigidly, read the multiplier, set `δ = cλ` and re-solve: it is wrong whenever
the deflection changes the load path, which is the point of §4 of the book.

The compliant model minimises

```
Π(q) = ½ Σ_i g_i(q)² / c_i  −  Σ_loads F·x(q)       subject to   Φ(q) = 0
```

where `Φ` is the hard, norm and driver rows. Its solution is the KKT point, solved in
`(q, λ)` (`equilibrium.py`):

```
[ (∇Π(q) − Φ_q(q)ᵀ λ) / F_ref ]  =  0          ∇Π = Σ_i (g_i / c_i) ∇g_i  −  Σ_loads (∂x/∂q)ᵀ F
[  Φ(q)                       ]
```

- `F_ref = max(1, Σ‖F‖)` scales the stationarity block.
- `∇Π` is assembled from the row Jacobian with per-row weights `g_i/c_i`; differentiating the
  summed potential symbolically was unusable for three compliant components at one joint.
- Solved by `scipy.optimize.least_squares(method="trf", x_scale="jac")`, tolerance `1e-12`,
  with a numerically differentiated Jacobian; the constraint Jacobian inside the residual is
  symbolic. Converged means constraints `< 1e-12` and stationarity `< 1e-9`.
- `λ` is the reaction in every constrained row, drivers included: the number a suspension
  engineer wants.

**Why not a null-space projection** (`Z(q)ᵀ∇Π = 0` with `Z` a basis of the null space of
`Φ_q`): `Z` comes from an SVD whose basis rotates and reorders as `q` moves, so the residual is
not smooth. It worked for one compliant component and failed for three at one joint. *The
tell:* the residual did not move when the load changed by three orders of magnitude, which no
force-balance residual can do.

Properties that are the chapter:

- **`c = 0` is the rigid model exactly**: a zero compliance is a rigid row, not a spring.
- **The stiff limit is `c → 0`**, and it is reached, not approached safely. The pose error
  falls first order in `c`, but the residual still divides by `c`, so the Newton matrix's
  condition number grows like `1/c` (`H = H₀ + AᵀA/c`). On the bushed corner the
  stationarity floor meets otkd's tolerance (`1e-9 · F_ref`) near `c = 10⁻¹¹` m/N, and otkd
  refuses from there ("equilibrium did not converge"); below it, use `c = 0`, the rigid row.
  Measured in notebook S06 §4.
- **It is the same object as the dynamics**: `Π` plus kinetic energy is the Lagrangian; a bush
  is the same term in both.
- **A load is mandatory.** With none, `∇Π = Σ (g_i/c_i)∇g_i` alone, stationarity gives `δ = 0`
  at every stiffness, the ladder is flat and the stiffness-limit test passes vacuously. The
  sweep then uses Newton on the rigid rows.

If a frame fails from the previous frame's seed (a joint just made very stiff), it is retried
once from the design pose, which satisfies the constraints by construction.

---

## 6. The solvers

All return the solution and an iterate history `[(q, residual)]` (accepted iterates only), which
is what the export's `iterations[]` reads.

### `newton(system, q0, *, rows=None, tol=1e-12, max_steps=60)`

Square system. Solves `J Δq = −r` (least-squares fallback if singular), then backtracks
`α ← α/2` until `‖r‖∞` falls. Converged at `‖r‖∞ < tol`. Failure raises `SolverError` with the
last residual and the worst row by name. Most frames start one step from the answer; the damping is for the first frame
and for frames that start on the wrong side of a fold.

### `least_squares(system, q0, *, rows=None, tol=1e-12, max_steps=200)`

`scipy.optimize.least_squares(method="trf")` on the redundant residual; the history is captured
by the `callback`, because SciPy reports counts, not iterates. Converged at `‖r‖∞ ≤ 1e-8`.
Returns `cost` as well. **`cost` is not a measure of correctness**: a redundant but consistent
model satisfies its extra row to roundoff, so `cost ≈ 0` either way. The tests compare
*solutions*. A physical floor would need an inconsistent model, which is a different claim.

### `diagnose(system, q, *, rows=None, rtol=1e-10)`

`svd.py`, at a given solution; it never solves. One `rtol` governs both the rank and
which rows are named.

- `singular_values`: all `min(m, n)`, descending.
- `null_space`: the **left** null space (over rows), dimension = redundancy. Each vector is a
  combination of rows that is zero, which a reader can check by hand.
- `dependent_rows`: row **names** whose weight in that basis exceeds `rtol`.
- `rank` (singular values `> rtol · σ_max`), `redundancy`, `condition`.

Names, not indices, so a figure cannot disagree with the solver it describes.

---

## 7. Branch continuity

Each frame is seeded from the previous solution (`seed: previous`). A frame is flagged
`branchChanged` when any body's pose moved more than **0.25 rad** or **0.05 m** from its seed.
It is recorded, never raised: a branch flip is information about the model, and hiding it
corrupts a camber curve in a way that looks like physics. `meta.branch` is `"design"`.

---

## 8. The problems, concretely

`n = 7 × moving bodies`; counts include the driver and norm rows. These are the numbers the
book draws.

### §1 `double-wishbone`: square Newton

| row group | rows |
|---|---|
| `lca-ground` revolute (`tx ty tz rx ry`; `rz` free) | 5 |
| `uca-ground` revolute | 5 |
| `lca-up` spherical | 3 |
| `uca-up` spherical | 3 |
| `tie-rod` distance | 1 |
| driver `lca-ground.rz` | 1 |
| norm (`lca`, `uca`, `up`) | 3 |
| **total** | **21** |

`n = 21`; constraint rank (hard + norm) `20`; mobility `21 − 20 = 1`; one actuator; redundancy
`0`. Cross-check `analysis/analytic.py`: the upright is the intersection of a circle (lower ball
joint about its hinge) and a sphere (upper ball joint), in closed form; the tie rod fixes its
spin about the kingpin. `tests/test_analytic_matches_numeric.py` compares camber and positions
over the sweep.

### §2 `double-wishbone-two-leg`: redundant least squares

`uca-ground` becomes `uca-front` (at `ucaf`) and `uca-rear` (at `ucar`), both spherical. The
driven joint is unchanged, so the camber curves are comparable.

| row group | rows |
|---|---|
| `lca-ground` revolute | 5 |
| `uca-front`, `uca-rear` sphericals | 6 |
| `lca-up`, `uca-up` sphericals | 6 |
| `tie-rod` distance | 1 |
| driver | 1 |
| norm | 3 |
| **total** | **22** |

`n = 21`; constraint rank `20`; rank of all rows `21`; redundancy `22 − 21 = 1`; mobility `1`.
The right null space: fixing two points of a body leaves rotation about the line joining them.
The left null space: six rows, five independent.

### §3: the same, diagnosed

22 rows, 21 unknowns, so `svd` returns 21 singular values, all healthy (smallest `> 1e-3`): the
zero does not appear in the list. The redundancy is visible only as the one-dimensional
**left** null space. Its support includes `uca.unit` and the `uca-front` rows
(`tests/test_svd.py`).

- Dropping a dependent row (`uca-front.ty`, `uca-front.tz` or `uca-rear.ty`) gives rank `n`, an
  empty null space and condition `< 1e3`. `study-square.yaml` drops `uca-front.ty`, and its
  Newton solution equals least squares to `1e-9` in camber and pose
  (`tests/test_least_squares_matches_direct.py`).
- Dropping an independent row (`uca-front.tx`) leaves rank `n − 1`: removing a constraint, not a
  redundancy.

### §4 `double-wishbone-compliant`: a loaded corner

§1 with `tie-rod.length: spring`, a compliance in geometry, and loads `[0, 0, −3500]` N and
`[1800, 0, 0]` N at the wheel centre. Constrained rows: 16 hard + 3 norm + 1 driver = 20, so the
free space is one-dimensional (the tie rod's extension), closed by the potential.
`tests/test_stiffness_limit.py`: camber approaches the rigid curve monotonically as `c → 0`;
`c = 0` reproduces the rigid model; without a load compliance is invisible.

Bushes at the inner pivots are `kind: bushed` on those joints and no new code. The actuator
then may not sit on a spring component (rule 7): a bushed wishbone is driven elsewhere or
loaded, not by prescribing the bush being measured.

### `ride-height`: same mechanism, different input

Hold the car, move the road. `chassis` is fixed (the inertial frame), `road` is a moving body:

```yaml
roles: {reference: chassis, road: road, axle: [wc, wco]}
joints:
  # ... the five linkage joints, with `chassis` for `ground` ...
  - {name: road-chassis, kind: prismatic, a: chassis, b: road, site: road-slide}
  - {name: contact, kind: plane-gap, a: road, b: up, from: patch, to: wc}
actuators:
  - {name: road-height, joint: road-chassis, dof: tz, effort: position}
```

`road-slide` and `patch` have z up; `contact.gap` is the tyre radius. The study sweeps
`road-height` over ±0.042 m, so `meta.travel.unit` is `"m"`.

| row group | rows |
|---|---|
| `lca-chassis`, `uca-chassis` revolutes | 10 |
| `lca-up`, `uca-up` sphericals | 6 |
| `tie-rod` distance | 1 |
| `road-chassis` prismatic (`tx ty rx ry rz`; `tz` free) | 5 |
| `contact` plane gap | 1 |
| driver `road-chassis.tz` | 1 |
| norm (`lca`, `uca`, `up`, `road`) | 4 |
| **total** | **28** |

`n = 28`; constraint rank `27`; mobility `1`; redundancy `0`; Newton. A kinematic suspension
has one degree of freedom once the tyre touches the ground.

**The two models are one mechanism** (`tests/test_drive_is_a_choice.py`): for each road-driven
frame, read the lower arm's angle `2·atan2(v·e, w)` from the solved pose, solve the arm-driven
model at it, and every body pose agrees to `1e-9`. Driving the road gives ride height as the
input, the contact patch as a solved point (track change is real patch movement), and, with
`tz, rx, ry` free on the road joint, heave, roll and pitch with no new code.

---

## 9. What the export reads

`emitters/js.py`; the same object is `solve --json`.

| key | source |
|---|---|
| `meta.model` | `topology.id` |
| `meta.units` | `{"length": "m", "angle": "deg"}` |
| `meta.generator` | `"otkd"`, no version: a version would change every committed payload on every commit. It lives in the bundle's `MANIFEST.json` and each kernel's `provenance.json` |
| `meta.branch`, `meta.frames` | §7; frame count |
| `meta.travel` | first driver's `start`, `stop`, and `unit` (`"rad"` or `"m"`) |
| `meta.representative_frame` | the frame nearest a zero drive |
| `sweep.input` | `name`, `unit`, `values` of the first driver |
| `sweep.axes` | only when the study sweeps geometry: `numbers` and `values` per axis |
| `sweep.frames[].theta` | the driven value, in `meta.travel.unit` (a frozen name, not always an angle) |
| `sweep.frames[].lbj/ubj/wc/tro` | world `[x, z]` |
| `sweep.frames[].points` | every geometry point, transformed by its body's pose |
| `sweep.frames[].camber/toe/ic/rc/track/contact` | `analysis/outputs.py` |
| `sweep.frames[].axis`, `.springs` | axis values; each spring row's deflection (compliant models only) |
| `sweep.frames[].branchChanged` | §7 |
| `iterations[]` | `k`, `residual`, `singular_values` at the representative frame; a compliant model gives only the final iterate, because its path moves with the BLAS and its end point does not |
| `agreement` | `analytic`, `numeric`, `max_abs_diff`: closed-form camber against the solve, for rigid angle-driven models only |

`ic`/`rc` are `null` when undefined: there `null` is a result, not a missing value. Nothing in a
figure recomputes or interprets a solver number.

---

## 10. Deliberately not built

- **No hand-written Jacobian**: `sympy.Matrix(rows).jacobian(q)`.
- **No automatic differentiation library**: one exact derivative at compile time.
- **No solver selection by model, study or directory name.**
- **No cross-process cache**: a cache is a second source of truth with a staleness bug in it.
