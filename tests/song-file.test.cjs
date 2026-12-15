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
    URLSearchParams,
  },
);
const tape = { key: "static-bloom", bpm: 120, sections: [{ name: "Call", n: 4 }] };
const choices = {
  groove: ["House"],
  lead: ["Silk"],
  contour: ["rise"],
  transition: ["Roll"],
  accent: ["none"],
  color: ["major", "minor", "suspended"],
};
const loop = "call=03&palette=Silk";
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

test("the arrival follows the incoming band's third while a separate reply leaves the pickup intact", () => {
  const renderer = runInNewContext(
    readFileSync(require.resolve("../score/web/song-audio.js"), "utf8") + "\nsongRenderer",
    { songBook: book, songHarmony: harmony, samplesFor: () => () => {} },
  );
  const major = { root: 42, notes: [54, 61, 65, 70] };
  const minor = { root: 39, notes: [54, 58, 61, 65] };
  // A two-section tape anchors the signal on the second section.
  function arrival(from, to, midi) {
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
    const read = () => player.render({ index: 1, next: 0, from: 0, to: 1 }).cue;
    const original = read();
    book.layer(destination, book.harmony(destination, { ...take, scope: "All" }, "close"), [0, 3]);
    const tuned = read();
    book.layer(destination, { ...take, scope: "Drums" }, [0, 3]);
    book.layer(destination, { ...take, scope: "Reply" }, [0, 3]);
    return [original, tuned, read()];
  }
  assert.deepEqual(arrival(major, minor, 70), [67, 66, 66]);
  assert.deepEqual(arrival(minor, major, 66), [69, 70, 70]);
});

const drops = runInNewContext(
  readFileSync(require.resolve("../score/web/song-drop.js"), "utf8") + "\nsongDrop",
  { songHarmony: harmony },
);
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
  assert.deepEqual(Array.from(notes, e => [e.at, e.pitch]), [[1.25, 60], [2, 65], [4, 67], [8.25, 60], [14, 60]]);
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
  assert.ok(arp.every(e => e.at + e.span <= 16 && e.bend === 0));
});
