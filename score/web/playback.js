// iOS can treat Web Audio as ambient sound and mute it with the ringer.
// Request media playback on the musician's first gesture, before opening the device.
/** @param {AudioContextOptions} [options] */
function studioAudioContext(options) {
  try {
    const session = /** @type {Navigator & {audioSession?: {type: string}}} */ (navigator).audioSession;
    if (session && session.type === "auto") session.type = "playback";
  } catch {
    // Some embedded browsers expose the session but restrict changes.
  }
  return new AudioContext(options);
}

class AudioStartTimeout extends Error {
  constructor() {
    super("Audio hasn’t started. Check the sound output and audio permissions, then try again.");
  }
}

// Some browsers hold resume() open while the output device is unavailable.
// Start it in the gesture. Only the caller still holding the play request can schedule.
/** @param {AudioContext} context */
async function resumeStudioAudio(context) {
  const opening = context.resume();
  let timer = 0;
  const deadline = new Promise((_, reject) => {
    timer = window.setTimeout(() => reject(new AudioStartTimeout()), 6000);
  });
  try {
    await Promise.race([opening, deadline]);
  } finally {
    clearTimeout(timer);
  }
}

// Firefox can finish navigating before close() settles. In that case the
// departing document has already released its audio context.
/** @param {AudioContext | undefined} context */
function closeStudioAudio(context) {
  if (!context || context.state === "closed") return;
  void context.close().catch((error) => {
    if (error?.name !== "InvalidStateError") throw error;
  });
}

// Mute the final output. Transport, exported audio and per-track settings keep
// their own state. Every live audio context gets one bus on its first note.
const studioSound = (() => {
  const control = document.getElementById("studio-sound");
  const switches = new Set([control]);
  const record = document.querySelector(".quick-record > button");
  const menu = document.getElementById("record-menu");
  menu?.addEventListener("toggle", () => {
    if (menu.matches(":popover-open")) menu.scrollTop = 0;
  });
  const storageKey = "code-to-score:quiet";
  const origin = location.protocol === "file:" ? "*" : location.origin;
  const query = new URLSearchParams(location.search);
  const framed = window !== parent && (query.has("embed") || query.get("room") === "1");
  /** @type {Map<BaseAudioContext,GainNode>} */
  const buses = new Map();
  /** @type {Map<HTMLMediaElement,boolean>} */
  const players = new Map();
  let quiet = false;

  /** @param {BaseAudioContext} context */
  function output(context) {
    if (!control || !(context instanceof AudioContext)) return context.destination;
    let master = buses.get(context);
    if (!master) {
      master = context.createGain();
      master.gain.value = quiet ? 0 : 1;
      master.connect(context.destination);
      buses.set(context, master);
      context.addEventListener("statechange", () => {
        if (context.state === "closed") buses.delete(context);
      });
    }
    return master;
  }

  /** @param {HTMLMediaElement} player @param {boolean} muted */
  function trackMute(player, muted) {
    players.set(player, muted);
    player.muted = quiet || muted;
  }

  /** @param {HTMLAudioElement} player */
  function media(player) {
    trackMute(player, player.muted);
    // Native controls may also change mute on the optional film soundtrack.
    player.addEventListener("volumechange", () => {
      if (!quiet) players.set(player, player.muted);
      else if (!player.muted) player.muted = true;
    });
    return player;
  }

  function syncRoom() {
    const frame = document.querySelector("iframe#instrument, #mix-room iframe");
    if (frame instanceof HTMLIFrameElement)
      frame.contentWindow?.postMessage({kind: "studio-sound", quiet}, origin);
  }

  /** @param {boolean} muted */
  function apply(muted) {
    quiet = muted;
    for (const control of switches) {
      if (!control) continue;
      control.setAttribute("aria-checked", String(!quiet));
      const state = control.querySelector("b");
      if (state) state.textContent = quiet ? "Off" : "On";
    }
    record?.classList.toggle("quiet", quiet);
    record?.setAttribute("aria-label", quiet ? "Make music · studio sound off" : "Make music");
    for (const [context, master] of buses) {
      const gain = master.gain;
      // Fade in the audio clock domain so a mute mid-note avoids clicks.
      if (context.state !== "closed") {
        const now = context.currentTime;
        const start = gain.value;
        gain.cancelScheduledValues(now);
        gain.setValueAtTime(start, now);
        gain.linearRampToValueAtTime(quiet ? 0 : 1, now + 0.012);
      }
    }
    for (const [player, local] of players) player.muted = quiet || local;
    if (!framed) syncRoom();
  }

  function restore() {
    try {
      apply(sessionStorage.getItem(storageKey) === "1");
    } catch {
      apply(quiet); // The downloadable studio also works with storage disabled.
    }
  }

  if (control) {
    if (framed) {
      // Wait for our host's choice before the first sound in an embedded room.
      apply(true);
      window.addEventListener("message", (event) => {
        if (event.source !== parent || (origin !== "*" && event.origin !== origin)) return;
        if (event.data?.kind === "studio-sound" && typeof event.data.quiet === "boolean") apply(event.data.quiet);
      });
      parent.postMessage({kind: "studio-sound-ready"}, origin);
    } else {
      window.addEventListener("message", (event) => {
        if (event.data?.kind !== "studio-sound-ready" || (origin !== "*" && event.origin !== origin)) return;
        const frame = document.querySelector("iframe#instrument, #mix-room iframe");
        if (frame instanceof HTMLIFrameElement && event.source === frame.contentWindow) syncRoom();
      });
      control.onclick = () => {
        apply(!quiet);
        try {
          if (quiet) sessionStorage.setItem(storageKey, "1");
          else sessionStorage.removeItem(storageKey);
        } catch { /* The current room still has its own mute. */ }
      };
      restore();
      window.addEventListener("pageshow", (event) => { if (event.persisted) restore(); });
    }
  }
  // The instrument's record is inert while its Free Play dialog is open.
  function dialogControl() {
    if (!control) return null;
    const copy = /** @type {HTMLButtonElement} */ (control.cloneNode(true));
    copy.removeAttribute("id");
    copy.onclick = control.onclick;
    switches.add(copy);
    return copy;
  }
  return { output, media, trackMute, dialogControl };
})();
