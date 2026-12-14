// Serve only the fresh exports.
const { chromium, webkit } = require("../rehearsals/node_modules/playwright");
const { createServer } = require("node:http");
const { once } = require("node:events");
const { readFileSync } = require("node:fs");
const assert = require("node:assert/strict");

async function rehearse(engine) {
  const browser = await engine.launch(
    engine === chromium ? { channel: "chromium", ignoreDefaultArgs: ["--disable-back-forward-cache"] } : {},
  );
  const page = await browser.newPage();
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  let release;
  const server = createServer((req, res) => {
    res.setHeader("Content-Type", "text/html; charset=utf-8");
    if (req.url === "/linked-rack") return res.end(readFileSync("rehearsals/linked-rack.html"));
    if (req.url === "/freeplay-bank.js") {
      res.setHeader("Content-Type", "application/javascript");
      return res.end(readFileSync("rehearsals/freeplay-bank.js"));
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
    await page.locator(".quick-record > button").click();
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
    await mix.locator("#play").click();
    await mix.locator("#play").filter({ hasText: /Pause/ }).waitFor();
    const [original, answer] = await mix.locator("#play").evaluate(() => window.attacks);
    assert.equal(original[0], 4);
    assert.equal(answer[0], 2);
    assert.ok(answer[1] > 0, "The first answer should sound in the last gap");
    await page.locator("#mix-room > button").click();
    await page.locator("#expand").waitFor();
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
