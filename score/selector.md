# Which end plays first?

Run `uv run --locked python -m score.selector` and open the printed address. The file at `rehearsals/selector.html` plays offline. A new render replaces that file.

## Hear the order change

Choose **Reply** and **Queue**. Press **Next step** twice. Step 0 is a rest. At step 1, Python takes C♯5 (MIDI 73) from the left of the deque. F♯5 and A♯4 remain.

Choose **Stack** and tap step 1. The same phrase now starts on A♯4 (70) from the right. Step 4 plays F♯5 (78) either way. Each rest keeps its place because the deque holds only notes.

Keep **Stack** and choose **Tide**. Its first note lands on step 0. Return to **Reply** to hear the pickup again. **Play** loops the chosen phrase over the rhythm section from [Window Seat](README.md). Each pad auditions one glass note or rest on its own.

## Compare the controls

Use **Lists** for a side-by-side view of the motifs. The bars trace pitch and the dashes mark rests. The Queue and Stack previews follow the selected motif.

Choose **Cubes** during playback to keep one part in place while you turn the other. The right face previews the next choice. Drag left for the next face or right for the previous one. Release when the dashed outline appears. Drag back to the starting point or press Escape to cancel. A tap advances one face. A focused cube also accepts the arrow keys. Named buttons stay available under the cubes. Reduced motion makes turns instant. On touchscreens a vertical gesture scrolls the page.

Both views use the same [Python schedule](selector.py). During playback the dark panel follows the sounding bar. **Queued** marks a pending change on the step pads. The [transport](web/transport.js) protects the last 90 ms before the next bar, so a late edit can take one more bar. Tapping a pad stops the loop and auditions the selection immediately.

## Check the comparison

Run `uv run --locked python -B -m unittest discover -s tests -p test_selector.py -v`. Predict which note leaves first when you change the first Queue example in the docstring to Stack in a scratch copy. Restore Queue and rerun. The [test](../tests/test_selector.py) also follows the glass attacks into the exported events.

Lists open first so all choices are visible. The optional cubes give a focused keyboard user a way to cycle through motifs without tabbing across every button. To compare them, try Reply → Stack → Tide in each view and listen for a skipped note or a change in the backing. A listener can judge which view makes it easier to keep track of the unchanged part.

The player checks direction on release and keeps a cancelled drag separate from a tap. See the [drag handling](https://github.com/driftframestudios/fractal-two-by-two/commit/5e1c0181b815caa4510d76935be7e9450c8d3f901e8dfd014357225f5426c309) and [touch handling](https://github.com/driftframestudios/fractal-two-by-two/commit/802d11e17bda484b2fb011e66b9407a18df9a5a13564bd3c8b0301b2dadcbb7d) in Adjustable 2×2. The original cube controls take their gesture, focus and reduced-motion cues from Driftframe Studios’ [Adjustable 2×2](https://github.com/driftframestudios/fractal-two-by-two/blob/294d658041a3885e619be7a66847decd2663c9636dcca0e57181600110457e26/study/scene.mjs#L1015-L1055) ([Apache 2.0](https://github.com/driftframestudios/fractal-two-by-two/blob/294d658041a3885e619be7a66847decd2663c9636dcca0e57181600110457e26/LICENSE)). The [glass instrument credits](README.md#review-a-change) cover the reused sound.

[Return to Code to Score](../README.md)
