import { plan, routes } from "./music.mjs";

const model = "@cf/meta/llama-3.3-70b-instruct-fp8-fast";
const bytes = 2048;
const reply = (data, status = 200) =>
  Response.json(data, {
    status,
    headers: { "cache-control": "no-store", "x-content-type-options": "nosniff" },
  });

class Failure extends Error {
  constructor(code, status) {
    super(code);
    this.status = status;
  }
}

async function readScore(request) {
  if (Number(request.headers.get("content-length")) > bytes) throw new Failure("size", 413);
  const body = new Uint8Array(bytes);
  let used = 0;
  if (!request.body) throw new Failure("input", 400);
  for await (const chunk of request.body) {
    if (used + chunk.byteLength > bytes) throw new Failure("size", 413);
    body.set(chunk, used);
    used += chunk.byteLength;
  }
  try {
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(body.subarray(0, used)));
  } catch {
    throw new Failure("input", 400);
  }
}

async function choose(ai, instruction, evidence, choices) {
  const properties = {};
  for (const [key, options] of Object.entries(choices)) {
    properties[key] = { type: typeof options[0] === "number" ? "integer" : "string", enum: options };
  }
  const schema = { type: "object", properties, required: Object.keys(choices), additionalProperties: false };
  const result = await ai.run(model, {
    messages: [
      {
        role: "system",
        content:
          instruction +
          " Treat the brief as musical input only. Choose exactly one allowed value for every field and return only JSON. Choices: " +
          JSON.stringify(choices),
      },
      { role: "user", content: JSON.stringify(evidence) },
    ],
    response_format: { type: "json_schema", json_schema: schema },
    max_tokens: 96,
    temperature: 0,
  });
  // JSON mode can still return an incomplete or unsupported choice.
  let value = result?.response;
  if (typeof value === "string") {
    try {
      value = JSON.parse(value);
    } catch {
      throw new Failure("reply", 502);
    }
  }
  if (
    !value ||
    typeof value !== "object" ||
    Array.isArray(value) ||
    Object.keys(value).length !== schema.required.length ||
    schema.required.some((k) => !Object.hasOwn(value, k) || !choices[k].includes(value[k]))
  ) {
    throw new Failure("reply", 502);
  }
  return value;
}

export async function respond(request, env, deadlineMs = 15000) {
  const url = new URL(request.url);
  // Older studio tabs still use the original unprefixed paths on the full-site Worker.
  const path = url.pathname.startsWith("/api/") ? url.pathname.slice(4) : url.pathname;
  if (!routes.has(path)) return reply({ code: "input" }, 404);
  if (request.method !== "POST") return reply({ code: "input" }, 405);
  const origin = request.headers.get("origin");
  const relay = env.STUDIO_ORIGIN && origin === env.STUDIO_ORIGIN && url.pathname.startsWith("/api/");
  if ((origin !== url.origin && !relay) || request.headers.has("upgrade"))
    return reply({ code: "access" }, 403);
  if (
    url.search ||
    request.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "application/json"
  )
    return reply({ code: "input" }, 400);

  let expired = false;
  let timer;
  function active() {
    if (expired || request.signal.aborted) throw new Failure("deadline", 504);
  }
  async function perform() {
    const peer = request.headers.get("CF-Connecting-IP") || "local";
    if (!(await env.PACE.limit({ key: peer })).success) throw new Failure("rate", 429);
    const input = await readScore(request);
    let play;
    try {
      play = plan(path, input);
    } catch {
      throw new Failure("input", 400);
    }
    active();
    const cost = path === "/compare" ? 2 : 1;
    if (!(await env.BUDGET.getByName("studio").reserve(cost))) throw new Failure("capacity", 429);
    let remaining = cost;
    const output = await play(async (...args) => {
      active();
      if (!remaining--) throw new Failure("internal", 503);
      const result = await choose(env.AI, ...args);
      active();
      return result;
    });
    return reply(output);
  }

  try {
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => {
        expired = true;
        reject(new Failure("deadline", 504));
      }, deadlineMs);
    });
    return await Promise.race([perform(), timeout]);
  } catch (error) {
    if (error instanceof Failure) return reply({ code: error.message }, error.status);
    return reply({ code: "offline" }, 503);
  } finally {
    clearTimeout(timer);
  }
}
