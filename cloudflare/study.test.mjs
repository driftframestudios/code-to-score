import "../hosting/runtime.cjs";
import test from "node:test";
import assert from "node:assert/strict";
import { ranked } from "../tools/cloud-study.mjs";
import { trial, dropTrials, compare } from "../tools/turn-study.mjs";
import { measureIndex } from "../tools/vector-study.mjs";

test("silence skips inference and a muted drum effect stays out of the comparison", async () => {
  const calls = [];
  const api = async (path, input) => {
    calls.push(path);
    if (input.response_format) {
      const fields = input.response_format.json_schema.properties;
      const response = Object.fromEntries(Object.entries(fields).map(([key, item]) => [key, item.enum[0]]));
      return { response: { ...response, transition: "Roll" } };
    }
    const allowed = Object.keys(input.questions.turn.criteria);
    assert.deepEqual(allowed, ["Air", "Echo", "Rewind"]);
    return {
      answers: {
        turn: {
          type: "choice",
          choice: "Air",
          confidence: 0.8,
          probabilities: { Air: 0.8, Echo: 0.1, Rewind: 0.1 },
        },
      },
    };
  };
  const ask = (mute) => compare(api, trial(["quiet", "Leave room.", "Dub", undefined, mute]));
  assert.equal((await ask("11111")).stop, "silence");
  assert.equal(calls.length, 0);
  const { results } = await ask("00100");
  assert.equal(results[0].stop, "muted");
  assert.deepEqual(
    results.slice(1).map((row) => row.choice),
    ["Air", "Air"],
  );
  assert.equal(calls.length, 3);
  assert.throws(
    () =>
      ranked({ type: "choice", confidence: 0.8, choice: "Air", probabilities: { Air: 0.1, Echo: 0.9 } }, [
        "Air",
        "Echo",
      ]),
    /probabilities/,
  );
});

test("the Worker and Clef receive the same thirteen choices for all six drop requests", async () => {
  const samples = dropTrials();
  const baseline = trial(["open", "Surprise me.", "Dub"]);
  assert.equal(baseline.options.length, 7);
  assert.equal(samples.length, 6);
  const expected = new Set([...baseline.options, ...samples.map((s) => s.expected)]);
  assert.equal(expected.size, 13);
  let calls = 0;
  for (const sample of samples) {
    assert.deepEqual(new Set(sample.options), expected);
    const api = async (path, input) => {
      calls++;
      if (input.response_format) {
        const fields = input.response_format.json_schema.properties;
        assert.deepEqual(fields.transition.enum, sample.options);
        const { song } = JSON.parse(input.messages[1].content);
        assert.equal(song.tape, "low-orbit");
        assert.equal(song.intent, "directions");
        const response = Object.fromEntries(Object.entries(fields).map(([key, item]) => [key, item.enum[0]]));
        return { response: { ...response, transition: sample.expected } };
      }
      assert.equal(input.state.brief, sample.input.brief);
      const criteria = input.questions.turn.criteria;
      assert.deepEqual(Object.keys(criteria), sample.options);
      assert.ok(Object.values(criteria).every((text) => text?.trim()));
      const choice = sample.expected;
      const probabilities = Object.fromEntries(sample.options.map((name) => [name, Number(name === choice)]));
      return { answers: { turn: { type: "choice", choice, confidence: 1, probabilities } } };
    };
    const { results } = await compare(api, sample);
    assert.deepEqual(results.map((r) => r.choice), [sample.expected, sample.expected]);
  }
  assert.equal(calls, 12);
});

test("ingest waits for both filters and a failed lookup removes only the temporary index", async () => {
  const entry = { id: "phrase", text: "short reply", meter: "4/4", family: "phrase" };
  const metadataIndexes = [{ propertyName: "meter" }];
  let created,
    deleted,
    inserted = false,
    polls = 0;
  const api = async (path, body, method) => {
    if (path.startsWith("/ai/")) return { data: [Array(384).fill(0.05)] };
    if (!created) {
      created = path + "/" + body.name;
      return { name: body.name };
    }
    if (method === "DELETE") {
      deleted = path;
      return;
    }
    if (path.endsWith("/list")) {
      polls++;
      return { metadataIndexes };
    }
    if (path.endsWith("/upsert")) {
      assert.equal(polls, 2);
      assert.equal(JSON.parse(body).namespace, "edition");
      inserted = true;
    }
    if (path.endsWith("/info")) return { vectorCount: 1 };
    if (path.endsWith("/query")) {
      assert.deepEqual(body.filter, { meter: "4/4", family: "phrase" });
      throw Error("unavailable");
    }
  };
  const sleep = async () => metadataIndexes.push({ propertyName: "family" });
  await assert.rejects(
    measureIndex(api, { generation: "edition", documents: [entry], queries: [entry] }, sleep),
    /unavailable/,
  );
  assert.ok(inserted);
  assert.equal(deleted, created);
});

test("Eight offered phrases per call still span every four-degree motif across seeds", async () => {
  const { candidates } = await import("./figure.mjs");
  const motifs = new Set();
  for (let seed = 0; seed < 8 ** 4; seed++) {
    const { phrase } = candidates({ song: { seed }, call: [0, 3, 6] }, {});
    assert.equal(new Set(phrase).size, 8);
    for (const pattern of phrase) motifs.add(pattern);
  }
  assert.equal(motifs.size, 8 ** 4);
  assert.ok([...motifs].every(pattern => /^[1-8]{4}$/.test(pattern)));
});

test("the study gives all three routes definitions for exactly the eligible effects", async () => {
  const { cases, fixture } = await import("../tools/figure-study.mjs");
  const { verifyTrial, runTrial } = await import("../tools/effect-study.mjs");
  for (const sample of cases) await verifyTrial(sample);
  const muted = cases.find(({ id }) => id === "echo");
  const control = await runTrial(muted, "llama-labels");
  assert.equal(control.route, "llama-labels");
  assert.equal(control.mode, "fixture");
  const result = await runTrial(muted, "llama", (_, body) => {
    const system = body.messages[0].content;
    assert.match(system, /Echo: The sound recedes/);
    assert.doesNotMatch(system, /snare roll|slow backbeat/);
    return fixture(body);
  });
  assert.ok(result.bytes > control.bytes);
  assert.ok(result.plan);
});

test("a paired replay holds choices fixed and rejects stale terms before a send", async () => {
  const { matrix, step, context, glossary } = await import("../tools/context-study.mjs");
  const { fixture } = await import("../tools/figure-study.mjs");
  const starts = new Map();
  const pairs = new Map();
  const schedule = [...matrix()];
  for (const [index, entry] of schedule.entries()) {
    const { sample, route, arm } = entry;
    if (index % 2 === 0) {
      const key = route + "/" + arm;
      starts.set(key, (starts.get(key) ?? 0) + 1);
    }
    const row = await step(entry, (_, sent) => {
      const state = sent.state ?? JSON.parse(sent.messages[1].content);
      const key = sample.id;
      if (!pairs.has(key)) pairs.set(key, state);
      assert.deepEqual(state, pairs.get(key));
      const prompt = sent.questions ? Object.values(sent.questions.transition.criteria).join("\n") :
        sent.messages[0].content;
      assert.ok(prompt.includes(sample.expected));
      assert.equal(prompt.includes(glossary.effects[sample.expected]), arm === "terms");
      return fixture(sent);
    });
    assert.ok(row.plan, sample.id);
  }
  assert.deepEqual([...starts.values()], [13, 13, 13, 13]);
  await assert.rejects(step({ ...schedule[0], route: "other" }), /condition/);
  assert.throws(() => context({}, "terms", { ...glossary, version: 0 }), /edition/);
});

test("replay counts changed decisions only after checking each saved offer", async () => {
  const { readFileSync } = await import("node:fs");
  const { recount } = await import("../tools/context-study.mjs");
  const file = new URL("../planning/context-decisions.json", import.meta.url);
  const record = JSON.parse(readFileSync(file, "utf8"));
  const tally = await recount(record);
  assert.deepEqual(tally["clef-flash"].lost, ["T9"]);
  const first = record.rows[0];
  first.mode = "fixture";
  await assert.rejects(recount(record), /recorded trial/);
  first.mode = "live";
  first.plan.a = "9";
  await assert.rejects(recount(record), /offer/);
});
