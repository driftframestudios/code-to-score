(() => {
  /** @typedef {{harmony:string,direction:string,groove:string,reply:string}} Choices */
  /** @typedef {Choices & {palette:string}} Arrangement */
  /** @typedef {(number|null)[]} Notes */
  /** @typedef {{bar:number,slot:number,playing:boolean,notes:Notes} & Arrangement} Frame */

  /** @typedef {Patch & {parts: LoopPart[], plan:Arrangement, author:string}} Mix */
  /** @typedef {{
   * scales:Record<string,number[]>, dropChoices:DropOptions, pickups:PickupBank, openings:Record<string,{mix:string,brief:string}>, directions:SongOptions, turnTrials:TurnTrial[], drumTurns:string[],
   * pictures:Record<string,{title:string,steps:number[],take:string}>,
   * voiceBanks:Record<string,{url:string,bytes:Record<string,number>}>, local:boolean, palettes:string[], choices:Record<keyof Choices,string[]>,
   * chords:Record<string,number[]>,progressions:Record<string,string[]>,
   * paths:Record<string,number[]>, replies:Record<string,number[][]>,
   * rhythms:Record<string,{bass:Hit[],drums:Hit[]}>,accents:Record<string,Hit[]>,fills:Record<string,Hit[]>
   * }} Library */
  const el = (/** @type {string} */ id) => /** @type {HTMLElement} */ (document.getElementById(id));
  const input = (/** @type {string} */ id) => /** @type {HTMLInputElement} */ (el(id));
  const song = /** @type {GalleryScore & Library} */ (JSON.parse(el("data").textContent || ""));
  // The transferred performance has its own duration. The answer keeps its written grid.
  const replyBars = song.bars.slice();
  const voices = ["pad", "bass", "drums", "call", "answer"];
  const fields = /** @type {(keyof Choices)[]} */ (Object.keys(song.choices));
  const select = (/** @type {keyof Choices} */ id) => /** @type {HTMLSelectElement} */ (el(id));
  const options = { ...song.choices, harmony: Object.keys(song.progressions) };
  const ornaments = { pulse: song.accents, fill: song.fills };
  const brief = input("brief");
  const params = new URLSearchParams(location.search);
  const presets = {
    space: "Leave space over a warm, slow groove.",
    drive: "Build a bright driving rhythm with a rising answer.",
  };
  const preset = params.get("brief");
  brief.value =
    preset === "space" || preset === "drive" ? presets[preset] : "A jazzy two-step with a bouncing answer.";
  const controls = galleryControls(song);
  const field = controls.field;
  song.synthesize = transposeBank(song);
  const seed = studioLink.music(params);
  const sound = seed.get("palette") === "Acid" ? "Sweep" : seed.get("palette");
  let palette = sound && song.palettes.includes(sound) ? sound : "Glass";
  let call = [0, 3, 6];
  let bassline = "";
  let retireComparison = () => {};
  const slots = Array.from({ length: 8 }, (_, i) => i);
  const mask = (/** @type {number[]} */ taps) => taps.reduce((bits, i) => bits | (1 << i), 0);
  const embedded = params.has("embed") && parent !== window;

  const wheel = loopWheel(el, song.arpShapes, seed.get("arp") || "", manual, paint);

  // Each pad owns just its part of the mix. Keep the legacy brief links as complete presets.
  const words = {
    Space: { groove: "Half-time", reply: "Space" },
    Drive: { groove: "House", reply: "Ripple" },
    Jazz: { harmony: "Turnaround" },
    Minor: { harmony: "Undertow" },
    Rise: { direction: "up" },
    Fall: { direction: "down" },
  };
  const quick = /** @type {HTMLDetailsElement} */ (el("quick-mix"));
  const syncWords = Object.entries(words).map(([label, patch]) => {
    const button = document.createElement("button");
    button.textContent = label;
    button.onclick = () => {
      if (button.getAttribute("aria-pressed") === "true") return;
      perform({ ...mix.plan, ...patch }, "Quick mix", bassline);
    };
    const group = "groove" in patch ? "groove" : "harmony" in patch ? "harmony" : "direction";
    el("quick-" + group).append(button);
    const entries = /** @type {[keyof Choices, string][]} */ (Object.entries(patch));
    return () => button.setAttribute("aria-pressed", String(entries.every(([k, v]) => mix.plan[k] === v)));
  });

  /** @returns {LoopSettings} */
  function settings() {
    return {
      palette,
      call: [...call],
      bassline,
      pulse: field("pulse").value,
      fill: field("fill").value,
      arp: wheel.read(select("direction").value),
      harmony: select("harmony").value,
      direction: select("direction").value,
      groove: select("groove").value,
      reply: select("reply").value,
      mute: voices.map((id) => (input(id).checked ? "0" : "1")).join(""),
      camera: view("call").value,
      display: view("answer").value,
      callFx: callPanel.gesture.value,
      answerFx: answerPanel.gesture.value,
      callLead: callPanel.voice.value,
      answerLead: answerPanel.voice.value,
      tonic: field("tonic").value,
      mode: field("mode").value,
    };
  }

  // Capture one mix per downbeat, including the voices for the previous bar's release.
  /** @param {string} author @param {LoopSettings} [state] @returns {Mix} */
  function arrange(author, state = settings()) {
    const { call: taps, bassline, mute, tonic, mode, harmony, direction, groove, reply, palette } = state;
    const plan = { harmony, direction, groove, reply, palette };
    const answer = song.replies[reply][mask(taps) - 1];
    const rhythm = song.rhythms[groove];
    const low = song.rhythms[bassline || groove];
    const shift = song.tonics.indexOf(tonic) - 6;
    const scale = song.scales[mode].map((degree) => degree + 66 + shift);
    const written = !shift && mode === "Original";
    const parts = song.progressions[harmony].map((symbol, bar) => {
      const voicing = song.modes[mode][symbol];
      const root = voicing.root + shift;
      const tones = voicing.notes.map((n) => n + shift);
      const chord = song.spelling[mode][shift + 6][root % 12] + voicing.quality;
      /** @type {Hit[][]} */
      const stems = [[], [], [], [], []];
      if (mute[0] === "0") stems[0].push([0, "pad-" + (written ? symbol : tones.join("-")), 0.3, 0.34]);
      if (mute[1] === "0") {
        for (const [at, , left, right] of low.bass)
          stems[1].push([at, "bass-" + (written ? symbol : root), left, right]);
      }
      const fill = bar % 4 === 3 && mute[2] === "0" ? song.fills[state.fill] : [];
      if (mute[2] === "0") {
        stems[2].push(...rhythm.drums, ...song.accents[state.pulse], ...fill);
      }
      /** @param {3|4} lane @param {number[]} steps @param {number[]} order */
      function phrase(lane, steps, order) {
        const left = lane === 3;
        const lead = (left ? state.callLead : state.answerLead) || palette;
        const fx = left ? state.callFx : state.answerFx;
        const [, ...extras] = song.gestures[fx] || [];
        const spaced = fx === "open" || fx === "fall" || fx === "skip";
        /** @type {Notes} */
        const notes = Array(8).fill(null);
        steps.forEach((slot, i) => {
          const phase = left ? 0 : bar * steps.length;
          const index = order[(phase + i) % order.length];
          const note = tones[index];
          notes[slot] = note;
          if (mute[lane] === "1") return;
          const at = replyBars[bar].edges[slot];
          // Each spacious figure borrows only empty time on its own lane.
          // A neighboring anchor keeps its attack and its original gain.
          const limit = replyBars[bar].edges[steps[i + 1] ?? 8] - at;
          const ornaments = spaced
            ? extras.filter(([ms]) => Math.round((song.rate * ms) / 1000) < limit)
            : extras;
          const gain = (i === 0 ? 0.69 : 0.57) / Math.sqrt(1 + 0.26 * ornaments.length);
          const l = gain * (left ? 1 : 0.65),
            r = gain * (left ? 0.65 : 1);
          stems[lane].push([at, lead + "-" + note, l, r]);
          for (const [n, [ms, delta, amount, voice]] of ornaments.entries()) {
            const drum = voice && !song.palettes.includes(voice);
            const key = drum ? voice : (voice || lead) + "-" + tones[(index + delta + 4) % 4];
            const swap = fx !== "bounce" || n % 2 === 0;
            stems[lane].push([
              at + Math.round((song.rate * ms) / 1000),
              key,
              amount * (swap ? r : l),
              amount * (swap ? l : r),
            ]);
          }
        });
        return notes;
      }
      const lead = phrase(3, taps, [0, 2, 1, 3, 2, 0, 3]);
      const response = phrase(4, answer, song.paths[direction]);
      const arp = state.arp || "";
      if (arp && mute[4] === "0") {
        for (const {at, pitch} of loopFigure.notes(arp, tones)) {
          const gain = (at % 4 === 0 ? 0.26 : 0.18) * (response[Math.floor(at / 2)] ? 0.76 : 1);
          const pan = 0.32 * Math.sin(at * 0.7);
          stems[4].push([Math.round(at * song.rate / 8), "Afterglow-" + pitch, gain * (1-pan), gain * (1+pan)]);
        }
      }
      const spelling = song.spelling[mode][shift + 6];
      const labels = tones.map(n => spelling[n % 12]);
      return { chord, arp, spelling, tones:labels, voicing: {root, notes: tones}, scale, call: lead, answer: response,
        stems, hits: stems.flat(), fill, path: direction, groove };
    });
    return { parts, plan, author, guitar: taps, plucks: answer, branch: "if", level: 0, attack: 0 };
  }

  /** @type {Mix} */
  let mix;
  // A pending edit leaves the last complete take on the audio clock.
  /** @type {Mix|undefined} */
  let readyMix;
  // A take has its own clock. Only the reply guide uses the eight-step grid.
  /** @type {StudioPart | undefined} */
  let original;
  const inRoom = params.get("room") === "1" && window.parent !== window;
  const lead = () => (original ? 1 : 0);
  const passage = (/** @type {number} */ bar) => Math.max(0, bar - lead());
  // Both views operate the same playhead. The deck owns pause, resume and
  // completion, including interruptions initiated outside the mixer.
  const playButtons = ["play", "mixer-play"].map(id => /** @type {HTMLButtonElement} */ (el(id)));
  /** @param {"Play"|"Pause"|"Resume"|"Cancel"} action */
  function playbackAction(action) {
    for (const button of playButtons) {
      button.textContent = action;
      button.dataset.action = action.toLowerCase();
    }
  }
  /** @param {string} message */
  function audioMessage(message) {
    el("audio").textContent = message;
    el("mixer-audio").textContent = message;
  }
  const deck = transport(
    song,
    (bar) => ({ bar, patch: readyMix ?? mix, dry: false, solo: false, original: bar === 0 ? original : undefined }),
    (bar, delta) => (bar + delta + song.bars.length) % song.bars.length,
    (playing, message) => {
      playbackAction(playing ? "Pause" : deck.position().offset ? "Resume" : "Play");
      if (playing && embedded) parent.postMessage({ kind: "studio-audio" }, "*");
      audioMessage(message || "");
      paint();
    },
    0,
    (take) => (take.original ? [] : /** @type {Mix} */ (take.patch).parts[passage(take.bar)].hits),
  );

  /** @param {"call"|"answer"} role @param {Frame} frame */
  function drawCurve(role, { notes, slot, playing }) {
    const tint = role === "call" ? "var(--coral)" : "var(--mint)";
    const stars = notes.map((n, i) => {
      const y = n ? 316 - (n - 57) * 10.5 : 178;
      const now = i === slot && playing;
      const mark =
        role === "call"
          ? '<circle r="25"/><circle r="8" fill="var(--ink)"/>'
          : '<path d="M0 -31 29 0 0 31 -29 0Z"/>';
      return `<g transform="translate(${40 + i * 80} ${y})">
        <path d="M0 ${25 - y}V${330 - y}" stroke="#435277" stroke-width="3"/>
        ${n ? `<path d="M0 0V${330 - y}" stroke="${tint}" stroke-width="6"/>${mark}` : '<circle r="7" fill="#8998b7"/>'}
        ${now ? '<circle r="36" stroke="white" stroke-width="4" fill="none"/>' : ""}
      </g>`;
    });
    el(role + "-art").innerHTML = `<svg viewBox="0 0 640 360" fill="${tint}">
      <g stroke="#334368" stroke-width="2">${slots.map((i) => `<path d="M0 ${36 + i * 40}h640"/>`).join("")}</g>
      <path d="M0 316Q160 160 320 280T640 200V360H0Z" opacity=".18"/>
      ${stars.join("")}</svg>`;
  }

  /** @param {"call"|"answer"} role */
  const view = (role) => /** @type {HTMLSelectElement} */ (el(role + "-view"));
  function reshape() {
    retireComparison();
    update(mix.author);
  }
  const callPanel = controls.panel("call", reshape),
    answerPanel = controls.panel("answer", reshape);
  for (const role of /** @type {const} */ (["call", "answer"])) {
    const picker = view(role);
    if (role === "answer") picker.add(new Option("Follow the reply", "auto"));
    for (const [id, film] of Object.entries(song.pictures)) picker.add(new Option(film.title, id));
    picker.add(new Option("Arpeggio", "arpeggio"));
    picker.add(new Option("Pitch curve", "curve"));
    picker.value = role === "call" ? "duet" : "auto";
    picker.onchange = () => {
      const panel = role === "call" ? callPanel : answerPanel;
      if (picker.value === "arpeggio") discoveries("stairs");
      panel.show(picker.value, song.gallery[picker.value]?.[2], panel.voice.value);
      reshape();
    };
    for (const [dir, delta] of /** @type {const} */ ([
      ["back", -1],
      ["next", 1],
    ])) {
      el(role + "-" + dir).onclick = () => {
        picker.selectedIndex = (picker.selectedIndex + delta + picker.length) % picker.length;
        picker.dispatchEvent(new Event("change"));
      };
    }
  }
  el("apply-motif").onclick = () => {
    const study = song.pictures[view("call").value];
    if (study && setCall(study.steps))
      status("Loaded the rhythm of " + study.title + " · " + study.take + ". Your chords set the pitches.");
  };

  // A validated musical choice selects a local camera. The provider supplies no markup.
  /** @param {Frame} frame */
  function responseView(frame) {
    if (frame.reply === "Ripple") return "arpeggio";
    if (frame.reply === "Space") return "space";
    if (frame.groove === "House" || frame.palette === "Hollow") return "breakbeat";
    if (frame.palette === "Ember") return "changes";
    if (frame.palette === "Afterglow") return "echo";
    if (frame.palette === "Velvet") return "chords";
    return "beat";
  }

  /** @param {"call"|"answer"} role @param {Frame} frame */
  function drawArt(role, frame) {
    const selected = view(role).value;
    const id = selected === "auto" ? responseView(frame) : selected;
    const film = song.pictures[id];
    if (role === "answer") {
      el("follow").textContent =
        selected === "auto"
          ? frame.reply + " · " + (film?.title ?? "Arpeggio")
          : "";
    } else {
      const button = /** @type {HTMLButtonElement} */ (el("apply-motif"));
      button.hidden = !film;
    }
    if (id === "curve") {
      drawCurve(role, frame);
      return;
    }
    el(role + "-art").innerHTML = pilotArt(id, frame.notes, frame.slot, frame.playing, frame.bar);
  }

  const turns = liveTurn(song, (take, offset = 0) => {
    const { parts } = /** @type {Mix} */ (take.patch);
    return parts[(passage(take.bar) + offset) % parts.length];
  });
  const performancePads = mountPerformance(deck, song, turns, play, modelRequest, settings, bank);
  const discoveries = soundBadges(deck.audio);
  let lastTone = 0;
  let previous = "";
  const titles = new Map([
    [proposals.provider, "AI answer"],
    ["Rules", "Rule-based answer"],
    ["Quick mix", "Quick mix answer"],
    ["Linked mix", "Linked answer"],
  ]);
  /** @param {Notes} notes */
  function showAnswer(notes) {
    for (const i of slots) {
      const hit = notes[i] !== null;
      const response = el("reply-taps").children[i];
      if (response.hasAttribute("aria-label") && response.classList.contains("on") === hit) continue;
      response.classList.toggle("on", hit);
      response.textContent = hit ? "◆" : "·";
      response.setAttribute("aria-label", `Step ${i + 1}, ${hit ? "answer" : "rest"}`);
    }
  }

  function paint() {
    const { bar: position, slot, take, progress } = deck.position();
    const bar = passage(position);
    const active = /** @type {Mix} */ (take.patch);
    const playing = deck.playing();
    const key = [position, slot, playing, active === mix].join("/");
    if (previous !== key) {
      previous = key;
      const drop = performancePads.paint();
      const tone = playing ? song.palettes.indexOf(active.plan.palette) + 1 : 0;
      if (tone !== lastTone) {
        lastTone = tone;
        if (embedded) parent.postMessage({ kind: "studio-tone", tone }, location.protocol === "file:" ? "*" : location.origin);
        else recordTone(tone);
      }
      const part = active.parts[bar];
      el("answer-title").textContent = drop ? (drop.ai ? "AI drop" : "Drop") : active.author.startsWith("AI · ")
        ? "AI answer"
        : (titles.get(active.author) ?? "Your answer");
      el("beat").textContent = take.original ? "Original" : `${bar + 1} · ${part.chord}`;
      el("take-panel").classList.toggle("sounding", Boolean(take.original && playing));
      const frame = { bar, slot, playing: playing && !take.original, ...active.plan };
      drawArt("call", { ...frame, notes: part.call });
      drawArt("answer", { ...frame, notes: drop?.notes ?? part.answer });
      showAnswer(drop?.notes ?? part.answer);
      for (const i of slots) {
        el("chords").children[i].setAttribute("aria-current", String(!take.original && i === bar));
        for (const row of ["taps", "reply-taps"])
          el(row).children[i].classList.toggle("playing", frame.playing && slot === i);
      }
      el("pending").hidden = active === mix;
    }
    const line = turns.lines.get(take);
    wheel.draw(active.parts[bar], progress, playing, !!take.original || !!line, active !== mix, line);
    performancePads.motion();
    if (playing) deck.draw(paint);
  }

  /** @param {string} message */
  function status(message, loading = false) {
    el("status").textContent = message;
    el("cancel").hidden = !loading;
  }
  /** @type {AbortController|undefined} */
  let pending;
  function cancel() {
    if (!pending) return;
    pending.abort();
    pending = undefined;
    status("Request canceled. Your loop is ready.");
  }

  /** @param {string} origin */
  function update(origin, message = "") {
    cancel();
    const names = song.spelling[field("mode").value];
    for (const option of field("tonic").options) {
      const label = names[option.index][option.index];
      if (option.text !== label) option.text = label;
    }
    field("bass-pattern").value = bassline;
    syncKeys();
    for (const sync of syncPads) sync();
    wheel.sync(select("direction").value, !input("answer").checked);
    mix = arrange(origin);
    const current = encode();
    for (const button of el("openings").querySelectorAll("button"))
      button.setAttribute("aria-pressed", String(button.dataset.mix === current));
    linkMix();
    for (const sync of syncWords) sync();
    el("origin").textContent = origin;
    el("origin").hidden = Object.hasOwn(song.openings, origin) || origin === "Your edit";
    status(message);
    for (const button of el("palettes").children)
      button.setAttribute("aria-pressed", String(button.textContent === palette));
    for (const i of slots) {
      const tap = el("taps").children[i];
      tap.setAttribute("aria-pressed", String(call.includes(i)));
      el("chords").children[i].textContent = mix.parts[i].chord;
    }
    previous = "";
    if (deck.playing()) revise(mix);
    else {
      readyMix = undefined;
      deck.seek(0);
      playbackAction("Play");
      // Start the new selection immediately, even if the previous voice stalls.
      if (starting) {
        starting = undefined;
        void play();
      }
    }
    paint();
    document.dispatchEvent(new Event("score-edit"));
  }
  /** @type {{plan:Choices, origin:string, bass:string, sound?:string}|undefined} */
  let prior;
  /** @param {Choices} choices @param {string} origin */
  function perform(choices, origin, bass = "", comparing = false) {
    if (!comparing) retireComparison();
    if (!comparing || !prior) prior = { plan: mix.plan, origin: mix.author, bass: bassline };
    bassline = bass;
    el("restore").hidden = false;
    choose(choices);
    const summary = [choices.harmony, choices.direction, choices.groove, choices.reply];
    if (bass) summary.push("Bass · " + bass);
    update(origin, summary.join(" · "));
  }
  el("restore").onclick = () => {
    if (!prior) return;
    bassline = prior.bass;
    if (prior.sound) palette = prior.sound;
    choose(prior.plan);
    update(prior.origin, "Previous arrangement restored.");
    prior = undefined;
    el("restore").hidden = true;
    el("play").focus({ preventScroll: true });
  };
  function manual() {
    retireComparison();
    prior = undefined;
    el("restore").hidden = true;
    update("Your edit");
  }

  /** @param {number[]} taps */
  function setCall(taps) {
    if (
      !Array.isArray(taps) ||
      !taps.length ||
      taps.length > 7 ||
      [...taps].some((i) => !slots.includes(i)) ||
      new Set(taps).size !== taps.length
    ) {
      if (!pending) status("Keep at least one pad on for your call and one open for the answer.");
      return false;
    }
    call = [...taps].sort((a, b) => a - b);
    if (taps.length === 7) discoveries("gap");
    manual();
    return true;
  }
  /** @param {Choices} choice */
  function choose(choice) {
    for (const key of fields) select(key).value = choice[key];
  }

  /** @param {unknown} result @returns {result is Arrangement} */
  function valid(result) {
    if (!result || typeof result !== "object" || Object.keys(result).length !== fields.length + 1) return false;
    const plan = /** @type {Arrangement} */ (result);
    return plan.palette === song.families[palette] && fields.every((k) => song.choices[k].includes(plan[k]));
  }
  function modelRequest() {
    const text = brief.value.trim();
    const { tonic, mode, callFx, answerFx, callLead, answerLead } = settings();
    const hints = [
      tonic !== "Fs" || mode !== "Original" ? field("tonic").selectedOptions[0].text + " " + mode : "",
      callFx || callLead
        ? "call " + [callLead || palette, song.gestures[callFx]?.[0]].filter(Boolean).join(" ")
        : "",
      answerFx || answerLead
        ? "reply " + [answerLead || palette, song.gestures[answerFx]?.[0]].filter(Boolean).join(" ")
        : "",
    ].filter(Boolean);
    const expanded = text + " · " + hints.join(", ");
    return {
      call: [...call],
      palette: song.families[palette],
      brief: hints.length && expanded.length <= 180 && text ? expanded : text,
    };
  }
  let aiAvailable = false;
  function setAI(/** @type {boolean} */ available) {
    aiAvailable = available;
    el("ai-brief").hidden = !available;
    if (!available) ideas.hidden = true;
    document.dispatchEvent(new CustomEvent("score-ai", { detail: available }));
  }
  document.addEventListener("score-request", cancel);
  async function ask() {
    if (!aiAvailable || !brief.reportValidity()) return;
    ideas.hidden = true;
    retireComparison();
    if (proposals.hosted && /[\p{C}\p{Z}]/u.test(brief.value.trim().replaceAll(" ", ""))) {
      status("Use regular spaces between words in your description.");
      return;
    }
    document.dispatchEvent(new Event("score-request"));
    const token = new AbortController();
    pending = token;
    status("Your current mix can keep playing. Editing a step cancels this request.", true);
    const timeout = setTimeout(() => token.abort(), 20000);
    try {
      const result = await proposals.send("/compose", JSON.stringify(modelRequest()), token.signal);
      if (pending !== token) return;
      if (token.signal.aborted || !valid(result)) throw Error();
      proposals.checked(token.signal, "Free Play");
      pending = undefined;
      perform(result, proposals.hosted ? proposals.provider : "AI · " + proposals.provider, bassline);
    } catch (error) {
      if (pending === token) {
        pending = undefined;
        status(proposals.recovery(error));
      }
    } finally {
      clearTimeout(timeout);
    }
  }

  // One in-flight download per instrument across playback, drops and the lab.
  // Only a complete, validated family joins the shared sample table.
  /** @type {Map<string,Promise<void>>} */
  const loads = new Map();
  const loaded = new Set();
  /** @param {string} family */
  function load(family) {
    const existing = loads.get(family);
    if (existing) return existing;
    const file = song.voiceBanks[family];
    /** @type {Promise<string>} */
    const download = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      const finish = () => {
        clearTimeout(timeout);
        script.onload = script.onerror = null;
        script.remove();
      };
      const failed = () => {
        finish();
        reject(new Error("Check the Free Play instrument bank."));
      };
      const timeout = setTimeout(failed, 30000);
      script.onerror = failed;
      script.onload = () => {
        finish();
        resolve(script.dataset.bank || "");
      };
      script.src = file.url;
      document.head.append(script);
    });
    const job = download.then(data => readSamples(data, file.bytes)).then(clips => {
      Object.assign(song.bank, Object.fromEntries(clips));
      loaded.add(family);
    }).catch(error => {
      loads.delete(family);
      throw error;
    });
    loads.set(family, job);
    return job;
  }
  /** @param {readonly string[]} names */
  async function bank(names) {
    await Promise.all(names.map(load));
  }
  /** @param {LoopPart[]} parts */
  function instruments(parts) {
    // The rhythm kit includes bass and the hits used by the performance pads.
    const names = new Set(["rhythm"]);
    for (const part of parts) {
      for (const [,key] of part.hits) {
        const name = key.split("-", 1)[0];
        if (song.palettes.includes(name)) names.add(name);
        // A transposed pad is synthesized directly from its chord tones.
        if (name === "pad" && Object.hasOwn(song.voiceBanks.pad.bytes, key)) names.add(name);
      }
    }
    return [...names];
  }
  /** @param {readonly string[]} names */
  const ready = (names) => names.every(name => loaded.has(name));
  /** @param {Mix} edit */
  async function revise(edit) {
    const names = instruments(edit.parts);
    if (!ready(names)) {
      audioMessage("Loading instruments…");
      try {
        await bank(names);
      } catch {
        if (edit === mix && deck.playing())
          audioMessage("The previous mix is playing. Pause and press Resume to retry this edit.");
        return;
      }
      if (edit !== mix || !deck.playing()) return;
    }
    audioMessage("");
    readyMix = edit;
    deck.revise();
  }
  /** @type {Promise<void>|undefined} */
  let starting;
  function pause() {
    performancePads.cancel();
    starting = undefined;
    el("audio").classList.remove("is-loading");
    deck.stop();
  }
  // Play and every performance pad join the same first gesture. Stop
  // releases the owner immediately, even while the shared bank is loading.
  function play() {
    if (starting) return starting;
    if (deck.playing()) return Promise.resolve();
    document.dispatchEvent(new CustomEvent("score-play", { detail: "freeplay" }));
    playbackAction("Cancel");
    audioMessage("Loading instruments…");
    el("audio").classList.add("is-loading");
    const current = mix;
    const gesture = openAudio(current).then(() => {
      if (starting !== gesture || document.hidden) return;
      readyMix = current;
      el("audio").classList.remove("is-loading");
      return deck.start();
    }).catch(error => {
      if (starting !== gesture) return;
      pause();
      if (error instanceof AudioStartTimeout) {
        audioMessage(error.message);
        return;
      }
      audioMessage(
        location.protocol === "file:"
          ? "Allow audio and keep the Free Play instrument files next to the player. Then press Play again."
          : "Allow audio and press Play again. If the studio just updated, save your song and reload.",
      );
    }).finally(() => {
      if (starting === gesture) starting = undefined;
    });
    starting = gesture;
    return gesture;
  }
  /** @param {Mix} current */
  async function openAudio(current) {
    await Promise.all([resumeStudioAudio(deck.audio()), bank(instruments(current.parts))]);
  }
  function toggle() {
    if (starting || deck.playing()) pause();
    else void play();
  }
  document.addEventListener("score-play", (event) => {
    if (/** @type {CustomEvent} */ (event).detail !== "freeplay" && (starting || deck.playing())) pause();
  });
  for (const button of playButtons) button.onclick = toggle;
  el("stop").onclick = el("mixer-stop").onclick = () => {
    document.dispatchEvent(new Event("score-stop"));
    pause();
    deck.seek(0);
    playbackAction("Play");
    paint();
  };
  // The transport and live drops observe the original Loop switch.
  const repeat = input("repeat-pass"), mixerLoop = input("mixer-loop");
  const showRepeat = () => { mixerLoop.checked = repeat.checked; };
  repeat.addEventListener("change", showRepeat);
  window.addEventListener("pageshow", showRepeat);
  mixerLoop.onchange = () => {
    repeat.checked = mixerLoop.checked;
    repeat.dispatchEvent(new Event("change", { bubbles: true }));
  };
  showRepeat();
  // WebKit can blur the input before delivering a click to a button.
  const ideas = el("ideas");
  brief.onfocus = brief.onclick = () => { ideas.hidden = false; };
  document.addEventListener("click", (event) => {
    if (event.target instanceof Node && !el("ai-brief").contains(event.target)) ideas.hidden = true;
  });
  el("ai-brief").addEventListener("keydown", (event) => {
    if (event.target === brief && event.key === "Enter") {
      event.preventDefault();
      ideas.hidden = true;
      el("ask").focus();
    }
    if (event.key === "Escape") {
      brief.focus();
      ideas.hidden = true;
    }
  });
  for (const example of ideas.querySelectorAll("button")) {
    example.onclick = () => {
      brief.value = example.textContent || "";
      brief.dispatchEvent(new Event("input"));
      brief.focus();
    };
  }
  brief.oninput = () => {
    cancel();
    retireComparison();
    document.dispatchEvent(new Event("score-edit"));
  };
  el("ask").onclick = ask;
  if (song.local)
    proposals.disclose(
      "ask",
      "Cloudflare AI uses your description, rhythm and sound settings to suggest a backing track and a reply.",
    );
  el("setup").hidden = song.local;
  el("cancel").onclick = cancel;
  for (const key of fields) {
    for (const value of options[key]) select(key).add(new Option(value, value));
    select(key).onchange = () => {
      manual();
    };
  }
  const rhythm = field("bass-pattern");
  for (const groove of song.choices.groove) rhythm.add(new Option(groove, groove));
  rhythm.onchange = () => {
    bassline = rhythm.value;
    if (bassline && bassline !== select("groove").value) discoveries("cross");
    manual();
  };
  const syncPads = ["groove", "reply", "direction"].map((id) => choicePads(field(id)));
  for (const [name, beats] of Object.entries(ornaments)) {
    const picker = field(name);
    for (const value of Object.keys(beats)) {
      const label = name === "pulse" && value !== "Plain" ? value.replaceAll("-", "+") : value;
      picker.add(new Option(label, value));
    }
    const initial = seed.get(name);
    if (initial && Object.hasOwn(beats, initial)) picker.value = initial;
    picker.onchange = () => {
      const tip = name === "pulse"
        ? "Each number counts eighth notes from one rim hit to the next. Plain keeps the original drums."
        : "Start at the fourth or eighth chord to hear how the bar ends.";
      update(mix.author, input("drums").checked ? tip : "Turn on Drums to hear the accents and fills.");
    };
    syncPads.push(choicePads(picker, beats, name === "pulse" ? [0, song.rate * 2] : [song.rate * 1.5, song.rate * 2]));
  }
  const syncKeys = keyArc(field("tonic"));
  field("tonic").onchange = reshape;
  field("mode").onchange = () => {
    reshape();
    if (field("mode").value !== "Original") discoveries("mode");
  };
  // Monitoring and timbre changes keep the source of the four musical decisions.
  function remix() {
    update(mix.author);
  }
  for (const id of voices) input(id).onchange = remix;
  for (const name of song.palettes) {
    const button = document.createElement("button");
    button.textContent = name;
    button.onclick = () => {
      retireComparison();
      callPanel.voice.value = answerPanel.voice.value = "";
      palette = name;
      if (prior) prior.sound = undefined;
      remix();
    };
    el("palettes").append(button);
  }
  for (const i of slots) {
    const tap = document.createElement("button");
    tap.textContent = String(i + 1);
    tap.onclick = () => setCall(call.includes(i) ? call.filter((n) => n !== i) : [...call, i]);
    el("taps").append(tap);
    const response = document.createElement("span");
    response.setAttribute("role", "img");
    el("reply-taps").append(response);
    const chord = document.createElement("button");
    chord.onclick = () => {
      deck.seek(i + lead());
      if (!deck.playing() && !starting) playbackAction("Play");
      paint();
    };
    el("chords").append(chord);
  }
  if (embedded) {
    document.body.classList.add("embedded");
    observeStudioLayout(() => {
      parent.postMessage({ kind: "studio-height", height: document.body.offsetHeight }, "*");
    }, document.querySelector("header"), document.querySelector("main"));
    window.addEventListener("message", (event) => {
      if (
        event.source === parent &&
        (location.protocol === "file:" || event.origin === location.origin) &&
        event.data?.kind === "studio-pause" &&
        (starting || deck.playing())
      )
        pause();
    });
  }
  window.addEventListener("pagehide", () => {
    cancel();
    if (starting) pause();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      cancel();
      if (starting) pause();
    }
  });
  const taps = seed.get("call") || "";
  const shared = /^[0-7]{1,7}$/.test(taps) && Array.from(taps).every((n, i) => !i || n > taps[i - 1]);
  if (shared) {
    call = Array.from(taps, Number);
    const muted = seed.get("mute") || "";
    if (/^[01]{5}$/.test(muted))
      voices.forEach((id, i) => {
        input(id).checked = muted[i] !== "1";
      });
  }
  if (preset === "space") choose({ ...words.Space, ...words.Minor, direction: "bounce" });
  else if (preset === "drive") choose({ ...words.Drive, ...words.Rise, harmony: "Sunrise" });
  else choose({ ...words.Jazz, direction: "bounce", groove: "Two-step", reply: call.length > 4 ? "Ripple" : "Offbeats" });
  if (song.choices.groove.includes(seed.get("bassline") || "")) bassline = seed.get("bassline") || "";
  for (const id of fields) {
    const value = seed.get(id);
    if (value && options[id].includes(value)) select(id).value = value;
  }
  for (const [role, key] of /** @type {const} */ ([
    ["call", "camera"],
    ["answer", "display"],
  ])) {
    const name = seed.get(key);
    const pick = view(role);
    if (name && Array.from(pick.options).some((option) => option.value === name)) pick.value = name;
  }
  field("tonic").value = song.tonics.includes(seed.get("tonic") || "") ? seed.get("tonic") || "" : "Fs";
  field("mode").value = Object.hasOwn(song.modes, seed.get("mode") || "")
    ? seed.get("mode") || ""
    : "Original";
  callPanel.show(view("call").value, seed.get("callFx") || "", seed.get("callLead") || "");
  answerPanel.show(view("answer").value, seed.get("answerFx") || "", seed.get("answerLead") || "");

  /** @param {LoopSettings} [state] */
  function encode(state = settings()) {
    const query = new URLSearchParams({
      palette: state.palette,
      call: state.call.join(""),
      camera: state.camera,
      display: state.display,
    });
    for (const id of fields) query.set(id, state[id]);
    for (const id of /** @type {const} */ (["bassline", "callLead", "answerLead", "callFx", "answerFx"]))
      if (state[id]) query.set(id, state[id]);
    if (state.mute !== "00000") query.set("mute", state.mute);
    if (state.tonic !== "Fs") query.set("tonic", state.tonic);
    if (state.mode !== "Original") query.set("mode", state.mode);
    if (state.pulse !== "Plain") query.set("pulse", state.pulse);
    if (state.fill !== "Brush") query.set("fill", state.fill);
    if (state.arp) query.set("arp", state.arp);
    return query.toString();
  }
  function linkMix() {
    if (inRoom) return;
    const query = new URLSearchParams(encode());
    el("mix-link").setAttribute("href", studioPage("freeplay.html") + "?" + query);
    if (embedded)
      parent.postMessage(
        { kind: "studio-mix", query: query.toString() },
        location.protocol === "file:" ? "*" : location.origin,
      );
    else studioLink.replace(query);
  }
  if (inRoom) {
    document.body.classList.add("in-room");
    const channel = new MessageChannel();
    el("take-panel").hidden = false;
    el("take-name").textContent = "Opening your mix…";
    buttonDisabled(true);
    function buttonDisabled(/** @type {boolean} */ disabled) {
      for (const button of playButtons) button.disabled = disabled;
    }
    window.addEventListener("message", (event) => {
      if (event.source !== parent || (location.protocol !== "file:" && event.origin !== location.origin))
        return;
      if (event.data?.kind === "leave-mix") {
        document.dispatchEvent(new CustomEvent("score-play", { detail: "return" }));
        document.dispatchEvent(new Event("score-request"));
        cancel();
        pause();
      }
    });
    const target = location.protocol === "file:" ? "*" : location.origin;
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") parent.postMessage({ kind: "return-instrument" }, target);
    });
    channel.port1.onmessage = (event) => {
      channel.port1.close();
      /** @type {StudioPart|null} */
      const part = event.data;
      if (part) {
        if (
          !(part.left instanceof Float32Array) ||
          !(part.right instanceof Float32Array) ||
          !part.left.length ||
          part.left.length !== part.right.length ||
          !Number.isInteger(part.rate) ||
          part.rate < 8000 ||
          part.rate > 96000 ||
          part.left.length > 30 * part.rate ||
          typeof part.label !== "string" ||
          typeof part.settings !== "string"
        ) {
          el("take-name").textContent = "Reopen the record and choose a complete part.";
          return;
        }
        original = part;
        const frames = Math.round((part.left.length * song.rate) / part.rate);
        song.bars.unshift({
          edges: slots.concat(8).map((i) => Math.round((i * frames) / 8)),
          name: part.label,
          bed: [],
          drums: [],
          guitar: [],
          plucks: [],
        });
        el("take-name").textContent = part.label;
        el("take-settings").textContent =
          part.settings + " · " + (part.left.length / part.rate).toFixed(2) + " s";
        el("take-help").textContent =
          "Your part plays first. The pads change only the eight-bar reply.";
        el("take-replay").hidden = false;
        el("take-replay").onclick = () => {
          deck.seek(0);
          void play();
        };
        el("call-name").textContent = "Reply guide";
        el("call-hear").textContent = "Double guide";
        input("call").checked = false;
        update("Rules", "Press Play to hear your part and the reply.");
      } else {
        el("take-name").textContent = "Rhythm only";
        el("take-help").textContent = "The pads carry your rhythm. Choose a new sound below.";
        update("Rules", "Press Play to hear your rhythm and the reply.");
      }
      buttonDisabled(false);
    };
    parent.postMessage({ kind: "mix-ready" }, target, [channel.port2]);
  }
  /* soundcheck */
  /** @param {string} encoded */
  function decode(encoded) {
    if (typeof encoded !== "string" || encoded.length > 512) return;
    const params = studioLink.music(new URLSearchParams(encoded));
    const get = (/** @type {string} */ key) => params.get(key) || "";
    const taps = get("call");
    const state = {
      call: Array.from(taps, Number),
      palette: get("palette"),
      mute: get("mute") || "00000",
      camera: get("camera"),
      display: get("display"),
      callFx: get("callFx"),
      answerFx: get("answerFx"),
      callLead: get("callLead"),
      answerLead: get("answerLead"),
      direction: get("direction"),
      reply: get("reply"),
      groove: get("groove"),
      harmony: get("harmony"),
      bassline: get("bassline"),
      arp: get("arp"),
      pulse: get("pulse") || "Plain",
      fill: get("fill") || "Brush",
      tonic: get("tonic") || "Fs",
      mode: get("mode") || "Original",
    };
    /** @param {string} view @param {string} effect */
    const matches = (view, effect) =>
      Object.hasOwn(song.gallery, view) && (!effect || song.gallery[view].slice(2).includes(effect));
    if (
      encode(state) !== encoded ||
      (state.arp && !loopFigure.valid(state.arp)) ||
      !/^[0-7]{1,7}$/.test(taps) ||
      state.call.some((s, i) => i && s <= state.call[i - 1]) ||
      !/^[01]{5}$/.test(state.mute) ||
      !song.palettes.includes(state.palette) ||
      !song.tonics.includes(state.tonic) ||
      !Object.hasOwn(song.modes, state.mode) ||
      !Object.hasOwn(song.accents, state.pulse) ||
      !Object.hasOwn(song.fills, state.fill) ||
      !fields.every((k) => options[k].includes(state[k])) ||
      [state.callLead, state.answerLead].some((name) => name && !song.palettes.includes(name)) ||
      (state.bassline && !song.choices.groove.includes(state.bassline)) ||
      !matches(state.camera, state.callFx) ||
      !((state.display === "auto" && !state.answerFx) || matches(state.display, state.answerFx))
    )
      return;
    return state;
  }

  /** @param {string} encoded */
  function loopParts(encoded) {
    const saved = decode(encoded);
    if (!saved) throw Error("Choose a complete Free Play mix.");
    return arrange("Loop", saved).parts;
  }

  /** @returns {FreePlaySource} */
  function freePlaySource() {
    return {
      song,
      bank,
      instruments,
      ready,
      pause,
      audio: deck.audio,
      request: modelRequest,
      valid,
      encode,
      loopParts,
      setCall,
      validate: (encoded) => !!decode(encoded),
      read: () => ({ ...settings(), brief: brief.value.trim(), author: mix.author, parts: mix.parts }),
      play,
      apply: (plan, origin, bass) => perform(plan, origin, bass),
      preview: (plan, bass = "") =>
        arrange("Preview", {
          ...settings(),
          harmony: plan.harmony,
          groove: plan.groove,
          direction: plan.direction,
          arp: wheel.read(plan.direction),
          reply: plan.reply,
          bassline: bass,
        }).parts[0],
      setPlan: (plan, name, origin) => {
        if (!song.palettes.includes(name) || !fields.every((key) => song.choices[key].includes(plan[key])))
          throw Error("Choose a listed sound and arrangement.");
        const sound = palette;
        palette = name;
        perform(plan, origin);
        if (prior) prior.sound = sound;
      },
    };
  }

  const openings = Object.entries(song.openings);
  /** @param {string} name @param {{mix:string,brief:string}} preset */
  function loadOpening(name, preset) {
    const state = decode(preset.mix);
    if (!state) return status("Choose another starting mix.");
    retireComparison();
    prior = undefined;
    el("restore").hidden = true;
    brief.value = preset.brief;
    call = state.call;
    palette = state.palette;
    bassline = state.bassline;
    wheel.load(state.arp);
    choose(state);
    for (const id of /** @type {const} */ (["tonic", "mode", "pulse", "fill"])) field(id).value = state[id];
    voices.forEach((voice, i) => { input(voice).checked = state.mute[i] === "0"; });
    view("call").value = state.camera;
    view("answer").value = state.display;
    callPanel.show(state.camera, state.callFx, state.callLead);
    answerPanel.show(state.display, state.answerFx, state.answerLead);
    update(name);
  }
  for (const [name, preset] of openings) {
    const button = document.createElement("button");
    button.textContent = name;
    button.dataset.mix = preset.mix;
    button.onclick = () => loadOpening(name, preset);
    el("openings").append(button);
  }
  el("start-strip").hidden = inRoom;
  const fresh = !seed.size && !params.has("brief") && !params.has("room");
  const selected = shared || seed.has("arp") || [...fields, ...Object.keys(ornaments)].some((id) => seed.has(id));
  if (fresh && openings.length) loadOpening(...openings[0]);
  else {
    update(selected ? "Linked mix" : "Rules");
    // Shared links carry settings. Only a catalog match restores its public brief.
    if (selected && !params.has("brief")) {
      const current = encode();
      const opening = openings.find(([, item]) => item.mix === current);
      if (opening) brief.value = opening[1].brief;
    }
  }
  mountSong(freePlaySource());
  mountEvals(freePlaySource(), turns, song.turnTrials);
  setAI(song.local && proposals.hosted);
  if (embedded)
    parent.postMessage({ kind: "workbench-ready" }, location.protocol === "file:" ? "*" : location.origin);
})();
