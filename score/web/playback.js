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
