"""Two parts, one downbeat. Count in eighth notes from zero."""

from dataclasses import dataclass, replace

from lesson import STEPS_PER_BAR

GUITAR = (0, 3, 6)
PLUCKS = (1, 4, 7)
KICK = (0, 2, 4, 6)
RIM = (2, 5, 7)
SNARE = (4,)


def earlier(plucks):
    return tuple(i - 1 for i in plucks)


def voices(slot, guitar, plucks):
    """Each test can contribute a note.

    >>> tuple(voices(0, GUITAR, PLUCKS))
    ('guitar',)
    >>> tuple(voices(0, GUITAR, earlier(PLUCKS)))
    ('guitar', 'pluck')
    """
    if slot in guitar:
        yield "guitar"
    if slot in plucks:
        yield "pluck"


@dataclass(frozen=True)
class Bar:
    guitar: tuple[int, ...] = ()
    plucks: tuple[int, ...] = ()
    rim: tuple[int, ...] = ()
    snare: tuple[int, ...] = ()
    kick: tuple[int, ...] = KICK

    def sounding(self):
        """Project the two melodic tracks after the conditions have run."""
        hits = [(i, voice) for i in range(STEPS_PER_BAR) for voice in self.attacks(i)]
        return replace(
            self,
            guitar=tuple(i for i, voice in hits if voice == "guitar"),
            plucks=tuple(i for i, voice in hits if voice == "pluck"),
        )

    def attacks(self, slot):
        yield from voices(slot, self.guitar, self.plucks)
        for voice in ("kick", "rim", "snare"):
            if slot in getattr(self, voice):
                yield voice


def arrange():
    bossa = Bar(guitar=GUITAR, rim=RIM)
    trap = Bar(plucks=PLUCKS, snare=SNARE)
    duet = Bar(GUITAR, PLUCKS, RIM, SNARE)
    unison_rhythm = Bar(GUITAR, earlier(PLUCKS), RIM, SNARE)
    return (
        (bossa,) * 4
        + (trap,) * 4
        + (Bar(rim=RIM),) * 2
        + (Bar(snare=SNARE),) * 2
        + (duet,) * 4
        + (unison_rhythm,) * 3
        + (Bar((0,), (0,), kick=(0,)),)
    )


def events(bars):
    for index, bar in enumerate(bars):
        for slot in range(STEPS_PER_BAR):
            for voice in bar.attacks(slot):
                yield index * STEPS_PER_BAR + slot, voice
