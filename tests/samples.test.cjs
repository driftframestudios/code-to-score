require("../hosting/runtime.cjs");
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");

test("Free Play and a portable JSON score play the same signed little-endian samples", async () => {
  const scripts = ["rice", "samples", "transport"].map(name =>
    readFileSync(require.resolve("../score/web/" + name + ".js"), "utf8")
  );
  const { readSamples, samplesFor } = runInNewContext(
    scripts.join("\n") + "\n;({readSamples, samplesFor})",
    { atob, Blob, DecompressionStream, Response },
  );
  // A short partial block from encode_pcm. Reuse the browser's compatibility path.
  const words = [-6, -1, 0, 1, 5];
  const body = "UjEAIwAAaALw/////////////////////////////////////////+IgvjM=";
  const packed = JSON.stringify([[["lead", 1, 10]], body]);
  await assert.rejects(readSamples(packed.replace("vjM=", "vgM=")), /instrument bank/);
  await assert.rejects(readSamples(packed.replace(body, body.slice(0, -4))), /instrument bank/);
  const clips = await readSamples(packed, { lead: 10 });
  const read = samplesFor({ bank: Object.fromEntries(clips) });
  const bytes = Buffer.alloc(10);
  words.forEach((word, i) => bytes.writeInt16LE(word, 2 * i));
  const standalone = samplesFor({ bank: { lead: bytes.toString("base64") } });
  assert.deepEqual([...read("lead")], words.map(n => Math.fround(n / 32767)));
  assert.deepEqual(read("lead"), standalone("lead"));
  await assert.rejects(readSamples(packed, { lead: 12 }), /instrument bank/);
});
