# Hear an engineering decision

Run `uv run --locked python -m score.home` and open **rehearsals/index.html**. Choose an instrument or compare two passages. Play starts a recorded example. Switching an option during playback returns to the first beat. The strip marks attacks, so you can also compare the parts with the volume down.

| Question | Change one thing | What you can check | Follow the code |
| --- | --- | --- | --- |
| Did retrieval find the pickup? | Rerank the same candidates by note positions. | Bar 57 restores the last eighth that bar 49 misses. | [Ranking](../score/ranking.md) |
| What fits in the prompt? | Reduce the envelope to 800 bytes. | Bar 93 fits after the reservation. Compare its one pluck with two from bar 89. | [Context](../score/context.md) |
| Can a reply start on time? | Move readiness from 3.80 to 3.91 seconds. | The groove continues. A late answer waits for an audition. | [Duet](../score/duet.md) |
| What did a second worker add? | Split rhythm and contour between two calls. | Both trials used the same notes. Compare the measured input cost of 244 and 484 tokens. | [Worker trial](../score/workers.md) |
| Who can borrow a part? | Limit the tool to bar 93 while it still proposes 89. | The written glass rhythm keeps its last eighth. The musician can request a new answer. | [Registry](../score/tools.md) |

The [home player](../score/home.py) renders these examples offline. Its buttons replay fixed decisions. A visitor can use the linked experiments to run the actual retrieval, authorization or model comparison. The [service blueprint](ai-systems-service-blueprint.html) shows where a change takes effect.

## Give the listener a reason to come back

A pin remembers the chosen option in the open page. **Pickup finder**, **Space maker**, **Timekeeper**, **Ensemble ear** and **Part keeper** are optional musical bookmarks. One click returns to the comparison. Click the pin again to remove it. Every instrument is playable on arrival. Protecting a part in an arrangement tells the arranger which notes to preserve.

- [Deci, Koestner and Ryan](https://pubmed.ncbi.nlm.nih.gov/10589297/) found that expected tangible rewards tied to participation or completion can reduce later free choice. Informational feedback can support interest. Give listeners an audible consequence and a choice of what to try next.
- [Li, Hew and Du](https://doi.org/10.1007/s11423-023-10337-7) found that gamification can support motivation and autonomy, with weaker results for perceived competence. A [2026 review of reward designs](https://doi.org/10.1016/j.edurev.2026.100766) examined academic performance. A saved pin tells us which comparison a visitor chose. It says little about what they learned.
- In a [human memory study](https://pubmed.ncbi.nlm.nih.gov/25284006/), curiosity during a trivia task was associated with better recall and activity in midbrain and hippocampal regions. Whether musical curiosity transfers to programming is an open question. Start with a question a listener can settle by changing a part.
- [Cognitive load](https://doi.org/10.1207/s15516709cog1202_4), [external memory aids](https://doi.org/10.1016/j.tics.2016.07.002) and [visibility in visual programming](https://doi.org/10.1006/jvlc.1996.0009) inform the fixed backing, marked attacks and return pins. Keep the cause and its audible result together.

To study transfer, invite someone to arrange a new ending and explain which note they would preserve. Offer the same choice to a second musician with a different phrase. Observe where they look for the cause and whether they can reverse the change. A listener can decline and keep playing. The studio collects no participation metrics.
