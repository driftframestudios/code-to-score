# Write a piece

Run `uv run --locked python -m score.sketch` and open `rehearsals/sketch.html` from the printed path. It starts with eight empty bars in 4/4 at 120 BPM. The file plays offline. Keep, track protection and undo belong to this tab.

## Give the drums the whole song

1. Choose **Warm groove**, **Write preview** and **Play**. The last four bars leave more space. Switch between **Kept** and **Preview**. The first kept take is silent. **Plain · dry** removes the glass echo.
2. Choose **Keep Drums**. Check **Drums** to protect that part. The other three tracks are still in preview. Choose **Keep all** to keep them too.
3. Select **Answer** in bar 8. Choose **Window Seat 89** under **Answer rhythm**, then **Use reference rhythm** and **Play here**. Only the last answer changes. The grid marks pending edits with dots. Select an earlier bar to compare the two takes.
4. Return to the last answer and change the chord. The two notes still enter on eighths 1 and 4, counting from zero. Python supplies the pitches for the new chord. Keep the whole preview to include the harmony, or restore the previous chord to keep the answer separately.

Tap any step to write by hand. **Why here?** explains the first attack. Protecting a pitched track also protects the chords. Finish the preview and clear track protection to undo a keep. You can undo up to 32 keeps. During playback an edit enters at the next available bar. Choose **Play here** to restart from the selected bar.

## Ask the local model

Follow the [gateway setup](gateway.md) to check the installed Qwen3 8B model and its digest. From the repository root run the optional editor with the following command.

```sh
uv run --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 --with aiohttp==3.14.5 python -m score.sketch --local
```

Open `http://127.0.0.1:8765/` on this machine. Check **Ask the local model**, edit the instructions and choose **Write preview**. For a sparse finish, try “Bring in the bass early, leave the last answer quiet.” Listen before keeping it. Use Ctrl+C in the terminal to end the session.

The local gateway receives the direction, your instructions, chords, range, track names, locks and any reference ID. The model chooses between two rhythm recipes per two-bar section. The direction sets the density. Python checks every choice. The browser applies the plan only to the selected, editable bars. A borrowed rhythm takes precedence on the answer. When that is the entire request, the editor uses the source directly.

**Recipe** identifies a written variation. **Local model** identifies a variation chosen by the model. **Window Seat** identifies a rhythm from the [source library](library.py). The chord supplies its pitches in attack order. Both generated and hand-edited notes use the same [instruments and timing](sketch.py).

Change a step while the model is working. The editor withdraws the request and preserves the manual edit. Write again to compare a fresh preview against the kept take. If the service is busy, clear **Ask the local model** to continue with the written arrangement.

## Change one input in Python

In a scratch copy of [the answer function](sketch.py), change the second example from `answer(1, (1, 4))` to `answer(2, (1, 4))`. Predict which pitch moves. Run `uv run --locked python -B -m unittest discover -s tests -p test_sketch.py -v`. Compare the two pairs in the failure, restore the chord and rerun.

[Return to Code to Score](../README.md)
