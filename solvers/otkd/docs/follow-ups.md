# Follow-ups

Agreed work not yet done. Each item: what, why, and what done means.

## `effort: force` actuators

**What.** `effort: force`/`torque` is accepted by the schema, and `check` counts only
`position` actuators towards mobility, but `Problem._add_drivers` adds a prescribed driver row
for every actuator. A force actuator therefore behaves as a position actuator held at zero.

**Done means.** A force actuator contributes no driver row and applies its effort in the
equilibrium and dynamics force vectors; a test shows the effort a force actuator needs to hold
a pose equals the reaction a position actuator reports there.

## Load torques and load laws

**What.** `study.yaml` reserves a load's `torque` and a non-constant `law`, and no solver reads
either, so the loader refuses both by name rather than solving a different problem.

**Done means.** A torque enters the equilibrium and dynamics force vectors through the body's
angular Jacobian, a load law varies with the driver frame or with time, both reach the kernel's
`ld` slots, and a test compares each with a hand-computed reaction.

## A compliant chassis

**What.** The tyre-spring model applies its vertical loads at the contact patch: four
`cp-*` points on the uprights, at the design wheel centre's x and y and `z = 0`. The chassis is
fixed, so the four corners do not talk to each other through a body.

**Done means.** A chassis with heave, roll and pitch freedom and a compliance, with a test that
a load at the contact patch reaches the upright through the tyre and that the chassis compliance
changes the answer.

## A five-link front cannot be steered by this rack

**What.** `four-corner-multilink` has a double-wishbone front and a five-link rear. A five-link
front — the same four locating links plus a track rod from a rack at `x = ±0.30 m`,
`y = 1.63 m` to a steering arm at `(0.70, 1.66, 0.33)` — loses the steering before it reaches a
useful angle. The smallest singular value of its 91 × 91 Jacobian is `5.50e-3` at design,
`3.85e-3` at 10 mm of rack travel, `2.09e-3` at 15 mm and `1.31e-3` at 16 mm; Newton fails at
17 mm on `lr-fr.length`, with the front wheel at 3.5°. Five distances locate the upright, and
the toe link cannot both locate it and drive it across a road-car range without approaching the
four-link instant axis.

**Fix.** Keep the double wishbone at the front — the ball joints leave the steering rotation
free — or design a five-link front with the toe link well away from the instant axis and measure
the smallest singular value across the required steer range.

**Done means.** A five-link front ships whose steering range and smallest singular value are
stated and tested, or the item is closed with the double-wishbone front kept.

## A sanity check on the toe curve

**What.** The steering arm was lengthened until bump steer looked believable (±0.6°).

**Done means.** An engineer's review of the toe curve, recorded in the example's geometry.
