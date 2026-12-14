/** @param {string} id */
function el(id) {
  return /** @type {HTMLElement} */ (document.getElementById(id));
}
/** @param {string} id */
function button(id) {
  return /** @type {HTMLButtonElement} */ (el(id));
}
/** @param {string} id */
function input(id) {
  return /** @type {HTMLInputElement} */ (el(id));
}
/** @param {string} id @param {boolean} pressed */
function mark(id, pressed) {
  el(id).setAttribute("aria-pressed", String(pressed));
}
/** @type {Score} */
const song = JSON.parse(el("data").textContent ?? "");
const choose = /** @type {HTMLSelectElement} */ (el("choose"));
const original = song.patterns.map((p) => ({ ...p, attack: 0, level: 0 }));
const accepted = original.slice();
const drafts = accepted.slice();
const reply = song.proposal;
const offer = reply && { ...original[4], plucks: reply.slots, level: reply.level, attack: reply.attack };
if (offer && reply) {
  drafts[4] = offer;
  el("offer").hidden = false;
  el("suggestion").textContent =
    reply.origin + " · Bar " + reply.source + " → 9–10 · Plucks " + literal(reply.slots);
  el("returnToReply").onclick = () => select(8);
  el("recall").onclick = () => {
    if (button("recall").disabled) return;
    drafts[4] = { ...accepted[4], plucks: offer.plucks, level: offer.level, attack: offer.attack };
    select(8);
  };
}
const historyByPair = original.map(() => /** @type {Patch[]} */ ([]));
const partial = original.map(() => ({ guitar: "", plucks: "" }));
const lanes = /** @type {const} */ (["guitar", "plucks"]);
const colors = ["#ff714b", "#57e3c8", "#b59aff", "#ffca48"];
let pair = 4,
  loop = true,
  solo = false,
  dry = false;
// A gesture belongs to the selection where it began, even when a song loops back.
let selection = 0;
/** @param {number} index */
function selectPair(index) {
  if (pair !== index) selection++;
  pair = index;
}
let currentSlot = 0;
const barCount = song.bars.length;
const playhead = document.createElement("div");
playhead.id = "playhead";

/** @param {Patch} a @param {Patch} b */
function equal(a, b) {
  return (
    a.level === b.level &&
    a.attack === b.attack &&
    a.branch === b.branch &&
    lanes.every((l) => a[l].join() === b[l].join())
  );
}
/** @param {number} bar */
function snapshot(bar) {
  return { bar, patch: drafts[Math.floor(bar / 2)], solo, dry };
}
/** @param {number} bar @param {number} direction */
function adjacent(bar, direction) {
  return loop ? pair * 2 + ((bar + 1) % 2) : (bar + barCount + direction) % barCount;
}
const deck = transport(song, snapshot, adjacent, (running, message) => {
  el("play").textContent = running ? "Ⅱ Pause" : message ? "▶ Resume" : "▶ Play";
  if (message || running) el("message").textContent = message || "Drag a ring or tap a step.";
  deck.draw(paint);
}, 8);

/** @param {number} index */
function section(index) {
  return song.form.findLastIndex(([first]) => first <= index * 2 + 1);
}
/** @param {number} target */
function select(target) {
  selectPair(Math.floor(target / 2));
  deck.seek(target);
  update();
}
song.form.forEach(([start, name], i) => {
  choose.add(new Option(name, String(start - 1)));
  const tape = document.createElement("button");
  tape.textContent = name;
  tape.dataset.bar = String(start).padStart(2, "0");
  tape.style.setProperty("--swatch", colors[i % 4]);
  tape.onclick = () => select(start - 1);
  el("sections").append(tape);
});
choose.onchange = () => select(Number(choose.value));
el("back").onclick = () => select((pair * 2 + barCount - 2) % barCount);
el("forward").onclick = () => select((pair * 2 + 2) % barCount);
el("seek").oninput = () => select(input("seek").valueAsNumber - 1);
el("mode").onclick = () => {
  loop = !loop;
  select(pair * 2);
};
el("full").onclick = el("begin").onclick = () => {
  loop = false;
  select(0);
  void deck.start();
};
el("play").onclick = () => {
  if (deck.playing()) deck.stop();
  else void deck.start();
};

/** @param {number[]} slots */
function literal(slots) {
  return "(" + slots.join(", ") + (slots.length === 1 ? "," : "") + ")";
}
/** @param {string} text */
function parseSlots(text) {
  if (!/^\(\s*(?:[0-7]\s*(?:,\s*[0-7]\s*)*,?)?\)$/.test(text)) return;
  const values = Array.from(text.matchAll(/[0-7]/g), (m) => Number(m[0]));
  if (values.length === 1 && !/,\s*\)$/.test(text)) return;
  if (values.some((n, i) => i > 0 && values[i - 1] >= n)) return;
  return values;
}
/** @param {Partial<Patch>} patch */
function edit(patch) {
  drafts[pair] = { ...drafts[pair], ...patch };
  update();
}
/** @param {Lane} lane @param {number[]} slots */
function setSlots(lane, slots) {
  partial[pair][lane] = "";
  edit({ [lane]: slots });
}
/** @param {Lane} lane @param {number} n */
function shift(lane, n) {
  setSlots(
    lane,
    drafts[pair][lane].map((i) => (i + n + 8) % 8).sort((a, b) => a - b),
  );
}
for (const lane of lanes) {
  const field = input(lane);
  field.oninput = () => {
    const values = parseSlots(field.value.trim());
    if (values) setSlots(lane, values);
    else {
      partial[pair][lane] = field.value || " ";
      update();
    }
  };
  field.onblur = () => {
    if (!partial[pair][lane]) field.value = literal(drafts[pair][lane]);
  };
  field.onkeydown = (e) => {
    if (e.key === "Enter") field.blur();
    if (e.key === "Escape") {
      partial[pair][lane] = "";
      field.value = literal(drafts[pair][lane]);
      update();
    }
  };
  el(lane[0] + "Left").onclick = () => shift(lane, -1);
  el(lane[0] + "Right").onclick = () => shift(lane, 1);
}
el("align").onclick = () => shift("plucks", -1);
el("both").onclick = () => edit({ branch: "if" });
el("first").onclick = () => edit({ branch: "elif" });
el("solo").onclick = () => {
  solo = !solo;
  update();
};
el("dry").onclick = () => {
  dry = !dry;
  update();
};
el("keep").onclick = () => {
  historyByPair[pair].push(accepted[pair]);
  accepted[pair] = drafts[pair];
  update("Kept for this session.");
};
el("undo").onclick = () => {
  if (!dirty()) accepted[pair] = historyByPair[pair].pop() ?? accepted[pair];
  drafts[pair] = accepted[pair];
  partial[pair] = { guitar: "", plucks: "" };
  update("Playing the previous settings.");
};
el("restore").onclick = () => {
  partial[pair] = { guitar: "", plucks: "" };
  drafts[pair] = original[pair];
  update("Original rhythm and sound.");
};
function incomplete() {
  return Boolean(partial[pair].guitar || partial[pair].plucks);
}
function dirty() {
  return incomplete() || !equal(accepted[pair], drafts[pair]);
}

const disc = el("disc");
for (let i = 0; i < 16; i++) {
  const blade = document.createElementNS("http://www.w3.org/2000/svg", "path");
  blade.setAttribute("d", "M50 50 L44 1 L65 28 Z");
  blade.setAttribute("fill", [colors[0], colors[1], colors[3], "#fff5da"][i % 4]);
  blade.setAttribute("transform", "rotate(" + i * 22.5 + " 50 50)");
  el("sun").append(blade);
}
const hub = document.createElementNS("http://www.w3.org/2000/svg", "circle");
hub.setAttribute("cx", "50");
hub.setAttribute("cy", "50");
hub.setAttribute("r", "10");
hub.setAttribute("fill", "#fff5da");
hub.setAttribute("stroke", "#11182f");
hub.setAttribute("stroke-width", "6");
el("sun").append(hub);

/** @param {PointerEvent} e */
function angle(e) {
  const rect = disc.getBoundingClientRect();
  return Math.atan2(e.clientY - rect.top - rect.height / 2, e.clientX - rect.left - rect.width / 2);
}
const rack = document.querySelector(".rack");
for (const option of document.querySelectorAll(".switch button")) {
  option.addEventListener("click", () => {
    rack?.setAttribute("data-view", option.getAttribute("data-panel") ?? "record");
    for (const b of document.querySelectorAll(".switch button")) {
      b.setAttribute("aria-pressed", String(b === option));
    }
  });
}

const pads = lanes.flatMap((lane, k) =>
  Array.from({ length: 8 }, (_, slot) => {
    const pad = document.createElement("button");
    pad.dataset.slot = String(slot);
    pad.className = k ? "inner" : "outer";
    pad.style.top = 50 - (k ? 24 : 40) * Math.cos((slot * Math.PI) / 4) + "%";
    pad.style.left = 50 + (k ? 24 : 40) * Math.sin((slot * Math.PI) / 4) + "%";
    let owner = 0;
    let start = 0;
    let dragged = false;
    pad.onpointerdown = (e) => {
      if (!e.isPrimary || e.button !== 0) return;
      owner = selection;
      start = angle(e);
      dragged = false;
      pad.setPointerCapture(e.pointerId);
    };
    pad.onpointermove = (e) => {
      if (owner !== selection || !pad.hasPointerCapture(e.pointerId)) return;
      const n = Math.round(((angle(e) - start) * 4) / Math.PI);
      if (n % 8 === 0) return;
      start += (n * Math.PI) / 4;
      dragged = true;
      shift(lane, n);
    };
    pad.onclick = (e) => {
      if (e.detail && (dragged || owner !== selection)) return;
      const values = drafts[pair][lane];
      setSlots(
        lane,
        values.includes(slot) ? values.filter((v) => v !== slot) : [...values, slot].sort((a, b) => a - b),
      );
    };
    disc.append(pad);
    return { pad, lane, slot };
  }),
);

for (const control of /** @type {const} */ (["level", "attack"])) {
  const field = input(control);
  const knob = /** @type {HTMLElement} */ (field.previousElementSibling);
  let owner = selection;
  /** @type {{id:number, owner:number} | undefined} */
  let drag;
  field.onpointerdown = (e) => {
    if (e.isPrimary) drag = { id: e.pointerId, owner: selection };
  };
  for (const end of /** @type {const} */ (["pointerup", "pointercancel"])) {
    window.addEventListener(end, (e) => {
      if (drag?.id === e.pointerId) drag = undefined;
    });
  }
  field.oninput = () => {
    if (!drag || drag.owner === selection) edit({ [control]: field.valueAsNumber });
    else field.valueAsNumber = drafts[pair][control];
  };
  let origin = 0;
  knob.onpointerdown = (e) => {
    if (!e.isPrimary || e.button !== 0) return;
    owner = selection;
    e.preventDefault();
    knob.setPointerCapture(e.pointerId);
    origin = e.clientY + (field.valueAsNumber * 110) / (+field.max - +field.min);
  };
  knob.onpointermove = (e) => {
    if (owner !== selection || !knob.hasPointerCapture(e.pointerId)) return;
    field.valueAsNumber = ((origin - e.clientY) * (+field.max - +field.min)) / 110;
    edit({ [control]: field.valueAsNumber });
  };
}

/** @param {number} index */
function column(index) {
  const item = document.createElement("span");
  item.className = "column";
  const label = document.createElement("b");
  label.textContent = String(index + 1);
  item.append(label);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 80 90");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  const p = drafts[Math.floor(index / 2)];
  for (let slot = 0; slot < 8; slot++) {
    const active = voices(song, p, slot);
    for (const voice of active) {
      const note = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      const pluck = voice === "pluck";
      note.setAttribute("x", String(slot * 10 + 1));
      note.setAttribute("y", String((pluck ? 39 : 9) + [1, -4, 5, -3][slot % 4]));
      note.setAttribute("width", "8");
      note.setAttribute("height", "9");
      note.setAttribute("rx", pluck ? "4" : "1.5");
      note.setAttribute("fill", colors[+pluck]);
      svg.append(note);
    }
  }
  for (const [time, , left] of song.bars[index].drums) {
    const hit = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    const height = 5 + left * 51;
    hit.setAttribute("x", String((time * 80) / barFrames(song, index)));
    hit.setAttribute("y", String(85 - height));
    hit.setAttribute("width", "3");
    hit.setAttribute("height", String(height));
    hit.setAttribute("fill", colors[3]);
    svg.append(hit);
  }
  item.append(svg);
  return item;
}
function timeline() {
  const origin = pair - (pair % 4);
  const lanes = el("lanes");
  for (let i = 0; i < 4; i++) {
    const target = origin + i;
    const tile = /** @type {HTMLButtonElement} */ (lanes.children[i] ?? document.createElement("button"));
    if (!tile.parentElement) lanes.append(tile);
    tile.replaceChildren(column(2 * target), column(2 * target + 1));
    tile.classList.toggle("selected", pair === target);
    tile.setAttribute("aria-label", "Bars " + (2 * target + 1) + " to " + (2 * target + 2));
    tile.setAttribute("aria-current", String(pair === target));
    tile.onclick = () => select(2 * target);
  }
  lanes.append(playhead);
}
function update(message = "") {
  deck.revise();
  const patch = drafts[pair];
  if (offer) {
    const compatible =
      accepted[4].branch === offer.branch && accepted[4].guitar.join() === offer.guitar.join();
    el("context").textContent = compatible
      ? ""
      : "This reply uses the original guitar and two if statements at bars 9–10.";
    button("recall").disabled =
      !compatible ||
      !equal(drafts[4], accepted[4]) ||
      Boolean(partial[4].guitar || partial[4].plucks) ||
      equal(accepted[4], offer);
  }
  const index = section(pair);
  const range = pair * 2 + 1 + "–" + (pair * 2 + 2);
  el("range").textContent = "Bars " + range;
  el("chapter").textContent = song.form[index][1];
  choose.selectedIndex = index;
  Array.from(el("sections").children).forEach((b, i) => {
    b.classList.toggle("selected", i === index);
    b.setAttribute("aria-current", String(i === index));
  });
  el("mode").textContent = loop ? "↻ Loop " + range : "→ Song";
  el("mode").setAttribute(
    "aria-label",
    loop ? "Loop " + range + ". Switch to song" : "Song. Loop selected bars",
  );
  mark("mode", loop);
  mark("solo", solo);
  mark("dry", dry);
  mark("both", patch.branch === "if");
  mark("first", patch.branch === "elif");
  el("version").textContent = dirty() ? "Preview" : equal(patch, original[pair]) ? "Original" : "Kept";
  button("keep").disabled = !dirty() || incomplete();
  button("undo").disabled = !dirty() && !historyByPair[pair].length;
  button("restore").disabled = equal(patch, original[pair]) && !incomplete();
  button("align").disabled = !patch.plucks.length;
  for (const lane of lanes) {
    const field = input(lane);
    if (document.activeElement !== field) field.value = partial[pair][lane] || literal(patch[lane]);
    field.setAttribute("aria-invalid", String(Boolean(partial[pair][lane])));
  }
  el("error").textContent = incomplete()
    ? "Use distinct slots in order, like (0, 3, 6). Escape returns to the last rhythm."
    : "";
  for (const { pad, lane, slot } of pads) {
    const on = patch[lane].includes(slot);
    const skipped = on && lane === "plucks" && !voices(song, patch, slot).includes("pluck");
    pad.setAttribute("aria-pressed", String(on));
    pad.setAttribute("aria-label", lane + " slot " + slot + (skipped ? ", skipped by elif" : ""));
    pad.classList.toggle("skip", skipped);
    pad.classList.toggle("ghost", !on && accepted[pair][lane].includes(slot));
  }
  const lines = song.rules[patch.branch].body.split("\n").map((line) => {
    const span = document.createElement("span");
    span.textContent = line;
    return span;
  });
  el("source").replaceChildren(...lines);
  const shared = patch.plucks.filter((n) => patch.guitar.includes(n));
  el("reason").textContent = shared.length
    ? (patch.branch === "if" ? "Both parts play on " : "Only the guitar plays on ") +
      shared.join(", ") +
      "."
    : "Try moving a pluck onto a guitar hit. Then switch to elif.";
  for (const id of /** @type {const} */ (["level", "attack"])) {
    const field = input(id);
    field.value = String(patch[id]);
    const turn = ((patch[id] - Number(field.min)) / (Number(field.max) - Number(field.min))) * 270 - 135;
    const indicator = /** @type {HTMLElement} */ (field.previousElementSibling?.firstElementChild);
    indicator.style.transform = "rotate(" + turn + "deg)";
  }
  el("ms").textContent = patch.attack + " ms";
  el("db").textContent = patch.level + " dB";
  el("message").textContent =
    message || (dirty() ? "Keep this take or undo the edit." : "Drag a ring or tap a step.");
  timeline();
  paint();
}
function paint() {
  const { bar, progress, slot: step, take } = deck.position();
  if (Math.floor(bar / 2) !== pair) {
    if (document.activeElement === input("guitar") || document.activeElement === input("plucks")) {
      if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
    }
    selectPair(Math.floor(bar / 2));
    update();
    return;
  }
  currentSlot = step;
  input("seek").value = String(bar + 1);
  const readout = "Bar " + (bar + 1) + " / " + barCount;
  if (el("position").textContent !== readout) el("position").textContent = readout;
  if (el("chord").textContent !== song.bars[bar].name) el("chord").textContent = song.bars[bar].name;
  for (const { pad, slot } of pads) pad.classList.toggle("now", currentSlot === slot);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const phase = (reduced ? currentSlot / 8 : progress) * 360;
  el("sweep").style.transform = "rotate(" + phase + "deg)";
  el("sun").style.transform = "rotate(" + phase + "deg)";
  document.querySelectorAll(".wheels i").forEach((node) => {
    if (node instanceof HTMLElement) node.style.transform = "rotate(" + phase + "deg)";
  });
  el("sections").parentElement?.style.setProperty("--progress", ((bar + progress) / barCount) * 100 + "%");
  playhead.style.left = ((bar % 8) + progress) * 12.5 + "%";
  const pending = take.patch !== drafts[pair] || take.dry !== dry || take.solo !== solo;
  const range = (pending ? "Queued " : "Bars ") + (2 * pair + 1) + "–" + (2 * pair + 2);
  if (el("range").textContent !== range) el("range").textContent = range;
  const active = voices(song, take.patch, currentSlot);
  Array.from(el("source").children).forEach((row, i) => {
    const second = i >= 2;
    const line =
      i % 2
        ? active.includes(second ? "pluck" : "guitar")
        : !second || take.patch.branch === "if" || !active.includes("guitar");
    row.classList.toggle("active", !pending && line && (i % 2 === 1 || (!active.length && i === 2)));
  });
  if (deck.playing()) deck.draw(paint);
}
update();

offerPhrase(() => {
  if (incomplete()) throw Error("Finish editing the rhythm or restore the pair first.");
  const start = 2 * pair;
  const p = drafts[pair];
  return deck.phrase(
    `Window Seat · bars ${start + 1}–${start + 2}`,
    `${p.branch} · guitar ${literal(p.guitar)} · plucks ${literal(p.plucks)} · ${p.level} dB · ${p.attack} ms attack` +
      (solo ? " · solo plucks" : "") + (dry ? " · dry" : ""),
    start, 2,
  );
}, deck.stop, () => patternGuides(song, drafts[pair], solo));
