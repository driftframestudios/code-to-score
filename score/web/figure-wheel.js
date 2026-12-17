// Shared drawing primitives for the second half of the tour and the players.
const figureArt = (() => {
  const ink = "#10162c",
    paper = "#fff6db",
    gold = "#ffc743",
    mint = "#4fe5cc",
    coral = "#ff7649",
    pink = "#ff92ba",
    violet = "#ba9efc";
  /** @param {number} n @param {(i:number)=>string} draw */
  const many = (n, draw) => Array.from({ length: n }, (_, i) => draw(i)).join("");
  /** @param {number} x @param {number} y @param {string|number} text @param {string} color */
  const type = (x, y, text, color = ink, size = 24) =>
    `<text text-anchor="middle" x="${x}" y="${y}" fill="${color}" font-size="${size}" font-weight="800">${text}</text>`;
  /** @param {number} x @param {number} y @param {number} w @param {number} h @param {string} fill */
  const rect = (x, y, w, h, fill, r = 10) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
  /** @param {number} x @param {number} y @param {number} r @param {string} fill */
  const dot = (x, y, r, fill) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  /** @param {number} x @param {number} y @param {number} r @param {number} i @param {number} total */
  const polar = (x, y, r, i, total) => [
    x + r * Math.sin((i * 2 * Math.PI) / total),
    y - r * Math.cos((i * 2 * Math.PI) / total),
  ];
  return { ink, paper, gold, mint, coral, pink, violet, many, type, rect, dot, polar };
})();

/** SVG children for the tour's 640 × 480 wheel. One spoke per step, clockwise from noon.
 * @param {readonly string[]} pitches Four chord tones, optionally across two octaves.
 * @param {readonly (number|null)[]} figure Chord indices. A null marks a rest.
 * @param {number} index Current step or -1 before playback.
 * @param {number} steps Use one step for a chord played all at once.
 * @param {string} [landing] A pickup can anticipate the incoming harmony.
 */
function figureWheel(pitches, figure, index, steps = 16, landing = "") {
  const { ink, paper, gold, mint, pink, violet, many, type, rect, dot, polar } = figureArt;
  const color = [mint, gold, pink, violet];
  const label = (/** @type {string} */ p) => p.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
  const pitch = pitches.map(label);
  const together = steps === 1;
  const spokes = together ? 4 : steps;
  const x = 320, y = 223;
  /** @param {number} step */
  const degreeAt = (step) => {
    const degree = figure[step % figure.length];
    return degree !== null && Number.isInteger(degree) && pitch[degree] !== undefined ? degree : null;
  };
  const tone = degreeAt(Math.max(0, index));
  const gems = many(spokes, (i) => {
    const degree = degreeAt(i);
    const active = index === i || together;
    const r = 116 + (degree ?? 0) * (pitch.length > 4 ? 9 : 21);
    const [a, b] = polar(x, y, r, i, spokes),
      [m, n] = polar(x, y, 192, i, spokes);
    if (degree === null) return type(a, b + 8, "–", active ? paper : violet, active ? 42 : 27);
    const paint = color[degree % 4];
    return (
      `<path d="M ${x} ${y} L ${a} ${b}" stroke="${paint}" stroke-width="${active ? 8 : 3}"/>` +
      dot(a, b, active ? 24 : 14, active ? paper : paint) +
      dot(a, b, 6, ink) +
      (i % 8 === 3 ? dot(m, n, 6, paper) : "")
    );
  });
  // The key follows the current half of a sixteenth-note bar.
  const count = Math.min(8, spokes);
  const start = Math.floor(Math.max(0, index) / count) * count;
  return (
    many(72, (i) => {
      const [a, b] = polar(x, y, 201, i, 72);
      return dot(a, b, i % 3 ? 2 : 4, i % 3 ? violet : paper);
    }) +
    gems +
    dot(x, y, 90, ink) +
    `<g data-turn="320 223">` +
    many(12, (i) => {
      const [a, b] = polar(x, y, 65, i, 12);
      return dot(a, b, 16, color[i % 4]);
    }) +
    "</g>" +
    dot(x, y, 53, paper) +
    type(x, y + 12, together ? "All" : tone === null ? "–" : label(landing) || pitch[tone], ink, pitch.length > 4 ? 35 : 43) +
    many(pitch.length, (i) => {
      const left = i % 4 < 2 ? 16 : 536;
      const top = 146 + ((i + 1) % 2) * 79 + (pitch.length > 4 ? (i < 4 ? 79 : -79) : 0);
      return (
        rect(left, top, 88, 60, color[i % 4]) +
        type(left + 44, top + 39, i + " " + pitch[i], ink, pitch.length > 4 ? 21 : 24)
      );
    }) +
    many(count, (i) => {
      const degree = degreeAt(start + i);
      const left = 72 + 63 * (i + (8 - count) / 2);
      const active = together || start + i === index;
      const paint = degree === null ? ink : color[degree % 4];
      return (
        rect(left, 435, 55, 36, active ? paper : paint, 7) +
        type(left + 27, 461, degree ?? "–", degree === null && !active ? paper : ink)
      );
    })
  );
}

const figureMotion = matchMedia("(prefers-reduced-motion:reduce)");
/** Rotate only the inner plate. The caller supplies the audio clock's position.
 * @param {Element} svg @param {number} fraction */
function turnFigure(svg, fraction) {
  const angle = figureMotion.matches ? 0 : fraction * 360;
  for (const group of svg.querySelectorAll("[data-turn]"))
    group.setAttribute("transform", `rotate(${angle} ${group.getAttribute("data-turn")})`);
}
