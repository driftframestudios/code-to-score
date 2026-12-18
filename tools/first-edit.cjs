require("../hosting/runtime.cjs");
// Serve only the fresh exports.
const { chromium, webkit } = require("../rehearsals/node_modules/playwright");
const { createServer } = require("node:http");
const { once } = require("node:events");
const { readFileSync } = require("node:fs");
const { createHash } = require("node:crypto");
const assert = require("node:assert/strict");

async function rehearse(engine) {
  const browser = await engine.launch(
    engine === chromium ? { channel: "chromium", ignoreDefaultArgs: ["--disable-back-forward-cache"] } : {},
  );
  const page = await browser.newPage();
  page.setDefaultTimeout(10000);
  const errors = [];
  // Keep every error. Identify the active page without logging a visitor query.
  function traceErrors(tab, device) {
    tab.on("pageerror", (error) => {
      errors.push({ engine: engine.name(), device, page: new URL(tab.url()).pathname, message: error.message });
    });
  }
  traceErrors(page, "desktop");
  let release;
  const server = createServer((req, res) => {
    res.setHeader("Content-Type", "text/html; charset=utf-8");
    if (req.url === "/") return res.end(readFileSync("rehearsals/first-home.html"));
    if (req.url === "/local-room") return res.end(readFileSync("rehearsals/local-room.html"));
    if (req.url === "/linked-rack") return res.end(readFileSync("rehearsals/linked-rack.html"));
    const { pathname, search } = new URL(req.url, "http://localhost");
    if (pathname === "/hosted-room") return res.end(readFileSync("rehearsals/hosted-room.html"));
    if (/^\/freeplay-voices-[a-z]+\.js$/.test(pathname) ||
      pathname === "/wind-lead-sounds.js" || pathname === "/tapes-worker.js") {
      const bank = readFileSync("rehearsals" + pathname);
      assert.equal(search, "?v=" + createHash("sha256").update(bank).digest("hex").slice(0, 24));
      res.setHeader("Content-Type", "application/javascript");
      return res.end(bank);
    }
    if (req.url.startsWith("/freeplay.html?")) return res.end(readFileSync("rehearsals/freeplay.html"));
    if (req.url !== "/rack" && req.url !== "/patterns" && req.url !== "/selector") return res.end("Another page");
    const file = readFileSync("rehearsals" + req.url + ".html");
    // Pause in the embedded score after the controls have arrived.
    const split = file.indexOf('id="data"') + 4096;
    if (!release) return res.end(file);
    res.write(file.subarray(0, split));
    release = () => {
      release = null;
      res.end(file.subarray(split));
    };
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const home = "http://127.0.0.1:" + server.address().port;
  try {
    const phone = await browser.newPage({ viewport: { width: 375, height: 700 }, isMobile: true, hasTouch: true });
    traceErrors(phone, "phone");
    phone.setDefaultTimeout(6500);
    // A desktop mixer can receive samples while a phone mutes ambient audio.
    await phone.addInitScript(() => {
      Object.defineProperty(navigator, "audioSession", { value: { type: "auto" } });
    });
    await phone.goto(home);
    const room = phone.frameLocator("#instrument");
    await room.locator("#rule").tap();
    assert.equal(await room.locator("#brief").isVisible(), false);
    await room.locator("#music-words").getByText("Drive", { exact: true }).tap();
    assert.equal(await room.locator("#groove").inputValue(), "House");
    assert.equal(await room.locator("#reply").inputValue(), "Ripple");
    assert.equal(await room.locator("#gallery-rooms").count(), 0);
    const phonePlay = room.locator("#play");
    assert.equal(await phonePlay.evaluate(() => navigator.audioSession.type), "auto");
    // A suspended audio device can leave resume pending even after all banks load.
    await phonePlay.evaluate(() => {
      const resume = AudioContext.prototype.resume;
      AudioContext.prototype.resume = function () {
        AudioContext.prototype.resume = resume;
        return new Promise(resolve => { window.releaseDevice = resolve; });
      };
    });
    await phonePlay.tap();
    await room.locator("#audio").filter({ hasText: /sound output/ }).waitFor({timeout: 10000});
    const notice = await room.locator("#audio").boundingBox();
    assert.ok(notice && notice.y >= 0 && notice.y + notice.height <= phone.viewportSize().height,
      "The output check stays in view with Play");
    await phonePlay.evaluate(() => window.releaseDevice());
    assert.equal(await phonePlay.innerText(), "Play");
    assert.equal(await room.locator("#mixer-play").innerText(), "Play");
    await phonePlay.tap();
    await room.locator("#taps .playing").first().waitFor();
    assert.equal(await phonePlay.evaluate(() => navigator.audioSession.type), "playback");
    // The mixer owns the same transport. Studio sound leaves the song running.
    assert.equal(await room.locator("#mixer-play").innerText(), "Pause");
    const sound = phone.locator("#studio-sound");
    await phone.locator(".quick-record > button").tap();
    await sound.tap();
    await room.locator('#studio-sound[aria-checked="false"]').waitFor({state:"attached"});
    assert.equal(await phonePlay.innerText(), "Pause");
    await sound.tap();
    await phone.locator('#record-menu [data-section="arp-rack"]').tap();
    assert.equal(await room.locator("#arp-rack").evaluate(panel => panel.open), true);
    assert.equal(await room.locator("#arp-state").innerText(), "Off");
    await room.locator(".arp-switch").tap();
    assert.equal(await room.locator("#arp-state").innerText(), "On");
    await room.locator("#mixer-loop").uncheck();
    assert.equal(await room.locator("#repeat-pass").isChecked(), false);
    await room.locator("#mixer-stop").tap();
    assert.equal(await phonePlay.innerText(), "Play");
    // Hide only the home navigation. A short upward scroll should bring it back.
    // Deliver the scroll back to the top before simulating a new gesture.
    // Otherwise WebKit can coalesce both positions into one upward scroll.
    await phone.evaluate(async () => {
      if (scrollY === 0) return;
      const atTop = new Promise(resolve => window.addEventListener("scroll", () => resolve(), { once: true }));
      scrollTo(0, 0);
      await atTop;
    });
    await phone.waitForFunction(() => scrollY === 0 && !document.querySelector("header").classList.contains("tucked"));
    await phone.evaluate(() => scrollTo(0, 420));
    await phone.waitForFunction(() => document.querySelector("header").getBoundingClientRect().bottom <= 1);
    const floating = phone.locator(".quick-record > button");
    await floating.tap({ trial: true });
    await phone.evaluate(() => scrollBy(0, -20));
    await phone.waitForFunction(() => document.querySelector("header").getBoundingClientRect().top >= -1);
    const brand = await phone.locator("header .brand").boundingBox();
    const docs = await phone.locator("header .docs").boundingBox();
    const record = await phone.locator(".quick-record > button").boundingBox();
    assert(Math.abs(docs.y - brand.y) < 4 && docs.x >= brand.x + brand.width);
    assert(docs.x - brand.x - brand.width < record.x - docs.x - docs.width);
    // A changed hash alone can hide a cancelled scroll. Check where the heading actually lands.
    async function arrived(target) {
      const header = await phone.locator("header").boundingBox();
      const deadline = Date.now() + 3000;
      while (Date.now() < deadline) {
        const box = await target.boundingBox();
        if (box && box.y >= header.height && box.y < header.height + 32) return;
        await phone.waitForTimeout(40);
      }
      assert.fail("Missed " + target);
    }
    for (const id of ["rooms", "compare", "free-play"]) {
      await phone.locator('header a[href="#' + id + '"]').tap();
      if (id === "rooms") {
        await phone.waitForTimeout(60);
        await phone.evaluate(() => scrollBy(0, 2));
      }
      await arrived(phone.locator("#" + id));
      if (id === "rooms") {
        const filters = phone.locator("#filters");
        const arpeggios = filters.getByRole("button", { name: "Arpeggios", exact: true });
        const interlock = phone.locator('#players [data-room="interlock"]');
        const memberships = interlock.locator(".category-marker");
        assert.deepEqual(await memberships.evaluateAll(markers => markers.map(marker => marker.dataset.category)), ["arpeggios", "ai"]);
        await arpeggios.focus();
        await arpeggios.press("Enter");
        assert.equal(await arpeggios.getAttribute("aria-pressed"), "true");
        assert.equal(await arpeggios.evaluate(button => document.activeElement === button), true);
        assert.equal(await phone.locator('#players [data-room="atlas"]').count(), 0);
        assert.deepEqual(await memberships.evaluateAll(markers => markers.map(marker => marker.dataset.category)), ["arpeggios", "ai"]);
        assert.equal(new URL(phone.url()).searchParams.get("group"), "Arpeggios");
        if (engine === chromium) {
          await phone.emulateMedia({ forcedColors: "active" });
          assert.equal(await phone.evaluate(() => matchMedia("(forced-colors: active)").matches), true);
          assert.equal(await arpeggios.locator(".selected-filter").isVisible(), true);
          assert.equal(await arpeggios.evaluate(button => getComputedStyle(button).outlineStyle), "solid");
          assert.equal(await memberships.count(), 2);
          await phone.emulateMedia({ forcedColors: "none" });
        }
      }
      if (id === "compare") {
        await phone.locator("#compare h2:focus").waitFor();
        const guide = await phone.locator("#compare-guide").boundingBox();
        assert(guide && guide.y >= 0 && guide.y + guide.height <= phone.viewportSize().height);
        const caption = await phone.locator(".lab-caption").boundingBox();
        const topics = await phone.locator("#topics").boundingBox();
        assert(topics.y >= caption.y + caption.height + 8);
        // macOS WebKit uses Option-Tab to include buttons in keyboard traversal.
        const allControls = engine === webkit && process.platform === "darwin";
        await phone.keyboard.press(allControls ? "Alt+Tab" : "Tab");
        await phone.locator("#topics button:first-child:focus").waitFor();
      }
    }
    await room.locator('main a[href="#evals"]').tap();
    await arrived(room.locator("#evals[open]"));
    // These recorded options work even when this rehearsal has no AI connection.
    await room.locator("#lab-turns").waitFor({ state: "visible" });
    assert.equal(await room.locator("#lab-preference").isHidden(), true);
    await room.locator("#lab-prompts button").nth(1).tap();
    assert.match(await room.locator("#lab-second").textContent(), /Half-time/);
    // The permission replay uses a fixed example and leaves the musician’s reply alone.
    const current = await room.locator("#lab-a-notes").textContent();
    await room.locator("#lab-access summary").tap();
    const cases = room.locator("#lab-cases");
    const hits = room.locator("#lab-pattern .hit");
    await cases.getByRole("button", { name: "Replay an isolated tool run" }).tap();
    assert.deepEqual(await hits.allTextContents(), ["8"]);
    await cases.getByText("Withdraw access").tap();
    assert.deepEqual(await hits.allTextContents(), ["2", "6", "8"]);
    assert.equal(await room.locator("#lab-a-notes").textContent(), current);
    await phone.locator('button[popovertarget="record-menu"]').tap();
    await phone.locator('#record-menu [data-section="arrangement"]').tap();
    await arrived(room.locator("#arrangement"));
    for (const [width, height] of [[667, 320], [320, 568]]) {
      await phone.setViewportSize({ width, height });
      // Let the embedded picker reflow before measuring the destination.
      await room.locator("body").evaluate(
        () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
      );
      await arrived(room.locator("#arrangement"));
    }
    // Browse a tape on the phone without replacing a song until the musician taps it.
    const shelf = room.locator("#song-tapes");
    assert.deepEqual((await shelf.locator("button b").allTextContents()).slice(0, 7),
      ["Low Orbit", "Slow Glass", "Night Dye", "Cirrus", "Slipstream", "Violet Hour", "Deadline"]);
    await room.locator("#song-find-tape").selectOption("cirrus");
    assert.equal(await shelf.locator('[aria-pressed=true] b').innerText(), "Low Orbit");
    await shelf.getByText("Cirrus", { exact: true }).tap();
    assert.equal(await room.locator("#song-name").inputValue(), "Call");
    await room.locator("#song-undo").tap();
    assert.equal(await shelf.locator('[aria-pressed=true] b').innerText(), "Low Orbit");
    await room.locator("#music-words").getByText("Rise", { exact: true }).tap();
    assert.equal(await room.locator("#groove").inputValue(), "House");
    assert.equal(await room.locator("#direction").inputValue(), "up");
    const arc = room.locator(".key-arc");
    const nextKey = await arc.locator("button").nth(3).innerText();
    await arc.locator("button").nth(3).tap();
    assert.equal(await arc.locator("button").nth(2).innerText(), nextKey);
    await phone.close();

    for (const name of ["rack", "patterns"]) {
      release = true;
      await page.goto(home + "/" + name, { waitUntil: "commit" });
      const first = page.locator(name === "rack" ? "#expand" : "button[data-op=Visitor]");
      await first.waitFor({ state: "attached" });
      await page.keyboard.press("Tab");
      assert.equal(await first.isVisible(), false, name + " offered a control before receiving the samples");
      assert.equal(await page.evaluate(() => document.activeElement.closest("header,main") === null), true);
      release();
      await first.click();
      if (name === "rack") await page.locator("dialog[open]").waitFor();
      else {
        assert.equal(await first.getAttribute("aria-pressed"), "true");
        await page.locator("#score .track:last-child .pad.full").first().waitFor();
      }
    }
    const play = page.locator("#play");
    const visitor = page.locator("button[data-op=Visitor]");
    await play.click();
    await page.waitForFunction(() => document.querySelector("#score .now"));
    await page.evaluate(() => {
      window.addEventListener("pageshow", (e) => (window.restored = e.persisted));
    });
    await page.goto(home + "/away");
    await page.goBack({ waitUntil: "commit" });
    await play.waitFor();
    const cached = await page.evaluate(() => window.restored === true);
    console.log(
      engine.name(),
      cached ? "History restored the page" : "Fresh document. Replaying a retained page transition.",
    );
    if (!cached) {
      assert.equal(await visitor.getAttribute("aria-pressed"), "false");
      await visitor.click();
      await play.click();
      await page.waitForFunction(() => document.querySelector("#score .now"));
      await page.evaluate(() => {
        for (const event of ["pagehide", "pageshow"])
          window.dispatchEvent(new PageTransitionEvent(event, { persisted: true }));
      });
    }
    assert.equal(await visitor.getAttribute("aria-pressed"), "true");
    assert.match(await play.innerText(), /Play/);
    await page.waitForFunction(() => !document.querySelector("#score .now"));
    await play.press("Space");
    await page.waitForFunction(() => document.querySelector("#score .now"));
    await play.press("Space");
    assert.match(await play.innerText(), /Play/);
    await page.goto(home + "/selector");
    await page.getByText("Cubes", { exact: true }).click();
    const motif = page.locator(".cube").first();
    const { x, y, width, height } = await motif.boundingBox();
    const cx = x + width / 2;
    const cy = y + height / 2;
    await page.mouse.move(cx, cy);
    await page.mouse.down();
    await page.mouse.move(cx + 16, cy + 4);
    await page.mouse.up();
    assert.equal(await motif.getAttribute("aria-label"), "Turn motif, Rise");
    await motif.click();
    assert.equal(await motif.getAttribute("aria-label"), "Turn motif, Tide");
    await page.goto(home + "/linked-rack");
    const shortcuts = page.locator(".quick-record > button");
    await shortcuts.click();
    await page.locator("#record-menu").evaluate((menu) => { menu.scrollTop = menu.scrollHeight; });
    await page.keyboard.press("Escape");
    await shortcuts.click();
    await page.waitForFunction(() => document.getElementById("record-menu").scrollTop === 0);
    await page.locator("#start-mix").click();
    const mix = page.frameLocator("#mix-room iframe");
    await mix.locator("#take-replay").waitFor();
    // A four-second source must leave the answer on the two-second reply grid.
    for (const part of ["pad", "bass", "drums"]) await mix.locator("#" + part).uncheck();
    await mix.locator("#play").evaluate(() => {
      const start = AudioBufferSourceNode.prototype.start;
      window.attacks = [];
      AudioBufferSourceNode.prototype.start = function (...args) {
        const samples = this.buffer.getChannelData(0);
        window.attacks.push([this.buffer.duration, samples.findIndex((v) => v !== 0)]);
        return start.apply(this, args);
      };
    });
    // A mismatched kit must release the failed request so Play can retry.
    await page.route((url) => url.pathname === "/freeplay-voices-rhythm.js", (route) => route.fulfill({
      contentType: "application/javascript",
      body: readFileSync("rehearsals/freeplay-voices-rhythm.js", "utf8").replace('"snare"', '"stale"'),
    }), { times: 1 });
    await mix.locator("#play").click();
    await mix.locator("#audio").filter({ hasText: /Play again/ }).waitFor();
    assert.deepEqual(await mix.locator("#play").evaluate(() => window.attacks), []);
    await mix.locator("#play").click();
    await mix.locator("#play").filter({ hasText: /Pause/ }).waitFor();
    const [original, answer] = await mix.locator("#play").evaluate(() => window.attacks);
    assert.equal(original[0], 4);
    assert.equal(answer[0], 2);
    assert.ok(answer[1] > 0, "The first answer should sound in the last gap");
    await page.locator("#mix-room .studio-sound").click();
    await mix.locator('#studio-sound[aria-checked="false"]').waitFor({state:"attached"});
    await page.locator("#mix-room .studio-sound").click();
    await page.getByRole("button", {name:"Back to instrument"}).click();
    await page.locator("#expand").waitFor();
    // A successful soundcheck must change the next request as well as the displayed name.
    const active = { label: "Ollama · keys", provider: "Ollama", profile: "Standard", id: "keys" };
    const setup = { active, saved: [], profiles: { Standard: 6 }, suggested: "Standard", providers: { Ollama: 11434 } };
    const plan = { harmony: "Sunrise", direction: "up", groove: "House", reply: "Space", palette: "Glass" };
    let soundchecks = 0;
    await page.route(home + "/models", (route) => {
      const { action } = route.request().postDataJSON();
      if (action === "test") soundchecks++;
      const results = {
        status: { ...setup, ticket: "original", active: { ...active, label: "Original" } },
        scan: { items: [{ ...active, identity: "version", fingerprint: "version" }] },
        test: { ...setup, pin: "version", ticket: "take-" + soundchecks, saved: [active], demo: { ms: 10, plan } },
      };
      return route.fulfill({ json: results[action] });
    });
    // Hold the model at the boundary so the progress check never depends on its speed.
    let answerDrop;
    const waiting = new Promise(resolve => { answerDrop = resolve; });
    await page.route(home + "/compose", async (route) => {
      const body = route.request().postDataJSON();
      if (body.song?.intent !== "drop") return route.fulfill({ json: { ...plan, palette: body.palette } });
      await waiting;
      return route.fulfill({ json: {
        transition: "Echo", lead: "Velvet", articulation: "Arpeggio", rhythm: "Syncopated",
        a: "3", b: "6", c: "5", d: "8", accent: "glass",
        ...(body.song.turn.route === "Auto" ? {route: "Split time"} : {}),
      } });
    });
    const voices = [];
    page.on("request", (req) => {
      const name = new URL(req.url()).pathname;
      if (name.startsWith("/freeplay-voices-")) voices.push(name);
    });
    await page.goto(home + "/local-room");
    // A tape with its own instruments plays without the Free Play kit.
    await page.locator("#song-tapes").getByText("Lead sounds").click();
    await page.getByRole("radio", {name: "Selection", exact: true}).check();
    await page.locator("#song-bars").fill("1");
    await page.locator("#song-bars").blur();
    await page.locator("#song-manual summary").click();
    await page.getByRole("radio", {name: "Reply", exact: true}).check();
    await page.locator("#song-lead").selectOption("Sweep");
    await page.evaluate(() => {
      const start = AudioBufferSourceNode.prototype.start;
      window.downbeats = new Map();
      AudioBufferSourceNode.prototype.start = function (at, ...args) {
        window.downbeats.set(at, (window.downbeats.get(at) || 0) + 1);
        return start.call(this, at, ...args);
      };
    });
    // A well-formed script can carry an incomplete compressed sample. Retry
    // must fetch a fresh script rather than reusing the unusable score.
    await page.route("**/wind-lead-sounds.js**", route => route.fulfill({
      contentType: "application/javascript",
      body: readFileSync("rehearsals/wind-lead-sounds.js", "utf8") +
        'document.currentScript.dataset.wind = JSON.stringify({...JSON.parse(document.currentScript.dataset.wind), samples:"eA=="});',
    }), { times: 1 });
    await page.locator("#song-here").click();
    await page.locator("#song-status").filter({ hasText: /Play song again/ }).waitFor();
    await page.locator("#song-here").click();
    await page.locator("#song-tapes.running").waitFor();
    assert.deepEqual(voices, []);
    // A slow first edit should leave the band playing through the next seam.
    const held = page.waitForEvent("request", req => req.url().includes("voices-sweep"));
    let releaseEdit;
    const edit = new Promise(resolve => { releaseEdit = resolve; });
    await page.route("**/freeplay-voices-sweep.js**", async route => {
      await edit;
      await route.continue();
    }, { times: 1 });
    await page.locator("#song-apply").click();
    await held;
    await page.waitForFunction(() => window.downbeats.size >= 3);
    const [a, b, c] = await page.evaluate(() => [...window.downbeats.keys()]);
    assert.ok(Math.abs((c - b) - (b - a)) < 1 / 48000);
    releaseEdit();
    await page.waitForFunction(() => [...window.downbeats.values()].includes(5));
    await page.locator("#song-stop").click();
    voices.length = 0;
    await page.route(home + "/models", route => route.abort(), { times: 1 });
    await page.goto(home + "/local-room");
    await page.locator("#soundcheck summary").click();
    const reconnect = page.getByRole("button", { name: "Reconnect to studio" });
    await reconnect.waitFor();
    await page.locator("#model-offline").click();
    await page.locator("#soundcheck summary").click();
    await page.locator("#model-status").filter({ hasText: "Reconnect to studio" }).waitFor();
    await reconnect.click();
    await page.locator("#model-status").filter({ hasText: "select a model to test" }).waitFor();
    await page.getByRole("button", { name: "Find models" }).click();
    await page.locator("#model-status").filter({ hasText: "Choose a listed model" }).waitFor();
    assert.equal(await page.locator("#brief").isVisible(), false);
    assert.equal(soundchecks, 0);
    await page.locator("#model-check").click();
    await page.locator("#model-demo").waitFor();
    await page.locator("#model-status").filter({ hasText: "Test passed" }).waitFor();
    await page.locator("#brief").click();
    await page.locator("#ideas button").first().click();
    const next = page.waitForRequest(home + "/compose");
    await page.locator("#ask").click();
    assert.equal((await next).headers()["x-score-session"], "take-1");
    assert.match((await next).postDataJSON().brief, /^Soft jazz rising/);
    await page.locator("#origin").filter({ hasText: active.label }).waitFor();
    // A one-bar turn leaves the written mix and its share link alone.
    const shared = await page.locator("#mix-link").getAttribute("href");
    const turn = page.locator("#turn-pads button").first();
    await turn.click();
    await page.locator("#turn-pads .sounding").waitFor();
    assert.deepEqual(voices.sort(), ["afterglow", "rhythm", "velvet"].map(name => "/freeplay-voices-" + name + ".js"));
    await page.locator("#turn-pads .sounding").waitFor({ state: "hidden" });
    // The musical choices stay readable after the second bar hands back to the loop.
    await page.locator("#taps .playing:nth-child(-n+4)").waitFor();
    await page.locator("#turn-finish").check();
    const requested = page.waitForRequest(home + "/compose");
    await page.locator("#turn-ask").click();
    assert.equal((await requested).postDataJSON().song.turn.arp, "16-01213212");
    await page.locator("#turn-wait").waitFor();
    assert.ok(await page.locator("#ai-wait").isHidden());
    answerDrop();
    await page.locator("#turn-status").filter({ hasText: "Bar 2 of 2" }).waitFor();
    assert.equal(await page.locator("#turn-line [data-label]").textContent(), "Bar 2 of 2");
    await page.locator("#turn-line").waitFor({ state: "hidden" });
    assert.equal(await page.locator("#turn-phrase").innerText(),
      "Split time · Echo · Velvet · Arpeggio · Syncopated · Arpeggio finish · Reverse glass");
    assert.equal(await page.locator("#mix-link").getAttribute("href"), shared);
    // A fresh soundcheck of the same weights starts a separate timing sample.
    const timing = page.locator("#lab-timing");
    assert.match(await timing.textContent(), /Queued to downbeat .*\/1 eligible drops/);
    await page.locator("#model-scan").click();
    await page.locator("#model-check").waitFor();
    assert.match(await timing.textContent(), /\/1 eligible drops/);
    await page.locator("#model-check").click();
    await page.locator("#model-demo").waitFor();
    assert.equal(await timing.textContent(), "");
    await page.locator("#taps .playing:nth-child(-n+4)").waitFor();
    await page.locator("#turn-ask").click();
    await page.waitForFunction(() => document.getElementById("lab-timing").textContent.includes("eligible drops"));
    assert.match(await timing.textContent(), /\/1 eligible drops/);
    // A late failure from an abandoned voice must leave the next edit playing.
    const delayed = "/freeplay-voices-sweep.js";
    let releaseVoice;
    const request = new Promise(resolve => { releaseVoice = resolve; });
    await page.route(home + delayed + "**", releaseVoice, { times: 1 });
    await page.locator("#call-lead").selectOption("Sweep");
    const heldVoice = await request;
    await page.locator("#call-lead").selectOption("Glass");
    await heldVoice.abort();
    await page.locator("#pending").waitFor({state: "hidden"});
    assert.equal(await page.locator("#audio").innerText(), "");
    assert.match(await page.locator("#play").innerText(), /Pause/);
    await page.locator("#stop").click();
    // A linked refrain shares the edit until the musician detaches its return.
    assert.equal(await page.locator('#song-tapes button:first-child[aria-pressed="true"] b').innerText(), "Low Orbit");
    await page.locator("#song-tapes").getByText("Lead sounds").click();
    const bars = page.locator("#song-bars");
    const saved = await bars.inputValue();
    await bars.fill("17");
    await bars.blur();
    assert.equal(await bars.inputValue(), saved);
    assert.match(await page.locator("#song-status").innerText(), /1 to 16 bars/);
    await page.locator("#song-repeat").click();
    await page.locator("#song-voice").selectOption("hollow");
    await page.locator("#song-detach").click();
    await page.locator("#song-voice").selectOption("ember");
    await page.locator("#song-select").selectOption("1");
    assert.equal(await page.locator("#song-voice").inputValue(), "hollow");
    await page.locator("#song-select").selectOption("2");
    assert.equal(await page.locator("#song-voice").inputValue(), "ember");
    // One mixer undo should leave the previous track muted.
    await page.locator(".song-edit summary").click();
    await page.getByLabel("Hook Mute", { exact: true }).check();
    await page.getByLabel("Bass Mute", { exact: true }).check();
    await page.locator("#song-undo").click();
    assert.equal(await page.getByLabel("Hook Mute", { exact: true }).isChecked(), true);
    assert.equal(await page.getByLabel("Bass Mute", { exact: true }).isChecked(), false);
    await page.locator("#song-undo").click();
    await page.locator("#song-signal").selectOption("harbor");
    await page.evaluate(() => {
      const start = AudioBufferSourceNode.prototype.start;
      window.entrances = [];
      AudioBufferSourceNode.prototype.start = function (at, offset, length) {
        window.entrances.push([at, length, offset]);
        return start.call(this, at, offset, length);
      };
    });
    await page.locator("#song-try").click();
    await page.waitForFunction(() => window.entrances.length >= 5);
    const [exit, , , , brass] = await page.evaluate(() => window.entrances);
    assert.ok(Math.abs(exit[0] + exit[1] - brass[0] - 60 / 140) < 1 / 48000);
    await page.locator("#song-return").click();
    // A rename should cost no audio. A tempo edit should keep the sounding
    // refrain, even after a change in the order.
    const song = (id) => page.locator("#song-" + id);
    await page.getByRole("radio", {name: "Selection", exact: true}).check();
    await song("here").click();
    await page.waitForFunction(() => document.querySelector("#song-tapes").classList.contains("running"));
    const starts = () => page.evaluate(() => window.entrances.length);
    await page.waitForFunction(() => document.querySelector("#song-clock").textContent.includes("2 of"));
    const first = await starts();
    await song("name").fill("Refrain");
    await song("name").blur();
    assert.equal(await starts(), first);
    assert.equal(await song("play").textContent(), "Pause");
    await song("bpm").fill("136");
    await song("bpm").blur();
    await page.waitForFunction((n) => window.entrances.length > n, first);
    assert.ok(await page.evaluate((n) => window.entrances[n][2] > 0, first), "Resume inside the section");
    assert.equal(await song("position").textContent(), "Refrain");
    await page.locator("#mixer-stop").click();
    assert.equal(await song("play").textContent(), "▶ Play song");
    await song("undo").click();
    assert.equal(await song("play").textContent(), "▶ Play song");
    // A newer kit has a separate groove and seed. Retune the saved reply.
    const choose = (name) => page.getByRole("radio", { name, exact: true }).check();
    await song("manual").locator("summary").click();
    await choose("Reply");
    await song("groove").selectOption("Breakbeat");
    await song("lead").selectOption("Ember");
    await song("apply").click();
    await choose("Drums");
    await song("groove").selectOption("Bossa");
    await song("apply").click();
    await choose("Reply");
    await choose("Stay close");
    assert.equal(await song("groove").inputValue(), "Breakbeat");
    await song("apply").click();
    await song("undo").click();
    await song("undo").click();
    await song("undo").click();
    // A malformed file keeps the mix and Undo history. The next file may
    // replace it, but only until the musician makes a newer edit.
    const download = page.waitForEvent("download");
    await song("save").click();
    const bytes = readFileSync(await (await download).path());
    const load = (buffer) => song("file").setInputFiles({ name: "song.json", mimeType: "application/json", buffer });
    await load(Buffer.from('{"version":1}'));
    await song("status").filter({ hasText: "unchanged" }).waitFor();
    assert.equal(await song("name").inputValue(), "Refrain");
    await song("new").click();
    await load(bytes);
    const reopened = JSON.parse(bytes);
    await page.waitForFunction(
      (name) => document.getElementById("song-name").value === name,
      reopened.clips[reopened.order[0]].name,
    );
    await song("undo").click();
    assert.equal(await song("name").inputValue(), "Return");
    await page.evaluate(() => {
      const read = File.prototype.arrayBuffer;
      File.prototype.arrayBuffer = function () {
        return new Promise((resolve) => {
          window.finishRead = async () => resolve(await read.call(this));
        });
      };
    });
    await load(bytes);
    await page.waitForFunction(() => !!window.finishRead);
    await song("name").fill("Draft");
    await page.evaluate(() => window.finishRead());
    assert.equal(await song("name").inputValue(), "Draft");
    // The next room can reuse only the remaining lifetime of a successful check.
    let checks = 0, calls = 0;
    const rate = { status: 429, json: { code: "rate" }, headers: { "Retry-After": "60" } };
    await page.route("**/api/availability", route => route.fulfill(++checks === 1
      ? { json: { state: "daily" }, headers: { "X-Studio-Fresh-Ms": "4000" } }
      : rate));
    await page.route("**/api/compose", route => route.fulfill(++calls === 1
      ? rate : { status: 429, json: { code: "daily" } }));
    const noon = Date.UTC(2026, 0, 1, 12);
    await page.clock.setFixedTime(noon);
    await page.goto(home + "/hosted-room");
    const ask = page.locator("#ask");
    await page.locator("#ask-allowance").waitFor();
    // On a fresh history load WebKit can restore unnamed menus to an empty selection.
    await page.goto(home + "/away");
    await page.goBack({ waitUntil: "commit" });
    await page.locator("#ask-allowance").waitFor();
    assert.equal(await page.locator("#song-scope").inputValue(), "All");
    assert.equal(await page.locator("#lab-repeat").inputValue(), "1");
    await page.clock.setFixedTime(noon + 3999);
    await page.goto(home + "/hosted-room");
    assert.equal(await ask.isDisabled(), true);
    assert.match(await ask.getAttribute("aria-describedby"), /ask-allowance/);
    assert.equal(checks, 1);
    // A failed check leaves Ask available. Only a musician can retry a request.
    await page.clock.setFixedTime(noon + 4000);
    const check = page.waitForResponse("**/api/availability");
    await page.goto(home + "/hosted-room");
    assert.equal((await check).status(), 429);
    await page.locator("#brief").fill("Bright jazz");
    await ask.click();
    const retryAt = await page.evaluate(() => new Date(Date.now() + 60000).toLocaleTimeString());
    await page.locator("#status").filter({ hasText: "Try again after " + retryAt }).waitFor();
    await page.clock.setFixedTime(noon + 64000);
    assert.equal(await ask.isEnabled(), true);
    assert.equal(calls, 1);
    // A shared limit keeps the brief and the manual mix available.
    await ask.click();
    await page.locator("#ask-allowance").filter({ hasText: "Quick mix" }).waitFor();
    assert.doesNotMatch(await page.locator("#status").textContent(), /Try again after/);
    assert.equal(await page.locator("#brief").inputValue(), "Bright jazz");
    assert.equal(await page.locator("#turn-ask").isDisabled(), true);
    await page.locator("#rule").click();
    await page.locator("#music-words").getByText("Drive", { exact: true }).click();
    assert.equal(await page.locator("#groove").inputValue(), "House");
    assert.equal(calls, 2);
    assert.deepEqual(errors, []);
  } finally {
    server.close();
    server.closeAllConnections();
    await browser.close();
  }
}

(async () => {
  for (const engine of [chromium, webkit]) await rehearse(engine);
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
