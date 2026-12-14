# Connect the parts of Double Take

From the repository root, build the tape and open the link it prints.

```sh
uv run --locked python -m score.patchbay
```

Keep `rehearsals/patchbay.html` and `rehearsals/patchbay-cloud.js` together. The second file holds the optional Cloud organ. Both work offline. Rebuilding replaces both files.

Press **Audition**. A pickup leads into a four-beat call. Two replies follow, then the whole phrase plays again. The playhead follows the audio clock. In single-pass mode, changing the patch stops the take. Press **Audition** to hear the new version from the same start.

Select **Loop** to repeat the tape. Try **Hat roll** and pan a hit while it plays. The rack shows the new setting immediately. The playhead returns when the edit enters on the next available pass. While an instrument loads, the current sound keeps repeating. Clear **Loop** to finish this pass, or use **Stop** to end playback immediately. **Restore original** stops the tape and resets the patch.

## Which order cuts the tail?

1. Choose **Replies + echoes**. The first reply starts at 2.25 seconds. Listen at 4.25 seconds for repeats crossing into the next call, and at 9.00 seconds for the last tap.
2. Press **Swap order** and audition again. With Delay inside Gate, the gate now cuts each pair at its written end. The tape ends at 8.25 seconds. With Gate inside Delay the two extra beats take the tape to 9.25 seconds.
3. In **Trace a note**, compare **Reply input**, **After Delay** and **After Gate**. The six attacks become eighteen, then fourteen. Those positions count beats within the reply. **Full tape** counts from the first downbeat, with the pickup half a beat earlier.

The [Python decorators](patchbay.py) record each return as the sound travels back through the wrappers. Try one edit in a scratch copy. Change only `cut=True` to `cut=False` in the first call to `route` in its docstring. Predict which beats survive, then run the check. Restore the input and run it again.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_patchbay.py -v
```

## Follow one use of a motif

- **Adapter.** The source uses absolute ticks, MIDI pitches and note-on velocities. Velocity zero releases a pitch. At 480 ticks per beat, the pickup at −240 becomes beat −0.5. Change its velocity from 84 to 42 and inspect `1/Call/1`. Its level halves. Check the held MIDI 69 from beat 3 to 4.5 with **Sustained** selected.
- **Bridge.** Compare **Plucked** and **Sustained** first with **Live voices**, then with **Offline mix**. The same event IDs carry a different envelope. Live voices schedule individual sources. The offline renderer first mixes them into one stereo buffer.
- **Composite.** A and B use the same motif. B plays seven semitones higher. Change **In sequence** to **In parallel**. The first B moves from beat 6 to beat 4. The repeat shortens from eight beats to six. Follow `2/Reply/B/3` through the change. Its address stays fixed. A suffix such as `·2` marks its second echo.

## Hear eight hats from one wave

Choose **Hat roll**, then compare **Shared** and **Separate**. Audition each without moving a fader. The roll uses the same eight starts, levels and envelopes. The decoded mono sample has 7,680 float32 frames. One buffer takes 30,720 bytes and eight copies take 245,760 bytes. This count covers the hat waveforms alone.

Select hit 4. Pan it right and shorten its decay. The gold envelope changes over the same mint waveform. In the solo, that hit starts at 0.375 seconds. Each source has its own playback cursor. This is the **Flyweight** choice in the [browser player](web/patchbay.js).

## Interrupt the instrument request

**Audition** is the **Facade**. To isolate a step, choose **Full tape** and use **Compile**, **Validate**, **Prepare** and **Schedule** separately. Before Schedule the speakers stay quiet. The steps use the same event list as Audition.

Choose **Cloud organ** and enable **Pause before decoding**. Press **Audition**. The **Proxy** requests the companion script for the first time and waits with its samples. Choose **Close rack**, then **Open rack**. The previous take stays silent. Audition again and choose **Decode samples** to hear the new take. Later auditions reuse the bank until the rack closes.

Stop, close or change the patch during loading to withdraw that audition. A browser may still finish the transfer. The player detaches the request and checks the patch revision again after asynchronous work. To retry a missing instrument, rebuild the two files or switch to **Reed keys**.

[Connect parts](../planning/patterns.md#connect-parts) · [Return to Code to Score](../README.md)
