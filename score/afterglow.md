# Afterglow

Start with the complete 2:40 Super Reel Encore, take out the guitar or drums, and bring in a different sound over a few bars. The same instruments work in a Python arrangement.

```sh
uv run --locked python -m score.afterglow
```

Open the printed local address. The file holds all three edits and a bank of synthesized notes. **Play** starts the score. Choose an instrument under **Play along** and press a pitch or a drum pad. Each checked part belongs to the backing. You can remove a part to play it yourself. Reload the page to restore the written arrangement.

| Edition | Length | Listen for |
| --- | --- | --- |
| Master | 1:52 | The drums leave at 0:40 and return with a rising pluck figure at 0:44. |
| Social | 0:30 | The same kick lands at 0:20. The last two seconds come from 1:50 in the master. |
| Encore | 2:40 | The bells enter after the first ending. The dance kit arrives at 2:00. The last chord starts at 2:38. |

**Loop** repeats the selected edition, including its final release. Clear it to finish the current pass. **Pause** holds your place.

**Source** shows the time in the long arrangement. Change editions at the Social drum return and the player keeps that passage at 0:44. If the new cut skips the current passage, playback starts at its opening.

## Hear a chord one note at a time

At **Dance arpeggio** (2:00) the pluck starts on F♯, A♯, C♯, A♯ and E♯. In [dance_bar](afterglow_cues.py), indices 0, 1, 2, 1 and 3 choose those notes from a four-note chord. Turn **Pluck** off and back on. The pads hold the harmony through the change. [Rehearse a variation](../runbooks/arrange.md) to move the fourth note while the kick keeps time.

## Fade between sounds

Choose **Encore**, then **Dance arpeggio**. Leave the parts on. Press **Play** and choose **Shaped**. With a two-bar fade, the blend takes four seconds at 120 quarter notes per minute in 4/4. Choose **Original** to return. While paused, either button selects its sound immediately. The waveforms show the left channel before the blend.

- **Wobble** bends pitch with a 2 Hz change in playback position.
- **Shoegaze** mixes in four delayed copies, from 27 to 127 milliseconds behind the attack.
- **Glitch** repeats the first sixteenth of each beat through a smooth rhythmic gate.

Set all three amounts to zero to compare the same signal on both paths. The browser mixes stereo cues and schedules both versions together on its audio clock. Hiding the page pauses playback. Pad notes and switch settings stay in the tab.

## Use the instruments in Python

```python
from score.afterglow import RATE, VOICES, voice

plain = voice("open", 66, 0.7)
shaped = voice("open", 66, 0.7, wobble=0.35, haze=0.56, glitch=0.28)
```

`VOICES` lists the pluck, muted and open guitars, two pads, bass and both drum kits. Each call returns mono floating-point samples at 48 kHz. Use a MIDI integer from 0 through 127, a duration of 0.03 to 12 seconds and effect amounts from 0 to 1. The kits keep their recorded pitch contour. A shorter duration trims the hit. Leave headroom when summing voices.

## Move the lead and keep the downbeat

The first chorus cycles between F♯ major seventh and D♯ minor seventh. At the return, move only the first lead note, MIDI 78, half a beat later. The melody already plays fractional beats eight milliseconds behind the grid. Listen for the pluck at 20.258 seconds in Social while the kick and rising accent stay at 20 seconds.

```python
from pathlib import Path
from score.afterglow import arrange, render
from score.afterglow_cues import MELODIES
from score.export import publish, wav

later = ((0.5, 78), *MELODIES[2][1:])
edited = arrange({22: later})
publish(Path("rehearsals/later.wav"), wav(render(edited, "Social")))
```

Python counts bars from zero. The player shows the first bar as 1. To hear the original, run `uv run --locked python -m score.afterglow --wav Social`. Substitute `Master` or `Encore` for the longer cuts. Each command replaces the corresponding WAV under `rehearsals/`. The command renders the written score independently of the browser controls.

## Source and comparison

Driftframe Studios published the [Super Reel score and edits](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/96c029a75800728fdcc8c503709299e085560ea6/collaboration/super-reel) under the [Apache 2.0 license](reference/LICENSE). [The cues](afterglow_cues.py) preserve the main score and dance tail. [The instruments](afterglow_voices.py) use the eight harmonic weights from the original C4 analysis. The lead, paired guitars, detuned pads, bass, seeded kits and hats all come from synthesis. [The arranger](afterglow.py) shares the bank across edits and keeps the original release tails and four-millisecond splice fades.

During the port, the three local reference masters matched the production checksums. The maximum absolute difference between the reconstructed stereo arrays and those decoded masters was below 0.000029 on a full-scale range of −1 to +1, before the final WAV conversion. The browser uses a 16-bit sample bank and leaves room for live notes. Compare attack times there. Use the Python render for a level comparison.

[Project map](../README.md)
