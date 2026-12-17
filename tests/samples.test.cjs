require("../hosting/runtime.cjs");
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");
const { deflateSync } = require("node:zlib");

test("Free Play and a portable JSON score play the same signed little-endian samples", async () => {
  const scripts = ["samples", "transport"].map(name =>
    readFileSync(require.resolve("../score/web/" + name + ".js"), "utf8")
  );
  const { readSamples, samplesFor } = runInNewContext(
    scripts.join("\n") + "\n;({readSamples, samplesFor})",
    { atob, Blob, DecompressionStream, Response },
  );
  // compact.planes stores the third differences, low byte plane first.
  const words = [-32768, -1, 0, 1, 32767];
  const planes = Buffer.from([0, 255, 3, 254, 253, 128, 127, 128, 127, 127]);
  const packed = JSON.stringify([[["lead", 1, 10]], deflateSync(planes).toString("base64")]);
  const clips = await readSamples(packed, { lead: 10 });
  const read = samplesFor({ bank: Object.fromEntries(clips) });
  const bytes = Buffer.alloc(10);
  words.forEach((word, i) => bytes.writeInt16LE(word, 2 * i));
  const standalone = samplesFor({ bank: { lead: bytes.toString("base64") } });
  assert.deepEqual([...read("lead")], words.map(n => Math.fround(n / 32767)));
  assert.deepEqual(read("lead"), standalone("lead"));
  await assert.rejects(readSamples(packed, { lead: 12 }), /instrument bank/);
});
