# Hear two answers to the same request

```sh
uv run --locked python -m score.compare push
```

Listen before opening the report. Each excerpt plays the glass answer in bars 9–10, then bars 11–12. The second pair keeps the written rhythm. Listen again with the order reversed. Which pickup leaves the guitar more room?

| Time | Take |
| --- | --- |
| 0 seconds | A |
| 8.5 seconds | B |
| 17 seconds | B |
| 25.5 seconds | A |

Open `comparison.json` beside the WAV. A uses the recorded reference. B uses the first run’s final rhythm. In the fixed comparison, bar 57 has a quick second pluck at step 2 and another pickup at 7. Bar 49 places the second pluck at 3 and ends at 6. Both are eligible. See whether your preference survives the change in order. The excerpts match average signal power across stereo channels. Your ear judges perceived loudness and musical fit.

## Find a missed pickup

The report compares two runs on the original revision. Each starts with the same request. Follow the stages in order. If lookup dropped bar 57, check the search first. If the reply chose bar 49 while both were present, check the request. A rejected answer gets one retry within the same 45-second review window. Late replies and exhausted retries leave the written rhythm in place. Elapsed milliseconds measure the request. Eighth-note positions describe the music.

`first_pass` counts runs that produced the target rhythm on the first try. `after_repair` counts additional matches after a retry. The target describes an engineering check. You may prefer either take. Record that judgment separately.

To compare an installed model, first follow [local model setup](../planning/local-reply.md#ask-the-local-model). Run this command from the repository root.

```sh
uv run --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 python -m score.compare push --local
```

This opt-in run records the installed model digest and the prompt version. Both players use the written voicing so the comparison isolates rhythm. Repeating a run replaces that mood’s local comparison files.
