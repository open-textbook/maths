// Live cornering roll & lateral load-transfer explorer for S08 driven by the committed
// `four-corner-multilink` WebAssembly kernel: maps lateral acceleration a_y (g) to
// load transfer, body roll, and live four-corner camber across the whole car.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";
import * as kernel from "../data/otkd/models/four-corner-multilink/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 260;

// Representative single-seater parameters matching S08 §6
const MASS = 700;
const G = 9.81;
const CG_H = 0.30;
const TRACK = 1.55;
const ROLL_RATE = 24000; // N·m / rad

/** @param {Record<string, number[]>} world */
function frontCambers(world) {
  /** @param {string} c */
  const cam = (c) => {
    const wc = world[`wc-${c}`];
    const wco = world[`wco-${c}`];
    const dx = wco[0] - wc[0];
    const dy = wco[1] - wc[1];
    const dz = wco[2] - wc[2];
    const horiz = Math.hypot(dx, dy);
    const sign = c === "fr" || c === "rr" ? 1 : -1;
    return sign * Math.atan2(dz, horiz) * (180 / Math.PI);
  };
  return { fr: cam("fr"), fl: cam("fl"), rr: cam("rr"), rl: cam("rl") };
}

/** @param {HTMLElement} el */
export async function mount(el) {
  await kernel.ready();
  kernel.setGeometry(kernel.manifest.default_geometry);
  kernel.design();
  kernel.setDrive([0, 0, 0, 0, 0]);
  kernel.solve(60);
  const zeroCam = frontCambers(kernel.world());

  // Pre-build curve live via WASM across a_y = 0 .. 0.6 g
  /** @type {[number, number][]} */
  const outCurve = [];
  /** @type {[number, number][]} */
  const inCurve = [];
  for (let i = 0; i <= 12; i += 1) {
    const ay = 0.05 * i;
    const rollRad = (MASS * ay * G * CG_H) / ROLL_RATE;
    const roadDiff = TRACK * Math.sin(rollRad);
    kernel.design();
    kernel.setDrive([-roadDiff / 2, roadDiff / 2, -roadDiff / 2, roadDiff / 2, 0]);
    kernel.solve(60);
    const cam = frontCambers(kernel.world());
    const rollDeg = rollRad * (180 / Math.PI);
    outCurve.push([ay, cam.fl - zeroCam.fl + rollDeg]);
    inCurve.push([ay, cam.fr - zeroCam.fr - rollDeg]);
  }

  const { svg, readout } = panel(el, {
    label: "Live four-corner roll and camber gain under lateral acceleration in WebAssembly",
    description:
      "Outside and inside front tyre camber against ground across lateral acceleration 0 to 0.6 g, " +
      "combining body roll with live four-corner-multilink WebAssembly kinematics.",
    prompt: "Increase lateral acceleration a_y; see body roll eat into outside-tyre negative camber.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const aySlider = slider(el, {
    id: "s08-ay",
    label: "Lateral acceleration a_y",
    unit: "g",
    min: 0,
    max: 0.6,
    step: 0.05,
    value: 0.3,
    show: true,
  });

  const tbl = table(el, {
    caption: "Live four-corner WebAssembly cornering pose",
    columns: ["Quantity", "Value"],
    rows: [],
  });

  function draw() {
    const ay = Number(aySlider.value);
    const latForce = MASS * ay * G;
    const transfer = (latForce * CG_H) / TRACK;
    const rollRad = (latForce * CG_H) / ROLL_RATE;
    const rollDeg = rollRad * (180 / Math.PI);
    const roadDiff = TRACK * Math.sin(rollRad);

    kernel.design();
    kernel.setDrive([-roadDiff / 2, roadDiff / 2, -roadDiff / 2, roadDiff / 2, 0]);
    kernel.solve(60);
    const cam = frontCambers(kernel.world());
    const outGround = cam.fl - zeroCam.fl + rollDeg;
    const inGround = cam.fr - zeroCam.fr - rollDeg;

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 68, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 0.6], ticks: 4 },
      y: { domain: [-2.5, 2.5], ticks: 5 },
    });

    svg.innerHTML =
      grid +
      line({ x1: box.x0, y1: y(0), x2: box.x1, y2: y(0), class: "fig-grid", width: 1 }) +
      curve(outCurve, { x, y, class: "fig-warn" }) +
      curve(inCurve, { x, y, class: "fig-good" }) +
      circle({ cx: x(ay), cy: y(outGround), r: 5, class: "fig-warn" }) +
      circle({ cx: x(ay), cy: y(inGround), r: 5, class: "fig-good" }) +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-warn", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "outside front", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 155, y1: box.y1 + 12, x2: box.x0 + 177, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 183, y: box.y1 + 16, text: "inside front", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "lateral acceleration a_y (g)", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "Δ camber to ground (°)", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Lateral load transfer", `${(transfer / 1000).toFixed(2)} kN`],
      ["Body roll angle", `${rollDeg.toFixed(2)}° (road Δ = ${(roadDiff * 1000).toFixed(1)} mm)`],
      ["Outside front Δcamber", `${outGround >= 0 ? "+" : ""}${outGround.toFixed(2)}°`],
      ["Inside front Δcamber", `${inGround >= 0 ? "+" : ""}${inGround.toFixed(2)}°`],
    ]);
    readout.textContent =
      `At a_y = ${ay.toFixed(2)} g: load transfer ${(transfer / 1000).toFixed(2)} kN, roll ${rollDeg.toFixed(2)}°, outside front camber shifts ${outGround >= 0 ? "+" : ""}${outGround.toFixed(2)}°.`;
  }

  react([aySlider], draw);
  draw();
}
