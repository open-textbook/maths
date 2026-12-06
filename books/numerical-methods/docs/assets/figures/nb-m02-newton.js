// Live Newton convergence explorer for M02: start guess on x^3 - x and multiplicity m
// on (x - 1)^m (x + 2), showing quadratic vs linear convergence with zero pre-computation.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;

/**
 * @param {number} x0
 * @param {number} m
 */
function runNewton(x0, m) {
  let x = x0;
  /** @type {{ k: number, x: number, err: number }[]} */
  const rows = [];
  for (let k = 0; k <= 12; k += 1) {
    const err = Math.max(1e-16, Math.abs(x - 1));
    rows.push({ k, x, err });
    if (err <= 1e-14) break;
    const xm1 = x - 1;
    const f = Math.pow(xm1, m) * (x + 2);
    const df = m * Math.pow(xm1, m - 1) * (x + 2) + Math.pow(xm1, m);
    if (!Number.isFinite(df) || Math.abs(df) < 1e-15) break;
    x = x - f / df;
    if (!Number.isFinite(x) || Math.abs(x) > 1e6) break;
  }
  return rows;
}

/** @param {number} x0 */
function basinRoot(x0) {
  let x = x0;
  for (let k = 0; k < 40; k += 1) {
    const df = 3 * x * x - 1;
    if (Math.abs(df) < 1e-12) return NaN;
    x = x - (x * x * x - x) / df;
    if (!Number.isFinite(x) || Math.abs(x) > 1e6) return NaN;
    if (Math.abs(x * x * x - x) < 1e-12) return Math.round(x);
  }
  return NaN;
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Newton error per step across root multiplicity m and starting guess x0",
    description:
      "Log-error curve of Newton iterations on (x - 1)^m (x + 2) together with the root reached " +
      "on x^3 - x from x0.",
    prompt: "Increase multiplicity m from 1 to 4 or move x0; watch quadratic collapse to linear.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const mult = slider(el, {
    id: "m02-mult",
    label: "Multiplicity m",
    min: 1,
    max: 4,
    step: 1,
    value: 2,
    show: true,
  });
  const start = slider(el, {
    id: "m02-x0",
    label: "Start x0 (x³ − x)",
    min: -2,
    max: 2,
    step: 0.02,
    value: 0.54,
    show: true,
  });

  const tbl = table(el, {
    caption: "Newton iterates on (x − 1)^m (x + 2) from x = 2",
    columns: ["Step k", "x_k", "|x_k − 1|", "Ratio"],
    rows: [],
  });

  function draw() {
    const m = Number(mult.value);
    const x0 = Number(start.value);
    const simple = runNewton(2.0, 1);
    const active = runNewton(2.0, m);

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 12], ticks: 6 },
      y: { domain: [-16, 1], ticks: 5 },
    });

    /** @type {[number, number][]} */
    const pts1 = simple.map((r) => [r.k, Math.log10(r.err)]);
    /** @type {[number, number][]} */
    const ptsM = active.map((r) => [r.k, Math.log10(r.err)]);

    svg.innerHTML =
      grid +
      curve(pts1, { x, y, class: "fig-good" }) +
      curve(ptsM, { x, y, class: "fig-warn" }) +
      ptsM.map(([px, py]) => circle({ cx: x(px), cy: y(py), r: 3.5, class: "fig-warn" })).join("") +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "m = 1 (quadratic)", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 185, y1: box.y1 + 12, x2: box.x0 + 207, y2: box.y1 + 12, class: "fig-warn", width: 2.4 }) +
      label({ x: box.x0 + 213, y: box.y1 + 16, text: `m = ${m}`, anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "Newton step k", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "log10 |error|", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update(
      active.slice(0, 7).map((r, i) => [
        String(r.k),
        r.x.toFixed(6),
        r.err.toExponential(2),
        i === 0 ? "—" : (r.err / active[i - 1].err).toFixed(3),
      ]),
    );

    const root = basinRoot(x0);
    const rate = m === 1 ? "quadratic convergence" : `linear convergence (factor ${((m - 1) / m).toFixed(2)})`;
    const basinTxt = Number.isFinite(root) ? `root ${root}` : "diverged";
    readout.textContent =
      `Multiplicity ${m} gives ${rate}; starting at ${x0.toFixed(2)} on the cubic reaches ${basinTxt}.`;
  }

  react([mult, start], draw);
  draw();
}
