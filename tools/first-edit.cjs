// Serve only the two fresh exports.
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
    if (req.url !== "/rack" && req.url !== "/patterns") return res.end("Another page");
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
