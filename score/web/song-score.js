// A song is an ordered list of references. A clip contains musical values only.
// Keep selections, request tokens, private briefs and decoded audio outside snapshots.
/**
 * @typedef {{key:string,bankUrl:string,workerUrl:string,title:string,style:string,accent:string,bpm:number,meter:string,bar:number,bars:number,focus?:number,
 *   sections:{name:string,bar:number,n:number,tip:string}[],chords:ColorShape["chords"],instruments:string[],waveform?:number[][]}} SongTape
 * @typedef {Pick<ColorPlan,"groove"|"lead"|"contour"|"transition"|"accent"|"color">} SongDecision
 * @typedef {{[k in keyof SongDecision]:string[]}} SongOptions
 * @typedef {{degrees:string,bars:number,lead:string}} SongFigure
 * @typedef {SongDecision & {a:string,b:string,c:string,d:string,length:number}} FigureDecision
 * @typedef {SongOptions & {a:string[],b:string[],c:string[],d:string[],length:number[]}} FigureOptions
 * @typedef {{name:string,section:number,bars:number,loop:string,call:number[],muted:string,voice:string,
 *   changes:ColorPlan[],figure?:SongFigure,pickupSeed:number,transition:string,accent:string}} SongClip
 * @typedef {{gain:number,pan:number,mute:boolean}} SongLevel
 * @typedef {{version:1,tape:string,bpm:number,order:number[],clips:Record<number,SongClip>,levels:SongLevel[]}} SongProject
 */
const songBook = (() => {
  const tracks = ["Hook", "Chords", "Bass", "Drums", "Reply"];
  const scopes = ["All", "Backing", "Drums", "Reply"];
  const voices = ["silk", "hollow", "ember", "acid"];
  const limit = 32;
  /** @param {number} n @param {number} min @param {number} max */
  const between = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;
  /** @param {unknown} obj @param {string[]} names */
  const exact = (obj, names) =>
    !!obj &&
    typeof obj === "object" &&
    !Array.isArray(obj) &&
    Object.keys(obj).length === names.length &&
    names.every((n) => Object.hasOwn(obj, n));
  /** @template {string} K
   * @param {unknown} value @param {Record<K,string[]>} choices @returns {value is Record<K,string>} */
  function validDecision(value, choices) {
    const keys = /** @type {K[]} */ (Object.keys(choices));
    return exact(value, keys) && keys.every((k) => choices[k].includes(/** @type {Record<K,string>} */ (value)[k]));
  }
  /** @param {unknown} value @param {FigureOptions} choices @returns {value is FigureDecision} */
  function validFigure(value, choices) {
    if (!exact(value, Object.keys(choices))) return false;
    const { length, ...rest } = /** @type {FigureDecision} */ (value);
    const { length: spans, ...options } = choices;
    return spans.includes(length) && validDecision(rest, options);
  }
  /** @param {string} name @param {number} section @param {number} bars @param {number[]} call @param {string} [loop] @returns {SongClip} */
  function clip(name, section, bars, call, loop = "") {
    return {
      name,
      section,
      bars,
      call: [...call],
      loop,
      muted: "00000",
      voice: "silk",
      changes: [],
      pickupSeed: 0,
      transition: "Straight",
      accent: "none",
    };
  }
  /** @param {SongTape} tape @param {number[]} call @param {string} [loop] @returns {SongProject} */
  function start(tape, call, loop) {
    const clips = loop
      ? [clip("Call", 0, 4, call, loop), clip("Return", 0, 8, call, loop)]
      : tape.sections.map((s, i) => clip(s.name, i, s.n, call));
    // Saved files address sections by ID. New projects play them in score order.
    const order = clips.map((_, i) => i);
    if (!loop) order.sort((a, b) => tape.sections[a].bar - tape.sections[b].bar);
    return {
      version: 1,
      tape: tape.key,
      bpm: loop ? 120 : tape.bpm,
      order,
      clips: Object.fromEntries(clips.entries()),
      levels: tracks.map(() => ({ gain: 100, pan: 0, mute: false })),
    };
  }
  const groups = /** @type {Record<string,number[]>} */ ({
    All: [1, 2, 3, 4],
    Backing: [1, 2, 3],
    Drums: [3],
    Reply: [4],
  });
  const lanes = (/** @type {string} */ scope) => groups[scope];
  // Keep at most one active writer for each lane. A new kit can replace the
  // drums under a kept harmony while an earlier reply retains its own seed.
  /** @param {SongClip} part @param {ColorPlan} plan @param {number[]} call */
  function layer(part, plan, call) {
    const { scope } = plan;
    if (!part.loop && (scope === "All" || scope === "Reply")) part.call = [...call];
    const occupied = new Set(lanes(scope));
    const prior = part.changes
      .slice()
      .reverse()
      .filter((p) => {
        const written = lanes(p.scope);
        const keep = written.some((lane) => !occupied.has(lane));
        written.forEach((lane) => occupied.add(lane));
        return keep;
      });
    part.changes = [...prior.reverse(), { ...plan }];
  }
  // Pick the latest writer of the track being edited. A newer drum take
  // can have its own seed and lead settings while an older reply still plays.
  /** @param {SongClip} part @param {string} scope */
  function writer(part, scope) {
    const track = scope === "Drums" ? 3 : scope === "Backing" ? 1 : 4;
    return part.changes.findLast((change) => lanes(change.scope).includes(track));
  }
  // Resolve each clip before layering. Later backing edits leave a kept reply intact.
  // The provider's color stays on the plan so Explore can use its original pitches.
  /** @param {SongClip} part @param {ColorPlan} plan @param {string} style @returns {ColorPlan} */
  function harmony(part, plan, style) {
    const { fit, ...original } = plan;
    if ((style !== "close" && style !== "passing") || !lanes(plan.scope).includes(4)) return original;
    const band = writer(part, "Backing");
    const target = plan.scope === "Reply" && band && !band.fit ? band.color : "written";
    return { ...original, fit: { style, target } };
  }
  /** @param {SongProject} project @param {number} index @param {SongClip} next */
  function insert(project, index, next) {
    let id = 0;
    while (Object.hasOwn(project.clips, id)) id++;
    project.order.splice(index, 0, id);
    project.clips[id] = next;
  }
  /** @param {SongProject} project @param {number} index */
  const at = (project, index) => project.clips[project.order[index]];
  /** @param {SongProject} project @param {number} end */
  const edge = (project, end) =>
    project.order.slice(0, end).reduce((sum, id) => sum + project.clips[id].bars, 0);
  /** @param {SongTape} tape */
  const range = (tape) => [Math.max(50, Math.ceil(tape.bpm / 2)), Math.min(200, tape.bpm * 2)];
  const maxBytes = 256 * 1024;
  class SongFileError extends Error {}

  // JSON.parse checks the grammar, but keeps only the last duplicate key
  // and can round a fractional number to an integer. Inspect the original
  // tokens before trusting the resulting object. Skip quoted values intact.
  /** @param {string} text */
  function checkTokens(text) {
    /** @type {Set<string>[]} */
    const objects = [];
    const tokens = /"(?:[^"\\]|\\.)*"(\s*:)?|[{}]|-?[0-9][0-9.eE+-]*/g;
    for (const [token, colon] of text.matchAll(tokens)) {
      if (token === "{") {
        // The deepest object path is song → clips → clip → change → fit.
        if (objects.length === 5) throw new SongFileError("Compare the file with the example in the song-file guide.");
        objects.push(new Set());
      } else if (token === "}") objects.pop();
      else if (colon) {
        const key = JSON.parse(token.slice(0, -colon.length));
        const fields = objects[objects.length - 1];
        if (fields.has(key)) throw new SongFileError("Use each field name once per object.");
        fields.add(key);
      } else if (!token.startsWith('"') && /[.eE]/.test(token)) {
        throw new SongFileError("Write whole numbers using digits, such as 120 for the tempo.");
      }
    }
  }
  /** @param {string} text @param {SongTape[]} tapes @param {SongOptions} choices @param {FreePlaySource} source */
  function parse(text, tapes, choices, source) {
    function invalid() {
      return new SongFileError("Check the sections, mixer and tape settings against the song guide.");
    }
    const song = /** @type {SongProject} */ (JSON.parse(text));
    if (!exact(song, ["version", "tape", "bpm", "order", "clips", "levels"])) throw invalid();
    if (song.version !== 1) throw new SongFileError("Open a version 1 file created with Download song JSON.");
    const tape = tapes.find((t) => t.key === song.tape);
    if (
      !tape ||
      !between(song.bpm, range(tape)[0], range(tape)[1]) ||
      !Array.isArray(song.order) ||
      !between(song.order.length, 1, limit) ||
      song.order.some((n) => !between(n, 0, 65535)) ||
      !exact(song.clips, [...new Set(song.order.map(String))]) ||
      !Array.isArray(song.levels) ||
      song.levels.length !== tracks.length ||
      song.levels.some(
        (l) =>
          !exact(l, ["gain", "pan", "mute"]) ||
          !between(l.gain, 0, 125) ||
          !between(l.pan, -100, 100) ||
          typeof l.mute !== "boolean",
      )
    )
      throw invalid();
    const fields = [...Object.keys(choices), "scope", "seed", "echo"];
    const fitted = [...fields, "fit"];
    const base = Object.keys(clip("", 0, 0, []));
    for (const part of Object.values(song.clips)) {
      if (!exact(part, base)) {
        if (!exact(part, [...base, "figure"])) throw invalid();
        const line = part.figure;
        if (!line || !exact(line, ["degrees", "bars", "lead"]) ||
            typeof line.degrees !== "string" || !/^[1-8]{4}$/.test(line.degrees) ||
            ![1, 2, 4].includes(line.bars) || !choices.lead.includes(line.lead) ||
            !songDrop.styles.includes(part.transition)) throw invalid();
      }
      if (
        typeof part.name !== "string" ||
        !part.name.trim() ||
        part.name.length > 36 ||
        /[\p{C}]/u.test(part.name) ||
        !between(part.section, 0, tape.sections.length - 1) ||
        !between(part.bars, 1, 16) ||
        typeof part.loop !== "string" ||
        (part.loop && !source.validate(part.loop)) ||
        typeof part.muted !== "string" ||
        !/^[01]{5}$/.test(part.muted) ||
        !between(part.pickupSeed, 0, 65535) ||
        !voices.includes(part.voice) ||
        !["Straight", ...choices.transition].includes(part.transition) ||
        !choices.accent.includes(part.accent) ||
        !Array.isArray(part.call) ||
        !between(part.call.length, 1, 7) ||
        part.call.some((n, i, a) => !between(n, 0, 7) || (i > 0 && n <= a[i - 1]))
      )
        throw invalid();
      if (part.loop && new URLSearchParams(part.loop).get("call") !== part.call.join("")) throw invalid();
      if (!Array.isArray(part.changes) || part.changes.length > 3) throw invalid();
      for (const change of part.changes) {
        if (!exact(change, fields) && !exact(change, fitted)) throw invalid();
        const { scope, seed, echo, fit, ...pick } = change;
        if (
          fit !== undefined &&
          (!exact(fit, ["style", "target"]) ||
            !["passing", "close"].includes(fit.style) ||
            !["All", "Reply"].includes(scope) ||
            (fit.target !== "written" && (scope !== "Reply" || !choices.color.includes(fit.target))))
        )
          throw invalid();
        if (
          !validDecision(
            pick.transition === "Straight" ? { ...pick, transition: choices.transition[0] } : pick,
            choices,
          ) ||
          !scopes.includes(scope) ||
          !between(seed, 0, 65535) ||
          !between(echo, 0, 100)
        )
          throw invalid();
      }
    }
    // Check the original spelling only after the song fits the musical limits.
    checkTokens(text);
    return song;
  }
  // Only a fully validated score can reach the editor. A new choice, an
  // edit or leaving the page retires both success and failure from old reads.
  /**
   * @param {SongTape[]} tapes @param {SongOptions} choices @param {FreePlaySource} source
   * @param {(song: SongProject) => void} open @param {(message: string) => void} notice
   */
  function importer(tapes, choices, source, open, notice) {
    let revision = 0;
    function cancel() {
      revision++;
    }
    /** @param {Blob} file */
    async function load(file) {
      const ticket = ++revision;
      let song;
      try {
        if (file.size > maxBytes) throw new SongFileError("Choose a song file up to 256 KiB.");
        const bytes = await file.arrayBuffer();
        if (ticket !== revision) return;
        const text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
        song = parse(text, tapes, choices, source);
      } catch (error) {
        if (ticket !== revision) return;
        const detail =
          error instanceof SongFileError ? error.message : "Choose a Code to Score song file in UTF-8 JSON.";
        notice("Your song is unchanged. " + detail);
        return;
      }
      open(song);
    }
    return { cancel, load };
  }
  /** @param {SongDecision} decision @param {SongOptions} choices @param {number} seed */
  function variations(decision, choices, seed) {
    return [0, 1, 2].map((i) => {
      const pick = { ...decision };
      for (const key of /** @type {(keyof SongDecision)[]} */ (Object.keys(pick))) {
        const list = choices[key];
        const stride = key === "groove" ? 4 : key === "transition" && list.length % 3 !== 0 ? 3 : 1;
        pick[key] = list[(list.indexOf(pick[key]) + stride * i) % list.length];
      }
      return { ...pick, seed: (seed + 193 * i) % 65536, scope: "All", echo: [24, 6, 55][i] };
    });
  }
  // The pickup begins one conducting beat before the entrance.
  const guard = 0.09;
  /** @param {number} bpm @param {number} seconds */
  const fits = (bpm, seconds) => seconds >= 60 / bpm + guard;
  return {
    harmony,
    writer,
    lanes,
    layer,
    tracks,
    scopes,
    voices,
    limit,
    start,
    clip,
    insert,
    at,
    edge,
    importer,
    range,
    variations,
    validDecision,
    validFigure,
    guard,
    fits,
  };
})();
