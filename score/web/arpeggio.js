(() => {
  /** @typedef {[number,number|null,number|null]} Point */
  /** @typedef {Patch & {held:boolean,solo:boolean,hits:Hit[][],points:Point[],size:number,steps:number,call:string}} Part */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {string} id */
  const value = (id) => select(id).value;
  /** @typedef {[voice:"plain"|"pluck", hz:number, frames:number]} Tone */
  /** @typedef {{chords:number[][],source:string,lines:Record<string,Point[]>}} Phrase */
  /** @type {Score & Phrase & {tones:Record<string,Tone>,harmonics:number[]}} */
  const song = JSON.parse(el("data").textContent || "");
  // The transport keeps one waveform per voice, pitch and length. Its scheduler owns timing.
  /** @param {string} key */
  function synthesize(key) {
    const { tones, harmonics } = song;
    if (!Object.hasOwn(tones, key)) throw new Error(`Unknown tone ${key}`);
    const [kind, f, size] = tones[key];
    const wave = new Float32Array(size);
    const seconds = size / song.rate;
    const tau = 2 * Math.PI;
    for (let i = 0; i < size; i++) {
      const t = i / song.rate;
      let x;
      if (kind === "plain") {
        const envelope = Math.min(1, t / 0.004, (seconds - t) / 0.03);
        x = 0.38 * Math.sin(tau * f * t) * envelope;
      } else {
        // Match afterglow_voices.pluck, including the moving phase and each partial’s decay.
        const phase = tau * f * t + 0.12 * Math.sin(tau * 2.6 * t);
        x = 0;
        for (let k = 1; k <= harmonics.length && k * f < song.rate / 2; k++)
          x += harmonics[k - 1] * Math.sin(k * phase) * Math.exp(-(4 + k * 1.7) * t);
        x *= (1 - Math.exp(-t * 330)) * Math.min(1, (seconds - t) / 0.035);
      }
      // Match the signed 16-bit reference before panning and mixing the voices.
      const code = Math.round(x * 32767);
      if (code !== 0) wave[i] = code / 32767;
    }
    return wave;
  }
  const form = /** @type {HTMLFormElement} */ (document.querySelector("form"));
  const path = /** @type {HTMLFieldSetElement} */ (el("path"));
  const wheel = el("wheel");
  const drawing = /** @type {SVGSVGElement} */ (wheel.querySelector("svg"));
  /** @type {string[]} */
  let pitches = [];
  /** @type {(number|null)[]} */
  let figure = [];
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
  const instrument = { ...song, synthesize };
  const deck = transport(
    instrument,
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
    const labels = Array.from({ length: part.size }, (_, i) =>
      name(song.chords[bar][i % 4] + 12 * Math.floor(i / 4)),
    );
    el("tones").textContent = labels.map((p, i) => i + "·" + p).join("   ");
    pitches = part.size === 4 ? labels.map((p) => p.slice(0, -1)) : labels;
    figure = part.held
      ? [0, 1, 2, 3]
      : part.points.slice(bar * part.steps, (bar + 1) * part.steps).map((point) => point[1]);
    const link = /** @type {HTMLAnchorElement} */ (el("send-wheel"));
    link.hidden = part.held || part.size !== 4 || part.steps < 8;
    if (!link.hidden) {
      const first = figure.slice(0, 8).map(k => k ?? "x").join("");
      const query = new URLSearchParams({ call:"036", harmony:"Drift", arp:part.steps + "-" + first });
      link.href = studioPage("freeplay.html") + "?" + query + "#arp-rack";
    }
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
      if (!wheel.hidden) drawing.innerHTML = figureWheel(pitches, figure, slot, part.steps);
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
    if (!wheel.hidden) turnFigure(drawing, progress);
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
  /** @param {boolean} useWheel */
  function view(useWheel) {
    el("roll").hidden = useWheel;
    wheel.hidden = !useWheel;
    el("roll-view").setAttribute("aria-pressed", String(!useWheel));
    el("wheel-view").setAttribute("aria-pressed", String(useWheel));
    shown = undefined;
  }
  for (const id of ["roll-view", "wheel-view"])
    el(id).onclick = () => {
      view(id === "wheel-view");
      paint();
    };
  function tourFigure() {
    select("order").value = "encore";
    select("span").value = "1";
    select("steps").value = "16";
    select("silence").value = "play";
    select("phase").value = "carry";
    view(true);
    edit(false);
  }
  el("tour-figure").onclick = tourFigure;
  figureMotion.addEventListener("change", paint);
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
    tourFigure();
  };
  tourFigure();

  offerPhrase(() => deck.phrase(
    "Turnaround",
    (draft.held ? "Held chords" : `${value("order")} · ${draft.steps} steps per bar · ${value("length")} ms`) +
      " · " + value("voice") + (draft.solo ? " · solo" : " · full mix"),
  ), deck.stop, () => draft.hits.map((hits, bar) => ({
    label: "Bar " + (bar + 1) + (draft.held ? " · chord" : " · arpeggio"),
    steps: [...new Set(hits.map(([at]) => Math.floor(4 * at / song.rate)))],
  })));
})();
