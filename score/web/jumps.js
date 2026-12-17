// WebKit can redeliver a parent resize while its child is still being
// measured. Read the latest geometry once, outside the observer delivery.
// The callback also runs on restoration, when the viewport may have changed.
/** @param {()=>void} measure @param {...(Element|null)} nodes */
function observeStudioLayout(measure, ...nodes) {
  let pending = 0;
  function queueLayout() {
    if (pending) return;
    pending = requestAnimationFrame(() => {
      pending = 0;
      measure();
    });
  }
  const observer = new ResizeObserver(queueLayout);
  for (const node of nodes) if (node) observer.observe(node);
  window.addEventListener("pagehide", () => {
    cancelAnimationFrame(pending);
    pending = 0;
  });
  window.addEventListener("pageshow", queueLayout);
}

// The home page owns the scroll when Free Play expands to its natural height.
(() => {
  const header = document.querySelector("header");
  const embedded = document.body.classList.contains("embedded");
  const desktop = matchMedia(
    "(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)",
  );
  const studio = document.getElementById("instrument");
  const menu = document.getElementById("record-menu");
  let frame = 0;
  /** @type {HTMLElement | null} */
  let target = null;

  let followingPlayer = false;

  function release() {
    followingPlayer = false;
    cancelAnimationFrame(frame);
    frame = 0;
    target = null;
  }

  function inset() {
    return header?.offsetHeight ? header.offsetHeight + 12 : 0;
  }

  /** @param {HTMLElement} section */
  function destination(section) {
    const top = section.getBoundingClientRect().top + scrollY - inset();
    return Math.max(0, Math.min(top, document.documentElement.scrollHeight - innerHeight));
  }

  /** @param {number} top */
  function move(top) {
    scrollTo({ top, behavior: "instant" });
    if (studio) document.dispatchEvent(new Event("studio-jump"));
  }

  /** @param {number} t */
  function ease(t) {
    return t * t * (3 - 2 * t);
  }

  // The embedded player measures its own layout, including on file URLs.
  /** @param {HTMLElement} section @param {boolean} reflow */
  function report(section, reflow) {
    parent.postMessage(
      {
        kind: "studio-height",
        height: document.body.offsetHeight,
        sectionTop: Math.round(section.getBoundingClientRect().top + scrollY),
        reflow,
      },
      origin,
    );
  }

  /** @param {HTMLElement} section @param {boolean} animate */
  function jump(section, animate) {
    release();
    if (section instanceof HTMLDetailsElement) section.open = true;
    const focus =
      section instanceof HTMLDetailsElement
        ? section.querySelector(":scope > summary") || section
        : section.querySelector("h1, h2") || section;
    if (focus instanceof HTMLElement) {
      if (focus.tabIndex < 0) focus.tabIndex = -1;
      focus.focus({ preventScroll: true });
    }
    target = section;
    if (embedded) {
      frame = requestAnimationFrame(() => {
        frame = 0;
        report(section, false);
      });
      return;
    }
    const from = scrollY;
    const start = performance.now();
    const distance = Math.abs(destination(section) - from);
    const duration = Math.min(690, 320 + 135 * Math.sqrt(distance / innerHeight));
    /** @param {number} now */
    function step(now) {
      const goal = destination(section);
      const t = Math.max(0, (now - start) / duration);
      if (!animate || !desktop.matches || t >= 1 || distance < 12) {
        frame = 0;
        move(goal);
        return;
      }
      const delta = goal - from;
      const extra = Math.sign(delta) * Math.min(9, Math.abs(delta) * 0.03);
      const travel = ease(Math.min(1, t / 0.76));
      const settle = ease(Math.max(0, (t - 0.76) / 0.24));
      move(from + delta * travel + extra * (travel - settle));
      frame = requestAnimationFrame(step);
    }
    step(start);
  }

  function restore() {
    release();
    const section = document.getElementById(location.hash.slice(1));
    if (section) frame = requestAnimationFrame(() => jump(section, false));
  }

  // Only named destinations travel between the page and the mounted player.
  // The brief, arrangement and playback stay in the same document.
  const shortcuts = ["call-panel", "request", "arrangement", "transitions", "loop-mixer", "arp-rack", "directions", "evals", "discoveries"];
  // Offer edits in place only where the workbench is mounted.
  const anchor = menu?.querySelector('[data-section="arrangement"]');
  for (const [id, label] of [
    ["loop-mixer", "Change drums and bass"],
    ["arp-rack", "Play the arpeggiator"],
    ["directions", "Remix a section or add a drop"],
    ["evals", "Compare replies in Evals Lab"],
    ["discoveries", "Sound badges · hear your finds"],
  ]) {
    const link = document.createElement("a");
    link.href = "freeplay.html#" + id;
    link.dataset.section = id;
    link.textContent = label;
    anchor?.before(link);
  }
  const origin = location.protocol === "file:" ? "*" : location.origin;
  let mounted = false;
  studio?.addEventListener("workbench-ready", () => {
    mounted = true;
  });
  if (embedded) {
    // File previews have opaque origins. Send only the geometry of known
    // tutorial controls, never a selector, field value or visitor input.
    window.addEventListener("keydown", (event) => {
      if (event.key === "Escape") parent.postMessage({ kind: "tutorial-close" }, origin);
    });
    const shots = new Map([
      ["start", "#play"], ["call", "#taps"], ["reply", "#reply-taps"], ["live-turn", "#turn-pads"],
      ["drop", "#turn-rack"], ["wheel", "#arp-steps"], ["brief", "#music-words"], ["tapes", ".song-library"], ["key", ".key-arc"], ["fill", "fieldset:has([name=pad-fill])"],
      ["map", "#song-map"], ["turn", "#transitions .song-row"], ["options", "#directions .song-row"],
      ["rings", ".lab-record .lab-row:has(#lab-a)"], ["trials", "#lab-options"],
    ]);
    window.addEventListener("message", (event) => {
      if (event.source !== parent || (origin !== "*" && event.origin !== origin)) return;
      if (event.data?.kind !== "tutorial-locate") return;
      const { shot, request } = event.data;
      const selector = shots.get(shot);
      if (!selector || !Number.isSafeInteger(request)) return;
      const node = document.querySelector(selector);
      if (!(node instanceof HTMLElement)) return;
      const panel = node.closest("details");
      if (panel && !panel.open && event.data.reveal === true) {
        panel.open = true;
        // Size the parent first. Otherwise scroll anchoring can shift the
        // new target by the height of the expanded lab on a short screen.
        parent.postMessage({ kind: "studio-height", height: document.body.offsetHeight }, origin);
      }
      const { left, top, width, height } = node.getBoundingClientRect();
      parent.postMessage({ kind: "tutorial-frame", request, left, top, width, height }, origin);
    });
    window.addEventListener("message", (event) => {
      if (event.source !== parent || (origin !== "*" && event.origin !== origin)) return;
      if (event.data?.kind !== "studio-open" || !shortcuts.includes(event.data.id)) return;
      const section = document.getElementById(event.data.id);
      if (section) jump(section, false);
    });
  }
  for (const link of menu?.querySelectorAll("a[data-section]") ?? []) {
    const id = link.getAttribute("data-section");
    if (!id || !shortcuts.includes(id)) continue;
    if (!studio) link.setAttribute("href", "#" + id);
    else
      link.addEventListener("click", (event) => {
        if (!(event instanceof MouseEvent) || !plainClick(event) || !mounted) return;
        if (!(studio instanceof HTMLIFrameElement) || !studio.contentWindow) return;
        event.preventDefault();
        menu?.hidePopover();
        release();
        studio.contentWindow.postMessage({ kind: "studio-open", id }, origin);
      });
  }

  /** @param {MouseEvent} event */
  function plainClick(event) {
    return !(
      event.defaultPrevented ||
      event.button ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    );
  }

  document.addEventListener("click", (event) => {
    if (!plainClick(event)) return;
    const link = event.target instanceof Element && event.target.closest('a[href^="#"]');
    if (!(link instanceof HTMLAnchorElement) || link.target || link.hasAttribute("download")) return;
    const section = document.getElementById(link.hash.slice(1));
    if (!section) return;
    if (menu?.contains(link)) menu.hidePopover();
    if (!embedded && !desktop.matches) {
      // Let touch browsers navigate normally. Also align repeat taps, which
      // produce no hashchange, after the browser has positioned the fragment.
      release();
      frame = requestAnimationFrame(() => jump(section, false));
      return;
    }
    if (link.hash !== location.hash) {
      try {
        history.pushState(history.state, "", link.hash);
      } catch {
        // File previews and throttled history can still follow native links.
        return;
      }
    }
    event.preventDefault();
    jump(section, true);
  });

  // Re-align when a slow instrument moves the catalog. Explicit user input
  // interrupts the animation. Inertial scroll events alone never cancel it.
  observeStudioLayout(() => {
    const style = document.documentElement.style;
    const value = inset() + "px";
    if (style.getPropertyValue("--jump-inset") !== value) style.setProperty("--jump-inset", value);
    if (!target || frame) return;
    if (embedded) report(target, true);
    else move(destination(target));
  }, document.body, header);
  for (const type of ["pointerdown", "touchstart", "wheel", "keydown", "blur", "pagehide"])
    window.addEventListener(type, release, { passive: true });
  studio?.addEventListener("studio-section", (event) => {
    // A queued resize after a new tap or scroll must not reclaim the page.
    const { offset, reflow } = /** @type {CustomEvent<{offset:number,reflow:boolean}>} */ (event).detail;
    if (reflow && !followingPlayer) return;
    release();
    followingPlayer = true;
    move(studio.getBoundingClientRect().top + scrollY + offset - inset());
  });
  window.addEventListener("hashchange", restore);
  restore();
})();
