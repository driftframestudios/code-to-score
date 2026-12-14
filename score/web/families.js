(() => {
  /** @typedef {{attack_ms:number}} Attack */
  /** @typedef {{lead:string,answer:string,attack:Attack,delay_ms:number}} Instrument */
  /** @typedef {{tempo:number}} Clock */
  /** @typedef {{patch:Instrument,clock:Clock}} Project */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const input = (id) => /** @type {HTMLInputElement} */ (el(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @type {{bank:Record<string,string>,pitches:number[],rate:number,routes:Record<string,{stages:Instrument[],phrase:[number,string][]}>,examples:Record<string,string>}} */
  const book = JSON.parse(el("data").textContent || "");
  const { preset, replace, stage, example } = {
    preset: select("preset"),
    replace: select("replace"),
    stage: select("stage"),
    example: select("example"),
  };
  const link = input("link"),
    clock = input("clock"),
    loop = input("loop");
  const descriptions = {
    Preset: "A name looks up a factory. A fixed sound can use this table alone.",
    "Factory Method": "The same phrase asks each channel for its lead. ReelChannel changes one method.",
    "Abstract Factory":
      "Each factory supplies a related lead, answer and attack. The four chord tones stay fixed.",
    Builder:
      "Start with a dry note. Add the envelope, then a repeat 125 ms later. Each build snapshots its settings.",
    Prototype:
      "A shallow copy shares the attack object. A deep copy gives B its own envelope. Copy A and move the B slider.",
    Singleton:
      "Try one clock for both studios. A tempo edit now changes both next takes. Turn sharing off to give each project its own clock.",
  };
  const separate = () => ({ tempo: 120 });
  function newProject() {
    return { patch: structuredClone(book.routes.Plain.stages[1]), clock: separate() };
  }
  const a = newProject(),
    b = newProject();
  // Scope the singleton experiment to these two projects.
  function connectClock() {
    b.clock = clock.checked ? a.clock : { ...b.clock };
  }
  book.examples.Singleton = connectClock.toString();
  for (const name of Object.keys(descriptions)) example.add(new Option(name, name));
  /** @param {string} name */
  function explain(name) {
    example.value = name;
    el("code").textContent = book.examples[name];
    el("explain").textContent = descriptions[/** @type {keyof typeof descriptions} */ (name)];
  }
  /** @type {AudioContext|undefined} */
  let context;
  /** @type {Map<string,AudioBuffer>} */
  const samples = new Map();
  /** @type {Set<AudioBufferSourceNode>} */
  const sources = new Set();
  let disposed = false,
    timer = 0,
    ticket = 0,
    frame = 0;
  function stop() {
    ++ticket;
    clearInterval(timer);
    loop.onchange = report;
    cancelAnimationFrame(frame);
    for (const s of sources) {
      s.stop();
      s.disconnect();
    }
    sources.clear();
    el("stop").toggleAttribute("disabled", true);
    el("studios")
      .querySelectorAll(".active")
      .forEach((n) => n.classList.remove("active"));
  }
  /** @param {AudioContext} ctx @param {string} key */
  function sample(ctx, key) {
    const found = samples.get(key);
    if (found) return found;
    const raw = atob(book.bank[key]);
    const data = ctx.createBuffer(1, raw.length / 2, book.rate);
    const wave = data.getChannelData(0);
    for (let i = 0; i < wave.length; i++) {
      const x = raw.charCodeAt(i * 2) + 256 * raw.charCodeAt(i * 2 + 1);
      wave[i] = (x >= 32768 ? x - 65536 : x) / 32767;
    }
    samples.set(key, data);
    return data;
  }
  /** @param {Project[]} targets */
  async function play(targets) {
    if (disposed || document.hidden) return;
    stop();
    const run = ticket;
    el("stop").toggleAttribute("disabled", false);
    try {
      const ctx = (context ??= new AudioContext({ sampleRate: book.rate }));
      ctx.onstatechange = () => {
        if (run === ticket && sources.size && ctx.state !== "running") stop();
      };
      await ctx.resume();
      if (run !== ticket) return;
      if (document.hidden) {
        stop();
        return;
      }
      if (ctx.state !== "running") throw Error();
      const start = ctx.currentTime + 0.045;
      /** @param {Project} project @param {number} start */
      function queue(project, start) {
        const notes = [];
        const { patch } = project;
        const step = 30 / project.clock.tempo;
        for (const [i, note] of book.pitches.entries()) {
          const key = (i < 4 ? patch.lead : patch.answer) + "-" + note;
          const sound = sample(ctx, key);
          for (const delay of patch.delay_ms ? [0, patch.delay_ms] : [0]) {
            const at = start + i * step + delay / 1000;
            const source = ctx.createBufferSource(),
              gain = ctx.createGain();
            source.buffer = sound;
            const level = (delay ? 0.036 : 0.15) / Math.sqrt(targets.length);
            gain.gain.setValueAtTime(0, at);
            gain.gain.linearRampToValueAtTime(level, at + patch.attack.attack_ms / 1000);
            source.connect(gain);
            gain.connect(ctx.destination);
            sources.add(source);
            notes.push(source);
            source.onended = () => {
              source.disconnect();
              gain.disconnect();
              if (sources.delete(source) && !sources.size && ticket === run) stop();
            };
            source.start(at);
          }
        }
        return { start, step, notes, end: start + book.pitches.length * step };
      }
      // Each studio owns its return time. Sample the next patch once, just
      // before its downbeat, so the earlier notes can finish ringing.
      const times = targets.map((project) => ({
        project,
        row: rows[project === a ? 0 : 1],
        passes: [queue(project, start)],
      }));
      function schedule() {
        if (run !== ticket || !loop.checked) return;
        for (const { project, passes } of times) {
          const { end } = passes[passes.length - 1];
          if (end - ctx.currentTime > 0.09) continue;
          // Enabling Loop during a final release can find the last downbeat
          // already past. Restart only that studio and keep its partner on time.
          const next = end <= ctx.currentTime ? ctx.currentTime + 0.045 : end;
          if (passes.length > 1) passes.shift();
          passes.push(queue(project, next));
        }
      }
      timer = window.setInterval(schedule, 25);
      loop.onchange = () => {
        report();
        if (loop.checked) return schedule();
        const now = ctx.currentTime;
        // Cancel only an upcoming pass. An earlier studio may still have
        // ringing notes even after its partner has crossed the downbeat.
        for (const { passes } of times) {
          const next = passes[1];
          if (!next || next.start <= now) continue;
          passes.pop();
          for (const source of next.notes) {
            sources.delete(source);
            source.stop();
            source.disconnect();
          }
        }
        if (!sources.size) stop();
      };
      function draw() {
        if (run !== ticket) return;
        for (const { passes, row } of times) {
          while (passes.length > 1 && passes[1].start <= ctx.currentTime) passes.shift();
          const { start, step } = passes[0];
          const active = Math.floor((ctx.currentTime - start) / step);
          row.notes.forEach((cell, i) => cell.classList.toggle("active", active === i));
        }
        frame = requestAnimationFrame(draw);
      }
      draw();
    } catch {
      if (run === ticket) {
        stop();
        el("report").textContent = "Check browser audio access and press Play again.";
      }
    }
  }
  const rows = [a, b].map((project, i) => {
    const fragment = /** @type {DocumentFragment} */ (
      /** @type {HTMLTemplateElement} */ (el("project")).content.cloneNode(true)
    );
    const id = i ? "B" : "A";
    const title = fragment.querySelector("h2 span"),
      button = fragment.querySelector("button"),
      parts = fragment.querySelector(".parts"),
      strip = fragment.querySelector(".notes");
    if (!title || !button || !parts || !strip) throw Error();
    title.textContent = "Studio " + id;
    button.textContent = "Play " + id;
    button.onclick = () => void play([project]);
    const notes = book.pitches.map((pitch) => {
      const n = document.createElement("b");
      n.textContent = String(pitch);
      n.style.height = 32 + (pitch - 66) * 4 + "px";
      strip.append(n);
      return n;
    });
    const [attack, tempo] = fragment.querySelectorAll("input");
    attack.setAttribute("aria-label", "Studio " + id + " attack in milliseconds");
    tempo.setAttribute("aria-label", "Studio " + id + " tempo in quarter notes per minute");
    attack.oninput = () => {
      project.patch.attack.attack_ms = Number(attack.value);
      refresh("Prototype");
    };
    tempo.oninput = () => {
      project.clock.tempo = Number(tempo.value);
      refresh("Singleton");
    };
    const [ms, bpm] = fragment.querySelectorAll("label b");
    el("studios").append(fragment);
    return { project, notes, parts, attack, tempo, ms, bpm };
  });
  /** @param {string} topic */
  function refresh(topic) {
    if (!loop.checked) stop();
    explain(topic);
    for (const {
      project: { patch, clock },
      parts,
      attack,
      tempo,
      ms,
      bpm,
    } of rows) {
      parts.textContent =
        patch.lead + " → " + patch.answer + " · " + (patch.delay_ms ? patch.delay_ms + " ms echo" : "direct");
      attack.value = String(patch.attack.attack_ms);
      ms.textContent = attack.value + " ms";
      tempo.value = String(clock.tempo);
      bpm.textContent = tempo.value + " BPM";
    }
    report();
  }
  function report() {
    const envelopes = a.patch.attack === b.patch.attack ? "One shared envelope" : "Two envelopes";
    el("report").textContent =
      "Two patches · " +
      envelopes +
      " · " +
      (a.clock === b.clock ? "One shared clock" : "Two clocks") +
      (loop.checked
        ? ". Each studio takes edits on its next available pass."
        : ". Changes apply on the next play.");
  }
  function build() {
    const choice = structuredClone(book.routes[preset.value].stages[stage.selectedIndex]);
    if (replace.selectedIndex) b.patch = { ...b.patch, lead: book.routes[preset.value].phrase[0][1] };
    else b.patch = choice;
    stage.disabled = !!replace.selectedIndex;
    refresh(replace.selectedIndex ? "Factory Method" : "Abstract Factory");
  }
  preset.onchange = replace.onchange = build;
  stage.onchange = () => {
    build();
    explain("Builder");
  };
  example.onchange = () => explain(example.value);
  el("copy").onclick = () => {
    b.patch = link.checked ? { ...a.patch } : structuredClone(a.patch);
    preset.selectedIndex = replace.selectedIndex = 0;
    stage.selectedIndex = 1;
    stage.disabled = false;
    refresh("Prototype");
  };
  clock.onchange = () => {
    connectClock();
    refresh("Singleton");
  };
  loop.onchange = report;
  el("play").onclick = () => void play([a, b]);
  el("stop").onclick = stop;
  el("restoreA").onclick = () => {
    Object.assign(a, newProject());
    clock.checked = false;
    refresh("Singleton");
  };
  el("reset").onclick = () => {
    Object.assign(a, newProject());
    Object.assign(b, newProject());
    link.checked = clock.checked = stage.disabled = false;
    stage.selectedIndex = 1;
    preset.selectedIndex = replace.selectedIndex = 0;
    refresh("Preset");
  };
  window.addEventListener("pagehide", (event) => {
    stop();
    if (!event.persisted) {
      disposed = true;
      void context?.close();
    }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
  });
  refresh("Preset");
})();
