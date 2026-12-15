(() => {
  /** @typedef {{id:string,part:string,pitch:number,due:number,hit:Hit}} Attack */
  /** @typedef {{notes:[number|null,string][],wait:(number|null)[],misses:number,gap:number}} Plan */
  /** @typedef {{arrivals:[number,number][],plans:Plan[]}} Trial */
  /** @typedef {{attacks:Attack[],click:Hit[],takes:Record<string,Trial>,policies:string[],options:Record<string,(string|number)[]>,code:Record<string,string>}} Library */
  /** @typedef {Patch & {hits:Hit[][],plan:Plan,index:number}} Mix */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {HTMLElement} button @param {boolean} value */
  const press = (button, value) => button.setAttribute("aria-pressed", String(value));
  /** @param {string} id */
  const on = (id) => el(id).getAttribute("aria-pressed") === "true";
  /** @param {string} tag @param {string} text */
  function node(tag, text) {
    const item = document.createElement(tag);
    item.textContent = text;
    return item;
  }
  const song = /** @type {Score & Library} */ (JSON.parse(el("data").textContent || ""));
  const ids = Object.keys(song.options);
  /** @returns {Trial} */
  const trial = () => song.takes[ids.map((id) => select(id).value).join("|")];
  /** @param {number} pitch */
  function note(pitch) {
    const keys = ["C", "C♯", "D", "D♯", "E", "E♯", "F♯", "G", "G♯", "A", "A♯", "B"];
    return keys[pitch % 12] + (Math.floor(pitch / 12) - 1);
  }
  let policy = 0,
    selected = 8;
  /** @type {Mix} */
  let mix;
  const deck = transport(
    song,
    (bar) => ({ bar, patch: mix, dry: !on("band"), solo: false }),
    (bar) => 1 - bar,
    (playing, message) => {
      slot = -1;
      el("play").textContent = playing ? "Ⅱ Pause" : "▶ Play";
      el("status").textContent = message || "Changes enter on the next available bar.";
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Mix} */ (take.patch).hits[take.bar],
  );

  const switches = song.policies.map((_, i) => {
    const button = document.createElement("button");
    button.onclick = () => {
      policy = i;
      refresh();
    };
    el("policies").append(button);
    return button;
  });
  const pads = song.attacks.map((attack, i) => {
    const button = document.createElement("button");
    if (i % 8 === 0) el("lines").append(node("b", "Bar " + (1 + i / 8) + " · " + song.bars[i / 8].name));
    button.style.setProperty("--height", 12 + (attack.pitch - 50) * 1.7 + "px");
    button.append(node("small", String(i)), node("b", attack.id), node("span", ""));
    button.onclick = () => {
      selected = i;
      trace();
    };
    el("lines").append(button);
    return button;
  });
  /** @param {Plan} plan @param {number} arrival */
  function explain(plan, arrival) {
    const [sent, state] = plan.notes[selected];
    const { due } = song.attacks[selected];
    const owner = plan.notes.findIndex(([at]) => at === due);
    switch (state) {
      case "Queue full":
        return "Rest. The queue was full at arrival.";
      case "Expired":
        return (
          "Rest. " +
          (owner < 0
            ? "The consumer skipped step " + due
            : song.attacks[owner].id + " took the last turn on step " + due) +
          "."
        );
      case "Old take":
        return "Rest. The player discarded a reply from take 1.";
      case "Cancelled":
        return "Rest. The bell part for bar two was cancelled before it entered the queue.";
      case "Barrier":
        return (
          "Rest. Ready at " + sent + ". The barrier needed " + song.attacks[selected ^ 1].id + " as well."
        );
      case "Late arrival":
        return "Rest. The request arrived after its deadline.";
      default:
        return (
          "Released at " +
          sent +
          " after " +
          (Number(sent) - arrival) * 250 +
          " ms. Plays on step " +
          selected +
          "."
        );
    }
  }
  function trace() {
    const { arrivals, plans } = trial();
    const [arrival, take] = arrivals[selected];
    const attack = song.attacks[selected];
    el("title").textContent = attack.id + " · " + attack.part + " · " + note(attack.pitch);
    el("route").textContent =
      "Take " +
      take +
      " · Arrives " +
      arrival +
      " · Due " +
      attack.due +
      " · Target " +
      selected +
      " (" +
      selected * 250 +
      " ms)";
    el("decisions").replaceChildren(
      ...plans.map((plan, i) => {
        const row = node("p", "");
        row.append(node("strong", song.policies[i] + " "), explain(plan, arrival));
        row.classList.toggle("chosen", policy === i);
        return row;
      }),
    );
    pads.forEach((button, i) => press(button, i === selected));
  }
  /** @type {Mix|undefined} */
  let displayed;
  let slot = -1;
  function paint() {
    const now = deck.position();
    const active = /** @type {Mix} */ (now.take.patch);
    if (active !== displayed) {
      displayed = active;
      pads.forEach((pad, i) => {
        const state = active.plan.notes[i][1];
        const { part, id, pitch } = song.attacks[i];
        const name = state === "Plays" ? note(pitch) : "–";
        pad.children[2].textContent = name;
        pad.classList.toggle("rest", state !== "Plays");
        pad.setAttribute(
          "aria-label",
          id + ", " + part + ", step " + i + ", " + note(pitch) + ", " + state,
        );
      });
      slot = -1;
    }
    const current = 8 * now.bar + now.slot;
    if (slot !== current) {
      slot = current;
      el("beat").textContent = "Step " + slot;
      el("live").textContent = song.policies[active.index] + (active !== mix ? " · edit queued" : "");
      pads.forEach((pad, i) => pad.classList.toggle("playing", deck.playing() && slot === i));
    }
    if (deck.playing()) deck.draw(paint);
  }
  /** @param {number|null} value */
  const ms = (value) => (value === null ? "–" : value + " ms");
  function refresh() {
    const { plans } = trial();
    plans.forEach((result, i) => {
      const btn = switches[i];
      press(btn, i === policy);
      const values = ["Guitar wait", "Bell wait", "Misses", "Longest rest"].map((label, j) => {
        const field = node("span", label);
        field.append(
          node("b", [ms(result.wait[0]), ms(result.wait[1]), String(result.misses), ms(result.gap)][j]),
        );
        return field;
      });
      btn.replaceChildren(node("strong", song.policies[i]), ...values);
    });
    const plan = plans[policy];
    const hits = song.bars.map(() => (on("click") ? [...song.click] : []));
    plan.notes.forEach(([, state], i) => {
      if (state === "Plays") hits[Math.floor(i / 8)].push(song.attacks[i].hit);
    });
    mix = { hits, plan, index: policy, guitar: [], plucks: [], level: 0, attack: 0, branch: "if" };
    el("idea").textContent =
      policy === 0
        ? "Give the next turn to the other line if it has work ready."
        : "The earliest deadline wins. " +
          select("first").value +
          " wins a tie, then arrival and slot settle the order.";
    el("code").textContent = song.code[policy === 0 ? "alternate" : "earliest"];
    if (deck.playing()) deck.revise();
    else deck.seek(0);
    trace();
    slot = -1;
    paint();
  }
  el("source").textContent = song.code.schedule + "\n" + song.code.summarize;
  for (const id of ids) {
    const field = select(id);
    for (const item of song.options[id]) field.add(new Option(String(item)));
    field.onchange = refresh;
  }
  for (const id of ["click", "band"])
    el(id).onclick = () => {
      press(el(id), !on(id));
      refresh();
    };
  el("play").onclick = () => {
    if (deck.playing()) deck.stop();
    else void deck.start();
  };
  el("reset").onclick = () => {
    for (const id of ids) select(id).selectedIndex = 0;
    for (const id of ["click", "band"]) press(el(id), true);
    policy = 0;
    selected = 8;
    refresh();
  };
  refresh();

  offerPhrase(() => deck.phrase(
    "Interlock",
    [song.policies[policy], ...ids.map((id) => select(id).value), on("band") ? "band" : "solo", on("click") ? "click" : "no click"].join(" · "),
  ), deck.stop);
})();
