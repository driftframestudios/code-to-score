// The two membership bits index the outcomes produced by the Python generators.
/** @param {Score} song @param {Pattern} pattern @param {number} slot */
function voices(song, pattern, slot) {
  const mask = Number(pattern.guitar.includes(slot)) + 2 * Number(pattern.plucks.includes(slot));
  return song.rules[pattern.branch].outcomes[mask];
}

/** @param {Score} song */
function sampler(song) {
  /** @type {Map<string,Float32Array>} */
  const waves = new Map();
  /** @param {string} key */
  function sample(key) {
    const cached = waves.get(key);
    if (cached) return cached;
    const raw = atob(song.bank[key]);
    const wave = new Float32Array(raw.length / 2);
    for (let i = 0; i < wave.length; i++) {
      const n = raw.charCodeAt(2 * i) + raw.charCodeAt(2 * i + 1) * 256;
      wave[i] = (n >= 32768 ? n - 65536 : n) / 32767;
    }
    waves.set(key, wave);
    return wave;
  }

  // Each attack and all its echoes end within the following bar. Carry the
  // preceding take's tails, even when the new bar uses a different rhythm.
  /** @param {Take} previous @param {Take} current */
  return function mix(previous, current) {
    const size = song.bar;
    const left = new Float32Array(size);
    const right = new Float32Array(size);
    /** @param {number} at @param {string} key @param {number} l @param {number} r @param {number} [rise] */
    function add(at, key, l, r, rise = 0) {
      const wave = sample(key);
      const end = Math.min(wave.length, size - at);
      for (let i = Math.max(0, -at); i < end; i++) {
        const x = wave[i] * (i < rise ? i / rise : 1);
        left[at + i] += x * l;
        right[at + i] += x * r;
      }
    }
    for (const [offset, take] of [previous, current].entries()) {
      const start = (offset - 1) * size;
      const bar = song.bars[take.bar];
      if (!take.dry && !take.solo) {
        for (const [at, key, l, r] of [...bar.bed, ...bar.drums]) add(start + at, key, l, r);
      }
      const p = take.patch;
      for (let slot = 0; slot < 8; slot++) {
        for (const voice of voices(song, p, slot)) {
          const pluck = voice === "pluck";
          if (take.solo && !pluck) continue;
          const lane = pluck ? "plucks" : "guitar";
          const pool = bar[lane];
          const key = pool[p[lane].indexOf(slot) % pool.length];
          const level = pluck ? 10 ** (p.level / 20) : 1;
          for (const [delay, , l, r] of song.gains[voice]) {
            if (take.dry && delay) continue;
            add(
              start + (slot * size) / 8 + delay,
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

/** @param {Score} song
 * @param {(bar:number)=>Take} snapshot
 * @param {(bar:number, direction:number)=>number} adjacent
 * @param {(playing:boolean, message?:string)=>void} state
 */
function transport(song, snapshot, adjacent, state) {
  const mix = sampler(song);
  const duration = song.bar / song.rate;
  /** @type {AudioContext | undefined} */
  let context;
  /** @type {Cue[]} */
  let queue = [];
  let generation = 0,
    timer = 0,
    starting = false;
  let bar = 8,
    offset = 0;

  /** @param {AudioContext} ctx @param {Take} previous @param {Take} take @param {number} at @param {number} [seek] */
  function schedule(ctx, previous, take, at, seek = 0) {
    const { left, right } = mix(previous, take);
    const audio = ctx.createBuffer(2, song.bar, song.rate);
    audio.copyToChannel(left, 0);
    audio.copyToChannel(right, 1);
    const source = ctx.createBufferSource();
    source.buffer = audio;
    const gain = ctx.createGain();
    source.connect(gain).connect(ctx.destination);
    source.onended = () => {
      source.disconnect();
      gain.disconnect();
    };
    if (!queue.length) {
      at = ctx.currentTime + 0.035;
      gain.gain.setValueAtTime(0, at);
      gain.gain.linearRampToValueAtTime(1, at + 0.012);
    }
    source.start(at, seek);
    queue.push({ take, at: at - seek, source, gain });
  }

  function position() {
    const ctx = context;
    if (!ctx || !queue.length) return { bar, offset, take: snapshot(bar) };
    const now = ctx.currentTime;
    const cue = queue.findLast((c) => c.at <= now) ?? queue[0];
    return {
      bar: cue.take.bar,
      offset: Math.min(duration - 1 / song.rate, Math.max(0, now - cue.at)),
      take: cue.take,
    };
  }

  function stop(message = "") {
    generation++;
    starting = false;
    clearInterval(timer);
    ({ bar, offset } = position());
    const now = context?.currentTime ?? 0;
    for (const cue of queue) {
      cue.gain.gain.cancelScheduledValues(now);
      cue.gain.gain.setTargetAtTime(0, now, 0.004);
      cue.source.stop(now + 0.025);
    }
    queue = [];
    state(false, message);
  }

  /** @param {AudioContext} ctx */
  function refill(ctx) {
    while (queue.length > 1 && queue[1].at <= ctx.currentTime) queue.shift();
    const tail = queue.at(-1);
    if (!tail || queue.length > 1) return;
    const at = tail.at + duration;
    if (at - ctx.currentTime > 0.32) return;
    if (at - ctx.currentTime < 0.018) {
      stop("Playback paused. Press Play to resume.");
      return;
    }
    schedule(ctx, tail.take, snapshot(adjacent(tail.take.bar, 1)), at);
  }

  async function start() {
    if (starting || queue.length) return;
    const ticket = ++generation;
    starting = true;
    state(true);
    try {
      const ctx = (context ??= new AudioContext({ sampleRate: song.rate }));
      ctx.onstatechange = () => {
        if (queue.length && ctx.state !== "running") stop("Audio paused. Press Play to resume.");
      };
      await ctx.resume();
      if (ticket !== generation) return;
      schedule(ctx, snapshot(adjacent(bar, -1)), snapshot(bar), 0, offset);
      refill(ctx);
      timer = window.setInterval(() => refill(ctx), 45);
      starting = false;
    } catch {
      if (ticket === generation) stop("Check browser audio access and press Play.");
    }
  }

  // A change can arrive after the next bar was prepared. Retire the old copy
  // while there is still time to rebuild it. Inside the guard the cue is committed.
  function revise() {
    const next = queue[1];
    if (!context || !next || next.at - context.currentTime < 0.09) return;
    const fresh = snapshot(next.take.bar);
    if (fresh.patch === next.take.patch && fresh.solo === next.take.solo && fresh.dry === next.take.dry)
      return;
    next.source.stop();
    queue.pop();
    refill(context);
  }

  function playing() {
    return starting || queue.length > 0;
  }
  /** @param {number} target */
  function seek(target) {
    const resume = playing();
    if (resume) stop();
    bar = target;
    offset = 0;
    if (resume) void start();
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && playing()) stop("Playback paused. Press Play to resume.");
  });
  return { playing, position, seek, start, stop, revise };
}
