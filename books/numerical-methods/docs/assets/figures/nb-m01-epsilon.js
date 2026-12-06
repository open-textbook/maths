// Live IEEE 754 floating-point spacing (`gap(10^k)`), relative step `gap(x)/x`,
// and condition number of `e^x` across forty orders of magnitude.
import { SIZE, axes, circle, curve, label, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 270;
const F64 = new Float64Array(1);
const U64 = new BigUint64Array(F64.buffer);

/** Exact IEEE 754 distance from positive double `x` to the next larger double. */
function gapOf(x) {
  F64[0] = x;
  U64[0] += 1n;
  return F64[0] - x;
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout, claim } = panel(el, {
    label: "Spacing between adjacent IEEE 754 doubles across forty orders of magnitude",
    description:
      "Log-log plot of the absolute spacing gap(x) against x = 10^k from k = -20 to 20. " +
      "The spacing scales linearly with magnitude, keeping the relative spacing near 2e-16.",
    prompt: "Sweep k from -20 to 20: notice gap(x) grows by 40 decades while gap(x)/x stays flat.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const kSlider = slider(el, {
    id: "exp-k",
    label: "Exponent k (x = 10^k)",
    min: -20,
    max: 20,
    step: 1,
    value: 0,
    show: true,
  });

  const tbl = table(el, {
    caption: "Floating-point spacing at x = 10^k",
    columns: ["Quantity", "Value"],
    rows: [],
  });

  const { draw: grid, x, y, box } = axes({
    width: WIDTH,
    height: HEIGHT,
    pad: { left: 74, bottom: 48, top: 24, right: 24 },
    x: { domain: [-20, 20], ticks: 4 },
    y: { domain: [-36, 6], ticks: 4 },
  });

  const pts = [];
  for (let k = -20; k <= 20; k += 2) {
    const xv = 10 ** k;
    pts.push([k, Math.log10(gapOf(xv))]);
  }

  function draw() {
    const k = Number(kSlider.value);
    const xv = 10 ** k;
    const g = gapOf(xv);
    const rel = g / xv;
    const lg = Math.log10(g);

    svg.innerHTML =
      grid +
      curve(pts, { x, y, class: "fig-line" }) +
      circle({ cx: x(k), cy: y(lg), r: 6, class: "fig-accent" }) +
      label({
        x: (box.x0 + box.x1) / 2,
        y: box.y0 + 38,
        text: "exponent k  (x = 10^k)",
        size: SIZE.label,
        class: "text-ink",
      }) +
      label({
        x: 18,
        y: (box.y0 + box.y1) / 2,
        text: "log10 gap(x)",
        size: SIZE.label,
        class: "text-ink",
        rotate: -90,
      }) +
      label({
        x: box.x0 + 12,
        y: box.y1 + 18,
        text: `gap(10^${k}) = ${g.toExponential(2)} · gap/x = ${rel.toExponential(2)}`,
        anchor: "start",
        size: SIZE.tick,
        class: "text-accent",
      });

    tbl.update([
      ["x = 10^k", xv.toExponential(0)],
      ["gap(x) — absolute spacing", g.toExponential(3)],
      ["gap(x) / x — relative spacing", rel.toExponential(3)],
      ["unit round-off u = ε / 2", (Number.EPSILON / 2).toExponential(3)],
    ]);
    readout.textContent =
      `At x = 10^${k}, the next double sits ${g.toExponential(2)} away, ` +
      `a relative spacing of ${rel.toExponential(2)} (always between ε/2 and ε).`;
    claim([]);
  }

  react([kSlider], draw);
  draw();
}
