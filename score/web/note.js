/** @typedef {string|null} Cell */
/** @typedef {{call:Cell[],answer:Cell[],steps:number}} Passage */
/** @typedef {{motif:string, copy:string|null, op:string, option:string, pins:Record<number,{note:Cell, origin:Cell}>, changes:Record<string,number>}} Plan */
/** @typedef {{call:string, value:number, key:string}} NoteChoice */
/** @typedef {{edits:Record<string,NoteChoice[]>,suggestions:Record<number,Record<string,number>>,handlers:Record<string,{code:string,span:string}>}} NoteLibrary */
/** @typedef {{node:string, id:string, lane:number, step:number, revision:number, op:string, source:string, current:NoteChoice}} Trace */
/** @typedef {{revision:number, text:string, start:number, end:number, linked:boolean}} NoteDraft */

/** Resolve generated notes before editing. An occurrence follows its lane and
 * motif slot when Sequence moves to Parallel. A pinned pad owns its bar slot.
 * @param {Plan} plan @param {Passage} passage @param {Set<number>} pinned @param {NoteLibrary} library @param {number} revision
 */
function traceNotes(plan, passage, pinned, library, revision) {
  /** @type {Trace[]} */
  const notes = [];
  /** @param {Cell[]} track @param {number} lane */
  function expand(track, lane) {
    return track.map((source, step) => {
      if (!source) return null;
      const pin = lane && pinned.has(step);
      const slot = step % 8;
      const motif = lane && plan.copy ? plan.copy : plan.motif;
      const node = pin ? "pin." + step : lane && plan.op === "heapq" ? "snare." + slot : motif + "." + slot;
      const id = (lane ? "answer/" : "guitar/") + node;
      const choices = library.edits[source];
      const current =
        choices.find((item) => item.value === plan.changes[id]) ??
        choices.find((item) => item.key === source);
      if (!current) throw new Error("Rebuild Pattern studio with the original note included.");
      const op = pin ? "Pinned pad" : plan.op ? plan.op + " · " + plan.option : "Motif";
      notes.push({ node, id, lane, step, revision, op, source, current });
      return current.key;
    });
  }
  const played = { ...passage, call: expand(passage.call, 0), answer: expand(passage.answer, 1) };
  return { notes, played };
}

/** Match one Python-generated call. Preserve spaces inside words and numbers.
 * @param {NoteChoice[]} choices @param {string} code
 */
function parseNote(choices, code) {
  if (code.length > 96 || /[^a-zA-Z0-9_(),=+ \t-]/.test(code)) return;
  const normalized = code
    .trim()
    .replace(/[ \t]*([(),=])[ \t]*/g, "$1")
    .replace(/=\+(?=\d)/, "=");
  return choices.find((c) => c.call.replaceAll(" ", "") === normalized);
}

/** @param {Score & NoteLibrary} library
 * @param {HTMLElement[][]} pads
 * @param {(changes:Record<string,number>)=>void} preview
 */
function noteEditor(library, pads, preview) {
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  const editor = /** @type {HTMLTextAreaElement} */ (el("call"));
  const dial = /** @type {HTMLInputElement} */ (el("interval"));
  const linked = /** @type {HTMLInputElement} */ (el("linked"));
  const apply = /** @type {HTMLButtonElement} */ (el("preview"));
  /** @type {Map<string,NoteDraft>} */
  const drafts = new Map();
  /** @type {Trace[]} */
  let notes = [];
  /** @type {Trace} */
  let selected;
  let detached = false,
    open = false;

  function rememberCursor() {
    const pending = drafts.get(selected?.id);
    if (pending) {
      pending.start = editor.selectionStart;
      pending.end = editor.selectionEnd;
    }
  }
  /** @param {Trace} note */
  const voice = (note) => (note.lane ? "Answer" : "Guitar");
  /** @param {Trace} note */
  const choices = (note) => library.edits[note.source];
  function related() {
    return detached ? [selected] : notes.filter((n) => n.node === selected.node);
  }
  function targets() {
    return linked.checked ? related() : [selected];
  }
  function stale() {
    return (drafts.get(selected.id)?.revision ?? selected.revision) !== selected.revision;
  }
  function snare() {
    return selected.source === "echo" || selected.source === "dry";
  }

  // A request points to a precomputed shift. The musician's draft remains editable.
  const audition = /** @type {HTMLButtonElement} */ (el("audition-note"));
  /** @type {{name:string, target:Trace, text:string, linked:boolean} | undefined} */
  let offer;
  const requests = Object.keys(library.suggestions[0]).map((name) => {
    const button = document.createElement("button");
    button.textContent = name;
    button.onclick = () => {
      offer = { name, target: selected, text: editor.value, linked: linked.checked };
      inspect();
    };
    el("requests").append(button);
    return { name, button };
  });

  /** @param {Trace} note */
  const occurrence = (note) =>
    voice(note) + " · bar " + (1 + Math.floor(note.step / 8)) + ", eighth " + (note.step % 8);

  /** @param {NoteChoice|undefined} draft */
  function suggest(draft) {
    el("arranger").hidden = snare();
    const options = draft && !snare() ? library.suggestions[draft.value] : {};
    if (offer && (offer.target !== selected || offer.text !== editor.value ||
        offer.linked !== linked.checked || !open || !Object.hasOwn(options, offer.name))) {
      offer = undefined;
    }
    for (const { name, button } of requests) {
      button.disabled = !Object.hasOwn(options, name);
      button.setAttribute("aria-pressed", String(offer?.name === name));
    }
    el("request-help").textContent = draft
      ? "From MIDI " + draft.key.split("-")[1] + " in the Python call. Stay within an octave of the source."
      : "Review the Python call to request an interval.";
    el("offer").hidden = !offer;
    audition.disabled = true;
    el("offer-notes").textContent = "";
    if (!offer) return;
    const value = options[offer.name];
    const group = targets();
    const held = related().find((n) => !group.includes(n)) ??
      notes.find((n) => n.lane === selected.lane && n !== selected && n.source.includes("-"));
    const lines = [];
    for (const note of group) {
      const next = choices(note).find((c) => c.value === value);
      if (!next) return;
      lines.push(occurrence(note), next.call + " → " + next.key.split("-")[1]);
    }
    if (held) lines.push(occurrence(held) + " stays at " + held.current.key.split("-")[1] + ".");
    audition.disabled = group.every((note) => note.current.value === value);
    if (audition.disabled) lines.push("These pitches already match the score.");
    el("offer-notes").textContent = lines.join("\n");
    return value;
  }

  // A control and the text field both propose an existing table entry.
  // Neither mutates the patch until the musician requests a preview.
  function inspect() {
    const choice = parseNote(choices(selected), editor.value);
    const pending = drafts.get(selected.id);
    const expired = stale();
    const valid = !!choice && !expired;
    suggest(valid ? choice : undefined);
    const group = targets();
    for (const n of notes) {
      pads[n.lane][n.step].classList.toggle("linked", open && n !== selected && group.includes(n));
    }
    editor.setAttribute("aria-invalid", String(!choice));
    dial.disabled = linked.disabled = expired;
    dial.value = String(choice?.value ?? selected.current.value);
    dial.setAttribute(
      "aria-valuetext",
      snare() ? (dial.value === "1" ? "Echo on" : "Echo off") : dial.value + " semitones",
    );
    el("delta").textContent = !choice
      ? "…"
      : snare()
        ? choice.key
        : (choice.value > 0 ? "+" : "") + choice.value;
    el("restore").hidden = !pending;
    apply.disabled = !valid || group.every((n) => n.current.value === choice.value);
    const message = el("effect");
    if (expired) {
      message.textContent = "The score changed after this draft. Reset the call to review the current note.";
    } else if (!choice) {
      message.textContent =
        "The playable notes stay the same. Edit only " +
        (snare() ? "True or False." : "the semitones value from −12 to 12.");
    } else {
      message.textContent = group
        .map((n) => {
          const result = choices(n).find((c) => c.value === choice.value);
          const before = n.current.key;
          const after = result?.key.split("-").at(-1);
          return (
            voice(n) +
            " · " +
            before.replace("-", " MIDI ") +
            (result && before !== result.key ? " → " + after : "")
          );
        })
        .join("   /   ");
    }
  }
  function edit() {
    offer = undefined;
    const previous = drafts.get(selected.id);
    drafts.set(selected.id, {
      revision: previous?.revision ?? selected.revision,
      text: editor.value,
      linked: linked.checked,
      start: editor.selectionStart,
      end: editor.selectionEnd,
    });
    inspect();
  }
  editor.oninput = linked.onchange = edit;
  editor.onblur = rememberCursor;
  dial.oninput = () => {
    const option = choices(selected).find((item) => item.value === Number(dial.value));
    if (option) {
      editor.value = option.call;
      editor.setSelectionRange(option.call.lastIndexOf("=") + 1, option.call.length - 1);
      edit();
    }
  };
  /** @param {number} value */
  function auditionShift(value) {
    const changes = Object.fromEntries(targets().map((n) => [n.id, value]));
    drafts.delete(selected.id);
    preview(changes);
    el("effect").textContent += " · Preview ready. Keep accepts it. Undo restores the previous take.";
  }
  apply.onclick = () => {
    const choice = parseNote(choices(selected), editor.value);
    if (stale() || !choice || apply.disabled) return;
    auditionShift(choice.value);
  };
  audition.onclick = () => {
    const value = suggest(stale() ? undefined : parseNote(choices(selected), editor.value));
    if (value === undefined || audition.disabled) return;
    auditionShift(value);
    el("return").focus({ preventScroll: true });
  };
  el("restore").onclick = () => {
    offer = undefined;
    drafts.delete(selected.id);
    show(selected);
    editor.focus();
  };
  el("return").onclick = () => {
    const pad = pads[selected.lane][selected.step];
    pad.focus();
    pad.scrollIntoView({ block: "nearest" });
  };
  /** @param {Trace} note @param {boolean} [returning] */
  function show(note, returning = false) {
    selected = note;
    const pending = drafts.get(note.id);
    editor.value = pending?.text ?? note.current.call;

    linked.checked = related().length > 1 && !!pending?.linked;
    el("scope").hidden = related().length < 2;
    dial.min = String(choices(note)[0].value);
    dial.max = String(choices(note).at(-1)?.value);
    el("parameter").textContent = snare() ? "Echo · off / on" : "Semitones";
    el("location").textContent = occurrence(note);
    const operation = snare() ? "snare" : "transpose";
    const handler = library.handlers[operation];
    el("import").textContent = "from score.note import " + operation;
    el("origin").textContent = note.op + " → " + note.id + " → " + note.source.replace("-", " MIDI ");
    el("lines").textContent = "See the Python for this note edit · " + handler.span;
    el("handler").textContent = handler.code;
    const eighth = library.bars[0].edges[1] / library.rate;
    el("version").textContent =
      "Revision " + note.revision + " · step " + note.step + " · " + (note.step * eighth).toFixed(2) + " s";
    el("trace-panel").hidden = !open;
    el("trace").setAttribute("aria-pressed", String(open));
    el("writing").hidden = open;
    for (const [lane, row] of pads.entries())
      row.forEach((pad, step) => {
        const here = open && lane === note.lane && step === note.step;
        pad.classList.remove("linked");
        pad.setAttribute("aria-current", String(here));
        const rest = !pad.classList.contains("full");
        /** @type {HTMLButtonElement} */ (pad).disabled = rest && (open || !lane);
        if (lane && !open) pad.setAttribute("aria-pressed", String(pad.classList.contains("pinned")));
        else pad.removeAttribute("aria-pressed");
      });
    const instruction = open
      ? "Select a note. Try a local suggestion, move the slider or edit the Python, then preview."
      : "Choose Trace notes for local suggestions. Tap an answer pad to pin a sound. Tap again with the same sound to release it.";
    el("how").textContent =
      (notes.some((n) => n.source === "echo" || n.source === "dry")
        ? "D = dry snare. E = snare with echo. "
        : "Numbers show MIDI pitches. ") + instruction;
    inspect();
    if (pending && open && returning) {
      editor.focus({ preventScroll: true });
      editor.setSelectionRange(pending.start, pending.end);
    }
  }
  el("trace").onclick = () => {
    open = !open;
    show(selected, true);
  };

  return {
    /** @param {number} lane @param {number} step */
    choose(lane, step) {
      if (!open && lane) return false;
      const found = notes.find((n) => n.lane === lane && n.step === step);
      if (found) {
        open = true;
        show(found, true);
        el("trace-panel").scrollIntoView({ block: "nearest" });
      }
      return true;
    },
    /** @param {Trace[]} current @param {boolean} copy */
    refresh(current, copy) {
      notes = current;
      detached = copy;
      show(notes.find((n) => n.id === selected?.id) ?? notes[0]);
    },
  };
}
