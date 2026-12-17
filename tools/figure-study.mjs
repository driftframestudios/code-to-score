import "../hosting/runtime.cjs";
// Trial only. Feed each route the same synthetic music through the real
// Worker parser. Only --synthetic replaces the fixture binding with live AI.
import { respond } from "../cloudflare/service.mjs";
import { studyClient } from "./cloud-study.mjs";

const free = {
  intent: "drop", style: "Half-time", meter: "4/4", bars: 8, bpm: 120,
  tonic: "F", mode: "Dorian", harmony: "Orbit", direction: "up", reply: "Offbeats", drums: true,
};
const tape = {
  intent: "transition", style: "Original", tape: "cirrus", meter: "4/4", bars: 4, bpm: 120,
};
const phrases = [
  ["echo", "With the kit muted let the last word ring out three times, each softer.", "Echo", { ...free, drums: false }],
  ["kit", "Leave two beats of space and bring the backbeat back at half speed.", "Half-time", free],
  ["air", "Peel away the drums until only the harmony remains.", "Air", free],
  ["swerve", "Surprise me as the lights come up.", null, free],
  ["cascade", "Into Dark R&B. Let the bright notes fall in threes.", "Glass cascade", tape],
  ["low", "Pull the bass downward as the drums disappear.", "Undertow", { ...tape, meter: "6/8", bpm: 80 }],
  ["double", "Push the hats into a rush twice, then play one long note.", "Double tide", tape],
  ["night", "Take the last refrain somewhere unexpected.", null, { ...tape, tape: "night-dye" }],
];

export const cases = phrases.map(([id, brief, expected, song], i) => ({
  id, expected, input: { brief, call: [0, 3, 6], palette: "Halo", song: { ...song, seed: 101 + 13 * i } },
}));

// Deterministic first choices exercise both response formats, without
// embedding the expected answer in the request or simulating quality.
export function fixture(body) {
  if (body.questions) {
    const answers = {};
    for (const [field, item] of Object.entries(body.questions)) {
      const ids = Object.keys(item.criteria);
      answers[field] = {
        type: "choice", choice: ids[0], confidence: 1,
        probabilities: Object.fromEntries(ids.map((id, i) => [id, Number(i === 0)])),
      };
    }
    return { answers };
  }
  const fields = body.response_format.json_schema.properties;
  return { response: Object.fromEntries(Object.entries(fields).map(([field, item]) => [field, item.enum[0]])) };
}

export async function evaluate({ id, expected, input }, route, api) {
  const origin = "https://studio.example";
  const request = new Request(origin + "/api/compose", {
    method: "POST", body: JSON.stringify(input), headers: { origin, "content-type": "application/json" },
  });
  const row = { id, action: input.song.intent, route, mode: api ? "live" : "fixture", calls: 0 };
  const started = performance.now();
  const response = await respond(request, {
    DROP_ROUTE: route,
    PACE: { limit: async () => ({ success: true }) },
    BUDGET: { getByName: () => ({ reserve: (cost) => cost === 1 }) },
    AI: {
      run: async (model, body) => {
        if (++row.calls > 1) throw Error("Call allowance exhausted.");
        row.model = model;
        row.bytes = Buffer.byteLength(JSON.stringify(body));
        if (!api) return fixture(body);
        const result = await api("/ai/run/" + model, body);
        for (const key of ["prompt_tokens", "completion_tokens", "total_tokens"]) {
          const count = result?.usage?.[key];
          if (Number.isSafeInteger(count) && count >= 0) row[key] = count;
        }
        return result;
      },
    },
  });
  const value = await response.json();
  if (api) row.ms = Math.round(performance.now() - started);
  if (!response.ok) return { ...row, stop: value.code };
  if (api && expected) row.match = value.transition === expected;
  return { ...row, plan: value };
}

if (import.meta.main) {
  const args = process.argv.slice(2);
  if (args.length && (args.length !== 1 || args[0] !== "--synthetic")) throw Error("Use --synthetic for live inference.");
  const routes = ["llama", "clef-flash", "compact"];
  const api = args.length ? studyClient(cases.length * routes.length) : null;
  for (const sample of cases) {
    for (const route of routes) console.log(JSON.stringify(await evaluate(sample, route, api)));
    routes.push(routes.shift());
  }
}
