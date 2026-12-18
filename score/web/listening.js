(() => {
  /** @typedef {{role:string,sources:number[],chosen:number,proposed:number[],played:number[],target:number[],missing:number[],extra:number[],ms:number}} Row */
  /** @typedef {{route:string,total:number,original:number[],takes:Row[],clips:string[],gateway?:{circuit:string}}} Pass */
  /** @param {string} id */
  const get = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (get(id));
  /** @param {string} id */
  const checked = (id) => /** @type {HTMLInputElement} */ (get(id)).checked;
  /** @type {{local:boolean,sources:Record<number,{clip:string,slots:number[]}>,performances:Record<string,string>,passes:Pass[]}} */
  const data = JSON.parse(get("data").textContent || "");
  const route = proposals.hosted ? "hosted model" : "local model";
  const names = ["Original", "Space for a vocal", "Pickup"];
  let pass = data.passes[0],
    choice = 2;
  /** @type {AudioContext | undefined} */
  let ctx;
  /** @type {AudioBufferSourceNode | undefined} */
  let source;
  /** @type {AbortController | undefined} */
  let pending;
  let started = 0,
    frame = 0,
    ticket = 0,
    active = false,
    now = -1;
  const duration = () => Number(/** @type {HTMLSelectElement} */ (get("span")).value);
  /** @param {string} line */
  function status(line) {
    get("status").textContent = line;
  }
  function paint() {
    const step =
      source && ctx ? Math.floor(Math.max(0, ctx.currentTime - started) * 4) % (duration() * 4) : -1;
    if (step !== now) {
      now = step;
      get("clock").textContent = step < 0 ? "9 · 0" : 9 + Math.floor(step / 8) + " · " + (step % 8);
      for (const dot of get("choices").querySelectorAll("span"))
        dot.classList.toggle("now", step >= 0 && Number(dot.textContent) === step % 8);
    }
    if (source) frame = requestAnimationFrame(paint);
  }
  function stop() {
    ticket++;
    active = false;
    if (source) {
      source.onended = null;
      source.stop();
      source.disconnect();
      source = undefined;
    }
    cancelAnimationFrame(frame);
    paint();
    button("play").textContent = "▶ Play";
  }
  /** @param {boolean} [restart] */
  async function play(restart = false) {
    const turn = ++ticket;
    active = true;
    button("play").textContent = "■ Stop";
    try {
      ctx ??= studioAudioContext();
      const context = ctx;
      await resumeStudioAudio(context);
      if (turn !== ticket) return;
      const key = pass.clips[choice];
      const bytes = Uint8Array.from(atob(data.performances[key]), (ch) => ch.charCodeAt(0));
      const buffer = await context.decodeAudioData(bytes.buffer);
      if (turn !== ticket) return;
      const next = context.createBufferSource();
      next.buffer = buffer;
      next.loop = checked("loop");
      next.loopEnd = duration();
      next.connect(studioSound.output(context));
      const time = context.currentTime;
      const offset = source && !restart ? (time - started) % duration() : 0;
      if (source) {
        source.onended = null;
        source.stop(time);
        source.disconnect();
      }
      source = next;
      started = time - offset;
      next.onended = () => {
        if (source === next) stop();
      };
      if (next.loop) next.start(time, offset);
      else next.start(time, offset, duration() - offset);
      cancelAnimationFrame(frame);
      paint();
    } catch {
      if (turn === ticket) {
        stop();
        status("Check audio playback and press Play to try again.");
      }
    }
  }
  function select() {
    for (const [i, b] of Array.from(get("choices").children).entries()) {
      b.setAttribute("aria-pressed", String(i === choice));
      b.children[0].textContent = (i === choice ? "✓ " : "") + names[i];
    }
    if (active) void play();
  }
  /** @param {number[]} hits */
  const slots = (hits) => hits.join(" · ") || "none";
  function draw() {
    const model = pass.route === route;
    const cloud = proposals.hosted && model;
    get("origin").textContent = model
      ? "AI answers · " + proposals.provider
      : "Python · rule replay";
    get("explain").textContent = model
      ? cloud
        ? "Cloudflare chose a source bar for each part. The browser checked the notes and plays the matching mixes."
        : "The model chose a source for each part. Python checked the notes and mixed the takes."
      : "Python chose the highest ranked alternative during export. " +
        (data.local
          ? proposals.ask + " to choose from the same sources."
          : "Use the local evaluation command in score/listening.md to ask your model.");
    get("choices").replaceChildren();
    get("reports").replaceChildren();
    names.forEach((name, i) => {
      const row = pass.takes[i - 1];
      const b = document.createElement("button");
      b.append(document.createElement("b"));
      const hits = row?.played ?? pass.original;
      b.setAttribute("aria-label", name + " · plucks on " + slots(hits));
      for (let j = 0; j < 8; j++) {
        const cell = document.createElement("span");
        cell.textContent = String(j);
        cell.dataset.hit = row?.missing.includes(j)
          ? "○"
          : row?.extra.includes(j)
            ? "+"
            : hits.includes(j)
              ? "●"
              : "·";
        b.append(cell);
      }
      b.onclick = () => {
        choice = i;
        select();
      };
      get("choices").append(b);
      if (!row) return;
      const report = document.createElement("section"),
        title = document.createElement("h2");
      title.textContent = name + " · bar " + row.chosen;
      report.append(title);
      for (const text of [
        "Ranked sources " + slots(row.sources) + "  /  " + row.ms + " ms to choose and check",
        "Requested " + slots(row.target) + "  /  Proposed " + slots(row.proposed),
        "Played " + slots(hits),
        row.missing.length || row.extra.length
          ? [
              row.missing.length ? "Missing " + slots(row.missing) : "",
              row.extra.length ? "Extra " + slots(row.extra) : "",
            ]
              .filter(Boolean)
              .join("  /  ")
          : "All requested plucks played.",
      ]) {
        const p = document.createElement("p");
        p.textContent = text;
        report.append(p);
      }
      get("reports").append(report);
    });
    get("elapsed").textContent =
      (model ? "Live comparison" : "Export comparison") +
      " · " +
      pass.total +
      (cloud ? " ms for both choices on the server" : " ms including search and mixing") +
      (pass.gateway ? " · Gateway circuit " + pass.gateway.circuit : "") +
      ". Steps run from 0 to 7 in each bar.";
    now = -1;
    select();
  }
  function retire() {
    pending?.abort();
    pending = undefined;
    button("cancel").hidden = true;
    button("ask").disabled = false;
  }
  function rules() {
    retire();
    pass = data.passes[Number(checked("omit"))];
    draw();
    status(
      checked("omit") ? "Bar 57 is out. Listen for the gap on step 7." : "The full collection is available.",
    );
  }
  button("rules").onclick = rules;
  get("omit").onchange = rules;
  button("ask").hidden = !data.local;
  if (data.local)
    proposals.disclose(
      "ask",
      "Cloudflare AI picks a phrase for each take. Let it use bar 57 or leave that bar out and listen for the missing note.",
    );
  button("cancel").onclick = () => {
    retire();
    status("Request cancelled. You can still play your last comparison.");
  };
  /** @param {Pass} result */
  function complete(result) {
    const reference = data.passes[Number(checked("omit"))];
    /** @param {number[]} a @param {number[]} b */
    const same = (a, b) => Array.isArray(a) && a.length === b.length && a.every((v, i) => v === b[i]);
    if (
      result.route !== route ||
      !Number.isInteger(result.total) ||
      result.total < 0 ||
      !same(result.original, reference.original) ||
      !Array.isArray(result.clips) ||
      result.clips.length !== reference.clips.length ||
      result.clips[0] !== reference.clips[0] ||
      !Array.isArray(result.takes) ||
      result.takes.length !== reference.takes.length ||
      (proposals.hosted
        ? "gateway" in result
        : !["closed", "open", "half-open"].includes(result.gateway?.circuit ?? ""))
    )
      return false;
    return result.takes.every((row, index) => {
      const expected = reference.takes[index];
      if (
        !row ||
        row.role !== expected.role ||
        !expected.sources.includes(row.chosen) ||
        !same(row.sources, expected.sources) ||
        !Number.isInteger(row.ms) ||
        row.ms < 0
      )
        return false;
      const source = data.sources[row.chosen];
      if (!source || result.clips[index + 1] !== source.clip) return false;
      const played = source.slots;
      return (
        same(row.proposed, played) &&
        same(row.played, played) &&
        same(row.target, expected.target) &&
        same(
          row.extra,
          played.filter((n) => !expected.target.includes(n)),
        ) &&
        same(
          row.missing,
          expected.target.filter((n) => !played.includes(n)),
        )
      );
    });
  }
  button("ask").onclick = async () => {
    if (!data.local || pending) return;
    const turn = new AbortController();
    pending = turn;
    button("ask").disabled = true;
    button("cancel").hidden = false;
    status("Waiting for both arrangers. You can keep listening.");
    try {
      const result = await proposals.send("/compare", JSON.stringify({ omit: checked("omit") }), turn.signal);
      if (turn === pending) {
        if (!complete(result)) throw Error();
        retire();
        pass = result;
        draw();
        status("Both takes are ready.");
      }
    } catch (error) {
      if (turn === pending) {
        retire();
        status(proposals.recovery(error) + " Your last comparison is ready.");
      }
    }
  };
  button("play").onclick = () => (active ? stop() : void play());
  get("loop").onchange = () => {
    if (active) void play();
  };
  get("span").onchange = () => {
    if (active) void play(true);
  };
  function leave() {
    stop();
    if (pending) button("cancel").click();
  }
  window.addEventListener("pagehide", leave);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) leave();
  });
  registerTake(async () => {
    const take = pass.takes[choice - 1];
    const seconds = duration();
    const notes = take?.played ?? pass.original;
    const label = names[choice] + (seconds === 2 ? " · bar 9" : " · bars 9–10");
    const origin = take ? pass.route + " · source bar " + take.chosen : "Written part";
    const wave = await takeWav(data.performances[pass.clips[choice]]);
    const rate = wave.sampleRate;
    return [
      {
        label,
        settings: origin + " · 120 BPM · glass plucks on " + slots(notes) + " over the band",
        rate,
        left: wave.getChannelData(0).slice(0, rate * seconds),
        right: wave.getChannelData(1).slice(0, rate * seconds),
        attacks: Array.from({ length: seconds / 2 }, (_, i) =>
          notes.map((n) => rate * (i * 2 + n / 4)),
        ).flat(),
        palette: "Glass",
        guides: [{ label: "Selected plucks", steps: notes }],
      },
    ];
  }, stop);
  draw();
})();
