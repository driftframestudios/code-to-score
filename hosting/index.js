// Serve only files in the generated site. No model, user session or filesystem endpoint.
require("./runtime.cjs");
const { createHash } = require("node:crypto");
const { brotliCompressSync, createGzip } = require("node:zlib");
const { createServer } = require("node:http");
const { createReadStream, readFileSync } = require("node:fs");
const { join, extname } = require("node:path");

const root = join(__dirname, "site");
const types = {
  ".json": "application/json; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".wav": "audio/wav",
};
const files = new Map();
const inventory = require("./inventory.json");
for (const [name, digest] of Object.entries(inventory)) {
  const type = types[extname(name)] ||
    ((name === "robots.txt" || name === "llms.txt" || name.endsWith("LICENSE")) && "text/plain; charset=utf-8");
  if (!type || !/^[a-zA-Z0-9_-][a-zA-Z0-9._-]*(\/[a-zA-Z0-9_-][a-zA-Z0-9._-]*)*$/.test(name)) {
    throw new Error("Unrecognized studio file. Upload the complete Node ZIP.");
  }
  const path = join(root, name);
  const data = readFileSync(path);
  if (createHash("sha256").update(data).digest("hex") !== digest) {
    throw new Error(`Restore ${name} from the same release before starting the studio.`);
  }
  // Keep just the two opening documents compressed in memory across cold visits.
  const br = name === "index.html" || name === "freeplay.html" ? brotliCompressSync(data) : null;
  const file = { path, type, size: data.length, br, digest };
  const parts = name.split("/");
  if (parts[0] === "sounds") {
    const expected = digest.slice(0, 24);
    if (parts.length === 3 ? parts[1] !== expected : parts[1] !== expected + ".js") {
      throw new Error("The sound URL must match the file in the release inventory.");
    }
    // Query-addressed tabs must request the matching version of a companion.
    if (parts.length === 3) files.set("/" + parts[2], file);
  }
  // Previously shared cards use the unversioned path with a query string.
  const cover = /^identity\/(social|cards\/[\w-]+)-([a-f0-9]{12})\.png$/.exec(name);
  if (cover) {
    if (cover[2] !== digest.slice(0, 12)) throw new Error("Check the preview image version.");
    files.set("/identity/" + cover[1] + ".png", file);
  }
  files.set("/" + name, file);
}
if (!files.has("/index.html") || !files.has("/release.json")) {
  throw new Error("The studio entry or release marker is missing.");
}
// Redirect only names in the published inventory. Keep API requests and audio ranges separate.
const redirects = new Map();
for (const [source, address] of Object.entries(require("./routes.json"))) {
  if (!source.endsWith(".html") || !files.has(source) || files.has(address) ||
      !/^\/(?:[a-zA-Z0-9_-]+(?:\/[a-zA-Z0-9_-]+)*)?$/.test(address) || address.startsWith("/api/")) {
    throw new Error("Check the page addresses in this Node ZIP.");
  }
  files.set(address, files.get(source));
  redirects.set(source, address);
  if (address !== "/") redirects.set(address + "/", address);
}
const { studioRelay } = require("./package.json");
const relay = studioRelay && require("./relay.js").musicRelay(studioRelay);
const revision = require("./site/release.json").revision ?? "local build";
if (process.argv.includes("--verify")) {
  console.log("Packaged files match the build inventory for", revision, "on Node", process.version);
  console.log("For a local preview, run npm start.");
  process.exit(0);
}

const server = createServer((req, res) => {
  if (relay && req.url.startsWith("/api/")) return relay(req, res);
  if (req.method !== "GET" && req.method !== "HEAD") return res.writeHead(405, { Allow: "GET, HEAD" }).end();
  const key = req.url.split("?")[0];
  const address = redirects.get(key);
  if (address) {
    const location = address + req.url.slice(key.length);
    return res.writeHead(308, { Location: location, "Cache-Control": "no-store" }).end();
  }
  const file = files.get(key);
  if (!file) return res.writeHead(404, { "Cache-Control": "no-store" }).end();
  // A tab opened before an upload may still request an older bank. Keep its
  // cache key clear for rollback. Bare aliases predate the current audio format.
  if (key.endsWith(".js") || key.endsWith(".wav")) {
    const requested = new URLSearchParams(req.url.slice(key.length)).get("v");
    const alias = key.endsWith(".js") && !key.startsWith("/sounds/");
    if ((alias || requested !== null) && requested !== file.digest.slice(0, 24)) {
      return res.writeHead(409, { "Cache-Control": "no-store" }).end();
    }
  }
  const { path, size, type } = file;
  res.setHeader("Content-Type", type);
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader(
    "Cache-Control",
    key.startsWith("/sounds/") ? "public, max-age=31536000, immutable" : "no-cache",
  );
  let start = 0,
    end = size - 1;
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || "");
  if (type === "audio/wav") {
    res.setHeader("Accept-Ranges", "bytes");
    if (range && req.method === "GET" && (range[1] || range[2])) {
      start = range[1] ? Number(range[1]) : Math.max(0, size - Number(range[2]));
      if (range[1] && range[2]) end = Math.min(end, Number(range[2]));
      if (start > end) return res.writeHead(416, { "Content-Range": "bytes */" + size }).end();
      res.statusCode = 206;
      res.setHeader("Content-Range", `bytes ${start}-${end}/${size}`);
    }
  }
  const text = type.startsWith("text/");
  if (text) res.setHeader("Vary", "Accept-Encoding");
  const accepts = (req.headers["accept-encoding"] || "").toLowerCase().split(",").map(v => v.trim());
  if (file.br && accepts.includes("br")) {
    res.setHeader("Content-Encoding", "br");
    res.setHeader("Content-Length", file.br.length);
    return res.end(req.method === "HEAD" ? undefined : file.br);
  }
  const gzip = text && accepts.includes("gzip");
  if (gzip) res.setHeader("Content-Encoding", "gzip");
  else res.setHeader("Content-Length", end - start + 1);
  if (req.method === "HEAD") return res.end();
  const fileStream = createReadStream(path, { start, end });
  res.on("close", () => fileStream.destroy());
  fileStream.on("error", () => res.destroy());
  if (gzip) fileStream.pipe(createGzip().on("error", () => res.destroy())).pipe(res);
  else fileStream.pipe(res);
});
server.listen(Number(process.env.PORT || 3000), "0.0.0.0", () => {
  console.log("Code to Score listening on", server.address().port, "for", revision, "on Node", process.version);
});
