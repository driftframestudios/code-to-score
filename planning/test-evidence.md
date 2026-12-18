# Which audio checks earn their time?

Keep the check that hears a wrong octave. Share the cost of building the unedited score. Read each WAV at the moment the listener receives it.

## What changed on dev

The December 2026 comparison started from `7a7092f`. The Python suite had 324 checks, including 103 docstring examples. On one local run, 246 checks each finished in under 10 ms and took about a third of a second together. The [Afterglow tests](../tests/test_afterglow.py) built the same score five times. They now share that score within the class, mark its sample arrays read-only and build each edited score separately.

An independent run of the 21 affected checks took 12.62 seconds before and 10.89 seconds after the changes. The comparison includes tracing overhead. Timing varies by machine. Run the class in both orders when changing the shared input.

## What the tests caught

Each trial changed one result in a disposable checkout. The last column describes the check that exposed the fault.

| Change | Earlier result | Evidence to retain |
| --- | --- | --- |
| Write a corrupt [first preview](../tests/test_suggestion.py), then overwrite it with a correct retry | Passed | Read the first WAV before the retry. Compare it with the replay and the rendered proposal. |
| Skip the [fallback write](../tests/test_trace.py) when a source revision changes | Passed using the previous case’s file | Use a fresh path per case and check the file that the caller requested. |
| Give every fallback the same silent WAV with a valid header | Passed the byte comparison | Check the reference format, duration and signal at the pickup in bar 9 before comparing the other files. |
| Keep the [octave helper](../score/afterglow_songs.py) intact and bypass it when writing the guitar part | Passed when the drum trade check was removed | Keep the score check. It reads pitches 66, 64 and 62 from the scheduled events. A correct helper can still feed the wrong part. |

The full suite and a trial with 323 checks reached the same 8,586 executable lines and 2,507 branch outcomes in `score/`. The retained suite caught the octave change. Three stronger assertions caught the other failures within existing tests.

## Repeat the comparison

Use the [development environment](../docs/development.md#check-a-change) with the local, MCP and evaluation extras. For an optional measurement, run these commands from a clean checkout on each revision. Keep the reports in separate scratch folders outside the checkout. The example uses a shell variable for the report destination.

```sh
results=$(mktemp -d)
export COVERAGE_FILE="$results/.coverage"
uv run --locked --extra local --extra mcp --extra evals --with coverage==7.18.0 \
  python -m coverage run --branch --source=score -m unittest discover -s tests
uv run --locked --with coverage==7.18.0 python -m coverage json -o "$results/hits.json"
```

Compare `executed_lines` and `executed_branches` per file. For changed source, match the decisions themselves since line numbers can move. These figures describe the Python process. The [separate package check](../docs/delivery.md#check-the-extracted-packages-in-firefox) observes browser playback and recovery. Keep the experimental edits and coverage tools outside both distribution ZIPs.

## Why these checks

[Coverage.py](https://coverage.readthedocs.io/en/latest/branch.html) records the paths taken between lines. [Google’s testing guidance](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html) explains why a covered line can still hide a bug. [Trail of Bits](https://blog.trailofbits.com/2025/09/18/use-mutation-testing-to-find-the-bugs-your-tests-dont-catch/) describes how a deliberately changed result can reveal a missing assertion.

The [Web Audio specification](https://www.w3.org/TR/webaudio-1.1/#dom-audiocontext-resume) allows a resume request to remain pending. The [first-edit rehearsal](../tools/first-edit.cjs) holds one request open, checks that the listener can see the recovery message and starts playback with a new tap. [Playwright’s guidance on isolation](https://playwright.dev/docs/best-practices) informs the use of fresh browser contexts and controlled inputs. The six-second wait is a studio choice for a stalled device. Sample downloads have their own deadline.
