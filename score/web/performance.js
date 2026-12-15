// A one-bar performance uses the same effect renderer as Arrangement. The
// clock plays the altered buffer once and keeps the written loop intact.
/** @param {GalleryScore & {directions:SongOptions,drumTurns:string[],pickups:PickupBank}} song
 * @param {(take:Take,offset?:number)=>LoopPart} part */
function liveTurn(song, part) {
  const sample = samplesFor(song);
  const perform = songDrop.instrument(song.pickups, sample);
  /** @type {WeakMap<Take,{events:ReturnType<typeof songDrop.phrase>,target:string,notes:(number|null)[]}>} */
  const lines = new WeakMap();
  // Arrangement orders its tracks as hook, chords, bass, drums and reply.
  const lanes = [3, 0, 1, 2, 4];
  /** @param {string} name @param {number} seed @param {DropPlan} [plan] */
  function make(name, seed, plan) {
    // A lab audition starts clean. A live turn carries its previous bar's tails.
    /** @param {AudioBuffer} dry @param {LoopPart} current @param {LoopPart} [prior] @param {Take} [take] */
    function apply(dry, current, prior, take) {
      const { length, sampleRate } = dry;
      const parts = lanes.map((lane) => {
        if ((plan && lane === 4) || (lane === 2 && !current.stems[lane].length)) return null;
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
      // Manual pads and lab comparisons keep their recorded effect. A new
      // phrase takes the Answer lane for this bar, leaving the mix untouched.
      if (plan && take) {
        const answer = new AudioBuffer({ length, sampleRate, numberOfChannels: 2 });
        const next = part(take, 1);
        const events = perform(answer, plan, seed, current, next);
        const notes = Array(8).fill(null);
        for (const {at, pitch} of events) notes[Math.floor(at / 2)] ??= pitch;
        lines.set(take, { events, target: next.chord, notes });
        wet[4] = answer;
      }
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
      return apply(dry, part(take), previous.original ? undefined : part(previous), take);
    }
    /** @param {Take} take */
    function accepts(take) {
      const { stems } = part(take);
      return !plan || (!!stems[4].length && (!!stems[2].length || !song.drumTurns.includes(name)));
    }
    const label = plan ? [name, plan.lead, plan.articulation, plan.rhythm].join(" · ") : name;
    return {name, render, apply, accepts, plan, label};
  }
  /** @param {string} name @param {string} mute */
  function needsDrums(name, mute) {
    return mute[2] === "1" && song.drumTurns.includes(name);
  }
  return {make, needsDrums, lines};
}

/** @param {ReturnType<typeof transport>} deck
 * @param {GalleryScore & {directions:SongOptions, dropChoices:DropOptions}} song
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
  /** @param {AbortController | undefined} token */
  function requestState(token) {
    pending = token;
    get("cancel").hidden = !token;
    get("ask").hidden = !!token;
  }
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
      requestState(undefined);
      message("Request canceled. Choose a pad to play a turn.");
    }
  }
  /** @param {ReturnType<typeof turns.make>} effect @param {string} [owner] */
  async function trigger(effect, owner = "") {
    cancel();
    if (effect.plan && settings().mute[4] === "1") return message("Turn on Hear answer to play the AI phrase.");
    if (effect.plan && turns.needsDrums(effect.name, settings().mute))
      return message("Turn on Drums to repeat this drop, or ask for a new one.");
    const ticket = serial;
    if (!effect.plan) get("phrase").hidden = true;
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
    message((owner ? owner + " wrote " : "") + effect.label + " · queued for the next available bar.");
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

  // A fresh request writes a relative phrase. Repeat keeps its seed and
  // performs it against the next playable chord, including after an edit.
  get("ai").hidden = !song.local;
  get("ask").textContent = proposals.hosted ? "Ask Cloudflare AI for a drop" : "Ask local AI for a drop";
  get("cancel").onclick = cancel;
  get("ask").onclick = async () => {
    const { groove, tonic, mode, harmony, direction, reply, mute } = settings();
    if (mute[4] === "1") return message("Turn on Hear answer to hear an AI drop.");
    const input = modelRequest();
    if (!input.brief) return message("Describe the music above, then ask for a drop.");
    document.dispatchEvent(new Event("score-request"));
    const token = new AbortController();
    requestState(token);
    const variation = seed();
    const section = {
      intent: "drop", style: groove, bars: 8, bpm: 120, meter: "4/4", seed: variation,
      tonic, mode, harmony, direction, reply, drums: mute[2] === "0",
    };
    message("Writing a phrase over your chords…");
    const deadline = setTimeout(() => token.abort(), 20000);
    try {
      const decision = await proposals.send("/compose", JSON.stringify({...input, song:section}), token.signal, "drop");
      if (token !== pending) return;
      if (token.signal.aborted || !songBook.validDecision(decision, song.dropChoices)) throw Error();
      if (turns.needsDrums(decision.transition, settings().mute)) {
        return message(decision.transition + " uses drums. Turn on Drums or try Air, Echo or Rewind.");
      }
      const effect = turns.make(decision.transition, variation, decision);
      requestState(undefined);
      const accent = decision.accent === "harbor" ? "Harbor brass" : decision.accent === "glass" ? "Reverse glass" : "Wood";
      get("phrase").textContent = effect.label + (decision.accent === "none" ? "" : " · " + accent);
      get("phrase").hidden = false;
      if (deck.playing()) void trigger(effect, proposals.provider);
      else {
        // A model reply can arrive after the browser's gesture window.
        last = effect;
        again.disabled = false;
        again.textContent = "Play " + effect.name;
        message(proposals.provider + " wrote " + effect.label + ". Press Play " + effect.name + " to hear it.");
      }
    } catch (error) {
      if (pending === token) message(proposals.recovery(error) + " Choose a pad to play a turn.");
    } finally {
      clearTimeout(deadline);
      if (pending === token) requestState(undefined);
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
    const { take, progress } = deck.position();
    const line = sounding && turns.lines.get(take);
    const score = get("line");
    if (line) {
      const x = (/** @type {number} */ at) => 18 + 19 * at;
      const y = (/** @type {number} */ pitch) => 65 - (pitch - 50) * 1.55;
      const points = line.events.map(e => [x(e.at), y(e.pitch)].join(",")).join(" ");
      score.innerHTML = `<polyline points="${points}" fill="none" stroke="#bab4fc" stroke-width="2"/>` +
        line.events.map(({ at, pitch }) =>
          `<circle cx="${x(at)}" cy="${y(pitch)}" r="5" fill="${at <= progress * 16 ? "#ffcf55" : "#57e3c8"}"/>`).join("");
    }
    score.style.display = line ? "block" : "none";
    const current = active + "/" + queued + "/" + (line?.target ?? "");
    if (before !== current) {
      if (before && !pending) {
        if (queued) message(queued + " · queued for the next available bar.");
        else if (active) message(line ? active + " · landing on " + line.target + "." : active + " · playing one bar.");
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
    return line;
  }
  document.getElementById("repeat-pass")?.addEventListener("change", () => paint(deck.position().slot));
  return {paint, cancel};
}
