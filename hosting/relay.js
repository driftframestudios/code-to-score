// A single, optional server-to-server hop for managed hosts that receive /api/*.
// Never replay a failed POST. The Worker may have reserved a call already.
const { createHmac, randomBytes, timingSafeEqual } = require("node:crypto");
const paths = new Set(["availability", "compose", "duet", "arrange", "voicing", "compare"].map(name => "/api/" + name));
const statusPath = "/api/availability";
const lifetime = 15000, day = 86400000;

// The relay issues a ten-minute pacing ticket only on generation. The Worker
// receives a separate pseudonym. Neither value grants access or reserves budget.
function visitorTicket(cookies, secret, site) {
  const now = Math.floor(Date.now() / 1000);
  const ttl = 600;
  const tag = (purpose, value) => createHmac("sha256", secret)
    .update(purpose + "\n" + site + "\n" + value).digest("hex");
  const match = /(?:^|;\s*)__Host-studio-pace=(\d{10}):([a-f0-9]{32}):([a-f0-9]{64})(?=;|$)/.exec(cookies);
  if (match && Number(match[1]) > now && Number(match[1]) <= now + ttl) {
    const value = match[1] + ":" + match[2];
    if (timingSafeEqual(Buffer.from(match[3]), Buffer.from(tag("ticket", value))))
      return { id: tag("visitor", value).slice(0, 32) };
  }
  const value = (now + ttl) + ":" + randomBytes(16).toString("hex");
  return {
    id: tag("visitor", value).slice(0, 32),
    cookie: "__Host-studio-pace=" + value + ":" + tag("ticket", value)
      + "; Path=/; Max-Age=" + ttl + "; Secure; HttpOnly; SameSite=Strict",
  };
}

function musicRelay({ site, worker }, send = fetch, key = process.env.STUDIO_RELAY_KEY) {
  const signed = worker === "https://api." + new URL(site).hostname;
  if (new URL(site).origin !== site || !site.startsWith("https://") || site === worker ||
      (!signed && !/^https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev$/.test(worker))) {
    throw new Error("Set the studio origin and the separate HTTPS Worker address at build time.");
  }

  async function post(path, payload, signal, visitor) {
    const headers = { "Content-Type": "application/json", Origin: site };
    if (signed) {
      const stamp = Math.floor(Date.now() / 1000) + "." + randomBytes(16).toString("hex");
      const version = visitor ? "v2." : "";
      if (visitor) headers["X-Studio-Visitor"] = visitor;
      const mac = createHmac("sha256", Buffer.from(key, "hex"))
        .update(visitor ? "v2\n" + visitor + "\n" : "")
        .update("POST\n" + site + "\n" + worker + path + "\n" + stamp + "\n")
        .update(payload).digest("hex");
      headers["X-Studio-Signature"] = version + stamp + "." + mac;
    }
    const response = await send(worker + path, {
      method: "POST", headers, body: payload, redirect: "error", signal,
    });
    if (response.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "application/json")
      throw new Error("Unavailable music service");
    const data = await response.json();
    signal.throwIfAborted();
    return {
      status: response.status, data,
      timing: response.headers.get("Server-Timing") ?? "",
      retry: response.headers.get("Retry-After"),
    };
  }

  // One public reading per relay. A visitor leaving must not cancel another visitor's check.
  let reading;
  function invalidate() {
    reading?.controller?.abort();
    reading = undefined;
  }

  async function check(current) {
    const controller = current.controller = new AbortController();
    const { signal } = controller;
    const timeout = setTimeout(() => controller.abort(), 3000);
    try {
      const stopped = new Promise((_, reject) =>
        signal.addEventListener("abort", () => reject(signal.reason), { once: true }));
      const result = await Promise.race([post(statusPath, Buffer.from("{}"), signal), stopped]);
      // Every waiter sees the result. Share only public codes, even on failure.
      if (result.status >= 400) {
        const { status, data, timing } = result;
        if (["access", "input", "size", "rate", "offline", "deadline"].includes(data?.code))
          return { status, data: { code: data.code }, timing };
        throw new Error("Unknown status failure");
      }
      const data = result.data;
      if (result.status !== 200 || !data || typeof data !== "object" || Array.isArray(data) ||
          Object.keys(data).length !== 1 || !Object.hasOwn(data, "state") ||
          !["open", "single", "daily"].includes(data.state)) throw new Error("Unknown studio state");
      current.state = data.state;
      return result;
    } finally {
      clearTimeout(timeout);
      // Only state and its expiry survive. A failed read can be retried immediately.
      delete current.controller;
      delete current.pending;
    }
  }

  return async (req, res) => {
    const started = performance.now();
    let cookie;
    const finish = (status, data, { timing = "", fresh, retry } = {}) => {
      if (res.destroyed) return;
      // Keep only known integer durations. Never forward arbitrary response headers.
      const stages = new Map();
      for (const field of timing.split(",")) {
        const match = /^(pace|budget|model|worker);dur=(\d{1,5})$/.exec(field.trim());
        if (match) stages.set(match[1], match[2]);
      }
      stages.set("relay", Math.round(performance.now() - started));
      res.writeHead(status, {
        ...(cookie && { "Set-Cookie": cookie }),
        ...(fresh !== undefined && { "X-Studio-Fresh-Ms": String(fresh) }),
        ...(status === 429 && data?.code === "rate" && retry === "60" && { "Retry-After": "60" }),
        "Server-Timing": Array.from(stages, ([name, ms]) => name + ";dur=" + ms).join(", "),
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
      });
      res.end(JSON.stringify(data));
    };
    if (!paths.has(req.url)) return finish(404, { code: "input" });
    if (req.method !== "POST") return finish(405, { code: "input" });
    if (req.headers.origin !== site || req.headers.upgrade !== undefined) return finish(403, { code: "access" });
    if (req.headers["content-type"]?.split(";")[0].trim().toLowerCase() !== "application/json")
      return finish(400, { code: "input" });

    if (Number(req.headers["content-length"]) > 2048) return finish(413, { code: "size" });

    if (signed && !/^[0-9a-f]{64}$/.test(key ?? "")) return finish(503, { code: "offline" });

    try {
      const body = Buffer.alloc(2048);
      let size = 0;
      for await (const chunk of req.iterator({ destroyOnReturn: false })) {
        if (size + chunk.length > body.length) return finish(413, { code: "size" });
        size += chunk.copy(body, size);
      }
      if (!size || !req.complete || res.destroyed ||
          (req.headers["content-length"] !== undefined && Number(req.headers["content-length"]) !== size))
        return finish(400, { code: "input" });
      const payload = body.subarray(0, size);
      if (req.url === statusPath) {
        if (!payload.equals(Buffer.from("{}"))) return finish(400, { code: "input" });
        const now = Date.now();
        if (reading && (reading.expires <= now || reading.expires > now + lifetime)) invalidate();
        if (!reading?.state && !reading?.pending) {
          reading = { expires: Math.min(now + lifetime, (Math.floor(now / day) + 1) * day) };
          reading.pending = check(reading);
        }
        const current = reading;
        const result = current.pending && await current.pending;
        const fresh = current.expires - Date.now();
        if (current !== reading || fresh <= 0 || fresh > lifetime) return finish(503, { code: "offline" });
        if (result?.status >= 400) return finish(result.status, result.data, { timing: result.timing });
        return finish(200, { state: current.state }, { timing: result?.timing, fresh });
      }

      // A reservation can succeed even if its reply is lost. Discard checks from
      // both before dispatch and while the Worker was deciding the request.
      const visitor = signed && visitorTicket(req.headers.cookie ?? "", Buffer.from(key, "hex"), site);
      cookie = visitor?.cookie;
      const cancel = new AbortController();
      res.once("close", () => cancel.abort());
      invalidate();
      try {
        const signal = AbortSignal.any([cancel.signal, AbortSignal.timeout(16000)]);
        const result = await post(req.url, payload, signal, visitor?.id);
        finish(result.status, result.data, result);
      } finally {
        invalidate();
      }
    } catch {
      finish(503, { code: "offline" });
    }
  };
}

module.exports = { musicRelay };
