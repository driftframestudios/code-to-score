import "../hosting/runtime.cjs";
// Capture the real requests from the player. All browser traffic stays in memory.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync, readdirSync, existsSync } from "node:fs";
import { chromium } from "../rehearsals/node_modules/playwright/index.mjs";
import { evaluate } from "./figure-study.mjs";
import { studyClient } from "./cloud-study.mjs";

const room = readFileSync("rehearsals/local-room.html", "utf8");
const { openings } = JSON.parse(room.split('id="data">')[1].split("</script>")[0]);
const origin = "https://studio.example";
const pieces = [
  ["echo", "Low tide", "Velvet trails", "Let the final pluck repeat three times, each one softer.", "Echo"],
  [
    "kit",
    "Night drive",
    "Double tide",
    "Bring the backbeat back at half speed after a short gap.",
    "Half-time",
  ],
  ["air", "Glass steps", "Undertow", "Let the drums fade until the chords are all I hear.", "Air"],
  ["swerve", "Night drive", "Afterimage", "Surprise me as the lights come up.", null],
  [
    "cascade",
    "Glass steps",
    "Cirrus",
    "Into Dark R&B. Let the bright notes fall in threes.",
    "Glass cascade",
  ],
  [
    "double",
    "Low tide",
    "Night dye",
    "Push the hats into a rush twice, then play one long note.",
    "Double tide",
  ],
];
async function play(browser, index, plan) {
  const [id, mix, style, brief, expected] = pieces[index];
  const tape = index >= 4;
  const page = await browser.newPage();
  page.setDefaultTimeout(7500);
  page.on("pageerror", (e) => console.error(e.message));
  let input;
  await page.route("**/*", async (route) => {
    const req = route.request(),
      url = new URL(req.url());
    if (url.origin !== origin) return route.abort();
    if (url.pathname === "/")
      return route.fulfill({
        contentType: "text/html",
        body: room.replace(
          '<html lang="en">',
          '<html lang="en"><meta name="hosted-ai" content="cloudflare">',
        ),
      });
    if (url.pathname === "/api/compose") {
      assert.equal(input, undefined);
      input = req.postDataJSON();
      return route.fulfill({ json: plan ?? {} });
    }
    if (/^\/(?:freeplay-voices-[a-z]+|wind-[a-z-]+|tapes-worker)\.js$/.test(url.pathname))
      return route.fulfill({ path: "rehearsals" + url.pathname });
    return route.abort();
  });
  try {
    if (plan) await page.addInitScript(capture);
    await page.goto(origin + "/?" + openings[mix].mix);
    await page.evaluate(
      ({ style, index }) => {
        const next = crypto.getRandomValues.bind(crypto);
        crypto.getRandomValues = (x) =>
          x instanceof Uint16Array && x.length === 1 ? x.fill(101 + index * 13) : next(x);
        if (index === 0 && document.getElementById("drums").checked) document.getElementById("drums").click();
        if (index < 4) document.querySelector('input[name=turn-style][value="' + style + '"]').click();
        else
          Array.from(document.querySelectorAll("#song-tapes button"))
            .find((b) => b.querySelector("b").textContent.toLowerCase() === style.toLowerCase())
            .click();
      },
      { style, index },
    );
    await page.fill("#brief", brief);
    await page.locator("#brief").press("Escape");
    await Promise.all([
      page.waitForResponse(origin + "/api/compose"),
      page.locator(tape ? "#song-drop" : "#turn-ask").click(),
    ]);
    if (!plan) return { id, expected, input };
    assert.deepEqual(input, requests()[index].input);
    const audition = page.locator(tape ? "#song-b" : "#turn-again");
    await audition.click();
    const seconds = 8;
    try {
      await page.waitForFunction((seconds) => window.ready(seconds), seconds, {
        timeout: seconds * 1000 + 7500,
      });
      const raw = await page.evaluate((seconds) => {
        if (window.rate !== 48000) throw Error("Expected 48 kHz");
        return window.record(seconds);
      }, seconds);
      return Buffer.from(raw, "base64");
    } catch (e) {
      console.log(id, await page.locator(tape ? "#song-status" : "#turn-status").textContent());
      throw e;
    }
  } finally {
    await page.close();
  }
}
async function inputs() {
  const browser = await chromium.launch({
    env: Object.fromEntries(
      Object.entries(process.env).filter(([key]) =>
        ["PATH", "HOME", "TMPDIR", "SystemRoot", "USERPROFILE", "TEMP"].includes(key),
      ),
    ),
  });
  try {
    const requests = [];
    for (const i of pieces.keys()) {
      const item = await play(browser, i);
      console.log(item.id, item.input.song.meter);
      for (const route of ["llama", "clef-flash"]) assert((await evaluate(item, route)).plan);
      requests.push(item);
    }
    const file = "rehearsals/briefs.json";
    if (existsSync(file))
      assert.deepEqual(
        requests,
        JSON.parse(readFileSync(file, "utf8")),
        "Use a fresh rehearsal for changed inputs.",
      );
    else writeFileSync(file, JSON.stringify(requests), { flag: "wx" });
    return requests;
  } finally {
    await browser.close();
  }
}

const requests = () => JSON.parse(readFileSync("rehearsals/briefs.json"));
export async function cloud(api) {
  const cases = await inputs();
  assert.deepEqual(
    cases.map((c) => c.id),
    pieces.map((p) => p[0]),
  );
  const routes = ["llama", "clef-flash"];
  const path = "rehearsals/cloud.ndjson";
  writeFileSync(path, "", { flag: "wx", mode: 0o600 });
  for (const item of cases) {
    for (const route of routes) {
      const result = await evaluate(item, route, api);
      writeFileSync(path, JSON.stringify(result) + "\n", { flag: "a" });
      console.log(item.id, route, result.ms, result.stop ?? result.plan.transition);
    }
    routes.reverse();
  }
}

// Tap the player's output after its channel gains and compressor.
function capture() {
  const tap = `class Tape extends AudioWorkletProcessor {
    process([stereo], [out]) {
      if(stereo.length > 0){
        out[0].set(stereo[0]); out[1].set(stereo[1]??stereo[0]);
        // A source that finishes early leaves a silent output quantum.
      }
      this.port.postMessage({frame:currentFrame, l:out[0],r:out[1]}); return true;
    }
  }
  registerProcessor("tape",Tape)`;
  const buses = new WeakMap();
  const connect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (node, ...args) {
    return connect.call(this, buses.get(node) || node, ...args);
  };
  const start = AudioBufferSourceNode.prototype.start;
  const blocks = new Map();
  let at,
    end = 0;
  AudioBufferSourceNode.prototype.start = function (when, ...args) {
    if (this.buffer?.length > 128) at ??= Math.round(when * this.context.sampleRate);
    return start.call(this, when, ...args);
  };
  window.AudioContext = class extends AudioContext {
    constructor(options) {
      super(options);
      const bus = this.createGain();
      buses.set(this.destination, bus);
      this.install = this.audioWorklet
        .addModule("data:text/javascript," + encodeURIComponent(tap))
        .then(() => {
          const node = new AudioWorkletNode(this, "tape", {
            outputChannelCount: [2],
            channelCount: 2,
            channelCountMode: "explicit",
          });
          node.port.onmessage = ({ data }) => {
            blocks.set(data.frame, data);
            end = data.frame + data.l.length;
          };
          bus.connect(node);
          connect.call(node, this.destination);
          window.rate = this.sampleRate;
        });
    }
    async resume() {
      await this.install;
      return super.resume();
    }
  };
  window.ready = (seconds) => end - at >= seconds * window.rate;
  window.record = (seconds) => {
    const n = seconds * window.rate;
    const data = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) {
      const frame = at + i,
        offset = frame % 128;
      const sample = blocks.get(frame - offset);
      if (!sample) throw Error("Missing audio at " + frame + " of " + at + " through " + end);
      data[2 * i] = sample.l[offset];
      data[2 * i + 1] = sample.r[offset];
    }
    const bytes = new Uint8Array(data.buffer);
    let result = "";
    for (let i = 0; i < bytes.length; i += 16384)
      result += String.fromCharCode(...bytes.subarray(i, i + 16384));
    return btoa(result);
  };
}

async function recordedTakes() {
  const cases = await inputs();
  const { inputs: digest, takes } = JSON.parse(readFileSync("planning/listening-takes.json"));
  assert.equal(createHash("sha256").update(JSON.stringify(cases)).digest("hex"), digest,
    "Check the six requests against the saved trial.");
  const path = "rehearsals/recorded.ndjson";
  const content = takes.map((row) => JSON.stringify(row)).join("\n") + "\n";
  if (existsSync(path)) assert.equal(readFileSync(path, "utf8"), content);
  else writeFileSync(path, content, { flag: "wx" });
  return ["recorded.ndjson"];
}

async function record(saved) {
  const files = saved ? await recordedTakes() : [
    "cloud.ndjson",
    ...readdirSync("rehearsals")
      .filter((n) => /^listen-[0-9a-f]{64}\.ndjson$/.test(n))
      .sort(),
  ];
  const browser = await chromium.launch();
  try {
    for (const file of files) {
      const lines = readFileSync("rehearsals/" + file, "utf8")
        .trim()
        .split("\n");
      const rows = lines.map((line) => JSON.parse(line));
      for (const [i, row] of rows.entries()) {
        if (!row.plan) continue;
        const digest = createHash("sha256").update(lines[i]).digest("hex");
        const path = "rehearsals/clip-" + digest + ".f32";
        if (existsSync(path)) continue;
        const index = pieces.findIndex(([id]) => id === row.id);
        let audio;
        // Reuse this decision if a busy browser dropped a capture block.
        for (let attempt = 1; ; attempt++) {
          try {
            audio = await play(browser, index, row.plan);
            break;
          } catch (error) {
            if (attempt >= 3 || !error.message.includes("Missing audio at")) throw error;
            console.warn(row.id, "incomplete recording, replaying the same take");
          }
        }
        writeFileSync(path, audio, { flag: "wx" });
        console.log(row.id, row.route, audio.length);
      }
    }
  } finally {
    await browser.close();
  }
}
if (import.meta.main) {
  const [mode, ...extra] = process.argv.slice(2);
  if (extra.length || !["inputs", "capture", "replay", "--cloud"].includes(mode))
    throw Error("Choose inputs, capture, replay or --cloud.");
  if (mode === "inputs") await inputs();
  if (mode === "capture" || mode === "replay") await record(mode === "replay");
  if (mode === "--cloud") await cloud(studyClient(12));
}
