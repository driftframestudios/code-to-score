// Use one camera and phrase for both the public card and the live instrument shelf.
/** @type {Record<string,string>} */
const camera = {
  freeplay: "duet",
  glyphs: "glyphs",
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
  if (slug === "glyphs") {
    const hue = ["#57e3c8", "#ffca48", "#b59aff", "#ff714b"];
    const pads = ["🎸", "🥁", "🎷", "🎵"].map((mark, k) => {
      const a = k * Math.PI / 2 - Math.PI / 2;
      return `<g transform="translate(${370 + Math.cos(a) * 114} ${180 + Math.sin(a) * 114})">
        <rect x="-32" y="-32" width="64" height="64" rx="16" fill="${hue[k]}"/>
        <text text-anchor="middle" font-size="38" y="13">${mark}</text></g>`;
    }).join("");
    const bands = notes.map((n, k) => {
      const h = n ? 19 + (n - 64) * 11 : 8;
      return `<rect x="${28 + 19 * k}" y="${180 - h / 2}" width="13" height="${h}" rx="6" fill="${hue[k % 4]}"/>`;
    }).join("");
    return { notes, svg: `<svg viewBox="0 0 640 360" aria-hidden="true">
      <rect width="640" height="360" fill="#412397"/>${bands}
      <g transform="translate(370 180)" stroke="#fff5da" fill="#11182f">
      <circle r="168" stroke-width="4"/><circle r="145"/><circle r="113"/><circle r="80"/>
      <circle r="56" fill="#57e3c8" stroke="none"/><circle r="20" stroke-width="7"/></g>${pads}</svg>` };
  }
  return { notes, svg: pilotArt(camera[slug], notes, notes.findLastIndex(Boolean), true, i) };
}
