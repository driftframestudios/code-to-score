# Hear the pickup

Run `uv run --locked python -m score.listening` and open the printed file. Play the pickup and remove bar 57. The search now offers bar 49. The last pluck moves from step 7 to 6, a quarter second earlier. Restore bar 57 to hear the original comparison. Switch to the sparse part while the guitar continues.

## Inspect the evidence

```sh
uv run --locked python -m score.listening --evaluate
uv run --locked python -m score.listening --evaluate --without-pickup
```

Each command creates a temporary session. The JSON shows ranked sources, the selected source, the target eighths from score.compare, the proposed plucks and the triggers that reach the mixer. A missing or extra note is measured against that target. The listener decides which version suits the song. Each worker reports selection and validation time. Total elapsed time includes retrieval and rendering. On the static player these times describe the build machine.

After [setting up the local model](gateway.md), run both requests through the [two arrangers](ensemble.md).

```sh
uv run --offline --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 python -m score.listening --evaluate --model
```

In two local Qwen3 trials, both workers initially returned allowed choices that missed their targets. I described the timing in eighths in each brief. In the next two comparisons the pickup landed twice, and the sparse part matched once. Check the returned notes even when the model supplies valid JSON. Run your own comparisons before drawing conclusions about a model.
