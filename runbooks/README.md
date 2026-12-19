# Rehearse with a coding agent

Choose the job and the evidence you want to bring back. These runbooks cover starting the studio, testing access and model decisions, and previewing a musical change. [Agent quick start](../LLMS.md) and [operating instructions](../AGENTS.md) define the starting boundaries.

## Open a local copy

Start in the project root. Use a fresh directory for a second arrangement. [Set up Python and uv](../docs/setup.md) if the first command needs them.

```sh
uv run --locked python -m score.home
```

Open `rehearsals/index.html`. Choose **Afterglow** to hear a full arrangement. **Note Atlas** traces a repeated note to its source. **Who plays next?** lets you delay a worker. **Signal rack** turns the number of waiting items into a filter sweep. Each player works offline. Choose **Developer docs** for a trace from the score to the speakers. [Build a compact copy](../docs/delivery.md) for a listener or [render one film](../score/tapes.md#add-the-original-recordings-and-artwork) from the same checkout.

## Choose a task and an expected result

| Task | Start here | Bring back |
| --- | --- | --- |
| A running studio for recorded examples | [Check startup](../AGENTS.md#check-startup-from-a-terminal) | The printed address and the example you opened |
| A smaller input for code review | [Inspect compact source](source-view.md) | Token counts, encoding and a byte comparison with the original |
| Help with setup | [Startup checks](../docs/setup.md#fix-local-startup) and [model request codes](../score/diagnostics.md#choose-a-recovery-step) | The first blocked step and the recovery you verified |
| A restricted worker | [Verify the execution boundary](isolation.md) | Which process ran, what it received and how cleanup ended |
| A new local model or an A/B comparison | [Soundcheck a model](local-models.md) | Runner, identity evidence, elapsed time and first changed step |
| A check on the AI reply | [Compare replies in Free Play](#compare-replies-in-free-play) | The provider or rule, first changed step, request count and musician’s choice |
| Alternatives for a song section | [Review the section request](#review-a-song-request) | One validated decision, the alternatives built in the browser and the section the musician chose |
| A different figure over the same beat | [Arrange and compare](arrange.md) | A reference, a variation and the time of the first changed attack |
| Compare answers to a guitar part | [Coordinate the players](coordinate.md) | Two named proposals, the accepted revision and a way to replay each answer |
| Two versions of the same transition | [Blind listening](../planning/listen-phrases.md) | A matched pair, any stopped requests and the listener’s pick |
| A check on tool access | [Run the graph](trajectory.md) and [review the judge](judge.md) | The selected source, the last permitted step and a verdict checked against the rule |
| An offline evaluation | [Compare reviewers in LangSmith](langsmith.md) | Agreement with policy and the failure types each reviewer missed |
| An explanation for a missing pickup | [Trace the event](../score/trace.md) | The selected source, attack position and reason an alternative differs |
| A studio on their Cloudflare account | [Prepare a personal Worker](cloudflare.md) | A dry run, the proposed target and allowance, then a verified URL after approval |
| A check on a timing or state change | [Teach a Python decision](../.agents/skills/teach-a-python-decision/SKILL.md) | A prediction, one changed input, the actual result and the restored behavior |

Before an edit, name the track and bars you can change, what should stay fixed and who will choose the take. A browser draft lives in its tab. A [saved arrangement](../score/session.md) has its own revision. Make that distinction clear when handing an edit to another person.

## Compare replies in Free Play

[Review a reply in the terminal](coordinate.md#try-a-different-reply-in-free-play) to keep the original, take a sparser rhythm or try the rhythm with a new groove. [Compare recorded transition choices](../EVALS.md#hear-a-transition-on-your-own-mix) to hear both versions offline.

1. Open **Compare replies**. Set the call to steps 1, 4 and 7 and choose **Offbeats** for the current reply. The written answer lands on steps 2, 6 and 8. Choose **Ripple** for B. The first new note lands on step 3. Listen to A and B from the start of bar one.
2. Open **Why do different rules sound alike?** Choose **Leave one gap**. All three rules now use step 8. The browser uses the Python score to compare the rules. **Leave five gaps** restores the starting call and gives the rules space to diverge.
3. For a live trial, review the exact input, provider and count with the musician first. Use an approved synthetic brief. Choose one to three requests. The **Check the answer** field grades the written notes locally. Include the goal in the brief to ask the model for it. Each hosted request draws on the shared allowance.
4. Report each round trip in milliseconds, playable replies, matches and distinct arrangements. Keep stopped or failed trials separate. Select a trial for B and listen. The musician can choose **Use reply B in Free Play** and then **Restore previous mix** before a manual edit.

The home **AI Lab** plays recorded comparisons, including a simulated timing decision. Use the local [model soundcheck](local-models.md) for comparisons between installed models. Evals Lab repeats the same brief with one provider.

## Hear a drop

For a question about a particular bar, [inspect its two chords](../score/stdio.md#find-a-landing-for-a-drop). For a listening comparison, [hold the band steady and vary the phrase](../EVALS.md#check-a-composed-drop). Tell the musician which notes changed and when the original loop returns.

## Review a song request

Ask which section the musician wants to vary. Confirm the call, palette, brief and starting style. Include the section’s bars, tempo, meter, intent and seed. A direction or transition uses a single model response. The browser turns the decision into musical alternatives. A seed can guide variation. Keep the resulting choices for a replay.

For a fixture check, run `uv run --locked python -B -m unittest discover -s tests -p test_freeplay.py -v`. In a scratch copy of [the section example](../score/directions.py), change 17 bars to 16. The request now fits and the example expecting a refusal fails. Restore 17 and run the check again. This exercise uses local fixtures.

[Agent instructions](../AGENTS.md) · [Studio map](../README.md)
