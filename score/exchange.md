# Reverse a melody while the loop plays

Use [Trace notes](note.md) for a single pitch or a linked pair. Open your own Python session when one edit depends on the whole phrase. Reversing the pitches keeps the rhythm and instruments in place. You can hear a different ending without moving the downbeat.

## Return an answer to Pattern studio

1. Run `uv run --locked python -m score.patterns` at the project root. Open the printed file. Choose **Reply**, then **Composite** and **Keep**. Press **Play**.
2. Open **Reshape the answer in your own Python session** and choose **Download notes**. Keep the player visible beside a terminal. The browser pauses playback when the page is hidden.
3. Start `uv run --locked python` at the project root. This opens Python’s read–evaluate–print loop (REPL). Use the actual path of your download. The player shows the suggested filename for this revision.

```python
from score import exchange

take = exchange.load("~/Downloads/notes-r3.json")
take.pitches
# (73, 78, 70)
line = take.pitches[::-1]
print(take.propose(line))
```

The slice reads the pitches backward. Paste the printed JSON line into **Paste the JSON result**. Review the revision and changes before choosing **Preview pitches**.

| Position in bar 2 | Time in loop | Written MIDI pitch | Proposed MIDI pitch |
| --- | --- | --- | --- |
| Eighth 1 · step 9 | 2.25 s | 73 | 70 |
| Eighth 4 · step 12 | 3.00 s | 78 | 78 |
| Eighth 7 · step 15 | 3.75 s | 70 | 73 |

The [player](patterns.md#keep-a-particular-note) schedules a preview at the next available bar. **Undo** reverses the edit. **Keep** accepts the preview in this tab. To try a different contour, download the new revision and load that file. For example, `take.pitches[1:] + take.pitches[:1]` moves the first pitch to the end.

## Interrupt and recover

Press **Ctrl+C** during a long Python calculation. At the prompt, inspect `take.pitches` or load the file again. The browser runs its own audio clock. During a rehearsal in Chromium and WebKit, the scheduled bars stayed two seconds apart through a Python interrupt. The next proposal changed the answer at steps 9 and 15.

Keep the result, reload the page and choose a different motif. Paste the earlier JSON. Even when the revision number matches, the editor keeps that result as text and disables Preview. Download the current notes and rerun your transformation. Each page has its own snapshot identity.

## What crosses the boundary

- The [loader](exchange.py) reads a UTF-8 JSON snapshot of up to 2 KiB. Each pitched lane has up to 16 entries with step, voice, original MIDI pitch and current pitch. Rests and snare hits stay in the studio.
- The [player](web/patterns.js) accepts a compact JSON array of up to 256 characters. It checks the format, revision, SHA-256 digest of the exact download and one integer pitch per answer note. Each pitch must be within an octave of the note’s original pitch. The digest identifies a snapshot. The musician decides whether to trust and preview its proposed notes.
- Run your own code in a Python environment you trust. The interpreter has your account’s file and network access. Its CPU, memory and terminal output limits come from your environment. The exchange uses local files and text. It starts no service or kernel. The [local agent](tools.md) uses typed operations. Keep generated code, retrieved passages and downloaded projects as data.
- Type `exit()` to close the interpreter. **Clear proposal** clears the pasted text. Delete the downloaded copies when finished. Closing the page clears its edits. For this transformation the existing interpreter covered the whole phrase, so the studio needs no additional kernel installation.

[Pattern studio](patterns.md) · [Project map](../README.md)
