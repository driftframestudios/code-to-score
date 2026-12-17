// A link can set musical values. Brief text, model use and playback stay with their owner.
const studioLink = (() => {
  const keys = ["call", "palette", "direction", "harmony", "groove", "bassline", "reply", "camera", "display", "mute", "callFx", "answerFx", "callLead", "answerLead", "tonic", "mode", "pulse", "fill", "arp"];
  /** @param {URLSearchParams} input */
  function music(input) {
    const clean = new URLSearchParams();
    for (const key of keys) {
      const items = input.getAll(key);
      if (items.length === 1 && /^[a-zA-Z0-9-]{1,24}$/.test(items[0])) clean.set(key, items[0]);
    }
    return clean;
  }
  /** @param {URLSearchParams} selection */
  function replace(selection) {
    // File URLs can restrict history changes. The room link still carries the music.
    if (location.protocol === "file:") return;
    const url = new URL(location.href);
    url.search = selection.toString();
    if (url.href !== location.href) {
      try {
        history.replaceState(history.state, "", url);
      } catch {
        /* The browser may throttle very rapid edits. The full-view link stays current. */
      }
    }
  }
  return { music, replace };
})();

/** @param {number} tone */
function recordTone(tone) {
  const colors = ["", "#95cfff", "#ffca48", "#b59aff", "#c8ec61", "#ff714b", "#ffb690", "#95cfff", "#ffaabe", "#fff"];
  const record = /** @type {HTMLElement|null} */ (document.querySelector(".quick-record > button"));
  if (!record) return;
  if (colors[tone]) record.style.setProperty("--tone", colors[tone]);
  else record.style.removeProperty("--tone");
  record.classList.toggle("sounding", !!colors[tone]);
}
