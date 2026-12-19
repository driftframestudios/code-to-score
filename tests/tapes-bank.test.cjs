require("../hosting/runtime.cjs");
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");
const { deflateSync } = require("node:zlib");

test("Stop cancels an unfinished tape. Replay and the portable player mix the same stereo notes.", async () => {
  const source = ["rice", "tape-tones", "tapes-bank"].map(name =>
    readFileSync(require.resolve("../score/web/" + name + ".js"), "utf8")
  ).join("\n");
  const globals = { atob, Blob, DecompressionStream, Response, clearTimeout, setTimeout, performance };
  const score = {
    key: "pulse", rate: 48000, bars: 1, bar: 4 / 48000, sections: [{bar: 0, n: 1}],
    harmonics: [], leads: {}, kicks: [], voices: [[0, 2, 1, true]],
    pitched: "UjGEANcA", // Empty R1 stream. This tape only has percussion.
    samples: deflateSync(Buffer.from([127, -127])).toString("base64"),
    rows: [[[1, 0, 1, 0.5]]], fx: {delays: [], fade: [0], duck: 0},
  };
  const tape = {key: score.key, bankUrl: "wind-pulse.js?v=1234567890abcdef12345678", workerUrl: "tapes-worker.js?v=" + "a".repeat(24)};
  const document = {
    createElement: () => ({dataset: {wind: JSON.stringify(score)}, remove() {}}),
    head: {append: script => script.onload()},
  };
  class AudioBuffer {
    constructor({length}) { this.channels = [new Float32Array(length), new Float32Array(length)]; }
    getChannelData(i) { return this.channels[i]; }
  }
  let starts = 0, stops = 0;
  class Worker {
    constructor() {
      starts++;
      const self = {postMessage: (data, options) => this.onmessage?.({data: structuredClone(data, options)})};
      runInNewContext(source, {...globals, self});
      this.postMessage = data => self.onmessage({data: structuredClone(data)});
    }
    terminate() { stops++; }
  }
  const location = {protocol: "https:"};
  const bank = runInNewContext(source + "\ntapesBank", {...globals, window: globals, document, location, Worker, AudioBuffer});
  const desk = await bank.load(tape);
  const first = new AbortController();
  const pending = desk.section(0, "silk", 1, first.signal);
  first.abort();
  await assert.rejects(pending, {name: "AbortError"});
  assert.equal(stops, 1);
  const play = async player => (await player.section(0, "silk", 1, new AbortController().signal))[0].channels;
  const channels = await play(desk);
  assert.deepEqual(channels.map(samples => [...samples]), [[0, 1, -1, 0], [0, 0.5, -0.5, 0]]);
  assert.equal(starts, 2);
  assert.equal(stops, 1); // A failed worker would silently fall back to portable mixing.
  location.protocol = "file:";
  assert.deepEqual(await play(await bank.load(tape)), channels);
  assert.equal(starts, 2);
});
