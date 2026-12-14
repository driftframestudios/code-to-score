(() => {
  /** @typedef {Record<string,string>} Plan */
  /** @typedef {[token:string,pitch:number|null,onset:number]} NoteEvent */
  /** @typedef {Patch & {version:number, bars:Hit[][]}} Mix */
  /** @typedef {{choices:Record<string,string[]>, code:Plan, routes:Record<string,string[][]>, phrases:Record<string,NoteEvent[]>,sounds:Record<string, Hit>}} Library */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  const song = /** @type {Score & Library} */ (JSON.parse(el("data").textContent || ""));
  /** @type {Record<string,[string,string]>} */
  const topics = {
    Chain: ["Chain of Responsibility", "Offer the note to bass first. Stop as soon as one part accepts it."],
    Observer: [
      "Observer",
      "Each active listener gets the same note. A pad joining in bar 2 hears only that bar.",
    ],
    Mediator: ["Mediator", "When both parts want the low note, the mixer moves the pad up one octave."],
    section: [
      "State",
      "The verse opens the bass line. In the break, a pad can take the fill or leave a rest.",
    ],
    timing: [
      "Strategy",
      "Straight timing uses the step as written. The delayed strategy moves odd steps 125 ms later.",
    ],
    score: [
      "Interpreter",
      "Read 1, 3 and 5 as chord degrees. Move the repeat to change the notes it covers.",
    ],
    fill: [
      "Template Method",
      "The first six steps stay fixed. A callback can replace the ending with 5 then 1.",
    ],
    reader: [
      "Iterator",
      "A preview can take the first step. Reuse a spent reader and the second pass falls silent.",
    ],
    visitor: [
      "Visitor",
      "Visit each occurrence to transform its pitch. Lift bar 2 adds 12 semitones on the second pass.",
    ],
    edit: [
      "Command",
      "The player records each edit with its previous and next settings. A dictionary update produces the next take.",
    ],
    save: [
      "Memento",
      "Save a copy of the current settings. Recall it and use Undo to return to the mix you just left.",
    ],
  };
  const topic = select("topic");
  for (const [key, [title]] of Object.entries(topics)) topic.add(new Option(title, key));
  /** @param {string} key */
  function explain(key) {
    topic.value = key;
    el("about").textContent = topics[key][1];
    el("code").textContent = song.code[key];
    example();
  }
  topic.onchange = () => explain(topic.value);

  const original = Object.fromEntries(Object.entries(song.choices).map(([key, values]) => [key, values[0]]));
  let plan = original,
    version = 0,
    solo = false,
    selected = 0;
  /** @type {Plan|undefined} */
  let saved;
  /** @type {{before:Plan,after:Plan,name:string}[]} */
  const edits = [];
  let cursor = 0;
  /** @type {Mix} */
  let mix;
  const deck = transport(
    song,
    (bar) => ({ bar, patch: mix, solo, dry: false }),
    (bar) => 1 - bar,
    (on, message) => {
      el("play").textContent = on ? "Ⅱ Pause" : "▶ Play";
      if (message) el("message").textContent = message;
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Mix} */ (take.patch).bars[take.bar],
  );
  /** @type {HTMLButtonElement[]} */
  const pads = [];
  for (const [bar, { name: chord }] of song.bars.entries()) {
    const track = document.createElement("div");
    for (const text of [chord, "Bass", "Pad"]) {
      const label = document.createElement("b");
      label.textContent = text;
      track.append(label);
    }
    for (let i = 0; i < 8; i++) {
      const step = 8 * bar + i;
      const pad = document.createElement("button");
      pad.onclick = () => {
        selected = step;
        trace();
      };
      pads.push(pad);
      track.append(pad);
    }
    el("grid").append(track);
  }
  let shown = -1;
  function paint() {
    const { bar, slot, take } = deck.position();
    const step = bar * 8 + slot;
    if (shown === step && deck.playing()) return deck.draw(paint);
    shown = deck.playing() ? step : -1;
    el("position").textContent = "Bar " + (bar + 1) + " · " + slot;
    const active = /** @type {Mix} */ (take.patch);
    el("playing").textContent =
      active === mix ? "Take " + version : "Take " + active.version + " · edit queued";
    pads.forEach((pad, i) => pad.classList.toggle("now", deck.playing() && i === bar * 8 + slot));
    if (deck.playing()) deck.draw(paint);
  }
  function example() {
    const route = topic.value;
    const args = [plan.section, plan.pads, 1 + Math.floor(selected / 8)].map((value) =>
      JSON.stringify(value),
    );
    const parts = "parts = r.available(\n    " + args.join(", ") + "\n)\n";
    /** @type {Plan} */
    const calls = {
      section: parts + "tuple(parts)",
      score: 'r.interpret("' + plan.score + '")',
      reader: 'tape = r.walk(\n    "1.351.35",\n    "' + plan.reader + '",\n)\nlist(tape)',
      timing: "r.delayed(" + selected + ")",
      fill: 'r.arrange(\n    "1.351.35",\n    lambda end: "51",\n)',
      visitor: "notes = [(0, 42), (8, 39)]\nr.visit(notes, r.lift)",
      edit: 'r.command(\n    {"route": "Chain"},\n    {"route": "Observer"},\n)',
      save: 'r.remember(\n    {"route": "' + plan.route + '"},\n)',
    };
    el("try").textContent = ["reader", "fill", "visitor", "edit", "timing"].includes(route)
      ? "Try this Python example with sample inputs"
      : "Try this Python call with your selection";
    el("example").textContent =
      "import score.routing as r\n" + (calls[route] ?? parts + "r." + route.toLowerCase() + "(parts)");
  }
  function trace() {
    example();
    pads.forEach((pad, i) => pad.setAttribute("aria-pressed", String(i === selected)));
    el("path").textContent = pads[selected].title;
  }
  const routes = document.querySelectorAll("button[data-route]");
  function refresh() {
    shown = -1;
    for (const [name, value] of Object.entries(plan)) if (name !== "route") select(name).value = value;
    routes.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(btn.getAttribute("data-route") === plan.route)),
    );
    const { route, section, pads: subscription, score, fill, reader, visitor, timing } = plan;
    const voices = song.routes[[route, section, subscription].join("|")];
    const notes = song.phrases[[score, fill, reader, visitor, timing].join("|")];
    /** @type {Hit[][]} */
    const bars = [[], []];
    notes.forEach(([token, pitch, onset], i) => {
      const bar = Math.floor(i / 8);
      const cell = pads[i];
      const row = [token, "", ""];
      const paths = [];
      if (pitch !== null)
        for (const voice of voices[bar]) {
          const bass = voice === "bass";
          const key = pitch + (voice === "upper" ? 12 : 0);
          const [, name, l, r] = song.sounds[(bass ? "bass-" : "pad-") + key];
          bars[bar].push([(onset - bar * 8) * song.bars[bar].edges[1], name, l, r]);
          row[bass ? 1 : 2] = String(key);
          paths.push((bass ? "Bass " : "Pad ") + key);
        }
      cell.replaceChildren(
        ...row.map((value) => {
          const mark = document.createElement("span");
          mark.textContent = value || "·";
          mark.classList.toggle("on", !!value);
          return mark;
        }),
      );
      const reason =
        token === "×"
          ? "Reader skipped this step"
          : token === "."
            ? "Written rest"
            : "Degree " +
              token +
              " at " +
              Math.round((onset * song.bars[bar].edges[1] * 1000) / song.rate) +
              " ms → " +
              (paths.join(" + ") || "Rest");
      cell.title = "Step " + i + " · " + reason;
      cell.setAttribute("aria-label", cell.title);
    });
    mix = { bars, version, guitar: [], plucks: [], level: 0, attack: 0, branch: "if" };
    button("undo").disabled = !cursor;
    button("redo").disabled = cursor === edits.length;
    button("recall").disabled = !saved;
    button("solo").setAttribute("aria-pressed", String(solo));
    if (deck.playing()) deck.revise();
    else deck.seek(0);
    trace();
    paint();
  }

  /** @param {Plan} next @param {string} name @param {string} key */
  function change(next, name, key) {
    explain(key);
    if (Object.keys(plan).every((k) => next[k] === plan[k])) return;
    edits.splice(cursor);
    edits.push({ before: plan, after: next, name });
    if (edits.length > 32) edits.shift();
    cursor = edits.length;
    plan = next;
    version++;
    el("message").textContent = "Take " + version + " · " + name;
    refresh();
  }
  routes.forEach((btn) =>
    btn.addEventListener("click", () => {
      const route = btn.getAttribute("data-route") || "Chain";
      change({ ...plan, route }, route, route);
    }),
  );
  for (const [key, options] of Object.entries(song.choices)) {
    if (key === "route") continue;
    const field = select(key);
    for (const name of options) field.add(new Option(name));
    field.onchange = () =>
      change({ ...plan, [key]: field.value }, field.value, key === "pads" ? "section" : key);
  }
  /** @param {boolean} undo */
  function replay(undo) {
    cursor += undo ? -1 : 1;
    const edit = edits[undo ? cursor : cursor - 1];
    plan = undo ? edit.before : edit.after;
    version++;
    el("message").textContent = (undo ? "Undid " : "Replayed ") + edit.name;
    explain("edit");
    refresh();
  }
  button("undo").onclick = () => replay(true);
  button("redo").onclick = () => replay(false);
  button("original").onclick = () => change(original, "Original", "edit");
  button("save").onclick = () => {
    saved = { ...plan };
    explain("save");
    button("recall").disabled = false;
    el("message").textContent = "Saved take " + version + " in this tab.";
  };
  button("recall").onclick = () => {
    if (saved) change(saved, "Recalled snapshot", "save");
  };
  button("solo").onclick = () => {
    solo = !solo;
    refresh();
  };
  button("play").onclick = () => (deck.playing() ? deck.stop() : void deck.start());
  explain(plan.route);
  refresh();

  offerPhrase(() => deck.phrase(
    "Who gets the fill?",
    [plan.route, plan.section, plan.timing, plan.score, plan.visitor, solo ? "Solo" : "Full mix"].join(" · "),
  ), deck.stop);
})();
