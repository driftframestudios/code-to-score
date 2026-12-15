// The desk owns playback. The bank prepares one section at a time, including its incoming tails.
const tapesBank = (() => {
  /** @typedef {[frame:number,id:number,left:number,right:number,midi:number|null,bar:number]} Strike */
  /** @typedef {{gain:number,arrival:number,gap:number,fade:number[],duck:number,delays:[number,number,number][]}} WindFx */
  /** @typedef {{key:string,rate:number,bar:number,bars:number,beat:number,sections:{bar:number,n:number}[],
   *   signals:Record<string,[number,number,number,number,number][]>,rows:Strike[][],leads:Record<string,Strike[]>,kicks:number[],
   *   fx:WindFx,voices:[number,number,number,boolean][],samples:string}} WindScore */
  /** @typedef {(midi:number,track:number,sourceBar:number)=>number} Tuning */

  // Use a classic sibling script so the portable desk also works from file URLs.
  /** @param {string} key @param {AbortSignal} [signal] @returns {Promise<WindScore>} */
  function read(key, signal) {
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
      if (signal?.aborted || !/^[a-z-]{1,32}$/.test(key)) return failed();
      signal?.addEventListener("abort", failed, { once: true });
      script.onerror = failed;
      script.onload = () => {
        try {
          const score = JSON.parse(script.dataset.wind || "");
          if (score.key !== key || score.rate !== 48000) return failed();
          done();
          resolve(score);
        } catch {
          failed();
        }
      };
      script.src = "wind-" + key + ".js";
      document.head.append(script);
    });
  }

  /** @param {WindScore} score */
  async function unpack(score) {
    const binary = atob(score.samples);
    score.samples = "";
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < bytes.length; i++) bytes[i] = binary.charCodeAt(i);
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
    const raw = new Uint8Array(await new Response(stream).arrayBuffer());
    let start = 0;
    const voices = score.voices.map(([, length, peak, noise]) => {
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
      return wave;
    });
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

  /** @param {WindScore} score @param {Float32Array[]} voices */
  function prepare(score, voices) {
    const { rate, fx } = score;
    /** @param {number} frames */
    const buffer = (frames) => new AudioBuffer({ numberOfChannels: 2, sampleRate: rate, length: frames });
    /** @type {{key:string, parts:AudioBuffer[]}|undefined} */
    let last;

    /** @param {number} index @param {string} [lead] @param {Tuning} [transform] @param {number} [tempoFactor] */
    function section(index, lead = "silk", transform, tempoFactor = 1) {
      const key = [index, lead, tempoFactor].join("/");
      if (!transform && last?.key === key) return last.parts;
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
      const opening = Math.max(0, start - delays.reduce((sum, tap) => sum + tap.time, 0));
      const duck = new Float32Array(end - start).fill(1);
      for (const frame of score.kicks) {
        const offset = Math.round(frame / tempoFactor) - start;
        for (let i = Math.max(-offset, 0); i < Math.min(rate * 0.22, duck.length - offset); i++) {
          const t = i / rate;
          duck[offset + i] *= 1 - fx.duck * (1 - Math.exp(-t * 720)) * Math.exp(-14 * t);
        }
      }
      const parts = score.rows.map((row, track) => {
        const first = track < 2 ? opening : start;
        const left = new Float32Array(end - first),
          right = new Float32Array(end - first);
        const events = track === 0 && Object.hasOwn(score.leads, lead) ? score.leads[lead] : row;
        for (const [frame, id, l, r, midi, sourceBar] of events) {
          const at = Math.round(frame / tempoFactor) - first;
          const wave = voices[id];
          if (at >= left.length || at + 2 * wave.length <= 0) continue;
          const speed = transform && midi !== null ? ratio(transform(midi, track, sourceBar) - midi) : 1;
          const limit = Math.min(left.length - at, wave.length / speed);
          for (let i = Math.max(-at, 0); i < limit; i++) {
            const x = speed === 1 ? wave[i] : interpolate(wave, i * speed);
            left[at + i] += l * x;
            right[at + i] += r * x;
          }
        }
        // Walk backward so this tap sees only earlier taps, never its own feedback.
        if (track < 2)
          for (const { time, amount, room } of delays) {
            const level = amount * (track === 1 && !room ? 0.7 : 1);
            for (let i = left.length - 1; i >= time; i--) {
              left[i] += level * right[i - time];
              right[i] += level * left[i - time];
            }
          }
        const out = buffer(end - start);
        const l = out.getChannelData(0),
          r = out.getChannelData(1);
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
        return out;
      });
      if (!transform) last = { key, parts };
      return parts;
    }

    /** @param {string} kind */
    function signal(kind = "harbor", semitones = 0, tempoFactor = 1) {
      if (!Object.hasOwn(score.signals, kind)) throw RangeError("Choose Harbor, Glass or Wood.");
      const speed = ratio(semitones);
      // Shift attacks in beats. Pitch shifts change the tails but leave the pickup in place.
      const beat = (rate * score.beat) / tempo(tempoFactor);
      const out = buffer(Math.round(beat * 3 + rate * 1.42));
      const left = out.getChannelData(0),
        right = out.getChannelData(1);
      for (const [offset, id, anchor, l, r] of score.signals[kind]) {
        const wave = voices[id],
          when = Math.round(beat * (1 + offset));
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
    return { section, signal };
  }

  /** @param {string} key @param {AbortSignal} [signal] */
  async function load(key, signal) {
    const score = await read(key, signal);
    const voices = await unpack(score);
    signal?.throwIfAborted();
    return prepare(score, voices);
  }
  return { load };
})();
