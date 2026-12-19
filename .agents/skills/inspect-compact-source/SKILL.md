---
name: inspect-compact-source
description: Measures code input tokens and creates reversible local views for AI review. Applies when deciding whether to minify selected web source, inspecting a compact copy or recovering the exact readable original after a scratch edit.
---

# Inspect compact source

## Contract

- **What** — Compare the cost of reading a selected source file with a compact view and verify the original bytes.
- **When** — A coding agent needs context across a JS, MJS, CJS, CSS, HTML or JSON file. A single function or record often suffices for narrower questions.
- **Boundaries** — The readable checkout owns the code. The task determines which files may be read, edited or shared. Scratch copies stay local. Deployment and model calls have separate owners.
- **Result** — The reviewer knows which text to read and can distinguish an exact recovery from a formatted draft.

## Rules

1. Identify the smallest useful input. Follow the [source view runbook](../../../runbooks/source-view.md) for the checked Node version, locked tools and commands. If the tools are unavailable, use the relevant source excerpt.
2. Run `measure` before choosing a whole-file view. Prefer the source when it uses fewer tokens or the question depends on spacing, line numbers or template boundaries.
3. Use `compact` for a read-only view. Read only the needed text. Use `pretty` and compare bytes with the source. A match establishes recovery of that file, with runtime behavior left to the [development checks](../../../docs/development.md#check-a-change).
4. For an authorized experiment, `compact SOURCE --edit` creates a writable copy. After editing, `pretty` produces a draft. Use `restore` to recover the snapshot and compare it with the current source before transferring an intended change.

## Choose the representation

| Question | Start with | Check |
| --- | --- | --- |
| Which callback changes this state? | The handler, its registration and the caller in readable source | Record which action changes the value and which state stays fixed. |
| How do two modules exchange a score? | Measure both files. Select the smaller useful view of each. | Follow one field across the boundary. Keep identifiers, strings and comments available. |
| Did a selector or template change the interface? | Authored CSS or HTML and a rendered fixture | Compare the affected state, surrounding controls and a narrow viewport. Line breaks and whitespace can affect layout. |
| Does the ZIP deliver the same player? | [Verify studio packages](../verify-studio-packages/SKILL.md) | Exercise the packaged player. The release optimizer has separate settings. |

### Preserve the meaning of data

Treat an ID as a label even when it contains only digits. A number may be too large to round-trip through a JavaScript number. The JSON view checks syntax and keeps the original numeric spellings and duplicate keys. A consumer can still interpret duplicates differently. For a changed score, inspect the exact field in the draft and replay it through the application’s file reader.

### Exercise a change and its recovery

Use the Night Train example in the runbook. Predict which transpose will change. Check the formatted draft against that prediction. Compare the restored snapshot with the original, then compare the current working file with the snapshot. Report both findings. A checksum covers the captured bytes. It cannot prove that a proposed edit preserves behavior or that the source still matches the snapshot.

## If the source changed

- Given another editor saved a change after capture
- When the recovered snapshot differs from the current source
- Then preserve both edits and repeat the comparison from the current file. Apply only the reviewed change in readable source.

## Completion

Return the selected input, encoding, measured difference and comparison outcome. Keep temporary files outside Git. Recheck when the source or tokenizer changes.
