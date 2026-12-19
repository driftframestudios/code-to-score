(() => {
  /** @param {string} id */
  const get = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
  /** @typedef {{beats:number[],audio:string}} Clip */
  /** @type {{clips:Record<string,Clip>,rooms:Record<string,[string,string]>,arrival:Record<string,string>,guides:Record<string,string>}} */
  const data = JSON.parse(get("data").textContent || "");

  // Only the home navigation moves. Keep the player, record and jump offsets stable.
  const header = document.querySelector("header");
  if (header) {
    const narrow = matchMedia("(max-width: 600px), (max-width: 1000px) and (max-height: 500px)");
    const tutorial = get("tutorial");
    const hideAfter = 48, revealAfter = 14;
    let pivot = 0, limit = 0, height = 0, tucked = false;
    function showNavigation() {
      tucked = false;
      header?.classList.remove("tucked");
      pivot = Math.max(0, scrollY);
    }
    function trackScroll() {
      const y = Math.max(0, Math.min(limit, scrollY));
      if (y <= height || !tutorial.hidden || header?.matches(":focus-within")) {
        if (tucked) showNavigation();
        pivot = y <= height ? 0 : y;
      } else if (tucked) {
        pivot = Math.max(pivot, y);
        if (pivot - y >= revealAfter) showNavigation();
      } else {
        pivot = Math.min(pivot, y);
        if (y - pivot >= hideAfter) {
          header?.classList.add("tucked");
          tucked = true;
          pivot = y;
        }
      }
    }
    function listen() {
      showNavigation();
      window.removeEventListener("scroll", trackScroll);
      if (narrow.matches) window.addEventListener("scroll", trackScroll, { passive: true });
    }
    const measureHeader = () => {
      limit = Math.max(0, document.documentElement.scrollHeight - innerHeight);
      height = header.offsetHeight;
    };
    observeStudioLayout(measureHeader, document.body, header);
    window.addEventListener("resize", measureHeader);
    narrow.addEventListener("change", listen);
    header.addEventListener("focusin", showNavigation);
    window.addEventListener("pageshow", listen);
    document.addEventListener("studio-jump", showNavigation);
    listen();
  }
  /** @typedef {[name:string, sample:string, result:string]} Option */
  /** @type {{topic:string,title:string,room:string,action:string,task:string,guide:string,options:Option[]}[]} */
  const lessons = [
    {
      topic: "Retrieval",
      title: "Which riff leads into bar two?",
      room: "windows",
      action: "Search for a riff",
      guide: "ranking",
      task: "Listen for a pluck just before bar two. Musicians call it a pickup.",
      options: [
        ["Top result", "49", "Search put bar 49 first. The plucks stop at step 6."],
        [
          "Check the notes",
          "57",
          "Checking for notes on steps 1 and 7 puts bar 57 first. You hear the pickup at 1.75 seconds.",
        ],
      ],
    },
    {
      topic: "Context window",
      title: "What fits in the prompt?",
      room: "listening",
      action: "Compare recorded takes",
      guide: "context",
      task: "Choose how much source material fits in the prompt. Listen for how that changes the answer.",
      options: [
        [
          "Both sources",
          "89",
          "Both examples fit. The arranger chose bar 89. Listen for two plucks.",
        ],
        [
          "800 bytes",
          "93",
          "Only bar 93 fits in 800 bytes of text. Listen for one pluck on step 3.",
        ],
      ],
    },
    {
      topic: "Latency",
      title: "Will the reply start on time?",
      room: "duet",
      action: "Record a call",
      guide: "duet",
      task: "Choose when the reply arrives. It must be ready before 3.91 seconds so the player has 90 ms to cue bar 3.",
      options: [
        [
          "3.80 s",
          data.arrival[3800],
          "The reply arrived in time. The first glass note plays at 4.25 seconds.",
        ],
        [
          "3.91 s",
          data.arrival[3910],
          "The reply arrived at the cutoff. The band plays on. You can hear late replies separately in the duet.",
        ],
        [
          "4.06 s",
          data.arrival[4060],
          "Bar 3 has started. You hear the band alone, even though the first glass note would come later.",
        ],
      ],
    },
    {
      topic: "Orchestration",
      title: "Does a second worker help?",
      room: "freeplay",
      action: "Arrange your own reply",
      guide: "workers",
      task: "Compare one arranger choosing both parts with two workers splitting the job. Listen for the reply after four seconds.",
      options: [
        [
          "One arranger",
          "mirror",
          "One request used 244 input tokens. The arranger chose Echo and Mirror.",
        ],
        [
          "Two workers",
          "mirror",
          "Two requests used 484 input tokens. Both trials produced identical audio, so both buttons play the same recording.",
        ],
      ],
    },
    {
      topic: "Permissions",
      title: "Can the tool use bar 89?",
      room: "listening",
      action: "Inspect a source",
      guide: "tools",
      task: "The tool suggests bar 89. Choose which bars it can use.",
      options: [
        ["Allow bar 89", "89", "Bar 89 is allowed. Listen for two plucks per bar."],
        [
          "Allow only 93",
          "original",
          "The studio keeps the original part. To use bar 93, the tool would need to suggest it.",
        ],
      ],
    },
  ];
  // Keep both decks empty until a listener asks for a take. Native playback works from file://.
  /** @param {HTMLAudioElement} player @param {Clip} clip */
  function replay(player, clip) {
    if (player.error || player.getAttribute("src") !== clip.audio) player.src = clip.audio;
    else player.currentTime = 0;
    return player.play();
  }
  /** @param {string} id @param {string} message @param {boolean} [loading] */
  function report(id, message, loading = false) {
    const line = get(id);
    line.classList.toggle("is-loading", loading);
    line.textContent = message;
  }
  /** @param {HTMLAudioElement} player @param {string} id @param {string} message */
  function halt(player, id, message) {
    if (!player.paused) player.pause();
    if (get(id).classList.contains("is-loading")) {
      player.removeAttribute("src");
      player.load();
      report(id, message);
    }
  }
  /** @param {string} action */
  function playbackHelp(action) {
    return (location.protocol === "file:"
      ? "Keep the home-audio folder beside index.html. "
      : "Check your connection and allow audio on this site. ") + "Press " + action + " to retry.";
  }
  const audio = studioSound.media(new Audio());
  // One audible preview at a time. Both decks reuse clips the score already owns.
  const sample = studioSound.media(new Audio());
  const cassette = get("cassette");
  let glass = false;
  let preview = 0,
    spin = 0;
  function silence() {
    preview++;
    halt(sample, "listenFor", cue());
    cancelAnimationFrame(spin);
    cassette.classList.remove("running");
    get("listen").textContent = "▶ Listen";
    get("strip").style.setProperty("--position", "0%");
  }
  function follow() {
    if (sample.paused) return;
    if (sample.duration)
      get("strip").style.setProperty("--position", (100 * sample.currentTime) / sample.duration + "%");
    spin = requestAnimationFrame(follow);
  }
  function cue() {
    return glass
      ? "The guitar plays for two bars. Glass notes answer in the next two."
      : "Listen for three plucks per bar. In Window Seat, turn the ring to change when they play.";
  }
  async function listen() {
    pauseStudio();
    stop();
    const ticket = ++preview;
    sample.loop = /** @type {HTMLInputElement} */ (get("again")).checked;
    get("listen").textContent = "■ Stop";
    report("listenFor", glass ? "Loading Glass reply…" : "Loading Window Seat…", true);
    try {
      await replay(sample, data.clips[glass ? "mirror" : "original"]);
      if (preview !== ticket) return;
      report("listenFor", cue());
      cassette.classList.add("running");
      follow();
    } catch {
      if (preview === ticket) {
        silence();
        get("listenFor").textContent = playbackHelp("Listen");
      }
    }
  }
  /** @param {boolean} useGlass */
  function choose(useGlass) {
    const playing = !sample.paused;
    silence();
    glass = useGlass;
    get("glass").setAttribute("aria-pressed", String(glass));
    get("window").setAttribute("aria-pressed", String(!glass));
    cassette.classList.toggle("glass", glass);
    get("title").textContent = glass ? "B  /  Glass reply" : "A  /  Window Seat";
    get("span").textContent = glass ? "4 bars · 8 s" : "2 bars · 4 s";
    get("listenFor").textContent = cue();
    get("edit").setAttribute("href", studioPage(glass ? "duet.html" : "window-seat.html"));
    get("edit").textContent = glass
      ? "Record a call and shape the reply →"
      : "Edit the rings in Window Seat →";
    if (playing) void listen();
  }
  get("window").onclick = () => choose(false);
  get("glass").onclick = () => choose(true);
  get("listen").onclick = () => (sample.paused ? void listen() : silence());
  sample.onended = silence;
  for (const [id, player] of /** @type {[string,HTMLAudioElement][]} */ ([
    ["again", sample],
    ["cycle", audio],
  ])) {
    const input = /** @type {HTMLInputElement} */ (get(id));
    input.onchange = () => {
      player.loop = input.checked && (player !== audio || !comparing);
    };
  }
  choose(false);
  let current = 0,
    choice = 0,
    frame = 0,
    generation = 0;
  // Each comparison starts at the first bar and plays both full recordings.
  const cycle = /** @type {HTMLInputElement} */ (get("cycle"));
  let other = 1;
  let comparing = false;
  /** @param {HTMLElement} root @param {string} text @param {()=>void} fn */
  function button(root, text, fn) {
    const item = document.createElement("button");
    item.textContent = text;
    item.onclick = fn;
    root.append(item);
    return item;
  }
  const topics = lessons.map((l, i) => button(get("topics"), l.topic, () => show(i, 0, true)));
  function stop() {
    generation++;
    cancelAnimationFrame(frame);
    halt(audio, "result", lessons[current].options[choice][2]);
    get("play").textContent = "▶ Play";
    comparing = false;
    get("alternate").setAttribute("aria-pressed", "false");
    get("roll")
      .querySelectorAll(".now")
      .forEach((n) => n.classList.remove("now"));
  }
  const twoBars = () => lessons[current].guide !== "duet" && lessons[current].guide !== "workers";
  function draw() {
    if (audio.paused) return;
    const step = Math.floor(audio.currentTime * 4);
    Array.from(get("roll").children).forEach((n, k) =>
      n.classList.toggle("now", twoBars() ? k === step % 8 : k === step - 16),
    );
    get("timing").textContent = audio.currentTime.toFixed(2) + " s";
    frame = requestAnimationFrame(draw);
  }
  async function start() {
    silence();
    pauseStudio();
    const id = ++generation;
    audio.loop = !comparing && cycle.checked;
    const [label, key, info] = lessons[current].options[choice];
    get("play").textContent = "■ Stop";
    report("result", "Loading " + label + "…", true);
    try {
      await replay(audio, data.clips[key]);
      if (id === generation) {
        report("result", comparing ? (choice ? "B · " : "A · ") + label + " — " + info : info);
        draw();
      }
    } catch {
      if (id === generation) {
        stop();
        get("result").textContent = playbackHelp("Play");
      }
    }
  }
  /** @param {number} index @param {number} next @param {boolean} redraw */
  function show(index, next, redraw) {
    const playing = !audio.paused;
    stop();
    if (redraw) other = 1;
    if (next) other = next;
    current = index;
    choice = next;
    share();
    const lesson = lessons[index],
      [, sample, info] = lesson.options[next],
      clip = data.clips[sample];
    get("question").textContent = lesson.title;
    get("task").textContent = lesson.task;
    get("method").textContent = lesson.guide === "duet" ? "Simulated timing" : "Recorded";
    get("practice").textContent = lesson.action + " →";
    get("practice").setAttribute("href", studioPage(lesson.room + ".html"));
    get("result").textContent = info;
    get("guide").setAttribute("href", studioPage(data.guides[lesson.guide]));
    topics.forEach((n, i) => n.setAttribute("aria-pressed", String(index === i)));
    const root = get("options");
    if (redraw) {
      root.replaceChildren();
      lesson.options.forEach(([label], i) => button(root, label, () => show(index, i, false)));
    }
    Array.from(root.children).forEach((n, i) => n.setAttribute("aria-pressed", String(i === next)));
    const slots = twoBars() ? 8 : 16;
    get("roll").replaceChildren();
    for (let i = 0; i < slots; i++) {
      const n = document.createElement("i");
      n.classList.toggle("hit", clip.beats.includes(i));
      n.textContent = String(i);
      get("roll").append(n);
    }
    get("beat").textContent =
      (twoBars() ? "Plucks each bar" : "Reply from bar 3") + " · " + (clip.beats.join(", ") || "rest");
    get("timing").textContent = twoBars() ? "4 s" : "8 s";
    get("alternate").textContent = lesson.options.length > 2
      ? "Play both versions · " + lesson.options[0][0] + " / " + lesson.options[other][0]
      : "Play both versions";
    if (playing) void start();
  }
  get("play").onclick = () => (audio.paused ? void start() : stop());
  function compare(/** @type {number} */ next) {
    stop();
    show(current, next, false);
    comparing = true;
    get("alternate").setAttribute("aria-pressed", "true");
    void start();
  }
  get("alternate").onclick = () => comparing ? stop() : compare(0);
  audio.onended = () => {
    if (comparing && (!choice || cycle.checked)) compare(choice ? 0 : other);
    else stop();
  };
  function pauseBoth() {
    silence();
    stop();
  }
  window.addEventListener("pagehide", pauseBoth);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pauseBoth();
  });
  const params = new URLSearchParams(location.search);
  let setup = studioLink.music(params);
  let group = "All";
  let ready = false;
  function share() {
    if (!ready) return;
    const query = new URLSearchParams(setup);
    if (group !== "All") query.set("group", group);
    if (current || choice) {
      query.set("lesson", lessons[current].guide);
      query.set("take", String(choice));
    }
    studioLink.replace(query);
  }
  const studio = /** @type {HTMLIFrameElement} */ (get("instrument"));
  function pauseStudio() {
    studio.contentWindow?.postMessage({ kind: "studio-pause" }, "*");
  }
  window.addEventListener("message", (event) => {
    if (
      event.source !== studio.contentWindow ||
      (location.protocol !== "file:" && event.origin !== location.origin)
    )
      return;
    const detail = event.data;
    if (detail?.kind === "workbench-ready") studio.dispatchEvent(new Event("workbench-ready"));
    if (
      detail?.kind === "studio-height" &&
      Number.isInteger(detail.height) &&
      detail.height > 200 &&
      detail.height < 20000
    ) {
      if (studio.height !== String(detail.height)) studio.height = String(detail.height);
      const top = detail.sectionTop;
      if (Number.isInteger(top) && top >= 0 && top < detail.height)
        studio.dispatchEvent(
          new CustomEvent("studio-section", { detail: { offset: top, reflow: detail.reflow } }),
        );
    }
    if (detail?.kind === "studio-audio") pauseBoth();
    if (detail?.kind === "studio-tone" && Number.isInteger(detail.tone)) recordTone(detail.tone);
    if (detail?.kind === "studio-mix" && typeof detail.query === "string" && detail.query.length < 380) {
      setup = studioLink.music(new URLSearchParams(detail.query));
      roomLinks();
      share();
    }
  });
  const open = new URLSearchParams(setup);
  open.set("embed", "1");
  function roomLinks() {
    const link = studioPage("freeplay.html") + (setup.size ? "?" + setup : "");
    get("full-play").setAttribute("href", link);
    get("eval-link").setAttribute("href", link + "#evals");
    get("players").querySelector('a[data-room="freeplay"]')?.setAttribute("href", link);
  }
  roomLinks();
  studio.src = studioPage("freeplay.html") + "?" + open;
  const allRooms = Object.keys(data.rooms);
  /** @typedef {{key:string, label:string, symbol:string, rooms:string[]}} InstrumentCategory */
  /** @type {InstrumentCategory[]} */
  const categories = [
    {
      key: "songs", label: "Songs and sound", symbol: "♪",
      rooms: [
        "freeplay", "glyphs", "afterglow", "soundscapes", "window-seat", "seven",
        "rack", "patchbay", "families", "tapes",
      ],
    },
    {
      key: "arpeggios", label: "Arpeggios", symbol: "▂▄▆",
      rooms: ["arpeggio", "stream", "interlock", "voicing", "phase"],
    },
    {
      key: "python", label: "Python patterns", symbol: "{}",
      rooms: [
        "patterns", "windows", "routing", "atlas", "decisions", "selector",
        "modulation", "one-space-left", "one-note-early",
      ],
    },
    {
      key: "ai", label: "AI engineering", symbol: "◇",
      rooms: [
        "freeplay", "listening", "glyphs", "windows", "sketch", "duet", "stream",
        "interlock", "voicing", "relay", "modulation",
      ],
    },
  ];
  /** @param {InstrumentCategory} category */
  function categoryMarker(category) {
    const marker = document.createElement("span");
    marker.className = "category-marker";
    marker.dataset.category = category.key;
    const symbol = document.createElement("span");
    symbol.className = "category-symbol";
    symbol.setAttribute("aria-hidden", "true");
    symbol.textContent = category.symbol;
    marker.append(symbol, category.label);
    return marker;
  }
  /** @param {HTMLElement} art */
  function drawRoom(art) {
    const room = art.dataset.roomArt || "";
    if (room === "arpeggio") {
      art.innerHTML = '<svg viewBox="0 0 640 480">' + figureWheel(["F♯","A♯","C♯","E♯"], [0,1,2,1,3,2,1,2], 4) + "</svg>";
    } else if (Object.hasOwn(camera, room))
      art.innerHTML = roomArt(room, allRooms.indexOf(room)).svg;
  }
  const pictures = typeof IntersectionObserver === "function" ? new IntersectionObserver((items, observer) => {
    for (const {target, isIntersecting} of items) {
      if (isIntersecting && target instanceof HTMLElement && target.isConnected) {
        drawRoom(target);
        observer.unobserve(target);
      }
    }
  }, { rootMargin: "240px" }) : null;
  /** @param {string[]} paths @param {string} [label] */
  function showRooms(paths, label = "All") {
    pictures?.disconnect();
    group = label;
    share();
    get("players").replaceChildren();
    for (const path of paths) {
      const [name, detail] = data.rooms[path];
      const a = document.createElement("a"),
        p = document.createElement("p");
      a.dataset.room = path;
      a.href = path === "freeplay" ? /** @type {HTMLAnchorElement} */ (get("full-play")).href : studioPage(path + ".html");
      a.textContent = name + " →";
      p.textContent = detail;
      const art = document.createElement("span");
      art.dataset.roomArt = path;
      art.setAttribute("aria-hidden", "true");
      a.prepend(art);
      if (pictures) pictures.observe(art);
      else drawRoom(art);
      const memberships = document.createElement("span");
      memberships.className = "room-categories";
      for (const category of categories.filter(item => item.rooms.includes(path))) {
        memberships.append(categoryMarker(category));
      }
      a.append(p, memberships);
      get("players").append(a);
    }
    for (const tab of get("filters").children) {
      tab.setAttribute("aria-pressed", String(tab.getAttribute("data-group") === label));
    }
  }
  /** @param {string} label @param {string[]} paths @param {InstrumentCategory} [category] */
  function addRoomFilter(label, paths, category) {
    const control = button(get("filters"), label, () => showRooms(paths, label));
    control.dataset.group = label;
    if (category) control.replaceChildren(categoryMarker(category));
    const check = document.createElement("span");
    check.className = "selected-filter";
    check.setAttribute("aria-hidden", "true");
    check.textContent = "✓";
    control.prepend(check);
  }
  addRoomFilter("All", allRooms);
  for (const category of categories) {
    addRoomFilter(category.label, category.rooms, category);
  }
  const chosen = categories.find(category => category.label === params.get("group"));
  showRooms(chosen?.rooms ?? allRooms, chosen?.label);
  get("all").onclick = () => showRooms(allRooms);
  const initial = lessons.findIndex((l) => l.guide === params.get("lesson"));
  const first = Math.max(0, initial);
  const option = lessons[first].options.findIndex((_, i) => String(i) === params.get("take"));
  show(first, Math.max(0, option), true);
  ready = true;
  // History moves between sections. Keep the current performance and brief intact.
  window.addEventListener("popstate", share);
})();
