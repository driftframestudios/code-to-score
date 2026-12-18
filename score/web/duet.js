(() => {
  /** @typedef {{pad:number, shift:number, lag:number}} Note */
  /** @typedef {(Note|null)[]} Line */
  /** @typedef {{call:Line,reply:Line,key:string,snap:boolean,source:string}} Piece */
  /** @typedef {Patch & {score:Piece}} Band */
  /** @typedef {{origin:string, start:number, notes:Line}} Preview */
  /** @typedef {{context:AudioContext, at:number}} Entry */
  /** @typedef {{keys:Record<string,number>,degrees:number[],calls:Record<string,[number,number][]>,groove:Record<string,Hit[][]>,routes:Record<number,Record<string,number[]>>,contours:Record<string,number[][]>,local:boolean}} Book */
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (el(id));
  /** @param {string} id */
  const input = (id) => /** @type {HTMLInputElement} */ (el(id));
  /** @param {string} id */
  const select = (id) => /** @type {HTMLSelectElement} */ (el(id));
  /** @param {string} id @param {string} value */
  function write(id, value) {
    if (el(id).textContent !== value) el(id).textContent = value;
  }
  /** @param {HTMLElement} target @param {boolean} on */
  const press = (target, on) => target.setAttribute("aria-pressed", String(on));
  /** @param {string} message */
  const tell = (message) => write("status", message);
  /** @type {Score & Book} */
  const song = JSON.parse(el("data").textContent || "");
  const sample = samplesFor(song);
  const eighth = song.bars[0].edges[1],
    barFrames = eighth * 8,
    seconds = barFrames / song.rate;
  const lead = 0.09;
  const shortcuts = "ASDFG";
  const callLock = input("call-lock"),
    replyLock = input("reply-lock");
  const jam = input("jam"),
    snap = input("snap");
  const value = /** @param {string} id */ (id) => select(id).value;
  const start = () => Number(value("start"));
  const length = () => Number(value("bars"));
  const offset = () => (start() - 1) * 8;
  const shift = () =>
    (({ low: -12, middle: 0, high: 12 })[value("register")] ?? 0) + (value("mode") === "duet" ? 7 : 0);

  for (const key of Object.keys(song.keys)) select("key").add(new Option(key));
  for (const title of Object.keys(song.calls)) select("phrase").add(new Option(title));
  const custom = new Option("Your take", "");
  custom.disabled = true;
  select("phrase").add(custom);
  el("model").hidden = !song.local;
  if (song.local)
    proposals.disclose(
      "ask",
      "Cloudflare AI uses your instructions, pad notes, timing and reply settings to choose how the second part follows your melody.",
    );
  if (proposals.hosted) write("instructions", "Instructions for Cloudflare AI");
  /** @param {number} n @returns {Line} */
  const empty = (n) => Array(n).fill(null);
  function phrase() {
    const notes = empty(16);
    for (const [slot, pad] of song.calls[value("phrase")]) notes[slot] = { pad, shift: 0, lag: 0 };
    return notes;
  }
  /** @type {Piece} */
  let piece = { source: value("phrase"), key: value("key"), call: phrase(), reply: empty(32), snap: false };
  /** @type {Piece|undefined} */
  let previous;
  /** @type {Line|undefined} */
  let recording;
  /** @type {Preview|undefined} */
  let draft;
  /** @type {AbortController|undefined} */
  let request;
  /** @type {{source:AudioBufferSourceNode,gain:GainNode}|undefined} */
  let temporary;
  let pad = 0, padRequest = 0;
  /** @param {Note} note @param {string} [key] */
  const pitch = (note, key = piece.key) => song.keys[key] + song.degrees[note.pad] + note.shift;
  /** @param {number} n */
  const name = (n) =>
    ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"][n % 12] + (Math.floor(n / 12) - 1);
  /** @returns {Band} */
  function snapshot() {
    return {
      score: recording ? { ...piece, call: empty(16) } : piece,
      guitar: [],
      plucks: [],
      branch: "if",
      attack: 0,
      level: 0,
    };
  }
  let mix = snapshot();
  /** @param {Take} take */
  function hits(take) {
    const { score } = /** @type {Band} */ (take.patch);
    const hits = [...song.groove[score.key][take.bar]];
    for (let i = 0; i < 8; i++) {
      const slot = take.bar * 8 + i;
      const guitar = score.call[slot],
        reply = score.reply[slot];
      if (guitar)
        hits.push([
          i * eighth + (score.snap ? 0 : guitar.lag),
          "call-" + pitch(guitar, score.key),
          0.21,
          0.15,
        ]);
      if (reply) hits.push([i * eighth, "reply-" + pitch(reply, score.key), 0.12, 0.18]);
    }
    return hits;
  }
  const player = transport(
    song,
    (bar) => ({ bar, patch: mix, dry: true, solo: false }),
    (bar, direction) => (bar + direction + 4) % 4,
    (active, message) => {
      if (!active) {
        if (temporary) tell("Preview stopped. Audition again to hear the next entrance.");
        mute();
        if (recording) {
          recording = undefined;
          mix = snapshot();
          player.seek(0);
          tell("Recording stopped. The earlier call is back.");
        }
        if (request) withdraw("Playback stopped. Ask again to choose a fresh entrance.");
        if (message) tell(message);
      }
      write("play", active ? "Ⅱ Pause" : "▶ Play");
      refresh();
    },
    0,
    hits,
  );
  function update() {
    mix = snapshot();
    player.revise();
    refresh();
  }
  /** @param {Piece} next */
  function accept(next) {
    previous = piece;
    piece = next;
    update();
  }
  function mute() {
    if (!temporary) return;
    const { source, gain } = temporary;
    temporary = undefined;
    const now = gain.context.currentTime;
    gain.gain.setTargetAtTime(0, now, 0.003);
    source.stop(now + 0.018);
  }
  /** @param {string} [message] */
  function withdraw(message) {
    if (request || temporary || draft) {
      request?.abort();
      request = undefined;
      mute();
      draft = undefined;
      write("cue", "");
      tell(message ?? "The score changed. Make a new answer.");
    }
  }
  button("play").onclick = () => (player.playing() ? player.stop() : void player.start());
  button("reset").onclick = () => {
    player.seek(0);
    paint();
  };
  button("mute").onclick = () => {
    mute();
    tell("Preview muted. The groove keeps playing.");
    refresh();
  };

  // Keep one attack per eighth. The last tap in that slot owns its offset.
  /** @param {number} index */
  async function tap(index) {
    const strike = ++padRequest;
    pad = index;
    const note = { pad: index, shift: 0, lag: 0 };
    const line = recording;
    try {
      const ctx = player.audio();
      if (ctx.state !== "running") await resumeStudioAudio(ctx);
      if (document.hidden || ctx.state !== "running" || recording !== line) return;
      const timeline = player.timeline();
      if (line && timeline) {
        const frame = Math.max(
          0,
          Math.round((ctx.currentTime - timeline.at) * song.rate) + timeline.bar * barFrames,
        );
        if (frame < 2 * barFrames) line[Math.floor(frame / eighth)] = { ...note, lag: frame % eighth };
      }
      const data = sample("call-" + pitch(note));
      const buffer = ctx.createBuffer(1, data.length, song.rate);
      buffer.getChannelData(0).set(data);
      const source = ctx.createBufferSource(),
        gain = ctx.createGain();
      source.buffer = buffer;
      gain.gain.value = 0.18;
      source.connect(gain).connect(studioSound.output(ctx));
      source.onended = () => {
        source.disconnect();
        gain.disconnect();
      };
      source.start();
    } catch {
      if (strike === padRequest && recording === line && !document.hidden)
        tell("Check browser audio access and try the pad again.");
    }
    refresh();
  }
  const pads = Array.from(shortcuts, (_, index) => {
    const key = document.createElement("button");
    key.onpointerdown = (event) => {
      if (event.button === 0) void tap(index);
    };
    key.onclick = (event) => {
      if (!event.detail) void tap(index);
    };
    el("pads").append(key);
    return key;
  });
  window.addEventListener("keydown", (event) => {
    if (
      (!recording && !el("pads").contains(document.activeElement)) ||
      event.repeat ||
      event.ctrlKey ||
      event.altKey ||
      event.metaKey ||
      document.activeElement?.matches("input,textarea,select")
    )
      return;
    const index = shortcuts.indexOf(event.key.toUpperCase());
    if (index >= 0) {
      event.preventDefault();
      void tap(index);
    }
  });
  function finishTake() {
    if (!recording) return;
    const call = recording;
    recording = undefined;
    accept({ ...piece, call, source: "" });
    tell("Recorded. Play another pass to compare it with the band, or Undo to return.");
  }
  button("record").onclick = () => {
    if (recording) {
      finishTake();
      return;
    }
    if (callLock.checked) return;
    withdraw();
    player.stop();
    player.seek(0);
    recording = empty(16);
    update();
    tell("Recording bars 1 and 2. If you tap twice in one step, the last tap counts.");
    void player.start();
  };
  button("cancel-take").onclick = () => {
    recording = undefined;
    update();
    tell("The earlier call is back.");
  };

  // The previous bar may still be in the transport queue. Its scheduled origin
  // anchors the same four-bar cycle, even after resuming partway through it.
  /** @param {number} reserve @returns {Entry|undefined} */
  function entrance(reserve) {
    const live = player.timeline();
    if (!live) return;
    const { context } = live;
    const at = live.at + (start() - 1 - live.bar) * seconds;
    return { context, at: at > context.currentTime + reserve ? at : at + seconds * 4 };
  }
  /** @param {Preview} candidate @param {Entry} entry */
  function schedule(candidate, entry) {
    const { context: ctx, at } = entry;
    const audio = ctx.createBuffer(2, eighth * candidate.notes.length, song.rate);
    const left = audio.getChannelData(0),
      right = audio.getChannelData(1);
    const first = candidate.notes.findIndex(Boolean) * eighth;
    candidate.notes.forEach((note, index) => {
      if (!note) return;
      const wave = sample("reply-" + pitch(note));
      for (let i = 0; i < wave.length; i++) {
        left[index * eighth + i] = wave[i] * 0.12;
        right[index * eighth + i] = wave[i] * 0.18;
      }
    });
    const onset = left.findIndex((x) => x !== 0);
    const leadMs = Math.round((at - ctx.currentTime - lead) * 1000);
    const cue = "Bar " + start() + " · written +" + Math.round((first * 1000) / song.rate) + " ms";
    if (ctx.currentTime + lead >= at) {
      tell("The answer arrived after its cue. Press Audition to hear it on the next pass.");
      write("cue", cue + " · missed the cutoff by " + Math.abs(leadMs) + " ms");
      return;
    }
    const source = ctx.createBufferSource(),
      gain = ctx.createGain();
    source.buffer = audio;
    source.connect(gain).connect(studioSound.output(ctx));
    source.onended = () => {
      source.disconnect();
      gain.disconnect();
      if (temporary?.source === source) {
        temporary = undefined;
        tell("Preview finished. Keep it in this tab or change a note.");
        refresh();
      }
    };
    source.start(at);
    temporary = { source, gain };
    tell(candidate.origin + " · listen for the gold notes. Mute stops only this preview.");
    write(
      "cue",
      cue + " · first sample +" + Math.round((onset * 1000) / song.rate) + " ms · " + leadMs + " ms to spare",
    );
  }
  async function audition() {
    const preview = draft;
    if (!preview || temporary || replyLock.checked || !preview.notes.some(Boolean)) return;
    if (!player.playing()) {
      player.seek((start() + 2) % 4);
      await player.start();
    }
    const entry = entrance(lead + 0.05);
    if (entry && preview === draft && !temporary) schedule(preview, entry);
    refresh();
  }
  function occupied() {
    return piece.reply.slice(offset(), offset() + length() * 8).some(Boolean);
  }
  /** @param {string} shape @param {string} origin */
  function propose(shape, origin) {
    const route = song.routes[length()][value("rhythm")];
    const first = offset() % 16;
    const notes = empty(length() * 8);
    let attack = 0;
    for (const [i, slot] of route.entries()) {
      const note = piece.call[first + i];
      if (!note) continue;
      const index = attack++;
      if (value("density") === "sparse" && index % 2) continue;
      const pad = song.contours[shape][note.pad][index];
      notes[slot] = { pad, shift: shift(), lag: 0 };
    }
    return { start: offset(), notes, origin };
  }
  /** @param {boolean} local */
  async function ask(local) {
    if (replyLock.checked || recording || request || occupied() || draft) return;
    if (local && proposals.hosted && !input("intent").value.trim()) {
      tell("Describe how the second part should answer your call.");
      input("intent").focus();
      return;
    }
    const entry = jam.checked ? entrance(0) : undefined;
    if (!propose("repeat", "").notes.some(Boolean)) {
      tell("That phrase leaves the answer silent. Add a call note or change the rhythm.");
      return;
    }
    const turn = new AbortController();
    request = turn;
    refresh();
    tell(local ? "Play your call while you wait. The answer will open as a preview." : "Preparing the echo.");
    try {
      let shape = "repeat";
      if (local) {
        const call = piece.call.flatMap((note, i) => (note ? [[i, note.pad]] : []));
        const body = {
          key: piece.key,
          start: start(),
          bars: length(),
          mode: value("mode"),
          register: value("register"),
          density: value("density"),
          rhythm: value("rhythm"),
          call,
          intent: input("intent").value.trim(),
        };
        const result = await proposals.send("/duet", JSON.stringify(body), turn.signal);
        if (
          typeof result?.shape !== "string" ||
          Object.keys(result).length !== 1 ||
          !Object.hasOwn(song.contours, result.shape)
        )
          throw Error();
        shape = result.shape;
      }
      if (request !== turn) return;
      const author = proposals.provider;
      draft = propose(shape, local ? author + " · " + shape : "Rule-based echo");
      const first = draft.notes.findIndex(Boolean);
      tell(draft.origin + " · audition the gold notes or edit them before keeping.");
      write(
        "cue",
        "Bar " + start() + " · written +" + Math.round((first * eighth * 1000) / song.rate) + " ms",
      );
      if (entry) schedule(draft, entry);
    } catch (error) {
      if (request === turn) tell(proposals.recovery(error) + " You can still make an echo.");
    } finally {
      if (request === turn) {
        request = undefined;
        refresh();
      }
    }
  }
  button("ask").onclick = () => {
    if (song.local) void ask(true);
  };
  button("echo").onclick = () => void ask(false);
  button("hear").onclick = () => void audition();
  button("keep").onclick = () => {
    if (!draft || replyLock.checked || temporary) return;
    const reply = piece.reply.slice();
    reply.splice(draft.start, draft.notes.length, ...draft.notes);
    withdraw("Kept in this tab. The new notes play from the next available bar.");
    accept({ ...piece, reply });
  };
  button("cancel").onclick = () => {
    withdraw("The original parts stay in place.");
    refresh();
  };
  button("clear").onclick = () => {
    withdraw();
    accept({ ...piece, reply: empty(32) });
  };
  button("undo").onclick = () => {
    if (!previous) return;
    withdraw();
    piece = previous;
    previous = undefined;
    select("key").value = piece.key;
    snap.checked = piece.snap;
    update();
    tell("Restored the previous take.");
  };
  /** @param {number} slot @param {boolean} call */
  function edit(slot, call) {
    if (recording || (call ? callLock : replyLock).checked) return;
    const note = { pad, shift: call ? 0 : shift(), lag: 0 };
    if (!call && draft && slot >= draft.start && slot < draft.start + draft.notes.length) {
      mute();
      const i = slot - draft.start;
      draft.notes[i] = draft.notes[i] ? null : note;
      draft.origin = "Edited preview";
      tell("Audition the edited notes, or discard the preview.");
      write("cue", "");
      refresh();
      return;
    }
    withdraw();
    const track = call ? "call" : "reply";
    const notes = piece[track].slice();
    notes[slot] = notes[slot] ? null : note;
    accept({ ...piece, source: call ? "" : piece.source, [track]: notes });
  }
  const bars = Array.from({ length: 4 }, (_, bar) => {
    const measure = document.createElement("div");
    measure.className = "measure";
    const title = document.createElement("strong");
    title.textContent = "Bar " + (bar + 1);
    measure.append(title);
    el("measures").append(measure);
    /** @param {boolean} call */
    function row(call) {
      const track = document.createElement("div");
      track.className = call ? "track call" : "track reply";
      const label = document.createElement("span");
      label.textContent = call ? "Call" : "Answer";
      measure.append(label, track);
      if (call && bar >= 2) {
        track.className = "call empty";
        track.textContent = "Guitar rests";
        label.className = "rest";
        return [];
      }
      return Array.from({ length: 8 }, (_, i) => {
        const key = document.createElement("button");
        key.onclick = () => edit(bar * 8 + i, call);
        track.append(key);
        return key;
      });
    }
    return { measure, call: row(true), reply: row(false) };
  });
  function range() {
    const base = value("mode") === "trade" ? 3 : 1;
    select("start").replaceChildren(new Option(String(base)), new Option(String(base + 1)));
  }
  range();
  for (const id of ["mode", "start", "bars", "register", "density", "rhythm", "call-lock", "reply-lock"]) {
    el(id).onchange = () => {
      withdraw();
      if (id === "mode") range();
      if (id === "start" && start() % 2 === 0) select("bars").value = "1";
      if (id === "bars" && length() === 2) select("start").selectedIndex = 0;
      refresh();
    };
  }
  jam.onchange = () => {
    if (request) withdraw("Jam changed. Ask again for a fresh entrance.");
    else if (temporary && !jam.checked) {
      mute();
      tell("Preview muted. The groove keeps playing.");
    }
    refresh();
  };
  input("intent").oninput = () => {
    withdraw();
    refresh();
  };
  select("phrase").onchange = () => {
    withdraw();
    accept({ ...piece, call: phrase(), source: value("phrase") });
  };
  select("key").onchange = () => {
    withdraw();
    accept({ ...piece, key: value("key") });
    player.seek(0);
    tell("Key changed. The new take starts at bar 1.");
  };
  snap.onchange = () => {
    withdraw();
    accept({ ...piece, snap: snap.checked });
  };
  const shortcut = document.querySelector(".quick-record > button");
  function refresh() {
    const taking = !!recording;
    if (shortcut instanceof HTMLButtonElement) {
      shortcut.disabled = taking;
      shortcut.title = taking ? "Finish recording before opening Free Play" : "Make music";
    }
    const source = recording ?? piece.call;
    const busy = replyLock.checked || !!request || !!draft || taking || occupied();
    for (const key of ["ask", "echo"]) button(key).disabled = busy;
    button("ask").disabled ||= !input("intent").value.trim();
    button("hear").disabled = !draft?.notes.some(Boolean) || !!temporary;
    button("keep").disabled = button("hear").disabled;
    button("cancel").disabled = !draft && !request;
    write("cancel", request ? "Cancel request" : "Discard");
    button("mute").disabled = !temporary;
    button("clear").disabled = taking || replyLock.checked || !piece.reply.some(Boolean);
    button("undo").disabled =
      taking ||
      !previous ||
      (callLock.checked &&
        (piece.call !== previous.call || piece.key !== previous.key || piece.snap !== previous.snap)) ||
      (replyLock.checked && (piece.reply !== previous.reply || piece.key !== previous.key));
    callLock.disabled = taking;
    select("key").disabled = taking || callLock.checked || replyLock.checked;
    select("phrase").value = piece.source;
    select("phrase").disabled = snap.disabled = taking || callLock.checked;
    button("record").disabled = callLock.checked;
    button("cancel-take").hidden = !taking;
    press(button("record"), taking);
    write("record", taking ? "Finish take" : "● Record two bars");
    write("scope", length() === 1 ? "Bar " + start() : "Bars " + start() + "–" + (start() + 1));
    const sourceBar = offset() % 16 === 0 ? 1 : 2;
    const from = length() === 2 ? "bars 1–2" : "bar " + sourceBar;
    write(
      "rule",
      replyLock.checked
        ? "Clear Protect answer to edit its notes."
        : occupied()
          ? "Those bars already have an answer. Pick an empty bar or clear the answer."
          : (value("mode") === "duet" ? "Play a fifth above " : "Answer ") +
            from +
            ". The reply follows the eighth-note grid.",
    );
    const lag = source.flatMap((n, i) =>
      n?.lag ? [String(i) + ": +" + Math.round((n.lag * 1000) / song.rate) + " ms"] : [],
    );
    write(
      "timing",
      taking
        ? "Recording · play with A S D F G"
        : lag.length
          ? (snap.checked ? "Aligned · original " : "Played offsets · ") + lag.join(" · ")
          : "One note per eighth · the last tap sets the pitch.",
    );
    pads.forEach((key, i) => {
      press(key, pad === i);
      key.replaceChildren(
        name(pitch({ pad: i, shift: 0, lag: 0 })),
        Object.assign(document.createElement("b"), { textContent: shortcuts[i] }),
      );
    });
    bars.forEach(({ call, reply }, bar) => {
      [call, reply].forEach((row, j) => {
        const candidate =
          j && draft && bar * 8 >= draft.start && bar * 8 < draft.start + draft.notes.length
            ? draft
            : undefined;
        const track = row[0]?.parentElement;
        if (track?.previousElementSibling) {
          track.classList.toggle("pending", !!candidate);
          track.previousElementSibling.textContent = candidate ? "Preview" : j ? "Answer" : "Call";
        }
        row.forEach((key, i) => {
          const index = bar * 8 + i;
          const note = candidate
            ? candidate.notes[index - candidate.start]
            : (j ? piece.reply : source)[index];
          const label = note ? name(pitch(note)) : "rest";
          key.textContent = note ? label : "·";
          key.disabled = taking || (j ? replyLock : callLock).checked;
          const lane = candidate ? "Preview" : j ? "Answer" : "Call";
          key.setAttribute("aria-label", lane + ", bar " + (bar + 1) + ", eighth " + i + ", " + label);
          press(key, !!note);
        });
      });
    });
    paint();
  }
  let lastStep = -1;
  function paint() {
    const position = player.position(),
      active = player.playing();
    if (recording && position.bar >= 2) {
      finishTake();
      return;
    }
    const step = active ? position.bar * 8 + position.slot : -1;
    if (step !== lastStep || !active) {
      lastStep = step;
      write("clock", "Bar " + (position.bar + 1) + " / 4");
      bars.forEach(({ measure, call, reply }, bar) => {
        const here = active && bar === position.bar;
        measure.classList.toggle("active", here);
        for (const row of [call, reply])
          row.forEach((key, i) => key.classList.toggle("now", here && i === position.slot));
      });
    }
    if (active) player.draw(paint);
  }
  window.addEventListener("pagehide", () => {
    withdraw();
    refresh();
  });
  refresh();

  offerPhrase(() => {
    if (recording) throw Error("Choose Finish take or Cancel take before sending the duet.");
    if (request) throw Error("Wait for the answer or choose Cancel request before sending the duet.");
    if (draft) throw Error("Keep the reply in this tab or discard the preview, then send the duet.");
    return player.phrase(
      "Trade phrases · bars 1–4",
      [piece.key, piece.source || "Your take", piece.snap ? "Aligned eighths" : "Played timing",
        piece.reply.some(Boolean) ? "Call and answer" : "Call and band"].join(" · "),
    );
  }, player.stop, () => barGuides("Your call", piece.call));
})();
