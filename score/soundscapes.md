# Play and edit four soundscapes

Run this command from the repository root, then open the local link it prints.

```sh
uv run --locked python -m score.soundscapes
```

Choose a tape and press **Play**. Each arrangement repeats until you pause it or choose **Stop after this pass**. That option lets the last notes ring over a closing chord. The HTML file in `rehearsals/` holds the score, instruments and player. You can take it offline.

| Tape | One pass | First passage to try |
| --- | --- | --- |
| Window Seat · Glass | 3:12 · 4/4 | Bars 9–10. The guitar hands its top note to the glass pluck. |
| Night Ferry · Velvet | 3:36 · 6/8 | Bars 47–48. The electric piano adds two pickups to the end of the phrase. |
| Glass Signal · Acid | 3:00 · 4/4 | Bars 63–64. Choose **Solo drums** to hear the snare roll against the broken beat. |
| Long Exposure · Halo | 3:12 · 5/4, 7/4, 4/4 | Bars 32–33. Count steady quarters as the guitar stretches from five beats to seven. |

## Change the last answer

1. Select **Night Ferry**, choose **Solo answer** and loop bars 47–48. The answer is the melody you control. Each numbered pad plays one eighth note position, starting at zero.
2. Turn off pads 1 and 4 in bar 48. The display now reads `answer[48] = (2, 5)`. Listen for the two remaining notes against the same bass and drums in **Full mix**. Edits enter at the next available bar.
3. Choose **Plain answer** to hear the pitches and echoes with a simple tone. Switch back to compare the electric piano.
4. Choose **Download edits JSON**, then **Restore passage**. **Open edits JSON** brings the shorter answer back. You can also reopen the page, select Night Ferry and load the file there.

**Edit from the playing bar** moves the editor to the music. Select one, two, four or eight bars, up to the end of the tape. **Start empty** clears the answer in that passage. **Restore passage** returns it to the written score. Choose a section to leave a loop and jump to that part of the song.

Switching tapes keeps each draft in this tab. Reloading starts from the written arrangements. Save each tape separately before leaving. The JSON file records the tape title, edition and changed bars. The player checks those fields and each note position before replacing any edits. File indices count bars from zero, so bar 48 appears as 47.

## Change the score in Python

In [tapes.py](tapes.py), find the **Pickups** section of `FERRY`. Its motif is `(2, 5)`. The [reply function](soundscapes.py) selects the fill `(1, 2, 4, 5)` every fourth bar of that section. Change the fill to `(2, 5)` and rebuild to hear the shorter phrase throughout Pickups. Restore the original tuple and rebuild to compare. Increase the tape revision when an edit would change what an older saved take means.

Window Seat uses the [original rhythm section](band.py) and [written harmony](window_seat.py). Edit its answer, fill, cues and loop here. The alternate answer enters halfway through a section. To change the backing, edit [the tempo](reference/lesson.py), kit seed and bass in the original score and match those settings in the tape. The exporter checks the timing and bass against the actual bars. The other tapes use the chord voicings, drum patterns and seeded variations in [the arrangement code](soundscapes.py) and [score data](tapes.py).

The player prepares the current and next bar. It carries the previous bar’s ringing notes into each new one, including the return to the opening. Try **Glass Signal** from bar 96. The final pluck repeats twice over bar 1. **Stop after this pass** routes those repeats into the closing chord instead. The player protects the next downbeat for the final 90 ms. If you change the ending in that window, the button and message show which route the player has already cued. This holds through pause and resume.

[Get started](../README.md) · [Soundscape design](../planning/soundscapes.md)
