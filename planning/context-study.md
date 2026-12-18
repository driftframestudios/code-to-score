# Which instructions changed a model decision?

Run these comparisons on your machine with the saved decisions. Once the [project dependencies](../docs/setup.md) are installed, replay needs no model, account or API key. Start with the decision you want to check.

| Question | Command from the checkout |
| --- | --- |
| Which tool call first departed from the policy? | `uv run --locked --extra evals python -m tools.judge --summary` |
| Did a review instruction change the verdict? | `uv run --locked --extra evals python -m tools.judge_guidance` |
| Which notes followed a change of source? | `uv run --locked python -m tools.five_takes --paired` |
| Does an effect description change the selected sound? | Run the three commands below with the [project Node version](../docs/development.md#choose-node-for-the-developer-tools). |

```sh
node --version
uv run --locked python -m score.cloud_music
node tools/context-study.mjs
```

## Keep the registry in charge of permission

On December 18, 2026, an OpenEvals judge using Llama 3.3 70B approved five of six policy violations in a saved set of tool traces. Giving the model a more specific review procedure helped it catch one more. The registry still has to enforce each permission, check arguments and stop when the budget runs out.

[LangGraph](../tools/trajectory.py) ran five paths per set with actual tools. Each set also contains a valid alternative and six deliberately altered traces. The judge saw the task, policy, trace and separate examples. The scoring key stayed with the evaluator. One passage served for calibration and another for evaluation. Both runs used fresh calls on the same cases. The original prompt reproduced the earlier saved verdicts.

| Evaluation set | Valid traces accepted | Violations caught | Agreed with policy |
| --- | ---: | ---: | ---: |
| Original judge | 6/6 | 1/6 | 7/12 |
| Judge with an ordered review | 6/6 | 2/6 | 8/12 |
| AgentEvals tool order | 6/6 | 5/6 | 11/12 |

The [added paragraph](../tools/judge_guidance.py) cost 78 more prompt tokens per case. It translates part of [Review a proposal](../.agents/skills/review-a-proposal/SKILL.md) into instructions the model receives. In both sets it changed just case 9. The judge caught a draft after withdrawal. It still missed errors in tool order, scope, budget and handoff. In case 6, both judge prompts caught a wrong source that passed the order check. The actual registry refused the withdrawn operation in the corresponding live tool path.

Use the [paired decisions](judge-comparison.json) as regression examples. The same failure categories recur in both sets, and the review procedure addresses a known miss. An independent estimate would need new task families and fresh labels. Six negative examples give a very imprecise estimate of specificity. Keep the observed counts alongside any [calibration calculation](../runbooks/judge.md).

## Give the model the meaning of each available effect

In the first 256 calls, two models received 32 briefs in four conditions. Only 28 briefs specified a single expected effect. Four invited a free choice.

| Expected effect chosen | Names | Extra review guidance | Definitions | Both |
| --- | ---: | ---: | ---: | ---: |
| Compact Llama 3.3 70B | 6 | 4 | 17 | 18 |
| Clef Flash | 18 | 20 | 28 | 28 |

The order of the providers varied with the instruction. Llama could see the names in the schema, while definitions repeated them in the prompt. Two fade requests also left the drums muted. Those details motivated a second comparison.

### Repeat with the same options visible

The [follow-up](../tools/context-study.mjs) used 26 briefs, two routes and two versions of each request. Each version included the names. One added a short sentence per eligible effect. Each route went first 13 times per condition. The Worker code built and validated each offer locally. A study adapter sent 104 requests directly to Workers AI. The routes used their own native formats. All 104 plans passed validation.

| Route | Free Play, 14 briefs | Arrangement, 12 briefs | Total, 26 briefs | Gained | Lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Compact Llama | 3 → 10 | 3 → 9 | 6 → 19 | 13 | 0 |
| Clef Flash | 8 → 14 | 5 → 11 | 13 → 25 | 13 | 1 |

Inspect **T9** in the [saved decisions](context-decisions.json). The brief asked for long, fading repeats of picked notes. Clef Flash chose Velvet trails with names alone. With descriptions it chose Undertow, a descending bass slide. **F4** offers only Air, Echo and Rewind because the drums are muted. The longer Free Play examples include a final arpeggio. Half the Arrangement examples fix the groove. Replay checks the request digest, available choices and fixed settings before it counts matches.

These scores measure the intended effect. A listener may prefer another take. Each cell has one observation. Variants also change seeds, settings and which condition runs first. Llama used 9,265 → 10,667 input tokens and 1,151 → 1,175 output tokens across 26 requests per condition. Median elapsed time went from 1,518.5 to 1,750 ms for Llama and 264 to 281.5 ms for Clef Flash. These timings describe this run.

### Keep one local reference

The [Python score](../score/directions.py) supplies the seven Free Play effects to the local model, [MCP](../score/stdio.md) and Worker catalog. The existing six Arrangement definitions complete the reference. The local adapter and `read_drop` show only the choices the mix permits. The hosted default prompt and model selection stay in place.

The combined compact JSON took 703 bytes. A local rehearsal compared fresh, cached, stale, missing and offline responses, including a matching cache tag with changed data. Checking the content digest and falling back to the bundled copy preserved all 104 request hashes. A separate docs host would deliver the same model inputs. Publish a versioned schema if independent clients need it. Keep the bundled copy for offline use and verify any fetched edition against a digest distributed with the client.

In a separate local check, Qwen3 8B chose the intended effect on 0/4 briefs with the old prompt and 1/4 with added definitions. Gemma 3 4B chose Echo with definitions, then returned an incomplete baseline response. The run stopped at ten attempts with nine valid plans. Gemma had no complete pair. A long Unicode brief and model alias then exposed a 4,148-byte request against the 4,096-byte local limit. Shortening the instruction brought the MLX example with Glass cascade to 3,995 bytes. The [regression check](../tests/test_inference.py) uses Pressure wave and takes 3,997 bytes. The shorter prompt passed offline checks. Its model quality still needs a fresh comparison.

## Reuse a decision in a film

The [source comparison](source-comparison.json) uses Llama on Workers AI and two local Ollama models through LangChain. Each saw the same permitted choices for each role. With source bar 57 available, all three selected it for the extra pickup. After withdrawal only bar 49 remained eligible. The attacks moved from eighths 1, 2, 5 and 7 to 1, 3 and 6. Qwen also changed an independent sparse choice from 89 to 93 with the same input. The first local pass started cold.

On the [five film inputs](five-takes.json), both local models repeated their earlier five decisions. Llama repeated four. In Slipstream the groove changed from House to Half-time while the eight notes stayed fixed. Use that pair to show a change in drums. In the original Night Dye film, compare 8.5 and 12.5 seconds. The second take adds a kick. The stereo master first differs 24,001 samples into the repeated windows at 48 kHz.

For a new film, keep the choice, sample rate, first changed sample, corresponding frame and source revision beside the edit. A model verdict can point a reviewer to a moment. Check the actual audio and mark any constructed trace. For older films, a repeated crop can locate candidates. In Night Dye, 3,840 meter heights tracked the decoded audio with correlation 0.980 at the intended offset and 0.238 one frame later. Those measurements belong to one authored layout.

## Budget a comparison

The study used 237 Llama calls (48 judge, 180 effects, nine source and film) and 180 Clef Flash calls. Reported Llama tokens imply about 4,211.09 neurons. Clef Flash supplied no token count. The study reserved 2,110 neurons by rounding up each request using its serialized byte count plus 1,024 and the input rate. A separate eight-image [ResNet](https://developers.cloudflare.com/workers-ai/models/resnet-50/) check added 1.82 neurons. The combined estimate and reservations came to 6,322.91 against a 7,000-neuron study limit. Check actual account usage in the dashboard.

The image check used four generated event markers in two palettes. The top ImageNet label followed the palette every time. For exact cues use the written event or decode the grid locally. Keep private footage on the editing machine.

Before any fresh run, verify the plan and [current model eligibility and rates](https://developers.cloudflare.com/workers-ai/platform/pricing/), agree on a cap with the owner and reserve capacity for visitors. Stop on rejection or uncertain eligibility. Use the saved comparisons for routine tests.
