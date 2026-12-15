// The same snapshot feeds playback, trial comparisons and saved song clips.
/**
 * @typedef {{harmony:string,direction:string,groove:string,reply:string}} LoopChoices
 * @typedef {LoopChoices & {palette:string}} LoopPlan
 * @typedef {{hits:Hit[], call:(number|null)[], answer:(number|null)[], chord:string, stems:Hit[][]}} LoopPart
 * @typedef {{call:number[], bassline:string, mute:string, camera:string, display:string,
 *   callFx:string, answerFx:string, callLead:string, answerLead:string, tonic:string, mode:string} & LoopPlan} LoopSettings
 * @typedef {{gallery:Record<string,string[]>, gestures:Record<string,[string,...[number,number,number,string][]]>,
 *   modes:Record<string,Record<string,{root:number,notes:number[],quality:string}>>,
 *   tonics:string[], rooms:Record<string,string>, families:Record<string,string>,
 *   palettes:string[], local:boolean, replies:Record<string,number[][]>,
 *   choices:Record<keyof LoopChoices,string[]>,synthesize?:(key:string)=>Float32Array} & Score} GalleryScore
 * @typedef {{read:()=>LoopSettings & {parts:LoopPart[],author:string,brief:string},
 *   song:GalleryScore,bank:()=>Promise<void>,pause:()=>void,play:()=>void,audio:()=>AudioContext,
 *   valid:(result:unknown)=>result is LoopPlan,request:()=>{brief:string,palette:string,call:number[]},
 *   setCall:(taps:number[])=>boolean,apply:(plan:LoopChoices,origin:string,bass?:string)=>void,
 *   preview:(plan:LoopChoices,bass?:string)=>LoopPart,setPlan:(plan:LoopChoices,palette:string,origin:string)=>void,
 *   encode:()=>string,validate:(encoded:string)=>boolean,
 *   loopParts:(encoded:string)=>LoopPart[]}} FreePlaySource
 */

/** @param {GalleryScore} song */
function galleryControls(song) {
  const full = !!document.querySelector(".quick-record");
  const element = (/** @type {string} */ id) => /** @type {HTMLElement} */ (document.getElementById(id));
  const field = (/** @type {string} */ id) => /** @type {HTMLSelectElement} */ (element(id));
  for (const key of song.tonics) field("tonic").add(new Option(key.replace("s", "♯"), key));
  for (const mode of Object.keys(song.modes)) field("mode").add(new Option(mode, mode));
  if (full) {
    const rooms = element("gallery-rooms");
    rooms.hidden = false;
    rooms.querySelector("summary")?.append(" · " + Object.keys(song.rooms).length);
    for (const [id, title] of Object.entries(song.rooms)) {
      const link = document.createElement("a");
      link.textContent = title;
      link.href = studioPage(id + ".html");
      link.target = "_blank";
      link.rel = "noopener";
      element("room-list").append(link);
    }
  }
  /** @param {string} role @param {()=>void} change */
  function panel(role, change) {
    const label = role === "call" ? "Call" : "Answer";
    const controls = element(role + "-gesture");
    /** @param {string} id @param {string} title */
    function picker(id, title) {
      const wrap = document.createElement("label");
      wrap.textContent = title;
      const select = document.createElement("select");
      select.id = role + "-" + id;
      select.setAttribute("aria-label", label + " " + title.toLowerCase());
      select.onchange = change;
      wrap.append(select);
      controls.append(wrap);
      return select;
    }
    const voice = picker("lead", "Voice");
    const gesture = picker("fx", "Play style");
    const room = document.createElement("a");
    if (full) {
      room.target = "_blank";
      room.rel = "noopener";
      controls.append(room);
    }
    return {
      voice,
      gesture,
      /** @param {string} view */
      show(view, effect = "", sound = "") {
        const [id, suggested, ...styles] = song.gallery[view] || [];
        voice.replaceChildren(new Option("Lead sound", ""));
        for (const name of song.palettes) voice.add(new Option(name, name));
        if (song.palettes.includes(sound)) voice.value = sound;
        gesture.replaceChildren(new Option(styles.length ? "Single notes" : "Follow reply", ""));
        for (const fx of styles) gesture.add(new Option(song.gestures[fx][0], fx));
        gesture.disabled = !styles.length;
        gesture.value = styles.includes(effect) ? effect : "";
        room.hidden = !id;
        if (id) {
          room.textContent = "Open " + song.rooms[id] + " ↗";
          room.href = studioPage(id + ".html");
          if (suggested) voice.options[song.palettes.indexOf(suggested) + 1].text += " · suggested";
        }
      },
    };
  }
  return { panel, field };
}

// Keep original notes bit-identical. Other keys use nearby samples and a new pad
// built from the four selected pitches, so changing modes retunes the backing.
/** @param {GalleryScore} song */
function transposeBank(song) {
  const read = samplesFor(song);
  const roots = Object.entries(song.modes.Original);
  const pitches = Array.from(new Set(roots.flatMap(([, v]) => v.notes)));
  /** @param {string} key */
  return (key) => {
    const [name, ...parts] = key.split("-");
    const midi = Number(parts[0]);
    if (name === "pad") {
      const notes = parts.map(Number);
      const wave = new Float32Array(song.rate * 2.25);
      let total = 0,
        peak = 0;
      const speeds = notes.map((n) => 2 * Math.PI * 440 * 2 ** ((n - 81) / 12));
      for (let i = 0; i < wave.length; i++) {
        const t = i / song.rate;
        let x = 0;
        const drift = 0.16 * Math.sin(2 * Math.PI * 0.31 * t);
        for (const w of speeds) {
          const phase = w * t + drift;
          x += Math.sin(phase) + 0.2 * Math.sin(2 * phase) + 0.09 * Math.sin(3 * phase);
        }
        x *= Math.min(1, t / 0.24, (2.25 - t) / 0.26);
        wave[i] = x;
        if (i < song.rate / 4) total += x * x;
        peak = Math.max(peak, Math.abs(x));
      }
      const scale = Math.min(0.24 / Math.sqrt(total / (song.rate / 4)), 0.97 / peak);
      return wave.map((x) => x * scale);
    }
    const bass = name === "bass";
    const pool = bass ? roots.map(([, v]) => v.root) : pitches;
    const near = pool.reduce((a, b) => (Math.abs(midi - a) < Math.abs(midi - b) ? a : b));
    if (!Number.isFinite(midi) || !(bass || song.palettes.includes(name)))
      throw Error("Check the voice and pitch.");
    const suffix = bass ? roots.find(([, v]) => v.root === near)?.[0] : near;
    const source = read(name + "-" + suffix);
    const step = 2 ** ((midi - near) / 12);
    const out = new Float32Array(Math.ceil((source.length - 1) / step));
    for (let i = 0; i < out.length; i++) {
      const at = i * step,
        j = Math.floor(at);
      out[i] = source[j] + (source[j + 1] - source[j]) * (at - j);
    }
    return out;
  };
}
