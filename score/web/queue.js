const el = (id) => document.getElementById(id);
const { takes, audio, step, bounded, delayed, cancel } = JSON.parse(el("data").textContent);
const track = studioSound.media(document.querySelector("audio"));
const sequence = Object.values(takes);
const length = sequence[0].beats.length;
const end = length * sequence.length - 1;
let position = -1,
  frame;

function add(parent, tag, text) {
  const child = document.createElement(tag);
  child.textContent = text;
  parent.append(child);
  return child;
}

const controls = sequence.map((take, i) => {
  const button = add(el("takes"), "button", take.label);
  button.onclick = () => seek(i * length);
  return button;
});
const pulse = Array.from({ length }, (_, i) => {
  const button = add(el("pulse"), "button", i + 1);
  button.onclick = () => inspect(position - (position % length) + i);
  return button;
});
const slots = [add(el("slots"), "div", ""), add(el("slots"), "div", "")];

function tile(node, pitch, empty) {
  node.className = "tile";
  node.dataset.pitch = pitch || "";
  node.textContent = pitch || empty;
}

function show(index) {
  if (index === position) return;
  const number = Math.floor(index / length);
  const beat = index % length;
  const take = sequence[number];
  const event = take.beats[beat];
  if (Math.floor(position / length) !== number) {
    controls.forEach((button, i) => button.setAttribute("aria-pressed", String(i === number)));
    el("title").textContent = take.label;
    el("caption").textContent = take.caption;
    el("origin").textContent = take.timed ? "Waiting · note and due beat" : "Producer";
    el("waiting").textContent = take.timed ? "Ready to play" : "Queue after this beat";
    el("why").textContent = take.timed
      ? "The first heap holds future notes. At each beat the second heap ranks the notes that can play. The serial number preserves arrival order for ties."
      : "A semaphore hands out two permits. Each producer needs one to add a note. The consumer frees a permit when it plays a note. The drums keep time through a rest.";
    el("source").replaceChildren();
    let source = take.timed ? delayed : bounded;
    if (take === takes.cancel) source += "\n" + cancel;
    for (const line of source.trim().split("\n")) add(el("source"), "span", line || " ");
  }
  position = index;
  el("offer").textContent = take.timed
    ? event.future.join("   /   ") || "No future notes"
    : event.action || "No new call";
  slots.forEach((node, i) => tile(node, event.slots[i], "·"));
  tile(el("note"), event.note, "Rest");
  pulse.forEach((button, i) => button.setAttribute("aria-pressed", String(i === beat)));
  el("clock").textContent = "Beat " + (beat + 1) + "/8";
  el("prev").disabled = index === 0;
  el("next").disabled = index === end;
  for (const line of el("source").children)
    line.classList.toggle("active", Boolean(event.focus && line.textContent.includes(event.focus)));
}

function seek(index) {
  track.currentTime = index * step;
  show(index);
}
function inspect(index) {
  track.pause();
  seek(index);
}
function draw() {
  show(Math.min(end, Math.floor(track.currentTime / step)));
  if (!track.paused) frame = requestAnimationFrame(draw);
}
async function play() {
  try {
    track.loop = loop.checked;
    await track.play();
  } catch (error) {
    if (error.name !== "AbortError")
      el("status").textContent = "Check your browser’s sound settings and press Play again, or use the arrows to step through the beats.";
  }
}
track.onplay = () => {
  cancelAnimationFrame(frame);
  el("play").textContent = "Ⅱ Pause";
  draw();
};
track.onpause = () => {
  cancelAnimationFrame(frame);
  el("play").textContent = "▶ Play";
  draw();
};
el("play").onclick = () => (track.paused ? play() : track.pause());
el("again").onclick = () => {
  seek(position - (position % length));
  play();
};
el("prev").onclick = () => inspect(position - 1);
el("next").onclick = () => inspect(position + 1);
el("mute").onclick = () => {
  const button = el("mute");
  const muted = button.getAttribute("aria-pressed") !== "true";
  studioSound.trackMute(track, muted);
  button.setAttribute("aria-pressed", String(muted));
  button.textContent = muted ? "Unmute" : "Mute";
};
const loop = el("loop");
loop.onchange = () => {
  track.loop = loop.checked;
};
document.addEventListener("visibilitychange", () => {
  if (document.hidden) track.pause();
});
track.src = "data:audio/wav;base64," + audio;
show(0);
window.addEventListener("pagehide", () => track.pause());

registerTake(
  async () => {
    const index = Math.floor(position / length);
    const wave = await takeWav(audio);
    const rate = wave.sampleRate;
    const stride = Math.round(step * rate);
    const start = index * length * stride;
    const end = start + length * stride;
    const take = sequence[index];
    return [
      {
        label: "One space left · " + take.label,
        settings: "Two bars · 120 BPM · " + take.beats.map((beat) => beat.note || "rest").join(" "),
        rate,
        left: wave.getChannelData(0).slice(start, end),
        right: wave.getChannelData(1).slice(start, end),
        attacks: take.beats.flatMap((beat, i) => (beat.note ? [i * stride] : [])),
      },
    ];
  },
  () => track.pause(),
);
