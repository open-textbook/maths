// Live Monte Carlo convergence and control-variate variance-reduction explorer for M07:
// estimates integral_0^1 e^x dx = e - 1 using a deterministic seeded PRNG and control variate g(x) = 1 + x.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;
const EXACT = Math.E - 1;
const MEAN_G = 1.5;

/**
 * Deterministic mulberry32 PRNG so every seed is reproducible in the browser.
 * @param {number} seed
 */
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Monte Carlo standard error and control-variate reduction across sample size and c",
    description:
      "Log-log error of crude Monte Carlo against a control variate estimator for the integral of e^x " +
      "on [0, 1], with adjustable control coefficient c and PRNG seed.",
    prompt: "Sweep control coefficient c near 1.1 or change the seed; watch variance collapse without extra samples.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const cSlider = slider(el, {
    id: "m07-c",
    label: "Control coefficient c",
    min: 0,
    max: 2.5,
    step: 0.05,
    value: 1.0,
    show: true,
  });
  const seedSlider = slider(el, {
    id: "m07-seed",
    label: "Random seed",
    min: 1,
    max: 30,
    step: 1,
    value: 1,
    show: true,
  });

  const tbl = table(el, {
    caption: "N = 1600 samples estimating ∫₀¹ eˣ dx = 1.71828…",
    columns: ["Estimator", "Estimate", "|Error|", "Std err"],
    rows: [],
  });

  function draw() {
    const c = Number(cSlider.value);
    const seed = Number(seedSlider.value);
    const next = rng(seed * 97 + 13);
    const ns = [50, 100, 200, 400, 800, 1600, 3200];
    const maxN = ns[ns.length - 1];
    const xs = Array.from({ length: maxN }, () => next());

    /** @type {[number, number][]} */
    const crudePts = [];
    /** @type {[number, number][]} */
    const cvPts = [];
    let stats1600 = { crudeMean: 0, crudeSe: 0, cvMean: 0, cvSe: 0 };

    for (const n of ns) {
      let s0 = 0;
      let s1 = 0;
      const v0 = new Array(n);
      const v1 = new Array(n);
      for (let i = 0; i < n; i += 1) {
        const x = xs[i];
        const f = Math.exp(x);
        const cv = f - c * (1 + x - MEAN_G);
        v0[i] = f;
        v1[i] = cv;
        s0 += f;
        s1 += cv;
      }
      const m0 = s0 / n;
      const m1 = s1 / n;
      let var0 = 0;
      let var1 = 0;
      for (let i = 0; i < n; i += 1) {
        var0 += (v0[i] - m0) ** 2;
        var1 += (v1[i] - m1) ** 2;
      }
      const se0 = Math.sqrt(var0 / (n * (n - 1)));
      const se1 = Math.sqrt(var1 / (n * (n - 1)));
      crudePts.push([Math.log10(n), Math.log10(Math.max(1e-5, se0))]);
      cvPts.push([Math.log10(n), Math.log10(Math.max(1e-5, se1))]);
      if (n === 1600) stats1600 = { crudeMean: m0, crudeSe: se0, cvMean: m1, cvSe: se1 };
    }

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 24, right: 24 },
      x: { domain: [1.6, 3.6], ticks: 4 },
      y: { domain: [-4.5, -0.5], ticks: 4 },
    });

    svg.innerHTML =
      grid +
      curve(crudePts, { x, y, class: "fig-warn" }) +
      curve(cvPts, { x, y, class: "fig-good" }) +
      cvPts.map(([px, py]) => circle({ cx: x(px), cy: y(py), r: 3.5, class: "fig-good" })).join("") +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-warn", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "crude MC", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 135, y1: box.y1 + 12, x2: box.x0 + 157, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 163, y: box.y1 + 16, text: `control variate (c = ${c.toFixed(2)})`, anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "log10 sample count N", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "log10 std error", size: SIZE.label, class: "text-ink", rotate: -90 });

    const factor = stats1600.crudeSe / Math.max(1e-9, stats1600.cvSe);
    tbl.update([
      ["Crude MC", stats1600.crudeMean.toFixed(5), Math.abs(stats1600.crudeMean - EXACT).toExponential(1), stats1600.crudeSe.toExponential(1)],
      [`CV (c = ${c.toFixed(2)})`, stats1600.cvMean.toFixed(5), Math.abs(stats1600.cvMean - EXACT).toExponential(1), stats1600.cvSe.toExponential(1)],
    ]);
    readout.textContent =
      `At c = ${c.toFixed(2)} (seed ${seed}), control-variate std error is ${factor.toFixed(1)}× smaller (equivalent to ${(factor * factor).toFixed(0)}× more samples).`;
  }

  react([cSlider, seedSlider], draw);
  draw();
}
