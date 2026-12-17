(() => {
  /** @typedef {[name:string, part:string, arrival:number, target:number, eligible:number|null, release:number|null, sound:number|null, state:string]} Entry */
  /** @typedef {{version:number, pickup:boolean, status:string, hint:string, actions:Record<string,string>, code:string, sound:string|null, strokes:Hit[], render:string}} Scene */
  /** @typedef {{options:Record<string,string[]>, hooks:Record<string,Hit[]>, pickup:Hit, queue:Record<string,Entry[]>, join:Record<string,Entry[]>, recovery:Record<string,Scene>, code:Record<string,string>}} Library */
  /** @typedef {Patch & {bars:Hit[][], cells:string[][], parts:string[], name:string}} Mix */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  const song = /** @type {Score & Library} */ (JSON.parse(el("data").textContent || ""));
  const choices = document.querySelectorAll("button[data-mode]");
  const rules = {
    FIFO: "First in, first out. Guitar A plays first when the consumer starts.",
    Stack: "Last in, first out. The most recent arrival goes first.",
    "Due-time heap": "The earliest due beat wins. The player can take a phrase early.",
    "Delayed queue":
      "Each due beat sets the earliest release. With four slots and an on-time consumer, B moves to beat 13.",
    "Round robin": "Give each producer a turn. Within a part, keep the order of arrival.",
    "Fan-out": "Send a copy to both voices. Each can enter as soon as it finishes.",
    Competing: "One part takes each job. They alternate when both are available.",
    Barrier: "Both parts wait for the slower one. If it misses the deadline, both leave a rest.",
  };
  /** @type {Record<string,string>} */
  const helpers = { "Round robin": "rotate", "Due-time heap": "by_due", "Delayed queue": "by_due" };
  let mode = "queue",
    step = "send",
    solo = false;
  /** @type {Mix} */
  let mix;
  const deck = transport(
    song,
    (bar) => ({ bar, patch: mix, solo, dry: false }),
    (bar, direction) => (bar + direction + 4) % 4,
    (on, message) => {
      el("play").textContent = on ? "Ⅱ Pause" : "▶ Play";
      el("note").textContent = message || "";
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Mix} */ (take.patch).bars[take.bar],
  );

  /** @param {string} type @param {string} text */
  function node(type, text) {
    const n = document.createElement(type);
    n.textContent = text;
    return n;
  }

  /** @param {Entry[]} rows */
  function trace(rows) {
    const root = el("trace");
    root.replaceChildren();
    const names = ["Arrive", mode === "queue" ? "Due" : "Limit", "Ready", "Release", "Play"];
    for (const [hook, part, arrival, target, ready, release, sound, state] of rows) {
      const row = node("div", "");
      row.className = part;
      row.append(node("strong", hook + " · " + part));
      [arrival, target, ready, release, sound].forEach((val, i) => {
        const cell = node("span", names[i]);
        cell.dataset.beat = String(val);
        cell.append(node("b", String(val ?? "–")));
        row.append(cell);
      });
      row.append(node("strong", state));
      root.append(row);
    }
  }

  /** @param {Scene} scene */
  function recovery(scene) {
    const buttons = Object.entries(scene.actions).map(([label, next]) => {
      const b = document.createElement("button");
      b.textContent = label;
      b.onclick = () => {
        step = next;
        refresh();
        el("actions").querySelector("button")?.focus({ preventScroll: true });
      };
      return b;
    });
    el("actions").replaceChildren(...buttons);
    el("receipt").textContent = "Score r" + scene.version;
    el("hint").textContent = scene.hint;
    el("trace").replaceChildren(
      node(
        "p",
        scene.sound
          ? "Key (r" + scene.version + ", " + scene.sound + ") · " + scene.render
          : "Original drum pattern",
      ),
    );
    el("guide").textContent =
      "The snare edit adds three taps in the second half of every bar. The pickup enters on the last eighth.";
    el("call").textContent =
      "from score.relay import Edit\n" +
      (step === "new" ? 'S2 = Edit("S2", 2, "snare")' : 'S1 = Edit("S1", 1, "snare")');
    el("code").textContent = scene.code;
  }

  /** @param {Entry[]} rows @param {string[]} settings */
  function simulation(rows, [name, delay, n]) {
    const queue = mode === "queue";
    const fn = queue ? "queue" : "rendezvous";
    const helper = song.code[helpers[name] ?? "order"];
    el("code").textContent = queue ? song.code.service + "\n" + helper : song.code.rendezvous;
    const param = queue ? JSON.stringify(delay) : "LAG[" + JSON.stringify(delay) + "]";
    el("call").textContent =
      `from score.relay import ${fn}${queue ? "" : ", LAG"}\nlist(${fn}("${name}", ${param}, ${n}))`;
    const rule = rules[/** @type {keyof typeof rules} */ (name)];
    el("hint").textContent =
      queue && delay === "Stalled"
        ? "The consumer holds its place throughout the loop. A full queue turns away new phrases."
        : rule;
    trace(rows);
    el("guide").textContent = queue
      ? "One slot opens every two beats once the consumer starts. Each phrase needs one beat after release to play."
      : "Ready shows when a part can enter. The deadline includes its final beat. Idle means the other player took the job.";
  }
  function refresh() {
    const queue = mode === "queue",
      retry = mode === "retry";
    const scene = song.recovery[step];
    const ids = queue ? ["rule", "worker", "limit"] : ["route", "lag", "deadline"];
    const settings = ids.map((id) => select(id).value);
    const key = settings.join("|");
    const rows = retry ? [] : (queue ? song.queue : song.join)[key];
    for (const button of choices) {
      const id = button.getAttribute("data-mode") || "queue";
      el(id).hidden = mode !== id;
      button.setAttribute("aria-pressed", String(mode === id));
    }
    el("title").textContent = retry ? "Snare edit" : queue ? "Waiting phrases" : "Two players";
    if (retry) recovery(scene);
    else simulation(rows, settings);
    /** @type {Hit[][]} */
    const bars = song.bars.map(() => []);
    const parts = retry ? ["Roll", "Bass"] : ["Guitar", "Keys"];
    const cells = parts.map(() => Array(16).fill(""));
    if (retry) {
      bars.forEach((bar, i) => {
        bar.push(...scene.strokes);
        if (scene.pickup) bar.push(song.pickup);
        cells[0][4 * i + 2] = scene.sound?.[0].toUpperCase() || "";
        cells[1][4 * i + 3] = scene.pickup ? "+" : "";
      });
    } else {
      if (!solo) cells[0][0] = cells[1][0] = "+";
      for (const [name, part, , , , , onset] of rows) {
        if (!onset) continue;
        cells[parts.indexOf(part)][onset - 1] = name;
        const shift = ((onset - 1) % 4) * song.bars[0].edges[2];
        for (const [offset, sound, l, r] of song.hooks[part + name])
          bars[Math.floor((onset - 1) / 4)].push([offset + shift, sound, l, r]);
      }
    }
    const name = retry ? scene.status : settings[0];
    mix = { bars, cells, parts, name, branch: "if", guitar: [], plucks: [], level: 0, attack: 0 };
    el("code").scrollTop = 0;
    el("chosen").textContent = name;
    el("solo").setAttribute("aria-pressed", String(solo));
    if (deck.playing()) deck.revise();
    else deck.seek(0);
    previous = -1;
    paint();
  }

  /** @type {Mix|undefined} */
  let last;
  let previous = -1;
  function paint() {
    const { bar, slot, take } = deck.position();
    const beat = 4 * bar + Math.floor(slot / 2);
    const active = /** @type {Mix} */ (take.patch);
    const grid = el("grid");
    if (active !== last) {
      grid.replaceChildren();
      for (const [i, part] of ["Beat", ...active.parts].entries()) {
        grid.append(node("b", part));
        for (let j = 0; j < 16; j++) {
          const value = i === 0 ? String(j + 1) : active.cells[i - 1][j];
          const cell = node("span", value || "·");
          if (value && i) cell.className = i === 1 ? "first" : "second";
          grid.append(cell);
        }
      }
      previous = -1;
      last = active;
    }
    if (previous !== beat) {
      el("active").textContent =
        active.name + (take.solo ? " · solo" : "") + (active !== mix ? " · edit queued" : "");
      el("trace")
        .querySelectorAll("[data-beat]")
        .forEach((cell) =>
          cell.classList.toggle(
            "due",
            active === mix && cell.getAttribute("data-beat") === String(beat + 1),
          ),
        );
      previous = beat;
      el("position").textContent = "Beat " + (beat + 1);
      grid.querySelectorAll("span").forEach((cell, i) => cell.classList.toggle("current", i % 16 === beat));
      const notes = active.cells.flatMap((line, i) =>
        line[beat] ? [active.parts[i] + " " + line[beat]] : [],
      );
      const playing = beat === 0 && !take.solo ? "Opening duet" : notes.join(" + ") || "Between replies";
      el("now").textContent = song.bars[bar].name + " · " + playing;
    }
    if (deck.playing()) deck.draw(paint);
  }
  for (const [id, items] of Object.entries(song.options))
    for (const item of items) select(id).add(new Option(item));
  document.querySelectorAll("select").forEach((field) => field.addEventListener("change", refresh));
  choices.forEach((button) =>
    button.addEventListener("click", () => {
      mode = button.getAttribute("data-mode") || "queue";
      refresh();
    }),
  );
  el("play").onclick = () => (deck.playing() ? deck.stop() : void deck.start());
  el("solo").onclick = () => {
    solo = !solo;
    refresh();
  };
  el("reset").onclick = () => {
    document.querySelectorAll("select").forEach((field) => {
      field.selectedIndex = 0;
    });
    solo = false;
    step = "send";
    refresh();
  };
  refresh();

  offerPhrase(() => deck.phrase(
    "Who plays next?",
    [mode, mix.name, solo ? "Solo replies" : "Full mix"].join(" · "),
  ), deck.stop);
})();
