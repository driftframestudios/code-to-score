"""The computer science topic and a musical example for each instrument template."""

TOPICS = {
    "listening": (
        "Multi-agent orchestration and retrieval",
        "Remove bar 57 from the search. Which arranger loses the pluck on step 7?",
    ),
    "phase": (
        "Rational time and least common multiples",
        "In 4/4, groups of three eighth notes meet the downbeat again after 24 eighths.",
    ),
    "voicing": (
        "Ranking and provenance",
        "Trace the fifth pluck to its source and see how the search ranked it.",
    ),
    "interlock": (
        "Scheduling algorithms",
        "Seed 19 gives the bell step 8 in round robin. Earliest deadline first saves the guitar’s downbeat.",
    ),
    "stream": (
        "Streaming and batching",
        "In the recording, the stream starts at 500 ms. The batch starts at 1,000 ms.",
    ),
    "arpeggio": (
        "Iterator state",
        "A rest can hold the current index or advance it, changing which note plays next.",
    ),
    "modulation": (
        "Queue depth and auditory feedback",
        "As the queue fills, the filter opens and the chord brightens. Try Reverse.",
    ),
    "relay": (
        "Concurrency and idempotent retries",
        "Retry the same snare edit after losing its receipt. You still hear just one roll.",
    ),
    "atlas": (
        "Graph and tree traversal",
        "Breadth-first traversal plays both children before any grandchild.",
    ),
    "windows": (
        "Chunking and overlap",
        "A stride of 4 skips the phrase at index 6. Overlap the windows to find it.",
    ),
    "tapes": (
        "Regression testing",
        "Compare two takes at the same film cue to check which notes a code edit moved.",
    ),
    "families": (
        "Factories and shallow copies",
        "Copy a patch with a shared attack. Changing it in studio B also changes A.",
    ),
    "routing": (
        "Chain of Responsibility, Observer and Mediator",
        "One trigger can play the bass alone, double it or lift the pad an octave.",
    ),
    "patchbay": (
        "Decorator pattern",
        "Gate cuts off the last echoes when it wraps Delay. Swap them to hear the tail.",
    ),
    "afterglow": (
        "Indexing and signal mixing",
        "In Encore, the pluck starts on indices 0, 1, 2, 1. Mute it to hear the pads.",
    ),
    "duet": (
        "Task cancellation",
        "Changing the key cancels a pending reply while the backing keeps playing.",
    ),
    "decisions": (
        "Root cause analysis and branching",
        "Check the source rhythm first. Did it omit the pluck, or did elif skip it?",
    ),
    "patterns": (
        "Priority queues and the Visitor pattern",
        "Insertion order breaks ties in the queue. Visitor can transpose just the reply.",
    ),
    "soundscapes": (
        "Data integrity and version checks",
        "The player checks the tape, edition and note positions before loading your edits.",
    ),
    "sketch": (
        "Change scope and write protection",
        "Protect the drums before a new preview. The other tracks can still change.",
    ),
    "studio": (
        "Control flow with if and elif",
        "Two if statements let both parts play. With elif, the guitar wins a tie.",
    ),
    "selector": (
        "Stacks and queues",
        "In Reply, the stack starts with A♯. The queue plays the oldest note, C♯, first.",
    ),
    "rack": (
        "State transitions",
        "Keep a new delay on one tape, then undo it. The other tapes keep their settings.",
    ),
    "seven": (
        "Buffering and edit deadlines",
        "In the final 90 ms, the next bar is already set. The edit waits one more bar.",
    ),
    "queue": (
        "Queue backpressure",
        "When both slots fill, C♯ can wait for space. Drop newest leaves a rest.",
    ),
    "lesson": (
        "List aliasing and mutation",
        "Remove the last note from the shared list. The melody repeats one eighth early.",
    ),
}
