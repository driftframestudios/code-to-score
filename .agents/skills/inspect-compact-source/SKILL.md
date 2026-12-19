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

## If the source changed

- Given another editor saved a change after capture
- When the recovered snapshot differs from the current source
- Then preserve both edits and repeat the comparison from the current file. Apply only the reviewed change in readable source.

## Completion

Return the selected input, encoding, measured difference and comparison outcome. Keep temporary files outside Git. Recheck when the source or tokenizer changes.
