// Progressive enhancement for compiled study-notes pages (`learn.export`).
//
// With scripting off, every prediction, quiz, numeric check and ordering task stays
// usable via its native `<details>` fallback. With scripting on, this module gates
// reveals behind a committed prediction, scores quizzes with Brier calibration, checks
// numeric tolerances, and clones the build-time MathML explanations from `.nb-why`
// nodes (never injecting raw `$...$` at runtime).

import { button, panel } from "./kit.js";

/**
 * Clone a build-time-rendered explanation node for option `index`.
 * @param {Element} scope
 * @param {number} index
 * @returns {DocumentFragment}
 */
function cloneWhy(scope, index) {
  const frag = document.createDocumentFragment();
  const node = scope.querySelector(`.nb-why[data-nb-opt="${index}"]`);
  if (!node) return frag;
  for (const child of node.childNodes) {
    frag.append(child.cloneNode(true));
  }
  return frag;
}

/**
 * Read the plain-text label of option `index` inside `scope`.
 * @param {Element} scope
 * @param {number} index
 * @returns {string}
 */
function optionLabel(scope, index) {
  const input = scope.querySelector(`input[type="radio"][value="${index}"]`);
  const span = input && input.parentElement && input.parentElement.querySelector("span");
  return span ? (span.textContent || "").trim() : String(index);
}

/**
 * Build a verdict callout block using only pre-rendered MathML explanations.
 * @param {Element} scope
 * @param {number | null} picked
 * @param {number} answer
 * @param {string} revisit
 * @returns {HTMLDivElement}
 */
function buildVerdict(scope, picked, answer, revisit) {
  const box = document.createElement("div");
  const right = picked === answer;
  box.className = picked === null
    ? "nb-callout nb-callout--neutral"
    : right
      ? "nb-callout nb-callout--good"
      : "nb-callout nb-callout--warn";

  const lead = document.createElement("p");
  if (picked === null) {
    lead.innerHTML = "<em>Not answered.</em> ";
    box.append(lead, cloneWhy(scope, answer));
    return box;
  }
  const strong = document.createElement("strong");
  if (right) {
    strong.textContent = `Right: ${optionLabel(scope, picked)}.`;
    lead.append(strong);
    box.append(lead, cloneWhy(scope, picked));
  } else {
    strong.textContent = `You picked: ${optionLabel(scope, picked)}.`;
    lead.append(strong);
    box.append(lead, cloneWhy(scope, picked));
    const ans = document.createElement("p");
    const ansStrong = document.createElement("strong");
    ansStrong.textContent = `Answer: ${optionLabel(scope, answer)}.`;
    ans.append(ansStrong);
    box.append(ans, cloneWhy(scope, answer));
    if (revisit) {
      const rev = document.createElement("p");
      const em = document.createElement("em");
      em.textContent = `Revisit ${revisit}.`;
      rev.append(em);
      box.append(rev);
    }
  }
  return box;
}

/**
 * @param {HTMLElement} widget
 * @param {() => void} onDone
 * @returns {() => void}
 */
function enhancePredict(widget, onDone) {
  const payload = JSON.parse(widget.dataset.nbPayload || "{}");
  const targetId = widget.dataset.nbTarget || payload.id || "";
  const revealWrap = targetId
    ? document.querySelector(`[data-nb-reveal-for="${CSS.escape(targetId)}"]`)
    : null;
  const revealDetails = revealWrap ? revealWrap.querySelector("details.nb-reveal") : null;
  const verdict = widget.querySelector(".nb-verdict");
  const btn = widget.querySelector('[data-nb-action="predict"]');
  if (!verdict || !btn) return () => {};

  let locked = false;
  if (revealDetails instanceof HTMLDetailsElement) {
    revealDetails.addEventListener("toggle", () => {
      if (revealDetails.open && !locked) {
        revealDetails.open = false;
        verdict.textContent = "Choose a prediction above and press Lock in prediction first.";
      }
    });
  }

  btn.addEventListener("click", () => {
    const checked = widget.querySelector('input[type="radio"]:checked');
    if (!(checked instanceof HTMLInputElement)) {
      verdict.textContent = "Pick an option before locking in your prediction.";
      return;
    }
    const picked = Number(checked.value);
    locked = true;
    verdict.replaceChildren(buildVerdict(widget, picked, Number(payload.answer), String(payload.revisit || "")));
    if (revealDetails instanceof HTMLDetailsElement) {
      revealDetails.open = true;
    }
    onDone();
  });

  return () => {
    locked = false;
    for (const r of widget.querySelectorAll('input[type="radio"]')) {
      if (r instanceof HTMLInputElement) r.checked = false;
    }
    verdict.textContent = "";
    if (revealDetails instanceof HTMLDetailsElement) revealDetails.open = false;
  };
}

/**
 * @param {HTMLElement} widget
 * @param {() => void} onDone
 * @returns {() => void}
 */
function enhanceQuiz(widget, onDone) {
  const payload = JSON.parse(widget.dataset.nbPayload || "{}");
  const questions = Array.isArray(payload.questions) ? payload.questions : [];
  const levels = payload.levels || { Guess: 0.5, "Fairly sure": 0.75, Certain: 0.95 };
  const items = Array.from(widget.querySelectorAll(".nb-quiz-item"));
  const verdict = widget.querySelector(".nb-verdict");
  const btn = widget.querySelector('[data-nb-action="quiz"]');
  if (!verdict || !btn) return () => {};

  btn.addEventListener("click", () => {
    let score = 0;
    let brierSum = 0;
    let brierCount = 0;
    let confidentMisses = 0;
    /** @type {HTMLDivElement[]} */
    const nodes = [];

    items.forEach((item, idx) => {
      const meta = questions[idx];
      if (!meta) return;
      const checked = item.querySelector('.nb-options input[type="radio"]:checked');
      const picked = checked instanceof HTMLInputElement ? Number(checked.value) : null;
      const answer = Number(meta.answer);
      const hit = picked === answer;
      if (hit) score += 1;

      if (payload.confidence && picked !== null) {
        const confEl = item.querySelector('.nb-confidence input[type="radio"]:checked');
        const label = confEl instanceof HTMLInputElement ? confEl.value : "Fairly sure";
        const p = Number(levels[label] ?? 0.75);
        brierSum += (p - (hit ? 1 : 0)) ** 2;
        brierCount += 1;
        if (p >= 0.9 && !hit) confidentMisses += 1;
      }
      nodes.push(buildVerdict(item, picked, answer, String(meta.revisit || "")));
    });

    const summary = document.createElement("p");
    summary.className = "nb-score";
    const head = document.createElement("strong");
    head.textContent = `${score} / ${questions.length}`;
    summary.append(head);
    if (brierCount > 0) {
      const brier = (brierSum / brierCount).toFixed(3);
      let note = ` — Brier score ${brier} (lower is better; guessing scores 0.250).`;
      if (confidentMisses > 0) {
        note += ` ${confidentMisses} confident miss${confidentMisses > 1 ? "es" : ""}: revisit those first.`;
      }
      summary.append(document.createTextNode(note));
    }
    verdict.replaceChildren(summary, ...nodes);
    onDone();
  });

  return () => {
    for (const r of widget.querySelectorAll('input[type="radio"]')) {
      if (r instanceof HTMLInputElement) r.checked = r.defaultChecked;
    }
    verdict.textContent = "";
  };
}

/**
 * @param {HTMLElement} widget
 * @param {() => void} onDone
 * @returns {() => void}
 */
function enhanceNumeric(widget, onDone) {
  const payload = JSON.parse(widget.dataset.nbPayload || "{}");
  const answer = Number(payload.answer);
  const tolerance = Number(payload.tolerance);
  const input = widget.querySelector('input[type="number"]');
  const btn = widget.querySelector('[data-nb-action="numeric"]');
  const verdict = widget.querySelector(".nb-verdict");
  if (!(input instanceof HTMLInputElement) || !btn || !verdict) return () => {};

  btn.addEventListener("click", () => {
    const raw = input.value.trim();
    if (!raw) {
      verdict.textContent = "Work it out first, then enter your number.";
      input.focus();
      return;
    }
    const val = Number(raw);
    if (!Number.isFinite(val)) {
      verdict.textContent = "Enter a valid number.";
      return;
    }
    const close = Math.abs(val - answer) <= tolerance;
    const box = document.createElement("div");
    box.className = close ? "nb-callout nb-callout--good" : "nb-callout nb-callout--warn";
    box.textContent = close
      ? `Right: ${val} (exact ${answer.toPrecision(4)}).`
      : `Not quite: ${val}. Try again, or open the worked solution.`;
    verdict.replaceChildren(box);
    onDone();
  });

  return () => {
    input.value = "";
    verdict.textContent = "";
  };
}

/**
 * @param {HTMLElement} widget
 * @param {() => void} onDone
 * @returns {() => void}
 */
function enhanceOrdering(widget, onDone) {
  const payload = JSON.parse(widget.dataset.nbPayload || "{}");
  const steps = Array.isArray(payload.steps) ? payload.steps : [];
  const shown = Array.isArray(payload.shown) ? payload.shown : [];
  const btn = widget.querySelector('[data-nb-action="ordering"]');
  const verdict = widget.querySelector(".nb-verdict");
  const fallback = widget.querySelector("details.nb-js-fallback");
  if (!btn || !verdict) return () => {};

  btn.addEventListener("click", () => {
    let right = 0;
    const selects = Array.from(widget.querySelectorAll("select[data-nb-order-pos]"));
    selects.forEach((sel, idx) => {
      if (!(sel instanceof HTMLSelectElement)) return;
      const stepText = shown[idx];
      const expected = String(steps.indexOf(stepText) + 1);
      if (sel.value === expected) right += 1;
    });
    const box = document.createElement("div");
    box.className = right === steps.length ? "nb-callout nb-callout--good" : "nb-callout nb-callout--warn";
    box.textContent = `${right} / ${steps.length} in place.`;
    verdict.replaceChildren(box);
    if (fallback instanceof HTMLDetailsElement) {
      fallback.hidden = false;
      fallback.open = true;
    }
    onDone();
  });

  return () => {
    for (const sel of widget.querySelectorAll("select[data-nb-order-pos]")) {
      if (sel instanceof HTMLSelectElement) sel.selectedIndex = 0;
    }
    verdict.textContent = "";
    if (fallback instanceof HTMLDetailsElement) {
      fallback.open = false;
    }
  };
}

/**
 * @param {HTMLElement} widget
 * @returns {() => void}
 */
function enhanceConnection(widget) {
  const area = widget.querySelector("textarea");
  if (!(area instanceof HTMLTextAreaElement)) return () => {};
  const key = `textbooks:nb-connection:${location.pathname}`;
  try {
    const saved = localStorage.getItem(key);
    if (saved) area.value = saved;
    area.addEventListener("input", () => {
      localStorage.setItem(key, area.value);
    });
  } catch {
    // Private browsing or disabled storage: leave the textarea ephemeral.
  }
  return () => {
    area.value = "";
    try {
      localStorage.removeItem(key);
    } catch {
      // Ignore storage errors.
    }
  };
}

/** @param {HTMLElement} el */
export function mount(el) {
  document.documentElement.classList.add("nb-js");
  const { readout } = panel(el, {
    drawing: false,
    prompt: "Study notes controls. Predictions unlock their reveals; notes stay in this browser.",
  });

  /** @type {Set<HTMLElement>} */
  const completed = new Set();
  /** @type {Array<() => void>} */
  const resetters = [];
  let totalChecks = 0;

  function updateReadout() {
    if (totalChecks === 0) {
      readout.textContent = "Interactive study notes ready.";
      return;
    }
    readout.textContent = `${completed.size} of ${totalChecks} checks tried on this page.`;
  }

  /** @param {HTMLElement} widget */
  function markDone(widget) {
    completed.add(widget);
    updateReadout();
  }

  for (const w of document.querySelectorAll('[data-nb-widget="predict"]')) {
    if (w instanceof HTMLElement) {
      totalChecks += 1;
      resetters.push(enhancePredict(w, () => markDone(w)));
    }
  }
  for (const w of document.querySelectorAll('[data-nb-widget="quiz"]')) {
    if (w instanceof HTMLElement) {
      totalChecks += 1;
      resetters.push(enhanceQuiz(w, () => markDone(w)));
    }
  }
  for (const w of document.querySelectorAll('[data-nb-widget="numeric"]')) {
    if (w instanceof HTMLElement) {
      totalChecks += 1;
      resetters.push(enhanceNumeric(w, () => markDone(w)));
    }
  }
  for (const w of document.querySelectorAll('[data-nb-widget="ordering"]')) {
    if (w instanceof HTMLElement) {
      totalChecks += 1;
      resetters.push(enhanceOrdering(w, () => markDone(w)));
    }
  }
  for (const w of document.querySelectorAll('[data-nb-widget="connection"]')) {
    if (w instanceof HTMLElement) {
      resetters.push(enhanceConnection(w));
    }
  }

  const resetBtn = button(el, {
    id: "study-notes-reset",
    label: "Reset checks",
    name: "Reset all answers, predictions and notes on this page",
    onClick: () => {
      completed.clear();
      for (const fn of resetters) fn();
      updateReadout();
    },
  });
  resetBtn.setAttribute("type", "button");
  updateReadout();
}
