// The request owns its lifetime. The record is decorative, independent of musical time.
const aiChoices = {
  drop: "Writing four notes and fitting a transition to your loop.",
  freeplay: "Choosing a groove and a reply for your music.",
  listening: "Choosing a phrase for each take. Python checks the notes and mixes both.",
  duet: "Choosing how the reply follows your melody.",
  voicing: "Choosing an arpeggio for the second chord.",
  sketch: "Choosing a rhythm for each two-bar section.",
};

/** @type {WeakMap<HTMLElement, number>} */
const aiTimers = new WeakMap();

/** @param {HTMLElement} container */
function hideAIWait(container) {
  window.clearInterval(aiTimers.get(container));
  aiTimers.delete(container);
  container.hidden = true;
  container.replaceChildren();
}

/** @param {HTMLElement} container @param {keyof typeof aiChoices} role */
function showAIWait(container, role) {
  hideAIWait(container);
  const started = performance.now();
  container.classList.add("ai-wait");
  container.innerHTML = `
    <svg aria-hidden="true" focusable="false" viewBox="0 0 104 104">
      <circle cx="52" cy="52" r="50" fill="#233aca" stroke="#fff6db" stroke-width="3"/>
      <circle cx="52" cy="52" r="45" fill="#10162c"/>
      <circle cx="52" cy="52" r="42" fill="none" stroke="#8993b4" stroke-width="2" stroke-dasharray="2 4"/>
      <g class="ai-groove">
        ${Array.from({ length: 8 }, (_, i) => `<g transform="rotate(${45 * i} 52 52)">${i % 2
          ? '<path d="M52 12l7 7-7 7-7-7Z" fill="#ffc743"/>'
          : '<circle cx="52" cy="19" r="6" fill="#4fe5cc"/>'}</g>`).join("")}
        <path fill="#ff714b" d="M52 28l6 10 11-3-3 11 10 6-10 6 3 11-11-3-6 10-6-10-11 3 3-11-10-6 10-6-3-11 11 3Z"/>
        <circle cx="52" cy="52" r="10" fill="#fff6db"/>
        <circle cx="52" cy="52" r="5" fill="#10162c"/>
      </g>
      <path d="M96 11v27L78 56" stroke="#fff6db" stroke-linecap="round" stroke-width="5" fill="none"/>
      <circle cx="96" cy="11" r="7" fill="#ff714b"/>
    </svg>
    <div role="status"><b></b><br><span></span>
      <div class="reply-steps" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
    </div>
    <span role="timer" aria-label="Elapsed time"></span>`;
  container.dataset.room = role;
  const title = container.querySelector("b");
  if (title) title.textContent = "Waiting for " + proposals.provider;
  const detail = container.querySelector("span");
  const timer = container.querySelector('[role="timer"]');
  if (!detail || !timer) return;
  detail.textContent = proposals.hosted && role === "listening"
    ? "Choosing two source bars. Your browser plays the matching takes."
    : aiChoices[role];
  container.hidden = false;
  aiTimers.set(container, window.setInterval(() => {
    if (!container.isConnected || container.hidden) return hideAIWait(container);
    timer.textContent = Math.floor((performance.now() - started) / 1000) + " s";
  }, 1000));
}
