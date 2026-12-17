/** @typedef {Parameters<typeof tapesBank.signals>[0]} PickupBank */
/** @typedef {Record<"transition"|"lead"|"articulation"|"rhythm"|"accent"|"a"|"b"|"c"|"d",string>} DropPlan */
/** @typedef {Record<keyof DropPlan,string[]>} DropOptions */
/** @typedef {{style:string,index:number,bars:number,hardStop:boolean}} DropStage */
/** @typedef {Pick<LoopPart,"voicing"|"scale"|"call"> & {stems?:Hit[][],fit?:SongFit["style"]}} DropBar */
const songDrop = (() => {
  // All timing here is in sixteenths. Let a note ring over the next attack
  // without moving either hit off the drummer's grid.
  /** @type {Record<string,number[]>} */
  const pocket = {
    Syncopated: [1, 3, 6, 9],
    Rush: [2, 6, 8, 9],
    Space: [0, 3, 7, 10],
    Triplet: [0, 4 / 3, 8 / 3, 8],
  };
  // Each style pairs its sound with a playable starting phrase. The model
  // can supply another phrase without changing the musician's choice of style.
  /** @typedef {{ring:number,delay:number,echo:number,layer:string,octave:number,
   *   degrees:string,lead:string,articulation:string,rhythm:string,transition:string,accent:string,
   *   profile:number[],tone:string,hint:string}} DropStyle */
  /** @type {Record<string,DropStyle>} */
  const colors = {
    "Velvet trails": {
      ring: 6, delay: 3, echo: 0.29, layer: "", octave: 0,
      degrees: "3568", lead: "Velvet", articulation: "Arpeggio", rhythm: "Space", transition: "Echo", accent: "glass",
      profile: [4, 6, 8, 6, 4, 3, 6, 8, 9, 7, 4, 2], tone: "lilac", hint: "long plucked echoes",
    },
    "Double tide": {
      ring: 6, delay: 3, echo: 0.26, layer: "Halo", octave: -1,
      degrees: "3658", lead: "Velvet", articulation: "Arpeggio", rhythm: "Space", transition: "Half-time", accent: "glass",
      profile: [3, 5, 8, 9, 6, 3, 2, 4, 7, 10, 7, 3], tone: "mint", hint: "two waves of rolling hats",
    },
    Undertow: {
      ring: 7, delay: 4, echo: 0.17, layer: "Hollow", octave: -1,
      degrees: "8653", lead: "Hollow", articulation: "Slide", rhythm: "Syncopated", transition: "Air", accent: "harbor",
      profile: [9, 8, 7, 6, 4, 3, 2, 3, 4, 6, 7, 9], tone: "coral", hint: "sliding low notes",
    },
    "Glass cascade": {
      ring: 4, delay: 2, echo: 0.24, layer: "Glass", octave: 1,
      degrees: "1358", lead: "Glass", articulation: "Arpeggio", rhythm: "Triplet", transition: "Echo", accent: "glass",
      profile: [2, 5, 8, 3, 6, 9, 4, 7, 10, 3, 6, 9], tone: "gold", hint: "cascading triplets",
    },
    "Pressure wave": {
      ring: 4, delay: 3, echo: 0.15, layer: "Ember", octave: -1,
      degrees: "1258", lead: "Ember", articulation: "Staccato", rhythm: "Rush", transition: "Roll", accent: "wood",
      profile: [2, 3, 2, 4, 3, 6, 4, 7, 6, 8, 9, 10], tone: "coral", hint: "rising snare roll",
    },
    Afterimage: {
      ring: 8, delay: 4, echo: 0.32, layer: "Velvet", octave: -1,
      degrees: "5835", lead: "Halo", articulation: "Slide", rhythm: "Space", transition: "Rewind", accent: "glass",
      profile: [10, 9, 6, 4, 2, 8, 6, 4, 2, 5, 3, 2], tone: "lilac", hint: "reverse chord swell",
    },
  };
  const fill = { style: "Velvet trails", index: 0, bars: 1, hardStop: false };
  // State the model's motif, answer backwards, trade the two halves and
  // return to the opening note. Each stage reads the actual chord it lands on.
  const order = [[0, 1, 2, 3], [3, 2, 1, 0], [2, 3, 0, 1], [1, 3, 2, 0]];

  /** @param {DropStage} stage */
  function breakHere(stage) {
    return stage.hardStop && stage.index === stage.bars - 1;
  }

  /** @param {Pick<DropBar,"voicing">} part */
  function chordOf({ voicing }) {
    return [...voicing.notes, voicing.root];
  }

  /** @param {DropPlan} plan @param {number} seed @param {DropBar} part @param {Pick<DropBar,"voicing">} next
   * @param {DropStage} [stage] */
  function phrase(plan, seed, part, next, stage = fill) {
    const { transition, rhythm, articulation } = plan;
    const { index, style } = stage;
    const chord = chordOf(part), target = chordOf(next);
    const degrees = [plan.a, plan.b, plan.c, plan.d].map(Number);
    const proposed = order[index].map(i => degrees[i] === 8 ? part.scale[0] + 12 : part.scale[degrees[i] - 1]);
    const short = breakHere(stage);
    const times = pocket[rhythm];
    const forward = transition === "Rewind" ? times.map(t => 10 - t).reverse() : times;
    // Move a triplet as a group. A deliberate stop leaves beat three empty.
    const starts = forward.map(t => short ? t * 0.6 : t + (index % 2 ? 0.5 : 0));
    const notes = songHarmony.line(proposed, starts.map(t => t / 2), chord, part.fit ?? "passing");
    const slide = articulation === "Slide";
    const chopped = articulation === "Staccato";
    const rise = transition === "Roll" || transition === "Swell" || style === "Pressure wave";
    const { ring } = colors[style];
    const events = [];
    for (const [i, pitch] of notes.entries()) {
      const at = starts[i];
      const gap = (starts[i + 1] ?? (short ? 8 : 14)) - at;
      const passing = songHarmony.nearest(pitch, chord) !== pitch;
      // A quieter attack leaves the call audible without breaking the pulse.
      const occupied = (part.stems?.[3].length ?? true) && part.call[at / 2] != null;
      const gain = (rise ? 0.36 + 0.069 * i : 0.49) * (occupied ? 0.79 : 1);
      const pan = (((seed >> (i * 2)) & 3) - 1.5) * (index % 2 ? -0.13 : 0.13);
      const from = i ? notes[i - 1] : part.call.find(n => n !== null) ?? pitch;
      const bend = slide ? Math.max(-5, Math.min(5, from - pitch || -2)) : 0;
      const gate = chopped ? Math.min(gap * 0.8, 1.17) : ring;
      const until = short ? 8 : songHarmony.nearest(pitch, target) === pitch ? 22 : 16;
      const span = Math.min(gate, passing ? gap : until - at);
      events.push({ at, pitch, span, gain, pan, bend, anchor: true });
      // Only embellish stable notes. A passing tone must reach its resolution directly.
      if (passing || gap < 1.5 || slide) continue;
      const stride = ((seed >> (i + 8)) & 1) ? 1 : -1;
      if (chopped && (stride < 0 || gap < 2)) continue;
      const neighbor = songHarmony.nearest(pitch + stride * 4, chord);
      const hit = at + Math.min(1, gap / 2);
      events.push({ at: hit, pitch: chopped ? pitch : neighbor, span: chopped ? 0.7 : Math.min(ring, (short ? 8 : 16) - hit),
        gain: gain * 0.61, pan: -pan, bend: 0, anchor: false });
    }
    // Anticipate the following chord. The release belongs to the played take.
    const landing = songHarmony.nearest(notes[3], target);
    events.push({ at: 14, pitch: landing, span: ring, gain: 0.43, pan: 0, bend: 0, anchor: true });
    return events;
  }

  /** @typedef {ReturnType<typeof playVoice>} Strike */
  /** @param {Strike|null} low @param {Strike|null} play @param {number} step
   * @param {DropStage} stage @param {number} root @param {number} seed */
  function rhythmSection(low, play, step, stage, root, seed) {
    const { style, index, bars } = stage;
    if (low) {
      if (style === "Undertow") {
        low(0, "bass-" + root, 0.23, 0, 5 * step, 1, -4);
        low(5 * step, "bass-" + root, 0.18, 0, 3 * step, 1, 5);
      } else if (style === "Double tide" && index) low(0, "bass-" + root, 0.16);
    }
    if (!play) return;
    // Rotate the fill through the kit as a longer breakdown develops.
    const ending = index === bars - 1;
    const lift = (index + 1) / bars;
    if (style === "Double tide") {
      const hats = index % 2 ? [2, 3.5, 5.5, 9, 10.5, 11, 11.5, 13, 14] : [5.5, 6, 6.5, 11.5, 12, 13, 14, 14.5, 15, 15.5];
      for (const t of hats) play(t * step, "hat", 0.11, Math.sin(t * 2) * 0.35);
      if (index % 2) {
        for (const t of [6.75, 12, 14]) play(t * step, "rim", 0.11, -0.2);
      } else {
        for (let i = 0; i < 8; i++) play((12 + i / 2) * step, "brush", 0.045 + i * 0.014, Math.sin(i) * 0.53);
      }
    } else if (style === "Pressure wave") {
      for (let t = 4; t < 16; t += t < 8 ? 2 : t < 12 || !ending ? 1 : 0.5) {
        play(t * step, t < 12 ? "brush" : "snare", (0.04 + t * 0.009) * lift, Math.sin(seed + t) * 0.37);
      }
    } else if (style === "Undertow") {
      for (const t of [2, 6, 10, 13, 13.5, 14]) play(t * step, "hat", 0.095, 0.38);
      play(8 * step, "rim", 0.18, -0.16);
    }
  }

  /** @param {string} style */
  function preset(style) {
    const {degrees, lead, articulation, rhythm, transition, accent} = colors[style];
    const [a,b,c,d] = degrees;
    return {a,b,c,d,lead,articulation,rhythm,transition,accent};
  }

  /** @param {ReturnType<typeof tapesBank.signals>} signal @param {PickupBank} pickups
   * @param {AudioBuffer} out @param {DropPlan} plan @param {Pick<DropBar,"voicing">} next */
  function arrival(signal, pickups, out, plan, next) {
    if (plan.accent === "none") return;
    const bar = out.length / 2;
    const { root } = next.voicing;
    const { start, length } = tapesBank.arrivalWindow(bar, bar / 4, bar);
    const cue = signal(plan.accent, ((root + 6) % 12) - 6, pickups.beat * out.sampleRate / (bar / 4),
      midi => songHarmony.nearest(midi, chordOf(next)), length);
    for (let c = 0; c < 2; c++) {
      const wave = cue.getChannelData(c), mix = out.getChannelData(c);
      for (let i = 0; i < wave.length; i++) mix[start + i] += wave[i];
    }
  }

  /** @param {PickupBank} pickups @param {ColorSample} sample */
  function instrument(pickups, sample) {
    const signal = tapesBank.signals(pickups);
    // One sounding bar and one release bar, retained together until the
    // transport commits this performance or replaces it with another take.
    /** @param {AudioBuffer} out @param {DropPlan} plan @param {number} seed
     * @param {DropBar} part @param {Pick<DropBar,"voicing">} next @param {DropStage} stage */
    return (out, plan, seed, part, next, stage) => {
      const bar = out.length / 2;
      const step = bar / 16;
      const play = playVoice(out, sample);
      const events = phrase(plan, seed, part, next, stage);
      const { style, index, bars } = stage;
      const { echo, delay, layer, octave } = colors[style];
      const chord = chordOf(part), target = chordOf(next);
      const release = step * 2;
      for (const { at, pitch, span, gain, pan, bend, anchor } of events) {
        const key = plan.lead + "-" + pitch;
        play(step * at, key, gain, pan, step * span, 1, bend, release);
        if (!anchor || (at < 14 && songHarmony.nearest(pitch, chord) !== pitch)) continue;
        if (layer) {
          const voice = style === "Double tide" && index % 2 ? "Silk" : layer;
          const octavePitch = songHarmony.octave(pitch, Math.min(76, pitch + 12 * octave));
          play(step * at, voice + "-" + octavePitch, 0.33 * gain, -pan, step * span, 1, bend, release);
          if (style === "Glass cascade" && at < 12) {
            const high = songHarmony.octave(songHarmony.nearest(pitch + 7, chord), Math.min(pitch, 76));
            play(step * (at + 1), "Glass-" + high, 0.27 * gain, 0.45, step * 3, 1, 0, release);
          }
        }
        // Throw two progressively quieter echoes across the stereo field.
        // Keep a note across the downbeat only if it fits the incoming chord.
        const cutoff = songHarmony.nearest(pitch, target) === pitch ? 32 : 16;
        for (let tap = 1; tap <= 2; tap++) {
          const when = at + tap * delay;
          if (when >= cutoff) break;
          const level = gain * echo * (tap === 1 ? 1 : 0.4);
          play(step * when, key, level, tap === 1 ? -0.56 : 0.48, step * Math.min(5 - tap, cutoff - when), 1, 0, release);
        }
      }
      if (style === "Afterimage") {
        // Reverse a chord swell into the last beat. Work on copies of the
        // samples so other instruments keep their original attacks.
        const reverse = playVoice(out, name => {
          const wave = sample(name).slice(0, step * 6).reverse();
          const fade = Math.min(step, wave.length);
          for (let i = 0; i < fade; i++) wave[i] *= i / fade;
          return wave;
        });
        for (const pitch of part.voicing.notes.slice(0, 3))
          reverse(step * 6, "Velvet-" + pitch, 0.13, -0.21, step * 6, 1, 0, 1000);
      }
      if (part.stems) rhythmSection(part.stems[1].length ? play : null, part.stems[2].length ? play : null,
        step, stage, part.voicing.root, seed);
      if (index === bars - 1) arrival(signal, pickups, out, plan, next);
      return events;
    };
  }
  /** @param {string} style @param {string} lead @param {number} bars */
  function voices(style, lead, bars) {
    const selection = [lead, colors[style].layer].filter(Boolean);
    if (style === "Double tide" && bars > 1) selection.push("Silk");
    return selection;
  }
  return { styles: Object.keys(colors), colors, phrase, instrument, arrival, preset, rhythmSection, voices };
})();
