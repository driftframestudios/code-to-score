"""Compare two ways a glass part can change over Window Seat bars 9–10."""

import json
from dataclasses import asdict, replace
from pathlib import Path

from .band import instruments
from .export import encode, page, pcm, publish
from .session_store import ORIGINAL
from .suggestion import Request, matches, propose, recorded
from .window_seat import RULES

REQUEST = Request("listen", 0, 9, "together")


def experiment(source: int, branch: str):
    """Move a permitted rhythm onto bar 9, then run the selected condition.

    >>> experiment(73, "if")["heard"]
    [0, 2, 3, 6, 7]
    >>> experiment(73, "elif")["heard"]
    [2, 7]
    """
    raw = json.dumps({"source_bar": source})
    take = propose(REQUEST, ORIGINAL, matches(REQUEST), raw)
    part = replace(take.score[REQUEST.bar // 2], branch=branch)
    return {
        "source": source,
        "pattern": asdict(part),
        "heard": [
            step
            for step in part.plucks
            if "pluck" in RULES[branch](step, part.guitar, part.plucks)
        ],
    }


def desk():
    data, bank = instruments()
    target = REQUEST.bar
    data["bars"] = data["bars"][target - 1 : target + 1]
    data["patterns"] = [asdict(ORIGINAL[target // 2])]
    data.pop("form")
    keys = set()
    for bar in data["bars"]:
        keys.update(bar["guitar"] + bar["plucks"])
        keys.update(hit[1] for hit in bar["bed"] + bar["drums"])
    data["bank"] = {key: encode(pcm(bank[key])) for key in sorted(keys)}
    data["baseline"] = json.loads(recorded(REQUEST))["source_bar"]
    data["choices"] = [
        experiment(source, branch) for source in matches(REQUEST) for branch in RULES
    ]
    return page("decisions", data)


if __name__ == "__main__":
    path = Path("rehearsals/decisions.html")
    publish(path, desk())
    print(path.resolve().as_uri())
