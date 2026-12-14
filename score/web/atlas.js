(() => {
  /** @typedef {[source:number, step:number, pitch:number|null, gain:number]} Note */
  /** @typedef {{label:string,inputs:string,code:string,guide:string,cost:string,blocked:boolean,notes:Note[]}} Version */
  /** @typedef {Record<string,Version[]>} Topics */
  /** @typedef {Patch & {hits:Hit[]}} Part */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  const song = /** @type {Score & {source:string,groups: Record<string,Topics>}} */ (
    JSON.parse(el("data").textContent || "")
  );
  const original = song.groups.Sequence.Order[0];
  let active = original,
    traced = 1,
    pinned = false;
  const mix = select("mix"),
    tone = select("tone");
  const steps = song.bars[0].edges.slice(0, -1).map((_, i) => {
    const tile = document.createElement("b");
    tile.textContent = String(i);
    el("grid").append(tile);
    return tile;
  });
  /** @param {number|null} midi */
  function name(midi) {
    if (midi === null) return "Rest";
    return (
      ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "G♯", "A", "B♭", "B"][midi % 12] +
      (Math.floor(midi / 12) - 1)
    );
  }
  /** @param {Note} note */
  function heard([id, , pitch]) {
    return pitch !== null && (mix.value !== "solo" || id === traced);
  }
  /** @returns {Take} */
  function snapshot() {
    const hits = /** @type {Hit[]} */ ([]);
    for (const note of active.notes.filter(heard)) {
      const [id, step, pitch, gain] = note;
      const pan = id % 2 ? 0.25 : -0.25;
      hits.push([
        song.bars[0].edges[step],
        tone.value + "-" + pitch,
        0.25 * gain * (1 - pan),
        0.25 * gain * (1 + pan),
      ]);
    }
    const patch = /** @type {Part} */ ({ hits, guitar: [], plucks: [], branch: "if", attack: 0, level: 0 });
    return { bar: 0, patch, dry: mix.value !== "all", solo: false };
  }
  function silence() {
    if (active.blocked) return "Choose Acyclic or Restore to play.";
    if (active.notes.some(heard)) return "";
    return mix.value === "all" ? "Only the backing plays." : "The selected part is silent.";
  }
  const deck = transport(
    song,
    snapshot,
    () => 0,
    (playing, message) => {
      button("play").textContent = playing ? "Ⅱ Pause" : "▶ Play";
      el("status").textContent =
        message || silence() || (playing ? "Playing two bars." : "Playback paused.");
      last = -1;
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Part} */ (take.patch).hits,
  );
  let last = -1;
  function paint() {
    const slot = deck.position().slot;
    if (last !== slot) {
      last = slot;
      el("clock").textContent = "Step " + slot;
      steps.forEach((tile, i) => tile.classList.toggle("now", slot === i));
      active.notes.forEach((note, i) =>
        el("result").children[i].classList.toggle("now", deck.playing() && note[1] === slot && heard(note)),
      );
    }
    if (deck.playing()) deck.draw(paint);
  }
  function restart() {
    last = -1;
    if (active.blocked && deck.playing()) deck.stop();
    deck.seek(0);
    paint();
    if (!deck.playing()) el("status").textContent = silence() || "Ready at the start of the loop.";
  }
  /** @param {Element} el @param {boolean} on */
  const press = (el, on) => el.setAttribute("aria-pressed", String(on));
  const swatches = new Map([
    [62, "var(--gold)"],
    [65, "var(--mint)"],
    [69, "var(--coral)"],
    [67, "var(--lilac)"],
    [74, "#99ceff"],
  ]);
  /** @param {Note} n */
  const color = ([, , p]) => (p === null ? "var(--paper)" : (swatches.get(p) ?? "var(--paper)"));
  function lines() {
    const svg = el("paths");
    const box = svg.getBoundingClientRect();
    const vertical = getComputedStyle(el("source")).flexDirection === "column";
    const paths = active.notes.map((note, i) => {
      const input = el("source").children[note[0]].getBoundingClientRect();
      const output = el("result").children[i].getBoundingClientRect();
      const x1 = input.left + input.width / 2 - box.left,
        x2 = output.left + output.width / 2 - box.left;
      const y1 = input.top + input.height / 2 - box.top,
        y2 = output.top + output.height / 2 - box.top;
      const w = box.width,
        h = box.height;
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute(
        "d",
        vertical
          ? `M0 ${y1} C${w * 0.55} ${y1}, ${w * 0.45} ${y2}, ${w} ${y2}`
          : `M${x1} 0 C${x1} ${h * 0.56}, ${x2} ${h * 0.44}, ${x2} ${h}`,
      );
      path.setAttribute("stroke", color(note));
      path.classList.toggle("lit", note[0] === traced);
      return path;
    });
    svg.replaceChildren(
      ...paths.sort((a, b) => Number(a.classList.contains("lit")) - Number(b.classList.contains("lit"))),
    );
  }
  /** @param {number} id */
  function trace(id) {
    traced = id;
    const src = original.notes[id];
    const found = active.notes.filter((n) => n[0] === id);
    const changed = found.map(
      ([, step, pitch, gain]) => name(pitch) + " at " + step + (gain !== 1 ? " × " + gain : ""),
    );
    el("detail").textContent = `#${id} · ${name(src[2])} at ${src[1]} → ${changed.join(", ") || "omitted"}`;
    for (const lane of ["source", "result"]) {
      [...el(lane).children].forEach((pad, i) =>
        press(pad, (lane === "source" ? i : active.notes[i][0]) === id),
      );
    }
    lines();
  }
  /** @param {Note} note */
  function pad(note) {
    const [id, step, pitch] = note;
    const pad = document.createElement("button");
    const badge = document.createElement("span");
    badge.textContent = "#" + id;
    pad.append(pitch === null ? "–" : name(pitch), badge);
    pad.style.setProperty("--swatch", color(note));
    pad.setAttribute("aria-label", name(pitch) + " at step " + step + ", source " + id);
    pad.onclick = () => {
      pinned = true;
      trace(id);
      if (mix.value === "solo") restart();
    };
    return pad;
  }
  function show() {
    for (const field of /** @type {const} */ (["guide", "cost", "code"]))
      el(field).textContent = active[field];
    el("input").textContent = [active.inputs, song.source].filter(Boolean).join("\n\n");
    el("title").textContent = active.label;
    button("play").disabled = active.blocked;
    el("result").replaceChildren(...active.notes.map(pad));
    el("empty").hidden = active.notes.length > 0;
    el("empty").textContent = active.blocked ? "Cycle blocks playback" : "Lead rests";
    steps.forEach((tile, i) => {
      const notes = active.notes.filter((n) => n[1] === i);
      tile.style.setProperty("--swatch", notes.length ? color(notes[0]) : "transparent");
      tile.classList.toggle("rest", notes[0]?.[2] === null);
      tile.classList.toggle("chord", notes.length > 1);
    });
    trace(pinned || active.notes.some((n) => n[0] === traced) ? traced : (active.notes[0]?.[0] ?? 0));
    restart();
  }
  /** @param {string} place @param {string[]} names @param {(i:number)=>void} change */
  function switches(place, names, change) {
    const buttons = names.map((name, i) => {
      const node = document.createElement("button");
      node.textContent = name;
      press(node, i === 0);
      node.onclick = () => {
        buttons.forEach((b) => press(b, b === node));
        change(i);
      };
      return node;
    });
    el(place).replaceChildren(...buttons);
    change(0);
  }
  function setup() {
    const groups = Object.values(song.groups);
    switches("groups", Object.keys(song.groups), (g) => {
      const topics = groups[g];
      switches("topics", Object.keys(topics), (t) => {
        const variants = Object.values(topics)[t];
        switches(
          "choices",
          variants.map((v) => v.label),
          (i) => {
            active = variants[i];
            show();
          },
        );
      });
    });
  }
  mix.onchange = tone.onchange = restart;
  button("play").onclick = () => {
    if (deck.playing()) deck.stop();
    else void deck.start();
  };
  button("reset").onclick = () => {
    mix.selectedIndex = tone.selectedIndex = 0;
    traced = 1;
    pinned = false;
    setup();
  };
  el("source").replaceChildren(...original.notes.map(pad));
  setup();
  new ResizeObserver(lines).observe(el("map"));

  offerPhrase(() => {
    if (active.blocked) throw Error(silence());
    return deck.phrase("Note Atlas", [active.label, tone.selectedOptions[0].text, mix.selectedOptions[0].text].join(" · "));
  }, deck.stop);
})();
