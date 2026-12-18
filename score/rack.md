# Play a glass rhythm on the Studio rack

Run this from the repository root, then open **rehearsals/rack.html** in a browser. Running it again replaces that file.

```sh
uv run --locked python -m score.rack
```

Select **Glass reply** and press **Play**. The tape loops bars 9–10 of [Window Seat](README.md). Guitar marks steps 0, 3 and 6. The first pluck lands on step 1, a quarter of a second into the bar.

## Compare an echo

1. Drag the dial up 25 pixels or type **125** in **Draft delay (ms)**. Listen for two quieter replies to the first pluck, at 0.375 and 0.5 seconds into the next bar. The guitar keeps its rhythm.
2. Choose **Plain** to hear the draft steps with the glass repeats off. Switch to **Draft** to bring the repeats back. **Kept** plays the last setting you accepted on this tape. The playing line follows the audio clock while the next bar is queued.
3. **Cancel edit** restores the kept settings. Try the same delay another way. Use the step buttons or focus the dial and press an arrow key for 5 ms. Page Up and Page Down move 50 ms. Home and End select 0 and 500 ms.
4. Select **Draft**, then **Keep draft**. Switch to **Two-step** or **Rim echo** and come back. Each tape keeps its own notes and delay. **Undo keep** brings back the previous setting on that tape. Reloading starts a fresh rehearsal.

To change the phrase itself, tap a numbered glass pad or use Tab and Space. A filled circle marks a pluck. An empty circle leaves space. Both bars use the same steps over different chords. Choose **Open delay controls** to adjust the same dial in a larger panel. Escape or **Back to rack** returns focus to the same button.

## Follow the signal

[Python](rack.py) selects three pairs from the studio score and prepares the stereo repeats. The first travels left and the second travels right. The [rack](web/rack.js) gives the [transport](../docs/transport.md) one snapshot at a time. At 48 kHz, 125 ms is 6,000 frames. A repeat that crosses the seam finishes with the settings of the original attack.

## Why native controls

A local comparison mounted the [Investment Studio reel](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/reel-control.mjs) on one glass track in a native module and in a React 19.2 host. Both handled a tap, disposal, remount and an arrow key in Chromium and WebKit. Each edit fired once. The native host fits the existing standalone export and needs only the browser.

The original reel owns its selection listeners. Its stylesheet uses Studio theme variables. The duration dial reads staffing limits and draft fields, while the rack header mirrors a form submission. This player uses its own controls and styles for music. The [source project](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio) carries an [Apache 2.0 license](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/LICENSE). See the [source handoff](reference/README.md) for the instruments already in the score.

[Project map](../README.md) · [Studio design](../planning/studio.md)
