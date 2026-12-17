# Afterglow

Build five songs from the same bank of synthesized instruments. Python assembles each bar from timed events. Change a rhythm or voicing and hear the result alongside the original parts.

```sh
uv run --locked python -m score.afterglow
```

Open the printed local address. Choose a song and press **Play**. The play-along pads follow its key. Turn off a part to play it yourself. **Loop** repeats the song. **Pause** holds your place. Switching songs starts the new score at its opening and keeps the mix controls.

| Song | Length | Listen for |
| --- | --- | --- |
| Encore | 2:40 | The drums return at 0:44. A second dance section starts at 2:00. |
| Black Ice | 1:20 | A grainy metallic bell over a sliding sub gives way to four kicks per bar at 0:24. At 0:40 the pad pulses through a drum break. |
| Rain Room | 1:36 | Syncopated guitar and pluck align at 0:24. Cascading triplets lead to a half-time trap beat at 0:48. |
| Folded Light | 1:36 | A repeating piano figure in E minor meets a chopped breakbeat at 0:24. The snare rolls double in speed at the end of each four-bar phrase from 1:00. The drums fall away at 1:24. |
| Night Signal | 2:00 | A swung jazz theme trades bars with the drums. A dance refrain opens at 0:30. A slower drum pattern under the same hook brings out B minor at 1:00. |

In [the scores](afterglow_songs.py), change the first bar of `reply_steps` from 12 to 13. The pluck now meets the guitar at 0:26. Check the prediction with `uv run --locked python -B -m unittest discover -s tests -p test_afterglow.py -v`. Restore the original boundary to pass the example again.

To render a stereo WAV, run `uv run --locked python -m score.afterglow --wav "Rain Room"`. Substitute `"Black Ice"`, `"Folded Light"`, `"Night Signal"` or `Encore` for the other songs. Python also keeps the film edits `Master` and `Social` for reproducing earlier work.

## Hear a chord one note at a time

At **Dance arpeggio** (2:00) the pluck starts on F♯, A♯, C♯, A♯ and E♯. In [dance_bar](afterglow_cues.py), indices 0, 1, 2, 1 and 3 choose those notes from a four-note chord. Turn **Pluck** off and back on. The pads hold the harmony through the change. [Rehearse a variation](../runbooks/arrange.md) to move the fourth note while the kick keeps time.

## Fade between sounds

Choose **Encore**, then **Dance arpeggio**. Leave the parts on. Press **Play** and choose **Shaped**. With a two-bar fade, the blend takes four seconds at 120 quarter notes per minute in 4/4. Choose **Original** to return. While paused, either button selects its sound immediately. The waveforms show the left channel before the blend.

Folded Light plays at 160 BPM. Two bars take three seconds. **Pluck** controls the felt piano in this song. Select **Felt piano** under Play along to try the figure yourself. The Python renderer and browser use 72,000 samples per bar at 48 kHz, so the last snare in a fast roll can ring into the next bar.

- **Wobble** bends pitch once per beat.
- **Shoegaze** mixes in four delayed copies, from 27 to 127 milliseconds behind the attack.
- **Glitch** repeats the first sixteenth of each beat through a smooth rhythmic gate.

Set all three amounts to zero to compare the same signal on both paths. The browser mixes stereo cues and schedules both versions together on its audio clock. Hiding the page pauses playback. Pad notes and switch settings stay in the tab.

## Use the instruments in Python

```python
from score.afterglow import RATE, VOICES, voice

plain = voice("open", 66, 0.7)
shaped = voice("open", 66, 0.7, wobble=0.35, haze=0.56, glitch=0.28)
```

`VOICES` lists the pluck, felt piano, muted and open guitars, two pads, bass and both drum kits. Each call returns mono floating-point samples at 48 kHz. Use a MIDI integer from 0 through 127, a duration of 0.03 to 12 seconds and effect amounts from 0 to 1. The kits keep their recorded pitch contour. A shorter duration trims the hit. Leave headroom when summing voices.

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
