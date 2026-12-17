/** @param {string} base64 */
async function takeWav(base64) {
  const bytes = Uint8Array.from(atob(base64), (ch) => ch.charCodeAt(0));
  // The local PCM writer places the sample rate in the first format chunk.
  const rate = new DataView(bytes.buffer).getUint32(24, true);
  return new OfflineAudioContext(2, 1, rate).decodeAudioData(bytes.buffer);
}

/** @param {()=>StudioPart[]|Promise<StudioPart[]>} read @param {()=>void} pause */
function registerTake(read, pause) {
  const menu = document.getElementById("record-menu");
  if (!menu) return; // Individual instrument exports work without the studio.
  menu.setAttribute("aria-label", "Make music");
  const panel = document.createElement("div");
  panel.id = "bring";
  panel.innerHTML = `
    <strong>Bring a part to Free Play</strong>
    <p role="status" id="take-status"></p>
    <button type="button" id="resume-mix" hidden>Return to my mix</button>
    <div id="take-options" hidden>
      <label>Part<select id="take-source"></select></label>
      <p id="take-info"></p>
      <svg id="take-wave" viewBox="0 0 320 56" aria-hidden="true"></svg>
      <label>Bring into Free Play<select id="take-mode"><option value="original">Original recording and rhythm</option><option value="rhythm">Rhythm only</option><option value="loop-mixer">Build a beat from this rhythm</option><option value="transitions">Add a transition</option></select></label>
      <label id="guide-picker">Rhythm source<select id="take-guide"></select></label>
      <div class="guide-title"><b>Rhythm for the reply</b><button type="button" id="reset-guide">Reset rhythm</button></div>
      <div role="group" aria-label="Edit the reply guide" id="take-steps"></div>
      <p id="guide-result" role="status"></p>
      <label>Rule-based reply<select id="take-answer"><option value="Space">One note in the last gap</option><option value="Offbeats">Offbeats</option><option value="Ripple">Fill the gaps</option></select></label>
      <button type="button" id="start-mix">Bring this part to Free Play</button>
      <p id="take-detail"></p>
    </div>`;
  menu.querySelector("#studio-sound")?.after(panel);
  const get = (/** @type {string} */ id) => /** @type {HTMLElement} */ (panel.querySelector("#" + id));
  const select = (/** @type {string} */ id) => /** @type {HTMLSelectElement} */ (get(id));
  const source = select("take-source"),
    guide = select("take-guide"),
    response = select("take-answer"),
    mode = select("take-mode");
  const launch = /** @type {HTMLButtonElement} */ (get("start-mix"));
  const resume = get("resume-mix"),
    options = get("take-options"),
    status = get("take-status");
  const slots = Array.from({ length: 8 }, (_, i) => i);
  /** @type {StudioPart[]} */
  let parts = [];
  let focus = "",
    chosen = "",
    key = "",
    generation = 0;
  /** @type {Map<string,{steps:number[],reply:string,mode:string}>} */
  const drafts = new Map();
  /** @type {Set<number>} */
  let steps = new Set();
  const pads = slots.map((i) => {
    const pad = document.createElement("button");
    pad.type = "button";
    pad.onclick = () => {
      if (steps.has(i)) steps.delete(i);
      else steps.add(i);
      paint();
    };
    get("take-steps").append(pad);
    return pad;
  });
  const selected = () => parts[source.selectedIndex];
  function paint() {
    const original = mode.value === "original";
    const gaps = slots.filter((i) => !steps.has(i)),
      off = gaps.filter((i) => i % 2);
    const answers =
      response.value === "Ripple"
        ? gaps
        : response.value === "Space"
          ? gaps.slice(-1)
          : off.length
            ? off
            : gaps.slice(0, 1);
    launch.disabled = !gaps.length || !steps.size;
    pads.forEach((pad, i) => {
      const on = steps.has(i),
        note = !launch.disabled && answers.includes(i);
      pad.setAttribute("aria-pressed", String(on));
      pad.setAttribute("aria-label", "Step " + (i + 1) + ", " + (on ? "call" : note ? "reply" : "rest"));
      pad.dataset.reply = String(note);
      pad.textContent = i + 1 + (on ? " ●" : note ? " ◆" : "");
    });
    get("guide-result").textContent = !steps.size
      ? "Tap a step for the call."
      : !gaps.length
        ? "Open a step for the reply. Your original stays intact."
        : "● Call · ◆ Reply · Tap to change the guide.";
    get("take-detail").textContent = original
      ? "Hear the original at its own speed in Free Play. The pad rhythm guides the new reply."
      : mode.value === "transitions"
        ? "Free Play uses this rhythm to build two sections and a transition. The recording stays here."
        : mode.value === "loop-mixer"
          ? "Your pad pattern goes to the loop mixer. Choose drums and bass there. The original audio stays here."
          : "Free Play carries over the rhythm and supplies pitches at 120 BPM.";
    drafts.delete(key);
    drafts.set(key, { steps: [...steps], reply: response.value, mode: mode.value });
    if (drafts.size > 32) drafts.delete(drafts.keys().next().value ?? "");
  }
  function show(reset = false, switchGuide = false) {
    const part = selected();
    const manual = !part;
    const frames = part?.left.length;
    const guides = part?.guides ?? [];
    const previous = guide.value;
    if (!switchGuide) {
      guide.replaceChildren(...guides.map((g) => new Option(g.label)));
      if (chosen === source.value && guides.some((g) => g.label === previous)) guide.value = previous;
    }
    get("guide-picker").hidden = guides.length < 2;
    chosen = source.value;
    const rhythm =
      guides[guide.selectedIndex]?.steps ?? part?.attacks.map((n) => Math.floor((8 * n) / frames)) ?? [];
    key = manual ? "tap" : JSON.stringify([chosen, frames, part.settings, part.attacks, guide.value, rhythm]);
    const earlier = reset ? undefined : drafts.get(key);
    const dense = new Set(rhythm).size === 8;
    steps = new Set(earlier?.steps ?? (dense ? [0, 2, 4, 6] : rhythm));
    response.value = earlier?.reply ?? "Space";
    mode.options[0].disabled = manual;
    mode.value = earlier?.mode ?? (manual ? "rhythm" : "original");
    get("take-info").textContent = manual
      ? "Listen and tap your own rhythm."
      : part.settings + (dense ? " · All eight steps sound. The guide starts on alternate steps." : "");
    const graph = get("take-wave");
    graph.toggleAttribute("hidden", manual);
    if (part) {
      let d = "";
      for (let i = 0; i < 80; i++) {
        let peak = 0;
        for (let j = Math.floor((i * frames) / 80); j < ((i + 1) * frames) / 80; j++)
          peak = Math.max(peak, Math.abs(part.left[j]), Math.abs(part.right[j]));
        const h = Math.max(1, Math.min(24, peak * 35));
        d += "M" + (2 + 4 * i) + " " + (28 - h) + "v" + 2 * h;
      }
      graph.innerHTML = '<path stroke="#57e3c8" stroke-width="2.6" d="' + d + '"/>';
    }
    paint();
  }
  source.onchange = () => show();
  guide.onchange = () => show(false, true);
  get("reset-guide").onclick = () => show(true);
  mode.onchange = response.onchange = paint;

  menu.addEventListener("beforetoggle", async (event) => {
    const ticket = ++generation;
    if (/** @type {ToggleEvent} */ (event).newState === "closed") {
      parts = [];
      return;
    }
    options.hidden = true;
    status.textContent = "Preparing the selected part…";
    try {
      const received = await read();
      if (ticket !== generation) return;
      parts = received.filter(validPart);
      if (!parts.length) throw new Error("Tap a rhythm by ear or choose a part with notes and open Make music again.");
      status.textContent = "";
    } catch (err) {
      if (ticket !== generation) return;
      parts = [];
      status.textContent =
        err instanceof Error ? err.message : "Choose a part and open Make music again.";
    }
    source.replaceChildren(...parts.map((p) => new Option(p.label)), new Option("Tap by ear"));
    showChoice(source);
    const first = source.value;
    if (first === focus && [...source.options].some((o) => o.value === chosen)) source.value = chosen;
    focus = first;
    options.hidden = false;
    show();
  });

  // The original player stays mounted. The child opens on the same device even from a file URL.
  const stage = document.createElement("dialog");
  stage.id = "mix-room";
  stage.setAttribute("aria-label", "Free Play");
  stage.innerHTML = '<button type="button" aria-label="Back to instrument">← Instrument</button>';
  const back = /** @type {HTMLButtonElement} */ (stage.firstElementChild);
  const toolbar = document.createElement("div");
  toolbar.className = "room-bar";
  toolbar.append(back);
  const sound = studioSound.dialogControl();
  if (sound) toolbar.append(sound);
  stage.append(toolbar);
  const opening = document.createElement("div");
  opening.className = "studio-status is-loading";
  opening.setAttribute("role", "status");
  const message = document.createElement("span");
  const retry = document.createElement("button");
  retry.type = "button";
  retry.className = "primary";
  retry.textContent = "Try again";
  opening.append(message, retry);
  let reminder = 0;
  stage.append(opening);
  document.body.append(stage);
  let frame = document.createElement("iframe");
  const origin = location.protocol === "file:" ? "*" : location.origin;
  const close = () => stage.close();
  back.onclick = close;
  stage.onclose = () => {
    frame.contentWindow?.postMessage({ kind: "leave-mix" }, origin);

    /** @type {HTMLElement|null} */ (document.querySelector("button[popovertarget=record-menu]"))?.focus({
      preventScroll: true,
    });
  };
  function enter() {
    pause();
    menu?.hidePopover();
    stage.showModal();
    back.focus();
  }
  resume.onclick = enter;
  /** @type {StudioPart|undefined} */
  let transfer;
  launch.onclick = () => {
    const part = selected();
    transfer = mode.value === "original" ? part : undefined;
    const destination = ["transitions", "loop-mixer"].includes(mode.value) ? "#" + mode.value : "";
    const query = new URLSearchParams({
      room: "1",
      call: slots.filter((i) => steps.has(i)).join(""),
      reply: response.value,
    });
    if (part?.palette) query.set("palette", part.palette);
    // A retry owns a fresh window, but keeps the same part and reply settings.
    function connect() {
      clearTimeout(reminder);
      frame.remove();
      frame = document.createElement("iframe");
      frame.title = "Free Play workbench";
      opening.hidden = false;
      opening.classList.add("is-loading");
      message.textContent = "Opening Free Play…";
      retry.hidden = true;
      reminder = window.setTimeout(() => {
        opening.classList.remove("is-loading");
        message.textContent = "Your part is ready. Wait for Free Play or choose Try again.";
        retry.hidden = false;
      }, 5000);
      frame.src = studioPage("freeplay.html") + "?" + query + destination;
      stage.append(frame);
    }
    retry.onclick = connect;
    connect();
    resume.hidden = false;
    launch.textContent = "Replace mix in Free Play";
    enter();
  };
  window.addEventListener("message", (event) => {
    if (
      !frame.contentWindow ||
      event.source !== frame.contentWindow ||
      (origin !== "*" && event.origin !== origin)
    )
      return;
    if (event.data?.kind === "return-instrument") close();
    if (event.data?.kind === "mix-ready" && event.ports[0]) {
      clearTimeout(reminder);
      opening.hidden = true;
      event.ports[0].postMessage(transfer ?? null);
      event.ports[0].close();
      transfer = undefined;
    }
  });
}

/** @param {StudioPart} p */
function validPart(p) {
  const size = p.left.length;
  return (
    size > 0 &&
    size === p.right.length &&
    Number.isInteger(p.rate) &&
    p.rate >= 8000 &&
    p.rate <= 96000 &&
    size <= p.rate * 30 &&
    p.attacks.length <= 8192 &&
    (p.guides ?? []).every((g) => g.steps.every((i) => Number.isInteger(i) && i >= 0 && i < 8)) &&
    p.attacks.every((n) => Number.isInteger(n) && n >= 0 && n < size) &&
    p.left.every(Number.isFinite) &&
    p.right.every(Number.isFinite) &&
    (p.left.some((n) => n !== 0) || p.right.some((n) => n !== 0))
  );
}
