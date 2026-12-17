// Build this catalog with the same checkout and Python environment as the studio.
import music from "./catalog.json" with { type: "json" };

export function turnGuide(turn) {
  const drop = music.compose.drop;
  const guide = turn.route === "Auto" ? drop.guides[turn.bars] : drop.fixedGuide;
  return turn.arp ? guide + " " + drop.arpGuide : guide;
}

function requireInput(valid) {
  if (!valid) throw new TypeError("Check the musical settings and try again.");
}

function record(data) {
  return data !== null && typeof data === "object" && !Array.isArray(data);
}

function fields(data, keys) {
  requireInput(
    record(data) && Object.keys(data).length === keys.length && keys.every((k) => Object.hasOwn(data, k)),
  );
}

function integer(n, min, max) {
  return Number.isSafeInteger(n) && min <= n && n <= max;
}

function brief(text) {
  return typeof text === "string" && text.trim().length > 0 && [...text].length <= 180;
}

// The score compiler supplies the same groove names and cues as the local runner.
const rules = music.compose.song.grooveRules;
const token = new RegExp(rules.token, "g");
const exclude = new RegExp(rules.exclude);
const cue = new RegExp(rules.cue);
const after = new RegExp(rules.after);
const { arpPattern } = music.compose.drop;
const arpeggio = arpPattern && new RegExp("^" + arpPattern + "$");

function requestedGroove(brief) {
  const text = brief.toLowerCase().replaceAll("-", " ").trim().replace(/\s+/g, " ");
  const matches = [...text.matchAll(token)];
  if (matches.length !== 1 || exclude.test(text)) return;
  const [hit] = matches;
  if (cue.test(text.slice(0, hit.index)) && after.test(text.slice(hit.index + hit[0].length))) {
    return rules.names[hit[0]];
  }
}

function direction(data, replies) {
  const { song } = data;
  const section = music.compose.song;
  const drop = song?.intent === "drop" ? music.compose.drop : null;
  const studio = record(song) && Object.hasOwn(song, "tape");
  const { choices, allowed } = drop ?? (studio ? section : section.legacy);
  const { bounds, instruction } = drop ?? section;
  const hasTurn = drop && Object.hasOwn(song, "turn");
  const keys = [...Object.keys(allowed), ...Object.keys(bounds)];
  if (hasTurn) {
    keys.push("turn");
    const turnKeys = Object.keys(drop.turn);
    if (record(song.turn) && Object.hasOwn(song.turn, "arp")) {
      const { bars, arp } = song.turn;
      requireInput([2, 4].includes(bars) && typeof arp === "string" && arpeggio?.test(arp));
      turnKeys.push("arp");
    }
    fields(song.turn, turnKeys);
    for (const [key, options] of Object.entries(drop.turn)) requireInput(options.includes(song.turn[key]));
    requireInput((song.turn.bars === 1) === (song.turn.route === "Fill"));
  }
  fields(song, keys);
  for (const [key, options] of Object.entries(allowed)) requireInput(options.includes(song[key]));
  for (const [key, [min, max]] of Object.entries(bounds)) requireInput(integer(song[key], min, max));
  if (!drop) {
    const band = studio ? " " + section.studioInstruction + " Tape style: " + section.styles[song.tape] : "";
    const figure = studio && song.intent === "transition";
    const prompt = (figure ? section.figureInstruction : section.tasks[song.intent] + " " + instruction) + band;
    const temperature = figure ? music.compose.drop.temperature : 0;
    const offered = figure ? section.figure : choices;
    const groove = studio && requestedGroove(data.brief);
    if (!groove) return (choose) => choose(prompt, data, offered, temperature);

    // The musician owns this field. Only validated model choices fill the others.
    const { groove: _, ...remaining } = offered;
    const fixed = prompt + " The player sets the groove to " + groove + ". Return only the remaining fields.";
    return async (choose) => ({ groove, ...(await choose(fixed, data, remaining, temperature)) });
  }

  // Use the player's written voicings and the actual free eighths. A musician
  // who muted drums can still ask for a phrase over the remaining voices.
  const shift = allowed.tonic.indexOf(song.tonic) - drop.written;
  const bars = drop.bars[song.mode][song.harmony].map((bar) => bar.map((n) => n + shift));
  const evidence = { ...data, replySteps: replies[song.reply], bars };
  const transition = choices.transition.filter((name) => song.drums || !section.drumTurns.includes(name));
  const route = song.turn?.route === "Auto" ? { route: Object.keys(drop.roles[song.turn.bars]) } : {};
  const prompt = hasTurn ? instruction + " " + turnGuide(song.turn) : instruction;
  return (choose) => choose(prompt, evidence, { ...choices, transition, ...route }, drop.temperature);
}

function compose(data) {
  const section = record(data) && Object.hasOwn(data, "song");
  fields(data, section ? ["brief", "palette", "call", "song"] : ["brief", "palette", "call"]);
  const { call, palette } = data;
  requireInput(music.compose.palettes.includes(palette));
  requireInput(brief(data.brief) && !/[\p{C}\p{Z}]/u.test(data.brief.replaceAll(" ", "")));
  requireInput(Array.isArray(call) && integer(call.length, 1, 7));
  let mask = 0,
    last = -1;
  for (const slot of call) {
    requireInput(integer(slot, last + 1, 7));
    mask |= 1 << slot;
    last = slot;
  }
  const replies = music.compose.replies[mask - 1];
  if (section) return direction(data, replies);
  const evidence = { ...data, replies };
  const instruction =
    "Arrange eight bars for this brief and fixed palette. The call uses zero-based eighths. " +
    "Choose a reply using its listed gaps, a harmony (Sunrise bright, Undertow minor, " +
    "Turnaround jazzy), an arpeggio direction and a drum groove.";
  return async (choose) => ({ ...(await choose(instruction, evidence, music.compose.choices)), palette });
}

function duet(data) {
  fields(data, ["key", "mode", "register", "density", "rhythm", "start", "bars", "call", "intent"]);
  const { mode, start, bars, call } = data;
  requireInput(music.duet.keys.includes(data.key) && ["trade", "duet"].includes(mode));
  requireInput(["low", "middle", "high"].includes(data.register));
  requireInput(["same", "sparse"].includes(data.density) && ["echo", "late"].includes(data.rhythm));
  const first = mode === "trade" ? 3 : 1;
  requireInput(integer(bars, 1, 2) && integer(start, first, first + 2 - bars));
  requireInput(brief(data.intent) && Array.isArray(call) && integer(call.length, 1, 16));
  let last = -1;
  for (const note of call) {
    requireInput(Array.isArray(note) && note.length === 2);
    requireInput(integer(note[0], last + 1, 15) && integer(note[1], 0, music.duet.pads - 1));
    last = note[0];
  }
  const instruction =
    "Choose a reply shape for the [eighth, pad] pairs. Repeat copies the pads. " +
    "Mirror maps pad n to 4 minus n. Rise and fall shift each successive note " +
    "one more pad up or down, wrapping at the edges.";
  return async (choose) => choose(instruction, data, { shape: music.duet.shapes });
}

function arrange(data) {
  fields(data, ["direction", "intent", "start", "end", "parts", "chords", "reference", "locks"]);
  const { direction, start, end, parts, chords, reference, locks } = data;
  const { forms } = music.arrange;
  requireInput(typeof direction === "string" && Object.hasOwn(forms, direction));
  requireInput(typeof data.intent === "string" && brief(data.intent.trim()));
  requireInput(integer(start, 1, 8) && integer(end, start, 8));
  for (const names of [parts, locks]) {
    requireInput(Array.isArray(names) && new Set(names).size === names.length);
    requireInput(names.every((name) => music.arrange.parts.includes(name)));
  }
  requireInput(parts.length && parts.every((part) => !locks.includes(part)));
  requireInput(
    Array.isArray(chords) && chords.length === 8 && chords.every((c) => music.arrange.chords.includes(c)),
  );
  requireInput(
    reference === "" || (music.arrange.references.includes(reference) && parts.includes("Answer")),
  );
  const instruction =
    "Plan four two-bar sections A to D at 120 bpm in 4/4. A starts at bar 1. " +
    "Select groove (warm), lift (driving), space (sparse) or drift (softest) per section. " +
    "The editor applies only requested bars and parts. A reference fixes the answer rhythm.";
  return async (choose) => {
    const chosen = await choose(instruction, data, forms[direction]);
    return Object.keys(forms[direction]).map((section) => chosen[section]);
  };
}

function voicing(data) {
  fields(data, ["scope", "revision", "pin", "chord", "register", "sources"]);
  const { first, figure, sources, chords, scope } = music.voicing;
  requireInput(
    data.scope === scope &&
      data.pin === "score-cloud/v1" &&
      integer(data.revision, 0, Number.MAX_SAFE_INTEGER),
  );
  requireInput(typeof data.chord === "string" && Object.hasOwn(chords, data.chord));
  requireInput(["close", "leap"].includes(data.register) && record(data.sources));
  // Present approved paths in the score's order. Reject the whole request if one digest is stale.
  const allowed = Object.keys(sources).filter(
    (id) => Object.hasOwn(data.sources, id) && data.sources[id] === sources[id].digest,
  );
  requireInput(allowed.length > 0 && allowed.length === Object.keys(data.sources).length);
  const choices = Object.fromEntries(allowed.map((id) => [id, sources[id].path]));
  const evidence = { first, figure, second: chords[data.chord][data.register], choices };
  const instruction =
    "Choose a related arpeggio. Favor a rise to the highest position, then descend. " +
    "Each row lists zero-based indices into the second chord, one per eighth.";
  return async (choose) => choose(instruction, evidence, { source: allowed });
}

const elapsed = (start) => Math.max(0, Math.round(performance.now() - start));

function compare(data) {
  fields(data, ["omit"]);
  requireInput(typeof data.omit === "boolean");
  const { roles, original, clip } = music.compare.passes[Number(data.omit)];
  return async (choose) => {
    const started = performance.now();
    const takes = [],
      clips = [clip];
    for (const { role, instruction, evidence, target, sources } of roles) {
      const at = performance.now();
      const { source_bar: chosen } = await choose(instruction, evidence, { source_bar: sources });
      requireInput(sources.includes(chosen));
      const source = music.compare.sources[chosen];
      const played = source.slots;
      clips.push(source.clip);
      takes.push({
        role,
        sources,
        chosen,
        target,
        proposed: played,
        played,
        extra: played.filter((slot) => !target.includes(slot)),
        missing: target.filter((slot) => !played.includes(slot)),
        ms: elapsed(at),
      });
    }
    return { route: "hosted model", original, clips, takes, total: elapsed(started) };
  };
}

export const routes = new Map([
  ["/compose", compose],
  ["/duet", duet],
  ["/arrange", arrange],
  ["/voicing", voicing],
  ["/compare", compare],
]);

// Admit the complete request before spending a model call. The caller checks every model field.
export function plan(path, data) {
  const build = routes.get(path);
  requireInput(build);
  return build(structuredClone(data));
}
