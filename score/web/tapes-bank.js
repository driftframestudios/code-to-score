// The desk owns playback. The bank prepares one section at a time, including its incoming tails.
const tapesBank = (() => {
  /** @typedef {[frame:number,id:number,left:number,right:number,midi:number|null,bar:number]} Strike */
  /** @typedef {{gain:number,arrival:number,gap:number,fade:number[],duck:number,delays:[number,number,number][]}} WindFx */
  /** @typedef {{at:number,life:number,level:number,freq:number,pan:number,partials:number[],attack:number,bend:number,frames:number,anchor:number,offset:number}} WindSignal */
  /** @typedef {{key:string,rate:number,bar:number,bars:number,beat:number,sections:{bar:number,n:number}[],
   *   signals:Record<string,WindSignal[]>,harmonics:number[],rows:Strike[][],leads:Record<string,Strike[]>,kicks:number[],
   *   fx:WindFx,voices:[number,number,number,boolean,[string,number]?][],samples:string,pitched:string}} WindScore */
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

  const { lead, tone } = tapeTones;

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
    let blocks = 0, percussion = 0;
    for (const [, length, , noise, spec] of score.voices) {
      if (!Number.isSafeInteger(length) || length <= 0 || length > 48000 * 60)
        throw Error("Check the tape length.");
      if (spec) continue;
      if (noise) percussion += length;
      else blocks += Math.ceil(length / 256);
    }
    if (percussion > 64 * 1024 * 1024) throw Error("Check the tape length.");
    const stream = new Blob([soundBytes(score.samples)]).stream().pipeThrough(new DecompressionStream("deflate"));
    const reader = stream.getReader();
    const raw = new Uint8Array(percussion);
    let offset = 0;
    try {
      while (true) {
        signal?.throwIfAborted();
        const {done, value} = await reader.read();
        if (done) break;
        raw.set(value, offset);
        offset += value.length;
      }
    } finally {
      await reader.cancel();
    }
    if (offset !== percussion) throw Error("Rebuild the incomplete tape.");
    const notes = pcmReader(score.pitched, blocks);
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
        const words = notes.lane(length);
        const scale = peak / 32767;
        for (let i = 0; i < length; i++) wave[i] = words[i] * scale;
      }
      voices.push(wave);
    }
    notes.finish();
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
          score.samples = score.pitched = "";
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
