/** @typedef {Parameters<typeof tapesBank.signals>[0]} PickupBank */
// Four relative notes belong to the model. The audio clock chooses the bar
// and the player fits those notes and the pickup to that take's actual chords.
/** @typedef {Record<"transition"|"lead"|"articulation"|"rhythm"|"accent"|"a"|"b"|"c"|"d",string>} DropPlan */
/** @typedef {Record<keyof DropPlan,string[]>} DropOptions */
const songDrop = (() => {
  // Times in sixteenths. Beat four belongs to the handoff to the next chord.
  /** @type {Record<string,number[]>} */
  const pocket = {
    Syncopated: [1, 3, 6, 9],
    Rush: [2, 6, 8, 9],
    Space: [0, 3, 7, 10],
    Triplet: [0, 4 / 3, 8 / 3, 8],
  };

  /** @param {DropPlan} plan @param {number} seed @param {LoopPart} part @param {LoopPart} next */
  function phrase(plan, seed, part, next) {
    const { transition, rhythm, articulation } = plan;
    const { scale, voicing } = part;
    const chord = [...voicing.notes, voicing.root];
    const target = [...next.voicing.notes, next.voicing.root];
    const degrees = [plan.a, plan.b, plan.c, plan.d].map(Number);
    const proposed = degrees.map((d) => d === 8 ? scale[0] + 12 : scale[d - 1]);
    // Leave the false stop empty. Rewind mirrors the time intervals, while
    // the pitch order stays with the model. Favor space between call attacks.
    let times = pocket[rhythm];
    if (transition === "Rewind") times = times.map(t => 10 - t).reverse();
    const short = transition === "Fake-out";
    const starts = times.map((t, i) => {
      const beat = short ? t * 0.6 : t;
      const occupied = Number.isInteger(beat / 2) && part.stems[3].length && part.call[beat / 2] !== null;
      const late = (seed >> i) & 1;
      return beat + (occupied ? 0.5 : late * 0.25);
    });
    // Only exact weak eighths can keep the passing tone. A shifted hit
    // between eighths is fitted to the chord.
    const notes = songHarmony.line(proposed, starts.map(t => t / 2), chord, "passing");
    const slide = articulation === "Slide";
    const chopped = articulation === "Staccato";
    const rise = transition === "Roll" || transition === "Swell";
    const events = [];
    for (let i = 0; i < notes.length; i++) {
      const at = starts[i];
      const pitch = notes[i];
      const span = (starts[i + 1] ?? (short ? 6.85 : 12)) - at;
      const strength = (rise ? 0.4 + 0.072 * i : 0.55) * (part.answer[Math.floor(at / 2)] === null ? 0.9 : 1);
      const pan = (((seed >> (i * 2)) & 3) - 1.5) * 0.13;
      const from = i ? notes[i - 1] : part.call.find(n => n !== null) ?? pitch;
      const bend = slide ? Math.max(-5, Math.min(5, from - pitch || -2)) : 0;
      const gate = chopped ? 0.52 : slide ? 3.3 : 1.5;
      events.push({ at, pitch, span: Math.min(gate, span * 0.96), gain: strength, pan, bend });
      // Answer a long gap with a broken chord, or a second clipped hit.
      if (span < 1.45 || slide || songHarmony.nearest(pitch, chord) !== pitch) continue;
      const stride = ((seed >> (i + 8)) & 1) ? 1 : -1;
      if (chopped && stride < 0) continue;
      const neighbor = songHarmony.nearest(pitch + stride * 4, chord);
      events.push({ at: at + Math.min(1, span / 2), pitch: chopped ? pitch : neighbor,
        span: chopped ? 0.38 : Math.min(1.3, span / 2), gain: strength * 0.65, pan: -pan, bend: 0 });
    }
    // Resolve on the last eighth, inside this buffer. Leave the following
    // bar untouched, even when the transport changes course during the turn.
    const landing = songHarmony.nearest(notes[3], target);
    events.push({ at: 14, pitch: landing, span: 1.86, gain: 0.46, pan: 0, bend: 0 });
    return events;
  }

  /** @param {PickupBank} pickups @param {ColorSample} sample */
  function instrument(pickups, sample) {
    const signal = tapesBank.signals(pickups);
    /** @param {AudioBuffer} out @param {DropPlan} plan @param {number} seed
     * @param {LoopPart} part @param {LoopPart} next */
    return (out, plan, seed, part, next) => {
      const step = out.length / 16;
      const play = playVoice(out, sample);
      const events = phrase(plan, seed, part, next);
      for (const { at, pitch, span, gain, pan, bend } of events)
        play(step * at, plan.lead + "-" + pitch, gain, pan, step * span, 1, bend);
      if (plan.accent !== "none") {
        const { root, notes } = next.voicing;
        const chord = [...notes, root];
        const beat = step * 4;
        const start = 10 * step;
        const cue = signal(plan.accent, ((root + 6) % 12) - 6, pickups.beat * out.sampleRate / beat,
          (midi) => songHarmony.nearest(midi, chord), out.length - start);
        for (let c = 0; c < 2; c++) {
          const wave = cue.getChannelData(c), mix = out.getChannelData(c);
          for (let i = start; i < out.length; i++)
            mix[i] += wave[i - start] * Math.min(1, (out.length - i - 1) / 900);
        }
      }
      return events;
    };
  }
  return { phrase, instrument };
})();
