# Make music with a local MCP client

Share a Free Play mix for a second arrangement, or choose two bars of **Window Seat** for a glass part. Your client starts the local Model Context Protocol (MCP) server over standard input and output. You decide what to play and keep.

For a quick comparison in your terminal, [start the local producer](../runbooks/coordinate.md#try-a-different-reply-in-free-play). It runs the mix server in memory and lets you choose a new answer before changing the drums. For an external coding client, use the setup below.

## Choose where the tools run

For a disposable worker, [prepare the local engine and images](../runbooks/isolation.md#setup). Add `--isolated` to `score.stdio` for the phrase experiment or to `score.producer` for the mix tools. For an external MCP client use `score.mcp --mix call=036 --isolated`. The host validates the mix and the returned notes. Each external read runs in its own worker, up to three per connection. Reconnect for a new comparison. The saved-session preview below remains a trusted host operation.

If an isolated read stops, add `--diagnostic-log` to the host command or its client arguments. Read the diagnostic events on stderr. The protocol uses stdout. [Check the worker stage and cleanup result](diagnostics.md#read-the-terminal-diagnostics).

## Set up the host

Use a trusted checkout. In your MCP client, add a local stdio server. Set its working directory to the repository root and its command to `uv`. Give it each argument after `uv` below as a separate entry. With a form or JSON configuration, pass the music query as one argument without shell quotes. The optional `mcp` extra installs [the Python SDK](https://py.sdk.modelcontextprotocol.io/) 2.3.0. The studio can play independently.

The MCP host runs with your account’s file access. By default it uses local functions for these tools. Your client may send tool results to its own model provider. Review its sharing settings. Keep credentials, personal paths and private briefs out of the configuration. Share only the music you want the client to see.

## Try another Free Play arrangement

Open a mix in Free Play. Copy the musical settings after the question mark in its full-view link. For a first comparison, use this example.

```sh
uv run --locked --extra mcp python -B -m score.mcp --mix 'call=036&palette=Velvet&camera=duet&display=auto&harmony=Turnaround&direction=bounce&groove=Two-step&reply=Offbeats'
```

Ask the client to call `read_mix()` and use the returned choices. Call `compare_replies()` to hear other rhythms against that band. Open each returned link to listen. The tool skips repeated rhythms and respects the reply mute. For a change to the band, try this request.

> Give the last answer room to ring. Keep the keys, chords and drums. Show me the new mix link and the steps that changed.

With `try_arrangement(harmony="Turnaround", direction="bounce", groove="Two-step", reply="Space")` the reply moves from eighths 1, 5 and 7 to just 7. The player numbers those pads 2, 6 and 8. The proposed link starts with `freeplay.html?`. Open it relative to your local studio folder, beside the `freeplay-voices-*.js` files. Build that folder with `uv run --locked python -m score.home` if needed. In a running studio, put the new query after the question mark on the Free Play page.

Each comparison starts from the mix you shared. The client receives the eight-step guide and settings. The original recording, browser edits and playback stay with you. Start another connection with a different query to work from a new take.

### End a comparison

`compare_replies` returns `next: audition` with playable alternatives or `next: ask_musician` when another rhythm needs an edit. With one gap, every rhythm lands on the same step. With a muted reply, ask whether the musician wants to hear it. A new decision belongs to the musician.

The client controls its own repetition. For one rhythm request, read the mix once, compare it once and return the links. Use one extra arrangement call only for an approved band change. End the turn if a tool offers the same result again. See [the host instructions](../runbooks/coordinate.md#stop-at-a-decision).

### Read a reply before playing it

The mix tools return `written.notes` as pairs of zero-based eighth and MIDI pitch for the first two bars. `written.kick` and `written.snare` list attacks within one repeating bar. Muted parts return empty lists. These values describe the basic pattern before fills, echoes and live drops. With a sparse rising answer to `036` over Turnaround, the first two notes are 66 and 68 on steps 7 and 15. Switch to a falling line and the same steps play 75 and 71. Open the links to hear the difference.

### Compare one arpeggio on the same backing

Ask for `read_mix(arp="Lift")` on the Turnaround mix above. Open `original_link` and `link` to compare the two takes. Lift plays MIDI 66, leaves a rest, then plays 68 at 500 ms. The server returns the first two `chords` and each attack in `written.arp` with its bar, zero-based sixteenth step, milliseconds from the bar start, chord index and MIDI pitch. Muting the answer silences the arpeggio too.

Choose one of Tour, Lift, Cascade or Sway, or try `read_mix(arp="8-0121323x")`. The rate before the hyphen gives 8 or 16 steps per bar. Each digit chooses one of the current chord’s four upper notes, starting at 0. An `x` leaves a rest. Write eight steps with at least one note. At rate 16, the pattern plays twice per bar.

The server computes one comparison locally. Subsequent calls still use the original mix. To use the trial in another lookup, start a new session with the query from its `link`.

### Choose a sound for an Arrangement section

Ask for `read_arrangement(tape="slipstream", intent="directions")` to see which grooves and voices you can use. Slipstream starts in drift phonk. You can keep its hook and try a cloud rap backing.

For a section built from Free Play, try `read_arrangement(tape="loop", intent="transition")`. The client can suggest one, two or four bars and a four-note figure. Each of the four fields `a` through `d` runs from `"1"` (low) to `"8"` (an octave up). The `profiles` describe the six transitions. Glass cascade plays triplets. Afterimage swells in reverse.

The tool reads the local catalog. You choose what to play in Arrangement.

### Find a landing for a drop

The `effects` field in `read_drop` explains which transitions fit the current drum setting. A link with `mute=00100` mutes the drums, so the tool offers Air, Echo and Rewind. The host applies the same filter before offering choices to a model.

Ask the client for `read_drop(bar=8, approach=69)` on the Turnaround mix above. The last bar plays F♯maj7. When the loop returns to G♯m7 at bar one, the closest chord tone to MIDI note 69 is 68. Moving down one semitone gives the pickup a place to land.

Choose a bar from 1 to 8. The result gives both chord names, bass roots and four upper pitches in the shared key and mode. These are the written chords even when a track is muted. Leave out `approach` to read just the chords. With a MIDI pitch from 0 to 127, the tool also returns the nearest playable pitch and the move in semitones. Ties go to the lower pitch. One local lookup completes the comparison. You can play the drop in Free Play.

Start a session with `--mix 'call=036&arp=8-0121323x'` and try `read_drop(bar=8, bars=2, finish=true)`. The passage starts in bar 8 and ends in bar 1. The tool returns the available directions and the last beat in `finish.notes`. At 1,500 ms the final attack keeps index 3 but moves from MIDI 75 to 73 to meet C♯7 in bar 2. The trailing rest stays clear. Compare `finish.landing` with the separate `landing` you get by adding `approach=69`.

The finish works on two- and four-bar turns. It uses `16-01213212` when the link omits the arpeggio. A muted answer or a final beat of rests gives an empty list with no landing for the arpeggio. The lookup leaves the shared loop unchanged.

## Hear a proposed Window Seat change

Run `uv run --locked python -m score.session status` in the repository root. A fresh session starts at revision 0. Start a separate server with the revision from status, an odd start bar from 1 to 95 and a mood of `sparse`, `together` or `push`.

```sh
uv run --locked --extra mcp python -B -m score.mcp --base 0 --bar 9 --mood sparse
```

1. Read `score://window-seat/selection` or call `read_selection()`. On revision 0, bars 9–10 have glass plucks on eighths 1, 4 and 7, counting from zero.
2. Call `find_phrase()`. For `sparse`, bar 89 offers eighths 1 and 4. Bar 93 offers just eighth 3. This launch gives the client read access only.
3. To allow a preview, add `--take` with an unused name and restart the server. The client can preview only that named take during this launch.

   ```sh
   uv run --locked --extra mcp python -B -m score.mcp --base 0 --bar 9 --mood sparse --take glass-room
   ```

4. Check the selection and available phrases again. Call `preview_phrase(source_bar=89)`. The [coordinator](orchestrator.md) saves the draft and writes `rehearsals/window-seat-v1/preview-glass-room.wav`. Listen from 16 seconds. The guitar stays in place. The last glass pluck drops out at 17.75 and 19.75 seconds.
5. To keep the original, leave the draft pending. To [accept this preview](session.md#keep-a-reviewed-take), the editor runs `uv run --locked python -m score.session keep glass-room --base 0 --editor player --confirm` in the checkout. The MCP server offers no keep tool.

If two clients use the same name, the first successful save reserves it. An existing WAV also keeps its name. The preview uses a hard link in the rehearsal folder. Use a local volume that supports hard links. After an interruption, check session status before trying again.

For another proposal, read status and restart with the current revision and a new name. If the score changed, listen again against the new base.

## Rehearse the connection

Run `uv run --locked --extra mcp python -B -m unittest discover -s tests -p 'test_mcp*.py' -v`. In a scratch copy, change only `rhythm(89)` to `rhythm(93)` in [sounding](mcp.py). Predict which of the two rhythms stays the same. Restore the example after you compare.

## Compare a local phrase server with direct lookup

The original [read-only experiment](https://github.com/driftframestudios/code-to-score/issues/35) compares a separate process with [direct lookup](search.md). Run `score.stdio` to hear two source phrases from the written score. This experiment has its own client, resource and protocol checks.

```sh
uv run --locked python -m score.stdio 89 --wav
uv run --locked python -m score.stdio 93 --wav
```

Open the printed files in `rehearsals/`. The louder notes in **listener-window-89.wav** start at 2.00 and 2.75 seconds. In **listener-window-93.wav** listen for one at 2.50 seconds. The quieter attacks on either side come from neighboring bars. The files play the source phrases. The selected glass part in bars 9–10 of Window Seat keeps its original eighths 1, 4 and 7. Omit `--wav` to compare in memory. Repeating an export replaces its file.

### What the client receives

The [host](stdio.py) opens the written score at revision zero and uses the [tool registry](tools.py) to read the selected plucks and look up sparse phrases. The [library](library.py) applies project permissions and checks the written source digest. The host gives the child a copy of this small view. The client can read one resource, `score://window-seat/9-10/plucks`, and call `find_phrase` with the integer bar 89 or 93.

The client checks the grants, project, library edition and score revision before sending and after receiving. A change ends the comparison. Start a new one with the current grants. The host verifies the returned ID, digest, notes and timing against its view, reopens the source by digest and renders both readings locally. Playback stays with the host.

### What the extra process costs

Both source WAVs matched the direct exports byte for byte. Reproduce the direct files with `uv run --locked python -m score.search window-89 --mode id --play 1` and the same command for `window-93`.

On one Apple silicon Mac with Python 3.12.13, the median read took about **0.2 ms directly** and **15 ms through a fresh server**. After one warmup, eleven paired trials read the selection and bar 89 in the same process. Both measurements included filtering. The server measurement also included launch, discovery, contract checks and shutdown. Both ended before audio rendering.

Keep direct calls in the studio. The separate client can read a host-approved phrase without opening the score database, at the cost of a second process and a protocol contract. This pilot uses public excerpts. The native child has the operator’s OS privileges. The [isolated comparison](../planning/local-isolation.md) adds runtime checks and job removal. Both rely on a trusted host and a separate access decision for private material.

### Review the protocol boundary

- In native mode the [worker](stdio_server.py) runs under the current Python interpreter in isolated mode with the standard library. The host checks the worker’s SHA-256 digest, stages those bytes in a temporary directory and passes the selection plus the Windows system root where needed. The worker has no model or network dependency.
- The client uses [MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) exclusively. Every request declares its version, client identity and capabilities. [Discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) precedes the [resource](https://modelcontextprotocol.io/specification/2026-07-28/server/resources) and [tool](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) listings. The client treats an omitted `resultType` as `complete` and requires that value whenever the field appears. It compares the complete discovery and listing results with a reviewed digest before using either operation. A handshake-based peer needs a separate adapter.
- [Standard input and output](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) carry one UTF-8 JSON-RPC message per line. Limits are 4,096 bytes per line, eight calls including discovery, one outstanding request, two seconds per reply and eight seconds for the child session. The isolated host removes the job by ID. On native [cancellation](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation) the host sends the matching request ID and closes input. It gives the child 250 ms to exit before forced termination. If the session expires or the caller cancels during shutdown, the host finishes collecting the child’s exit status before it reports the interruption.
- To change either pin, review the worker and the exact discovery and listing objects first. `SERVER` hashes the script bytes with LF endings. `CONTRACT` hashes the sorted JSON from `encode` over the three complete results keyed by method name. The host uses those pins and its own grants to decide what the client can read.

Run `uv run --locked python -B -m unittest discover -s tests -p test_stdio.py -v` to replay source withdrawal, an incompatible version, a changed description and cancellation. In the [permitted example](stdio.py), try revoking bar 93 in a scratch copy. Predict which eighths remain before running the check. Restore bar 89 and repeat.

[Project map](../README.md) · [Listening and permissions](tools.md)
