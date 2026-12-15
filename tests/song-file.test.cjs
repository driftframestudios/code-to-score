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
  color: ["major"],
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

test("matching a reply follows the edited harmony through later kit changes", () => {
  const part = saved().clips[0];
  const reply = { scope: "Reply", color: "minor" };
  assert.equal(book.matchBand(part, reply), reply);
  book.layer(part, { scope: "Backing", color: "major" }, []);
  book.layer(part, { scope: "Drums", color: "suspended" }, []);
  assert.equal(book.matchBand(part, reply).color, "major");
  assert.equal(reply.color, "minor");
});
