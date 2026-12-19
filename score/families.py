"""Build one F-sharp major seventh phrase with two related instrument families."""

import ast
import copy
from dataclasses import asdict, dataclass, field
from inspect import getsource
from pathlib import Path
from textwrap import dedent

import numpy as np

from .afterglow_voices import RATE, voice
from .export import WEB, encode, page, pcm, publish
from .reference.instruments import glass, string

CHORD = (66, 70, 73, 77)
NOTES = CHORD + CHORD[::-1]


@dataclass
class Envelope:
    attack_ms: int


@dataclass
class Patch:
    lead: str
    answer: str
    attack: Envelope
    delay_ms: int = 0

    def variation(self, independent):
        """Release a nested control or share it between two takes.

        >>> first = Patch("string", "glass", Envelope(8))
        >>> second = first.variation(independent=True)
        >>> second.attack.attack_ms = 64
        >>> first.attack.attack_ms, second.attack.attack_ms
        (8, 64)
        """
        return copy.deepcopy(self) if independent else copy.copy(self)


class Channel:
    def make_lead(self):
        return "string"

    def phrase(self):
        return [(pitch, self.make_lead()) for pitch in CHORD]


class ReelChannel(Channel):
    def make_lead(self):
        return "open"


class Plain:
    def lead(self):
        return Channel()

    def answer(self):
        return "glass"

    def envelope(self):
        return Envelope(8)


class Afterglow:
    def lead(self):
        return ReelChannel()

    def answer(self):
        return "pluck"

    def envelope(self):
        return Envelope(32)


PRESETS = {"Plain": Plain, "Afterglow": Afterglow}


def family(factory):
    return Patch(factory.lead().make_lead(), factory.answer(), factory.envelope())


@dataclass
class Builder:
    source: Patch
    stages: list[str] = field(default_factory=list)

    def add(self, stage):
        if stage not in ("envelope", "delay"):
            raise ValueError("Choose envelope or delay.")
        self.stages.append(stage)
        return self

    def build(self):
        patch = self.source.variation(independent=True)
        if "envelope" not in self.stages:
            patch.attack.attack_ms = 0
        if "delay" in self.stages:
            patch.delay_ms = 125
        return patch


def signal(name, pitch):
    if name == "string":
        return string(pitch, False)
    if name == "glass":
        return glass(pitch, False)
    return voice(name, pitch, 0.48)


def example(method):
    node = ast.parse(dedent(getsource(method))).body[0]
    if ast.get_docstring(node):
        node.body.pop(0)
    return ast.unparse(node)


def clock_example():
    """Show the authored function even when the player ships minified."""
    source = (WEB / "families.js").read_text(encoding="utf8")
    start = source.index("function connectClock()")
    end = source.index("\n  // End clock example", start)
    return source[start:end]


def material():
    """Share the source samples. Each player applies the chosen contour at playback."""
    bank = {}
    routes = {}
    for name, factory in PRESETS.items():
        maker = factory()
        base = family(maker)
        built = Builder(base)
        dry = built.build()
        attack = built.add("envelope").build()
        delay = built.add("delay").build()
        routes[name] = {
            "phrase": maker.lead().phrase(),
            "stages": [asdict(p) for p in (dry, attack, delay)],
        }
        for instrument in (base.lead, base.answer):
            for pitch in CHORD:
                wave = signal(instrument, pitch)
                # Leave peak headroom for the attack and delay.
                scale = max(np.max(np.abs(wave)), np.sqrt(np.mean(wave**2)) * 6)
                bank[f"{instrument}-{pitch}"] = encode(pcm(wave / scale))
    return {
        "pitches": NOTES,
        "routes": routes,
        "rate": RATE,
        "bank": bank,
        "examples": {
            "Preset": 'PRESETS = {"Plain": Plain, "Afterglow": Afterglow}\nmaker = PRESETS[name]()',
            "Factory Method": getsource(Channel) + "\n" + getsource(ReelChannel),
            "Abstract Factory": getsource(Afterglow) + "\n" + getsource(family),
            "Builder": example(Builder.build),
            "Prototype": example(Patch.variation),
            "Singleton": clock_example(),
        },
    }


if __name__ == "__main__":
    target = Path("rehearsals/families.html")
    publish(target, page("families", material()))
    print(target.resolve().as_uri())
