// The desk owns playback. The bank prepares one section at a time, including its incoming tails.
const tapesBank = (() => {
  /** @typedef {[frame:number,id:number,left:number,right:number,midi:number|null,bar:number]} Strike */
  /** @typedef {{gain:number,arrival:number,gap:number,fade:number[],duck:number,delays:[number,number,number][]}} WindFx */
  /** @typedef {{at:number,life:number,level:number,freq:number,pan:number,partials:number[],attack:number,bend:number,frames:number,anchor:number,offset:number}} WindSignal */
  /** @typedef {{key:string,rate:number,bar:number,bars:number,beat:number,sections:{bar:number,n:number}[],
   *   signals:Record<string,WindSignal[]>,harmonics:number[],rows:Strike[][],leads:Record<string,Strike[]>,kicks:number[],
   *   fx:WindFx,voices:[number,number,number,boolean,[string,number]?][],samples:string}} WindScore */
  /** @typedef {[Float32Array, Float32Array]} Stereo */
  /** @typedef {{index:number, lead:string, speed:number}} Section */

  // Use a classic sibling script so the portable desk also works from file URLs.
  /** @param {SongTape} tape @param {AbortSignal} [signal] @returns {Promise<WindScore>} */
  function read({ key, bankUrl }, signal) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      function done() {
        window.clearTimeout(timer);
        signal?.removeEventListener("abort", failed);
        script.onerror = script.onload = null;
        script.remove();
      }
      function failed() {
        done();
        reject(signal?.aborted ? signal.reason : Error("Keep the tape files beside the studio and try again."));
      }
      const timer = window.setTimeout(failed, 30000);
      const match = /^(?:sounds\/[0-9a-f]{24}\/wind-([a-z-]{1,32})\.js|wind-([a-z-]{1,32})\.js\?v=[0-9a-f]{24})$/.exec(bankUrl);
      if (signal?.aborted || !match || (match[1] || match[2]) !== key) return failed();
      signal?.addEventListener("abort", failed, { once: true });
      script.onerror = failed;
      script.onload = () => {
        try {
          const score = JSON.parse(script.dataset.wind || "");
          if (score.key !== key || score.rate !== 48000 || !Array.isArray(score.harmonics)) return failed();
          done();
          resolve(score);
        } catch {
          failed();
        }
      };
      script.src = bankUrl;
      document.head.append(script);
    });
  }

  const stringWeights = Array.from({ length: 12 }, (_, i) => Math.sin(0.78 * (i + 1)) / (i + 1));

  /** @param {[string,number]} spec @param {number} length @param {number[]} harmonics */
  function tone([name, midi], length, harmonics) {
    const { sin, exp, min, tanh, PI } = Math;
    const hz = 440 * 2 ** ((midi - 69) / 12),
      omega = 2 * PI * hz;
    const wave = new Float32Array(length),
      fade = name === "bell" ? 0 : min(Math.floor(length / 3), 1968);
    const finger = Array.from({ length: name === "finger" ? 12 : 0 }, (_, j) => {
      const n = j + 1;
      return stringWeights[j] / (1 + ((hz * n) / 1550) ** 2) ** 0.85;
    });
    let integral = 0,
      peak = 1;
    for (let i = 0; i < length; i++) {
      const t = i / 48000,
        w = omega * t,
        end = (length - i) / 48000;
      let x = 0;
      switch (name) {
        case "wash":
          x = (sin(w + 0.13 * sin(4 * t)) + 0.24 * sin(2.005 * w)) * min(1, t / 0.35);
          break;
        case "bell":
          // tools.scores.palette.bell has its own 1 ms attack and 40 ms release.
          x =
            tanh(1.7 * (sin(w) + 0.38 * sin(1.512 * w) + 0.25 * sin(3 * w) + 0.17 * sin(4.54 * w))) *
            exp(-6 * t) *
            (1 - exp(-1000 * t)) *
            min(1, end / 0.04);
          break;
        case "electric":
          x =
            0.85 *
            sin(w + 1.25 * sin(w * 2.001) * exp(-9 * t)) *
            min(1, t / 0.01) *
            exp(-3.7 * t) *
            min(1, (1.04 - 1 / 48000 - t) / 0.1);
          break;
        case "chime":
          x =
            0.8 *
            (sin(w + 1.45 * sin(2.01 * w) * exp(-34 * t)) + 0.42 * sin(w * 1.004) + 0.21 * sin(0.5 * w)) *
            min(1, t / 0.004) *
            exp(-2 * t) *
            min(1, (2 - 1 / 48000 - t) / 0.09);
          break;
        case "pad":
        case "pulsing pad": {
          const a = w + 0.16 * sin(2 * PI * 0.31 * t);
          x = (sin(a) + 0.2 * sin(2 * a) + 0.09 * sin(3 * a)) * min(1, t / 0.24) * min(1, end / 0.26);
          if (name === "pulsing pad") x *= 0.3 + 0.7 * (1 - exp(-(t % 0.5) * 12));
          peak = Math.max(peak, Math.abs(x));
          break;
        }
        case "round":
        case "sub": {
          const sub = name === "sub";
          const rise = sub ? 0.5 * exp(-18 * t) + 7 * exp(-52 * t) : exp(-16 * t);
          integral += (omega * 2 ** (rise / 12)) / 48000;
          const a = integral;
          x = sub
            ? tanh(1.15 * sin(a) + 0.25 * sin(2 * a) + 0.09 * sin(3 * a)) * exp(-0.64 * t) * (1 - exp(-105 * t))
            : tanh(1.5 * sin(a) + 0.24 * sin(2 * a) + 0.19 * sin(3 * a)) *
              min(t / 0.012, 1) *
              min(1, end / 0.068) *
              exp(-1.85 * t);
          break;
        }
        case "pluck": {
          const a = w + 0.12 * sin(2 * PI * 2.6 * t);
          // Each successive partial loses the same fraction at this instant.
          // Multiply by that ratio instead of evaluating exp for each partial.
          const loss = exp(-1.7 * t);
          let level = exp(-4 * t);
          for (let k = 1; k <= harmonics.length; k++) {
            level *= loss;
            x += harmonics[k - 1] * sin(k * a) * level;
          }
          x *= (1 - exp(-t * 330)) * min(1, end / 0.035);
          break;
        }
        case "finger": {
          const a = omega * (t + 0.00015 * (1 - exp(-95 * t)));
          const loss = exp(-0.7 * t);
          let level = exp(-1.6 * t);
          for (let k = 1; k <= 12; k++) {
            level *= loss;
            x += finger[k - 1] * sin(a * k * (1 + 0.000035 * k * k)) * level;
          }
          x *=
            1.3 *
            1.1 *
            (1 - 0.12 * exp(-32 * t)) *
            sin((min(t / 0.007, 1) * PI) / 2) ** 2 *
            min(1, (2 - 1 / 48000 - t) / 0.12);
          break;
        }
        case "gaze": {
          const a = w + 0.11 * sin(10 * t);
          const loss = exp(-1.75 * t);
          let left = 0,
            right = 0,
            level = 1;
          for (let k = 1; k <= 7; k++) {
            level *= loss;
            const g = stringWeights[k - 1] * level;
            left += sin(k * a * 1.003) * g;
            right += sin(k * a * 0.997) * g;
          }
          x = (tanh(2.3 * left) + tanh(2.3 * right)) * 0.55 * (1 - exp(-160 * t));
          break;
        }
        default:
          throw Error("Rebuild this tape and its player together.");
      }
      wave[i] = fade ? x * min(1, (length - 1 - i) / (fade - 1)) : x;
    }
    if (peak > 1) for (let i = 0; i < length; i++) wave[i] /= peak;
    return wave;
  }

  // The editor caches each generated note. A reply can play before its tape loads.
  const leadSeconds = new Map([
    ["Chime", 1.32],
    ["Gaze", 0.83],
    ["Finger", 0.85],
    ["Electric", 1.04],
    ["Pluck", 0.62],
    ["Bell", 0.4],
  ]);

  /** @param {string} name @param {number} midi @param {number[]} [harmonics] */
  function lead(name, midi, harmonics = []) {
    const duration = leadSeconds.get(name);
    if (!duration) return;
    if (!Number.isInteger(midi) || midi < 0 || midi > 127) throw RangeError("Use a MIDI note from 0 to 127.");
    const wave = tone([name.toLowerCase(), midi], Math.round(duration * 48000), harmonics);
    // Match freeplay.sample over one eighth note at 120 BPM.
    const eighth = 12000;
    let power = 0,
      peak = 0;
    for (let i = 0; i < wave.length; i++) {
      if (i < eighth) power += wave[i] * wave[i];
      peak = Math.max(peak, Math.abs(wave[i]));
    }
    if (!(power > 0)) throw Error("Rebuild the lead with its harmonics.");
    const gain = Math.min(0.24 / Math.sqrt(power / eighth), 0.97 / peak);
    for (let i = 0; i < wave.length; i++) wave[i] *= gain;
    return wave;
  }

  /** @param {WindSignal} cue @param {number} frames */
  function arrival(cue, frames) {
    const { freq, bend, anchor, life, attack, partials, level, offset } = cue;
    const wave = new Float32Array(frames);
    for (let i = 0; i < frames; i++) {
      const x = (i - anchor) / 48000 + offset,
        u = Math.max(0, anchor ? -x : x);
      const phase = 2 * Math.PI * freq * (x + bend * 0.044 * Math.exp(-Math.max(0, x) / 0.044));
      let amplitude = 0;
      for (let j = 0; j < partials.length; j++)
        amplitude += partials[j] * Math.sin((j + 1) * phase) * Math.exp(-u * j * 1.55);
      wave[i] = amplitude * (1 - Math.exp(-u / attack)) ** 2 * Math.exp(-u / life) * level;
    }
    return wave;
  }

  /** @param {WindScore} score @param {AbortSignal} [signal] */
  async function unpack(score, signal) {
    const binary = atob(score.samples);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < bytes.length; i++) bytes[i] = binary.charCodeAt(i);
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
    const raw = new Uint8Array(await new Response(stream).arrayBuffer());
    let start = 0;
    const voices = [];
    // Prepare the selected tape in short batches. Keep Stop available between notes.
    let deadline = performance.now() + 10;
    for (const [, length, peak, noise, spec] of score.voices) {
      if (signal && performance.now() >= deadline) {
        await new Promise((resolve) => setTimeout(resolve, 0));
        deadline = performance.now() + 10;
      }
      signal?.throwIfAborted();
      if (spec) {
        voices.push(tone(spec, length, score.harmonics));
        continue;
      }
      const wave = new Float32Array(length);
      if (noise) {
        const scale = peak / (127 * 127);
        for (let i = 0; i < length; i++) {
          const n = (raw[start++] << 24) >> 24;
          wave[i] = n * Math.abs(n) * scale;
        }
      } else {
        // Undo three successive differences in signed 16-bit arithmetic.
        let second = 0,
          first = 0,
          sample = 0;
        for (let i = 0; i < length; i++) {
          second = (second + raw[start + i] + 256 * raw[start + length + i]) & 65535;
          first = (first + second) & 65535;
          sample = (sample + first) & 65535;
          wave[i] = ((sample << 16) >> 16) * (peak / 32767);
        }
        start += length * 2;
      }
      voices.push(wave);
    }
    if (start !== raw.length) throw Error("Rebuild the incomplete tape.");
    return voices;
  }

  /** @param {number} factor */
  function tempo(factor) {
    if (!Number.isFinite(factor) || factor < 0.5 || factor > 2) throw RangeError("Use half to double tempo.");
    return factor;
  }

  /** @param {number} semitones */
  function ratio(semitones) {
    if (!Number.isFinite(semitones) || Math.abs(semitones) > 12) throw RangeError("Stay within one octave.");
    return 2 ** (semitones / 12);
  }

  /** @param {Float32Array} wave @param {number} at */
  function interpolate(wave, at) {
    if (at < 0 || at >= wave.length) return 0;
    const i = Math.floor(at);
    return wave[i] + (at - i) * ((wave[i + 1] || 0) - wave[i]);
  }

  /** @param {Float32Array} left @param {Float32Array} right @param {number} time
   *  @param {number} level @param {number} first */
  function echo(left, right, time, level, first) {
    // Each tap sees earlier taps, never its own feedback. Skip samples that cannot reach this section.
    for (let i = left.length - 1; i >= first; i--) {
      left[i] += level * right[i - time];
      right[i] += level * left[i - time];
    }
  }

  // Both paths use the same mixer. Only the page owns Web Audio and its clock.
  /** @param {WindScore} score @param {Float32Array[]} voices @param {Section} part
   * @param {AbortSignal} [signal] */
  async function mix(score, voices, {index, lead, speed: tempoFactor}, signal) {
    const { rate, fx } = score;
    const mark = score.sections[index];
    if (!mark) throw RangeError("Choose a section on this tape.");
    const bar = score.bar / tempo(tempoFactor);
    /** @param {number} n */
    const edge = (n) => Math.round(n * bar * rate);
    const start = edge(mark.bar),
      end = edge(mark.bar + mark.n);
    const arrival = edge(fx.arrival),
      gap = arrival - Math.round(fx.gap * bar * rate);
    const fade = Math.round(0.066 * rate);
    const delays = fx.delays.map(([div, seconds, amount]) => ({
      time: Math.round((div * bar + seconds) * rate),
      amount,
      room: div === 0,
    }));
    const reach = delays.reduce((sum, tap) => sum + tap.time, 0);
    const opening = Math.max(0, start - reach);
    const duck = new Float32Array(end - start).fill(1);
    for (const frame of score.kicks) {
      const offset = Math.round(frame / tempoFactor) - start;
      for (let i = Math.max(-offset, 0); i < Math.min(rate * 0.22, duck.length - offset); i++) {
        const t = i / rate;
        duck[offset + i] *= 1 - fx.duck * (1 - Math.exp(-t * 720)) * Math.exp(-14 * t);
      }
    }
    /** @type {Stereo[]} */
    const parts = [];
    for (const [track, row] of score.rows.entries()) {
      // Portable file players yield between tracks. The Worker owns a single job.
      if (signal && track) await new Promise(resolve => setTimeout(resolve, 0));
      signal?.throwIfAborted();
      const first = track < 2 ? opening : start;
      const left = new Float32Array(end - first),
        right = new Float32Array(end - first);
      const events = track === 0 && Object.hasOwn(score.leads, lead) ? score.leads[lead] : row;
      for (const [frame, id, l, r] of events) {
        const at = Math.round(frame / tempoFactor) - first;
        if (at >= left.length || at + 2 * score.voices[id][1] <= 0) continue;
        const wave = voices[id];
        const limit = Math.min(left.length - at, wave.length);
        for (let i = Math.max(-at, 0); i < limit; i++) {
          const x = wave[i];
          left[at + i] += l * x;
          right[at + i] += r * x;
        }
      }
      if (track < 2) {
        let remaining = reach;
        for (const { time, amount, room } of delays) {
          remaining -= time;
          const level = amount * (track === 1 && !room ? 0.7 : 1);
          echo(left, right, time, level, Math.max(time, start - first - remaining));
        }
      }
      const l = new Float32Array(end - start),
        r = new Float32Array(end - start);
      const closing = edge(score.bars),
        tail = Math.round(rate * fx.fade[track]);
      for (let i = 0; i < l.length; i++) {
        const n = start + i;
        let g = track === 1 ? duck[i] : track === 2 ? 0.48 + 0.52 * duck[i] : 1;
        if (fx.gap && n < arrival && n >= gap - fade) g *= Math.max(0, (gap - n - 1) / (fade - 1));
        if (n >= closing - tail) g *= (closing - n - 1) / (tail - 1);
        const a = left[n - first] * g,
          b = right[n - first] * g;
        l[i] = fx.duck ? 1.3 * Math.tanh(a / 1.3) * fx.gain : a;
        r[i] = fx.duck ? 1.3 * Math.tanh(b / 1.3) * fx.gain : b;
      }
      parts.push([l, r]);
    }
    return parts;
  }

  // The cue begins one beat before the chord change. The caller supplies
  // the space after it in the same units (frames for the loop, seconds for a tape).
  /** @param {number} edge @param {number} beat @param {number} release */
  function arrivalWindow(edge, beat, release) {
    return { start: edge - beat, length: beat + release };
  }

  /** @typedef {Pick<WindScore,"rate"|"beat"|"signals">} PickupBank */
  /** @param {PickupBank} score */
  function signals(score) {
    const { rate } = score;
    /** @type {Map<WindSignal, Float32Array>} */
    const cues = new Map();
    /** @param {string} kind @param {number} [semitones] @param {number} [tempoFactor]
     *  @param {(midi:number)=>number} [fit] @param {number} [limit] */
    function signal(kind = "harbor", semitones = 0, tempoFactor = 1, fit, limit = Infinity) {
      if (!Object.hasOwn(score.signals, kind)) throw RangeError("Choose Harbor, Glass or Wood.");
      const transpose = ratio(semitones);
      // Shift attacks in beats. Pitch shifts change the tails but leave the pickup in place.
      const beat = (rate * score.beat) / tempo(tempoFactor);
      const length = Math.min(limit, Math.round(beat * 3 + rate * 1.42));
      const out = new AudioBuffer({ length, sampleRate: rate, numberOfChannels: 2 });
      const left = out.getChannelData(0),
        right = out.getChannelData(1);
      for (const cue of score.signals[kind]) {
        const { at, anchor, pan } = cue,
          l = Math.sqrt(1 - pan),
          r = Math.sqrt(1 + pan);
        // Fit the transposed note, keeping the original wave and its beat anchor.
        let speed = transpose;
        if (fit) {
          const midi = Math.round(69 + 12 * Math.log2(cue.freq / 440));
          speed = ratio(fit(midi + semitones) - midi);
        }
        const when = Math.round(beat * (1 + at));
        // Synthesize only the part that can reach this buffer. Keep one
        // reusable prefix per cue, including the next interpolation sample.
        const frames = Math.min(cue.frames, Math.ceil(anchor + (length - when) * speed) + 1);
        if (frames <= 0) continue;
        let wave = cues.get(cue);
        if (!wave || wave.length < frames) {
          wave = arrival(cue, frames);
          cues.set(cue, wave);
        }
        const from = Math.max(0, Math.ceil(when - anchor / speed));
        const until = Math.min(left.length, when + (wave.length - anchor) / speed);
        for (let i = from; i < until; i++) {
          const x = interpolate(wave, anchor + (i - when) * speed);
          left[i] += l * x;
          right[i] += r * x;
        }
      }
      // Level-match the completed phrase with room for the band on the downbeat.
      let power = 0,
        peak = 0;
      for (let i = 0; i < left.length; i++) {
        const fade = Math.min(1, i / (rate * 0.05), (left.length - i - 1) / (rate * 0.34));
        const l = (left[i] *= fade),
          r = (right[i] *= fade);
        power += l * l + r * r;
        peak = Math.max(peak, Math.abs(l), Math.abs(r));
      }
      const gain = Math.min(0.03 / Math.sqrt(power / (2 * left.length)), 0.217 / peak);
      for (let i = 0; i < left.length; i++) {
        left[i] *= gain;
        right[i] *= gain;
      }
      return out;
    }
    return signal;
  }

  // The export publishes this same source at a content-versioned sibling URL.
  // A worker receives only the selected tape and section, never a user file.
  if (typeof window === "undefined" && typeof self !== "undefined") {
    /** @type {WindScore} */
    let score;
    /** @type {Float32Array[]} */
    let voices;
    self.onmessage = async ({data}) => {
      try {
        if (data.score) {
          score = data.score;
          voices = await unpack(score);
          score.samples = "";
        }
        const tracks = await mix(score, voices, data.part);
        self.postMessage(tracks, {transfer: tracks.flatMap(pair => pair.map(channel => channel.buffer))});
      } catch {
        self.postMessage(null);
      }
    };
  }

  /** @param {SongTape} tape @param {AbortSignal} [signal] */
  async function load(tape, signal) {
    const score = await read(tape, signal);
    signal?.throwIfAborted();
    const path = tape.workerUrl;
    let enabled = location.protocol !== "file:" && typeof Worker === "function" &&
      /^(?:tapes-worker\.js\?v=[0-9a-f]{24}|sounds\/[0-9a-f]{24}\/tapes-worker\.js)$/.test(path);
    /** @type {Worker|undefined} */
    let worker;
    /** @type {Float32Array[]|undefined} */
    let voices;
    /** @type {{key:string, parts:AudioBuffer[]}|undefined} */
    let last;
    function dispose() {
      worker?.terminate();
      worker = undefined;
      voices = undefined;
      last = undefined;
    }

    // Only one section can be in flight. Abort terminates that job before
    // a newer run can install its own listeners or schedule any samples.
    /** @param {Section} part @param {AbortSignal} run @returns {Promise<Stereo[]>} */
    function background(part, run) {
      return new Promise((resolve, reject) => {
        const initial = !worker;
        const job = worker ??= new Worker(path);
        const timer = setTimeout(fail, 5000);
        function clear() {
          clearTimeout(timer);
          run.removeEventListener("abort", fail);
          job.onmessage = job.onerror = job.onmessageerror = null;
        }
        function fail() {
          clear();
          dispose();
          reject(new Error("Tape preparation interrupted."));
        }
        job.onerror = (event) => {
          event.preventDefault();
          fail();
        };
        job.onmessageerror = fail;
        job.onmessage = ({data}) => {
          if (!data) return fail();
          clear();
          resolve(data);
        };
        run.addEventListener("abort", fail, {once:true});
        try {
          job.postMessage(initial ? {score, part} : {part});
        } catch {
          fail();
        }
      });
    }

    /** @param {number} index @param {string} lead @param {number} speed @param {AbortSignal} run */
    async function section(index, lead, speed, run) {
      run.throwIfAborted();
      const key = [index, lead, speed].join("/");
      if (last?.key === key) return last.parts;
      const part = {index, lead, speed};
      let tracks;
      if (enabled) {
        try {
          tracks = await background(part, run);
        } catch {
          run.throwIfAborted();
          enabled = false;
        }
      }
      if (!tracks) {
        voices ??= await unpack(score, run);
        tracks = await mix(score, voices, part, run);
      }
      run.throwIfAborted();
      const parts = tracks.map(pair => {
        const out = new AudioBuffer({numberOfChannels: 2, sampleRate: score.rate, length: pair[0].length});
        out.getChannelData(0).set(pair[0]);
        out.getChannelData(1).set(pair[1]);
        return out;
      });
      last = {key, parts};
      return parts;
    }
    return {section, signal: signals(score), dispose};
  }
  return { load, signals, arrivalWindow, lead, tone };
})();
