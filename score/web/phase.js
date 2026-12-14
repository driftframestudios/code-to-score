(() => {
  /** @typedef {{notes:[number,number][],pulses:number[],edges:number[]}} Measure */
  /** @typedef {{bars:Measure[],returnBars:number,returnFrame:number}} Chart */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const pick = (id) => /** @type {HTMLSelectElement} */ (el(id));
  const form = /** @type {HTMLFormElement} */ (document.querySelector("form"));
  const song = /** @type {Score & {notes:number[],charts:Record<string,Chart>}} */ (
    JSON.parse(el("data").textContent || "")
  );
  const orbit = /** @type {SVGSVGElement} */ (document.querySelector("#orbit"));
  const labels = ["F♯4", "A♯4", "C♯5", "E♯5", "F♯5", "A♯5", "C♯6"];
  /** @type {ReturnType<typeof transport>} */
  let deck;
  /** @type {Chart} */
  let chart;
  let painted = -1,
    partSize = 3,
    shift = 0;
  /** @param {string} tag @param {Record<string,number|string>} attributes @param {string} [text] */
  function shape(tag, attributes, text = "") {
    const node = document.createElementNS(orbit.namespaceURI, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, String(value));
    node.textContent = text;
    orbit.append(node);
    return node;
  }
  /** @param {number} bar */
  function dial(bar) {
    const measure = chart.bars[bar],
      size = measure.edges[1];
    const groupBar = bar % chart.returnBars;
    orbit.replaceChildren();
    for (const r of [129, 88])
      shape("circle", { cx: 180, cy: 151, r, fill: "none", stroke: "#586388", "stroke-width": 2 });
    for (const time of measure.pulses) {
      const a = (time / size) * 2 * Math.PI;
      shape("circle", {
        cx: 180 + 129 * Math.sin(a),
        cy: 151 - 129 * Math.cos(a),
        r: 9,
        fill: "var(--gold)",
      });
    }
    for (const [time, index] of measure.notes) {
      const a = (time / size) * 2 * Math.PI;
      const x = 180 + 88 * Math.sin(a),
        y = 151 - 88 * Math.cos(a);
      shape("rect", {
        x: x - 14,
        y: y - 11,
        width: 28,
        height: 22,
        rx: index === 0 ? 1 : 10,
        fill: index === 0 ? "var(--coral)" : "var(--mint)",
        transform: index === 0 ? `rotate(45 ${x} ${y})` : "",
      });
      shape("text", { x, y: y + 5, "font-size": 14, fill: "var(--ink)" }, String((index + shift) % partSize));
    }
    shape("text", { id: "note", x: 180, y: 153, "font-size": 32, fill: "var(--paper)" });
    shape(
      "text",
      { x: 180, y: 175, "font-size": 12, fill: "var(--mint)" },
      `Bar ${groupBar + 1} / ${chart.returnBars}`,
    );
    shape("line", { id: "hand", x1: 180, y1: 6, x2: 180, y2: 90, stroke: "white", "stroke-width": 3 });
    const first = Math.floor(groupBar / 8) * 8,
      last = Math.min(first + 8, chart.returnBars);
    const strip = el("bars");
    strip.replaceChildren();
    for (let i = first; i < last; i++) {
      const tile = document.createElement("span");
      tile.textContent = String(i + 1);
      if (i === groupBar) tile.className = "active";
      strip.append(tile);
    }
    el("horizon").textContent =
      `Bars ${first + 1}–${last} of ${chart.returnBars} · First group pitch ${labels[shift]}`;
    painted = bar;
  }
  function paint() {
    const { bar, progress, offset } = deck.position();
    if (bar !== painted) dial(bar);
    const frame = Math.round(offset * song.rate),
      active = chart.bars[bar].notes.findLast(([time]) => time <= frame);
    const i =
      active?.[1] ?? chart.bars[(bar + chart.bars.length - 1) % chart.bars.length].notes.at(-1)?.[1] ?? 0;
    el("note").textContent = pick("sound").value === "off" ? "Click" : labels[(i + shift) % partSize];
    el("hand").setAttribute("transform", `rotate(${360 * progress} 180 151)`);
    el("clock").textContent = `Bar ${(bar % chart.returnBars) + 1} · ${pick("tempo").value} BPM`;
    if (deck.playing()) deck.draw(paint);
  }
  function build() {
    const resume = deck?.playing();
    deck?.dispose();
    const [grid, count, meter, bpm] = ["grid", "group", "meter", "tempo"].map((k) => pick(k).value);
    chart = song.charts[[grid, count, meter, bpm].join(":")];
    partSize = Number(count);
    shift = Number(pick("shift").value) % partSize;
    pick("shift").replaceChildren(...labels.slice(0, partSize).map((name, i) => new Option(name, String(i))));
    pick("shift").value = String(shift);
    const mono = /** @type {HTMLInputElement} */ (el("mono")).checked;
    const sound = pick("sound").value;
    const rows = chart.bars.map(({ edges, notes, pulses }) => {
      /** @type {Hit[]} */
      const bed = [[0, "bar", 0.32, 0.32]];
      for (const at of pulses) bed.push([at, "pulse", 0.32, 0.32]);
      if (sound !== "off")
        for (const [at, index] of notes) {
          const pitch = song.notes[(index + shift) % partSize];
          const gain = (index === 0 ? 0.68 : 0.45) * (sound === "pad" ? 0.48 : 1);
          const pan = mono ? 0 : index % 2 ? 0.23 : -0.23;
          bed.push([at, sound + "-" + pitch, gain * (1 - pan), gain * (1 + pan)]);
        }
      return { edges, bed, name: meter, drums: [], guitar: [], plucks: [] };
    });
    const patch = /** @type {Patch} */ ({ attack: 0, level: 0, branch: "if", plucks: [], guitar: [] });
    deck = transport(
      { ...song, bars: rows, returnBars: chart.returnBars },
      (bar) => ({ bar, patch, solo: false, dry: false }),
      (bar, direction) => (bar + rows.length + direction) % rows.length,
      (playing, message) => {
        el("play").textContent = playing ? "Pause" : "▶ Play";
        el("message").textContent = message || "Changing a setting restarts both parts together.";
        deck.draw(paint);
      },
      0,
      () => [],
    );
    const ticks = grid === "cross" ? 16 : grid === "eighth" ? 6 : 4;
    const width = meter === "4/4" ? 48 : 42;
    el("sentence").textContent =
      grid === "cross"
        ? "Three evenly spaced attacks span four quarter notes."
        : grid === "eighth"
          ? "Two attacks fit in a quarter. The accent moves with the group."
          : "Three attacks fit inside every quarter.";
    el("return").textContent =
      `Together after ${chart.returnBars} ${chart.returnBars === 1 ? "bar" : "bars"} · ${(chart.returnFrame / song.rate).toFixed(3)} s`;
    el("calc").textContent =
      `group = ${partSize} * ${ticks}\nperiod = lcm(group, 12, ${width})  # ${width * chart.returnBars} ticks\nround(Fraction(period * 60 * 48000, 12 * ${bpm}))\n# frame ${chart.returnFrame.toLocaleString("en-US")}`;
    painted = -1;
    el("message").textContent = "Changing a setting restarts both parts together.";
    paint();
    if (resume) void deck.start();
  }
  form.reset();
  form.onchange = build;
  el("play").onclick = () => (deck.playing() ? deck.stop() : void deck.start());
  el("reset").onclick = () => {
    deck.stop();
    form.reset();
    pick("shift").value = "0";
    build();
  };
  build();

  // The dial pages through long cycles eight bars at a time. Keep the exact
  // sample phase when a fractional tempo spans multiple returns.
  offerPhrase(() => {
    const current = deck.position().bar;
    const start = current % chart.returnBars;
    const first = start - (start % 8);
    const count = Math.min(8, chart.returnBars - first);
    return deck.phrase(
      count === 1 ? "Crossing point · bar " + (first + 1) : `Crossing point · bars ${first + 1}–${first + count}`,
      `${pick("meter").value} · ${pick("tempo").value} BPM · ${pick("grid").value} · group of ${partSize} · ${pick("sound").value}`,
      current - start + first, count,
    );
  }, () => deck.stop());
})();
