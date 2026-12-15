"""Second Wind. A bar in 6/8 spans two dotted-quarter beats, six eighth notes."""

from dataclasses import dataclass

# Written from the low note up. Names mark the chord roots.
H = {
    "F": (42, (54, 61, 65, 70, 73)),
    "D": (39, (54, 58, 61, 65, 70)),
    "B": (35, (54, 58, 61, 63, 70)),
    "C": (37, (53, 59, 63, 68, 70)),
    "G": (32, (54, 58, 59, 63, 68)),
    "A": (34, (53, 56, 61, 65, 70)),
    "E": (40, (56, 59, 63, 66, 71)),
    "Es": (40, (52, 59, 63, 68, 71)),
    "Ds": (39, (54, 58, 61, 65, 68)),
    "Am": (34, (53, 56, 62, 65, 68)),
    "Cs": (37, (56, 59, 61, 66, 68)),
    "Cm": (36, (48, 55, 58, 63, 67)),
    "Fx": (46, (54, 61, 66, 70, 73)),
}


@dataclass(frozen=True)
class Song:
    name: str
    meter: str
    bpm: int
    style: str
    parts: tuple
    instruments: tuple
    color: str

    @property
    def bar(self):
        return (120 if self.meter == "6/8" else 240) / self.bpm

    @property
    def length(self):
        return sum(n for _, n, _, _ in self.parts)


SONGS = {
    "velvet-hours": Song(
        "Velvet Hours",
        "6/8",
        72,
        "Neo-soul",
        (
            (
                "Pickup",
                4,
                "F D G C",
                "The keys spell out five notes. Listen for the bass arriving just before the next bar.",
            ),
            (
                "Verse",
                8,
                "F A D D G B Cs C",
                "A brushed rim marks the second pulse. The electric piano leaves room for the bass.",
            ),
            (
                "Refrain",
                8,
                "F Fx B C D A G C",
                "Fingerpicked guitar doubles the first three notes, then peels away.",
            ),
            (
                "Turnaround",
                4,
                "D G Cs C",
                "The kick steps out. A short bass walk leads back to the keys.",
            ),
            (
                "Lift",
                8,
                "F D B C F Am D G",
                "The first refrain returns over a fuller bass line. The upper voice answers in octaves.",
            ),
            (
                "Bridge",
                8,
                "B A G C D A G Cs",
                "The bass rests for two bars. Follow the keys into the lower register.",
            ),
            (
                "Return",
                12,
                "F Fx B C D G Cs C F D G C",
                "A high guitar answers the same five notes. The rim opens into a backbeat.",
            ),
            ("Tag", 4, "B Cs F F", "The last chord rings under a three-note answer."),
        ),
        ("Electric piano", "Fingerpicked guitar", "Round bass", "Rim & brushes"),
        "#b59aff",
    ),
    "static-bloom": Song(
        "Static Bloom",
        "4/4",
        112,
        "Shoegaze / breaks",
        (
            (
                "Chimes",
                4,
                "B F Ds Cs",
                "Listen for the open strings a fraction behind the high notes.",
            ),
            (
                "Verse",
                8,
                "B F D C B Fx G Cs",
                "The lead climbs while the kick skips across the beat.",
            ),
            (
                "Refrain",
                8,
                "F B D Cs F B G C",
                "Wide guitars double the tune. The last note hangs over the change.",
            ),
            (
                "Swell",
                4,
                "B G D Cs",
                "Two bars of guitar wash rise through the gap the drums leave.",
            ),
            (
                "Breakbeat",
                8,
                "F D B C D B Fx G",
                "The held chord cuts out. A broken kick pattern answers the first five notes.",
            ),
            (
                "Bridge",
                4,
                "Es B F Cs",
                "The floor drops away. A single line comes back through tape echoes.",
            ),
            (
                "Return",
                8,
                "F B D C F B G Cs",
                "A higher answering line climbs over the original rhythm and a wider guitar chord.",
            ),
            ("Overhang", 4, "B D F F", "A final guitar chord outlasts the drums."),
        ),
        ("Open guitar", "Detuned wash", "Picked bass", "Broken beat"),
        "#ff714b",
    ),
    "low-orbit": Song(
        "Low Orbit",
        "4/4",
        132,
        "Ambient trap",
        (
            (
                "Bells",
                4,
                "D D B C",
                "Five glass notes hang over a slow chord. Their echoes fall between the beats.",
            ),
            (
                "Verse",
                8,
                "D D B G D A B C",
                "A low note bends into the kick. Listen for the long space before the snare.",
            ),
            (
                "Refrain",
                8,
                "F D B Cs F D G C",
                "The bells answer in a second register. The kick leaves a wider gap.",
            ),
            (
                "Air pocket",
                4,
                "D G B Cs",
                "The hats double in speed, then the whole band leaves an eighth of silence.",
            ),
            (
                "Drop",
                8,
                "D D B C D Fx G A",
                "The sub slides in on beat one. The high bell answers the low line.",
            ),
            (
                "Drift",
                8,
                "G B F C D G B Cs",
                "Hats and sub fall away. The bell returns in fragments over a moving pad.",
            ),
            (
                "Return",
                12,
                "F D B Cs D Fx G C F D B C",
                "A second, quicker pluck crosses the spaces between the bell notes.",
            ),
            (
                "Descent",
                4,
                "D B Cs D",
                "The beat halves again. The sub and the high bell settle on D sharp.",
            ),
        ),
        ("Glass bells", "Air pad", "Gliding sub", "Trap kit"),
        "#57e3c8",
    ),
    "switchback": Song(
        "Switchback",
        "4/4",
        128,
        "Acid breaks / house",
        (
            ("Pulse", 4, "F F D D", "A pluck ticks against a low, short saw note."),
            (
                "Verse",
                12,
                "D B F C D B G Cs D B F C",
                "A syncopated kick chases the bass. A rising figure crosses the bar line.",
            ),
            (
                "Refrain",
                8,
                "F F D D B G F C",
                "Five notes return as sixteenths. Each echo comes back on the other side.",
            ),
            (
                "Roll",
                4,
                "G A B Cs",
                "The snare splits into faster taps. Listen for echoes answering the roll.",
            ),
            (
                "Four on the floor",
                12,
                "F D B C F D B C D B Fx Cs",
                "The kick settles onto every beat. The bass falls as the pluck rises.",
            ),
            (
                "Break",
                8,
                "B G D Cs B G D C",
                "The hats disappear. A filtered pulse rebuilds from a single note.",
            ),
            (
                "Return",
                12,
                "F F D D B C G C F D B Cs",
                "The original pluck comes back an octave higher against a widening pad.",
            ),
            (
                "Last chord",
                4,
                "F D B F",
                "The sequence loses notes until a wide chord holds.",
            ),
        ),
        ("Sequenced pluck", "Pulse pad", "Saw bass", "Dance kit"),
        "#ffca48",
    ),
}


LEADS = ("silk", "acid", "hollow", "ember")
SONGS["lead-sounds"] = Song(
    "Lead sounds",
    "4/4",
    140,
    "Lead comparison",
    (
        ("Riff", 4, "Cm", "Follow the same notes through the two drum patterns."),
        ("Repeat", 4, "Cm", "Switch lead sounds while the backing band repeats."),
    ),
    ("Lead", "Wash", "Sub", "Dance kit"),
    "#2440ca",
)


def progression(text, bars):
    """Repeat chord symbols from the beginning of this section.

    >>> progression("F D G C", 5)
    ['F', 'D', 'G', 'C', 'F']
    """
    names = text.split()
    return [names[i % len(names)] for i in range(bars)]


def catalog():
    result = []
    for key, song in SONGS.items():
        sections = []
        chords = []
        for name, n, symbols, tip in song.parts:
            sections.append({"name": name, "bar": len(chords), "n": n, "tip": tip})
            for chord in progression(symbols, n):
                root, notes = H[chord]
                chords.append({"root": root, "notes": notes})
        result.append(
            {
                "key": key,
                "title": song.name,
                "meter": song.meter,
                "bpm": song.bpm,
                "style": song.style,
                "bar": song.bar,
                "bars": song.length,
                "sections": sections,
                "chords": chords,
                "instruments": song.instruments,
                "accent": song.color,
            }
        )
    return result
