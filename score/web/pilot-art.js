// Recompose the Audible Patterns cameras for an eight-step phrase (Apache-2.0).
// Each mark reads a slot, including rests and repeated pitches. The player owns time.
/**
 * @param {string} id
 * @param {(number|null)[]} notes
 * @param {number} slot
 * @param {boolean} playing
 * @param {number} bar
 */
function pilotArt(id, notes, slot, playing, bar) {
  const ink = "#10162c", cream = "#fff6db", blue = "#233aca", slate = "#293556";
  const mint = "#4fe5cc", gold = "#ffc743", coral = "#ff633a", violet = "#b29bff";
  const pink = "#ffa4bb", lime = "#dcfa76", plum = "#492198", teal = "#005450";
  const hues = [mint, gold, violet, coral, pink, lime, mint, gold];
  const active = playing && Number.isInteger(slot) && slot >= 0 && slot < 8 ? slot : -1;
  const moving = active >= 0 && !matchMedia("(prefers-reduced-motion: reduce)").matches;
  const tick = moving ? (Number.isInteger(bar) ? bar % 8 : 0) * 8 + active : 0;
  const pitches = notes.map((n) => typeof n === "number" && Number.isInteger(n) && n >= 0 && n < 128 ? n : null);
  const struck = pitches.filter((n) => n !== null);
  const low = Math.min(...struck), high = Math.max(...struck);
  /** @param {number} i */
  const has = (i) => pitches[i] != null;
  /** @param {number} i */
  const hit = (i) => i === active && has(i);
  /** @param {number} i */
  function lift(i) {
    const n = pitches[i];
    return n == null ? 0 : low === high ? 0.5 : (n - low) / (high - low);
  }
  /** @param {number} i */
  function pitch(i) {
    const n = pitches[i];
    return n == null ? "–" : ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"][n % 12];
  }
  /** @param {number} count @param {(i:number)=>string} draw */
  const repeat = (count, draw) => Array.from({length: count}, (_, i) => draw(i)).join("");
  /** @param {number} x @param {number} y @param {string} art @param {number} [angle] */
  const at = (x, y, art, angle = 0) => `<g transform="translate(${x} ${y}) rotate(${angle})">${art}</g>`;
  /** @param {number} x @param {number} y @param {number} w @param {number} h @param {string} fill @param {number} [r] */
  const box = (x, y, w, h, fill, r = 8) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" rx="${r}"/>`;
  /** @param {number} x @param {number} y @param {number} r @param {string} fill */
  const dot = (x, y, r, fill) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  /** @param {string} d @param {string} stroke @param {number} width */
  const line = (d, stroke, width) =>
    `<path d="${d}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>`;
  /** @param {number} x @param {number} y @param {string|number} text @param {string} fill @param {number} [size] */
  const type = (x, y, text, fill, size = 29) =>
    `<text x="${x}" y="${y}" fill="${fill}" font-family="Menlo,monospace" font-size="${size}" font-weight="bold" text-anchor="middle">${text}</text>`;
  /** @param {number} count @param {number} radius @param {string} hue */
  function star(count, radius, hue) {
    const points = repeat(count * 2, (i) => {
      const r = i % 2 ? radius * 0.6 : radius;
      return Math.round(r * Math.sin(i * Math.PI / count)) + "," + Math.round(r * Math.cos(i * Math.PI / count)) + " ";
    });
    return `<polygon points="${points}" fill="${hue}"/>`;
  }
  /** @param {number} n @param {number} r @param {(i:number)=>string} draw */
  const dial = (n, r, draw) => repeat(n, (i) => {
    const rad = i * 2 * Math.PI / n;
    return at(Math.round(Math.sin(rad) * r), -Math.round(Math.cos(rad) * r), draw(i));
  });
  /** @param {number} radius @param {string} hue @param {number} [direction] */
  function spool(radius, hue, direction = 1) {
    return dot(0, 0, radius, ink) + dot(0, 0, radius - 5, hue) +
      at(0, 0, dial(5, radius * 0.54, () => dot(0, 0, radius * 0.24, ink)), tick * 16 * direction) +
      dot(0, 0, radius * 0.2, ink) + dot(0, 0, radius * 0.09, cream);
  }
  /** @param {number} i @param {number} r @param {string} hue */
  function stamp(i, r, hue) {
    const halo = active === i ? dot(0, 0, r + 7, cream) + dot(0, 0, r + 3, ink) : "";
    return halo + (has(i) ? dot(0, 0, r, hue) + type(0, 9, pitch(i), ink, 25)
      : dot(0, 0, 7, "#8993b4"));
  }
  /** @param {number} i @param {number} y */
  const flag = (i, y) => active === i ? at(0, y, '<path d="M-12 -11H12L0 4Z" fill="#fff6db"/>') : "";

  function lesson() {
    return box(19, 16, 602, 328, ink, 25) + repeat(8, (i) => {
      const height = 65 + lift(i) * 132;
      const stalk = has(i)
        ? box(-27, 250 - height, 54, height, hit(i) ? gold : mint, 15) +
          type(0, 233, pitch(i), ink, 28) + dot(0, 274 - height, 8, ink)
        : repeat(5, k => box(-3, 149 + 21 * k, 6, 12, slate));
      return at(68 + 72 * i, 0, stalk + flag(i, 250 - height - 5) +
        box(-28, 269, 56, 52, i === active ? coral : slate) + type(0, 305, i + 1, i === active ? ink : cream));
    });
  }

  function duet() {
    const flower = dial(8, 37, () => dot(0, 0, 16, coral)) + star(8, 43, gold) + dot(0, 0, 11, ink);
    const rings = dot(0, 0, 167, cream) + dot(0, 0, 161, ink) +
      repeat(4, i => dot(0, 0, 150 - i * 4, i % 2 ? ink : slate)) +
      at(0, 0, flower, tick * 13) + dial(8, 116, i => stamp(i, 24, mint)) +
      dial(8, 74, i => at(0, 0, box(-9, -9, 18, 18, hit(i) ? cream : has(i) ? coral : slate, 3), 45));
    const wings = repeat(2, side => repeat(4, j => {
      const i = side * 4 + j;
      return at(71 + side * 498, 58 + j * 80,
        box(-48, -33, 96, 66, ink, 12) + at(0, 0, box(-19, -19, 38, 38, hit(i) ? cream : has(i) ? gold : slate), 45) +
        type(0, 9, i + 1, has(i) ? ink : cream, 26));
    }));
    return at(320, 180, rings) + wings;
  }

  function loops() {
    return repeat(2, side => {
      const accent = side ? gold : mint;
      const wheel = dot(0, 0, 137, ink) + spool(56, accent, side ? -1 : 1) +
        dial(8, 96, i => {
          const j = side ? 7 - i : i;
          return side ? stamp(j, 23, accent) : dot(0, 0, 25, j === active ? cream : has(j) ? accent : slate) +
            type(0, 10, j + 1, has(j) || active === j ? ink : cream);
        });
      return at(166 + 308 * side, 164, wheel) +
        repeat(8, i => box(33 + 308 * side + i * 34, 315, 28, 17, i === active ? cream : has(i) ? accent : ink));
    });
  }

  function answers() {
    return repeat(2, side => {
      const hue = side ? pink : mint;
      const face = repeat(8, i => dot(0, 0, 114 - 4 * i, i % 2 ? ink : slate)) +
        at(0, 0, star(10, 73, hue), (side ? -1 : 1) * tick * 15) + dot(0, 0, 27, ink) + dot(0, 0, 8, cream);
      const arm = line("M0 0V74L-58 112", ink, 16) + line("M0 0V74L-58 112", cream, 9) +
        at(-58, 112, box(-17, -10, 34, 20, coral), -33);
      return at(20 + 306 * side, 24, box(0, 0, 294, 312, hue, 24) +
        at(127, 127, face) + at(246, 38, arm, moving && Math.floor(active / 4) === side ? 4 * (active % 4) : -12) +
        dot(246, 38, 23, ink) + dot(246, 38, 10, gold) + box(10, 245, 274, 57, ink) +
        repeat(4, j => at(46 + 67 * j, 274, stamp(4 * side + j, 21, hue))));
    });
  }

  function space() {
    const tape = box(55, 18, 530, 224, cream, 24) + box(65, 29, 510, 201, coral, 18) +
      box(85, 49, 470, 159, ink, 78) + at(174, 128, spool(69, mint)) + at(466, 128, spool(69, gold)) +
      repeat(8, i => box(250 + 18 * i, 155 - 50 * lift(i), 12, 10 + 50 * lift(i), hit(i) ? cream : has(i) ? mint : slate)) +
      box(269, 75, 102, 11, gold);
    return tape + repeat(8, i => at(68 + i * 72, 298,
      box(-32, -36, 64, 72, ink) + stamp(i, 23, i % 2 ? pink : mint)));
  }

  function hits() {
    const kit = box(38, 155, 243, 104, coral, 20) + box(31, 165, 258, 17, gold) +
      box(31, 236, 258, 17, gold) + repeat(6, j => box(46 + j * 43, 168, 12, 80, ink)) +
      '<ellipse cx="160" cy="161" rx="130" ry="49" fill="#fff6db" stroke="#10162c" stroke-width="7"/>' +
      (hit(active) ? at(160, 158, star(12, 42, gold)) : "") +
      repeat(2, j => at(65 + j * 190, 43,
        box(-7, -15, 14, 133, cream) + dot(0, 120, 12, pink),
        (j ? 1 : -1) * (moving && hit(active) && active % 2 === j ? 40 : 72))) +
      box(40, 278, 240, 46, cream) + repeat(12, j => box(54 + j * 19, 284, j % 3 ? 6 : 12, 34, ink, 0));
    return kit + repeat(4, j => at(386 + (j % 2) * 148, 102 + Math.floor(j / 2) * 154,
      box(-66, -66, 132, 132, Math.floor(active / 2) === j ? cream : slate, 18) +
      box(-60, -60, 120, 120, ink, 13) + repeat(2, k => at(59 * k - 29, 0, stamp(2 * j + k, 21, hues[j])))));
  }

  function harmony() {
    return repeat(8, i => {
      const y = 219 - lift(i) * 129, hue = i % 2 ? pink : mint;
      return at(68 + 72 * i, 0, box(-28, y, 56, 323 - y, has(i) ? hue : slate, 10) +
        (has(i) ? type(0, 303, pitch(i), ink) + at(0, y - (moving && hit(i) ? 48 : 31),
          (hit(i) ? dot(0, 0, 31, cream) + dot(0, 0, 27, ink) : "") +
          (i % 2 ? star(6, 23, gold) : dot(0, 0, 19, coral))) : flag(i, y - 5)));
    });
  }

  function ending() {
    const start = moving ? Math.max(0, Math.min(4, active - 1)) : active >= 4 ? 4 : 0;
    return at(117, 103, spool(87, mint)) + at(523, 103, spool(87, gold)) +
      line("M116 190Q320 222 524 190", cream, 6) + box(235, 58, 170, 90, ink, 15) +
      type(320, 117, "[" + start + ":" + (start + 4) + "]", cream, 39) +
      box(28 + start * 73, 215, 292, 126, gold, 14) +
      repeat(8, i => at(65 + i * 73, 277, box(-31, -55, 62, 112, ink) +
        type(0, -6, pitch(i), has(i) ? mint : slate, 32) + box(-24, 8, 48, 40, i === active ? cream : slate) +
        type(0, 38, i + 1, i === active ? ink : cream)));
  }

  function echo() {
    const cabinets = repeat(2, j => at(102 + j * 436, 180,
      box(-86, -150, 172, 300, ink, 18) + dot(0, -76, 49, slate) + dot(0, -76, 32, cream) +
      dot(0, -76, 16, ink) + dot(0, 57, 73, j ? pink : mint) + dot(0, 57, 66, ink) +
      dot(0, 57, 56, slate) + dot(0, 57, 45, ink) +
      dot(0, 57, moving && hit(active) ? 24 + 15 * lift(active) : 23, j ? pink : mint)));
    const signal = repeat(8, i => {
      const h = has(i) ? 26 + 81 * lift(i) : 5;
      return at(218 + 29 * i, 180, box(-9, -h, 18, h * 2, active === i ? cream : has(i) ? lime : ink) +
        dot(0, 0, i === active ? 15 : 5, i === active ? coral : ink));
    });
    return cabinets + signal;
  }

  function beat() {
    const keys = repeat(5, i => box(-72 + i * 29, -37, 26, 84, cream, 4)) +
      repeat(4, i => i === 2 ? "" : box(-53 + i * 29, -37, 17, 51, ink, 3));
    const horn = line("M-61 -7H34M17 -5V32H-33A17 17 0 0 1 -33 -2", gold, 14) +
      repeat(3, i => box(-33 + i * 22, -33, 12, 44, gold)) + '<path d="M26 -18L70 -52V38L26 3Z" fill="#ffc743"/>';
    const bell = dot(0, 40, 17, coral) + dot(0, -56, 12, gold) +
      '<path d="M-60 34Q-41 14 -41 -9A41 41 0 0 1 41 -9Q41 14 60 34Z" fill="#4fe5cc"/>';
    const chairs = [keys, horn, bell];
    return repeat(3, i => {
      const lit = hit(active) && active % 3 === i;
      return at(118 + 202 * i, 0,
        (lit ? '<path d="M-15 38H15L101 211H-101Z" fill="#ffcf75"/>' : "") +
        box(-27, 15, 54, 24, lit ? cream : ink) + dot(0, 154, 94, lit ? cream : slate) +
        dot(0, 154, 85, ink) + at(0, 154, chairs[i], lit && moving ? -9 : 0));
    }) + repeat(8, i => at(68 + 72 * i, 300, stamp(i, 25, [pink, gold, mint][i % 3])));
  }

  function circles() {
    const rotor = at(187, 180, dot(0, 0, 160, ink) + at(0, 0, box(-101, -101, 202, 202, blue, 35), tick * 45) +
      at(0, 0, star(8, 58, lime), -tick * 15) +
      dial(4, 106, i => stamp(i + (active >= 4 ? 4 : 0), 32, i % 2 ? gold : mint)));
    return rotor + repeat(2, row => at(366, 67 + row * 126,
      box(0, 0, 256, 103, ink, 16) + repeat(4, i => at(34 + i * 62, 51, stamp(i + row * 4, 22, row ? pink : lime)))));
  }

  function takes() {
    return at(320, 180, dot(0, 0, 171, ink) + dot(0, 0, 160, slate) + dot(0, 0, 155, ink) +
      dial(8, 132, i => at(0, 0, box(-15, -15, 30, 30, active === i ? cream : gold, 3), 45)) +
      dial(8, 83, i => stamp(i, 21, mint)) + at(0, 0, star(9, 48, pink), tick * 10)) +
      repeat(2, side => repeat(4, j => {
        const i = j + side * 4;
        return at(75 + 490 * side, 60 + j * 80,
          box(-53, -29, 106, 58, ink) + box(-35, -4, 70, 8, slate) +
          dot(has(i) ? -27 + 54 * lift(i) : 0, 0, active === i ? 20 : 14, has(i) ? hues[j] : slate));
      }));
  }

  function delays() {
    return repeat(4, j => at(104 + 144 * j, 0, box(-63, 100, 126, 229, ink, 16) +
      repeat(2, k => {
        const i = 2 * j + k, y = has(i) ? 210 - 76 * lift(i) : 238;
        const h = moving && hit(i) ? y - 22 : 63;
        return at(-27 + k * 54, 0, box(-20, y, 40, 250 - y, has(i) ? k ? pink : mint : slate) +
          line("M" + (k ? 27 : -27) + " 21L0 " + h, cream, 7) + dot(0, h, 20, hit(i) ? cream : gold) +
          at(0, 286, stamp(i, 19, k ? pink : mint)));
      })));
  }

  function order() {
    const effects = repeat(2, i => at(382 + 128 * i, 41, box(0, 0, 114, 162, ink, 15) +
      at(57, 59, dot(0, 0, 42, i ? mint : gold) + at(0, 0, box(-5, -34, 10, 33, ink), tick * (i ? 12 : -10))) +
      type(57, 139, i ? "Delay" : "Snap", cream, 28)));
    const platter = dot(0, 0, 115, ink) + at(0, 0, star(14, 78, pink), -tick * 18) + dot(0, 0, 28, gold) +
      dot(0, 0, 10, ink) + dial(16, 95, i => dot(0, 0, 5, i % 2 ? mint : coral));
    return at(145, 132, platter) + line("M315 39V101L220 177", cream, 12) +
      dot(315, 39, 21, ink) + box(204, 160, 34, 30, gold) + effects +
      box(25, 265, 590, 74, gold) + repeat(8, i => at(63 + i * 73, 0,
        box(-2, 266, 4, 19, ink) + (active === i ? box(-27, 289, 54, 43, ink) : "") +
        type(0, 321, pitch(i), active === i ? cream : ink)));
  }


  // Low, middle and high notes point to the three faces. The score stays untouched.
  function breakbeat() {
    const drums = repeat(3, j => {
      const live = hit(active) && Math.round(2 * lift(active)) === j;
      const hue = [coral, mint, gold][j];
      const face = j === 0 ? dot(0, 0, 57, hue) + dot(0, 0, 19, ink) :
        j === 1 ? star(15, 64, hue) : dial(10, 36, () => dot(0, 0, 15, hue)) + dot(0, 0, 32, gold);
      return at(118 + 202 * j, 109, dot(0, 0, 93, live ? cream : ink) + dot(0, 0, 85, ink) +
        dial(18, 74, () => dot(0, 0, 4, hue)) + at(0, 0, face, tick * (j + 1) * 11) + dot(0, 0, 10, cream));
    });
    return drums + box(23, 216, 594, 126, ink, 16) + repeat(8, i => at(68 + 72 * i, 0,
      repeat(3, j => {
        const on = has(i) && Math.round(2 * lift(i)) === j;
        const y = 300 - 36 * j;
        return box(-29, y, 58, 30, on ? [coral, mint, gold][j] : slate, 4) +
          (on ? type(0, y + 24, pitch(i), ink, 25) : "");
      }) + (i === active ? box(-34, 224, 5, 110, cream) : "")));
  }

  function chords() {
    return repeat(2, j => {
      const hue = j ? pink : lime;
      return at(24 + 312 * j, 22, box(0, 0, 280, 160, ink, 18) +
        repeat(2, i => at(77 + i * 126, 71, spool(53, hue))) + dot(140, 142, 10, gold) +
        box(0, 190, 280, 120, ink, 15) +
        line("M140 142C140 192 235 143 235 204", ink, 14) +
        line("M140 142C140 192 235 143 235 204", hue, 7) +
        dot(235, 204, 9, hue) +
        repeat(4, i => at(41 + i * 66, 251, stamp(j * 4 + i, 24, hue))));
    }) + line("M259 226Q320 168 381 226", gold, 8) +
      repeat(2, i => dot(259 + i * 122, 226, 11, gold) + dot(259 + i * 122, 226, 5, ink));
  }

  // A pair of half-bars fits the eight-step desk, even for films in other meters.
  function changes() {
    const wheel = dot(0, 0, 141, ink) + at(0, 0, star(16, 80, coral), tick * 7) + dot(0, 0, 36, cream) +
      type(0, 11, active < 0 ? "∪" : pitch(active), ink, 34) +
      dial(8, 107, i => box(-17, -17, 34, 34, active === i ? cream : has(i) ? i < 4 ? gold : mint : slate));
    const matrix = repeat(4, j => {
      const hue = hues[j];
      return at(350 + j * 71, 0, at(0, 75, stamp(j, 24, hue)) + at(0, 166, stamp(j + 4, 24, hue)) +
        line("M-13 213L0 224L13 213", cream, 5) +
        repeat(2, i => {
          const note = j + i * 4;
          return box(-28, 282 - i * 35, 56, 31, active === note ? cream : has(note) ? hue : slate, 4);
        }));
    });
    return at(158, 180, wheel) + box(304, 20, 316, 320, ink, 24) + matrix;
  }

  function revisions() {
    return box(28, 16, 584, 184, cream, 22) + box(53, 41, 534, 134, ink, 68) +
      at(130, 108, spool(60, pink)) + at(510, 108, spool(60, gold)) +
      box(227, 65, 186, 86, slate) + repeat(8, i => {
        const height = has(i) ? 12 + 46 * lift(i) : 6;
        return box(240 + 21 * i, 138 - height, 13, height, active === i ? cream : pink);
      }) + box(28, 211, 584, 132, ink, 13) + repeat(8, i => {
        const x = 47 + i * 69;
        return box(x, 228, 60, 43, has(i) ? mint : slate) + box(x, 283, 60, 43, has(i) ? gold : slate) +
          type(x + 30, 259, pitch(i), has(i) ? ink : cream, 27) + type(x + 30, 314, i + 1, has(i) ? ink : cream, 27) +
          (i === active ? box(x - 7, 221, 6, 112, cream) : "");
      });
  }

  function drift() {
    const clocks = repeat(2, j => {
      const hue = j ? pink : mint;
      const angle = moving ? 35 * Math.sin((tick - j * 0.45) * Math.PI / 2) : 0;
      return at(172 + j * 296, 61, dot(0, 76, 128, slate) + dot(0, 76, 118, ink) +
        at(0, 76, dial(12, 102, () => dot(0, 0, 5, cream))) +
        at(0, 0, box(-8, 0, 16, 141, gold) + dot(0, 139, 37, hue) + dot(0, 139, 17, ink), angle) +
        dot(0, 0, 19, cream));
    });
    return clocks + line("M50 304H590", gold, 4) + repeat(8, i => at(61 + 74 * i, 304,
      dot(0, 0, 27, ink) + stamp(i, 22, i % 2 ? pink : mint)));
  }

  function ties() {
    const route = line("M123 102V193Q123 253 196 253H444Q517 253 517 193V102", ink, 22);
    const decks = repeat(2, side => at(123 + side * 394, 245, spool(87, side ? mint : pink, side ? 1 : -1)));
    return route + decks + box(228, 188, 184, 125, ink, 22) +
      type(320, 269, pitch(active), cream, 55) +
      repeat(8, i => at(68 + 72 * i, 75 + (moving && active === i ? 23 : 0),
        box(-31, -39, 62, 78, active === i ? cream : has(i) ? hues[i] : slate) +
        type(0, 10, i + 1, active === i || has(i) ? ink : cream) + flag(i, -48)));
  }

  function chorus() {
    const faders = repeat(2, j => {
      const i = j * 4 + (active < 0 ? 0 : active % 4);
      const y = 196 - (moving ? 128 * lift(i) : 64);
      return at(100 + j * 440, 0, box(-78, 26, 156, 254, ink, 17) +
        box(-6, 46, 12, 172, slate) + repeat(9, k => box(38, 49 + 20 * k, 18, 4, cream)) +
        box(-36, y - 19, 72, 38, j ? pink : gold) + box(-36, y - 4, 72, 8, ink) + dot(0, 246, 15, cream));
    });
    const cable = line("M100 246C100 338 270 285 320 203C370 285 540 338 540 246", gold, 10);
    return faders + cable + at(320, 142, dot(0, 0, 112, ink) +
      at(0, 0, dial(8, 53, () => dot(0, 0, 28, mint)), tick * 10) +
      star(12, 63, coral) + dot(0, 0, 31, ink) + type(0, 10, pitch(active), cream)) +
      repeat(8, i => box(38 + 72 * i, 310, 60, 25, i === active ? cream : has(i) ? i < 4 ? gold : pink : ink));
  }

  function verses() {
    const paper = box(28, 166, 584, 172, cream, 13) +
      repeat(23, i => box(44 + i * 25, 315, 12, 10, ink, 2));
    return paper + repeat(8, i => {
      const height = 44 + lift(i) * 48;
      const y = moving && active === i ? 45 : 27;
      return at(68 + 72 * i, 0, box(-29, 143 - height, 58, height, has(i) ? hues[i] : slate) +
        line("M-18 15L0 " + y, ink, 11) + dot(0, y, 19, cream) +
        (active === i ? box(-31, 177, 62, 128, pink, 6) : "") +
        repeat(4, j => box(-17, 187 + j * 18, 34, 12, has(i) && Math.round(3 * (1 - lift(i))) === j ? ink : "#c2acc2", 2)) +
        type(0, 285, pitch(i), ink));
    });
  }

  function pairing() {
    const board = repeat(4, i => at(89 + i * 154, 0, box(-65, 20, 130, 148, ink, 14) +
      line("M0 51V137", violet, 5) + at(0, 57, stamp(i, 23, pink)) + at(0, 130, stamp(i + 4, 23, lime))));
    const players = repeat(2, j => at(166 + j * 308, 260, dot(0, 0, 84, ink) +
      dial(20, 72, () => dot(0, 0, 4, cream)) + at(0, 0, star(12, 59, j ? lime : pink), tick * (j ? 16 : -16)) +
      dot(0, 0, 27, ink) + dot(0, 0, 11, cream)));
    return board + line("M164 260H476", ink, 11) + players + at(320, 260, spool(42, cream));
  }

  function arpeggio() {
    const staircase = repeat(8, i => {
      const y = has(i) ? 252 - 177 * lift(i) : 262;
      return at(68 + i * 72, y, box(-31, 0, 62, 320 - y, has(i) ? hues[i] : slate) +
        box(-31, 12, 62, 8, ink) + (has(i) ? type(0, 54, pitch(i), ink) : "") +
        (hit(i) ? at(0, -32, star(9, 31, gold)) : dot(0, -27, active === i ? 15 : 7, cream)));
    });
    return repeat(5, j => line("M34 " + (79 + j * 45) + "H606", slate, 2)) + staircase;
  }

  /** @type {Record<string, [string, () => string]>} */
  const cameras = {
    lesson: [coral, lesson], duet: [blue, duet], loops: [plum, loops], answers: [ink, answers],
    space: [blue, space], hits: [slate, hits], harmony: [plum, harmony], ending: [teal, ending],
    echo: [teal, echo], beat: [plum, beat], circles: [teal, circles], takes: [plum, takes],
    delays: [teal, delays], order: [plum, order], breakbeat: [blue, breakbeat], chords: [blue, chords],
    changes: [plum, changes], revisions: ["#802a50", revisions], drift: [ink, drift], ties: [plum, ties],
    chorus: ["#442379", chorus], verses: [teal, verses], pairing: [plum, pairing], arpeggio: [ink, arpeggio],
  };
  const [ground, draw] = Object.hasOwn(cameras, id) ? cameras[id] : cameras.arpeggio;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" aria-hidden="true" focusable="false">${box(0, 0, 640, 360, ground, 0)}${draw()}</svg>`;
}
