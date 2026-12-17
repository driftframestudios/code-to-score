# Rehearse a change

Use `dev` for fast shared edits. A small verified change can move directly to `main`. Reserve `stg` for a deeper rehearsal across players. Keep `snapshot` at the agreed comparison point between releases. [Choose a route](docs/branches.md) for direct pushes, concurrent work or a staged review.

For an independent experiment, start a short branch from current main.

```sh
git fetch origin main
git switch -c lesson/queue-order origin/main
```

## Teach one decision in a docstring

Choose a small input a reader can change. Show what the function returns and which neighboring event stays in place. In [phrase search](score/search.py), swapping the last two notes moves the match from position 6 to position 0. Try swapping them in the first query and rerun the check.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_search.py
```

Register the module with `doctest.DocTestSuite` in its [test file](tests/test_search.py). A failure can be the lesson. Show which notes reached the caller before the exception. Keep broader cases and recovery in the unit tests. Put listening impressions in the rehearsal notes. See [how to choose the next check](.agents/skills/teach-a-python-decision/SKILL.md#decide-how-far-to-test) for a review with another person or agent.

For a change to AI evaluation, [replay the tool decisions](EVALS.md#trace-a-tool-decision) with the recorded votes. Give the reviewer one case the judge missed and the rule that catches it. Use the [development checks](docs/development.md#check-a-change) for the full suite with the optional packages.

## Check the proposed files

Stage the files you intend to share by name. Review the entire patch locally. Use original or cleared material. Keep private notes, identifying examples, credentials, personal paths, model files and raw recordings outside the checkout. Use invented data for a repeatable demonstration.

```sh
git diff --cached --check
git diff --cached
bash tools/check-source.sh staged
```

The check downloads a pinned [BetterLeaks release](https://github.com/betterleaks/betterleaks/releases/tag/v1.8.1), verifies its archive digest and tries a temporary synthetic marker. Use Bash on macOS or Linux with Git, curl, tar, shasum and OpenSSL. For a full local history pass, fetch the relevant refs and run `bash tools/check-source.sh history`. The scan covers the commits reachable from the available refs. It checks for recognizable secret patterns. Review meaning, reuse rights and media metadata separately.

The [release audit](docs/delivery.md#scan-a-release-for-secrets) runs separately on the generated studio. Its audio exception applies only to verified streams in a private scan directory. The staged and history commands use the pinned default configuration.

If a scan flags material, keep the result local. Unstage the affected file with `git restore --staged -- path` and replace sensitive content with an invented example before restaging. If a live credential entered a commit, tell its owner privately so they can revoke or rotate it and arrange history remediation. Share only the affected scope and recovery status in the review.

## Review and merge

Ask another person to predict the outcome first. Compare their prediction with the observed note, timing or state. Link the issue and report the input, expected change, result and recovery step. Flag any listening or device judgment still open. Reviewers can request a simpler take if the accompaniment masks the code change.

Pull requests into `main` check source history and patch formatting. For a reviewed change, merge the checked revision once the review passes. A push to `main` repeats the history scan. Use a revert pull request to restore a previous lesson. Keep generated takes local. Version tags belong to accepted, reproducible releases.
