// Live overconstrained two-leg least-squares explorer for S03 driven by the committed
// `double-wishbone-two-leg` WebAssembly kernel: shifts one `uca-rear` frame pivot row
// by delta mm and solves the 22x21 Gauss-Newton least-squares problem live.
import { SIZE, axes, circle, curve, label, line, panel, react, segmented, slider, table } from "./kit.js";
import * as kernel from "../data/otkd/models/double-wishbone-two-leg/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 260;

const DIRS = [
  { value: "9", label: "fore-aft (y)" },
  { value: "10", label: "vertical (z)" },
  { value: "8", label: "lateral (x)" },
];

/**
 * Solve the 22x21 linear least-squares step min ||J dq + e||_2 where e[rowIdx] = -delta.
 * @param {number[]} jac
 * @param {number} m
 * @param {number} n
 * @param {number} rowIdx
 * @param {number} delta
 */
function solvePerturbedLS(jac, m, n, rowIdx, delta) {
  /** @type {number[][]} */
  const A = Array.from({ length: n }, () => new Array(n + 1).fill(0));
  for (let i = 0; i < m; i += 1) {
    const off = i * n;
    const ei = i === rowIdx ? -delta : 0;
    for (let j = 0; j < n; j += 1) {
      const jij = jac[off + j];
      if (jij === 0) continue;
      A[j][n] -= jij * ei;
      for (let k = j; k < n; k += 1) A[j][k] += jij * jac[off + k];
    }
  }
  for (let j = 0; j < n; j += 1) {
    for (let k = 0; k < j; k += 1) A[j][k] = A[k][j];
  }
  for (let col = 0; col < n; col += 1) {
    let piv = col;
    for (let r = col + 1; r < n; r += 1) {
      if (Math.abs(A[r][col]) > Math.abs(A[piv][col])) piv = r;
    }
    const tmp = A[col];
    A[col] = A[piv];
    A[piv] = tmp;
    const diag = A[col][col] || 1e-18;
    for (let r = col + 1; r < n; r += 1) {
      const f = A[r][col] / diag;
      for (let c = col; c <= n; c += 1) A[r][c] -= f * A[col][c];
    }
  }
  const dq = new Array(n).fill(0);
  for (let i = n - 1; i >= 0; i -= 1) {
    let s = A[i][n];
    for (let c = i + 1; c < n; c += 1) s -= A[i][c] * dq[c];
    dq[i] = s / (A[i][i] || 1e-18);
  }
  let resSq = 0;
  let maxRow = 0;
  for (let i = 0; i < m; i += 1) {
    let ri = i === rowIdx ? -delta : 0;
    const off = i * n;
    for (let j = 0; j < n; j += 1) ri += jac[off + j] * dq[j];
    resSq += ri * ri;
    if (Math.abs(ri) > maxRow) maxRow = Math.abs(ri);
  }
  return { norm2: Math.sqrt(resSq), maxRow };
}

/** @param {HTMLElement} el */
export async function mount(el) {
  await kernel.ready();
  kernel.setGeometry(kernel.manifest.default_geometry);

  const { svg, readout } = panel(el, {
    label: "Least-squares residual against rear-pivot manufacturing error delta in WebAssembly",
    description:
      "Residual norm of the overconstrained double-wishbone-two-leg WebAssembly Jacobian as the " +
      "frame's rear upper-arm pivot moves by delta mm along fore-aft (y), vertical (z) or lateral (x).",
    prompt: "Move rear-pivot error δ away from 0 mm and compare fore-aft (y) against lateral (x).",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const deltaSlider = slider(el, {
    id: "s03-delta",
    label: "Rear pivot error δ",
    unit: "mm",
    min: -2.0,
    max: 2.0,
    step: 0.25,
    value: -1.0,
    show: true,
  });
  const driveSlider = slider(el, {
    id: "s03-drive",
    label: "Lower-arm angle θ",
    unit: "rad",
    min: -0.1,
    max: 0.1,
    step: 0.02,
    value: 0.1,
    show: true,
  });
  const dirPick = segmented(el, {
    id: "s03-dir",
    label: "Error direction",
    choices: DIRS,
    value: "9",
  });

  const tbl = table(el, {
    caption: "Two-leg Gauss-Newton WebAssembly solve",
    columns: ["Quantity", "Value"],
    rows: [],
  });

  function draw() {
    const deltaMm = Number(deltaSlider.value);
    const theta = Number(driveSlider.value);
    const rowIdx = Number(dirPick.value);
    const dirLabel = DIRS.find((d) => Number(d.value) === rowIdx)?.label || "fore-aft (y)";

    kernel.design();
    kernel.setDrive(theta);
    kernel.solve(60);
    const ev = kernel.evaluate();
    const m = kernel.manifest.layout.sizes.out;
    const n = kernel.manifest.layout.sizes.q;
    const met = kernel.metrics();

    // Unit-error residual per mm along the chosen direction (linearity holds to 4+ digits for |delta| <= 2 mm)
    const unit = solvePerturbedLS(ev.jac, m, n, rowIdx, 0.001);
    const active = solvePerturbedLS(ev.jac, m, n, rowIdx, deltaMm / 1000);

    /** @type {[number, number][]} */
    const pts = [];
    for (let d = -2.0; d <= 2.001; d += 0.25) {
      pts.push([d, Math.abs(d) * unit.norm2 * 1000]);
    }
    const maxY = Math.max(0.1, 2.0 * unit.norm2 * 1000 * 1.2);

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 20, right: 24 },
      x: { domain: [-2.1, 2.1], ticks: 4 },
      y: { domain: [0, maxY], ticks: 4 },
    });

    svg.innerHTML =
      grid +
      curve(pts, { x, y, class: "fig-line" }) +
      line({ x1: x(0), y1: box.y1, x2: x(0), y2: box.y0, class: "fig-grid", width: 1, dash: "4 4" }) +
      circle({ cx: x(deltaMm), cy: y(active.norm2 * 1000), r: 5.5, class: "fig-warn" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: `rear pivot error δ along ${dirLabel} (mm)`, size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "residual norm ‖r‖₂ (mm)", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Rear pivot error δ", `${deltaMm.toFixed(2)} mm (${dirLabel})`],
      ["Residual norm ‖r‖₂", `${(active.norm2 * 1000).toFixed(3)} mm`],
      ["Largest row |r_i|", `${(active.maxRow * 1000).toFixed(3)} mm`],
      ["Baseline camber / toe", `${met.camber.toFixed(2)}° / ${met.toe.toFixed(2)}°`],
    ]);
    readout.textContent =
      `At δ = ${deltaMm.toFixed(2)} mm (${dirLabel}), θ = ${theta.toFixed(2)} rad: ` +
      `residual norm ${(active.norm2 * 1000).toFixed(3)} mm (exact 0 along lateral x or at δ = 0).`;
  }

  react([deltaSlider, driveSlider, dirPick], draw);
  draw();
}
