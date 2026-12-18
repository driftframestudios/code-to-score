/**
 * @typedef {Awaited<ReturnType<typeof tapesBank.load>>} SongBank
 * @typedef {{index:number,from:number,to:number,next:number}} SongWindow
 * @typedef {{position:number,index:number,next:number,until:number,bar:number,beatSeconds:number,soundingTape?:string}} SongClock
 * @typedef {{show:(clock:SongClock)=>void,notice:(text:string)=>void,done:(ended:boolean)=>void,resume:()=>void}} SongDisplay
 */

/** @param {FreePlaySource} source @param {SongTape} tape @param {SongProject} project @param {SongBank|undefined} bank */
function songRenderer(source, tape, project, bank) {
  const studio = samplesFor(source.song);
  /** @type {Map<string,Float32Array>} */
  const voices = new Map();
  /** @param {string} key */
  function sample(key) {
    const cached = voices.get(key);
    if (cached) return cached;
    const [name, note] = key.split("-");
    const audio = tapesBank.lead(name, Number(note), source.song.harmonics) ?? studio(key);
    voices.set(key, audio);
    return audio;
  }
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
  /** @param {SongClip} part @param {AbortSignal} run @returns {Promise<ColorParts>} */
  async function fromTape(part, run) {
    if (!bank) throw Error("Missing tape");
    const channels = await bank.section(part.section, part.voice, speed, run);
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
    // Film arrangements carry their original reply on the fifth fader.
    return result.length === 4 ? [...result, null] : result;
  }
  // A figure belongs to the entrance. Refit it to each preceding chord,
  // even when a linked refrain follows two different sections.
  /** @param {SongClip} clip @param {ColorShape["chords"][number]} chord */
  function voiced(clip, chord) {
    const band = songBook.writer(clip, "Backing");
    if (!band || band.fit) return chord;
    return {root: chord.root, notes: songHarmony.tones(chord, band.color)};
  }

  /** @param {ColorShape} shape @param {SongClip} part @param {SongClip} entrance */
  function playFigure(shape, part, entrance) {
    const style = entrance.transition;
    const plan = songDrop.preset(style);
    const figure = entrance.figure;
    if (figure) {
      [plan.a, plan.b, plan.c, plan.d] = figure.degrees;
      plan.lead = figure.lead;
    }
    // The tape's arrival instrument owns the pickup exactly once.
    plan.accent = "none";
    const bars = Math.min(figure?.bars ?? 1, part.bars);
    const first = part.bars - bars;
    const target = voiced(entrance, shapeAt(entrance).chords[0]);
    const perform = songDrop.instrument(source.song.pickups, sample);
    const frames = Math.round(rate * bar);
    const answer = stereo(frames * (bars + 1));
    /** @type {ColorParts} */
    const parts = [null, null, null, null, answer];
    /** @param {number} lane @param {number} offset @returns {ReturnType<typeof playVoice>} */
    const strike = (lane, offset) => (t, key, ...args) => {
      const out = parts[lane] ??= stereo(frames * bars);
      playVoice(out, sample)(offset + t, key, ...args);
    };
    const fit = songBook.writer(entrance, "Reply")?.fit?.style ?? "passing";
    for (let index = 0; index < bars; index++) {
      const pos = first + index;
      const voicing = voiced(part, shape.chords[pos]);
      const next = pos + 1 === part.bars ? target : voiced(part, shape.chords[pos + 1]);
      const root = songHarmony.octave(voicing.root, 58);
      const minor = voicing.notes.some(n => (n - voicing.root + 120) % 12 === 3);
      const scale = (minor ? [0,2,3,5,7,8,10] : [0,2,4,5,7,9,11]).map(n => root + n);
      const call = Array.from({length:8}, (_,i) => part.muted[0] === "0" && part.call.includes(i) ? root : null);
      const stage = {style, bars, index, hardStop:false};
      // Render the lead on its own bus. The two rhythm tracks keep their own
      // faders, including per-section rests and changes to Solo during playback.
      const current = {voicing, scale, call, fit};
      const scratch = stereo(frames * 2);
      perform(scratch, plan, entrance.pickupSeed, current, {voicing:next}, stage);
      for (let c = 0; c < 2; c++) {
        const wave = scratch.getChannelData(c), out = answer.getChannelData(c);
        for (let i = 0; i < wave.length; i++) out[index * frames + i] += wave[i] * 0.8;
      }
      songDrop.rhythmSection(strike(2, index * frames), strike(3, index * frames),
        frames / 16, stage, voicing.root, entrance.pickupSeed);
    }
    return {parts, first, transition: plan.transition};
  }

  /** @param {SongWindow} segment @param {AbortSignal} run */
  async function render(segment, run) {
    const part = songBook.at(project, segment.index),
      entrance = songBook.at(project, segment.next);
    const shape = shapeAt(part);
    let parts = part.loop ? fromPads(part) : await fromTape(part, run);
    for (const change of part.changes) parts = songColors(parts, shape, change, sample);
    const exit = entrance && entrance.transition !== "Straight" && segment.to === part.bars;
    const figure = exit && songDrop.styles.includes(entrance.transition)
      ? playFigure(shape, part, entrance) : null;
    if (exit)
      parts = songExit(parts, shape, figure?.transition ?? entrance.transition, entrance.pickupSeed, sample);
    let cue = null;
    if (entrance && entrance.accent !== "none" && segment.to === part.bars) {
      const first = shapeAt(entrance).chords[0];
      // A pickup belongs to the incoming band. A later reply or drum change
      // leaves the entrance alone, even when the two parts use different fits.
      const fit = songBook.writer(entrance, "Backing")?.fit;
      const notes = fit && songHarmony.anchors(first, fit);
      const anchor = tape.chords[(tape.sections[4] || tape.sections[1]).bar].root;
      if (!bank) throw Error("Missing arrival");
      cue = bank.signal(
        entrance.accent,
        ((first.root - anchor + 66) % 12) - 6,
        speed,
        notes && ((midi) => songHarmony.nearest(midi, notes)),
      );
    }
    /** @param {ColorParts} stems */
    const audible = (stems) => stems.map((b, i) => (part.muted[i] === "1" ? null : b));
    return { parts: audible(parts), cue, figure: figure && {...figure, parts: audible(figure.parts)} };
  }
  return { render, bar, beat };
}

// A stock section and its arrival use only the tape. Resolve edits against
// the same voicings as the renderer, once per distinct loop in the play range.
/** @param {FreePlaySource} source @param {SongProject} project @param {SongWindow[]} windows */
function songInstruments(source, project, windows) {
  /** @type {Set<string>} */
  const families = new Set();
  // The tape synthesizes its own film leads, including those in AI drops.
  const include = (/** @type {string} */ name) => {
    if (source.song.palettes.includes(name)) families.add(name);
  };
  const loops = new Set();
  let original = false, arrival = false;
  for (const { index, next, to } of windows) {
    const part = songBook.at(project, index);
    if (!part.loop) original = true;
    else if (!loops.has(part.loop)) {
      loops.add(part.loop);
      for (const name of source.instruments(source.loopParts(part.loop))) families.add(name);
    }
    for (const change of part.changes) {
      const { kit, lead, voice, lowVoice } = colorVoices(change);
      if (kit) families.add("rhythm");
      for (const name of [lead, voice, lowVoice]) include(name);
    }
    const entrance = songBook.at(project, next);
    if (!entrance || to !== part.bars) continue;
    if (entrance.accent !== "none") arrival = true;
    const style = entrance.transition;
    if (songDrop.styles.includes(style)) {
      const lead = entrance.figure?.lead ?? songDrop.colors[style].lead;
      const bars = Math.min(entrance.figure?.bars ?? 1, part.bars);
      for (const name of songDrop.voices(style, lead, bars)) include(name);
      families.add("rhythm");
    } else if (["Roll", "Swell", "Half-time", "Fake-out"].includes(style)) families.add("rhythm");
  }
  return { original, needsTape: original || arrival, families: [...families] };
}

/** @param {FreePlaySource} source @param {SongDisplay} display */
function songPlayer(source, display) {
  /** @type {{key:string,bank:SongBank}|undefined} */
  let cache;
  /** @type {AbortController|undefined} */
  let active;
  /** @type {SongProject|undefined} */
  let sounding;
  /** @type {AbortController | undefined} */
  let staging;
  /** @type {Map<AudioBufferSourceNode, {gain: AudioParam, start:number, end:number, landing:number, releaseAt:number, retiring:boolean}>} */
  const live = new Map();
  // The displayed position belongs to this instant on the audio clock.
  let sampledAt = 0,
    secondsPerBar = 0;
  const fade = 0.004;
  /** @param {number} downbeat @param {number} now */
  function committed(downbeat, now) {
    for (const voice of live.values()) {
      if (
        !voice.retiring &&
        voice.landing &&
        Math.abs(voice.landing - downbeat) < 1 / 48000 &&
        voice.start < now + songBook.guard
      )
        return true;
    }
    return false;
  }
  /** @param {number} at */
  function retire(at, keepThrough = 0) {
    for (const [node, voice] of live) {
      if (voice.retiring || voice.end <= at + fade) continue;
      // A pickup inside the scheduling guard belongs to the current take.
      // Let its attack and release finish once, even across another edit.
      if (voice.landing && voice.start < keepThrough) continue;
      // Follow edits enter the next bar with the release that actually played.
      // A replacement before that boundary owns both the attack and its tail.
      if (keepThrough && voice.releaseAt <= at && voice.start < keepThrough) continue;
      voice.retiring = true;
      if (voice.start >= at) {
        node.stop(at);
      } else {
        voice.gain.cancelScheduledValues(at);
        voice.gain.setValueAtTime(1, at);
        voice.gain.linearRampToValueAtTime(0, at + fade);
        node.stop(at + fade);
      }
    }
  }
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
  function unschedule() {
    staging?.abort();
    staging = undefined;
    active?.abort();
    clearTimeout(timer);
    cancelAnimationFrame(frame);
    active = undefined;
    sounding = undefined;
  }
  function stop(ended = false) {
    if (!active) return;
    unschedule();
    cache?.bank.dispose();
    secondsPerBar = 0;
    for (const node of live.keys()) {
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
  /** @param {SongProject} project @param {SongTape} tape @param {SongWindow[]} windows @param {number} repeat @param {()=>void} refreshMix @param {boolean} follow */
  async function play(project, tape, windows, repeat, refreshMix, follow) {
    staging?.abort();
    staging = undefined;
    const { original, needsTape, families } = songInstruments(source, project, windows);
    const title = original ? tape.title : "My loop";
    // Keep the old player scheduling across seams while an edit downloads.
    // Its clock can still drive the page if both scores share a timeline.
    const prior = sounding;
    const missingTape = needsTape && cache?.key !== tape.key;
    if (follow && prior && prior.tape === project.tape && (missingTape || !source.ready(families)) &&
        prior.order.length === project.order.length &&
        prior.order.every((id, i) => prior.clips[id].bars === songBook.at(project, i).bars)) {
      const edit = (staging = new AbortController());
      try {
        const [bank] = await Promise.all([
          missingTape ? tapesBank.load(tape, edit.signal) : undefined,
          source.bank(families),
        ]);
        if (staging !== edit || sounding !== prior) {
          bank?.dispose();
          return;
        }
        if (bank) cache = { key: tape.key, bank };
      } catch {
        edit.abort();
        if (staging === edit && sounding === prior)
          display.notice("The previous mix is playing. Pause and press Play song to retry this edit.");
        return;
      } finally {
        if (staging === edit) staging = undefined;
      }
      // Rebuild the play range from the current beat, never the click time.
      display.resume();
      return;
    }
    unschedule();
    if (!master) {
      document.dispatchEvent(new CustomEvent("score-play", { detail: "arrangement" }));
      if (parent !== window) parent.postMessage({ kind: "studio-audio" }, "*");
    }
    const run = (active = new AbortController());
    if (cache && cache.key !== tape.key) {
      cache.bank.dispose();
      cache = undefined;
    }
    if (!master || (needsTape && cache?.key !== tape.key)) display.notice("Preparing " + title + "…");
    /** @param {unknown} [error] */
    const fail = (error) => {
      if (active !== run) return;
      stop();
      if (error instanceof AudioStartTimeout) {
        display.notice(error.message);
        return;
      }
      // A script can load successfully and still fail during decompression.
      cache = undefined;
      display.notice(
        location.protocol === "file:"
          ? "Keep the tape and Free Play files beside the player. Allow audio and press Play song again."
          : "Allow audio and press Play song again. If the studio just updated, save your song and reload.",
      );
    };
    try {
      const context = source.audio();
      const [, , bank] = await Promise.all([
        resumeStudioAudio(context),
        families.length ? source.bank(families) : undefined,
        !needsTape ? undefined : cache?.key === tape.key ? cache.bank : tapesBank.load(tape, run.signal),
      ]);
      if (active !== run) return;
      if (bank) cache = { key: tape.key, bank };
      const { bar, beat, render } = songRenderer(source, tape, project, bank);
      if (!master || !arrivals) {
        master = context.createGain();
        master.gain.value = 0.76;
        const limiter = context.createDynamicsCompressor();
        limiter.threshold.value = -2;
        limiter.knee.value = 3;
        limiter.ratio.value = 12;
        master.connect(limiter).connect(studioSound.output(context));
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
      }
      const pickup = arrivals;
      refreshMix();
      /** @type {{start:number,end:number,bar:number,section:SongWindow}[]} */
      const clock = [];
      /** @param {AudioBuffer} buffer @param {AudioNode} to @param {number} start @param {number} offset @param {number} duration */
      function queue(buffer, to, start, offset, duration, releaseAt = Infinity) {
        const node = context.createBufferSource();
        node.buffer = buffer;
        // A short taper controls clicks at a splice. Keep the incoming
        // pickup in its written shape.
        const edgeGain = context.createGain();
        if (to !== pickup && duration > 0.012) {
          edgeGain.gain.setValueAtTime(0, start);
          edgeGain.gain.linearRampToValueAtTime(1, start + fade);
          edgeGain.gain.setValueAtTime(1, start + duration - fade);
          edgeGain.gain.linearRampToValueAtTime(0, start + duration);
        }
        node.connect(edgeGain).connect(to);
        live.set(node, {
          gain: edgeGain.gain,
          start,
          end: start + duration,
          landing: to === pickup ? start + beat : 0,
          releaseAt,
          retiring: false,
        });
        node.onended = () => {
          node.disconnect();
          live.delete(node);
        };
        node.start(start, offset, duration);
      }
      let edge = 0;
      /** @param {number} index */
      async function schedule(index, splice = false) {
        if (active !== run) return;
        try {
          const segment = windows[index];
          const next = index + 1 < windows.length ? index + 1 : repeat;
          const { parts, cue, figure } = await render(segment, run.signal);
          if (active !== run) return;
          const now = context.currentTime;
          let start = edge || now + (live.size ? 0.025 : 0.065);
          let offset = segment.from;
          if (!edge) {
            if (follow && secondsPerBar) {
              const downbeat = sampledAt + (segment.to - segment.from) * secondsPerBar;
              // Once the current take owns an entrance, its pickup and
              // downbeat move together. Apply a late tempo edit after both.
              if (downbeat <= now + songBook.guard || (bar !== secondsPerBar && committed(downbeat, now))) {
                clock.push({ start: sampledAt, end: downbeat, bar: secondsPerBar, section: segment });
                edge = downbeat;
                if (next >= 0) await schedule(next, true);
                return;
              }
              offset += Math.max(0, start - sampledAt) / secondsPerBar;
            }
            retire(start, follow ? now + songBook.guard : 0);
          } else if (splice) {
            start = Math.max(edge, now + 0.025);
            retire(start, now + songBook.guard);
          }
          // Rendering can finish just after an entrance. Join the ongoing
          // beat instead of replaying the last bar or pausing the song.
          if (edge && edge < now + 0.01) start = Math.max(start, now + 0.01);
          if (edge) offset += (start - edge) / bar;
          if (offset >= segment.to) offset = segment.from;
          const duration = (segment.to - offset) * bar;
          edge = start + duration;
          parts.forEach((buffer, i) => {
            if (buffer) queue(buffer, channels[i].volume, start, offset * bar, duration);
          });
          if (figure) {
            const delta = (figure.first - offset) * bar;
            const skip = Math.max(0, -delta);
            const when = start + Math.max(0, delta);
            figure.parts.forEach((buffer, i) => {
              if (buffer && buffer.duration > skip)
                queue(buffer, channels[i].volume, when, skip, buffer.duration - skip, i === 4 ? edge : Infinity);
            });
          }
          if (cue && songBook.fits(project.bpm, edge - now)) {
            const release = bar * Math.min(2, songBook.at(project, segment.next).bars);
            const arrival = tapesBank.arrivalWindow(edge, beat, release);
            queue(cue, pickup, arrival.start, 0, Math.min(cue.duration, arrival.length));
          }
          clock.push({ start, end: edge, bar, section: { ...segment, from: offset } });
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
        const { start, end, section, bar } = clock[0];
        if (now >= end && repeat < 0 && end === edge && section.next < 0) {
          stop(true);
          return;
        }
        const elapsed = Math.min(end - start, Math.max(0, now - start));
        sampledAt = Math.max(start, now);
        secondsPerBar = bar;
        display.show({
          beatSeconds: bar / (tape.meter === "6/8" ? 2 : 4),
          soundingTape: now >= start && now < end && !songBook.at(project, section.index).loop ? tape.key : undefined,
          index: section.index,
          next: section.next,
          position: songBook.edge(project, section.index) + section.from + elapsed / bar,
          until: section.next >= 0 ? ((end - now) * (tape.meter === "6/8" ? 2 : 4)) / bar : Infinity,
          bar: elapsed / bar + section.from,
        });
        frame = requestAnimationFrame(tick);
      }
      await schedule(0);
      if (active === run) {
        sounding = project;
        if (!follow) display.notice(title + " · " + project.bpm + " BPM · " + tape.meter);
        tick();
      }
    } catch (error) {
      fail(error);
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
