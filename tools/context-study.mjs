// Compare names with names plus a definition. Both routes use the
// production Worker to admit the input, build the choices and check the plan.
import "../hosting/runtime.cjs";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { plan } from "../cloudflare/music.mjs";
import { cases, evaluate, fixture } from "./figure-study.mjs";
import { candidates, transitions } from "../cloudflare/figure.mjs";

const free = [
  ["Air", "Strip the beats out before the chord ends.", "Let the percussion die out but keep the pitched sound."],
  ["Echo", "Leave a quieter copy of the last sound behind each note.", "I want the last note to bounce a little fainter each time."],
  ["Rewind", "Flip the direction of the recording in the second half.", "Finish by playing the loop from the end back to the start."],
  ["Roll", "Keep shortening the space between snare taps.", "Race toward the next beat with a snare flourish."],
  ["Fake-out", "Trick me with two stops and a brief restart between.", "Put one false start between two holes in the beat."],
  ["Swell", "Build with brushes, dip and build again.", "Use a brushed wash that rises in two stages with a dip."],
  ["Half-time", "Space the backbeats twice as far apart.", "Have the backbeat land half as often at the same tempo."],
];
const tape = [
  ["Afterimage", "Play a chord backwards into the downbeat.", "Reverse a sustained chord and grow louder."],
  ["Glass cascade", "Run down the treble keys in triplets.", "Group the falling high notes in threes."],
  ["Undertow", "Let the deep line glide down as the kit fades.", "Trade the drums for a low downward glide."],
  ["Double tide", "Two waves of quick taps on the hi-hat.", "Break the hi-hat flurry into two bursts."],
  ["Velvet trails", "Repeat the picked notes softer for a long time.", "Let a long series of plucked repeats follow my line."],
  ["Pressure wave", "Add a climbing roll on the snare to clipped notes.", "Combine a building snare with sharp disconnected attacks."],
];

export function samples() {
  return [free, tape].flatMap((group, part) => group.flatMap(([expected, ...texts], i) =>
    texts.map((brief, variant) => {
      const input = structuredClone(cases[part ? 4 : 1].input);
      const { song } = input;
      song.seed = 9000 * (part + 1) + i * 29 + variant;
      input.brief = brief;
      if (part) {
        song.tape = variant ? "night-dye" : "counterlight";
        if (variant) input.brief = "Into Dark R&B. " + brief;
      } else {
        song.drums = !(variant && [1, 2].includes(i));
        song.turn = {
          version: 1, bars: variant ? 4 : 2, sound: "Double tide", route: "Auto",
          pulse: "3-3-2", fill: "Triplet", suggested: "Low tide", bass: true,
          callOn: true, silence: true, ...(variant ? { arp: "16-01213212" } : {}),
        };
      }
      return { id: (part ? "T" : "F") + (i * 2 + variant + 1), expected, input };
    })));
}

const variants = ["labels", "terms"];
const routes = ["compact", "clef-flash"];

export function* matrix() {
  for (const [i, sample] of samples().entries()) {
    for (const j of [0, 1]) {
      const arm = variants[(i + j) % 2];
      for (const k of [0, 1]) {
        const route = routes[(Math.floor(i / 2) + j + k) % 2];
        yield { sample, arm, route };
      }
    }
  }
}

function digest(value) {
  return createHash("sha256").update(JSON.stringify(value)).digest("hex");
}

export const glossary = { version: 1, effects: transitions };
export const edition = digest(glossary);

export function context(body, arm, reference = glossary) {
  if (!variants.includes(arm)) throw Error("Choose labels or terms.");
  if (digest(reference) !== edition) throw Error("Check the effect definitions against the local edition.");
  const describe = label => arm === "terms" ? label + ": " + reference.effects[label] : label;
  const copy = structuredClone(body);
  if (copy.questions) {
    const { criteria } = copy.questions.transition;
    for (const [key, description] of Object.entries(criteria)) {
      const labels = Object.keys(reference.effects).filter(label => reference.effects[label] === description);
      if (labels.length !== 1) throw Error("Check the effects in the Worker.");
      criteria[key] = describe(labels[0]);
    }
  } else {
    const system = copy.messages[0];
    const labels = copy.response_format.json_schema.properties.transition.enum;
    const tape = JSON.parse(copy.messages[1].content).song.intent === "transition";
    // The tape prompt already includes each definition. Put those sentences
    // in the same place as the Free Play glossary and hold the names fixed.
    for (const label of labels) {
      if (!Object.hasOwn(reference.effects, label)) throw Error("Unknown effect.");
      const description = reference.effects[label];
      if (tape) system.content = system.content.replace(" " + label + " gives " + description + ".", "");
      if (system.content.includes(description)) throw Error("The control contains an effect description.");
    }
    system.content += "\nEffects:\n" + labels.map(describe).join("\n");
  }
  return copy;
}

export async function step({ sample, arm, route }, api) {
  if (!variants.includes(arm) || !routes.includes(route)) throw Error("Check the study condition.");
  let bytes, request;
  const row = await evaluate(sample, route, (path, body) => {
    const sent = context(body, arm);
    request = digest(sent);
    bytes = Buffer.byteLength(JSON.stringify(sent));
    return api ? api(path, sent) : fixture(sent);
  });
  const { id, plan, stop, ms, prompt_tokens, completion_tokens } = row;
  return { id, arm, route, mode: api ? "live" : "fixture", request, bytes, plan, stop,
    ...(api ? { ms, prompt_tokens, completion_tokens } : {}) };
}

// Check the choices against the actual host policy again before counting
// a decision. Explicit grooves are supplied by the host, outside the model.
async function checked(sample, recorded) {
  const { a, b, c, d, ...fields } = recorded;
  const replay = await plan("/compose", sample.input)(async (_, evidence, choices) => {
    const menu = candidates(evidence, choices);
    const selected = { ...fields, phrase: [a, b, c, d].join("") };
    for (const [key, values] of Object.entries(menu)) {
      if (!values.includes(selected[key])) throw Error("Check the saved " + key + " against the offer.");
    }
    return Object.fromEntries(Object.keys(choices).map(key => [key, recorded[key]]));
  });
  if (![a, b, c, d].every(x => typeof x === "string" && /^[1-8]$/.test(x)) ||
      Object.keys(replay).length !== Object.keys(recorded).length ||
      Object.entries(replay).some(([key, value]) => recorded[key] !== value))
    throw Error("Check the saved choices and locked groove.");
}

export async function recount(record) {
  const entries = [...matrix()];
  if (record.edition !== edition || record.rows.length !== entries.length)
    throw Error("Use a complete comparison with the same glossary.");
  const totals = Object.fromEntries(routes.map(key => [key, { labels: 0, terms: 0, gained: [], lost: [] }]));
  const pairs = new Map();
  for (const [index, entry] of entries.entries()) {
    const { sample, arm, route } = entry;
    const row = record.rows[index];
    const sent = await step(entry);
    if (row.mode !== "live" || "stop" in row || "error" in row || !row.plan ||
        row.id !== sample.id || row.route !== route || row.arm !== arm || !sent.request ||
        row.request !== sent.request || row.bytes !== sent.bytes || row.expected !== sample.expected)
      throw Error("Match each request and its scoring key to the recorded trial.");
    await checked(sample, row.plan);
    const key = route + "/" + sample.id;
    if (!pairs.has(key)) pairs.set(key, {});
    const pair = pairs.get(key);
    pair[arm] = row.plan.transition === sample.expected;
    const counts = totals[route];
    if (pair[arm]) counts[arm]++;
    if (Object.keys(pair).length === 2 && pair.terms !== pair.labels)
      counts[pair.terms ? "gained" : "lost"].push(row.id);
  }
  return totals;
}

if (import.meta.main) {
  const saved = new URL("../planning/context-decisions.json", import.meta.url);
  console.log(JSON.stringify(await recount(JSON.parse(readFileSync(saved, "utf8"))), null, 2));
}
