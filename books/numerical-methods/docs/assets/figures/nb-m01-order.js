// Live convergence order of forward (order 1) vs central (order 2) differences
// on f(x) = e^x at x = 1 as step size h halves repeatedly.
import { SIZE, axes, circle, curve, label, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 280;
const EXACT = Math.E;

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout, claim } = panel(el, {
    label: "Forward and central difference error against step size h on log-log axes",
    description:
      "Log-log plot of |D(h) - e| against h for forward difference (slope 1) and central " +
      "difference (slope 2) as h halves from 0.2 down to 0.2 / 2^(n-1).",
    prompt: "Increase the number of halvings: watch the slope give the order p before round-off bends the line.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const halvings = slider(el, {
    id: "halvings",
    label: "Step sizes (h = 0.2, 0.1, …)",
    min: 3,
    max: 12,
    step: 1,
    value: 6,
    show: true,
  });

  const tbl = table(el, {
    caption: "Halving h and observed order p = log2(e(2h) / e(h))",
    columns: ["h", "Forward error", "p (fwd)", "Central error", "p (cen)"],
    rows: [],
  });

  function draw() {
    const n = Number(halvings.value);
    const rows = [];
    const fwdPts = [];
    const cenPts = [];
    let prevF = null;
    let prevC = null;

    for (let i = 0; i < n; i += 1) {
      const h = 0.2 / 2 ** i;
      const ef = Math.abs((Math.exp(1 + h) - EXACT) / h - EXACT);
      const ec = Math.abs((Math.exp(1 + h) - Math.exp(1 - h)) / (2 * h) - EXACT);
      const pf = prevF !== null && ef > 0 ? Math.log2(prevF / ef) : null;
      const pc = prevC !== null && ec > 0 ? Math.log2(prevC / ec) : null;
      prevF = ef;
      prevC = ec;
      if (ef > 0) fwdPts.push([Math.log10(h), Math.log10(ef)]);
      if (ec > 0) cenPts.push([Math.log10(h), Math.log10(ec)]);
      rows.push({ h, ef, pf, ec, pc });
    }

    const xs = fwdPts.map((p) => p[0]);
    const ys = [...fwdPts.map((p) => p[1]), ...cenPts.map((p) => p[1])];
    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 74, bottom: 48, top: 28, right: 24 },
      x: { domain: [Math.min(...xs) - 0.2, Math.max(...xs) + 0.2], ticks: 4 },
      y: { domain: [Math.floor(Math.min(...ys)) - 0.5, Math.ceil(Math.max(...ys)) + 0.5], ticks: 4 },
    });

    svg.innerHTML =
      grid +
      curve(fwdPts, { x, y, class: "fig-line" }) +
      curve(cenPts, { x, y, class: "fig-warn", attrs: 'style="fill:none" stroke-dasharray="6 3"' }) +
      fwdPts.map(([px, py]) => circle({ cx: x(px), cy: y(py), r: 3.5, class: "fig-accent" })).join("") +
      cenPts.map(([px, py]) => circle({ cx: x(px), cy: y(py), r: 3.5, class: "fig-warn" })).join("") +
      label({
        x: box.x0 + 10,
        y: 16,
        text: "solid: forward (order 1) · dashed: central (order 2)",
        anchor: "start",
        size: SIZE.tick,
        class: "text-ink",
      }) +
      label({
        x: (box.x0 + box.x1) / 2,
        y: box.y0 + 38,
        text: "log10 h",
        size: SIZE.label,
        class: "text-ink",
      }) +
      label({
        x: 18,
        y: (box.y0 + box.y1) / 2,
        text: "log10 |error|",
        size: SIZE.label,
        class: "text-ink",
        rotate: -90,
      });

    const tail = rows.slice(-6);
    tbl.update(
      tail.map((r) => [
        r.h.toExponential(2),
        r.ef.toExponential(2),
        r.pf === null ? "—" : r.pf.toFixed(2),
        r.ec.toExponential(2),
        r.pc === null ? "—" : r.pc.toFixed(2),
      ]),
    );
    const last = rows[rows.length - 1];
    readout.textContent =
      `At h = ${last.h.toExponential(2)}: forward observed order ` +
      `${last.pf === null ? "—" : last.pf.toFixed(2)}, central observed order ` +
      `${last.pc === null ? "—" : last.pc.toFixed(2)}.`;
    claim([]);
  }

  react([halvings], draw);
  draw();
}
