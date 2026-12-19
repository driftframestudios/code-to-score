(() => {
  /** @typedef {{id:string,beat:number,duration:number,pitch:number,level:number}} Note */
  /** @typedef {{span:number,notes:Note[],stages:Note[][]}} Plan */
  /** @typedef {Record<string,string>} Bank */
  /** @typedef {{bpm:number,rate:number,ppq:number,midi:number[][],pickups:Record<string,Note>,plans:Record<string,Record<string,Plan>>,bank:Bank,cloudUrl:string,code:string}} Book */
  /** @typedef {{pan:number,gain:number,decay:number}} Hat */
  /** @typedef {{id:string,key:string,time:number,span:number,level:number,pan:number,attack:number,sustain?:boolean,hat?:number}} EventSpec */
  /** @typedef {EventSpec & {wave:AudioBuffer}} VoiceSpec */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {string} id */
  const value = (id) => select(id).value;
  /** @param {string} id @param {string} text */
  function write(id, text) {
    if (el(id).textContent !== text) el(id).textContent = text;
  }
  /** @param {string} text */
  const status = (text, loading = false) => {
    write("status", text);
    el("status").classList.toggle("is-loading", loading);
  };
  /** @type {Book} */
  const book = JSON.parse(el("data").textContent || "");
  const beat = 60 / book.bpm;
  let cut = false,
    chosen = 0,
    revision = 0,
    busy = false,
    frame = 0;
  const defaults = () =>
    Array.from({ length: 8 }, (_, i) => ({
      pan: i % 2 ? 24 : -24,
      gain: i % 2 ? 38 : 68,
      decay: i % 2 ? 55 : 105,
    }));
  let hats = defaults();
  const shared = () => value("storage") === "shared";
  const cloud = () => value("instrument") === "cloud" && value("solo") !== "hat";
  const plan = () => book.plans[value("layout")][cut ? "cut" : "trail"];
  const pick = () => book.pickups[value("velocity")];
  const notes = () => plan().notes.map((n) => (n.id.endsWith("/Call/1") ? { ...n, level: pick().level } : n));
  const stages = ["compile", "validate", "prepare", "schedule"];
  let step = 0,
    log = "";
  /** @type {EventSpec[]} */
  let events = [];
  /** @type {VoiceSpec[]} */
  let prepared = [];
  /** @type {AudioContext|undefined} */
  let device;
  /** @type {AudioBuffer|undefined} */
  let rendered;
  /** @type {Bank|undefined} */
  let organ;
  /** @type {AbortController|undefined} */
  let pending;
  /** @typedef {{voices:VoiceSpec[],mix?:AudioBuffer,span:number,version:number}} Tape */
  /** @typedef {{nodes:AudioBufferSourceNode[],start:number,end:number,output:GainNode,tape:Tape}} Pass */
  /** @type {Pass|undefined} */
  let playing;
  /** @type {Pass|undefined} */
  let next;
  /** @type {Tape|undefined} */
  let ready;
  let clock = 0;
  const loop = /** @type {HTMLInputElement} */ (el("loop"));

  // Proxy. Request the companion instrument only on Prepare, even on file URLs.
  /** @param {AbortSignal} signal @returns {Promise<Bank>} */
  function loadOrgan(signal) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      function release() {
        button("release").onclick = null;
        button("release").hidden = true;
        script.onload = script.onerror = null;
        script.remove();
        signal.removeEventListener("abort", fail);
        clearTimeout(timer);
      }
      function fail() {
        release();
        reject(Error("Choose Reed keys or reload to retry Cloud organ. Offline, keep patchbay-cloud.js beside patchbay.html."));
      }
      const timer = setTimeout(fail, 12000);
      script.onerror = fail;
      async function collect() {
        try {
          const clips = await readSamples(script.dataset.bank || "");
          if (signal.aborted) return;
          const data = Object.fromEntries(Array.from(clips, ([key, bytes]) => [key, soundText(bytes)]));
          for (const { pitch } of plan().notes)
            if (typeof data[pitch] !== "string" || data[pitch].length !== book.bank[pitch].length)
              throw Error();
          release();
          resolve(data);
        } catch {
          fail();
        }
      }
      script.onload = () => {
        if (!hold.checked) {
          collect();
          return;
        }
        clearTimeout(timer);
        write("sample", "Sample delivered. Waiting to decode.");
        status("Choose Decode samples to load Cloud organ, or close the rack.");
        button("release").hidden = false;
        button("release").onclick = collect;
      };
      signal.addEventListener("abort", fail, { once: true });
      script.src = book.cloudUrl;
      document.head.append(script);
    });
  }

  /** @param {Note} n */
  function voice(n) {
    const call = n.id.includes("/Call/"),
      echo = n.id.includes("·");
    const hold = value("style") === "hold";
    const span = n.duration * beat;
    return {
      id: n.id,
      key: String(n.pitch),
      time: (n.beat + 0.5) * beat,
      span: hold ? span : Math.min(0.21, span),
      attack: hold ? 0.038 : 0.004,
      sustain: hold,
      level: n.level * (call ? 0.31 : 0.225),
      pan: call ? -0.28 : echo ? -0.48 : n.id.includes("/A/") ? 0.2 : 0.57,
    };
  }
  /** @returns {EventSpec[]} */
  function compile() {
    const solo = value("solo");
    /** @type {EventSpec[]} */
    const tape = notes()
      .filter((n) => solo === "mix" || (solo === "reply" && n.id.includes("/Reply/")))
      .map(voice);
    if (solo === "mix") {
      for (let i = 0; i < 2 * plan().span; i++) {
        const time = (i + 0.5) * beat;
        const key = i % 2 ? "rim" : "kick";
        tape.push({
          key,
          id: key + i,
          time,
          span: i % 2 ? 0.14 : 0.46,
          attack: 0.002,
          pan: 0,
          level: i % 2 ? 0.1 : 0.23,
        });
        if (i % 2 === 0)
          tape.push({
            key: i % plan().span < 4 ? "low" : "high",
            id: "bass" + i,
            time,
            span: 0.8,
            attack: 0.008,
            level: 0.22,
            pan: 0,
          });
      }
    }
    if (solo !== "reply")
      hats.forEach((h, i) =>
        tape.push({
          id: "Hat/" + (i + 1),
          hat: i,
          key: "hat",
          time: ((solo === "hat" ? 0 : 2.5) + i / 4) * beat,
          span: h.decay / 1000,
          level: h.gain * 0.002,
          attack: 0.001,
          pan: h.pan / 100,
        }),
      );
    return tape.sort((a, b) => a.time - b.time);
  }
  const duration = (line = events) =>
    value("solo") === "hat" ? Math.max(1, ...line.map((e) => e.time + e.span)) : extent() * beat;
  function validate(line = events) {
    const unique = new Set(line.map((e) => e.id));
    if (
      !line.length ||
      unique.size !== line.length ||
      line.some(
        (e) =>
          !Object.hasOwn(book.bank, e.key) ||
          ![e.time, e.span, e.attack, e.level, e.pan].every(Number.isFinite) ||
          e.time < 0 ||
          e.span <= e.attack ||
          e.time + e.span > 12 ||
          e.level < 0 ||
          e.level > 1 ||
          Math.abs(e.pan) > 1,
      )
    )
      throw Error("Check the patch timing and waveform names.");
  }
  /** @param {BaseAudioContext} ctx @param {string} raw */
  function decode(ctx, raw) {
    const bytes = atob(raw);
    const wave = ctx.createBuffer(1, bytes.length / 2, book.rate);
    const f = wave.getChannelData(0);
    for (let i = 0; i < f.length; i++) {
      const x = bytes.charCodeAt(2 * i) + 256 * bytes.charCodeAt(2 * i + 1);
      f[i] = (x >= 32768 ? x - 65536 : x) / 32767;
    }
    return wave;
  }
  /** @param {BaseAudioContext} ctx @param {Bank} bank */
  function bind(ctx, bank, line = events) {
    /** @type {Map<string,AudioBuffer>} */
    const pool = new Map();
    return line.map((e) => {
      const key = e.key === "hat" && !shared() ? e.id : e.key;
      const wave = pool.get(key) ?? decode(ctx, bank[e.key]);
      pool.set(key, wave);
      if (wave.duration + 1e-6 < e.span) throw Error("Rebuild the sample bank before playing.");
      return { ...e, wave };
    });
  }

  // Bridge. Both renderers receive exactly the same identities and envelopes.
  /** @param {BaseAudioContext} ctx @param {AudioNode} output @param {number} at @param {VoiceSpec[]} voices */
  function connect(ctx, output, at, voices) {
    return voices.map((v) => {
      const node = ctx.createBufferSource(),
        env = ctx.createGain(),
        pan = ctx.createStereoPanner();
      node.buffer = v.wave;
      pan.pan.value = v.pan;
      node.connect(env).connect(pan).connect(output);
      const t = at + v.time;
      env.gain.setValueAtTime(0, t);
      env.gain.linearRampToValueAtTime(v.level, t + v.attack);
      if (v.sustain) env.gain.linearRampToValueAtTime(v.level * 0.85, t + v.span - 0.04);
      env.gain.linearRampToValueAtTime(0, t + v.span);
      node.start(t, 0, v.span);
      return node;
    });
  }
  /** @param {EventSpec[]} line */
  function mixContext(line) {
    return new OfflineAudioContext(2, Math.round(duration(line) * book.rate), book.rate);
  }
  /** @param {OfflineAudioContext} offline @param {VoiceSpec[]} voices */
  function bounce(offline, voices) {
    connect(offline, offline.destination, 0, voices);
    return offline.startRendering();
  }
  /** @param {number} ticket */
  async function prepare(ticket) {
    const ctx = (device ??= studioAudioContext({ sampleRate: book.rate }));
    await resumeStudioAudio(ctx);
    if (ticket !== revision) return;
    if (cloud() && !organ) {
      pending = new AbortController();
      hold.disabled = true;
      status(
        playing
          ? "Loading Cloud organ… The current patch keeps playing."
          : "Loading Cloud organ… Stop or close the rack to cancel.",
        true,
      );
      write("sample", "Requesting the sample bank…");
      const loaded = await loadOrgan(pending.signal);
      if (ticket !== revision) return;
      pending = undefined;
      organ = loaded;
    }
    prepared = bind(ctx, cloud() ? { ...book.bank, ...organ } : book.bank);
    storage();
    if (value("backend") === "offline") {
      status("Rendering the stereo mix…", true);
      const mix = await bounce(mixContext(events), prepared);
      if (ticket === revision) rendered = mix;
    }
  }
  /** @param {AudioContext} ctx @param {Tape} tape @param {number} at */
  function cue(ctx, tape, at) {
    const output = ctx.createGain();
    const nodes = [];
    if (tape.mix) {
      const node = ctx.createBufferSource();
      node.buffer = tape.mix;
      node.connect(output);
      node.start(at);
      nodes.push(node);
    } else nodes.push(...connect(ctx, output, at, tape.voices));
    if (ctx.currentTime >= at) {
      for (const source of nodes) source.stop();
      throw Error("The notes missed their cue. Choose Offline mix and press Audition again.");
    }
    output.connect(studioSound.output(ctx));
    return { nodes, start: at, end: at + tape.span, output, tape };
  }
  /** @param {Pass} pass */
  function retire(pass) {
    pass.output.disconnect();
    pass.nodes.forEach((n) => n.stop());
  }
  function report() {
    if (!playing || busy) return;
    if (!loop.checked) status("Playing once. Turn on Loop to repeat.");
    else if (playing.tape !== ready)
      status("The rack shows your edit. Listen for it on the next available pass.");
    else status("Looping Double Take. Edit the rack to change the next pass.");
  }
  // The timer prepares audio ahead of time. The device owns the exact boundary.
  function advance() {
    if (!playing || !device) return;
    if (device.state !== "running") {
      stop();
      status("Audio paused. Audition again when ready.");
      return;
    }
    const now = device.currentTime;
    if (next && now >= next.start) {
      playing.output.disconnect();
      playing = next;
      next = undefined;
      report();
    }
    if (!loop.checked) {
      if (next) retire(next);
      next = undefined;
      return;
    }
    const lead = playing.end - now;
    const tape = ready ?? playing.tape;
    if (lead > 0.4 || (next && (next.tape === tape || lead < 0.07))) return;
    try {
      const queued = cue(device, tape, playing.end);
      if (next) retire(next);
      next = queued;
    } catch {
      stop();
      status("The next pass was late. Audition again to restart.");
    }
  }
  function schedule() {
    const ctx = device;
    if (!ctx || ctx.state !== "running") throw Error("Check audio access and audition again.");
    ready = { voices: prepared, mix: rendered, span: duration(), version: revision };
    if (playing) return;
    playing = cue(ctx, ready, ctx.currentTime + 0.065);
    clock = window.setInterval(advance, 50);
    document.body.classList.add("playing");
    paint();
  }
  function withdraw() {
    ++revision;
    busy = false;
    pending?.abort();
    pending = undefined;
    ready = undefined;
    prepared = [];
    events = [];
    rendered = undefined;
    step = 0;
    log = "";
  }
  function stop() {
    withdraw();
    clearInterval(clock);
    if (playing) retire(playing);
    if (next) retire(next);
    playing = next = undefined;
    cancelAnimationFrame(frame);
    document.body.classList.remove("playing");
    write("clock", "0.00 s");
    refresh();
  }
  /** @param {boolean} all */
  async function run(all) {
    if (busy || (playing && !all) || el("rack").hidden) return;
    if (all && !playing) stop();
    const ticket = revision;
    busy = true;
    controls();
    try {
      do {
        if (step === 0) {
          log = "";
          prepared = [];
          rendered = undefined;
          events = compile();
        }
        if (step === 1) validate();
        if (step === 2) await prepare(ticket);
        if (ticket !== revision) return;
        if (step === 3) schedule();
        const detail = [
          events.length + " events",
          "IDs and timing checked",
          value("backend") === "offline" ? "Stereo mix ready" : "Live voices ready",
          "Scheduled",
        ][step];
        log += (log ? " → " : "") + detail;
        step++;
        write("log", log);
        if (!playing) status(detail + ". Continue below or press Audition.");
      } while (all && step < 4);
    } catch (error) {
      if (ticket !== revision) return;
      stop();
      status(error instanceof Error ? error.message : "Check audio access and try again.");
    } finally {
      if (ticket === revision) {
        busy = false;
        if (playing) advance();
        report();
        controls();
        storage();
      }
    }
  }
  function controls() {
    button("audition").disabled = busy || !!playing;
    button("stop").disabled = !busy && !playing && !step;
    stages.forEach((name, i) => {
      button(name).disabled = busy || !!playing || i !== step;
      button(name).setAttribute("aria-current", i === step ? "step" : "false");
    });
    write("log", log || "Ready to compile.");
  }
  const hitButtons = hats.map((_, i) => {
    const b = document.createElement("button");
    b.textContent = String(i + 1);
    b.setAttribute("aria-label", "Hat " + (i + 1));
    b.onclick = () => {
      chosen = i;
      storage();
    };
    el("hits").append(b);
    return b;
  });
  /** @param {keyof Hat} key @param {string} name @param {number} min @param {number} max @param {string} unit */
  function slider(key, name, min, max, unit) {
    const label = document.createElement("label");
    const input = document.createElement("input"),
      text = document.createElement("span");
    input.type = "range";
    input.id = key;
    input.min = String(min);
    input.max = String(max);
    input.oninput = () => {
      hats[chosen][key] = input.valueAsNumber;
      change();
    };
    label.append(text, input);
    el("faders").append(label);
    return () => {
      const v = hats[chosen][key];
      text.textContent = name + " " + v + unit;
      input.value = String(v);
    };
  }
  const sliders = [
    slider("pan", "Pan", -100, 100, ""),
    slider("gain", "Gain", 5, 100, "%"),
    slider("decay", "Decay", 25, 160, " ms"),
  ];
  function storage() {
    const buffers = new Set(prepared.filter((v) => v.key === "hat").map((v) => v.wave));
    const count = buffers.size || (shared() ? 1 : 8);
    const bytes = buffers.size
      ? [...buffers].reduce((sum, b) => sum + b.length * 4, 0)
      : count * raw.length * 2;
    write(
      "memory",
      count +
        (count === 1 ? " wave" : " waves") +
        " · " +
        bytes.toLocaleString("en-US") +
        " B" +
        (buffers.size ? " allocated" : " planned"),
    );
    if (!pending) write("sample", organ ? "Cloud organ ready." : "Cloud organ loads on first use.");
    hitButtons.forEach((b, i) => {
      b.setAttribute("aria-pressed", String(i === chosen));
      b.style.setProperty("--width", Math.round(hats[i].decay * 0.34 + 14) + "%");
      b.style.setProperty("--pan", hats[i].pan * 0.18 + "%");
    });
    sliders.forEach((f) => f());
    const h = hats[chosen];
    const x = h.decay * 2;
    const y = h.gain * 0.265;
    el("envelope").setAttribute("d", "M0 29L2 " + (29 - y) + "L" + x + " 29L2 " + (29 + y) + "Z");
    el("load-test").hidden = !cloud() || !!organ;
    hold.disabled = !!pending;
    cursors(-1);
  }
  /** @param {number} time */
  function cursors(time) {
    let cursor = 0;
    hitButtons.forEach((b, i) => {
      const hit = prepared.find((n) => n.hat === i);
      const dt = hit ? time - hit.time : -1;
      b.classList.toggle("on", !!hit && dt >= 0 && dt < hit.span);
      if (i === chosen && hit) cursor = Math.round(Math.max(0, Math.min(hit.span, dt)) * book.rate);
    });
    const x = (cursor * 2 * 1000) / book.rate;
    el("head").setAttribute("d", cursor ? "M" + x + " 0v58" : "");
    write(
      "cursor",
      "Hit " +
        (chosen + 1) +
        " · wave " +
        (shared() ? 1 : chosen + 1) +
        " · cursor " +
        cursor +
        " / " +
        Math.round((hats[chosen].decay * book.rate) / 1000) +
        " frames",
    );
  }
  function paint() {
    if (!playing || !device) return;
    if (device.currentTime >= playing.end) {
      if (!loop.checked && !next) {
        clearInterval(clock);
        playing.output.disconnect();
        write("clock", playing.tape.span.toFixed(2) + " s");
        playing = ready = undefined;
        document.body.classList.remove("playing");
        step = 0;
        status("Take finished. Change a connection or audition again.");
        cursors(-1);
        controls();
        return;
      }
      advance();
      if (!playing) return;
    }
    const elapsed = Math.max(0, device.currentTime - playing.start);
    write("clock", elapsed.toFixed(2) + " s");
    const current = playing.tape.version === revision;
    el("needle").hidden = !current;
    if (current) {
      cursors(elapsed);
      const from = value("solo") === "hat" ? 2.5 : 0;
      el("needle").style.left = (100 * (elapsed / beat + from)) / extent() + "%";
    }
    frame = requestAnimationFrame(paint);
  }
  function extent() {
    return plan().span * 2 + 0.5 + (cut ? 0 : 2);
  }
  /** @param {string} text @param {string} detail */
  function reading(text, detail) {
    const row = document.createElement("div");
    const label = document.createElement("b");
    label.textContent = text;
    row.append(label, detail);
    return row;
  }
  function trace() {
    const stage = Number(value("stage"));
    const list = stage === 3 ? notes() : plan().stages[stage];
    const note = list.find((n) => n.id === value("note")) ?? list.at(-1);
    if (!note) return;
    write(
      "readout",
      note.id +
        "   ·   MIDI " +
        note.pitch +
        "\nBeat " +
        note.beat +
        " → " +
        (note.beat + note.duration) +
        "   ·   level " +
        note.level.toFixed(3) +
        "\n" +
        (stage === 3
          ? "Tape onset " +
            ((note.beat + 0.5) * beat).toFixed(3) +
            " s · voice " +
            Math.round(1000 * voice(note).span) +
            " ms"
          : "Beats from the start of the reply pair"),
    );
    for (const bar of el("roll").querySelectorAll("b")) {
      bar.classList.toggle("picked", bar.getAttribute("data-id") === note.id);
    }
  }
  function inspect() {
    const stage = Number(value("stage"));
    const list = stage === 3 ? notes() : plan().stages[stage];
    const id = value("note");
    select("note").replaceChildren(...list.map((n) => new Option(n.id, n.id)));
    select("note").value = list.find((n) => n.id === id)?.id ?? list[list.length - 1].id;
    trace();
  }
  function refresh() {
    const { span, stages: effects } = plan();
    const held = notes().find((n) => n.id === "1/Call/5");
    const pickup = pick();
    const midi = book.midi;
    const input = el("conversion");
    input.replaceChildren(
      reading(
        "Pickup · MIDI " + pickup.pitch,
        midi[0][0] +
          " → " +
          midi[1][0] +
          " ticks · beat " +
          pickup.beat +
          " → 0 · level " +
          pickup.level.toFixed(3),
      ),
    );
    if (held)
      input.append(
        reading(
          "Held · MIDI " + held.pitch,
          midi[8][0] +
            " → " +
            midi[9][0] +
            " ticks · beat " +
            held.beat +
            " → " +
            (held.beat + held.duration),
        ),
      );
    input.append("Zero velocity releases a note. " + book.ppq + " ticks = 1 beat.");
    write(
      "duration",
      (value("solo") === "hat" ? Math.max(1, 0.875 + hats[7].decay / 1000) : extent() * beat).toFixed(2) +
        " s",
    );
    write(
      "form",
      value("solo") === "hat"
        ? "Hat solo · eight sixteenths from the first call."
        : "Two passes · " + span + " beats each · second pickup at " + (span * beat).toFixed(2) + " s",
    );
    write(
      "parent",
      "A starts on beat 4, B on " +
        (span - 2) +
        ". The next call lands on beat " +
        span +
        " after its pickup.",
    );
    el("group").classList.toggle("parallel", value("layout") === "parallel");
    const chain = el("chain");
    chain.replaceChildren();
    const names = cut ? ["Input", "Delay", "Gate"] : ["Input", "Gate", "Delay"];
    effects.forEach((row, i) => {
      const stage = document.createElement("span"),
        count = document.createElement("b");
      count.textContent = row.length + " hits";
      stage.append(names[i], count);
      chain.append(stage);
      if (i > 0) select("stage").options[i].textContent = "After " + names[i];
    });
    write(
      "tail",
      cut
        ? "Gate closes at the end of each pair. The echoes stop there."
        : "Delay follows the gate. Two more beats ring past the end.",
    );
    const roll = el("roll");
    roll.replaceChildren(el("needle"));
    roll.style.setProperty("--beat", 100 / extent() + "%");
    for (const n of notes()) {
      const lane = n.id.includes("·") ? 3 : n.id.includes("/Call/") ? 0 : n.id.includes("/A/") ? 1 : 2;
      const bar = document.createElement("b");
      bar.className = ["call", "a", "b", "echo"][lane];
      bar.dataset.id = n.id;
      bar.style.left = (100 * (n.beat + 0.5)) / extent() + "%";
      bar.style.width = (100 * n.duration) / extent() + "%";
      bar.style.top = lane * 22 + 13 - (n.pitch - 60) * 0.5 + "px";
      bar.style.opacity = String(Math.min(1, n.level + 0.36));
      roll.append(bar);
    }
    inspect();
    storage();
    controls();
  }
  function change() {
    if (playing && loop.checked) {
      withdraw();
      refresh();
      void run(true);
      return;
    }
    stop();
    status(
      value("solo") === "hat"
        ? "Hat roll changed. Audition all eight hits."
        : "Patch changed. Audition from the pickup.",
    );
  }
  for (const id of ["velocity", "layout", "style", "instrument", "backend", "storage", "solo"])
    select(id).onchange = change;
  select("note").onchange = trace;
  select("stage").onchange = inspect;
  button("swap").onclick = () => {
    cut = !cut;
    change();
  };
  button("reset").onclick = () => {
    for (const id of ["layout", "style", "instrument", "backend", "storage", "solo", "velocity", "stage"]) {
      const input = select(id);
      input.selectedIndex = id === "velocity" ? 1 : id === "stage" ? 3 : 0;
    }
    select("note").replaceChildren();
    cut = false;
    chosen = 0;
    hats = defaults();
    hold.checked = false;
    stop();
    status("Original tape restored.");
  };
  loop.onchange = () => {
    if (loop.checked && playing && !busy && !ready) return change();
    if (!loop.checked && playing && busy) {
      withdraw();
      storage();
    }
    advance();
    report();
    controls();
  };
  button("audition").onclick = () => void run(true);
  stages.forEach((id) => (button(id).onclick = () => void run(false)));
  button("stop").onclick = () => {
    stop();
    status("Stopped. Audition when ready.");
  };
  function closeRack() {
    organ = undefined;
    stop();
    closeStudioAudio(device);
    device = undefined;
    el("rack").hidden = true;
    button("close").hidden = true;
    button("open").hidden = false;
    loop.disabled = true;
    button("audition").disabled = true;
    status("Rack closed. The next audition needs a fresh start.");
    button("open").focus();
  }
  button("close").onclick = closeRack;
  button("open").onclick = () => {
    el("rack").hidden = false;
    button("close").hidden = false;
    loop.disabled = false;
    button("open").hidden = true;
    status("Ready. Audition to play this patch.");
    refresh();
    button("audition").focus();
  };
  function leave() {
    if (!el("rack").hidden && (playing || step || busy)) {
      stop();
      status("Playback stopped. Audition again when ready.");
    }
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) leave();
  });
  window.addEventListener("pagehide", leave);
  const hold = /** @type {HTMLInputElement} */ (el("hold"));
  // One peak per half millisecond of the same PCM used by the eight hits.
  const raw = atob(book.bank.hat);
  const bins = new Float32Array(320);
  for (let i = 0; i < raw.length; i += 2) {
    const n = raw.charCodeAt(i) + 256 * raw.charCodeAt(i + 1);
    const bin = Math.floor((i * bins.length) / raw.length);
    bins[bin] = Math.max(bins[bin], Math.abs(n >= 32768 ? n - 65536 : n) / 32767);
  }
  el("wave").setAttribute(
    "d",
    Array.from(bins, (v, i) => "M" + i + " " + (29 - v * 27) + "v" + v * 54).join(""),
  );
  write("code", book.code);
  registerTake(async () => {
    if (el("rack").hidden) throw Error("Open the rack to bring a take.");
    if (cloud() && !organ) throw Error("Audition Cloud organ and finish decoding, or choose Reed keys.");
    const snapshot = revision;
    const line = compile();
    validate(line);
    const ctx = mixContext(line);
    const bank = cloud() ? { ...book.bank, ...organ } : book.bank;
    const wave = await bounce(ctx, bind(ctx, bank, line));
    if (revision !== snapshot) throw Error("The patch changed. Open the record again.");
    const settings = ["120 BPM"];
    if (value("solo") !== "hat")
      settings.push(
        select("instrument").selectedOptions[0].text,
        value("style"),
        value("layout"),
        cut ? "Delay → Gate" : "Gate → Delay",
        "Pickup " + value("velocity"),
      );
    if (value("solo") !== "reply")
      settings.push("Hat gain/pan/decay " + hats.map((h) => [h.gain, h.pan, h.decay].join("/")).join(" "));
    return [
      {
        label: "Double Take · " + select("solo").selectedOptions[0].text,
        settings: settings.join(" · "),
        rate: book.rate,
        left: wave.getChannelData(0),
        right: wave.getChannelData(1),
        attacks: line
          .filter((hit) => hit.level > 0 && !hit.id.includes("·"))
          .map((hit) => Math.round(hit.time * book.rate)),
      },
    ];
  }, leave);
  refresh();
})();
