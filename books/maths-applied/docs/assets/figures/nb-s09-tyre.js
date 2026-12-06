// Live comparison of the two four-corner tyre models in WebAssembly:
// Model A (`four-corner-multilink`) drives the road to a measured wheel height;
// Model B (`four-corner-tyre-spring`) applies a vertical load at each contact patch
// across a compliant tyre spring so wheel height is an output.
import { SIZE, axes, circle, curve, label, panel, react, segmented, slider, table } from "./kit.js";
import * as kinKernel from "../data/otkd/models/four-corner-multilink/kernel/kernel.js";
import * as tyreKernel from "../data/otkd/models/four-corner-tyre-spring/kernel/kernel.js";

const WIDTH = 560;
const HEIGHT = 260;

/**
 * @param {Record<string, number[]>} world
 * @param {Record<string, number[]>} design
 */
function frontMetrics(world, design) {
  const wc = world["wc-fr"];
  const wco = world["wco-fr"];
  const dwc = design["wc-fr"];
  const dwco = design["wco-fr"];
  const ax = [wco[0] - wc[0], wco[1] - wc[1], wco[2] - wc[2]];
  const alen = Math.hypot(...ax) || 1;
  const u = ax.map((v) => v / alen);
  const bx = [dwco[0] - dwc[0], dwco[1] - dwc[1], dwco[2] - dwc[2]];
  const blen = Math.hypot(...bx) || 1;
  const b = bx.map((v) => v / blen);
  return {
    dropMm: (wc[2] - 0.36) * 1000,
    camber: (Math.asin(Math.max(-1, Math.min(1, -u[2]))) * 180) / Math.PI,
    toe: (Math.atan2(b[0] * u[1] - b[1] * u[0], b[0] * u[0] + b[1] * u[1]) * 180) / Math.PI,
  };
}

/** @param {number} stiffness */
function tyreNumbers(stiffness) {
  const values = [...tyreKernel.manifest.default_geometry.numbers];
  tyreKernel.manifest.numbers.forEach((entry, index) => {
    if (entry.kind === "compliance") {
      values[index] = 1e-3 / stiffness;
    }
  });
  return values;
}

/** @param {HTMLElement} el */
export async function mount(el) {
  await Promise.all([kinKernel.ready(), tyreKernel.ready()]);
  kinKernel.setGeometry(kinKernel.manifest.default_geometry);
  kinKernel.design();
  kinKernel.setDrive([0, 0, 0, 0, 0]);
  kinKernel.solve(60);
  const design = kinKernel.world();

  const { svg, readout } = panel(el, {
    label: "Measured wheel height against compliant tyre spring across load and stiffness",
    description:
      "Vertical compression curve of the compliant tyre spring with the active operating point " +
      "marked, beside a table comparing the two four-corner WebAssembly models at the same pose.",
    prompt: "Switch input mode or adjust load and stiffness; both models solve live in WebAssembly.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const mode = segmented(el, {
    id: "tyre-mode",
    label: "Input model",
    choices: [
      { value: "measured", label: "Measured height" },
      { value: "spring", label: "Tyre spring" },
    ],
    value: "measured",
  });
  const height = slider(el, { id: "height", label: "Measured drop", unit: "mm", min: -30, max: -1, step: 1, value: -15, show: true });
  const stiffness = slider(el, { id: "stiffness", label: "Tyre stiffness", unit: "N/mm", min: 100, max: 400, step: 10, value: 200, show: true });
  const load = slider(el, { id: "load", label: "Corner load", unit: "N", min: 1000, max: 6000, step: 100, value: 3000, show: true });

  const tbl = table(el, {
    caption: "Front-right corner from both WebAssembly kernels",
    columns: ["Model", "Δz (mm)", "Camber (°)", "Toe (°)"],
    rows: [],
  });

  function draw() {
    const F = Number(load.value);
    let drop = Number(height.value) / 1000;
    let k = Number(stiffness.value);

    if (mode.value === "spring") {
      tyreKernel.setGeometry({
        ...tyreKernel.manifest.default_geometry,
        numbers: tyreNumbers(k),
      });
      tyreKernel.setLoads([0, 0, -F, 0, 0, -F, 0, 0, -F, 0, 0, -F]);
      tyreKernel.design();
      tyreKernel.setDrive([0]);
      tyreKernel.solve(80);
      const eqWorld = tyreKernel.world();
      drop = eqWorld["wc-fr"][2] - 0.36;
      kinKernel.design();
      kinKernel.setDrive([drop, drop, drop, drop, 0]);
      kinKernel.solve(60);
    } else {
      kinKernel.design();
      kinKernel.setDrive([drop, drop, drop, drop, 0]);
      kinKernel.solve(60);
      k = Math.max(20, F / (-drop * 1000));
      tyreKernel.setGeometry({
        ...tyreKernel.manifest.default_geometry,
        numbers: tyreNumbers(k),
      });
      tyreKernel.setLoads([0, 0, -F, 0, 0, -F, 0, 0, -F, 0, 0, -F]);
      tyreKernel.design();
      tyreKernel.setDrive([0]);
      tyreKernel.solve(80);
    }

    const mA = frontMetrics(kinKernel.world(), design);
    const mB = frontMetrics(tyreKernel.world(), design);
    const gap = Math.max(Math.abs(mA.camber - mB.camber), Math.abs(mA.toe - mB.toe));

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 72, bottom: 48, top: 24, right: 24 },
      x: { domain: [0, 6500], ticks: 4 },
      y: { domain: [0, 35], ticks: 4 },
    });

    const linePts = [0, 1500, 3000, 4500, 6000].map((f) => [f, Math.min(35, f / k)]);
    const compMm = Math.abs(mB.dropMm);
    svg.innerHTML =
      grid +
      curve(linePts, { x, y, class: "fig-line" }) +
      circle({ cx: x(F), cy: y(Math.min(35, compMm)), r: 6, class: "fig-accent" }) +
      label({
        x: (box.x0 + box.x1) / 2,
        y: box.y0 + 38,
        text: "vertical corner load F (N)",
        size: SIZE.label,
        class: "text-ink",
      }) +
      label({
        x: 18,
        y: (box.y0 + box.y1) / 2,
        text: "compression (mm)",
        size: SIZE.label,
        class: "text-ink",
        rotate: -90,
      }) +
      label({
        x: box.x0 + 12,
        y: box.y1 + 18,
        text: `k = ${k.toFixed(0)} N/mm · gap ${gap.toExponential(1)}°`,
        anchor: "start",
        size: SIZE.tick,
        class: "text-accent",
      });

    tbl.update([
      ["Measured height", mA.dropMm.toFixed(2), mA.camber.toFixed(3), mA.toe.toFixed(3)],
      ["Tyre spring", mB.dropMm.toFixed(2), mB.camber.toFixed(3), mB.toe.toFixed(3)],
    ]);
    readout.textContent =
      `At ${compMm.toFixed(2)} mm compression (${F.toFixed(0)} N, ${k.toFixed(0)} N/mm), ` +
      `the two WebAssembly poses differ by at most ${gap.toExponential(1)}°.`;
  }

  react([mode, height, stiffness, load], draw);
  draw();
}
