(() => {
  /** @typedef {[number,number|null,number|null]} Point */
  /** @typedef {Patch & {held:boolean,solo:boolean,hits:Hit[][],points:Point[],size:number,steps:number,call:string}} Part */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const value = (id) => /** @type {HTMLSelectElement} */ (el(id)).value;
  const song = /** @type {Score & {chords:number[][],source:string,lines:Record<string,Point[]>}} */ (
    JSON.parse(el("data").textContent || "")
  );
  const form = /** @type {HTMLFormElement} */ (document.querySelector("form"));
  const path = /** @type {HTMLFieldSetElement} */ (el("path"));
  /** @param {number} note */
  const name = (note) =>
    ["C", "C♯", "D", "D♯", "E", "E♯", "F♯", "G", "G♯", "A", "A♯", "B"][note % 12] +
    (Math.floor(note / 12) - 1);
  /** @param {boolean} held @returns {Part} */
  function arrange(held) {
    const [order, span, grid, phase, silence] = ["order", "span", "steps", "phase", "silence"].map(value);
    const points = song.lines[[order, span, grid, phase, silence].join(":")];
    const steps = held ? 1 : Number(grid),
      size = held ? 4 : 4 * Number(span);
    const tone = value("voice"),
      length = held ? 1800 : value("length");
    /** @type {Hit[][]} */
    const hits = [[], []];
    for (const [bar, chord] of song.chords.entries()) {
      if (held) for (const pitch of chord) hits[bar].push([0, tone + "-" + pitch + "-" + length, 0.29, 0.29]);
      else
        for (const [at, i, pitch] of points.slice(bar * steps, (bar + 1) * steps)) {
          if (pitch !== null && i !== null)
            hits[bar].push([
              at - bar * song.rate * 2,
              tone + "-" + pitch + "-" + length,
              0.52 - 0.025 * i,
              0.37 + 0.025 * i,
            ]);
        }
    }
    const turn = order === "repeat" ? '"bounce", repeat=True' : '"' + order + '"';
    const call = held
      ? "Play all four pitches on the downbeat."
      : `path = indices(${size}, ${turn}) · ${steps} steps per bar`;
    return {
      held,
      solo: /** @type {HTMLInputElement} */ (el("solo")).checked,
      hits,
      points,
      size,
      steps,
      call,
      guitar: [],
      plucks: [],
      branch: "if",
      attack: 0,
      level: 0,
    };
  }
  let draft = arrange(true);
  const deck = transport(
    song,
    (bar) => ({ bar, patch: draft, solo: draft.solo, dry: false }),
    (bar) => 1 - bar,
    (playing, message) => {
      el("play").textContent = playing ? "Pause" : "▶ Play";
      el("status").textContent = message || "";
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Part} */ (take.patch).hits[take.bar],
  );
  /** @type {Part|undefined} */
  let shown;
  let shownBar = -1,
    cursor = -1;
  /** @param {Part} part @param {number} bar */
  function plot(part, bar) {
    const roll = el("roll");
    roll.replaceChildren();
    roll.style.setProperty("--steps", String(part.steps));
    roll.style.setProperty("--rows", String(part.size));
    for (let i = 0; i < part.steps; i++) {
      const col = document.createElement("div");
      const pos = part.points[bar * part.steps + i][1];
      for (let j = part.size - 1; j >= 0; j--) {
        const tile = document.createElement("i");
        if (part.held || pos === j) tile.className = "note";
        else if (pos === null && j === 0) tile.textContent = "–";
        col.append(tile);
      }
      roll.append(col);
    }
    const pitches = Array.from({ length: part.size }, (_, i) =>
      name(song.chords[bar][i % 4] + 12 * Math.floor(i / 4)),
    );
    el("tones").textContent = pitches.map((p, i) => i + "·" + p).join("   ");
    el("call").textContent = part.call;
    for (const [i, id] of ["first", "second"].entries())
      el(id).setAttribute("aria-pressed", String(bar === i));
    shownBar = bar;
    shown = part;
    cursor = -1;
  }
  /** @type {Part|undefined} */
  let announced;
  let ending = false;
  function paint() {
    const { bar, progress, take, upcoming, finalBar } = deck.position();
    const part = /** @type {Part} */ (take.patch);
    if (shown !== part || bar !== shownBar) plot(part, bar);
    const slot = Math.floor(progress * part.steps);
    const boundary = slot === part.steps - 1;
    const following = boundary ? /** @type {Part} */ (upcoming?.patch ?? draft) : part;
    if (cursor !== slot || announced !== following || ending !== (boundary && finalBar)) {
      ending = boundary && finalBar;
      announced = following;
      const columns = el("roll").children;
      columns[cursor]?.classList.remove("active");
      columns[slot].classList.add("active");
      cursor = slot;
      const pos = bar * part.steps + slot;
      const [, i, pitch] = part.points[pos];
      const next = following.points[boundary ? (1 - bar) * following.steps : pos + 1][1];
      el("clock").textContent = `Bar ${bar + 1} · Step ${slot + 1}/${part.steps}`;
      el("trace").textContent = part.held
        ? "0 + 1 + 2 + 3 · together"
        : (pitch === null ? "Rest" : `[${i}] → ${name(pitch)} · MIDI ${pitch}`) +
          "   →   " +
          (ending ? "end" : following.held ? "together" : next === null ? "rest" : "next [" + next + "]");
    }
    if (part !== draft) el("status").textContent = "Change queued for the next available bar.";
    else if (deck.playing())
      el("status").textContent = part.held
        ? "Together · 1,800 ms"
        : "Arpeggio · " + 2000 / part.steps + " ms per step";
    if (deck.playing()) deck.draw(paint);
  }
  /** @param {boolean} held */
  function edit(held) {
    draft = arrange(held);
    path.disabled = held;
    el("hold").setAttribute("aria-pressed", String(held));
    el("step").setAttribute("aria-pressed", String(!held));
    if (deck.playing()) deck.revise();
    else {
      deck.seek(deck.position().bar);
      el("status").textContent = "Press Play to listen.";
    }
    paint();
  }
  el("source").textContent = song.source;
  form.reset();
  form.onchange = () => edit(draft.held);
  el("hold").onclick = () => edit(true);
  el("step").onclick = () => edit(false);
  el("play").onclick = () => (deck.playing() ? deck.stop() : void deck.start());
  for (const [bar, id] of ["first", "second"].entries())
    el(id).onclick = () => {
      deck.seek(bar);
      paint();
    };
  el("reset").onclick = () => {
    deck.stop();
    form.reset();
    deck.seek(0);
    edit(true);
  };
  edit(true);
})();
