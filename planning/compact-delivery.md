# What visitors download and when Free Play is ready

On 19 December 2026, the compact GoDaddy package cut the gzip-compressed Free Play page by **21.6%** and the home page by **16.7%** against v0.6.9. The whole upload shrank by **0.24%**. The 79 unchanged audio assets alone account for 75,972,001 bytes inside each ZIP. Keep the recordings and sample rates intact. For the next performance study, measure which assets a visitor actually requests on the first Play and on a return visit.

[Build the two packages](../docs/delivery.md) · [Repeat the source comparison](../runbooks/source-view.md) · [Verify playback](../.agents/skills/verify-studio-packages/SKILL.md)

## Measure the same files at three points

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

## Compare the public host before and after v1

The pre-deployment readings below came from three HTTPS GETs per route on the public v0.6.9 host on 19 December. The server returned 200, gzip and `cf-cache-status: DYNAMIC` on all nine requests. Values are medians of compressed body bytes, time to first byte and total transfer time. Each curl invocation made a fresh connection. The operator will add the v1 column after verifying the new public revision. The dev builds above stayed local.

| Route | Before, bytes | Before, first byte / total | After v1 |
| --- | ---: | ---: | --- |
| `/` | 41,392 | 176 / 286 ms | Pending upload |
| `/freeplay` | 155,089 | 171 / 508 ms | Pending upload |
| `/glyphs` | 47,578 | 165 / 316 ms | Pending upload |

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
