// Live explicit vs implicit heat equation & CFL wave stability explorer for M06:
// runs 1D FTCS (stable for r <= 0.5) against backward Euler (unconditionally stable) live.
import { SIZE, axes, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;
const N = 32;

/**
 * Solve tridiagonal system (1 + 2r) u_i - r (u_{i-1} + u_{i+1}) = rhs_i via Thomas algorithm.
 * @param {number[]} rhs
 * @param {number} r
 */
function thomasStep(rhs, r) {
  const m = rhs.length;
  const diag = 1 + 2 * r;
  const c = new Array(m).fill(0);
  const d = new Array(m).fill(0);
  c[0] = -r / diag;
  d[0] = rhs[0] / diag;
  for (let i = 1; i < m; i += 1) {
    const denom = diag + r * c[i - 1];
    c[i] = -r / denom;
    d[i] = (rhs[i] + r * d[i - 1]) / denom;
  }
  const u = new Array(m).fill(0);
  u[m - 1] = d[m - 1];
  for (let i = m - 2; i >= 0; i -= 1) {
    u[i] = d[i] - c[i] * u[i + 1];
  }
  return u;
}

/**
 * @param {number} r
 * @param {number} steps
 */
function runHeat(r, steps) {
  const m = N - 1;
  let uExp = Array.from({ length: m }, (_, i) => Math.sin(Math.PI * (i + 1) / N) + 0.08 * Math.sin(7 * Math.PI * (i + 1) / N));
  let uImp = uExp.slice();
  for (let s = 0; s < steps; s += 1) {
    const next = new Array(m).fill(0);
    for (let i = 0; i < m; i += 1) {
      const left = i > 0 ? uExp[i - 1] : 0;
      const right = i + 1 < m ? uExp[i + 1] : 0;
      next[i] = uExp[i] + r * (left - 2 * uExp[i] + right);
    }
    uExp = next;
    uImp = thomasStep(uImp, r);
  }
  return { uExp, uImp };
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Explicit FTCS against implicit backward Euler for the 1D heat equation",
    description:
      "Temperature profile u(x) after n steps at mesh ratio r = alpha dt / dx^2; explicit FTCS " +
      "oscillates and blows up past r = 0.5 while implicit backward Euler stays smooth.",
    prompt: "Push r above 0.50 and advance steps; watch explicit FTCS blow up while implicit stays stable.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const rSlider = slider(el, {
    id: "m06-r",
    label: "Mesh ratio r = α Δt / Δx²",
    min: 0.1,
    max: 0.65,
    step: 0.01,
    value: 0.54,
    show: true,
  });
  const stepsSlider = slider(el, {
    id: "m06-steps",
    label: "Time steps",
    min: 1,
    max: 40,
    step: 1,
    value: 16,
    show: true,
  });

  const tbl = table(el, {
    caption: "Max amplitude after n steps (stability limit r ≤ 0.50)",
    columns: ["Scheme", "max |u|", "Stability"],
    rows: [],
  });

  function draw() {
    const r = Number(rSlider.value);
    const steps = Number(stepsSlider.value);
    const { uExp, uImp } = runHeat(r, steps);

    const maxExp = Math.max(...uExp.map((v) => Math.abs(v)));
    const maxImp = Math.max(...uImp.map((v) => Math.abs(v)));
    const clamp = (/** @type {number} */ v) => Math.max(-2.5, Math.min(2.5, v));

    /** @type {[number, number][]} */
    const expPts = [[0, 0], ...uExp.map((v, i) => /** @type {[number, number]} */ ([(i + 1) / N, clamp(v)])), [1, 0]];
    /** @type {[number, number][]} */
    const impPts = [[0, 0], ...uImp.map((v, i) => /** @type {[number, number]} */ ([(i + 1) / N, clamp(v)])), [1, 0]];

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 68, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 1], ticks: 4 },
      y: { domain: [-2.5, 2.5], ticks: 5 },
    });

    const stable = r <= 0.5;
    svg.innerHTML =
      grid +
      curve(impPts, { x, y, class: "fig-good" }) +
      curve(expPts, { x, y, class: stable ? "fig-line" : "fig-warn" }) +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "implicit", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 125, y1: box.y1 + 12, x2: box.x0 + 147, y2: box.y1 + 12, class: stable ? "fig-line" : "fig-warn", width: 2.4 }) +
      label({ x: box.x0 + 153, y: box.y1 + 16, text: "explicit FTCS", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "position x", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "u(x, t)", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Explicit FTCS", maxExp > 100 ? maxExp.toExponential(1) : maxExp.toFixed(3), stable ? "stable (r ≤ 0.5)" : "unstable (r > 0.5)"],
      ["Implicit Euler", maxImp.toFixed(3), "always stable"],
    ]);
    readout.textContent =
      `At r = ${r.toFixed(2)} after ${steps} steps: explicit max |u| = ${maxExp > 100 ? maxExp.toExponential(1) : maxExp.toFixed(3)} vs implicit ${maxImp.toFixed(3)}.`;
  }

  react([rSlider, stepsSlider], draw);
  draw();
}
