/** @param {string} scene @param {boolean} changed @param {number} index */
function secondAct(scene, changed, index) {
  const ink = "#10162c",
    paper = "#fff6db",
    gold = "#ffc743",
    mint = "#4fe5cc",
    coral = "#ff7649",
    pink = "#ff92ba",
    violet = "#ba9efc",
    blue = "#233aca";
  const swatches = [mint, gold, pink, violet, coral];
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
  /** @param {number} x @param {number} y @param {string} color */
  function spool(x, y, color) {
    return (
      dot(x, y, 91, ink) +
      dot(x, y, 83, color) +
      dot(x, y, 79, ink) +
      `<g data-turn="${x} ${y}">` +
      many(10, (i) => {
        const [px, py] = polar(x, y, 59, i, 10);
        return dot(px, py, 15, i % 2 ? paper : color);
      }) +
      "</g>" +
      dot(x, y, 32, color) +
      dot(x, y, 14, ink)
    );
  }
  if (scene === "pairing") {
    const levels = [2, 1, 1, 2, changed ? 1 : 0];
    const rail = many(5, (i) => {
      const x = 154 + 91 * i,
        n = "FACED"[i],
        fill = swatches[i];
      return (
        (index === i ? rect(x - 43, 27, 86, 192, paper) : "") +
        rect(x - 37, 34, 74, 53, fill) +
        type(x, 71, n, ink, 34) +
        rect(x - 37, 97, 74, 45, levels[i] ? paper : ink) +
        type(x, 129, levels[i] || "–", levels[i] ? ink : pink, 30) +
        rect(x - 37, 152, 74, 59, levels[i] ? fill : "#553048") +
        type(x, 192, levels[i] ? n + "·" + levels[i] : "×", levels[i] ? ink : paper, 29)
      );
    });
    return (
      rect(18, 14, 604, 217, ink, 19) +
      type(69, 69, "Note", paper) +
      type(69, 128, "Accent", paper, 21) +
      type(69, 190, "Play", mint) +
      rail +
      spool(148, 345, mint) +
      spool(492, 345, gold) +
      rect(243, 295, 154, 98, ink) +
      type(320, 336, changed ? "Default" : "Strict", paper) +
      type(320, 373, changed ? "D · 1" : "Error", changed ? mint : pink, 31) +
      type(320, 463, changed ? "Five pairs" : "Four pairs, then ValueError", paper, 26)
    );
  }
  if (scene === "stream") {
    const pitch = ["F♯", "A♯", "C♯", "E♯"];
    const slots = [1, 2, 3, 7];
    return (
      rect(18, 18, 604, 267, ink, 24) +
      type(133, 69, "Last message", paper, 28) +
      type(480, 69, changed ? "3,401 ms" : "3,400 ms", changed ? pink : gold, 34) +
      many(4, (i) => {
        const x = 104 + 144 * i,
          late = changed && i === 3;
        return (
          (index === i ? rect(x - 64, 103, 128, 148, paper, 18) : "") +
          rect(x - 58, 109, 116, 136, late ? "#583758" : swatches[i], 14) +
          type(x, 174, pitch[i], late ? paper : ink, 44) +
          type(x, 218, late ? "Late" : "Ready", late ? pink : ink, 24)
        );
      }) +
      type(320, 331, "One slot every 500 ms", ink, 26) +
      many(8, (i) => {
        const j = slots.indexOf(i),
          x = 68 + i * 72,
          lit = j >= 0 && !(changed && i === 7);
        return (
          rect(x - 31, 357, 62, 68, ink) +
          (lit ? rect(x - 27, 361, 54, 60, j === index ? paper : swatches[j], 7) : "") +
          type(x, 401, lit ? pitch[j] : "·", lit ? ink : paper, 27) +
          type(x, 459, i === 0 ? "0 s" : i === 7 ? "3.5 s" : "", ink, 23)
        );
      })
    );
  }
  // Each spoke represents one scheduled pluck. Radius follows the chord index.
  const figure = [0, 1, 2, changed ? 3 : 1, 3, 2, 1, 2];
  const color = [mint, gold, pink, violet];
  const pitch = ["F♯", "A♯", "C♯", "E♯"];
  const x = 320,
    y = 223,
    tone = figure[Math.max(0, index) % 8];
  const gems = many(16, (i) => {
    const degree = figure[i % 8],
      active = index === i,
      r = 116 + degree * 21;
    const [a, b] = polar(x, y, r, i, 16),
      [m, n] = polar(x, y, 192, i, 16);
    return (
      `<path d="M ${x} ${y} L ${a} ${b}" stroke="${color[degree]}" stroke-width="${active ? 8 : 3}"/>` +
      dot(a, b, active ? 24 : 14, active ? paper : color[degree]) +
      dot(a, b, 6, ink) +
      (i % 8 === 3 ? dot(m, n, 6, paper) : "")
    );
  });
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
    type(x, y + 12, pitch[tone], ink, 43) +
    many(
      4,
      (i) =>
        rect(i < 2 ? 16 : 536, 146 + ((i + 1) % 2) * 79, 88, 60, color[i]) +
        type(i < 2 ? 60 : 580, 185 + ((i + 1) % 2) * 79, i + " " + pitch[i], ink, 24),
    ) +
    many(
      8,
      (i) =>
        rect(72 + 63 * i, 435, 55, 36, index >= 0 && i === index % 8 ? paper : color[figure[i]], 7) +
        type(99 + 63 * i, 461, figure[i]),
    )
  );
}
