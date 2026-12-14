# Which end does pop mean?

Play [One note early](../score/reference/README.md). When the player and editor share the melody, Python’s `take.pop()` removes the last pitch. Java’s `ArrayDeque.pop()` removes the first. Porting the call literally changes the opening note from MIDI 78 to 73.

## Replay both languages

Use the studio’s existing Python environment. The first command prints each take’s clock, arriving MIDI notes and expected sample positions. A dash represents a rest.

```sh
uv run --locked python -m tools.deques
```

With a JDK 21 installation on your path, run the same comparison from the checkout root in a terminal or PowerShell.

```sh
uv run --locked python -m tools.deques | java tools/Deques.java
```

[The Python fixture](../tools/deques.py) reads the lesson clock and the schedules from both players. [Java](../tools/Deques.java) takes the same notes, applies the operations, computes the positions and stops at the first disagreement. Both use a 48 kHz clock. Sample positions start at zero for each take. These are score times. The comparison leaves playback to the existing instruments.

| Take | What to compare |
| --- | --- |
| Rebind | Editing a separate copy leaves pitch 77 at sample 84,000 and pitch 78 at 96,000. |
| Remove | Calling `removeLast()` on the shared deque brings 78 back at 84,000. Pitch 73 follows at 96,000. |
| Wait | The third producer waits for a slot. Starting at 96,000 the consumer plays 66, 70, 73 and a fresh 66. |
| Stack | Taking the newest note first changes the sequence to 70, 73, 66, 66. |
| Drop | The third arrival finds both slots full. A rest at 144,000 leaves room for a fresh 66 at 168,000. |

## Compare the contracts

| Choice | [Python deque](https://docs.python.org/3.12/library/collections.html#collections.deque) | [Java ArrayDeque](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/ArrayDeque.html) |
| --- | --- | --- |
| Add at the tail | `append(x)` returns `None` | `addLast(x)` returns `void` |
| Take the oldest | `popleft()` returns the head or raises `IndexError` | `removeFirst()` or `pop()` returns the head or throws `NoSuchElementException` |
| Take the newest | `pop()` returns the tail or raises `IndexError` | `removeLast()` returns the tail or throws `NoSuchElementException` |
| Play a rest on empty | [The player](../score/queue_study.py) checks the deque first and returns an empty string. | `pollFirst()` and `pollLast()` return the selected end or `null` on empty. ArrayDeque rejects null elements. |

[One space left](../score/queue.md) uses two semaphore permits. An empty beat leaves both permits alone. Python’s `deque(maxlen=2)` would evict an older note on a third append. Java’s `new ArrayDeque<>(2)` would grow. The Java exercise replays the admission decisions on one thread. Python runs the waiting producer.

In a scratch copy, change `newest=True` to `False` in the `play` example and predict the next two notes. Run `uv run --locked python -B -m unittest discover -s tests -p test_queue_study.py`. Restore the example. Then replace `take.removeLast()` with `take.pop()` in Java and run the comparison again. Look at sample zero in Remove.

## Keep Java optional

A JDK and [single-file launcher](https://dev.java/learn/launching-single-file-source-code-programs/) are enough for the experiment. We verified it on JDK 21. Maintaining another audio engine or CI environment would duplicate the timing and instrument checks. When a queue policy or lesson changes, rerun the optional comparison and inspect the first changed beat. Python remains the studio runtime.
