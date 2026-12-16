"""Ask a selected installed model for the same six synthetic musical decisions."""

import asyncio
import json
import random
import re
import subprocess
import sys
from hashlib import sha256
from html import escape
from pathlib import Path
from statistics import median
from time import perf_counter


async def local(model_name):
    from score import directions, freeplay
    from score.inference.protocol import ReplyError, Unavailable
    from score.local_ollama import ManagedLane, discover

    inventory = await discover("Ollama", "Standard")
    chosen = next((item for item in inventory if item.model.name == model_name), None)
    if chosen is None:
        raise ValueError("Choose an installed model.")
    chosen.capacity()
    lane = ManagedLane(chosen.model)
    await lane.run()
    compose = directions.composer(freeplay.propose)
    items = json.loads(Path("rehearsals/briefs.json").read_text())
    if len(items) != 6:
        raise ValueError("Build the six listening examples first.")
    file = Path("rehearsals") / ("listen-" + chosen.model.key + ".ndjson")
    with file.open("x") as result:
        for item in items:
            start = perf_counter()
            row = {"id": item["id"], "route": model_name}
            try:
                row["plan"] = await compose(lane, json.dumps(item["input"]))
            except (Unavailable, ReplyError) as exc:
                row["stop"] = exc.code
            row["ms"] = round(1000 * (perf_counter() - start))
            print(json.dumps(row), file=result, flush=True)
            print(row["id"], row["route"], row["ms"], row.get("stop", "valid"), flush=True)


def matched(takes):
    """Alternate the reference side across each comparison and across briefs.

    >>> list(matched([("a", "b", "c"), ("d", "e", "f")]))
    [('a', 'b'), ('c', 'a'), ('e', 'd'), ('d', 'f')]
    """
    for i, (first, *others) in enumerate(takes):
        for j, second in enumerate(others):
            yield (second, first) if (i + j) % 2 else (first, second)


def wav(source, output):
    """Apply a single gain after the studio mix, keeping both channels together."""
    if source.stat().st_size != 48000 * 8 * 2 * 4:
        raise ValueError("Capture eight seconds of stereo first.")
    command = [
        "ffmpeg",
        "-hide_banner",
        "-f",
        "f32le",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-i",
        str(source),
        "-af",
    ]
    trim = "afade=t=in:d=0.010,afade=t=out:st=7.94:d=0.060,"
    measured = subprocess.run(
        [*command, trim + "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    loud, peak = map(
        float,
        re.findall(r"(?:I|Peak): +([.0-9-]+) ", measured.stderr.split("Summary:")[-1]),
    )
    gain = -18 - loud
    if peak + gain > -1:
        raise ValueError("Lower the level for the entire set to leave peak headroom.")
    subprocess.run(
        [*command, trim + f"volume={gain}dB", "-c:a", "pcm_s16le", "-y", str(output)],
        capture_output=True,
        check=True,
    )


def report(briefs, rows):
    """Keep stopped requests in the denominator and open choices in the variety count."""
    targets = {item["id"]: item["expected"] for item in briefs if item["expected"]}
    for route in sorted({row["route"] for row in rows}):
        attempts = [row for row in rows if row["route"] == route]
        if len(attempts) != len(briefs) or {row["id"] for row in attempts} != {
            b["id"] for b in briefs
        }:
            raise ValueError("Keep one result for every brief, including stops.")
        valid = [row for row in attempts if "plan" in row]
        effects = {row["id"]: row["plan"]["transition"] for row in valid}
        hits = sum(effects.get(k) == v for k, v in targets.items())
        ms = median(row["ms"] for row in valid) if valid else None
        print(
            route,
            f"{len(valid)}/{len(attempts)} accepted, {hits}/{len(targets)} named,"
            f" {len(set(effects.values()))} distinct, median ms {ms}",
        )


def kit(*, saved):
    root = Path("rehearsals")
    output = root / "listening"
    output.mkdir(exist_ok=True)
    briefs = json.loads((root / "briefs.json").read_text())
    prompts = {item["id"]: item["input"] for item in briefs}
    files = (
        [root / "recorded.ndjson"]
        if saved
        else [
            root / "cloud.ndjson",
            *sorted(
                p
                for p in root.iterdir()
                if re.fullmatch(r"listen-[0-9a-f]{64}\.ndjson", p.name)
            ),
        ]
    )
    rows = [line for path in files for line in path.read_bytes().splitlines()]
    report(briefs, [json.loads(raw) for raw in rows])
    takes = {key: {} for key in prompts}
    names = list(range(1, len(rows) + 1))
    random.Random(971).shuffle(names)
    for i, raw in enumerate(rows):
        row = json.loads(raw)
        if "plan" not in row:
            continue
        name = f"listen-{names[i]:02d}.wav"
        wav(root / f"clip-{sha256(raw).hexdigest()}.f32", output / name)
        row["file"] = name
        takes[row["id"]][row["route"]] = row
    sets = []
    for group in takes.values():
        if "clef-flash" in group:
            sets.append([group.pop("clef-flash"), *group.values()])
    cards = []
    for n, (a, b) in enumerate(matched(sets), 1):
        item = prompts[a["id"]]
        cue = (
            "landing at 4s · " + item["song"]["tape"].replace("-", " ").title()
            if "tape" in item["song"]
            else "drop at 2s · Free Play"
        )
        details = players = ""
        for letter, row in zip("AB", (a, b)):
            players += f'<label>{letter}<audio controls preload="none" src="{row["file"]}"></audio></label>'
            details += f"<p>{letter} · {escape(row['route'])} · {escape(row['plan']['transition'])} · {escape(row['plan']['lead'])}</p>"
        prompt = escape(item["brief"].split(" · ")[0].split(" / ")[0])
        options = "".join(
            f'<label><input type="radio" name="pair{n}" value="{value}">{value}</label>'
            for value in ("A", "Either", "B")
        )
        cards.append(
            f"<article><b>{n:02d} / cue {escape(cue)}</b><h2>{prompt}</h2><div>{players}</div>"
            f"<fieldset><legend>Which take would you keep?</legend>{options}</fieldset>"
            f'<label class="reason">Why? (optional)<input type="text" maxlength="200"></label>'
            f"<details><summary>Reveal both takes</summary>{details}</details></article>"
        )
    if not cards:
        raise ValueError("Collect a valid pair before building the shelf.")
    template = Path(__file__).with_name("listen-phrases.html").read_text()
    (output / "index.html").write_text(template.replace("<!--cards-->", "\n".join(cards)))


if __name__ == "__main__":
    if sys.argv[1:] in (["--kit"], ["--replay"]):
        kit(saved=sys.argv[1] == "--replay")
    else:
        if len(sys.argv) != 2:
            raise SystemExit("Choose one installed model, --replay or --kit.")
        asyncio.run(local(sys.argv[1]))
