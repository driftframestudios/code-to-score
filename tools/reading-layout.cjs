require("../hosting/runtime.cjs");
// Check the painted text, the clickable cell and the keyboard route separately.
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { chromium, firefox, webkit } = require("../rehearsals/node_modules/playwright");

async function checkMap(page, example) {
  const mismatches = await page.evaluate(id => {
    const count = layers.length;
    return examples[id].data.filter(stage => stage.cells.length !== count)
      .map(stage => stage.id + " has " + stage.cells.length + " cells for " + count + " layers");
  }, example);
  assert.deepEqual(mismatches, [], example + " " + mismatches.join(", "));
  await page.locator("#" + example).click();
  await page.evaluate(() => document.fonts.ready);
  const cells = page.locator("tbody td");
  assert.ok(await cells.count() > 0, "The map has decisions to inspect");
  const failures = await cells.evaluateAll(cells => {
    // A button's box can fit a collapsed row even as its text covers the next row.
    const outside = cell => {
      const box = cell.getBoundingClientRect();
      const text = document.createRange();
      text.selectNodeContents(cell.querySelector("button"));
      return [...text.getClientRects()].some(r =>
        r.top < box.top - 2 || r.bottom > box.bottom + 2 ||
        r.left < box.left - 2 || r.right > box.right + 2);
    };
    return cells.filter(outside).map(cell => cell.firstElementChild.id);
  });
  assert.equal(failures.length, 0, example + " text crosses its cell at " + failures[0]);
  assert.equal(await page.evaluate(() => {
    const map = document.querySelector(".scroll");
    return map.scrollHeight <= map.clientHeight + 1 &&
      document.documentElement.scrollWidth <= document.documentElement.clientWidth;
  }), true, "The page scrolls vertically and the map scrolls sideways");

  await page.locator("#find").click();
  const start = page.locator("td button[aria-current=true]");
  assert.ok(await start.evaluate(b => b === document.activeElement));
  const next = await start.evaluate(b => b.parentElement.nextElementSibling.querySelector("button").id);
  await page.keyboard.press("ArrowRight");
  await page.waitForFunction(id => {
    const b = document.activeElement;
    const box = b.getBoundingClientRect();
    const edge = document.querySelector("tbody th").getBoundingClientRect().right;
    const top = document.querySelector("thead th").getBoundingClientRect().bottom;
    return b.id === id && box.left >= edge - 2 && box.top >= top - 2 &&
      box.right <= document.querySelector(".scroll").getBoundingClientRect().right;
  }, next);
  await page.keyboard.press("Enter");
  assert.equal(await page.locator("#decision").textContent(), await page.locator("#" + next + " span").textContent());

  // A shorter decision should still respond at the bottom of its row.
  const cell = page.locator("tbody tr:first-child td").first();
  const height = await cell.evaluate(td => td.clientHeight);
  await cell.click({ position: { x: 12, y: height - 6 } });
  assert.equal(await cell.locator("button").getAttribute("aria-current"), "true");
  assert.equal(await page.locator("#decision").textContent(), await cell.locator("span").textContent());
}

async function check(engine) {
  const browser = await engine.launch(engine === chromium ? { channel: "chromium" } : {});
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(7000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(pathToFileURL("planning/ai-systems-service-blueprint.html").href);
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 900 });
      for (const example of ["window-seat", "free-play"]) await checkMap(page, example);
    }
    const map = pathToFileURL("planning/ai-systems-service-blueprint.html");
    map.search = "?example=free-play&stage=tools&layer=runtime";
    await page.goto(map.href);
    assert.equal(await page.locator("#label").textContent(), "Mix tools · In code");
    assert.equal(await page.locator("#title").textContent(), "Runtime");
    await page.locator("#find").click();
    const linkedDecision = page.locator("#cell-runtime__tools");
    assert.equal(await linkedDecision.getAttribute("aria-current"), "true");
    assert.equal(await linkedDecision.evaluate(button => button === document.activeElement), true);
    await page.goto(pathToFileURL("rehearsals/afterglow.html").href);
    await page.setViewportSize({ width: 320, height: 800 });
    await page.evaluate(() => document.fonts.ready);
    const gap = await page.locator("#signature").evaluate(label =>
      label.getBoundingClientRect().top - document.querySelector(".heading h1").getBoundingClientRect().bottom);
    assert.ok(gap >= 8, "Leave room for the descender above the tempo");
    const encore = page.locator("summary").filter({ hasText: "Encore · Follow the pluck and its echo" });
    await encore.focus();
    await page.keyboard.press("Enter");
    const disclosed = page.locator("details[open]").filter({ has: encore });
    assert.equal(await disclosed.locator("pre").isVisible(), true);
    await page.keyboard.press("Space");
    assert.equal(await disclosed.count(), 0);
    assert.equal(await encore.evaluate(summary => document.activeElement === summary), true);
    assert.deepEqual(errors, []);
    console.log(engine.name(), "Blueprint and Afterglow passed");
  } finally {
    await browser.close();
  }
}

(async () => {
  for (const engine of [firefox, chromium, webkit]) await check(engine);
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
