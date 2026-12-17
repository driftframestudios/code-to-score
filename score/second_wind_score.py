"""Second Wind. A bar in 6/8 spans two dotted-quarter beats, six eighth notes."""

from dataclasses import dataclass

from tools.bumpers.cues import CHORDS, CUES
from tools.scores import SCORES

from . import film_arrangement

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
    # File IDs in playback order. New sections keep earlier saved clips playable.
    section_ids: tuple[int, ...] = ()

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
        "R&B / trap soul",
        (
            (
                "Pickup",
                4,
                "F D G C",
                "The keys spell out five notes. A low 808 enters in the fourth bar.",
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
                "The kick steps out. The sub falls away before the keys return.",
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
                "Two bars of low piano give way to a deep sub and late rim.",
            ),
            (
                "Return",
                12,
                "F Fx B C D G Cs C F D G C",
                "A high guitar answers the same five notes. The rim opens into a backbeat.",
            ),
            (
                "Tag",
                4,
                "B Cs F F",
                "The bass and keys catch the last rim hit and lead into the pickup.",
            ),
        ),
        ("Electric piano", "Fingerpicked guitar", "Trap sub", "Rim & brushes"),
        "#b59aff",
    ),
    "static-bloom": Song(
        "Static Bloom",
        "4/4",
        112,
        "Witch house",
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
                "The drums shift from half time into a breakbeat.",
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
                "The guitar swells backward as the sub comes back in.",
            ),
            (
                "Return",
                8,
                "F B D C F B G Cs",
                "A higher answering line climbs over the original rhythm and a wider guitar chord.",
            ),
            (
                "Aftershock",
                4,
                "B D F F",
                "The guitar and chime trade four short notes over a half-time kick.",
            ),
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
        "House / trance",
        (
            ("Pulse", 4, "F F D D", "A low pulse slips between the kicks under the pluck."),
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
                "The kick settles onto every beat. The bass rolls in sixteenths below the pluck.",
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
                "The bell gives way to a high pluck as the house beat returns.",
            ),
            (
                "Drift",
                4,
                "F D B F",
                "A bell doubles the pluck over a syncopated bass line.",
            ),
        ),
        ("Sequenced pluck", "Pulse pad", "Trance bass", "Dance kit"),
        "#ffca48",
    ),
}


LEADS = ("silk", "acid", "hollow", "ember")
# Transpose Follow the Beat up one semitone into the relative major of C minor.
BRIDGE = CUES["follow-the-beat"]
for symbol in BRIDGE.chords:
    root, keys = CHORDS[symbol]
    H["bridge-" + symbol] = root + 1, tuple(note + 1 for note in keys)

SONGS["lead-sounds"] = Song(
    "Lead sounds",
    "4/4",
    140,
    "Trap / alt-R&B",
    (
        ("Riff", 4, "Cm", "Follow the same notes through the two drum patterns."),
        ("Repeat", 4, "Cm", "Switch lead sounds while the backing band repeats."),
        (
            "Bridge",
            4,
            " ".join("bridge-" + symbol for symbol in BRIDGE.chords),
            "Half-time drums and triplet hats carry Follow the Beat. The kit drops out for two beats.",
        ),
        (
            "Return",
            4,
            "Cm",
            "Electric keys answer the riff. The last pickup leads back to the first note.",
        ),
    ),
    ("Lead", "Wash", "Sub", "Dance kit"),
    "#2440ca",
)


# Counterlight stays in C minor. Close voicings keep the piano moving by
# a step or two as the bass changes roots. G7b9 brings B back up to C.
H.update(
    {
        "Cm9": (36, (55, 58, 62, 63, 67)),
        "Abmaj9": (32, (55, 58, 60, 63, 68)),
        "Fm9": (41, (55, 56, 60, 63, 65)),
        "Bb13": (34, (56, 60, 62, 67, 70)),
        "Ebmaj9": (39, (55, 58, 62, 65, 67)),
        "Dm7b5": (38, (56, 60, 62, 65, 68)),
        "G7b9": (31, (55, 59, 62, 65, 68)),
    }
)
SONGS["counterlight"] = Song(
    "Counterlight",
    "4/4",
    125,
    "Phonk / acid house",
    (
        (
            "Felt",
            8,
            "Cm9 Abmaj9 Fm9 G7b9",
            "The piano groups eight notes into three, three and two. A bell picks up the accents.",
        ),
        (
            "Shadow",
            8,
            "Cm9 Fm9 Bb13 Ebmaj9 Abmaj9 Dm7b5 G7b9 G7b9",
            "The bass follows the accents. The keys slide behind the beat.",
        ),
        (
            "Trading fours",
            8,
            "Cm9 Fm9 Dm7b5 G7b9",
            "The snare marks beat three. Echoes and rolls answer the piano.",
        ),
        (
            "Still water",
            8,
            "Abmaj9 Ebmaj9 Fm9 Cm9 Abmaj9 Fm9 Dm7b5 G7b9",
            "The bass and drums drop out. A reversed chord swells into four plucked notes.",
        ),
        (
            "Refrain",
            8,
            "Cm9 Abmaj9 Ebmaj9 Bb13 Cm9 Abmaj9 Fm9 G7b9",
            "A metallic bell picks up the accents. The piano pattern moves twice as fast on plucked strings.",
        ),
        (
            "Off beat",
            4,
            "Fm9 Bb13 Ebmaj9 G7b9",
            "The drums fall into half-time. Low pulses leave space for a climbing arpeggio.",
        ),
        (
            "Return",
            12,
            "Cm9 Abmaj9 Ebmaj9 Bb13 Cm9 Fm9 Dm7b5 G7b9 Abmaj9 Ebmaj9 Fm9 G7b9",
            "A bitcrushed bass sweeps under the breakbeat. The bell answers in the gaps.",
        ),
        (
            "Acid house",
            8,
            "Cm9 Abmaj9 Ebmaj9 Bb13 Cm9 Abmaj9 Fm9 G7b9",
            "A kick on every beat. The plucked answer climbs an octave halfway through the section.",
        ),
        (
            "Felt reprise",
            4,
            "Cm9 Abmaj9 Fm9 G7b9",
            "The piano returns at its original pace. The quieter notes fade, leaving three accents.",
        ),
        (
            "Pickup",
            4,
            "Cm9 Abmaj9 Dm7b5 G7b9",
            "The last three piano notes descend to B. The first bar answers on C minor.",
        ),
    ),
    ("Felt & bell", "Keys & pad", "Shadow bass", "Broken kit"),
    "#eeb7ff",
    section_ids=(0, 1, 2, 3, 4, 5, 6, 8, 9, 7),
)


TAPE_KEYS = (*SONGS, *SCORES)

FILM_COLORS = {
    "slow-glass": "#60e5db",
    "night-dye": "#ad98ff",
    "cirrus": "#91d6ff",
    "slipstream": "#ff8466",
    "violet-hour": "#ef9ce2",
    "deadline": "#f9d45e",
}


def film_tape(key, score):
    """Keep section boundaries and harmony on the same clock as the film musicians."""
    sections, chords = [], []
    for role, group, tip in film_arrangement.sections(key):
        sections.append({"name": role, "bar": len(chords), "n": len(group), "tip": tip})
        chords.extend({"root": c.root, "notes": c.chord} for c in group)
    parts = (
        ("Guitar & pluck", "Cloud pad", "Saw bass", "Kit")
        if key == "deadline"
        else (score.voice.title() + " & keys", "Air", "Bass", "Kit", "Reply")
    )
    return {
        "key": key,
        "title": score.name,
        "meter": score.edit_meter,
        "bpm": score.bpm,
        "style": score.style,
        "bar": 2,
        "focus": 0 if key == "deadline" else 2,
        "bars": len(chords),
        "sections": sections,
        "chords": chords,
        "instruments": parts,
        "accent": FILM_COLORS[key],
    }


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
        if song.section_ids:
            if sorted(song.section_ids) != list(range(len(sections))):
                raise ValueError(f"{song.name} needs one ID per section")
            sections = [s for _, s in sorted(zip(song.section_ids, sections, strict=True))]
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
    result.extend(film_tape(key, score) for key, score in SCORES.items())
    return result
