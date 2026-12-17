import "../hosting/runtime.cjs";
// Count the choices that remain distinct after the player fits them to two chords.
// Run from the project root after building the catalog and Free Play.
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { candidates, expand } from "../cloudflare/figure.mjs";
import { cases } from "./figure-study.mjs";

const { input } = cases.find(item => item.id === "echo");
const { call, song: { tonic, mode, harmony } } = input;
const page = readFileSync("rehearsals/freeplay.html", "utf8");
const score = JSON.parse(page.split('<script type="application/json" id="data">')[1].split("</script>")[0]);
const scripts = ["harmony", "drop"].map(name => readFileSync("score/web/song-" + name + ".js", "utf8"));
const { phrase } = runInNewContext(scripts.join("\n") + "\nsongDrop");

const shift = score.tonics.indexOf(tonic) - score.tonics.indexOf("Fs");
const [bar, next] = score.progressions[harmony].slice(0, 2).map(symbol => {
  const { root, notes } = score.modes[mode][symbol];
  return { voicing: { root: root + shift, notes: notes.map(n => n + shift) } };
});
bar.scale = score.scales[mode].map(n => 66 + shift + n);
// The three lead attacks in this fixture use the first, third and second chord tones.
bar.call = Array(8).fill(null);
call.forEach((slot, i) => { bar.call[slot] = bar.voicing.notes[[0, 2, 1][i]]; });
const fixed = { transition: "Echo", articulation: "Slide", rhythm: "Syncopated" };
const shapes = new Set(), pitches = new Set(), perRequest = {};
for (let seed = 0; seed < 65536; seed++) {
  const choices = candidates({ call, song: { seed } }, {}).phrase;
  const lines = new Set();
  for (const shape of choices) {
    const plan = expand({ ...fixed, phrase: shape });
    const line = phrase(plan, seed, bar, next).map(note => note.pitch).join(",");
    shapes.add(shape);
    pitches.add(line);
    lines.add(line);
  }
  perRequest[lines.size] = (perRequest[lines.size] ?? 0) + 1;
}
console.log(JSON.stringify({ call, tonic, mode, harmony, ...fixed, shapes: shapes.size, pitches: pitches.size, perRequest }));
