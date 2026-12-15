(() => {
  /** @typedef {{source:number,pattern:Pattern,heard:number[]}} Trial */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @type {Score & {baseline:number, choices:Trial[]}} */
  const song = JSON.parse(el("data").textContent || "");
  const source = select("source"),
    branch = select("branch");
  for (const n of new Set(song.choices.map((c) => c.source))) source.add(new Option("Bar " + n, String(n)));
  /** @param {number} n @param {string} rule */
  function find(n, rule) {
    const trial = song.choices.find((c) => c.source === n && c.pattern.branch === rule);
    if (!trial) throw Error("Rebuild the comparison with both source bars.");
    return trial;
  }
  const fixed = find(song.baseline, "if");
  const original = { source: 0, pattern: song.patterns[0], heard: song.patterns[0].plucks };
  /** @type {"fixed"|"original"|"edit"} */
  let active = "fixed";
  let take = fixed,
    solo = false;
  const player = transport(
    song,
    (bar) => ({ bar, patch: { ...take.pattern, attack: 0, level: 0 }, solo, dry: false }),
    (bar) => 1 - bar,
    (running, message) => {
      el("play").textContent = running ? "Ⅱ Pause" : "▶ Play";
      if (message) el("status").textContent = message;
      if (running)
        el("status").textContent =
          "A uses the arranger’s recorded choice of rhythm. Python prepared the variations before playback.";
      if (running) player.draw(paint);
    },
  );
  /** @type {HTMLElement[]} */
  const cells = [];
  const lanes = ["Eighth", "Guitar", "Source", "Plucks"];
  for (const lane of lanes) {
    const title = document.createElement("b");
    title.textContent = lane;
    el("steps").append(title);
    for (let i = 0; i < 8; i++) {
      const cell = document.createElement("span");
      cells.push(cell);
      el("steps").append(cell);
    }
  }
  let last = -1;
  function paint() {
    const { bar, slot } = player.position();
    const step = bar * 8 + slot;
    if (last !== step) {
      el("clock").textContent = "Bar " + (9 + bar);
      cells.forEach((cell, i) => cell.classList.toggle("now", i % 8 === slot));
      last = step;
    }
    if (player.playing()) player.draw(paint);
  }
  /** @param {number[]} slots */
  const steps = (slots) => (slots.length ? slots.join(", ") : "none");
  /** @param {Trial} trial */
  const caption = (trial) =>
    "Bar " + trial.source + " · " + (trial.pattern.branch === "if" ? "if + if" : "if + elif");
  const names = { original: "Original", fixed: "A · Recorded offer", edit: "B · Your variation" };
  /** @param {keyof typeof names} next */
  function compare(next) {
    const edit = find(Number(source.value), branch.value);
    active = next;
    take = { original, fixed, edit }[next];
    const { guitar, plucks, branch: rule } = take.pattern;
    for (const id of Object.keys(names)) el(id).setAttribute("aria-pressed", String(next === id));
    el("a").textContent = caption(fixed);
    el("b").textContent = caption(edit);
    el("take").textContent = names[next];
    el("trace").textContent =
      (take.source ? "source_bar = " + take.source + " → " : "Written part → ") +
      "plucks = (" +
      steps(plucks) +
      ")";
    el("code").textContent = song.rules[rule].body;
    el("condition").textContent = rule === "if" ? "Both checks run" : "Guitar goes first";
    const hidden = plucks.filter((i) => !take.heard.includes(i));
    cells.forEach((cell, index) => {
      const i = index % 8,
        row = Math.floor(index / 8);
      const on =
        row === 1 ? guitar.includes(i) : row === 2 ? plucks.includes(i) : row === 3 && take.heard.includes(i);
      const skip = row === 3 && hidden.includes(i);
      cell.className = on ? ["", "strum", "written", "heard"][row] : skip ? "skip" : "";
      cell.textContent = row === 0 ? String(i) : skip ? "×" : on ? "●" : "";
    });
    el("result").textContent =
      "Guitar at " +
      steps(guitar) +
      ". " +
      (take.heard.length ? "Plucks at " + steps(take.heard) + ". " : "The plucks fall silent. ") +
      (hidden.length
        ? "The guitar matched first, so Python skipped the pluck check" +
          (hidden.length === guitar.length ? "." : " at " + steps(hidden) + ".")
        : "Each pluck gets its own check.");
    player.seek(0);
    last = -1;
    paint();
  }
  el("play").onclick = () => (player.playing() ? player.stop() : void player.start());
  el("fixed").onclick = () => compare("fixed");
  el("edit").onclick = () => compare("edit");
  el("original").onclick = () => compare("original");
  source.onchange = branch.onchange = () => compare("edit");
  /** @param {boolean} value */
  function isolate(value) {
    solo = value;
    el("solo").setAttribute("aria-pressed", String(solo));
    el("solo").textContent = solo ? "✓ Plucks only" : "Isolate plucks";
  }
  el("solo").onclick = () => {
    isolate(!solo);
    compare(active);
  };
  el("restore").onclick = () => {
    isolate(false);
    source.value = String(song.baseline);
    branch.value = "elif";
    compare("original");
    el("status").textContent = "Original restored. B starts with the recorded rhythm and elif.";
  };
  source.value = String(song.baseline);
  compare("fixed");

  offerPhrase(() => player.phrase(
    "Where did the plucks go?",
    (take.source ? "Source bar " + take.source : "Original") +
      " · " + take.pattern.branch + (solo ? " · plucks only" : " · full mix"),
  ), player.stop, () => [{ label: "Plucks", steps: take.heard.slice() }]);
})();
