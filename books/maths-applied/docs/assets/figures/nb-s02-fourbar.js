// Live two-circle planar four-bar explorer for S02: shows both intersection branches
// (car assembly vs mirror assembly) and the fold distance as lower-arm angle theta sweeps.
import { SIZE, axes, circle, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 270;

// Planar front-view four-bar geometry matching double-wishbone (in metres)
const L_IN = [0.25, 0.22];
const U_IN = [0.32, 0.44];
const L_LEN = 0.43;
const U_LEN = 0.34;
const UP_LEN = 0.23;

/**
 * Intersect two circles (c1, r1) and (c2, r2); returns [upper, lower] or null if disjoint.
 * @param {number[]} c1
 * @param {number} r1
 * @param {number[]} c2
 * @param {number} r2
 */
function intersectCircles(c1, r1, c2, r2) {
  const dx = c2[0] - c1[0];
  const dz = c2[1] - c1[1];
  const d = Math.hypot(dx, dz);
  if (d > r1 + r2 || d < Math.abs(r1 - r2) || d === 0) return { pts: null, d, margin: r1 + r2 - d };
  const a = (r1 * r1 - r2 * r2 + d * d) / (2 * d);
  const h = Math.sqrt(Math.max(0, r1 * r1 - a * a));
  const mx = c1[0] + (a * dx) / d;
  const mz = c1[1] + (a * dz) / d;
  const p1 = [mx + (h * dz) / d, mz - (h * dx) / d];
  const p2 = [mx - (h * dz) / d, mz + (h * dx) / d];
  const pts = p1[1] >= p2[1] ? [p1, p2] : [p2, p1];
  return { pts, d, margin: r1 + r2 - d };
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout } = panel(el, {
    label: "Two-circle intersection of the planar four-bar wishbone across lower-arm angle",
    description:
      "Front-view planar four-bar showing the two circle intersections for the upper ball joint: " +
      "the car's upper branch and the inverted mirror branch, plus how close they come to a fold.",
    prompt: "Sweep lower-arm rotation θ; watch both branches move and see how far the linkage sits from its fold.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const angle = slider(el, {
    id: "s02-angle",
    label: "Lower-arm angle θ",
    unit: "°",
    min: -45,
    max: 45,
    step: 1,
    value: 0,
    show: true,
  });

  const tbl = table(el, {
    caption: "Both assembly branches of the planar four-bar",
    columns: ["Branch", "UBJ x (m)", "UBJ z (m)", "Upright tilt (°)"],
    rows: [],
  });

  function draw() {
    const deg = Number(angle.value);
    const rad = (deg * Math.PI) / 180;
    const lbj = [L_IN[0] + L_LEN * Math.cos(rad), L_IN[1] + L_LEN * Math.sin(rad)];
    const hit = intersectCircles(U_IN, U_LEN, lbj, UP_LEN);

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 64, bottom: 48, top: 20, right: 24 },
      x: { domain: [0.1, 0.9], ticks: 4 },
      y: { domain: [-0.15, 0.75], ticks: 5 },
    });

    let body =
      line({ x1: x(L_IN[0]), y1: y(L_IN[1]), x2: x(lbj[0]), y2: y(lbj[1]), class: "fig-line", width: 3 }) +
      circle({ cx: x(L_IN[0]), cy: y(L_IN[1]), r: 4, class: "fig-ink" }) +
      circle({ cx: x(U_IN[0]), cy: y(U_IN[1]), r: 4, class: "fig-ink" }) +
      circle({ cx: x(lbj[0]), cy: y(lbj[1]), r: 4.5, class: "fig-accent" });

    if (hit.pts) {
      const [car, mirror] = hit.pts;
      body +=
        line({ x1: x(U_IN[0]), y1: y(U_IN[1]), x2: x(mirror[0]), y2: y(mirror[1]), class: "fig-grid", width: 1.5, dash: "4 4" }) +
        line({ x1: x(lbj[0]), y1: y(lbj[1]), x2: x(mirror[0]), y2: y(mirror[1]), class: "fig-grid", width: 1.5, dash: "4 4" }) +
        circle({ cx: x(mirror[0]), cy: y(mirror[1]), r: 4, class: "fig-warn" }) +
        line({ x1: x(U_IN[0]), y1: y(U_IN[1]), x2: x(car[0]), y2: y(car[1]), class: "fig-good", width: 3 }) +
        line({ x1: x(lbj[0]), y1: y(lbj[1]), x2: x(car[0]), y2: y(car[1]), class: "fig-warn", width: 3 }) +
        circle({ cx: x(car[0]), cy: y(car[1]), r: 5, class: "fig-good" });

      const tiltCar = Math.atan2(car[0] - lbj[0], car[1] - lbj[1]) * (180 / Math.PI);
      const tiltMir = Math.atan2(mirror[0] - lbj[0], mirror[1] - lbj[1]) * (180 / Math.PI);
      const sep = Math.hypot(car[0] - mirror[0], car[1] - mirror[1]) * 1000;
      tbl.update([
        ["Car branch", car[0].toFixed(3), car[1].toFixed(3), tiltCar.toFixed(2)],
        ["Mirror branch", mirror[0].toFixed(3), mirror[1].toFixed(3), tiltMir.toFixed(2)],
      ]);
      readout.textContent =
        `At θ = ${deg}°: car UBJ (${car[0].toFixed(3)}, ${car[1].toFixed(3)}) m, branch separation ${sep.toFixed(1)} mm (fold margin ${(hit.margin * 1000).toFixed(1)} mm).`;
    } else {
      tbl.update([["No intersection", "—", "—", "past fold"]]);
      readout.textContent = `At θ = ${deg}°: the two circles no longer intersect (past the geometric fold).`;
    }

    svg.innerHTML =
      grid +
      body +
      label({ x: (box.x0 + box.x1) / 2, y: box.y0 + 38, text: "lateral x (m)", size: SIZE.label, class: "text-ink" }) +
      label({ x: 18, y: (box.y0 + box.y1) / 2, text: "height z (m)", size: SIZE.label, class: "text-ink", rotate: -90 });
  }

  react([angle], draw);
  draw();
}
