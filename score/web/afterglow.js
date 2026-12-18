(() => {
  /** @typedef {[number, number, number, number, string]} Entry */
  /** @typedef {{name:string, hits:Entry[], drive:number, gain:number, fade:boolean}} Passage */
  /** @typedef {{bank:string[], bars:Passage[], rate:number, barFrames:Record<string,number>, edits:Record<string,number[]>, keys:Record<string,number[]>, titles:Record<string,[string,string]>, parts:string[], pads:Record<string,Record<string,number>>, splice:number,markers:Record<string,string>}} Reel */
  /** @typedef {Float32Array<ArrayBuffer>} Wave */
  /** @typedef {{dry:Wave[],wet:Wave[]}} Pair */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {string} id */
  const input = (id) => /** @type {HTMLInputElement} */ (el(id));
  /** @param {number} seconds */
  const clock = (seconds) =>
    Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2, "0");
  /** @param {string} id @param {string} value */
  function write(id, value) {
    if (el(id).textContent !== value) el(id).textContent = value;
  }
  /** @param {string} target @param {string} name @param {()=>void} click */
  function button(target, name, click) {
    const b = document.createElement("button");
    b.textContent = name;
    b.onclick = click;
    el(target).append(b);
    return b;
  }
  /** @type {Reel} */
  const reel = JSON.parse(el("data").textContent || "");
  const seek = input("seek"),
    loop = input("loop");
  const parts = new Set(reel.parts);
  const canvas = /** @type {HTMLCanvasElement} */ (el("waves"));
  const pen = /** @type {CanvasRenderingContext2D} */ (canvas.getContext("2d"));
  /** @type {Map<number,Wave>} */
  const samples = new Map();
  /** @param {number} key */
  function sample(key) {
    const stored = samples.get(key);
    if (stored) return stored;
    const bytes = atob(reel.bank[key]);
    const wave = new Float32Array(bytes.length / 2);
    for (let i = 0; i < wave.length; i++) {
      const n = bytes.charCodeAt(2 * i) + bytes.charCodeAt(2 * i + 1) * 256;
      wave[i] = (n >= 32768 ? n - 65536 : n) / 32767;
    }
    samples.set(key, wave);
    return wave;
  }

  const masterLevel = 0.65;
  const firstEdition = "Encore";
  let order = reel.edits[firstEdition],
    size = reel.barFrames[firstEdition],
    barSeconds = size / reel.rate;
  // Offsets below zero carry ringing notes from the previous bar of this song.
  /** @param {number} bar */
  function mix(bar) {
    const index = order[bar],
      passage = reel.bars[index];
    const channels = [new Float32Array(size), new Float32Array(size)];
    for (const [offset, key, left, right, part] of passage.hits) {
      if (!parts.has(part)) continue;
      const wave = sample(key),
        end = Math.min(wave.length, size - offset);
      for (let i = Math.max(0, -offset); i < end; i++) {
        channels[0][i + offset] += wave[i] * left;
        channels[1][i + offset] += wave[i] * right;
      }
    }
    const fadeIn = bar > 0 && order[bar - 1] + 1 !== index;
    const fadeOut = bar + 1 < order.length && order[bar + 1] !== index + 1;
    for (const line of channels) {
      for (let i = 0; i < size; i++) {
        let amp = passage.gain;
        if (passage.fade && i >= size - reel.rate) amp *= (size - i - 1) / (reel.rate - 1);
        if (fadeIn && i < reel.splice) amp *= i / (reel.splice - 1);
        if (fadeOut && i >= size - reel.splice) amp *= (size - i - 1) / (reel.splice - 1);
        line[i] = Math.tanh(line[i] * passage.drive) * amp;
      }
    }
    return channels;
  }

  // The wobble completes four cycles per bar. Repeat only the first
  // sixteenth of each beat and let the transient through at each boundary.
  /** @param {Wave} line @param {Wave} [previous] @param {boolean} [endOfCut] */
  function shape(line, previous, endOfCut = false) {
    const wobble = Number(input("wobble").value) / 100;
    const haze = Number(input("haze").value) / 100;
    const glitch = Number(input("glitch").value) / 100;
    if (!wobble && !haze && !glitch) return line;
    const taps = [0.027, 0.043, 0.079, 0.127].map((t) => Math.round(t * reel.rate));
    const beat = size / 4,
      pulse = beat / 4;
    // Keep the last tap in the same pitch-shifted time domain across bars.
    // Phase repeats every beat, including when we seek directly into the song.
    const history = previous && haze ? Math.max(...taps) : 0;
    const shifted = new Float32Array(history + line.length);
    const out = new Float32Array(line.length);
    for (let i = -history; i < line.length; i++) {
      const wave = i < 0 && previous ? previous : line;
      const pos = i < 0 ? wave.length + i : i;
      const p = Math.min(
        wave.length - 1,
        pos - wobble * 0.0018 * reel.rate * Math.sin((2 * Math.PI * pos) / beat),
      );
      const k = Math.floor(p),
        f = p - k;
      shifted[history + i] = wave[k] * (1 - f) + (wave[k + 1] ?? wave[k]) * f;
    }
    for (let i = 0; i < line.length; i++) {
      let cloud = 0;
      for (const lag of taps) cloud += (shifted[history + i - lag] ?? 0) * 0.25;
      out[i] = shifted[history + i] * (1 - 0.45 * haze) + 0.75 * haze * cloud;
    }
    for (let i = 0; i < line.length; i++) {
      const depth = glitch * Math.sin((Math.PI * (i % pulse)) / pulse) ** 2;
      const echo = i - (i % beat) + (i % pulse);
      out[i] = out[i] * (1 - depth) + out[echo] * depth;
    }
    if (endOfCut || line.length < size) {
      const end = Math.min(out.length, endOfCut ? reel.splice : Math.round(0.008 * reel.rate));
      for (let i = 0; i < end; i++) out[out.length - i - 1] *= i / end;
    }
    return out;
  }

  /** @type {Map<number,Pair>} */
  const cache = new Map();
  /** @param {number} bar */
  function passage(bar) {
    const known = cache.get(bar);
    if (known) return known;
    const dry = mix(bar);
    const prev =
      bar > 0 && order[bar] === order[bar - 1] + 1 ? (cache.get(bar - 1)?.dry ?? mix(bar - 1)) : [];
    const cut = order[bar + 1] !== order[bar] + 1 || reel.bars[order[bar]].fade;
    const pair = { dry, wet: dry.map((line, i) => shape(line, prev[i], cut)) };
    if (cache.size > 3) cache.delete(/** @type {number} */ (cache.keys().next().value));
    cache.set(bar, pair);
    return pair;
  }

  /** @type {{ctx:AudioContext, dry:GainNode, wet:GainNode}|undefined} */
  let graph;
  let stopBar = order.length,
    position = 0,
    anchor = 0,
    generation = 0,
    starting = false,
    playing = false,
    frame = 0,
    disposed = false;
  let ramp = { from: 0, to: 0, at: 0, end: 0 };
  let announcement = "";
  let songRevision = 0, padRequest = 0;
  /** @type {Set<()=>void>} */
  const active = new Set(),
    notes = new Set();
  function audio() {
    if (!graph) {
      const ctx = studioAudioContext({ sampleRate: reel.rate });
      const dry = ctx.createGain(),
        wet = ctx.createGain(),
        master = ctx.createGain();
      dry.gain.value = 1 - ramp.to;
      wet.gain.value = ramp.to;
      master.gain.value = masterLevel;
      dry.connect(master);
      wet.connect(master);
      master.connect(studioSound.output(ctx));
      graph = { ctx, dry, wet };
      ctx.onstatechange = () => {
        if (playing && ctx.state !== "running") pause("Audio paused. Press Play to resume.");
      };
    }
    return graph;
  }
  function now() {
    return graph?.ctx.currentTime ?? 0;
  }
  // Schedule against the uninterrupted device clock. Only display and score
  // lookups wrap when a new pass begins.
  function elapsed() {
    return playing ? Math.max(position, now() - anchor) : position;
  }
  function at() {
    return elapsed() % duration();
  }
  function blend() {
    if (now() >= ramp.end) return ramp.to;
    return ramp.from + ((ramp.to - ramp.from) * (now() - ramp.at)) / (ramp.end - ramp.at);
  }

  /** @param {number} target */
  function fade(target) {
    const start = now(),
      from = blend(),
      length = playing && from !== target ? Number(select("length").value) * barSeconds : 0;
    ramp = { from, to: target, at: start, end: start + length };
    if (graph) {
      for (const [i, bus] of [graph.dry, graph.wet].entries()) {
        bus.gain.cancelScheduledValues(start);
        bus.gain.setValueAtTime(i ? from : 1 - from, start);
        bus.gain.linearRampToValueAtTime(i ? target : 1 - target, ramp.end);
      }
    }
    el("dry").setAttribute("aria-pressed", String(!target));
    el("wet").setAttribute("aria-pressed", String(!!target));
    announcement =
      (length ? "Fading over " + length + " seconds to " : "Selected ") +
      (target ? "shaped sound." : "the original sound.");
    write("status", announcement);
    paint();
  }

  /** @param {Pair} pair @param {number} start @param {number} skip @param {boolean} note @param {()=>void} done */
  function connect(pair, start, skip, note, done) {
    const { ctx, dry, wet } = audio(),
      group = note ? notes : active;
    const sources = [dry, wet].map((bus, i) => {
      const lines = i ? pair.wet : pair.dry;
      const source = ctx.createBufferSource(),
        gain = ctx.createGain();
      const buffer = ctx.createBuffer(lines.length, lines[0].length, reel.rate);
      lines.forEach((line, j) => buffer.copyToChannel(line, j));
      source.buffer = buffer;
      source.connect(gain).connect(bus);
      if (note) gain.gain.value = 0.12;
      else if (skip) {
        gain.gain.setValueAtTime(0, start);
        gain.gain.linearRampToValueAtTime(1, start + 0.008);
      }
      source.start(start, skip);
      return { source, gain };
    });
    function stop() {
      for (const { source, gain } of sources) {
        gain.gain.cancelScheduledValues(now());
        gain.gain.setTargetAtTime(0, now(), 0.003);
        source.stop(now() + 0.018);
      }
    }
    group.add(stop);
    sources[0].source.onended = () => {
      for (const { source, gain } of sources) {
        source.disconnect();
        gain.disconnect();
      }
      if (group.delete(stop)) done();
    };
  }

  function silence() {
    generation++;
    for (const stop of active) stop();
    active.clear();
    starting = false;
    playing = false;
    cancelAnimationFrame(frame);
  }
  /** @param {string} [message] */
  function pause(message = "Paused. Press Play to continue.") {
    position = at();
    silence();
    write("play", "▶ Play");
    fade(ramp.to);
    write("status", message);
  }
  function duration() {
    return order.length * barSeconds;
  }
  /** @param {number} bar @param {number} ticket */
  function schedule(bar, ticket) {
    if (ticket !== generation || bar >= stopBar) return;
    const pair = passage(bar % order.length);
    const when = anchor + bar * barSeconds,
      start = Math.max(when, now() + 0.003);
    if (start - when >= barSeconds) {
      pause("Playback paused. Press Play to pick up here.");
      return;
    }
    connect(pair, start, start - when, false, () => {
      if (ticket !== generation) return;
      if (bar + 1 === stopBar) {
        position = 0;
        silence();
        pause("End of this song.");
      } else schedule(bar + 2, ticket);
    });
  }
  function follow() {
    paint();
    if (playing) frame = requestAnimationFrame(follow);
  }
  async function play() {
    if (disposed || document.hidden) return;
    silence();
    const ticket = generation;
    starting = true;
    write("play", "Ⅱ Pause");
    try {
      const { ctx } = audio();
      await resumeStudioAudio(ctx);
      if (ticket !== generation) return;
      starting = false;
      if (ctx.state !== "running") {
        pause("Allow audio and press Play again.");
        return;
      }
      stopBar = loop.checked ? Infinity : order.length;
      const bar = Math.floor(position / barSeconds);
      passage(bar);
      if (bar + 1 < stopBar) passage((bar + 1) % order.length);
      anchor = now() + 0.04 - position;
      playing = true;
      schedule(bar, ticket);
      schedule(bar + 1, ticket);
      follow();
    } catch {
      if (ticket === generation) pause("Check browser audio access and press Play again.");
    }
  }
  /** @param {number} pos */
  function jump(pos) {
    position = Math.max(0, Math.min(duration() - 0.001, pos));
    // A pending resume reads the latest song and position. Keep its ticket
    // alive across quick selections. Pause and page hide still cancel it.
    if (playing) void play();
    else paint();
  }
  /** @param {number} key @param {string} label */
  async function strike(key, label) {
    const revision = songRevision, request = ++padRequest;
    if (disposed || document.hidden) return;
    try {
      const { ctx } = audio();
      await resumeStudioAudio(ctx);
      if (revision !== songRevision || disposed || document.hidden || ctx.state !== "running") return;
      if (notes.size >= 4) {
        const oldest = notes.values().next().value;
        if (oldest) {
          oldest();
          notes.delete(oldest);
        }
      }
      const wave = sample(key);
      connect({ dry: [wave], wet: [shape(wave)] }, now() + 0.006, 0, true, () => {});
      // Pads can sound together. The newest strike owns the message.
      if (request === padRequest) write("status", "Played " + label + ".");
    } catch {
      if (request === padRequest && revision === songRevision && !disposed && !document.hidden)
        write("status", "Check browser audio access and try the pad again.");
    }
  }

  // Cache the drawn envelope separately so playhead frames require no sample scan.
  let last = -1;
  const still = document.createElement("canvas");
  still.width = canvas.width;
  still.height = canvas.height;
  const brush = /** @type {CanvasRenderingContext2D} */ (still.getContext("2d"));
  function paint() {
    const t = Math.min(at(), duration() - 0.001),
      i = Math.floor(t / barSeconds),
      index = order[i];
    if (last !== i) {
      last = i;
      seek.value = String(i + 1);
      write("section", reel.bars[index].name);
      write("bar", "Bar " + (i + 1) + " / " + order.length);
      const pair = passage(i);
      brush.clearRect(0, 0, still.width, still.height);
      [pair.dry[0], pair.wet[0]].forEach((line, k) => {
        brush.fillStyle = k ? "#ff8457" : "#57e3c8";
        const step = Math.ceil(size / still.width);
        for (let x = 0; x < still.width; x++) {
          let peak = 0;
          for (
            let j = Math.floor((x * size) / still.width);
            j < Math.floor((x * size) / still.width) + step && j < size;
            j++
          )
            peak = Math.max(peak, Math.abs(line[j]));
          const y = Math.max(1, 89 * peak);
          brush.fillRect(x, 90 + 180 * k - y, 1, 2 * y);
        }
      });
    }
    pen.clearRect(0, 0, still.width, still.height);
    pen.drawImage(still, 0, 0);
    pen.fillStyle = "#ffca48";
    pen.fillRect(((t % barSeconds) / barSeconds) * (still.width - 4), 0, 4, still.height);
    write("clock", clock(t) + " / " + clock(duration()));
    /** @type {HTMLMeterElement} */ (el("blend")).value = blend();
    if (ramp.end > ramp.at && now() >= ramp.end && el("status").textContent === announcement) {
      write("status", ramp.to ? "Shaped sound." : "Original sound.");
    }
  }

  function edition() {
    songRevision++;
    const song = select("edition").value;
    order = reel.edits[song];
    size = reel.barFrames[song];
    barSeconds = size / reel.rate;
    const [key, style] = reel.titles[song];
    write("signature", key + " · " + Math.round(240 / barSeconds) + " BPM · 4/4");
    write("style", style);
    for (const stop of notes) stop();
    notes.clear();
    pads();
    cache.clear();
    last = -1;
    seek.max = String(order.length);
    el("markers").replaceChildren();
    for (const [mark, label] of Object.entries(reel.markers)) {
      const atBar = order.indexOf(Number(mark));
      if (atBar !== -1)
        button("markers", label + " · " + clock(atBar * barSeconds), () => jump(atBar * barSeconds));
    }
    jump(0);
    write("status", song + " · " + key + ".");
  }
  function pads() {
    const name = select("voice").value;
    const bank = reel.pads[name];
    const pitches = reel.keys[select("edition").value];
    const kit = Object.keys(bank).length === 1;
    const keys = Object.entries(bank).filter(
      ([n]) => kit || pitches.includes(Number(n) + (name === "bass" ? 24 : 0)),
    );
    el("pads").replaceChildren();
    for (const [midi, key] of keys) {
      const note = Number(midi),
        label =
          keys.length === 1
            ? voiceName(name)
            : ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"][note % 12] +
              (Math.floor(note / 12) - 1);
      button("pads", label, () => void strike(key, keys.length === 1 ? name : name + " " + label));
    }
  }
  function revise() {
    cache.clear();
    last = -1;
    if (!playing) {
      paint();
      return;
    }
    const bar = Math.floor(elapsed() / barSeconds);
    if (bar >= stopBar) return;
    passage(bar % order.length);
    if (bar + 1 < stopBar) passage((bar + 1) % order.length);
    // Replace only after preparing both buffers. Reuse the device clock so
    // a mute or slider edit never pushes the following downbeat back.
    const current = Math.floor(elapsed() / barSeconds);
    if (current >= stopBar) return;
    silence();
    playing = true;
    schedule(current, generation);
    if (playing) {
      schedule(current + 1, generation);
      follow();
    }
  }
  for (const name of reel.parts) {
    const b = button("parts", name, () => {
      if (parts.has(name)) parts.delete(name);
      else parts.add(name);
      b.setAttribute("aria-pressed", String(parts.has(name)));
      write(
        "status",
        parts.size
          ? name + (parts.has(name) ? " on." : " off.")
          : "All parts off. Turn one on to hear it.",
      );
      revise();
    });
    b.setAttribute("aria-pressed", "true");
  }
  for (const [id, title, depth] of /** @type {const} */ ([
    ["wobble", "Wobble", 35],
    ["haze", "Shoegaze", 56],
    ["glitch", "Glitch", 28],
  ])) {
    const label = document.createElement("label"),
      knob = document.createElement("input"),
      amount = document.createElement("span");
    knob.type = "range";
    knob.id = id;
    knob.value = String(depth);
    amount.textContent = depth + "%";
    knob.oninput = () => {
      amount.textContent = knob.value + "%";
    };
    knob.onchange = revise;
    label.append(title, knob, amount);
    el("knobs").append(label);
  }
  for (const [name, sequence] of Object.entries(reel.edits))
    select("edition").add(
      new Option(name + " · " + clock((sequence.length * reel.barFrames[name]) / reel.rate), name),
    );
  select("edition").value = firstEdition;
  /** @param {string} name */
  function voiceName(name) {
    if (name === "felt") return "Felt piano";
    const label = name === "muted" || name === "open" ? name + " guitar" : name;
    return label[0].toUpperCase() + label.slice(1).replace(" hat", " hi-hat");
  }
  for (const name of Object.keys(reel.pads)) select("voice").add(new Option(voiceName(name), name));
  select("edition").onchange = edition;
  select("voice").onchange = pads;
  loop.onchange = () => {
    if (!playing) return;
    const bar = Math.floor(elapsed() / barSeconds);
    stopBar = loop.checked ? Infinity : (Math.floor(bar / order.length) + 1) * order.length;
    // A decision during the final bar changes the already queued downbeat.
    if (bar % order.length === order.length - 1) revise();
  };
  el("home").onclick = () => jump(0);
  seek.onchange = () => jump((Number(seek.value) - 1) * barSeconds);
  el("play").onclick = () => (playing || starting ? pause() : void play());
  el("dry").onclick = () => fade(0);
  el("wet").onclick = () => fade(1);
  function hide() {
    songRevision++;
    pause("Paused. Press Play to continue.");
    for (const stop of notes) stop();
    notes.clear();
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) hide();
  });
  window.addEventListener("pagehide", (event) => {
    hide();
    if (!event.persisted) {
      disposed = true;
      closeStudioAudio(graph?.ctx);
    }
  });
  // The score writes its stereo doubles and delay taps as extra cues. Match only
  // the offsets of the same recorded sample, including notes spanning a splice.
  /** @type {Record<string,number[]>} */
  const returns = { Guitar: [15, 155], Pluck: [155, 188, 190, 270, 320], Kit: [25] };
  /** @param {Entry[]} hits */
  function onsets(hits) {
    const starts = new Set(hits.map(([offset, key]) => key + ":" + offset));
    return hits
      .filter(
        ([offset, key, , , part]) =>
          offset >= 0 &&
          parts.has(part) &&
          !returns[part]?.some((ms) =>
            starts.has(key + ":" + (offset - Math.round((ms * reel.rate) / 1000))),
          ),
      )
      .map(([offset]) => offset);
  }
  registerTake(() => {
    const start = Math.floor(at() / barSeconds);
    const length = Math.min(4, order.length - start);
    const left = new Float32Array(size * length),
      right = new Float32Array(left.length);
    const wet = blend(),
      attacks = [];
    for (let b = 0; b < length; b++) {
      const pair = passage(start + b);
      for (const [i, line] of [left, right].entries()) {
        for (let j = 0; j < size; j++)
          line[b * size + j] = masterLevel * ((1 - wet) * pair.dry[i][j] + wet * pair.wet[i][j]);
      }
      for (const frame of onsets(reel.bars[order[start + b]].hits)) attacks.push(frame + b * size);
    }
    if (!attacks.length) throw Error("Choose a passage with notes or turn on another part.");
    const settings = [
      [...parts].join(", "),
      Math.round(100 * wet) + "% shaped",
      ...["wobble", "haze", "glitch"].map((id) => id + " " + input(id).value + "%"),
    ].join(" · ");
    attacks.sort((a, b) => a - b);
    const label = select("edition").value + " · bar " + (start + 1);
    const take = { label, settings, left, right, rate: reel.rate, attacks, palette: "Afterglow" };
    if (length === 1) return [take];
    const phrase = {
      ...take,
      label: select("edition").value + " · bars " + (start + 1) + "–" + (start + length),
    };
    if (attacks[0] >= size) return [phrase];
    return [
      {
        ...take,
        left: left.slice(0, size),
        right: right.slice(0, size),
        attacks: attacks.filter((frame) => frame < size),
      },
      phrase,
    ];
  }, hide);
  edition();
  fade(0);
})();
