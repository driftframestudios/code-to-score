# Compare what the listener hears

Choose a question first. If you want a sparser reply, count attacks. If you want a warmer one, let the listener compare the same phrase with two voices at similar levels.

## Start with a fixed call

Use pads 1, 4 and 7 in Evals Lab. Keep the backing, key, bass rhythm and voice steady. Offbeats answers on 2, 6 and 8. Space keeps only 8. Ripple plays 2, 3, 5, 6 and 8. Play A and B in both orders. Use B only when you want to change the mix.

Run the same comparison locally with the [mix server](score/stdio.md). In a scratch copy, change the first `options("036")` example in `score/mcp_mix.py` to `options("0123456")`. Predict the result and run the focused check. The single gap collapses all three answers into one. The example should report an empty list of alternatives. Restore the original and repeat.

```sh
uv run --locked --extra mcp python -B -m unittest discover -s tests -p test_mcp_mix.py -v
```

## Count choices and collisions

A fixed Free Play call has 81 model plans across three chord progressions, directions, beats and reply rules. The selected sound is supplied separately. Arrangement has 16,632 six-field decisions before seeds and echo settings. Scope and mutes can make different plans sound alike. These are menu counts. A provider may favor a few settings.

```python
from collections import Counter
from math import prod
from score import directions, freeplay

for choices in (freeplay.CHOICES, directions.CHOICES):
    print(prod(map(len, choices.values())))
calls = (tuple(i for i in range(8) if mask >> i & 1) for mask in range(1, 255))
print(Counter(len({freeplay.answer(call, r) for r in freeplay.CHOICES["reply"]}) for call in calls))
```

Of 254 playable calls, 209 yield three rhythms, 37 yield two and eight yield one. Evals Lab displays the distribution. The MCP tool omits the current rhythm, repeats and muted replies.

## Compare a change

| Question | Hold steady | Record |
| --- | --- | --- |
| Does the bass stay put? | Pick a bass rhythm, then vary drums | Bass attack slots, new kick and first change |
| Does a reply fit? | Keep the edited band and phrase | Compare Explore and Match edited band. Mark where a tense note lands and where it resolves. |
| Is a proposal worth another request? | Use the same synthetic brief and call | Provider, requests, distinct settings, distinct onsets, first audible change and preference |
| Can the player recover? | Start the original loop | Cancel a request or edit the call. Check that a late answer leaves the new take intact. |

Use the approved provider and request budget. Separate cold and warm timings. Report sample size, refusals, timeouts and repeats. A single model decision and two browser variations count as one inference. Use local fixtures for routine checks. Keep listening notes separate from automated tests.
