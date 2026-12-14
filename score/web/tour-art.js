// Adapted from Driftframe Studios’ Audible Patterns cameras (Apache-2.0).
// The transport rotates the moving plates. Keep the numbers and signal paths fixed.
/** @param {string} id @param {boolean} changed @param {number} active */
function filmArt(id, changed, active) {
  const ink = "#10162c",
    paper = "#fff6db",
    blue = "#233aca",
    slate = "#293356";
  const mint = "#4fe5cc",
    gold = "#ffc743",
    red = "#ff633a",
    pink = "#ff9fc3";

  /** @param {number} n @param {(i:number)=>string} paint */
  const repeat = (n, paint) => Array.from({ length: n }, (_, i) => paint(i)).join("");
  /** @param {number} x @param {number} y @param {string} content */
  const at = (x, y, content) => `<g transform="translate(${x} ${y})">${content}</g>`;
  /** @param {number} angle @param {string} content */
  const rotate = (angle, content) => `<g transform="rotate(${angle})">${content}</g>`;
  /** @param {string} content */
  const turn = (content) => `<g data-turn="0 0">${content}</g>`;
  /** @param {number} r @param {string} fill */
  const disc = (r, fill) => `<circle r="${r}" fill="${fill}"/>`;
  /** @param {number} x @param {number} y @param {number} w @param {number} h @param {string} fill @param {number} [r] */
  const box = (x, y, w, h, fill, r = 10) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
  /** @param {string|number} value @param {number} x @param {number} y @param {number} size @param {string} fill */
  const label = (value, x, y, size, fill, mono = false) =>
    `<text x="${x}" y="${y}" text-anchor="middle" font-family="${mono ? "Menlo, monospace" : "Avenir Next, system-ui, sans-serif"}" font-weight="800" font-size="${size}" fill="${fill}">${value}</text>`;
  /** @param {number} n @param {number} r @param {string} color */
  function burst(n, r, color) {
    const points = repeat(2 * n, (i) => {
      const radius = i % 2 ? r * 0.58 : r;
      return `${Math.round(Math.sin((i * Math.PI) / n) * radius)},${Math.round(Math.cos((i * Math.PI) / n) * radius)} `;
    });
    return `<polygon points="${points}" fill="${color}"/>`;
  }

  function duet() {
    const guitar = [0, 3, 6],
      original = [1, 4, 7];
    const plucks = changed ? original.map((slot) => slot - 1) : original;
    const petal = guitar.includes(active) ? 33 : 28;
    const flower =
      repeat(6, (i) => rotate(60 * i, `<ellipse cy="-34" rx="19" ry="${petal}" fill="${red}"/>`)) +
      burst(8, plucks.includes(active) ? 58 : 44, mint) +
      disc(18, ink) +
      disc(10, paper) +
      disc(4, ink);
    const grooves =
      repeat(6, (i) => disc(223 - 3 * i, i % 2 ? blue : paper)) +
      disc(204, paper) +
      disc(200, ink) +
      turn(`<circle fill="none" stroke="${paper}" stroke-width="5" r="195" stroke-dasharray="2 7.572"/>`) +
      repeat(4, (i) => `<circle r="${[77, 116, 120, 155][i]}" stroke="#626988" fill="none"/>`);
    /** @param {boolean} diamond @param {number} radius @param {string} fill */
    const mark = (diamond, radius, fill) =>
      diamond ? rotate(45, box(-radius, -radius, 2 * radius, 2 * radius, fill, 2)) : disc(radius, fill);
    const slots = repeat(8, (i) => {
      const live = active === i,
        angle = i * 45;
      const number = at(
        0,
        -174,
        (live ? disc(17, paper) : "") + rotate(-angle, label(i, 0, 9, 26, live ? ink : paper, true)),
      );
      const lanes = [guitar, plucks]
        .map((line, j) => {
          const shape = line.includes(i)
            ? (live ? disc(20, paper) + disc(18, ink) : "") +
              rotate(-angle, mark(j === 1, j ? 11 : 14, j ? mint : red)) +
              (live ? disc(6, ink) : "")
            : disc(4, "#72799e");
          return at(0, j ? -97 : -137, shape);
        })
        .join("");
      const trail =
        changed && original.includes(i)
          ? `<path d="M0 -108L11 -97L0 -86L-11 -97Z M-12 -96 A97 97 0 0 0 -46 -85" stroke="${mint}" stroke-width="2.4" fill="none"/><path d="M-55 -80L-45 -92L-39 -81Z" fill="${mint}"/>`
          : "";
      const pointer = live
        ? `<path fill="${gold}" d="M-10 -207H10L0 -190Z"/><path stroke="${paper}" stroke-width="2" d="M0 -155V-77"/>`
        : "";
      return rotate(angle, number + pointer + lanes + trail);
    });
    const legend = [guitar, plucks]
      .map((line, i) => {
        const hue = i ? mint : red;
        return at(
          538,
          147 + i * 186,
          box(-83, -81, 166, 162, ink, 19) +
            at(0, -44, mark(i === 1, 16, hue) + (line.includes(active) ? disc(7, ink) : "")) +
            label(i ? "Plucks" : "Guitar", 0, 8, 31, paper) +
            label(line.join(" "), 0, 45, 31, hue, true) +
            repeat(8, (j) =>
              box(-67 + j * 17, 58, 14, 8, j === active ? paper : line.includes(j) ? hue : slate, 2),
            ),
        );
      })
      .join("");
    return box(0, 0, 640, 480, blue, 0) + at(226, 240, grooves + slots + turn(flower)) + legend;
  }

  function ending() {
    const tape = "GBEDBAGBDEGA",
      target = "GBDE",
      start = changed ? 6 : 0,
      clip = tape.slice(start, start + 4);
    /** @type {Record<string,string>} */
    const colors = { G: mint, B: gold, D: "#ff92ba", E: "#d8f379", A: "#b29bff" };
    /** @param {string} accent */
    const reel = (accent) =>
      at(0, 4, disc(81, ink)) +
      disc(81, paper) +
      disc(77, ink) +
      disc(67, slate) +
      turn(
        repeat(6, (i) =>
          rotate(
            i * 60,
            box(-2, -75, 4, 6, gold) + at(0, -43, disc(21, ink) + disc(17, accent) + disc(12, ink)),
          ),
        ) +
          disc(20, paper) +
          disc(14, ink) +
          box(-4, -9, 8, 18, accent, 1),
      );
    const transport =
      box(105, 172, 430, 9, ink) +
      repeat(14, (i) => box(122 + i * 29, 174, 14, 4, paper, 1)) +
      at(104, 96, reel(mint)) +
      at(536, 96, reel(gold)) +
      box(201, 27, 238, 127, ink, 18) +
      label(`tape[${start}:${start + 4}]`, 320, 67, 28, paper, true) +
      repeat(
        4,
        (i) =>
          label(clip[i], 251 + i * 46, 117, 45, colors[clip[i]], true) +
          box(235 + i * 46, 130, 32, 7, i === active ? paper : slate, 3),
      );
    const cards = repeat(4, (i) => {
      const pitch = clip[i],
        live = i === active;
      return at(
        98 + i * 148,
        264,
        box(-68, -59, 136, 129, ink, 13) +
          box(-68, -66, 136, 129, colors[pitch], 13) +
          repeat(3, (j) => box(-53, -58 + j * 4, 106, 2, ink, 1)) +
          (live ? at(0, -9, burst(14, 44, ink)) : "") +
          label(pitch, 0, 9, 52, live ? paper : ink) +
          label(pitch === target[i] ? "Match" : "Want " + target[i], 0, 51, 24, ink),
      );
    });
    const strip =
      box(14, 354, 612, 112, ink, 16) +
      repeat(tape.length, (i) => {
        const included = i >= start && i < start + 4;
        return at(
          56 + i * 48,
          397,
          box(-21, -26, 42, 52, included ? colors[tape[i]] : slate, 7) +
            label(tape[i], 0, 11, 33, included ? ink : "#cad4f6", true) +
            label(i, 0, 56, 22, paper, true),
        );
      }) +
      `<rect x="${32 + start * 48}" y="366" width="192" height="62" rx="9" fill="none" stroke="${paper}" stroke-width="4"/>` +
      (active < 0
        ? ""
        : at(
            56 + (start + active) * 48,
            357,
            `<path d="M-11 -11H11L0 6Z" fill="${ink}" stroke="${paper}" stroke-width="2"/>`,
          ));
    return box(0, 0, 640, 480, gold, 0) + transport + cards + strip;
  }

  function order() {
    const faces = [
      disc(45, mint) + disc(34, ink) + disc(29, mint) + disc(16, gold),
      burst(14, active >= 0 ? 54 : 47, pink) +
        disc(22, ink) +
        repeat(5, (j) => box(-16, -14 + j * 6, 32, 3, paper, 1)),
      repeat(10, (j) => rotate(j * 36, box(-10, -47, 20, 49, j % 2 ? gold : paper, 10))) + disc(14, ink),
    ];
    const kit = [mint, pink, paper]
      .map((accent, i) => {
        const rim = repeat(20, (j) => rotate(j * 18, box(-3, -68, 6, j % 2 ? 10 : 15, accent, 3)));
        return at(
          114 + i * 206,
          98,
          at(0, 6, disc(79, ink)) +
            disc(79, i === 1 ? gold : paper) +
            disc(73, ink) +
            turn(rim + faces[i]) +
            label(["Kick", "Snare", "Hi-hat"][i], 0, 114, 31, i === 1 ? gold : paper),
        );
      })
      .join("");
    const input = 460;
    /** @param {number} ms */
    const snap = (ms) => Math.round(ms / 250) * 250;
    /** @param {number} ms */
    const delay = (ms) => ms + 100;
    const first = changed ? delay(input) : snap(input);
    const onset = changed ? snap(first) : delay(first);
    const names = changed ? ["Delay", "Snap"] : ["Snap", "Delay"];
    const blocks =
      box(18, 233, 158, 90, ink, 14) +
      label("Input", 97, 266, 27, paper) +
      label(input + " ms", 97, 304, 31, gold, true) +
      names
        .map((name, i) => {
          const ms = i === 0 ? first : onset;
          return at(
            306 + i * 220,
            278,
            `<path d="M-121 -12L-101 0L-121 12Z" fill="${paper}"/>` +
              box(-95, -40, 190, 90, ink, 15) +
              box(-95, -45, 190, 90, name === "Snap" ? mint : pink, 15) +
              label(name, 0, -12, 28, ink) +
              label(ms + " ms", 0, 26, 32, ink, true),
          );
        })
        .join("");
    const rail =
      box(18, 347, 604, 116, ink, 17) +
      repeat(7, (i) => {
        const t = 400 + i * 100,
          hit = (t - onset) / 100,
          played = hit >= 0 && hit < 4,
          sounding = played && hit === active;
        const hue = sounding ? paper : played ? gold : "#adb7da";
        return at(
          68 + i * 84,
          387,
          box(-2, -22, 4, 44, slate, 2) +
            (played ? disc(sounding ? 22 : 15, hue) + disc(7, ink) : disc(4, hue)) +
            label(t, 0, 57, 28, hue, true),
        );
      });
    return box(0, 0, 640, 480, "#412397", 0) + kit + blocks + rail;
  }

  if (id === "duet") return duet();
  if (id === "ending") return ending();
  if (id === "order") return order();
  return "";
}
