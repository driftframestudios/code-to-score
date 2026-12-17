(() => {
  /** @typedef {{slots:number[],origin:string}} Cell */
  /** @typedef {{chords:number[],rows:Cell[][]}} Piece */
  /** @typedef {Patch & {events:Hit[][],title:string}} Mix */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {string} id @param {string[]} labels */
  function fill(id, labels) {
    for (const label of labels) select(id).add(new Option(label));
  }
  /** @param {string} msg */
  function tell(msg) {
    el("notice").textContent = msg;
  }
  /** @type {Score & {local:boolean,parts:string[],sections:string[],chords:string[],references:Record<string,number[]>,recipes:Record<string,number[][][]>,briefs:Record<string,string[]>,density:Record<string,string[]>,palette:Hit[][][]}} */
  const song = JSON.parse(el("data").textContent ?? "");
  const { parts, sections, chords, briefs, references } = song;
  const indices = Array.from({ length: 8 }, (_, i) => i);
  const local = /** @type {HTMLInputElement} */ (el("local"));
  const words = /** @type {HTMLTextAreaElement} */ (el("words"));
  const start = select("first"),
    end = select("last"),
    scope = select("scope"),
    ref = select("reference");
  const locks = parts.map(() => document.createElement("input"));
  const glass = parts.indexOf("Answer");
  fill("scope", ["All editable tracks", ...parts]);
  for (const title of Object.keys(briefs)) select("intent").add(new Option(title.split(",")[0], title));
  fill("chord", chords);
  for (const id of ["first", "last"])
    fill(
      id,
      indices.map((i) => String(i + 1)),
    );
  end.selectedIndex = 7;
  ref.add(new Option("New variation", ""));
  for (const [id, slots] of Object.entries(references))
    ref.add(new Option("Window Seat " + id.split("-")[1] + " · " + slots.join(" "), id));
  el("model").hidden = !song.local;
  if (song.local)
    proposals.disclose(
      "ask",
      "Cloudflare AI uses your instructions, chords, rhythm and track settings to suggest a rhythm for the bars you choose. Listen before you keep it.",
    );
  if (proposals.hosted) {
    el("instructions").textContent = "Instructions for Cloudflare AI";
    button("write").setAttribute("aria-describedby", "ai-scope");
    el("notice").textContent = "Choose a direction and press Write preview, or tap a bar to add notes. Your edits stay in this tab.";
  }
  words.value = select("intent").value;

  /** @type {Piece} */
  let kept = {
    chords: indices.map((i) => i % 4),
    rows: parts.map(() => indices.map(() => ({ slots: [], origin: "Empty" }))),
  };
  let draft = structuredClone(kept);
  /** @type {Piece[]} */
  const history = [];
  let track = 0,
    bar = 0,
    rev = 0,
    preview = true,
    dry = false;
  /** @type {AbortController|null} */
  let pending = null;

  /** @param {Piece} piece @param {number} row @param {number} i */
  function attacks(piece, row, i) {
    const tones = song.palette[piece.chords[i]];
    return piece.rows[row][i].slots.map((slot, n) => {
      const [, key, l, r] = tones[row === glass ? n : slot][row];
      return /** @type {Hit} */ ([song.bars[i].edges[slot], key, l, r]);
    });
  }
  /** @returns {Mix} */
  function compile() {
    const piece = preview ? draft : kept;
    const events = indices.map((i) =>
      parts.flatMap((_, r) => {
        const hits = attacks(piece, r, i);
        if (r !== glass || dry) return hits;
        return hits.flatMap(
          ([at, key, l, right]) =>
            /** @type {Hit[]} */ ([
              [at, key, l, right],
              [at + 18000, key, right * 0.32, l * 0.17],
            ]),
        );
      }),
    );
    return {
      events,
      title: preview ? "Preview" : "Kept",
      branch: "if",
      attack: 0,
      level: 0,
      plucks: [],
      guitar: [],
    };
  }
  let mix = compile();
  const player = transport(
    song,
    (i) => ({ bar: i, patch: mix, solo: false, dry: false }),
    (i, direction) => (i + direction + 8) % 8,
    (active, message) => {
      button("play").textContent = active ? "Pause" : "Play";
      if (message) tell(message);
      paint();
    },
    0,
    (take) => /** @type {Mix} */ (take.patch).events[take.bar],
  );
  function refresh() {
    mix = compile();
    if (player.playing()) player.revise();
    else player.seek(player.position().bar);
    display();
  }
  /** @param {number} i */
  function play(i) {
    player.seek(i);
    if (!player.playing()) void player.start();
  }
  button("play").onclick = () => (player.playing() ? player.stop() : void player.start());
  button("rewind").onclick = () => play(0);
  button("listen").onclick = () => play(bar);
  button("plain").onclick = () => {
    dry = !dry;
    refresh();
  };
  button("preview").onclick = () => {
    preview = true;
    refresh();
  };
  button("saved").onclick = () => {
    preview = false;
    refresh();
  };

  function invalidate() {
    if (!pending) return;
    pending.abort();
    pending = null;
    tell("The selection or score changed. Write again to review a fresh preview.");
  }
  function scopeRows() {
    return parts
      .map((_, i) => i)
      .filter((i) => !locks[i].checked && (!scope.selectedIndex || i === scope.selectedIndex - 1));
  }
  function focusRange() {
    invalidate();
    bar = start.selectedIndex;
    if (scope.selectedIndex) track = scope.selectedIndex - 1;
    else track = scopeRows()[0] ?? 0;
    display();
  }
  start.onchange = () => {
    if (start.selectedIndex > end.selectedIndex) end.selectedIndex = start.selectedIndex;
    focusRange();
  };
  end.onchange = () => {
    if (end.selectedIndex < start.selectedIndex) start.selectedIndex = end.selectedIndex;
    focusRange();
  };
  scope.onchange = focusRange;
  local.onchange = () => {
    el("prompt").hidden = !local.checked;
    invalidate();
    display();
  };
  select("intent").onchange = () => {
    words.value = select("intent").value;
    invalidate();
    display();
  };
  words.oninput = ref.onchange = () => {
    invalidate();
    display();
  };

  async function write() {
    if (pending) {
      invalidate();
      tell("Request cancelled. Your preview stays available.");
      display();
      return;
    }
    const rows = scopeRows();
    if (!rows.length) return;
    const first = start.selectedIndex,
      last = end.selectedIndex;
    const borrowed = rows.includes(glass) ? ref.value : "";
    const brief = select("intent").value;
    let form = briefs[brief],
      author = "Recipe";
    if (local.checked && !(borrowed && rows.length === 1)) {
      const task = new AbortController();
      pending = task;
      display();
      tell("Keep listening or edit a note to cancel.");
      try {
        form = await proposals.send(
          "/arrange",
          JSON.stringify({
            direction: brief,
            intent: words.value.trim(),
            start: first + 1,
            end: last + 1,
            reference: borrowed,
            parts: rows.map((r) => parts[r]),
            locks: parts.filter((_, r) => locks[r].checked),
            chords: draft.chords.map((i) => chords[i]),
          }),
          task.signal,
        );
        if (
          !Array.isArray(form) ||
          form.length !== 4 ||
          form.some((f, k) => typeof f !== "string" || !song.density[briefs[brief][k]].includes(f))
        )
          throw new Error();
        author = proposals.provider;
      } catch (error) {
        if (pending === task) {
          pending = null;
          tell(proposals.recovery(error) + " Clear “" + proposals.ask + "” to use the recipe.");
          display();
        }
        return;
      }
      if (pending !== task) return;
      pending = null;
    }
    for (const row of rows) {
      for (let i = first; i <= last; i++) {
        const recipe = form[Math.floor(i / 2)];
        const useSource = row === glass && borrowed;
        const slots = useSource ? references[borrowed] : song.recipes[recipe][row][i % 2];
        const origin = useSource ? "Window Seat · bar " + borrowed.split("-")[1] : author + " · " + recipe;
        draft.rows[row][i] = { slots: [...slots], origin };
      }
    }
    if (!rows.includes(track)) track = rows[0];
    preview = true;
    tell(
      (borrowed && rows.length === 1 ? "Window Seat" : author) +
        (first === last ? " · bar " + (first + 1) : " · bars " + (first + 1) + "–" + (last + 1)) +
        " · " +
        rows.map((r) => parts[r]).join(", ") +
        ". Select a bar to compare its notes.",
    );
    refresh();
  }
  button("write").onclick = write;
  window.addEventListener("pagehide", () => {
    invalidate();
    display();
  });

  /** @param {number} row @param {number} i */
  function changed(row, i) {
    return (
      JSON.stringify(draft.rows[row][i]) !== JSON.stringify(kept.rows[row][i]) ||
      (row !== 0 && draft.rows[row][i].slots.length > 0 && draft.chords[i] !== kept.chords[i])
    );
  }
  /** @param {number} row */
  const edited = (row) => indices.some((i) => changed(row, i));
  const reharmonized = () => indices.some((i) => draft.chords[i] !== kept.chords[i]);
  const protectedHarmony = () => locks.slice(1).some((lock) => lock.checked);
  /** @param {boolean} single */
  function keep(single) {
    if (single && (locks[track].checked || !edited(track) || (track !== 0 && reharmonized()))) return;
    invalidate();
    history.push(structuredClone(kept));
    if (history.length > 32) history.shift();
    if (single) kept.rows[track] = structuredClone(draft.rows[track]);
    else kept = structuredClone(draft);
    rev++;
    tell("Kept " + (single ? parts[track] : "the arrangement") + " in this tab.");
    preview = true;
    refresh();
  }
  button("part").onclick = () => keep(true);
  button("keep").onclick = () => keep(false);
  button("discard").onclick = () => {
    invalidate();
    draft = structuredClone(kept);
    preview = true;
    tell("Restored the kept arrangement.");
    refresh();
  };
  button("undo").onclick = () => {
    if (
      !history.length ||
      parts.some((_, r) => edited(r)) ||
      reharmonized() ||
      locks.some((lock) => lock.checked)
    )
      return;
    invalidate();
    kept = /** @type {Piece} */ (history.pop());
    rev++;
    draft = structuredClone(kept);
    preview = true;
    tell("Restored the previous take.");
    refresh();
  };
  select("chord").onchange = () => {
    if (protectedHarmony()) return;
    invalidate();
    draft.chords[bar] = select("chord").selectedIndex;
    preview = true;
    refresh();
  };
  button("explain").onclick = () => {
    const slots = draft.rows[track][bar].slots;
    tell(
      slots.length
        ? parts[track] +
            " enters " +
            (slots[0] === 0
              ? "on the downbeat"
              : slots[0] === 1
                ? "one eighth after the downbeat"
                : slots[0] + " eighths after the downbeat") +
            ". " +
            (track === glass
              ? "Each attack takes the next pitch from " + chords[draft.chords[bar]] + "."
              : "The step selects its sound in the bar.")
        : "Tap a step to add an entrance.",
    );
  };
  const grid = el("grid");
  grid.append(document.createElement("span"));
  for (let i = 0; i < sections.length; i++) {
    const label = document.createElement("b");
    label.textContent = sections[i] + " · " + (2 * i + 1) + "–" + (2 * i + 2);
    grid.append(label);
  }
  const cells = parts.map((name, r) => {
    const label = document.createElement("label");
    const lock = locks[r];
    lock.type = "checkbox";
    lock.setAttribute("aria-label", "Protect " + name);
    label.append(lock, name);
    grid.append(label);
    lock.onchange = () => {
      invalidate();
      display();
    };
    return indices.map((i) => {
      const cell = document.createElement("button");
      cell.style.setProperty("--paint", ["var(--coral)", "var(--gold)", "var(--lilac)", "var(--mint)"][r]);
      const number = document.createElement("strong");
      const strip = document.createElement("i");
      const steps = indices.map(() => document.createElement("em"));
      strip.append(...steps);
      cell.append(number, strip);
      grid.append(cell);
      cell.onclick = () => {
        scope.selectedIndex = r + 1;
        start.selectedIndex = end.selectedIndex = i;
        focusRange();
      };
      return { cell, steps, number };
    });
  });
  const pads = indices.map((i) => {
    const pad = document.createElement("button");
    pad.textContent = String(i);
    pad.setAttribute("aria-label", "Eighth " + i);
    pad.onclick = () => {
      if (locks[track].checked) return;
      invalidate();
      const { slots } = draft.rows[track][bar];
      draft.rows[track][bar] = {
        slots: indices.filter((s) => slots.includes(s) !== (s === i)),
        origin: "By hand",
      };
      preview = true;
      refresh();
    };
    el("steps").append(pad);
    return pad;
  });
  /** @param {Piece} piece */
  function describe(piece) {
    const hits = attacks(piece, track, bar);
    return (
      hits
        .map(
          ([at, key]) =>
            "Step " +
            at / song.bars[bar].edges[1] +
            " · " +
            key
              .replace("glass-", "MIDI ")
              .replace("bass-", "MIDI ")
              .replace("strum-" + piece.chords[bar], chords[piece.chords[bar]]),
        )
        .join(", ") || "rest"
    );
  }
  function display() {
    const dirty = parts.some((_, r) => edited(r)) || reharmonized();
    const blocked = track !== 0 && reharmonized();
    const rows = scopeRows();
    el("version").textContent = "Take " + rev + (dirty ? " · edits" : "");
    cells.forEach((line, r) => {
      const lock = locks[r];
      lock.disabled = edited(r) || (r !== 0 && reharmonized());
      line.forEach(({ cell, steps, number }, i) => {
        const data = draft.rows[r][i],
          delta = changed(r, i);
        number.textContent = String(i + 1) + (delta ? " •" : "");
        cell.dataset.on = String(!!data.slots.length);
        cell.setAttribute("aria-current", String(track === r && bar === i));
        cell.setAttribute(
          "aria-label",
          parts[r] + " bar " + (i + 1) + (delta ? ", changed" : "") + ", " + data.origin,
        );
        steps.forEach((step, j) => step.classList.toggle("hit", data.slots.includes(j)));
      });
    });
    el("at").textContent = parts[track] + " · bar " + (bar + 1);
    pads.forEach((pad, i) => {
      pad.disabled = locks[track].checked;
      pad.setAttribute("aria-pressed", String(draft.rows[track][bar].slots.includes(i)));
    });
    const chord = select("chord");
    chord.selectedIndex = draft.chords[bar];
    chord.disabled = protectedHarmony();
    const cell = draft.rows[track][bar];
    el("source").textContent = cell.origin + " · eighths [" + cell.slots.join(", ") + "]";
    el("diff").textContent =
      "Kept · " +
      describe(kept) +
      " → Preview · " +
      describe(draft) +
      (blocked ? ". Keep all to include the chord change." : "");
    button("part").textContent = "Keep " + parts[track];
    button("part").disabled = !edited(track) || blocked || locks[track].checked;
    button("keep").disabled = button("discard").disabled = !dirty;
    button("undo").disabled = dirty || !history.length || locks.some((lock) => lock.checked);
    button("undo").title = "Clear track protection and finish the preview to undo a keep.";
    button("plain").setAttribute("aria-pressed", String(dry));
    button("preview").setAttribute("aria-pressed", String(preview));
    button("saved").setAttribute("aria-pressed", String(!preview));
    ref.disabled = !rows.includes(glass);
    const direct = !ref.disabled && ref.value && rows.length === 1;
    button("write").disabled =
      !pending && (!rows.length || (local.checked && !direct && !words.value.trim()));
    el("shape").textContent = select("intent").value.includes(",") ? "Thin out the last four bars." : "";
    button("write").textContent = pending
      ? "Cancel request"
      : direct
        ? "Use reference rhythm"
        : proposals.hosted && local.checked ? "Preview with Cloudflare AI" : "Write preview";
    paint();
  }
  function paint() {
    const pos = player.position(),
      active = player.playing();
    el("clock").textContent = "Bar " + (pos.bar + 1) + " / 8" + (pos.take.patch !== mix ? " · queued" : "");
    cells.forEach((line) =>
      line.forEach(({ cell, steps }, i) => {
        cell.dataset.play = String(active && i === pos.bar);
        steps.forEach((step, j) => step.classList.toggle("beat", active && i === pos.bar && j === pos.slot));
      }),
    );
    if (active) player.draw(paint);
  }
  display();

  // The editing range controls the next change. Playback keeps all eight bars.
  offerPhrase(() => {
    if (!mix.events.some((hits) => hits.length))
      throw Error("Write a preview or add notes to the arrangement first.");
    return player.phrase("Write a piece · bars 1–8", mix.title + (dry ? " · dry" : " · with echo"));
  }, player.stop, () => {
    const rows = (preview ? draft : kept).rows;
    return [track, ...parts.map((_, i) => i).filter((i) => i !== track)].map((i) => ({
      label: parts[i] + " · bar " + (bar + 1),
      steps: rows[i][bar].slots.slice(),
    }));
  });
})();
