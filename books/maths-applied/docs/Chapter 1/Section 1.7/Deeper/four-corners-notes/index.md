---
title: "Study notes: Four corners, and the ground that moves"
kind: study-notes
generated_from: notebooks/suspension/s09_four_corners.py
source_hash: ac5d7e68d6e09a1d
chapter: 1
section: "1.7"
---

:::figure study-notes

# S09 — Four corners, and the ground that moves

S01 to S08 built one corner. This notebook bolts four of them to one chassis, fixes the
car and moves the road under each wheel, which is the convention a moving-ground CFD
run uses. Then it asks what a corner cannot answer: what roll does to the four
cambers, what the rack does to the two front toes, and what yaw does.

The model is 13 moving bodies and 91 unknowns. It is derived once and shipped as a
WebAssembly kernel; this notebook loads that kernel and runs it, so the numbers come
from the bytes the page loads, not from a second implementation.

Book: *Maths Applied* Chapter 1, §1.7 *The full vehicle* and the Review.
Design: `solvers/otkd/docs/config-layer.md`, `docs/dynamics.md` §7 and `docs/wasm.md`.

> **The question.** Four corners share one chassis. With the car held still and the road moving, what does a change of ride height, roll, pitch or steer do to each corner — and what does yaw not do?

> **By the end you can:**
>
> - name the five drives and say which body each moves
> - explain why the front is a double wishbone and the rear a five-link
> - read a camber and a toe from the kernel's world points, and give their signs
> - run the committed kernel from Python and say how closely it agrees with the Python engine, and which one is the reference
> - explain why yaw is not a suspension input in a kinematic model
> - say what the model still cannot answer: load, grip, damping and tyre slip
>
> **Assumes:** S01–S08: the corner, its rows, the sweep, mass and dampers, and the generated kernel.
>
> **How to use it:** predict before you reveal, commit before you check, and move the controls until the equation's behaviour stops surprising you.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-b6b3c6443c" data-nb-payload="{&quot;id&quot;:&quot;pred-b6b3c6443c&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s09 §1&quot;}" markdown="1">

**Predict first.** Try first: the car is fixed and all four roads rise together by 30 mm. What happens to the four corners?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-b6b3c6443c" value="0"><span>Nothing: the car did not move</span></label>
  <label class="nb-option"><input type="radio" name="pred-b6b3c6443c" value="1"><span>Each corner moves into bump, and camber changes at all four</span></label>
  <label class="nb-option"><input type="radio" name="pred-b6b3c6443c" value="2"><span>The wheels stay put and the chassis lifts</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The car is the reference, not the input. The road is the input, and the road just moved 30 mm into the wheel.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The contact row holds each wheel one tyre radius above its own patch, so a rising patch lifts that wheel. Bump changes camber, and the four corners move together.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The chassis is fixed by construction. That is the moving-ground convention: raise the floor, not the car.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: Each corner moves into bump, and camber changes at all four.** The contact row holds each wheel one tyre radius above its own patch, so a rising patch lifts that wheel. Bump changes camber, and the four corners move together.

</details>

</div>

## Warm-up: remember

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s08 §2&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s07 §2&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s05 §1&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The book's corner kernel is compiled once. Which change needs a new kernel?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q0" value="0"><span>Changing the tie-rod length</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q0" value="1"><span>Adding a toe link as a new joint</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q0" value="2"><span>Moving the upper inner pivot 5 mm inboard</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The tie-rod length lives in the `num` block with the other lengths, gaps and compliances, so a page can change it without rebuilding anything.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A new joint is new rows and new symbols, so a new derivation. The topology is fixed at build time; a new joint or body is a re-emit.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A pivot's coordinates are geometry numbers in the `g` block, written at run time by `pack()`. Every number is free; only the topology is fixed.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** Integrated with RK4 after index reduction and never projected, the quarter car's constraint residual grows over the run. Why does it grow at all?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q1" value="0"><span>The saddle-point solve returns inaccurate accelerations</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q1" value="1"><span>Only the constraint&#x27;s second derivative is enforced, so its errors stay</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q1" value="2"><span>Round-off in evaluating the constraints accumulates</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Each solve is accurate to round-off. The trouble is what the solve enforces: the second derivative of $\Phi$, not $\Phi$ itself.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

$\Phi_q\ddot q = \gamma$ says $\ddot\Phi = 0$. Any error the integrator leaves in $\Phi$ or $\dot\Phi$ satisfies that too, so it stays and accumulates: drift.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Round-off is about $10^{-16}$ a step. The residual falls about sixteenfold when the step halves, which is the integration error of an order-4 method, not round-off.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Natural-parameter continuation solves a sweep by

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q2" value="0"><span>fitting one polynomial through all the poses at once</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q2" value="1"><span>solving every frame from the same design pose</span></label>
  <label class="nb-option"><input type="radio" name="quiz-ccd604bea3-q2" value="2"><span>stepping the input and seeding each solve from the previous solution</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-ccd604bea3-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

That is collocation, a different method. Continuation solves one frame at a time.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

That is `seed: design`: it can find a different assembly at each frame, which is the opposite of continuity.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Each frame starts within about one step of its answer, so Newton converges in a few iterations and stays on the same branch.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. Adding a toe link as a new joint.** A new joint is new rows and new symbols, so a new derivation. The topology is fixed at build time; a new joint or body is a re-emit.

**2. Only the constraint's second derivative is enforced, so its errors stay.** $\Phi_q\ddot q = \gamma$ says $\ddot\Phi = 0$. Any error the integrator leaves in $\Phi$ or $\dot\Phi$ satisfies that too, so it stays and accumulates: drift.

**3. stepping the input and seeding each solve from the previous solution.** Each frame starts within about one step of its answer, so Newton converges in a few iterations and stays on the same branch.

</details>

</div>

## 1. Four corners and five drives

The chassis is the fixed body. Each front corner is a double wishbone: a lower arm and
an upper arm, each on a revolute at the chassis, meeting the upright at two spherical
joints. A track rod runs from the rack to the steering arm. Each rear corner is a
five-link: four distance links from the chassis to the upright, and a fifth to the toe
arm. Every road is a body on a vertical slide, and a `plane-gap` row holds the wheel
centre one tyre radius above its patch.

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given four corners joined to one fixed chassis, four road heights $r_i \in \mathbb{R}$ and a rack travel $s \in \mathbb{R}$, find the pose $q \in \mathbb{R}^{91}$ of the thirteen moving bodies and, at each corner, the camber and toe of its axle.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $q$ | $\mathbb{R}^{91}$ | the thirteen moving poses: seven per body, m and dimensionless quaternions |
| $g$ | $\mathbb{R}^{316}$ | the resolved geometry: points, axes, link lengths and tyre gaps |
| $t$ | $\mathbb{R}^{5}$ | the drives: four road heights and the rack travel, m |
| $r_i$ | $\mathbb{R}$ | the road height under corner $i$, m; $i \in \{\mathrm{fr}, \mathrm{fl}, \mathrm{rr}, \mathrm{rl}\}$ |
| $s$ | $\mathbb{R}$ | the rack's lateral travel, m; positive moves it to the right |
| $\Phi$ | $\mathbb{R}^{91} \times \mathbb{R}^{316} \times \mathbb{R}^{5} \to \mathbb{R}^{91}$ | joints, norm rows, drivers and four contacts |
| $\mathrm{wc}_i, \mathrm{patch}_i$ | $\mathbb{R}^{3}$ | the wheel centre and its road patch, m, world axes |
| $\kappa_i$ | $\mathbb{R} \to \mathbb{R}$ | camber: $\arcsin(-n_z)$ from the axle $n$, degrees |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Each road height $r_i$ is written into the drive block and moves the road body on its slide; the contact row then holds $\mathrm{wc}_i$ one tyre radius above $\mathrm{patch}_i$, so the upright follows. The rack travel $s$ moves one prismatic body, and the two front track rods turn that motion into the steering rotation of the front uprights. The solved pose $q$ is read through $\Phi$; camber and toe come from each upright's axle, not from a stored output.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$q$ — thirteen bodies, not four</summary>

Each moving body contributes seven unknowns: three positions in m and a unit quaternion. The chassis is fixed and contributes none. The rack and the four roads are bodies too, so the count is 13 × 7 = 91.

</details>

<details class="nb-fold" markdown="1">
<summary>$r_i$ — the road moves, the car does not</summary>

A moving-ground wind-tunnel run keeps the car still and drives the road, so the suspension sees the relative motion a road car sees against a fixed floor. The chassis is the inertial frame here.

</details>

<details class="nb-fold" markdown="1">
<summary>front double wishbone, rear five-link</summary>

A five-link locates an upright in five degrees of freedom and leaves one. The rack must drive a steered degree of freedom, so the front needs the steering rotation the ball joints leave free. S09 §4 measures what happens when a fifth link is asked to do both.

</details>

<details class="nb-fold" markdown="1">
<summary>camber and toe — sign conventions</summary>

Camber is positive when the top of the wheel leans outboard, from $\arcsin(-n_z)$ on the unit axle $n = (\mathrm{wco} - \mathrm{wc}) / \lVert \mathrm{wco} - \mathrm{wc} \rVert$. Toe is the change of the axle's plan-view heading from its design heading, positive for toe-in.

</details>

</details>

</details>

<div class="nb-svg">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 430" role="img" aria-label="Four-corner suspension on a single-seater, seen from above and to one side"><polygon points="582.3,211.6 640.9,228.7 694.1,198.3 635.5,181.2" fill="currentColor" fill-opacity="0.04" stroke="currentColor" stroke-opacity="0.18" stroke-width="0.8"/><polygon points="375.8,151.5 434.4,168.6 487.6,138.1 429.0,121.1" fill="currentColor" fill-opacity="0.04" stroke="currentColor" stroke-opacity="0.18" stroke-width="0.8"/><polygon points="258.9,396.3 317.5,413.4 370.8,383.0 312.1,365.9" fill="currentColor" fill-opacity="0.04" stroke="currentColor" stroke-opacity="0.18" stroke-width="0.8"/><polygon points="52.4,336.2 111.0,353.3 164.3,322.8 105.6,305.8" fill="currentColor" fill-opacity="0.04" stroke="currentColor" stroke-opacity="0.18" stroke-width="0.8"/><polygon points="442.6,119.5 442.6,92.6 459.7,82.8 459.7,109.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="485.2,97.2 442.6,84.8 436.6,104.4 479.2,116.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="487.2,77.7 444.6,65.3 442.6,84.8 485.2,97.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="479.2,116.8 436.6,104.4 427.5,121.6 470.1,134.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="485.2,60.4 442.6,48.0 444.6,65.3 487.2,77.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="470.1,134.0 427.5,121.6 416.3,134.4 459.0,146.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="479.2,47.7 436.6,35.2 442.6,48.0 485.2,60.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="459.0,146.8 416.3,134.4 404.4,141.2 447.1,153.6" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="430.0,73.3 428.7,84.7 425.3,96.1 420.0,106.2 413.4,113.6 406.5,117.6 400.0,117.6 394.7,113.6 391.2,106.1 390.0,96.1 391.2,84.7 394.7,73.3 400.0,63.2 406.5,55.8 413.4,51.8 420.0,51.8 425.3,55.8 428.7,63.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="444.6,65.3 442.6,84.8 436.6,104.4 427.5,121.6 416.3,134.4 404.4,141.2 393.3,141.2 384.1,134.4 378.2,121.6 376.1,104.4 378.2,84.8 384.1,65.2 393.3,48.0 404.4,35.2 416.3,28.4 427.5,28.4 436.6,35.2 442.6,48.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="470.1,40.8 427.5,28.4 436.6,35.2 479.2,47.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="447.1,153.6 404.4,141.2 393.3,141.2 435.9,153.6" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="562.3,135.1 583.6,141.3 583.6,132.3 562.3,126.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="562.3,135.1 562.3,126.1 538.0,126.5 538.0,148.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="459.0,40.8 416.3,28.4 427.5,28.4 470.1,40.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="435.9,153.6 393.3,141.2 384.1,134.4 426.8,146.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="442.6,119.5 669.1,185.4 686.2,175.7 459.7,109.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="562.3,135.1 583.6,141.3 570.0,158.2 538.0,148.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="487.2,77.7 485.2,97.2 479.2,116.8 470.1,134.0 459.0,146.8 447.1,153.6 435.9,153.6 426.8,146.8 420.8,134.0 418.8,116.8 420.8,97.2 426.8,77.6 435.9,60.4 447.1,47.6 459.0,40.8 470.1,40.8 479.2,47.7 485.2,60.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="473.4,85.9 472.2,97.4 468.7,108.8 463.4,118.8 456.9,126.3 449.9,130.2 443.4,130.2 438.1,126.3 434.6,118.8 433.4,108.7 434.6,97.3 438.1,85.9 443.4,75.9 449.9,68.4 456.9,64.4 463.4,64.5 468.7,68.4 472.2,75.9" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="562.3,126.1 583.6,132.3 570.0,135.8 538.0,126.5" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="447.1,47.6 404.4,35.2 416.3,28.4 459.0,40.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="583.6,141.3 583.6,132.3 570.0,135.8 570.0,158.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="426.8,146.8 384.1,134.4 378.2,121.6 420.8,134.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="538.0,148.9 538.0,126.5 503.4,121.4 503.4,163.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="435.9,60.4 393.3,48.0 404.4,35.2 447.1,47.6" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="420.8,134.0 378.2,121.6 376.1,104.4 418.8,116.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="538.0,148.9 570.0,158.2 551.3,177.2 503.4,163.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="426.8,77.6 384.1,65.2 393.3,48.0 435.9,60.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="418.8,116.8 376.1,104.4 378.2,84.8 420.8,97.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="420.8,97.2 378.2,84.8 384.1,65.2 426.8,77.6" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="538.0,126.5 570.0,135.8 551.3,135.4 503.4,121.4" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="570.0,158.2 570.0,135.8 551.3,135.4 551.3,177.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="503.4,163.3 503.4,121.4 481.9,111.2 481.9,171.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="503.4,163.3 551.3,177.2 540.5,188.0 481.9,171.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="643.1,164.5 685.7,176.9 691.7,157.4 649.1,144.9" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="649.1,144.9 691.7,157.4 693.8,137.8 651.1,125.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="634.0,181.7 676.6,194.2 685.7,176.9 643.1,164.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="503.4,121.4 551.3,135.4 540.5,128.2 481.9,111.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="669.1,185.4 669.1,158.5 686.2,148.7 686.2,175.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="481.9,171.0 481.9,111.2 437.2,116.0 437.2,192.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="551.3,177.2 551.3,135.4 540.5,128.2 540.5,188.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="651.1,125.4 693.8,137.8 691.7,120.6 649.1,108.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="622.8,194.5 665.5,206.9 676.6,194.2 634.0,181.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="481.9,171.0 540.5,188.0 509.1,213.2 437.2,192.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="649.1,108.1 691.7,120.6 685.7,107.8 643.1,95.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="610.9,201.3 653.6,213.7 665.5,206.9 622.8,194.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="596.5,156.2 597.7,166.3 601.2,173.7 606.5,177.7 613.0,177.7 619.9,173.7 626.5,166.3 631.8,156.2 635.2,144.8 636.5,133.4 635.2,123.4 631.8,115.9 626.5,111.9 619.9,111.9 613.0,115.9 606.5,123.3 601.2,133.4 597.7,144.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="582.6,164.5 584.7,181.7 590.6,194.5 599.8,201.3 610.9,201.3 622.8,194.5 634.0,181.7 643.1,164.5 649.1,144.9 651.1,125.4 649.1,108.1 643.1,95.4 634.0,88.5 622.8,88.5 610.9,95.3 599.8,108.1 590.6,125.3 584.7,144.9" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="643.1,95.4 685.7,107.8 676.6,101.0 634.0,88.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="599.8,201.3 642.4,213.7 653.6,213.7 610.9,201.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="481.9,111.2 540.5,128.2 509.1,137.0 437.2,116.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="540.5,188.0 540.5,128.2 509.1,137.0 509.1,213.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="634.0,88.5 676.6,101.0 665.5,100.9 622.8,88.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="590.6,194.5 633.3,206.9 642.4,213.7 599.8,201.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="437.2,192.2 437.2,116.0 390.4,130.3 390.4,215.5" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="625.3,176.9 627.3,194.1 633.3,206.9 642.4,213.7 653.6,213.7 665.5,206.9 676.6,194.2 685.7,176.9 691.7,157.4 693.8,137.8 691.7,120.6 685.7,107.8 676.6,101.0 665.5,100.9 653.6,107.7 642.4,120.5 633.3,137.7 627.3,157.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="639.9,168.9 641.1,178.9 644.6,186.4 649.9,190.3 656.4,190.3 663.4,186.4 669.9,178.9 675.2,168.9 678.7,157.5 679.9,146.0 678.7,136.0 675.2,128.5 669.9,124.6 663.4,124.6 656.4,128.5 649.9,136.0 644.6,146.0 641.1,157.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="437.2,192.2 509.1,213.2 470.3,238.8 390.4,215.5" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="622.8,88.5 665.5,100.9 653.6,107.7 610.9,95.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="584.7,181.7 627.3,194.1 633.3,206.9 590.6,194.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="359.0,209.0 388.3,217.5 388.3,184.6 359.0,176.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="359.0,209.0 359.0,176.1 317.7,183.8 317.7,225.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="610.9,95.3 653.6,107.7 642.4,120.5 599.8,108.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="359.0,209.0 388.3,217.5 352.3,235.8 317.7,225.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="582.6,164.5 625.3,176.9 627.3,194.1 584.7,181.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="599.8,108.1 642.4,120.5 633.3,137.7 590.6,125.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="584.7,144.9 627.3,157.3 625.3,176.9 582.6,164.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="590.6,125.3 633.3,137.7 627.3,157.3 584.7,144.9" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="437.2,116.0 509.1,137.0 470.3,153.6 390.4,130.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="359.0,176.1 388.3,184.6 352.3,193.9 317.7,183.8" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="388.3,217.5 388.3,184.6 352.3,193.9 352.3,235.8" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="509.1,213.2 509.1,137.0 470.3,153.6 470.3,238.8" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="390.4,215.5 390.4,130.3 340.1,159.7 340.1,241.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="390.4,215.5 470.3,238.8 425.4,266.7 340.1,241.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="317.7,225.7 317.7,183.8 273.4,222.0 273.4,257.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="317.7,225.7 352.3,235.8 302.7,266.4 273.4,257.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="462.9,239.2 492.2,247.8 492.2,214.9 462.9,206.4" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="462.9,239.2 462.9,206.4 432.2,217.2 432.2,259.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="462.9,239.2 492.2,247.8 466.9,269.1 432.2,259.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="317.7,183.8 352.3,193.9 302.7,230.5 273.4,222.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="352.3,235.8 352.3,193.9 302.7,230.5 302.7,266.4" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="390.4,130.3 470.3,153.6 425.4,184.5 340.1,159.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="437.9,161.2 584.4,203.8 308.6,361.4 162.1,318.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="390.4,159.3 417.0,167.0 417.0,149.1 390.4,141.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="470.3,238.8 470.3,153.6 425.4,184.5 425.4,266.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="390.4,159.3 390.4,141.3 366.0,138.7 366.0,171.6" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="462.9,206.4 492.2,214.9 466.9,227.3 432.2,217.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="390.4,159.3 417.0,167.0 403.3,182.4 366.0,171.6" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="340.1,241.9 340.1,159.7 295.2,196.6 295.2,269.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="492.2,247.8 492.2,214.9 466.9,227.3 466.9,269.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="340.1,241.9 425.4,266.7 375.2,293.1 295.2,269.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="390.4,141.3 417.0,149.1 403.3,149.6 366.0,138.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="417.0,167.0 417.0,149.1 403.3,149.6 403.3,182.4" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="366.0,171.6 403.3,182.4 403.3,149.6 366.0,138.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="273.4,257.9 273.4,222.0 245.8,258.2 245.8,285.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="273.4,257.9 302.7,266.4 267.1,291.3 245.8,285.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="432.2,259.0 432.2,217.2 377.3,252.3 377.3,288.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="432.2,259.0 466.9,269.1 406.6,296.7 377.3,288.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="273.4,222.0 302.7,230.5 267.1,264.4 245.8,258.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="340.1,159.7 425.4,184.5 375.2,219.9 295.2,196.6" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="302.7,266.4 302.7,230.5 267.1,264.4 267.1,291.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="425.4,266.7 425.4,184.5 375.2,219.9 375.2,293.1" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="432.2,217.2 466.9,227.3 406.6,260.8 377.3,252.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="466.9,269.1 466.9,227.3 406.6,260.8 406.6,296.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="245.8,285.1 267.1,291.3 267.1,264.4 245.8,258.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="295.2,269.9 295.2,196.6 253.6,247.5 253.6,302.8" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="295.2,269.9 375.2,293.1 312.2,319.9 253.6,302.8" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="377.3,288.1 377.3,252.3 331.0,283.0 331.0,309.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="377.3,288.1 406.6,296.7 352.4,316.2 331.0,309.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="295.2,196.6 375.2,219.9 312.2,264.6 253.6,247.5" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="161.8,282.0 119.2,269.5 113.2,289.1 155.9,301.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="163.9,262.4 121.2,250.0 119.2,269.5 161.8,282.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="377.3,252.3 406.6,260.8 352.4,289.2 331.0,283.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="155.9,301.5 113.2,289.1 104.1,306.3 146.8,318.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="406.6,296.7 406.6,260.8 352.4,289.2 352.4,316.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="375.2,293.1 375.2,219.9 312.2,264.6 312.2,319.9" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="161.8,245.1 119.2,232.7 121.2,250.0 163.9,262.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="146.8,318.7 104.1,306.3 92.9,319.1 135.6,331.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="331.0,309.9 352.4,316.2 352.4,289.2 331.0,283.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="155.9,232.4 113.2,219.9 119.2,232.7 161.8,245.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="135.6,331.5 92.9,319.1 81.1,325.9 123.7,338.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="253.6,302.8 253.6,247.5 215.4,295.3 215.4,332.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="253.6,302.8 312.2,319.9 255.3,344.3 215.4,332.7" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="106.6,258.0 105.4,269.4 101.9,280.8 96.6,290.9 90.1,298.3 83.1,302.3 76.6,302.3 71.3,298.3 67.8,290.9 66.6,280.8 67.8,269.4 71.3,258.0 76.6,247.9 83.1,240.5 90.1,236.5 96.6,236.5 101.9,240.5 105.4,247.9" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="121.2,250.0 119.2,269.5 113.2,289.1 104.1,306.3 92.9,319.1 81.1,325.9 69.9,325.9 60.8,319.1 54.8,306.3 52.8,289.1 54.8,269.5 60.8,249.9 69.9,232.7 81.1,219.9 92.9,213.1 104.1,213.1 113.2,219.9 119.2,232.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="146.8,225.5 104.1,213.1 113.2,219.9 155.9,232.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="123.7,338.3 81.1,325.9 69.9,325.9 112.5,338.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="253.6,247.5 312.2,264.6 255.3,307.0 215.4,295.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="135.6,225.5 92.9,213.1 104.1,213.1 146.8,225.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="112.5,338.3 69.9,325.9 60.8,319.1 103.4,331.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="312.2,319.9 312.2,264.6 255.3,307.0 255.3,344.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="163.9,262.4 161.8,282.0 155.9,301.5 146.8,318.7 135.6,331.5 123.7,338.3 112.5,338.3 103.4,331.5 97.5,318.7 95.4,301.5 97.5,281.9 103.4,262.3 112.5,245.1 123.7,232.3 135.6,225.5 146.8,225.5 155.9,232.4 161.8,245.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="150.0,270.6 148.8,282.1 145.3,293.5 140.0,303.5 133.5,311.0 126.6,314.9 120.0,314.9 114.7,311.0 111.3,303.5 110.1,293.4 111.3,282.0 114.7,270.6 120.0,260.6 126.6,253.1 133.5,249.1 140.0,249.2 145.3,253.1 148.8,260.6" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="123.7,232.3 81.1,219.9 92.9,213.1 135.6,225.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="103.4,331.5 60.8,319.1 54.8,306.3 97.5,318.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="215.4,332.7 215.4,295.3 198.2,322.8 198.2,348.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="215.4,332.7 255.3,344.3 224.9,356.0 198.2,348.2" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="112.5,245.1 69.9,232.7 81.1,219.9 123.7,232.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="97.5,318.7 54.8,306.3 52.8,289.1 95.4,301.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="215.4,295.3 255.3,307.0 224.9,330.6 198.2,322.8" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="103.4,262.3 60.8,249.9 69.9,232.7 112.5,245.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="95.4,301.5 52.8,289.1 54.8,269.5 97.5,281.9" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="97.5,281.9 54.8,269.5 60.8,249.9 103.4,262.3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="255.3,344.3 255.3,307.0 224.9,330.6 224.9,356.0" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="198.2,348.2 224.9,356.0 224.9,330.6 198.2,322.8" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="137.3,251.9 137.3,198.1 124.0,205.7 124.0,259.5" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="319.7,349.2 362.4,361.6 368.3,342.1 325.7,329.7" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="325.7,329.7 368.3,342.1 370.4,322.5 327.7,310.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="310.6,366.4 353.3,378.9 362.4,361.6 319.7,349.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="327.7,310.1 370.4,322.5 368.3,305.3 325.7,292.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="299.4,379.2 342.1,391.6 353.3,378.9 310.6,366.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="325.7,292.8 368.3,305.3 362.4,292.5 319.7,280.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="287.6,386.0 330.2,398.4 342.1,391.6 299.4,379.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="137.3,222.0 270.6,260.8 257.3,268.4 124.0,229.6" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="273.1,340.9 274.3,351.0 277.8,358.4 283.1,362.4 289.6,362.4 296.6,358.4 303.1,351.0 308.4,340.9 311.9,329.5 313.1,318.1 311.9,308.1 308.4,300.6 303.1,296.6 296.6,296.6 289.6,300.6 283.1,308.0 277.8,318.1 274.3,329.5" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="259.3,349.2 261.3,366.4 267.3,379.2 276.4,386.0 287.6,386.0 299.4,379.2 310.6,366.4 319.7,349.2 325.7,329.7 327.7,310.1 325.7,292.8 319.7,280.1 310.6,273.2 299.4,273.2 287.6,280.0 276.4,292.8 267.3,310.0 261.3,329.6" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="319.7,280.1 362.4,292.5 353.3,285.7 310.6,273.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="276.4,386.0 319.0,398.4 330.2,398.4 287.6,386.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="310.6,273.2 353.3,285.7 342.1,285.7 299.4,273.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="267.3,379.2 309.9,391.6 319.0,398.4 276.4,386.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="301.9,361.6 304.0,378.8 309.9,391.6 319.0,398.4 330.2,398.4 342.1,391.6 353.3,378.9 362.4,361.6 368.3,342.1 370.4,322.5 368.3,305.3 362.4,292.5 353.3,285.7 342.1,285.7 330.2,292.4 319.0,305.2 309.9,322.4 304.0,342.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="316.6,353.6 317.8,363.6 321.2,371.1 326.5,375.0 333.1,375.0 340.0,371.1 346.5,363.6 351.8,353.6 355.3,342.2 356.5,330.7 355.3,320.7 351.8,313.2 346.5,309.3 340.0,309.3 333.1,313.2 326.5,320.7 321.2,330.7 317.8,342.1" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="299.4,273.2 342.1,285.7 330.2,292.4 287.6,280.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="270.6,290.7 270.6,236.8 257.3,244.4 257.3,298.3" fill="currentColor" fill-opacity="0.07" stroke="currentColor" stroke-opacity="0.3" stroke-width="0.9" stroke-linejoin="round"/><polygon points="261.3,366.4 304.0,378.8 309.9,391.6 267.3,379.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="287.6,280.0 330.2,292.4 319.0,305.2 276.4,292.8" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="259.3,349.2 301.9,361.6 304.0,378.8 261.3,366.4" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="276.4,292.8 319.0,305.2 309.9,322.4 267.3,310.0" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="261.3,329.6 304.0,342.0 301.9,361.6 259.3,349.2" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polygon points="267.3,310.0 309.9,322.4 304.0,342.0 261.3,329.6" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-opacity="0.22" stroke-width="0.9" stroke-linejoin="round"/><polyline points="569.6,154.0 542.9,167.8" fill="none" stroke="currentColor" opacity="0.4" stroke-width="1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="569.6,154.0 632.8,186.8 542.9,167.8" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="574.3,92.8 550.6,109.4" fill="none" stroke="currentColor" opacity="0.4" stroke-width="1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="574.3,92.8 627.8,111.4 550.6,109.4" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="601.6,154.9 641.5,145.1" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round"/><polyline points="632.8,186.8 627.8,111.4" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="632.8,186.8 638.2,151.1 627.8,111.4" fill="none" stroke="currentColor" opacity="0.8" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/><polyline points="638.2,151.1 652.8,155.4" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="632.8,186.8 551.0,89.4" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="545.2,101.6 551.0,89.4" fill="none" stroke="currentColor" opacity="0.8" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><polyline points="545.2,101.6 540.5,92.4" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="538.6,93.4 540.0,88.5 533.7,88.0 535.1,83.1 528.9,82.6 530.3,77.7 524.1,77.1 525.4,72.2" fill="none" stroke="currentColor" opacity="0.3" stroke-width="0.9" stroke-linejoin="round" stroke-linecap="round"/><polyline points="526.9,141.6 500.3,155.4" fill="none" stroke="currentColor" opacity="0.4" stroke-width="1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="526.9,141.6 440.9,130.9 500.3,155.4" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="518.4,76.5 494.6,93.1" fill="none" stroke="currentColor" opacity="0.4" stroke-width="1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="518.4,76.5 444.0,57.9 494.6,93.1" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="441.7,108.4 455.0,90.8" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round"/><polyline points="440.9,130.9 444.0,57.9" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="440.9,130.9 431.7,91.0 444.0,57.9" fill="none" stroke="currentColor" opacity="0.8" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/><polyline points="431.7,91.0 417.0,86.7" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="440.9,130.9 492.3,72.3" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="486.6,84.5 492.3,72.3" fill="none" stroke="currentColor" opacity="0.8" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><polyline points="486.6,84.5 481.9,75.3" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="480.0,76.4 485.9,72.8 484.3,73.6 490.2,70.0 488.5,70.8 494.5,67.2 492.8,68.0 498.8,64.5" fill="none" stroke="currentColor" opacity="0.3" stroke-width="0.9" stroke-linejoin="round" stroke-linecap="round"/><polyline points="219.6,354.0 294.2,380.2" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="204.3,361.2 279.0,387.4" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="228.1,290.5 292.1,303.2" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="212.0,302.8 275.9,313.9" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="223.0,325.2 301.0,339.6" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round"/><polyline points="294.2,380.2 279.0,387.4 275.9,313.9 292.1,303.2" fill="none" stroke="currentColor" opacity="0.3" stroke-width="0.9" stroke-linejoin="round" stroke-linecap="round"/><polyline points="294.2,380.2 292.1,303.2" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="294.2,380.2 314.8,335.8 292.1,303.2" fill="none" stroke="currentColor" opacity="0.8" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/><polyline points="314.8,335.8 329.5,340.1" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="294.2,380.2 254.2,258.9" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="259.9,264.6 254.2,258.9" fill="none" stroke="currentColor" opacity="0.8" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><polyline points="259.9,264.6 264.6,249.9" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="262.7,251.0 264.4,245.9 258.5,245.2 260.1,240.2 254.2,239.5 255.8,234.4 249.9,233.7 251.5,228.7" fill="none" stroke="currentColor" opacity="0.3" stroke-width="0.9" stroke-linejoin="round" stroke-linecap="round"/><polyline points="176.9,341.6 102.3,324.3" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="161.7,348.8 87.1,331.5" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="172.2,274.3 108.2,249.7" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="156.0,286.5 92.1,260.4" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="169.7,309.7 114.5,285.3" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round"/><polyline points="102.3,324.3 87.1,331.5 92.1,260.4 108.2,249.7" fill="none" stroke="currentColor" opacity="0.3" stroke-width="0.9" stroke-linejoin="round" stroke-linecap="round"/><polyline points="102.3,324.3 108.2,249.7" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="102.3,324.3 108.3,275.7 108.2,249.7" fill="none" stroke="currentColor" opacity="0.8" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/><polyline points="108.3,275.7 93.7,271.5" fill="none" stroke="currentColor" opacity="0.55" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="102.3,324.3 195.6,241.8" fill="none" stroke="currentColor" opacity="0.6" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><polyline points="201.3,247.5 195.6,241.8" fill="none" stroke="currentColor" opacity="0.8" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><polyline points="201.3,247.5 206.0,232.8" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/><polyline points="204.1,233.9 210.4,230.2 209.0,230.8 215.2,227.1 213.8,227.7 220.0,224.0 218.6,224.6 224.9,220.9" fill="none" stroke="currentColor" opacity="0.3" stroke-width="0.9" stroke-linejoin="round" stroke-linecap="round"/><polyline points="432.2,134.9 441.7,99.6" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/><polyline points="441.7,99.6 401.8,122.4" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/><polyline points="401.8,122.4 392.3,160.7" fill="none" stroke="currentColor" opacity="0.45" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></svg>
</div>

<!-- table:cards -->

| part | bodies | unknowns |
| --- | --- | --- |
| chassis | 0 | 0 |
| rack | 1 | 7 |
| front upright ×2 | 2 | 14 |
| front lower arm ×2 | 2 | 14 |
| front upper arm ×2 | 2 | 14 |
| rear upright ×2 | 2 | 14 |
| road ×4 | 4 | 28 |

The picture is a drawing, not a millimetre model: the panels are simplified, but every wheel centre, ball joint and track rod is the kernel's own world point at the solved pose, and the panels are depth-sorted so the near side hides the far side.

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-13aac69ded" data-nb-payload="{&quot;id&quot;:&quot;pred-13aac69ded&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §2&quot;}" markdown="1">

**Predict first.** The committed kernel is generated from the same SymPy derivation as the Python engine. Which one is the reference when they are compared?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-13aac69ded" value="0"><span>Python: the kernel is generated from it, so a gap means the artefact is stale</span></label>
  <label class="nb-option"><input type="radio" name="pred-13aac69ded" value="1"><span>The kernel: it is the artefact that ships, so the page defines the answer</span></label>
  <label class="nb-option"><input type="radio" name="pred-13aac69ded" value="2"><span>Neither: both are checked against a closed form</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

otkd's conformance rule is one-way. The emitter never re-derives, so a disagreement cannot be a second opinion.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The page is the consumer, not the definition. Shipping a wrong kernel would make the book agree with itself and still be wrong.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A closed form exists for the front view of one corner, not for a 91-unknown four-corner mechanism. The reference is the Python engine.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: Python: the kernel is generated from it, so a gap means the artefact is stale.** otkd's conformance rule is one-way. The emitter never re-derives, so a disagreement cannot be a second opinion.

</details>

</div>

## 2. The crate: the kernel the page loads

`learn.wasm.Kernel` instantiates the committed `kernel.wasm` with `wasmtime` and
addresses the one `f64` arena through the exported `MEM` global. It is the same module
a browser instantiates: 270 KB of wasm, 91 unknowns, `square` Newton compiled in.

The derivation is not repeated. Compiling this model takes 1 min 47 s and emitting it
2 min 30 s; the notebook would miss its ten-second budget, and a page could not do it
at all. The kernel is the artefact that makes the model shippable.

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given the module's arena blocks $b \in B$ with sizes $s_b$ and offsets $o_b$, and the payload `out.js` the Python engine wrote for the same sweep, find the largest disagreement $\max_i \lVert p_i^{\mathrm{wasm}} - p_i^{\mathrm{py}} \rVert_\infty$ over the world points at every frame.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $B$ | $\text{finite set}$ | the blocks `q, g, t, out, jac, met, world, pts, axs, num` |
| $s_b, o_b$ | $\mathbb{N}$ | size and offset of block $b$, in f64 slots |
| $\mathcal{A}$ | $\mathbb{R}^{N}$ | the arena `MEM`, addressed as `MEM.value / 8 + o_b` |
| $p_i^{\mathrm{wasm}}$ | $\mathbb{R}^{3}$ | a world point from the kernel at frame $i$, m |
| $p_i^{\mathrm{py}}$ | $\mathbb{R}^{3}$ | the same point from the committed Python payload, m |
| $\tau$ | $\mathbb{R}_{>0}$ | the conformance tolerance for a point, m |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The manifest fixes the blocks $B$ and the slot sizes $s_b$; the loader uses $o_b$ to find each block inside one `f64` arena. For each payload frame $i$, the same drive vector is written into `t`, the kernel solves, and `world()` fills the `world` block. Comparing each $p_i^{\mathrm{wasm}}$ with $p_i^{\mathrm{py}}$ measures whether the committed bytes still compute the derivation; $\tau$ is a tolerance, not bit equality, because the kernel calls `sqrt` and evaluates a reordered program.

</details>

</details>

<!-- table:cards -->

| block | offset (slots) | size (slots) | holds |
| --- | --- | --- | --- |
| q | 0 | 91 | the 91 pose unknowns |
| g | 91 | 316 | the resolved geometry |
| t | 407 | 5 | the five drives |
| out | 412 | 91 | the 91 residual rows |
| jac | 503 | 8281 | the 91 × 91 Jacobian |
| met | 8784 | 10 | camber, toe and the front axle's centres |
| world | 8794 | 147 | every geometry point, for the drawing |
| pts | 8941 | 147 | raw points, before pack() |
| axs | 9088 | 18 | raw axes, before pack() |
| num | 9106 | 16 | lengths, gaps and compliances |

`books/maths-applied/docs/assets/data/otkd/models/four-corner-multilink/kernel` is the only file the notebook reads for the model. The payload is the second witness.

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-13aac69ded" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

Across 41 frames the largest disagreement is **5.00e-07 m**, at frame 36. That is round-off in a reordered program, not a mechanism error: the two implementations agree to the last few bits of a double. The Python payload is the reference; the kernel is the artefact that ships.

<!-- table:cards -->

| frame | road-fr (mm) | largest |wasm − python| (m) |
| --- | --- | --- |
| 0 | -40 | 3.69e-07 |
| 10 | -20 | 4.95e-07 |
| 20 | 0 | 4.97e-14 |
| 30 | 20 | 3.72e-07 |
| 40 | 40 | 4.74e-07 |

</details>

</div>

<details class="nb-breaks" markdown="1">
<summary>When the compiled kernel breaks</summary>

- **Assumes:** it is the same derivation as the Python engine
- **When it fails:** the two disagree
- **Check:** re-emit the model and compare `kernel.rs` byte for byte; a difference means the bundle was built from an older derivation, not that wasm arithmetic is wrong.

</details>

## 3. Ride height, roll and pitch

The three body inputs are not new unknowns: they are a recipe for the four road
heights. Heave lifts every road, roll lifts the left over the right, pitch lifts the
front over the rear. Each corner then solves its own pose, and the table reads the
four results.

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a heave $h$, a roll $r$ and a pitch $p$, define the four road heights and find the wheel travel and camber at each corner; then say which corner's camber is most negative.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $h$ | $\mathbb{R}$ | heave: every road rises by $h$, m |
| $r$ | $\mathbb{R}$ | roll: the left roads rise by $r/2$ over the right, m |
| $p$ | $\mathbb{R}$ | pitch: the front roads rise by $p/2$ over the rear, m |
| $r_i$ | $\mathbb{R}$ | the road height at corner $i$, m, from $h$, $r$, $p$ |
| $\Delta z_i$ | $\mathbb{R}$ | wheel travel against the design height, m |
| $\kappa_i$ | $\mathbb{R}$ | camber at corner $i$, degrees |
| $i$ | $\{\mathrm{fr}, \mathrm{fl}, \mathrm{rr}, \mathrm{rl}\}$ | the corner index |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The three body numbers $h, r, p$ are a linear map to four road heights: $r_{\mathrm{fr}} = h + p/2 - r/2$ and its mirrors. Each $r_i$ is written into the drive block, the contact row moves that wheel with its road, and $\Delta z_i$ and $\kappa_i$ are read from the solved world points.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$r$ — the road difference, not the body angle</summary>

Roll is expressed as a difference of road heights, in m, not as an angle. Across a 1.55 m track, 30 mm of difference is about 1.1° of body roll; the model never needs the angle.

</details>

<details class="nb-fold" markdown="1">
<summary>$\Delta z_i$ — wheel travel, not ride height</summary>

Ride height is the chassis above the ground; with the chassis fixed, the ground moves instead. Wheel travel is the wheel centre's rise from its design height, which is what a bump curve is plotted against.

</details>

</details>

</details>

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-d6d09e9e01" data-nb-payload="{&quot;id&quot;:&quot;pred-d6d09e9e01&quot;,&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §3&quot;}" markdown="1">

**Predict first.** Positive roll raises the left-hand roads over the right. Which front corner gains the most negative camber?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-d6d09e9e01" value="0"><span>The left, because its road rises and the corner is compressed</span></label>
  <label class="nb-option"><input type="radio" name="pred-d6d09e9e01" value="1"><span>The right, because its road falls and the corner extends</span></label>
  <label class="nb-option"><input type="radio" name="pred-d6d09e9e01" value="2"><span>Neither: camber depends only on the rack</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Raising the patch lifts the wheel into bump, and in bump this corner's camber goes negative.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Droop moves camber the other way: the right corner becomes less negative.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The rack controls toe, not camber. Camber follows the upright's rotation about the fore-aft axis.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: The left, because its road rises and the corner is compressed.** Raising the patch lifts the wheel into bump, and in bump this corner's camber goes negative.

</details>

</div>

:::figure nb-s09-rig

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-b6b3c6443c" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| corner | road (mm) | travel (mm) | camber |
| --- | --- | --- | --- |
| fr | 30 | 30 | -0.55 |
| fl | 30 | 30 | -0.55 |
| rr | 30 | 30 | -0.42 |
| rl | 30 | 30 | -0.42 |

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-d6d09e9e01" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| corner | road (mm) | travel (mm) | camber |
| --- | --- | --- | --- |
| fr | -15 | -15 | 0.25 |
| fl | 15 | 15 | -0.26 |
| rr | -15 | -15 | 0.21 |
| rl | 15 | 15 | -0.21 |

</details>

</div>

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:35.0,&quot;tolerance&quot;:0.2}" markdown="1">

**Practice A.** With heave 20 mm and roll 30 mm (left over right), what is the road height under the front-left wheel, in mm?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.5" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$r_{\mathrm{fl}} = h + r/2 = 20 + 15 = 35$ mm: the left road rises by half the roll on top of the heave.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

The left road gets half the roll on top of the heave.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

So $r_{\mathrm{fl}} = h + r/2$.

</details>

<details class="nb-breaks" markdown="1">
<summary>When a Newton solve from a warm pose breaks</summary>

- **Assumes:** the seed is on the assembly the slider is exploring
- **When it fails:** a large jump lands on another assembly, or the residual stays negative
- **Check:** move in small steps from the design pose; a page's slider should call `solve` without `design` between ticks.

</details>

## 4. Steer, and what yaw does not do

The rack is one body on a lateral slide. Moving it lengthens one front track rod and
shortens the other; the uprights rotate about the axes their ball joints leave free,
and the model produces Ackermann without an Ackermann equation. The rear has no rack,
so its toe links only locate.

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given a rack travel $s$, find the toe change at each front corner and the camber change at each rear corner; then yaw the whole car by a rigid rotation $\theta$ and say what changes in the mechanism.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $s$ | $[-0.020, 0.020]$ | the rack travel, m; the slider's range |
| $\theta$ | $\mathbb{R}$ | a rigid yaw of the car and its ground, rad |
| $\mathrm{toe}_i$ | $\mathbb{R}$ | the axle's plan-view heading against design, degrees |
| $R_z(\theta)$ | $SO(3)$ | the rotation about the vertical through the origin |
| $p_j'$ | $\mathbb{R}^{3}$ | a world point after the yaw: $R_z(\theta) p_j$ |
| $\ell_k$ | $\mathbb{R} \to \mathbb{R}$ | the length of link $k$; $\ell_k(p') = \ell_k(p)$ |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The rack travel $s$ moves the prismatic rack body, the two track rods keep their lengths, and the front uprights rotate; $\mathrm{toe}_i$ is read from each axle. A yaw $R_z(\theta)$ rotates every world point, including the roads, so every link length $\ell_k$ and every angle between links is unchanged: yaw is a change of coordinates, not an input.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$s$ — rack travel, not steering-wheel angle</summary>

The model's drive is the rack's lateral displacement in m. A steering ratio would turn a wheel angle into $s$; the model stops at the rack because that is where the mechanism starts.

</details>

<details class="nb-fold" markdown="1">
<summary>$\theta$ — a rigid rotation, not a mechanism input</summary>

Yawing car and ground together is not steering: steering rotates the uprights relative to the chassis, while a rigid yaw rotates everything, roads included. Only a tyre model would notice the difference, through slip.

</details>

</details>

</details>

<div class="nb-widget nb-predict" data-nb-widget="predict" data-nb-target="pred-b83ee8733c" data-nb-payload="{&quot;id&quot;:&quot;pred-b83ee8733c&quot;,&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s09 §4&quot;}" markdown="1">

**Predict first.** The rack moves 15 mm to the right. The front-right wheel steers by about 5°. What does the front-left wheel do?

<fieldset class="nb-options">
<legend class="sr-only">Choose a prediction</legend>
  <label class="nb-option"><input type="radio" name="pred-b83ee8733c" value="0"><span>Does not steer, because the rack only drives the right rod</span></label>
  <label class="nb-option"><input type="radio" name="pred-b83ee8733c" value="1"><span>Steers the same way, by a slightly smaller angle</span></label>
  <label class="nb-option"><input type="radio" name="pred-b83ee8733c" value="2"><span>Steers the opposite way, because its rod is on the other side</span></label>
</fieldset>
<button type="button" class="nb-btn" data-nb-action="predict">Lock in prediction</button>
<div class="nb-verdict" aria-live="polite"></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Both front uprights have a track rod to the rack. The rear has no rack and does not steer.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The rack pushes both track rods; the outer wheel takes a wider arc, so it steers less. That difference is Ackermann, and the model gives it without being told.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A rack translation moves both ends the same way in world x. The mirrored steering arms turn that into the same steer direction, not opposite.

</div>

<details class="nb-js-fallback" markdown="1">
<summary>Check answer (without scripting)</summary>

**Answer: Steers the same way, by a slightly smaller angle.** The rack pushes both track rods; the outer wheel takes a wider arc, so it steers less. That difference is Ackermann, and the model gives it without being told.

</details>

</div>

<div class="nb-reveal-wrap" data-nb-reveal-for="pred-b83ee8733c" markdown="1">

<details class="nb-reveal" markdown="1">
<summary>Reveal result (lock in your prediction above first)</summary>

<!-- table:cards -->

| rack (mm) | corner | toe (°) | camber (°) |
| --- | --- | --- | --- |
| -20 | fr | 7.13 | -0.11 |
| -20 | fl | 10.53 | 0.26 |
| -20 | rr | -0 | 0 |
| -20 | rl | 0 | 0 |
| -10 | fr | 3.78 | -0.07 |
| -10 | fl | 4.5 | 0.1 |
| -10 | rr | 0 | -0 |
| -10 | rl | 0 | -0 |
| 0 | fr | 0 | -0 |
| 0 | fl | 0 | 0 |
| 0 | rr | -0 | -0 |
| 0 | rl | 0 | 0 |
| 10 | fr | -4.5 | 0.1 |
| 10 | fl | -3.78 | -0.07 |
| 10 | rr | -0 | -0 |
| 10 | rl | -0 | -0 |
| 20 | fr | -10.53 | 0.26 |
| 20 | fl | -7.13 | -0.11 |
| 20 | rr | -0 | -0 |
| 20 | rl | -0 | 0 |

</details>

</div>

The largest change in any corner's camber or toe after a 0.2 rad rigid yaw is **1.5e-13°**: a change of coordinates, not a mechanism input. In a CFD run yaw matters to the air, not to the suspension; what the corner sees is the road height and the rack.

> **Watch out.** Reading a negative solve return as a mechanism that has no solution.
>
> A slider that jumps from design to 20 mm of rack can land Newton on another assembly, or leave the branch entirely. The mechanism has a solution nearby; the iteration did not find it. Move in small steps, or solve from the last pose.
>
> **Check:** compare the world points with the neighbouring frame: a jump of 0.3 m in an upright is a branch change, not a 20 mm input.

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:7.2312266500611075,&quot;tolerance&quot;:0.3}" markdown="1">

**Practice B.** At 15 mm of rack travel, what is the front-right toe change in degrees (magnitude)? The table's 10 mm and 20 mm rows bracket it; enter it to one decimal place.

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

At 15 mm the front-right axle has turned by 7.23°: the rack's 15 mm travel divided by the steering arm's lever, with the small camber change the upright also picks up.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

Read the table in this section at 15 mm, not 10 or 20.

</details>

## 5. Two tyre models

A tunnel does not simulate the tyre. Its height, or rolling radius, is an actuator, and
the value comes from a measurement: the model is kinematic and the wheel height is
**data**. The self-contained model removes that measurement, makes the contact gap a
spring and gives it a corner load at the contact patch: the compression is an
**output**.

Both are the same mechanism. Run one, then the other at the same wheel height, and the
poses agree. What changes is what you must know before you can solve.

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given either a measured wheel height $z_w$ (model A) or a corner load $F$ and a tyre compliance $c$ (model B), find the four corner poses; then compare the two at the same wheel height.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $z_w$ | $\mathbb{R}$ | the measured wheel-centre height, m (model A's input) |
| $F$ | $\mathbb{R}$ | the vertical corner load at the contact patch, N (model B's input) |
| $c$ | $\mathbb{R}_{>0}$ | the tyre compliance, m/N; $c = 1/k$ |
| $k$ | $\mathbb{R}_{>0}$ | the tyre stiffness, N/mm; the slider's unit |
| $g, g_0$ | $\mathbb{R}$ | the contact gap and its free length, m: $g = g_0 - F c$ |
| $q$ | $\mathbb{R}^{63}$ | the model-B pose; the four roads and the rack are fixed |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

Model A fixes the contact gap at the free length $g_0$ and drives the road to place the wheel at $z_w$; the pose is kinematic and the tyre is rigid. Model B fixes the roads, makes the gap compliant, and lets the load choose $g = g_0 - F c$; the pose is the equilibrium of the links, the tyre spring and the load. At the same $z_w$ both descriptions name the same upright pose, so their camber and toe agree.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$z_w$ — measured, not derived</summary>

In CFD the wheel height or rolling radius is often a measured actuator value: the tunnel gives it, the model consumes it. That is model A, and it is the four-corner kernel.

</details>

<details class="nb-fold" markdown="1">
<summary>$F$ and $c$ — a spring, not a constraint</summary>

The tyre spring adds a force, not a row. It selects one pose among the mechanism's free ones, so the equilibrium solve needs the load and the compliance; the kernel exposes the compliance as a number slot.

</details>

<details class="nb-fold" markdown="1">
<summary>$k$ in N/mm — the unit a tyre sheet uses</summary>

A 200 N/mm tyre compresses 15 mm under 3 kN. The kernel's compliance is in m/N, so $c = 10^{-3}/k$; the notebook converts at the slider.

</details>

</details>

</details>

:::figure nb-s09-tyre

<div class="nb-widget nb-numeric" data-nb-widget="numeric" data-nb-payload="{&quot;answer&quot;:12.0,&quot;tolerance&quot;:0.1}" markdown="1">

**Practice C.** A 250 N/mm tyre carries 3 kN. How far does it compress, in mm?

<div class="nb-numeric-row"><label class="nb-inline-label">Your answer <input type="number" step="0.1" inputmode="decimal"></label><button type="button" class="nb-btn" data-nb-action="numeric">Check</button></div>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-fold" markdown="1">
<summary>Worked solution</summary>

$c = 10^{-3}/250 = 4 \times 10^{-6}$ m/N, so $g_0 - g = 3000 \times 4 \times 10^{-6} = 0.012$ m = 12 mm.

</details>

</div>

<details class="nb-hint" markdown="1">
<summary>Hint 1</summary>

Compression is force over stiffness: $F/k$.

</details>

<details class="nb-hint" markdown="1">
<summary>Hint 2</summary>

3 kN is 3000 N, so compute $3000 / 250$.

</details>

## 6. Finding the tyre's number

The spring model needs one number the mechanism does not supply: the compliance. You do
not read it off the tyre; you measure it, fit it, validate it, and then put it in.
The process is the same one every parameter in a vehicle model goes through.

1. **Rig.** Load the wheel vertically at the contact patch, hold camber, pressure and
   rate, and record the deflection at several loads. One load gives a point; five give
   a curve and a residual.
2. **Fit.** For a linear spring, the through-origin least-squares estimate is
   $c = \sum F_i d_i / \sum F_i^2$. Inspect the residuals, not only the fit.
3. **Validate.** Hold out one load, fit the rest, and predict the held-out point.
4. **Transfer.** Put $c$ into the kernel: the compliance is a number slot, so the
   model now predicts the wheel height from the load.
5. **State the limits.** The number is static, linear and local to the fitted range.
   Rate, temperature, pressure and camber each move it; a tyre model would replace it.

<details class="nb-setting" markdown="1" open>
<summary>Setting: the problem, its sets and its symbols</summary>

**Problem.** Given measured pairs $(F_i, d_i)$, find the compliance $c$ that minimises $\sum_i (d_i - c F_i)^2$, its stiffness $k = 10^{-3}/c$, and the residual $e_i = d_i - c F_i$; then use $c$ in the kernel and compare its compression at 3 kN with the measurement.

<!-- table:cards -->

| Symbol | In | Meaning |
|:--|:--|:--|
| $F_i$ | $\mathbb{R}_{>0}$ | the vertical load at measurement $i$, N |
| $d_i$ | $\mathbb{R}_{>0}$ | the measured deflection, m |
| $c$ | $\mathbb{R}_{>0}$ | the compliance (the unknown), m/N |
| $k$ | $\mathbb{R}_{>0}$ | the stiffness, N/mm: $k = 10^{-3}/c$ |
| $e_i$ | $\mathbb{R}$ | the residual $d_i - c F_i$, m; its RMS is the fit's error |
| $i$ | $\{1, \dots, 5\}$ | the rig's load points |

<details class="nb-fold" markdown="1">
<summary>How these symbols connect</summary>

The rig gives pairs $(F_i, d_i)$; the fit chooses $c$ so the squared residuals $e_i$ are smallest, which is the normal equation $c = \sum F_i d_i / \sum F_i^2$ for a line through the origin. The same $c$ enters the kernel's contact gap, and the equilibrium solve returns a wheel height; comparing that height with $d_i$ at a load the fit saw, and at one it did not, is what separates a fit from a validated parameter.

</details>

<details class="nb-fold" markdown="1">
<summary>Symbol-by-symbol notes</summary>

<details class="nb-fold" markdown="1">
<summary>$c$ through the origin — no free offset</summary>

A tyre at zero load has zero deflection, so the line is forced through the origin. An intercept would absorb a rig offset; if you fit one, say what physical quantity it is.

</details>

<details class="nb-fold" markdown="1">
<summary>$e_i$ — a pattern, not only a size</summary>

A small RMS with residuals that change sign is a good linear fit. A small RMS with residuals that curve is a linear model being asked to describe a nonlinear tyre; the size alone would hide it.

</details>

</details>

</details>

The five points below are a **stand-in for a rig measurement**, generated from a progressive law so the residuals have something to say. Replace them with the tunnel's numbers and nothing else in this section changes.

<!-- table:cards -->

| load (kN) | measured (mm) | line c·F (mm) | residual (mm) |
| --- | --- | --- | --- |
| 1 | 6.37 | 5.19 | 1.17 |
| 2 | 11.47 | 10.39 | 1.09 |
| 3 | 16.19 | 15.58 | 0.62 |
| 4 | 20.68 | 20.77 | -0.09 |
| 5 | 25 | 25.97 | -0.97 |

The through-origin fit gives **c = 5.193e-06 m/N**, **k = 192.6 N/mm**, with an RMS residual of **0.88 mm**. The residual runs from +1.17 mm at 1 kN to -0.97 mm at 5 kN: a pattern, not noise. A linear spring is a local model of this tyre.

**Validation.** Fitting the other four points and predicting 4 kN gives **20.81 mm** against a measured **20.68 mm**: +0.13 mm. It interpolates well; extrapolate with care.

**Transferred.** With c in the kernel, the 3 kN corner compresses **15.56 mm** against a measured **16.19 mm**. The model now predicts the wheel height instead of being told it.

**Explain it to yourself:** The residual changes sign across the load range. What does that pattern tell you that the RMS alone does not?

<details class="nb-fold" markdown="1">
<summary>Compare with a model answer</summary>

The RMS says how far the line is from the points on average; the sign change says the points are on a curve that the line crosses, not on a line with random noise. If you need the tyre at 6 kN, the linear model is extrapolating past its crossing and the residual pattern is the warning.

</details>

<div class="nb-widget nb-ordering" data-nb-widget="ordering" data-nb-payload="{&quot;steps&quot;:[&quot;Set the four road heights from heave, roll and pitch&quot;,&quot;Set the rack travel&quot;,&quot;Solve from the previous pose, so the branch is kept&quot;,&quot;Read camber and toe from each axle&#x27;s world points&quot;,&quot;Compare the kernel with the committed Python payload&quot;],&quot;shown&quot;:[&quot;Read camber and toe from each axle&#x27;s world points&quot;,&quot;Compare the kernel with the committed Python payload&quot;,&quot;Set the four road heights from heave, roll and pitch&quot;,&quot;Solve from the previous pose, so the branch is kept&quot;,&quot;Set the rack travel&quot;]}" markdown="1">

**Mixed practice.** Put the steps of a four-corner study in order.

<div class="nb-order-list">
  <label class="nb-order-row"><select data-nb-order-pos="0"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Read camber and toe from each axle&#x27;s world points</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="1"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Compare the kernel with the committed Python payload</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="2"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Set the four road heights from heave, roll and pitch</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="3"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Solve from the previous pose, so the branch is kept</span></label>
  <label class="nb-order-row"><select data-nb-order-pos="4"><option value="">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><span>Set the rack travel</span></label>
</div>
<button type="button" class="nb-btn" data-nb-action="ordering">Check order</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show true order</summary>

1. Set the four road heights from heave, roll and pitch
2. Set the rack travel
3. Solve from the previous pose, so the branch is kept
4. Read camber and toe from each axle's world points
5. Compare the kernel with the committed Python payload

</details>

</div>

## Check yourself (closed book)

<div class="nb-widget nb-quiz" data-nb-widget="quiz" data-nb-payload="{&quot;confidence&quot;:true,&quot;levels&quot;:{&quot;Guess&quot;:0.5,&quot;Fairly sure&quot;:0.75,&quot;Certain&quot;:0.95},&quot;questions&quot;:[{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §1&quot;},{&quot;answer&quot;:1,&quot;revisit&quot;:&quot;s09 §1&quot;},{&quot;answer&quot;:2,&quot;revisit&quot;:&quot;s09 §4&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §3&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §2&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §5&quot;},{&quot;answer&quot;:0,&quot;revisit&quot;:&quot;s09 §6&quot;}]}" markdown="1">

<div class="nb-quiz-item" data-nb-index="0" markdown="1">

**1.** The rear corner is a five-link; the front corner is a double wishbone with a track rod. Why can the front not be the same five-link with a rack?

<fieldset class="nb-options">
<legend class="sr-only">Question 1</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q0" value="0"><span>A fifth link removes the steering degree of freedom the rack must drive</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q0" value="1"><span>A five-link cannot carry a wheel this wide</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q0" value="2"><span>A rack can only drive a revolute joint, never a distance</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c0" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c0" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c0" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Five distances locate the upright. Moving one link's inner end then steers it only through a small range before the five links lock, which is the toggle S09 measures.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Width is geometry, not topology. The five-link locates the rear upright of the same wheel perfectly well; the difference is the degree of freedom, not the size.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The rack drives its own prismatic slide, and the track rod is the distance link. The joint kind is not the obstacle.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="1" markdown="1">

**2.** The chassis is fixed and each road is a body on a vertical slide. What is the input that moves one corner?

<fieldset class="nb-options">
<legend class="sr-only">Question 2</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q1" value="0"><span>The chassis ride height</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q1" value="1"><span>The road height under that wheel</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q1" value="2"><span>The wheel load at that corner</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c1" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c1" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c1" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The chassis is the inertial reference in this model. It does not move; the road does, which is the convention a moving-ground CFD run uses.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The contact row holds the wheel centre one tyre radius above its own road patch, so raising the patch lifts the wheel and the corner follows.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

A kinematic study has no load path. Load changes the answer only through a bush, and this model has no springs or masses.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="2" markdown="1">

**3.** Yaw the whole car by ten degrees about the vertical, with every road height and the rack held. What happens to camber and toe at the four corners?

<fieldset class="nb-options">
<legend class="sr-only">Question 3</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q2" value="0"><span>Both change, because the contact patches move on the ground</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q2" value="1"><span>Camber changes but toe does not, because camber is out of plane</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q2" value="2"><span>Nothing: a rigid rotation changes no link length or angle between links</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c2" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c2" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c2" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The patches move in world coordinates, but each patch moves with its own road body, and the contact row is unchanged. Slip would matter to a tyre model, not to this one.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Camber is the axle's tilt about the car's forward axis; a yaw about the vertical leaves that tilt unchanged. Both are measured in the rotating frame.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Camber and toe are measured from the upright's axle in the car's own frame. Yawing the car and its ground together is a change of coordinates, not a mechanism input.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="3" markdown="1">

**4.** Positive roll raises the left-hand roads over the right. Which front corner gains the most negative camber?

<fieldset class="nb-options">
<legend class="sr-only">Question 4</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q3" value="0"><span>The left, because its road rises and the corner is compressed</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q3" value="1"><span>The right, because its road falls and the corner extends</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q3" value="2"><span>Neither: camber depends only on the rack</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c3" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c3" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c3" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Raising the patch lifts the wheel into bump. In bump this corner's camber goes negative, which is the curve S05 measured against travel.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Droop moves camber the other way. The right corner does move, but its camber becomes less negative.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The rack controls toe. Camber follows the upright's rotation about the fore-aft axis, which bump and droop change.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="4" markdown="1">

**5.** The committed kernel is generated from the same derivation as the Python engine. At the five reference poses, how closely do the two agree?

<fieldset class="nb-options">
<legend class="sr-only">Question 5</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q4" value="0"><span>To about 1e-13 m on the world points</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q4" value="1"><span>Bit for bit, because both use IEEE doubles</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q4" value="2"><span>To about 1e-3 m, the scale of a suspension</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c4" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c4" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c4" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The kernel calls `sqrt` and `atan2` and evaluates a CSE-reordered program, so it agrees to a tolerance, not bit for bit. Measured: $1.1 \times 10^{-13}$ m.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

Same operations in a different order round differently. `exact: true` is for kernels with only $+ - \times \div$; this one is not one of those.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

That is a millimetre, which would be a visible mechanism error. The measured gap is ten orders of magnitude smaller.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="5" markdown="1">

**6.** The notebook runs the committed kernel and never derives the 91-unknown model. Why?

<fieldset class="nb-options">
<legend class="sr-only">Question 6</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q5" value="0"><span>The symbolic derivation takes about two minutes; the kernel is the artefact derived once</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q5" value="1"><span>The derivation is impossible for more than three bodies</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q5" value="2"><span>The kernel is more accurate than the Python engine</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c5" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c5" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c5" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

S09 measured 1 min 47 s to compile and 2 min 30 s to emit. A notebook that did that on every run would fail the ten-second rule, and the page could not do it at all.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

It is possible: otkd compiled and emitted this model. The cost, not a limit, is the reason the result is committed.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

Python is the reference; the kernel is checked against it. The kernel is faster and ships, not more correct.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="6" markdown="1">

**7.** Two models of the same corner: one takes the measured wheel height, the other a tyre spring and a corner load. At the same wheel height, what differs in the pose?

<fieldset class="nb-options">
<legend class="sr-only">Question 7</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q6" value="0"><span>Nothing: the tyre model changes which quantity is data, not the mechanism</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q6" value="1"><span>The measured model is stiffer, so its wheel sits lower</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q6" value="2"><span>The spring model adds a constraint, so its camber is different</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c6" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c6" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c6" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

Both solve the same links at the same upright pose. The measured model is given the height; the spring model derives it from the load and the compliance.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

The measured model has no stiffness at all: the wheel height is data. The spring model's stiffness is the compliance number.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

The spring is a force, not a row. It selects one pose among the mechanism's free ones; at the same pose the link geometry is identical.

</div>

</div>

<div class="nb-quiz-item" data-nb-index="7" markdown="1">

**8.** A linear tyre spring is fitted to five load-deflection points and the residuals run from +1 mm at low load to -1 mm at high load. What does that pattern mean?

<fieldset class="nb-options">
<legend class="sr-only">Question 8</legend>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q7" value="0"><span>The linear model is a local fit to a curved tyre, not the tyre&#x27;s law</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q7" value="1"><span>The fit is wrong and a second-order polynomial is the true model</span></label>
  <label class="nb-option"><input type="radio" name="quiz-e36faf38a1-q7" value="2"><span>The rig has a one-millimetre offset</span></label>
</fieldset>
<div class="nb-confidence"><span class="nb-conf-label">How sure?</span><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c7" value="Guess"><span>Guess</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c7" value="Fairly sure" checked><span>Fairly sure</span></label><label class="nb-conf-opt"><input type="radio" name="quiz-e36faf38a1-c7" value="Certain"><span>Certain</span></label></div>

<div class="nb-why" data-nb-opt="0" hidden markdown="1">

The residuals cross zero, so the points lie on a curve the line cuts. A small RMS alone would hide it; the sign change is the tell.

</div>
<div class="nb-why" data-nb-opt="1" hidden markdown="1">

A polynomial may fit better, but the data does not name it. The point is that the linear model has a range, and the residuals show where it ends.

</div>
<div class="nb-why" data-nb-opt="2" hidden markdown="1">

An offset would shift every residual the same way. A sign change is a slope or curvature error, not a constant bias.

</div>

</div>

<button type="button" class="nb-btn" data-nb-action="quiz">Check answers</button>
<div class="nb-verdict" aria-live="polite"></div>

<details class="nb-js-fallback" markdown="1">
<summary>Show answers and explanations</summary>

**1. A fifth link removes the steering degree of freedom the rack must drive.** Five distances locate the upright. Moving one link's inner end then steers it only through a small range before the five links lock, which is the toggle S09 measures.

**2. The road height under that wheel.** The contact row holds the wheel centre one tyre radius above its own road patch, so raising the patch lifts the wheel and the corner follows.

**3. Nothing: a rigid rotation changes no link length or angle between links.** Camber and toe are measured from the upright's axle in the car's own frame. Yawing the car and its ground together is a change of coordinates, not a mechanism input.

**4. The left, because its road rises and the corner is compressed.** Raising the patch lifts the wheel into bump. In bump this corner's camber goes negative, which is the curve S05 measured against travel.

**5. To about 1e-13 m on the world points.** The kernel calls `sqrt` and `atan2` and evaluates a CSE-reordered program, so it agrees to a tolerance, not bit for bit. Measured: $1.1 \times 10^{-13}$ m.

**6. The symbolic derivation takes about two minutes; the kernel is the artefact derived once.** S09 measured 1 min 47 s to compile and 2 min 30 s to emit. A notebook that did that on every run would fail the ten-second rule, and the page could not do it at all.

**7. Nothing: the tyre model changes which quantity is data, not the mechanism.** Both solve the same links at the same upright pose. The measured model is given the height; the spring model derives it from the load and the compliance.

**8. The linear model is a local fit to a curved tyre, not the tyre's law.** The residuals cross zero, so the points lie on a curve the line cuts. A small RMS alone would hide it; the sign change is the tell.

</details>

</div>

> **Keep these:**
>
> 1. The four-corner model is 13 moving bodies and 91 unknowns; the chassis is fixed and the roads move.
> 2. Five drives: four road heights and the rack. Heave, roll and pitch are a recipe for the four heights.
> 3. The front is a double wishbone because the rack needs a steering degree of freedom; the rear five-link only locates.
> 4. The committed kernel and the Python engine agree to about $10^{-13}$ m; Python is the reference.
> 5. Yaw changes no link length and no camber; it matters to the air, not to the kinematics.

## Your connection

Name a real four-wheel machine whose corners you could model this way, and one input it has that this model does not.

<div class="nb-connection" data-nb-widget="connection">
  <label class="nb-field-label">Your notes — write it in your own words (kept in this browser only)
    <textarea rows="3"></textarea>
  </label>
</div>

<details class="nb-answers" markdown="1">
<summary>Answers</summary>

**Practice A.** $r_{\mathrm{fl}} = 20 + 15 = 35$ mm.

**Practice B.** about 5°; the table in §4 reads the exact value.

**Practice C.** 12 mm: $3000/250$.

**Mixed practice.** heights, rack, solve, read, compare.

</details>

<details class="nb-derivations" markdown="1">
<summary>Where the maths is derived</summary>

Optional. These notes give the intuition and application; the sources below give the full derivations and proofs.

**§1 The four-corner model**

- [otkd — the model, its exports and a generated solver](https://github.com/leonpjvaughan/Open.Textbook/tree/main/solvers/otkd): `docs/config-layer.md` for bodies, roles and joints; `docs/dynamics.md` §7 for the four-corner measurement this example makes shippable.

**§3 Roll and the moving ground**

- [Milliken and Milliken (1995), Race Car Vehicle Dynamics](https://www.sae.org/publications/books/content/r-146): roll, camber change and the tyre that turns the angle into grip (ch. 1 and 16).

</details>

---

*Compiled from `notebooks/suspension/s09_four_corners.py` — run locally with `cd notebooks && uv run marimo edit suspension/s09_four_corners.py` for live Python scratch cells.*

**Back to the book:** [1.7 The full vehicle](../../Walkthrough/index.md) · [Chapter 1 Review](../../../Review/index.md)
