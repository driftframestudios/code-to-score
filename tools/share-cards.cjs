/* Render the public artwork from the studio's own cameras. See docs/delivery.md. */
const { readFileSync, mkdirSync } = require("node:fs");
const { chromium } = require("../rehearsals/node_modules/playwright");
const { resolve } = require("node:path");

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

const frame = `<!doctype html><meta charset="utf-8"><style>
* {box-sizing:border-box}
body {margin:0; color:#fff5da; padding:62px; font:800 35px/1 "Avenir Next",system-ui;
 background:linear-gradient(#ffffff18 1px,transparent 1px),linear-gradient(90deg,#ffffff18 1px,transparent 1px),#2440ca;
 background-size:38px 38px}
header,footer {display:flex;align-items:center;gap:18px}
header i {width:24px;height:24px;border-radius:100%;background:#ff714b;margin:0 34px 26px 0;
 box-shadow:26px 0 #ffca48,0 26px #57e3c8,26px 26px #b59aff}
h1 {margin:0;width:446px;height:344px;display:flex;align-items:center;line-height:1;font-size:94px;
 letter-spacing:-.025em;font-weight:800;text-wrap:balance}
section {position:absolute;right:54px;top:75px;width:584px;transform:rotate(-6deg);
 border-radius:26px;background:var(--accent);padding:12px;border:7px solid #11182f;box-shadow:0 15px #11182f}
section svg {display:block;width:100%;border-radius:12px}
footer {height:100px;padding:16px 26px;margin-top:20px;background:#11182f;border-radius:20px;
 gap:12px;justify-content:space-between}
footer strong {display:inline-block;color:var(--accent);font:800 30px "Avenir Next",system-ui;white-space:nowrap}
footer i {width:43px;height:43px;border-radius:8px;background:#2b3c60}
footer .hit {background:var(--accent);border-radius:50%}
footer b {display:flex;gap:11px}
footer span {font:700 28px Menlo,monospace}
</style>
<header><i></i>Code to Score</header><h1></h1><section></section>
<footer><strong>Driftframe Studios</strong><span></span><b></b></footer>`;

async function render() {
  const html = readFileSync(process.argv[2] || "rehearsals/index.html", "utf8");
  const { rooms } = JSON.parse(
    html.split('<script type="application/json" id="data">')[1].split("</script>")[0],
  );
  rooms.tour = ["Studio tour"];
  const browser = await chromium.launch({ channel: "chromium" });
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
    await page.setContent(frame);
    await page.addScriptTag({ path: "score/web/pilot-art.js" });
    const folder = resolve("score/web/identity/cards");
    mkdirSync(folder, { recursive: true });
    for (const [i, [slug, [title]]] of Object.entries(rooms).entries()) {
      if (!Object.hasOwn(camera, slug)) throw Error("Choose a camera for " + slug);
      await page.evaluate(
        ({ title, i, view, slug }) => {
          const q = (s) => document.querySelector(s);
          const color = ["#57e3c8", "#ffca48", "#b59aff", "#ff714b"][i % 4];
          document.body.style.setProperty("--accent", color);
          const heading = q("h1");
          heading.textContent = title;
          for (let f = 100; f >= 56; f -= 2) {
            heading.style.fontSize = f + "px";
            if (heading.scrollHeight <= 344 && heading.scrollWidth <= 446) break;
          }
          if (heading.scrollHeight > 344 || heading.scrollWidth > 446) throw Error("Check title " + title);
          const scale = [66, 70, 73, 77, 75, 68, 70, 73];
          const phrase =
            slug === "seven" ? [0, 3, 5] : ["window-seat", "freeplay"].includes(slug) ? [0, 3, 6] : null;
          const notes = scale.map((_, k) => {
            const play = phrase ? phrase.includes(k) : (k + i) % 3 !== 1;
            return play ? scale[(k + i) % 8] : null;
          });
          q("section").innerHTML = pilotArt(view, notes, notes.findLastIndex(Boolean), true, i);
          q("footer span").textContent = "hits = " + notes.filter(Boolean).length;
          q("footer b").innerHTML = notes
            .slice(0, slug === "seven" ? 7 : 8)
            .map((n) => (n ? '<i class="hit"></i>' : "<i></i>"))
            .join("");
        },
        { title, i, view: camera[slug], slug },
      );
      await page.screenshot({ path: resolve(folder, slug + ".png") });
    }
  } finally {
    await browser.close();
  }
}
render().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
