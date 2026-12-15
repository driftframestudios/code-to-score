# Share a change while the music plays

Use `main` for the working studio. Keep one person or agent responsible for integrating a given change. Compare a proposed edit with the phrase it replaces.

| Branch | When to use it | What to do next |
| --- | --- | --- |
| `main` | Start from a working score or share a small, verified change. | Push a fast-forward update or merge a pull request. GitHub blocks force pushes to this branch. |
| `dev` | Share the next small iteration with another musician or agent. | Check the diff and the affected bar. Move it to main promptly. |
| `stg` | Try a large change across playback, file formats or several players. | Assemble the candidate, rehearse it from a clean checkout, then promote the tested revision. |
| `snapshot` | Compare a change with a tested studio. | Use `git diff origin/snapshot HEAD -- score` after fetching. Advance the branch by fast-forward only when the owner requests a new comparison point. |

## Work together

Fetch the current heads. Run `git status --short --branch` in your checkout. With several agents, give each a short topic branch or an isolated copy and a distinct part to own. A change to an instrument and a change to a guide can proceed together. Assign one editor to register both in the studio. Tell the next collaborator which commit, passage, input and audible change you checked.

For a small shared iteration, start with a clean checkout. Use `git switch -c dev --track origin/dev` on first use if the local branch is missing.

```sh
git fetch origin
git switch dev
git merge --ff-only origin/dev
git merge --ff-only origin/main
```

After the edit, inspect the patch, run the [relevant checks](../CONTRIBUTING.md#check-the-proposed-files) and commit the intended files. When the user has authorized a direct update, check the complete outgoing change before pushing.

```sh
git push origin HEAD:dev
git fetch origin main
git log --oneline origin/main..HEAD
git diff --stat origin/main HEAD
git push origin HEAD:main
```

If the histories diverge, fetch again and inspect both sides. Keep a collaborator’s unpublished work on its branch. Integrate deliberately on a topic branch, resolve overlapping edits and repeat the affected comparison. A requested review travels with its exact head. Keep direct pushes for changes whose owners have chosen that route.

## Rehearse wide changes

Start staging from current main. Check whether anyone is rehearsing another candidate on `stg`. Share the exact revision, exercise one risky transition and a recovery in each affected player, and compare exported audio when timing crosses a boundary. A pull request from staging runs the relevant workflows. If main changes the same paths, replay the combined result. Bring the accepted changes back into main while the comparison is fresh. Fast-forward active branches after integration when their unique changes are already included. A revert preserves the history of an accepted change.

When the owner requests a fresh snapshot, first check the exact staged commit. Fast-forward `snapshot` to that commit and compare its tree with the merged release. Tag the accepted commit on `main`. The [original studio before Afterglow](https://github.com/driftframestudios/code-to-score/commit/110a8d8b45bab2ced5059062a3cea657d7c91979756d23d32004256b430dc9a9) remains available by commit.

## Why keep the route short?

[DORA’s trunk-based development research](https://dora.dev/capabilities/trunk-based-development/) favors small changes and frequent integration. [Martin Fowler’s branching patterns](https://martinfowler.com/articles/branching-patterns.html) explain the coordination cost of long-running branches. Here dev and staging are reusable places to share work. Most changes go straight from a topic or dev to main.

[GitHub’s guidance for parallel agent work](https://docs.github.com/en/copilot/concepts/agent-capabilities/choosing-and-delegating-agent-work/delegating-and-parallelizing-work-with-agents) informs the split by files and behavior. The [main ruleset](https://github.com/driftframestudios/code-to-score/rules/29479360) uses the [force-push rule](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets). Review and staging remain choices for the team. The owner’s request determines which route an agent may take.
