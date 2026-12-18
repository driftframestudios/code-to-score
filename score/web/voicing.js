(() => {
  /** @typedef {{id:string,title:string,code:string,path:number[],digest:string,matches:number}} Source */
  /** @typedef {{root:number[],close:number[],leap:number[],backing:Hit[]}} Harmony */
  /** @typedef {{local:boolean,scope:string,pin:string,start:number[],figure:number[],sources:Source[],chords:Record<string,Harmony>,backing:Hit[]}} Book */
  /** @typedef {Patch & {answer:number[],backing:Hit[]}} Pair */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {string} id @param {string} text */
  function write(id, text) {
    if (el(id).textContent !== text) el(id).textContent = text;
  }
  /** @type {Score & Book} */
  const score = JSON.parse(el("data").textContent || "");
  const chord = select("chord"),
    register = select("register");
  for (const name of Object.keys(score.chords)) chord.add(new Option(name));
  const target = () => score.chords[chord.value];
  /** @param {number} pitch */
  function name(pitch) {
    const letters = ["C", "C♯", "D", "D♯", "E", "E♯", "F♯", "G", "G♯", "A", "A♯", "B"];
    return letters[pitch % 12] + (Math.floor(pitch / 12) - 1);
  }
  /** @param {number} pitch */
  const degree = (pitch) =>
    ["root", "3rd", "5th", "7th"][target().root.findIndex((n) => n % 12 === pitch % 12)];
  const opening = score.figure.map((i) => score.start[i]);
  const roles = {
    nearest: "Nearest motif",
    rule: "Local rule",
    recorded: "Recorded example",
    model: proposals.hosted ? proposals.provider : "AI answer",
  };
  /** @typedef {keyof typeof roles} Route */
  /** @type {Source|undefined} */
  let source;
  /** @type {Pair} */
  let mix;
  let revision = 0;

  // Distances compare each candidate with the fixed opening, independent of the pool.
  const pool = score.sources.map((row) => {
    const label = document.createElement("label");
    const allowed = document.createElement("input");
    allowed.type = "checkbox";
    allowed.checked = true;
    allowed.setAttribute("aria-label", "Allow " + row.title);
    const rank = document.createElement("span");
    const shape = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    shape.setAttribute("aria-hidden", "true");
    shape.setAttribute("viewBox", "0 0 120 32");
    const points = row.path.map((v, i) => [4 + i * 16, 28 - v * 8]).join(" ");
    shape.innerHTML = `<polyline points="${points}" fill="none" stroke="currentColor" stroke-width="4" stroke-linejoin="round"/>`;
    label.append(allowed, row.title, shape, rank);
    el("pool").append(label);
    return { row, allowed, rank };
  });
  const eligible = () => pool.filter((s) => s.allowed.checked).map((s) => s.row);

  /** @type {Map<number,HTMLElement>} */
  const keys = new Map();
  const white = [0, 2, 4, 5, 7, 9, 11];
  let count = 0;
  for (let pitch = 59; pitch <= 88; pitch++) {
    const key = document.createElement("i");
    const natural = white.includes(pitch % 12);
    if (!natural) key.classList.add("black");
    key.style.left = ((count - (natural ? 0 : 0.33)) / 18) * 100 + "%";
    key.style.width = ((natural ? 1 : 0.66) / 18) * 100 + "%";
    if (natural) count++;
    if (score.start.includes(pitch)) key.classList.add("held");
    keys.set(pitch, key);
    el("keys").append(key);
  }
  const steps = Array.from({ length: 8 }, (_, i) => {
    const step = document.createElement("button");
    step.addEventListener("click", () => void strike(i));
    el("steps").append(step);
    return step;
  });
  /** @param {number[]} notes */
  function plot(notes) {
    const path = notes.map((pitch, i) => [45 + i * 90, 140 - (pitch - 59) * 4.5]);
    return (
      `<polyline points="${path.join(" ")}" stroke="currentColor" stroke-width="4" stroke-linejoin="round" fill="none"/>` +
      path
        .map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="9" fill="currentColor" data-step="${i}"/>`)
        .join("")
    );
  }
  /** @param {number[]} voicing */
  function diagram(voicing) {
    for (const [pitch, key] of keys) {
      key.classList.toggle("same", voicing.includes(pitch) && score.start.includes(pitch));
      key.classList.toggle("moved", voicing.includes(pitch) && !score.start.includes(pitch));
    }
    el("contour").innerHTML = `<g color="var(--coral)">${plot(mix.answer)}</g>
       <g color="var(--mint)" opacity=".76" stroke-dasharray="6 5">${plot(opening)}</g>`;
    steps.forEach((step, i) => {
      const note = mix.answer[i];
      step.disabled = !source;
      step.classList.toggle("different", !!note && !score.start.includes(note));
      step.innerHTML = note ? `<b>${i + 1}</b>${name(note)}<span>${degree(note)}</span>` : "–";
    });
    const first = mix.answer.findIndex((p, i) => p !== opening[i]);
    const closest = eligible()[0];
    const delta = closest ? mix.answer.findIndex((p, i) => p !== target().close[closest.path[i]]) : -1;
    write(
      "compare",
      delta < 0
        ? ""
        : `Compared with the close local rule, the first different pluck lands ${delta * 250} ms into bar 2.`,
    );
    write(
      "first",
      first < 0
        ? "The bass and drums keep time."
        : `First lead change from bar 1 at eighth ${first + 1}, ${first * 250} ms into bar 2. ${name(opening[first])} becomes ${name(mix.answer[first])}.`,
    );
    const travel = voicing.map((n, i) => n - score.start[i]);
    write(
      "moves",
      source
        ? `From low to high, the four voices move ${travel.join(", ")} semitones. Bass lands on ${name(target().root[0] - 24)}.`
        : "",
    );
    const imports =
      source?.id === "dance"
        ? "from score.afterglow_cues import ARPEGGIO"
        : "from score.arpeggio import indices";
    write(
      "source",
      source
        ? `${imports}\npath = ${source.code}\nnotes = (${voicing.join(", ")})\nanswer = tuple(notes[i] for i in path)\n# ${mix.answer.join(", ")}`
        : "Allow a source to inspect its notes.",
    );
    write("version", source ? `${source.title} · ${source.digest.slice(0, 10)} · revision ${revision}` : "");
  }

  /** @param {Take} take @returns {Hit[]} */
  function events(take) {
    const pair = /** @type {Pair} */ (take.patch);
    const result = [...(take.bar ? pair.backing : score.backing)];
    (take.bar ? pair.answer : opening).forEach((pitch, i) =>
      result.push([score.bars[take.bar].edges[i], String(pitch), 0.23, 0.2]),
    );
    return result;
  }
  /** @param {number} bar @param {number} i */
  function light(bar, i) {
    const pitch = (bar ? mix.answer : opening)[i];
    for (const [n, key] of keys) key.toggleAttribute("data-lit", n === pitch);
    el("contour")
      .querySelectorAll("g")
      .forEach((group, j) =>
        group
          .querySelectorAll("circle")
          .forEach((node, k) => node.toggleAttribute("data-lit", j !== bar && k === i)),
      );
    steps.forEach((step, k) => {
      if (bar === 1 && k === i) step.setAttribute("aria-current", "step");
      else step.removeAttribute("aria-current");
    });
    write("clock", `Bar ${bar + 1} · ${i + 1}`);
    if (!bar) {
      write(
        "trace",
        `Opening · step ${i + 1} → notes[${score.figure[i]}] → ${name(pitch)} · F♯maj7 · MIDI ${pitch}`,
      );
    } else if (source) {
      const p = mix.answer[i];
      write(
        "trace",
        `${source.title} · step ${i + 1} → notes[${source.path[i]}] → ${name(p)} · ${degree(p)} of ${chord.value} · MIDI ${p}`,
      );
    } else write("trace", "Allow a source to bring the pluck back in bar 2.");
  }
  let last = -1;
  function draw() {
    if (!player.playing()) return;
    const { bar, slot } = player.position();
    const tick = bar * 8 + slot;
    if (last !== tick) light(bar, slot);
    last = tick;
    player.draw(draw);
  }
  const player = transport(
    score,
    (bar) => ({ bar, patch: mix, dry: true, solo: false }),
    (bar) => 1 - bar,
    (active, message) => {
      write("play", active ? "Ⅱ Pause" : "▶ Play");
      if (message) write("status", message);
      if (active) {
        last = -1;
        player.draw(draw);
      }
    },
    0,
    events,
  );
  const sample = samplesFor(score);
  /** @type {AudioBufferSourceNode|undefined} */
  let preview;
  let audition = 0;
  function release() {
    audition++;
    preview?.stop();
    preview = undefined;
  }
  /** @param {number} i */
  async function strike(i) {
    if (!source) return;
    player.stop();
    release();
    light(1, i);
    const ticket = audition;
    try {
      const ctx = player.audio();
      await resumeStudioAudio(ctx);
      if (ticket !== audition || document.hidden) return;
      const wave = sample(String(mix.answer[i]));
      const audio = ctx.createBuffer(1, wave.length, score.rate);
      audio.getChannelData(0).set(wave);
      const gain = ctx.createGain();
      gain.gain.value = 0.22;
      preview = ctx.createBufferSource();
      preview.buffer = audio;
      preview.connect(gain).connect(studioSound.output(ctx));
      preview.start();
    } catch {
      if (ticket === audition && !document.hidden)
        write("status", "Check browser audio access, then try a note again.");
    }
  }
  button("play").onclick = () => {
    release();
    if (player.playing()) player.stop();
    else void player.start();
  };
  button("restart").onclick = () => {
    release();
    player.seek(0);
    light(0, 0);
  };
  document.addEventListener("keydown", (event) => {
    if (
      event.ctrlKey ||
      event.metaKey ||
      event.altKey ||
      event.repeat ||
      event.target instanceof HTMLSelectElement
    )
      return;
    if (/^[1-8]$/.test(event.key)) void strike(Number(event.key) - 1);
  });

  /** @type {AbortController|undefined} */
  let pending;
  /** @type {{key:string,id:string}|undefined} */
  let cache;
  function scope() {
    return {
      scope: score.scope,
      pin: proposals.hosted ? "score-cloud/v1" : proposals.pin,
      revision,
      chord: chord.value,
      register: register.value,
      sources: Object.fromEntries(eligible().map((row) => [row.id, row.digest])),
    };
  }
  function retire() {
    pending?.abort();
    pending = undefined;
    el("status").classList.remove("is-loading");
    button("cancel").hidden = true;
  }
  /** @param {Route} route @param {Source|undefined} row @param {string} message */
  function show(route, row, message) {
    retire();
    release();
    source = row;
    const harmony = target();
    const notes =
      route === "nearest" ? harmony.root : register.value === "close" ? harmony.close : harmony.leap;
    mix = {
      answer: row ? row.path.map((index) => notes[index]) : [],
      backing: harmony.backing,
      guitar: [],
      plucks: [],
      level: 0,
      attack: 0,
      branch: "if",
    };
    player.seek(0);
    write("mode", row ? roles[route] + " · " + row.title : "Backing only");
    write("status", row ? message : "Allow a source to hear a new answer.");
    write("to", chord.value);
    for (const id of Object.keys(roles)) {
      button(id).setAttribute("aria-pressed", String(!!row && id === route));
    }
    diagram(row ? notes : []);
    light(0, 0);
  }
  /** @param {string} message */
  function rule(message) {
    show("rule", eligible()[0], message);
  }
  function change() {
    revision++;
    cache = undefined;
    write("model", proposals.ask);
    let rank = 0;
    for (const { row, allowed, rank: label } of pool) {
      label.textContent = allowed.checked ? `#${++rank} · ${row.matches}/8` : "Off";
    }
    write("matches", rank + " eligible");
    for (const id of ["nearest", "rule", "model"]) button(id).disabled = !rank;
    button("recorded").disabled = !eligible().some((row) => row.id === "turn");
    rule(
      pending
        ? "Request cancelled. The local rule now uses your current chord and sources."
        : "Local rule ready. Press Play to hear both bars.",
    );
  }
  for (const field of [chord, register, ...pool.map((s) => s.allowed)]) field.onchange = change;
  button("nearest").onclick = () =>
    show("nearest", eligible()[0], "The closest pattern uses the root-position chord.");
  button("rule").onclick = () => rule("Local rule restored. The first bar stays the same.");
  /** @param {string} message */
  function keepPlaying(message) {
    retire();
    write("status", message + " Keep this take or try Local rule.");
  }
  button("cancel").onclick = () => keepPlaying("Request cancelled.");
  button("model").hidden = !score.local;
  if (score.local)
    proposals.disclose(
      "model",
      "Cloudflare AI uses the chord, pitch range and available patterns in this version of the score to pick an arpeggio for bar 2.",
    );

  /** @param {boolean} live */
  async function ask(live) {
    retire();
    if (live && !proposals.hosted && !proposals.pin) {
      keepPlaying("Wait for the local model setup, then try again.");
      return;
    }
    const key = JSON.stringify(scope());
    const deadline = performance.now() + 10000;
    /** @param {unknown} id @param {string} label */
    function accept(id, label) {
      if (performance.now() >= deadline) {
        keepPlaying("Time ran out.");
        return;
      }
      const row = eligible().find((s) => s.id === id);
      if (!row || JSON.stringify(scope()) !== key) {
        keepPlaying("Check the selected sources and chord before asking again.");
        return;
      }
      if (live) {
        cache = { key, id: row.id };
        write("model", "Replay AI answer");
      }
      show(live ? "model" : "recorded", row, label);
    }
    if (live && cache?.key === key) {
      accept(cache.id, proposals.hosted
        ? "Replaying the Cloudflare choice saved in this tab."
        : "Replaying this tab’s answer from " + proposals.provider + ".");
      return;
    }
    const controller = new AbortController();
    pending = controller;
    el("status").classList.toggle("is-loading", !live);
    button("cancel").hidden = false;
    write(
      "status",
      live ? "Keep playing the current chord while you wait." : "Rehearsing a recorded choice with a short simulated wait…",
    );
    const timer = window.setTimeout(() => {
      if (pending === controller) keepPlaying("Time ran out.");
    }, 10000);
    try {
      if (!live) {
        await new Promise((resolve) => setTimeout(resolve, 1500));
        if (controller === pending)
          accept("turn", "Recorded choice · Turn. This example uses a fixed reply.");
      } else {
        const result = await proposals.send("/voicing", key, controller.signal);
        if (controller !== pending) return;
        if (Object.keys(result).length !== 1 || typeof result.source !== "string") throw new Error();
        accept(result.source, proposals.provider + " chose the pattern. Press Local rule to compare.");
      }
    } catch (error) {
      if (controller === pending) keepPlaying(proposals.recovery(error));
    } finally {
      clearTimeout(timer);
    }
  }
  button("recorded").onclick = () => void ask(false);
  button("model").onclick = () => void ask(true);
  function leave() {
    release();
    if (pending) keepPlaying("Request cancelled.");
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) leave();
  });
  window.addEventListener("pagehide", leave);
  change();

  offerPhrase(
    () => player.phrase("Hold the common tones", chord.value + " · " + el("mode").textContent),
    () => {
      release();
      player.stop();
    },
  );
})();
