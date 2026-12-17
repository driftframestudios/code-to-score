(() => {
  /** @typedef {Patch & {bars: Hit[][], name:string, played:Passage}} Arrangement */
  /** @param {string} id */
  function get(id) {
    return /** @type {HTMLElement} */ (document.getElementById(id));
  }
  /** @param {string} id */
  function select(id) {
    return /** @type {HTMLSelectElement} */ (get(id));
  }
  /** @param {string} id */
  function button(id) {
    return /** @type {HTMLButtonElement} */ (get(id));
  }
  /** @param {Element} el @param {boolean} state */
  function pressed(el, state) {
    el.setAttribute("aria-pressed", String(state));
  }
  /** @type {Score & NoteLibrary & {recipes: Record<string,Record<string,Record<string,Passage>>>, sources:Record<string,string>, sounds:Record<string,Hit[]>}} */
  const song = JSON.parse(get("data").textContent ?? "");
  const motif = select("motif"),
    note = select("note");
  const patterns = document.querySelectorAll("button[data-op]");
  /** @type {Record<string,[string,string]>} */
  const lessons = {
    "": [
      "What should the answer do?",
      "Choose a colored pattern above. Python supplies a second part. Try another setting, then keep the version you prefer.",
    ],
    Composite: [
      "Set the order",
      "Sequence joins the guitar and glass end to end. Parallel stacks both in bar 1. The backing continues through bar 2.",
    ],
    Visitor: [
      "Transpose the answer",
      "The Visitor pattern checks both parts and shifts only the answer. An octave down subtracts 12 from each MIDI pitch. A fifth up adds 7.",
    ],
    Factory: [
      "Build a voice",
      "A factory makes a sound and its envelope together. Glass rings into an echo. Guitar has a dry attack. Keys swell more slowly. The written pitches stay the same.",
    ],
    heapq: [
      "Break the tie",
      "At 2.75 s, the echo switch and snare share a time. Python uses their insertion order. Hit first leaves that snare dry. The hit at 3.75 s gets echo either way.",
    ],
  };
  /** @type {Plan} */
  let kept = { motif: motif.value, copy: null, op: "", option: "", pins: {}, changes: {} };
  let draft = kept,
    useNew = false,
    solo = false;
  /** @type {{plan:Plan, useNew:boolean}[]} */
  const history = [];
  /** @type {Plan[]} */
  const commits = [];
  /** @type {number[]} */
  let clashes = [];
  /** @type {Arrangement} */
  let patch;
  /** @param {Cell} sound */
  function label(sound) {
    if (!sound) return "Rest";
    if (sound === "dry" || sound === "echo") return "Snare · " + sound;
    return sound.replace("-", " · MIDI ");
  }
  /** @param {number} step */
  const at = (step) => "bar " + (1 + Math.floor(step / 8)) + ", eighth " + (step % 8);
  for (const key of ["glass-73", "glass-66", "glass-70", "glass-75", "glass-78", "dry", "echo", ""]) {
    const name = key.includes("-")
      ? key.replace("glass-", "Glass ")
      : key === "dry"
        ? "Dry snare"
        : key === "echo"
          ? "Echo snare"
          : "Rest";
    note.add(new Option(name, key));
  }

  // The two rows stay in place so that keyboard focus survives a new take.
  /** @type {HTMLElement[][]} */
  const pads = [[], []];
  for (let bar = 0; bar < 2; bar++) {
    const track = document.createElement("div");
    track.className = "track";
    const title = document.createElement("div");
    title.className = "bar-name";
    title.textContent = "Bar " + (bar + 1) + " · " + song.bars[bar].name;
    const names = document.createElement("em");
    names.textContent = " Guitar / Answer";
    title.append(names);
    track.append(title);
    for (const row of [0, 1]) {
      for (let slot = 0; slot < 8; slot++) {
        const step = 8 * bar + slot;
        const cell = document.createElement("button");
        cell.className = "pad";
        cell.onclick = () => {
          if (!editor.choose(row, step)) pin(step);
        };
        track.append(cell);
        pads[row].push(cell);
      }
    }
    get("score").append(track);
  }

  let revision = 0;
  /** @param {Record<string,number>} values */
  function preview(values) {
    update({ changes: { ...draft.changes, ...values } }, useNew);
  }
  const editor = noteEditor(song, pads, preview);
  const showExchange = pitchExchange(song, preview);

  /** @returns {Passage} */
  function generated(plan = draft) {
    const { motif, copy, op, option } = plan;
    if (!op)
      return { call: song.recipes[motif].Composite.Sequence.call, answer: Array(16).fill(null), steps: 8 };
    const result = song.recipes[motif][op][option];
    const answer = copy ? song.recipes[copy][op][option].answer : result.answer;
    return { ...result, answer };
  }

  /** @param {Passage} original */
  function merge(original) {
    clashes = [];
    const answer = original.answer.map((cell, step) => {
      const pin = draft.pins[step];
      if (!pin) return cell;
      if (pin.origin !== cell && pin.note !== cell) {
        clashes.push(step);
        if (useNew) return cell;
      }
      return pin.note;
    });
    return { ...original, answer };
  }

  /** @param {number} step */
  function pin(step) {
    const pins = { ...draft.pins };
    const sound = note.value || null;
    if (pins[step]?.note === sound) delete pins[step];
    else pins[step] = { note: sound, origin: generated().answer[step] };
    const changes = { ...draft.changes };
    delete changes["answer/pin." + step];
    update({ pins, changes });
  }
  /** @param {Partial<Plan>} changes @param {boolean} [latest] */
  function update(changes, latest = false) {
    history.push({ plan: draft, useNew });
    if (history.length > 64) history.shift();
    draft = { ...draft, ...changes };
    useNew = latest;
    refresh();
  }

  /** @param {Passage} row @returns {Arrangement} */
  function arrange(row) {
    /** @type {Hit[][]} */
    const bars = [[], []];
    for (const lane of [row.call, row.answer]) {
      lane.forEach((sound, step) => {
        if (!sound) return;
        const bar = Math.floor(step / 8);
        const start = song.bars[bar].edges[step % 8];
        for (const [offset, key, left, right] of song.sounds[sound]) {
          bars[bar].push([start + offset, key, left, right]);
        }
      });
    }
    return {
      bars,
      played: row,
      name: (draft.option || "Guitar") + " · r" + revision,
      guitar: [],
      plucks: [],
      attack: 0,
      level: 0,
      branch: "if",
    };
  }

  const deck = transport(
    song,
    (bar) => ({ bar, patch, dry: false, solo }),
    (bar) => 1 - bar,
    (running, message) => {
      get("play").textContent = running ? "Ⅱ Pause" : "▶ Play";
      get("message").textContent =
        message || (running ? "Edits enter on the next available bar." : "Playback paused.");
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Arrangement} */ (take.patch).bars[take.bar],
  );

  function paint() {
    const { bar, slot, take } = deck.position();
    const where = "Bar " + (bar + 1) + " · " + slot;
    if (get("position").textContent !== where) get("position").textContent = where;
    const queued = take.patch !== patch || take.solo !== solo;
    const state = queued
      ? "Playing " + /** @type {Arrangement} */ (take.patch).name + " · edit queued"
      : draft === kept
        ? "Kept"
        : "Preview";
    if (get("state").textContent !== state) get("state").textContent = state;
    for (const row of pads)
      row.forEach((el, index) => el.classList.toggle("now", deck.playing() && index === bar * 8 + slot));
    if (deck.playing()) deck.draw(paint);
  }

  /** @param {Passage} original @param {Passage} passage */
  function showPython(original, passage) {
    const { op, option, motif, copy } = draft;
    get("input").textContent = op
      ? 'from score.patterns import build\npart = build(\n    "' +
        motif +
        '", "' +
        op +
        '",\n    "' +
        option +
        '"' +
        (copy ? ',\n    answer_motif="' + copy + '"' : "") +
        "\n)"
      : 'from score.motifs import pick\ncall = pick("' + motif + '")\nanswer = ()';
    const entries = original.answer.flatMap((sound, index) => (sound ? [index] : []));
    const starts = op ? entries : original.call.flatMap((sound, i) => (sound ? [i] : []));
    get("generated").textContent = (op ? "Answer" : "Guitar") + " · steps from zero · " + starts.join(", ");
    get("implementation").hidden = !op;
    get("code").textContent = song.sources[op] ?? "";
    get("span").textContent = "Pattern · " + original.steps + " eighths";
    get("events").replaceChildren();
    for (const [index, event] of original.call.entries()) {
      for (const [name, src, played] of [
        ["Guitar", event, passage.call[index]],
        ["Answer", original.answer[index], passage.answer[index]],
      ]) {
        if (!src && !played) continue;
        const line = document.createElement("p");
        line.textContent =
          name + " · " + at(index) + " · " + label(src) + (played !== src ? " → " + label(played) : "");
        get("events").append(line);
      }
    }
  }

  function refresh(changed = true) {
    if (changed) revision++;
    const original = generated();
    const merged = merge(original);
    const { op, option, copy, pins, changes } = draft;
    const pinned = new Set(
      Object.keys(pins)
        .map(Number)
        .filter((i) => !(useNew && clashes.includes(i))),
    );
    const { notes, played: passage } = traceNotes(draft, merged, pinned, song, revision);
    patch = arrange(passage);
    motif.value = draft.motif;
    get("name").textContent = op ? op + " · " + option : "Choose a pattern to add a part";
    patterns.forEach((el) => pressed(el, el.getAttribute("data-op") === op));
    const [job, description] = lessons[op];
    get("job").textContent = job;
    get("listen").textContent = description;
    if (draft !== kept)
      get("message").textContent = deck.playing()
        ? "Changes enter on the next available bar."
        : "Press Play to compare the two bars.";
    const settings = get("settings");
    if (settings.dataset.op !== op) {
      settings.dataset.op = op;
      settings.replaceChildren();
      for (const key of Object.keys(song.recipes[draft.motif][op] ?? {})) {
        const btn = document.createElement("button");
        btn.textContent = key;
        btn.onclick = () => update({ option: key });
        settings.append(btn);
      }
    }
    for (const btn of settings.children)
      pressed(/** @type {HTMLElement} */ (btn), btn.textContent === option);
    get("reference").hidden = !op || op === "heapq";
    get("link").textContent = copy ? "Link answer" : "Detach answer";
    get("relation").textContent = copy
      ? "The answer keeps " + copy + ". Change the guitar motif to hear them diverge."
      : "Both parts follow the guitar motif. Detach the answer to freeze its input. The notes stay the same until the motif changes.";
    get("conflict").hidden = !clashes.length;
    get("overlap").textContent = "Choose which notes to keep at " + clashes.map(at).join(" · ") + ".";
    pressed(get("new"), useNew);
    pressed(get("mine"), !useNew);
    [passage.call, passage.answer].forEach((row, lane) => {
      row.forEach((sound, i) => {
        const pad = pads[lane][i];
        const pitch = Number(sound?.split("-")[1]);
        pad.textContent = sound ? (pitch ? String(pitch) : sound === "echo" ? "E" : "D") : "·";
        const title = (lane ? "Answer" : "Guitar") + " · " + at(i) + " · " + label(sound);
        pad.setAttribute("aria-label", title);
        pad.title = title;
        pad.classList.toggle("full", !!sound);
        pad.style.setProperty(
          "--height",
          sound ? (pitch ? Math.round((pitch - 42) * 0.44 + 5) : 19) + "px" : "3px",
        );
        if (lane) pad.classList.toggle("pinned", pinned.has(i));
      });
    });
    save.disabled = draft !== kept || kept === written;
    recall.disabled = draft !== kept || !available;
    if (changed) replace.hidden = true;
    button("keep").disabled = button("discard").disabled = draft === kept;
    button("undo").disabled = !history.length && !commits.length;
    button("clear").disabled = !Object.keys(pins).length && !Object.keys(changes).length;
    editor.refresh(notes, !!copy);
    showExchange(notes, revision);
    pressed(get("solo"), solo);
    showPython(original, passage);
    if (deck.playing()) deck.revise();
    else deck.seek(0);
    paint();
  }

  motif.onchange = () => update({ motif: motif.value });
  patterns.forEach((el) =>
    el.addEventListener("click", () => {
      const op = el.getAttribute("data-op") ?? "";
      if (draft.op !== op)
        update({
          op,
          option: Object.keys(song.recipes[draft.motif][op])[0],
          copy: op === "heapq" ? null : draft.copy,
        });
    }),
  );
  button("link").onclick = () => update({ copy: draft.copy ? null : draft.motif });
  button("clear").onclick = () => update({ pins: {}, changes: {} });
  button("solo").onclick = () => {
    solo = !solo;
    refresh(false);
  };
  button("mine").onclick = () => {
    useNew = false;
    refresh();
  };
  button("new").onclick = () => {
    useNew = true;
    refresh();
  };
  button("keep").onclick = () => {
    const pins = { ...draft.pins },
      changes = { ...draft.changes },
      original = generated();
    for (const id of Object.keys(pins)) {
      const i = Number(id);
      if (useNew && clashes.includes(i)) {
        delete pins[i];
        delete changes["answer/pin." + i];
      } else pins[i] = { ...pins[i], origin: original.answer[i] };
    }
    commits.push(kept);
    if (commits.length > 64) commits.shift();
    kept = draft = { ...draft, pins, changes };
    history.length = 0;
    useNew = false;
    refresh();
    get("message").textContent = "Kept in this tab. Undo restores the previous take.";
  };
  button("discard").onclick = () => {
    draft = kept;
    history.length = 0;
    useNew = false;
    refresh();
    get("message").textContent = "Restored the kept take.";
  };
  button("undo").onclick = () => {
    const previous = history.pop();
    if (previous) draft = previous.plan;
    else kept = draft = commits.pop() ?? kept;
    get("message").textContent = "Restored the previous take.";
    useNew = previous?.useNew ?? false;
    refresh();
  };
  button("play").onclick = () => (deck.playing() ? deck.stop() : void deck.start());
  button("restart").onclick = () => {
    deck.seek(0);
    paint();
  };

  // A saved pattern is a small set of choices. Derive legal edits from the
  // same occurrences as the player, including motifs currently out of view.
  const written = kept;
  const slot = "code-to-score/pattern";
  const lifetime = 24 * 60 * 60 * 1000;
  const pinSounds = new Set(Array.from(note.options, (option) => option.value || null));
  /** @type {Map<string,string>} */
  const sources = new Map();
  for (const motif of Object.keys(song.recipes)) {
    for (const op of ["Composite", "heapq"]) {
      const option = Object.keys(song.recipes[motif][op])[0];
      const plan = { ...written, motif, op, option };
      for (const n of traceNotes(plan, generated(plan), new Set(), song, 0).notes)
        sources.set(n.id, n.source);
    }
  }

  /** @param {Plan} plan @param {number} expires */
  function snapshot(plan, expires) {
    const { motif, copy, op, option, pins, changes } = plan;
    const cells = Object.entries(pins).map(([step, pin]) => [Number(step), pin.note]);
    return JSON.stringify([1, expires, motif, copy, op, option, cells, Object.entries(changes)]);
  }

  /** @param {string} raw */
  function decode(raw) {
    if (raw.length > 4096) return;
    try {
      const [version, expires, motif, copy, op, option, pins, edits] = JSON.parse(raw);
      const known = (/** @type {unknown} */ value) =>
        typeof value === "string" && Object.hasOwn(song.recipes, value);
      if (
        version !== 1 ||
        !Number.isSafeInteger(expires) ||
        expires <= 0 ||
        expires > Date.now() + lifetime ||
        !known(motif) ||
        typeof op !== "string" ||
        typeof option !== "string" ||
        !Array.isArray(pins) ||
        !Array.isArray(edits)
      )
        return;
      if (copy !== null && (!known(copy) || !op || op === "heapq")) return;
      const recipes = song.recipes[motif];
      if (op ? !Object.hasOwn(recipes, op) || !Object.hasOwn(recipes[op], option) : option !== "") return;
      /** @type {Plan} */
      const plan = { motif, copy, op, option, pins: {}, changes: {} };
      const { answer } = generated(plan);
      const allowed = new Map(sources);
      for (const [step, sound] of pins) {
        if (!Number.isInteger(step) || step < 0 || step >= answer.length || !pinSounds.has(sound)) return;
        // Keep resolves every overlap against this exact generated row.
        plan.pins[step] = { note: sound, origin: answer[step] };
        if (sound) allowed.set("answer/pin." + step, sound);
      }
      for (const [id, value] of edits) {
        const source = allowed.get(id);
        if (!source || !song.edits[source].some((choice) => choice.value === value)) return;
        plan.changes[id] = value;
      }
      // Reject extra fields, duplicate positions and ambiguous spellings.
      if (snapshot(plan, expires) === raw) return { plan, expires };
    } catch {
      return;
    }
  }

  const save = button("save-pattern"),
    recall = button("open-pattern"),
    forget = button("forget-pattern");
  const status = get("saved-pattern"),
    replace = get("replace-pattern");
  /** @type {string|null} */
  let shown = null;
  let available = false;

  /** @param {"check"|"save"|"replace"|"open"|"forget"} [action] */
  function saved(action = "check") {
    const replacing = !replace.hidden;
    replace.hidden = true;
    /** @type {Plan | undefined} */
    let preview;
    try {
      const raw = localStorage.getItem(slot);
      const changed = raw !== shown;
      shown = raw;
      const entry = raw === null ? undefined : decode(raw);
      const expired = entry && entry.expires <= Date.now();
      const fresh = action === "save" && (raw === null || expired);
      const confirmed = action === "replace" && replacing && !changed;
      if (!save.disabled && (fresh || confirmed)) {
        const text = snapshot(kept, Date.now() + lifetime);
        localStorage.setItem(slot, text);
        return saved();
      }
      if (expired || (action === "forget" && !changed)) {
        localStorage.removeItem(slot);
        shown = null;
        status.textContent = expired ? "The saved take expired." : "Saved copy removed.";
      } else if (entry) {
        const { plan, expires } = entry;
        status.textContent =
          "Saved · " +
          plan.motif +
          " · " +
          (plan.option || "Guitar") +
          " · Expires " +
          new Date(expires).toLocaleString();
        if (action === "open" && !changed && draft === kept) preview = plan;
      } else {
        status.textContent =
          raw === null
            ? "Save a pattern for your next visit."
            : "This copy needs a different score or a fresh save.";
      }
      if (action === "save" && !save.disabled && shown !== null) replace.hidden = false;
      available = !!entry && shown !== null;
      recall.disabled = draft !== kept || !available;
      forget.disabled = shown === null;
    } catch {
      if (action !== "check") saved();
      else {
        available = false;
        recall.disabled = forget.disabled = true;
      }
      if (!recall.disabled) status.textContent += " · The browser declined the change.";
      else status.textContent = "Browser storage unavailable. You can still edit and play this take.";
    }
    if (preview) {
      update(preview);
      get("message").textContent = "Previewing the saved pattern. Choose Keep in this tab to use it or Discard preview to return to your take.";
    }
  }

  save.onclick = () => saved("save");
  recall.onclick = () => saved("open");
  forget.onclick = () => saved("forget");
  button("replace-saved").onclick = () => saved("replace");
  button("cancel-save").onclick = () => saved();
  window.addEventListener("storage", (event) => {
    if (event.key === slot || event.key === null) saved();
  });
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) saved();
  });
  refresh(false);
  saved();

  offerPhrase(() => deck.phrase(
    "Pattern studio",
    [draft.motif, draft.op, patch.name, solo ? "Solo" : "Full mix"].filter(Boolean).join(" · "),
  ), deck.stop, () => [
    ...barGuides("Guitar", patch.played.call),
    ...barGuides("Answer", patch.played.answer),
  ]);
})();

/** Pass a snapshot to a musician's own interpreter. Only the answer's pitches can return.
 * @param {NoteLibrary} library
 * @param {(changes:Record<string,number>)=>void} preview
 */
function pitchExchange(library, preview) {
  const schema = "pattern-pitches/1";
  const snapshot = /** @type {HTMLButtonElement} */ (document.getElementById("snapshot"));
  const audition = /** @type {HTMLButtonElement} */ (document.getElementById("audition"));
  const field = /** @type {HTMLTextAreaElement} */ (document.getElementById("proposal"));
  const report = /** @type {HTMLElement} */ (document.getElementById("pitch-diff"));
  let revision = 0,
    digest = "",
    session = "";
  /** @type {Trace[]} */
  let pitched = [];
  /** @type {Trace[]} */
  let answer = [];

  /** @param {number} lane */
  const line = (lane) =>
    pitched
      .filter((n) => n.lane === lane)
      .map((n) => {
        const [voice, base] = n.source.split("-");
        return [n.step, voice, Number(base), Number(base) + n.current.value];
      });

  snapshot.onclick = async () => {
    const base = revision;
    snapshot.disabled = true;
    try {
      session ||= crypto.getRandomValues(new Uint32Array(4)).join("-");
      const bytes = new TextEncoder().encode(JSON.stringify([schema, base, session, line(0), line(1)]));
      const hash = await crypto.subtle.digest("SHA-256", bytes);
      if (revision !== base) return;
      digest = Array.from(new Uint8Array(hash), (b) => b.toString(16).padStart(2, "0")).join("");
      const link = document.createElement("a");
      link.download = "notes-r" + base + ".json";
      link.href = URL.createObjectURL(new Blob([bytes], { type: "application/json" }));
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      inspect();
    } catch {
      report.textContent = "Open the local player in a browser with Web Crypto and file downloads.";
    } finally {
      snapshot.disabled = !answer.length;
    }
  };

  /** @param {string} message */
  function explain(message) {
    report.textContent = message;
    return null;
  }

  function inspect() {
    audition.disabled = true;
    const format = "Paste the single line printed by take.propose, up to 256 characters.";
    if (field.value.length > 256) return explain(format);
    if (!field.value.trim())
      return explain(
        !answer.length
          ? "Choose Composite, Visitor or Factory to add a pitched answer."
          : "Revision " +
              revision +
              " · Return one pitch for each answer note. Guitar and timing stay fixed.",
      );
    let data;
    try {
      data = JSON.parse(field.value);
    } catch {
      return explain(format);
    }
    if (!Array.isArray(data) || data.length !== 4 || data[0] !== schema) return explain(format);
    if (JSON.stringify(data) !== field.value.trim()) return explain(format);
    const [, base, hash, pitches] = data;
    if (!Number.isSafeInteger(base) || base < 0 || typeof hash !== "string" || !Array.isArray(pitches))
      return explain(format);
    if (!digest || digest !== hash || revision !== base)
      return explain(
        "Draft from revision " +
          base +
          " belongs to a different snapshot. Download this tab’s notes and run the edit again.",
      );
    if (pitches.length !== answer.length) return explain("Return one pitch per answer note.");
    /** @type {Record<string,number>} */
    const changes = {};
    const summary = [];
    for (const [index, note] of answer.entries()) {
      const pitch = pitches[index];
      const basePitch = Number(note.source.split("-")[1]);
      if (!Number.isInteger(pitch)) return explain(format);
      const delta = pitch - basePitch;
      if (!library.edits[note.source].some((c) => c.value === delta))
        return explain("Step " + note.step + " needs a MIDI pitch within an octave of " + basePitch + ".");
      if (delta === note.current.value) continue;
      changes[note.id] = delta;
      summary.push("Step " + note.step + " · " + (basePitch + note.current.value) + " → " + pitch);
    }
    if (!summary.length) return explain("These pitches already match the answer.");
    report.textContent = "Revision " + base + " · Answer only\n" + summary.join("\n");
    audition.disabled = false;
    return changes;
  }

  field.oninput = inspect;
  audition.onclick = () => {
    const changes = inspect();
    if (!changes) return;
    preview(changes);
    report.textContent = "Preview ready. Keep accepts the pitches. Undo restores the previous answer.";
  };
  document.getElementById("clear-proposal")?.addEventListener("click", () => {
    field.value = "";
    inspect();
    field.focus();
  });

  /** @param {Trace[]} notes @param {number} current */
  return function refresh(notes, current) {
    if (revision !== current) digest = "";
    revision = current;
    pitched = notes.filter((n) => n.source.includes("-"));
    answer = pitched.filter((n) => n.lane === 1);
    snapshot.disabled = !answer.length;
    snapshot.textContent = "Download notes · r" + current;
    const recipe = /** @type {HTMLElement} */ (document.getElementById("recipe"));
    recipe.textContent = [
      "from score import exchange",
      "take = exchange.load(",
      '    "~/Downloads/"',
      '    "notes-r' + current + '.json"',
      ")",
      "line = take.pitches[::-1]",
      "print(take.propose(line))",
    ].join("\n");
    inspect();
  };
}
