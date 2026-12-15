// The model chooses the shape. Fit that same phrase to each bar before sampling.
/** @typedef {{style:'close'|'passing',target:string}} SongFit */
const songHarmony = (() => {
  /** @type {Record<string,number[]>} */
  const colors = { minor: [0, 3, 7, 10], major: [0, 4, 7, 11], suspended: [0, 5, 7, 12] };

  /** @param {number} note @param {number} low */
  function octave(note, low) {
    return note + 12 * Math.floor((low + 11 - note) / 12);
  }

  /** @param {ColorShape["chords"][number]} bar @param {string} color */
  function tones({ root, notes }, color) {
    return colors[color]?.map((x) => octave(root, 54) + x) ?? notes;
  }

  // The bass supplies the root even when the written upper voices omit it.
  /** @param {ColorShape["chords"][number]} bar @param {SongFit} fit */
  function anchors(bar, fit) {
    return [...tones(bar, fit.target), bar.root];
  }

  /** @param {number} note @param {number[]} chord */
  function nearest(note, chord) {
    let best = octave(chord[0], note - 6);
    for (const pitch of chord) {
      const candidate = octave(pitch, note - 6);
      const distance = Math.abs(note - candidate) - Math.abs(note - best);
      if (distance < 0 || (distance === 0 && candidate < best)) best = candidate;
    }
    return best;
  }

  // Match distinct notes in pitch order. Independent rounding can collapse a
  // rising pair into a repeated note. A prefix minimum gives the cheapest
  // strictly lower predecessor for each pitch, with lower notes winning ties.
  /** @param {number[]} phrase @param {number[]} chord */
  function close(phrase, chord) {
    const source = [...new Set(phrase)].sort((a, b) => a - b);
    if (source.every((note) => nearest(note, chord) === note)) return phrase.slice();
    const keys = new Set(chord.map((n) => n % 12));
    // The written reply spans MIDI 58–81. Leave a fourth on either side.
    const pitches = [];
    for (let n = 53; n <= 86; n++) if (keys.has(n % 12)) pitches.push(n);
    let cost = pitches.map((pitch) => (source[0] - pitch) ** 2);
    const previous = [];
    for (const note of source.slice(1)) {
      let best = 0;
      /** @type {number[]} */
      const back = [];
      for (let i = 0; i < pitches.length; i++) {
        back.push(best);
        if (cost[i] < cost[best]) best = i;
      }
      cost = pitches.map((pitch, i) => (i ? cost[back[i]] + (note - pitch) ** 2 : Infinity));
      previous.push(back);
    }
    let index = cost.indexOf(Math.min(...cost));
    const fitted = new Map();
    for (let j = source.length - 1; j >= 0; j--) {
      fitted.set(source[j], pitches[index]);
      if (j) index = previous[j - 1][index];
    }
    return phrase.map((note) => /** @type {number} */ (fitted.get(note)));
  }

  /** @param {number[]} phrase @param {number[]} slots @param {number[]} chord @param {SongFit["style"]} style */
  function line(phrase, slots, chord, style) {
    const result = close(phrase, chord);
    if (style === "close") return result;
    // A single weak-grid approach may keep its original color. Require an
    // audible step into a stable note, in the same direction as the proposal.
    for (let i = 1; i + 1 < result.length; i++) {
      const note = phrase[i];
      const step = result[i + 1] - note;
      if (
        slots[i] % 2 === 1 &&
        slots[i + 1] - slots[i] <= 2 &&
        Math.abs(note - nearest(note, chord)) === 1 &&
        Math.abs(step) <= 2 &&
        Math.sign(note - result[i - 1]) === Math.sign(phrase[i] - phrase[i - 1]) &&
        Math.sign(step) === Math.sign(phrase[i + 1] - phrase[i])
      ) {
        result[i] = note;
        break;
      }
    }
    return result;
  }
  return { tones, anchors, nearest, octave, line };
})();
