---
name: rehearse-a-change
description: Compare a programming edit against a musical reference when event order, shared state, timing or a camera cue could change.
---

# Rehearse a change

For a Python decision, [start with a small executable example](../teach-a-python-decision/SKILL.md). Have a second reader predict the result before comparing it with playback.

Start with a reference revision, a phrase, the selected operation and the beat that should sound different. For a spelling change, read the edited sentence directly.

1. Ask which object the player reads and when it takes its snapshot. Keep repeated events ordered. Use a mapping for lookup and an immutable sequence for simultaneous notes.
2. Give a reference time and a deliberate counterexample. At 120 quarter notes per minute a seven-eighth phrase returns after 1.75 seconds. Its eight-eighth counterpart returns after two seconds. The drums can stay in 4/4.
3. Compare the intended event and its neighbor. Check the decoded note with the highlighted operation, the adjacent frame and the silent reading. A change of tempo needs absolute timing boundaries.
4. Replay the original after a scratch edit. If it has changed, inspect nested references, seed order and accepted state before retrying.

Finish when another contributor can predict the difference and replay the original. Report which judgment still needs a listener. Use [Python decisions](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/main/.agents/skills/python-decision-and-data-design) for data ownership and [media timing](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/main/.agents/skills/python-media-timing) for trims and offsets.
