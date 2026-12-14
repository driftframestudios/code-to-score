# One space left

Hear what happens when three notes compete for two slots. Each take plays the same two bars. The first bar fills the queue. The second bar gives the consumer a beat at a time.

From the repository root, run the command and open the printed address.

```sh
uv run --locked python -m score.queue_study
```

Press **Play** to hear every take in sequence. Check **Loop** to return from Priority to Wait and repeat the whole sequence. **Replay take** starts the selected take again. Select a take to jump to its first beat. Tap a beat to pause there. The boxes show the notes still available after that beat. The circle shows what played.

## Follow C♯

| Take | Beats 5, 6 and 7 | What happened |
| --- | --- | --- |
| Wait | F♯, A♯, C♯ | The first note frees a slot. The waiting producer adds C♯ behind A♯. |
| Drop newest | F♯, A♯, rest | The producer sees a full queue and skips C♯ on beat 3. |
| Latest first | A♯, C♯, F♯ | The consumer removes the newest note. The waiting C♯ enters and plays before F♯. |
| Cancel | F♯, A♯, rest | C♯ starts waiting on beat 3. The producer task stops on beat 4. |
| Due time | F♯, A♯, C♯ | Two notes share beat 5. The earlier arrival plays first. C♯ becomes eligible on beat 6. |
| Priority | F♯, C♯, A♯ | Rank 1 beats rank 2 once C♯ becomes eligible. F♯ still plays on beat 5. |

**Drop newest** and **Cancel** sound identical. Step through beats 3 and 4 to see which producer waited. In both takes the drums continue through the rest. A fresh F♯ comes through on beat 8.

[The Python study](queue_study.py) uses a deque and a semaphore with two permits. An event signals the third offer. The consumer controls the release, so a slow machine can reproduce the same order. The delayed takes use separate heaps for future and ready notes. Each arrival gets a unique sequence number to settle ties.

[The mixer](queue_music.py) reuses the same backing for each take. The pulse is 120 quarter notes per minute in 4/4. D♯m9 moves to F♯maj9 under F♯4, A♯4 and C♯5. The drums use seed 1099. The player follows the exported audio clock. Each half-second beat represents an operation in the recorded sequence.

## Compare the isolated notes

The plain take keeps the drums and uses a sine lead. Listen for C♯ at 3 seconds, then compare the rest at 7 seconds.

```sh
uv run --locked python -m score.queue_study --plain -o rehearsals/queue-plain.html
uv run --locked python -m score.queue_study -o rehearsals/one-space-left.wav
uv run --locked python -m unittest discover -s tests -p 'test_queue_study.py'
```

The study adapts the waiting producer and offer signal from [One space left](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/space.py) by Driftframe Studios. The instrument uses a new queue, arrangement and interface with the [reference voices](reference/music.py) under [Apache 2.0](reference/LICENSE).

[Back to Code to Score](../README.md)

[Compare queue order and rests in Python and Java](../docs/deques.md)
