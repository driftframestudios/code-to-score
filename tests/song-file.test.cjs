require("../hosting/runtime.cjs");
// node --test tests/song-file.test.cjs
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");

// The offline player inlines this trusted script. File contents enter only as bytes.
const book = runInNewContext(
  readFileSync(require.resolve("../score/web/song-score.js"), "utf8") + "\nsongBook",
  {
    TextDecoder,
    songDrop: { styles: ["Undertow"] },
    URLSearchParams,
  },
);
const tape = { key: "static-bloom", bpm: 120, sections: [{ name: "Call", n: 4 }] };
const choices = {
  groove: ["House"],
  lead: ["Silk"],
  contour: ["rise"],
  transition: ["Roll", "Undertow"],
  accent: ["none"],
  color: ["major", "minor", "suspended"],
};
const loop = "call=03&palette=Silk";
test("New sections play before the pickup while older songs keep its ID", () => {
  const sections = [
    { name: "Hook", n: 8, bar: 0 },
    { name: "Pickup", n: 4, bar: 16 },
    { name: "Break", n: 8, bar: 8 },
  ];
  const song = book.start({ ...tape, sections }, [0, 3]);
  assert.deepEqual(Array.from(song.order, (id) => song.clips[id].section), [0, 2, 1]);
});

function saved() {
  const song = book.start(tape, [0, 3]);
  song.order.push(0);
  return song;
}
function desk() {
  const opened = [],
    errors = [];
  const source = { validate: (s) => s === loop };
  return {
    opened,
    errors,
    ...book.importer(
      [tape],
      choices,
      source,
      (s) => opened.push(s),
      (e) => errors.push(e),
    ),
  };
}
const file = (song) => new Blob([JSON.stringify(song)]);

test("Save → Open preserves repeats, musical settings and punctuation at the byte limit", async () => {
  const d = desk(),
    song = saved(),
    part = song.clips[0];
  part.name = 'Chorus "2": {E♭} 1.5';
  part.loop = loop;
  part.changes = [
    {
      groove: "House",
      lead: "Silk",
      contour: "rise",
      transition: "Straight",
      accent: "none",
      color: "major",
      scope: "Reply",
      seed: 65535,
      echo: 35,
    },
  ];
  song.levels[2].pan = -75;
  const bytes = new Blob(["\uFEFF", file(song)]);
  await d.load(new Blob([bytes, " ".repeat(256 * 1024 - bytes.size)]));
  assert.deepEqual(d.errors, []);
  assert.equal(JSON.stringify(d.opened[0]), JSON.stringify(song));
  assert.equal(book.at(d.opened[0], 0), book.at(d.opened[0], 1));
});

test("a saved drop keeps four ordered degrees and rejects incompatible entrances", async () => {
  const d = desk(), song = saved(), clip = song.clips[0];
  clip.transition = "Undertow";
  const figure = { lead: "Silk", bars: 4, degrees: "8533" };
  clip.figure = figure;
  await d.load(file(song));
  assert.equal(d.opened[0].clips[0].figure.degrees, "8533");
  for (const patch of [{degrees:"8539"}, {degrees:8533}, {bars:3}, {lead:"Other"}, {extra:1}]) {
    clip.figure = {...figure, ...patch};
    await d.load(file(song));
  }
  clip.figure = figure;
  clip.transition = "Roll";
  await d.load(file(song));
  assert.equal(d.opened.length, 1);
  assert.equal(d.errors.length, 6);
});

test("Refuse oversize before reading and reject damaged or ambiguous text before opening", async () => {
  const d = desk(),
    text = JSON.stringify(saved());
  let reads = 0;
  await d.load({
    size: 256 * 1024 + 1,
    arrayBuffer() {
      reads++;
    },
  });
  assert.equal(reads, 0);
  assert.match(d.errors[0], /256 KiB/);
  const broken = Buffer.from(text);
  broken[broken.indexOf("Call")] = 0xff;
  for (const input of [
    broken,
    text.slice(0, -1),
    text.replace('"bars":4', '"\\u0062ars":1,"bars":4'),
    text.replace('"bpm":120', '"bpm":120.0000000000000001'),
  ]) {
    await d.load(new Blob([input]));
  }
  assert.equal(d.errors.length, 5);
  assert.deepEqual(d.opened, []);
});

test("A bad reference, loop, mixer setting or section rejects the entire song", async () => {
  const d = desk();
  for (const edit of [
    (s) => s.order.push(1),
    (s) => (s.clips[2] = book.clip("Unused", 0, 4, [0])),
    (s) => (s.clips[0].name = "Call\u202e"),
    (s) => (s.clips[0].bars = 17),
    (s) => (s.clips[0].loop = loop + "&brief=private"),
    (s) => Object.assign(s.clips[0], { loop, call: [0, 2] }),
    (s) => (s.clips[0].changes = [{ scope: "Drums" }]),
    (s) => (s.levels[4].gain = 126),
    (s) => (s.levels[4].extra = true),
  ]) {
    const song = saved();
    edit(song);
    await d.load(file(song));
    assert.equal(d.opened.length, 0, edit.toString());
  }
  await d.load(file(saved()));
  assert.equal(d.opened.length, 1);
});

test("Only the latest file can open or report a problem. An edit retires a pending file", async () => {
  const d = desk();
  for (const cancel of [false, true]) {
    const delayed = Promise.withResolvers();
    const old = d.load({ size: 100, arrayBuffer: () => delayed.promise });
    if (cancel) d.cancel();
    else await d.load(file(saved()));
    delayed.resolve(await file(saved()).arrayBuffer());
    await old;
    assert.equal(d.opened.length, 1);
  }
  const delayed = Promise.withResolvers();
  const late = d.load({ size: 100, arrayBuffer: () => delayed.promise });
  await d.load(file(saved()));
  delayed.reject(Error("file unavailable"));
  await late;
  assert.equal(d.opened.length, 2);
  assert.deepEqual(d.errors, []);
});

const take = {
  groove: "House", lead: "Silk", contour: "rise", color: "minor",
  transition: "Roll", accent: "none", seed: 17, echo: 24, scope: "Reply",
};

test("a kept reply follows the sounding band at the time of the edit, even after another backing edit", async () => {
  const song = saved(), part = song.clips[0], call = part.call;
  const original = book.harmony(part, { ...take, scope: "All" }, "passing");
  assert.equal(original.fit.target, "written");
  book.layer(part, original, call);
  assert.equal(book.harmony(part, take, "close").fit.target, "written");
  for (const scope of ["Backing", "Drums"]) {
    const plan = book.harmony(part, { ...take, scope, color: scope === "Backing" ? "major" : "suspended" }, "close");
    assert.equal(Object.hasOwn(plan, "fit"), false);
    book.layer(part, plan, call);
  }
  const reply = book.harmony(part, take, "close");
  assert.equal(reply.fit.target, "major");
  assert.equal(reply.color, "minor");
  assert.deepEqual({ ...book.harmony(part, reply, "free") }, take);
  book.layer(part, reply, call);
  book.layer(part, { ...take, scope: "Backing" }, call);
  assert.equal(part.changes[0].fit.target, "major");
  assert.equal(book.harmony(part, take, "close").fit.target, "minor");
  const d = desk();
  await d.load(file(song));
  assert.equal(JSON.stringify(d.opened[0]), JSON.stringify(song));
});

test("the song owns the pitch rule and rejects invalid, repeated or misplaced fields", async () => {
  const d = desk(), song = saved(), fit = { style: "passing", target: "written" };
  const change = { ...take, scope: "All", fit };
  for (const invalid of [
    { fit: null }, { fit: { style: "passing" } }, { fit: { ...fit, extra: 1 } },
    { fit: { ...fit, style: "free" } }, { fit: { ...fit, target: "minor" } },
    { scope: "Reply", fit: { ...fit, target: "unknown" } },
    { scope: "Drums" }, { scope: "Backing" },
  ]) {
    song.clips[0].changes = [{ ...change, ...invalid }];
    await d.load(file(song));
    assert.equal(d.opened.length, 0, JSON.stringify(invalid));
  }
  song.clips[0].changes = [change];
  const duplicate = JSON.stringify(song).replace('"style":', '"style":"close","style":');
  await d.load(new Blob([duplicate]));
  assert.equal(d.opened.length, 0);
  await d.load(file(song));
  assert.equal(d.opened.length, 1);
  const { seed, echo, scope, ...decision } = take;
  assert.equal(book.validDecision(decision, choices), true);
  assert.equal(book.validDecision({ ...decision, fit }, choices), false);
});

const harmony = runInNewContext(
  readFileSync(require.resolve("../score/web/song-harmony.js"), "utf8") + "\nsongHarmony",
);

test("Velvet Hours keeps the approach to the last note only when it resolves", () => {
  const source = [58, 62, 65, 69, 70];
  const chord = [34, 53, 56, 61, 65, 70];
  const fit = (style, slots = [1, 2, 4, 5, 7]) => Array.from(harmony.line(source, slots, chord, style));
  assert.deepEqual(fit("close"), [58, 61, 65, 68, 70]);
  assert.deepEqual(fit("passing"), [58, 61, 65, 69, 70]);
  assert.deepEqual(fit("passing", [0, 1, 3, 4, 7]), fit("close"));
  assert.deepEqual(source, [58, 62, 65, 69, 70]);
});

test("two nearby pitches stay distinct through a turn, even when both round to C", () => {
  const chord = [60, 64, 67];
  assert.deepEqual([59, 61].map((n) => harmony.nearest(n, chord)), [60, 60]);
  assert.deepEqual(Array.from(harmony.line([59, 61, 59], [1, 3, 5], chord, "close")), [60, 64, 60]);
});

test("the arrival follows the incoming band's third while a separate reply leaves the pickup intact", async () => {
  const renderer = runInNewContext(
    readFileSync(require.resolve("../score/web/song-audio.js"), "utf8") + "\nsongRenderer",
    { songBook: book, songHarmony: harmony, samplesFor: () => () => {} },
  );
  const major = { root: 42, notes: [54, 61, 65, 70] };
  const minor = { root: 39, notes: [54, 58, 61, 65] };
  // A two-section tape anchors the signal on the second section.
  async function arrival(from, to, midi) {
    const sections = [0, 1].map((bar) => ({ bar, name: "Beat", n: 1 }));
    const score = { ...tape, sections, bar: 2, chords: [to, from] };
    const song = book.start(score, [0, 3]);
    const destination = song.clips[0];
    destination.accent = "harbor";
    const bank = {
      section: () => [],
      signal: (kind, shift, speed, fit) => fit ? fit(midi + shift) : midi + shift,
    };
    const player = renderer({}, score, song, bank);
    const read = async () => (await player.render({ index: 1, next: 0, from: 0, to: 1 })).cue;
    const original = await read();
    book.layer(destination, book.harmony(destination, { ...take, scope: "All" }, "close"), [0, 3]);
    const tuned = await read();
    book.layer(destination, { ...take, scope: "Drums" }, [0, 3]);
    book.layer(destination, { ...take, scope: "Reply" }, [0, 3]);
    return [original, tuned, await read()];
  }
  assert.deepEqual(await arrival(major, minor, 70), [67, 66, 66]);
  assert.deepEqual(await arrival(minor, major, 66), [69, 70, 70]);
});

const drops = runInNewContext(
  readFileSync(require.resolve("../score/web/song-drop.js"), "utf8") + "\nsongDrop",
  { songHarmony: harmony },
);
test("a film lead uses the tape synth and loads only its studio layers", () => {
  const instruments = runInNewContext(
    readFileSync(require.resolve("../score/web/song-audio.js"), "utf8") + "\nsongInstruments",
    { songBook: book, songDrop: drops },
  );
  const song = book.start(tape, [0, 3]);
  const clip = song.clips[0];
  clip.transition = "Double tide";
  clip.figure = { lead: "Chime", bars: 2, degrees: "8533" };
  const studio = { song: { palettes: ["Halo", "Silk"] } };
  const play = instruments(studio, song, [{index: 0, next: 0, from: 0, to: 4}]);
  assert.equal(play.needsTape, true);
  assert.deepEqual([...play.families].sort(), ["Halo", "Silk", "rhythm"]);
});

// C Sunrise, bar three. The bass is A and the fourth bar starts on F.
const bar = {
  voicing: { root: 33, notes: [57, 60, 64, 67] },
  scale: [60, 62, 64, 65, 67, 69, 71],
  call: [60, null, null, 64, null, null, 67, null],
  answer: [null, null, null, null, null, null, null, 64],
  stems: [[], [], [], [[0]], [[1]]],
};
const following = { voicing: { root: 29, notes: [60, 64, 65, 69] } };
const idea = {
  transition: "Rewind", rhythm: "Rush", articulation: "Staccato", lead: "Silk",
  a: "2", b: "4", c: "5", d: "2", accent: "none",
};

test("a passing F resolves directly to G, even with a staccato repeat available", () => {
  const notes = drops.phrase(idea, 33561, bar, following);
  assert.deepEqual(Array.from(notes, e => [e.at, e.pitch]), [[1, 60], [2, 65], [4, 67], [8, 60], [14, 60]]);
  const changed = drops.phrase(idea, 33561, bar, { voicing: { root: 37, notes: [61, 64, 68, 71] } });
  assert.deepEqual(changed.slice(0, -1), notes.slice(0, -1));
  assert.equal(changed.at(-1).pitch, 59); // Equal distance from B and C♯. Take B.
});

test("the model writes notes within the same effect and the seed reproduces the take", () => {
  const plan = { ...idea, transition: "Roll", articulation: "Slide", rhythm: "Syncopated" };
  const render = p => drops.phrase(p, 101, bar, following);
  const slide = render(plan);
  assert.deepEqual(slide, render(plan));
  assert.ok(slide.some(note => note.bend));
  assert.notDeepEqual(slide.map(e => e.pitch), render({...plan, a:"7", b:"2", c:"4", d:"1"}).map(e => e.pitch));
  const arp = render({ ...plan, articulation: "Arpeggio" });
  assert.ok(arp.length > slide.length);
  assert.ok(arp.every(e => e.at < 16 && e.bend === 0));
  assert.ok(arp.at(-1).at + arp.at(-1).span > 16);
});

test("a four-bar breakdown keeps triplets even and saves the requested break for the end", () => {
  const plan = { ...idea, transition: "Fake-out", rhythm: "Triplet", articulation: "Slide" };
  const anchors = (index, hardStop) => drops.phrase(plan, 3, bar, following,
    { style: "Double tide", index, bars: 4, hardStop }).filter(e => e.anchor);
  const first = anchors(0, true);
  assert.deepEqual(first, anchors(0, false));
  assert.equal(first[2].at - first[1].at, first[1].at - first[0].at);
  assert.notDeepEqual(anchors(1, true).map(e => e.pitch), first.map(e => e.pitch));
  assert.ok(anchors(3, false).some(e => e.at >= 8 && e.at < 12));
  assert.ok(anchors(3, true).every(e => e.at + e.span <= 8 || e.at >= 12));
});

test("the last wood strike reaches the release bar only on the final pass", () => {
  class Stereo {
    constructor({length, sampleRate}) {
      this.length = length;
      this.sampleRate = sampleRate;
      this.data = [new Float32Array(length), new Float32Array(length)];
    }
    getChannelData(side) { return this.data[side]; }
  }
  const source = ["tape-tones", "tapes-bank", "song-colors", "song-drop"]
    .map(name => readFileSync(require.resolve("../score/web/" + name + ".js"), "utf8")).join("\n");
  const renderer = runInNewContext(source + "\nsongDrop", { AudioBuffer: Stereo, songHarmony: harmony });
  // Isolate the Wood strike one beat after the chord change, with the lead silent.
  const wood = [{ at: 1, freq: 440, anchor: 0, pan: 0, frames: 24000, offset: 0,
    attack: 0.004, life: 0.109, level: 1, partials: [1], bend: 0.055 }];
  const render = renderer.instrument({ rate: 48000, beat: 0.5, signals: { wood } }, () => new Float32Array(0));
  const out = new Stereo({ length: 192000, sampleRate: 48000 });
  const stage = {style: "Velvet trails", bars: 2, index: 0, hardStop: false};
  render(out, { ...idea, accent: "wood" }, 101, bar, following, stage);
  assert.ok(!out.data[0].some(Boolean));
  render(out, { ...idea, accent: "wood" }, 101, bar, following, { ...stage, index: 1 });
  assert.equal(out.data[0].findIndex(Boolean), 120001);
  assert.ok(out.data[1].some(Boolean));
});

test("a drop hands its last beat to the wheel, including rests and an arrival", () => {
  const source = ["loop-wheel", "turn-score"].map(name =>
    readFileSync(require.resolve("../score/web/" + name + ".js"), "utf8")).join("\n");
  // Record the events sent to the sampler independently of the drawing.
  const played = [];
  const score = runInNewContext(source + "\nturnScore", {
    songHarmony: harmony, songDrop: drops,
    playVoice: () => (at, key) => played.push([at, key]),
  });
  const current = { ...bar, fill: [], path: "up", groove: "Two-step" };
  function lastBeat(bars, direction, finish) {
    played.length = 0;
    const stage = {style:"Double tide", bars, index:bars-1, hardStop:true};
    score.develop({length:192000}, () => [], idea, 37, current, following, stage,
      {direction, voice:"Glass", crunch:0, finish});
    return played.filter(([at, key]) => at >= 72000 && !key.startsWith("bass-"));
  }
  // G resolves to F instead of A on a tie. The empty last slot stays empty.
  assert.deepEqual(lastBeat(2, "Trading places", "8-0121323x"), [[72000, "Afterglow-65"]]);
  assert.deepEqual(lastBeat(4, "Split time", "16-0121xxxx"), []);
  assert.deepEqual(lastBeat(4, "Low tide", "16-01213212"), [
    [72000,"Afterglow-67"], [78000,"Afterglow-64"], [84000,"Afterglow-60"], [90000,"Afterglow-64"],
  ]);
});
