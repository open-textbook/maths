# The config layer

What a model *is*: the file split, the vocabulary, constraint kinds, actuators, geometry, the
study, and the validation that makes a bad model fail at load. What is *built* from a model
(rows, Jacobian, solvers) is [`problem-mapping.md`](problem-mapping.md); mass and time are
[`dynamics.md`](dynamics.md).

---

## 1. Three files and a library

| file | answers | numbers? |
|---|---|---|
| `topology.yaml` | which bodies, how joined, which constraint kinds, where the actuators are | **none** |
| `geometry.yaml` | every coordinate, direction, length, compliance and mass | **all** |
| `study.yaml` | which actuators are driven and how, loads, dropped rows, swept geometry numbers | the study's own |
| `constraints.yaml` | what `spherical`, `revolute`, `distance` … *mean*, as mode maps | none |

**A topology contains no numbers.** A sweep range is a question, so it lives in the study; the
geometry is what a design study loops over; the topology must not change when it does. The
same topology with a second `geometry.yaml` is a second design; with a second `study.yaml` it
is a second question.

`constraints.yaml` is a **library you supply**; the package ships none. It is found beside the
topology or at `topology.constraints:` (§4). Loading and running: [`entry-points.md`](entry-points.md).

---

## 2. Vocabulary

| term | meaning | lives in |
|---|---|---|
| **body** | a rigid body; one marked `fixed` is the inertial frame | topology |
| **site** | a named point with optional axes (`origin`, `x`, `y`, `z` name geometry keys); where a joint acts | topology + geometry |
| **component** | one degree of freedom a family acts on: `tx ty tz rx ry rz` (`frame`), `length` (`axial`), `gap` (`plane`) | constraint layer |
| **mode** | `locked`, `free` or `spring` | kind, or per-joint override |
| **constraint kind** | a named mode map over one family's components | library, or inline in topology |
| **joint** | a kind applied to bodies `a` and `b` at one `site` (`frame`) or between `from` and `to` sites (`axial`, `plane`) | topology |
| **role** | `reference` (outputs measured against it; defaults to the single fixed body), `road` (a body; needed only for a solved contact patch), `axle` (two points; required, camber is undefined without it) | topology |
| **actuator** | a device on one free component of one joint | topology |
| **driver** | an actuator plus a law | study |
| **row** | one scalar equation from one component of one joint | derived |

**Bodies own points.** `bodies.<name>.points` lists the geometry points a body carries, so an
output point is `p + R o` on a known body. Every point is owned exactly once; a missing or
doubled owner is a fault.

**A `frame` joint has one site because both bodies coincide there at design.** This removes
the commonest broken model: two frames meant to be identical that are not. `axial` and `plane`
joints name `from` and `to`, because a tie rod's ends and a wheel centre above a road do not
coincide.

**Every body's local frame is the world frame at design.** Geometry is authored in world
coordinates as CAD exports it, no per-body pose is written, and the design pose is the seed
(`p = 0`, unit quaternion).

---

## 3. The component model

For a `frame` joint with site frame `C` (constant; world at design) and origin `o` (world at
design, hence also each body's local coordinate), bodies `A` and `B` at poses
`(p_A, R_A)`, `(p_B, R_B)`:

```
x_A = p_A + R_A o                       site on A, world
x_B = p_B + R_B o                       site on B, world
d   = Cᵀ R_Aᵀ (x_B − x_A)               relative translation, site frame   (3)
V   = Cᵀ · vec(q_A⁻¹ q_B)               vector part of relative quaternion (3)
```

`d = 0` and `V = 0` mean the site frames coincide and are aligned. `V = sin(θ/2)·axis` is
polynomial in the unknowns, smooth through `θ = 0`, and needs no `log` or `atan2`. A rotational
`spring` row is `2V`, the angle to third order, so its compliance is in rad/(N·m).

| family | components | statement | used for |
|---|---|---|---|
| `frame` | `tx ty tz rx ry rz` | relative transform at one shared site | locating one body on another |
| `axial` | `length` | distance from `from` on A to `to` on B | tie rods, links |
| `plane` | `gap` | signed distance from a plane at `from` (normal = its z) to a point at `to` | a wheel on a road |

**The site's z is the axis** of a revolute hinge, a prismatic slide, a planar normal and a
plane-gap normal. So `prismatic` frees `tz`, and a vertical slide is a site whose z is up. To
hinge about another line, give the site a different `z`; modes are in the site frame, not the
world.

```yaml
spherical: {tx: locked, ty: locked, tz: locked, rx: free,   ry: free,   rz: free}   # rows d_x d_y d_z
revolute:  {tx: locked, ty: locked, tz: locked, rx: locked, ry: locked, rz: free}   # + V_x V_y
```

A free component is not a row; it is the coordinate the mechanism may use and an actuator may
prescribe. Locking `rx, ry` alone is a revolute; locking only `rx` is universal-type; locking
all three welds.

### Modes

| mode | contributes | meaning |
|---|---|---|
| `locked` | the row `d_i = 0` or `V_i = 0` | hard constraint; a compliance for it is an error |
| `free` | nothing | a coordinate the mechanism may use |
| `spring` | a term `½ g_i²/c_i` in the potential, not `g_i = 0` | linear compliance `c_i`; `c = 0` is the rigid row exactly |

A compliant component is free but resisted, so the equation that closes it is force balance,
which needs the load path before it is known. It therefore changes the problem family
(stationarity of a potential; [`problem-mapping.md`](problem-mapping.md) §5). **A spring
preserves the row count and the mobility**: one coordinate freed, one equilibrium condition
added, so a compliant model is the same size as its rigid twin.

**Compliance, not stiffness, is stored.** With stiffness the rigid limit is `k → ∞` and the
Jacobian's conditioning degrades as the physics improves; with compliance it is `c → 0`, the
Jacobian stays bounded, and `c = 0` *is* the rigid row. `c = 1/k`; units m/N (translation),
rad/(N·m) (rotation). Equilibrium rows are in N or N·m, so a mixed-unit residual is
unavoidable, which is why redundant-model tests compare *solutions*, not costs.

---

## 4. Constraint kinds are configuration

A kind is a named mode map in a library file. The package has no built-in library.
[`examples/constraints.yaml`](../examples/constraints.yaml) is the working library the
examples share (`otkd kinds <model>` prints it):

| kind | family | `tx` | `ty` | `tz` | `rx` | `ry` | `rz` |
|---|---|---|---|---|---|---|---|
| `spherical` | frame | locked | locked | locked | free | free | free |
| `revolute` | frame | locked | locked | locked | locked | locked | free |
| `cylindrical` | frame | locked | locked | free | locked | locked | free |
| `planar` | frame | free | free | locked | locked | locked | free |
| `prismatic` | frame | locked | locked | free | locked | locked | locked |
| `universal` | frame | locked | locked | locked | locked | free | free |
| `rigid` | frame | locked | locked | locked | locked | locked | locked |
| `bushed` | frame | spring | spring | spring | spring | spring | spring |
| `distance` | axial | `length: locked` | | | | | |
| `plane-gap` | plane | `gap: locked` | | | | | |

Resolution: one library — `constraints.yaml` beside the topology, or `topology.constraints:`,
**relative to the topology file** — plus inline kinds under `topology.constraint_kinds:` in
the same shape. **Names are unique across the two; there is no shadowing.** A library kind
with an unknown family or component is refused by name.

`family` selects the residual shape. A kind may be **overridden per joint**, which is how a
rigid and a compliant tie rod differ by one word:

```yaml
joints:
  - {name: tie-rod, kind: distance, a: ground, b: up, from: tri, to: tro, modes: {length: spring}}
```

The override needs no name; validation still applies (`spring` needs a compliance, `locked`
must not have one).

Not expressible as a mode map: a **coupling** between components (screw: `d_z − lead·θ_z = 0`,
one row for two coordinates). That is a new family, not a kind (§13).

---

## 5. Joints

```yaml
joints:
  - {name: lca-ground, kind: revolute,  a: ground, b: lca, site: lca-hinge}
  - {name: uca-ground, kind: revolute,  a: ground, b: uca, site: uca-hinge}
  - {name: lca-up,     kind: spherical, a: lca,    b: up,  site: lbj}
  - {name: uca-up,     kind: spherical, a: uca,    b: up,  site: ubj}
  - {name: tie-rod,    kind: distance,  a: ground, b: up,  from: tri, to: tro}
```

`a → b` order signs the free coordinate and the deflection: positive driven rotation turns `b`
positively about the site axis relative to `a`. `a ≠ b`. A joint's name prefixes its rows
(`lca-ground.rz`, `tie-rod.length`); those names are the handles for `drop:`, `check` output
and the export's `iterations[].residual`.

---

## 6. Actuators

```yaml
actuators:
  - {name: lca-drive, joint: lca-ground, dof: rz, effort: position}
```

An actuator names one **free** component of one `frame` joint; it carries no numbers.
`effort: position` prescribes the coordinate through a driver row. A rotational actuator needs
**exactly one** free rotation on its joint: "the angle about this axis" is not a coordinate of
a joint free about two. A `spring` or `locked` component cannot be driven.

`effort: force`/`torque` is accepted by the schema and **not implemented**: `check` counts only
`position` actuators towards mobility, but the compiler adds a driver row for every actuator
([`follow-ups.md`](follow-ups.md)).

The indirection is what lets one topology answer different questions: drive the arm, drive
the road (§10), or hold everything and load it.

---

## 7. Geometry

From `examples/double-wishbone/geometry.yaml`:

```yaml
points:                       # world coordinates at design, metres
  lcaf: [0.300,  0.120, 0.150]
  lcar: [0.300, -0.120, 0.160]
  lbj:  [0.720,  0.010, 0.150]
  ucaf: [0.380,  0.100, 0.480]
  ucar: [0.380, -0.100, 0.470]
  ubj:  [0.680,  0.000, 0.520]
  wc:   [0.760,  0.000, 0.320]
  wco:  [0.860,  0.000, 0.320]
  tri:  [0.330,  0.140, 0.300]
  tro:  [0.700,  0.120, 0.310]
axes:                         # directions
  lca-axis: [0.000000000, -0.999133073,  0.041630545]   # lcaf -> lcar
  uca-axis: [0.000000000, -0.998752339, -0.049937617]   # ucaf -> ucar
joints:                       # per-joint numbers, keyed by joint name
  # tie-rod: {length: 0.370675}          optional; defaults to |tro − tri| at design
  # lca-ground: {compliance: {rz: 1e-6}} for a `spring` component
scalars:
  tyre-radius: 0.200
```

- **x lateral (positive outboard for the corner modelled), y forward, z up; metres.**
- A zero axis is an error; a non-unit axis is normalised **with a warning**. A site's declared
  axes are completed to a right-handed orthonormal frame (z first); an omitted axis takes the
  world axis.
- `length` and `gap` are checks of the design position: `length` defaults to the design
  separation (with a warning); a mismatch over `1e-9` is a fault printing both numbers. A
  `plane` joint must give `gap`.
- `compliance` per component must match the topology's modes exactly (§9 rule 4).
  `stiffness` is accepted instead (`c = 1/k`, exactly one of the two, converted at load; must
  be positive). Nothing downstream sees a stiffness.
- `damping` per component and the `dynamics:` block (gravity, mass, centre of mass, inertia)
  are read only by dynamics ([`dynamics.md`](dynamics.md) §3.1).

---

## 8. The study

```yaml
analysis: kinematics          # or dynamics
drivers:
  - actuator: lca-drive
    law: {kind: linear, from: -0.10, to: 0.10, steps: 81}
axes:                         # geometry numbers swept outside the drivers
  - numbers: [compliance.uca-up.tx, compliance.uca-up.ty, compliance.uca-up.tz]
    law: {kind: table, values: [5.0e-6, 1.0e-6, 1.0e-7, 1.0e-8]}
loads:
  - {site: wc, force: [0, 0, -3500], law: {kind: constant}}
drop: []                      # row names, e.g. [uca-front.ty]
seed: previous                # previous | design
```

- **`law`**: `constant` (`value`), `linear` (`from`, `to`, `steps` inclusive; grid
  `from + k(to − from)/(steps − 1)`), `table` (`values`). All drivers must have the same frame
  count. An actuator the study does not drive is **held at zero**, so mobility is a property of
  model plus study.
- **`loads`**: a force at a site, world axes, with a `constant` law. `torque` and a
  non-constant law are refused at load: the schema reserves them, and no solver reads them. A
  load is an input, never a function of the state; a state-dependent force describes a vehicle, not a mechanism. Loads
  only matter when some component is `spring`; with none, they are ignored.
- **`drop`**: removes named hard, norm or driver rows. It is how the two-leg model is made
  square: the SVD names the dependent rows and the study names one, explicitly, so the diff says
  what was removed. Dropping an independent row leaves the system rank-deficient, and it is
  refused as under-determined.
- **`seed`**: `previous` seeds each frame from the last (follows a branch); `design` restarts
  from the design pose (finds a second assembly).
- **Several drivers** are allowed; `check` rejects a model whose mobility differs from the
  count of position actuators.
- **`axes`** sweep geometry numbers by their compiler names (`compliance.uca-up.tx`,
  `length.tie-rod`, `point.lcaf.2`); one law sets every number named. Axes nest outside the
  drivers, so one run produces a whole stiffness ladder. An unknown name is a fault naming the
  nearest real one. **Each axis value starts a fresh pass from the design pose**, and is
  classified afresh, because a compliance can be swept to zero, and zero is a rigid row.
- **`analysis: dynamics`** needs `duration` (s) and `steps`; drivers are ignored, `solve`
  integrates, `emit --format js` refuses.

---

## 9. Validation: fail at load, name the fault

A configuration error is the list of every fault (file, key, message), not the first.

1. **Names resolve.** Bodies, sites, points, axes, kinds, actuator joints and components; no
   duplicate joint, actuator or kind name; `roles.reference` and `roles.road` are bodies and
   differ; `roles.axle` is two distinct points; exactly one fixed body unless `reference` says
   which.
2. **A `plane` joint's `from` site declares `z`** (the normal).
3. **`a ≠ b`.** A joint from a body to itself is a typo.
4. **Modes and numbers agree.** Every `spring` component has a compliance or stiffness (not
   both); no `locked` one has either; `length`/`gap` match the design to `1e-9`.
5. **The design position satisfies the model.** At the design pose every row is zero to
   `1e-9` (`DESIGN_TOL`); every row that is not is reported. A solver failure then means a bug,
   not a plausible wrong pose.
6. **Mobility equals the position actuators.** At the design pose, with `n` unknowns and `r`
   the rank of the hard + norm + spring rows: require `n − r == #position actuators`.
   Redundancy (`#non-spring rows − their rank`) is printed, not an error. Under-determined
   names the free directions from the **right** null space ("`up` can translate in z");
   over-driven says so. Rank uses `RANK_RTOL = 1e-10` relative to the largest singular value.
   In a dynamics study springs are forces, not constraints, freedom is expected, and any
   redundancy is a fault (it makes the equations of motion singular).
7. **An actuator's target is `free`**, on a `frame` joint, and a rotational one's joint has
   exactly one free rotation.

**Rank, not a Grübler count.** The two-leg model has 21 constraint rows (18 hard, 3 norm)
against 21 unknowns: a count says mobility 0 and rejects the model the chapter exists to
explain. The rank says mobility 1, redundancy 1, which is the truth, and it is free because
the Jacobian is symbolic.

`otkd check <model> [--study FILE]` prints each row (name, group, design residual, unit), then
unknowns, rows, rank, redundancy, mobility, actuators and the verdict. `emit` runs the same
checks first.

---

## 10. The four sections, and a fifth model

| | moving bodies | joints | modes | rows (incl. driver, norm) | unknowns | constraint rank | solver |
|---|---|---|---|---|---|---|---|
| §1 `double-wishbone` | lca, uca, up | revolute ×2, spherical ×2, distance | all `locked` | 17 + 1 + 3 = 21 | 21 | 20 (red. 0) | Newton |
| §2 `double-wishbone-two-leg` | as §1 | revolute, spherical ×2 (upper arm), spherical ×2, distance | all `locked` | 18 + 1 + 3 = 22 | 21 | 20 (red. 1) | least squares |
| §3 | as §2 | as §2 | as §2 | as §2 | as §2 | as §2 | + SVD diagnosis |
| §4 `double-wishbone-compliant` | as §1 | as §1 | `tie-rod.length: spring` | as §1 | as §1 | as §1 | equilibrium, swept in `c` |

The driven range is ±0.10 rad of lower-arm rotation, about ±42 mm of wheel-centre travel on
this 0.42 m arm.

§2's change is the upper arm as two sphericals:

```yaml
  - {name: uca-front, kind: spherical, a: ground, b: uca, site: ucaf}
  - {name: uca-rear,  kind: spherical, a: ground, b: uca, site: ucar}
```

Two point constraints on one body: six rows, five independent. The body can still spin about
the line through the two points, so one row is implied by the others. The freedom (right null
space) and the redundancy (left null space) are two faces of one fact, and §3's SVD shows the
second. §1's hinge is the idealisation of those two points.

§4 is §1 with `modes: {length: spring}` and `tie-rod: {compliance: …}` in geometry;
`compliance: 0` reproduces §1 to floating point. **Its study must carry a load**: with none,
equilibrium gives zero deflection at every stiffness and the ladder is flat (the compliant
example loads the wheel centre with `[0, 0, −3500]` N and `[1800, 0, 0]` N).

`double-wishbone-ubj` moves the compliance to the upper ball joint and sweeps its stiffness
with `axes:`. `ride-height` is the same mechanism with the chassis inertial and the **road**
driven: one `prismatic`, one `plane-gap`, one role, one actuator, no new code
([`problem-mapping.md`](problem-mapping.md) §8). `quarter-car` is the dynamics model
([`dynamics.md`](dynamics.md)).

---

## 11. Python shape

`src/open_textbook/otkd/config/`: `kinds.py` (families, `ConstraintKind`, library loading),
`topology.py`, `geometry.py`, `study.py` (pydantic models of each file) and `model.py`
(`Model`: the four loaded files, resolution, the rules of §9). Each file may carry
`version: 1`; any other value is refused. `Model.with_geometry(g)` swaps the numbers and keeps
the structure.

| model | fields |
|---|---|
| `Topology` | `id`, `constraints`, `bodies` (`fixed`, `points`), `roles`, `sites` (`origin`, `x`, `y`, `z`), `constraint_kinds`, `joints` (`name`, `kind`, `a`, `b`, `site` \| `from`/`to`, `modes`), `actuators` (`name`, `joint`, `dof`, `effort`) |
| `Geometry` | `points`, `axes`, `joints` (`length`, `gap`, `compliance`, `stiffness`, `damping`), `scalars`, `dynamics` |
| `Study` | `analysis`, `drivers`, `axes`, `loads`, `duration`, `steps`, `drop`, `seed` |

---

## 12. Units: one rule

Internally and as authored: metres, radians, newtons, SI per row; right-handed, x outboard,
z up; compliance, not stiffness. There is no unit field. Conversions happen once, at the edge
they cross:

| authored | becomes | where |
|---|---|---|
| `stiffness` | `compliance = 1/k` | load |
| `drop` by row name | a row index | solve |
| radians, metres | degrees and metres, rounded to what a figure draws | export |

The solver never sees a degree and a figure never sees a radian, so a closed form, Newton and
least squares compare without a conversion factor. `meta.travel.unit` tells a figure whether
the driven axis is radians or metres.

---

## 13. Extension points

1. **Coupling families** (screw, gear, rack and pinion) as rows rather than mode maps.
2. **Point-on-line / point-on-plane** families; the row/unknown arithmetic is unchanged.
3. **Preload** (`δ − c f → δ − c(f − f₀)`): breaks the zero design residual on purpose and
   needs its own validation.
4. **Limits**: free until it is not; a piecewise change to the solve loop.

**Invariant:** a model's rows are a function of its topology, geometry and study, and nothing
else. No global state, no per-solver special case, no kind the solver knows by name.
