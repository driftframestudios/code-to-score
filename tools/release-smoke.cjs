require("../hosting/runtime.cjs");
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { once } = require("node:events");
const { cp, mkdtemp, readFile, rename, rm } = require("node:fs/promises");
const http = require("node:http");
const { tmpdir } = require("node:os");
const { join, resolve } = require("node:path");
const { pathToFileURL } = require("node:url");
const { firefox } = require("../rehearsals/node_modules/playwright");

async function startNodePackage(directory) {
  const listen = http.Server.prototype.listen;
  const relayKey = process.env.STUDIO_RELAY_KEY;
  let server;
  http.Server.prototype.listen = function (_port, _host, onListen) {
    server = this;
    return listen.call(this, 0, "127.0.0.1", onListen);
  };
  delete process.env.STUDIO_RELAY_KEY;
  try {
    require(join(directory, "index.js"));
  } finally {
    http.Server.prototype.listen = listen;
    if (relayKey !== undefined) process.env.STUDIO_RELAY_KEY = relayKey;
  }
  await once(server, "listening");
  return { server, origin: `http://127.0.0.1:${server.address().port}/` };
}

async function checkPreviews(hosted, origin, site) {
  const routes = JSON.parse(await readFile(join(hosted, "routes.json"), "utf8"));
  const images = new Set();
  // A DOM parser supplies an implicit head. Check the bytes a crawler receives first.
  for (const path of [...Object.values(routes), "/?v=2"]) {
    const response = await fetch(new URL(path, origin), {
      headers: { "User-Agent": "LinkedInBot/1.0" }, redirect: "error",
    });
    assert.equal(response.status, 200, path);
    const head = (await response.text()).match(/<head>([\s\S]*?)<\/head>/i)?.[1];
    assert.ok(head, path + " needs an explicit head");
    assert.match(head, /<\/title>\s*(?:<!-- preview -->\s*)?<meta property="og:/, path);
    const tags = new Map(Array.from(head.matchAll(/<meta (?:property|name)="([^"]+)" content="([^"]*)">/g),
      match => [match[1], match[2]]));
    const canonical = site + new URL(path, origin).pathname;
    assert.equal(tags.get("og:url"), canonical, path);
    assert.ok(head.includes('<link rel="canonical" href="' + canonical + '">'), path);
    const length = key => (tags.get(key) || "").replace(/&[#\w]+;/g, "_").length;
    assert.ok(length("og:title") >= 15 && length("og:title") <= 250, path);
    assert.ok(length("og:description") >= 100, path);
    const image = new URL(tags.get("og:image"));
    assert.equal(image.origin, site);
    assert.equal(image.href, tags.get("og:image:secure_url"));
    assert.equal(image.href, tags.get("twitter:image"));
    assert.equal(image.href, site + image.pathname);
    if (images.has(image.pathname)) continue;
    const version = image.pathname.match(/-([a-f0-9]{12})\.png$/);
    assert.ok(version, image.pathname);
    const png = await fetch(new URL(image.pathname, origin), { redirect: "error" });
    assert.equal(png.status, 200);
    assert.equal(png.headers.get("content-type"), "image/png");
    const bytes = Buffer.from(await png.arrayBuffer());
    assert.equal(createHash("sha256").update(bytes).digest("hex").slice(0, 12), version[1]);
    assert.deepEqual([bytes.readUInt32BE(16), bytes.readUInt32BE(20)], [1200, 630]);
    const older = image.pathname.replace(version[0], ".png?v=" + version[1]);
    const legacy = await fetch(new URL(older, origin));
    assert.deepEqual(Buffer.from(await legacy.arrayBuffer()), bytes, older);
    images.add(image.pathname);
  }
  console.log("Checked raw previews on", Object.keys(routes).length, "pages and", images.size, "PNGs.");
}

async function checkReading(browser, options, origin) {
  const page = await browser.newPage({ ...options, javaScriptEnabled: false });
  try {
    await page.goto(origin);
    const list = page.locator(".direct-listen");
    assert.equal(await page.locator("header h1").textContent(), "Code to Score · Explore code through music");
    const players = await list.locator("audio[controls]").evaluateAll(items => items.map(item => item.src));
    const links = await list.locator("a[href*='.wav']").evaluateAll(items => items.map(item => item.href));
    assert.equal(players.length, 2);
    assert.deepEqual(links, players);
    await list.locator("ul").getByRole("link", { name: "Glyphs & Grooves" }).click();
    const copy = page.locator(".reading-copy");
    assert.match(await copy.innerText(), /Unicode/);
    await copy.getByRole("link", { name: "Read the example" }).click();
    assert.match(await page.locator("main pre").innerText(), /frame 24, sample 48,000/);
  } finally {
    await page.close();
  }
}

async function checkIntro(page, room) {
  const intro = page.locator("main .instrument-intro");
  await intro.waitFor();
  await page.emulateMedia({ forcedColors: "none" });
  const { color, background } = await intro.evaluate(element => {
    let surface = element;
    while (surface.parentElement && getComputedStyle(surface).backgroundColor === "rgba(0, 0, 0, 0)") {
      surface = surface.parentElement;
    }
    return { color: getComputedStyle(element).color, background: getComputedStyle(surface).backgroundColor };
  });
  await page.emulateMedia({ forcedColors: "active" });
  if (background === "rgb(36, 64, 202)" || background === "rgb(25, 39, 151)") {
    assert.equal(color, "rgb(255, 245, 218)", `${room} introduction should use paper on blue`);
  }
  function luminance(rgb) {
    const [r, g, b] = rgb.match(/\d+/g).map(channel => {
      const c = Number(channel) / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  const a = luminance(color), b = luminance(background);
  const contrast = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  assert.ok(contrast >= 4.5, `${room} introduction has ${contrast.toFixed(2)}:1 contrast on ${background}`);
}

async function checkRooms(page, base) {
  // A context-wide override in Firefox would also replace the palette during checkIntro.
  await page.emulateMedia({ forcedColors: "active" });
  await page.goto(base);
  const filters = page.getByRole("group", { name: "Filter instruments" });
  const expected = await page.locator("#data").evaluate(script => Object.keys(JSON.parse(script.textContent).rooms));
  assert.ok(expected.includes("afterglow") && expected.includes("freeplay"));
  const python = filters.getByRole("button", { name: "Python patterns", exact: true });
  await python.press("Enter");
  assert.equal(await python.getAttribute("aria-pressed"), "true");
  assert.ok(await python.locator(".selected-filter").isVisible());
  assert.ok(await page.locator("#players [data-category=python]").first().isVisible());
  await filters.getByRole("button", { name: "All", exact: true }).press("Enter");

  const rooms = await page.locator("#players a").evaluateAll(cards =>
    cards.map(card => ({ room: card.dataset.room, url: card.href }))
  );
  assert.deepEqual(rooms.map(card => card.room).sort(), expected.sort(), "All restores the complete catalogue");
  for (const { room, url } of rooms) {
    assert.equal(new URL(url).pathname.split("/").pop().replace(/\.html$/, ""), room, "Card opens its own instrument");
    if (room === "freeplay") continue;
    await page.goto(url);
    await page.locator("#preparing").waitFor({ state: "hidden" });
    await checkIntro(page, room);
    if (room === "families") {
      // The player can work even if the teaching example became one minified line.
      await page.locator("#example").selectOption("Singleton");
      assert.match(await page.locator("#code").innerText(), /function connectClock\(\) \{\n +b\.clock =/);
    }
    assert.equal(await page.locator("main #at-work").innerText(), "Where this comes up", room);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), room);
  }
}

async function checkPlayback(page, base) {
  await page.addInitScript(() => {
    window.studioChannels = null;
    const start = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...args) {
      const result = start.apply(this, args);
      // Ignore the short buffer that unlocks audio. Inspect the first scheduled bar.
      const buffer = this.buffer;
      if (!window.studioChannels && buffer?.duration >= 1 && this.context.state === "running") {
        window.studioChannels = Array.from({ length: buffer.numberOfChannels }, (_, channel) => {
          const samples = buffer.getChannelData(channel);
          return samples.every(Number.isFinite) && samples.some(value => value !== 0);
        });
      }
      return result;
    };
  });
  await page.goto(new URL("freeplay.html", base).href);
  await page.locator("#taps button").first().click();
  await page.evaluate(() => { window.studioChannels = null; });
  await page.locator("#play").click();
  const channels = await page.waitForFunction(() => window.studioChannels ||
    (document.querySelector("#play").dataset.action === "play" && document.querySelector("#audio").textContent));
  assert.deepEqual(await channels.jsonValue(), [true, true], "Free Play schedules finite signal on both channels");
  await page.locator("#stop").click();
}

async function afterglowBank(directory) {
  const html = await readFile(join(directory, "afterglow.html"), "utf8");
  const script = /<script data-bank src="(sounds\/[a-f0-9]{24}\.js)">/.exec(html);
  assert.ok(script, "Afterglow has a packaged sound bank");
  return script[1];
}

function rainRoom(page) {
  return page.locator("summary").filter({ hasText: /^Rain Room ·/ });
}

async function checkDisclosure(page) {
  await page.locator("#preparing").waitFor({ state: "hidden" });
  const summary = rainRoom(page);
  await summary.press("Space");
  assert.ok(await summary.evaluate(element => element === document.activeElement), "Rain Room takes focus");
  const snippet = summary.locator("..").locator("pre");
  await snippet.waitFor();
  assert.match(await snippet.innerText(), /reply_steps/);
  await summary.press("Space");
  assert.equal(await summary.locator("..").getAttribute("open"), null, "Space closes Rain Room");
}

async function checkOfflineRecovery(page, directory, base) {
  const bank = join(directory, await afterglowBank(directory));
  await rename(bank, bank + ".held");
  try {
    await page.goto(new URL("afterglow.html", base).href);
    await page.getByText("Put the sounds folder beside this player, then choose Try again.").waitFor();
    assert.ok(await page.locator("main").isHidden(), "A missing bank keeps the player covered");
  } finally {
    await rename(bank + ".held", bank);
  }
  await page.getByRole("button", { name: "Try again" }).click();
  await checkDisclosure(page);
}

async function checkHostedReadiness(page, directory, origin) {
  const bank = await afterglowBank(join(directory, "site"));
  const gate = Promise.withResolvers();
  await page.route(new URL(bank, origin).href, async route => {
    await gate.promise;
    await route.continue();
  });
  try {
    await Promise.all([
      page.waitForRequest(new URL(bank, origin).href),
      page.goto(new URL("afterglow", origin).href, { waitUntil: "commit" }),
    ]);
    await page.locator("#preparing").waitFor();
    const summary = rainRoom(page);
    await summary.waitFor({ state: "attached" });
    assert.ok(await summary.isHidden(), "The player keeps Rain Room hidden while its bank is held");
    assert.equal(await summary.evaluate(element => {
      element.focus();
      return element === document.activeElement;
    }), false, "A loading disclosure stays out of the focus order");
  } finally {
    gate.resolve();
  }
  await checkDisclosure(page);
}

async function main() {
  const [offlinePath, nodePath, revision, ...extra] = process.argv.slice(2);
  assert.ok(offlinePath && nodePath && /^[a-f0-9]{40}(?:[a-f0-9]{24})?$/.test(revision) && !extra.length,
    "Use node tools/release-smoke.cjs <extracted offline ZIP> <extracted Node AI ZIP> <release SHA>");
  const scratch = await mkdtemp(join(tmpdir(), "studio-release-smoke-"));
  let browser, server;
  try {
    const offline = join(scratch, "offline");
    await cp(resolve(offlinePath), offline, { recursive: true });
    const marker = JSON.parse(await readFile(join(offline, "release.json"), "utf8"));
    assert.equal(marker.revision, revision, "The offline ZIP matches the intended revision");

    const hosted = resolve(nodePath);
    const packageJson = JSON.parse(await readFile(join(hosted, "package.json"), "utf8"));
    const { site, worker } = packageJson.studioRelay || {};
    assert.ok(site, "Use the signed-relay Node AI ZIP");
    assert.equal(worker, "https://api." + new URL(site).hostname, "Signed relay targets the API subdomain");
    const home = await readFile(join(hosted, "site", "index.html"), "utf8");
    assert.ok(home.includes(`<link rel="canonical" href="${site}/">`), "Relay accepts the published site origin");
    const node = await startNodePackage(hosted);
    server = node.server;
    const response = await fetch(new URL("release.json", node.origin));
    assert.equal(response.status, 200);
    assert.equal((await response.json()).revision, revision, "The hosted ZIP matches the intended revision");

    await checkPreviews(hosted, node.origin, site);
    const companion = Object.keys(JSON.parse(await readFile(join(hosted, "inventory.json"), "utf8")))
      .find(name => name.endsWith("/patchbay-cloud.js"));
    assert.ok(companion);
    const current = await fetch(new URL(companion, node.origin), { method: "HEAD" });
    assert.match(current.headers.get("cache-control"), /immutable/);
    for (const path of ["patchbay-cloud.js", "patchbay-cloud.js?v=past"]) {
      const old = await fetch(new URL(path, node.origin), { method: "HEAD" });
      assert.equal(old.status, 409, "Previous players must reload before using the new format");
      assert.equal(old.headers.get("cache-control"), "no-store");
    }

    browser = await firefox.launch();
    const options = { viewport: { width: 390, height: 820 }, reducedMotion: "reduce" };
    await checkReading(browser, options, node.origin);
    const file = pathToFileURL(offline + "/").href;
    const offlineContext = await browser.newContext({ ...options, offline: true });
    await offlineContext.route(/^https?:/, route => route.abort());
    const errors = [];
    const offlinePage = await offlineContext.newPage();
    offlinePage.on("pageerror", error => errors.push([new URL(offlinePage.url()).pathname.split("/").pop(), error.message]));
    offlinePage.setDefaultTimeout(10000);
    await checkRooms(offlinePage, new URL("index.html", file).href);
    await checkPlayback(offlinePage, file);
    await checkOfflineRecovery(offlinePage, offline, file);
    assert.deepEqual(errors, [], "Offline player errors");
    console.log("Firefox passed offline room navigation and Afterglow sound recovery.");

    const hostedContext = await browser.newContext(options);
    await hostedContext.route(/^https?:/, route =>
      route.request().url().startsWith(node.origin) ? route.continue() : route.abort()
    );
    const hostedPage = await hostedContext.newPage();
    hostedPage.on("pageerror", error => errors.push([new URL(hostedPage.url()).pathname, error.message]));
    hostedPage.setDefaultTimeout(10000);
    await checkRooms(hostedPage, node.origin);
    await checkPlayback(hostedPage, node.origin);
    await checkHostedReadiness(hostedPage, hosted, node.origin);
    assert.deepEqual(errors, [], "Hosted player errors");
    console.log("Firefox passed Node room navigation and Afterglow keyboard readiness.");
  } finally {
    try {
      await browser?.close();
    } finally {
      if (server) await new Promise((resolve, reject) => server.close(error => error ? reject(error) : resolve()));
      await rm(scratch, { recursive: true, force: true });
    }
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
