// Only local guidance reaches the status line. A server message may contain a private brief.
const proposals = (() => {
  const hosted = !!document.querySelector('meta[name="hosted-ai"][content="cloudflare"]');
  const ask = hosted ? "Ask Cloudflare AI" : "Ask local AI";
  let provider = hosted ? "Cloudflare Workers AI" : "Local AI";
  let ticket = "", pin = "";
  let isolated = false;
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
    isolated = !!state.isolated;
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
      // A cached allowance notice may already describe this button.
      const ids = control.getAttribute("aria-describedby") || "";
      control.setAttribute("aria-describedby", (ids + " " + note.id).trim());
    }
  }

  const guidance = new Map([
    ["input", "Check the selected parts and input, then ask again."],
    ["size", "Shorten the request and try again."],
    ["reply", "The reply fell outside this room’s musical choices. Ask for a new take."],
    ["busy", "Let the current request finish or select Cancel before asking again."],
    ["stale", "Review the current parts and source access, then ask again."],
    ["cooling", "The studio paused AI requests after repeated failures. Try a rule or a recording while you check setup."],
  ]);
  const service = hosted
    ? new Map([
        ["access", "Open this studio on its own site to ask Cloudflare AI."],
        ["rate", "The studio is handling too many AI requests."],
        ["temporary", "Cloudflare AI is busy. Try again in a moment."],
        ["capacity", "The studio ran out of room for this request. Try again later."],
        ["daily", "The studio has used today’s shared AI allowance. It resets at midnight UTC."],
        ["single", "An AI comparison needs two requests. The studio has one left today."],
        ["rollover", "A new UTC day has started. Ask again to check the studio’s AI allowance."],
        ["deadline", "Cloudflare AI took too long. Try another take later."],
      ])
    : new Map([
        ["access", "Open the local address shown in your terminal when you started the studio."],
        ["offline", "Start the selected local runner and check its port. In Free Play, choose Find models to reconnect or Quick mix to keep composing."],
        ["changed", "The model changed in another tab. Reopen this room to use it."],
        ["storage", "Check write access to your local model preferences."],
        ["identity", "The installed model changed. In Free Play, choose Find models, then Test and use."],
        ["capacity", "Check the context window and memory profile. Close unused models."],
        ["exhausted", "The model already had its turn. Keep this take or ask for a new one."],
        ["deadline", "The request timed out. Let the model finish loading before you try again."],
        ["auth", "Check local runner access and start the studio with OLLAMA_API_KEY unset."],
        ["internal", "Open Developer docs → Connect a live AI model to check local setup."],
        ["studio", "Check that the local studio is running, then try again."],
      ]);
  const isolatedHelp = new Map([
    ["cleanup", "Pause AI requests. Check worker removal in the isolation runbook, then restart the studio. Quick mix still works."],
    ["offline", "Check the isolated runtime and model image. Choose Find models to retry or Quick mix to keep composing."],
    ["identity", "Choose Find models in Free Play, then Test and use for this isolated session."],
    ["deadline", "The isolated model ran out of time. Try a smaller model or use Quick mix."],
  ]);
  class Notice extends Error {
    /** @param {string} code @param {number} [wait] */
    constructor(code, wait = 0) {
      const pause = Number.isInteger(wait) && wait > 0 && wait <= 10000 ? Math.ceil(wait / 1000) : 0;
      const advice =
        (isolated ? isolatedHelp.get(code) : undefined) ??
        guidance.get(code) ??
        service.get(code) ??
        (hosted
          ? "Cloudflare AI is unavailable. Try again later."
          : "Open Developer docs → Connect a live AI model to check the request.");
      let retry = pause ? ` Retry in ${pause} s.` : "";
      if (hosted && code === "rate") {
        // A fixed local time gives the same guidance without a ticking live region.
        retry = wait === 60000
          ? " Try again after " + new Date(Date.now() + wait).toLocaleTimeString() + "."
          : " Try again later.";
      }
      super(advice + retry);
      this.code = code;
    }
  }

  // Only a successful status check travels between rooms in this tab.
  const statusKey = "code-to-score:availability";
  const maxAge = 15000;
  /** @param {number} time */
  const midnight = time => (Math.floor(time / 86400000) + 1) * 86400000;
  /** @param {unknown} state @param {number} start @param {number} expires */
  function fresh(state, start, expires) {
    const now = Date.now();
    return (state === "open" || state === "daily" || state === "single") &&
      Number.isSafeInteger(start) && Number.isSafeInteger(expires) &&
      start <= now && now < expires && expires <= Math.min(start + maxAge, midnight(start));
  }
  function cachedAllowance() {
    try {
      const value = JSON.parse(sessionStorage.getItem(statusKey) || "null");
      if (value && Object.keys(value).length === 3 && fresh(value.state, value.start, value.expires))
        return value.state;
    } catch { /* Storage is optional. */ }
  }

  // A status check is advisory. A real request supersedes any pending check.
  let blocked = "", generation = 0, pending = 0, reset = 0;
  const compare = !!document.getElementById("rules") && !!document.getElementById("ask");
  /** @param {string} state */
  function allowance(state) {
    if (state !== "daily" && !(state === "single" && compare)) return;
    if (blocked === "daily" || blocked === state) return;
    blocked = state;
    const until = midnight(Date.now());
    const time = new Date(until).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    const why = state === "daily"
      ? "The studio has used its shared AI allowance. It resets at " + time + ". "
      : "The studio has one AI request left. A comparison takes two. ";
    const options = [
      ["ask", compare ? "Choose Replay rules." : document.getElementById("echo")
        ? "Choose Make an echo." : "Choose Quick mix to keep composing."],
      ["turn-ask", "Choose Play drop."],
      ["song-ask", "Try Shuffle parts."],
      ["song-drop", ""],
      ["lab-run", "Compare recorded replies above."],
      ["model", "Try Recorded example."],
      ["local", "Clear the AI option and choose Write preview."],
    ];
    for (const [id, advice] of options) {
      const button = document.getElementById(id);
      if (!(button instanceof HTMLButtonElement || button instanceof HTMLInputElement)) continue;
      const checkbox = button instanceof HTMLInputElement;
      // Allow a checked box to be cleared without losing a draft.
      const noticeId = (advice ? id : "song-ask") + "-allowance";
      const described = button.getAttribute("aria-describedby") || "";
      if (!described.split(" ").includes(noticeId))
        button.setAttribute("aria-describedby", (described + " " + noticeId).trim());
      if (!checkbox || !button.checked) button.setAttribute("aria-disabled", "true");
      if (!advice) continue;
      const note = document.getElementById(noticeId) || document.createElement("p");
      note.id = noticeId;
      note.className = "ai-scope allowance";
      note.textContent = why + (checkbox && !button.checked ? "Choose Write preview." : advice);
      if (id === "song-ask") document.getElementById("song-drop")?.after(note);
      else if (checkbox) button.closest("label")?.after(note);
      else button.after(note);
    }
    clearTimeout(reset);
    reset = window.setTimeout(reopen, until - Date.now() + 100);
  }

  function reopen() {
    clearTimeout(reset);
    blocked = "";
    for (const button of document.querySelectorAll('[aria-describedby*="-allowance"]')) {
      button.removeAttribute("aria-disabled");
      const ids = button.getAttribute("aria-describedby")?.split(" ").filter(id => !id.endsWith("-allowance"));
      if (ids?.length) button.setAttribute("aria-describedby", ids.join(" "));
      else button.removeAttribute("aria-describedby");
    }
    document.querySelectorAll(".allowance").forEach(note => note.remove());
    void checkAllowance();
  }

  async function checkAllowance() {
    const current = ++generation;
    if (pending) return;
    const cached = cachedAllowance();
    if (cached) return allowance(cached);
    const start = Date.now();
    try {
      const response = await fetch("/api/availability", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: "{}",
        mode: "same-origin", credentials: "omit", redirect: "error", signal: AbortSignal.timeout(3000),
      });
      if (response.status !== 200) return;
      // Count the whole round trip against the relay's remaining time.
      // A direct Worker has no relay header.
      const header = response.headers.get("X-Studio-Fresh-Ms");
      if (header !== null && !/^(0|[1-9]\d{0,4})$/.test(header)) return;
      const ttl = header === null ? maxAge : Number(header);
      if (ttl > maxAge) return;
      const expires = Math.min(start + ttl, midnight(start));
      const result = await response.json();
      if (current !== generation || !result || Object.keys(result).length !== 1 ||
          !fresh(result.state, start, expires)) return;
      allowance(result.state);
      sessionStorage.setItem(statusKey, JSON.stringify({ state: result.state, start, expires }));
    } catch { /* A disconnected or older host can still accept an explicit request. */ }
  }

  if (hosted && location.protocol !== "file:") {
    // Sample decoding can finish after pageshow. Start here and recheck on history restoration.
    void checkAllowance();
    window.addEventListener("pagehide", () => { generation++; });
    window.addEventListener("pageshow", event => {
      if (event.persisted) reopen();
    });
    document.getElementById("local")?.addEventListener("change", event => {
      if (blocked && event.target instanceof HTMLInputElement && !event.target.checked) {
        event.target.setAttribute("aria-disabled", "true");
        const note = document.getElementById("local-allowance");
        if (note) note.textContent = "The studio’s AI allowance is spent for today. Choose Write preview.";
      }
    });
    document.addEventListener("click", event => {
      if (blocked && event.target instanceof Element && event.target.closest('[aria-disabled="true"][aria-describedby*="-allowance"]')) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    }, true);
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
    const dayEnd = midnight(Date.now());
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
    if (!response.ok) {
      const code = result?.code;
      if (!hosted) {
        if (code === "cleanup") document.dispatchEvent(new Event("score-cleanup"));
        throw new Notice(code, result?.retry_after_ms);
      }
      if (response.status === 429) {
        if (code === "rate" && response.headers.get("Retry-After") === "60")
          throw new Notice(code, 60000);
        if (code === "daily" || code === "single") {
          if (Date.now() >= dayEnd) throw new Notice("rollover");
          allowance(code);
        }
      }
      throw new Notice(code);
    }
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
    if (blocked) throw new Notice(blocked);
    owners.set(panel, signal);
    showAIWait(panel, role);
    const release = () => {
      if (owners.get(panel) !== signal) return;
      owners.delete(panel);
      hideAIWait(panel);
    };
    signal.addEventListener("abort", release, { once: true });
    if (hosted) {
      generation++;
      pending++;
      // Even a failed or cancelled request may have spent a reservation.
      try { sessionStorage.removeItem(statusKey); } catch { /* Storage is optional. */ }
    }
    try {
      if (!hosted) await ready();
      if (signal.aborted) throw new Notice("deadline");
      return await request(path, body, signal);
    } catch (error) {
      if (!hosted && !signal.aborted && error instanceof Notice && ["offline", "identity", "cleanup"].includes(error.code))
        document.dispatchEvent(new CustomEvent("score-offline", { detail: error.message }));
      throw error;
    } finally {
      if (hosted) pending--;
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
