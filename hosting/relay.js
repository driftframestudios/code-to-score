// A single, optional server-to-server hop for managed hosts that receive /api/*.
// Never replay a failed POST. The Worker may have reserved a call already.
const { createHmac, randomBytes } = require("node:crypto");
const paths = new Set(["availability", "compose", "duet", "arrange", "voicing", "compare"].map(name => "/api/" + name));

function musicRelay({ site, worker }, send = fetch, key = process.env.STUDIO_RELAY_KEY) {
  const signed = worker === "https://api." + new URL(site).hostname;
  if (new URL(site).origin !== site || !site.startsWith("https://") || site === worker ||
      (!signed && !/^https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev$/.test(worker))) {
    throw new Error("Set the studio origin and the separate HTTPS Worker address at build time.");
  }

  return async (req, res) => {
    const started = performance.now();
    const finish = (status, data, timing = "") => {
      if (res.destroyed) return;
      // Keep only known integer durations. Never forward arbitrary response headers.
      const stages = new Map();
      for (const field of timing.split(",")) {
        const match = /^(pace|budget|model|worker);dur=(\d{1,5})$/.exec(field.trim());
        if (match) stages.set(match[1], match[2]);
      }
      stages.set("relay", Math.round(performance.now() - started));
      res.writeHead(status, {
        "Server-Timing": Array.from(stages, ([name, ms]) => name + ";dur=" + ms).join(", "),
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
      });
      res.end(JSON.stringify(data));
    };
    if (!paths.has(req.url)) return finish(404, { code: "input" });
    if (req.method !== "POST") return finish(405, { code: "input" });
    if (req.headers.origin !== site) return finish(403, { code: "access" });
    if (req.headers["content-type"]?.split(";")[0].trim().toLowerCase() !== "application/json")
      return finish(400, { code: "input" });

    if (Number(req.headers["content-length"]) > 2048) return finish(413, { code: "size" });

    if (signed && !/^[0-9a-f]{64}$/.test(key ?? "")) return finish(503, { code: "offline" });

    const cancel = new AbortController();
    res.once("close", () => cancel.abort());
    try {
      const body = Buffer.alloc(2048);
      let size = 0;
      for await (const chunk of req.iterator({ destroyOnReturn: false })) {
        if (size + chunk.length > body.length) return finish(413, { code: "size" });
        size += chunk.copy(body, size);
      }
      if (!size || !req.complete || res.destroyed) return finish(400, { code: "input" });
      const payload = body.subarray(0, size);
      const headers = { "Content-Type": "application/json", Origin: site };
      if (signed) {
        const stamp = Math.floor(Date.now() / 1000) + "." + randomBytes(16).toString("hex");
        const mac = createHmac("sha256", Buffer.from(key, "hex"))
          .update("POST\n" + site + "\n" + worker + req.url + "\n" + stamp + "\n")
          .update(payload).digest("hex");
        headers["X-Studio-Signature"] = stamp + "." + mac;
      }
      const response = await send(worker + req.url, {
        method: "POST",
        headers, body: payload,
        redirect: "error",
        signal: AbortSignal.any([cancel.signal, AbortSignal.timeout(16000)]),
      });
      if (!response.headers.get("content-type")?.startsWith("application/json"))
        throw new Error("Unavailable music service");
      finish(response.status, await response.json(), response.headers.get("Server-Timing") ?? "");
    } catch {
      finish(503, { code: "offline" });
    }
  };
}

module.exports = { musicRelay };
