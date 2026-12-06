// Live power iteration and shift-and-invert explorer for M05: shows (lambda2/lambda1)^k
// decay and how shifting near a target eigenvalue isolates it on a 4x4 symmetric matrix.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;
const LAMBDAS = [1.0, 2.4, 3.8, 5.5];

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Power iteration decay and shift-and-invert convergence across eigenvalue gap and shift",
    description:
      "Log10 eigenvector error and Rayleigh quotient error over 25 power steps for ratio r = lambda2/lambda1, " +
      "paired with the eigenvalue nearest shift sigma.",
    prompt: "Push r towards 1 to see power iteration stall, or slide shift sigma close to 1.0, 2.4, 3.8 or 5.5.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const ratioSlider = slider(el, {
    id: "m05-ratio",
    label: "Ratio r = λ₂ / λ₁",
    min: 0.1,
    max: 0.98,
    step: 0.02,
    value: 0.76,
    show: true,
  });
  const shiftSlider = slider(el, {
    id: "m05-shift",
    label: "Shift σ (target λ)",
    min: 0.2,
    max: 5.8,
    step: 0.05,
    value: 2.55,
    show: true,
  });

  const tbl = table(el, {
    caption: "Power iteration & shift-and-invert summary",
    columns: ["Metric", "Value"],
    rows: [],
  });

  function draw() {
    const r = Number(ratioSlider.value);
    const sigma = Number(shiftSlider.value);

    /** @type {[number, number][]} */
    const vecPts = [];
    /** @type {[number, number][]} */
    const rayPts = [];
    for (let k = 0; k <= 25; k += 1) {
      const vecErr = Math.max(1e-16, Math.pow(r, k));
      const rayErr = Math.max(1e-16, Math.pow(r, 2 * k));
      vecPts.push([k, Math.log10(vecErr)]);
      rayPts.push([k, Math.log10(rayErr)]);
    }

    const dists = LAMBDAS.map((lam) => ({ lam, d: Math.abs(lam - sigma) })).sort((a, b) => a.d - b.d);
    const nearest = dists[0];
    const second = dists[1];
    const shiftRatio = second.d > 0 ? nearest.d / second.d : 0;

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 25], ticks: 5 },
      y: { domain: [-16, 0], ticks: 4 },
    });

    svg.innerHTML =
      grid +
      curve(vecPts, { x, y, class: "fig-warn" }) +
      curve(rayPts, { x, y, class: "fig-good" }) +
      circle({ cx: x(10), cy: y(Math.log10(Math.max(1e-16, Math.pow(r, 10)))), r: 4, class: "fig-warn" }) +
      circle({ cx: x(10), cy: y(Math.log10(Math.max(1e-16, Math.pow(r, 20)))), r: 4, class: "fig-good" }) +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-warn", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "vector ~ r^k", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 150, y1: box.y1 + 12, x2: box.x0 + 172, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 178, y: box.y1 + 16, text: "Rayleigh ~ r^(2k)", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "Power step k", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "log10 error", size: SIZE.label, class: "text-ink", rotate: -90 });

    const stepsTo6 = Math.ceil(-6 / Math.log10(r));
    tbl.update([
      ["Steps to 10^-6 (vector)", String(stepsTo6)],
      ["Steps to 10^-6 (Rayleigh)", String(Math.ceil(stepsTo6 / 2))],
      ["Nearest λ to shift σ", `${nearest.lam.toFixed(1)} (|λ − σ| = ${nearest.d.toFixed(2)})`],
      ["Shift-and-invert ratio", shiftRatio.toFixed(3)],
    ]);
    readout.textContent =
      `At r = ${r.toFixed(2)}, vector error needs ${stepsTo6} steps for 10^-6 (Rayleigh needs half). ` +
      `Shift σ = ${sigma.toFixed(2)} targets λ = ${nearest.lam.toFixed(1)} with ratio ${shiftRatio.toFixed(3)}.`;
  }

  react([ratioSlider, shiftSlider], draw);
  draw();
}
