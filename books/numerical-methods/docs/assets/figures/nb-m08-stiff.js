// Live stiff quarter-car RK4 stability explorer for M08: integrates a 2-DOF sprung/unsprung
// suspension with explicit RK4 as tyre rate k_t and step size h vary, showing the stiffness limit.
import { SIZE, axes, curve, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;

const MS = 250;
const MU = 35;
const KS = 20000;
const CS = 1200;

/**
 * @param {number} kt
 * @param {number} h
 */
function runQuarterCar(kt, h) {
  /** @param {number[]} s */
  const rhs = (s) => {
    const [zs, vs, zu, vu] = s;
    const as = (-KS * (zs - zu) - CS * (vs - vu)) / MS;
    const au = (KS * (zs - zu) + CS * (vs - vu) - kt * zu) / MU;
    return [vs, as, vu, au];
  };
  let s = [0.02, 0, 0, 0];
  const steps = Math.min(250, Math.max(10, Math.round(0.6 / h)));
  /** @type {[number, number][]} */
  const pts = [[0, s[0] * 1000]];
  let maxMm = Math.abs(s[0] * 1000);
  let blew = false;
  for (let i = 1; i <= steps; i += 1) {
    const k1 = rhs(s);
    const k2 = rhs(s.map((v, j) => v + 0.5 * h * k1[j]));
    const k3 = rhs(s.map((v, j) => v + 0.5 * h * k2[j]));
    const k4 = rhs(s.map((v, j) => v + h * k3[j]));
    s = s.map((v, j) => v + (h / 6) * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]));
    const mm = s[0] * 1000;
    if (!Number.isFinite(mm) || Math.abs(mm) > 500) {
      blew = true;
      pts.push([i * h, Math.max(-50, Math.min(50, mm || 50))]);
      break;
    }
    maxMm = Math.max(maxMm, Math.abs(mm));
    pts.push([i * h, Math.max(-50, Math.min(50, mm))]);
  }
  return { pts, maxMm, blew };
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Explicit RK4 stability on a stiff two-mass quarter-car suspension",
    description:
      "Sprung-mass heave against time from explicit RK4 as tyre stiffness k_t and step size h change; " +
      "stiff tyres raise wheel-hop frequency and force a smaller RK4 step.",
    prompt: "Raise tyre rate log10 k_t or step size h; watch RK4 blow up once h ω_max crosses 2.8.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const ktSlider = slider(el, {
    id: "m08-kt",
    label: "Tyre rate log10 k_t (N/m)",
    min: 5.0,
    max: 7.2,
    step: 0.1,
    value: 5.3,
    show: true,
  });
  const hSlider = slider(el, {
    id: "m08-h",
    label: "RK4 step h",
    unit: "ms",
    min: 2,
    max: 40,
    step: 1,
    value: 10,
    show: true,
  });

  const tbl = table(el, {
    caption: "Stiffness and explicit RK4 stability check",
    columns: ["Quantity", "Value"],
    rows: [],
  });

  function draw() {
    const kt = Math.pow(10, Number(ktSlider.value));
    const hMs = Number(hSlider.value);
    const h = hMs / 1000;
    const omegaMax = Math.sqrt((kt + KS) / MU);
    const hCritMs = (2.785 / omegaMax) * 1000;
    const { pts, maxMm, blew } = runQuarterCar(kt, h);

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 68, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 0.6], ticks: 4 },
      y: { domain: [-50, 50], ticks: 5 },
    });

    svg.innerHTML =
      grid +
      curve(pts, { x, y, class: blew ? "fig-warn" : "fig-line" }) +
      line({ x1: box.x0, y1: y(0), x2: box.x1, y2: y(0), class: "fig-grid", width: 1 }) +
      label({ x: box.x0 + 10, y: box.y1 + 16, text: `h ω_max = ${(h * omegaMax).toFixed(2)} (limit 2.79)`, anchor: "start", size: SIZE.tick, class: "text-ink" }) +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "time t (s)", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "body heave (mm)", size: SIZE.label, class: "text-ink", rotate: -90 });

    tbl.update([
      ["Fastest frequency ω_max", `${omegaMax.toFixed(1)} rad/s`],
      ["RK4 stability limit h_crit", `${hCritMs.toFixed(1)} ms`],
      ["Chosen step h", `${hMs} ms (${blew ? "unstable" : "stable"})`],
      ["Peak body heave", blew ? "diverged" : `${maxMm.toFixed(1)} mm`],
    ]);
    readout.textContent =
      `At k_t = ${(kt / 1000).toFixed(0)} kN/m, h_crit ≈ ${hCritMs.toFixed(1)} ms. ` +
      `Step h = ${hMs} ms gives h ω_max = ${(h * omegaMax).toFixed(2)} (${blew ? "unstable — explicit RK4 blows up" : "stable"}).`;
  }

  react([ktSlider, hSlider], draw);
  draw();
}
