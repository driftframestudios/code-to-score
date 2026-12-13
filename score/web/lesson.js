const byId = (id) => document.getElementById(id);
const { rate, samples, events, scenes, audio } = JSON.parse(byId("data").textContent);
const player = document.querySelector("audio");
const seek = byId("scrub");
const play = byId("play");
const step = samples / rate;
const last = events.length - 1;
const buttons = new Map();
let current = -1;

function append(parent, tag, label) {
  const element = document.createElement(tag);
  element.textContent = label;
  parent.append(element);
  return element;
}

for (const [name, scene] of Object.entries(scenes)) {
  const button = append(byId("takes"), "button", scene.title);
  button.dataset.take = scene.step * step + " s";
  button.onclick = () => move(scene.step);
  buttons.set(name, button);
}

const notes = Array.from({ length: 8 }, () => append(byId("notes"), "b", ""));
const drums = notes.map((_, i) => append(byId("drums"), "b", i % 2 ? "+" : 1 + i / 2));
const body = document.querySelector("tbody");
for (const e of events) {
  const row = body.insertRow();
  for (const value of [
    (e.sample / rate).toFixed(2),
    e.bar,
    e.slot,
    e.action + " [" + e.index + "]",
    e.note,
  ]) {
    row.insertCell().textContent = value;
  }
}

function show(index) {
  if (index === current) return;
  const e = events[index];
  if (events[current]?.action !== e.action) {
    const scene = scenes[e.action];
    for (const [name, button] of buttons) {
      button.setAttribute("aria-pressed", String(name === e.action));
    }
    const lines = scene.source.split("\n");
    byId("source").replaceChildren();
    lines.forEach((line, i) => {
      const token = append(byId("source"), "span", line);
      if (i === lines.length - 2) token.className = "focus";
    });
    notes.forEach((bar, i) => {
      bar.textContent = scene.notes[i] ?? "";
      bar.style.height = scene.notes[i] ? 52 + (events[scene.step + i].pitch - 66) * 4 + "%" : "55%";
    });
    byId("status").textContent = scene.caption;
  }
  current = index;
  seek.value = index;
  seek.setAttribute("aria-valuetext", "Bar " + e.bar + ", eighth " + (e.slot + 1) + ", " + e.note);
  byId("position").textContent = (e.sample / rate).toFixed(2) + " s";
  byId("read").textContent = "player[" + e.index + "] → " + e.pitch;
  byId("sounding").textContent = "Bar " + e.bar + " · " + e.note;
  byId("prev").disabled = index === 0;
  byId("next").disabled = index === last;
  notes.forEach((bar, i) => bar.classList.toggle("on", i === e.index));
  drums.forEach((bar, i) => bar.classList.toggle("on", i === e.slot));
}

function move(index) {
  show(Math.max(0, Math.min(last, index)));
  player.currentTime = current * step;
}
let frame;
function draw() {
  show(Math.min(last, Math.floor(player.currentTime / step)));
  if (!player.paused) frame = requestAnimationFrame(draw);
}
player.onplay = () => {
  play.textContent = "Ⅱ Pause";
  cancelAnimationFrame(frame);
  draw();
};
player.onpause = () => {
  play.textContent = "▶ Play";
  cancelAnimationFrame(frame);
  draw();
};
play.onclick = async () => {
  if (!player.paused) return player.pause();
  try {
    await player.play();
  } catch (error) {
    if (error.name !== "AbortError")
      byId("status").textContent = "Check audio playback or step through the score below.";
  }
};
byId("mute").onclick = () => {
  player.muted = !player.muted;
  byId("mute").setAttribute("aria-pressed", String(player.muted));
  byId("mute").textContent = player.muted ? "Unmute" : "Mute";
};
byId("start").onclick = () => move(0);
byId("prev").onclick = () => {
  player.pause();
  move(current - 1);
};
byId("next").onclick = () => {
  player.pause();
  move(current + 1);
};
seek.max = last;
seek.oninput = () => move(Number(seek.value));
player.src = "data:audio/wav;base64," + audio;
show(0);
