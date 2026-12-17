(() => {
  /** @typedef {Bar & {section:number, frame:number, slots:number[], sounds:string[], plain:string[], sends:Hit[]}} Measure */
  /** @typedef {{title:string, start:number, cue:string, bass:string, groups:number[]}} Movement */
  /** @typedef {{title:string, revision:number, pulse:number, bpm:number, palette:string, bars:Measure[], loop:number[], sections:Movement[]}} Tape */
  /** @typedef {Patch & {slots:number[], mix:string, plain:boolean}} Part */
  /** @param {string} id */
  const get = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (get(id));
  /** @param {string} id */
  const input = (id) => /** @type {HTMLInputElement} */ (get(id));
  /** @param {string} id @param {string} text */
  function write(id, text) {
    if (get(id).textContent !== text) get(id).textContent = text;
  }
  /** @param {HTMLElement} control @param {boolean} value */
  const pressed = (control, value) => control.setAttribute("aria-pressed", String(value));
  /** @type {{rate:number, drive:number, bank:Score["bank"], rules:Score["rules"], tapes:Tape[]}} */
  const book = JSON.parse(get("data").textContent ?? "");
  /** @type {Map<number,number[]>[]} */
  const drafts = book.tapes.map(() => new Map());
  let selected = 0,
    first = 0,
    last = 0,
    generation = 0;
  let tape = book.tapes[0],
    edits = drafts[0];
  let loop = false,
    finish = false,
    plain = false;
  /** @type {ReturnType<typeof transport>} */
  let deck;
  /** @type {Part[]} */
  let parts;
  const coda = () => tape.bars.length - 1;
  /** @param {number} frame */
  function time(frame) {
    const seconds = Math.floor(frame / book.rate);
    return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
  }

  /** @param {number} i @returns {Part} */
  function part(i) {
    return {
      slots: edits.get(i) ?? tape.bars[i].slots,
      mix: input("mix").value,
      plain,
      guitar: [],
      plucks: [],
      branch: "if",
      attack: 0,
      level: 0,
    };
  }
  // Snapshot the selected hits and voice before scheduling. The previous bar
  // finishes with its own settings when a new answer or solo takes over.
  /** @param {Take} take @returns {Hit[]} */
  function events(take) {
    const bar = tape.bars[take.bar];
    const patch = /** @type {Part} */ (take.patch);
    if (take.bar === coda()) return bar.bed;
    if (patch.mix === "drums") return bar.drums;
    const result = patch.mix === "answer" ? [] : [...bar.bed, ...bar.drums];
    for (const i of patch.slots) {
      const key = patch.plain ? bar.plain[i] : bar.sounds[i];
      for (const [offset, , left, right] of bar.sends) result.push([bar.edges[i] + offset, key, left, right]);
    }
    return result;
  }
  /** @param {number} bar @param {number} direction */
  function adjacent(bar, direction) {
    const start = loop ? first : 0;
    const end = loop ? last : coda() - 1;
    if (direction < 0) return bar === start ? end : bar - 1;
    return bar === end ? (finish ? coda() : start) : bar + 1;
  }
  /** @param {boolean} running @param {string} [message] */
  function state(running, message) {
    if (message === PASS_COMPLETE) {
      finish = loop = false;
      markRoute();
    }
    document.body.classList.toggle("running", running);
    write("play", running ? "Ⅱ Pause" : message ? "▶ Resume" : "▶ Play");
    if (message === PASS_COMPLETE) write("play", "▶ Play");
    write("message", message || (running ? "Edits enter on the next available bar." : "Playback paused."));
    deck.draw(paint);
  }
  function paint() {
    const { bar, offset, slot, take } = deck.position();
    const measure = tape.bars[bar];
    const movement = tape.sections[measure.section];
    const ending = bar === coda();
    const total = tape.bars[coda()].frame;
    const elapsed = time(measure.frame + offset * book.rate);
    write("clock", ending ? "Ending" : elapsed + " / " + time(total));
    write("movement", ending ? "Closing chord" : movement.title);
    write("harmony", measure.name);
    write("cue", ending ? "The last notes ring out." : movement.cue);
    const meter = tape.pulse === 3 ? "6/8" : (measure.edges.length - 1) / 2 + "/4";
    write("meter", ending ? "Release" : meter + " · " + movement.groups.join(" + "));
    write("bass", "Bass · " + (ending ? "Round" : movement.bass));
    write("current", Math.min(bar + 1, coda()) + " / " + coda());
    if (!scrubbing) input("seek").value = String(Math.min(bar + 1, coda()));
    const lights = get("lights");
    if (lights.children.length !== measure.edges.length - 1)
      lights.replaceChildren(...measure.edges.slice(1).map(() => document.createElement("i")));
    const heard = /** @type {Part} */ (take.patch);
    Array.from(lights.children).forEach((light, i) => {
      light.classList.toggle("on", heard.slots.includes(i));
      light.classList.toggle("now", i === slot && deck.playing());
    });
    Array.from(get("form").children).forEach((key, i) =>
      pressed(/** @type {HTMLElement} */ (key), !ending && i === measure.section),
    );
    Array.from(get("pads").children).forEach((row, i) => {
      Array.from(row.children).forEach((key, j) =>
        key.classList.toggle("now", first + i === bar && j === slot && deck.playing()),
      );
    });
    if (deck.playing()) deck.draw(paint);
  }
  function markRoute() {
    pressed(button("end"), finish);
    pressed(button("loop"), loop);
    write(
      "loop",
      (loop ? "Leave loop · " : "Loop ") +
        (first === last ? "bar " + (first + 1) : "bars " + (first + 1) + "–" + (last + 1)),
    );
  }
  /** @param {number} i */
  function jump(i) {
    loop = false;
    markRoute();
    deck.seek(i);
    paint();
  }
  function remix() {
    parts = tape.bars.map((_, i) => part(i));
    pressed(button("plain"), plain);
    deck.revise();
    paint();
  }
  button("play").onclick = () => (deck.playing() ? deck.stop() : void deck.start());
  button("start").onclick = () => jump(0);
  let scrubbing = false;
  input("seek").oninput = () => {
    scrubbing = true;
    write("current", input("seek").value + " / " + coda());
  };
  input("seek").onchange = () => {
    scrubbing = false;
    jump(input("seek").valueAsNumber - 1);
  };
  input("mix").onchange = remix;
  button("plain").onclick = () => {
    plain = !plain;
    remix();
  };
  button("end").onclick = () => {
    finish = !finish;
    deck.revise();
    const { current, next } = deck.route();
    const final = loop ? last : coda() - 1;
    if (current === coda() || (current === final && next !== undefined && next !== adjacent(current, 1))) {
      finish = current === coda() || next === coda();
      write("message", finish
        ? "The closing chord is already cued. Choose a section to restart."
        : "The next pass is already cued. Pause now or choose Stop again in the next pass.");
    } else {
      write("message", finish ? "The closing chord follows this pass." : "The passage repeats.");
    }
    markRoute();
  };
  button("loop").onclick = () => {
    loop = !loop;
    markRoute();
    if (loop) deck.seek(first);
    else deck.revise();
    if (!deck.playing()) void deck.start();
  };

  /** @param {number[]} slots */
  const literal = (slots) => "(" + slots.join(", ") + (slots.length === 1 ? "," : "") + ")";
  /** @param {number} bar @param {number[]} slots */
  function change(bar, slots) {
    generation++;
    if (literal(slots) === literal(tape.bars[bar].slots)) edits.delete(bar);
    else edits.set(bar, slots);
    parts[bar] = part(bar);
    deck.revise();
    refresh();
  }
  function refresh() {
    const code = [];
    const rows = get("pads").children;
    for (let i = first; i <= last; i++) {
      const slots = parts[i].slots;
      code.push("answer[" + (i + 1) + "] = " + literal(slots));
      Array.from(rows[i - first].children).forEach((key, index) => {
        pressed(/** @type {HTMLElement} */ (key), slots.includes(index));
      });
    }
    write("code", code.join("\n"));
    button("restore").disabled = !Array.from(edits.keys()).some((i) => i >= first && i <= last);
    write(
      "status",
      edits.size
        ? "Edited bars · " +
            [...edits.keys()]
              .sort((a, b) => a - b)
              .map((i) => i + 1)
              .join(", ")
        : "Original score. Download edits as JSON to keep them after reloading.",
    );
    paint();
  }
  function selection() {
    if (!input("from").validity.valid || !Number.isInteger(input("from").valueAsNumber)) {
      input("from").value = String(first + 1);
      return;
    }
    first = input("from").valueAsNumber - 1;
    last = Math.min(first + Number(input("length").value) - 1, coda() - 1);
    const rows = [];
    for (let i = first; i <= last; i++) {
      const bar = tape.bars[i];
      const row = document.createElement("div");
      row.dataset.bar = String(i + 1);
      row.style.setProperty("--slots", String(bar.sounds.length));
      row.style.setProperty(
        "--compact",
        String(bar.sounds.length > 8 ? bar.sounds.length / 2 : bar.sounds.length),
      );
      row.setAttribute("role", "group");
      row.setAttribute("aria-label", "Bar " + (i + 1));
      bar.sounds.forEach((_, slot) => {
        const pad = document.createElement("button");
        pad.textContent = String(slot);
        pad.setAttribute("aria-label", "Bar " + (i + 1) + ", eighth " + slot);
        pad.onclick = () => {
          const next = new Set(parts[i].slots);
          if (!next.delete(slot)) next.add(slot);
          change(
            i,
            [...next].sort((a, b) => a - b),
          );
        };
        row.append(pad);
      });
      rows.push(row);
    }
    get("pads").replaceChildren(...rows);
    write("scope", tape.sections[tape.bars[first].section].title);
    write("restore", first === last ? "Restore bar" : "Restore passage");
    if (loop) deck.seek(first);
    markRoute();
    refresh();
  }
  input("from").onchange = input("length").onchange = selection;
  button("here").onclick = () => {
    input("from").value = String(Math.min(deck.position().bar + 1, coda()));
    selection();
  };
  for (const id of ["empty", "restore"])
    button(id).onclick = () => {
      for (let i = first; i <= last; i++) change(i, id === "empty" ? [] : tape.bars[i].slots);
    };

  // A file contains only bar numbers and eighths for the selected edition.
  const schema = "code-to-score/soundscapes-1";
  button("save").onclick = () => {
    const data = JSON.stringify({ schema, title: tape.title, revision: tape.revision, bars: [...edits] });
    const a = document.createElement("a");
    a.download = tape.title + ".json";
    a.href = URL.createObjectURL(new Blob([data], { type: "application/json" }));
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  button("open").onclick = () => {
    input("file").value = "";
    input("file").click();
  };
  input("file").onchange = async () => {
    const file = input("file").files?.[0];
    if (!file) return;
    const ticket = ++generation;
    try {
      if (file.size > 16384) throw Error();
      const data = JSON.parse(await file.text());
      if (ticket !== generation) return;
      if (
        data.schema !== schema ||
        data.title !== tape.title ||
        data.revision !== tape.revision ||
        !Array.isArray(data.bars) ||
        data.bars.length > coda()
      )
        throw Error();
      /** @type {Map<number,number[]>} */
      const opened = new Map();
      for (const entry of data.bars) {
        if (!Array.isArray(entry) || entry.length !== 2) throw Error();
        const [i, slots] = entry;
        if (
          !Number.isInteger(i) ||
          i < 0 ||
          i >= coda() ||
          opened.has(i) ||
          !Array.isArray(slots) ||
          slots.length > tape.bars[i].sounds.length ||
          !slots.every(
            (n, j) =>
              Number.isInteger(n) && n >= 0 && n < tape.bars[i].sounds.length && (!j || n > slots[j - 1]),
          )
        )
          throw Error();
        opened.set(i, slots);
      }
      if (edits.size && !confirm("Replace this tape’s current edits with the saved take?")) return;
      drafts[selected] = edits = opened;
      remix();
      refresh();
      write("message", "Opened " + tape.title + " from the saved take.");
    } catch {
      if (ticket === generation) write("message", "Your current notes are still open. Choose an edits JSON file saved from this version of the tape.");
    }
  };

  /** @param {number} i */
  function load(i) {
    const resume = deck?.playing();
    deck?.dispose();
    generation++;
    tape = book.tapes[i];
    selected = i;
    edits = drafts[i];
    loop = finish = plain = scrubbing = false;
    input("mix").value = "all";
    input("from").max = input("seek").max = String(coda());
    input("from").value = String(tape.loop[0]);
    input("length").value = String(tape.loop[1] - tape.loop[0] + 1);
    parts = tape.bars.map((_, bar) => part(bar));
    /** @type {Score} */
    const audio = {
      rate: book.rate,
      drive: book.drive,
      bank: book.bank,
      bars: tape.bars,
      rules: book.rules,
      patterns: [],
      gains: { guitar: [], pluck: [] },
      meter: tape.pulse === 3 ? [6, 8] : [tape.bars[0].sounds.length / 2, 4],
      form: tape.sections.map((s) => [s.start + 1, s.title]),
    };
    deck = transport(
      audio,
      (bar) => ({ bar, patch: parts[bar], dry: true, solo: false }),
      adjacent,
      state,
      0,
      events,
      coda(),
    );
    write("title", tape.title);
    write("tempo", tape.pulse === 3 ? "Dotted quarter = " + tape.bpm : "Quarter = " + tape.bpm);
    keys.forEach((key, index) => pressed(key, index === i));
    get("form").replaceChildren(
      ...tape.sections.map((movement) => {
        const key = document.createElement("button");
        key.textContent = movement.start + 1 + " · " + movement.title;
        key.onclick = () => jump(movement.start);
        return key;
      }),
    );
    pressed(button("plain"), plain);
    selection();
    if (resume) void deck.start();
    else {
      state(false);
      write("message", "Press Play for the full tape or loop the selected bars.");
    }
  }
  const keys = book.tapes.map((album, i) => {
    const key = document.createElement("button");
    key.className = "cassette";
    const title = document.createElement("b");
    const reel = document.createElement("i");
    const info = document.createElement("span");
    title.textContent = album.title;
    info.textContent = album.palette + " · " + time(album.bars[album.bars.length - 1].frame);
    key.append(title, reel, info);
    key.onclick = () => {
      if (i !== selected) load(i);
    };
    get("shelf").append(key);
    return key;
  });
  load(0);

  offerPhrase(() => deck.phrase(
    tape.title + (first === last ? " · bar " + (first + 1) : ` · bars ${first + 1}–${last + 1}`),
    [plain ? "Plain answer" : tape.palette, input("mix").value,
      (tape.pulse === 3 ? "Dotted quarter" : "Quarter") + " = " + tape.bpm].join(" · "),
    first, last - first + 1,
  ), () => deck.stop());
})();
