import "../hosting/runtime.cjs";
// At the project root, run uv run --locked node tools/pitch-study.mjs.
// Add --compare to check Explore against a checkout with the v0.4.0 tag.
// Use --keys to exercise all twelve tonics on imported loops.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

const { tapes, pads } = JSON.parse(
  execFileSync("python", [
    "-B",
    "-c",
    `
import json
from score.second_wind_score import catalog
from score.freeplay import CHORDS, MIX_HARMONIES
from score.gallery import voicings

tapes = [[t["key"] + "/" + s["name"], t["bar"], t["chords"][s["bar"]:s["bar"] + s["n"]]]
         for t in catalog() for s in t["sections"]]
pads = [[mode + "/" + name, 2, [voices[k] for k in symbols]]
        for mode, voices in voicings(CHORDS).items() for name, symbols in MIX_HARMONIES.items()]
print(json.dumps(dict(tapes=tapes, pads=pads)))
`,
  ]),
);

const library = process.argv.includes("--keys")
  ? pads.flatMap(([name, bar, chords]) =>
      Array.from({ length: 12 }, (_, i) => [
        name + "/" + i,
        bar,
        chords.map(({ root, notes }) => ({ root: root + i - 6, notes: notes.map((n) => n + i - 6) })),
      ]),
    )
  : [...tapes, ...pads];

// Give each attack one impulse. Read the scheduled frame and stereo gains
// from the real mixer without storing the rest of the empty audio buffer.
function sampler(src) {
  let hits;
  class AudioBuffer {
    constructor({ length }) {
      this.length = length;
    }
    getChannelData(c) {
      return new Proxy(
        {},
        {
          get: () => 0,
          set(_, at, gain) {
            if (gain) Object.assign(hits.at(-1), { frame: Number(at), [c ? "r" : "l"]: gain });
            return true;
          },
        },
      );
    }
  }
  const render = runInNewContext(src + "\nsongColors", { AudioBuffer });
  return (shape, color, style) => {
    hits = [];
    const plan = { scope: "Reply", groove: "House", lead: "Silk", contour: "rise", echo: 0, seed: 42, color };
    if (style) plan.fit = { style, target: "written" };
    render([{ length: Math.round(shape.bar * shape.bars * 48000) }], shape, plan, (key) => {
      const [lead, note] = key.split("-");
      hits.push({ lead, note: Number(note) });
      return [1, 0];
    });
    return hits;
  };
}

const render = sampler(
  ["harmony", "colors"].map((name) => readFileSync("score/web/song-" + name + ".js", "utf8")).join("\n"),
);
const baseline = process.argv.includes("--compare")
  ? sampler(execFileSync("git", ["show", "v0.4.0:score/web/song-colors.js"], { encoding: "utf8" }))
  : null;
const opposed = { 3: 4, 4: 3, 10: 11, 11: 10 };
const stats = () => ({ attacks: 0, bars: 0, clashes: 0, clashBars: 0, nonChord: 0, motion: {} });
const totals = { free: stats(), close: stats(), passing: stats() };
const grid = (hits) => hits.map(({ note, ...onset }) => onset);
let firstPassing;
for (const [name, bar, chords] of library)
  for (const color of ["major", "minor", "suspended"]) {
    const shape = { bar, bars: chords.length, chords, call: [0, 3, 6] };
    const free = render(shape, color);
    if (baseline) assert.deepEqual(free, baseline(shape, color));
    const takes = { free, close: render(shape, color, "close"), passing: render(shape, color, "passing") };
    for (const hits of [takes.close, takes.passing]) assert.deepEqual(grid(hits), grid(free));
    for (const [i, { root, notes }] of chords.entries()) {
      const degree = (n) => (n - root + 120) % 12;
      const pcs = new Set([root, ...notes].map(degree));
      const inBar = (h) => Math.floor(h.frame / (bar * 48000)) === i;
      const pitches = (hits) => hits.filter(inBar).map((h) => h.note);
      const slots = free.filter(inBar).map((h) => Math.round(8 * (h.frame / (bar * 48000) - i)));
      const proposal = pitches(free);
      assert(proposal.length);
      for (const [style, t] of Object.entries(totals)) {
        t.bars++;
        const take = pitches(takes[style]);
        const outside = take.map(degree).filter((pc) => !pcs.has(pc));
        if (style === "close") assert.equal(outside.length, 0);
        if (style === "passing") assert(outside.length <= 1);
        const conflicts = take.filter((n) => pcs.has(opposed[degree(n)])).length;
        t.clashes += conflicts;
        if (conflicts) t.clashBars++;
        for (const [j, n] of take.entries()) {
          t.attacks++;
          const diff = Math.abs(n - proposal[j]);
          t.motion[diff] = (t.motion[diff] || 0) + 1;
          if (j) assert.equal(Math.sign(take[j] - take[j - 1]), Math.sign(proposal[j] - proposal[j - 1]));
          if (pcs.has(degree(n))) continue;
          t.nonChord++;
          if (style === "passing") {
            assert(j > 0 && j + 1 < take.length);
            assert.equal(slots[j] % 2, 1);
            assert(slots[j + 1] - slots[j] <= 2);
            assert([1, 2].includes(Math.abs(take[j + 1] - n)));
            assert.equal(n, proposal[j]);
            firstPassing ??= {
              name,
              bar: i + 1,
              color,
              root,
              notes,
              slots,
              proposal,
              close: pitches(takes.close),
              passing: take,
            };
          }
        }
      }
    }
  }
console.log(JSON.stringify({ compared: !!baseline, totals, firstPassing }, null, 2));
