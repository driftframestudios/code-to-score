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

## Replay the five films

Run `uv run --locked python -m tools.five_takes`. This reads [twenty recorded choices](planning/five-takes.json) and uses the same music rules as the mix tools. It spends zero inference calls. Each time reports the original request. Reply pairs give the eighth-note step and MIDI pitch across two bars, starting at step zero. Kick and snare steps repeat each bar. Each film plays the hosted take at 0:08 and the local MLX take at 0:12. The two Ollama choices appear in the score comparison at 0:24.

| Brief | Hosted → MLX | Check by ear |
| --- | --- | --- |
| [Slow glass](https://vik.guru/v1-cdn/video/code-to-score-slow-glass/v1.0.0/movie.mp4) | 2 → 2 notes | The two passages match sample for sample before encoding. |
| [Night dye](https://vik.guru/v1-cdn/video/code-to-score-night-dye/v1.0.0/movie.mp4) | 8 → 8 | A steady kick replaces half-time. |
| [Cirrus](https://vik.guru/v1-cdn/video/code-to-score-cirrus/v1.0.0/movie.mp4) | 4 → 10 | Listen half a second into each excerpt. |
| [Slipstream](https://vik.guru/v1-cdn/video/code-to-score-slipstream/v1.0.0/movie.mp4) | 8 → 8 | The backbeat moves while the descending plucks stay put. |
| [Violet hour](https://vik.guru/v1-cdn/video/code-to-score-violet-hour/v1.0.0/movie.mp4) | 8 → 2 | Both replies climb. Which one leaves more room to sing? |

The hosted Worker, MLX Qwen3-8B, Ollama Qwen3-8B and Ollama Gemma 3 4B returned five valid plans each. Their median request times were 1,774, 1,587, 1,063 and 1,144 ms respectively. The longest Gemma call took 8,258 ms. These single trials mix network, model loading and inference costs. The MLX harness loaded weights before timing, included the schema in the prompt and parsed the response in Python. The other paths requested structured JSON. The two local Qwen builds differ in format and runtime. Treat timing as a scheduling observation for this session.

The musician and mix tools can choose seven progressions. The model still chooses among three. A one-bar request plays just the transition field of an Arrangement decision, so seven effects reach the player. A seed can change the sound inside one effect. Count distinct attacks, pitches and drum placements, then check the recording. Read [the design and listening notes](planning/listen-before-routing.md).
