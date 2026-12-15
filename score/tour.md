# Follow a change from Python to the band

Choose **See tutorial** beside a heading on the [home page](../README.md). The gold frame points to controls you can use while the music plays. Use **Next** and **Back** to move the frame. You can scroll and edit at any step. Close the guide when you want to keep playing on your own.

- **Free Play** follows your rhythm from the first tap through a reply, a drop, a drum fill and an editable song.
- **Play and write music** follows a recorded AI decision back to the Python behind it. Evals Lab compares two answers to your own rhythm.
- **All instruments** follows the current filter. Choose a group to shorten the route or choose All to see the full set.

## Hear six Python edits

Under **Play and write music**, choose **Watch six film scenes** and press **Play tour**. Each scene plays two takes against the same backing. The tour includes 50 seconds of music. The two-second phrases play twice so you can hear the change again.

Choose either take to stay with it. **Loop take** repeats it while you read the Python. Pause and move the playhead to inspect one note. Open the instrument below the code to try your own edit. Each instrument opens with its own controls and starting score.

| Scene | Change to listen for | Where to keep playing |
| --- | --- | --- |
| Rings | Subtract one from each pluck position. Three answers land on the guitar attacks. | [Window Seat](README.md) |
| Tape | Move a four-note slice across a cut. G B E D becomes G B D E. | [Film tapes](tapes.md) |
| Drums | Reverse the order of snapping and delaying a hit. The roll starts 100 ms earlier. | [Drum cut](tapes.md) |
| Pairs | Give a fifth note a default accent when four accents run out. Listen for D over the band. | [Pairing board](tapes.md) |
| Stream | Move a simulated arrival from 3,400 to 3,401 ms. The last pluck misses its deadline. | [First note in](stream.md) |
| Encore | Change one chord index in the Afterglow arpeggio. Two high plucks land side by side. | [Afterglow](afterglow.md) |

## Check a camera change

[The renderer](tour.py) writes each take and its foreground attacks together. [The player](web/tour.js) reads the audio position on each frame. Try the Stream scene at 3.5 seconds. The first take shows E♯. The second shows a rest while the guitar continues.

On a phone, scroll from the drawing and again from the playhead. The music should keep its place. Tap the rail or release a horizontal drag to seek. Leaving the page pauses playback. Reduced motion starts in **One take** with the rotating parts still.

To check the Encore decision, change `played(3)` to `played(2)` in the example in `figure`. Predict which of the two pitches will move. Run `uv run --locked python -B -m unittest discover -s tests -p test_tour.py -v` and compare the result with your prediction. Restore the example and run it again. See [the camera study](../planning/visual-instruments.md) for the film sources.
