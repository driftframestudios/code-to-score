# Leave space after the guitar

Compare a recorded answer with your saved Window Seat take. This command uses the rhythms in the written score. You can run it offline with the standard project dependencies.

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.session render --revision 0
uv run --locked python -m score.suggestion room sparse --base 0 --bar 9
```

Use the current revision from status for both commands. Open the two WAV files at 16 seconds. In the original, the glass plays on eighths 1, 4 and 7. The answer borrows 1 and 4 from bar 89. Hear where the last pluck drops out at 17.75 seconds. The guitar and the next pair of bars stay in place.

Return to the original WAV to set the idea aside. Run the same proposal again to recall it. For a different rhythm use a fresh name and choose `push` for a pickup or `together` to double the guitar. The pair starts on an odd bar. A preview changes the timing of glass plucks only. The separate [model rehearsal](../planning/local-reply.md) also explores level and attack.

The editor can [keep the reviewed take](session.md#keep-a-reviewed-take) with its exact name and starting revision. The 45-second window covers preparing a file for review. Take as long as you need to listen. A live duet would need an earlier cutoff tied to the next entrance.

Press Ctrl-C to stop preparing a take. Check status after an interruption. If another musician kept a change, compare against that revision under a fresh name. The accepted version remains playable throughout.
