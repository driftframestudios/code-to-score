(() => {
  /** @param {string} id */
  const get = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @param {string} id */
  const button = (id) => /** @type {HTMLButtonElement} */ (get(id));
  /** @param {string} id @param {string} text */
  function write(id, text) {
    if (get(id).textContent !== text) get(id).textContent = text;
  }
  /** @type {Score & {step: number, echoes: Hit[][]}} */
  const song = JSON.parse(get("data").textContent ?? "");
  const step = song.step;
  const max = step * (song.echoes.length - 1);
  const field = /** @type {HTMLInputElement} */ (get("exact"));
  const dial = get("dial");
  const dialog = /** @type {HTMLDialogElement} */ (document.querySelector("dialog"));
  field.max = String(max);
  field.step = String(step);
  dial.setAttribute("aria-valuemax", String(max));

  /** @typedef {Patch & { ms: number }} Setting */
  /** @typedef {{ kept: Setting; draft: Setting; undo?: Setting }} Tape */
  /** @param {Pattern} rhythm @param {number} ms @returns {Setting} */
  function setting(rhythm, ms) {
    return { ...rhythm, attack: 0, level: 0, ms, echoes: song.echoes[ms / step] };
  }
  /** @type {Tape[]} */
  const tapes = song.patterns.map((pattern) => {
    const kept = setting(pattern, 0);
    return { kept, draft: kept };
  });
  let selected = 0;
  let tape = tapes[0];
  let monitor = "draft";
  let audition = tape.draft;
  const player = transport(
    song,
    (bar) => ({ bar, patch: audition, solo: false, dry: false }),
    // Each cassette occupies two consecutive bars. Both neighbors are its other bar.
    (bar) => bar ^ 1,
    (running, message) => {
      document.body.classList.toggle("running", running);
      write("play", running ? "Ⅱ Pause" : message && message !== PASS_COMPLETE ? "▶ Resume" : "▶ Play");
      write("notice", message || (running ? "Edits enter on the next available bar." : "Playback paused."));
      player.draw(paint);
    },
  );
  button("play").onclick = () => (player.playing() ? player.stop("Playback paused.") : void player.start());

  /** @param {Patch} patch */
  function literal(patch) {
    return "(" + patch.plucks.join(", ") + (patch.plucks.length === 1 ? "," : "") + ")";
  }
  /** @param {Patch} a @param {Patch} b */
  const same = (a, b) => a.echoes === b.echoes && literal(a) === literal(b);
  /** @param {Patch} patch */
  const summary = (patch) => literal(patch) + " · " + /** @type {Setting} */ (patch).ms + " ms";

  const shelf = song.form.map(([bar, title], index) => {
    const key = document.createElement("button");
    key.className = "cassette";
    const name = document.createElement("strong");
    const reel = document.createElement("i");
    const label = document.createElement("span");
    name.textContent = title;
    label.textContent = "Bars " + bar + "–" + (bar + 1);
    reel.setAttribute("aria-hidden", "true");
    key.append(name, reel, label);
    key.onclick = () => {
      if (selected === index) return;
      release();
      selected = index;
      tape = tapes[index];
      monitor = "draft";
      audition = tape.draft;
      player.seek(index * 2);
      update();
    };
    get("tapes").append(key);
    return key;
  });

  const pads = song.bars[0].edges.slice(0, -1).map((_, slot) => {
    const fixed = document.createElement("span");
    fixed.textContent = String(slot);
    fixed.setAttribute("role", "img");
    get("guitar").append(fixed);
    const pad = document.createElement("button");
    pad.textContent = String(slot);
    pad.setAttribute("aria-label", "Glass step " + slot);
    pad.onclick = () => {
      const slots = new Set(tape.draft.plucks);
      if (!slots.delete(slot)) slots.add(slot);
      edit(setting({ ...tape.draft, plucks: [...slots].sort((a, b) => a - b) }, tape.draft.ms));
    };
    get("glass").append(pad);
    return { fixed, pad };
  });

  function paint() {
    const { bar, slot, take } = player.position();
    const playing = player.playing();
    const number = song.form[selected][0] + (bar % 2);
    write("position", "Bar " + number + " · " + song.bars[bar].name);
    write("activity", playing ? "Playing" : "Paused");
    write("sounding", summary(take.patch) + (same(take.patch, audition) ? "" : " → queued"));
    pads.forEach(({ fixed, pad }, i) => {
      fixed.classList.toggle("now", playing && i === slot);
      pad.classList.toggle("now", playing && i === slot);
    });
    if (playing) player.draw(paint);
  }

  // The dial and field change the same draft. The monitor chooses which snapshot
  // the transport should schedule. Only Keep and Undo replace the accepted take.
  function update() {
    const { draft, kept, undo } = tape;
    const changed = !same(draft, kept);
    const [bar] = song.form[selected];
    write("range", "Bars " + bar + "–" + (bar + 1));
    shelf.forEach((key, i) => key.setAttribute("aria-pressed", String(i === selected)));
    pads.forEach(({ fixed, pad }, i) => {
      const hit = draft.guitar.includes(i);
      fixed.classList.toggle("hit", hit);
      fixed.setAttribute("aria-label", "Step " + i + (hit ? " guitar" : " rest"));
      pad.setAttribute("aria-pressed", String(draft.plucks.includes(i)));
    });
    write("literal", literal(draft));
    write("milliseconds", String(draft.ms));
    write("kept", summary(kept));
    write("change", changed ? "Draft · kept " + kept.ms + " ms" : "Draft · matches kept");
    field.value = String(draft.ms);
    write("hint", "Drag up or down. Zero removes the repeats.");
    dial.style.setProperty("--angle", -135 + (draft.ms * 270) / max + "deg");
    dial.setAttribute("aria-valuenow", field.value);
    dial.setAttribute("aria-valuetext", field.value + " milliseconds");
    button("minus").disabled = draft.ms === 0;
    button("plus").disabled = draft.ms === max;
    button("keep").disabled = !changed || monitor !== "draft";
    button("cancel").disabled = !changed;
    button("undo").disabled = changed || !undo;
    for (const id of ["draft", "plain", "saved"]) {
      button(id).setAttribute("aria-pressed", String(id === monitor));
    }
    audition = monitor === "plain" ? setting(draft, 0) : monitor === "saved" ? kept : draft;
    player.revise();
    paint();
  }
  /** @param {Setting} next */
  function edit(next) {
    tape.draft = next;
    monitor = "draft";
    update();
  }
  for (const id of ["draft", "plain", "saved"]) {
    button(id).onclick = () => {
      monitor = id;
      update();
    };
  }
  button("keep").onclick = () => {
    tape.undo = tape.kept;
    tape.kept = tape.draft;
    update();
    write("notice", "Kept on this tape until you reload the page.");
  };
  button("cancel").onclick = () => edit(tape.kept);
  button("undo").onclick = () => {
    if (!tape.undo) return;
    tape.kept = tape.undo;
    tape.undo = undefined;
    edit(tape.kept);
  };

  /** @param {number} value */
  const turn = (value) => edit(setting(tape.draft, Math.max(0, Math.min(max, value))));
  // Browsers can accept a near multiple of step. The delay bank needs an exact row.
  function hasDelay() {
    const ms = field.valueAsNumber;
    return field.validity.valid && Number.isInteger(ms) && ms >= 0 && ms <= max
      && ms % step === 0 && song.echoes[ms / step] !== undefined;
  }
  field.oninput = () => {
    if (hasDelay()) turn(field.valueAsNumber);
    else {
      write("hint", "Use 0–" + max + " ms in steps of " + step + ".");
      button("keep").disabled = true;
    }
  };
  field.onblur = () => {
    if (!hasDelay()) {
      update();
      write("hint", "Restored " + tape.draft.ms + " ms. Use steps of " + step + " from 0 to " + max + ".");
    }
  };
  button("minus").onclick = () => turn(tape.draft.ms - step);
  button("plus").onclick = () => turn(tape.draft.ms + step);
  dial.onkeydown = (event) => {
    const ms = tape.draft.ms;
    const target = new Map([
      ["ArrowUp", ms + step], ["ArrowRight", ms + step],
      ["ArrowDown", ms - step], ["ArrowLeft", ms - step],
      ["PageUp", ms + 10 * step], ["PageDown", ms - 10 * step],
      ["Home", 0], ["End", max],
    ]).get(event.key);
    if (target === undefined) return;
    event.preventDefault();
    turn(target);
  };
  /** @type {{ id:number, y:number, start:Setting } | undefined} */
  let drag;
  function release() {
    if (drag && dial.hasPointerCapture(drag.id)) dial.releasePointerCapture(drag.id);
    drag = undefined;
  }
  dial.onpointerdown = (event) => {
    if (drag || !event.isPrimary || event.button !== 0) return;
    dial.focus();
    dial.setPointerCapture(event.pointerId);
    drag = { id: event.pointerId, y: event.clientY, start: tape.draft };
  };
  dial.onpointermove = (event) => {
    if (drag?.id === event.pointerId) turn(drag.start.ms + Math.round(drag.y - event.clientY) * step);
  };
  dial.onlostpointercapture = dial.onpointerup = (event) => {
    if (drag?.id === event.pointerId) release();
  };
  dial.onpointercancel = (event) => {
    if (drag?.id !== event.pointerId) return;
    edit(drag.start);
    release();
  };

  // Move the mounted editor itself. Its keyboard and pointer handlers stay single.
  button("expand").onclick = () => {
    release();
    button("expand").hidden = true;
    get("expanded").append(get("effects"));
    dialog.append(button("play"));
    dialog.showModal();
    dial.focus();
  };
  button("close").onclick = () => dialog.close();
  dialog.onclose = () => {
    release();
    get("home").append(get("effects"));
    get("position").parentElement?.insertBefore(button("play"), document.querySelector(".meter"));
    button("expand").hidden = false;
    button("expand").focus();
  };
  window.addEventListener("pagehide", release);
  update();

  offerPhrase(() => player.phrase(
    "Studio rack · " + song.form[selected][1],
    monitor + " · " + summary(audition),
    selected * 2, 2,
  ), player.stop, () => patternGuides(song, audition).reverse());
})();
