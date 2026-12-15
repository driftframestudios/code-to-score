/**
 * @typedef {Awaited<ReturnType<typeof tapesBank.load>>} SongBank
 * @typedef {{index:number,from:number,to:number,next:number}} SongWindow
 * @typedef {{position:number,index:number,until:number,bar:number}} SongClock
 * @typedef {{show:(clock:SongClock)=>void,notice:(text:string)=>void,done:(ended:boolean)=>void}} SongDisplay
 */

/** @param {FreePlaySource} source @param {SongTape} tape @param {SongProject} project @param {SongBank|undefined} bank */
function songRenderer(source, tape, project, bank) {
  const sample = samplesFor(source.song);
  const speed = project.bpm / tape.bpm,
    bar = tape.bar / speed,
    beat = 60 / project.bpm,
    rate = 48000;
  const shapeAt = (/** @type {SongClip} */ part) => {
    const { loop, bars, call } = part;
    const section = tape.sections[part.section];
    let chords = tape.chords.slice(section.bar, section.bar + section.n);
    if (loop) {
      const query = new URLSearchParams(loop);
      const shift = source.song.tonics.indexOf(query.get("tonic") || "Fs") - 6;
      const voices = source.song.modes[query.get("mode") || "Original"];
      const song = /** @type {GalleryScore & {progressions:Record<string,string[]>}} */ (source.song);
      chords = song.progressions[query.get("harmony") || ""].map((symbol) => {
        const chord = voices[symbol];
        return { root: chord.root + shift, notes: chord.notes.map((n) => n + shift) };
      });
    }
    return { bar, bars, call, chords: Array.from({ length: bars }, (_, i) => chords[i % chords.length]) };
  };
  /** @param {number} frames */
  const stereo = (frames) => new AudioBuffer({ length: frames, sampleRate: rate, numberOfChannels: 2 });
  /** @param {SongClip} part */
  function fromPads(part) {
    const pattern = source.loopParts(part.loop);
    const size = bar * rate;
    return [3, 0, 1, 2, 4].map((lane) => {
      const out = stereo(Math.round(part.bars * size));
      const left = out.getChannelData(0),
        right = out.getChannelData(1);
      // Previous-bar tails and late taps cross the loop boundary with the same clock.
      for (let i = -1; i < part.bars; i++) {
        const row = pattern[(i + pattern.length) % pattern.length];
        for (const [offset, key, l, r] of row.stems[lane]) {
          const start = Math.round(i * size + (offset * bar) / 2);
          const wave = sample(key),
            end = Math.min(wave.length, out.length - start);
          for (let j = Math.max(0, -start); j < end; j++) {
            left[start + j] += l * wave[j];
            right[start + j] += r * wave[j];
          }
        }
      }
      return out;
    });
  }
  /** @param {SongClip} part @returns {ColorParts} */
  function fromTape(part) {
    if (!bank) throw Error("Missing tape");
    const channels = bank.section(part.section, part.voice, undefined, speed);
    const size = Math.round(part.bars * bar * rate);
    const result = channels.map((buffer) => {
      if (Math.abs(size - buffer.length) <= 1) return buffer;
      const out = stereo(size);
      for (let c = 0; c < 2; c++) {
        const input = buffer.getChannelData(c),
          output = out.getChannelData(c);
        for (let i = 0; i < size; i += buffer.length) output.set(input.subarray(0, size - i), i);
      }
      return out;
    });
    return [...result, null];
  }
  /** @param {SongWindow} segment */
  function render(segment) {
    const part = songBook.at(project, segment.index),
      entrance = songBook.at(project, segment.next);
    const shape = shapeAt(part);
    let parts = part.loop ? fromPads(part) : fromTape(part);
    for (const change of part.changes) parts = songColors(parts, shape, change, sample);
    if (entrance && entrance.transition !== "Straight" && segment.to === part.bars)
      parts = songExit(parts, shape, entrance.transition, entrance.pickupSeed, sample);
    let cue = null;
    if (entrance && entrance.accent !== "none" && segment.to === part.bars) {
      const root = shapeAt(entrance).chords[0].root;
      const anchor = tape.chords[(tape.sections[4] || tape.sections[1]).bar].root;
      if (!bank) throw Error("Missing arrival");
      cue = bank.signal(entrance.accent, ((root - anchor + 66) % 12) - 6, speed);
    }
    return { parts: parts.map((b, i) => (part.muted[i] === "1" ? null : b)), cue };
  }
  return { render, bar, beat };
}

/** @param {FreePlaySource} source @param {SongDisplay} display */
function songPlayer(source, display) {
  /** @type {{key:string,bank:SongBank}|undefined} */
  let cache;
  /** @type {AbortController|undefined} */
  let active;
  /** @type {Set<AudioBufferSourceNode>} */
  const live = new Set();
  /** @type {{volume:GainNode,pan:StereoPannerNode}[]} */
  let channels = [];
  let timer = 0,
    frame = 0;
  /** @type {GainNode|undefined} */
  let master;
  /** @type {GainNode|undefined} */
  let arrivals;
  /** @param {SongLevel[]} levels @param {number} solo */
  function mix(levels, solo) {
    if (arrivals) {
      const audible = solo < 0 && levels.some((l) => !l.mute && l.gain > 0);
      arrivals.gain.setTargetAtTime(audible ? 1 : 0, arrivals.context.currentTime, 0.006);
    }
    channels.forEach(({ volume, pan }, i) => {
      const l = levels[i],
        now = volume.context.currentTime;
      volume.gain.setTargetAtTime(l.mute || (solo >= 0 && solo !== i) ? 0 : l.gain / 100, now, 0.006);
      pan.pan.setTargetAtTime(l.pan / 100, now, 0.006);
    });
  }
  function stop(ended = false) {
    if (!active) return;
    active.abort();
    active = undefined;
    clearTimeout(timer);
    cancelAnimationFrame(frame);
    for (const node of live) {
      node.stop();
      node.disconnect();
    }
    live.clear();
    master?.disconnect();
    master = undefined;
    arrivals = undefined;
    channels = [];
    display.done(ended);
  }
  /** @param {SongProject} project @param {SongTape} tape @param {SongWindow[]} windows @param {number} repeat @param {()=>number} solo */
  async function play(project, tape, windows, repeat, solo) {
    stop();
    document.dispatchEvent(new CustomEvent("score-play", { detail: "arrangement" }));
    if (parent !== window) parent.postMessage({ kind: "studio-audio" }, "*");
    const run = (active = new AbortController());
    const original = project.order.some((id) => !project.clips[id].loop);
    const title = original ? tape.title : "My loop";
    const needsTape = original || project.order.some((id) => project.clips[id].accent !== "none");
    display.notice("Preparing " + title + "…");
    const fail = () => {
      if (active !== run) return;
      stop();
      display.notice("Audio · Check the tape and Free Play files beside the player. Press Play to retry.");
    };
    try {
      const context = source.audio();
      const [, , bank] = await Promise.all([
        context.resume(),
        source.bank(),
        !needsTape ? undefined : cache?.key === tape.key ? cache.bank : tapesBank.load(tape.key, run.signal),
      ]);
      if (active !== run) return;
      if (bank) cache = { key: tape.key, bank };
      const { bar, beat, render } = songRenderer(source, tape, project, bank);
      master = context.createGain();
      master.gain.value = 0.76;
      const limiter = context.createDynamicsCompressor();
      limiter.threshold.value = -2;
      limiter.knee.value = 3;
      limiter.ratio.value = 12;
      master.connect(limiter).connect(context.destination);
      const bus = master;
      const pickup = (arrivals = context.createGain());
      pickup.connect(bus);
      channels = project.levels.map((l) => {
        const volume = context.createGain(),
          pan = context.createStereoPanner();
        volume.gain.value = 0;
        pan.pan.value = l.pan / 100;
        volume.connect(pan).connect(bus);
        return { volume, pan };
      });
      mix(project.levels, solo());
      /** @type {{start:number,end:number,section:SongWindow}[]} */
      const clock = [];
      /** @param {AudioBuffer} buffer @param {AudioNode} to @param {number} start @param {number} offset @param {number} duration */
      function queue(buffer, to, start, offset, duration) {
        const node = context.createBufferSource();
        node.buffer = buffer;
        // A short taper controls clicks at a splice. Keep the incoming
        // pickup in its written shape.
        if (to !== pickup && duration > 0.012) {
          const edgeGain = context.createGain();
          edgeGain.gain.setValueAtTime(0, start);
          edgeGain.gain.linearRampToValueAtTime(1, start + 0.004);
          edgeGain.gain.setValueAtTime(1, start + duration - 0.004);
          edgeGain.gain.linearRampToValueAtTime(0, start + duration);
          node.connect(edgeGain).connect(to);
        } else node.connect(to);
        live.add(node);
        node.onended = () => {
          node.disconnect();
          live.delete(node);
        };
        node.start(start, offset, duration);
      }
      let edge = 0;
      /** @param {number} index */
      function schedule(index) {
        if (active !== run) return;
        try {
          const segment = windows[index];
          const { parts, cue } = render(segment);
          const now = context.currentTime;
          const start = edge || now + 0.065;
          const duration = (segment.to - segment.from) * bar;
          if (start < now) {
            stop();
            display.notice("Timing · Playback paused at the last bar. Press Play to resume.");
            return;
          }
          edge = start + duration;
          parts.forEach((buffer, i) => {
            if (buffer) queue(buffer, channels[i].volume, start, segment.from * bar, duration);
          });
          if (cue && songBook.fits(project.bpm, edge - now))
            queue(
              cue,
              pickup,
              edge - beat,
              0,
              Math.min(cue.duration, beat + bar * Math.min(2, songBook.at(project, segment.next).bars)),
            );
          clock.push({ start, end: edge, section: segment });
          const next = index + 1 < windows.length ? index + 1 : repeat;
          if (next >= 0)
            timer = window.setTimeout(
              () => schedule(next),
              Math.max(25, 1000 * (edge - context.currentTime - 1.15)),
            );
        } catch {
          fail();
        }
      }
      function tick() {
        if (active !== run) return;
        const now = context.currentTime;
        while (clock.length > 1 && clock[0].end <= now) clock.shift();
        const { start, end, section } = clock[0];
        if (now >= end && repeat < 0 && end === edge && section === windows.at(-1)) {
          stop(true);
          return;
        }
        const elapsed = Math.min(end - start, Math.max(0, now - start));
        display.show({
          index: section.index,
          position: songBook.edge(project, section.index) + section.from + elapsed / bar,
          until: section.next >= 0 ? (end - now) / beat : Infinity,
          bar: elapsed / bar + section.from,
        });
        frame = requestAnimationFrame(tick);
      }
      schedule(0);
      if (active === run) {
        display.notice(title + " · " + project.bpm + " BPM · " + tape.meter);
        tick();
      }
    } catch {
      fail();
    }
  }
  document.addEventListener("score-play", (event) => {
    if (/** @type {CustomEvent} */ (event).detail !== "arrangement") stop();
  });
  window.addEventListener("pagehide", () => stop());
  window.addEventListener("message", (event) => {
    if (
      event.source === parent &&
      (location.protocol === "file:" || event.origin === location.origin) &&
      event.data?.kind === "studio-pause"
    )
      stop();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
  });
  return { play, stop, mix, playing: () => !!active };
}
