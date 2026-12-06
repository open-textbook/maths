// Live compliant-bush equilibrium explorer for S06 driven by the committed
// `double-wishbone-compliant` WebAssembly kernel: applies cornering load F_x, vertical
// load F_z and tie-rod bush stiffness k live and plots compliance toe shift against the rigid limit.
import { SIZE, axes, circle, curve, label, line, panel, react, slider, table } from "./kit.js";
import * as compliant from "../data/otkd/models/double-wishbone-compliant/kernel/kernel.js";
import * as rigid from "../data/otkd/models/double-wishbone/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 260;

/**
 * @param {number} logK
 * @param {number} fx
 * @param {number} fz
 */
function solveCompliant(logK, fx, fz) {
  const base = compliant.manifest.default_geometry;
  const c = Math.pow(10, -logK);
  compliant.setGeometry({ ...base, numbers: [base.numbers[0], c] });
  compliant.setLoads([0, 0, fz, fx, 0, 0]);
  compliant.design();
  compliant.setDrive(0);
  const res = compliant.solve(80);
  return { m: compliant.metrics(), res };
}

/** @param {HTMLElement} el */
export async function mount(el) {
  await Promise.all([compliant.ready(), rigid.ready()]);
  rigid.setGeometry(rigid.manifest.default_geometry);
  rigid.design();
  rigid.setDrive(0);
  rigid.solve(40);
  // kernel.metrics() reports camber and toe in degrees directly.
  const rigidCam = rigid.metrics().camber;
  const rigidToe = rigid.metrics().toe;

  const { svg, readout } = panel(el, {
    label: "Compliant-bush toe deflection against stiffness and cornering load in WebAssembly",
    description:
      "Tie-rod compliance toe shift from the rigid model as bush stiffness k varies from 10^4.25 " +
      "to 10^7.5 N/m under sideways load F_x and vertical load F_z, solved live in WebAssembly.",
    prompt: "Adjust sideways load F_x, vertical load F_z, and bush stiffness k; see where toe shift crosses the 0.1° tolerance.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const fxSlider = slider(el, {
    id: "s06-fx",
    label: "Sideways load F_x",
    unit: "N",
    min: -3000,
    max: 3000,
    step: 200,
    value: 1800,
    show: true,
  });
  const fzSlider = slider(el, {
    id: "s06-fz",
    label: "Vertical load F_z",
    unit: "N",
    min: -6000,
    max: 0,
    step: 250,
    value: -3500,
    show: true,
  });
  const kSlider = slider(el, {
    id: "s06-k",
    label: "Bush stiffness log10 k (N/m)",
    min: 4.25,
    max: 7.5,
    step: 0.25,
    value: 5.0,
    show: true,
  });

  const tbl = table(el, {
    caption: "Compliant vs rigid equilibrium pose (WebAssembly)",
    columns: ["Model", "Camber (°)", "Toe (°)", "Toe shift (°)"],
    rows: [],
  });

  function draw() {
    const fx = Number(fxSlider.value);
    const fz = Number(fzSlider.value);
    const logK = Number(kSlider.value);

    /** @type {[number, number][]} */
    const pts = [];
    for (let lk = 4.25; lk <= 7.501; lk += 0.25) {
      const r = solveCompliant(lk, fx, fz);
      const toeShift = Math.abs(r.m.toe - rigidToe);
      pts.push([lk, Math.max(-4, Math.log10(Math.max(1e-4, toeShift)))]);
    }
    const active = solveCompliant(logK, fx, fz);
    const activeCam = active.m.camber;
    const activeToe = active.m.toe;
    const toeShift = activeToe - rigidToe;

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 20, right: 24 },
      x: { domain: [4.25, 7.5], ticks: 4 },
      y: { domain: [-4, 0], ticks: 4 },
    });

    const tolY = y(-1); // 0.1 degree
    svg.innerHTML =
      grid +
      line({ x1: box.x0, y1: tolY, x2: box.x1, y2: tolY, class: "fig-warn", width: 1.8, dash: "5 4" }) +
      curve(pts, { x, y, class: "fig-line" }) +
      circle({ cx: x(logK), cy: y(Math.max(-4, Math.log10(Math.max(1e-4, Math.abs(toeShift))))), r: 5.5, class: "fig-accent" }) +
      label({ x: box.x0 + 10, y: tolY - 6, text: "0.1° chapter tolerance", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "log10 bush stiffness k (N/m)", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "log10 |Δ toe| (°)", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Rigid model", rigidCam.toFixed(4), rigidToe.toFixed(4), "0.000"],
      [`Compliant (10^${logK.toFixed(2)})`, activeCam.toFixed(4), activeToe.toFixed(4), `${toeShift >= 0 ? "+" : ""}${toeShift.toFixed(3)}`],
    ]);
    readout.textContent =
      `Under Fx = ${fx} N, Fz = ${fz} N at k = 10^${logK.toFixed(2)} N/m: toe shifts by ${toeShift.toFixed(3)}° from the rigid model.`;
  }

  react([fxSlider, fzSlider, kSlider], draw);
  draw();
}
