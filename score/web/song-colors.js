// Each style has a pocket of its own. Onsets are sixteenths, measured from the bar line.
/** @typedef {{bars:number,bar:number,chords:{root:number,notes:number[]}[],call:number[]}} ColorShape */
/** @typedef {{groove:string,lead:string,contour:string,transition:string,accent:string,color:string,seed:number,echo:number,scope:string,fit?:SongFit}} ColorPlan */
/** @typedef {(key:string)=>Float32Array} ColorSample */
/** @typedef {(AudioBuffer|null)[]} ColorParts */

const { songColors, songExit, colorVoices, playVoice } = (() => {
  const rate = 48000;
  // Bass gate is a fraction of the interval until its next attack. Chord ring
  // and the fourth-bar hat fill use sixteenths. Strum is in milliseconds.
  /** @typedef {{snare:"snare"|"rim",hat:"hat"|"brush",bass:string,gate:number,ring:number,
   *   strum:number,fill:number[],pedal?:boolean,open?:boolean}} Touch */
  /** @typedef {[number[],number[],number[],number[],number[],number,string,number,Touch?]} Pocket */
  // Keep the original twelve-step kick grids from Cirrus and Violet Hour
  // (tools/scores/chart.py) at the same fractions of a bar in any tempo.
  /** @param {...number} marks */
  const triplets = (...marks) => marks.map(s => (s * 4) / 3);
  /** @type {Record<string,Pocket>} Kick, backbeat, hats, bass, chords, swing, keys, reply density, touch. */
  const styles = {
    Bossa: [
      [0, 6, 8, 14],
      [0, 3, 6, 10, 13],
      [2, 4, 6, 8, 10, 12, 14],
      [0, 6, 8, 14],
      [0, 3, 6, 10, 13],
      0.05,
      "Halo",
      3,
    ],
    Trap: [[0, 5, 11, 14], [8], [0, 2, 4, 6, 7, 8, 10, 12, 13, 14, 15, 15.5], [0, 5, 11, 14], [0, 9], 0, "Hollow", 3],
    Chillhop: [[0, 7, 10], [4, 12], [0, 2, 3, 4, 6, 8, 10, 11, 12, 14], [0, 7, 10], [0, 7, 11], 0.29, "Velvet", 3],
    Shoegaze: [[0, 6, 8, 11], [4, 12], [0, 2, 4, 6, 8, 10, 12, 14], [0, 4, 8, 11, 14], [0, 4, 8, 12], 0, "Halo", 4],
    "Two-step": [[0, 6, 11], [4, 12], [2, 3, 6, 7, 10, 11, 14, 15], [0, 5, 8, 14], [2, 7, 10, 15], 0.12, "Glass", 4],
    "Neo-soul": [
      [0, 3, 9, 14],
      [4, 12],
      [0, 2, 4, 7, 8, 10, 12, 15],
      [0, 3, 7, 9, 14],
      [0, 5, 9, 14],
      0.18,
      "Velvet",
      3,
    ],
    Synthwave: [[0, 4, 8, 12], [4, 12], [2, 6, 10, 14], [0, 2, 4, 6, 8, 10, 12, 14], [0, 6, 8, 14], 0, "Silk", 5],
    "Post-rock": [[0, 8, 10], [4, 12, 15], [0, 3, 6, 8, 11, 14], [0, 6, 8], [0, 3, 6, 8, 11, 14], 0, "Halo", 4],
    Dub: [[0, 7, 10], [8], [2, 6, 10, 14], [0, 3, 10], [2, 6, 10, 14], 0.1, "Hollow", 2],
    Breakbeat: [
      [0, 3, 7, 10, 14],
      [4, 9, 12],
      [0, 2, 5, 6, 8, 10, 13, 14, 15],
      [0, 5, 7, 10, 14],
      [0, 7, 10],
      0.08,
      "Ember",
      4,
    ],
    House: [[0, 4, 8, 12], [4, 12], [0, 2, 4, 6, 8, 10, 12, 14], [2, 6, 10, 14], [2, 6, 10, 14], 0, "Silk", 5],
    "Ambient trap": [
      [0, 6, 11, 14], [8], [2, 4, 6, 7, 10, 12, 14], [0, 6, 11], [0, 11], 0, "Glass", 2,
      { snare: "rim", hat: "hat", bass: "Plain", gate: 0.98, ring: 9, strum: 34, fill: triplets(9, 10.5, 11, 11.5), open: true },
    ],
    "Witch house": [
      [0, 7, 10], [8], [0, 3, 6, 10, 13], [0, 7, 10], [0, 6, 12], 0, "Ember", 3,
      { snare: "snare", hat: "brush", bass: "Hollow", gate: 0.94, ring: 6, strum: 46, fill: [12, 13, 14, 15], pedal: true },
    ],
    Drag: [
      [0, 10], [8.5], [2, 6, 10, 14], [0, 10], [0, 8.5], 0, "Halo", 2,
      { snare: "snare", hat: "brush", bass: "Ember", gate: 1, ring: 10, strum: 73, fill: [12, 14.5], pedal: true, open: true },
    ],
    "Cloud rap": [
      triplets(0, 4, 9), [8], triplets(0, 2, 4, 6, 8, 10), triplets(0, 4, 9), triplets(0, 6, 10), 0, "Halo", 3,
      { snare: "rim", hat: "brush", bass: "Plain", gate: 0.96, ring: 7, strum: 52, fill: triplets(9, 10, 11), open: true },
    ],
    Phonk: [
      [0, 3, 6, 10, 14], [4, 12], [0, 2, 4, 5, 6, 8, 10, 12, 14], [0, 3, 6, 10, 14], [0, 3, 6, 12], 0.14, "Glass", 4,
      { snare: "snare", hat: "hat", bass: "Hollow", gate: 0.8, ring: 1.9, strum: 3, fill: [12, 14, 15, 15.5] },
    ],
    "Drift phonk": [
      [0, 4, 8, 12], [4, 12], [0, 2, 3, 6, 7, 10, 11, 14, 15], [0, 3, 6, 8, 11, 14], [0, 3, 6, 9, 12, 14], 0, "Glass", 5,
      { snare: "snare", hat: "hat", bass: "Ember", gate: 0.68, ring: 1.2, strum: 1, fill: [12, 13, 14, 14.5, 15, 15.5] },
    ],
    "Chill phonk": [
      [0, 5, 10], [4, 12], [2, 4, 7, 8, 10, 13, 14], [0, 5, 8, 13], [2, 7, 12], 0.23, "Afterglow", 3,
      { snare: "rim", hat: "hat", bass: "Silk", gate: 0.91, ring: 4.5, strum: 12, fill: [12, 14, 15], open: true },
    ],
    "Dark R&B": [
      [0, 6, 9], [8], [3, 6, 7, 11, 14], [0, 6, 9, 15], [0, 7, 13], 0.16, "Velvet", 2,
      { snare: "rim", hat: "brush", bass: "Plain", gate: 0.97, ring: 6, strum: 31, fill: [13, 14, 15.5], open: true },
    ],
    // Alt-R&B also covers the PBR&B pocket, with a clipped offbeat chord.
    "Alt-R&B": [
      [0, 3, 10, 13], [4, 12], [1, 3, 6, 8, 10, 11, 14], [0, 3, 7, 10, 13], [1, 4, 7, 10, 15], 0.22, "Velvet", 4,
      { snare: "rim", hat: "hat", bass: "Velvet", gate: 0.72, ring: 2.2, strum: 19, fill: [12, 13, 14, 15.5] },
    ],
    "Trap soul": [
      triplets(0, 5, 8, 11), [8], triplets(0, 2, 3, 4, 6, 8, 9, 10), triplets(0, 5, 8), triplets(0, 5, 9), 0, "Velvet", 3,
      { snare: "snare", hat: "hat", bass: "Plain", gate: 0.94, ring: 5, strum: 25, fill: triplets(9, 10, 10.5, 11, 11.5) },
    ],
    Original: [[], [], [], [], [0, 6, 10], 0, "Velvet", 3],
  };

  /** @param {number} length @param {AudioBuffer|null} [original] */
  function stereo(length, original) {
    const output = new AudioBuffer({ length, sampleRate: rate, numberOfChannels: 2 });
    if (original) for (let i = 0; i < 2; i++) output.getChannelData(i).set(original.getChannelData(i));
    return output;
  }

  const { octave } = songHarmony;

  /** @param {AudioBuffer} out @param {ColorSample} sample */
  function player(out, sample) {
    const l = out.getChannelData(0),
      r = out.getChannelData(1);
    /** @param {number} frame @param {string} name @param {number} gain */
    return (frame, name, gain, pan = 0, span = Infinity, speed = 1, slide = 0, release = 600, smooth = false) => {
      const wave = sample(name);
      const at = Math.round(frame);
      const n = Math.min(out.length - at, Math.floor(span), Math.floor(wave.length / speed));
      const left = gain * (1 - pan),
        right = gain * (1 + pan);
      const fade = Math.min(release, n / 4);
      // Integrate the glide into one continuous read head. Hold the target
      // pitch after the attack. Ordinary sample reads keep their exact offset.
      const bend = Math.min(rate * (smooth ? .17 : .085), n * 0.55);
      let phase = 0;
      for (let i = 0; i < n; i++) {
        const pos = slide ? phase : i * speed;
        const j = Math.floor(pos);
        if (j >= wave.length) break;
        if (slide) {
          // Ease both ends in semitones. Continue reading the same waveform.
          const t = Math.min(1, i / bend);
          const depth = (1 - t) ** 2 * (smooth ? 1 + 2 * t : 1);
          phase += 2 ** (slide / 12 * depth);
        }
        const point = speed === 1 && !slide ? wave[j] : wave[j] + (pos - j) * ((wave[j + 1] || 0) - wave[j]);
        const y = point * Math.min(1, (n - i - 1) / fade);
        l[at + i] += y * left;
        r[at + i] += y * right;
      }
    };
  }

  /** @param {AudioBuffer} out @param {number} start @param {number} delay @param {number} mix */
  function echo(out, start, delay, mix) {
    // The first bounce crosses channels. Each pass loses a little more treble.
    const l = out.getChannelData(0),
      r = out.getChannelData(1);
    let a = 0,
      b = 0;
    for (let i = start + delay; i < out.length; i++) {
      a += 0.23 * (r[i - delay] - a);
      b += 0.23 * (l[i - delay] - b);
      const blend = mix * Math.min(1, (i - start - delay) / 120, (out.length - i - 1) / 480);
      l[i] += a * blend;
      r[i] += b * blend;
    }
  }

  // The planner and the renderer must agree on which stems get replaced.
  /** @param {ColorPlan} params */
  function colorVoices({ scope, groove, lead, color }) {
    const band = scope === "All" || scope === "Backing";
    const answer = scope === "All" || scope === "Reply";
    const changeBand = band && groove !== "Original";
    const soft = groove === "Bossa" || groove === "Chillhop" || groove === "Dub";
    const pocket = styles[groove] ?? styles.Original;
    const low = pocket[8]?.bass ?? (soft ? "Velvet" : groove === "Trap" ? "Plain" : "Silk");
    return {
      band, answer, soft, pocket,
      kit: (band || scope === "Drums") && groove !== "Original",
      voice: band && (changeBand || color !== "Original") ? pocket[6] : "",
      lowVoice: changeBand ? low : "",
      lead: answer && lead !== "Original" ? lead : "",
    };
  }

  /** @param {ColorParts} parts @param {ColorShape} shape @param {ColorPlan} params @param {ColorSample} sample */
  function songColors(parts, shape, params, sample) {
    const { groove, contour, color } = params;
    const instruments = colorVoices(params);
    const { band, answer, soft, voice, lowVoice, lead } = instruments;
    const out = parts.slice();
    const length = /** @type {AudioBuffer} */ (parts[0]).length;
    /** @param {number} track */
    function replace(track) {
      const part = stereo(length);
      out[track] = part;
      return player(part, sample);
    }
    const kit = instruments.kit ? replace(3) : null;
    const keys = voice ? replace(1) : null;
    const low = lowVoice ? replace(2) : null;
    const reply = lead ? replace(4) : null;
    const [kick, snare, hats, bass, chops, swing, , density, touch] = instruments.pocket;
    const step = (shape.bar * rate) / 16;
    const mask = shape.call.reduce((bits, n) => bits | (1 << n), 0);
    const gaps = Array.from({ length: 8 }, (_, i) => i).filter((i) => !(mask & (1 << i)));
    // Keep replies in the gaps. The style and the same seed reproduce the same phrase.
    const signature = Array.from(groove).reduce(
      (v, c) => (Math.imul(v, 31) + c.charCodeAt(0)) >>> 0,
      params.seed ^ Math.imul(mask, 0x45d9f3b),
    );
    const wide = groove === "Shoegaze" || groove === "Post-rock";
    const backbeat = touch?.snare ?? (soft ? "rim" : "snare");
    const cymbal = touch?.hat ?? (soft ? "brush" : "hat");
    const spread = touch ? touch.strum * (rate / 1000) : wide ? 1700 : soft ? 450 : 200;
    const sustain = touch?.ring ?? (groove === "Dub" ? 1.3 : wide ? 8 : 3.9);
    const voicing = touch?.open ? [0, 2, 3] : [0, 1, 2];
    for (let bar = 0; bar < shape.bars; bar++) {
      const start = bar * 16 * step;
      const phase = bar % 4;
      const turn = (Math.imul(params.seed + 1, 0x9e3779b1) + 13 * bar) >>> 0;
      /** @param {number} s */
      const at = (s) => start + step * (s + (s % 2 === 1 ? swing : 0));
      if (kit) {
        for (const s of kick) kit(at(s), "kick", s === 0 ? 0.49 : 0.4);
        for (const s of snare) kit(at(s), backbeat, !touch && s % 4 ? 0.15 : 0.28, 0.08);
        // Replace beat four instead of doubling its attacks under a roll.
        const fill = phase === 3 && touch?.fill;
        for (const s of hats) {
          if (fill && s >= 12) break;
          const accent = (s + (turn % 3)) % 4 === 2;
          kit(at(s), cymbal, accent ? 0.107 : 0.065, s % 4 === 2 ? 0.31 : -0.27);
        }
        if (fill) {
          fill.forEach((s, j) => kit(at(s), cymbal, 0.065 + (0.05 * j) / fill.length, j % 2 ? 0.28 : -0.28));
        } else if (!touch && (phase === 1 || phase === 3)) {
          kit(at(13 + (turn % 3)), "rim", 0.13, -0.3);
          if (phase === 3)
            for (let j = 0; j < 3; j++) kit(at(14.5 + j * 0.5), "snare", 0.065 + 0.046 * j, 0.25 - j * 0.23);
        }
      }
      const harmony = shape.chords[bar];
      const chord = songHarmony.tones(harmony, color);
      const fit = params.fit;
      const anchors = fit ? songHarmony.anchors(harmony, fit) : chord;
      if (low) {
        const root = octave(harmony.root, 32);
        const fifth = fit ? songHarmony.nearest(root + 7, anchors) : root + 7;
        bass.forEach((s, j) => {
          const pitch = !touch?.pedal && j % 2 ? ((turn + j) % 3 === 0 ? root + 12 : fifth) : root;
          const next = bass[j + 1] ?? 16;
          const upper = pitch + 24;
          // Read a pitched note two octaves lower, keeping the original attack grid.
          low(
            at(s),
            lowVoice + "-" + upper,
            0.31,
            0,
            touch ? (at(next) - at(s)) * touch.gate : (next - s) * step * (soft ? 0.93 : 0.78),
            0.25,
          );
        });
      }
      if (keys)
        chops.forEach((s, j) => {
          for (let k = 0; k < 3; k++) {
            const proposed = chord[(voicing[k] + j + phase) % chord.length];
            const note = octave(fit ? songHarmony.nearest(proposed, anchors) : proposed, 54 + k * 3);
            keys(
              at(s) + k * spread,
              voice + "-" + note,
              wide ? 0.114 : 0.095,
              (k - 1) * 0.4,
              step * sustain,
            );
          }
        });
      if (reply && gaps.length) {
        const count = Math.min(gaps.length, Math.max(1, density + (phase === 3 ? 1 : 0) - (phase === 2 ? 1 : 0)));
        const rotation = (signature + bar * (groove.length + 1)) % gaps.length;
        const picks = Array.from(
          { length: count },
          (_, j) => gaps[(rotation + Math.floor((j * gaps.length) / count)) % gaps.length],
        ).sort((a, b) => a - b);
        const tones = Array.from(new Set(chord.map((n) => octave(n, 58)))).sort((a, b) => a - b);
        const line = tones.concat(tones.map((n) => n + 12));
        // A single open eighth carries the contour across four bars.
        const span = count === 1 ? 4 : count;
        const take = Math.min(span, line.length);
        const pivot = (signature + (count === 1 ? Math.floor(bar / 4) : bar)) % (line.length - take + 1);
        const phrase = picks.map((_, j) => {
          const pos = count === 1 ? phase : j;
          let i = Math.round(((take - 1) * pos) / (span - 1));
          if (contour === "fall") i = take - 1 - i;
          if (contour === "bounce")
            i = span === 2 ? (pos + phase) % 2 : Math.round((take - 1) * Math.sin((Math.PI * pos) / (span - 1)));
          return line[pivot + i];
        });
        const notes = fit ? songHarmony.line(phrase, picks, anchors, fit.style) : phrase;
        picks.forEach((s, j) => {
          const note = notes[j];
          const attack = j === 0 ? 0.3 : 0.245;
          reply(at(2 * s), lead + "-" + note, attack, j % 2 ? -0.17 : 0.32, (soft ? 4.5 : 3.5) * step);
        });
      }
    }
    const target = answer && out[4] ? 4 : band ? 1 : -1;
    const dry = out[target];
    if (params.echo > 0 && dry) {
      const wet = dry === parts[target] ? stereo(length, dry) : dry;
      echo(wet, 0, Math.round(step * (groove === "Dub" ? 6 : 3)), 0.0048 * params.echo);
      out[target] = wet;
    }
    return out;
  }

  /** @param {ColorParts} parts @param {ColorShape} shape @param {string} transition @param {number} seed @param {ColorSample} sample */
  function songExit(parts, shape, transition, seed, sample) {
    if (!["Roll", "Air", "Echo", "Fake-out", "Swell", "Half-time", "Rewind"].includes(transition)) return parts;
    const step = (shape.bar * rate) / 16;
    const length = /** @type {AudioBuffer} */ (parts[0]).length;
    const start = Math.max(0, length - Math.round(16 * step));
    const variation = ((seed * 17) % 13) / 12;
    const falseBeat = seed % 2 ? 12 : 11;
    const flip = 8 + 3 * variation;
    const out = parts.map((part, track) => {
      if (!part) return null;
      const wet = stereo(length, part);
      const rhythm = track === 2 || track === 3;
      for (let c = 0; c < 2; c++) {
        const x = wet.getChannelData(c);
        const dry = part.getChannelData(c);
        for (let i = start; i < length; i++) {
          const s = (i - start) / step;
          let level = 1;
          switch (transition) {
            case "Air":
              level = rhythm ? 1 - s / (2 + 3 * variation) : 1 - (0.72 * s) / 16;
              break;
            case "Echo":
              level = 1 - (s - 5) / 2;
              break;
            case "Roll":
              level = track === 3 ? 1 - s / 5 : 1 - s / 18;
              break;
            case "Fake-out":
              level = Math.max(1 - (s - 7) / 0.4, Math.min((s - falseBeat) / 0.08, 1 - (s - falseBeat - 0.8) / 0.35));
              break;
            case "Swell":
              level = 0.52 + (0.48 * Math.abs(8 - s)) / 8;
              break;
            case "Half-time":
              level = track === 3 ? 1 - s / 0.08 : 1 - (0.19 * s) / 16;
              break;
            case "Rewind":
              if (s >= flip) {
                const pivot = Math.round(flip * step);
                const rewind = dry[Math.max(start, 2 * (start + pivot) - i - 1)];
                const fade = Math.min(1, (s - flip) / 0.12);
                x[i] += fade * (rewind - x[i]);
              }
              break;
          }
          x[i] *= Math.max(0, Math.min(1, level));
        }
      }
      if (transition === "Echo") echo(wet, start, Math.round(step * (seed % 2 ? 3 : 4)), 0.61);
      return wet;
    });
    const drums = out[3];
    if (drums) {
      const hit = player(drums, sample);
      /** @param {number} s */
      const at = (s) => start + s * step;
      if (transition === "Roll") {
        for (let i = 0; i < 8; i++) hit(at(i), "snare", 0.095 + i * 0.013, 0.12);
        for (let i = 0; i < 14; i++) hit(at(8 + i / 2), "snare", 0.14 + i * 0.009, Math.sin(i + seed) * 0.42);
      } else if (transition === "Swell") {
        for (let i = 0; i < 32; i++) hit(at(i / 2), "brush", 0.018 + 0.0038 * i, Math.sin(i * 0.45 + seed) * 0.64);
      } else if (transition === "Half-time") {
        for (const s of [0, seed % 2 ? 5 : 6, 11]) hit(at(s), "kick", s === 0 ? 0.35 : 0.52);
        hit(at(8), "snare", 0.42);
        for (let s = 0; s < 16; s += 2) hit(at(s), "hat", 0.085, -0.21);
      } else if (transition === "Fake-out") {
        hit(at(falseBeat), "kick", 0.5, 0, step);
        hit(at(falseBeat), "rim", 0.19, 0, step);
      }
    }
    for (const part of out)
      if (part)
        for (let c = 0; c < 2; c++) {
          const x = part.getChannelData(c);
          for (let i = 0; i < 480; i++) x[length - i - 1] *= i / 480;
        }
    return out;
  }
  return { songColors, songExit, colorVoices, playVoice: player };
})();
