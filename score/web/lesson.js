const byId = (id) => document.getElementById(id);
const { rate, samples, events, stills, scenes, audio } = JSON.parse(byId("data").textContent);
const player = studioSound.media(document.querySelector("audio"));
const seek = byId("scrub");
const play = byId("play");
const step = samples / rate;
const last = events.length - 1;
const buttons = new Map();
let current = -1;
let frozen = null;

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
for (const [index, e] of events.entries()) {
  const row = body.insertRow();
  const time = append(row.insertCell(), "button", (e.sample / rate).toFixed(2));
  time.onclick = () => {
    player.pause();
    move(index);
  };
  for (const value of [e.bar, e.slot, e.action + " [" + e.index + "]", e.note]) {
    row.insertCell().textContent = value;
  }
}

const transcript = document.querySelector("details");
const scroll = document.querySelector(".scroll");
function revealRow() {
  if (transcript.open) {
    const row = body.rows[current];
    scroll.scrollTop = row.offsetTop - (scroll.clientHeight - row.offsetHeight) / 2;
  }
}
transcript.ontoggle = revealRow;

const comparison = document.querySelector(".comparison");
const frames = stills.map((still, i) => {
  const label = i === 0 ? "Before" : "Repeat";
  const button = append(comparison, "button", label + " · " + still.frame);
  button.onclick = () => {
    player.pause();
    cancelAnimationFrame(frame);
    show(still.event, still);
    player.currentTime = still.sample / rate;
    if (document.querySelector(".pair").getBoundingClientRect().bottom > innerHeight) {
      comparison.scrollIntoView({ block: "start" });
    }
  };
  return button;
});

function show(index, still = null) {
  if (index === current && still === frozen) return;
  frozen = still;
  frames.forEach((button, i) => button.setAttribute("aria-pressed", String(stills[i] === still)));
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
  body.rows[current]?.removeAttribute("aria-current");
  body.rows[index].setAttribute("aria-current", "true");
  current = index;
  if (player.paused) revealRow();
  seek.value = index;
  seek.setAttribute("aria-valuetext", "Bar " + e.bar + ", eighth " + (e.slot + 1) + ", " + e.note);
  byId("position").textContent = ((still ?? e).sample / rate).toFixed(2) + " s";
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
  if (!frozen) draw();
  revealRow();
};
play.onclick = async () => {
  if (!player.paused) return player.pause();
  try {
    player.loop = loop.checked;
    await player.play();
  } catch (error) {
    if (error.name !== "AbortError")
      byId("status").textContent = "Check your browser’s sound settings and press Play again, or use the arrows to follow the score.";
  }
};
byId("mute").onclick = () => {
  const button = byId("mute");
  const muted = button.getAttribute("aria-pressed") !== "true";
  studioSound.trackMute(player, muted);
  button.setAttribute("aria-pressed", String(muted));
  button.textContent = muted ? "Unmute" : "Mute";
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
const loop = byId("loop");
loop.onchange = () => {
  player.loop = loop.checked;
};
document.addEventListener("visibilitychange", () => {
  if (document.hidden) player.pause();
});
player.src = "data:audio/wav;base64," + audio;
show(0);
window.addEventListener("pagehide", () => player.pause());

registerTake(
  async () => {
    const selected = events[current];
    const scene = scenes[selected.action];
    const wave = await takeWav(audio);
    /** @param {{sample:number}[]} line @param {string} label */
    const excerpt = (line, label) => {
      const start = line[0].sample;
      const end = line[line.length - 1].sample + samples;
      return {
        label,
        settings: scene.title + " · 120 BPM · " + scene.notes.join(" ") + " · melody over the band",
        rate,
        left: wave.getChannelData(0).slice(start, end),
        right: wave.getChannelData(1).slice(start, end),
        attacks: line.map((note) => note.sample - start),
      };
    };
    return [
      excerpt(
        events.filter((note) => note.bar === selected.bar),
        "Bar " + selected.bar,
      ),
      excerpt(
        events.filter((note) => note.action === selected.action),
        scene.title,
      ),
    ];
  },
  () => player.pause(),
);
