import "../hosting/runtime.cjs";
// Research adapter for the figure study. The deployed Worker keeps its prompts.
import assert from "node:assert/strict";
import { transitions } from "../cloudflare/figure.mjs";
import { evaluate, fixture } from "./figure-study.mjs";

// The timeline already describes its six figures. For Free Play add only
// the definitions of choices the Worker admitted for this particular request.
function describeEffects(body) {
  if (body.questions) return body;
  const labels = body.response_format.json_schema.properties.transition.enum;
  const [system, input] = body.messages;
  const definitions = labels.map((label) => {
    assert(Object.hasOwn(transitions, label), "Unknown effect");
    return label + ": " + transitions[label];
  });
  if (JSON.parse(input.content).song.intent === "transition") {
    for (const label of labels) {
      assert.equal(system.content.split(label + " gives " + transitions[label] + ".").length, 2);
    }
    return body;
  }
  const content = system.content + " Effects: " + definitions.join(" ");
  return { ...body, messages: [{ ...system, content }, input] };
}

export async function runTrial(sample, arm, api) {
  const control = arm.endsWith("-labels");
  const route = arm.replace(/-labels$/, "");
  assert(["llama", "compact", "clef-flash"].includes(route));
  if (control) assert(route !== "clef-flash" && sample.input.song.intent === "drop");
  let bytes;
  const offline = api === undefined;
  const row = await evaluate(sample, route, (path, body) => {
    const sent = control ? body : describeEffects(body);
    bytes = Buffer.byteLength(JSON.stringify(sent));
    return offline ? fixture(sent) : api(path, sent);
  });
  // evaluate() records the Worker input size and underlying route. Record
  // the actual outgoing size and distinguish the control in paired reports.
  return { ...row, route: arm, bytes, mode: offline ? "fixture" : row.mode };
}

// Inspect outbound payloads with a local stand-in before spending any quota.
export async function verifyTrial(sample) {
  const requests = {};
  const arms = ["llama", "compact", "clef-flash"];
  if (sample.input.song.intent === "drop") arms.push("llama-labels", "compact-labels");
  for (const arm of arms) {
    const row = await runTrial(sample, arm, (_, body) => {
      requests[arm] = body;
      return fixture(body);
    });
    assert(row.plan, "Fixture failed the Worker contract");
  }
  const flash = requests["clef-flash"];
  const descriptions = Object.values(flash.questions.transition.criteria);
  assert.equal(flash.state.brief, sample.input.brief);
  for (const arm of ["llama", "compact"]) {
    const body = requests[arm];
    assert.equal(JSON.parse(body.messages[1].content).brief, sample.input.brief);
    const fields = body.response_format.json_schema.properties;
    const labels = fields.transition.enum;
    if (sample.expected) assert(labels.includes(sample.expected));
    assert.deepEqual(labels.map(label => transitions[label]), descriptions);
    if (arm === "compact") {
      assert.deepEqual(fields.phrase.enum, Object.values(flash.questions.phrase.criteria));
    }
    const control = requests[arm + "-labels"];
    if (control) {
      assert.deepEqual(body.response_format, control.response_format);
      assert.deepEqual(body.messages[1], control.messages[1]);
      assert(body.messages[0].content.startsWith(control.messages[0].content));
      for (const description of descriptions) {
        assert.equal(body.messages[0].content.split(description).length, 2);
        assert(!control.messages[0].content.includes(description));
      }
    }
  }
}
