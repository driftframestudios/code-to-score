// Only local guidance reaches the status line. A server message may contain a private brief.
const proposals = (() => {
  const hosted = !!document.querySelector('meta[name="hosted-ai"][content="cloudflare"]');
  const ask = hosted ? "Ask Cloudflare AI" : "Ask local AI";
  let provider = hosted ? "Cloudflare Workers AI" : "Local AI";
  let ticket = "", pin = "";
  // A successful soundcheck starts a new comparison, even for the same weights.
  // Timing uses the counter. Only a local request needs the ticket.
  let selection = 0;
  /** @type {Promise<any> | undefined} */
  let opening;
  /** @param {any} state */
  function selected(state) {
    if (ticket !== state.ticket) {
      selection++;
      const output = document.getElementById("lab-timing");
      output?.replaceChildren();
      output?.parentElement?.setAttribute("hidden", "");
    }
    ticket = state.ticket;
    pin = state.pin;
    provider = state.active.label;
    const label = document.getElementById("ai-runner");
    if (label) label.textContent = "Local AI · " + provider;
    return state;
  }
  /** @param {Record<string,unknown>} command @param {AbortSignal} signal */
  async function models(command, signal) {
    if (hosted || location.protocol !== "http:" || location.hostname !== "127.0.0.1") throw new Notice("access");
    const body = JSON.stringify(command.action === "status" || command.action === "scan"
      ? command : { ...command, ticket });
    const result = await request("/models", body, signal);
    return result.ticket ? selected(result) : result;
  }
  function ready() {
    if (!opening) opening = models({action:"status"}, AbortSignal.timeout(5000))
      .catch(error => { opening = undefined; throw error; });
    return opening;
  }

  /** @param {string} id @param {string} explanation */
  function disclose(id, explanation) {
    if (!hosted) {
      if (location.protocol === "http:" && location.hostname === "127.0.0.1") {
        if (id !== "ask" || !document.getElementById("palettes")) {
          const label = document.createElement("p");
          label.id = "ai-runner";
          label.className = "ai-scope";
          document.getElementById("ai-wait")?.before(label);
        }
        void ready().catch(() => {});
      }
      return;
    }
    const control = document.getElementById(id);
    const note = document.createElement("p");
    note.className = "ai-scope";
    note.id = "ai-scope";
    note.textContent = explanation;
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
    ["cooling", "The studio paused AI requests after several failed attempts."],
  ]);
  const service = hosted
    ? new Map([
        ["access", "Open this studio on its own site to ask Cloudflare AI."],
        ["rate", "Too many AI requests at once. Please try again in a minute."],
        ["capacity", "The studio used today’s AI allowance. Try again tomorrow."],
        ["deadline", "Cloudflare AI took too long. Try another take later."],
      ])
    : new Map([
        ["access", "Open the local address shown in your terminal when you started the studio."],
        ["offline", "Start the selected local runner and check its port."],
        ["changed", "The model changed in another tab. Reopen this room to use it."],
        ["storage", "Check write access to your local model preferences."],
        ["identity", "The installed model changed. Repeat its soundcheck in Free Play."],
        ["capacity", "Check the context window and memory profile. Close unused models."],
        ["exhausted", "The model already had its turn. Keep this take or ask for a new one."],
        ["deadline", "The request timed out. Let the model finish loading before you try again."],
        ["auth", "Check local runner access and start the studio with OLLAMA_API_KEY unset."],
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
      this.code = code;
    }
  }

  // Associate timings with the request owner, never the text, notes or a global latest fetch.
  /** @type {WeakMap<AbortSignal,{start:number,parsed:number,stages:string[]}>} */
  const receipts = new WeakMap();

  /** @param {AbortSignal} signal @param {string} label */
  function checked(signal, label) {
    const timing = receipts.get(signal);
    const output = document.getElementById("lab-timing");
    if (!timing || signal.aborted || !output) return;
    receipts.delete(signal);
    const total = Math.round(performance.now() - timing.start);
    const detail = [label + " · " + total + " ms to checked reply", ...timing.stages,
      "Browser check " + Math.round(performance.now() - timing.parsed) + " ms"];
    const row = document.createElement("p");
    row.textContent = detail.join(" · ");
    output.replaceChildren(row);
    output.parentElement?.removeAttribute("hidden");
    // A newer decision replaces this row. A late downbeat can only update its own entry.
    return (/** @type {string} */ line) => { row.textContent = [...detail, line].join(" · "); };
  }

  /** @param {"/duet"|"/arrange"|"/voicing"|"/compose"|"/compare"|"/models"} path @param {string} body @param {AbortSignal} signal */
  async function request(path, body, signal) {
    const start = performance.now();
    let response;
    try {
      response = await fetch(hosted ? "/api" + path : path, {
        method: "POST",
        mode: "same-origin",
        redirect: "error",
        referrerPolicy: "origin",
        headers: { "Content-Type": "application/json", ...(!hosted && ticket ? {"X-Score-Session": ticket} : {}) },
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
    if (path === "/compose") {
      const parsed = performance.now();
      const stages = [];
      const header = hosted && response.headers.get("Server-Timing");
      if (header) {
        const names = new Map([["pace","Rate check"], ["budget","Budget"], ["model","Model"],
          ["worker","Worker"], ["relay","Relay"]]);
        for (const field of header.split(",")) {
          const match = /^(\w+);dur=(\d{1,5})$/.exec(field.trim());
          if (match && names.has(match[1])) stages.push(names.get(match[1]) + " " + match[2] + " ms");
        }
      }
      receipts.set(signal, {start, parsed, stages});
    }
    return result;
  }

  const rooms = /** @type {const} */ ({
    "/compose": "freeplay",
    "/arrange": "sketch",
    "/compare": "listening",
    "/duet": "duet",
    "/voicing": "voicing",
  });
  /** @type {WeakMap<HTMLElement, AbortSignal>} */
  const owners = new WeakMap();
  /** @param {keyof typeof rooms} path @param {string} body @param {AbortSignal} signal @param {keyof typeof aiChoices} [role] */
  async function send(path, body, signal, role = rooms[path]) {
    const panel = document.getElementById(role === "drop" ? "turn-wait" : "ai-wait");
    if (!panel || signal.aborted) throw new Notice("studio");
    owners.set(panel, signal);
    showAIWait(panel, role);
    const release = () => {
      if (owners.get(panel) !== signal) return;
      owners.delete(panel);
      hideAIWait(panel);
    };
    signal.addEventListener("abort", release, { once: true });
    try {
      if (!hosted) await ready();
      if (signal.aborted) throw new Notice("deadline");
      return await request(path, body, signal);
    } catch (error) {
      if (!hosted && !signal.aborted && error instanceof Notice && ["offline", "identity"].includes(error.code))
        document.dispatchEvent(new CustomEvent("score-offline", { detail: error.message }));
      throw error;
    } finally {
      signal.removeEventListener("abort", release);
      release();
    }
  }
  /** @param {unknown} error */
  function recovery(error) {
    return error instanceof Notice ? error.message : new Notice("reply").message;
  }
  return { send, checked, recovery, hosted, ask, disclose, models, ready,
    get provider() { return provider; }, get pin() { return pin; },
    get selection() { return selection; } };
})();
