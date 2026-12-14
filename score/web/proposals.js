// Only local guidance reaches the status line. A server message may contain a private brief.
const proposals = (() => {
  const guidance = new Map([
    ["input", "Check the selected parts and input, then ask again."],
    ["size", "Shorten the request and try again."],
    ["access", "Open this room at the loopback address printed by the studio."],
    ["offline", "Start Ollama locally and check that it’s running."],
    ["identity", "Check the installed model name and digest against the gateway guide."],
    ["capacity", "Check the model’s context and memory limits. Close other models in Ollama."],
    ["reply", "The answer didn’t match the musical choices. Ask for a fresh take."],
    ["busy", "Wait for the current request or cancel it before asking again."],
    ["deadline", "The request timed out. Let the model finish loading before you try again."],
    ["auth", "Restart the studio with OLLAMA_API_KEY unset."],
    ["stale", "Review the current selection and source access before asking again."],
    ["cooling", "The studio paused requests after repeated failures."],
    ["internal", "Check the local studio setup before trying again."],
    ["studio", "Check that the local studio is running, then try again."],
  ]);
  class Notice extends Error {
    /** @param {string} code @param {number} [wait] */
    constructor(code, wait = 0) {
      const pause = Number.isInteger(wait) && wait > 0 && wait <= 10000 ? Math.ceil(wait / 1000) : 0;
      const advice = guidance.get(code) ?? "Check the local studio diagnostics before trying again.";
      super(advice + (pause ? ` Retry in ${pause} s.` : ""));
    }
  }

  /** @param {"/duet"|"/arrange"|"/voicing"|"/compose"|"/compare"} path @param {string} body @param {AbortSignal} signal */
  async function request(path, body, signal) {
    let response;
    try {
      response = await fetch(path, {
        method: "POST",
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
  return { send, recovery };
})();
