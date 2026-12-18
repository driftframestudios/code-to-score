{
  // Only the local studio assembles this panel. The score and the runner have separate lifetimes.
  const panel = el("soundcheck");
  const runtime = select("model-runtime"),
    profile = select("model-profile");
  const options = select("model-options"),
    mode = select("model-mode");
  const report = (message) => (el("model-status").textContent = message);
  const emptyCatalog = "Load a chat model in the selected runner, then choose Find models. Use Quick mix to keep composing.";
  const labels = {
    harmony: "Chords",
    bass: "Bass",
    groove: "Drums",
    direction: "Arpeggio",
    reply: "Reply rhythm",
  };
  let ports = {};
  let isolated = false, cleanupPending = false;
  let saved = [],
    matches = [],
    job,
    demo,
    sampleSource,
    audition = 0;
  const chips = el("model-marks");
  for (const index of slots) chips.append(document.createElement("i"));

  function mark(plan) {
    const answer = plan ? song.replies[plan.reply][mask([0, 3, 6]) - 1] : [];
    slots.forEach(
      (i) =>
        (chips.children[i].className = [0, 3, 6].includes(i) ? "lead" : answer.includes(i) ? "answer" : ""),
    );
  }
  mark();

  function busy(value) {
    panel.classList.toggle("busy", value);
    el("model-cancel").hidden = !value;
    for (const control of panel.querySelectorAll("select,button")) {
      if (control.id === "model-cancel" || control.id === "model-offline") continue;
      control.disabled = cleanupPending || value || (control instanceof HTMLSelectElement && !control.options.length);
    }
  }
  function stopTest() {
    audition++;
    sampleSource?.stop();
    sampleSource = undefined;
  }
  function stopJob() {
    if (!job) return;
    job.abort();
    clearTakes();
    job = undefined;
    busy(false);
    report("Request stopped. Your arrangement is still available.");
  }
  function clearTakes() {
    el("model-results").replaceChildren();
    el("model-credit").textContent = "";
  }
  document.addEventListener("score-request", stopJob);
  retireComparison = () => {
    stopJob();
    clearTakes();
  };
  function hints() {
    matches = [];
    el("model-pick").hidden = true;
    if (isolated) {
      el("model-hint").textContent = "Each request starts a fresh Ollama container. Loading the model counts toward the time limit.";
      return;
    }
    el("model-hint").textContent =
      "Port " +
      ports[runtime.value] +
      " · " +
      (runtime.value === "Ollama"
        ? "The studio checks the model’s digital fingerprint and reported memory use."
        : "Use a local server you trust. Discovery reads its model list. Check your available memory before testing.");
  }
  function selections() {
    return Object.fromEntries(
      [...el("model-owners").querySelectorAll("select")].map((control) => [
        control.dataset.part,
        control.value,
      ]),
    );
  }
  // Presets carry only routing IDs and a palette. Never store the brief or schedule an ask on load.
  el("model-save").onclick = () => {
    try {
      localStorage.setItem(
        "studio-routing/v1/" + palette,
        JSON.stringify({ mode: mode.value, owners: selections() }),
      );
      report("Saved the " + palette + " setup in this browser.");
    } catch {
      report("Allow local storage to save this setup.");
    }
  };
  el("model-recall").onclick = () => {
    try {
      const setup = JSON.parse(localStorage.getItem("studio-routing/v1/" + palette) || "null");
      if (!setup) {
        report("Save a setup for " + palette + " first.");
        return;
      }
      const keys = setup.mode === "ensemble" ? Object.keys(labels) : ["A", "B"];
      if (
        !["ensemble", "relay", "compare"].includes(setup.mode) ||
        !keys.every((key) => saved.some((row) => row.id === setup.owners[key]))
      )
        throw Error();
      mode.value = setup.mode;
      owners();
      for (const item of el("model-owners").querySelectorAll("select"))
        item.value = setup.owners[item.dataset.part];
      report("Restored the " + palette + " setup. Review the parts before asking.");
    } catch {
      report("Check the saved models and save this setup again.");
    }
  };
  function owners() {
    clearTakes();
    const holder = el("model-owners");
    holder.replaceChildren();
    const fields =
      mode.value === "ensemble"
        ? labels
        : mode.value === "compare"
          ? { A: "Take A", B: "Take B" }
          : { A: "Quick reply and arpeggio", B: "Chords, bass and drums" };
    for (const [key, label] of Object.entries(fields)) {
      const field = document.createElement("label");
      field.textContent = label;
      const list = document.createElement("select");
      list.dataset.part = key;
      for (const entry of saved) list.add(new Option(entry.label, entry.id));
      list.selectedIndex = holder.childElementCount % saved.length;
      list.onchange = clearTakes;
      field.append(list);
      holder.append(field);
      showChoice(list);
    }
    el("model-build").textContent = mode.value === "compare" ? "Ask for takes" : "Arrange parts";
  }
  let connection;
  function cancelConnection() {
    if (!connection) return;
    connection.abort();
    connection = undefined;
    busy(false);
  }
  function activate(available) {
    el("model-session").hidden = !available || saved.length < 2;
    setAI(available);
  }
  let active;
  function checkCatalog(provider, items = []) {
    // Looking at another runner must leave the current musician’s model alone.
    if (provider !== active?.provider) return;
    const found = Boolean(proposals.pin) && items.some(
      (item) => item.id === active.id && item.identity === proposals.pin,
    );
    activate(found);
    return found;
  }
  function setup(state) {
    active = state.active;
    saved = state.saved;
    isolated = !!state.isolated;
    if (isolated) {
      el("model-about").textContent = "Find models reads the isolated catalog. Test and use sends a short example phrase. A passing choice lasts until the studio stops.";
    }
    el("model-name").textContent = state.active.label +
      (isolated ? (saved.length ? " · isolated session" : "") : (saved.length ? " · saved choice" : " · reference model"));
    ports = state.providers;
    runtime.replaceChildren(...Object.keys(ports).map((name) => new Option(name, name)));
    profile.replaceChildren(
      ...Object.entries(state.profiles).map(
        ([name, size]) =>
          new Option(name + " · " + size + " GiB" + (name === state.suggested ? " · suggested" : ""), name),
      ),
    );
    showChoice(runtime);
    showChoice(profile);
    runtime.value = state.active.provider;
    profile.value = saved.length ? state.active.profile : state.suggested;
    hints();
    if (saved.length >= 2) owners();
    if (state.demo) {
      document.dispatchEvent(new Event("score-edit"));
      activate(true);
      demo = state.demo.plan;
      mark(demo);
      el("model-demo").hidden = false;
      report(
        "Test passed. Selected " + state.active.label +
          (isolated ? " for this isolated session. " : " for local AI on this computer. ") +
          state.demo.ms +
          " ms for the test reply · " +
          demo.harmony +
          " · " +
          demo.reply +
          ". " +
          (state.demo.ms > 8000
            ? "Try a loop arrangement first. The duet has an eight-second reply limit."
            : "Choose Play test bar to hear it."),
      );
    }
  }
  async function run(data, note, done) {
    document.dispatchEvent(new Event("score-request"));
    stopJob();
    stopTest();
    const token = (job = new AbortController());
    busy(true);
    report(note);
    try {
      const result =
        typeof data === "function" ? await data(token.signal) : await proposals.models(data, token.signal);
      if (job === token) done(result);
    } catch (error) {
      if (job === token) {
        if (data.action === "scan" && error.code !== "busy") checkCatalog(data.provider);
        if (data.action === "test" && data.provider === active.provider) {
          // A runner outage affects every model there. An identity change affects one.
          if (error.code === "offline" || (error.code === "identity" && data.id === active.id)) activate(false);
        }
        report(proposals.recovery(error));
      }
    } finally {
      if (job === token) {
        job = undefined;
        busy(false);
      }
    }
  }
  runtime.onchange = profile.onchange = () => {
    hints();
    report("Choose Find models to check this runner and memory profile.");
  };
  mode.onchange = owners;
  el("model-scan").onclick = () => {
    if (!runtime.value) {
      void connect();
      return;
    }
    hints();
    const provider = runtime.value;
    void run(
      { action: "scan", provider, profile: profile.value },
      "Reading the runner’s model list…",
      (result) => {
        matches = result.items;
        checkCatalog(provider, matches);
        options.replaceChildren(
          ...matches.map(
            (item, i) =>
              new Option(
                item.label +
                  (item.size ? " · " + (item.size / 2 ** 30).toFixed(1) + " GiB" : " · size unknown") +
                  " · " +
                  item.fingerprint,
                String(i),
              ),
          ),
        );
        showChoice(options);
        el("model-pick").hidden = !matches.length;
        if (!matches.length) report(isolated ? "Check the models in the isolated image, then choose Find models again." : emptyCatalog);
        else report("Choose a listed model, then select Test and use to send the example phrase.");
      },
    );
  };
  el("model-check").onclick = () => {
    const item = matches[options.selectedIndex];
    if (!item) return;
    clearTakes();
    el("model-demo").hidden = true;
    mark();
    void run(
      {
        action: "test",
        provider: item.provider,
        profile: item.profile,
        id: item.id,
        identity: item.identity,
      },
      "Checking " + item.label + " with a three-note call…",
      setup,
    );
  };
  el("model-cancel").onclick = stopJob;
  el("model-offline").onclick = () => {
    stopTest();
    cancelConnection();
    document.dispatchEvent(new Event("score-request"));
    activate(false);
    if (!runtime.value) el("model-scan").textContent = "Reconnect to studio";
    report(cleanupPending ? "Verify worker cleanup before restarting the studio." : runtime.value ? "Choose Find models to reconnect." : "Choose Reconnect to studio to check for local AI.");
    quick.open = true;
    panel.open = false;
    el("rule").focus();
  };
  document.addEventListener("score-cleanup", () => {
    cleanupPending = true;
    queueMicrotask(() => {
      activate(false);
      busy(false);
      quick.open = true;
      report("Check worker removal in the isolation runbook, then restart the studio.");
    });
  });
  document.addEventListener("score-offline", (event) => {
    // Let the active room report its own failure before hiding unavailable actions.
    queueMicrotask(() => activate(false));
    quick.open = true;
    status(event.detail);
    report(event.detail);
  });
  document.addEventListener("score-play", stopTest);
  window.addEventListener("message", event=>{
    if(event.source===parent && (location.protocol==="file:" || event.origin===location.origin) &&
      ["studio-pause","leave-mix"].includes(event.data?.kind)) stopTest();
  });
  el("model-demo").onclick = async () => {
    document.dispatchEvent(new CustomEvent("score-play", {detail:"demo"}));
    if (parent !== window) parent.postMessage({kind:"studio-audio"},"*");
    const next = audition;
    const audio = deck.audio();
    try {
      const bar = arrange("Soundcheck", {
        ...settings(), ...demo, palette: demo.palette === "Acid" ? "Sweep" : demo.palette,
        call:[0,3,6],mute:"00000",bassline:"",callFx:"",answerFx:"",callLead:"",answerLead:"",
        tonic:"Fs",mode:"Original",pulse:"Plain",fill:"Brush",
      });
      await Promise.all([resumeStudioAudio(audio), bank(instruments(bar.parts))]);
      if (audition !== next || document.hidden) return;
      const sample = samplesFor(song);
      const buffer = audio.createBuffer(2, song.rate * 2, song.rate);
      for (const [offset, key, left, right] of bar.parts[0].hits) {
        const wave = sample(key);
        for (const channel of [0, 1]) {
          const out = buffer.getChannelData(channel);
          for (let i = 0; i < wave.length && i + offset < out.length; i++) {
            const at = i + offset;
            out[at] += wave[i] * (channel ? right : left) * 0.5 * Math.min(1, (out.length - at - 1) / 480);
          }
        }
      }
      sampleSource = audio.createBufferSource();
      sampleSource.buffer = buffer;
      sampleSource.connect(studioSound.output(audio));
      sampleSource.start();
    } catch {
      if (audition === next && !document.hidden)
        report("Check browser audio access, then play the test bar again.");
    }
  };
  el("model-build").onclick = () => {
    if (!brief.reportValidity()) return;
    const mapping = selections();
    if (mode.value !== "ensemble" && mapping.A === mapping.B) {
      report("Choose a different model for the second part.");
      return;
    }
    clearTakes();
    const request = modelRequest();
    const buttons = el("model-results");
    const before = { plan: mix.plan, origin: mix.author, bass: bassline };
    function listen(plan, label, low = "") {
      const button = document.createElement("button");
      button.textContent = label;
      button.setAttribute("aria-pressed", "false");
      button.onclick = () => {
        stopTest();
        prior = before;
        perform(plan, "AI · " + label, low, true);
        for (const other of buttons.children) other.setAttribute("aria-pressed", String(other === button));
      };
      buttons.append(button);
    }
    async function relay(signal) {
      const lead = await proposals.models({ action: "lead", owners: mapping, request }, signal);
      if (signal.aborted) return;
      listen({ ...before.plan, ...lead.part }, "Reply · " + lead.take.label, before.bass);
      report(
        lead.take.label +
          " · " +
          lead.take.ms +
          " ms. Try the reply while the second model arranges the backing.",
      );
      const backing = await proposals.models({ action: "backing", owners: mapping, request }, signal);
      return {
        takes: [lead.take, backing.take],
        mix: { ...lead.part, ...backing.part, palette },
        owners: {
          direction: mapping.A,
          reply: mapping.A,
          harmony: mapping.B,
          bass: mapping.B,
          groove: mapping.B,
        },
      };
    }
    const work = mode.value === "relay" ? relay : { action: mode.value, owners: mapping, request };
    void run(work, "Asking each selected model in order…", (result) => {
      if (result.mix) {
        const { bass, ...plan } = result.mix;
        listen(plan, mode.value === "relay" ? "Reply + backing" : "Ensemble", bass);
        el("model-credit").textContent = Object.entries(result.owners)
          .map(([key, id]) => labels[key] + " · " + saved.find((item) => item.id === id).label)
          .join(" / ");
      } else {
        result.takes.forEach((row, i) => listen(row.plan, (i ? "B · " : "A · ") + row.label));
      }
      report(
        result.takes.map((row) => row.label + " · " + row.ms + " ms").join(" / ") +
          ". Select a take, then press Play.",
      );
    });
  };
  el("restore").addEventListener("click", () => {
    for (const button of el("model-results").children) button.setAttribute("aria-pressed", "false");
  });
  document.addEventListener("score-stop", stopTest);
  panel.ontoggle = () => {
    if (!panel.open) {
      stopJob();
      stopTest();
    }
  };
  window.addEventListener("pagehide", () => {
    stopTest();
    stopJob();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      stopTest();
      stopJob();
    }
  });
  // Status can name the reference model even when its runner is stopped.
  // Check its catalogue once, independently of edits to the current mix.
  async function connect() {
    cancelConnection();
    const probe = (connection = new AbortController());
    busy(true);
    el("model-cancel").hidden = true;
    report("Checking the runner’s model list…");
    try {
      const state = await proposals.ready();
      if (probe.signal.aborted) return;
      setup(state);
      el("model-scan").textContent = "Find models";
      if (isolated) {
        activate(Boolean(state.pin));
        report(state.pin ? "Your isolated model is selected." : "Choose Find models to start an isolated soundcheck.");
        return;
      }
      const { provider, profile } = state.active;
      const { items } = await proposals.models(
        { action: "scan", provider, profile },
        AbortSignal.any([probe.signal, AbortSignal.timeout(5000)]),
      );
      if (probe.signal.aborted) return;
      const found = checkCatalog(provider, items);
      if (!items.length) report(emptyCatalog);
      else if (found) report("The runner lists your selected model. Describe the music to ask for a reply.");
      else report("Choose Find models to select a model to test.");
    } catch (error) {
      if (probe.signal.aborted) return;
      if (runtime.value) report(proposals.recovery(error));
      else {
        el("model-scan").textContent = "Reconnect to studio";
        report("Start the local studio, then choose Reconnect to studio. Use Quick mix to keep composing.");
      }
    } finally {
      if (connection === probe) {
        connection = undefined;
        busy(false);
      }
    }
  }
  void connect();
}
