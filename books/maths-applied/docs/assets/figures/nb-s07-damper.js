// Live 2-DOF quarter-car damper explorer for S07: integrates sprung and unsprung mass
// with RK4 as damping ratio zeta and tyre stiffness k_t vary, showing undamped bounce vs settling.
import { SIZE, axes, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;

const MS = 250;
const MU = 35;
const KS = 20000;

/**
 * @param {number} zeta
 * @param {number} ktKn
 */
function simulate(zeta, ktKn) {
  const kt = ktKn * 1000;
  const c = 2 * zeta * Math.sqrt(KS * MS);
  /** @param {number[]} s */
  const rhs = (s) => {
    const [zs, vs, zu, vu] = s;
    const fs = KS * (zs - zu) + c * (vs - vu);
    return [vs, -fs / MS, vu, (fs - kt * zu) / MU];
  };
  const h = 0.004;
  const steps = 625; // 2.5 s
  let s = [0.03, 0, 0.01, 0];
  /** @type {[number, number][]} */
  const bodyPts = [];
  /** @type {[number, number][]} */
  const wheelPts = [];
  let settleT = 2.5;
  for (let i = 0; i <= steps; i += 1) {
    const t = i * h;
    if (i % 3 === 0) {
      bodyPts.push([t, s[0] * 1000]);
      wheelPts.push([t, s[2] * 1000]);
    }
    if (Math.abs(s[0]) > 0.003) settleT = t;
    const k1 = rhs(s);
    const k2 = rhs(s.map((v, j) => v + 0.5 * h * k1[j]));
    const k3 = rhs(s.map((v, j) => v + 0.5 * h * k2[j]));
    const k4 = rhs(s.map((v, j) => v + h * k3[j]));
    s = s.map((v, j) => v + (h / 6) * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]));
  }
  const fBody = Math.sqrt(KS / MS) / (2 * Math.PI);
  const fHop = Math.sqrt((kt + KS) / MU) / (2 * Math.PI);
  return { bodyPts, wheelPts, settleT, fBody, fHop, c };
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Quarter-car body heave and wheel hop across damping ratio zeta and tyre stiffness",
    description:
      "Time response of sprung mass and unsprung wheel mass released from a 30 mm step, " +
      "integrated live with RK4 as damping ratio zeta and tyre rate k_t vary.",
    prompt: "Set ζ = 0 to see conservative oscillation, then raise ζ towards 0.3–1.0 and watch it settle.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const zetaSlider = slider(el, {
    id: "s07-zeta",
    label: "Damping ratio ζ",
    min: 0,
    max: 1.5,
    step: 0.05,
    value: 0.3,
    show: true,
  });
  const ktSlider = slider(el, {
    id: "s07-kt",
    label: "Tyre stiffness k_t",
    unit: "kN/m",
    min: 100,
    max: 400,
    step: 10,
    value: 200,
    show: true,
  });

  const tbl = table(el, {
    caption: "Quarter-car modal frequencies and settling",
    columns: ["Quantity", "Value"],
    rows: [],
  });

  function draw() {
    const zeta = Number(zetaSlider.value);
    const kt = Number(ktSlider.value);
    const sim = simulate(zeta, kt);

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 68, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 2.5], ticks: 5 },
      y: { domain: [-35, 35], ticks: 5 },
    });

    svg.innerHTML =
      grid +
      line({ x1: box.x0, y1: y(0), x2: box.x1, y2: y(0), class: "fig-grid", width: 1 }) +
      curve(sim.wheelPts, { x, y, class: "fig-good" }) +
      curve(sim.bodyPts, { x, y, class: "fig-line" }) +
      line({ x1: box.x0 + 10, y1: box.y1 + 12, x2: box.x0 + 32, y2: box.y1 + 12, class: "fig-line", width: 2.4 }) +
      label({ x: box.x0 + 38, y: box.y1 + 16, text: "body heave", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      line({ x1: box.x0 + 145, y1: box.y1 + 12, x2: box.x0 + 167, y2: box.y1 + 12, class: "fig-good", width: 2.4 }) +
      label({ x: box.x0 + 173, y: box.y1 + 16, text: "wheel hop", anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "time t (s)", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "displacement (mm)", size: SIZE.label, class: "text-ink", rotate: -90 });

    const regime = zeta === 0 ? "undamped (conservative)" : zeta < 1 ? "underdamped" : zeta === 1 ? "critically damped" : "overdamped";
    tbl.update([
      ["Damper coefficient c", `${sim.c.toFixed(0)} N·s/m (${regime})`],
      ["Body bounce frequency", `${sim.fBody.toFixed(2)} Hz`],
      ["Wheel hop frequency", `${sim.fHop.toFixed(1)} Hz`],
      ["10% settling time", zeta === 0 ? "never settles" : `${sim.settleT.toFixed(2)} s`],
    ]);
    readout.textContent =
      `At ζ = ${zeta.toFixed(2)} (${regime}) and k_t = ${kt} kN/m: body bounce ${sim.fBody.toFixed(2)} Hz, wheel hop ${sim.fHop.toFixed(1)} Hz.`;
  }

  react([zetaSlider, ktSlider], draw);
  draw();
}
