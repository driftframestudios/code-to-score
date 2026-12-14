// Only local guidance reaches the status line. A server message may contain a private brief.
const proposals = (() => {
  const hosted = !!document.querySelector('meta[name="hosted-ai"][content="cloudflare"]');
  const ask = hosted ? "Ask Cloudflare AI" : "Ask local AI";
  const provider = hosted ? "Cloudflare Workers AI" : "Local AI";

  /** @param {string} id @param {string} inputs */
  function disclose(id, inputs) {
    if (!hosted) return;
    const control = document.getElementById(id);
    const note = document.createElement("p");
    note.className = "ai-scope";
    note.id = "ai-scope";
    note.textContent = `When you ask for an AI answer, the studio sends ${inputs} to Cloudflare. Audio stays in your browser.`;
    document.getElementById("ai-wait")?.before(note);
    if (control) {
      control.textContent = ask;
      control.setAttribute("aria-describedby", note.id);
    }
  }

  const guidance = new Map([
    ["input", "Check the selected parts and input, then ask again."],
    ["size", "Shorten the request and try again."],
    ["reply", "The answer didn’t match the musical choices. Ask for a fresh take."],
    ["busy", "Wait for the current request or cancel it before asking again."],
    ["stale", "Review the current selection and source access before asking again."],
    ["cooling", "The studio paused requests after repeated failures."],
  ]);
  const service = hosted
    ? new Map([
        ["access", "Open this studio on its own site to ask Cloudflare AI."],
        ["rate", "The studio reached its AI limit for this minute."],
        ["capacity", "The studio used today’s AI allowance."],
        ["deadline", "Cloudflare AI took too long. Try another take later."],
      ])
    : new Map([
        ["access", "Open this room at the loopback address printed by the studio."],
        ["offline", "Start Ollama locally and check that it’s running."],
        ["identity", "Check the installed model name and digest against the gateway guide."],
        ["capacity", "Check the model’s context and memory limits. Close other models in Ollama."],
        ["deadline", "The request timed out. Let the model finish loading before you try again."],
        ["auth", "Restart the studio with OLLAMA_API_KEY unset."],
        ["internal", "Check the local studio setup before trying again."],
        ["studio", "Check that the local studio is running, then try again."],
      ]);
  class Notice extends Error {
    /** @param {string} code @param {number} [wait] */
    constructor(code, wait = 0) {
      const pause = Number.isInteger(wait) && wait > 0 && wait <= 10000 ? Math.ceil(wait / 1000) : 0;
      const advice =
        guidance.get(code) ??
        service.get(code) ??
        (hosted
          ? "Cloudflare AI is unavailable. Try again later."
          : "Check the local studio diagnostics before trying again.");
      super(advice + (pause ? ` Retry in ${pause} s.` : ""));
    }
  }

  /** @param {"/duet"|"/arrange"|"/voicing"|"/compose"|"/compare"} path @param {string} body @param {AbortSignal} signal */
  async function request(path, body, signal) {
    let response;
    try {
      response = await fetch(path, {
        method: "POST",
        mode: "same-origin",
        redirect: "error",
        referrerPolicy: "origin",
        headers: { "Content-Type": "application/json" },
        body,
        signal,
      });
    } catch {
      throw new Notice(signal.aborted ? "deadline" : "studio");
    }
    const result = await response.json().catch(() => null);
    if (signal.aborted) throw new Notice("deadline");
    if (!response.ok) throw new Notice(result?.code, result?.retry_after_ms);
    if (!result || typeof result !== "object") throw new Notice("reply");
    return result;
  }

  const rooms = /** @type {const} */ ({
    "/compose": "freeplay",
    "/arrange": "sketch",
    "/compare": "listening",
    "/duet": "duet",
    "/voicing": "voicing",
  });
  let owner = /** @type {AbortSignal | undefined} */ (undefined);
  /** @param {keyof typeof rooms} path @param {string} body @param {AbortSignal} signal */
  async function send(path, body, signal) {
    const panel = document.getElementById("ai-wait");
    if (!panel || signal.aborted) throw new Notice("studio");
    owner = signal;
    showAIWait(panel, rooms[path]);
    const release = () => {
      if (owner !== signal) return;
      owner = undefined;
      hideAIWait(panel);
    };
    signal.addEventListener("abort", release, { once: true });
    try {
      return await request(path, body, signal);
    } finally {
      signal.removeEventListener("abort", release);
      release();
    }
  }
  /** @param {unknown} error */
  function recovery(error) {
    return error instanceof Notice ? error.message : new Notice("reply").message;
  }
  return { send, recovery, hosted, ask, provider, disclose };
})();
