require("../hosting/runtime.cjs");
// node --test tests/relay.test.cjs
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { randomBytes } = require("node:crypto");
const { EventEmitter } = require("node:events");
const { Readable } = require("node:stream");
const { setImmediate } = require("node:timers/promises");
const { musicRelay } = require("../hosting/relay.js");

const site = "https://studio.example";
const worker = "https://api.studio.example";
const statusPath = "/api/availability";
const fresh = "X-Studio-Fresh-Ms";
const midnight = Date.UTC(2026, 11, 17);
const key = randomBytes(32).toString("hex");
const studio = (send) => musicRelay({ site, worker }, send, key);
const status = (state) => Response.json({ state }, { headers: { "Server-Timing": "worker;dur=17" } });

async function ask(relay, options = {}) {
  const { url = statusPath, body = "{}", method = "POST", headers, complete = true, res = new EventEmitter() } = options;
  const req = Object.assign(Readable.from([Buffer.from(body)]), {
    url, method, complete, headers: { origin: site, "content-type": "application/json", ...headers },
  });
  let result;
  res.writeHead = (code, fields) => { result = { code, headers: fields }; };
  res.end = (text) => { result.body = JSON.parse(text); };
  await relay(req, res);
  if (result) assert.equal(result.headers["Cache-Control"], "no-store");
  return result;
}

test("Only a complete, authorized {} can reuse public state. Hits age without replaying Worker timings.", async (t) => {
  let now = midnight;
  t.mock.method(Date, "now", () => now);
  const calls = [];
  const relay = studio((url, init) => {
    calls.push({ url, ...init });
    return status(calls.length === 1 ? "open" : "single");
  });
  const first = await ask(relay, { headers: { cookie: "discard", "x-studio-signature": "discard" } });
  assert.deepEqual(first.body, { state: "open" });
  assert.equal(first.headers[fresh], "15000");
  assert.match(first.headers["Server-Timing"], /^worker;dur=17, relay;dur=\d+$/);
  assert.equal(calls[0].url, worker + statusPath);
  assert.equal(calls[0].body.toString(), "{}");
  assert.equal(calls[0].headers.cookie, undefined);
  assert.match(calls[0].headers["X-Studio-Signature"], /^\d{10}\.[a-f0-9]{32}\.[a-f0-9]{64}$/);
  for (const [request, code] of [
    [{ url: statusPath + "?v=1" }, 404], [{ method: "GET" }, 405],
    [{ headers: { origin: worker } }, 403], [{ headers: { upgrade: "websocket" } }, 403],
    [{ headers: { "content-type": "text/plain" } }, 400], [{ headers: { "content-length": "2049" } }, 413],
    [{ headers: { "content-length": "3" } }, 400], [{ complete: false }, 400], [{ body: "a".repeat(2049) }, 413],
    [{ body: "" }, 400], [{ body: "{ }" }, 400], [{ body: '{"brief":"private"}' }, 400],
  ]) {
    const refused = await ask(relay, request);
    assert.equal(refused.code, code);
    assert.equal(refused.headers[fresh], undefined);
  }
  now += 14999;
  const hit = await ask(relay);
  assert.deepEqual(hit.body, first.body);
  assert.equal(hit.headers[fresh], "1");
  assert.match(hit.headers["Server-Timing"], /^relay;dur=\d+$/);
  assert.equal(calls.length, 1);
  now++;
  assert.deepEqual((await ask(relay)).body, { state: "single" });
  assert.equal(calls.length, 2);
  assert.notEqual(calls[1].headers["X-Studio-Signature"], calls[0].headers["X-Studio-Signature"]);
});

test("Concurrent checks share a deadline independent of the first browser and recover from a hung read", async (t) => {
  t.mock.timers.enable({ apis: ["Date", "setTimeout"], now: midnight });
  const calls = [];
  const relay = studio((_, { signal }) => {
    const turn = Promise.withResolvers();
    calls.push({ signal, ...turn });
    return turn.promise;
  });
  const res = new EventEmitter();
  const first = ask(relay, { res });
  const second = ask(relay);
  await setImmediate();
  assert.equal(calls.length, 1);
  res.destroyed = true;
  res.emit("close");
  assert.equal(calls[0].signal.aborted, false);
  t.mock.timers.tick(700);
  calls[0].resolve(status("daily"));
  assert.equal(await first, undefined);
  const shared = await second;
  assert.deepEqual(shared.body, { state: "daily" });
  assert.equal(shared.headers[fresh], "14300");
  t.mock.timers.tick(14300);
  const hung = Promise.all([ask(relay), ask(relay)]);
  await setImmediate();
  assert.equal(calls.length, 2);
  t.mock.timers.tick(3000);
  assert.equal(calls[1].signal.aborted, true);
  assert.deepEqual((await hung).map((r) => r.code), [503, 503]);
  const next = ask(relay);
  await setImmediate();
  calls[2].resolve(status("open"));
  assert.deepEqual((await next).body, { state: "open" });
  calls[1].resolve(status("daily"));
  assert.deepEqual((await ask(relay)).body, { state: "open" });
  assert.equal(calls.length, 3);
});

test("Unknown state, extra fields, invalid JSON and errors never become availability", async () => {
  const replies = [
    Response.json({ state: "private" }), Response.json({ state: "daily", count: 5 }),
    Response.json(null), Response.json(["open"]), Response.json({ state: "open" }, { status: 202 }),
    new Response('{"state":"open"}'), new Response("{", { headers: { "Content-Type": "application/json" } }),
    Response.json({ code: "rate", detail: "discard" }, { status: 429 }), status("single"),
  ];
  const relay = studio(() => replies.shift());
  for (const code of [503, 503, 503, 503, 503, 503, 503, 429]) {
    const result = await ask(relay);
    assert.equal(result.code, code);
    if (code === 429) assert.deepEqual(result.body, { code: "rate" });
    assert.equal(result.headers[fresh], undefined);
  }
  assert.deepEqual((await ask(relay)).body, { state: "single" });
  assert.deepEqual((await ask(relay)).body, { state: "single" });
});

test("UTC rollover clears a cached refusal and suppresses even a late in-flight refusal", async (t) => {
  let now = midnight - 25;
  t.mock.method(Date, "now", () => now);
  const held = Promise.withResolvers();
  const replies = [status("daily"), status("open"), held.promise, status("single")];
  const relay = studio(() => replies.shift());
  assert.equal((await ask(relay)).headers[fresh], "25");
  now = midnight;
  assert.deepEqual((await ask(relay)).body, { state: "open" });
  now += 86400000 - 10;
  const pending = ask(relay);
  await setImmediate();
  now += 10;
  held.resolve(status("daily"));
  assert.equal((await pending).code, 503);
  assert.deepEqual((await ask(relay)).body, { state: "single" });
});

test("Music dispatch and the subsequent refusal each supersede checks already in flight", async () => {
  for (const code of ["single", "daily"]) {
    const before = Promise.withResolvers(), during = Promise.withResolvers(), music = Promise.withResolvers();
    const replies = [before.promise, during.promise, status(code)];
    const relay = studio((url) => url.endsWith(statusPath) ? replies.shift() : music.promise);
    const early = ask(relay);
    await setImmediate();
    const take = ask(relay, { url: "/api/compare" });
    await setImmediate();
    before.resolve(status("open"));
    assert.equal((await early).code, 503);
    const late = ask(relay);
    await setImmediate();
    music.resolve(Response.json({ code }, { status: 429 }));
    assert.deepEqual((await take).body, { code });
    during.resolve(status("open"));
    assert.equal((await late).code, 503);
    assert.deepEqual((await ask(relay)).body, { state: code });
  }
});

test("Identical music POSTs stay separate and cancellable. Even a lost reply invalidates cached state.", async () => {
  const calls = [];
  let checks = 0;
  const relay = studio((url, { signal }) => {
    if (url.endsWith(statusPath)) return status(++checks === 1 ? "open" : "single");
    const turn = Promise.withResolvers();
    calls.push({ signal, ...turn });
    signal.addEventListener("abort", () => turn.reject(signal.reason));
    return turn.promise;
  });
  assert.deepEqual((await ask(relay)).body, { state: "open" });
  const res = new EventEmitter(), url = "/api/compose";
  const first = ask(relay, { url, res }), second = ask(relay, { url });
  await setImmediate();
  assert.equal(calls.length, 2);
  res.destroyed = true;
  res.emit("close");
  assert.equal(await first, undefined);
  assert.equal(calls[1].signal.aborted, false);
  calls[1].reject(new Error("lost"));
  assert.equal((await second).code, 503);
  assert.equal(calls.length, 2);
  assert.deepEqual((await ask(relay)).body, { state: "single" });
  const third = ask(relay, { url });
  await setImmediate();
  calls[2].resolve(Response.json({ note: 66 }));
  assert.deepEqual((await third).body, { note: 66 });
  await ask(relay);
  assert.equal(checks, 3);
});

test("Only the Worker's exact one-minute pacing refusal carries Retry-After", async () => {
  for (const [http, code, value, expected] of [
    [429, "rate", "60", "60"], [429, "rate", "060"], [429, "rate", "60, 60"],
    [429, "temporary", "60"], [429, "daily", "60"], [503, "rate", "60"], [200, "rate", "60"],
  ]) {
    const relay = studio(() => Response.json({ code }, { status: http, headers: { "Retry-After": value } }));
    const result = await ask(relay, { url: "/api/duet" });
    assert.equal(result.code, http);
    assert.equal(result.headers["Retry-After"], expected);
    assert.equal(result.headers[fresh], undefined);
  }
  const busy = studio(() => Response.json({ code: "rate" }, { status: 429, headers: { "Retry-After": "60" } }));
  assert.equal((await ask(busy)).headers["Retry-After"], undefined);
});
