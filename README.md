# Code to Score

Code to Score is a planned local music studio for learning programming by making music. Start with a looping song or an empty track. Change a rhythm in Python, move a note on a record or ask a local AI agent to play a reply.

[Explore the studio designs](planning/studio.md) · [Browse the programming patterns](planning/patterns.md) · [Follow the build plan](planning/README.md)

The [Audible Patterns films](planning/pilots.md) are available to render today. The interactive player, soundscapes and local agent are in planning.

## Try the first comparison

Start with [One note early](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/84e2493842a883d54a33909728300f8b938a4bbc/audible-patterns), the film experiment in Audible Patterns. Follow its render commands from the [pilot revision](https://github.com/driftframestudios/human-ai-systems-exemplars/commit/84e2493842a883d54a33909728300f8b938a4bbc).

1. Try two edits on a fresh eight-note list. Start each with `player = take`. Reassign `take = take[:-1]` in one version. Remove the final note with `take.pop()` in the other.
2. Compare the note at 9.75 seconds with the note at 17.75. The reassignment leaves the player with eight notes. The removal brings the melody back one step early. Follow the dot above the drum row to watch silently.
3. At 31.75 seconds, check whether the eighth note has returned. [Share a listening observation](https://github.com/driftframestudios/code-to-score/issues/3) with the time and what you expected.

## Contribute a musical idea

Bring one short phrase and one programming decision. Describe the smallest change a listener could hear. Include a way to recover the original and a silent way to follow the change.

- [Start a branch and check your patch](CONTRIBUTING.md)
- [Choose a lesson or technical experiment](https://github.com/driftframestudios/code-to-score/issues/1)
- [Compare local implementation options](DESIGN.md)
- [Work with a coding agent](AGENTS.md)

The musician decides which changes to keep. Use a synthetic example for a public review and keep personal recordings local.
