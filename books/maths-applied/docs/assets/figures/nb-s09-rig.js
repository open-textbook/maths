// Live four-corner suspension rig driven by the committed `four-corner-multilink`
// WebAssembly kernel: 13 moving bodies, 91 unknowns, solved in the browser on every
// slider move with zero pre-computation.
import { SIZE, label, line, panel, polygon, react, slider, table } from "./kit.js";
import * as kernel from "../data/otkd/models/four-corner-multilink/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 320;
const CORNERS = ["fr", "fl", "rr", "rl"];
const FRONT = new Set(["fr", "fl"]);

const BODY_SECTIONS = [
  [2.1, -0.08, 0.08, 0.1, 0.16],
  [1.62, -0.18, 0.18, 0.06, 0.34],
  [1.05, -0.27, 0.27, 0.05, 0.56],
  [0.1, -0.32, 0.32, 0.05, 0.6],
  [-0.95, -0.22, 0.22, 0.05, 0.42],
  [-1.7, -0.1, 0.1, 0.05, 0.22],
];

/** @param {number[][]} sections */
function loft(sections) {
  /** @type {number[][][]} */
  const faces = [];
  for (let i = 0; i < sections.length - 1; i += 1) {
    const [y0, a0, b0, z0, d0] = sections[i];
    const [y1, a1, b1, z1, d1] = sections[i + 1];
    faces.push(
      [[a0, y0, d0], [b0, y0, d0], [b1, y1, d1], [a1, y1, d1]],
      [[a0, y0, z0], [b0, y0, z0], [b1, y1, z1], [a1, y1, z1]],
      [[a0, y0, z0], [a0, y0, d0], [a1, y1, d1], [a1, y1, z1]],
      [[b0, y0, z0], [b0, y0, d0], [b1, y1, d1], [b1, y1, z1]],
    );
  }
  return faces;
}

const BODY_FACES = [
  ...loft(BODY_SECTIONS),
  [[-0.85, 1.92, 0.07], [0.85, 1.92, 0.07], [0.85, 2.1, 0.07], [-0.85, 2.1, 0.07]],
  [[-0.5, -1.78, 0.82], [0.5, -1.78, 0.82], [0.5, -1.92, 0.82], [-0.5, -1.92, 0.82]],
];

const YAW = -0.62;
const PITCH = 0.42;

/** @param {number[]} p */
function rot(p) {
  const cy = Math.cos(YAW);
  const sy = Math.sin(YAW);
  const x = cy * p[0] - sy * p[1];
  const y0 = sy * p[0] + cy * p[1];
  const cp = Math.cos(PITCH);
  const sp = Math.sin(PITCH);
  return [x, cp * y0 - sp * p[2], sp * y0 + cp * p[2]];
}

/**
 * @param {number[][]} pts
 * @returns {{ project: (p: number[]) => [number, number, number] }}
 */
function makeCamera(pts) {
  let cx = 0;
  let cy = 0;
  let cz = 0;
  for (const p of pts) {
    cx += p[0];
    cy += p[1];
    cz += p[2];
  }
  cx /= pts.length;
  cy /= pts.length;
  cz /= pts.length;
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  for (const p of pts) {
    const r = rot([p[0] - cx, p[1] - cy, p[2] - cz]);
    if (r[0] < minX) minX = r[0];
    if (r[0] > maxX) maxX = r[0];
    if (r[2] < minZ) minZ = r[2];
    if (r[2] > maxZ) maxZ = r[2];
  }
  const scale = Math.min((WIDTH - 56) / Math.max(maxX - minX, 0.1), (HEIGHT - 48) / Math.max(maxZ - minZ, 0.1));
  const midX = (minX + maxX) / 2;
  const midZ = (minZ + maxZ) / 2;
  return {
    project(p) {
      const r = rot([p[0] - cx, p[1] - cy, p[2] - cz]);
      return [WIDTH / 2 + scale * (r[0] - midX), HEIGHT / 2 - scale * (r[2] - midZ), r[1]];
    },
  };
}

/**
 * @param {Record<string, number[]>} world
 * @param {string} c
 */
function wheelPoly(world, c) {
  const wc = world[`wc-${c}`];
  const wco = world[`wco-${c}`];
  const patch = world[`patch-${c}`];
  const radius = Math.max(wc[2] - patch[2], 0.2);
  const nx = wco[0] - wc[0];
  const ny = wco[1] - wc[1];
  const nz = wco[2] - wc[2];
  const nlen = Math.hypot(nx, ny, nz) || 1;
  const n = [nx / nlen, ny / nlen, nz / nlen];
  const h = Math.abs(n[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
  const ux = n[1] * h[2] - n[2] * h[1];
  const uy = n[2] * h[0] - n[0] * h[2];
  const uz = n[0] * h[1] - n[1] * h[0];
  const ulen = Math.hypot(ux, uy, uz) || 1;
  const u = [ux / ulen, uy / ulen, uz / ulen];
  const v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]];
  const steps = 16;
  const ring = (offset) => {
    /** @type {number[][]} */
    const pts = [];
    for (let i = 0; i < steps; i += 1) {
      const a = (2 * Math.PI * i) / steps;
      const ca = Math.cos(a);
      const sa = Math.sin(a);
      pts.push([
        wc[0] + n[0] * offset + radius * (ca * u[0] + sa * v[0]),
        wc[1] + n[1] * offset + radius * (ca * u[1] + sa * v[1]),
        wc[2] + n[2] * offset + radius * (ca * u[2] + sa * v[2]),
      ]);
    }
    return pts;
  };
  return [ring(-0.15), ring(0.15)];
}

/**
 * @param {Record<string, number[]>} world
 * @param {Record<string, number[]>} design
 */
function measure(world, design) {
  return CORNERS.map((c) => {
    const wc = world[`wc-${c}`];
    const wco = world[`wco-${c}`];
    const dwc = design[`wc-${c}`];
    const dwco = design[`wco-${c}`];
    const ax = [wco[0] - wc[0], wco[1] - wc[1], wco[2] - wc[2]];
    const alen = Math.hypot(...ax) || 1;
    const u = ax.map((v) => v / alen);
    const bx = [dwco[0] - dwc[0], dwco[1] - dwc[1], dwco[2] - dwc[2]];
    const blen = Math.hypot(...bx) || 1;
    const b = bx.map((v) => v / blen);
    const camber = (Math.asin(Math.max(-1, Math.min(1, -u[2]))) * 180) / Math.PI;
    const toe = (Math.atan2(b[0] * u[1] - b[1] * u[0], b[0] * u[0] + b[1] * u[1]) * 180) / Math.PI;
    return {
      corner: c,
      road: (world[`patch-${c}`][2] - design[`patch-${c}`][2]) * 1000,
      travel: (wc[2] - dwc[2]) * 1000,
      camber,
      toe,
    };
  });
}

/** @param {HTMLElement} el */
export async function mount(el) {
  await kernel.ready();
  const status = kernel.setGeometry(kernel.manifest.default_geometry);
  if (status !== 0) throw new Error(`four-corner kernel rejected geometry: ${status}`);
  kernel.design();
  kernel.setDrive([0, 0, 0, 0, 0]);
  kernel.solve(60);
  const design = kernel.world();

  const basePts = [
    ...BODY_FACES.flat(),
    ...Object.values(design),
    ...CORNERS.flatMap((c) => wheelPoly(design, c).flat()),
  ];
  const cam = makeCamera(basePts);

  const { svg, readout } = panel(el, {
    label: "Live four-corner suspension solved in WebAssembly from heave, roll, pitch and rack inputs",
    description:
      "Three-dimensional single-seater with double-wishbone front and five-link rear corners, " +
      "driven by four moving road heights and one steering rack.",
    prompt: "Move heave, roll, pitch or rack travel and watch all four corners solve live.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const heave = slider(el, { id: "heave", label: "Heave", unit: "mm", min: -30, max: 30, step: 1, value: 0, show: true });
  const roll = slider(el, { id: "roll", label: "Roll (L over R)", unit: "mm", min: -30, max: 30, step: 1, value: 0, show: true });
  const pitch = slider(el, { id: "pitch", label: "Pitch (F over R)", unit: "mm", min: -20, max: 20, step: 1, value: 0, show: true });
  const steer = slider(el, { id: "steer", label: "Rack travel", unit: "mm", min: -20, max: 20, step: 1, value: 0, show: true });

  const tbl = table(el, {
    caption: "Four-corner readouts (mm, °)",
    columns: ["Corner", "Road", "Travel", "Camber", "Toe"],
    rows: [],
  });

  function draw() {
    const h = Number(heave.value) / 1000;
    const r = Number(roll.value) / 1000;
    const p = Number(pitch.value) / 1000;
    const s = Number(steer.value) / 1000;
    const drives = [
      h + p / 2 - r / 2,
      h + p / 2 + r / 2,
      h - p / 2 - r / 2,
      h - p / 2 + r / 2,
      s,
    ];
    kernel.design();
    kernel.setDrive(drives);
    const residual = kernel.solve(60);
    const world = kernel.world();

    /** @type {{ depth: number, markup: string }[]} */
    const drawables = [];

    for (const face of BODY_FACES) {
      const proj = face.map((pt) => cam.project(pt));
      const depth = proj.reduce((a, q) => a + q[2], 0) / proj.length;
      drawables.push({
        depth,
        markup: polygon(
          proj.map((q) => [q[0], q[1]]),
          { class: "fig-grid", attrs: 'fill-opacity="0.10" stroke-opacity="0.45" stroke-width="1"' },
        ),
      });
    }

    for (const c of CORNERS) {
      for (const ring of wheelPoly(world, c)) {
        const proj = ring.map((pt) => cam.project(pt));
        const depth = proj.reduce((a, q) => a + q[2], 0) / proj.length;
        drawables.push({
          depth,
          markup: polygon(
            proj.map((q) => [q[0], q[1]]),
            { class: "fig-ink", attrs: 'fill-opacity="0.14" stroke-opacity="0.55" stroke-width="1.2"' },
          ),
        });
      }
      const links = FRONT.has(c)
        ? [
            [`lcaf-${c}`, `lbj-${c}`], [`lcar-${c}`, `lbj-${c}`],
            [`ucaf-${c}`, `ubj-${c}`], [`ucar-${c}`, `ubj-${c}`],
            [c === "fr" ? "rack-r" : "rack-l", `tro-${c}`],
            [`lbj-${c}`, `ubj-${c}`], [`lbj-${c}`, `wc-${c}`], [`ubj-${c}`, `wc-${c}`],
          ]
        : [
            [`lf-${c}`, `lf-bj-${c}`], [`lr-${c}`, `lr-bj-${c}`],
            [`uf-${c}`, `uf-bj-${c}`], [`ur-${c}`, `ur-bj-${c}`],
            [`tri-${c}`, `tro-${c}`],
            [`lf-bj-${c}`, `uf-bj-${c}`], [`lf-bj-${c}`, `wc-${c}`], [`uf-bj-${c}`, `wc-${c}`],
          ];
      for (const [aName, bName] of links) {
        const a = cam.project(world[aName]);
        const b = cam.project(world[bName]);
        drawables.push({
          depth: (a[2] + b[2]) / 2 - 0.05,
          markup: line({
            x1: a[0],
            y1: a[1],
            x2: b[0],
            y2: b[1],
            class: aName.startsWith("rack") || aName.startsWith("tri") ? "fig-warn" : "fig-accent",
            width: 2,
          }),
        });
      }
    }

    drawables.sort((a, b) => b.depth - a.depth);
    svg.innerHTML =
      drawables.map((d) => d.markup).join("") +
      label({
        x: 16,
        y: HEIGHT - 12,
        text: `91 unknowns · residual ${residual >= 0 ? residual.toExponential(1) : "failed"}`,
        anchor: "start",
        size: SIZE.tick,
        class: "text-ink",
      });

    const rows = measure(world, design);
    tbl.update(
      rows.map((row) => [
        row.corner,
        row.road.toFixed(1),
        row.travel.toFixed(1),
        row.camber.toFixed(2),
        row.toe.toFixed(2),
      ]),
    );
    const fl = rows[1];
    const fr = rows[0];
    readout.textContent =
      `Front-right camber ${fr.camber.toFixed(2)}°, toe ${fr.toe.toFixed(2)}°; ` +
      `front-left camber ${fl.camber.toFixed(2)}°, toe ${fl.toe.toFixed(2)}°.`;
  }

  react([heave, roll, pitch, steer], draw);
  draw();
}
