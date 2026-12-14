# Keep a Window Seat arrangement between visits

Use the local session to compare a proposed rhythm with the full song and keep a version you can reopen. The [browser instrument](README.md) has its own in-page edits. A musician or a coding agent can use the same eighth-note positions to propose a take here.

## Hear a change

From the checkout root, run these commands with [uv](https://docs.astral.sh/uv/). A fresh session starts at revision 0. If status reports a later revision, use that number as the base and give your proposal a fresh name.

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.session preview offbeat --base 0 --by arranger --bar 9 --plucks 1,4
```

Open the two WAV addresses. Move to 16 seconds for bars 9–10. The written plucks land on steps 1, 4 and 7. The proposal leaves space on the last eighth of each bar. Listen at 17.75 seconds and again at 19.75. Release tails can cross the bar line. The guitar and backing keep their parts.

- Choose an odd start bar from 1 to 95. The rhythm applies to that bar and the next.
- Use either `--plucks` or `--guitar` with distinct steps in increasing order from 0 through 7. Write `rest` for silence on that track.
- Give the proposal and contributor short local names. Start with a lowercase letter and use lowercase letters, digits and hyphens, up to 40 characters.

## Keep a reviewed take

The editor decides which version to keep. A coding agent should return the two files and the difference, then wait for the editor’s choice. To keep the example after approval, run the following command.

```sh
uv run --locked python -m score.session keep offbeat --base 0 --editor player --confirm
uv run --locked python -m score.session render
```

If the acknowledgment disappears, repeat the exact keep command. The session returns the original receipt, even after someone else has kept another take. Each name belongs to one proposal. If another contributor changes the song first, read status and audition your edit again on the new base under a new name. This applies across tracks because the comparison includes the whole arrangement.

## Reopen or restore

Use `render --revision 0` to hear the original again. To recover the whole original as a new revision after keeping the example, audition the recovery first.

```sh
uv run --locked python -m score.session preview restore --base 1 --by player --restore 0
```

If the editor chooses it, use `keep restore --base 1 --editor player --confirm`. The earlier arrangement stays available through `render --revision 1`.

The session stores rhythm snapshots, aliases and receipts in `rehearsals/window-seat-v1/history.sqlite3`. Each WAV uses about 37 MB. Regenerate accepted audio with the same code revision to reproduce its sounds. Retain the checkout revision and database with your local project. Aliases record credit on a trusted machine. Anyone with write access to that machine can act as an editor. Before sharing a take, confirm each contributor’s permission, reuse terms and required credits. Keep the database and recordings local.

[Player and instrument](../README.md) · [Local model proposals](../planning/local-reply.md)
