// Live Richardson extrapolation for central differences on f(x) = e^x at x = 1:
// estimates observed order p̂ from three runs (h, h/2, h/4) with no exact answer,
// then combines D(h/2) and D(h/4) to cancel the leading O(h^2) error term.
import { SIZE, axes, circle, label, line, panel, react, slider, table } from "./kit.js";

const WIDTH = 560;
const HEIGHT = 260;
const EXACT = Math.E;

/** @param {number} h */
function central(h) {
  return (Math.exp(1 + h) - Math.exp(1 - h)) / (2 * h);
}

/** @param {HTMLElement} el */
export function mount(el) {
  const { svg, readout, claim } = panel(el, {
    label: "Errors of three nested steps and their Richardson extrapolation",
    description:
      "Log10 error of D(h), D(h/2), D(h/4) and the Richardson combination R = (4 D(h/4) - D(h/2)) / 3 " +
      "against the exact derivative e.",
    prompt: "Move the coarsest step h: Richardson cancels the h^2 term until round-off takes over.",
    width: WIDTH,
    height: HEIGHT,
    max: 560,
  });
  if (!svg) return;

  const hSlider = slider(el, {
    id: "h-rich",
    label: "Coarsest step log10 h",
    min: -4,
    max: -0.5,
    step: 0.1,
    value: -0.7,
    show: true,
  });

  const tbl = table(el, {
    caption: "Three runs and Richardson extrapolation (exact e = 2.7182818285…)",
    columns: ["Estimate", "Value", "|error|"],
    rows: [],
  });

  function draw() {
    const logH = Number(hSlider.value);
    const h = 10 ** logH;
    const d1 = central(h);
    const d2 = central(h / 2);
    const d4 = central(h / 4);
    const pHat = Math.log2(Math.abs(d2 - d1) / Math.max(Math.abs(d4 - d2), 1e-16));
    const rich = (4 * d4 - d2) / 3;

    const entries = [
      { name: "D(h)", val: d1, err: Math.max(Math.abs(d1 - EXACT), 1e-16) },
      { name: "D(h/2)", val: d2, err: Math.max(Math.abs(d2 - EXACT), 1e-16) },
      { name: "D(h/4)", val: d4, err: Math.max(Math.abs(d4 - EXACT), 1e-16) },
      { name: "Richardson", val: rich, err: Math.max(Math.abs(rich - EXACT), 1e-16) },
    ];

    const { draw: grid, x, y, box } = axes({
      width: WIDTH,
      height: HEIGHT,
      pad: { left: 74, bottom: 48, top: 28, right: 24 },
      x: { domain: [0.5, 4.5], ticks: 0 },
      y: { domain: [-16, -1], ticks: 5 },
    });

    const stems = entries
      .map((item, idx) => {
        const px = x(idx + 1);
        const py = y(Math.log10(item.err));
        const cls = idx === 3 ? "fig-good" : "fig-accent";
        return (
          line({ x1: px, y1: y(-16), x2: px, y2: py, class: cls, width: 4 }) +
          circle({ cx: px, cy: py, r: 5.5, class: cls }) +
          label({
            x: px,
            y: box.y0 + 20,
            text: item.name,
            size: SIZE.tick,
            class: "text-ink",
          })
        );
      })
      .join("");

    svg.innerHTML =
      grid +
      stems +
      label({
        x: box.x0 + 12,
        y: 16,
        text: `h = ${h.toExponential(2)} · observed order p̂ = ${pHat.toFixed(2)}`,
        anchor: "start",
        size: SIZE.tick,
        class: "text-accent",
      }) +
      label({
        x: 18,
        y: (box.y0 + box.y1) / 2,
        text: "log10 |error|",
        size: SIZE.label,
        class: "text-ink",
        rotate: -90,
      });

    tbl.update(entries.map((e) => [e.name, e.val.toFixed(10), e.err.toExponential(2)]));
    const gain = entries[2].err / entries[3].err;
    readout.textContent =
      `At h = ${h.toExponential(2)}, three runs estimate order ${pHat.toFixed(2)} without knowing e; ` +
      `Richardson cuts |error| to ${entries[3].err.toExponential(2)} (${gain.toFixed(0)}× smaller than D(h/4)).`;
    claim([]);
  }

  react([hSlider], draw);
  draw();
}
