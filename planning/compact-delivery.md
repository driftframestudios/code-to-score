# What visitors download and when Free Play is ready

In the 19 December 2026 staging rehearsal the GoDaddy upload fell from **84.11 MB to 62.40 MB** and the portable ZIP from **80.83 MB to 59.47 MB**. The same 94 tape sections produced identical stereo audio. Most of the savings came from the way the player stores sound. The earlier CSS and script pass made individual pages smaller, trimming 21.6% from the gzip size of Free Play but only 0.24% from the hosted archive.

[Build the two packages](../docs/delivery.md) · [Repeat the source comparison](../runbooks/source-view.md) · [Verify playback](../.agents/skills/verify-studio-packages/SKILL.md)

## Measure the pages before changing the audio

The original archives came from [v0.6.9](https://github.com/driftframestudios/code-to-score/tree/v0.6.9) at `e149c65`. Their checksums, revision markers and contents were recorded before editing. Both new builds used [4f55e6a](https://github.com/driftframestudios/code-to-score/tree/4f55e6a15bdf3c7f4b46a799b4abfc93f3f5d676a7f64ca4fd914502e3e55687), Python 3.12, NumPy 2.5.5 and Node 22.23.5 on an Apple M4 Pro. The readable comparison used `--readable`. The compact build used `--release` and carries the reviewed revision. Rebuilding the listening exercise records new elapsed times. Those counters and the revision marker can change the last few bytes.

All figures are bytes. The page, worker and transfer rows use the GoDaddy package. HTML totals cover all 77 pages after each destination’s link and metadata changes. Gzip uses level 9 on each extracted page with `mtime=0`. Brotli uses the packaged [Node server’s settings](../hosting/index.js). Actual transfers depend on the host and proxy.

| Payload | v0.6.9 | Readable control | Compact build |
| --- | ---: | ---: | ---: |
| Portable ZIP, 165 entries | 81,037,791 | 81,037,679 | 80,831,740 |
| GoDaddy relay ZIP, 205 entries | 84,320,783 | 84,320,674 | 84,114,554 |
| Portable HTML | 12,009,927 | 12,008,797 | 11,160,786 |
| GoDaddy HTML | 13,076,011 | 13,074,881 | 12,226,870 |
| GoDaddy inline CSS | 856,206 | 852,879 | 725,322 |
| GoDaddy inline executable JS | 2,175,572 | 2,175,542 | 1,455,088 |
| Arrangement worker | 22,459 | 22,459 | 12,274 |
| Home, gzip | 41,207 | 41,189 | 34,317 |
| Free Play, gzip | 154,780 | 154,757 | 121,395 |
| Glyphs & Grooves, gzip | 47,314 | 47,290 | 37,115 |
| Home and Free Play, Brotli combined | 162,736 | 162,761 | 132,498 |

The [CSS owner](../score/web/topic.css) pairs paper with the blue surface. The nested introduction in Film tapes inherits ink from its paper panel. The [exporter](../score/export.py) includes the cassette grid in the six rooms that use it. [The compactor](../tools/compact/pages.mjs) leaves other markup, inert JSON and teaching text in place. The [Singleton example](../score/families.py) comes from the readable function before packaging. The [worker address](../score/compact.py) follows its final bytes. The 12 tape addresses and all audio digests stayed fixed.

The build machine installs the [locked tools](../tools/compact/package-lock.json). A clean install with lifecycle scripts disabled and an npm audit reported zero known advisories on the measurement date. The archive carries the browser code and, for Node, its server, signed relay and verification files. Each ZIP passed the release scan and verification of 48 shared banks. The server used its built-in modules. Its inventory matched the extracted site.

## Time the first usable player

I measured the home page’s `workbench-ready` event from navigation start. [Free Play](../score/web/freeplay.js) posts this signal after mounting the song and evaluation panels. [Home](../score/web/home.js) verifies the sender and relays it to the frame. First paint, audio device startup and inference have separate clocks.

Each cell shows the median of ten fresh contexts at 390 × 850 CSS pixels, in milliseconds. I alternated build order, blocked external traffic, set reduced motion and simulated a daily limit on the hosted availability route. The local file run used HTTP interception because WebKit’s offline switch also blocked file navigation. The measured home and Free Play files matched the final pair byte for byte.

| Browser | Portable readable | Portable compact | Node readable | Node compact |
| --- | ---: | ---: | ---: | ---: |
| Chromium 151.0.7922.34 | 69.9 | 67.8 | 73.9 | 70.1 |
| Firefox 153.0 | 133 | 130.5 | 77.5 | 76 |
| WebKit 26.5 | 123 | 122 | 113.5 | 127.5 |

The WebKit loopback result warranted a repeat. Thirty further pairs gave 118 and 130 ms. With the server startup order reversed, 24 pairs gave 125 and 124.5 ms. In that last run the embedded Free Play response finished at a median 12 and 9 ms from frame navigation. Both home documents reached `DOMContentLoaded` at 21 ms. In that run WebKit received 197,145 bytes of gzip-compressed HTML for both pages combined on the readable build and 156,928 on the compact build. The readiness difference varied with the run, so a speedup claim needs evidence on the receiving host.

To repeat, register a capture listener on the top document before navigation. Record `performance.now()` on the frame’s `workbench-ready` event. Keep the cache policy, viewport, motion preference and availability reply fixed. Alternate which build opens first. Use Navigation Timing for the home document and the same-origin frame separately. For a frame inside a page, align the two `performance.timeOrigin` values before comparing timestamps.

## Verify the experience

- **Reading and layout.** Each browser opened both extracts at 390 and 1,440 pixels. Across 360 layouts all 21,678 measured boxes matched. Eleven introductions changed from ink to paper and one from white to paper. Solid cobalt contrast increased from 2.23:1 to 7.26:1 for the ink correction. The [Firefox check](../tools/release-smoke.cjs) verifies the colour and contrast separately from forced colours. See the [WCAG contrast criterion](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).
- **Visual comparison.** Of 432 image pairs, 156 changed only inside the expected introductions, including the repeated Observer state. Another 274 matched the fresh reference exactly. Two narrow Chromium captures of the delay field and Singleton example matched the initial saved baseline. Paired reruns showed the same edge variation on the old build. Waiting for the embedded frame and fixing pointer and scroll positions kept loading and hover states comparable.
- **Interaction.** The checks exercised filtering, instrument navigation, rule-based replies, undo, redo, keyboard focus, the floating record, the song guide and blueprint navigation. Sharing a clock moved both tempos to 121. Separating them moved only the second to 122. A deliberately flattened example failed the new check. Firefox also recovered from a missing bank.
- **Sound.** Twelve edited Glyphs WAVs and cue sheets matched. All 72 scheduled stereo buffers matched, covering 19,060,368 source frames. Six hosted worker replies matched their scheduled channels. This rules out a silent switch to foreground rendering in those trials. An independent comparison ran the same worker bytes over all 94 sections of the 12 tapes at 1× with the first available lead. Both channels matched across 201,154,028 stereo frames summed over tracks. These are digital comparisons. Device output and live inference need separate checks.
- **Review cost.** The [temporary source tool](../tools/source-view.mjs) reduced `o200k_base` input from 358,892 to 299,511 tokens across 63 scripts, 41 stylesheets, 36 HTML files and one score. All 141 unchanged views recovered the original bytes from verified snapshots. A single function can still be cheaper to read. An edited draft needs a diff and a behavior check.

## Keep the recordings and change how the browser receives them

For the audio comparison, use the archived compact build [a71f9e0](https://github.com/driftframestudios/code-to-score/tree/a71f9e009ae6bc86941c9d30c306a1d10324a44293a8821685f83cc745da0bc3) and the first staging pass [6af187b](https://github.com/driftframestudios/code-to-score/tree/6af187b467558799b2ab8c98d92f309b0a80fb82de80e753fafcb479cabdc0c0). The ZIP rows include headers. The remaining rows sum compressed entries inside the hosted archive. A changed revision and fresh retrieval timings can alter a subsequent build by a few bytes.

| Bytes | Compact pages | Staged audio |
| --- | ---: | ---: |
| Portable ZIP | 80,831,737 | 59,469,813 |
| GoDaddy relay ZIP | 84,114,549 | 62,396,501 |
| Shared banks | 38,206,074 | 27,111,357 |
| Twelve tape banks | 27,614,969 | 22,391,792 |
| Free Play kits | 2,535,798 | 1,885,592 |
| Cloud organ | 1,307,204 | 352,021 |
| Seven home WAVs | 6,307,956 | 6,307,956 |
| Afterglow page with its bank | 12,281,181 | 8,308,305 |
| Listening page with its bank | 3,853,127 | 1,808,803 |

The last two rows overlap the shared banks. Listening used to carry its recordings inside the page. Count the new companion request with the page. Counting the HTML alone would hide most of the cost. The hosted player has one extra source at bar 93. The other 80 sound assets match across the two destinations, including the preparation worker.

The browser already creates pads, bass, piano and other voices from [synthesis parameters](../score/web/tape-tones.js). The [encoder](../score/rice.py) packs the remaining pitched samples into blocks of 256. It chooses among five prediction orders and raw samples, using a reference when the same block occurs again. The [reader](../score/web/rice.js) checks the byte count and checksum before allocating its history. The [release audit](../score/release_audit.py) independently reconstructs every shared clip, checks its digest and reproduces the original envelope. The home clips keep native range seeking. Each tape and the Cloud organ still load on demand.

### Measure readiness and recovery

In a local file comparison of the hosted players, the time from navigation to Afterglow’s `studio-ready` event fell from 711 to 260 ms in Chromium, 849 to 325 ms in WebKit and 838 to 429 ms in Firefox. These are medians of three alternating visits per version in the development trial. A separate single visit to Listening took 14–41 ms longer across those engines. The extra decoding is visible on disk. Measure the network benefit separately on a public host.

Independent review decoded 1,614 portable clips and 1,615 hosted clips, then compared 107 Free Play samples, nine Cloud organ voices and seven WAVs. The two tape workers produced exactly the same 201,154,028 stereo track frames across 94 sections. All 72 captured playback buffers and 12 Glyphs WAVs matched the v0.6.9 observations. Cloud organ used the same 936 source buffers. The largest difference after browser mixing was 0.0000000596, within the variation between repeated reference mixes.

With the browser cache enabled, all three engines reused the three earlier kits on a repeat play. Switching the server on the same port left the previous tab with an unavailable Sweep bank. It received a 404 with `no-store`, started zero notes and offered recovery. Reloading kept Sweep selected, fetched its new version once and matched a fresh visit. When a damaged bank arrived on disk, the player kept Play unavailable until the file was restored. The same comparison then played again.

The staged Node package served all 77 HTML pages and 32 PNGs on both Node 22.23.5 and 26.15.1. Seven WAV range requests returned the expected bytes. The 29 room covers and one shared cassette cover serve all 77 pages. The browser fetches touch icons from the host it opened. Open Graph and large social cards use the public address. A real message preview remains a post-upload check.

## Check the decision that reaches the player

On the live compact build, a synthetic request for rising house music over steps 0, 3 and 6 returned a Cloudflare reply in 1,475 ms. The matching local Qwen3 8B request took 4,343 ms. Both selected the same harmony, direction and groove. Cloudflare chose Offbeats and Qwen left space until step 7. The browser restored the prior take. These single observations include different execution paths and say little about relative model speed.

- **Retrieval.** With eight notes per chunk, the [retrieval trial](../score/chunk_trial.py) found a match for each of ten held-out queries at both overlap settings. Sharing two notes missed one ending. Sharing three recovered all 13 occurrences in the first three results. Two additional queries for absent phrases returned no matches.
- **Tool access.** A mutable set could change both the old and new permission records. The [registry](../score/tools.py) freezes the grant and compares it again at each call. A separate check imports the actual files allowed into the isolated mix worker. That check caught a dependency on the archive encoder. The worker can read the call and offer steps 1, 5 and 7 with only its approved files.
- **Evaluation.** The [LangGraph rehearsal](../tools/trajectory.py) records the tools that ran. In the [recorded evaluation](../EVALS.md), the judge accepted five of six invalid traces. The policy check classified all twelve held-out cases correctly. Case 9 first diverged on the third step, after permission changed. Keep authorization in the host.
- **Worker.** The [Worker](../cloudflare/service.mjs) applies the short-term rate limit first. It rejects duplicate keys and fractional steps before reserving daily model calls. The release checks exercise this boundary locally. The Worker and GoDaddy ZIP have separate deployment paths.

## Compare the public host before and after v1

On 19 December the public host moved from v0.6.9 to the compact test build `a71f9e0`. Each cell reports medians of three fresh HTTPS GETs, with gzip body bytes and time to first byte / completion in milliseconds. These measurements cover the initial HTML. Measure playback and inference separately.

| Route | v0.6.9 | Public compact test | Public v1 |
| --- | ---: | ---: | --- |
| `/` | 41,392 · 176 / 286 | 34,363 · 173 / 258 | Pending upload |
| `/freeplay` | 155,089 · 171 / 508 | 121,779 · 167 / 290 | Pending upload |
| `/glyphs` | 47,578 · 165 / 316 | 37,385 · 170 / 224 | Pending upload |

Before upload, repeat the baseline if the public revision has changed. After upload, check `/release.json` against the approved commit. Use the same network and request headers for each pass. Record the date, response encoding and cache state with the medians. Run the commands on public pages only.

```sh
site=https://infratone.org
curl -fsS "$site/release.json"
for route in / /freeplay /glyphs; do
  for sample in 1 2 3; do
    curl -fsS --compressed -H 'Accept-Encoding: gzip' -o /dev/null \
      -w "$route %{http_code} %{size_download} %{time_starttransfer} %{time_total} %header{content-encoding} %header{cf-cache-status}\n" \
      "$site$route"
  done
done
```

Use a fresh browser profile and a returning one with the previous release cached. Check the visible introductions, a tape worker response, a loop edit, a WAV export and the next audible bar on a phone. Record any extra sound transfers and the first differing action. Keep the previous ZIP and checksum available for recovery. [Delivery and rollback](../docs/delivery.md#upload-one-reviewed-build-to-godaddy) covers the handoff.
