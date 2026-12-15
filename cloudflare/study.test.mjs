import test from "node:test";
import assert from "node:assert/strict";
import { ranked } from "../tools/cloud-study.mjs";
import { trial, compare } from "../tools/turn-study.mjs";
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
