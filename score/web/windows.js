(() => {
  /** @typedef {{start:number,stride:number,query:string}} Selection */
  /** @typedef {{tape:string,windows:Record<number,Record<number,string>>,shorter:Record<number,Record<number,number|null>>,hits:Record<number,Hit[]>}} Library */
  /** @typedef {Patch & {start:number}} Cut */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const input = (id) => /** @type {HTMLInputElement} */ (el(id));
  const song = /** @type {Score & Library} */ (JSON.parse(el("data").textContent || ""));
  const tape = song.tape;
  const all = song.windows[1];
  const frame = input("start"),
    field = input("query");
  const offset = new URLSearchParams(location.hash.slice(1)).get("start") ?? "";
  const initial = { start: /^[0-8]$/.test(offset) ? Number(offset) : 0, query: "GBDE", stride: 2 };
  let selection = initial,
    backing = true;
  /** @type {Record<string,string>} */
  const colors = { G: "var(--mint)", B: "var(--gold)", D: "#ff92ba", E: "#d8f379", A: "var(--lilac)" };

  /** @param {string} tag @param {string} text */
  function node(tag, text) {
    const item = document.createElement(tag);
    item.textContent = text;
    return item;
  }

  /** @param {HTMLElement} item @param {number} index @param {number} chosen */
  function press(item, index, chosen) {
    item.setAttribute("aria-pressed", String(index === chosen));
  }

  const notes = [...tape].map((letter, i) => {
    const item = node("span", String(i));
    item.prepend(node("b", letter));
    item.style.setProperty("--pitch", colors[letter]);
    el("notes").append(item);
    return item;
  });

  const cuts = Object.keys(all).map((_, start) => {
    const choice = document.createElement("button");
    choice.append(node("span", String(start)), all[start]);
    choice.setAttribute("aria-label", "Start " + start + ", " + all[start]);
    choice.onclick = () => apply({ start });
    el("choices").append(choice);
    return choice;
  });
  const strides = Object.keys(song.windows).map((key) => {
    const button = document.createElement("button");
    button.textContent = key;
    button.onclick = () => apply({ stride: Number(key) });
    el("steps").append(button);
    return button;
  });

  /** @param {number} start */
  function slice(start) {
    return "tape[" + start + ":" + (start + 4) + "]";
  }

  /** @type {Cut[]} */
  const patches = cuts.map((_, start) => ({
    start,
    branch: "if",
    attack: 0,
    level: 0,
    guitar: [],
    plucks: [],
  }));
  const deck = transport(
    song,
    () => ({ bar: 0, patch: patches[selection.start], dry: !backing, solo: false }),
    () => 0,
    (playing, message) => {
      el("play").textContent = playing ? "Ⅱ Pause" : "▶ Play";
      el("status").textContent = message || "Changes enter on the next available pass.";
      deck.draw(paint);
    },
    0,
    (take) => song.hits[/** @type {Cut} */ (take.patch).start],
  );

  const reels = el("slice").closest(".face")?.querySelectorAll("svg");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let last = "";
  function paint() {
    const { take, slot, progress } = deck.position();
    const start = /** @type {Cut} */ (take.patch).start;
    const live = deck.playing() ? slot : -1;
    const playing = all[start];
    const { query } = selection;
    const key = [start, live, query, selection.start].join("-");
    if (last !== key) {
      last = key;
      el("slice").textContent = slice(start);
      if (deck.playing()) {
        el("status").textContent =
          start === selection.start
            ? "Playing " + playing + " from " + start + "."
            : "Playing " + playing + ". Next selection is " + all[selection.start] + ".";
      }
      el("beat").textContent = live < 0 ? "120 BPM" : "Index " + (start + live) + " · " + playing[live];
      el("phrase").replaceChildren();
      el("cards").replaceChildren();
      [...playing].forEach((pitch, i) => {
        const digit = node("span", pitch);
        const card = node("div", query[i] === pitch ? "✓ Match" : "Want " + query[i]);
        card.className = "card";
        card.prepend(node("b", pitch));
        for (const part of [card, digit]) {
          part.style.setProperty("--pitch", colors[pitch]);
          part.classList.toggle("sounding", i === live);
        }
        el("cards").append(card);
        el("phrase").append(digit);
      });
    }
    if (!reduced.matches)
      reels?.forEach((reel) => (reel.style.transform = "rotate(" + progress * 360 + "deg)"));
    if (deck.playing()) deck.draw(paint);
  }

  /** @param {Selection} state */
  function occurrence({ start, query }) {
    return all[start] === query ? start : cuts.findIndex((_, i) => all[i] === query);
  }

  function search() {
    const { start, stride, query } = selection;
    const clips = song.windows[stride];
    const starts = Object.keys(clips).map(Number);
    const hit = occurrence(selection);
    const outcome =
      hit < 0
        ? query + " is absent from the tape."
        : hit in clips
          ? query + " matches at start " + hit + "."
          : "Stride " + stride + " skips " + query + " at start " + hit + ".";
    el("result").textContent =
      field.getAttribute("aria-invalid") === "true"
        ? "Enter four letters A to G. Still comparing " + query + "."
        : outcome;
    strides.forEach((button, i) => press(button, i + 1, stride));
    cuts.forEach((button, i) => {
      button.hidden = !(i in clips);
      press(button, i, start);
    });

    /** @param {string} id @param {string} title @param {(clip:string)=>number} score */
    function best(id, title, score) {
      const index = starts.reduce((a, b) => (score(clips[b]) > score(clips[a]) ? b : a));
      el(id).replaceChildren(title, node("b", clips[index] + " at " + index));
      el(id).onclick = () => apply({ start: index });
    }
    best("shared", "Shared notes", (clip) => [...new Set(clip)].filter((n) => query.includes(n)).length);
    best("aligned", "Same positions", (clip) => [...clip].filter((n, i) => n === query[i]).length);

    el("python").textContent = [
      'tape = "' + tape + '"',
      "starts = range(0, 9, " + stride + ")",
      "list(starts)",
      "# [" + starts.join(", ") + "]",
      slice(start) + '  # "' + all[start] + '"',
      slice(start) + ' == "' + query + '"',
      "# " + (all[start] === query ? "True" : "False"),
    ].join("\n");
    el("explain").textContent =
      "Python stops before index " +
      (start + 4) +
      ". " +
      (start in clips ? "The search checks this slice." : "The frame is on a slice this stride skips.");
  }

  const ask = /** @type {HTMLButtonElement} */ (el("ask"));
  const back = el("return");
  const advice = el("advice");
  /** @type {{original: Selection, proposed: Selection, phase: "offered"|"preview"|"kept"} | null} */
  let offer = null;

  function clearOffer() {
    offer = null;
    ask.textContent = "Find fewer windows";
    back.hidden = true;
    advice.textContent = "";
  }

  function suggest() {
    const { query, stride } = selection;
    const target = occurrence(selection);
    if (target < 0) {
      advice.textContent = query + " is missing. Try four notes from the tape.";
      return;
    }
    const step = song.shorter[target][stride];
    if (step === null) {
      advice.textContent = "A shorter search would skip " + query + " at " + target + ".";
      return;
    }
    const before = Object.keys(song.windows[stride]).join(", ");
    const after = Object.keys(song.windows[step]).join(", ");
    offer = { original: selection, proposed: { start: target, query, stride: step }, phase: "offered" };
    advice.textContent =
      "Now [" +
      before +
      "]. Stride " +
      step +
      " checks [" +
      after +
      "] and finds " +
      query +
      " at " +
      slice(target) +
      ". The backing stays the same.";
    ask.textContent = "Preview stride " + step;
    back.textContent = "Dismiss";
    back.hidden = false;
  }

  ask.onclick = () => {
    if (!offer) {
      clearOffer();
      suggest();
    } else if (offer.phase === "offered") {
      offer.phase = "preview";
      render(offer.proposed);
      ask.textContent = "Keep search";
      back.textContent = "Cancel preview";
    } else {
      offer.phase = "kept";
      advice.textContent = "Kept stride " + selection.stride + " in this tab.";
      ask.textContent = "Search kept";
      ask.disabled = true;
      back.textContent = "Undo";
      back.focus();
    }
  };
  back.onclick = () => {
    if (offer && offer.phase !== "offered") render(offer.original);
    clearOffer();
    ask.focus();
  };

  // A manual edit replaces a pending audition. Only Keep changes its starting point.
  /** @param {Partial<Selection>} edit */
  function apply(edit) {
    const base = offer?.phase === "preview" ? offer.original : selection;
    clearOffer();
    render({ ...base, ...edit });
  }

  /** @param {Selection} next */
  function render(next) {
    const { start, stride, query } = next;
    if (
      !Number.isInteger(start) ||
      !(start in all) ||
      !Number.isInteger(stride) ||
      !(stride in song.windows) ||
      typeof query !== "string" ||
      !/^[A-G]{4}$/.test(query)
    ) {
      throw new RangeError("Choose a start from 0 to 8, a stride from 1 to 4 and four notes A to G.");
    }
    const moved = start !== selection.start;
    selection = { start, stride, query };
    ask.disabled = field.value.toUpperCase() !== query;
    field.setAttribute("aria-invalid", String(ask.disabled));
    frame.value = String(start);
    frame.setAttribute("aria-valuetext", start + ", " + all[start]);
    el("position").textContent = "Start " + start;
    /** @type {HTMLButtonElement} */ (el("previous")).disabled = start === 0;
    /** @type {HTMLButtonElement} */ (el("next")).disabled = start === 8;
    notes.forEach((item, i) => item.classList.toggle("inside", i >= start && i < start + 4));
    if (moved) revise();
    search();
    paint();
  }

  function revise() {
    if (deck.playing()) deck.revise();
    else deck.seek(0);
  }

  field.oninput = () => {
    const query = field.value.toUpperCase();
    if (/^[A-G]{4}$/.test(query)) apply({ query });
    else apply({});
  };
  frame.oninput = () => apply({ start: frame.valueAsNumber });
  el("previous").onclick = () => apply({ start: selection.start - 1 });
  el("next").onclick = () => apply({ start: selection.start + 1 });
  el("play").onclick = () => {
    if (deck.playing()) deck.stop("Paused. Press Play to resume.");
    else void deck.start();
  };
  el("stop").onclick = () => {
    deck.stop("Stopped. Play starts on the first note.");
    deck.seek(0);
    paint();
  };
  el("band").onclick = () => {
    backing = !backing;
    el("band").setAttribute("aria-pressed", String(backing));
    revise();
  };
  el("restore").onclick = () => {
    field.value = initial.query;
    apply(initial);
  };
  apply(initial);

  offerPhrase(() => deck.phrase(
    "Tape windows",
    `Start ${selection.start} · ${all[selection.start]}` + (backing ? " · full mix" : " · solo"),
  ), deck.stop);
})();
