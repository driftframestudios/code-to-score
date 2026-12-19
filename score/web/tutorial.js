// A camera cue only locates a control. Playing, editing and asking a model
// stay with the musician, including when the studio is open from disk.
(() => {
  /** @param {string} id */
  const at = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @typedef {[target:string,title:string,caption:string]} Cue */
  /** @type {Cue[]} */
  const song = [
    ["start", "Start the band", "Press Play to hear both parts. Leave Loop on while you try different rhythms."],
    ["call", "Leave a gap", "Tap a numbered pad to add or remove a note. Leave at least one step open for the reply."],
    ["reply", "Follow the answer", "Diamonds mark the reply. In Answer view, choose Arpeggio and compare Open rise with Skip and settle."],
    ["live-turn", "Drop into the next bar", "Tap Roll for a rising snare or Rewind to hear the band turn back. Repeat plays that effect again."],
    ["drop", "Shape a drop", "Choose a style and length, then press Play drop. One beat of silence leaves a gap before the band returns."],
    ["brief", "Give the band a direction", "Choose Drive for a reply in every gap or Space for a single note. With AI connected, describe the backing you want."],
    ["key", "Move the band together", "Tap a nearby key on the arc. Listen for the melody and bass shifting together."],
    ["wheel", "Play a chord one note at a time", "Choose Tour and press Play. Tap the fourth colored step to change just that note. Double speed plays the pattern twice per bar."],
    ["fill", "Lead into the next phrase", "Choose a drum fill. The marks show the last beat of bars 4 and 8. Listen for the space before the band returns."],
    ["tapes", "Choose a band", "Browse the tapes, then open one to start a song. In Cirrus, mute Reply to hear the call on its own."],
    ["map", "Build the song", "Pick a section. Play from selected section starts there. Try changing its length, then listen for the next section coming in."],
    ["turn", "Try a transition", "Exit shapes the end of the previous section. Choose an arrival and choose Hear the transition to hear both sides."],
    ["options", "Remix one part", "Choose Drums and Selected section. Shuffle parts gives you three ideas to preview. Apply this preview adds your pick to the song."],
    ["rings", "Hear two answers", "Play A and B. A line joins notes that match on both rings. Choose a rule for B to change the inner ring."],
  ];
  /** @type {Cue[]} */
  const lab = [
    ["#cassette", "Hear the reference", "Choose a tape and press Listen. In Glass reply, listen for the space between the guitar and the plucks."],
    ["#topics", "Trace a recorded decision", "Select Retrieval. The search picks a phrase for the band. Listen for the pluck just before the next bar."],
    ["#alternate", "Compare the takes", "Play both versions to hear the difference. Checking the notes brings back a pluck at 1.75 seconds in Retrieval."],
    ["#topics", "Simulate a late reply", "Choose Latency, then try 3.80 s and 3.91 s. At the cutoff the band carries on alone. Both examples use recordings."],
    ["#guide", "Read the Python", "The guide follows the selected example. In Latency, see why the player reserves 90 milliseconds before bar three."],
    ["rings", "Test your own rhythm", "Play A for your current reply. Play B for the alternative. Compare the outer and inner rings on the first bar."],
    ["trials", "Inspect the gaps", "Space takes the last gap. Ripple fills every gap. With one gap left both rules play the same rhythm."],
  ];
  const studio = /** @type {HTMLIFrameElement} */ (at("instrument"));
  const deck = at("tutorial"), frame = at("tutorial-frame");
  const launches = document.querySelectorAll("button[data-tutorial]");
  const back = /** @type {HTMLButtonElement} */ (at("cue-prev"));
  const next = at("cue-next");
  const origin = location.protocol === "file:" ? "*" : location.origin;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  let serial = 0, step = 0, ready = false;
  /** @type {Cue[]} */
  let cues = [];
  /** @type {HTMLElement|undefined} */
  let launch;
  let title = "";

  /** @type {Record<string, string>} */
  const listeningTips = {
    freeplay: "Tap a rhythm and change Answer view. The picture follows the reply while your part keeps playing.",
    glyphs: "Add a flaming heart. It takes one beat, even though several characters form the symbol. The cue sheet marks where that beat falls in a film.",
    listening: "Choose Replay rules and compare the two arrangers. Listen for the pickup into bar two.",
    phase: "Switch from Even eighths to Three in four beats. Watch the mint notes meet the gold pulse.",
    voicing: "Compare Nearest motif and Local rule. Listen for a pitch that both versions hold.",
    interlock: "Switch schedules with the same arrivals. Listen for the first guitar note in bar two.",
    stream: "Compare Stream and Batch. Which notes can start before the whole phrase arrives?",
    arpeggio: "Press Play and follow the notes around the wheel. Switch to Together to hear the chord all at once.",
    modulation: "Set Pad control to Filter cutoff. Press Play, choose Reverse mapping, then add items. Listen for the chord to darken as the queue grows.",
    relay: "Choose Join voices. Solo the replies and listen for where the two parts meet.",
    atlas: "Follow one note from the list into the tree. Look for its neighbors in the graph.",
    windows: "Slide the window across the cut at index 8. Listen for the four notes G B D E in order.",
    tapes: "Choose a film and Solo part. Change the Python decision and listen for the difference.",
    families: "Copy A to B, then change one instrument. Play both to hear which settings they share.",
    routing: "Solo the fill. Compare sending the beat to one player with sending it to both.",
    patchbay: "Swap the gate and delay. Audition both orders and listen for the last echo.",
    afterglow: "Compare Original and Shaped at the return of the drums. Follow the high plucks.",
    duet: "Record two bars. Choose Make an echo and audition the gold notes against your rhythm.",
    decisions: "Isolate the plucks and compare the recorded offer with your variation.",
    patterns: "Build a loop. Trace a note back to the Python expression that placed it.",
    soundscapes: "Choose Edit from the playing bar, then Loop passage. Edit the passage while the band plays.",
    sketch: "Write a preview and compare it with the part you kept. Choose Explain the first note to trace a choice.",
    "window-seat": "Loop bars 9 and 10. Shift the reply until a pluck meets the guitar.",
    selector: "Switch from Lists to Cubes. Follow the first note out of the collection.",
    rack: "Turn the delay dial. Compare Draft and Plain to hear how far the echo trails the note.",
    seven: "Choose One eighth earlier. Listen for the pickup shifting inside the seven-step bar.",
    "one-space-left": "Compare Wait and Drop newest. Listen for whether the third note plays after a space opens.",
    "one-note-early": "Edit the list while it plays. Listen for when the new pitch first enters the phrase.",
  };

  // A gallery follows the current filter, including its original ordering.
  function gallery() {
    /** @type {Cue[]} */
    const scenes = [["#filters", "Find an instrument", "Choose a group to explore. Use Next to browse that group. Open a card to play it."]];
    for (const card of document.querySelectorAll("#players a[data-room]")) {
      const name = Array.from(card.childNodes).find(n => n.nodeType === Node.TEXT_NODE)?.textContent?.replace(" →", "") || "";
      const room = card.getAttribute("data-room") || "";
      scenes.push(['[data-room="' + room + '"]', name, listeningTips[room] || card.querySelector("p")?.textContent || ""]);
    }
    scenes.push(["#film-scenes", "Compare takes in the film tour", "Follow a phrase through a tape cut, a drum roll and a late reply. Each scene pairs two takes with a Python edit."]);
    return scenes;
  }

  /** @param {DOMRect} rect @param {boolean} travel */
  function light(rect, travel) {
    if (!rect.width || !rect.height) {
      frame.hidden = true;
      return;
    }
    Object.assign(frame.style, {
      left: rect.left + "px", top: rect.top + scrollY + "px",
      width: rect.width + "px", height: rect.height + "px",
    });
    frame.hidden = false;
    if (!travel) return;
    const inset = (document.querySelector("header")?.offsetHeight || 0) + 16;
    const available = deck.getBoundingClientRect().top - inset - 16;
    const top = scrollY + rect.top - inset - Math.max(0, (available - rect.height) / 2);
    document.dispatchEvent(new Event("studio-jump"));
    scrollTo({ top, behavior: reduce.matches ? "instant" : "smooth" });
  }

  let move = false;
  function locate(travel = false) {
    if (deck.hidden) return;
    const [shot] = cues[step];
    const request = ++serial;
    if (shot.startsWith("#") || shot.startsWith("[")) {
      move = false;
      const target = document.querySelector(shot);
      if (target) light(target.getBoundingClientRect(), travel);
      else frame.hidden = true;
    } else {
      move ||= travel;
      studio.contentWindow?.postMessage({kind: "tutorial-locate", shot, request, reveal: travel}, origin);
    }
  }
  window.addEventListener("message", (event) => {
    if (event.source !== studio.contentWindow || (origin !== "*" && event.origin !== origin)) return;
    const data = event.data;
    if (deck.hidden) return;
    if (data?.kind === "tutorial-close") return close();
    if (data?.kind !== "tutorial-frame" || data.request !== serial) return;
    const { left, top, width, height } = data;
    if (![left, top, width, height].every(x => Number.isFinite(x) && x >= 0 && x <= 20000)) return;
    requestAnimationFrame(() => {
      if (deck.hidden || data.request !== serial) return;
      const box = studio.getBoundingClientRect();
      light(new DOMRect(box.left + left, box.top + top, width, height), move);
      move = false;
    });
  });

  function close(keyboard = false) {
    move = false;
    const restore = deck.contains(document.activeElement);
    frame.hidden = deck.hidden = true;
    if (restore && launch) {
      launch.focus({ preventScroll: true });
      // Keyboard users need a visible focus ring. A tap leaves the score in place.
      if (keyboard) launch.scrollIntoView({ block: "center", behavior: "instant" });
    }
    launch = undefined;
  }
  /** @param {number} index */
  function show(index) {
    step = index;
    const [, name, caption] = cues[step];
    at("cue-count").textContent = title + " · " + (step + 1) + "/" + cues.length;
    at("cue-name").textContent = name;
    at("cue-text").textContent = caption;
    back.disabled = !step;
    next.textContent = step + 1 === cues.length ? "Done" : "Next →";
    deck.style.setProperty("--progress", ((step + 1) * 100 / cues.length) + "%");
    deck.hidden = false;
    if (!step) next.focus({ preventScroll: true });
    locate(true);
  }
  function expose() {
    for (const button of launches) {
      if (!(button instanceof HTMLButtonElement)) continue;
      const route = button.dataset.tutorial;
      button.hidden = !ready && route !== "rooms";
      button.onclick = () => {
        launch = button;
        cues = route === "song" ? song : route === "lab" ? lab : gallery();
        title = route === "song" ? "Free Play" : route === "lab" ? "AI Lab" : "Instruments";
        show(0);
      };
    }
  }
  expose();
  studio.addEventListener("workbench-ready", () => {
    ready = true;
    expose();
  });
  at("filters").addEventListener("click", () => {
    if (launch?.dataset.tutorial === "rooms") {
      cues = gallery();
      show(0);
    }
  });
  back.onclick = () => show(step - 1);
  next.onclick = (event) => step + 1 === cues.length ? close(event.detail === 0) : show(step + 1);
  at("cue-close").onclick = (event) => close(event.detail === 0);
  window.addEventListener("keydown", (event) => {
    if (!deck.hidden && event.key === "Escape" && !document.querySelector(":popover-open")) close(true);
  });
  document.querySelector("header nav")?.addEventListener("click", () => {
    if (!deck.hidden) close();
  });
  let width = innerWidth;
  window.addEventListener("resize", () => {
    if (width === innerWidth) return;
    // A landscape frame can widen the mobile viewport during a portrait turn.
    // Keep it hidden until the new bounds are in place.
    frame.hidden = true;
    width = innerWidth;
    locate(true);
  });
  observeStudioLayout(() => locate(), document.body, studio);
})();
