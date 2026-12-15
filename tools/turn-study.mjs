// Run the production composer's prompt and parser against a typed choice.
// Every request here comes from the fixed study, separate from visitor traffic.
import music from "../cloudflare/catalog.json" with { type: "json" };
import { respond } from "../cloudflare/service.mjs";
import { ranked, studyClient } from "./cloud-study.mjs";

const criteria = {
  Roll: "An accelerating snare roll builds to the next beat.",
  Air: "The rhythm fades early, leaving the pitched parts exposed.",
  Echo: "The sound recedes into delayed repeats.",
  "Fake-out": "A sudden gap, one false entrance and a second gap.",
  Swell: "A rising wash of brushes with a dip in the middle.",
  "Half-time": "A slow backbeat replaces the drums.",
  Rewind: "The second half pulls the recorded sound backwards.",
};
const cases = [
  ["snare", "Speed up the snare into the next downbeat.", "Breakbeat", "Roll"],
  ["room", "Let the drums fade first and leave the chords hanging.", "Chillhop", "Air"],
  ["trail", "Leave quieter and quieter repeats of the phrase.", "Dub", "Echo"],
  ["feint", "Cut out, let one beat through, then cut out again.", "House", "Fake-out"],
  ["rise", "Build a wash of brushes as the next bar approaches.", "Shoegaze", "Swell"],
  ["backbeat", "Slow the backbeat without changing tempo.", "Trap", "Half-time"],
  ["reverse", "Pull the tape backwards.", "Synthwave", "Rewind"],
  ["open", "Surprise me at the change.", "Neo-soul"],
  ["quiet", "Leave space for the singer.", "Dub", undefined, "00100"],
  ["silence", "Keep the band silent.", "Trap", undefined, "11111"],
];

export function trial([id, text, destination, expected, mute = "00000"]) {
  const drumEffects = new Set(music.compose.song.drumTurns);
  const options = music.compose.song.choices.transition.filter(
    (name) => mute !== "11111" && (mute[2] === "0" || !drumEffects.has(name)),
  );
  const brief = text + " Into " + destination + ".";
  const input = {
    brief,
    palette: "Velvet",
    call: [0, 3, 6],
    song: { intent: "transition", style: "Original", bars: 8, meter: "4/4", bpm: 120, seed: 11 },
  };
  const decision = {
    state: { brief, bar: 1, destination, meter: input.song.meter, current: "Half-time" },
    questions: {
      turn: {
        type: "choice",
        instructions: "Which one-bar change fits the request?",
        criteria: Object.fromEntries(options.map((key) => [key, criteria[key]])),
      },
    },
  };
  return { id, expected, options, input, decision };
}

async function worker(api, { input, options }) {
  const origin = "https://studio.example";
  const request = new Request(origin + "/api/compose", {
    method: "POST",
    body: JSON.stringify(input),
    headers: { origin, "content-type": "application/json" },
  });
  // The production handler still owns admission, validation and its timeout.
  let available = 1;
  const response = await respond(request, {
    PACE: { limit: async () => ({ success: true }) },
    BUDGET: { getByName: () => ({ reserve: (n) => n === 1 && available-- > 0 }) },
    AI: { run: (id, body) => api("/ai/run/" + id, body) },
  });
  const value = await response.json();
  if (!response.ok) throw Error("Worker decision failed: " + value.code);
  return options.includes(value.transition) ? { choice: value.transition } : { stop: "muted" };
}

export async function compare(api, sample) {
  if (!sample.options.length) return { id: sample.id, stop: "silence" };
  // Estimate a request at the start of a 4/4 bar, before the player commits its next source.
  const deadline = (4 * 60000) / sample.input.song.bpm - 90;
  const results = [];
  async function run(provider) {
    const start = performance.now();
    const result =
      provider === "worker"
        ? await worker(api, sample)
        : ranked(
            (await api("/ai/run/@cf/cloudflare/" + provider, { model: provider, ...sample.decision })).answers
              ?.turn,
            sample.options,
          );
    const ms = Math.round(performance.now() - start);
    results.push({ provider, ...result, ms, missed: !!result.choice && ms > deadline });
  }
  await run("worker");
  await run("clef-flash");
  if (results[0].choice !== results[1].choice) await run("clef-2");
  return { id: sample.id, expected: sample.expected, results };
}

if (import.meta.main) {
  const live = process.argv[2] === "--synthetic";
  const api = live && studyClient(27);
  for (const c of cases) {
    const sample = trial(c);
    console.log(JSON.stringify(api ? await compare(api, sample) : sample));
  }
}
