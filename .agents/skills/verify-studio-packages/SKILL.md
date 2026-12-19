---
name: verify-studio-packages
description: Checks a Code to Score release candidate from its extracted portable and Node ZIPs. Applies when reviewing package contents, a browser regression, sound delivery or a handoff to the site owner.
---

# Verify the studio packages

## Contract

- **What** — Match each ZIP to the source revision and demonstrate what a listener can open, play and recover.
- **When** — A shared player, sound bank, route or packaging change reaches the release candidate. For a single score edit, start with [Rehearse a change](../rehearse-a-change/SKILL.md).
- **Boundaries** — Work with fresh local copies and fixed inputs. The owner chooses the public origin, live inference budget and release actions. Keep credentials in the deployment environment.
- **Result** — The release owner can identify the exact file for each destination, the first failed action if any, and which checks still need the deployed host or a device.

## Choose evidence by destination

Use [delivery](../../../docs/delivery.md#check-a-release) for current commands and the [signed relay guide](../../../docs/cloudflare.md#when-the-node-host-receives-the-api-request) for the hosted build. Record the source SHA, tool versions, build mode and approved public origins. Build with `--release` from a clean checkout into fresh directories. Compare the revision in each extracted `release.json` with the intended SHA. A clean checkout can still be behind the branch under review.

For a handoff, match both ZIP digests to a trusted build record before you run any packaged code. Inspect `package.json` as data. Compare `studioRelay.site` and `studioRelay.worker` with the owner's intended pair when using the signed relay. A valid package for a different site can pass its build and reject every request from the intended site. The Node inventory covers `site/`. If a digest or destination differs, keep the candidate local and rebuild from the approved revision and origins.

| Destination | What to open | What a failure can reveal |
| --- | --- | --- |
| Portable | Extract `studio-offline.zip`. Open `index.html` from disk with network access blocked. | A clean server route can hide a broken relative link. A cached bank can hide a missing file. |
| Node with Workers AI | Extract `studio-node-ai.zip` into its own folder. Run the packaged build and serve it on loopback. | A static preview skips Node verification, routing and relay settings. An ordinary `studio-node.zip` serves a different experience. |

### Separate visual changes from packaging

Install the [locked development tools](../../../tools/compact/package-lock.json) with `npm ci --prefix tools/compact --include=dev --ignore-scripts` in the checked Node shell. Capture a reference before editing. For a minifier change, compare `--readable` and default builds of the same source with the same origins. Keep the baseline, tool versions, viewport and inputs together. Record raw HTML, compressed transfer and archive bytes separately.

Compare an introduction on blue and one on paper, the Singleton code in Two studios, one chord, and a keyboard action on each delivery path. Check playback from the scheduled stereo samples or exported WAV. A moving playhead can accompany silent audio. Isolate the first unexplained difference by comparing the generated page, its code blocks, the addressed sound bytes and the state of the actual player. Rebuild from corrected source before sharing.

### Account for every file

Compare the archives by path and digest, stripping the Node `site/` prefix for the comparison. Inspect differences by purpose. The [builder](../../../score/delivery.py) selects the players and clips. The [compactor](../../../score/compact.py) groups samples by reader. A bank, tape or worker can load only after a choice. Trace those URLs through the score before removing a file that the first load skipped. Keep licenses, the revision and the guides. The server also needs discovery files, routing, inventory and runtime files. Match each public link card to its image. Keep build reports beside the ZIPs.

For a packaging-only change, compare the complete set of sound paths and bytes against the accepted build. For a musical change, name the intended differences and check an unaffected neighbor. Run the [release audit](../../../score/release_audit.py) on the actual handoff files if they arrived separately. A byte-identical bank establishes file integrity. Playback needs its own check.

### Select the smallest browser check that catches the fault

- Run the [Firefox package check](../../../tools/release-smoke.cjs) on the two extracted roots. It follows the catalogue after a filter change, checks stereo samples, withholds a bank and exercises recovery. A running audio context can still schedule silence.
- If Play stalls, check the document’s visibility, the audio context’s state and whether its clock advances. Try one button that opens the same sample rate in a blank page on the same engine. If that also stalls, report both observations. In the player, check that the visitor gets a retry, a late device response leaves playback stopped and the next gesture starts one loop. A successful retry deserves its own result alongside the first failure.
- For a shared layout or disclosure change, use the [reading check](../../../tools/reading-layout.cjs) and check the changed page at phone and desktop widths. Bracket a suspect breakpoint. Open the disclosure with the keyboard, inspect the content, close it and confirm focus returns. Check visible text and the clickable area separately.
- For a change to loading or returning to a player, run the [first-edit check](../../../tools/first-edit.cjs). Try one edit before and after navigation. Distinguish a page restored from history from a fresh document.
- When an engine blocks local navigation under network emulation, record that limitation. A loopback check establishes server behavior. Preserve a separate result for disk navigation.

### Resolve a mismatch

If one ZIP fails, follow the first missing link, request or sample to its source. For example, a missing bank should keep controls covered, explain how to restore the folder and allow a retry. Test on a disposable copy. Restore the file and operate the control. Repair the source, regenerate the affected packages and repeat the failing check. A change to the revision requires a fresh matched pair.

## When the audio format or public preview changes

Keep an extracted copy of the last release for comparison. Decode each bank with its matching player. Compare channel count, frame count and sample bytes by sound identity. For a tape, compare the scheduled stereo sections as well. A matching compressed size says little about the sound. Check that a held request cannot start playback after Stop. For small floating-point differences, compare repeated renders of the unchanged player on the same engine first.

Leave the cache enabled and replay a changed tape. A current bank URL should return the expected bytes. A prior address that has disappeared should leave the song recoverable and the response cache clear. Save the song before reopening the current player.

For [shared links](../../../docs/delivery.md#check-a-shared-link), check both the raw HTML and a browser with scripts disabled. A browser can infer a missing head. A text extractor may instead display the first visible heading. The package smoke test reads only explicit heads, checks the page address and follows the versioned PNG to its bytes. Compare the home link with a query variant. Both should describe the same page and keep shared settings private.

Follow the instrument index to a specific lesson, such as Glyphs & Grooves. Check its guide, the native home recordings and the public `llms.txt` link against the same release. After upload, compare the provider’s preview with the public responses for the page and the image. Report the specific layer checked. A provider can cache a card longer than a browser caches the page.

## Handoff

Return each ZIP’s name, byte count and SHA-256, the revision, the relevant browser and playback observations, and any outstanding host checks. Distinguish a simulated quota response from live inference and a scheduled signal from physical speaker output. Retain a new CI check when a plausible regression passed the previous check and the added observation distinguishes it.
