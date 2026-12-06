// Live partial-pivoting and Hilbert conditioning explorer for M03: compares naive LU
// against pivoted LU on [[delta, 1], [1, 1]] and solves Hilbert systems H_n x = b live.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;

/** @param {number} n */
function hilbertSolve(n) {
  /** @type {number[][]} */
  const A = [];
  /** @type {number[]} */
  const b = [];
  for (let i = 0; i < n; i += 1) {
    const row = [];
    let s = 0;
    for (let j = 0; j < n; j += 1) {
      const v = 1 / (i + j + 1);
      row.push(v);
      s += v;
    }
    A.push(row);
    b.push(s);
  }
  const M = A.map((r) => r.slice());
  const rhs = b.slice();
  for (let k = 0; k < n; k += 1) {
    let piv = k;
    for (let i = k + 1; i < n; i += 1) {
      if (Math.abs(M[i][k]) > Math.abs(M[piv][k])) piv = i;
    }
    [M[k], M[piv]] = [M[piv], M[k]];
    [rhs[k], rhs[piv]] = [rhs[piv], rhs[k]];
    for (let i = k + 1; i < n; i += 1) {
      const factor = M[i][k] / M[k][k];
      for (let j = k; j < n; j += 1) M[i][j] -= factor * M[k][j];
      rhs[i] -= factor * rhs[k];
    }
  }
  const x = new Array(n).fill(0);
  for (let i = n - 1; i >= 0; i -= 1) {
    let s = rhs[i];
    for (let j = i + 1; j < n; j += 1) s -= M[i][j] * x[j];
    x[i] = s / M[i][i];
  }
  let err = 0;
  let res = 0;
  for (let i = 0; i < n; i += 1) {
    err = Math.max(err, Math.abs(x[i] - 1));
    let ax = 0;
    for (let j = 0; j < n; j += 1) ax += A[i][j] * x[j];
    res = Math.max(res, Math.abs(ax - b[i]));
  }
  return { err: Math.max(1e-16, err), res: Math.max(1e-16, res) };
}

/** @param {number} kExp */
function pivotError(kExp) {
  const d = Math.pow(10, kExp);
  const exactX = 1 / (1 - d);
  // Naive elimination without pivoting
  const m = 1 / d;
  const x2 = (2 - m) / (1 - m);
  const x1Naive = (1 - x2) / d;
  // Pivoted elimination
  const y2 = (1 - 2 * d) / (1 - d);
  const y1 = 2 - y2;
  return {
    naive: Math.max(1e-16, Math.abs(x1Naive - exactX)),
    pivoted: Math.max(1e-16, Math.abs(y1 - exactX)),
  };
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Hilbert residual against true error as matrix size n grows",
    description:
      "Log10 curves of the backward residual ||Ax - b|| and the true forward error ||x - x*|| " +
      "for Hilbert matrices of order 2 to 12, alongside 2x2 pivoting error at delta = 10^k.",
    prompt: "Raise Hilbert order n or shrink pivot delta = 10^k; watch residual stay near 10^-16 while error explodes.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const order = slider(el, {
    id: "m03-order",
    label: "Hilbert order n",
    min: 2,
    max: 12,
    step: 1,
    value: 8,
    show: true,
  });
  const pivot = slider(el, {
    id: "m03-pivot",
    label: "2×2 pivot log10 δ",
    min: -16,
    max: -1,
    step: 1,
    value: -12,
    show: true,
  });

  const tbl = table(el, {
    caption: "Live linear solve diagnostics",
    columns: ["Test", "Residual", "True error"],
    rows: [],
  });

  function draw() {
    const n = Number(order.value);
    const kExp = Number(pivot.value);

    /** @type {[number, number][]} */
    const errPts = [];
    /** @type {[number, number][]} */
    const resPts = [];
    let current = { err: 1e-16, res: 1e-16 };
    for (let i = 2; i <= 12; i += 1) {
      const r = hilbertSolve(i);
      errPts.push([i, Math.log10(r.err)]);
      resPts.push([i, Math.log10(r.res)]);
      if (i === n) current = r;
    }

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 24, right: 24 },
      x: { domain: [2, 12], ticks: 5 },
      y: { domain: [-16, 1], ticks: 5 },
    });

    svg.innerHTML =
      grid +
      curve(errPts, { x, y, class: "fig-warn" }) +
      curve(resPts, { x, y, class: "fig-good" }) +
      circle({ cx: x(n), cy: y(Math.log10(current.err)), r: 5, class: "fig-warn" }) +
      circle({ cx: x(n), cy: y(Math.log10(current.res)), r: 5, class: "fig-good" }) +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-warn", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "true error", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 145, y1: box.y1 + 12, x2: box.x0 + 167, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 173, y: box.y1 + 16, text: "residual", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "Hilbert matrix order n", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "log10 norm", size: SIZE.label, class: "text-ink", rotate: -90 });

    const piv = pivotError(kExp);
    tbl.update([
      [`Hilbert n = ${n}`, current.res.toExponential(1), current.err.toExponential(1)],
      [`Naive LU (δ = 10^${kExp})`, "—", piv.naive.toExponential(1)],
      [`Pivoted LU (δ = 10^${kExp})`, "—", piv.pivoted.toExponential(1)],
    ]);
    readout.textContent =
      `Hilbert n = ${n}: residual ${current.res.toExponential(1)}, true error ${current.err.toExponential(1)}. ` +
      `At δ = 10^${kExp}, naive LU error is ${piv.naive.toExponential(1)} vs ${piv.pivoted.toExponential(1)} pivoted.`;
  }

  react([order, pivot], draw);
  draw();
}
