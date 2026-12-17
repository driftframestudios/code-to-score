// The player and the model supply the same relative motif. Resolve pitches only
// when the transport knows which two chords straddle this downbeat.
/** @typedef {{direction:string, crunch:number, voice:string, finish?:string}} TurnChoice */
const turnScore = (() => {
  /** @type {Record<string,string[]>} */
  const voices = {
    "Low tide": ["Silk", "Hollow"],
    "Trading places": [],
    "Split time": ["Glass", "Silk", "Afterglow"],
    "Reverse bloom": ["Halo", "Velvet", "Glass"],
  };
  const names = Object.keys(voices);
  /** @param {string} camera */
  function suggestion(camera) {
    if (["duet", "pairing", "answers", "beat", "takes", "revisions"].includes(camera)) return "Trading places";
    if (["arpeggio", "chords", "curve", "hits", "breakbeat", "order", "ties"].includes(camera))
      return "Split time";
    if (["harmony", "echo", "ending", "delays", "chorus", "loops"].includes(camera)) return "Reverse bloom";
    return "Low tide";
  }

  // Hold a few samples, quantize the high frequencies, then smooth the sharp
  // edges. Keep the low end and the stereo dry signal on their own paths.
  /** @param {AudioBuffer} buffer @param {number} amount */
  function crush(buffer, amount) {
    if (!amount) return;
    const block = 3 + Math.round(amount * 8),
      steps = 2 ** (10 - 5 * amount);
    for (let c = 0; c < 2; c++) {
      const x = buffer.getChannelData(c);
      let low = 0,
        held = 0,
        wet = 0;
      for (let i = 0; i < x.length; i++) {
        low += 0.025 * (x[i] - low);
        if (!(i % block)) held = Math.round((x[i] - low) * steps) / steps;
        wet += 0.54 * (held - wet);
        x[i] += amount * 0.68 * (wet - (x[i] - low));
      }
    }
  }

  /** @param {TurnChoice} choice @param {DropPlan} plan @param {number} bars */
  function banks(choice, plan, bars, hardStop = false) {
    if (choice.direction === "Low tide" && hardStop && bars === 4) return ["Silk"];
    if (choice.direction === "Trading places") return [choice.voice || plan.lead];
    if (bars === 2) return choice.direction === "Split time" ? ["Glass"] : [];
    return voices[choice.direction] ?? [];
  }

  // Measure collisions against actual attacks, including play-style repeats.
  // Off-grid attacks fall between array indexes in the eight-step call.
  /** @param {LoopPart} part @param {number} step @param {number} start */
  function gap(part, step, start) {
    const candidates = [start, start + 1, start - 1, start + 2, start - 2];
    const attacks = part.stems[3];
    return (
      candidates.find(
        (t) =>
          t >= 1 && t <= 12 && attacks.every(([frame]) => Math.abs(frame - Math.round(t * step)) >= step * 0.6),
      ) ?? start
    );
  }

  /** @param {AudioBuffer} out @param {ColorSample} sample @param {DropPlan} plan
   * @param {number} seed @param {LoopPart} part @param {LoopPart} next
   * @param {DropStage} stage @param {TurnChoice} choice */
  function develop(out, sample, plan, seed, part, next, stage, choice) {
    const step = out.length / 32,
      play = playVoice(out, sample);
    const { direction } = choice,
      { path } = part,
      { index, bars, style } = stage;
    const last = index === bars - 1,
      stop = last && stage.hardStop;
    const finish = last && choice.finish;
    const chord = [...part.voicing.notes, part.voicing.root];
    const target = [...next.voicing.notes, next.voicing.root];
    const degrees = [plan.a, plan.b, plan.c, plan.d].map(Number);
    const pitches = songHarmony.line(
      degrees.map((d) => (d === 8 ? part.scale[0] + 12 : part.scale[d - 1])),
      [0, 2, 4, 6],
      chord,
      "close",
    );
    const contour = path === "bounce" ? [0, 2, 3, 1] : path === "up" ? [0, 1, 2, 3] : [3, 2, 1, 0];
    const notes = contour.map((k) => pitches[k]);
    const drums = !!part.stems[2].length,
      bass = !!part.stems[1].length;
    const color = songDrop.colors[style],
      lead = plan.lead;
    const slide = plan.articulation === "Slide" || style === "Undertow";
    const variant = (seed >>> 4) % 3;
    /** @type {ReturnType<typeof songDrop.phrase>} */
    const events = [];
    /** @param {number} at @param {number} pitch @param {number} gain */
    function note(at, pitch, gain, voice = lead, pan = 0.22, span = 5, bend = 0, pickup = false) {
      if (finish && !pickup) {
        if (at >= 12) return;
        span = Math.min(span, 12 - at);
      }
      if (stop && at >= 8 && at < 12) return;
      const end = stop && at < 8 ? 8 : songHarmony.nearest(pitch, target) === pitch ? 21 : 16;
      span = Math.min(span, end - at);
      play(at * step, voice + "-" + pitch, gain, pan, span * step, 1, bend, step * 1.5, true);
      events.push({ at, pitch, span, gain, pan, bend, anchor: true });
    }
    /** @param {number} at @param {number} pitch @param {number} gain */
    function ring(at, pitch, gain, voice = lead) {
      note(at, pitch, gain, voice, 0.23, plan.articulation === "Staccato" ? 2 : color.ring);
      if (at + color.delay < 14) note(at + color.delay, pitch, gain * color.echo, voice, -0.43, 3);
    }
    /** @param {number[]} slots @param {string} key @param {number} level */
    function kit(slots, key, level) {
      if (drums)
        slots.forEach((t, i) =>
          play(t * step, key, level * (i % 2 ? 0.78 : 1), key === "hat" ? 0.29 * Math.sin(t) : 0),
        );
    }
    /** @param {number} at @param {number} level @param {number} span */
    function sub(at, level, span, bend = 0) {
      if (bass) play(at * step, "bass-" + part.voicing.root, level, 0, span * step, 1, bend, step, true);
    }
    // The mix owns the last beat on bars four and eight. When we
    // replace the kit, move its written fill once to the new drum part.
    const hasFill = part.fill.length > 0;
    // Gain envelopes follow the call, pad, bass and kit, in player order.
    let gains = [1, 1.08, 0.92, 0.81];
    if (index === 1) {
      const duet = direction === "Trading places",
        low = direction === "Low tide";
      const split = direction === "Split time";
      const first = gap(part, step, (duet ? 3 : low ? 2 : split ? 5 : 4) + variant - 1);
      const second = Math.max(first + 3, gap(part, step, (duet ? 9 : 10) + (seed % 2)));
      const reply = choice.voice || lead;
      note(
        first,
        notes[0],
        0.46,
        duet ? reply : split ? "Glass" : lead,
        -0.18,
        Math.min(second - first - 0.6, duet ? 3.5 : 7),
        slide || low ? 3 : 0,
      );
      note(
        second,
        notes[2],
        0.43,
        lead,
        0.31,
        Math.min(last ? 13.8 - second : 6, plan.articulation === "Staccato" ? 2 : 5),
        slide || direction === "Reverse bloom" ? -4 : 0,
      );
      // Give the two main attacks room. Tuck the signature of the style
      // into a release or a pickup rather than adding another melody.
      if (style === "Velvet trails") note(first + 3, notes[0], 0.125, lead, 0.48, 4);
      if (style === "Double tide") kit(hasFill ? [5, 5.5] : [5, 5.5, 12, 13, 13.5], "hat", 0.12);
      if (!hasFill && style === "Glass cascade") kit([12, 40 / 3, 44 / 3], "brush", 0.16);
      if (!hasFill && style === "Pressure wave") kit([12, 13, 13.5, 14, 14.5, 15], "snare", 0.14);
      if (style === "Undertow") {
        gains[2] = 0.54;
        sub(0, 0.42, 5, -4);
      }
      if (style === "Afterimage") note(first + 0.1, notes[0] - 12, 0.16, "Velvet", 0.4, 7, -5);
      if (direction === "Reverse bloom") gains = [0.78, 1.24, 0.48, 0.34];
      if (low) gains = [0.98, 1.1, style === "Undertow" ? 0.52 : 1, 0.75];
      // A breakdown pulls out the low end before the exposed third bar.
      // A two-bar drop keeps the pocket and announces the next chord.
      if (!last) {
        gains[2] *= 0.58;
        gains[3] *= 0.52;
      }
    } else if (direction === "Trading places") {
      gains = index === 2 ? [1, 1.1, 0.15, 0.18] : [1, 1, 0.73, 0.72];
      const reply = choice.voice || lead;
      // The latter pair borrows the placement of a bossa guitar. Answer
      // from the other side of the stereo field, leaving an eighth clear.
      const bossa = part.groove === "Two-step" || style === "Velvet trails";
      const slots = index === 2 ? [3, 9, 14] : bossa ? [2, 6, 10] : [3, 8, 11];
      let previous = -4;
      for (const [k, pos] of slots.entries()) {
        const t = pos === 14 ? pos : gap(part, step, pos);
        if (t - previous < 2) continue;
        const pitch = notes[(k + variant) % 4];
        const octave = k === 1 && index === 3 && pitch >= 65;
        note(
          t,
          octave ? pitch - 12 : pitch,
          0.43,
          k % 2 ? lead : reply,
          k % 2 ? -0.25 : 0.38,
          bossa ? 1.85 : 3,
          slide ? -2 : 0,
        );
        previous = t;
      }
      if (index === 2) kit([8], "rim", 0.22);
    } else if (direction === "Low tide") {
      gains = index === 2 ? [0.85, 1.28, 0, 0] : [0.87, 1, 0, 0];
      if (index === 2) {
        ring(3, notes[0], 0.42);
        note(10, notes[2], 0.38, "Silk", -0.29, 6, -3);
        kit([8], "rim", 0.22);
        kit(hasFill ? [2, 6] : [2, 6, 12, 13, 13.5], "hat", 0.12);
      } else {
        sub(0, 0.54, 7, -4);
        kit([0, 7], "kick", 0.59);
        if (!hasFill) kit([11, 12.5, 13, 13.5], "hat", 0.12);
        kit([8], "snare", 0.32);
        ring(3, notes[1], 0.42);
        note(10, notes[3], 0.28, "Hollow", 0.1, 4, -3);
      }
    } else if (direction === "Split time") {
      // Split time, bars 9 and 10. Revoice the syncopated figure over this
      // chord, keeping the high melody and contrary pluck on separate clocks.
      const sparse = index === 2 && (style === "Afterimage" || style === "Velvet trails");
      const broken = style === "Pressure wave" || part.groove === "Two-step";
      gains = [0.22, 0.88, 0, 0];
      [0, 5, 8, 14].forEach((t, k) => {
        if (last && t === 14) return; // Reserve the final pickup for the next chord.
        const pitch = notes[(k + (index === 3 ? 1 : 0)) % 4];
        note(t, pitch, 0.35, k % 2 ? lead : "Glass", k % 2 ? 0.17 : -0.17, 3.6);
        if (!sparse && k % 2 === 0) note(t + 0.072, pitch - 12, 0.16, "Silk", -0.23, 2.9);
      });
      (sparse ? [2, 7, 12] : [2, 4, 7, 10, 12]).forEach((t, k) =>
        note(t, part.voicing.notes[[2, 1, 0, 3, 2][k]], 0.28, "Afterglow", k % 2 ? 0.42 : -0.42, 2.4),
      );
      if (sparse) {
        kit([3, 6, 10], "rim", 0.15);
      } else {
        sub(0, 0.57, 5.8);
        sub(6, 0.38, 2.7);
        sub(11, 0.56, 4.7, index === 3 ? 4 : 0);
        kit(broken ? [0, 5.5, 11] : [0, 6, 11, 14], "kick", 0.61);
        kit(hasFill ? [4] : [4, 12], "snare", 0.36);
        kit(broken ? [0, 3, 7.5, 10] : [0, 2, 4, 6, 8, 10], "hat", 0.12);
        if (broken && !hasFill && last) kit([12.75, 13, 13.5, 13.75], "brush", 0.14);
      }
    } else {
      gains = index === 2 ? [0.22, 1.18, 0, 0] : [0.4, 1.04, 0, 0];
      const reverse = playVoice(out, (key) => {
        const wave = sample(key)
          .slice(0, 8 * step)
          .reverse();
        for (let j = 0; j < step && j < wave.length; j++) wave[j] *= j / step;
        return wave;
      });
      part.voicing.notes.forEach((p, k) => {
        note(0.12 * k, p, 0.15, "Halo", k % 2 ? 0.44 : -0.44, 9);
        reverse(7 * step, "Velvet-" + p, 0.15, k % 2 ? 0.46 : -0.46, (finish ? 5 : 8) * step, 1, 0, 1600);
      });
      ring(5, notes[0], 0.34, "Glass");
      if (index === 3) {
        sub(8, 0.53, 7, -5);
        kit([8, 11], "kick", 0.56);
        kit(hasFill ? [10, 11] : [10, 11, 12, 13], "brush", 0.15);
      }
    }
    if (finish) {
      const run = loopFigure.notes(finish, part.voicing.notes, target);
      run.forEach(({at,pitch}, i) => {
        const land = i === run.length - 1;
        note(at, pitch, land ? 0.49 : 0.39, "Afterglow", land ? 0 : i % 2 ? 0.23 : -0.23,
          land ? 4 : Math.min(1.7, run[i+1].at - at), 0, true);
      });
    } else if (last) {
      const arrival = songHarmony.nearest(notes[3], target);
      note(14, arrival, 0.4, lead, 0, 5, slide ? -2 : 0);
    }
    if (
      !gains[3] &&
      drums &&
      (last || (direction === "Split time" && style !== "Afterimage" && style !== "Velvet trails"))
    ) {
      for (const [at, key, l, r] of part.fill) play(at, key, (l + r) / 2, (r - l) / (l + r));
    }
    return { events: events.sort((a, b) => a.at - b.at), gains };
  }
  return { names, suggestion, banks, develop, crush };
})();
