"""The late harmony. Each bar starts with a decision and a playable lead."""

from dataclasses import dataclass, replace

# Zero-based scale degrees. The answer plays two scale steps above the lead.
SCALES = {
    "C": (60, 62, 64, 65, 67, 69, 71, 72),
    "D": (62, 64, 66, 67, 69, 71, 73, 74),
}
STEPS = (0, 1, 3, 4, 6)
THEME = (0, 2, 4, 5, 4, 2, 1, 2, 4, 0)


@dataclass(frozen=True)
class Lead:
    rev: int
    key: str


@dataclass(frozen=True)
class Reply:
    base: int
    start: int
    notes: tuple[int, ...]


def check(lead, reply, bar):
    """Bar numbers label downbeats. The player locks a bar as it starts.

    >>> lead = Lead(7, "C")
    >>> check(lead, suggest(lead, 5), 4)
    'ready'
    >>> check(lead, suggest(lead, 5), 5)
    'late'
    """
    if reply.base != lead.rev:
        return "stale"
    if bar >= reply.start:
        return "late"
    return "ready"


def suggest(lead, start):
    """Stand in for an arranger with a repeatable two-bar phrase."""
    scale = SCALES[lead.key]
    notes = tuple(scale[i + 2] for i in THEME)
    return Reply(lead.rev, start, notes)


def cue(lead, reply, bar, approved):
    if not approved:
        return None
    if check(lead, reply, bar) != "ready":
        return None
    return reply


def enter(lead, queued, bar):
    if queued is None:
        return ()
    if queued.base != lead.rev:
        return ()
    if bar != queued.start:
        return ()
    return queued.notes


@dataclass(frozen=True)
class Bar:
    take: str
    number: int
    lead: Lead
    reply: Reply | None
    status: str
    harmony: tuple[int, ...]

    def pitches(self, index):
        i = ((self.number - 1) % 2) * len(STEPS) + index
        melody = SCALES[self.lead.key][THEME[i]]
        return melody, self.harmony[i] if self.harmony else None


def plan():
    """Replay the same recorded reply in two independent takes."""
    original = Lead(7, "C")
    recorded = suggest(original, 5)
    bars = []
    for take, length in (("A", 8), ("B", 20)):
        lead = original
        reply = queued = None
        playing = ()
        status = "Lead only"
        for bar in range(1, length + 1):
            if take == "B" and bar == 2:
                lead = replace(lead, rev=8, key="D")
                status = "Key change"
            if bar == 3:
                reply = recorded
            elif bar == 9:
                reply = suggest(lead, 9)
            elif bar == 11:
                reply = suggest(lead, 13)
            if bar in (3, 9, 11):
                status = check(lead, reply, bar)
            if bar in (4, 12) and status == "ready":
                queued = cue(lead, reply, bar, approved=True)
                if queued:
                    status = "Queued"
            if reply and bar == reply.start:
                playing = enter(lead, queued, bar)
                queued = None
                if playing:
                    status = "Duet"
            bars.append(Bar(take, bar, lead, reply, status, playing))
    return tuple(bars)
