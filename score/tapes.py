"""Edit the shelf here. Bar numbers start at one. Attack positions count eighths from zero."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    title: str
    bars: int
    groups: tuple[int, ...]  # Quarter groups except on Night Ferry, which groups eighths.
    bass: str
    groove: str
    motif: tuple[int, ...]
    fill: tuple[int, ...]  # Every fourth bar, or the second half of a Window Seat section.
    cue: str


@dataclass(frozen=True)
class Tape:
    title: str
    palette: str
    bpm: int
    pulse: int  # Eighths per tempo unit
    seed: int
    loop: tuple[int, int]
    chords: tuple[str, ...]
    form: tuple[Section, ...]
    revision: int = 1


# Sounding bass and upper voicing. The guitar takes the middle notes and the
# answering line borrows upper chord tones in a second register.
CHORDS = {
    "A♭maj9": (32, (55, 60, 63, 70)),
    "Cm9": (36, (55, 58, 62, 63)),
    "Fm9": (41, (55, 56, 60, 63)),
    "D♭maj9": (37, (53, 56, 60, 63)),
    "B♭m9": (34, (53, 56, 60, 61)),
    "E♭13sus4": (39, (56, 58, 61, 65, 72)),
    "D♯m": (39, (54, 58, 63, 66)),
    "B": (35, (54, 59, 63, 66)),
    "F♯": (42, (54, 58, 61, 66)),
    "C♯": (37, (53, 56, 61, 65)),
    "Dadd9": (38, (54, 57, 62, 64)),
    "A/C♯": (37, (52, 57, 61, 64)),
    "Bm11": (35, (54, 57, 62, 64)),
    "Gmaj9": (31, (54, 57, 59, 62)),
}

# This tape keeps the original guitar, answer contours and rhythm section from
# band.instruments(). The section motif and fill refer to that written arrangement.
WINDOW = Tape(
    "Window Seat",
    "Glass",
    120,
    2,
    418,
    (9, 10),
    ("F♯maj7", "Bmaj7", "G♯m7", "C♯7"),
    (
        Section(
            "Guitar call",
            8,
            (2, 2),
            "Bass",
            "written",
            (),
            (),
            "The guitar gives the glass its top note.",
        ),
        Section(
            "Glass reply",
            16,
            (2, 2),
            "Bass",
            "written",
            (1, 4, 7),
            (1, 4, 5, 7),
            "An extra pluck arrives halfway through the reply.",
        ),
        Section(
            "Short saw",
            16,
            (2, 2),
            "Saw",
            "written",
            (0, 3, 5, 7),
            (),
            "The saw takes over the low end.",
        ),
        Section(
            "Keys alone",
            8,
            (2, 2),
            "Rest",
            "written",
            (),
            (),
            "The drums drop out under the keys.",
        ),
        Section(
            "Two-step",
            16,
            (2, 2),
            "Saw",
            "written",
            (1, 3, 6),
            (1, 2, 5, 7),
            "The kick moves between the guitar attacks.",
        ),
        Section(
            "Both parts",
            16,
            (2, 2),
            "Saw",
            "written",
            (0, 3, 6),
            (0, 2, 3, 6, 7),
            "The glass doubles the guitar, then adds pickups.",
        ),
        Section(
            "Trading fours",
            8,
            (2, 2),
            "Bass",
            "written",
            (),
            (1, 4, 7),
            "Four bars of guitar pass to four bars of glass.",
        ),
        Section(
            "Rim echo",
            8,
            (2, 2),
            "Bass",
            "written",
            (1, 4),
            (3,),
            "A rim tap rings across the opening chord.",
        ),
    ),
)

FERRY = Tape(
    "Night Ferry",
    "Velvet",
    80,
    3,
    724,
    (47, 48),
    ("A♭maj9", "Cm9", "Fm9", "D♭maj9"),
    (
        Section(
            "Harbor",
            16,
            (3, 3),
            "Round",
            "hush",
            (3,),
            (3, 5),
            "Two slow pulses frame the electric piano.",
        ),
        Section(
            "Pickups",
            32,
            (3, 3),
            "Round",
            "sway",
            (2, 5),
            (1, 2, 4, 5),
            "Compare the two pickups against the bass.",
        ),
        Section(
            "In company",
            24,
            (3, 3),
            "Round",
            "roll",
            (0, 2, 3),
            (0, 2, 3, 4, 5),
            "Piano and bass meet on both strong beats.",
        ),
        Section(
            "Bow swell",
            16,
            (3, 3),
            "Rest",
            "bow",
            (0, 4),
            (1, 3, 5),
            "A bowed harmonic holds the melody over the break.",
        ),
        Section(
            "Second shore",
            32,
            (3, 3),
            "Round",
            "return",
            (1, 3, 5),
            (0, 2, 4, 5),
            "The bass returns under the new ending.",
        ),
        Section(
            "Turnaround",
            24,
            (3, 3),
            "Round",
            "home",
            (2, 3),
            (2, 5),
            "B♭m9 and E♭13sus4 lead back to A♭.",
        ),
    ),
)

SIGNAL = Tape(
    "Glass Signal",
    "Acid",
    128,
    2,
    931,
    (63, 64),
    ("D♯m", "B", "F♯", "C♯"),
    (
        Section(
            "Dub room",
            8,
            (2, 2),
            "Rest",
            "dub",
            (2,),
            (2, 7),
            "One filtered chord sends a reply across the room.",
        ),
        Section(
            "Straight four",
            16,
            (2, 2),
            "Saw",
            "four",
            (0, 4, 7),
            (1, 3, 6, 7),
            "Dry drums enter under the saw.",
        ),
        Section(
            "Syncopation",
            16,
            (2, 2),
            "Saw",
            "sync",
            (1, 3, 4, 7),
            (0, 1, 3, 5, 6, 7),
            "The saw opens on the offbeats.",
        ),
        Section(
            "Last send",
            8,
            (2, 2),
            "Rest",
            "send",
            (0,),
            (7,),
            "Follow the final repeat through the drum break.",
        ),
        Section(
            "Broken beat",
            16,
            (2, 2),
            "Saw",
            "break",
            (1, 4, 6),
            (0, 3, 5, 7),
            "A delayed snare rolls into the next downbeat.",
        ),
        Section(
            "Resonance",
            16,
            (2, 2),
            "Saw",
            "acid",
            (1, 3, 5, 7),
            (0, 2, 3, 5, 6, 7),
            "Short resonant notes fill the gaps between kicks.",
        ),
        Section(
            "Afterimage",
            16,
            (2, 2),
            "Saw",
            "close",
            (1, 4),
            (2, 7),
            "The filter closes. Two repeats spill into the opening.",
        ),
    ),
)

EXPOSURE = Tape(
    "Long Exposure",
    "Halo",
    105,
    2,
    362,
    (32, 33),
    ("Dadd9", "A/C♯", "Bm11", "Gmaj9"),
    (
        Section(
            "Three then two",
            16,
            (3, 2),
            "Round",
            "clean",
            (0, 6),
            (0, 5, 6, 9),
            "Listen for three quarter notes followed by two.",
        ),
        Section(
            "Two then three",
            16,
            (2, 3),
            "Round",
            "wash",
            (0, 4, 7),
            (1, 4, 8, 9),
            "The same five beats lean the other way.",
        ),
        Section(
            "Seven wide",
            16,
            (3, 2, 2),
            "Round",
            "tremolo",
            (1, 5, 6, 9, 10, 13),
            (0, 4, 6, 8, 10, 12, 13),
            "Two extra beats open space for the second answer.",
        ),
        Section(
            "Full band",
            8,
            (2, 2),
            "Round",
            "lift",
            (0, 2, 4, 6),
            (0, 2, 4, 5, 6, 7),
            "The full band lands together in four.",
        ),
        Section(
            "Home again",
            8,
            (2, 2),
            "Round",
            "reprise",
            (0, 4),
            (0, 6, 7),
            "Clean guitar returns. Keep counting quarters into five.",
        ),
    ),
)

SHELF = (WINDOW, FERRY, SIGNAL, EXPOSURE)


if __name__ == "__main__":
    from .transfer import main

    main()
