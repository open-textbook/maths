// Live gradient-descent conditioning explorer for M04: minimises 0.5 * (x^2 + kappa * y^2)
// with interactive condition number kappa and step size t, plotting iterates and score decay.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;

/**
 * @param {number} kappa
 * @param {number} t
 */
function runGD(kappa, t) {
  let x = 1.0;
  let y = 1.0 / kappa;
  const f0 = 0.5 * (x * x + kappa * y * y);
  /** @type {{ k: number, ratio: number, x: number, y: number }[]} */
  const out = [];
  for (let k = 0; k <= 40; k += 1) {
    const f = 0.5 * (x * x + kappa * y * y);
    out.push({ k, ratio: Math.min(1e6, Math.max(1e-12, f / f0)), x, y });
    x = (1 - t) * x;
    y = (1 - t * kappa) * y;
    if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(y) > 1e6) break;
  }
  return out;
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Gradient descent score decay against condition number kappa and step size t",
    description:
      "Log10 objective ratio f(x_k)/f(x_0) over 40 steps of gradient descent on 0.5(x^2 + kappa y^2), " +
      "comparing the chosen step t against the optimal step 2/(kappa + 1).",
    prompt: "Raise kappa or push step t past 2/kappa; watch convergence slow down or blow up.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const kappaSlider = slider(el, {
    id: "m04-kappa",
    label: "Condition number κ",
    min: 2,
    max: 100,
    step: 1,
    value: 20,
    show: true,
  });
  const stepSlider = slider(el, {
    id: "m04-step",
    label: "Step size t",
    min: 0.005,
    max: 0.2,
    step: 0.005,
    value: 0.05,
    show: true,
  });

  const tbl = table(el, {
    caption: "Gradient descent rate and stability limit",
    columns: ["Quantity", "Value"],
    rows: [],
  });

  function draw() {
    const kappa = Number(kappaSlider.value);
    const t = Number(stepSlider.value);
    const tOpt = 2 / (kappa + 1);
    const tMax = 2 / kappa;
    const chosen = runGD(kappa, t);
    const opt = runGD(kappa, tOpt);

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 40], ticks: 4 },
      y: { domain: [-10, 4], ticks: 5 },
    });

    /** @type {[number, number][]} */
    const ptsChosen = chosen.map((r) => [r.k, Math.max(-10, Math.min(4, Math.log10(r.ratio)))]);
    /** @type {[number, number][]} */
    const ptsOpt = opt.map((r) => [r.k, Math.max(-10, Math.min(4, Math.log10(r.ratio)))]);

    const stable = t < tMax;
    const rate = Math.max(Math.abs(1 - t), Math.abs(1 - t * kappa));

    svg.innerHTML =
      grid +
      curve(ptsOpt, { x, y, class: "fig-good" }) +
      curve(ptsChosen, { x, y, class: stable ? "fig-line" : "fig-warn" }) +
      circle({ cx: x(ptsChosen[ptsChosen.length - 1][0]), cy: y(ptsChosen[ptsChosen.length - 1][1]), r: 4.5, class: stable ? "fig-accent" : "fig-warn" }) +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "optimal t*", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 140, y1: box.y1 + 12, x2: box.x0 + 162, y2: box.y1 + 12, class: stable ? "fig-line" : "fig-warn", width: 2.4 }) +
      label({ x: box.x0 + 168, y: box.y1 + 16, text: `chosen t = ${t.toFixed(3)}`, anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "Iteration k", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "log10 f_k / f_0", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Stability limit 2 / κ", tMax.toFixed(4)],
      ["Optimal step 2 / (κ + 1)", tOpt.toFixed(4)],
      ["Contraction factor max|1 − t λ|", rate.toFixed(4)],
      ["Status", stable ? "converges" : "diverges (t ≥ 2/κ)"],
    ]);
    readout.textContent =
      `At κ = ${kappa}, stability requires t < ${tMax.toFixed(3)}. Step t = ${t.toFixed(3)} has factor ${rate.toFixed(3)} (${stable ? "converging" : "diverging"}).`;
  }

  react([kappaSlider, stepSlider], draw);
  draw();
}
