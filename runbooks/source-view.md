---
title: Inspect compact source locally
version: 1.0.0
status: exercised
audience: Developers and coding agents
source_band: public_possible
task_type: source inspection
---

# Inspect compact source locally

Keep tracked code readable. For a whole-file review, [source-view](../tools/source-view.mjs) can minify a temporary copy and return the exact original bytes. For a question like “Which notes are waiting on this beat?”, start with `show` in [queue.js](../score/web/queue.js). That function alone may give the reader everything they need.

## Measure before choosing a view

From the checkout root, [select Node 22](../docs/development.md#choose-node-for-the-developer-tools). Install the [locked developer tools](../tools/compact/package-lock.json) once. The remaining commands run locally without a model, API key or deployment.

```sh
node --version
npm ci --prefix tools/compact --include=dev --ignore-scripts
node tools/source-view.mjs measure score/web/queue.js
node tools/source-view.mjs measure scores/night-train.json
```

`--include=dev` installs the tools even when npm defaults to production. If you change revisions or npm reports an incomplete install, run the install command again. The viewer checks installed package names and versions against the lock and loads tools from `tools/compact/node_modules`. It checks the direct entry points and their required functions. For a release, start with a fresh locked install so npm also verifies the dependency downloads. You can still run `restore` or use `pretty` on an untouched view with Node alone.

`measure` writes no view. These examples count the file text with `gpt-tokenizer` and the `o200k_base` encoding.

| Input | Original tokens | Compact tokens |
| --- | ---: | ---: |
| [Queue player](../score/web/queue.js) | 1,354 | 1,138 |
| [Night Train score](../scores/night-train.json) | 425 | 280 |

The original `show` function alone took 476 tokens. To repeat that measurement, copy the function through its closing brace into a temporary JS file and run `measure` on it. Count the text the agent will actually read. Reading both full versions costs more. Different encodings, tool output, caching and prompt overhead change the total. For small savings, line-specific questions or whitespace-sensitive behavior, use the readable source.

## Minify and prove the round trip

Choose one approved UTF-8 file on disk. The tool accepts JS, MJS, CJS, CSS, HTML and JSON. Keep Python indentation, Markdown and other formats in source. Keep secrets and private sessions out of these copies.

```sh
node --version
source_file=score/web/queue.js
view=$(node tools/source-view.mjs compact "$source_file")
printf '%s\n' "$view"
pretty=$(node tools/source-view.mjs pretty "$view")
cmp "$source_file" "$pretty" && echo "Identical bytes"
```

The printed path names a read-only compact file in a new system temporary directory. Keep the files together and use the same temporary directory setting for each step. Terser prints ES2022 with `compress: false`, `mangle: false` and `comments: "all"`. JavaScript retains names and comments. CSS compacts whitespace between tokens. HTML shortens indentation outside protected content. JSON keeps numeric spellings. Use the compact text for inspection. Run the studio from its source.

**Byte parity comes from the snapshot.** The tool saves the original bytes and SHA-256 hashes alongside each view. For an untouched compact file, `pretty` verifies and copies the snapshot, including line endings and any local changes saved before capture. It checks the written bytes again. Minified text alone cannot reconstruct the author's layout.

## Try an edit and recover the original

```sh
node --version
edit_view=$(node tools/source-view.mjs compact scores/night-train.json --edit)
printf '%s\n' "$edit_view"
```

In that temporary file, change the first `"transpose":-12` to `"transpose":0` and save. Continue in the same shell.

```sh
node tools/source-view.mjs pretty "$edit_view"
original=$(node tools/source-view.mjs restore "$edit_view")
cmp scores/night-train.json "$original" && echo "Identical bytes"
```

For changed input, `pretty` uses Prettier to write an editable `draft.json`. Formatting can change unrelated lines. `restore` always writes the verified pre-edit bytes to a separate file. Both commands refuse to overwrite an existing output. If the snapshot fails verification, the source changes, or an output already exists, preserve pending edits and start a fresh view from the current source.

For an authorized change, transfer only the intended edit to the readable source. Review the diff and run the [relevant check](../docs/development.md#check-a-change). Keep drafts, snapshots and paths local. Discard that temporary directory once the review is complete.

## Set up an IDE watcher

In IntelliJ, set the program to the checked Node executable and the working directory to `$ProjectFileDir$`. Verify `--version` in that environment first.

| Action | Arguments | Scope |
| --- | --- | --- |
| Measure on save | `tools/source-view.mjs measure "$FilePath$"` | Supported source files only |
| Minify on demand or on save | `tools/source-view.mjs compact "$FilePath$"` | Selected source files. Each save creates a fresh folder. |
| Prettify on demand | `tools/source-view.mjs pretty "$FilePath$"` | The printed compact file only |

Use an External Tool for one-off actions. For File Watchers, disable external-change triggers and exclude dependencies, build outputs and temporary directories from the source watcher. For automatic expansion, scope a separate watcher to one editable scratch file and run it once after the edit. Keep `draft.*` and `pretty.*` outside both watches. A second expansion to the same path stops to preserve the first result.

[Run the checks](../tests/source-view.test.mjs) with `node --test tests/source-view.test.mjs` in the checked shell. Report the selected file, encoding, token counts and byte comparison. Report behavior changes separately.
