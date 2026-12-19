import assert from "node:assert/strict";
import test from "node:test";
import { compactPage } from "./pages.mjs";

test("Only inline styles and executable code change in a portable lesson", async () => {
  const score = String.raw`<script type="application/json">{"label":"\u003c/script>","midi":[60, 64]}</script>`;
  const lesson = `<main>🎵 <pre> play( 1 )\n    &lt;script&gt;</pre><a href="index.html">Back</a> home</main>`;
  const bank = '<script data-bank src="sounds/123.js"></script>';
  const css = "<style>p { color: red; } .cue { color: gold; } p { color: green; }</style>";
  const js = '<script type="module">// Local event\n const note = await next("A  B"); play(note);</script>';
  const result = await compactPage(css + lesson + score + bank + js);
  assert.ok(result.includes(lesson + score + bank));
  assert.ok(result.startsWith("<style>p{color:red}.cue{color:gold}p{color:green}</style>"));
  assert.ok(result.endsWith('<script type="module">const note=await next("A  B");play(note);</script>'));
});

test("Broken scripts stop packaging before the release inventory is sealed", async () => {
  await assert.rejects(compactPage("<script>const note = ;</script>"), /unexpected token/i);
  await assert.rejects(compactPage("<style>p { color: red }"), /Missing closing/);
});
