(() => {
  /** @typedef {[at:number, note:number, gain?:number]} Note */
  /** @typedef {{label:string, line:string, notes:Note[], positions:Record<number,number[]>}} Choice */
  /** @typedef {{title:string, flags:string, revision:string, starts:number[], frames:number[], name:string, meter:string, available:boolean, binding:string, pulse:number, span:number, backing:Note[], choices:Choice[]}} Mix */
  /** @typedef {{title:string, operation:string, revision:string, cue:string, code:string, music:string, picture:string, renderer:string, license:string, edit:string, sound:string, mixes:Mix[]}} Film */
  /** @typedef {Bar & {sounds:string[], sends:Hit[], slots:number[], scale:number[]}} Measure */
  /** @typedef {{title:string, bpm:number, pulse:number, bars:Measure[]}} Song */
  /** @typedef {Patch & {part:Hit[], rest:Hit[], audible:boolean[]}} Tracks */
  /** @param {string} id */
  const get = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (get(id));
  /** @param {string} id @param {string} value */
  function write(id, value) {
    if (get(id).textContent !== value) get(id).textContent = value;
  }
  /** @param {HTMLElement} el @param {boolean} value */
  const pressed = (el, value) => el.setAttribute("aria-pressed", String(value));
  /** @type {{bank:Score["bank"], rate:number, rules:Score["rules"], drive:number, films:Record<string,Film>, tapes:Song[], initialFilm:string|null}} */
  const book = JSON.parse(get("data").textContent ?? "");
  const studyHint = get("status").textContent ?? "";
  const master = studioSound.media(/** @type {HTMLAudioElement} */ (get("master")));
  const frame = /** @type {HTMLImageElement} */ (get("frame"));
  const seek = /** @type {HTMLInputElement} */ (get("seek"));
  const films = select("film"),
    mixes = select("mix"),
    songs = select("song");
  const keys = Object.keys(book.films);
  for (const key of keys) films.add(new Option(book.films[key].title, key));
  songs.add(new Option("Study loop"));
  book.tapes.forEach((song) => songs.add(new Option(song.title)));
  let film = book.films[keys[0]],
    mix = film.mixes[0],
    choice = mix.choices[0],
    portrait = false;
  /** @type {Map<Choice,Set<number>>} */
  const drafts = new Map();
  /** @type {Map<Film,number>} */
  const selections = new Map();
  /** @type {Map<Film,number>} */
  const arrangements = new Map();
  /** @type {Map<Mix,string>} */
  const voicesByMix = new Map();
  let muted = new Set(/** @type {number[]} */ ([]));
  /** @type {ReturnType<typeof transport>} */
  let deck;
  /** @type {Score} */
  let song;
  /** @type {Song|undefined} */
  let destination;
  /** @param {number} note */
  function pitch(note) {
    if (films.value === "lesson" && note === 77) return "E♯5";
    return note
      ? ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"][note % 12] +
          (Math.floor(note / 12) - 1)
      : "Snare";
  }
  /** @param {number} note @param {number[]} scale */
  const nearest = (note, scale) =>
    scale.reduce((best, n) => (Math.abs(n - note) < Math.abs(best - note) ? n : best));
  /** @param {number} bar @returns {Take} */
  function snapshot(bar) {
    const target = destination?.bars[bar];
    const length = barFrames(song, bar);
    const part = /** @type {Hit[]} */ ([]);
    const rest = /** @type {Hit[]} */ ([]);
    const listen = select("listen").value;
    const audible = choice.notes.map((_, i) => listen !== "bed" && !muted.has(i));
    choice.notes.forEach(([, note, gain = 1], i) => {
      if (!audible[i]) return;
      const midi = target && note ? nearest(note, target.scale) : note;
      const key = midi ? select("voice").value + "-" + midi : "snare";
      part.push([choice.positions[length][i], key, 0.23 * gain, 0.19 * gain]);
    });
    if (listen !== "part") {
      if (target) {
        rest.push(...target.bed, ...target.drums);
        for (const slot of target.slots)
          for (const [offset, , left, right] of target.sends)
            rest.push([target.edges[slot] + offset, target.sounds[slot], left, right]);
      } else {
        for (const [ms, n] of mix.backing)
          rest.push([Math.round((ms * book.rate) / 1000), "finger-" + n, 0.12, 0.16]);
        // A quiet pulse keeps empty responses audible in the comparison.
        for (let i = 0; i < Math.round(mix.span / mix.pulse); i++)
          rest.push([Math.round((book.rate * mix.pulse * i) / 1000), i ? "hat" : "kick", 0.05, 0.05]);
      }
    }
    const patch = /** @type {Tracks} */ ({
      guitar: [],
      plucks: [],
      branch: "if",
      attack: 0,
      level: 0,
      part,
      rest,
      audible,
    });
    return { bar, patch, dry: true, solo: false };
  }
  /** @param {Take} take */
  function events(take) {
    const patch = /** @type {Tracks} */ (take.patch);
    return [...patch.rest, ...patch.part];
  }
  function paint() {
    const { bar, progress, take } = deck.position();
    // The pads follow the scheduled bar while the buttons show the next edit.
    const { audible } = /** @type {Tracks} */ (take.patch);
    if (destination) {
      const b = destination.bars[bar];
      const meter = destination.pulse === 3 ? "6/8" : (b.edges.length - 1) / 2 + "/4";
      write("clock", b.name + " · " + meter);
      write(
        "location",
        bar +
          1 +
          " / " +
          destination.bars.length +
          " · " +
          b.name +
          " · " +
          meter +
          " · " +
          (destination.pulse === 3 ? "Dotted quarter" : "Quarter") +
          " = " +
          destination.bpm,
      );
      if (document.activeElement !== seek) seek.value = String(bar + 1);
    } else write("clock", Math.round(progress * mix.span) + " ms");
    get("arm").style.transform = "rotate(" + progress * 360 + "deg)";
    [...get("pads").children].forEach((pad, i) => {
      const dt = progress - choice.notes[i][0] / mix.span;
      pad.classList.toggle("now", deck.playing() && dt >= 0 && dt < 0.08 && audible[i]);
    });
    if (deck.playing()) deck.draw(paint);
  }
  /** @param {boolean} playing @param {string} [message] */
  function state(playing, message) {
    write("play", playing ? "Ⅱ Pause" : "▶ Play");
    write("status", message || (playing ? "Playing the selected mix." : "Playback paused."));
    deck.draw(paint);
  }
  function rebuild() {
    const playing = deck?.playing();
    const next = book.tapes[songs.selectedIndex - 1];
    // A study has one bar. Only a continuing soundscape has a position to carry over.
    const bar = next && next === destination ? deck.position().bar : 0;
    deck?.dispose();
    destination = next;
    const size = Math.round((mix.span * book.rate) / 1000);
    const bars = destination?.bars ?? [
      { edges: [0, size], name: "Study", guitar: [], plucks: [], bed: [], drums: [] },
    ];
    song = { ...book, bars, patterns: [], gains: { guitar: [], pluck: [] }, meter: [4, 4], form: [] };
    deck = transport(
      song,
      snapshot,
      (i, direction) => (i + direction + bars.length) % bars.length,
      state,
      bar,
      events,
    );
    get("destination").hidden = !destination;
    seek.max = String(bars.length);
    write(
      "status",
      destination ? "Your part plays on a separate lane." : studyHint,
    );
    paint();
    if (playing) void deck.start();
  }
  function artwork() {
    if (!mix.available) return;
    const i = mix.choices.indexOf(choice);
    const fps = films.value === "lesson" ? 24 : 48;
    frame.src =
      "originals/" + mix.name + "-" + (portrait ? "portrait" : "wide") + "-" + mix.frames[i] + ".webp";
    frame.alt = film.title + " · " + choice.label + " · " + film.cue;
    frame.classList.toggle("portrait", portrait);
    pressed(get("layout"), portrait);
    write(
      "credit",
      mix.title + " · " + mix.starts[i] + " s · Still " + (mix.frames[i] / fps).toFixed(2) + " s",
    );
    write("start", "▶ Cue " + mix.starts[i] + " s");
  }
  function stopBoth() {
    if (deck?.playing()) deck.stop();
    master.pause();
  }
  const repeatFilm = /** @type {HTMLInputElement} */ (get("repeat-film"));
  repeatFilm.onchange = () => { master.loop = repeatFilm.checked; };
  master.onerror = () => {
    if (mix.available && master.error)
      write("credit", "Keep originals beside this player, then reload the page.");
  };
  master.onplay = () => {
    if (master.paused || !mix.available) return;
    master.loop = repeatFilm.checked;
    if (deck.playing()) deck.stop();
  };
  get("start").onclick = () => {
    if (deck.playing()) deck.stop();
    master.currentTime = mix.starts[mix.choices.indexOf(choice)];
    void master.play().catch((error) => {
      if (error.name !== "AbortError")
        write("status", "Open the original recording with the audio controls.");
    });
  };
  get("layout").onclick = () => {
    portrait = !portrait;
    artwork();
  };
  get("play").onclick = () => {
    master.pause();
    if (deck.playing()) deck.stop();
    else void deck.start();
  };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) master.pause();
  });
  window.addEventListener("pagehide", () => master.pause());
  seek.oninput = () => {
    deck.seek(Number(seek.value) - 1);
    paint();
  };
  seek.onblur = paint;
  /** @param {number} ms @param {boolean} backing */
  function point(ms, backing) {
    const dot = document.createElement("i");
    const a = (ms / mix.span) * 2 * Math.PI,
      radius = backing ? 31 : 47;
    dot.style.left = 50 + radius * Math.sin(a) + "%";
    dot.style.top = 50 - radius * Math.cos(a) + "%";
    dot.classList.toggle("back", backing);
    get("rings").append(dot);
  }
  function illuminate() {
    get("rings").replaceChildren();
    for (const [t] of mix.backing) point(t, true);
    choice.notes.forEach(([t], i) => {
      pressed(/** @type {HTMLElement} */ (get("pads").children[i]), !muted.has(i));
      if (!muted.has(i)) point(t, false);
    });
  }
  function revise() {
    illuminate();
    deck.revise();
    if (deck.playing()) write("status", "Edit queued for the next available bar.");
    else {
      deck.seek(deck.position().bar);
      paint();
    }
  }
  get("restore").onclick = () => {
    muted.clear();
    revise();
  };
  select("listen").onchange = revise;
  select("voice").onchange = () => {
    voicesByMix.set(mix, select("voice").value);
    revise();
  };
  songs.onchange = rebuild;
  /** @param {number} i */
  function decision(i) {
    choice = mix.choices[i];
    selections.set(film, i);
    muted = drafts.get(choice) ?? new Set();
    drafts.set(choice, muted);
    write("line", choice.line);
    write("tag", String(i + 1).padStart(2, "0"));
    write(
      "score",
      choice.notes.length
        ? films.value === "takes"
          ? "The totals compare the written takes. Mute notes to listen separately, or move C earlier to rescore A."
          : "Tap a note to mute it. Times show milliseconds in the study."
        : "The part rests here. Choose another decision to bring notes in.",
    );
    get("restore").hidden = !choice.notes.length;
    [...get("choices").children].forEach((button, j) =>
      pressed(/** @type {HTMLElement} */ (button), i === j),
    );
    get("pads").replaceChildren(
      ...choice.notes.map(([t, n], index) => {
        const button = document.createElement("button");
        const time = document.createElement("div");
        button.textContent = pitch(n);
        time.textContent = String(Math.round(t * 100) / 100);
        button.append(time);
        button.onclick = () => {
          if (muted.has(index)) muted.delete(index);
          else muted.add(index);
          revise();
        };
        return button;
      }),
    );
    master.pause();
    artwork();
    illuminate();
    rebuild();
  }
  function changeMix() {
    mix = film.mixes[mixes.selectedIndex];
    select("voice").value = voicesByMix.get(mix) ?? (mix.flags.includes("--plain") ? "plain" : "finger");
    get("palette").hidden = !mix.choices.some((part) => part.notes.some(([, pitch]) => pitch > 0));
    write("binding", mix.binding);
    write("meter", mix.meter + " · " + mix.span / 1000 + " s study");
    arrangements.set(film, mixes.selectedIndex);
    const options = mix.choices.map((c, i) => {
      const option = document.createElement("button");
      if (mix.available) {
        const thumbnail = document.createElement("img");
        thumbnail.src = "originals/" + mix.name + "-wide-" + mix.frames[i] + ".webp";
        thumbnail.alt = "";
        option.append(thumbnail);
      }
      option.append(c.label);
      option.onclick = () => decision(i);
      return option;
    });
    get("choices").replaceChildren(...options);
    get("links").replaceChildren(
      .../** @type {const} */ (["code", "music", "picture", "renderer", "license"]).map((key) => {
        const a = document.createElement("a");
        a.href = film[key].replace(film.revision, mix.revision);
        a.textContent = (key === "code" ? film.operation : key) + " ↗";
        return a;
      }),
    );
    if (films.value === "ending") {
      const link = document.createElement("a");
      link.href = studioPage("windows.html#start=6");
      link.textContent = "Play the ending in Tape windows";
      get("links").prepend(link);
    }
    master.pause();
    get("instructions").hidden = mix.available;
    get("originals").hidden = !mix.available;
    if (mix.available) {
      master.src = "originals/" + mix.name + ".wav";
    } else if (master.hasAttribute("src")) {
      master.removeAttribute("src");
      master.load();
      frame.removeAttribute("src");
    }
    decision(selections.get(film) ?? 0);
  }
  function changeFilm() {
    stopBoth();
    film = book.films[films.value];
    const flag = get("instructions").querySelector("code");
    if (flag) flag.textContent = "--film " + films.value;
    write("title", film.title);
    write("edit", film.edit);
    write("cue", film.cue);
    write("sound", film.sound);
    mixes.replaceChildren(...film.mixes.map((m) => new Option(m.title)));
    mixes.selectedIndex = arrangements.get(film) ?? 0;
    showChoice(mixes);
    changeMix();
  }
  mixes.onchange = changeMix;
  films.onchange = changeFilm;
  const linkedFilm = location.hash.slice(1);
  if (keys.includes(linkedFilm)) films.value = linkedFilm;
  else if (book.initialFilm) films.value = book.initialFilm;
  changeFilm();

  offerPhrase(() => {
    if (!master.paused) throw Error("Pause the reference soundtrack to send the edited study.");
    const bar = deck.position().bar;
    const passage = destination ? destination.title + " · bar " + (bar + 1) : "Study loop";
    const voice = get("palette").hidden ? "Snare" : select("voice").selectedOptions[0].text;
    return deck.phrase(
      film.title,
      [mix.title, choice.label, passage, select("listen").selectedOptions[0].text, voice].join(" · "),
      bar, 1,
    );
  }, () => deck.stop());
})();
