# Build a family of instruments

Run `uv run --locked python -m score.families` and open the printed file. Play **A**, then **B**. Both play MIDI 66, 70, 73 and 77 up and back. Each step lasts an eighth note. At 120 quarter notes per minute the answer starts one second in.

Choose **Loop** to repeat A, B or both. At 120 BPM the eight plucks return every two seconds. Change one studio to 80 BPM and its next full pass lasts three seconds. Each studio picks up edits when it schedules its next pass, up to 90 ms ahead. Clear **Loop** to let the current pass finish or press **Stop** for silence now.

## Keep the chord, change the construction

Choose **Lead only** and **Afterglow**. The open guitar replaces the string and the four returning notes keep the glass voice. Choose **Whole family**. The returning notes now use the Super Reel pluck. The family's attack ramp lasts 32 ms. Build through **125 ms echo** to put a repeat halfway between the original attacks at 120 BPM. The delay stays in milliseconds when you change tempo.

The [Python source](families.py) prepares each stage. The browser reads those settings, decodes each requested waveform once and gives each attack a separate playback source. The gain ramp acts on the recorded waveform, which already has its own envelope. The two studios share a browser audio device.

| Choice | What changes | When a smaller solution fits |
| --- | --- | --- |
| Preset | A name selects an instrument family. | A dictionary covers a fixed menu. |
| Factory Method | A channel subclass supplies the lead for the same four notes. | Pass a callable when only one construction step varies. |
| Abstract Factory | One supplier pairs the lead, reply and envelope. | Store a single value object when the parts already exist. |
| Builder | The builder captures a patch at each step. Earlier stages keep their own settings. | Use one constructor for a complete preset. |
| Prototype | The copy owns a new patch. A shallow copy shares the nested attack control. | A frozen value suffices when controls never mutate. |
| Singleton | **Share one clock** models a singleton’s coupling within this page. The tempo in A sets the initial shared value. | Give each sequencer its own clock when musicians want independent tempi. |

## Hear what a copy shares

Check **Share attack on copy** and press **Copy A to B**. Change the attack in B. Both readouts move. Clear the checkbox and copy again for an independent envelope. The clock setting works separately. Start the two studios at different tempi, then share the clock and play both. Set the shared clock to 110 BPM. **Restore A** gives A a fresh 120 BPM clock and envelope. B keeps its own settings at 110 BPM. **Restore both** returns to two independent projects. The construction menu shows Python for the patch decisions and the actual browser function for the clock.

In a scratch copy of [families.py](families.py), change `independent=True` to `False` in the example. Predict the first attack after the second becomes 64 ms. Run the check, restore the original input and repeat.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_families.py -v
```

[Afterglow](afterglow.md) · [More patterns](../planning/patterns.md) · [Studio](../README.md)
