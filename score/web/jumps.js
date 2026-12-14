// Keep section links usable before JavaScript, then account for the wrapping header.
(() => {
  const header = document.querySelector("header");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let frame = 0,
    expected = 0,
    goal = 0;
  /** @type {HTMLElement | null} */
  let target = null;

  function release() {
    cancelAnimationFrame(frame);
    frame = 0;
    target = null;
  }

  function inset() {
    return (header?.offsetHeight ?? 0) + Math.min(20, Math.max(10, innerHeight * 0.022));
  }

  /** @param {HTMLElement} section */
  function destination(section) {
    const top = section.getBoundingClientRect().top + scrollY - inset();
    return Math.max(0, Math.min(top, document.documentElement.scrollHeight - innerHeight));
  }

  /** @param {number} y */
  function move(y) {
    scrollTo(0, y);
    expected = scrollY;
  }

  /** @param {number} t */
  function ease(t) {
    return t * t * (3 - 2 * t);
  }

  /** @param {HTMLElement} section @param {boolean} animate */
  function jump(section, animate) {
    release();
    target = section;
    // WebKit can finish native fragment positioning after the first layout.
    section.style.scrollMarginTop = inset() + "px";
    const from = scrollY;
    const start = performance.now();
    goal = destination(section);
    const distance = Math.abs(goal - from);
    const duration = Math.min(690, 320 + 135 * Math.sqrt(distance / innerHeight));
    /** @param {number} now */
    function step(now) {
      const next = destination(section);
      // Re-aim from the current view if a player expands partway through the flight.
      if (animate && Math.abs(next - goal) > 12) return jump(section, true);
      goal = next;
      const t = Math.max(0, (now - start) / duration);
      if (!animate || reduced.matches || t >= 1 || distance < 12) {
        frame = 0;
        move(goal);
        if (section.tabIndex < 0) section.tabIndex = -1;
        section.focus({ preventScroll: true });
        return;
      }
      // Coast a few pixels past the mark, even on a long jump, then ease back.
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
  document.addEventListener("click", (event) => {
    if (event.defaultPrevented || event.button) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target instanceof Element && event.target.closest('a[href^="#"]');
    if (!(link instanceof HTMLAnchorElement) || link.target || link.hasAttribute("download")) return;
    const section = document.getElementById(link.hash.slice(1));
    if (!section) return;
    if (link.hash !== location.hash) history.pushState(history.state, "", link.hash);
    event.preventDefault();
    jump(section, true);
  });

  // A delayed instrument can move later sections. Yield on the first sign of user input.
  const layout = new ResizeObserver(() => {
    if (target && !frame) {
      goal = destination(target);
      move(goal);
    }
  });
  layout.observe(document.body);
  if (header) layout.observe(header);
  // Wheel and touch input inside the instrument can scroll the parent without bubbling.
  window.addEventListener("scroll", () => {
    if (target && Math.abs(scrollY - expected) > 1 && Math.abs(destination(target) - goal) < 1) release();
  });
  for (const type of ["pointerdown", "touchstart", "wheel", "keydown", "blur", "pagehide"])
    window.addEventListener(type, release, { passive: true });
  window.addEventListener("popstate", restore);
  window.addEventListener("hashchange", restore);
  restore();
})();
