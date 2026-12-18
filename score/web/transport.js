// The two membership bits index the outcomes produced by the Python generators.
/** @param {Score} song @param {Pattern} pattern @param {number} slot */
function voices(song, pattern, slot) {
  const mask = Number(pattern.guitar.includes(slot)) + 2 * Number(pattern.plucks.includes(slot));
  return song.rules[pattern.branch].outcomes[mask];
}

/** @param {Score & {synthesize?:(key:string)=>Float32Array}} song */
function samplesFor(song) {
  /** @type {Map<string,Float32Array>} */
  const waves = new Map();
  /** @param {string} key */
  function sample(key) {
    const cached = waves.get(key);
    if (cached) return cached;
    if (!Object.hasOwn(song.bank, key)) {
      if (!song.synthesize) throw new Error(`Missing sample ${key}`);
      const tone = song.synthesize(key);
      waves.set(key, tone);
      return tone;
    }
    const clip = song.bank[key];
    let wave;
    if (typeof clip === "string") {
      const raw = atob(clip);
      wave = new Float32Array(raw.length / 2);
      for (let i = 0; i < wave.length; i++) {
        const n = raw.charCodeAt(2 * i) + raw.charCodeAt(2 * i + 1) * 256;
        wave[i] = (n >= 32768 ? n - 65536 : n) / 32767;
      }
    } else {
      const pcm = new DataView(clip.buffer, clip.byteOffset, clip.byteLength);
      wave = new Float32Array(clip.byteLength / 2);
      for (let i = 0; i < wave.length; i++) wave[i] = pcm.getInt16(2 * i, true) / 32767;
    }
    waves.set(key, wave);
    return wave;
  }

  return sample;
}

/** @param {Score} song @param {(take:Take)=>Hit[]} [events] */
function sampler(song, events) {
  const sample = samplesFor(song);
  // Each attack and all its echoes end within the following bar. Carry the
  // preceding take's tails, even when the new bar uses a different rhythm.
  /** @param {Take} previous @param {Take} current
   * @param {number[]} [attacks] @param {number} [base] */
  return function mix(previous, current, attacks, base = 0) {
    const size = barFrames(song, current.bar);
    const left = new Float32Array(size);
    const right = new Float32Array(size);
    /** @param {number} at @param {string} key @param {number} l @param {number} r @param {number} [rise] */
    function add(at, key, l, r, rise = 0) {
      // A delayed tap can start here even if the note came from the previous bar.
      // A ringing tail that started earlier is not another attack.
      if (attacks && at >= 0 && at < size && (l || r)) attacks.push(base + at);
      const wave = sample(key);
      const end = Math.min(wave.length, size - at);
      for (let i = Math.max(0, -at); i < end; i++) {
        const x = wave[i] * (i < rise ? i / rise : 1);
        left[at + i] += x * l;
        right[at + i] += x * r;
      }
    }
    for (const [offset, take] of [previous, current].entries()) {
      const start = offset ? 0 : -barFrames(song, previous.bar);
      const bar = song.bars[take.bar];
      if (!take.dry && !take.solo) {
        for (const [at, key, l, r] of [...bar.bed, ...bar.drums]) add(start + at, key, l, r);
      }
      if (events) {
        for (const [at, key, l, r] of events(take)) add(start + at, key, l, r);
        continue;
      }
      const p = take.patch;
      for (let slot = 0; slot < bar.edges.length - 1; slot++) {
        for (const voice of voices(song, p, slot)) {
          const pluck = voice === "pluck";
          if (take.solo && !pluck) continue;
          const lane = pluck ? "plucks" : "guitar";
          const pool = bar[lane];
          const key = pool[p[lane].indexOf(slot) % pool.length];
          const level = pluck ? 10 ** (p.level / 20) : 1;
          const taps = pluck && p.echoes ? p.echoes : song.gains[voice];
          for (const [delay, , l, r] of taps) {
            if (take.dry && delay) continue;
            add(
              start + bar.edges[slot] + delay,
              key,
              l * level,
              r * level,
              pluck ? (p.attack * song.rate) / 1000 : 0,
            );
          }
        }
      }
    }
    for (let i = 0; i < size; i++) {
      left[i] = Math.tanh(left[i] * song.drive);
      right[i] = Math.tanh(right[i] * song.drive);
    }
    return { left, right };
  };
}

/** @param {Score} song @param {number} bar */
function barFrames(song, bar) {
  const edges = song.bars[bar].edges;
  return edges[edges.length - 1];
}

// Read on demand. A queued change is the musician’s selected version.
/** @param {()=>StudioPart} read @param {()=>void} pause
 * @param {()=>{label:string,steps:number[]}[]} [guides] */
function offerPhrase(read, pause, guides) {
  registerTake(() => {
    const part = read();
    if (!part.attacks.length || (!part.left.some(Boolean) && !part.right.some(Boolean)))
      throw Error("This passage is silent. Add a note or include the backing, then try again.");
    part.attacks.sort((a, b) => a - b);
    // Reply prompts describe a rhythm. They never quantize the stereo print.
    const prompts = guides?.().filter((guide) => guide.steps.length);
    if (prompts?.length) part.guides = prompts;
    return [part];
  }, pause);
}

/** @param {Score} song @param {Pattern} patch @param {boolean} [solo] */
function patternGuides(song, patch, solo = false) {
  return [
    { label: "Guitar", steps: solo ? [] : patch.guitar.filter((i) => voices(song, patch, i).includes("guitar")) },
    { label: "Plucks", steps: patch.plucks.filter((i) => voices(song, patch, i).includes("pluck")) },
  ];
}

/** @param {string} label @param {unknown[]} line */
function barGuides(label, line) {
  return [0, 1].map((bar) => ({
    label: label + " · bar " + (bar + 1),
    steps: line.slice(8 * bar, 8 * bar + 8).flatMap((note, i) => note ? [i] : []),
  }));
}

const PASS_COMPLETE = "Pass complete.";

/** @param {Score} song
 * @param {(bar:number)=>Take} snapshot
 * @param {(bar:number, direction:number)=>number} adjacent
 * @param {(playing:boolean, message?:string)=>void} state
 * @param {number} initialBar
 * @param {(take:Take)=>Hit[]} [events] Generated events for one bar, relative to its start.
 * @param {number} [coda] Optional release bar. Stop when its buffer finishes.
 */
function transport(song, snapshot, adjacent, state, initialBar = 0, events, coda) {
  const mix = sampler(song, events);
  // Only committed takes advance a performance. Replacing a future bar
  // reuses its index. The final release has no active notes of its own.
  /** @typedef {{name:string, bars:number, accepts:(take:Take)=>boolean,
   *   render:(dry:AudioBuffer,previous:Take,take:Take,index:number)=>AudioBuffer,
   *   discard?:(take:Take)=>void, release?:(dry:AudioBuffer,previous:Take,take:Take)=>AudioBuffer}} Turn */
  /** @type {Turn | undefined} */
  let armed;
  /** @type {WeakMap<Take,{effect?:Turn,index:number,dry:AudioBuffer,resume:AudioBuffer}>} */
  const performed = new WeakMap();
  /** @param {Turn} effect */
  function cueOnce(effect) {
    if (!playing() || position().finalBar) return false;
    armed = effect;
    revise();
    return playing();
  }
  function cueWindow() {
    const state = position();
    // The scheduler may be between the downbeat and preparing its successor.
    const next = state.upcoming ?? snapshot(adjacent(state.bar, 1));
    return { ...state, reserved: state.locked || Boolean(next.original) };
  }
  function effects() {
    const {take, upcoming} = position();
    const playing = performed.get(take);
    return { sounding: playing?.effect, index: playing?.index ?? 0,
      next: upcoming && performed.get(upcoming)?.effect, armed };
  }
  // Print the selected edits, even while an old downbeat is locked for playback.
  // Keep the same release tails, stereo mix and integer bar boundaries as prepare().
  /** @param {string} label @param {string} settings @param {number} [first]
   * @param {number} [count] @returns {StudioPart} */
  function phrase(label, settings, first = 0, count = song.bars.length) {
    let length = 0;
    for (let i = first; i < first + count; i++) length += barFrames(song, i);
    if (length > song.rate * 30) throw Error("Choose a passage of 30 seconds or less.");
    const left = new Float32Array(length), right = new Float32Array(length);
    /** @type {number[]} */
    const attacks = [];
    let previous = snapshot(adjacent(first, -1));
    let base = 0;
    for (let i = first; i < first + count; i++) {
      const take = snapshot(i);
      const bar = mix(previous, take, attacks, base);
      left.set(bar.left, base);
      right.set(bar.right, base);
      base += bar.left.length;
      previous = take;
    }
    return { label, settings, rate: song.rate, left, right, attacks };
  }
  const guard = 0.09;
  const repeat = /** @type {HTMLInputElement|null} */ (document.getElementById("repeat-pass"));
  // A normal pass ends when the next bar wraps to the start of its section.
  // Fractional tempos may span several musical returns in one sample cycle.
  /** @param {number} from */
  function finish(from) {
    if (from === coda) return true;
    if (!repeat || repeat.checked) return false;
    return song.returnBars ? (from + 1) % song.returnBars === 0 : adjacent(from, 1) <= from;
  }
  function repetitionChanged() {
    if (held[1] && finish(held[0].take.bar)) held.length = 1;
    revise();
  }
  repeat?.addEventListener("change", repetitionChanged);
  /** @type {AudioContext | undefined} */
  let context;
  /** @type {Cue[]} */
  let queue = [];
  /** @type {Prepared[]} */
  let held = [];
  let generation = 0,
    timer = 0,
    starting = false,
    disposed = false;
  let bar = initialBar,
    offset = 0;
  let frame = 0;
  /** @param {() => void} paint */
  function draw(paint) {
    const ticket = generation;
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      if (!disposed && ticket === generation) paint();
    });
  }

  /** @param {AudioContext} ctx @param {Take} previous @param {Take} take */
  function prepare(ctx, previous, take) {
    // A transferred phrase already includes its mix, releases and instrument settings.
    const { left, right } = take.original ?? mix(previous, take);
    const audio = ctx.createBuffer(2, left.length, take.original?.rate ?? song.rate);
    audio.getChannelData(0).set(left);
    audio.getChannelData(1).set(right);
    return { take, audio };
  }

  /** @param {AudioContext} ctx @param {Prepared} prepared
   * @param {number} at @param {number} [seek] @param {boolean} [locked] */
  function schedule(ctx, { take, audio }, at, seek = 0, locked = false) {
    const source = ctx.createBufferSource();
    source.buffer = audio;
    const gain = ctx.createGain();
    source.connect(gain).connect(studioSound.output(ctx));
    source.onended = () => {
      source.disconnect();
      gain.disconnect();
      // A replaced or paused source can also post an ended event.
      if (queue.at(-1)?.source === source && finish(take.bar)) {
        queue = [];
        held = [];
        bar = take.bar === coda || song.returnBars ? 0 : adjacent(take.bar, 1);
        offset = 0;
        stop(PASS_COMPLETE);
      }
    };
    if (!queue.length && (!take.original || seek > 0)) {
      gain.gain.setValueAtTime(0, at);
      gain.gain.linearRampToValueAtTime(1, at + 0.012);
    }
    source.start(at, seek);
    // Replacing a future cue keeps its place, even across a variable-length original.
    const sequence = queue.length ? queue[0].sequence + 1 : 0;
    queue.push({ take, audio, sequence, at: at - seek, end: at - seek + audio.duration, seek, locked, source, gain });
  }

  function position(now = context?.currentTime ?? 0) {
    const cue = queue.findLast((c) => c.at <= now) ?? queue[0];
    const take = cue?.take ?? held[0]?.take ?? snapshot(bar);
    const size = barFrames(song, take.bar);
    const seconds = cue ? Math.max(cue.seek, now - cue.at) : offset;
    const sample = Math.min(size - 1, Math.floor(seconds * song.rate));
    const slot = song.bars[take.bar].edges.findLastIndex((edge) => edge <= sample);
    const upcoming = cue ? (cue === queue[0] ? queue[1]?.take : undefined) : held[1]?.take;
    return { bar: take.bar, offset: sample / song.rate, progress: sample / size, slot, take, upcoming,
      finalBar: finish(take.bar), startAt: cue?.at, endAt: cue?.end, guard,
      generation, sequence: cue?.sequence ?? 0, now, locked: cue === queue[0] && !!queue[1]?.locked };
  }

  /** @param {Cue} cue */
  function retire(cue) {
    cue.source.stop();
    cue.source.disconnect();
    cue.gain.disconnect();
  }

  function stop(message = "") {
    generation++;
    starting = false;
    armed = undefined;
    clearInterval(timer);
    cancelAnimationFrame(frame);
    const now = context?.currentTime ?? 0;
    if (queue.length && !disposed) {
      ({ bar, offset } = position(now));
      // Preserve the exact release tails and any downbeat already inside the guard.
      const current = queue[1]?.at <= now ? 1 : 0;
      const locked = queue[1]?.locked || queue[current].end - now < guard;
      held = queue.slice(current, current + (locked ? 2 : 1)).map(({ take, audio }, i) => {
        // Cancel the turn, but keep the release that actually led into this
        // bar. A second locked bar will now follow the restored written part.
        const fx = performed.get(take);
        if (fx) {
          fx.effect?.discard?.(take);
          performed.delete(take);
        }
        return { take, audio: fx ? (i === 0 ? fx.resume : fx.dry) : audio };
      });
    }
    for (const cue of queue) {
      if (disposed || context?.state !== "running" || cue.at > now) {
        retire(cue);
        continue;
      }
      cue.gain.gain.cancelScheduledValues(now);
      cue.gain.gain.setTargetAtTime(0, now, 0.004);
      cue.source.stop(now + 0.025);
    }
    queue = [];
    if (!disposed) state(false, message);
  }

  // Prepare the next downbeat while the current bar plays. A delayed drawing
  // callback can skip a frame without moving a scheduled note. Replacement
  // stays reversible until a fresh buffer is ready and the guard still holds.
  function revise() {
    const ctx = context;
    if (!ctx || !queue.length) return;
    if (queue[1] && queue[1].at <= ctx.currentTime) queue.shift();
    const [current, next] = queue;
    if (finish(current.take.bar)) {
      armed = undefined;
      if (next) {
        retire(next);
        queue.pop();
      }
      return;
    }
    if (next && (next.locked || current.end - ctx.currentTime < guard)) return;
    const fresh = snapshot(adjacent(current.take.bar, 1));
    if (!armed && next && fresh.bar === next.take.bar && fresh.patch === next.take.patch &&
        fresh.solo === next.take.solo && fresh.dry === next.take.dry)
      return;
    try {
      const prepared = prepare(ctx, current.take, fresh);
      const last = performed.get(current.take);
      const queued = next && performed.get(next.take);
      let index = 0;
      let effect = armed;
      if (!effect && queued?.effect) {
        effect = queued.effect;
        index = queued.index;
      } else if (!effect && last?.effect && last.index + 1 < last.effect.bars) {
        effect = last.effect;
        index = last.index + 1;
      }
      if (fresh.original) {
        // An imported recording is immutable. Save a requested turn for the next reply.
        effect = undefined;
      } else if (effect && !effect.accepts(fresh)) {
        if (armed === effect) armed = undefined;
        effect = undefined;
      }
      const dry = prepared.audio;
      const resume = !fresh.original && last?.effect?.release
        ? last.effect.release(dry, current.take, fresh) : dry;
      prepared.audio = effect ? effect.render(resume, current.take, fresh, index) : resume;
      const lead = current.end - ctx.currentTime;
      if (next) {
        if (lead < guard) return;
        retire(next);
        queue.pop();
      } else if (lead < 0.018) {
        stop("Playback paused. Resume to continue.");
        return;
      }
      schedule(ctx, prepared, current.end);
      if (effect || prepared.audio !== dry) performed.set(fresh, { effect, index, dry, resume });
      if (armed === effect) armed = undefined;
    } catch {
      stop("Audio preparation paused. Resume to retry.");
    }
  }

  // A live pad uses the same device clock as scheduled playback.
  function audio() {
    if (disposed) throw Error("Reopen the player to hear the instruments.");
    return (context ??= studioAudioContext({ sampleRate: song.rate }));
  }

  function timeline() {
    const cue = queue[0];
    // at includes the offset of an interrupted bar on resume.
    if (context && cue) return { context, at: cue.at, bar: cue.take.bar };
  }

  async function start() {
    if (disposed || playing() || document.hidden) return;
    const ticket = ++generation;
    starting = true;
    state(true);
    try {
      const ctx = audio();
      ctx.onstatechange = () => {
        if (ticket === generation && queue.length && ctx.state !== "running")
          stop("Audio paused. Resume to continue.");
      };
      await resumeStudioAudio(ctx);
      if (ticket !== generation) return;
      if (ctx.state !== "running") {
        stop("Audio paused. Resume to continue.");
        return;
      }
      const current = held[0] ?? prepare(ctx, snapshot(adjacent(bar, -1)), snapshot(bar));
      const upcoming = finish(bar) ? undefined :
        held[1] ?? prepare(ctx, current.take, snapshot(adjacent(bar, 1)));
      schedule(ctx, current, ctx.currentTime + 0.035, offset);
      if (upcoming) schedule(ctx, upcoming, queue[0].end, 0, !!held[1]);
      held = [];
      starting = false;
      timer = window.setInterval(() => {
        if (ticket === generation && queue[1]?.at <= ctx.currentTime) revise();
      }, 45);
    } catch {
      if (ticket === generation) stop("Check browser audio access and resume.");
    }
  }

  // Read the route after revise. A locked downbeat survives pause and resume.
  function route() {
    const cues = queue.length ? queue : held;
    return {current: cues[0]?.take.bar ?? bar, next: cues[1]?.take.bar};
  }

  function playing() {
    return starting || queue.length > 0;
  }
  /** @param {number} target */
  function seek(target) {
    const resume = playing();
    if (resume) stop();
    held = [];
    bar = target;
    offset = 0;
    if (resume) void start();
  }
  function pauseHidden() {
    if (document.hidden && playing()) stop("Playback paused. Resume to continue.");
  }
  function dispose() {
    if (disposed) return;
    disposed = true;
    repeat?.removeEventListener("change", repetitionChanged);
    stop();
    held = [];
    document.removeEventListener("visibilitychange", pauseHidden);
    window.removeEventListener("pagehide", leave);
    if (context) {
      context.onstatechange = null;
      closeStudioAudio(context);
    }
  }
  /** @param {PageTransitionEvent} event */
  function leave(event) {
    if (!event.persisted) dispose();
    else if (playing()) stop("Playback paused. Resume to continue.");
  }
  document.addEventListener("visibilitychange", pauseHidden);
  window.addEventListener("pagehide", leave);
  return { playing, position, route, seek, start, stop, revise, draw, dispose, timeline, audio, phrase, cueOnce, cueWindow, effects };
}
