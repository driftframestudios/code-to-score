# Check what an arranger can change

Run `uv run --locked python -m score.tools` to list the operations available for Window Seat. The local host chooses the project, base revision, target pair, brief, grants and deadline. The arranger can propose a pluck rhythm. The musician keeps control of the guitar, bass, drums and the decision to keep a take.

| Version 1 operation | What the host permits |
| --- | --- |
| `read_selection` | Read the pluck steps on the selected pair. |
| `find_phrase` | Return up to two approved source bars for this brief. The host can narrow the result. |
| `transpose` | Return a separate pitch sketch from a named motif. Allow one octave either way and up to eight attacks over two bars. The saved rhythm stays intact. |
| `answer` | Check one complete reply of up to 256 bytes. The chosen source must belong to this search. Only the plucks on the selected pair may change. |
| `preview` | Render one stereo Window Seat WAV in memory from the checked proposal. |

## Compare a sketch and a rhythm

From the repository root, run this example with `uv run --locked python`. Use the revision from [session status](session.md). The example uses revision 0.

```python
import asyncio
from time import monotonic

from score.session import ROOT
from score.session_store import session
from score.suggestion import Request, recorded
from score.tools import Answer, Tools, Transpose


async def compare():
    request = Request("quiet", 0, 9, "sparse")
    with session(ROOT / "history.sqlite3") as db:
        tools = Tools(db, request, deadline=monotonic() + 45)
        sketch = await tools.call("transpose", Transpose("reply", -12))
        print(sketch.slots[1])
        print(await tools.call("read_selection"))
        print(await tools.call("find_phrase"))
        offer = await tools.call("answer", Answer(recorded(request)))
        print(offer.score[4].plucks)


asyncio.run(compare())
```

The sketch lowers MIDI 73 to 61. The recorded answer borrows bar 89 and leaves out the last pluck on bars 9–10. It keeps the destination pitches. Try `Transpose("theme", 1, copies=2)` to see the host reject sixteen attacks before expanding the phrase.

## Keep the decision with the musician

[The registry](tools.py) binds a trusted Python handler, input and output types, permitted track, effect, work limit and time limit to each operation. The Python host supplies the lookup and renderer. A provider supplies only the original reply text and its finish signal. The recorded fixture uses `stop`. A live adapter must pass the actual finish reason.

The host rechecks the revision and grants around each operation. If your project tracks allowed bars in a set, import `Grants` from `score.tools` and pass `grants=lambda: Grants(sources=allowed)` to `Tools`. Each read captures the current permissions. Start with `allowed = {89, 93}` and remove bar 89 after a sparse search. The registry refuses the old answer. A new request offers only bar 93.

A new search clears the previous candidate. A late worker may finish in the background. Its result stays outside the session. Only the [session editor](session.md#keep-a-reviewed-take) can accept a reviewed change through the local commands.

[Project map](../README.md) · [Agent design](../planning/agent.md)
