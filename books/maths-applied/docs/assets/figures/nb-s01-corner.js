// Live front-view double-wishbone corner driven by the committed `double-wishbone`
// WebAssembly kernel: sweeps lower-arm angle theta live with zero pre-computation.
import { SIZE, axes, circle, label, line, panel, polygon, react, slider, table } from "./kit.js";
import * as kernel from "../data/otkd/models/double-wishbone/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 270;

/** @param {HTMLElement} el */
export async function mount(el) {
  await kernel.ready();
  kernel.setGeometry(kernel.manifest.default_geometry);
  kernel.design();
  kernel.setDrive(0);
  kernel.solve(40);
  const designW = kernel.world();
  const designM = kernel.metrics();

  const { svg, readout } = panel(el, {
    label: "Front view of the double-wishbone suspension solved live in WebAssembly",
    description:
      "Lower arm, upper arm, upright, tyre and wheel centre drawn in the front (x-z) plane from the " +
      "double-wishbone WebAssembly kernel as the lower-arm drive angle moves.",
    prompt: "Drag the lower-arm angle into bump or droop; watch camber and wheel travel update live.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const drive = slider(el, {
    id: "s01-drive",
    label: "Lower-arm angle θ",
    unit: "rad",
    min: -0.1,
    max: 0.1,
    step: 0.005,
    value: 0,
    show: true,
  });

  const tbl = table(el, {
    caption: "Live double-wishbone WebAssembly readouts",
    columns: ["Quantity", "Value", "Δ from design"],
    rows: [],
  });

  function draw() {
    const theta = Number(drive.value);
    kernel.design();
    kernel.setDrive(theta);
    const res = kernel.solve(50);
    const w = kernel.world();
    const m = kernel.metrics();

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 64, bottom: 48, top: 20, right: 24 },
      x: { domain: [0.15, 1.0], ticks: 4 },
      y: { domain: [-0.02, 0.72], ticks: 4 },
    });

    /** @param {number[]} p */
    const px = (p) => x(p[0]);
    /** @param {number[]} p */
    const py = (p) => y(p[2]);

    // kernel.metrics() reports camber and toe in degrees directly.
    const dTravel = (w.wc[2] - designW.wc[2]) * 1000;
    const dCamber = m.camber - designM.camber;
    const dToe = m.toe - designM.toe;

    // Front-view tyre profile aligned with the spindle vector (wc -> wco)
    const sx = w.wco[0] - w.wc[0];
    const sz = w.wco[2] - w.wc[2];
    const slen = Math.hypot(sx, sz) || 1;
    const nx = sx / slen;
    const nz = sz / slen;
    const tx = -nz;
    const tz = nx;
    const halfW = 0.085;
    const rad = 0.28;
    const wheelCorners = [
      [w.wc[0] - halfW * nx - rad * tx, w.wc[2] - halfW * nz - rad * tz],
      [w.wc[0] + halfW * nx - rad * tx, w.wc[2] + halfW * nz - rad * tz],
      [w.wc[0] + halfW * nx + rad * tx, w.wc[2] + halfW * nz + rad * tz],
      [w.wc[0] - halfW * nx + rad * tx, w.wc[2] - halfW * nz + rad * tz],
    ];

    svg.innerHTML =
      grid +
      polygon(
        wheelCorners.map(([cx, cz]) => [x(cx), y(cz)]),
        { class: "fig-ink", attrs: 'fill-opacity="0.10" stroke-opacity="0.55" stroke-width="1.5"' },
      ) +
      line({ x1: px(w.lcaf), y1: py(w.lcaf), x2: px(w.lbj), y2: py(w.lbj), class: "fig-line", width: 3 }) +
      line({ x1: px(w.ucaf), y1: py(w.ucaf), x2: px(w.ubj), y2: py(w.ubj), class: "fig-line", width: 3 }) +
      line({ x1: px(w.lbj), y1: py(w.lbj), x2: px(w.ubj), y2: py(w.ubj), class: "fig-warn", width: 3 }) +
      line({ x1: px(w.lbj), y1: py(w.lbj), x2: px(w.wc), y2: py(w.wc), class: "fig-ink", width: 2 }) +
      line({ x1: px(w.ubj), y1: py(w.ubj), x2: px(w.wc), y2: py(w.wc), class: "fig-ink", width: 2 }) +
      line({ x1: px(w.wc), y1: py(w.wc), x2: px(w.wco), y2: py(w.wco), class: "fig-good", width: 3 }) +
      circle({ cx: px(w.lcaf), cy: py(w.lcaf), r: 4, class: "fig-ink" }) +
      circle({ cx: px(w.ucaf), cy: py(w.ucaf), r: 4, class: "fig-ink" }) +
      circle({ cx: px(w.lbj), cy: py(w.lbj), r: 4.5, class: "fig-accent" }) +
      circle({ cx: px(w.ubj), cy: py(w.ubj), r: 4.5, class: "fig-accent" }) +
      circle({ cx: px(w.wc), cy: py(w.wc), r: 5, class: "fig-good" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "lateral x (m)", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "height z (m)", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Wheel travel", `${dTravel.toFixed(1)} mm`, `${dTravel >= 0 ? "+" : ""}${dTravel.toFixed(1)} mm`],
      ["Camber", `${m.camber.toFixed(2)}°`, `${dCamber >= 0 ? "+" : ""}${dCamber.toFixed(2)}°`],
      ["Toe", `${m.toe.toFixed(2)}°`, `${dToe >= 0 ? "+" : ""}${dToe.toFixed(2)}°`],
      ["Residual", res.toExponential(1), "—"],
    ]);
    readout.textContent =
      `At θ = ${theta.toFixed(3)} rad: wheel travel ${dTravel.toFixed(1)} mm, camber ${m.camber.toFixed(2)}°, residual ${res.toExponential(1)}.`;
  }

  react([drive], draw);
  draw();
}
