(() => {
  /** @param {string} id */
  const el = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @typedef {{steps: [number|null,number[]][], hits: Hit[]}} Result */
  /** @typedef {Result & Patch & {phrase: string, order: string}} Choice */
  /** @type {Score & {orders:Record<string,string>, phrases:Record<string,(number|null)[]>,
   * release:string, takes: Record<string,Record<string,Result>>, taps:Record<number,string>}} */
  const song = JSON.parse(el("data").textContent || "");
  /** @param {number|null} n */
  function pitch(n) {
    if (n === null) return "rest";
    const names = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
    return names[n % 12] + (Math.floor(n / 12) - 1);
  }

  // Stable patches let the transport keep a prepared bar when only the view changes.
  /** @type {Record<string,Record<string,Choice>>} */
  const choices = {};
  for (const [phrase, orders] of Object.entries(song.takes)) {
    choices[phrase] = {};
    for (const [order, bar] of Object.entries(orders)) {
      choices[phrase][order] = {
        ...bar,
        phrase,
        order,
        guitar: [],
        plucks: [],
        branch: "if",
        level: 0,
        attack: 0,
      };
    }
  }
  const tap = studioSound.media(new Audio());
  let selected = choices.Tide.Queue;
  /** @type {Choice|undefined} */
  let previous;
  let step = -1;
  const deck = transport(
    song,
    () => ({ bar: 0, patch: selected, solo: false, dry: false }),
    () => 0,
    (playing, message) => {
      el("play").textContent = playing ? "Ⅱ Pause" : "▶ Play";
      el("notice").textContent = message || "";
      step = -1;
      deck.draw(paint);
    },
    0,
    (take) => /** @type {Choice} */ (take.patch).hits,
  );

  /** @param {Choice} next */
  function choose(next) {
    if (selected === next) return;
    previous = selected;
    selected = next;
    if (previous.phrase !== selected.phrase)
      for (const preview of orderPreviews) contour(preview.art, preview.order);
    step = -1;
    tap.pause();
    if (deck.playing()) deck.revise();
    else deck.seek(0);
    paint();
  }

  /** @type {{art:HTMLElement,order:string}[]} */
  const orderPreviews = [];
  /** @param {string} name */
  function graphic(name) {
    const art = document.createElement("span");
    art.className = "art";
    art.setAttribute("aria-hidden", "true");
    if (song.orders[name]) orderPreviews.push({ art, order: name });
    contour(art, name);
    return art;
  }

  /** @param {HTMLElement} art @param {string} name */
  function contour(art, name) {
    const notes = song.phrases[name] ?? song.takes[selected.phrase][name].steps.map(([n]) => n);
    art.replaceChildren();
    for (const note of notes) {
      const bar = document.createElement("i");
      bar.style.height = (note === null ? 2 : note - 47) + "px";
      art.append(bar);
    }
  }

  /** @param {"phrase"|"order"} field @param {string[]} names @param {HTMLElement} panel */
  function selector(field, names, panel) {
    const cube = /** @type {HTMLButtonElement} */ (panel.querySelector(".cube"));
    const solid = document.createElement("span");
    solid.className = "solid";
    solid.setAttribute("aria-hidden", "true");
    cube.append(solid);
    const colors = field === "phrase" ? ["mint", "coral", "lilac", "gold"] : ["gold", "lilac"];
    const options = names.map((name, i) => {
      const option = document.createElement("button");
      const label = document.createElement("span");
      label.textContent = name;
      if (field === "order") {
        const hint = document.createElement("b");
        hint.textContent = i ? "Last in, first out" : "First in, first out";
        label.append(hint);
      }
      option.style.setProperty("--accent", "var(--" + colors[i] + ")");
      option.append(label, graphic(name));
      option.onclick = () => select(i);
      panel.querySelector(".options")?.append(option);
      return option;
    });
    for (let i = 0; i < 4; i++) {
      const face = document.createElement("span");
      face.className = "face";
      face.style.setProperty("--turn", 90 * i + "deg");
      face.style.setProperty("--accent", "var(--" + colors[i % names.length] + ")");
      const name = names[i % names.length];
      face.append(graphic(name), name);
      solid.append(face);
    }
    let turn = 0;
    /** @param {number} index */
    function select(index) {
      const i = (index + names.length) % names.length;
      const name = names[i];
      for (const [j, button] of options.entries()) button.setAttribute("aria-pressed", String(i === j));
      cube.setAttribute("aria-label", "Turn " + (field === "order" ? "Python order" : "motif") + ", " + name);
      turn += index - names.indexOf(selected[field]);
      solid.style.setProperty("--angle", -90 * turn + "deg");
      choose(field === "order" ? choices[selected.phrase][name] : choices[name][selected.order]);
    }
    select(names.indexOf(selected[field]));
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    /** @type {{id:number, x:number, y:number, moved:boolean}|null} */
    let start = null;
    let ignoreClick = false;
    cube.onpointerdown = (e) => {
      if (!e.isPrimary || e.button !== 0 || start) return;
      ignoreClick = false;
      start = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false };
      cube.setPointerCapture(e.pointerId);
    };

    // Keep a drag that returns to its origin distinct from a tap.
    /** @param {PointerEvent} e */
    function preview(e) {
      if (start?.id !== e.pointerId) return 0;
      const dx = e.clientX - start.x;
      const dy = e.clientY - start.y;
      if (Math.hypot(dx, dy) >= 6) start.moved = true;
      if (!start.moved) return 0;
      const sideways = Math.abs(dx) > Math.abs(dy);
      const ready = sideways && Math.abs(dx) >= 12;
      cube.dataset.drag = ready ? "ready" : "preview";
      if (!reduced.matches)
        solid.style.setProperty("--drag", (sideways ? Math.max(-76, Math.min(76, 2 * dx)) : 0) + "deg");
      return ready ? -Math.sign(dx) : 0;
    }
    function release() {
      if (!start) return;
      const { id } = start;
      start = null;
      delete cube.dataset.drag;
      solid.style.removeProperty("--drag");
      if (cube.hasPointerCapture(id)) cube.releasePointerCapture(id);
      // Browsers can send a click after pointerup. A fresh press re-arms it.
      ignoreClick = true;
    }
    cube.onpointermove = preview;
    cube.onpointercancel = cube.onlostpointercapture = (e) => {
      if (start?.id === e.pointerId) release();
    };
    window.addEventListener("blur", release);
    window.addEventListener("pagehide", release);
    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape") release();
    });
    cube.onpointerup = (e) => {
      if (start?.id !== e.pointerId) return;
      const direction = preview(e);
      const step = start.moved ? direction : 1;
      release();
      if (step) select(names.indexOf(selected[field]) + step);
    };
    cube.onclick = (e) => {
      if (!ignoreClick || !e.detail) select(names.indexOf(selected[field]) + 1);
    };
    cube.onkeydown = (e) => {
      const d = ["ArrowDown", "ArrowLeft"].includes(e.key)
        ? -1
        : ["ArrowUp", "ArrowRight"].includes(e.key)
          ? 1
          : 0;
      if (d) {
        e.preventDefault();
        select(names.indexOf(selected[field]) + d);
      }
    };
  }

  /** @param {number} i */
  function single(i) {
    deck.stop();
    deck.seek(0);
    step = i;
    tap.pause();
    const [note] = selected.steps[step];
    el("stepped").textContent = "Step " + step + " · " + pitch(note);
    if (note !== null) {
      tap.src = "data:audio/wav;base64," + song.taps[note];
      void tap.play().catch((error) => {
        if (error.name !== "AbortError")
          el("notice").textContent = "Check audio access and try the step again.";
      });
    }
    paint();
  }
  const pads = selected.steps.map((_, i) => {
    const button = document.createElement("button");
    button.onclick = () => single(i);
    el("pads").append(button);
    return button;
  });
  /** @param {Choice|undefined} before */
  function difference(before) {
    if (!before) return "Switch to Stack to hear the same notes in reverse. The rests stay in place.";
    const i = selected.steps.findIndex(([n], j) => n !== before.steps[j][0]);
    const change = [
      before.phrase === selected.phrase ? "" : before.phrase + " → " + selected.phrase,
      before.order === selected.order ? "" : before.order + " → " + selected.order,
    ]
      .filter(Boolean)
      .join(" · ");
    if (i < 0) return change + " · Same melody";
    return (
      change +
      " · Step " +
      i +
      " changes from " +
      pitch(before.steps[i][0]) +
      " to " +
      pitch(selected.steps[i][0]) +
      "."
    );
  }

  let bar = selected,
    last = -2,
    target = selected;
  function paint() {
    const position = deck.position();
    if (deck.playing()) deck.draw(paint);
    const current = /** @type {Choice} */ (position.take.patch);
    const index = deck.playing() || position.offset ? position.slot : step;
    if (bar === current && index === last && target === selected) return;
    if (bar !== current || last === -2 || target !== selected) {
      const before = current === selected ? previous : current;
      const queued = current === selected ? "" : "Queued · ";
      el("difference").textContent = queued + difference(before);
      el("playing").textContent = selected.phrase + " / " + selected.order;
      el("title").textContent =
        current.phrase +
        " · " +
        current.order +
        (current.order === "Queue" ? " from the left" : " from the right");
      el("operation").textContent = song.orders[current.order];
      for (const [i, button] of pads.entries()) {
        const label = document.createElement("b");
        label.textContent = String(i);
        const note = pitch(selected.steps[i][0]);
        button.replaceChildren(label, note);
        button.setAttribute("aria-label", "Step " + i + ", " + note);
      }
    }
    bar = current;
    last = index;
    target = selected;
    pads.forEach((button, i) => {
      if (index === i && current === selected) button.setAttribute("aria-current", "step");
      else button.removeAttribute("aria-current");
    });
    const [note, waiting] =
      index < 0 ? [null, song.phrases[current.phrase].filter((n) => n !== null)] : current.steps[index];
    const midi = note === null ? "" : " (MIDI " + note + ")";
    el("label").textContent =
      index < 0 ? "Waiting in the deque" : "After step " + index + " · " + pitch(note) + midi;
    el("position").textContent = index < 0 ? "Ready" : "Step " + index;
    el("waiting").replaceChildren(
      ...waiting.map((n) => {
        const token = document.createElement("span");
        token.textContent = String(n);
        return token;
      }),
    );
    if (!waiting.length) el("waiting").textContent = "Empty";
  }

  el("source").textContent = song.release;
  const panels = el("controls").children;
  selector("phrase", Object.keys(song.phrases), /** @type {HTMLElement} */ (panels[0]));
  selector("order", Object.keys(song.orders), /** @type {HTMLElement} */ (panels[1]));
  const views = el("view").querySelectorAll("button");
  for (const [i, button] of views.entries())
    button.onclick = () => {
      views.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
      el("controls").classList.toggle("cubes", i === 1);
      el("turn").hidden = !i;
      for (const cube of document.querySelectorAll(".cube")) /** @type {HTMLElement} */ (cube).hidden = !i;
    };
  el("play").onclick = () => {
    tap.pause();
    if (deck.playing()) deck.stop();
    else void deck.start();
  };
  el("next").onclick = () => single((last + 1) % pads.length);
  paint();

  offerPhrase(
    () => deck.phrase("Which end plays first?", selected.phrase + " · " + selected.order),
    () => {
      tap.pause();
      deck.stop();
    },
  );
})();
