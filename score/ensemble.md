# Compare two arrangements

Play the same guitar with room for a vocal or with a pickup into the next bar. Start in the checkout with a fresh [Window Seat session](session.md).

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.ensemble bridge --base 0 --review
```

Use the revision from status and a new name each time. Open the printed folder and listen to original.wav, sparse.wav and push.wav. All three start at bar 9 and run through bar 10. Listen for the glass on the final eighth of bar 9. Enter `push` or `sparse` to stage that exact arrangement as a full preview. Press Enter to finish with the clips. Use the [session commands](session.md) to accept a preview.

## Who chose the rhythm?

By default each worker uses the highest ranked alternative from [scoped hybrid retrieval](context.md). After [setting up the pinned model](gateway.md), ask it to choose from each shortlist.

```sh
uv run --offline --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 python -m score.ensemble chorus --base 0 --model --review
```

Python starts both jobs against the same revision with 45 seconds for the pair. The gateway limits simultaneous requests. During recovery it tests the provider with the first job before sending the second. Each worker can read its selection, find examples and return one source bar. Python verifies that choice, writes the notes and mixes the audio.

A failed worker cancels its sibling. Retry with a new name after checking the runner. An edit, withdrawn source or changed preference invalidates a pending review. Read the current revision, then compare again. Staging rechecks the score and reuses the reviewed choice, so a second model response can’t change the notes.
