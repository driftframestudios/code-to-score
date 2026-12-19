# Share the studio

Open the studio locally first. For a copy you can move to another computer, run this from the root of the checkout. Python 3.12 and NumPy build the players. [Node 22](development.md#choose-node-for-the-developer-tools) runs the packaging tools on the build machine. The receiving browser needs Web Audio and [DecompressionStream](https://developer.mozilla.org/en-US/docs/Web/API/DecompressionStream).

```sh
node --version
npm ci --prefix tools/compact --include=dev --ignore-scripts
uv run --locked python -m score.delivery
```

`--include=dev` installs the build tools even with `NODE_ENV=production`. If the builder reports missing or stale tools after a checkout change, rerun the install command from the repository root.

For a Python-only preview use `uv run --locked python -m score.delivery --readable`. This keeps the scripts and styles readable in both preview ZIPs. The local studio and static-only builds continue to run with Python.

Open `rehearsals/delivery/site/index.html`. For a second build use a fresh destination, for example `--output rehearsals/second`. The builder leaves existing folders with content intact. Keep the folder together. The sound banks use relative paths so the same pages work on disk and on a server.

| What you want | What to use |
| --- | --- |
| Edit a score, run a local model or regenerate a film | Keep the checkout and follow [setup](setup.md). Run `python -m score.home` in the project environment for standalone instruments. |
| Give someone the instruments and guides | Extract `studio-offline.zip` and open the root `index.html`. |
| Preview on a static host | Run `uv run --locked python -m score.delivery --static-only --output rehearsals/preview` and publish only `rehearsals/preview/site/`. |
| Offer AI arrangements in the browser | [Build the studio and Worker together](cloudflare.md). Web Audio plays the notes. Workers AI chooses from the musical settings. |
| Use GoDaddy Node Hosting | Upload `studio-node.zip`. Its root contains package.json, index.js and site/. The Node 22 server uses built-in modules. |
| Serve the studio on GoDaddy with Workers AI | Build the [Node ZIP for a routed Worker](cloudflare.md#serve-the-players-from-godaddy). If Node receives the API requests, use the [optional relay](cloudflare.md#when-the-node-host-receives-the-api-request). |
| Publish link previews | Add `--origin https://studio.example`, replacing the example with the approved HTTPS site root. The builder gives the homepage, each instrument, Free Play and the tour their own address, description and versioned 1200 × 630 social image. Local builds leave the host undecided. |

The portable ZIP keeps its guides, licenses, icons and revision marker alongside the players. Servers also publish `robots.txt` and `llms.txt`. With `--origin`, the public build includes link previews and artwork. The portable copy still opens from disk with relative links.

The portable studio plays rule-based replies and recorded examples. Start the local studio to use the model and [inspect a request](../score/diagnostics.md). On a phone, check that a swipe across the service blueprint moves between stages while the page scrolls vertically.

## What the ZIPs optimize

The [builder](../score/delivery.py) compacts each generated page once, before it writes links and the hosting inventory. [parse5 locations](https://parse5.js.org/interfaces/parse5.ParserOptions.html) keep changes inside inline styles and executable scripts. [CSSO](https://github.com/css/csso) keeps rule order (`restructure: false`, `forceMediaMerge: false`). [Terser](https://terser.org/docs/options/) keeps names and control flow (`mangle: false`, `compress: false`) and escapes inline script boundaries. The tape worker gets its content address after minification. The player still reads the same JSON. Examples, whitespace between elements and audio data keep their own formats.

- **On disk**, the ZIP compresses files for transport. Relative links work after extraction. The browser can open the players without a server or a dependency install.
- **On GoDaddy**, Node verifies the published bytes, serves the opening pages with Brotli when requested and offers gzip for text. Hashed sound URLs support long-lived caching. Keep one copy of each bank and let the server negotiate compression.

For a controlled comparison, build once with `--readable` and once with the default settings in separate folders on the same revision. Compare page bytes and both archive sizes. Check the same edits on disk and over loopback. Use the [package checks](#check-a-release) before handing off a release. The [source-view runbook](../runbooks/source-view.md) covers reversible copies for code review.

## Share a link

In the local server and Node ZIPs, copy the browser address. For example, `/freeplay?call=136` opens the instrument with its rhythm and `/score/duet` opens its notes. Older links such as `/freeplay.html?call=136` redirect to the same music. The server resolves only the pages in the build. The offline ZIP, static preview and standalone Worker build keep file links such as `seven.html`.

## Scan a release for secrets

Add `--release` to check a clean build before the files reach the output folder. On macOS or Linux, install Bash, Git, curl, tar, shasum and OpenSSL. The build downloads BetterLeaks from GitHub, checks its pinned digest and scans locally with provider validation off. For an offline preview, use the ordinary build above.

To recheck an original ZIP, use the same Python and compression environment that produced it. Run this from the checkout and substitute your archive path.

```sh
uv run --locked python -m score.release_audit rehearsals/host/studio-node.zip
```

The audit reconstructs the ZIP and the shared sound banks byte for byte. It verifies sample lengths, channel order, embedded WAV headers and SHA-256 digests. A fresh release also checks each bank against the digest Python recorded while compiling the score. Keep the original release checksum to establish which artifact you received.

BetterLeaks scans the filenames, code, sample indexes and companion files. Only verified compressed audio moves to a separate, excluded directory in the temporary copy. The check covers recognizable credential patterns. Review the source and provenance of the samples separately. The check cannot identify data deliberately encoded as playable audio.

If a finding or verification error stops delivery, keep the package private. Check the scanner download and build environment, inspect the affected inputs locally and rebuild from the reviewed checkout. Keep credentials and scanner output out of shared logs.

## Upload one reviewed build to GoDaddy

Make a clean checkout of the approved commit. Use an empty directory outside the checkout or inside the ignored `rehearsals/` tree.

```sh
node --version
npm ci --prefix tools/compact --include=dev --ignore-scripts
uv run --locked python -m score.delivery --release --output rehearsals/host
cd rehearsals/host
shasum -a 256 -c SHA256SUMS
```

For public link previews, include `--origin` with the final HTTPS site root when building. Every edition includes the studio icons. The builder adds social images when you provide the public address.

1. Select the latest Node 22.x patch and confirm it with `node --version` before running npm. Extract `studio-node.zip` in an empty folder. At its root, run `npm ci --omit=dev`, `npm run build` and `npm start`. The build checks every packaged asset against its digest. With PORT unset open http://localhost:3000/release.json and compare the full revision with `git rev-parse HEAD` in the source checkout. An ordinary local build reports a null revision.
2. In Node Hosting choose the Node 22 runtime and upload **studio-node.zip** directly to Preview. Keep `package.json`, `package-lock.json`, `index.js`, `runtime.cjs`, `routes.json`, `inventory.json`, `.airo/config.json` and `site/` at the ZIP root. Check the Node version in the build and startup logs. The host supplies the [runtime](development.md#choose-node-for-the-developer-tools). The server uses only built-in modules. This rules-only package runs with the port supplied by the host. The [signed AI relay](cloudflare.md#when-the-node-host-receives-the-api-request) uses a separate ZIP and one secret in the host environment. There is one ZIP for first install and updates.
3. Look for the build message that says the packaged files match the inventory. The runtime log gives the listening port and revision. If the dashboard retains a previous app’s commands, choose `npm run build` and `npm start`. Open the Preview root in a new tab. Check `/release.json`, open Developer docs, play a listening example and reload `/arpeggio` directly. Choose Arpeggio, press Play and change Direction to Down. Listen for the descending notes on the next bar.
4. After publication repeat the check on the final domain. Keep the previous Node ZIP and checksum. For rollback, upload that exact archive and check its earlier revision. Browser storage belongs to its origin. Preview and the final domain can show different saves.

For a ZIP you receive, compare its SHA-256 with the original build record before running it. The Node build checks the files under `site/` against the inventory. For a signed relay, also check `studioRelay.site` and `studioRelay.worker` in `package.json` against the two intended origins. In Preview, verify the deployed revision and play a listening example to check delivery through the host.

### Check a returning listener’s browser

Before replacing a build, play a tape and a Free Play loop. Leave the browser cache enabled. After the upload, open the studio again at the same address. Play the changed section in Chromium and WebKit. For Lead sounds, choose Bridge and start from the selection. Check both the playhead and the audio against a fresh visit.

Delivery puts tapes, the preparation worker, voice families and the Cloud organ at `sounds/<digest>/<file>.js`. The first 24 hexadecimal digits of SHA-256 identify the exact bytes. Both servers allow a year of reuse there. Keep the query in the cache key for listening clips and older pages. Node checks the bytes on startup, revalidates HTML and serves matching older bank URLs. A stale query or a bare companion alias gets 409 and a missing edition gets 404. Both responses carry `no-store`. Save the song and reload to get the current edition. The offline ZIP skips the compatibility bank.

Check the same sound twice on the public host. Inspect `Cache-Control`, `Age` and `CF-Cache-Status` separately from browser transfer size. A browser hit says nothing about the edge cache. Check a changed URL after an upgrade and again after rollback. Keep the API on `no-store`.

## What changes on a server?

The studio runs on the visitor’s device. The home page requests an excerpt when the listener chooses one. The browser can synthesize a pluck, schedule a loop and apply an edit without calling an inference service. The writing and audio clocks stay independent.

**GoDaddy.** The [Node app requirements](https://developer.godaddy.com/en/docs/api-users/hosting/app-requirements) call for a root package, build and start commands and the assigned PORT. The ZIP includes those commands and leaves node_modules out.

**Vercel.** A [GitHub integration](https://vercel.com/docs/git/vercel-for-github) can give each branch a preview. Use a build environment with uv and Python 3.12, the static command above and the output directory `rehearsals/preview/site`. For tighter control over the build environment, generate the site in a trusted release job, map it to [Build Output API](https://vercel.com/docs/build-output-api/v3) static output, and submit the validated output with [prebuilt deployment](https://vercel.com/docs/cli/deploy#prebuilt). Check the receiving plan’s file and upload limits first. Keep deployment credentials out of pull request jobs.

**A take for tomorrow.** In [Pattern studio](../score/patterns.md), Keep accepts an edit in the tab. **Save for 24 hours** puts one copy in this browser on this origin. Reload, open the preview and compare the changed note. Forget removes the copy. The page checks the expiry on access. Closing the page can leave expired bytes in storage until the next visit. A blocked save leaves playback available. The host receives no music or prompts from this feature.

**Local inference.** Node serves files. It has no route to an arranger on the visitor’s computer. For live answers use the [local model gateway](../score/gateway.md) from the checkout. Python can use SQLite phrase lookup, rhythm constraints and a written selection rule to choose from known phrases. That reproduces a bounded arranging task. Open-ended model replies also require a runtime, weights and memory. In the [local trial](../planning/local-model-trial.md) cold starts sometimes exceeded a two-second bar. The [Cloudflare release](cloudflare.md) uses a separate build with explicit requests and a shared daily cap.

**Optional films.** [Render just one study](../score/tapes.md#add-the-original-recordings-and-artwork) when you want its soundtrack and original views. The editable studies ship by default. The studio can rebuild the originals from source. A fixed film can preserve a chosen camera edit and final mix. For public examples, store approved movies, posters and captions under versioned keys in [R2](https://developers.cloudflare.com/r2/data-access/public-buckets/). Request a movie on demand. A public bucket exposes its objects, so keep working files separate. The studio has no dependency on an external film service.

## Check the first mobile screen

Open a fresh browser profile with a phone viewport and disable the cache. Check the homepage and a shared rhythm. The heading and introduction arrive in the HTML. The turntable covers the workbench until Free Play confirms it can receive input. Try Play separately to measure the first audio download.

Node compresses the homepage and Free Play with Brotli once at startup. Browsers that request gzip can still use it. The proxy can choose another encoding, so check the response headers on the deployed site. Compare first contentful paint, the largest visible content and the time to the workbench’s `workbench-ready` message on the same network and CPU settings. Keep the browser open through a delayed request and check that Retry preserves the selected rhythm.

## Measure like for like

I used a clean build of the studio before compact delivery and a fresh build of the same 26 players. I measured files in bytes with decimal units, gzip level 9 for each standalone HTML file and DEFLATE level 6 inside each ZIP. The earlier ZIP contained player HTML and the lazy Patchbay sample. I left out the standalone Seven WAV, optional recordings and development tools. The compact build in this comparison included the portable readings and artwork. Later releases also include Free Play and the listening desk.

| Payload | Before | Compact delivery |
| --- | ---: | ---: |
| Home HTML compressed in isolation | 6.80 MB | About 10 KB |
| Turnaround standalone HTML compressed in isolation | 3.59 MB | 157 KB |
| Offline player ZIP | 139.36 MB | About 53 MB |
| Node ZIP with the same players | — | About 53 MB |

The builder checks the actual ZIP against 100,000,000 bytes and the compressed home HTML against 100,000 bytes. The HTML figure excludes the icon, later requests and browser decoding. For a fresh check, run the build in an empty folder. Use `python -m zipfile -t` on each ZIP. Compare startup in a fresh browser profile and with cached sounds before drawing conclusions about time to the first note.

## Where the audio comes from

Python generates the studio sounds from scores and instrument definitions. The home page loads seven short WAV examples on demand. Free Play waits for the first Play gesture to load its shared kit and leads. The twelve [Arrangement tapes](../score/second_wind.md) each carry an event list, synthesis settings and a smaller set of reusable sounds. The player fetches the tape it needs and builds the stereo mix in the browser. Track settings and section edits change how the player mixes those parts.

The original film and interlude renders stay in the local rehearsal folder. A ZIP contains the ingredients for every room so it can play offline. To compare builds, use the compressed sizes of matching entries in each ZIP. Count `sounds/`, the compatibility bank and `home-audio/` separately. The browser requests a subset on each visit.

The arpeggio player computes and reuses each requested pluck. Other rooms share identical PCM samples. The builder groups sounds by the rooms that use them. The [lossless encoder](../score/rice.py) stores stereo as the left channel and its difference from the right. Within each channel it predicts 256 samples at a time, packs the prediction errors with Rice coding or keeps the original words when they take less space. An exact repeat can point to an earlier block in the same bank. Unpitched percussion in Arrangement tapes keeps its existing 8-bit encoding and uses DEFLATE. The reader reconstructs the original samples before enabling controls. This trades work and memory at room entry for a smaller download. Work grows with sample bytes and references. The builder holds the full input in memory. A browser opens only the banks for the chosen room.

## Check a release

1. Generate from reviewed sources. Keep unpublished material out of the named guides, score definitions and artwork. The builder reads an explicit set of guides and starts with an empty rehearsal folder.
2. Check the ZIP contents against the [list of guides](../score/reading.py). The player includes Evals Lab and its recorded comparisons. Keep the evaluation scripts, optional Python packages, judge prompts, saved votes and listening kit in the development environment.
3. Open the offline copy with networking off. In Free Play, change the rhythm and press Play. The first play loads just the selected families from `sounds/`. Check that the rule-based reply plays and the floating record opens. Play a home example, enter Turnaround, choose Arpeggio, press Play and change Direction to Down. Remove a bank from a disposable copy and check that recovery asks for the complete folder. Restore it and reload.
4. Try a second visit with scripts disabled. The two pickup clips and Developer docs remain available. Enable scripts for the interactive blueprint. On the Node copy, check the MIME type, byte ranges and social image separately.
5. Keep exports local until their publication scope is clear. A hosted preview needs separate checks for HTTPS, caches and physical devices.

### Check the extracted packages in Firefox

Run **Release packages in Firefox** in GitHub Actions, or build `studio-offline.zip` and the [signed-relay `studio-node-ai.zip`](cloudflare.md#when-the-node-host-receives-the-api-request) from the same reviewed revision. Extract each archive into its own folder. Run the [smoke check](../tools/release-smoke.cjs) from that source checkout with the [project’s Node version](development.md#choose-node-for-the-developer-tools). On headless Linux, start an audio server with a virtual output for Firefox.

```sh
npm install --prefix rehearsals --ignore-scripts --no-audit --no-fund playwright@1.62.1
node rehearsals/node_modules/playwright/cli.js install firefox
node tools/release-smoke.cjs /path/to/offline /path/to/node-ai "$(git rev-parse HEAD)"
```

In narrow Firefox, the check filters the catalogue, restores every instrument and follows its link. It checks both channels of the first Free Play bar for finite samples and a signal. A listening check on the target device covers speaker output. It restores an Afterglow sound bank in a disposable offline copy and holds an Afterglow sound bank during Node delivery to check when the disclosure can receive keyboard focus. It uses browser rules and leaves live inference to the hosted preview.

## Check crawler access

The server build copies [the crawler policy](../score/web/robots.txt) to `/robots.txt`. It invites crawlers to read the studio, instrument pages and documentation and asks them to skip `/api/`. The [Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309.html) relies on crawler cooperation. Keep authorization, request budgets and [rate limits](https://developers.cloudflare.com/waf/rate-limiting-rules/) on the serving path.

After deployment, request `/robots.txt` on the public hostname. Check for HTTP 200, a `text/plain` response and the expected rules. [Cloudflare managed robots.txt](https://developers.cloudflare.com/bots/additional-configurations/managed-robots-txt/) can prepend rules to the origin file. Review the combined policy before changing access for search, documentation or AI crawlers.

Check that `/llms.txt` serves the [agent discovery index](../llms.txt) as plain text. Follow a link to the operating instructions and a runnable example. The index helps readers discover routes. Authorization and crawler policy have their own checks.

## Check a shared link

Use `--origin` on a public build. The Node package serves one PNG per design. Each filename includes the first 12 hexadecimal characters of its SHA-256 digest. Earlier links such as `/identity/social.png?v=…` still reach the cover. The static and standalone Worker builds keep the earlier filenames on disk for those links. A shared rhythm keeps its settings in the link. The card identifies the room.

1. Check the raw response for the home page, an instrument and a guide. The explicit head places Open Graph tags after the title. The canonical and Open Graph addresses identify the page. The secure image and the card image share one absolute HTTPS URL.
2. Open that URL. Check for a 1200 × 630 PNG and the matching artwork. With scripts disabled, follow the instrument list to Glyphs & Grooves, its cue guide and the developer docs. The two home recordings use native audio controls.
3. After upload, repeat the check on the public site and submit the canonical URL to [LinkedIn Post Inspector](https://www.linkedin.com/post-inspector/). Compare its title, description and image with the response. A local fetch tests the package. The inspector shows what LinkedIn received or cached. If these differ, check the page and image requests in Cloudflare events and leave protections in place.

The home page and guides share the [cassette cover](../score/web/identity/social.svg). Render that PNG alone with `node tools/share-cards.cjs rehearsals/index.html home`. Check its domain at message size. [Apple Messages](https://developer.apple.com/documentation/technotes/tn3156-create-rich-previews-for-messages) can also use the shared touch icon. Keep that icon relative to the page so a local browser retrieves it from the preview host. The [Open Graph](https://ogp.me/) image uses the public HTTPS address.

The room covers use the studio catalog and [Audible Patterns drawings](../score/web/pilot-art.js). The hit strip illustrates the phrase on the cover. To refresh them, generate the players with `uv run --locked python -m score.home`, install [the browser test tools](development.md#check-the-first-edit-and-return-to-playback) and run `node tools/share-cards.cjs` from the root. Review the images under `score/web/identity/cards/` at thumbnail size. Local playback and ordinary packaging use the prepared artwork and need no renderer.
