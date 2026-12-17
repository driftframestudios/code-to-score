import "../hosting/runtime.cjs";
import assert from "node:assert/strict";
import test from "node:test";
import catalog from "./catalog.json" with { type: "json" };
import { plan } from "./music.mjs";

test("The musician keeps the lead sound and leaves the reply a free eighth", async () => {
  const request = { brief: "Rise", palette: "Halo", call: [0, 3, 6] };
  const play = plan("/compose", request);
  request.call.push(7);
  const choice = { harmony: "Sunrise", direction: "up", groove: "House", reply: "Offbeats" };
  const mix = await play(async (_, evidence) => {
    assert.deepEqual(evidence.replies.Offbeats, [1, 5, 7]);
    return choice;
  });
  assert.deepEqual(mix, { ...choice, palette: "Halo" });
  assert.throws(() => plan("/compose", { ...request, call: [0, 1, 2, 3, 4, 5, 6, 7] }), TypeError);
});

test("A traded reply fits the last two bars and uses the selected pads", async () => {
  const call = {
    key: "D",
    mode: "trade",
    register: "middle",
    density: "same",
    rhythm: "late",
    start: 3,
    bars: 2,
    call: [
      [0, 2],
      [15, 4],
    ],
    intent: "Mirror",
  };
  const result = await plan(
    "/duet",
    call,
  )(async (_, evidence, options) => {
    assert.deepEqual(evidence.call, call.call);
    assert.ok(options.shape.includes("mirror"));
    return { shape: "mirror" };
  });
  assert.deepEqual(result, { shape: "mirror" });
  assert.throws(() => plan("/duet", { ...call, start: 4 }), TypeError);
  assert.throws(() => plan("/duet", { ...call, call: [[0, 5]] }), TypeError);
});

test("Sections return in bar order and a locked track stays out of the request", async () => {
  const request = {
    direction: "Quiet ending",
    start: 1,
    end: 8,
    parts: ["Bass", "Answer"],
    locks: ["Guitar"],
    chords: [...catalog.arrange.chords, ...catalog.arrange.chords],
    intent: "Thin out",
    reference: "window-57",
  };
  const track = await plan(
    "/arrange",
    request,
  )(async (_, evidence, forms) => {
    assert.deepEqual(evidence.locks, ["Guitar"]);
    assert.deepEqual(forms.D, ["space", "drift"]);
    return { D: "drift", B: "groove", A: "lift", C: "space" };
  });
  assert.deepEqual(track, ["lift", "groove", "space", "drift"]);
  assert.throws(() => plan("/arrange", { ...request, locks: ["Bass"] }), TypeError);
  assert.throws(() => plan("/arrange", { ...request, parts: ["Bass"] }), TypeError);
});

test("A stale source digest invalidates the selection before inference", async () => {
  const { scope, sources } = catalog.voicing;
  const request = {
    scope,
    revision: 3,
    chord: "D♯m7",
    register: "leap",
    pin: "score-cloud/v1",
    sources: { turn: sources.turn.digest },
  };
  await plan(
    "/voicing",
    request,
  )(async (_, evidence, options) => {
    assert.deepEqual(evidence.second, [66, 70, 73, 87]);
    assert.deepEqual(evidence.choices, { turn: sources.turn.path });
    assert.deepEqual(options.source, ["turn"]);
    return { source: "turn" };
  });
  assert.throws(
    () => plan("/voicing", { ...request, sources: { ...request.sources, rise: "old" } }),
    TypeError,
  );
});

test("Withdrawing the pickup changes the offered bars, recording and missing attacks together", async () => {
  const choose = async (_, evidence, options) => {
    assert.deepEqual(
      evidence.choices.map((c) => c.bar),
      options.source_bar,
    );
    return { source_bar: options.source_bar[0] };
  };
  const full = await plan("/compare", { omit: false })(choose);
  const trimmed = await plan("/compare", { omit: true })(choose);
  assert.equal(full.takes[1].chosen, 57);
  assert.deepEqual(trimmed.takes[1].sources, [49]);
  assert.deepEqual(trimmed.takes[1].missing, [2, 5, 7]);
  assert.equal(trimmed.clips[2], catalog.compare.sources[49].clip);
  assert.notEqual(trimmed.clips[2], full.clips[2]);
  assert.deepEqual(trimmed.clips.slice(0, 2), full.clips.slice(0, 2));
  assert.throws(() => plan("/compare", { omit: "false" }), TypeError);
});
