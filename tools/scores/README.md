# Play the six film scores

Hear the original music, take the lead out, or change the notes in Python. The renderer uses NumPy and the studio’s own instruments. Once the project dependencies are installed, every score plays from source offline.

From the repository root, run

```sh
uv run --locked python -m tools.scores cirrus
uv run --locked python -m tools.scores cirrus --backing
```

Open `rehearsals/scores/cirrus.wav` and `rehearsals/scores/cirrus-backing.wav`. In the first file, the reply plays four notes from 8 to 12 seconds and ten from 12 to 16. In the backing, the band and the call keep playing through both gaps. The drop at 16 seconds sounds the same in both files.

Use `all` to render the six scores. Each file is stereo 48 kHz, 16-bit PCM. Existing takes stay in place. Choose a fresh directory with `--out rehearsals/alternate`.

| Score | Feel and meter | Listen for |
| --- | --- | --- |
| `slow-glass` | Ambient trap · 4/4 | Two identical replies. The second note falls in each pair. |
| `night-dye` | Witch house · 4/4 | The same rising Velvet notes over half-time, then a steady house kick. |
| `cirrus` | Cloud rap · 6/8 | Six extra Halo notes. Triplets return after the comparison. |
| `slipstream` | Drift phonk · 4/4 | The beat halves under the falling plucks. A metallic bell leads the return. |
| `violet-hour` | Trap soul · 12/8 | The second answer leaves room to sing. Two plucks take the place of eight. |
| `deadline` | Two-step · 4/4 | The high E♯ at 3.5 seconds drops out on the repeat. The final chunk arrived one millisecond late. |

## What the models chose

The five 32-second pieces use the [saved Free Play decisions](../../planning/five-takes.json). Each service chose a harmony, direction, drum groove and reply rhythm. The studio turns those choices into notes. The first four-second window uses the Cloudflare reply and the second uses local MLX. Both play over the same four seconds of call and accompaniment. The chosen kick and backbeat can still change. The film score supplies the opening, drop, return and ending. [Compare all four recorded routes](../../EVALS.md).

Deadline reuses the [studio tour’s two takes](../../score/tour.py) and the [timing exercise](../../score/stream.py). The eight-second score contains written plucks from a simulated stream. Both export modes keep those plucks.

## Change the score

- Edit a bass root in `BOOK`, a melody pitch in `HOOKS` or its timing in `ROUTES` in [chart.py](chart.py). A cell lasts two seconds. A 4/4 cell holds four quarter notes at 120 BPM. A 6/8 cell holds two dotted quarters at 60 BPM. Violet Hour pairs those cells into a 12/8 bar. The model comparisons use even 250 ms subdivisions.
- Adjust the bass drive, stereo pads or master trim in [performance.py](performance.py). Both reply windows share the same trim. The [palette](palette.py) also supplies the [nine film interludes](../bumpers/README.md).
- Use `render("cirrus", backing=True)` for a stereo NumPy array. Use `perform("cirrus", emit, replies=True)` for individual notes. Your callback receives track, mono samples, start in seconds, gain, pan, voice and MIDI pitch. Tracks 0–3 carry keys, atmosphere, bass and drums. Track 4 carries the optional reply. Leave the shared samples intact when changing a take.

The Arrangement tapes reuse the source notes and add sections and new endings. Their mixer handles track edits, effects and playback. The commands above rebuild the original short film scores.

To trace a difference before rendering a full take, run

```sh
uv run --locked python -B -m doctest tools/scores/chart.py
```

The Cirrus example compares just the first two seconds of each reply. The opening note stays put as the count rises from two to five.
