# Code to Score

Learn a programming concept by hearing what changes in a piece of music. A player repeats eight notes over four drum beats. Remove the last note from the list it reads and the melody starts over early. Give a different name a shorter list and the player keeps all eight notes.

## Try the first comparison

Start with [One note early](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/84e2493842a883d54a33909728300f8b938a4bbc/audible-patterns), the film experiment in Audible Patterns. Follow its render commands from the [pilot revision](https://github.com/driftframestudios/human-ai-systems-exemplars/commit/84e2493842a883d54a33909728300f8b938a4bbc). This repository is preparing the local player and contribution workflow.

1. Predict what the player will read after `take = take[:-1]` and after `take.pop()` when `player = take` came first.
2. Compare the note at 9.75 seconds with the note at 17.75. Follow the dot above the drum row if you prefer to watch silently.
3. At 31.75 seconds, check whether the eighth note has returned. [Share a listening observation](https://github.com/driftframestudios/code-to-score/issues/3) with the time and what you expected.

## Contribute a lesson

Bring one short phrase and one programming decision. Describe the smallest change a listener could hear. Include a way to recover the original and a silent way to follow the change.

- [Start a branch and check your patch](CONTRIBUTING.md)
- [Choose a lesson or technical experiment](https://github.com/driftframestudios/code-to-score/issues/1)
- [Compare local implementation options](DESIGN.md)
- [Work with a coding agent](AGENTS.md)

The first target is a local rehearsal. A person can review a phrase before anyone chooses a model, a live instrument or a hosted service.
