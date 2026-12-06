// Live Jacobian singular-value spectrum explorer for S04: reads the live Jacobian
// from the `double-wishbone-two-leg` WebAssembly kernel, computes its singular values
// via Jacobi eigendecomposition of J^T J, and compares them against rank tolerance rtol.
import { SIZE, axes, circle, label, line, panel, react, slider, table } from "./kit.js";
import * as twoLeg from "../data/otkd/models/double-wishbone-two-leg/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 260;

/**
 * Compute sorted singular values of an m x n row-major matrix via symmetric Jacobi on J^T J.
 * @param {number[]} flat
 * @param {number} m
 * @param {number} n
 */
function singularValues(flat, m, n) {
  /** @type {number[][]} */
  const A = Array.from({ length: n }, () => new Array(n).fill(0));
  for (let i = 0; i < m; i += 1) {
    const off = i * n;
    for (let j = 0; j < n; j += 1) {
      const aij = flat[off + j];
      if (aij === 0) continue;
      for (let k = j; k < n; k += 1) A[j][k] += aij * flat[off + k];
    }
  }
  for (let j = 0; j < n; j += 1) {
    for (let k = 0; k < j; k += 1) A[j][k] = A[k][j];
  }
  for (let sweep = 0; sweep < 25; sweep += 1) {
    let maxOff = 0;
    for (let p = 0; p < n; p += 1) {
      for (let q = p + 1; q < n; q += 1) {
        const apq = A[p][q];
        if (Math.abs(apq) > maxOff) maxOff = Math.abs(apq);
        if (Math.abs(apq) < 1e-15) continue;
        const tau = (A[q][q] - A[p][p]) / (2 * apq);
        const t = tau >= 0 ? 1 / (tau + Math.sqrt(1 + tau * tau)) : -1 / (-tau + Math.sqrt(1 + tau * tau));
        const c = 1 / Math.sqrt(1 + t * t);
        const s = t * c;
        const app = A[p][p];
        const aqq = A[q][q];
        A[p][p] = app - t * apq;
        A[q][q] = aqq + t * apq;
        A[p][q] = 0;
        A[q][p] = 0;
        for (let r = 0; r < n; r += 1) {
          if (r === p || r === q) continue;
          const arp = A[r][p];
          const arq = A[r][q];
          A[r][p] = c * arp - s * arq;
          A[p][r] = A[r][p];
          A[r][q] = s * arp + c * arq;
          A[q][r] = A[r][q];
        }
      }
    }
    if (maxOff < 1e-14) break;
  }
  return A.map((row, i) => Math.sqrt(Math.max(0, row[i]))).sort((a, b) => b - a);
}

/** @param {HTMLElement} el */
export async function mount(el) {
  await twoLeg.ready();
  twoLeg.setGeometry(twoLeg.manifest.default_geometry);

  const { svg, readout } = panel(el, {
    label: "Live Jacobian singular values of the two-leg suspension against rank tolerance",
    description:
      "Log10 singular values computed live from the double-wishbone-two-leg WebAssembly Jacobian " +
      "with a draggable rank tolerance threshold rtol * sigma_max.",
    prompt: "Move the rank tolerance or lower-arm angle; see every singular value sit cleanly above 10^-10.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const rtolSlider = slider(el, {
    id: "s04-rtol",
    label: "Rank tolerance log10 rtol",
    min: -16,
    max: -1,
    step: 0.5,
    value: -10,
    show: true,
  });
  const driveSlider = slider(el, {
    id: "s04-drive",
    label: "Lower-arm angle θ",
    unit: "rad",
    min: -0.1,
    max: 0.1,
    step: 0.02,
    value: 0,
    show: true,
  });

  const tbl = table(el, {
    caption: "Live Jacobian SVD diagnostics (double-wishbone-two-leg)",
    columns: ["Quantity", "Value"],
    rows: [],
  });

  function draw() {
    const rtolExp = Number(rtolSlider.value);
    const theta = Number(driveSlider.value);
    twoLeg.design();
    twoLeg.setDrive(theta);
    twoLeg.solve(50);
    const ev = twoLeg.evaluate();
    const m = twoLeg.manifest.layout.sizes.out;
    const n = twoLeg.manifest.layout.sizes.q;
    const svals = singularValues(ev.jac, m, n);
    const sMax = svals[0] || 1;
    const sMin = svals[svals.length - 1] || 0;
    const cutoff = sMax * Math.pow(10, rtolExp);
    const rank = svals.filter((v) => v > cutoff).length;

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 20, right: 24 },
      x: { domain: [1, n], ticks: 5 },
      y: { domain: [-16, 2], ticks: 5 },
    });

    const cutY = Math.max(-16, Math.min(2, Math.log10(Math.max(1e-16, cutoff))));
    const dots = svals
      .map((v, i) => {
        const ly = Math.max(-16, Math.min(2, Math.log10(Math.max(1e-16, v))));
        const kept = v > cutoff;
        return circle({ cx: x(i + 1), cy: y(ly), r: 4, class: kept ? "fig-accent" : "fig-warn" });
      })
      .join("");

    svg.innerHTML =
      grid +
      line({ x1: box.x0, y1: y(cutY), x2: box.x1, y2: y(cutY), class: "fig-warn", width: 2, dash: "5 4" }) +
      dots +
      label({ x: box.x0 + 10, y: Math.max(box.y1 + 14, y(cutY) - 6), text: `cutoff rtol · σ₁ = ${cutoff.toExponential(1)}`, anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "singular value index i", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "log10 σ_i", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Jacobian shape", `${m} rows × ${n} unknowns`],
      ["Numerical rank", `${rank} / ${n}`],
      ["σ_max / σ_min (κ)", `${(sMax / Math.max(1e-16, sMin)).toFixed(1)}`],
      ["Smallest σ_min", sMin.toExponential(2)],
    ]);
    readout.textContent =
      `Jacobian (${m} rows, ${n} unknowns) has numerical rank ${rank} of ${n} at tolerance 10^${rtolExp}; condition number ${(sMax / Math.max(1e-16, sMin)).toFixed(1)}.`;
  }

  react([rtolSlider, driveSlider], draw);
  draw();
}
