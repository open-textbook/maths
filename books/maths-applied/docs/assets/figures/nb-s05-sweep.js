// Live suspension travel sweep & pivot-sensitivity explorer for S05 driven by the
// committed `double-wishbone` WebAssembly kernel: sweeps bump/droop live and overlays
// the camber curve after shifting the upper inner pivot height by delta_z mm.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";
import * as kernel from "../data/otkd/models/double-wishbone/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 260;

/**
 * @param {number} dzMm
 * @param {number} frames
 */
function runSweep(dzMm, frames) {
  const base = kernel.manifest.default_geometry;
  /** @type {Record<string, number[]>} */
  const points = {};
  for (const [k, v] of Object.entries(base.points)) points[k] = v.slice();
  points.ucaf[2] += dzMm / 1000;
  points.ucar[2] += dzMm / 1000;
  kernel.setGeometry({ ...base, points });
  kernel.design();
  kernel.setDrive(0);
  kernel.solve(40);
  const z0 = kernel.world().wc[2];
  const c0 = kernel.metrics().camber;

  /** @type {[number, number][]} */
  const pts = [];
  let minC = Infinity;
  let maxC = -Infinity;
  for (let i = 0; i < frames; i += 1) {
    const theta = -0.1 + (0.2 * i) / Math.max(1, frames - 1);
    kernel.design();
    kernel.setDrive(theta);
    kernel.solve(40);
    const travel = (kernel.world().wc[2] - z0) * 1000;
    // kernel.metrics().camber is already in degrees.
    const dCam = kernel.metrics().camber - c0;
    pts.push([travel, dCam]);
    if (dCam < minC) minC = dCam;
    if (dCam > maxC) maxC = dCam;
  }
  return { pts, span: maxC - minC };
}

/** @param {HTMLElement} el */
export async function mount(el) {
  await kernel.ready();
  const baseSweep = runSweep(0, 21);

  const { svg, readout } = panel(el, {
    label: "Live camber-against-travel sweep and upper-pivot sensitivity in WebAssembly",
    description:
      "Camber change over wheel travel solved live in the double-wishbone WebAssembly kernel, " +
      "comparing the baseline geometry against shifting the upper inner pivots by dz mm.",
    prompt: "Shift the upper inner pivot height dz or change frame count; watch camber gain steepen or flatten live.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const dzSlider = slider(el, {
    id: "s05-dz",
    label: "Upper pivot Δz",
    unit: "mm",
    min: -15,
    max: 15,
    step: 1,
    value: -10,
    show: true,
  });
  const framesSlider = slider(el, {
    id: "s05-frames",
    label: "Frames in sweep",
    min: 5,
    max: 41,
    step: 4,
    value: 17,
    show: true,
  });

  const tbl = table(el, {
    caption: "Live WebAssembly camber sweep comparison",
    columns: ["Geometry", "Frames", "Camber span (°)"],
    rows: [],
  });

  function draw() {
    const dz = Number(dzSlider.value);
    const frames = Number(framesSlider.value);
    const active = runSweep(dz, frames);

    const allC = [...baseSweep.pts, ...active.pts].map((p) => p[1]);
    const cLo = Math.min(-1.5, Math.floor((Math.min(...allC) - 0.25) * 2) / 2);
    const cHi = Math.max(1.5, Math.ceil((Math.max(...allC) + 0.25) * 2) / 2);

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 68, bottom: 48, top: 24, right: 24 },
      x: { domain: [-50, 50], ticks: 4 },
      y: { domain: [cLo, cHi], ticks: 4 },
    });

    svg.innerHTML =
      grid +
      curve(baseSweep.pts, { x, y, class: "fig-good" }) +
      curve(active.pts, { x, y, class: "fig-line" }) +
      active.pts.map(([px, py]) => circle({ cx: x(px), cy: y(py), r: 3, class: "fig-accent" })).join("") +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "baseline", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 130, y1: box.y1 + 12, x2: box.x0 + 152, y2: box.y1 + 12, class: "fig-line", width: 2.4 }) +
      label({ x: box.x0 + 158, y: box.y1 + 16, text: `Δz = ${dz} mm`, anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "wheel travel (mm)", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "Δ camber (°)", size: SIZE.label, class: "text-ink", rotate: -90 });

    const sens = dz !== 0 ? (active.span - baseSweep.span) / dz : 0;
    tbl.update([
      ["Baseline (Δz = 0)", "21", baseSweep.span.toFixed(2)],
      [`Shifted (Δz = ${dz} mm)`, String(frames), active.span.toFixed(2)],
    ]);
    readout.textContent =
      `Solved ${frames} frames live: camber span ${active.span.toFixed(2)}° vs baseline ${baseSweep.span.toFixed(2)}° ` +
      `(sensitivity ${sens.toFixed(3)} °/mm).`;
  }

  react([dzSlider, framesSlider], draw);
  draw();
}
