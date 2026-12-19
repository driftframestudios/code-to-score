(() => {
  /** @typedef {{harmony:string, direction:string, groove:string, reply:string, palette:string}} Mix */
  /** @typedef {[string,number]} Prediction */
  /** @typedef {{local:boolean, fps:number, harmonics:number[], glyphs:Record<string,[string,string,string,number]>,
   * classifications:Record<string,[Prediction,Prediction]>, timelines:[number,number,number][][],
   * choices:Record<string,string[]>, paths:Record<string,number[]>, chords:Record<string,[number,number[]]>,
   * harmony:Record<string,string[]>, grooves:Record<string,number[][]>, calls:number[][],
   * replies:Record<string,number[][]>}} Book */
  /** @typedef {{index:number,sample:number,frame:number,glyph:string,sound:string,color:string,chord:string}} CuePoint */
  /** @typedef {Patch & {pattern:string[], mix:Mix, solo:boolean, hits:Hit[][], calls:number[][], cues:CuePoint[]}} Piece */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  const input = /** @type {HTMLInputElement} */ (el("tokens"));
  const solo = /** @type {HTMLInputElement} */ (el("solo"));
  /** @type {Score & Book} */
  const song = JSON.parse(el("data").textContent || "");
  const eighth = song.bars[0].edges[1];
  const barSize = song.bars[0].edges[8];
  const limit = song.timelines.length;
  const palette = "Afterglow";
  const presets = [
    { harmony: "Undertow", direction: "down", groove: "Half-time", reply: "Space", palette },
    { harmony: "Turnaround", direction: "bounce", groove: "Two-step", reply: "Offbeats", palette },
    { harmony: "Sunrise", direction: "up", groove: "House", reply: "Ripple", palette },
  ];
  const opening = ["🎸", "🍕", "🎵", "⏸️", "❤️‍🔥", "🎤", "🍍", "💥"];

  /** @param {string} key */
  function synthesize(key) {
    const [name, pitch] = key.split(":");
    const midi = Number(pitch);
    const duration = name === "sub" ? 2 : name === "round" ? 1.5 : 6;
    return (
      tapesBank.lead(name, midi, song.harmonics) ??
      tapesBank.tone([name, midi], duration * eighth, song.harmonics)
    );
  }

  // Compile the whole edit before scheduling. The export and turntable both follow
  // this immutable take, including silent beats and duplicate notes.
  /** @param {string[]} pattern @param {Mix} mix @param {boolean} solo @returns {Piece} */
  function score(pattern, mix, solo) {
    const chords = song.harmony[mix.harmony];
    const path = song.paths[mix.direction];
    const [kick, snare, bass] = song.grooves[mix.groove];
    const cues = song.timelines[pattern.length - 1].map(([index, sample, frame]) => {
      const glyph = pattern[index];
      const [sound, , color] = song.glyphs[glyph];
      return { index, sample, frame, glyph, sound, color, chord: chords[Math.floor(sample / barSize)] };
    });
    /** @type {number[][]} */
    const calls = [];
    const hits = chords.map((chord, bar) => {
      const [root, notes] = song.chords[chord];
      /** @type {Hit[]} */
      const events = [];
      /** @param {number} tick @param {string} key @param {number} level */
      function add(tick, key, level, pan = 0) {
        events.push([tick * eighth, key, level * (1 - pan), level * (1 + pan)]);
      }
      let mask = 0;
      for (let beat = 0; beat < 4; beat++) {
        const { glyph } = cues[bar * 4 + beat];
        const [, voice, , degree] = song.glyphs[glyph];
        if (!voice) continue;
        mask |= 1 << beat;
        const tick = 2 * beat;
        const pitch = notes[degree];
        const side = beat % 2 ? 0.18 : -0.18;
        if (Object.hasOwn(song.bank, voice)) {
          add(tick, voice, voice === "kick" ? 0.56 : 0.4);
          if (voice === "brush") add(tick + 0.5, voice, 0.24, side);
        } else if (voice === "sub") {
          add(tick, "sub:" + root, 0.23);
        } else if (voice === "pad" || voice === "wash") {
          add(tick, voice + ":" + (pitch - 12), 0.11, side);
          add(tick, voice + ":" + (notes[1] - 12), 0.09, -side);
        } else {
          add(tick, voice + ":" + pitch, 0.54, side);
          if (glyph === "🎤") add(tick + 1.5, voice + ":" + pitch, 0.22, -side);
          if (glyph === "❤️‍🔥") add(tick + 1, voice + ":" + (pitch + 12), 0.27, -side);
          if (glyph === "💥") {
            add(tick + 0.5, "Bell:" + notes[2], 0.34, -side);
            add(tick + 1, "Bell:" + notes[0], 0.28, side);
          }
        }
      }
      calls.push(song.calls[mask]);
      if (!solo) {
        // Leave the kit out for one bar before the last response.
        if (bar !== 6) {
          for (const slot of kick) add(slot, "kick", 0.74);
          for (const slot of snare) add(slot, "snare", 0.38);
          for (const slot of [1, 3, 5, 7]) add(slot, "hat", 0.12, 0.24);
          for (const slot of bass) add(slot, "round:" + root, 0.175);
          if (bar === 3 || bar === 7)
            for (const slot of [6.5, 7, 7.5]) add(slot, "rim", 0.15, (slot - 7) * 0.8);
        }
        for (const degree of [0, 1, 3]) add(0, "pad:" + (notes[degree] - 12), 0.04, (degree - 1) * 0.23);
        song.replies[mix.reply][mask].forEach((slot, i) => {
          const pitch = notes[path[(i + bar) % path.length]];
          add(slot, "Pluck:" + pitch, 0.32, 0.25);
        });
      }
      return events.sort((a, b) => a[0] - b[0]);
    });
    return {
      pattern,
      mix,
      solo,
      hits,
      calls,
      cues,
      guitar: [],
      plucks: [],
      branch: "if",
      attack: 0,
      level: 0,
    };
  }

  let draft = score(opening, presets[0], false);
  const instrument = { ...song, synthesize };
  const deck = transport(
    instrument,
    (bar) => ({ bar, patch: draft, solo: false, dry: false }),
    (bar, delta) => (bar + delta + song.bars.length) % song.bars.length,
    (playing, message) => {
      el("play").textContent = playing ? "Pause" : "▶ Play";
      el("queue").textContent = message || "";
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Piece} */ (take.patch).hits[take.bar],
  );
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const svg = (/** @type {string} */ name, /** @type {Record<string,string|number>} */ attrs) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", name);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
    return node;
  };
  for (let i = 0; i < 32; i++) {
    el("ridges").append(
      svg("rect", {
        x: -7,
        y: -155,
        width: 14,
        height: 11,
        rx: 4,
        fill: "var(--mint)",
        transform: "rotate(" + i * 11.25 + ")",
      }),
    );
  }
  for (let i = 0; i < 20; i++) {
    el("meter").append(
      svg("rect", { x: i < 10 ? 16 : 504, y: 99 + (i % 10) * 15, width: 32, height: 9, rx: 4 }),
    );
  }
  /** @param {Piece} piece */
  function filmstrip(piece) {
    el("timeline").replaceChildren(
      ...piece.cues.map((cue) => {
        const cell = document.createElement("span");
        cell.style.background = "var(--" + cue.color + ")";
        cell.textContent = cue.glyph;
        return cell;
      }),
    );
  }
  /** @param {Piece} piece @param {number} start */
  function record(piece, start) {
    el("orbit").replaceChildren(
      ...piece.cues.slice(start, start + 8).map((cue, i) => {
        const group = svg("g", { transform: "rotate(" + i * 45 + ") translate(0 -105)" });
        const tile = svg("circle", { r: 19, fill: "var(--" + cue.color + ")" });
        const token = svg("text", { x: 0, y: 8, "text-anchor": "middle", "font-size": 24 });
        token.textContent = cue.glyph;
        group.append(tile, token);
        return group;
      }),
    );
  }
  /** @type {Piece|undefined} */
  let shown;
  let last = -1;
  function paint() {
    const { bar, progress, take, slot } = deck.position();
    const piece = /** @type {Piece} */ (take.patch);
    const beat = bar * 4 + Math.floor(slot / 2);
    const cue = piece.cues[beat];
    if (shown !== piece || last !== beat) {
      if (shown !== piece) filmstrip(piece);
      if (shown !== piece || Math.floor(last / 8) !== Math.floor(beat / 8)) record(piece, beat - (beat % 8));
      el("timeline").children[last]?.classList.remove("here");
      el("timeline").children[beat].classList.add("here");
      el("clock").textContent = "Bar " + (bar + 1) + " · " + ((beat % 4) + 1) + "/4";
      el("label").setAttribute("fill", "var(--" + cue.color + ")");
      el("glyph").textContent = cue.glyph;
      el("sound").textContent = cue.sound;
      el("position").textContent = "Sample " + cue.sample + " · Frame " + cue.frame;
      el("chord").textContent = cue.chord;
      for (const [i, ridge] of Array.from(el("ridges").children).entries()) {
        ridge.setAttribute("fill", i <= beat ? "var(--" + piece.cues[i].color + ")" : "#4c598a");
      }
      for (const [i, bar] of Array.from(el("meter").children).entries()) {
        const length = 8 + ((cue.index * 11 + cue.glyph.length * 5 + i * 7) % 58);
        bar.setAttribute("width", String(length));
        if (i >= 10) bar.setAttribute("x", String(504 - length));
        bar.setAttribute("fill", "var(--" + cue.color + ")");
      }
      shown = piece;
      last = beat;
    }
    const queued = "Edit queued for the next available bar.";
    if (piece !== draft && el("queue").textContent !== queued) el("queue").textContent = queued;
    if (piece === draft && el("queue").textContent === queued) el("queue").textContent = "";
    const within = (progress * 4) % 1;
    const ease = motion.matches ? 0 : within * within * (3 - 2 * within);
    el("orbit").setAttribute("transform", "rotate(" + -45 * ((beat % 8) + ease) + ")");
    if (deck.playing()) deck.draw(paint);
  }
  el("play").onclick = () => (deck.playing() ? deck.stop() : void deck.start());
  el("stop").onclick = () => {
    cancel();
    deck.stop();
    deck.seek(0);
    paint();
  };

  // One symbol may contain presentation selectors and joined code points. Only
  // accept complete vocabulary entries. Unrecognized input keeps the last take.
  const key = (/** @type {string} */ glyph) => glyph.replace(/\uFE0F/g, "");
  const names = new Map(Object.keys(song.glyphs).map((glyph) => [key(glyph), glyph]));
  const segmenter = new Intl.Segmenter(undefined, { granularity: "grapheme" });
  /** @param {string} text */
  function parse(text) {
    if (text.length > 256) throw Error("Use a shorter sequence of up to " + limit + " symbols.");
    const pattern = [];
    for (const { segment } of segmenter.segment(text)) {
      if (!segment.trim()) continue;
      const glyph = names.get(key(segment));
      if (!glyph) throw Error("Choose symbols from the pads. The previous take is intact.");
      pattern.push(glyph);
      if (pattern.length > limit)
        throw Error("Delete a symbol to make room. This sequence holds " + limit + ".");
    }
    return pattern;
  }
  /** @type {AbortController|undefined} */
  let pending;
  let preset = 0;
  /** @type {{mix:Mix, credit:string} | undefined} */
  let previous;
  let credit = "Quick mix";
  let empty = false;
  function cancel() {
    if (!pending) return;
    pending.abort();
    pending = undefined;
    button("ask").disabled = false;
    el("cancel").hidden = true;
    el("message").textContent = "Request cancelled. Your mix is intact.";
  }
  function controls() {
    const silent = empty || !draft.calls.some((call) => call.length);
    const typing = input.value !== (empty ? "" : draft.pattern.join(""));
    button("ask").disabled = !!pending || silent || solo.checked || typing;
    button("quick").disabled = empty || solo.checked;
    button("previous").hidden = !previous;
    button("previous").disabled = empty || solo.checked;
    button("wave").disabled = button("sheet").disabled = empty || typing;
    button("play").disabled = empty;
    el("count").textContent = (empty ? 0 : draft.pattern.length) + "/" + limit;
    const { harmony, direction, groove, reply } = draft.mix;
    el("mix-label").textContent = empty
      ? "Choose a symbol to start."
      : solo.checked
        ? "Solo · " + harmony + " · Clear Solo to hear the band."
        : [credit, harmony, direction, groove, reply].join(" · ");
  }
  /** @param {string[]} pattern @param {Mix} mix */
  function edit(pattern, mix) {
    cancel();
    empty = !pattern.length;
    draft = score(empty ? ["⏸️"] : pattern, mix, empty || solo.checked);
    if (empty) deck.stop();
    if (deck.playing()) deck.revise();
    else deck.seek(empty ? 0 : deck.position().bar);
    el("saved").textContent = "";
    el("queue").textContent = "";
    controls();
    paint();
  }
  /** @param {string[]} pattern */
  function apply(pattern) {
    input.value = pattern.join("");
    input.removeAttribute("aria-invalid");
    el("feedback").textContent = "";
    edit(pattern, draft.mix);
  }
  /** @param {string} text */
  function enter(text) {
    let pattern;
    try {
      pattern = parse(text);
    } catch (error) {
      input.setAttribute("aria-invalid", "true");
      el("feedback").textContent = /** @type {Error} */ (error).message;
      return;
    }
    apply(pattern);
  }
  el("entry").onsubmit = (event) => {
    event.preventDefault();
    enter(input.value);
  };
  input.oninput = () => {
    cancel();
    input.removeAttribute("aria-invalid");
    controls();
    el("feedback").textContent = "Choose Apply to hear this edit.";
  };
  for (const [glyph, [sound, , color]] of Object.entries(song.glyphs)) {
    const pad = document.createElement("button");
    pad.style.background = "var(--" + color + ")";
    const emoji = document.createElement("span");
    emoji.textContent = glyph;
    pad.append(emoji, sound);
    pad.onclick = () => enter(input.value + glyph);
    el("pads").append(pad);
  }
  el("clear").onclick = () => apply([]);
  el("undo").onclick = () => {
    if (input.value.length > 256) return enter(input.value);
    const tokens = Array.from(segmenter.segment(input.value.trimEnd()));
    const last = tokens.pop();
    if (last) {
      input.value = input.value.slice(0, last.index).trimEnd();
      enter(input.value);
    }
  };
  el("reset").onclick = () => {
    solo.checked = false;
    previous = undefined;
    preset = 0;
    credit = "Quick mix";
    input.value = opening.join("");
    input.removeAttribute("aria-invalid");
    el("feedback").textContent = el("message").textContent = "";
    edit(opening, presets[0]);
  };
  solo.onchange = () => edit(empty ? [] : draft.pattern, draft.mix);
  /** @param {Mix} mix @param {string} source */
  function arrange(mix, source) {
    previous = { mix: draft.mix, credit };
    credit = source;
    el("message").textContent = "";
    edit(draft.pattern, mix);
  }
  el("previous").onclick = () => {
    if (previous) arrange(previous.mix, previous.credit);
  };
  el("quick").onclick = () => {
    preset = (preset + 1) % presets.length;
    arrange(presets[preset], "Quick mix");
  };

  /** @param {unknown} proposal @returns {proposal is Mix} */
  function valid(proposal) {
    if (!proposal || typeof proposal !== "object") return false;
    const plan = /** @type {Record<string,string>} */ (proposal);
    return (
      plan.palette === palette &&
      Object.keys(plan).length === Object.keys(song.choices).length + 1 &&
      Object.entries(song.choices).every(([k, choices]) => choices.includes(plan[k]))
    );
  }
  async function ask() {
    const call = draft.calls.find((line) => line.length);
    if (!call || pending || !song.local || solo.checked) return;
    const owner = (pending = new AbortController());
    const timer = window.setTimeout(() => owner.abort(), 20000);
    el("cancel").hidden = false;
    el("message").textContent = "";
    controls();
    // Keep the editable field out of the request. The model chooses four IDs.
    const parts = [...new Set(draft.cues.map((cue) => cue.sound))];
    const brief = "Arrange a contrasting groove for " + parts.join(", ") + ".";
    try {
      const result = await proposals.send("/compose", JSON.stringify({ call, palette, brief }), owner.signal);
      if (pending !== owner) return;
      if (owner.signal.aborted || !valid(result)) throw Error();
      pending = undefined;
      arrange(result, proposals.hosted ? "Cloudflare AI" : "Local AI");
    } catch (error) {
      if (pending === owner)
        el("message").textContent = owner.signal.aborted
          ? "AI took too long. Your mix is intact."
          : proposals.recovery(error);
    } finally {
      clearTimeout(timer);
      if (pending === owner) pending = undefined;
      if (!pending) {
        el("cancel").hidden = true;
        controls();
      }
    }
  }
  if (song.local) {
    el("ask").hidden = false;
    el("local-scope").hidden = proposals.hosted;
    proposals.disclose(
      "ask",
      "Cloudflare AI uses your sound names, the first active bar’s rhythm and the Afterglow palette to suggest a backing and a reply.",
    );
    el("ask").onclick = () => void ask();
    el("cancel").onclick = cancel;
    window.addEventListener("pagehide", cancel);
  }

  /** @param {string} glyph */
  function inspect(glyph) {
    for (const node of el("examples").children)
      node.setAttribute("aria-pressed", String(node.textContent === glyph));
    el("mapping").textContent = glyph + " → " + song.glyphs[glyph][0];
    el("unicode").textContent = Array.from(
      glyph,
      (unit) => "U+" + unit.codePointAt(0)?.toString(16).toUpperCase(),
    ).join(" ");
    song.classifications[glyph].forEach(([label, value], i) => {
      el(i ? "dark" : "light").textContent = label + " · " + value.toFixed(5);
    });
  }
  for (const glyph of Object.keys(song.classifications)) {
    const sample = document.createElement("button");
    sample.textContent = glyph;
    sample.onclick = () => inspect(glyph);
    el("examples").append(sample);
  }
  inspect("🎵");
  /** @param {StudioPart} part */
  function wav({ rate, left, right }) {
    const bytes = left.length * 4;
    const data = new DataView(new ArrayBuffer(bytes + 44));
    /** @param {number} at @param {string} name */
    const tag = (at, name) => Array.from(name, (ch, i) => data.setUint8(at + i, ch.charCodeAt(0)));
    tag(0, "RIFF");
    data.setUint32(4, bytes + 36, true);
    tag(8, "WAVEfmt ");
    data.setUint32(16, 16, true);
    data.setUint16(20, 1, true);
    data.setUint16(22, 2, true);
    data.setUint32(24, rate, true);
    data.setUint32(28, rate * 4, true);
    data.setUint16(32, 4, true);
    data.setUint16(34, 16, true);
    tag(36, "data");
    data.setUint32(40, bytes, true);
    for (let i = 0; i < left.length; i++) {
      data.setInt16(44 + 4 * i, Math.round(left[i] * 32767), true);
      data.setInt16(46 + 4 * i, Math.round(right[i] * 32767), true);
    }
    return new Blob([data], { type: "audio/wav" });
  }
  /** @param {Blob} file @param {string} name */
  function download(file, name) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(file);
    a.download = "glyphs-and-grooves." + name;
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    el("saved").textContent = "Exported the selected sequence · " + a.download;
  }
  el("sheet").onclick = () => {
    const { mix, pattern, cues, hits, solo } = draft;
    const events = hits.flatMap((line, bar) =>
      line.map(([offset, voice, left, right]) => ({ sample: bar * barSize + offset, voice, left, right })),
    );
    const sheet = {
      version: 1,
      sampleRate: song.rate,
      fps: song.fps,
      samples: barSize * hits.length,
      mix,
      pattern,
      solo,
      cues,
      events,
    };
    download(new Blob([JSON.stringify(sheet, null, 2)], { type: "application/json" }), "json");
  };
  const phrase = () => deck.phrase("Glyphs & Grooves", el("mix-label").textContent || "");
  el("wave").onclick = () => download(wav(phrase()), "wav");
  offerPhrase(phrase, deck.stop, () =>
    draft.calls.map((steps, bar) => ({ label: "Bar " + (bar + 1), steps })),
  );
  input.value = opening.join("");
  controls();
  paint();
})();
