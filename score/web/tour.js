(() => {
  /** @typedef {{audio:string, duration:number, line:string, notes:{at:number,label:string}[]}} TakeClip */
  /** @typedef {{name:string, title:string, cue:string, operation:string, labels:string[], effects:string[], link:string, instrument:string, color:string, focus:string}} Scene */
  /** @type {Record<string,Scene>} */
  const script = {
    duet: {
      name: "Rings",
      title: "Meet on the downbeat",
      cue: "Follow the mint diamonds. Move the plucks one eighth earlier to join the guitar.",
      operation: "Tuples · Window Seat, bar 9",
      labels: ["Offbeat", "One step earlier"],
      effects: [
        "The guitar starts on 0. The first pluck answers on 1.",
        "Subtract 1 from each pluck position. All three attacks now land with the guitar.",
      ],
      link: "window-seat.html",
      instrument: "Window Seat",
      color: "#233aca",
      focus: "36% 50%",
    },
    ending: {
      name: "Tape",
      title: "Find the ending",
      cue: "Listen for G B D E. Slide the four-note window across the cut at index 8.",
      operation: "Slices · retrieval",
      labels: ["Start at 0", "Start at 6"],
      effects: [
        "This clip has the right letters. The last two notes play in reverse order.",
        "The second window reaches across the cut. All four notes match in order.",
      ],
      link: "windows.html",
      instrument: "Tape windows",
      color: "#ffc743",
      focus: "50% 92%",
    },
    order: {
      name: "Drums",
      title: "Move a snare roll",
      cue: "Snap to the nearest 250 ms or add 100 ms of delay first. Watch the four dots under the kit.",
      operation: "Function order · milliseconds",
      labels: ["Snap first", "Delay first"],
      effects: [
        "The first hit moves from 460 to 500, then to 600 ms. Three more hits follow.",
        "Delay moves the hit to 560. Snap pulls it back to 500 ms. The entire roll comes in earlier.",
      ],
      link: "tapes.html#breakbeat",
      instrument: "Drum cut",
      color: "#412397",
      focus: "48% 88%",
    },
    pairing: {
      name: "Pairs",
      title: "Give D an accent",
      cue: "Five notes share four accents. Listen for the fifth note over the backing.",
      operation: "Iterators · pairing",
      labels: ["Strict pairs", "Default to 1"],
      effects: [
        "Python delivers F A C E before strict zip raises ValueError. The backing plays through the gap.",
        "The last pitch uses the default accent. D plays at 4 seconds.",
      ],
      link: "tapes.html#pairing",
      instrument: "Pairing board",
      color: "#853256",
      focus: "80% 16%",
    },
    stream: {
      name: "Stream",
      title: "Catch the last beat",
      cue: "Move a simulated message by one millisecond. The player needs 100 ms to prepare the note.",
      operation: "Streaming · recorded arrivals",
      labels: ["3,400 ms", "3,401 ms"],
      effects: [
        "The last note is ready exactly 100 ms before the slot. E♯ sounds at 3.5 seconds.",
        "The player needs one more millisecond. The first three notes stay in place and the guitar carries on.",
      ],
      link: "stream.html",
      instrument: "First note in",
      color: "#4fe5cc",
      focus: "90% 50%",
    },
    encore: {
      name: "Encore",
      title: "Lift the fourth pluck",
      cue: "Change one index in an eight-note figure. Listen for the two high notes side by side.",
      operation: "Chord indices · Afterglow, 2:00",
      labels: ["Index 1", "Index 3"],
      effects: [
        "The fourth pluck is A♯. E♯ follows it. The figure repeats over the same bass and drums.",
        "The fourth and fifth plucks both use E♯. The last four attacks rise an octave.",
      ],
      link: "afterglow.html",
      instrument: "Afterglow",
      color: "#412397",
      focus: "77% 30%",
    },
  };
  /** @param {string} id */
  const get = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @type {{rate:number,scenes:{id:string,takes:TakeClip[]}[]}} */
  const { scenes, rate } = JSON.parse(get("data").textContent || "");
  const mode = /** @type {HTMLSelectElement} */ (get("mode"));
  const position = /** @type {HTMLInputElement} */ (get("position"));
  const drawing = get("drawing"),
    camera = get("camera");
  const reduce = matchMedia("(prefers-reduced-motion:reduce)");
  const advanced = () => mode.value === "tour";
  let cue = -1,
    offset = 0,
    origin = 0,
    painted = -2,
    frame = 0,
    done = false;
  // Schedule the whole route on one clock. The camera can miss a frame without
  // delaying the next entrance. A loop reuses the selected range of that score.
  let length = 0;
  const cues = scenes.flatMap(({ takes }, scene) =>
    takes.flatMap((clip, side) =>
      Array.from({ length: clip.duration < 4 ? 2 : 1 }, () => {
        const start = length;
        length += clip.duration;
        return { scene, side, clip, start };
      }),
    ),
  );
  const take = () => cues[cue].clip;
  /** @type {AudioContext | undefined} */
  let context;
  /** @type {AudioBuffer | undefined} */
  let recording;
  /** @type {AudioBufferSourceNode | undefined} */
  let source;
  /** @param {AudioContext} clock */
  function assemble(clock) {
    const track = clock.createBuffer(2, Math.round(length * rate), rate);
    const left = track.getChannelData(0),
      right = track.getChannelData(1);
    for (const { clip, start } of cues) {
      const data = atob(clip.audio);
      const base = Math.round(start * rate);
      for (let i = 0; i < data.length; i += 4) {
        const frame = base + i / 4;
        left[frame] = signed(data, i);
        right[frame] = signed(data, i + 2);
      }
    }
    return track;
  }
  /** @param {string} data @param {number} i */
  function signed(data, i) {
    const value = data.charCodeAt(i) + data.charCodeAt(i + 1) * 256;
    return (value >= 32768 ? value - 65536 : value) / 32767;
  }
  const chapters = scenes.map(({ id }, i) => {
    const button = document.createElement("button");
    const name = script[id].name;
    button.innerHTML = `${i + 1}<span> · ${name}</span>`;
    button.setAttribute("aria-label", `${i + 1}. ${name}`);
    button.onclick = () => enter(i);
    get("chapters").append(button);
    return button;
  });
  function motion() {
    const { scene, side } = cues[cue];
    const t = offset,
      clip = take(),
      id = scenes[scene].id;
    const current = clip.notes.findLastIndex((n) => n.at <= t);
    const rest = (id === "stream" && side && t >= 3.5) || (id === "pairing" && !side && t >= 4);
    const index = id === "duet" ? Math.min(7, Math.floor(t * 4)) : rest ? -1 : current;
    if (index !== painted) {
      painted = index;
      drawing.innerHTML = filmArt(id, !!side, index) || secondAct(id, !!side, index);
    }
    const fraction = t / clip.duration;
    for (const group of drawing.querySelectorAll("[data-turn]")) {
      const angle = reduce.matches ? 0 : fraction * 360;
      group.setAttribute("transform", `rotate(${angle} ${group.getAttribute("data-turn")})`);
    }
    position.value = String(t);
    const last = clip.notes[current];
    const label =
      id === "pairing" && !side && t >= 4
        ? "ValueError"
        : id === "stream" && side && t >= 3.5
          ? "Rest"
          : (last?.label ?? "Lead-in");
    const readout = `${t.toFixed(2)} / ${clip.duration} s · ${label}`;
    if (get("readout").textContent !== readout) get("readout").textContent = readout;
  }
  function controls() {
    get("play").textContent = source
      ? "Ⅱ Pause"
      : done
        ? "▶ Replay tour"
        : offset > 0 && offset < take().duration
          ? "▶ Resume"
          : advanced()
            ? "▶ Play tour"
            : "▶ Play";
  }
  function sampleClock() {
    if (!source || !context) return;
    const time = Math.max(0, context.currentTime - origin);
    if (advanced()) {
      const next = cues.findLastIndex((c) => c.start <= time);
      if (next !== cue) show(next);
    }
    const elapsed = Math.max(0, time - cues[cue].start);
    offset = source.loop ? elapsed % take().duration : Math.min(elapsed, take().duration);
    motion();
  }
  function animate() {
    sampleClock();
    if (source) frame = requestAnimationFrame(animate);
  }
  function release() {
    cancelAnimationFrame(frame);
    if (source) {
      source.onended = null;
      source.stop();
      source.disconnect();
      source = undefined;
    }
  }
  function pause() {
    sampleClock();
    release();
    controls();
  }
  function failed() {
    pause();
    get("status").textContent = "Press Play to try this take again.";
  }
  function finish() {
    release();
    if (advanced()) {
      show(cues.length - 1);
      done = true;
      get("status").textContent = "Tour complete. Open Afterglow to play along or pick another scene.";
    }
    offset = take().duration;
    motion();
    controls();
  }
  function start() {
    get("status").textContent = "";
    try {
      const clock = (context ??= studioAudioContext());
      recording ??= assemble(clock);
      const player = clock.createBufferSource();
      const begin = cues[cue].start;
      player.buffer = recording;
      player.loop = mode.value === "loop";
      player.loopStart = begin;
      player.loopEnd = begin + take().duration;
      player.connect(clock.destination);
      player.onended = () => {
        if (source === player) finish();
      };
      const when = clock.currentTime;
      origin = when - begin - offset;
      if (player.loop || advanced()) player.start(when, begin + offset);
      else player.start(when, begin + offset, take().duration - offset);
      source = player;
      void clock.resume().catch(() => {
        if (source === player) failed();
      });
      controls();
      animate();
    } catch {
      failed();
    }
  }
  /** @param {number} next */
  function show(next) {
    // A repeated phrase keeps its heading and live announcement.
    const repeated = cue >= 0 && take() === cues[next].clip;
    cue = next;
    if (repeated) return;
    const { scene, side } = cues[cue];
    const { id } = scenes[scene],
      info = script[id],
      clip = take();
    get("number").textContent = `Scene ${scene + 1} of ${scenes.length} · Take ${side ? "B" : "A"}`;
    get("title").textContent = info.title;
    get("cue").textContent = info.cue;
    get("operation").textContent = info.operation;
    get("line").textContent = clip.line;
    get("effect").textContent = info.effects[side];
    get("open").textContent = "Open " + info.instrument + " →";
    get("open").setAttribute("href", studioPage(info.link) + (id === "ending" ? "#start=" + (side ? 6 : 0) : ""));
    get("status").textContent = "";
    chapters.forEach((b, i) => b.setAttribute("aria-current", String(i === scene)));
    for (const [i, key] of ["a", "b"].entries()) {
      get(key).textContent = info.labels[i];
      get(key).setAttribute("aria-pressed", String(side === i));
    }
    get("stage").style.setProperty("--screen", info.color);
    get("stage").style.setProperty("--focus", info.focus);
    position.max = String(clip.duration);
    painted = -2;
  }
  /** @param {number} next @param {number} at @param {boolean} run */
  function seek(next, at, run) {
    release();
    done = false;
    get("status").textContent = "";
    if (cue !== next) show(next);
    offset = at;
    // Seeking to the end during playback follows the selected playback mode.
    if (run && at >= take().duration) {
      if (advanced() && next + 1 < cues.length) show(next + 1);
      else if (mode.value !== "loop") return finish();
      offset = 0;
    }
    motion();
    if (run && !document.hidden) start();
    else controls();
  }
  /** @param {number} scene */
  function enter(scene, side = 0, play = !!source) {
    seek(
      cues.findIndex((c) => c.scene === scene && c.side === side),
      0,
      play,
    );
  }
  for (const [i, key] of ["a", "b"].entries()) {
    get(key).onclick = () => {
      if (advanced()) mode.value = "once";
      enter(cues[cue].scene, i);
    };
  }
  mode.onchange = () => seek(cue, offset, !!source);
  get("play").onclick = () => {
    if (source) pause();
    else if (done) enter(0, 0, true);
    else if (offset >= take().duration) seek(cue, 0, true);
    else start();
  };
  get("restart").onclick = () => enter(0, 0, false);
  get("prev").onclick = () => enter((cues[cue].scene + scenes.length - 1) % scenes.length);
  get("next").onclick = () => enter((cues[cue].scene + 1) % scenes.length);
  camera.onclick = () => {
    const zoom = drawing.parentElement?.classList.toggle("zoom") ?? false;
    camera.setAttribute("aria-pressed", String(zoom));
    camera.textContent = zoom ? "Full view" : "Close-up";
  };
  position.oninput = () => seek(cue, Number(position.value), !!source);
  // A touch can become page scroll. Commit only a tap or a released horizontal scrub.
  const rail = get("seek");
  rail.onpointerdown = (event) => {
    if (event.target !== rail || !event.isPrimary || event.button !== 0) return;
    const id = event.pointerId,
      initial = cue;
    rail.setPointerCapture(id);
    rail.onpointerup = (end) => {
      if (end.pointerId !== id || cue !== initial) return;
      const dy = Math.abs(end.clientY - event.clientY);
      if (dy > 6 && dy > Math.abs(end.clientX - event.clientX)) return;
      const { left, width } = rail.getBoundingClientRect();
      position.value = String((take().duration * (end.clientX - left)) / width);
      position.dispatchEvent(new Event("input"));
    };
    rail.onlostpointercapture = () => {
      rail.onpointerup = null;
    };
  };
  reduce.onchange = () => {
    if (reduce.matches) {
      pause();
      mode.value = "once";
      seek(cue, offset, false);
    } else motion();
  };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pause();
  });
  window.addEventListener("pagehide", pause);
  window.addEventListener("pageshow", () => {
    motion();
    controls();
  });
  if (reduce.matches) mode.value = "once";
  seek(0, 0, false);
})();
