import "../hosting/runtime.cjs";
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { availability, pause, reserve } from "./quota.mjs";
import { respond } from "./service.mjs";

const origin = "https://studio.example";
const part = { brief: "A quiet bounce", palette: "Halo", call: [0, 3, 6] };
function request(path, data, source = origin) {
  return new Request(origin + path, {
    method: "POST",
    headers: { origin: source, "content-type": "application/json" },
    body: JSON.stringify(data),
  });
}

function studio(cap) {
  const db = new DatabaseSync(":memory:");
  db.exec("CREATE TABLE quota (id INTEGER PRIMARY KEY, day INTEGER, used INTEGER)");
  db.exec("CREATE TABLE provider_pause (id INTEGER PRIMARY KEY, day INTEGER)");
  db.exec("CREATE TABLE receipts (nonce TEXT PRIMARY KEY, expires INTEGER)");
  const sql = { exec(statement, ...args) {
    const rows = db.prepare(statement).all(...args);
    return { toArray: () => rows };
  } };
  const counters = { day: 1, calls: 0, reads: 0 };
  const env = {
    PACE: { limit: async () => ({ success: true }) },
    VISITOR_PACE: { limit: async () => ({ success: true }) },
    STATUS_PACE: { limit: async () => ({ success: true }) },
    BUDGET: { getByName: () => ({
      reserve: (n, receipt) => reserve(sql, counters.day, cap, n, receipt, Math.floor(Date.now() / 1000)),
      availability: () => {
        counters.reads++;
        return availability(sql, counters.day, cap);
      },
      pause: () => pause(sql, counters.day),
    }) },
    AI: {
      run: async (_, options) => {
        counters.calls++;
        const fields = options.response_format.json_schema.properties;
        return {
          response: Object.fromEntries(
            Object.entries(fields).map(([name, choice]) => [name, choice.enum[0]]),
          ),
        };
      },
    },
  };
  return { env, counters };
}

test("The last daily place can play a single answer. A comparison needs two places.", async () => {
  const { env, counters } = studio(3);
  const compare = () => respond(request("/api/compare", { omit: false }), env);
  const single = () => respond(request("/api/compose", part), env);
  assert.equal((await compare()).status, 200);
  const last = await compare();
  assert.deepEqual(await last.json(), { code: "single" });
  assert.equal(last.headers.has("Retry-After"), false);
  const finishes = await Promise.all([single(), single()]);
  assert.deepEqual(finishes.map((r) => r.status).sort(), [200, 429]);
  assert.equal(counters.calls, 3);
  counters.day++;
  assert.equal((await compare()).status, 200);
  assert.equal(counters.calls, 5);
});

test("A rejected request leaves the allowance available. A bad model reply costs one call.", async () => {
  const { env, counters } = studio(1);
  for (const [req, status] of [
    [request("/api/compose", part, "https://elsewhere.example"), 403],
    [request("/api/models", part), 404],
    [request("/api/compose?extra=1", part), 400],
    [request("/compose", { ...part, call: [2, 2] }), 400],
    [request("/compose", { ...part, brief: "x".repeat(2048) }), 413],
    [request("/unknown", part), 404],
  ])
    assert.equal((await respond(req, env)).status, status);
  env.PACE.limit = async () => ({ success: false });
  assert.equal((await respond(request("/compose", part), env)).status, 429);
  assert.equal(counters.calls, 0);
  env.PACE.limit = async () => ({ success: true });
  env.AI.run = async () => ({ response: { ...part } });
  const result = await respond(request("/compose", part), env);
  assert.equal(result.status, 502);
  assert.deepEqual(await result.json(), { code: "reply" });
  assert.equal((await respond(request("/compose", part), env)).status, 429);
});

test("Ambiguous musical settings spend no allowance. Quoted words in a brief are just text.", async () => {
  const { env, counters } = studio(1);
  function ask(body) {
    return respond(new Request(request("/api/compose", part), { body }), env);
  }
  for (const body of [
    '{"brief":"Quiet","palette":"Glass","pal\\u0065tte":"Halo","call":[0,3,6]}',
    '{"brief":"Quiet","palette":"Halo","call":[0,3.0000000000000001,6]}',
  ]) {
    const result = await ask(body);
    assert.equal(result.status, 400);
    assert.deepEqual(await result.json(), { code: "input" });
  }
  assert.equal(counters.calls, 0);
  const brief = 'Echo "palette": { 1.5 } twice, with 3e0 under the bass.';
  const valid = JSON.stringify({ ...part, brief }, null, 2).replace('"palette"', '"pal\\u0065tte"');
  const run = env.AI.run;
  env.AI.run = async (...args) => {
    const { response } = await run(...args);
    return { response: JSON.stringify(response).padEnd(2048) };
  };
  assert.equal((await ask(valid)).status, 200);
  assert.equal(counters.calls, 1);
});

test("An ambiguous first comparison spends its reservation and stops before the second call", async () => {
  for (const text of [
    (bar) => '{"source_bar":0,"sour\\u0063e_bar":' + bar + '}',
    (bar) => '{"source_bar":' + bar + '.0000000000000001}',
    (bar) => " ".repeat(2048) + JSON.stringify({ source_bar: bar }),
  ]) {
    const { env, counters } = studio(2);
    const run = env.AI.run;
    env.AI.run = async (...args) => ({ response: text((await run(...args)).response.source_bar) });
    const result = await respond(request("/api/compare", { omit: false }), env);
    assert.equal(result.status, 502);
    assert.deepEqual(await result.json(), { code: "reply" });
    assert.equal((await respond(request("/api/compose", part), env)).status, 429);
    assert.equal(counters.calls, 1);
  }
});

test("A late first comparison can never dispatch the second call", async () => {
  const { env, counters } = studio(2);
  const held = Promise.withResolvers();
  const run = env.AI.run;
  env.AI.run = async (...args) => {
    const reply = await run(...args);
    await held.promise;
    return reply;
  };
  const result = await respond(request("/compare", { omit: true }), env, 30);
  assert.equal(result.status, 504);
  held.resolve();
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(counters.calls, 1);
});

test("Only a configured studio can relay a musical request. It spends one shared place.", async () => {
  const { musicRelay } = await import("../hosting/relay.js");
  const { Readable } = await import("node:stream");
  const { env, counters } = studio(1);
  const site = "https://player.example";
  const worker = "https://music.account.workers.dev";
  let sends = 0;
  const relay = musicRelay({ site, worker }, (url, init) => {
    sends++;
    assert.equal(url, worker + "/api/compose");
    assert.deepEqual(init.headers, { "Content-Type": "application/json", Origin: site });
    assert.equal(init.redirect, "error");
    return respond(new Request(url, init), env);
  });
  async function ask(source, path = "/api/compose", body = JSON.stringify(part)) {
    const req = Object.assign(Readable.from([Buffer.from(body)]), {
      url: path, complete: true, method: "POST",
      headers: { origin: source, "content-type": "application/json", cookie: "leave-this-behind" },
    });
    let status;
    await relay(req, { once() {}, writeHead(code) { status = code; }, end() {} });
    return status;
  }
  assert.equal(await ask(site), 403);
  env.STUDIO_ORIGIN = site;
  assert.equal(await ask(origin), 403);
  assert.equal(await ask(site, "/api/models"), 404);
  assert.equal(await ask(site, "/api/compose", "a".repeat(2049)), 413);
  assert.equal(await ask(site), 200);
  assert.equal(sends, 2);
  assert.equal((await respond(request("/api/compose", part), env)).status, 429);
  assert.equal(counters.calls, 1);
});

test("Only a signed take can spend the allowance at the relay host, once", async () => {
  const { musicRelay } = await import("../hosting/relay.js");
  const { Readable } = await import("node:stream");
  const { randomBytes } = await import("node:crypto");
  const { env, counters } = studio(3);
  const worker = "https://api.studio.example";
  const key = randomBytes(32).toString("hex");
  Object.assign(env, { STUDIO_ORIGIN: origin, RELAY_ORIGIN: worker, STUDIO_RELAY_KEY: key });
  let limitChecks = 0;
  env.PACE.limit = async () => ({ success: ++limitChecks < 6 });
  let sent, timing;
  async function play(secret, path = "/api/compose") {
    const relay = musicRelay({ site: origin, worker }, (url, init) => {
      sent = () => new Request(url, init);
      return respond(sent(), env).then((response) => {
        response.headers.append("Server-Timing", 'private;dur=1, model;dur=2;desc="a brief", relay;dur=9999999');
        return response;
      });
    }, secret);
    const req = Object.assign(Readable.from([Buffer.from(path === "/api/availability" ? "{}" : JSON.stringify(part))]), {
      url: path, complete: true, method: "POST",
      headers: { origin, "content-type": "application/json", "x-studio-signature": "discard" },
    });
    let status;
    await relay(req, { once() {}, writeHead(code, headers) { status = code; timing = headers["Server-Timing"]; }, end() {} });
    return status;
  }
  assert.equal(await play(""), 503);
  assert.equal(sent, undefined);
  assert.equal(await play(randomBytes(32).toString("hex")), 403);
  assert.equal(await play(randomBytes(32).toString("hex"), "/api/availability"), 403);
  assert.equal(counters.reads, 0);
  for (const source of [origin, worker]) {
    const direct = new Request(worker + "/api/compose", request("/compose", part, source));
    assert.equal((await respond(direct, env)).status, 403);
  }
  assert.equal(limitChecks, 0);
  assert.equal(await play(key), 200);
  assert.match(timing, /^pace;dur=\d+, budget;dur=\d+, model;dur=\d+, worker;dur=\d+, relay;dur=\d+$/);
  const changed = new Request(sent(), { body: JSON.stringify({ ...part, call: [1] }) });
  assert.equal((await respond(changed, env)).status, 403);
  const replay = await respond(sent(), env);
  assert.equal(replay.status, 429);
  assert.deepEqual(await replay.json(), { code: "capacity" });
  assert.equal(replay.headers.has("Retry-After"), false);
  assert.equal(counters.calls, 1);
  assert.equal(await play(key), 200);
  assert.equal(counters.calls, 2);
  assert.equal(await play(key, "/api/availability"), 200);
  assert.equal(limitChecks, 3);
  assert.equal(counters.calls, 2);
});

test("only a player with a recognized tape can request a composed entrance", async () => {
  const { env, counters } = studio(3);
  const section = { intent: "transition", style: "Original", bars: 4, bpm: 60, meter: "6/8", seed: 91 };
  const ask = (extra) => respond(request("/api/compose", { ...part, song: { ...section, ...extra } }), env);
  assert.equal((await ask({ tape: "other" })).status, 400);
  assert.equal(counters.calls, 0);
  assert.equal(Object.keys(await (await ask({})).json()).length, 6);
  const plan = { groove: "Alt-R&B", transition: "Glass cascade", lead: "Electric", contour: "fall",
    accent: "glass", color: "minor", a: "8", b: "5", c: "3", d: "1", length: 2 };
  env.AI.run = async (_, body) => {
    assert.match(body.messages[0].content, /Cloud rap/);
    assert.equal(body.max_tokens, 96);
    return { response: plan };
  };
  assert.deepEqual(await (await ask({tape:"cirrus"})).json(), plan);
  plan.c = "9";
  assert.equal((await ask({tape:"cirrus"})).status, 502);
  assert.equal((await ask({tape:"cirrus"})).status, 429);
});

test("a named groove stays with the musician while the model voices the other parts", async () => {
  const { env } = studio(5);
  const song = { intent: "directions", tape: "night-dye", style: "Original", bars: 4, bpm: 120, meter: "4/4", seed: 4055 };
  const ask = async (brief) => {
    const result = await respond(request("/compose", { ...part, brief, song }), env);
    assert.equal(result.status, 200);
    return (await result.json()).groove;
  };
  // The fixture always chooses the first available groove, Bossa.
  assert.equal(await ask("Dark R&B groove, Electric lead."), "Dark R&B");
  assert.equal(await ask("Use Drift phonk. Bell lead."), "Drift phonk");
  assert.equal(await ask("Into PBR&B · F♯ Aeolian, reply Glass"), "Alt-R&B");
  assert.equal(await ask("Avoid Witch house."), "Bossa");
  assert.equal(await ask("Drag the snare."), "Bossa");
});

test("A song transition spends one place after validating the full section", async () => {
  const { env, counters } = studio(2);
  const song = { intent: "transition", style: "Dub", bars: 16, bpm: 50, meter: "6/8", seed: 65535 };
  const ask = (section) => respond(request("/api/compose", { ...part, song: section }), env);
  for (const fields of [{ bars: 17 }, { seed: true }, { meter: "3/4" }, { track: "extra" }]) {
    assert.equal((await ask({ ...song, ...fields })).status, 400);
  }
  assert.equal(counters.calls, 0);
  const result = await ask(song);
  assert.equal(result.status, 200);
  const plan = await result.json();
  assert.deepEqual(Object.keys(plan).sort(), ["accent", "color", "contour", "groove", "lead", "transition"]);
  assert.equal(counters.calls, 1);
  env.AI.run = async () => ({ response: { ...plan, transition: "Unknown" } });
  assert.equal((await ask(song)).status, 502);
  assert.equal((await ask(song)).status, 429);
});

test("A drop writes a phrase over the transposed loop in one call", async () => {
  const { env, counters } = studio(3);
  const song = {
    intent: "drop", style: "Half-time", meter: "4/4", bars: 8, bpm: 120, seed: 42,
    tonic: "F", mode: "Original", harmony: "Sunrise", direction: "up", reply: "Offbeats", drums: false,
  };
  const ask = (changes = {}) => respond(request("/api/compose", { ...part, song: { ...song, ...changes } }), env);
  for (const invalid of [{ drums: 1 }, { harmony: "Other" }, { bpm: 96 }, { temperature: 1 }]) {
    assert.equal((await ask(invalid)).status, 400);
  }
  assert.equal(counters.calls, 0);

  let sent;
  const run = env.AI.run;
  env.AI.run = (model, options) => {
    sent = options;
    return run(model, options);
  };
  const result = await ask();
  assert.equal(result.status, 200);
  assert.match(result.headers.get("server-timing"), /^pace;dur=\d+, budget;dur=\d+, model;dur=\d+, worker;dur=\d+$/);
  assert.equal(counters.calls, 1);
  const evidence = JSON.parse(sent.messages.at(-1).content);
  assert.deepEqual(evidence.bars[1], [36, 64, 67, 70, 72]);
  assert.deepEqual(evidence.replySteps, [1, 5, 7]);
  assert.ok(sent.temperature > 0);
  assert.equal(sent.max_tokens, 96);
  const plan = await result.json();
  assert.deepEqual(plan, {
    transition: "Air", lead: "Silk", articulation: "Slide", rhythm: "Syncopated",
    a: "1", b: "1", c: "1", d: "1", accent: "harbor",
  });
  for (const invalid of [{ transition: "Roll" }, { b: "9" }]) {
    env.AI.run = async () => ({ response: { ...plan, ...invalid } });
    assert.equal((await ask()).status, 502);
  }
  assert.equal((await ask()).status, 429);
});

test("Only Auto grants the model a choice of direction. Reject malformed turns before spending.", async () => {
  const { env, counters } = studio(3);
  const song = {
    intent: "drop", style: "Half-time", meter: "4/4", bars: 8, bpm: 120, seed: 42,
    tonic: "F", mode: "Original", harmony: "Sunrise", direction: "up", reply: "Offbeats", drums: false,
  };
  const context = {
    version: 1, bars: 4, sound: "Double tide", route: "Auto", pulse: "3-3-2",
    fill: "Triplet", suggested: "Low tide", bass: true, callOn: true, silence: false,
  };
  const ask = (turn) => respond(request("/api/compose", { ...part, song: { ...song, turn } }), env);
  for (const bad of [{bars: 1}, {route: "Solo"}, {bass: 0}, {version: 2}]) {
    assert.equal((await ask({...context, ...bad})).status, 400);
  }
  assert.equal(counters.calls, 0);
  const auto = await (await ask(context)).json();
  assert.equal(auto.route, "Low tide");
  const {route, ...motif} = auto;
  assert.deepEqual(await (await ask({...context, route: "Split time"})).json(), motif);
  env.AI.run = async () => ({response: auto});
  assert.equal((await ask({...context, route: "Split time"})).status, 502);
});

test("A reserved arpeggio ending leaves every motif choice available in one call", async () => {
  const { cases, fixture } = await import("../tools/figure-study.mjs");
  const { input } = cases.find(x => x.id === "echo");
  const turn = {
    version: 1, bars: 4, sound: "Double tide", route: "Auto", pulse: "3-3-2",
    fill: "Triplet", suggested: "Low tide", bass: true, callOn: true, silence: true,
  };
  for (const route of ["llama", "compact", "clef-flash"]) {
    const { env } = studio(3);
    env.DROP_ROUTE = route;
    const calls = [];
    env.AI.run = async (_, body) => {
      calls.push(body);
      return fixture(body);
    };
    const ask = (turn) => respond(request("/compose", { ...input, song: { ...input.song, turn } }), env);
    for (const arp of [null, 8, ["8-01213212"], "4-01213212", "16-xxxxxxx", "8-xxxxxxxx",
      "8-012132124", "16-xxxxxxx4", "8-01213212\n", "8-0121321X"]) {
      assert.equal((await ask({ ...turn, arp })).status, 400);
    }
    assert.equal((await ask({ ...turn, bars: 1, route: "Fill", arp: "8-01213212" })).status, 400);
    assert.equal(calls.length, 0);
    for (const selected of [turn, { ...turn, arp: "16-01213212" },
      { ...turn, bars: 2, route: "Low tide", arp: "8-xxxxxxx0" }]) {
      const reply = await ask(selected);
      assert.equal(reply.status, 200);
      const result = await reply.json();
      assert.equal(Object.keys(result).length, selected.route === "Auto" ? 10 : 9);
      assert.equal(Object.hasOwn(result, "route"), selected.route === "Auto");
      assert.equal(Object.hasOwn(result, "arp"), false);
      const sent = calls.at(-1);
      const guide = sent.questions?.phrase.instructions ?? sent.messages[0].content;
      assert.equal(guide.includes("final beat is reserved"), Boolean(selected.arp));
      assert.equal(guide.includes("Respect all silences"), Boolean(selected.arp));
      const state = sent.state ?? JSON.parse(sent.messages[1].content);
      assert.deepEqual(state.song.turn, selected);
    }
    assert.equal(calls.length, 3);
  }
});

test("A single Clef call honors drum mutes and pinned grooves. Open briefs stay on Llama.", async () => {
  const { cases, fixture } = await import("../tools/figure-study.mjs");
  const { env } = studio(4);
  const calls = [];
  env.DROP_ROUTE = "clef-flash";
  env.AI.run = async (model, body) => {
    calls.push({ model, body });
    return fixture(body);
  };
  const ask = async (data) => (await respond(request("/api/compose", data), env)).json();
  const { input } = cases.find(x => x.id === "echo");
  const one = await ask(input);
  const two = await ask({ ...input, song: { ...input.song, seed: input.song.seed + 1 } });
  assert.equal(calls[0].model, "@cf/cloudflare/clef-flash");
  assert.equal(Object.keys(calls[0].body.questions.transition.criteria).length, 3);
  assert.equal(one.transition, "Air");
  assert.notEqual(one.a, two.a);
  const pinned = await ask(cases.find(x => x.id === "cascade").input);
  assert.equal(calls[2].body.questions.groove, undefined);
  assert.equal(pinned.groove, "Dark R&B");
  assert.equal(pinned.length, 1);
  await ask(part);
  assert.match(calls[3].model, /llama/);
  assert.equal(calls.length, 4);
});

test("An incomplete, ambiguous or unavailable decision ends the request after one call", async () => {
  const { cases, fixture } = await import("../tools/figure-study.mjs");
  const { env } = studio(5);
  env.DROP_ROUTE = "clef-flash";
  let calls = 0;
  for (const breakAnswer of [
    (a) => delete a.phrase,
    (a) => a.extra = a.accent,
    (a) => a.transition.probabilities.v0 = 0.8,
    (a) => Object.assign(a.transition.probabilities, { v0: 0.5, v1: 0.5 }),
    (a) => a.transition.choice = "v9",
  ]) {
    env.AI.run = async (_, body) => {
      calls++;
      const reply = fixture(body);
      breakAnswer(reply.answers);
      return reply;
    };
    const reply = await respond(request("/compose", cases[0].input), env);
    assert.equal(reply.status, 502);
    assert.deepEqual(await reply.json(), { code: "reply" });
  }
  assert.equal(calls, 5);
});

test("A compact reply expands only the offered phrase into the original four degrees", async () => {
  const { cases, fixture } = await import("../tools/figure-study.mjs");
  const { env } = studio(4);
  env.DROP_ROUTE = "compact";
  let sent, calls = 0;
  const phrases = ["0000", "123456", null];
  env.AI.run = async (_, body) => {
    calls++;
    sent = body;
    const { response } = fixture(body);
    if (calls > 1) response.phrase = phrases.shift();
    return { response };
  };
  const { input } = cases.find(x => x.id === "cascade");
  const ask = () => respond(request("/api/compose", input), env);
  const result = await (await ask()).json();
  assert.equal(result.groove, "Dark R&B");
  assert.equal(result.length, 1);
  const { phrase } = sent.response_format.json_schema.properties;
  assert.equal(new Set(phrase.enum).size, 8);
  assert.equal(result.a + result.b + result.c + result.d, phrase.enum[0]);
  assert.equal(JSON.parse(sent.messages[1].content).tapeStyle, "Cloud rap");
  for (let i = 0; i < 3; i++) assert.equal((await ask()).status, 502);
  assert.equal(calls, 4);
});

test("Sixty status checks leave all six music requests available to the same peer", async () => {
  const { env, counters } = studio(7);
  const config = JSON.parse(readFileSync(new URL("./wrangler.jsonc", import.meta.url), "utf8"));
  // Simulate one minute with independent counters for each configured namespace and peer.
  const counts = new Map();
  for (const { name, namespace_id, simple } of config.ratelimits) {
    assert.equal(simple.period, 60);
    env[name] = { limit: async ({ key }) => {
      const id = namespace_id + ":" + key;
      const count = (counts.get(id) ?? 0) + 1;
      counts.set(id, count);
      return { success: count <= simple.limit };
    } };
  }
  const first = "192.0.2.1", second = "192.0.2.2";
  function send(path, data, peer = first) {
    const req = request(path, data);
    req.headers.set("CF-Connecting-IP", peer);
    return respond(req, env);
  }
  const status = (peer) => send("/api/availability", {}, peer);
  const ask = (peer) => send("/api/compose", part, peer);
  assert.equal((await send("/availability", {})).status, 404);
  assert.equal((await send("/api/availability?extra=1", {})).status, 400);
  assert.equal((await send("/api/availability", "x".repeat(2048))).status, 413);
  assert.equal((await send("/api/availability", part)).status, 400);
  assert.equal(counts.size, 0);
  for (let i = 0; i < 60; i++) assert.deepEqual(await (await status()).json(), { state: "open" });
  const busy = await status();
  assert.equal(busy.status, 429);
  assert.deepEqual(await busy.json(), { code: "rate" });
  assert.equal(busy.headers.has("Retry-After"), false);
  assert.equal(counters.reads, 60);
  assert.equal(counters.calls, 0);
  assert.equal(counts.get("15327:" + first), 61);
  assert.equal(counts.has("15326:" + first), false);

  for (let i = 0; i < 6; i++) assert.equal((await ask()).status, 200);
  const limited = await ask();
  assert.equal(limited.status, 429);
  assert.deepEqual(await limited.json(), { code: "rate" });
  assert.equal(limited.headers.get("Retry-After"), "60");
  assert.equal(limited.headers.get("Cache-Control"), "no-store");
  assert.match(limited.headers.get("Server-Timing"), /^pace;dur=\d+, worker;dur=\d+$/);
  assert.equal(counts.get("15326:" + first), 7);
  assert.equal(counts.get("15327:" + first), 61);
  assert.equal(counters.calls, 6);
  assert.deepEqual(await (await status(second)).json(), { state: "single" });
  assert.equal((await ask(second)).status, 200);
  assert.equal(counters.calls, 7);
});

test("A missing status binding disables the check and leaves generation available", async () => {
  const { env, counters } = studio(1);
  delete env.STATUS_PACE;
  const result = await respond(request("/api/availability", {}), env);
  assert.equal(result.status, 503);
  assert.deepEqual(await result.json(), { code: "offline" });
  assert.equal(counters.reads, 0);
  assert.equal((await respond(request("/api/compose", part), env)).status, 200);
  assert.equal(counters.calls, 1);
});

test("Status spends no music calls. Only confirmed exhaustion pauses the studio until UTC rollover", async () => {
  const { env, counters } = studio(5);
  const status = async () => (await respond(request("/api/availability", {}), env)).json();
  const single = () => respond(request("/api/compose", part), env);
  assert.deepEqual(await status(), { state: "open" });
  assert.equal((await respond(request("/api/availability", part), env)).status, 400);
  assert.equal(counters.calls, 0);
  const run = env.AI.run;
  env.AI.run = async () => { throw new Error("3040: transient"); };
  const temporary = await single();
  assert.deepEqual(await temporary.json(), { code: "temporary" });
  assert.equal(temporary.headers.has("Retry-After"), false);
  assert.deepEqual(await status(), { state: "open" });
  env.AI.run = async () => { throw new Error("3036: free allocation exhausted"); };
  const daily = await single();
  assert.deepEqual(await daily.json(), { code: "daily" });
  assert.equal(daily.headers.has("Retry-After"), false);
  env.AI.run = run;
  assert.deepEqual(await status(), { state: "daily" });
  assert.equal((await single()).status, 429);
  assert.equal(counters.calls, 0);
  counters.day++;
  assert.deepEqual(await status(), { state: "open" });
  assert.equal((await single()).status, 200);
  assert.equal(counters.calls, 1);
});

test("Signed visitor pacing follows the browser across relays and preserves the shared ceiling", async t => {
  const { musicRelay } = await import("../hosting/relay.js");
  const { Readable } = await import("node:stream");
  const { randomBytes, createHmac } = await import("node:crypto");
  const { env, counters } = studio(20);
  const worker = "https://api.studio.example";
  const key = randomBytes(32).toString("hex");
  Object.assign(env, { STUDIO_ORIGIN: origin, RELAY_ORIGIN: worker, STUDIO_RELAY_KEY: key });
  let now = Date.now(), peer = "192.0.2.1", sent;
  t.mock.method(Date, "now", () => now);
  const visitors = new Map(), peers = new Map();
  const pace = counts => ({ limit: async ({ key }) => {
    const count = (counts.get(key) ?? 0) + 1;
    counts.set(key, count);
    return { success: count <= 6 };
  } });
  env.VISITOR_PACE = pace(visitors);
  env.PACE = pace(peers);
  const relay = musicRelay({ site: origin, worker }, (url, init) => {
    const request = new Request(url, init);
    request.headers.set("CF-Connecting-IP", peer);
    sent = request.clone();
    return respond(request, env);
  }, key);
  const body = JSON.stringify(part);
  async function ask(cookie = "", url = "/api/compose") {
    const req = Object.assign(Readable.from([Buffer.from(url.endsWith("availability") ? "{}" : body)]), {
      method: "POST", url, complete: true,
      headers: { origin, cookie, "content-type": "application/json",
        "x-studio-visitor": "0".repeat(32), "x-forwarded-for": "192.0.2.4" },
    });
    let result;
    await relay(req, { once() {}, writeHead(status, headers) {
      result = { status, cookie: headers["Set-Cookie"], retry: headers["Retry-After"] };
    }, end() {} });
    for (const name of ["cookie", "x-forwarded-for"]) assert.equal(sent.headers.has(name), false);
    return result;
  }
  const first = await ask();
  assert.equal(first.status, 200);
  assert.match(first.cookie, /^__Host-studio-pace=.*; Path=\/; Max-Age=600; Secure; HttpOnly; SameSite=Strict$/);
  const cookie = first.cookie.split(";")[0];
  const id = sent.headers.get("X-Studio-Visitor");
  assert.match(id, /^[0-9a-f]{32}$/);
  assert.ok(id !== "0".repeat(32) && !cookie.includes(id));
  for (const value of [null, "1".repeat(32)]) {
    const changed = sent.clone();
    if (value) changed.headers.set("X-Studio-Visitor", value);
    else changed.headers.delete("X-Studio-Visitor");
    assert.equal((await respond(changed, env)).status, 403);
  }
  assert.equal((await ask(cookie, "/api/availability")).cookie, undefined);
  assert.equal(sent.headers.has("X-Studio-Visitor"), false);
  for (let i = 0; i < 5; i++) assert.equal((await ask("other=x; " + cookie)).status, 200);
  assert.equal(visitors.get(id), 6);
  assert.equal((await ask()).status, 429); // Fresh browser, same shared limit.
  assert.equal(visitors.size, 2);
  peer = "192.0.2.2";
  assert.deepEqual(await ask(cookie), { status: 429, retry: "60", cookie: undefined });
  assert.equal(peers.has(peer), false);
  assert.equal(counters.calls, 6);
  const edited = cookie.slice(0, -1) + (cookie.endsWith("0") ? "1" : "0");
  assert.ok((await ask(edited)).cookie);
  assert.notEqual(sent.headers.get("X-Studio-Visitor"), id);
  now += 600000;
  assert.ok((await ask(cookie)).cookie);
  assert.notEqual(sent.headers.get("X-Studio-Visitor"), id);

  // Rehearse the deployed v1 relay independently of the new signer.
  const stamp = Math.floor(now / 1000) + "." + randomBytes(16).toString("hex");
  const url = worker + "/api/compose";
  const mac = createHmac("sha256", Buffer.from(key, "hex"))
    .update(["POST", origin, url, stamp, body].join("\n")).digest("hex");
  const prior = new Request(url, { method: "POST", body, headers: { origin, "Content-Type": "application/json",
    "X-Studio-Signature": stamp + "." + mac, "CF-Connecting-IP": peer } });
  const forged = prior.clone();
  forged.headers.set("X-Studio-Visitor", id);
  assert.equal((await respond(forged, env)).status, 403);
  assert.equal((await respond(prior, env)).status, 200);
  assert.equal(peers.get(peer), 3);
  assert.equal(counters.calls, 9);
});
