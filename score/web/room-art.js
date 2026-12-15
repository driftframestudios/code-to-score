// Use one camera and phrase for both the public card and the live instrument shelf.
/** @type {Record<string,string>} */
const camera = {
  freeplay: "duet",
  listening: "takes",
  phase: "drift",
  voicing: "chords",
  interlock: "ties",
  stream: "verses",
  arpeggio: "arpeggio",
  modulation: "chorus",
  relay: "beat",
  atlas: "circles",
  windows: "ending",
  tapes: "revisions",
  families: "harmony",
  routing: "hits",
  patchbay: "order",
  afterglow: "breakbeat",
  duet: "pairing",
  decisions: "answers",
  patterns: "loops",
  soundscapes: "changes",
  sketch: "lesson",
  "window-seat": "echo",
  selector: "beat",
  rack: "delays",
  seven: "arpeggio",
  "one-space-left": "space",
  "one-note-early": "lesson",
  tour: "drift",
};

/** @param {string} slug @param {number} i */
function roomArt(slug, i) {
  const scale = [66, 70, 73, 77, 75, 68, 70, 73];
  const phrase = slug === "seven" ? [0, 3, 5] : ["window-seat", "freeplay"].includes(slug) ? [0, 3, 6] : null;
  const notes = scale.map((_, k) => {
    const play = phrase ? phrase.includes(k) : (k + i) % 3 !== 1;
    return play ? scale[(k + i) % 8] : null;
  });
  return { notes, svg: pilotArt(camera[slug], notes, notes.findLastIndex(Boolean), true, i) };
}
