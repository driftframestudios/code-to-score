// The written mix stays intact. A scheduled bar owns its sounding reply and
// a bounded release. Only its immediate successor can read that release.
/** @param {GalleryScore & {directions:SongOptions,drumTurns:string[],pickups:PickupBank}} song
 * @param {(take:Take,offset?:number)=>LoopPart} part */
function liveTurn(song, part) {
  const sample = samplesFor(song);
  const perform = songDrop.instrument(song.pickups, sample);
  /** @type {WeakMap<Take,{events:ReturnType<typeof songDrop.phrase>,target:string,notes:(number|null)[],release:AudioBuffer,ai:boolean}>} */
  const lines = new WeakMap();

  // Use the same lane order as Arrangement. Skip a displaced answer at
  // the source, including any later echoes that it would have produced.
  /** @param {AudioBuffer} dry @param {LoopPart} current @param {LoopPart|undefined} prior
   * @param {boolean} replace @param {AudioBuffer|undefined} release */
  function stems(dry, current, prior, replace, release) {
    const {length, sampleRate} = dry;
    return [3, 0, 1, 2, 4].map(lane => {
      if (lane === 2 && !current.stems[lane].length) return null;
      const buffer = new AudioBuffer({ length, sampleRate, numberOfChannels: 2 });
      const left = buffer.getChannelData(0), right = buffer.getChannelData(1);
      if (lane === 4 && release) {
        // A mute fades the sounding note for 10 ms, before any new pickup.
        const frames = current.stems[4].length ? length : Math.round(sampleRate * 0.01);
        for (const [channel, output] of [left, right].entries()) {
          output.set(release.getChannelData(channel).subarray(length, length + frames));
          if (frames < length)
            for (let i = 0; i < frames; i++) output[i] *= 1 - i / frames;
        }
      }
      for (const [index, source] of [prior, current].entries()) {
        if (!source || (lane === 4 && (index ? replace : release))) continue;
        const offset = index ? 0 : -length;
        for (const [at, key, l, r] of source.stems[lane]) {
          const wave = sample(key);
          const start = at + offset, end = Math.min(wave.length, length - start);
          for (let i = Math.max(0, -start); i < end; i++) {
            left[start + i] += l * wave[i];
            right[start + i] += r * wave[i];
          }
        }
      }
      return buffer;
    });
  }

  /** @param {AudioBuffer} dry @param {ColorParts} source
   * @param {ColorParts} wet @param {AudioBuffer} [answer] @param {number} [blend]
   * @param {boolean} [stop] */
  function mix(dry, source, wet, answer, blend = 1, stop = false) {
    const {length, sampleRate} = dry;
    const result = new AudioBuffer({ length, sampleRate, numberOfChannels: 2 });
    const rest = length / 2, resume = length * 3 / 4;
    for (let c = 0; c < 2; c++) {
      const original = dry.getChannelData(c);
      const out = result.getChannelData(c);
      const plain = source.flatMap(x => x ? [x.getChannelData(c)] : []);
      const tracks = wet.flatMap(x => x ? [x.getChannelData(c)] : []);
      const lead = answer?.getChannelData(c);
      for (let i = 0; i < length; i++) {
        let bed = 0, change = 0;
        for (let j = 0; j < tracks.length; j++) {
          bed += plain[j][i];
          change += tracks[j][i];
        }
        // Only the backing crosses back to its written sound. The answer
        // releases across the edge, even on a turn that follows another.
        const fade = blend * Math.min(1, i / 480, (length - i - 1) / 480);
        if (!lead) {
          // Manual pads crossfade the printed mix, including any incoming tail.
          out[i] = source === wet ? Math.tanh(bed * song.drive)
            : original[i] + (Math.tanh(change * song.drive) - original[i]) * fade;
          continue;
        }
        const gate = stop ? Math.min(1, Math.max(0, (rest-i)/480, (i-resume)/480)) : 1;
        out[i] = Math.tanh((bed + (change - bed) * fade + lead[i]) * song.drive) * gate;
      }
    }
    return result;
  }

  /** @param {AudioBuffer} dry @param {Take} previous @param {Take} take */
  function release(dry, previous, take) {
    const tail = lines.get(previous)?.release;
    if (!tail) return dry;
    const parts = stems(dry, part(take), part(previous), false, tail);
    return mix(dry, parts, parts);
  }

  /** @param {string} name @param {number} seed @param {DropPlan} [plan]
   * @param {Omit<DropStage,"index">} [options] @param {boolean} [ai] */
  function make(name, seed, plan, options = {style:"Double tide", bars:2, hardStop:false}, ai = false) {
    const bars = plan ? options.bars : 1;
    // The lab compares one-bar manual pads on the same clean input.
    /** @param {AudioBuffer} dry @param {LoopPart} current @param {LoopPart} [prior]
     * @param {Take} [take] @param {number} [index] @param {AudioBuffer} [tail] */
    function apply(dry, current, prior, take, index = 0, tail) {
      const parts = stems(dry, current, prior, !!plan, tail);
      const shape = {bar: dry.duration, bars: 1, chords: [], call: []};
      if (!plan || !take) {
        return mix(dry, parts, songExit(parts, shape, name, seed, sample));
      }
      const final = index === bars - 1;
      const stop = final && options.hardStop;
      const next = part(take, 1);
      const answer = new AudioBuffer({length: dry.length * 2, sampleRate: dry.sampleRate, numberOfChannels: 2});
      const events = perform(answer, plan, seed, current, next, {...options, index});
      const notes = Array(8).fill(null);
      for (const {at, pitch} of events) notes[Math.floor(at / 2)] ??= pitch;
      lines.set(take, { events, target: next.chord, notes, release: answer, ai });
      // Develop the motif over the original rhythm, then bring in the
      // requested exit. A soft fake-out leaves a pulse under the break.
      const wet = songExit(parts, shape, name, seed, sample);
      wet[4] = parts[4];
      const depth = name === "Fake-out" ? 0.62 : 0.84;
      const blend = final ? depth : 0.22 + 0.35 * index / (bars - 1);
      return mix(dry, parts, wet, answer, blend, stop);
    }
    /** @param {AudioBuffer} dry @param {Take} previous @param {Take} take @param {number} index */
    function render(dry, previous, take, index) {
      return apply(dry, part(take), previous.original ? undefined : part(previous), take, index, lines.get(previous)?.release);
    }
    /** @param {Take} take */
    function accepts(take) {
      const { stems } = part(take);
      return !plan || (!!stems[4].length && (!!stems[2].length || !song.drumTurns.includes(name)));
    }
    const label = plan ? [name, plan.lead, plan.articulation, plan.rhythm].join(" · ") : name;
    const voices = plan ? songDrop.voices(options.style, plan.lead, bars) : [];
    return { name, bars, render, apply, accepts, plan, voices, label, release: plan ? release : undefined,
      discard: (/** @type {Take} */ take) => lines.delete(take) };
  }
  /** @param {string} name @param {string} mute */
  function needsDrums(name, mute) {
    return mute[2] === "1" && song.drumTurns.includes(name);
  }
  return {make, needsDrums, lines};
}

/** @param {(id:string)=>HTMLElement} get @param {()=>void} changed */
function dropRack(get, changed) {
  const wide = matchMedia("(min-width:851px)");
  const rack = get("rack");
  const actions = /** @type {HTMLElement} */ (document.getElementById("live-turn"));
  const reply = /** @type {HTMLElement} */ (document.getElementById("reply-taps"));
  const follow = /** @type {HTMLElement} */ (document.getElementById("follow"));
  function place() {
    const focus = document.activeElement;
    if (wide.matches) {
      get("controls").append(rack);
      follow.after(actions);
    } else {
      get("ai").before(rack);
      reply.after(actions);
    }
    if (focus instanceof HTMLElement && (actions.contains(focus) || rack.contains(focus)))
      focus.focus({preventScroll:true});
  }
  wide.addEventListener("change", place);
  place();
  const names = get("styles"), lengths = get("length");
  const silence = /** @type {HTMLInputElement} */ (get("break"));
  for (const name of songDrop.styles) {
    const {profile, tone} = songDrop.colors[name];
    const pad = document.createElement("label");
    const drawing = profile.map((n,k) =>
      `<rect x="${k*8}" y="${12-n}" width="5" height="${n*2}" rx="2.5"/>`).join("");
    pad.innerHTML = `<svg aria-hidden="true" viewBox="0 0 94 24">${drawing}</svg>`;
    pad.style.setProperty("--tone", "var(--" + tone + ")");
    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = "turn-style";
    radio.value = name;
    radio.checked = name === "Double tide";
    pad.append(radio, name);
    names.append(pad);
  }
  /** @param {HTMLElement} group */
  const choice = group => /** @type {HTMLInputElement} */ (group.querySelector(":checked")).value;
  names.onchange = changed;
  lengths.onchange = () => {
    const bars = choice(lengths);
    get("play").textContent = bars === "4" ? "Play breakdown" : bars === "1" ? "Play fill" : "Play drop";
    changed();
  };
  silence.onchange = changed;
  return () => ({ style: choice(names), bars: Number(choice(lengths)), hardStop: silence.checked });
}

/** @param {ReturnType<typeof transport>} deck
 * @param {GalleryScore & {directions:SongOptions, dropChoices:DropOptions}} song
 * @param {ReturnType<typeof liveTurn>} turns
 * @param {()=>Promise<void>} play
 * @param {()=>{brief:string,palette:string,call:number[]}} modelRequest
 * @param {()=>LoopSettings} settings
 * @param {FreePlaySource["bank"]} bank */
function mountPerformance(deck, song, turns, play, modelRequest, settings, bank) {
  const get = (/** @type {string} */ id) => /** @type {HTMLElement} */ (document.getElementById("turn-" + id));
  const message = (/** @type {string} */ text) => { get("status").textContent = text; };
  const again = /** @type {HTMLButtonElement} */ (get("again"));
  /** @type {Map<string,HTMLButtonElement>} */
  const pads = new Map();
  const seed = () => crypto.getRandomValues(new Uint16Array(1))[0];
  /** @param {AbortController | undefined} token */
  function requestState(token) {
    pending = token;
    const moveFocus = document.activeElement === get(token ? "ask" : "cancel");
    get("progress").hidden = !token;
    get("cancel").hidden = !token;
    get("ask").hidden = !!token;
    if (moveFocus) get(token ? "cancel" : "ask").focus({preventScroll:true});
  }
  /** @type {ReturnType<typeof turns.make>|undefined} */
  let last;
  /** @type {AbortController|undefined} */
  let pending;
  let serial = 0, before = "";
  // Count scheduled starts. An imported original can span several beats.
  // A pause, seek or restart changes
  // generation and ends the comparison against the old audio clock.
  function requestWindow() {
    const pressed = performance.now();
    const { generation, sequence, startAt, endAt, now, reserved, guard, finalBar } = deck.cueWindow();
    if (finalBar || startAt === undefined || endAt === undefined) return;
    return { pressed, generation, sequence, selection: proposals.selection,
      remaining: reserved ? 0 : Math.max(0, endAt - now - guard) };
  }
  /** @typedef {{show:(line:string)=>void, window:NonNullable<ReturnType<typeof requestWindow>>}} Timing */
  // A queued turn belongs to the scheduled performance, even if the brief changes.
  // Replaced or paused turns release their receipts with the discarded effect.
  /** @type {WeakMap<object, Timing & {queued:number,ready:number}>} */
  const receipts = new WeakMap();
  /** @type {{bars:number,ready:number}[]} */
  const waits = [];
  let selection = proposals.selection;
  /** @param {object} effect @param {number} startAt @param {number} sequence @param {number} generation */
  function downbeat(effect, startAt, sequence, generation) {
    const receipt = receipts.get(effect);
    if (!receipt) return;
    receipts.delete(effect);
    if (receipt.window.generation !== generation || receipt.window.selection !== proposals.selection) return;
    const { queued, window: timing, ready, show } = receipt;
    const bars = sequence - timing.sequence;
    const lines = ["Press to cue " + ready + " ms",
      "Queued to downbeat " + Math.round((startAt - queued) * 1000) + " ms",
      bars === 1 ? "Next bar" : "Bar " + bars + " after press"];
    if (timing.remaining > 0) {
      if (selection !== timing.selection) {
        selection = timing.selection;
        waits.length = 0;
      }
      waits.push({bars, ready});
      if (waits.length > 32) waits.shift();
      lines.push(Math.round(timing.remaining * 1000) + " ms available",
        "Reached next bar " + waits.filter(n => n.bars === 1).length + "/" + waits.length + " eligible drops");
      if (waits.length >= 10) {
        const sorted = waits.map(n => n.ready).sort((a, b) => a - b);
        lines.push("90% cued within " + sorted[Math.ceil(0.9 * sorted.length) - 1] + " ms");
      }
    } else lines.push("Next bar already reserved");
    show(lines.join(" · "));
  }
  let waiting = false;
  function cancel() {
    serial++;
    if (waiting) {
      waiting = false;
      message("Turn canceled.");
    }
    if (pending) {
      pending.abort();
      requestState(undefined);
      message("Request canceled.");
    }
  }
  const options = dropRack(get, cancel);
  /** @param {ReturnType<typeof turns.make>} effect @param {Timing} [report] */
  async function trigger(effect, report) {
    cancel();
    if (effect.plan && settings().mute[4] === "1") return message("Turn on Hear answer to play this phrase.");
    if (effect.plan && turns.needsDrums(effect.name, settings().mute))
      return message("Turn on Drums to repeat this drop, or ask for a new one.");
    const ticket = serial;
    if (!effect.plan) get("phrase").hidden = true;
    last = effect;
    again.hidden = false;
    again.textContent = "Repeat " + effect.name;
    if (!deck.playing()) {
      message("Starting the band…");
      waiting = true;
      await play();
    }
    if (ticket !== serial) return;
    if (effect.voices.length && deck.playing()) {
      waiting = true;
      try {
        await bank(effect.voices);
      } catch {
        if (ticket === serial) {
          waiting = false;
          message("The drop needs another instrument. Press Repeat to try again.");
        }
        return;
      }
      if (ticket !== serial) return;
    }
    waiting = false;
    if (!deck.playing()) return message("Press Play to start the band, then repeat the turn.");
    const queued = deck.audio().currentTime;
    // Repeat shares the seed, never the original measurement.
    const cue = { ...effect };
    if (!deck.cueOnce(cue)) return message("Start another pass to hear the turn.");
    if (report && deck.position().generation === report.window.generation) {
      const ready = Math.round(performance.now() - report.window.pressed);
      report.show("Press to cue " + ready + " ms");
      receipts.set(cue, { ...report, queued, ready });
    }
    paint(deck.position().slot);
    message(effect.name + " queued.");
  }
  again.onclick = () => { if (last) void trigger(last); };
  for (const name of song.dropChoices.transition) {
    const pad = document.createElement("button");
    pad.textContent = name;
    pad.onclick = () => void trigger(turns.make(name, seed()));
    pads.set(name, pad);
    get("pads").append(pad);
  }

  // A fresh request writes a relative phrase. Repeat keeps its seed and
  // performs it against the next playable chord, including after an edit.
  get("ai").hidden = true;
  document.addEventListener("score-offline", (event) => {
    if (!pending) return;
    cancel();
    message(/** @type {CustomEvent<string>} */ (event).detail);
  });
  document.addEventListener("score-ai", event => {
    get("ai").hidden = !/** @type {CustomEvent} */ (event).detail;
    if (get("ai").hidden && pending) cancel();
  });
  /** @param {DropPlan} plan @param {number} variation @param {boolean} ai
   * @param {ReturnType<typeof requestWindow>} [timing] */
  function compose(plan, variation, ai, timing) {
    const stage = options();
    const effect = turns.make(plan.transition, variation, plan, stage, ai);
    const accent = plan.accent === "harbor" ? "Harbor brass" : plan.accent === "glass" ? "Reverse glass" : "Wood";
    get("phrase").textContent = effect.label + (plan.accent === "none" ? "" : " · " + accent);
    get("phrase").hidden = false;
    const show = ai && pending ? proposals.checked(pending.signal, "Free Play drop") : undefined;
    const report = show && timing ? { show, window: timing } : undefined;
    if (ai) requestState(undefined);
    if (!ai || deck.playing()) void trigger(effect, report);
    else {
      // The original gesture may have expired during inference.
      last = effect;
      again.hidden = false;
      again.textContent = "Play " + effect.name;
      message("AI drop ready.");
    }
  }
  get("play").onclick = () => {
    if (settings().mute[4] === "1") return message("Turn on Hear answer to play a drop.");
    const plan = songDrop.preset(options().style);
    if (turns.needsDrums(plan.transition, settings().mute)) plan.transition = "Echo";
    compose(plan, seed(), false);
  };
  get("ask").setAttribute("aria-describedby", "turn-phrase");
  get("ask").textContent = proposals.hosted ? "Ask Cloudflare AI for a drop" : "Ask local AI for a drop";
  get("cancel").onclick = cancel;
  get("ask").onclick = async () => {
    const timing = requestWindow();
    const { groove, tonic, mode, harmony, direction, reply, mute } = settings();
    if (mute[4] === "1") return message("Turn on Hear answer to hear an AI drop.");
    const input = modelRequest();
    if (!input.brief) {
      document.getElementById("brief")?.focus();
      return message("Describe the music above, then ask for a drop.");
    }
    document.dispatchEvent(new Event("score-request"));
    const token = new AbortController();
    requestState(token);
    const variation = seed();
    const section = {
      intent: "drop", style: groove, bars: 8, bpm: 120, meter: "4/4", seed: variation,
      tonic, mode, harmony, direction, reply, drums: mute[2] === "0",
    };
    message("");
    const {style} = options();
    const hint = songDrop.colors[style].hint;
    const description = input.brief + " / " + hint;
    if (description.length <= 180) input.brief = description;
    const deadline = setTimeout(() => token.abort(), 20000);
    try {
      const decision = await proposals.send("/compose", JSON.stringify({...input, song:section}), token.signal, "drop");
      if (token !== pending) return;
      if (token.signal.aborted || !songBook.validDecision(decision, song.dropChoices)) throw Error();
      if (turns.needsDrums(decision.transition, settings().mute)) {
        return message(decision.transition + " uses drums. Turn on Drums or try Air, Echo or Rewind.");
      }
      compose(decision, variation, true, timing);
    } catch (error) {
      if (pending === token) message(proposals.recovery(error) + " Choose a pad to play a turn.");
    } finally {
      clearTimeout(deadline);
      if (pending === token) requestState(undefined);
    }
  };
  document.addEventListener("score-request", cancel);
  document.addEventListener("score-edit", cancel);
  window.addEventListener("pagehide", cancel);
  document.addEventListener("visibilitychange", () => { if (document.hidden) cancel(); });

  /** @param {number} slot */
  function paint(slot) {
    const {sounding, next, armed, index} = deck.effects();
    const cue = sounding || next || armed;
    const flare = get("flare");
    const active = sounding?.name || "";
    const queued = (armed || (next !== sounding && next) || undefined)?.name || "";
    const { take, progress, startAt, generation, sequence } = deck.position();
    if (sounding && index === 0 && startAt !== undefined) downbeat(sounding, startAt, sequence, generation);
    const line = sounding && turns.lines.get(take);
    const score = get("line");
    if (line) {
      const x = (/** @type {number} */ at) => 18 + 19 * at;
      const y = (/** @type {number} */ pitch) => 65 - (pitch - 50) * 1.55;
      const points = line.events.map(e => [x(e.at), y(e.pitch)].join(",")).join(" ");
      score.innerHTML = `<polyline points="${points}" fill="none" stroke="#bab4fc" stroke-width="2"/>` +
        line.events.map(({ at, pitch }) =>
          `<circle cx="${x(at)}" cy="${y(pitch)}" r="5" fill="${at <= progress * 16 ? "#ffcf55" : "#57e3c8"}"/>`).join("");
    }
    score.style.display = line ? "block" : "none";
    const current = [active, queued, index, line?.target].join("/");
    if (before !== current) {
      if (before && !pending) {
        if (queued) message(queued + " queued.");
        else if (sounding && line) message("Bar " + (index + 1) + " of " + sounding.bars + " · landing on " + line.target + ".");
        else if (active) message(active + " · 1 bar");
        else message(deck.playing() ? "Back to the loop." : "");
      }
      before = current;
    }
    flare.hidden = !cue;
    for (const [name, button] of pads) {
      button.classList.toggle("sounding", name === active);
      button.classList.toggle("queued", name === queued);
    }
    if (!cue) return;
    const beat = Math.floor(slot / 2);
    flare.dataset.beat = String(beat);
    flare.classList.toggle("burst", !!sounding);
    const tag = flare.querySelector("b");
    if (tag) tag.textContent = active || (armed ? "Queued" : String(4 - beat));
    return line;
  }
  document.getElementById("repeat-pass")?.addEventListener("change", () => paint(deck.position().slot));
  return {paint, cancel};
}
