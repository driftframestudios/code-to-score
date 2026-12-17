import "../hosting/runtime.cjs";
import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { setTimeout as wait } from "node:timers/promises";
import { studyClient } from "./cloud-study.mjs";

const model = "@cf/baai/bge-small-en-v1.5";
const dimensions = 384;
const indexes = "/vectorize/v2/indexes";

// The Python catalog is the sole source of descriptions. No path or prompt input.
export async function measureIndex(api, { generation, documents, queries }, delay = wait) {
  if (!documents.length || documents.length > 32 || !queries.length || queries.length > 24) {
    throw Error("Check the reviewed trial size.");
  }
  const name = "score-study-" + randomUUID().slice(0, 12);
  const path = indexes + "/" + name;
  let embedded = 0,
    lookups = 0;
  async function embed(items) {
    const { data } = await api("/ai/run/" + model, { text: items.map((item) => item.text) });
    if (
      data?.length !== items.length ||
      !data.every((v) => Array.isArray(v) && v.length === dimensions && v.every(Number.isFinite))
    ) {
      throw Error("Check the embedding model and vector dimensions.");
    }
    embedded += items.length;
    return data;
  }
  const vectors = await embed(documents);
  const records = documents.map(({ id, meter, family }, i) =>
    JSON.stringify({ id, namespace: generation, values: vectors[i], metadata: { meter, family } }),
  );

  async function search(vector, { meter, family }) {
    lookups++;
    const { matches } = await api(path + "/query", {
      vector,
      namespace: generation,
      topK: 5,
      filter: { meter, family },
      returnMetadata: "none",
      returnValues: false,
    });
    return matches.map((m) => m.id);
  }

  async function ready(check) {
    for (let i = 0; i < 40; i++) {
      if (await check()) return;
      await delay(5000);
    }
    throw Error("The trial index is still preparing. Keep the local results.");
  }

  console.error("Temporary study index", name);
  const created = await api(indexes, { name, config: { dimensions, metric: "cosine" } });
  if (created?.name !== name) throw Error("Check the identity of the new trial index.");
  try {
    for (const propertyName of ["meter", "family"]) {
      await api(path + "/metadata_index/create", { propertyName, indexType: "string" });
    }
    await ready(async () => {
      const result = await api(path + "/metadata_index/list", undefined, "GET");
      return ["meter", "family"].every((key) =>
        result.metadataIndexes.some((field) => field.propertyName === key),
      );
    });
    await api(path + "/upsert", records.join("\n") + "\n");
    await ready(async () => {
      const status = await api(path + "/info", undefined, "GET");
      return (
        status.vectorCount === documents.length &&
        (await search(vectors[0], documents[0])).includes(documents[0].id)
      );
    });
    const results = [];
    for (let round = 0; round < 2; round++) {
      for (const q of queries) {
        const start = performance.now();
        const [vector] = await embed([q]);
        const ids = await search(vector, q);
        results.push({ id: q.id, ids, ms: Math.round(performance.now() - start) });
      }
    }
    return { generation, model, embedded, lookups, dimensions, results };
  } finally {
    // Deletion is scoped to the unique index created by this invocation.
    await api(path, undefined, "DELETE");
    console.error("Removed", name);
  }
}

if (import.meta.main) {
  if (process.argv[2] !== "--temporary-index") throw Error("See EVALS.md for the live trial.");
  const fixture = JSON.parse(execFileSync("python", ["-B", "-m", "score.retrieval_trial"]));
  console.log(JSON.stringify(await measureIndex(studyClient(260), fixture)));
}
