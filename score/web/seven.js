(() => {
  /** @param {string} id */
  function get(id) {
    return /** @type {HTMLElement} */ (document.getElementById(id));
  }
  /** @type {Score & { earlier: Pattern; bpm: number }} */
  const song = JSON.parse(get("data").textContent ?? "");
  const written = { ...song.patterns[0], attack: 0, level: 0 };
  const early = { ...song.earlier, attack: 0, level: 0 };
  let patch = written;
  const slots = song.bars[0].edges.slice(0, -1).map((_, index) => {
    const cell = document.createElement("span");
    cell.textContent = String(index);
    get("slots").append(cell);
    return cell;
  });
  get("meter").textContent = song.meter.join("/") + " · 3 + 2 + 2 · " + song.bpm + " quarter notes per minute";
  const deck = transport(
    song,
    (bar) => ({ bar, patch, solo: false, dry: false }),
    (bar) => 1 - bar,
    (running, message) => {
      get("play").textContent = running ? "Ⅱ Pause" : message && message !== PASS_COMPLETE ? "▶ Resume" : "▶ Play";
      get("message").textContent = message || (running ? "Listen for the next downbeat." : "Playback paused.");
      deck.draw(paint);
    },
  );
  function paint() {
    const { bar, slot, take } = deck.position();
    const sounding = take.patch;
    const version = sounding === written ? "Original" : "Earlier";
    const text = "Bar " + (bar + 1);
    if (get("position").textContent !== text) get("position").textContent = text;
    const status = version + (patch === sounding ? "" : " · edit queued");
    if (get("version").textContent !== status) {
      get("version").textContent = status;
      get("score").textContent =
        "guitar = (" + sounding.guitar.join(", ") + ")\nplucks = (" + sounding.plucks.join(", ") + ")";
      slots.forEach((node, index) => {
        node.classList.toggle("pluck", sounding.plucks.includes(index));
        node.classList.toggle("guitar", sounding.guitar.includes(index));
      });
    }
    slots.forEach((node, index) => node.classList.toggle("now", index === slot));
    if (deck.playing()) deck.draw(paint);
  }
  get("play").onclick = () => (deck.playing() ? deck.stop("Playback paused.") : void deck.start());
  for (const id of ["early", "written"]) {
    get(id).onclick = () => {
      patch = id === "early" ? early : written;
      get("early").setAttribute("aria-pressed", String(patch === early));
      get("written").setAttribute("aria-pressed", String(patch === written));
      deck.revise();
      paint();
    };
  }
  paint();

  offerPhrase(() => deck.phrase(
    "Seven",
    `${song.meter.join("/")} · ${song.bpm} BPM · ${patch === early ? "Earlier" : "Original"}`,
  ), deck.stop, () => patternGuides(song, patch).reverse());
})();
