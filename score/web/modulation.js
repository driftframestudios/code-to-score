(() => {
  /** @typedef {{ms:number,key:string,level:number,pan:number}} Strike */
  /** @typedef {{slots:number,lead:Strike[],parts:Record<string,Record<string,Strike[]>>}} Groove */
  /** @typedef {Record<string,string>} Bank */
  /** @typedef {{rate:number, chords:number[][], voices:Record<string,Bank>, bank:Bank, grooves:Record<string,Groove>, paths:Record<string,number[][][]>, code:Bank, changes:string[], seeds:number[]}} Book */
  /** @typedef {{attack:number,decay:number,sustain:number,release:number}} Shape */
  /** @typedef {{cutoff:number,pitch:number,width:number,delay:number,gain:number,send:number}} Patch */
  /** @typedef {Float32Array<ArrayBuffer>} Wave */
  /** @param {string} id */
  const get = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (get(id));
  /** @param {string} id */
  const input = (id) => /** @type {HTMLInputElement} */ (get(id));
  /** @param {string} id */
  const pen = (id) =>
    /** @type {CanvasRenderingContext2D} */ (/** @type {HTMLCanvasElement} */ (get(id)).getContext("2d"));
  /** @param {string} id */
  const active = (id) => get(id).getAttribute("aria-pressed") === "true";
  /** @param {string} id @param {boolean} value */
  const press = (id, value) => get(id).setAttribute("aria-pressed", String(value));
  /** @param {string} id @param {string} text */
  function write(id, text) {
    if (get(id).textContent !== text) get(id).textContent = text;
  }
  /** @type {Book} */
  const book = JSON.parse(get("data").textContent ?? "");
  const rate = book.rate,
    mint = "#57e3c8",
    gold = "#ffca48",
    coral = "#ff714b";
  /** @param {number} ms */
  const frames = (ms) => Math.round((ms * rate) / 1000);
  /** @type {Bank} */
  const units = { Cutoff: "Hz", Pitch: "st", Width: "%", Delay: "ms", Gain: "dB", Send: "%" };
  /** @type {Bank} */
  const names = {
    Cutoff: "Filter cutoff",
    Pitch: "Pitch shift",
    Width: "Pulse width",
    Delay: "Onset delay",
    Gain: "Gain",
    Send: "Echo send",
  };
  /** @type {Bank} */
  const actions = {
    Cutoff: "The filter moves toward this cutoff as the chord opens.",
    Pitch: "The chord moves in semitones. Twelve semitones make an octave.",
    Width: "The pulse stays high for this fraction of a cycle. At 50% the even harmonics drop out.",
    Delay: "The pad waits this long after each bar line.",
    Gain: "Only the pad changes level. Zero decibels gives unity gain.",
    Send: "Each chord sends one copy to a delay 375 ms later.",
  };
  /** @type {Bank} */
  const moves = {
    Steady: "The bass and kit keep the same figure for two bars.",
    Stop: "The rhythm section skips its final 500 ms of attacks. The melody continues.",
    Echo: "A rim hit 250 ms before the end repeats every 187.5 ms. Two repeats land in the opening.",
    Roll: "Eight snare hits fill the last 500 ms and come back to the opening kick.",
    "Half-time": "One snare replaces two per bar. The melody keeps its timing.",
  };
  const mapped = select("target"),
    palette = select("palette"),
    feel = select("feel"),
    transition = select("transition"),
    seed = select("seed"),
    gate = select("gate");
  for (const key of Object.keys(book.paths)) mapped.add(new Option(names[key], key));
  for (const key of Object.keys(book.voices)) palette.add(new Option(key));
  for (const key of Object.keys(book.grooves))
    feel.add(new Option(key === "Seven" ? "7/8 · 2 + 2 + 3" : "4/4 · " + key, key));
  for (const key of book.changes) transition.add(new Option(key));
  for (const key of book.seeds) seed.add(new Option(String(key)));

  const queue = [1, 2];
  let nextItem = 3,
    operation = "";
  /** @param {number} count */
  function setDepth(count) {
    queue.splice(0, queue.length, ...Array.from({ length: count }, (_, i) => i + 1));
    nextItem = count + 1;
    operation = "";
    redraw();
  }
  const nodes = Array.from({ length: 5 }, (_, i) => {
    const button = document.createElement("button");
    button.textContent = String(i);
    button.onclick = () => setDepth(i);
    get("nodes").append(button);
    return button;
  });

  /** @param {string} key @param {string} name @param {number[]} defaults */
  function envelope(key, name, defaults) {
    const card = document.createElement("article"),
      title = document.createElement("h3"),
      canvas = document.createElement("canvas"),
      sliders = document.createElement("div");
    title.textContent = name;
    canvas.id = key;
    canvas.width = 750;
    canvas.height = 160;
    canvas.setAttribute("aria-hidden", "true");
    sliders.className = "sliders";
    card.append(title, canvas, sliders);
    get("envelopes").append(card);
    const ranges = ["Attack", "Decay", "Sustain", "Release"].map((name, i) => {
      const label = document.createElement("label"),
        value = document.createElement("span"),
        range = document.createElement("input");
      label.append(name + " ", value, range);
      range.type = "range";
      range.min = i === 2 ? "0" : "5";
      range.max = String([480, 600, 100, 900][i]);
      range.step = "5";
      range.id = key + "-" + name.toLowerCase();
      range.defaultValue = String(defaults[i]);
      sliders.append(label);
      return () => {
        value.textContent = range.value + (i === 2 ? "%" : " ms");
        return Number(range.value);
      };
    });
    return () => {
      const [attack, decay, sustain, release] = ranges.map((read) => read());
      return { attack, decay, sustain: sustain / 100, release };
    };
  }
  const amplitude = envelope("amp", "Amplitude", [35, 220, 70, 320]);
  const filter = envelope("filter", "Filter", [110, 325, 65, 195]);

  /** @param {Shape} shape @param {number} hold */
  function contour({ attack, decay, sustain, release }, hold) {
    /** @param {number} ms */
    const rise = (ms) => (ms < attack ? ms / attack : 1 - (1 - sustain) * Math.min(1, (ms - attack) / decay));
    const level = rise(hold);
    // The player can release a note halfway up its attack.
    return (/** @type {number} */ ms) =>
      ms < hold ? rise(ms) : level * Math.max(0, 1 - (ms - hold) / release);
  }

  /** @type {Map<string,Wave>} */
  const cache = new Map();
  /** @param {string} key */
  function sample(key) {
    const id = key in book.bank ? key : palette.value + "-" + key;
    let wave = cache.get(id);
    if (wave) return wave;
    const raw = atob(book.bank[key] ?? book.voices[palette.value][key]);
    wave = new Float32Array(raw.length / 2);
    for (let i = 0; i < wave.length; i++) {
      const n = raw.charCodeAt(2 * i) + raw.charCodeAt(2 * i + 1) * 256;
      wave[i] = (n > 32767 ? n - 65536 : n) / 32767;
    }
    cache.set(id, wave);
    return wave;
  }

  /** @param {number} width */
  function pulse(width) {
    // Even the highest chord tone, F4, keeps all 24 partials below Nyquist.
    const table = new Float32Array(2048);
    for (let k = 1; k <= 24; k++) {
      const weight = Math.sin((Math.PI * k * width) / 100) / k;
      for (let i = 0; i < table.length; i++)
        table[i] += weight * Math.cos((2 * Math.PI * k * i) / table.length);
    }
    return table;
  }

  /** @param {Groove} groove @param {Strike[]} kit */
  function parts(groove, kit) {
    if (active("solo")) return [];
    return active("lead") ? groove.lead : [...groove.lead, ...kit];
  }

  /** @param {Groove} groove @param {Strike[]} kit @param {Patch} patch @param {Shape} amp @param {number} hold @param {(ms:number)=>number} level @param {(ms:number)=>number} shade */
  function render(groove, kit, patch, amp, hold, level, shade) {
    const size = frames(groove.slots * 500);
    const left = new Float32Array(size),
      right = new Float32Array(size);
    // Fold every contribution over the end of the loop, including delayed attacks.
    /** @param {number} ms @param {Wave} wave @param {number} gain @param {number} pan */
    function add(ms, wave, gain, pan) {
      const at = frames(ms),
        l = gain * Math.sqrt(1 - pan),
        r = gain * Math.sqrt(1 + pan);
      for (let i = 0; i < wave.length; i++) {
        const k = (at + i) % size;
        left[k] += l * wave[i];
        right[k] += r * wave[i];
      }
    }
    const attacks = [];
    for (const hit of parts(groove, kit)) {
      add(hit.ms, sample(hit.key), hit.level, hit.pan);
      // Echo adds three delayed rim returns after the written hit.
      if (hit.key !== "rim" || hit.ms === groove.slots * 500 - 250) attacks.push(frames(hit.ms));
    }

    const table = pulse(patch.width),
      smoothing = Number(input("smooth").value);
    const alpha = smoothing ? 1 - Math.exp(-1000 / (rate * smoothing)) : 1;
    const duration = frames(hold + amp.release);
    const gains = new Float32Array(duration),
      pole = new Float32Array(duration);
    let frequency = patch.cutoff * 0.24;
    for (let i = 0; i < duration; i++) {
      const t = (i * 1000) / rate;
      gains[i] = level(t);
      frequency += alpha * (patch.cutoff * (0.24 + 0.76 * shade(t)) - frequency);
      pole[i] = 1 - Math.exp((-2 * Math.PI * frequency) / rate);
    }
    const gain = 0.058 * 10 ** (patch.gain / 20);
    if (!active("lead"))
      book.chords.forEach((chord, bar) => {
        const at = bar * groove.slots * 250 + patch.delay;
        chord.forEach((note, index) => {
          const step = (440 * 2 ** ((note + patch.pitch - 69) / 12) * table.length) / rate;
          const pan = (-1) ** index * 0.43;
          const wave = new Float32Array(duration);
          let x = 0,
            y = 0;
          for (let i = 0; i < duration; i++) {
            const phase = step * i,
              j = Math.floor(phase),
              k = j % table.length;
            const raw = table[k] + (phase - j) * (table[(k + 1) % table.length] - table[k]);
            x += pole[i] * (raw - x);
            y += pole[i] * (x - y);
            wave[i] = y * gains[i];
          }
          attacks.push(frames(at));
          add(at, wave, gain, pan);
          if (patch.send) add(at + 375, wave, (gain * patch.send) / 100, -pan);
        });
      });
    const mono = active("mono");
    for (let i = 0; i < size; i++) {
      const l = Math.tanh(left[i] * 1.28) * 0.92,
        r = Math.tanh(right[i] * 1.28) * 0.92;
      left[i] = mono ? (l + r) / 2 : l;
      right[i] = mono ? (l + r) / 2 : r;
    }
    return { left, right, attacks: attacks.sort((a, b) => a - b) };
  }

  /** @param {string} id @param {(x:number)=>number} y @param {number} selected */
  function graph(id, y, selected = -1) {
    const ctx = pen(id),
      { width: w, height: h } = ctx.canvas;
    ctx.clearRect(0, 0, w, h);
    ctx.strokeStyle = "#ffffff30";
    ctx.lineWidth = 1;
    for (let j = 0; j <= 4; j++) {
      const row = 0.1 * h + 0.2 * j * h;
      ctx.beginPath();
      ctx.moveTo(0, row);
      ctx.lineTo(w, row);
      ctx.stroke();
    }
    ctx.beginPath();
    const points = selected < 0 ? 240 : 4;
    for (let i = 0; i <= points; i++) {
      const t = i / points;
      ctx.lineTo(w * (selected < 0 ? t : 0.1 + 0.8 * t), h * (0.9 - 0.8 * y(t)));
    }
    ctx.strokeStyle = id === "amp" ? gold : mint;
    ctx.lineWidth = 6;
    ctx.stroke();
    if (selected >= 0)
      for (let i = 0; i < 5; i++) {
        ctx.fillStyle = i === selected ? gold : mint;
        ctx.beginPath();
        ctx.arc(w * (0.1 + 0.2 * i), h * (0.9 - 0.8 * y(i / 4)), i === selected ? 18 : 10, 0, Math.PI * 2);
        ctx.fill();
      }
  }

  /** @param {Wave} wave @param {Groove} groove @param {Strike[]} drums */
  function scope(wave, groove, drums) {
    const ctx = pen("scope"),
      { width: w, height: h } = ctx.canvas;
    ctx.clearRect(0, 0, w, h);
    for (let i = 0; i < w; i++) {
      let peak = 0;
      for (let j = Math.floor((i * wave.length) / w); j < ((i + 1) * wave.length) / w; j++)
        peak = Math.max(peak, Math.abs(wave[j]));
      const y = Math.min(0.36, peak * 0.85) * h;
      ctx.fillStyle = i < w / 2 ? mint : "#b59aff";
      ctx.fillRect(i, h * 0.55 - y, 1, 1 + 2 * y);
    }
    if (!active("solo")) {
      for (const hit of parts(groove, drums)) {
        const melodic = hit.key in book.voices[palette.value];
        ctx.fillStyle = melodic ? gold : coral;
        ctx.fillRect(
          ((frames(hit.ms) % wave.length) * w) / wave.length,
          melodic ? 4 : h - 16,
          melodic ? 14 : 5,
          12,
        );
      }
    }
  }

  /** @type {AudioContext|undefined} */
  let context;
  /** @type {{node:AudioBufferSourceNode, volume:GainNode, start:number, span:number}|undefined} */
  let live;
  /** @type {ReturnType<typeof render>} */
  let audio;
  let frame = 0,
    attempt = 0,
    pending = false;

  function draw() {
    if (!live || !context) return;
    const phase = (Math.max(0, context.currentTime - live.start) % live.span) / live.span;
    get("cursor").style.left = phase * 100 + "%";
    write("position", phase < 0.5 ? "1 · F♯maj7" : "2 · D♯m9");
    frame = requestAnimationFrame(draw);
  }
  /** @param {number} at */
  function fade(at) {
    if (!live) return;
    live.volume.gain.cancelScheduledValues(at);
    live.volume.gain.setTargetAtTime(0, at, 0.005);
    live.node.stop(at + 0.035);
    live = undefined;
  }
  const repeat = /** @type {HTMLInputElement} */ (get("repeat-pass"));
  repeat.onchange = () => {
    if (!live || !context) return;
    if (!repeat.checked) {
      // Finish the current pass, even when earlier repeats share this source.
      const elapsed = Math.max(0, context.currentTime - live.start);
      live.start += Math.floor(elapsed / live.span) * live.span;
    }
    live.node.loop = repeat.checked;
  };
  function replace() {
    if (!context) return;
    const buffer = context.createBuffer(2, audio.left.length, rate);
    buffer.copyToChannel(audio.left, 0);
    buffer.copyToChannel(audio.right, 1);
    const at = context.currentTime + 0.008;
    // A pending slider edit can finish rendering after a single pass ends.
    if (live && !live.node.loop && at >= live.start + live.span) return;
    const node = context.createBufferSource(),
      volume = context.createGain();
    node.buffer = buffer;
    node.loop = repeat.checked;
    node.onended = () => {
      node.disconnect();
      volume.disconnect();
      if (live?.node === node) {
        live = undefined;
        stop();
      }
    };
    node.connect(volume);
    volume.connect(studioSound.output(context));
    const offset = live && live.span === buffer.duration ? (at - live.start) % live.span : 0;
    fade(at);
    volume.gain.setValueAtTime(0, at);
    volume.gain.setTargetAtTime(1, at, 0.005);
    node.start(at, offset);
    live = { node, volume, start: at - offset, span: buffer.duration };
  }
  function stop() {
    attempt++;
    pending = false;
    if (context) fade(context.currentTime);
    cancelAnimationFrame(frame);
    get("cursor").style.display = "none";
    write("play", "▶ Play");
    write("position", "F♯maj7");
  }
  async function start() {
    const ticket = ++attempt;
    pending = true;
    try {
      if (!context || context.state === "closed") {
        context = studioAudioContext();
        context.onstatechange = () => {
          if (live && context?.state !== "running") stop();
        };
      }
      await resumeStudioAudio(context);
      if (attempt !== ticket || document.hidden) return;
      pending = false;
      replace();
      draw();
      get("cursor").style.display = "block";
      write("play", "■ Stop");
    } catch {
      if (ticket === attempt) {
        stop();
        write("status", "Check browser audio access and press Play again.");
      }
    }
  }

  function python() {
    const target = mapped.value,
      depth = queue.length;
    const raw = book.paths[target][0][20][depth];
    const points = curve();
    const copy = active("inspect");
    const call = target === "Cutoff" ? "cutoff(depth)" : 'controls(depth)["' + target + '"]';
    const rows = [
      "from collections import deque",
      operation || "queue = deque(" + JSON.stringify(queue) + ")",
    ];
    if (operation) rows.push("# Now " + JSON.stringify(queue));
    if (copy) rows.push("snapshot = tuple(queue)");
    rows.push(
      "depth = len(" + (copy ? "snapshot" : "queue") + ")",
      "",
      call + "  # " + raw + " " + units[target],
    );
    const amount = active("bypass") ? 0 : input("amount").value;
    rows.push(
      "",
      "values = " + JSON.stringify(book.paths[target][0][20]),
      "mapped(values, depth, " + amount + ", " + (active("reverse") ? "True" : "False") + ")",
    );
    const result = document.createElement("span");
    result.className = "result";
    result.textContent = "→ " + format(points[depth]);
    get("code").replaceChildren(rows.join("\n") + "\n", result);
    write(
      "purpose",
      copy
        ? "Python copies the queue into a tuple. Inspect the copy while the live queue and playback carry on."
        : actions[target],
    );
    write("source", [book.code.cutoff, book.code.controls, book.code.mapped].join("\n"));
  }
  function curve() {
    return book.paths[mapped.value][Number(active("reverse"))][
      active("bypass") ? 0 : Number(input("amount").value) / 5
    ];
  }
  /** @param {number} n */
  function format(n) {
    return Number(n.toFixed(2)) + " " + units[mapped.value];
  }
  function redraw() {
    clearTimeout(queued);
    queued = 0;
    const depth = queue.length;
    const target = mapped.value,
      values = curve();
    const ends = book.paths[target][0][20];
    const low = ends[0],
      high = ends[4];
    nodes.forEach((button, i) => {
      button.setAttribute("aria-pressed", String(i === depth));
      button.setAttribute("aria-label", (i === 1 ? "1 item" : i + " items") + " · " + format(values[i]));
    });
    /** @type {HTMLButtonElement} */ (get("add")).disabled = depth === 4;
    /** @type {HTMLButtonElement} */ (get("take")).disabled = depth === 0;
    graph("curve", (t) => (values[4 * t] - low) / (high - low), depth);
    write("value", format(values[depth]));
    write("range", format(low) + " to " + format(high));
    write("amount-out", input("amount").value + "%");
    write("smooth-out", input("smooth").value + " ms");
    python();
    const groove = book.grooves[feel.value],
      bar = groove.slots * 250;
    const drums = groove.parts[transition.value][seed.value];
    const patch = { cutoff: 800, pitch: 0, width: 32, delay: 0, gain: -6, send: 0 };
    patch[/** @type {keyof Patch} */ (target.toLowerCase())] = values[depth];
    const amp = amplitude(),
      filt = filter();
    const hold = gate.value === "hold" ? bar - 450 : gate.value === "short" ? 125 : bar;
    const level = contour(amp, hold),
      shade = contour(filt, hold);
    const span = hold + Math.max(amp.release, filt.release);
    graph("amp", (t) => level(t * span));
    graph("filter", (t) => shade(t * span));
    const overlap = Math.max(0, patch.delay + hold + amp.release + (patch.send ? 375 : 0) - bar);
    write(
      "join",
      "Gate " +
        hold +
        " ms · " +
        (overlap ? Number(overlap.toFixed(2)) + " ms into the next bar" : "Release ends inside the bar"),
    );
    write(
      "clock",
      feel.value === "Seven"
        ? "7/8 · eighth = 250 ms · 2 + 2 + 3"
        : "4/4 · quarter = 120 BPM · " + (feel.value === "Swing" ? "offbeats +75 ms" : "straight eighths"),
    );
    write("anchor", "C♯5 at " + groove.lead[0].ms + " ms · A♯4 at 500 ms");
    write(
      "change",
      active("solo")
        ? "Solo plays only the chord and its send."
        : active("lead")
          ? "The lead keeps its notes through every drum change. Gold marks the attacks."
          : moves[transition.value] + " Gold marks the melody. Coral marks bass and drums.",
    );
    audio = render(groove, drums, patch, amp, hold, level, shade);
    scope(audio.left, groove, drums);
    if (live) replace();
    const status = active("lead")
      ? "Solo lead is on. Switch it off to hear the pad."
      : active("bypass")
        ? "The middle value holds while you change the queue."
        : depth + " of 4 items · " + names[target] + " " + format(values[depth]);
    write("status", status);
  }

  const resetMapping = () => {
    mapped.selectedIndex = 0;
    input("amount").value = "100";
    input("smooth").value = "25";
    for (const key of ["reverse", "bypass", "inspect"]) press(key, false);
    setDepth(2);
  };
  get("take").onclick = () => {
    operation = "queue = deque(" + JSON.stringify(queue) + ")\nqueue.popleft()";
    queue.shift();
    redraw();
  };
  get("add").onclick = () => {
    operation = "queue = deque(" + JSON.stringify(queue) + ")\nqueue.append(" + nextItem + ")";
    queue.push(nextItem++);
    redraw();
  };
  get("play").onclick = () => (live || pending ? stop() : void start());
  get("clear").onclick = resetMapping;
  const sliders = Array.from(document.querySelectorAll("input")).filter((input) => input.type === "range");
  get("reset").onclick = () => {
    for (const key of [palette, feel, transition, seed, gate]) key.selectedIndex = 0;
    for (const slider of sliders) slider.value = slider.defaultValue;
    press("solo", false);
    press("lead", false);
    press("mono", false);
    resetMapping();
  };
  for (const key of ["reverse", "bypass", "inspect", "solo", "lead", "mono"])
    get(key).onclick = () => {
      press(key, !active(key));
      if (key === "solo") press("lead", false);
      if (key === "lead") press("solo", false);
      if (key === "inspect") python();
      else redraw();
    };
  let queued = 0;
  sliders.forEach(
    (slider) =>
      (slider.oninput = () => {
        clearTimeout(queued);
        queued = window.setTimeout(redraw, 55);
      }),
  );
  for (const control of [mapped, palette, feel, transition, seed, gate]) control.onchange = redraw;
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
  });
  window.addEventListener("pagehide", (event) => {
    stop();
    if (!event.persisted && context) {
      context.onstatechange = null;
      closeStudioAudio(context);
    }
  });
  registerTake(() => {
    if (queued) redraw();
    const mode = active("solo") ? "Pad" : active("lead") ? "Lead" : "Mix";
    const adsr = [amplitude(), filter()].map((env) =>
      [env.attack, env.decay, env.sustain, env.release].join("/"),
    );
    const shape = [
      feel.value,
      palette.value,
      transition.value + " " + seed.value,
      "Queue " + queue.length + " → " + names[mapped.value] + " " + format(curve()[queue.length]),
      "Smoothing " + input("smooth").value + " ms",
      gate.selectedOptions[0].text,
      "Amplitude and filter ADSR " + adsr.join(" · "),
      active("mono") ? "Mono" : "Stereo",
    ];
    return [
      {
        label: "Signal rack · " + mode + " · two bars",
        settings: shape.join(" · "),
        rate,
        left: audio.left.slice(),
        right: audio.right.slice(),
        attacks: [...audio.attacks],
        ...(palette.value === "Dub" ? {} : { palette: palette.value }),
      },
    ];
  }, stop);
  redraw();
  write("status", "Press Play, then Add. Listen for the chord to brighten as the queue grows.");
})();
