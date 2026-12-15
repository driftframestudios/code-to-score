// A one-bar performance uses the same effect renderer as Arrangement. The
// clock plays the altered buffer once and keeps the written loop intact.
/** @param {GalleryScore & {directions:SongOptions,drumTurns:string[]}} song
 * @param {(take:Take)=>LoopPart} part */
function liveTurn(song, part) {
  const sample = samplesFor(song);
  // Arrangement orders its tracks as hook, chords, bass, drums and reply.
  const lanes = [3, 0, 1, 2, 4];
  /** @param {string} name @param {number} seed */
  function make(name, seed) {
    // A lab audition starts clean. A live turn carries its previous bar's tails.
    /** @param {AudioBuffer} dry @param {LoopPart} current @param {LoopPart} [prior] */
    function apply(dry, current, prior) {
      const { length, sampleRate } = dry;
      const parts = lanes.map((lane) => {
        if (lane === 2 && !current.stems[lane].length) return null;
        const buffer = new AudioBuffer({ length, sampleRate, numberOfChannels: 2 });
        const left = buffer.getChannelData(0), right = buffer.getChannelData(1);
        for (const [index, source] of [prior, current].entries()) {
          if (!source) continue;
          const offset = index ? 0 : -length;
          for (const [at, key, l, r] of source.stems[lane]) {
            const wave = sample(key);
            const start = at + offset, end = Math.min(wave.length, length - start);
            for (let i = Math.max(0, -start); i < end; i++) {
              left[start + i] += l * wave[i];
              right[start + i] += r * wave[i];
            }
          }
        }
        return buffer;
      });
      const wet = songExit(parts, {bar: dry.duration, bars: 1, chords: [], call: []}, name, seed, sample);
      // Smooth both seams against the ordinary buffer, including release tails.
      const result = new AudioBuffer({ length, sampleRate, numberOfChannels: 2 });
      for (let channel = 0; channel < 2; channel++) {
        const original = dry.getChannelData(channel);
        const out = result.getChannelData(channel);
        const tracks = wet.flatMap(x => x ? [x.getChannelData(channel)] : []);
        for (let i = 0; i < length; i++) {
          let sum = 0;
          for (const track of tracks) sum += track[i];
          const fade = Math.min(1, i / 480, (length - i - 1) / 480);
          out[i] = original[i] + (Math.tanh(sum * song.drive) - original[i]) * fade;
        }
      }
      return result;
    }
    /** @param {AudioBuffer} dry @param {Take} previous @param {Take} take */
    function render(dry, previous, take) {
      return apply(dry, part(take), previous.original ? undefined : part(previous));
    }
    return {name, render, apply};
  }
  /** @param {string} name @param {string} mute */
  function needsDrums(name, mute) {
    return mute[2] === "1" && song.drumTurns.includes(name);
  }
  return {make, needsDrums};
}

/** @param {ReturnType<typeof transport>} deck
 * @param {GalleryScore & {directions:SongOptions}} song
 * @param {ReturnType<typeof liveTurn>} turns
 * @param {()=>Promise<void>} play
 * @param {()=>{brief:string,palette:string,call:number[]}} modelRequest
 * @param {()=>LoopSettings} settings */
function mountPerformance(deck, song, turns, play, modelRequest, settings) {
  const get = (/** @type {string} */ id) => /** @type {HTMLElement} */ (document.getElementById("turn-" + id));
  const message = (/** @type {string} */ text) => { get("status").textContent = text; };
  const again = /** @type {HTMLButtonElement} */ (get("again"));
  /** @type {Map<string,HTMLButtonElement>} */
  const pads = new Map();
  const seed = () => crypto.getRandomValues(new Uint16Array(1))[0];
  /** @type {ReturnType<typeof turns.make>|undefined} */
  let last;
  /** @type {AbortController|undefined} */
  let pending;
  let serial = 0, before = "";
  let waiting = false;
  function cancel() {
    serial++;
    if (waiting) {
      waiting = false;
      message("Turn canceled. Choose a pad to play again.");
    }
    if (pending) {
      pending.abort();
      pending = undefined;
      get("cancel").hidden = true;
      get("ask").hidden = false;
      message("Request canceled. Choose a pad to play a turn.");
    }
  }
  /** @param {ReturnType<typeof turns.make>} effect @param {string} [owner] */
  async function trigger(effect, owner = "") {
    cancel();
    const ticket = serial;
    last = effect;
    again.disabled = false;
    again.textContent = "Repeat " + effect.name;
    if (!deck.playing()) {
      message("Starting the band…");
      waiting = true;
      await play();
    }
    if (ticket !== serial) return;
    waiting = false;
    if (!deck.playing()) return message("Press Play to start the band, then repeat the turn.");
    if (!deck.cueOnce(effect)) return message("Start another pass to hear the turn.");
    paint(deck.position().slot);
    message((owner ? owner + " chose " : "") + effect.name + " · queued for the next available bar.");
  }
  again.disabled = true;
  again.onclick = () => { if (last) void trigger(last); };
  for (const name of song.directions.transition) {
    const pad = document.createElement("button");
    pad.textContent = name;
    pad.onclick = () => void trigger(turns.make(name, seed()));
    pads.set(name, pad);
    get("pads").append(pad);
  }

  // The explicit request uses Arrangement's bounded transition contract.
  // Only its validated effect name can select a local renderer.
  get("ai").hidden = !song.local;
  get("ask").textContent = proposals.hosted ? "Ask Cloudflare AI for a drop" : "Ask local AI for a drop";
  get("cancel").onclick = cancel;
  get("ask").onclick = async () => {
    if (settings().mute === "11111") return message("Turn on a track in the loop mixer before asking for a drop.");
    const input = modelRequest();
    if (!input.brief) return message("Describe the music above, then ask for a drop.");
    document.dispatchEvent(new Event("score-request"));
    const token = pending = new AbortController();
    const variation = seed();
    const groove = /** @type {HTMLSelectElement} */ (document.getElementById("groove")).value;
    const style = song.directions.groove.includes(groove) ? groove : "Original";
    const section = {intent:"transition", style, bars:8, bpm:120, meter:"4/4", seed:variation};
    get("cancel").hidden = false;
    get("ask").hidden = true;
    message("Choosing a drop for your description and rhythm…");
    const deadline = setTimeout(() => token.abort(), 20000);
    try {
      const decision = await proposals.send("/compose", JSON.stringify({...input, song:section}), token.signal);
      if (token !== pending) return;
      if (token.signal.aborted || !songBook.validDecision(decision, song.directions)) throw Error();
      if (turns.needsDrums(decision.transition, settings().mute)) {
        return message(decision.transition + " uses drums. Turn on Drums or try Air, Echo or Rewind.");
      }
      const effect = turns.make(decision.transition, variation);
      if (deck.playing()) void trigger(effect, proposals.provider);
      else {
        // A model reply can arrive after the browser's gesture window.
        last = effect;
        again.disabled = false;
        again.textContent = "Play " + effect.name;
        message(proposals.provider + " chose " + effect.name + ". Press Play " + effect.name + " to hear it.");
      }
    } catch (error) {
      if (pending === token) message(proposals.recovery(error) + " Choose a pad to play a turn.");
    } finally {
      clearTimeout(deadline);
      if (pending === token) {
        pending = undefined;
        get("cancel").hidden = true;
        get("ask").hidden = false;
      }
    }
  };
  document.addEventListener("score-request", cancel);
  document.addEventListener("score-edit", cancel);
  window.addEventListener("pagehide", cancel);
  document.addEventListener("visibilitychange", () => { if (document.hidden) cancel(); });

  /** @param {number} slot */
  function paint(slot) {
    const {sounding, next, armed} = deck.effects();
    const cue = sounding || next || armed;
    const flare = get("flare");
    const active = sounding?.name || "";
    const queued = (armed || next)?.name || "";
    const current = active + "/" + queued;
    if (before !== current) {
      if (before && !pending) {
        if (queued) message(queued + " · queued for the next available bar.");
        else if (active) message(active + " · playing one bar.");
        else message(deck.playing() ? "Back to the loop." : "The turn has stopped. Tap a pad to play again.");
      }
      before = current;
    }
    flare.hidden = !cue;
    for (const [name, button] of pads) {
      button.classList.toggle("sounding", name === active);
      button.classList.toggle("queued", name === queued);
    }
    if (!cue) return;
    const beat = Math.floor(slot / 2);
    flare.dataset.beat = String(beat);
    flare.classList.toggle("burst", !!sounding);
    const tag = flare.querySelector("b");
    if (tag) tag.textContent = active || (armed ? "Queued" : String(4 - beat));
  }
  document.getElementById("repeat-pass")?.addEventListener("change", () => paint(deck.position().slot));
  return {paint, cancel};
}
