// A single, optional server-to-server hop for managed hosts that receive /api/*.
// Never replay a failed POST. The Worker may have reserved a call already.
const paths = new Set(["compose", "duet", "arrange", "voicing", "compare"].map(name => "/api/" + name));

function musicRelay({ site, worker }, send = fetch) {
  if (new URL(site).origin !== site || !site.startsWith("https://") || site === worker ||
      !/^https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev$/.test(worker)) {
    throw new Error("Set the studio origin and the separate HTTPS Worker address at build time.");
  }

  return async (req, res) => {
    const finish = (status, data) => {
      if (res.destroyed) return;
      res.writeHead(status, {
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
      const response = await send(worker + req.url, {
        method: "POST",
        headers: { "Content-Type": "application/json", Origin: site },
        body: body.subarray(0, size),
        redirect: "error",
        signal: AbortSignal.any([cancel.signal, AbortSignal.timeout(16000)]),
      });
      if (!response.headers.get("content-type")?.startsWith("application/json"))
        throw new Error("Unavailable music service");
      finish(response.status, await response.json());
    } catch {
      finish(503, { code: "offline" });
    }
  };
}

module.exports = { musicRelay };
