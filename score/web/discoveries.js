// Each badge belongs to the open mix. Its sound never enters a song or an AI request.
/** @param {()=>AudioContext} audio */
function soundBadges(audio) {
  const motifs = {
    gap: ["Last seat", "Seven taps left room for one answer.", [72, 79]],
    stairs: ["Spiral stairs", "Your chord took the stairs.", [60, 64, 67, 72]],
    cross: ["Side streets", "Bass and drums took different routes.", [55, 67, 62]],
    mode: ["New light", "Same rhythm, fresh harmony.", [69, 67, 64, 60]],
  };
  const byId = (/** @type {string} */ id) => /** @type {HTMLElement} */ (document.getElementById(id));
  const list = byId("badge-list");
  const note = byId("badge-note");
  const automatic = /** @type {HTMLInputElement} */ (byId("chimes"));
  const found = new Set();
  let serial = 0;
  /** @type {GainNode|undefined} */
  let bus;
  function silence() {
    serial++;
    bus?.disconnect();
    bus = undefined;
  }
  window.addEventListener("pagehide", silence);
  document.addEventListener("visibilitychange", () => { if (document.hidden) silence(); });
  document.addEventListener("score-play", silence);
  document.addEventListener("score-stop", silence);
  /** @param {number[]} notes */
  async function ring(notes) {
    silence();
    const request = serial;
    try {
      const ctx = audio();
      await resumeStudioAudio(ctx);
      if (serial !== request || document.hidden) return;
      bus = ctx.createGain();
      bus.connect(studioSound.output(ctx));
      const start = ctx.currentTime + .01;
      for (const [i, pitch] of notes.entries()) {
        const at = start + .088 * i;
        const tone = ctx.createOscillator();
        const env = ctx.createGain();
        tone.frequency.value = 440 * 2 ** ((pitch - 69) / 12);
        env.gain.setValueAtTime(0, at);
        env.gain.linearRampToValueAtTime(.045, at + .009);
        env.gain.exponentialRampToValueAtTime(.0001, at + .27);
        tone.connect(env).connect(bus);
        tone.start(at);
        tone.stop(at + .28);
      }
    } catch {
      if (serial === request) note.textContent = "Tap a badge to try its sound again.";
    }
  }
  /** @param {keyof motifs} key */
  function collect(key) {
    if (found.has(key)) return;
    found.add(key);
    const [name, story, notes] = /** @type {[string,string,number[]]} */ (motifs[key]);
    const badge = document.createElement("button");
    badge.type = "button";
    badge.textContent = "▶ " + name;
    badge.onclick = () => {
      note.textContent = story;
      void ring(notes);
    };
    list.append(badge);
    note.textContent = story;
    byId("badge-count").textContent = "· " + found.size + " · " + name;
    if (automatic.checked) void ring(notes);
  }
  return collect;
}
