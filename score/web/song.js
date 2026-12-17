/** @param {FreePlaySource} source */
function mountSong(source) {
  const { tapes, directions, figures } = /** @type {GalleryScore & {tapes:SongTape[],directions:SongOptions,figures:FigureOptions}} */ (
    source.song
  );
  const get = (/** @type {string} */ id) => /** @type {HTMLElement} */ (document.getElementById("song-" + id));
  const input = (/** @type {string} */ id) => /** @type {HTMLInputElement} */ (get(id));
  const menu = (/** @type {string} */ id) => /** @type {HTMLSelectElement} */ (get(id));
  const button = (/** @type {string} */ id) => /** @type {HTMLButtonElement} */ (get(id));
  const notice = (/** @type {string} */ text) => {
    get("status").textContent = text;
  };
  const cues = /** @type {Record<string,string>} */ ({
    harbor: "Harbor brass",
    wood: "Wooden keys",
    glass: "Reverse glass",
    none: "Band only",
  });
  const book = songBook;
  const startWithDrop = location.hash === "#transitions";
  let project = startWithDrop ? myLoop() : book.start(tapes[0], source.read().call),
    selected = startWithDrop ? 1 : 4,
    position = 0,
    solo = -1;
  const tape = () => /** @type {SongTape} */ (tapes.find((t) => project.tape === t.key));
  const clip = () => book.at(project, selected);
  const count = () => project.order.length;
  const edge = (/** @type {number} */ i) => book.edge(project, i);
  const total = () => edge(count());
  const locate = (/** @type {number} */ bar) => project.order.findIndex((id, i) => bar < edge(i + 1));
  // Linked sections share a clip. Give each appearance an editor-only identity
  // so moving the second chorus never sends the playhead to the first.
  let serial = 0;
  const fresh = () => ++serial;
  let appearances = project.order.map(fresh);
  /** @typedef {{project:SongProject,selected:number,position:number,appearances:number[]}} SongHistory */
  const snapshot = () => ({
    project: structuredClone(project),
    selected,
    position,
    appearances: appearances.slice(),
  });
  /** @type {SongHistory[]} */
  const past = [];
  /** @type {SongHistory[]} */
  const future = [];
  /** @type {{position:number,resume:boolean,work:SongProject,short:boolean}|undefined} */
  let returning;
  /** @type {AbortController|undefined} */
  let pending;
  /** @type {(ColorPlan & {figure?:SongFigure})[]} */
  let plans = [];
  let chosen = 0,
    drop = false;
  const ruler = get("map"),
    marker = input("seek");
  let dragging = false;
  marker.onpointerdown = () => {
    dragging = true;
  };
  marker.onpointerup =
    marker.onpointercancel =
    marker.onblur =
      () => {
        dragging = false;
      };
  let cursor = -1;
  const flight = get("flight");
  const countLabel = flight.querySelector("b");
  const orb = get("cue");
  const pulse = /** @type {HTMLElement} */ (orb.firstElementChild);
  /** @param {number} at @param {number} index @param {number} [until] @param {number} [next] */
  function point(at, index, until = Infinity, next = -1) {
    if (!dragging) marker.value = String(at);
    const percent = Math.max(0, Math.min(100, ((at - edge(index)) * 100) / book.at(project, index).bars));
    if (cursor !== index) {
      /** @type {HTMLElement|undefined} */ (ruler.children[cursor])?.style.removeProperty("--cursor");
      orb.classList.toggle("land", cursor !== -1 && player.playing() && index === selected);
      cursor = index;
    }
    /** @type {HTMLElement} */ (ruler.children[index]).style.setProperty("--cursor", percent + "%");
    const beats = tape().meter === "6/8" ? 2 : 4;
    const clock =
      "Bar " +
      (1 + Math.floor(at)) +
      " / " +
      total() +
      " · " +
      (1 + Math.floor((at % 1) * beats)) +
      " of " +
      beats;
    if (get("clock").textContent !== clock) {
      get("clock").textContent = clock;
      get("position").textContent = book.at(project, index).name;
      marker.setAttribute("aria-valuetext", clock);
    }
    const cue = until <= 4 && next === selected && until > 0 ? String(Math.ceil(until)) : "✦";
    if (pulse.textContent !== cue) pulse.textContent = cue;
    const visible = !!returning && plans.length > 0 && drop && (cue !== "✦" || index === selected);
    if (flight.hidden === visible) flight.hidden = !visible;
    if (visible && countLabel && countLabel.textContent !== cue) {
      countLabel.textContent = cue;
      flight.classList.toggle("arrival", cue === "✦");
    }
  }
  function rest() {
    position = Math.max(0, Math.min(total() - 0.001, position));
    point(position, Math.max(0, locate(position)));
  }
  const player = songPlayer(source, {
    resume: () => run(true),
    show: (clock) => {
      tapeBeat(clock);
      if (!returning) position = clock.position;
      point(clock.position, clock.index, clock.until, clock.next);
    },
    notice,
    done: (ended) => {
      flight.hidden = true;
      clearBeat();
      const before = returning;
      returning = undefined;
      if (before) position = before.position;
      else if (ended) position = 0;
      get("play").textContent = "▶ Play song";
      document.getElementById("stop")?.removeAttribute("title");
      button("return").disabled = true;
      get("now").textContent = "";
      notice(ended ? "Finished." : "Paused.");
      rest();
      if (ended && before?.resume) run();
    },
  });
  /** @param {SongProject} work @param {SongWindow[]} span @param {number} repeat @param {boolean} [follow] */
  function play(work, span, repeat, follow = false) {
    if (!follow) clearBeat();
    get("play").textContent = "Pause";
    document.getElementById("stop")?.setAttribute("title", "Stop song");
    void player.play(
      structuredClone(work),
      tape(),
      span,
      repeat,
      () => player.mix(project.levels, solo),
      follow,
    );
  }
  function run(follow = false) {
    const range = menu("range").value;
    if (range === "Selection" && (position < edge(selected) || position >= edge(selected + 1))) {
      position = edge(selected);
      follow = false;
    }
    const first = Math.max(0, locate(position));
    const indices = range === "Selection" ? [selected] : project.order.map((_, i) => i);
    const windows = indices.map((index, i) => ({
      index,
      from: 0,
      to: book.at(project, index).bars,
      next: indices[i + 1] ?? (range === "Off" ? -1 : indices[0]),
    }));
    const from = indices.indexOf(first);
    const tail = windows.slice(from);
    tail[0] = { ...tail[0], from: position - edge(first) };
    play(project, range === "Off" ? tail : tail.concat(windows), range === "Off" ? -1 : tail.length, follow);
  }
  /** @param {SongProject} work @param {boolean} short */
  function audition(work, short) {
    const before = returning || { position, resume: player.playing() };
    player.stop();
    returning = { ...before, work, short };
    const prev = (selected + count() - 1) % count(),
      left = book.at(work, prev).bars,
      right = book.at(work, selected).bars;
    // A and B must reach the same downbeat even when the proposed drop is longer.
    const leadIn = Math.max(2, clip().figure?.bars ?? 1, plans[chosen]?.figure?.bars ?? 1);
    const span = [
      { index: prev, from: Math.max(0, left - leadIn), to: left, next: selected },
      { index: selected, from: 0, to: short ? Math.min(2, right) : right, next: -1 },
    ];
    button("return").disabled = false;
    get("now").textContent = "Preview · " + book.at(work, prev).name + " → " + clip().name;
    play(work, span, input("cycle").checked ? 0 : -1);
  }
  function back() {
    const resume = returning?.resume;
    player.stop();
    if (resume) run();
  }
  get("return").onclick = back;
  get("try").onclick = () => audition(project, true);
  input("cycle").onchange = () => {
    if (returning) audition(returning.work, returning.short);
  };
  button("return").disabled = true;
  get("play").onclick = () => (player.playing() ? player.stop() : run());
  get("here").onclick = () => {
    player.stop();
    position = edge(selected);
    run();
  };
  menu("range").onchange = () => {
    if (returning) back();
    else if (player.playing()) run(true);
  };
  document.getElementById("stop")?.addEventListener("click", () => player.stop());
  get("stop").onclick = () => {
    player.stop();
    position = 0;
    rest();
    notice("Stopped.");
  };
  marker.max = String(total() - 0.001);
  marker.onchange = () => {
    dragging = false;
    const start = Number(marker.value),
      resume = returning?.resume ?? player.playing();
    player.stop();
    position = start;
    if (menu("range").value === "Selection") {
      selected = Math.max(0, locate(start));
      invalidate();
      draw();
    }
    rest();
    if (resume) run();
  };
  function stopRequest() {
    if (!pending) return;
    pending.abort();
    pending = undefined;
    get("trace").setAttribute("aria-busy", "false");
    get("cancel").hidden = true;
    get("trace").textContent = "Request stopped. Your song is ready to play.";
  }
  function invalidate() {
    if (returning) back();
    imports.cancel();
    stopRequest();
    plans = [];
    flight.hidden = true;
    get("offers").replaceChildren();
    get("actions").hidden = true;
    get("trace").textContent = "";
  }
  // An edit changes the score, not the listener’s Play/Pause choice.
  // History restores the music while the transport follows the live bar.
  /** @param {()=>void} apply @param {boolean} [audio] */
  function change(apply, audio = true) {
    const preview = !!returning;
    const resume = returning?.resume ?? player.playing();
    if (preview) player.stop();
    const index = Math.max(0, locate(position));
    const key = appearances[index];
    const local = position - edge(index);
    const previousOrder = new Set(appearances);
    invalidate();
    apply();
    const same = appearances.indexOf(key);
    const follow = same >= 0 && local < book.at(project, same).bars;
    if (follow) position = edge(same) + local;
    else if (appearances.some((id) => previousOrder.has(id)))
      position = edge(same >= 0 ? same : Math.min(index, count() - 1));
    draw();
    if (resume && (audio || preview)) run(follow);
  }
  /** @param {()=>void} apply @param {string} text @param {boolean} [audio] */
  function edit(apply, text, audio = true) {
    change(() => {
      past.push(snapshot());
      if (past.length > book.limit) past.shift();
      future.length = 0;
      apply();
    }, audio);
    notice(text);
  }
  /** @param {SongHistory[]} from @param {SongHistory[]} to */
  function travel(from, to) {
    if (!from.length) return;
    change(() => {
      to.push(snapshot());
      ({ project, selected, position, appearances } = /** @type {SongHistory} */ (from.pop()));
      solo = -1;
    });
    notice("Restored " + clip().name + ".");
  }
  get("undo").onclick = () => travel(past, future);
  get("redo").onclick = () => travel(future, past);
  /** @param {SongProject} next @param {number} index */
  function openSong(next, index) {
    edit(
      () => {
        project = next;
        appearances = project.order.map(fresh);
        selected = index;
        position = 0;
        solo = -1;
      },
      "Ready · " + next.bpm + " BPM.",
    );
    if (loaded !== undefined && loaded >= 0 && loaded !== picker.selectedIndex) browse(loaded);
  }
  // The shelf owns a browsing position. Only a cassette activates a new song.
  const shelf = get("tapes"), picker = menu("find-tape");
  const priorTape = button("prev-tape"), nextTape = button("next-tape");
  let shelfWidth = 0;
  const cases = tapes.map((t, i) => {
    picker.add(new Option(t.title, t.key));
    const b = document.createElement("button");
    b.className = "cassette";
    b.style.setProperty("--label", t.key === "lead-sounds" ? "#fc9fd3" : t.accent);
    b.innerHTML = "<b></b><i aria-hidden='true'></i><span><em></em></span>";
    b.children[0].textContent = t.title;
    b.children[2].children[0].textContent = t.style;
    b.children[2].append(t.bpm + " BPM · " + t.meter);
    const first = t.focus ?? (t.key === "lead-sounds" ? 1 : 4);
    b.onclick = () => openSong(book.start(t, source.read().call), first);
    b.onfocus = () => {
      if (b.matches(":focus-visible")) browse(i);
    };
    shelf.append(b);
    return b;
  });
  /** @param {number} i */
  function preview(i) {
    picker.selectedIndex = i;
    get("tape-count").textContent = (i + 1) + " / " + tapes.length;
    priorTape.setAttribute("aria-disabled", String(i === 0));
    nextTape.setAttribute("aria-disabled", String(i === cases.length - 1));
  }
  // Browsing or loading another cassette can precede its first audible beat.
  // Use the scheduled section to drive the pulse, independently of focus.
  const still = matchMedia("(prefers-reduced-motion: reduce), (forced-colors: active)");
  /** @type {HTMLButtonElement | undefined} */
  let pulsing;
  let inView = true;
  function clearBeat() {
    if (!pulsing) return;
    pulsing.style.removeProperty("--beat-scale");
    shelf.classList.remove("running");
    pulsing = undefined;
  }
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      if (!inView) clearBeat();
    });
    observer.observe(shelf);
  }
  /** @param {SongClock} clock */
  function tapeBeat(clock) {
    if (loaded === undefined || loaded < 0 || !inView || still.matches) return clearBeat();
    const active = tapes[loaded];
    if (active.key !== clock.soundingTape) return clearBeat();
    const tapeButton = cases[loaded];
    if (tapeButton !== pulsing) {
      clearBeat();
      pulsing = tapeButton;
      shelf.classList.add("running");
    }
    const beats = active.meter === "6/8" ? 2 : 4;
    const phase = (clock.bar % 1) * beats;
    const elapsed = (phase % 1) * clock.beatSeconds;
    const swell = Math.min(1, elapsed / 0.027) * Math.exp(-14 * Math.max(0, elapsed - 0.027));
    pulsing.style.setProperty("--beat-scale", (1 + (phase < 1 ? 0.026 : 0.016) * swell).toFixed(4));
  }

  /** @param {number} i */
  function browse(i) {
    if (!cases[i]) return;
    preview(i);
    if (picker.offsetWidth) {
      const target = cases[i];
      shelf.scrollLeft = target.offsetLeft - (shelf.clientWidth - target.offsetWidth) / 2;
    }
  }
  priorTape.onclick = () => browse(picker.selectedIndex - 1);
  nextTape.onclick = () => browse(picker.selectedIndex + 1);
  picker.onchange = () => browse(picker.selectedIndex);
  // Native swipes and trackpads can move just this strip. Page scrolling and
  // zoom stay with the browser. The button centers stay fixed during a tilt.
  shelf.onscroll = () => {
    // WebKit fires a scroll while changing orientation, before its media
    // query update. Wait for the new layout before reading the center tape.
    if (!picker.offsetWidth || shelfWidth !== shelf.clientWidth) return;
    const center = shelf.scrollLeft + shelf.clientWidth / 2;
    const nearest = cases.findIndex(b => b.offsetLeft + b.offsetWidth >= center);
    if (nearest >= 0 && nearest !== picker.selectedIndex) preview(nearest);
  };
  shelf.onkeydown = (event) => {
    const i = cases.indexOf(/** @type {HTMLButtonElement} */ (event.target));
    if (i < 0 || event.altKey || event.ctrlKey || event.metaKey) return;
    let to;
    switch (event.key) {
      case "ArrowLeft": to = i - 1; break;
      case "ArrowRight": to = i + 1; break;
      case "Home": to = 0; break;
      case "End": to = cases.length - 1; break;
      default: return;
    }
    event.preventDefault();
    browse(to);
    cases[to]?.focus({preventScroll: true});
  };
  new ResizeObserver(() => {
    shelfWidth = shelf.clientWidth;
    if (picker.offsetWidth) browse(picker.selectedIndex);
  }).observe(shelf);
  /** @type {number|undefined} */
  let loaded;
  function myLoop() {
    const t = tapes.find((t) => t.key === "switchback") || tapes[0];
    return book.start(t, source.read().call, source.encode());
  }
  get("new").onclick = () => openSong(myLoop(), 1);
  get("add").onclick = () =>
    edit(() => {
      appearances.splice(selected + 1, 0, fresh());
      book.insert(project, ++selected, book.clip("My loop", 0, 8, source.read().call, source.encode()));
    }, "Added eight bars after the selection. The original instrument audio stays in Free Play.");
  get("repeat").onclick = () =>
    edit(() => {
      const id = project.order[selected];
      project.order.splice(++selected, 0, id);
      appearances.splice(selected, 0, fresh());
    }, "Changes to either section now apply to both.");
  get("detach").onclick = () =>
    edit(() => {
      const next = structuredClone(clip());
      project.order.splice(selected, 1);
      book.insert(project, selected, next);
    }, "Edits to this section now leave the others unchanged.");
  for (const [i, key] of ["left", "right"].entries())
    get(key).onclick = () =>
      edit(() => {
        const j = selected + (i ? 1 : -1),
          order = project.order;
        [order[selected], order[j]] = [order[j], order[selected]];
        [appearances[selected], appearances[j]] = [appearances[j], appearances[selected]];
        selected = j;
      }, "Moved the section.");
  get("remove").onclick = () =>
    edit(() => {
      appearances.splice(selected, 1);
      const [id] = project.order.splice(selected, 1);
      if (!project.order.includes(id)) delete project.clips[id];
      selected = Math.min(selected, count() - 1);
    }, "Section removed.");
  get("name").onchange = () => {
    const name = input("name").value.trim();
    if (!name || name.length > 36 || /[\p{C}]/u.test(name)) {
      input("name").value = clip().name;
      notice("Enter a section name with 1 to 36 visible characters.");
      return;
    }
    if (name === clip().name) return;
    edit(
      () => {
        clip().name = name;
      },
      "Renamed the section.",
      false,
    );
  };
  for (const key of ["bpm", "bars"]) {
    const field = input(key);
    field.onchange = () => {
      const n = field.valueAsNumber;
      if (!Number.isInteger(n) || !field.validity.valid) {
        field.value = String(key === "bpm" ? project.bpm : clip().bars);
        const unit = key === "bpm" ? "BPM" : "bars";
        notice("Enter a whole number from " + field.min + " to " + field.max + " " + unit + ".");
        return;
      }
      if (n === (key === "bpm" ? project.bpm : clip().bars)) return;
      edit(
        () => {
          if (key === "bpm") project.bpm = n;
          else clip().bars = n;
        },
        key === "bpm"
          ? "Song tempo updated."
          : "Section length set. Longer sections repeat the phrase.",
      );
    };
  }
  get("voice").onchange = () =>
    edit(() => {
      clip().voice = menu("voice").value;
    }, "Riff sound changed. The backing stays the same.");
  get("exit").onchange = () =>
    edit(
      () => {
        clip().transition = menu("exit").value;
        delete clip().figure;
      },
      menu("exit").value === "Straight" ? "The band plays straight through." : "The exit starts in the previous bar.",
    );
  get("signal").onchange = () =>
    edit(
      () => {
        clip().accent = menu("signal").value;
      },
      menu("signal").value === "none"
        ? "The band plays this entrance alone."
        : "The pickup starts one beat before this section.",
    );
  get("save").onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(project)], { type: "application/json" }));
    link.download = "second-wind.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
    notice("Keep the downloaded file. Choose “Open song” to load it again.");
  };
  const imports = book.importer(tapes, directions, source, (song) => openSong(song, 0), notice);
  // Text fields and faders can change before the browser fires change on blur.
  document.getElementById("arrangement")?.addEventListener("input", imports.cancel);
  window.addEventListener("pagehide", imports.cancel);
  get("open").onclick = () => {
    imports.cancel();
    input("file").click();
  };
  input("file").onchange = () => {
    const file = input("file").files?.[0];
    input("file").value = "";
    if (file) void imports.load(file);
  };
  const tracks = get("levels");
  function mixer() {
    tracks.replaceChildren();
    let memory = snapshot();
    book.tracks.forEach((label, i) => {
      const item = document.createElement("div"),
        volume = project.levels[i];
      item.innerHTML =
        '<strong></strong><label>Level <input type="range" min="0" max="125"></label><label>Pan <input type="range" min="-100" max="100"></label><button>Solo</button><label><input type="checkbox">Mute</label><label><input type="checkbox">Rest here</label>';
      item.children[0].textContent = label;
      const [level, pan, mute, restHere] = item.querySelectorAll("input");
      const audition = /** @type {HTMLButtonElement} */ (item.querySelector("button"));
      audition.setAttribute("aria-label", "Solo " + label);
      audition.setAttribute("aria-pressed", String(solo === i));
      audition.onclick = () => {
        solo = solo === i ? -1 : i;
        tracks.querySelectorAll("button").forEach((b, j) => b.setAttribute("aria-pressed", String(solo === j)));
        player.mix(project.levels, solo);
        if (plans.length || pending) invalidate();
      };
      level.value = String(volume.gain);
      pan.value = String(volume.pan);
      mute.checked = volume.mute;
      restHere.checked = clip().muted[i] === "1";

      for (const f of [level, pan, mute, restHere]) {
        f.setAttribute("aria-label", label + " " + f.parentElement?.textContent?.trim());
        f.oninput = () => {
          if (f === restHere) return;
          if (returning) back();
          volume.gain = level.valueAsNumber;
          volume.pan = pan.valueAsNumber;
          volume.mute = mute.checked;
          player.mix(project.levels, solo);
        };
        f.onchange = () => {
          if (f === restHere) {
            edit(() => {
              const bits = clip().muted.split("");
              bits[i] = restHere.checked ? "1" : "0";
              clip().muted = bits.join("");
            }, "Section rest updated.");
          } else {
            invalidate();
            past.push(memory);
            if (past.length > book.limit) past.shift();
            future.length = 0;
            button("undo").disabled = false;
            button("redo").disabled = true;
            memory = snapshot();
          }
        };
      }
      tracks.append(item);
    });
  }
  /** @param {number} i */
  function select(i) {
    if (menu("range").value === "Selection" && i !== selected) {
      change(() => {
        selected = i;
      });
    } else {
      invalidate();
      selected = i;
      draw();
    }
  }
  menu("select").onchange = () => select(menu("select").selectedIndex);
  function drawMap() {
    cursor = -1;
    ruler.replaceChildren();
    menu("select").replaceChildren();
    project.order.forEach((id, i) => {
      const part = project.clips[id],
        mark = tape().sections[part.section],
        b = document.createElement("button");
      const title = i + 1 + " · " + part.name;
      menu("select").add(new Option(title, String(i)));
      const active = i === selected;
      b.style.flexGrow = String(part.bars);
      const shell = ["#ffca48", "#b59aff", "#57e3c8", "#ff997d"][part.section % 4];
      b.style.setProperty("--shell", shell);
      b.setAttribute("aria-pressed", String(active));
      b.setAttribute("aria-label", title + " · " + part.bars + " bars");
      b.onclick = () => {
        select(i);
        /** @type {HTMLElement} */ (ruler.children[i]).focus({ preventScroll: true });
      };
      b.innerHTML = "<b></b><span></span>";
      b.children[0].textContent = part.name;
      b.children[1].textContent = String(edge(i) + 1).padStart(2, "0") + " · " + part.bars + " bars";
      const colors = ["#ff997d", "#b59aff", "#ffca48", "#57e3c8", "#fff"];
      const pattern = part.loop ? source.loopParts(part.loop) : null;
      const peaks = tape().waveform;
      // Peak map for the written stems. Imported loops show their actual attacks.
      let svg = "";
      for (let j = 0; j < 5; j++) {
        const y = j * 18 + 9;
        for (let x = 0; x < part.bars * 4; x++) {
          const hits = pattern?.[Math.floor(x / 4) % 8].stems[[3, 0, 1, 2, 4][j]];
          const level = hits
            ? Number(hits.some((h) => Math.floor(h[0] / 24000) === x % 4)) * 0.5
            : peaks?.[j]?.[mark.bar * 4 + (x % (mark.n * 4))] || 0;
          if (part.muted[j] !== "1" && level)
            svg +=
              "<path stroke='" +
              colors[j] +
              "' d='M" +
              x +
              " " +
              (y - 1 - Math.min(7, level * 13)) +
              "V" +
              (y + 1 + Math.min(7, level * 13)) +
              "'/>";
        }
      }
      b.insertAdjacentHTML(
        "beforeend",
        "<svg aria-hidden='true' viewBox='-.5 0 " +
          part.bars * 4 +
          " 90' preserveAspectRatio='none' stroke-width='.6'>" +
          svg +
          "</svg>",
      );
      ruler.append(b);
    });
    menu("select").selectedIndex = selected;
    showChoice(menu("select"));
    const item = /** @type {HTMLElement} */ (ruler.children[selected]);
    if (
      item.offsetLeft < ruler.scrollLeft ||
      item.offsetLeft + item.offsetWidth > ruler.scrollLeft + ruler.clientWidth
    )
      ruler.scrollLeft = item.offsetLeft - ruler.clientWidth / 2 + item.offsetWidth / 2;
  }
  const manual = /** @type {const} */ (["groove", "lead", "contour", "color"]);
  for (const key of manual) for (const value of directions[key]) menu(key).add(new Option(value));
  for (const name of ["Straight", ...directions.transition]) menu("exit").add(new Option(name));
  for (const name of directions.accent) menu("signal").add(new Option(cues[name], name));
  /** @param {ColorPlan} p */
  function fill(p) {
    for (const key of manual) menu(key).value = p[key];
    input("echo").value = String(p.echo);
  }
  function timing() {
    const value = Number(input("late").value);
    get("window").textContent =
      "Timing example · " +
      value +
      " ms left. " +
      (book.fits(project.bpm, value / 1000)
        ? "The pickup fits."
        : "The band keeps playing. Try the next downbeat.") +
      " Allow one beat plus 90 ms (" +
      Math.ceil(60000 / project.bpm + 90) +
      " ms).";
  }
  get("late").oninput = timing;
  function draw() {
    const t = tape(),
      c = clip();
    const links = project.order.filter((id) => id === project.order[selected]).length;
    const active = Object.values(project.clips).some((p) => !p.loop) ? tapes.indexOf(t) : -1;
    if (active !== loaded) {
      clearBeat();
      loaded = active;
      cases.forEach((b, i) => b.setAttribute("aria-pressed", String(i === loaded)));
      browse(Math.max(0, loaded));
    }
    input("name").value = c.name;
    input("bars").value = String(c.bars);
    const [lo, hi] = book.range(t);
    input("bpm").min = String(lo);
    input("bpm").max = String(hi);
    input("bpm").value = String(project.bpm);
    get("voicing").hidden = t.key !== "lead-sounds" || !!c.loop;
    menu("voice").value = c.voice;
    menu("exit").value = c.transition;
    menu("signal").value = c.accent;
    get("entry").textContent = c.name;
    get("motif").textContent = c.figure
      ? c.figure.lead + " · " + c.figure.degrees.split("").join(" – ") + " · " + spanLabel(c.figure, project)
      : "";
    get("apply").textContent = menu("span").selectedIndex ? "Apply to whole song" : "Apply to selection";
    get("links").textContent = links > 1 ? links + " linked appearances" : "Independent";
    const tip = c.loop
      ? `Free Play · ${new URLSearchParams(c.loop).get("palette")} · Pads ${c.call.map((i) => i + 1).join(", ")}`
      : t.sections[c.section].tip;
    get("tip").textContent = [
      tip,
      ...c.changes.map((p) => p.scope + " · " + (p.scope === "Reply" ? p.lead : p.groove)),
    ].join(" · ");
    button("detach").disabled = links < 2;
    button("left").disabled = selected === 0;
    button("right").disabled = selected === count() - 1;
    button("remove").disabled = count() === 1;
    button("repeat").disabled = button("add").disabled = count() >= book.limit;
    button("undo").disabled = !past.length;
    button("redo").disabled = !future.length;
    const last = c.changes.at(-1);
    if (last) {
      menu("scope").value = last.scope;
      fill(last);
    }
    // Legacy takes play as written, including on a manual reapply after Open or Undo.
    const reply = book.writer(c, "Reply");
    menu("fit").value = reply ? reply.fit?.style ?? "free" : "passing";
    fitControl();
    marker.max = String(total() - 0.001);
    get("clock").textContent = "";
    drawMap();
    mixer();
    rest();
    timing();
  }
  // Stage a choice against the exact score and call it was requested for.
  const trace = (/** @type {string} */ text) => {
    get("trace").textContent = text;
  };
  function seed() {
    return crypto.getRandomValues(new Uint16Array(1))[0];
  }
  /** @param {SongProject} work @param {ColorPlan} plan @param {boolean} proposal @param {SongFigure} [figure] */
  function apply(work, plan, proposal, figure) {
    const pads = source.read().call;
    const targets = menu("span").selectedIndex ? Object.values(work.clips) : [book.at(work, selected)];
    for (const part of targets) {
      const fitted = book.harmony(part, plan, menu("fit").value);
      // A manual edit to a saved reply keeps the rhythm that produced it.
      const saved = book.writer(part, "Reply");
      book.layer(part, fitted, proposal || !saved ? pads : part.call);
      if (proposal && plan.scope === "All") {
        part.pickupSeed = plan.seed;
        part.transition = plan.transition;
        part.accent = plan.accent;
        if (figure) part.figure = {...figure};
        else delete part.figure;
      }
    }
  }
  function candidate() {
    const work = structuredClone(project);
    const {figure, ...plan} = plans[chosen];
    const scope = menu("scope").value;
    apply(work, { ...plan, scope }, true, figure);
    return work;
  }
  function heard() {
    const scope = menu("scope").value;
    /** @param {SongClip} part @param {number} i */
    const canHear = (part, i) => part.muted[i] === "0" && !project.levels[i].mute &&
      project.levels[i].gain > 0 && (solo === -1 || solo === i);
    if (drop && scope === "All") {
      const before = book.at(project, (selected + count() - 1) % count());
      if (canHear(before, 4)) return true;
      trace("The drop plays on Reply in “" + before.name + "”. Check its level, Mute, Solo and Rest here.");
      return false;
    }
    const audible = book.lanes(scope).some(i => canHear(clip(), i));
    if (!audible)
      trace("These parts are silent here. Check Solo, Mute, Rest here and the levels before comparing.");
    return audible;
  }
  /** @param {SongFigure} figure @param {SongProject} work */
  function spanLabel(figure, work) {
    const prior = (selected + work.order.length - 1) % work.order.length;
    const n = Math.min(figure.bars, book.at(work, prior).bars);
    return n === 1 ? "1 bar" : n + " bars";
  }
  function present() {
    const offers = get("offers");
    offers.replaceChildren();
    if (!heard()) {
      get("actions").hidden = true;
      return;
    }
    const scope = menu("scope").value;
    plans.forEach((p, i) => {
      const b = document.createElement("button");
      const sound = [
        ...(scope !== "Reply" ? [p.groove] : []),
        ...(scope === "Drums" ? [] : [p.color]),
        ...(["All", "Reply"].includes(scope) ? [p.lead + " · " + p.contour + " · " + p.echo + "% echo"] : []),
        ...(scope === "All" ? [p.transition + " → " + cues[p.accent]] : []),
        ...(scope === "All" && p.figure ? [spanLabel(p.figure, project) + " · " + p.figure.degrees.split("").join(" – ")] : []),
      ];
      b.textContent = i + 1 + " · " + sound.join("\n");
      b.setAttribute("aria-pressed", String(i === chosen));
      b.onclick = () => {
        chosen = i;
        [...offers.children].forEach((item, j) => item.setAttribute("aria-pressed", String(j === i)));
        audition(candidate(), drop);
      };
      offers.append(b);
    });
    get("actions").hidden = plans.length === 0;
  }
  get("a").onclick = () => audition(project, drop);
  get("b").onclick = () => audition(candidate(), drop);
  get("discard").onclick = () => {
    if (returning) back();
    invalidate();
  };
  get("keep").onclick = () => {
    const work = candidate();
    edit(() => {
      project = work;
    }, "Change kept.");
  };
  const syncScope = choicePads(menu("scope"));
  const syncFit = choicePads(menu("fit"));
  choicePads(menu("span"));
  choicePads(menu("range"));
  function fitControl() {
    syncScope();
    syncFit();
    const scope = menu("scope").value;
    const reply = book.lanes(scope).includes(4);
    const note = get("fit-note");
    get("fit-wrap").hidden = note.hidden = !reply;
    get("drop").hidden = get("ask").hidden || scope !== "All";
    const chords = scope === "All" ? "the written chords" : "the backing chords";
    const style = menu("fit").value;
    note.textContent = style === "free"
      ? "The reply keeps its own harmony."
      : style === "close"
        ? "Every note fits " + chords + "."
        : "The reply follows " + chords + " with up to one passing note per bar.";
  }
  for (const key of ["scope", "span", "fit"])
    menu(key).onchange = () => {
      if (key === "scope") {
        const current = book.writer(clip(), menu("scope").value);
        if (current) fill(current);
      }
      fitControl();
      // Pitch is local. Retain the same seed, selected variation and in-flight request.
      const compare = key === "fit" && plans.length && returning;
      if (returning && !compare) back();
      if (key !== "fit") stopRequest();
      if (plans.length) {
        present();
        if (!get("actions").hidden) {
          if (compare) audition(candidate(), drop);
          trace(compare
            ? "Previewing the same take with your new setting."
            : "Preview the new selection before keeping it.");
        }
      }
      get("apply").textContent = menu("span").selectedIndex ? "Apply to whole song" : "Apply to selection";
    };
  get("apply").onclick = () => {
    const field = input("echo");
    if (!field.reportValidity() || !Number.isInteger(field.valueAsNumber)) return;
    const part = clip();
    // The section entrance can change independently of a kept proposal.
    const previous = book.writer(part, menu("scope").value);
    const plan = {
      groove: menu("groove").value,
      lead: menu("lead").value,
      contour: menu("contour").value,
      color: menu("color").value,
      echo: field.valueAsNumber,
      scope: menu("scope").value,
      seed: previous?.seed ?? seed(),
      transition: previous?.transition ?? part.transition,
      accent: previous?.accent ?? part.accent,
    };

    edit(() => apply(project, plan, false), "Updated the selected parts. The hook keeps its notes.");
  };
  get("clear").onclick = () =>
    edit(() => {
      for (const c of menu("span").selectedIndex ? Object.values(project.clips) : [clip()]) c.changes = [];
    }, "Band and reply restored.");
  /** @param {boolean} ai @param {boolean} transition */
  async function request(ai, transition) {
    document.dispatchEvent(new Event("score-request"));
    invalidate();
    drop = transition;
    if (drop && menu("scope").value !== "All") {
      trace("Select Band + reply to include an exit and arrival in the drop.");
      return;
    }
    if (!heard()) return;
    const n = seed();
    /** @type {SongDecision} */
    let result;
    /** @type {SongFigure|undefined} */
    let motif;
    if (ai) {
      const song = {
        intent: drop ? "transition" : "directions",
        tape: clip().loop ? "loop" : tape().key,
        style: book.writer(clip(), "Drums")?.groove ?? "Original",
        bars: clip().bars,
        bpm: project.bpm,
        meter: tape().meter,
        seed: n,
      };
      const current = clip();
      const request = source.request();
      // A saved loop owns its rhythm and voice. Use the current brief without
      // adding unrelated live-pad voicings when reopening a song.
      if (current.loop) {
        const name = new URLSearchParams(current.loop).get("palette") || "";
        request.call = [...current.call];
        request.palette = source.song.families[name];
        request.brief = source.read().brief;
      }
      const body = JSON.stringify({ ...request, song });
      if (new TextEncoder().encode(body).length > 2048 || !request.brief) {
        trace("Describe the music at the top of Free Play, then try again.");
        return;
      }
      const run = (pending = new AbortController());
      get("trace").setAttribute("aria-busy", "true");
      get("cancel").hidden = false;
      trace("Asking " + proposals.provider + " for " + (drop ? "a drop" : "a direction") + "…");
      const timeout = setTimeout(() => {
        if (pending === run) {
          stopRequest();
          trace("Time limit · Try again or choose Shuffle parts.");
        }
      }, 45000);
      try {
        const value = await proposals.send("/compose", body, run.signal);
        if (run !== pending) return;
        if (drop) {
          if (!book.validFigure(value, figures)) throw Error();
          const {a, b, c, d, length, ...direction} = value;
          motif = { degrees: a + b + c + d, bars: length, lead: direction.lead };
          result = direction;
        } else {
          if (!book.validDecision(value, directions)) throw Error();
          result = value;
        }
        proposals.checked(run.signal, drop ? "Arrangement drop" : "Arrangement");
      } catch (error) {
        if (pending === run) trace(proposals.recovery(error) + " Try Shuffle parts offline.");
        return;
      } finally {
        clearTimeout(timeout);
        if (pending === run) {
          pending = undefined;
          get("cancel").hidden = true;
          get("trace").setAttribute("aria-busy", "false");
        }
      }
    } else {
      const option = (/** @type {keyof SongDecision} */ key) =>
        directions[key][seed() % directions[key].length];
      result = {
        groove: option("groove"),
        lead: option("lead"),
        color: option("color"),
        contour: option("contour"),
        transition: option("transition"),
        accent: option("accent"),
      };
    }
    chosen = 0;
    const choices = motif ? { ...directions, transition: figures.transition } : directions;
    const line = motif;
    plans = book.variations(result, choices, n).map((plan, i) => {
      if (!line) return plan;
      const [a, b, c, d] = line.degrees;
      const degrees = [line.degrees, d + c + b + a, c + d + a + b][i];
      return { ...plan, figure: { ...line, degrees, lead: plan.lead } };
    });
    if (!heard()) return;
    present();
    const origin = ai ? "1 · " + proposals.provider + ". 2 and 3 · local variations." : "Three local variations.";
    const linked = !menu("span").selectedIndex && !button("detach").disabled;
    trace(linked ? origin + " Linked repeats change together." : origin);
  }
  get("vary").onclick = () => void request(false, false);
  get("ask").onclick = () => void request(true, false);
  get("drop").onclick = () => void request(true, true);
  get("cancel").onclick = stopRequest;
  get("info").textContent = (proposals.hosted ? "Cloudflare AI" : "Your local model") +
    " uses your description and music settings to suggest a take. The studio adds two variations.";
  document.addEventListener("score-offline", (event) => {
    if (!pending) return;
    stopRequest();
    trace(/** @type {CustomEvent<string>} */ (event).detail + " Try Shuffle parts offline.");
  });
  document.addEventListener("score-ai", (event) => {
    const available = /** @type {CustomEvent<boolean>} */ (event).detail === true;
    if (!available) stopRequest();
    get("info").hidden = !available;
    get("ask").hidden = !available;
    fitControl();
  });
  document.addEventListener("score-request", stopRequest);
  document.addEventListener("score-edit", invalidate);
  window.addEventListener("pagehide", stopRequest);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stopRequest();
  });
  if (startWithDrop) {
    clip().transition = "Roll";
    clip().accent = "harbor";
  }
  draw();
}
