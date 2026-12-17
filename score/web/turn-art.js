// Adapted from Audible Patterns' space, revision, pair and change pictures.
// Build each picture once per bar. The same audio clock that owns the notes
// advances the movable parts, even when a drawing frame arrives late.
/** @typedef {{events:{at:number,pitch:number}[],call:(number|null)[],direction:string}} TurnLine */
// A single SVG reference follows the nearest controls, even when the studio
// is embedded in Home. Both sizes use the same audio clock and note data.
function turnMonitor() {
  if (!("IntersectionObserver" in window)) return;
  const monitor = /** @type {SVGSVGElement} */ (document.querySelector("#turn-monitor"));
  const use = /** @type {SVGUseElement} */ (monitor.querySelector("use"));
  const launch = /** @type {HTMLElement} */ (monitor.parentElement);
  const heading = /** @type {HTMLElement} */ (document.querySelector(".turn-heading"));
  const main = /** @type {HTMLElement} */ (document.getElementById("turn-flare"));
  const wide = matchMedia("(min-width:851px)");
  let trigger = "turn-play";
  let onScreen = true;
  const update = () => {
    const target = trigger === "turn-pads" || (wide.matches && trigger !== "turn-play") ? heading : launch;
    if (monitor.parentElement !== target) target.append(monitor);
    if (main.hidden || onScreen) {
      if (use.hasAttribute("href")) use.removeAttribute("href");
    } else if (!use.hasAttribute("href")) use.setAttribute("href", "#turn-picture");
  };
  // The fixed transport covers the first strip of the viewport. Count a
  // picture as visible only when most of its notes are below that strip.
  const visible = 0.65;
  const observer = new IntersectionObserver((entries) => {
    onScreen = entries[entries.length - 1].intersectionRatio >= visible;
    update();
  }, { threshold: visible, rootMargin: "-72px 0px 0px" });
  observer.observe(/** @type {Element} */ (main.parentElement));
  new MutationObserver(update).observe(main, { attributes: true, attributeFilter: ["hidden"] });
  wide.addEventListener("change", update);
  document.querySelector(".pair")?.addEventListener("click", (event) => {
    if (!(event.target instanceof Element)) return;
    const action = event.target.closest("#turn-pads button,#turn-play,#turn-ask,#turn-again");
    if (!action) return;
    trigger = action.id || "turn-pads";
    update();
  });
}

/** @param {Element} frame */
function turnArt(frame) {
  const stage = /** @type {SVGGElement} */ (frame.querySelector("#turn-picture"));
  turnMonitor();
  const still = matchMedia("(prefers-reduced-motion: reduce), (forced-colors: active)");
  const ink = "#10162c",
    navy = "#1f2d4f",
    slate = "#364462",
    cream = "#fff6db",
    mint = "#4fe5cc",
    coral = "#ff7956",
    gold = "#ffc743",
    pink = "#ff9fc3",
    plum = "#4523a2";
  /** @param {number} count @param {(i:number)=>string} draw */
  const rows = (count, draw) => Array.from({ length: count }, (_, i) => draw(i)).join("");
  /** @param {number} x @param {number} y @param {number} w @param {number} h @param {string} fill @param {number} [r] */
  const box = (x, y, w, h, fill, r = 5) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" rx="${r}"/>`;
  /** @param {number} x @param {number} y @param {number} r @param {string} fill */
  const disc = (x, y, r, fill) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  /** @param {number} r @param {string} color @param {number} width */
  const ring = (r, color, width) => `<circle r="${r}" fill="none" stroke="${color}" stroke-width="${width}"/>`;
  /** @param {number} x @param {number} y @param {number|string} label @param {string} color @param {number} [size] */
  const text = (x, y, label, color, size = 27) =>
    `<text x="${x}" y="${y}" fill="${color}" font-size="${size}">${label}</text>`;
  /** @param {number} x @param {number} y @param {string} art */
  const at = (x, y, art) => `<g transform="translate(${x} ${y})">${art}</g>`;
  /** @param {number} n @param {(i:number)=>string} art */
  const around = (n, art) => rows(n, (i) => `<g transform="rotate(${(360 * i) / n})">${art(i)}</g>`);
  /** @param {number} pitch */
  const note = (pitch) => ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"][pitch % 12];
  /** @param {string} name @param {string} art */
  const layer = (name, art) => `<g data-layer="${name}">${art}</g>`;
  /** @param {number} step @param {string} art */
  const cell = (step, art) => `<g data-step="${step}">${art}</g>`;

  /** @param {TurnLine} line */
  function fill(line) {
    const red = "#ff633a";
    const rays = around(36, () => box(-2, 109, 4, 340, "#fff5c92c", 2) + box(-7, 170, 14, 68, "#fff5c949", 7));
    // Print pitch and distance to the next attack on the label.
    const strikes = line.events.slice().sort((a, b) => a.at - b.at);
    const marks = strikes
      .map(({ at, pitch }, i) => {
        const end = strikes[i + 1]?.at ?? 16;
        return cell(
          Math.floor(at / 2),
          box(
            -167 + 27 * at,
            Math.max(-159, Math.min(-98, -113 - (pitch - 66) * 3.7)),
            Math.max(5, (end - at) * 27 - 8),
            17,
            red,
            7,
          ),
        );
      })
      .join("");
    const reels = rows(2, (j) =>
      at(
        j ? 166 : -166,
        0,
        disc(0, 0, 73, ink) +
          rows(4, (i) => ring(73 - 4 * i, slate, 1.8)) +
          disc(0, 0, 40, cream) +
          layer(
            "wind",
            around(6, () => box(-5, -35, 10, 14, ink, 3)),
          ) +
          disc(0, 0, 14, ink) +
          disc(0, 0, 7, "#a5b7cf"),
      ),
    );
    const screws = rows(4, (j) =>
      at(
        j % 2 ? 318 : -318,
        j < 2 ? -182 : 182,
        disc(0, 0, 8, ink) + '<path d="M-4 -4L4 4" stroke="#fff6db" stroke-width="2"/>',
      ),
    );
    const shell =
      box(-339, -189, 684, 414, ink, 30) +
      box(-343, -207, 686, 414, ink, 27) +
      box(-336, -200, 672, 400, red, 22) +
      box(-310, -173, 620, 259, cream, 19) +
      box(-304, -167, 608, 247, ink, 15) +
      screws +
      text(-234, -82, "A", red, 93) +
      marks +
      box(-260, -62, 520, 124, slate, 62) +
      box(-104, -35, 208, 70, cream, 8) +
      rows(10, (i) => box(-97 + 21 * i, -20, 4, i % 3 ? 21 : 40, ink, 2)) +
      reels +
      '<path d="M-245 199L-211 111H211L245 199Z" fill="#10162c"/>' +
      rows(
        2,
        (i) =>
          disc(i ? 167 : -167, 163, 16, cream) +
          disc(i ? 92 : -92, 163, 11, cream) +
          rows(10, (j) => box((i ? 277 : -277) - 28, 101 + j * 7, 56, 3, ink, 0)),
      ) +
      box(-68, 145, 136, 35, slate, 6) +
      rows(8, (i) => cell(i, box(-59 + 15 * i, 151, 9, 22, ink, 2)));
    return box(0, 0, 640, 360, "#233aca", 0) + at(320, 150, layer("rays", rays) + layer("fly", shell));
  }

  /** @param {TurnLine} line @param {number} index */
  function revision(line, index) {
    const tracks = [
      line.call.map((p) => p !== null),
      Array.from({ length: 8 }, (_, i) => line.events.some((e) => Math.floor(e.at / 2) === i)),
    ];
    /** @param {number} j */
    function spool(j) {
      const radius = 120 - 29 * (j ? 1 - index / 3 : index / 3),
        hue = j ? pink : mint;
      const petals = around(6, (i) => `<ellipse cx="0" cy="41" rx="16" ry="28" fill="${[hue, gold, cream][i % 3]}"/>`);
      return at(
        j ? 655 : 195,
        236,
        disc(0, 0, 137, ink) +
          ring(132, cream, 4) +
          disc(0, 0, radius, "#623640") +
          rows(Math.ceil((radius - 76) / 6), (i) => ring(76 + i * 6, "#361f32", 2)) +
          layer(
            "wind",
            around(12, () => box(-4, 116, 8, 11, cream, 3)) +
              layer(j ? "reply" : "call", disc(0, 0, 83, hue)) +
              disc(0, 0, 74, ink) +
              petals +
              disc(0, 0, 26, cream) +
              disc(0, 0, 16, ink),
          ),
      );
    }
    const dial = rows(14, (i) => {
      const pitch = line.events.find((e) => Math.floor((e.at * 14) / 16) === i)?.pitch;
      const h = pitch ? Math.min(96, 24 + Math.max(0, pitch - 55) * 2.4) : 10;
      return cell(Math.floor((i * 8) / 14), box(330 + 14 * i, 236 - h / 2, 9, h, h > 66 ? coral : h > 33 ? gold : mint, 4));
    });
    const shell =
      box(0, 11, 850, 492, ink, 42) +
      box(0, 0, 850, 490, cream, 42) +
      box(12, 12, 826, 466, ink, 35) +
      box(24, 24, 802, 368, "#ffe490", 27) +
      box(43, 43, 764, 51, ink, 13) +
      '<text x="116" y="80" font-size="36" font-family="Georgia,serif" font-style="italic" fill="#fff6db">Tape</text>' +
      '<text data-label="" x="426" y="80" font-size="33" fill="#fff6db"></text>' +
      text(747, 80, "4/4", mint, 35) +
      [coral, pink, plum, "#233aca", "#005653", mint].map((c, i) => box(24, 146 + 29 * i, 802, 29.3, c, 0)).join("") +
      box(86, 166, 678, 139, ink, 62) +
      dial +
      rows(2, spool) +
      '<path d="M175 484L214 400H636L675 484Z" fill="#303e53"/>' +
      rows(2, (i) => at(i ? 797 : 53, 441, disc(0, 0, 18, cream) + disc(0, 0, 12, ink) + box(-8, -2, 16, 4, cream, 1))) +
      rows(8, (i) =>
        cell(i, at(246 + 49 * i + (i >= 4 ? 15 : 0), 439, box(-19, -18, 38, 36, ink, 8) + text(0, 10, i + 1, cream, 27))),
      );
    const strip = tracks
      .map((cells, j) =>
        at(
          0,
          301 + 39 * j,
          text(101, 8, j ? "Reply" : "Call", j ? pink : mint, 22) +
            cells
              .map((on, i) =>
                cell(
                  i,
                  at(
                    165 + 52 * i + (i >= 4 ? 12 : 0),
                    0,
                    box(-22, -16, 44, 32, on ? (j ? pink : mint) : navy, 7) +
                      (on ? disc(0, 0, 10, ink) + disc(0, 0, 4, j ? pink : mint) : disc(0, 0, 3, "#a5b7cf")),
                  ),
                ),
              )
              .join(""),
        ),
      )
      .join("");
    return box(0, 0, 640, 360, plum, 0) + at(320, 139, layer("seat", at(-425, -245, shell))) + strip;
  }

  /** @param {TurnLine} line */
  function duet(line) {
    return (
      box(0, 0, 640, 360, plum, 0) +
      rows(2, (j) => {
        const color = j ? gold : mint;
        const events = j ? line.events : line.call.flatMap((pitch, i) => (pitch == null ? [] : [{ at: i * 2, pitch }]));
        // One bead per sixteenth keeps a chord or flam legible on phones.
        const beats = new Map(events.map((e) => [Math.floor(e.at), e]));
        const marks = [...beats.values()]
          .map(({ pitch, at: step }) => {
            const a = (Math.floor(step) * Math.PI) / 8;
            return at(
              102 * Math.sin(a),
              -102 * Math.cos(a),
              cell(Math.floor(step / 2), disc(0, 0, 17, color) + text(0, 6, note(pitch), ink, 18)),
            );
          })
          .join("");
        return at(
          j ? 472 : 168,
          148,
          disc(0, 5, 142, ink) +
            disc(0, 0, 138, color) +
            disc(0, 0, 134, ink) +
            rows(12, (i) => ring(128 - i * 5, slate, 1)) +
            disc(0, 0, 54, color) +
            text(0, 7, j ? "Reply" : "Call", ink, 23) +
            layer("wind", disc(0, -36, 7, ink)) +
            marks,
        );
      })
    );
  }

  // Which change survives? has seven beats. Here eight positions mark the
  // current loop's eighth notes, with distinct call and answer onsets.
  /** @param {TurnLine | undefined} line */
  function orbit(line) {
    const rim = around(56, (i) => box(-6, 253, 12, 18 + 12 * (i % 4), [mint, pink, gold, cream][Math.floor(i / 14)], 6));
    const petals = around(
      14,
      (i) =>
        `<ellipse cx="0" cy="-52" rx="23" ry="54" fill="${[coral, gold, cream, mint, pink, "#d1f96b", cream][i % 7]}"/>`,
    );
    const track = rows(8, (i) => {
      const a = (i * Math.PI) / 4;
      const x = 179 * Math.sin(a),
        y = -179 * Math.cos(a);
      return (
        cell(i, at(x, y, disc(0, 0, 38, navy) + text(0, 12, i + 1, cream, 36))) +
        at(
          0.68 * x,
          0.68 * y,
          (line?.call[i] != null ? disc(-10, 0, 8, mint) : "") +
            (line?.events.some((e) => Math.floor(e.at / 2) === i) ? disc(10, 0, 8, pink) : ""),
        )
      );
    });
    return (
      box(0, 0, 640, 360, plum, 0) +
      at(
        320,
        158,
        `<g transform="scale(.50)">
      ${
        disc(0, 0, 248, cream) +
        disc(0, 0, 241, ink) +
        layer("rays", rim) +
        ring(222, mint, 6) +
        track +
        layer("flower", petals) +
        disc(0, 0, 64, ink) +
        layer("needle", box(-4, -246, 8, 31, cream, 3))
      }
      <text data-pitch="" fill="${cream}" y="17" font-size="48"></text></g>`,
      )
    );
  }

  /** @type {{events:TurnLine["events"],call:TurnLine["call"],index:number,playing:boolean,queued:boolean,bars:number}|undefined} */
  let scene;
  /** @type {TurnLine["events"]} */
  const noEvents = [];
  /** @type {Element[]} */
  let layers = [];
  /** @type {Element[][]} */
  let cells = [];
  let lastStep = -1,
    lastPitch = "",
    lastFrame = -1;
  /** @param {number} bars @param {number} index @param {TurnLine|undefined} line
   * @param {boolean} playing @param {boolean} queued @param {number} progress */
  function draw(bars, index, line, playing, queued, progress) {
    const events = line?.events ?? noEvents;
    if (
      !scene ||
      scene.events !== events ||
      scene.playing !== playing ||
      scene.queued !== queued ||
      scene.index !== index ||
      scene.bars !== bars
    ) {
      scene = { events, call: line?.call ?? [], index, playing, queued, bars };
      const duetMode = line?.direction === "Trading places" && playing && (bars === 2 || index === 2);
      const breakdown = line && bars === 4 && !duetMode;
      const caption =
        box(153, 309, 334, 45, ink, 22) + '<text data-label="" x="320" y="340" font-size="26" fill="#fff6db"></text>';
      if (breakdown) stage.innerHTML = revision(line, index);
      else if (line && bars === 1) stage.innerHTML = fill(line) + caption;
      else if (duetMode && line) stage.innerHTML = duet(line) + caption;
      else stage.innerHTML = orbit(line) + caption;
      layers = [...stage.querySelectorAll("[data-layer]")];
      cells = Array.from({ length: 8 }, (_, i) => [...stage.querySelectorAll('[data-step="' + i + '"]')]);
      lastStep = lastFrame = -1;
      lastPitch = "";
    }
    move(progress);
  }
  /** @param {number} progress */
  function move(progress) {
    if (!scene) return;
    const { index, playing, queued, bars, events, call } = scene;
    const step = Math.min(7, Math.floor(progress * 8));
    const frame = Math.floor(progress * 64);
    if (frame === lastFrame) return;
    lastFrame = frame;
    if (lastStep !== step) {
      cells[lastStep]?.forEach((node) => node.classList.remove("lit"));
      cells[step].forEach((node) => node.classList.add("lit"));
      lastStep = step;
      const label = stage.querySelector("[data-label]");
      const remaining = 4 - Math.floor(step / 2);
      if (label) {
        if (queued) label.textContent = "Queued";
        else if (!playing) label.textContent = remaining === 1 ? "In 1 beat" : "In " + remaining + " beats";
        else label.textContent = bars === 1 ? "Fill" : "Bar " + (index + 1) + " of " + bars;
      }
    }
    const event = events.findLast((e) => e.at <= progress * 16 && e.at >= 2 * step);
    const pitch = playing && event ? note(event.pitch) : "·";
    if (lastPitch !== pitch) {
      const center = stage.querySelector("[data-pitch]");
      if (center) center.textContent = pitch;
      lastPitch = pitch;
    }
    const t = still.matches ? 0 : 2 * (index + progress);
    const phase = t % 2;
    const pulse = still.matches ? 0 : Math.exp(-8 * (phase % 0.5));
    const flip = still.matches || !playing ? 0 : Math.max(0, 1 - phase / 0.34) ** 3;
    const seat =
      still.matches || !playing || phase >= 0.56 ? 0 : Math.sin((Math.PI * phase) / 0.56) * Math.exp((-3 * phase) / 0.56);
    const zoom = 0.626 * (1 + 0.026 * pulse);
    for (const group of layers) {
      switch (group.getAttribute("data-layer")) {
        case "rays":
          group.setAttribute("transform", `rotate(${t * 13})`);
          break;
        case "flower":
          group.setAttribute("transform", `rotate(${-29 * t}) scale(${1 + 0.09 * pulse})`);
          break;
        case "needle":
          group.setAttribute("transform", `rotate(${still.matches ? 0 : progress * 360})`);
          break;
        case "wind":
          group.setAttribute("transform", `rotate(${t * 120})`);
          break;
        case "fly":
          group.setAttribute(
            "transform",
            `rotate(${2 * Math.sin((t * Math.PI) / 2) + 8 * flip}) scale(${zoom * (1 - 0.35 * flip)} ${zoom * (1 - 0.86 * flip)})`,
          );
          break;
        case "seat":
          group.setAttribute("transform", `rotate(${3 * seat}) scale(${0.528 * (1 - 0.16 * seat)})`);
          break;
        case "reply":
        case "call": {
          const hit = group.getAttribute("data-layer") === "reply" ? event : call[step] != null;
          const delay = group.getAttribute("data-layer") === "reply" && event ? phase - event.at / 8 : phase % 0.25;
          const beat = hit && playing && !still.matches ? Math.exp(-9 * delay) : 0;
          group.setAttribute("transform", `scale(${1 + 0.07 * beat})`);
        }
      }
    }
  }
  return { draw, move };
}
