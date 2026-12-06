# Design record

| document | answers |
|---|---|
| [`config-layer.md`](config-layer.md) | what a model *is*: the file split, components and modes, kinds, joints, actuators, geometry, study, and the validation rules |
| [`problem-mapping.md`](problem-mapping.md) | what is *built*: unknowns, rows, the Jacobian, solver choice from rank, the compliant potential, the solvers, and each example's row table |
| [`dynamics.md`](dynamics.md) | mass, time and reactions on the same model files |
| [`entry-points.md`](entry-points.md) | names, module layout, the CLI, the Python API, and how a bad file fails |
| [`wasm.md`](wasm.md) | the generated kernel (sympy → Rust → WebAssembly), its ABI, and the bundle the book vendors |
| [`follow-ups.md`](follow-ups.md) | agreed work not yet done |

Reading order: `config-layer.md` §1–§3, then `../examples/constraints.yaml`, then
`problem-mapping.md` §8 (the row tables: the whole book in numbers), then `entry-points.md`.

In one sentence: **three files and a library describe a mechanism; a joint is a set of
components, each locked, free or compliant; a constraint kind is a named bundle of those; an
actuator prescribes one free component; and the solver is chosen from the rank of the symbolic
Jacobian, never from a flag.**
