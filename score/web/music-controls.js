// The existing field owns the score value and change event. Pads mirror it on recall.
/** @param {HTMLSelectElement} select
 * @param {Record<string,Hit[]>} [patterns]
 * @param {[number,number]} [span] First and exclusive last audio frame.
 */
function choicePads(select, patterns, span) {
  const label = select.labels[0];
  const group = document.createElement("fieldset");
  group.className = "choice-pads";
  const legend = document.createElement("legend");
  legend.textContent = label.firstChild?.textContent?.trim() || "";
  group.append(legend);
  const row = document.createElement("div");
  group.append(row);
  const radios = Array.from(select.options, (option) => {
    const pad = document.createElement("label");
    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = "pad-" + select.id;
    radio.value = option.value;
    radio.onchange = () => {
      if (!radio.checked) return;
      select.value = radio.value;
      select.dispatchEvent(new Event("change", { bubbles: true }));
    };
    pad.append(radio, option.text);
    if (patterns && span) {
      // Draw from the same onsets as playback, including subdivisions between pads.
      const strip = document.createElement("span");
      strip.className = "hit-strip";
      strip.setAttribute("aria-hidden", "true");
      const [start, end] = span;
      for (const [frame, , left, right] of patterns[option.value]) {
        const hit = document.createElement("i");
        hit.style.left = (100 * (frame - start)) / (end - start) + "%";
        hit.style.height = Math.round(4 + 17 * (left + right)) + "px";
        strip.append(hit);
      }
      pad.append(strip);
    }
    row.append(pad);
    return radio;
  });
  label.hidden = true;
  label.after(group);
  function sync() {
    for (const radio of radios) radio.checked = select.value === radio.value;
  }
  select.addEventListener("change", sync);
  sync();
  return sync;
}

/** @param {HTMLSelectElement} key */
function keyArc(key) {
  const arc = document.createElement("div");
  arc.className = "key-arc";
  arc.setAttribute("role", "group");
  arc.setAttribute("aria-label", "Nearby keys. Tap a key or slide sideways.");
  key.labels[0].before(arc);
  const wrap = (/** @type {number} */ n) => ((n % 12) + 12) % 12;
  function choose(/** @type {number} */ index) {
    if (index === key.selectedIndex) return;
    key.selectedIndex = index;
    key.dispatchEvent(new Event("change", { bubbles: true }));
  }
  const notes = [-2,-1,0,1,2].map((offset) => {
    const button = document.createElement("button");
    button.type = "button";
    button.style.setProperty("--lift", (offset * offset * 5) + "px");
    button.onclick = (event) => {
      if (event.detail && dragged) return;
      choose(wrap(key.selectedIndex + offset));
      if (event.detail === 0) notes[2].focus({preventScroll:true});
    };
    arc.append(button);
    return button;
  });
  function draw(center = key.selectedIndex) {
    notes.forEach((button, i) => {
      const index = wrap(center + i - 2);
      button.textContent = key.options[index].text;
      button.setAttribute("aria-pressed", String(index === key.selectedIndex));
    });
  }
  /** @type {{id:number,x:number,start:number}|undefined} */
  let touch;
  let dragged = false;
  let shown = -1;
  arc.onpointerdown = (event) => {
    if (!event.isPrimary) {
      dragged = true;
      resetArc();
      return;
    }
    if (event.button !== 0) return;
    dragged = false;
    touch = { id:event.pointerId, x:event.clientX, start:key.selectedIndex };
    if (event.target instanceof HTMLElement) event.target.setPointerCapture(event.pointerId);
  };
  function preview(/** @type {PointerEvent} */ event) {
    if (!touch || event.pointerId !== touch.id) return key.selectedIndex;
    const distance = touch.x - event.clientX;
    if (Math.abs(distance) >= 10) dragged = true;
    return wrap(touch.start + Math.round(distance / 44));
  }
  arc.onpointermove = (event) => {
    if (!touch || event.pointerId !== touch.id) return;
    const center = preview(event);
    if (dragged) {
      arc.style.setProperty("--travel", ((event.clientX - touch.x) % 44) / 5 + "px");
      if (shown !== center) draw(center);
      shown = center;
    }
  };
  function resetArc() {
    touch = undefined;
    shown = -1;
    arc.style.removeProperty("--travel");
    draw();
  }
  arc.onpointerup = (event) => {
    if (touch?.id !== event.pointerId) return;
    const index = preview(event);
    if (dragged) choose(index);
    resetArc();
  };
  arc.onlostpointercapture = arc.onpointercancel = (event) => {
    if (touch?.id === event.pointerId) resetArc();
  };
  window.addEventListener("blur", resetArc);
  window.addEventListener("keydown", event => {
    if (touch && event.key === "Escape") {
      dragged = true;
      resetArc();
    }
  });
  draw();
  return resetArc;
}
