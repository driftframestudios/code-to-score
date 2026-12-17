(() => {
  /** @typedef {"stream"|"batch"} Player */
  /** @typedef {{revision:number,trace:[number,string,string][],notes:number[],arrivals:number[],batchStart:number,stream:number[],batch:number[]}} Run */
  /** @typedef {{guitar:number[],beat:number,lead:number,last:number,names:Record<number,string>,takes:Record<string,Run>,code:Record<string,string>}} Book */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  const song = /** @type {Score & Book} */ (JSON.parse(el("data").textContent || ""));
  const trace = select("trace"),
    source = select("source"),
    auto = /** @type {HTMLInputElement} */ (el("auto"));
  const loop = /** @type {HTMLInputElement} */ (el("loop"));
  const play = button("play"),
    cancel = button("cancel"),
    keep = button("keep");
  const choices = document.querySelectorAll("button[data-lane]");
  for (const title of Object.keys(song.takes)) trace.add(new Option(title));
  const CANCELLED = "Preview cancelled. Guitar and drums continue.";
  const duration = song.last + song.beat;
  let run = song.takes[trace.value];
  /** @type {Player} */
  let player = "stream";
  /** @type {Player} */
  let selected = player;
  let muted = false,
    queued = false,
    timer = 0,
    activeTrace = trace.value,
    activeAuto = false;
  /** @type {{revision:number, pitches:number[], attacks:number[]} | null} */
  let accepted = null;
  let cutoff = Infinity;
  let playing = false,
    turn = 0,
    origin = 0,
    frame = 0;
  /** @type {AudioContext | undefined} */
  let context;
  /** @type {AudioBufferSourceNode | undefined} */
  let bed;
  /** @type {{node:AudioBufferSourceNode, ms:number}[]} */
  let keys = [];
  const sample = samplesFor(song);
  const mix = sampler(song, () => []);
  /** @type {Take} */
  const baseline = {
    bar: 0,
    solo: false,
    dry: false,
    patch: { guitar: [], plucks: [], branch: "if", attack: 0, level: 0 },
  };
  const bedGain = Math.fround(0.67), keyGain = Math.fround(0.28);
  /** @type {number[]} */
  const backingAttacks = [];
  const backing = mix(baseline, baseline, backingAttacks);

  /** @param {number[]} times @param {boolean} cancelAfterTwo */
  const plannedCutoff = (times, cancelAfterTwo) =>
    cancelAfterTwo && times.length > 2 ? times[1] + song.lead : Infinity;

  /** @param {string} tag @param {string} value */
  function text(tag, value) {
    const item = document.createElement(tag);
    item.textContent = value;
    return item;
  }
  /** @param {string} id @param {number[]} times @param {string[]} labels */
  function lane(id, times, labels) {
    const row = el(id);
    const rail = /** @type {HTMLElement} */ (row.lastElementChild);
    rail.replaceChildren();
    row.classList.toggle("selected", id === player);
    times.forEach((ms, i) => {
      const item = text("span", labels[i] || "");
      item.style.left = (100 * ms) / duration + "%";
      item.dataset.ms = String(ms);
      item.title = (labels[i] || "Guitar") + " · " + ms + " ms";
      rail.append(item);
    });
    if (!times.length) rail.append(text("b", "Deadline missed"));
  }

  function showCode() {
    const ready = player === "stream" ? run.arrivals[0] : run.arrivals.at(-1);
    const next = player === "stream" ? run.stream[0] : run.batchStart;
    el("call").textContent =
      `BEAT = ${song.beat}    LEAD = ${song.lead}    LAST = ${song.last}\nslot(${ready}, 0) → ${next} ms`;
    el("code").textContent = song.code[source.value];
  }

  /** @param {number} ms */
  function tick(ms) {
    el("position").textContent = Math.floor(ms) + " ms";
    el("track").style.setProperty("--progress", (100 * ms) / duration + "%");
    const active = playing && !!bed;
    for (const item of document.querySelectorAll("[data-ms]")) {
      const at = Number(item.getAttribute("data-ms"));
      const lane = item.closest(".row");
      const selected = lane?.classList.contains("selected") ?? false;
      item.classList.toggle("cut", selected && at > cutoff);
      item.classList.toggle(
        "lit",
        active &&
          ms >= at &&
          ms < at + song.beat &&
          (!lane || lane.id === "guitar" || (selected && at <= cutoff)),
      );
    }
    cancel.disabled = !active || !!accepted || !run[player].some((at) => at > ms && at <= cutoff);
    if (active && !queued && ms >= cutoff && el("status").textContent !== CANCELLED)
      el("status").textContent = CANCELLED;
  }

  function draw() {
    const notes = run.notes.map((n) => song.names[n]);
    lane("stream", run.stream, notes);
    lane("batch", run.batch, notes);
    lane("guitar", song.guitar, []);

    el("explain").textContent =
      player === "stream"
        ? "Release each complete note on the next eligible beat."
        : "Wait for all four notes and reserve four beats together.";
    const clocks = el("clocks");
    clocks.replaceChildren();
    const stamps = [0, run.trace[0][0], run.arrivals[0], run.arrivals.at(-1), run.stream[0], run.batch[0]];
    ["Request", "First chunk", "First valid note", "Phrase ready", "Stream attack", "Batch attack"].forEach(
      (label, i) => {
        const value = stamps[i];
        const part = document.createElement("div");
        part.append(text("dt", label), text("dd", value === undefined ? "Miss" : String(value)));
        clocks.append(part);
      },
    );
    const wire = el("wire");
    wire.replaceChildren();
    for (const [ms, chunk, result] of run.trace) {
      const item = document.createElement("li");
      item.dataset.ms = String(ms);
      item.append(text("strong", ms + " ms · " + result), text("code", chunk.replaceAll("\n", " ↵\n")));
      wire.append(item);
    }
    el("policy").textContent =
      `Allow ${song.lead} ms to prepare each note. The last slot starts at ${song.last} ms. ` +
      (run.stream.length < run.notes.length
        ? "Note 4 misses by 1 ms. Only the first three stream notes fit."
        : !run.batch.length
          ? "A single beat remains for the stream. The batch needs four."
          : "Both schedules fit. Compare their first attacks.");
    el("revision").textContent = accepted
      ? `r${accepted.revision} · Guitar + keys`
      : `r${run.revision} · Guitar`;
    el("edit").textContent = accepted
      ? "Phrase kept in this tab. Press Play to hear all four notes."
      : "After all four notes play, choose Keep phrase to add them to the track in this tab.";
    keep.hidden = !!accepted;
    button("restore").hidden = !accepted;
    showCode();
    tick(0);
  }

  /** @param {string} message */
  function reset(message) {
    turn++;
    playing = false;
    cancelAnimationFrame(frame);
    clearInterval(timer);
    bed?.stop();
    bed = undefined;
    for (const { node } of keys) node.stop();
    keys = [];
    useSelection();
    cutoff = Infinity;
    keep.disabled = true;
    el("status").textContent = message;
    controls();
    draw();
  }
  function useSelection() {
    muted = queued = false;
    activeTrace = trace.value;
    activeAuto = auto.checked;
    run = song.takes[activeTrace];
    player = selected;
  }
  function controls() {
    trace.disabled = auto.disabled = !!accepted || (playing && !loop.checked);
    for (const choice of choices) {
      choice.setAttribute("aria-pressed", String(choice.getAttribute("data-lane") === selected));
      /** @type {HTMLButtonElement} */ (choice).disabled = trace.disabled;
    }
    button("restore").disabled = playing;
    play.textContent = playing ? "■ Stop" : "▶ Play";
  }
  function follow() {
    if (!playing || !context) return;
    tick(Math.min(duration, Math.max(0, 1000 * (context.currentTime - origin))));
    frame = requestAnimationFrame(follow);
  }

  /** @param {AudioContext} ctx */
  function scheduleKeys(ctx) {
    cutoff = muted ? 0 : Infinity;
    keys = [];
    if (muted) return;
    const attacks = accepted?.attacks ?? run[player];
    const notes = accepted?.pitches ?? run.notes;
    cutoff = plannedCutoff(attacks, !accepted && activeAuto);
    // The backing loops on the audio clock. Leave the first beat free to
    // admit changes without moving an attack that has already been heard.
    if (ctx.currentTime - origin > (song.beat - song.lead) / 1000) {
      reset("Playback fell behind. Press Play to start again.");
      return;
    }
    const gain = ctx.createGain();
    gain.gain.value = keyGain;
    gain.connect(studioSound.output(ctx));
    keys = attacks.map((ms, i) => {
      const wave = sample(String(notes[i]));
      const buffer = ctx.createBuffer(1, wave.length, song.rate);
      buffer.getChannelData(0).set(wave);
      const node = ctx.createBufferSource();
      node.buffer = buffer;
      node.connect(gain);
      return { node, ms };
    });
    for (const { node, ms } of keys) {
      node.start(origin + ms / 1000);
      if (ms > cutoff) node.stop(origin + cutoff / 1000);
    }
    el("status").textContent = accepted
      ? "Playing r2."
      : !attacks.length
        ? "Batch missed its deadline. Guitar only."
        : loop.checked
          ? "Switch players or traces for the next pass."
          : "Playing the preview over r1.";
  }

  function advance() {
    if (!bed?.loop || !context || context.currentTime < origin + duration / 1000) return;
    origin += duration / 1000;
    if (queued) {
      useSelection();
      draw();
    }
    scheduleKeys(context);
  }

  async function start() {
    const id = ++turn;
    playing = true;
    useSelection();
    controls();
    keep.disabled = true;
    cutoff = Infinity;
    el("status").textContent = "Preparing playback…";
    try {
      if (!context || context.state === "closed") {
        context = studioAudioContext();
        context.onstatechange = () => {
          if (bed && context?.state !== "running") leave();
        };
      }
      const ctx = context;
      await ctx.resume();
      if (id !== turn) return;
      if (ctx.state !== "running" || document.hidden) throw new Error();
      const track = ctx.createBuffer(2, backing.left.length, song.rate);
      track.getChannelData(0).set(backing.left);
      track.getChannelData(1).set(backing.right);
      bed = ctx.createBufferSource();
      bed.buffer = track;
      const bus = ctx.createGain();
      bus.gain.value = bedGain;
      bed.connect(bus).connect(studioSound.output(ctx));
      bed.onended = () => {
        if (turn !== id) return;
        playing = false;
        clearInterval(timer);
        cancelAnimationFrame(frame);
        bed = undefined;
        keys = [];
        controls();
        tick(duration);
        keep.disabled = !!accepted || cutoff !== Infinity || run[player].length !== run.notes.length;
        el("status").textContent = accepted
          ? "Your phrase finished playing."
          : cutoff !== Infinity
            ? "Preview cancelled. The original guitar part stays in place."
            : keep.disabled
              ? "The phrase missed its deadline. Choose another response trace to hear all four notes."
              : "All four notes played. Keep the phrase or try another take.";
      };
      origin = ctx.currentTime + 0.08;
      bed.loop = loop.checked;
      bed.start(origin);
      scheduleKeys(ctx);
      timer = window.setInterval(advance, 40);
      follow();
    } catch {
      if (id === turn) reset("Playback stopped. Press Play to retry.");
    }
  }
  play.onclick = () => (playing ? reset("Playback stopped.") : start());
  function discardQueued() {
    if (!queued) return;
    trace.value = activeTrace;
    auto.checked = activeAuto;
    selected = player;
    queued = false;
    controls();
  }
  cancel.onclick = () => {
    if (!context || !bed || accepted) return;
    const now = Math.max(0, (context.currentTime - origin) * 1000);
    if (!keys.some(({ ms }) => ms > now && ms <= cutoff)) return;
    discardQueued();
    muted = true;
    cutoff = now;
    for (const { node, ms } of keys) if (ms > cutoff) node.stop();
    tick(cutoff);
  };
  keep.onclick = () => {
    if (playing || keep.disabled || accepted) return;
    accepted = { revision: run.revision + 1, pitches: run.notes, attacks: run[player] };
    reset("Kept all four attacks together.");
  };
  button("restore").onclick = () => {
    accepted = null;
    reset("Original guitar track restored.");
  };
  function change() {
    if (!playing) return reset("Ready to preview.");
    queued = true;
    controls();
    el("status").textContent = "Change queued for the next pass.";
  }
  trace.onchange = auto.onchange = change;
  for (const choice of choices)
    choice.addEventListener("click", () => {
      selected = choice.getAttribute("data-lane") === "batch" ? "batch" : "stream";
      change();
    });
  loop.onchange = () => {
    advance();
    if (bed) bed.loop = loop.checked;
    if (!loop.checked) discardQueued();
    if (playing)
      el("status").textContent = loop.checked
        ? "Changes enter on the next pass."
        : "Finishing the current pass.";
    controls();
  };
  source.onchange = showCode;
  function leave() {
    if (playing) reset("Playback stopped. Press Play to start again.");
  }
  window.addEventListener("pagehide", leave);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) leave();
  });
  el("grid")
    .querySelector(".beats .rail")
    ?.append(...Array.from({ length: 8 }, (_, i) => text("b", String((i % 4) + 1))));
  reset("Stream selected. Press Play.");

  // The live keys join the stereo bus after saturation, on the same beat clock.
  offerPhrase(() => {
    const chosen = song.takes[trace.value];
    const times = accepted?.attacks ?? chosen[selected];
    const pitches = accepted?.pitches ?? chosen.notes;
    const until = muted && !queued ? cutoff : plannedCutoff(times, !accepted && auto.checked);
    const left = backing.left.map((x) => x * bedGain);
    const right = backing.right.map((x) => x * bedGain);
    const attacks = backingAttacks.slice();
    times.forEach((ms, i) => {
      if (ms > until) return;
      const frame = Math.round(ms * song.rate / 1000);
      const wave = sample(String(pitches[i]));
      attacks.push(frame);
      for (let j = 0; j < wave.length && frame + j < left.length; j++) {
        const key = Math.fround(wave[j] * keyGain);
        left[frame + j] += key;
        right[frame + j] += key;
      }
    });
    const status = accepted ? "Kept" : until < Infinity ? "Cancelled preview" :
      times.length ? "Preview" : "Deadline missed";
    return {
      label: "First note in",
      settings: [trace.value, selected, status].join(" · "),
      rate: song.rate, left, right, attacks,
    };
  }, leave);
})();
