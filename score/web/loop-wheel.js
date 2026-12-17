// Store relative chord positions so the same figure survives a change of key.
// A rest occupies its step. Playback and the final pickup share this clock.
const loopFigure = (() => {
  /** @param {string} value */
  function valid(value) {
    return /^(8|16)-[0123x]{8}$/.test(value) && !value.endsWith("xxxxxxxx");
  }
  /** @param {string} value */
  function read(value) {
    const [speed, pattern] = value.split("-");
    return { count: Number(speed), order: Array.from(pattern, (c) => (c === "x" ? null : Number(c))) };
  }
  /** @param {string} value @param {number[]} tones @param {number[]} [next] */
  function notes(value, tones, next) {
    if (!valid(value)) return [];
    const { count, order } = read(value);
    const line = [];
    for (let i = next ? (count * 3) / 4 : 0; i < count; i++) {
      const k = order[i % 8];
      if (k !== null) line.push({ at: (i * 16) / count, pitch: tones[k] });
    }
    const end = line.at(-1);
    if (next && end) end.pitch = songHarmony.nearest(end.pitch, next);
    return line;
  }
  /** @param {string} value */
  function hasPickup(value) {
    const count = value.startsWith("16-") ? 4 : 2;
    return /[0-3]/.test(value.slice(-count));
  }
  return { valid, read, notes, hasPickup };
})();

/** @param {(id:string)=>HTMLElement} el @param {Record<string,string>} patterns
 * @param {string} initial @param {()=>void} update @param {()=>void} paint */
function loopWheel(el, patterns, initial, update, paint) {
  const panel = /** @type {HTMLDetailsElement} */ (el("arp-rack"));
  const drawing = /** @type {SVGSVGElement} */ (panel.querySelector("svg"));
  const check = (/** @type {string} */ id) => /** @type {HTMLInputElement} */ (el("arp-" + id));
  const on = check("on"),
    fast = check("fast"),
    follow = check("follow");
  const tour = patterns.Tour;
  const grid = el("arp-steps");
  let path = "",
    direction = "",
    selected = "";
  /** @param {string} value */
  function load(value) {
    on.checked = loopFigure.valid(value);
    follow.checked = false;
    fast.checked = (on.checked ? value : tour).startsWith("16-");
    path = (on.checked ? value : tour).split("-")[1];
  }
  load(initial);
  panel.ontoggle = () => {
    if (panel.open) paint();
  };
  figureMotion.addEventListener("change", paint);
  /** @param {string} direction */
  function pattern(direction) {
    if (!follow.checked) return path;
    const contour = direction === "up" ? "01230123" : direction === "down" ? "32103210" : "01232101";
    return path.replace(/[0-3]/g, (_, i) => contour[i]);
  }
  /** @param {string} direction */
  function value(direction) {
    return (fast.checked ? "16-" : "8-") + pattern(direction);
  }
  /** @param {string} next */
  function edit(next) {
    path = next;
    follow.checked = false;
    on.checked = true;
    update();
  }
  const presets = Object.entries(patterns).map(([name, figure]) => {
    const button = document.createElement("button");
    button.textContent = name;
    button.onclick = () => {
      load(figure);
      update();
    };
    el("arp-shapes").append(button);
    return { button, figure };
  });
  const cells = Array.from({ length: 8 }, (_, i) => {
    const button = document.createElement("button");
    button.onclick = () => {
      const order = pattern(direction);
      const cycle = "0123x0";
      const change = cycle[cycle.indexOf(order[i]) + 1];
      const swap = (/** @type {string} */ c) => order.slice(0, i) + c + order.slice(i + 1);
      // Keep one note playable. Move past Rest when only this step sounds.
      const next = swap(change);
      edit(next === "xxxxxxxx" ? swap("0") : next);
    };
    grid.append(button);
    return button;
  });
  on.onchange = update;
  fast.onchange = () => {
    on.checked = true;
    update();
  };
  follow.onchange = () => {
    if (!follow.checked) path = selected.split("-")[1];
    on.checked = true;
    update();
  };
  let drawn = "",
    controls = "";
  /** @param {string} pathName @param {boolean} muted */
  function sync(pathName, muted) {
    direction = pathName;
    selected = value(direction);
    for (const { button, figure } of presets)
      button.setAttribute("aria-pressed", String(on.checked && selected === figure));
    const detail = muted ? "Answer muted" : fast.checked ? "16 steps" : "8 steps";
    el("arp-summary").textContent = on.checked ? "On · " + detail : "Off";
    el("arp-state").textContent = on.checked ? "On" : "Off";
    el("arp-hint").textContent = muted
      ? "Turn on Hear answer to hear the arpeggio."
      : "Tap a step to cycle through four notes and a rest.";
  }
  /** @param {LoopPart} part @param {number} progress @param {boolean} playing
   * @param {boolean} suspended @param {boolean} pending
   * @param {{finish?:string,events:{at:number,pitch:number}[]}} [turn] */
  function draw(part, progress, playing, suspended, pending, turn) {
    if (!panel.open) return;
    const finish = progress >= 0.75 ? turn?.finish : undefined;
    const state = finish || part.arp || selected;
    const count = state.startsWith("16-") ? 16 : 8;
    const sounds = playing && (!!finish || (!!part.arp && !!part.stems[4].length && !suspended));
    const index = sounds ? Math.min(count - 1, Math.floor(progress * count)) : -1;
    // The spoke shows the requested index. The hub shows the actual pitch
    // when the last sounding note anticipates the chord across the seam.
    const pickup = finish && turn?.events.find((e) => e.at === (index * 16) / count);
    const landing = pickup ? part.spelling[pickup.pitch % 12] : "";
    const marker = [state, part.tones, index, landing].join("/");
    if (marker !== drawn) {
      drawn = marker;
      drawing.innerHTML = figureWheel(part.tones, loopFigure.read(state).order, index, count, landing);
      turnFigure(drawing, 0);
    }
    if (sounds) turnFigure(drawing, progress);
    const editing = [selected, marker, pending, suspended, sounds, part.chord].join("/");
    if (editing === controls) return;
    controls = editing;
    const draft = loopFigure.read(selected).order;
    cells.forEach((button, i) => {
      const d = draft[i],
        tone = d === null ? "Rest" : part.tones[d];
      button.textContent = d === null ? "–" : tone;
      button.dataset.tone = String(d);
      button.setAttribute("aria-label", "Step " + (i + 1) + " · " + tone);
      button.setAttribute("aria-current", String(!pending && selected === state && index % 8 === i));
    });
    el("arp-now").textContent = pending
      ? "Edit queued"
      : finish
        ? "Final beat"
        : suspended
          ? "Arpeggio rests"
          : part.chord + (sounds ? " · playing" : "");
  }
  return {
    load,
    sync,
    draw,
    read: (/** @type {string} */ direction) => (on.checked ? value(direction) : ""),
  };
}
