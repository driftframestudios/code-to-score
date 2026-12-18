/** @typedef {{brief:string,first:string,second:string}} TurnTrial */
/**
 * The lab reads the same onset tables, arranger and bank as the player. Only
 * explicit edits to the call or Use B can write back to the arrangement.
 * @param {FreePlaySource} desk
 * @param {ReturnType<typeof liveTurn>} turns
 * @param {TurnTrial[]} [trials]
 */
function mountEvals(desk, turns, trials = []) {
  const { song } = desk;
  const get = (/** @type {string} */ id) => /** @type {HTMLElement} */ (document.getElementById("lab-" + id));
  const root = /** @type {HTMLDetailsElement} */ (document.getElementById("evals"));
  const slots = Array.from({ length: 8 }, (_, i) => i);
  const names = Object.keys(song.replies);
  const count = (/** @type {number} */ bits) =>
    new Set(names.map((name) => song.replies[name][bits - 1].join(","))).size;
  const calls = song.replies[names[0]].map((_, i) => count(i + 1));
  const totals = [3, 2, 1].map((n) => calls.filter((k) => k === n).length);
  for (const total of totals) {
    const span = document.createElement("span");
    span.style.flex = String(total);
    get("histogram").append(span);
  }
  get("totals").textContent =
    "Across " +
    calls.length +
    " possible calls, " +
    totals[0] +
    " give three distinct rhythms, " +
    totals[1] +
    " give two and " +
    totals[2] +
    " give one.";

  /** @param {HTMLElement} parent @param {string} text @param {()=>void} click */
  function add(parent, text, click) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.onclick = click;
    parent.append(button);
    return button;
  }
  const pads = slots.map((i) =>
    add(get("pads"), String(i + 1), () => {
      const { call } = desk.read();
      const taps = call.includes(i) ? call.filter((t) => t !== i) : [...call, i];
      if (!desk.setCall(taps)) get("count").textContent = "Keep at least one pad on for your call and one open for the answer.";
    }),
  );
  get("one").onclick = () => desk.setCall(slots.slice(0, 7));
  get("three").onclick = () => desk.setCall([0, 3, 6]);

  /** @type {{plan:LoopPlan, source:string, button:HTMLButtonElement}|undefined} */
  let choice;
  const rules = names.map((reply) => {
    const button = add(get("options"), reply, () => {
      stop();
      choice = { plan: { ...desk.read(), reply }, source: "Rules", button };
      show();
    });
    return button;
  });
  const pitch = (/** @type {number} */ note) =>
    ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"][note % 12] + (Math.floor(note / 12) - 1);

  /** @param {LoopPart} a @param {LoopPart} b */
  function rings(a, b) {
    const svg = get("rings");
    const point = (/** @type {number} */ i, /** @type {number} */ r) => {
      const angle = (i * Math.PI) / 4;
      return [162 + r * Math.sin(angle), 154 - r * Math.cos(angle)];
    };
    let art = "";
    for (let r = 40; r < 136; r += 6)
      art += '<circle cx="162" cy="154" r="' + r + '" fill="none" stroke="#33405d"/>';
    for (const i of slots) {
      const [x, y] = point(i, 144);
      art +=
        '<g data-step="' + i + '"><text x="' + x + '" y="' + (y + 5) + '" fill="white">' + (i + 1) + "</text>";
      const same = a.answer[i] !== null && a.answer[i] === b.answer[i];
      const [x1, y1] = point(i, 116),
        [x2, y2] = point(i, 67);
      if (same)
        art += '<path d="M' + x1 + " " + y1 + " L" + x2 + " " + y2 + '" stroke="white" stroke-width="5"/>';
      for (const [n, part] of [a, b].entries()) {
        const note = part.answer[i],
          [cx, cy] = point(i, n ? 67 : 116);
        const color = n ? "var(--gold)" : "var(--mint)";
        art +=
          '<circle cx="' +
          cx +
          '" cy="' +
          cy +
          '" r="' +
          (note === null ? 5 : 20) +
          '" fill="' +
          (note === null ? "#364057" : color) +
          '"/>';
        if (note !== null)
          art += '<text x="' + cx + '" y="' + (cy + 4) + '" fill="var(--ink)">' + pitch(note) + "</text>";
      }
      art += "</g>";
    }
    svg.innerHTML =
      '<g text-anchor="middle" style="font:700 14px var(--mono)">' +
      art +
      '<circle cx="162" cy="154" r="32" fill="var(--coral)"/><text x="162" y="159">01</text></g>';
  }

  /** @param {LoopPart} part */
  function notes(part) {
    return part.answer
      .map((n, i) => (n === null ? "" : i + 1 + " " + pitch(n)))
      .filter(Boolean)
      .join(" · ");
  }
  function show() {
    const take = desk.read();
    if (!choice) {
      const i = names.findIndex((name) => name !== take.reply);
      choice = { plan: { ...take, reply: names[i] }, source: "Rules", button: rules[i] };
    }
    const a = take.parts[0],
      b = desk.preview(choice.plan, desk.read().bassline);
    rings(a, b);
    get("cue").textContent =
      take.author +
      " · " +
      take.reply +
      " · first answer on step " +
      (a.answer.findIndex((n) => n !== null) + 1);
    get("a-notes").textContent = "A · " + take.reply + " · " + notes(a);
    get("b-notes").textContent = "B · " + choice.source + " · " + choice.plan.reply + " · " + notes(b);
    const first = a.answer.findIndex((note, i) => note !== b.answer[i]);
    const silent = take.mute[4] === "1" ? "The answer track is muted. " : "";
    get("difference").textContent =
      silent +
      (first < 0
        ? "Both answers use the same notes in bar one."
        : "The first change in the answer lands on step " + (first + 1) + ".");
    const bits = take.call.reduce((mask, i) => mask | (1 << i), 0);
    const n = count(bits);
    get("count").textContent = "Three rules give " + (n === 1 ? "one rhythm." : n + " different rhythms.");
    pads.forEach((button, i) => button.setAttribute("aria-pressed", String(take.call.includes(i))));
    for (const button of root.querySelectorAll("#lab-options button, #lab-log button"))
      button.setAttribute("aria-pressed", String(button === choice.button));
  }
  // Choices are recorded. Both performances use the same bar, mix and variation.
  const pairs = trials.map((trial, i) => ({
    ...trial,
    heard: new Set(),
    pick: "",
    button: add(get("prompts"), String(i + 1), () => {
      stop();
      pair = pairs[i];
      showPair();
    }),
  }));
  let pair = pairs[0];
  const turnStatus = get("progress-turn");
  get("turns").hidden = !pair;
  const picks = ["Llama", "Clef Flash", "Either"].map((name) =>
    add(get("picks"), name, () => {
      if (pair.heard.size !== 2) return;
      pair.pick = name;
      showPreference();
    }),
  );
  function showPair() {
    if (!pair) return;
    for (const item of pairs) item.button.setAttribute("aria-pressed", String(item === pair));
    get("prompt").textContent = pair.brief;
    for (const side of /** @type {const} */ (["first", "second"])) {
      const model = side === "first" ? "Llama" : "Clef Flash";
      get(side).textContent = (pair.heard.has(side) ? "✓ " : "▶ ") + model + " · " + pair[side];
      get(side).classList.remove("playing");
    }
    turnStatus.textContent = pair.heard.size === 2 ? "Both played." : "Play both full bars to choose.";
    showPreference();
  }
  function showPreference() {
    get("preference").hidden = pair.heard.size !== 2;
    for (const pick of picks) pick.setAttribute("aria-pressed", String(pair.pick === pick.textContent));
    const count = pairs.filter((item) => item.pick).length;
    const label = pair.pick ? "Your pick · " + pair.pick : "Which fits better?";
    get("selected").textContent = label + " · " + count + " of " + pairs.length + " picked.";
  }
  get("first").onclick = () => void listen("first");
  get("second").onclick = () => void listen("second");
  get("cut").onclick = stop;

  // A fixed call uses the same reply table as the rings. These cases never read the live session.
  const cases = [
    ["Replay native tools", "Space",
      "The tools run with the host account’s access. Python reads the mix and compares replies. The musician decides whether to use Space."],
    ["Replay an isolated tool run", "Space",
      "In this case, the worker received the permitted mix through a pipe. The host verified its limits and notes, then confirmed removal. Choosing where a model runs is separate."],
    ["Withdraw access", "Offbeats",
      "Access changes during the read. The host discards the result before comparing replies. Start again with an approved mix."],
    ["Worker check stops", "Offbeats",
      "The host stops the worker before sharing the mix. Keep playing with Quick mix while you check the setup."],
  ];
  const examples = cases.map(([label], index) => add(get("cases"), label, () => showCase(index)));
  /** @param {number} index */
  function showCase(index) {
    const [, reply, reason] = cases[index];
    const bits = (1 << 0) | (1 << 3) | (1 << 6);
    const answer = song.replies[reply][bits - 1];
    get("outcome").textContent = (reply === "Space" ? "Offer · Space on step " : "Original · Offbeats on steps ") +
      answer.map(i => i + 1).join(", ");
    get("pattern").replaceChildren(...slots.map(i => {
      const step = document.createElement("span");
      step.textContent = String(i + 1);
      step.classList.toggle("hit", answer.includes(i));
      return step;
    }));
    get("reason").textContent = reason;
    examples.forEach((button, n) => button.setAttribute("aria-pressed", String(index === n)));
  }
  showCase(0);

  // One source on the transport's audio clock, with one clean bar for either side.
  const mix = sampler(song, (take) => /** @type {Patch & {hits:Hit[]}} */ (take.patch).hits);
  /** @type {AudioBufferSourceNode | undefined} */
  let source;
  let playback = 0,
    frame = 0;
  function stop() {
    playback++;
    showPair();
    cancelAnimationFrame(frame);
    source?.stop();
    source?.disconnect();
    source = undefined;
    get("rings").querySelector(".lit")?.classList.remove("lit");
    get("listen").textContent = "Bar 1 · Free Play track settings";
  }
  /** @param {"A"|"B"|"first"|"second"} side */
  async function listen(side) {
    if (!choice) return;
    const turn = side === "first" || side === "second";
    const status = turn ? turnStatus : get("listen");
    if (turn && [pair.first, pair.second].some((name) => turns.needsDrums(name, desk.read().mute))) {
      status.textContent = "Turn on Drums in the loop mixer to hear both transitions.";
      return;
    }
    desk.pause();
    document.dispatchEvent(new CustomEvent("score-play", { detail: "evals" }));
    if (parent !== window) parent.postMessage({ kind: "studio-audio" }, "*");
    const id = ++playback;
    status.textContent = "Loading instruments…";
    try {
      const ctx = desk.audio();
      const part =
        side !== "B"
          ? desk.read().parts[0]
          : desk.preview(choice.plan, desk.read().bassline);
      await Promise.all([resumeStudioAudio(ctx), desk.bank(desk.instruments([part]))]);
      if (id !== playback || document.hidden || !root.open) return;
      if (!part.hits.length) {
        status.textContent = "Turn on a track above to hear this mix.";
        return;
      }
      // A handoff can prepend a recording with its own duration. Use the written grid.
      const bar = song.bars.length - 1;
      const take = (/** @type {Hit[]} */ hits) => ({
        bar,
        dry: true,
        solo: false,
        patch: { hits, branch: /** @type {const} */ ("if"), guitar: [], plucks: [], attack: 0, level: 0 },
      });
      const result = mix(take([]), take(part.hits));
      const buffer = ctx.createBuffer(2, result.left.length, song.rate);
      buffer.getChannelData(0).set(result.left);
      buffer.getChannelData(1).set(result.right);
      const node = ctx.createBufferSource();
      node.buffer = turn ? turns.make(pair[side], 11).apply(buffer, part) : buffer;
      const gain = ctx.createGain();
      node.connect(gain).connect(studioSound.output(ctx));
      const at = ctx.currentTime + 0.03;
      gain.gain.setValueAtTime(1, at + buffer.duration - 0.012);
      gain.gain.linearRampToValueAtTime(0, at + buffer.duration);
      node.onended = () => {
        gain.disconnect();
        if (source !== node || id !== playback) return;
        if (turn && !document.hidden && root.open) pair.heard.add(side);
        stop();
      };
      source = node;
      node.start(at);
      if (turn) {
        get(side).classList.add("playing");
        status.textContent = "Playing " + pair[side] + " · bar 1";
        return;
      }
      const steps = get("rings").querySelectorAll("[data-step]");
      function paint() {
        const slot = Math.floor(((ctx.currentTime - at) * 8) / buffer.duration);
        steps.forEach((step, i) => step.classList.toggle("lit", i === slot));
        frame = requestAnimationFrame(paint);
      }
      paint();
      get("listen").textContent = "Playing " + side + " · bar 1";
    } catch {
      if (id === playback) status.textContent = "Allow audio, then try playing the bar again.";
    }
  }
  get("a").onclick = () => void listen("A");
  get("b").onclick = () => void listen("B");
  get("stop").onclick = stop;
  document.addEventListener("score-stop", stop);
  document.addEventListener("score-play", stop);

  let online = false;
  document.addEventListener("score-offline", (event) => {
    if (running) get("offline").textContent = /** @type {CustomEvent<string>} */ (event).detail;
  });
  document.addEventListener("score-ai", (event) => {
    online = /** @type {CustomEvent<boolean>} */ (event).detail;
    get("trials").hidden = !online;
    get("allowance").hidden = !proposals.hosted;
    get("offline").hidden = online;
    if (online) scope();
    else cancel();
  });
  const repeat = /** @type {HTMLSelectElement} */ (get("repeat"));
  /** @type {AbortController|undefined} */
  let running;
  function scope() {
    if (!online) return;
    const { brief, palette, call } = desk.request();
    const n = Number(repeat.value);
    const bits = call.reduce((mask, i) => mask | (1 << i), 0);
    const feasible = names.some((name) => matches(song.replies[name][bits - 1]));
    get("possible").textContent = feasible
      ? ""
      : "Change your call or choose another check. All three rules miss this goal with the current rhythm.";
    get("run").toggleAttribute("disabled", !feasible);
    get("data").textContent =
      "Each trial asks for “" +
      brief +
      "” with " +
      palette +
      " and steps " +
      call.map((i) => i + 1).join(", ") +
      ".";
    get("run").textContent = "Ask " + proposals.provider + " × " + n;
    get("scope").textContent =
      (proposals.hosted
        ? "Each trial counts toward the studio’s daily limit for Cloudflare AI."
        : "Uses the selected model on this computer.") + " Times cover the full request and validation.";
  }
  function busy(/** @type {boolean} */ active) {
    get("run").hidden = active;
    get("cancel").hidden = !active;
    repeat.disabled = active;
    field.disabled = active;
    get("progress").classList.toggle("is-loading", active);
  }
  function cancel() {
    if (!running) return;
    running.abort();
    running = undefined;
    busy(false);
    get("progress").textContent = "Stopped. Completed trials stay available until you change the score.";
  }
  const field = /** @type {HTMLSelectElement} */ (get("goal"));
  /** @param {number[]} onsets */
  function matches(onsets) {
    if (field.value === "single") return onsets.length === 1;
    return onsets.includes(7) === (field.value === "pickup");
  }
  field.onchange = clear;
  repeat.onchange = scope;
  get("cancel").onclick = cancel;
  document.addEventListener("score-request", cancel);

  async function run() {
    if (!online || running || !root.open || document.hidden || get("run").hasAttribute("disabled")) return;
    const request = desk.request();
    const total = Number(repeat.value);
    if (![1, 2, 3].includes(total)) return;
    if (
      !request.brief.trim() ||
      request.brief.length > 180 ||
      /[\p{C}\p{Z}]/u.test(request.brief.replaceAll(" ", ""))
    ) {
      get("progress").textContent = "Describe the music at the top of Free Play. Use regular spaces between words.";
      return;
    }
    document.dispatchEvent(new Event("score-request"));
    const owner = new AbortController();
    running = owner;
    const log = get("log");
    log.replaceChildren();
    if (choice?.source !== "Rules") {
      stop();
      choice = undefined;
      show();
    }
    busy(true);
    let passed = 0,
      matched = 0;
    /** @type {HTMLMeterElement[]} */
    const times = [];
    const signatures = new Set();
    try {
      if (!proposals.hosted) await proposals.ready();
      if (owner !== running) return;
      const provider = proposals.provider;
      const selection = proposals.selection;
      scope();
      for (let i = 1; i <= total; i++) {
        get("progress").textContent = "Trial " + i + " of " + total + " · " + provider;
        const start = performance.now();
        const timeout = AbortSignal.timeout(20000);
        const signal = AbortSignal.any([owner.signal, timeout]);
        let result;
        try {
          result = await proposals.send("/compose", JSON.stringify(request), signal);
          if (owner !== running) return;
          if (signal.aborted || proposals.selection !== selection || !desk.valid(result)) throw Error();
          proposals.checked(signal, "Trial " + i);
        } catch (error) {
          if (owner !== running) return;
          const elapsed = Math.round(performance.now() - start);
          get("progress").textContent =
            "Playable replies · " +
            passed +
            " of " +
            total +
            ". Trial " +
            i +
            " stopped after " +
            elapsed +
            " ms. " +
            (timeout.aborted ? "Request timed out." : proposals.recovery(error));
          return;
        }
        const ms = Math.round(performance.now() - start);
        const plan = result;
        const signature = [plan.harmony, plan.direction, plan.groove, plan.reply].join(" · ");
        signatures.add(signature);
        const origin = proposals.hosted ? provider : "AI · " + provider;
        const answer = desk.preview(plan).answer;
        const match = matches(slots.filter((i) => answer[i] !== null));
        if (match) matched++;
        const row = document.createElement("div");
        log.append(row);
        const item = add(
          row,
          "Use as B · " +
            i +
            " · " +
            provider +
            " · " +
            ms +
            " ms · " +
            signature +
            (match ? " · Match" : " · Miss"),
          () => {
            stop();
            choice = { plan, source: origin, button: item };
            show();
            root.scrollIntoView({ block: "start" });
            get("b").focus({ preventScroll: true });
          },
        );
        item.setAttribute("aria-pressed", "false");
        const meter = document.createElement("meter");
        meter.setAttribute("aria-hidden", "true");
        times.push(meter);
        const longest = Math.max(ms, ...times.map((t) => t.value), 1);
        for (const bar of times) bar.max = longest;
        meter.value = ms;
        row.append(meter);
        passed++;
      }
      get("progress").textContent =
        "Playable replies · " +
        passed +
        " of " +
        total +
        ". Matches · " +
        matched +
        " of " +
        passed +
        ". " +
        signatures.size +
        (signatures.size === 1 ? " distinct arrangement." : " distinct arrangements.") +
        " The longest bar marks the slowest reply.";
    } catch (error) {
      if (owner === running) get("progress").textContent = proposals.recovery(error);
    } finally {
      if (running === owner) {
        running = undefined;
        busy(false);
      }
    }
  }
  get("run").onclick = () => void run();
  get("keep").onclick = () => {
    if (!choice) return;
    const { plan, source } = choice;
    desk.apply(
      plan,
      source === "Rules" ? "Your edit · " + plan.reply : source,
      desk.read().bassline,
    );
    get("listen").textContent = plan.reply + " is now the current reply (A).";
  };
  function clear() {
    const hadRun = running || get("log").childElementCount;
    cancel();
    stop();
    get("progress").textContent = hadRun ? "The setup changed. Run again for a fresh comparison." : "";
    get("log").replaceChildren();
    choice = undefined;
    show();
    scope();
  }
  document.addEventListener("score-edit", () => {
    for (const item of pairs) {
      item.heard.clear();
      item.pick = "";
    }
    clear();
  });
  function leave() {
    stop();
    cancel();
  }
  window.addEventListener("pagehide", leave);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) leave();
  });
  window.addEventListener("message", (event) => {
    if (
      event.source === parent &&
      (location.protocol === "file:" || event.origin === location.origin) &&
      ["studio-pause", "leave-mix"].includes(event.data?.kind)
    )
      leave();
  });
  root.ontoggle = () => {
    if (!root.open) leave();
    else scope();
  };
  queueMicrotask(clear);
}
