"""Approved Window Seat sources and recorded choices."""

BRIEFS = {
    "sparse": "Leave room after the second pluck. Prefer the earlier offbeat.",
    "together": "Double all the guitar attacks. Favor the simplest answer.",
    "push": "Use the two-step rhythm with an extra pickup in the second half.",
}
# This allowlist is the entire readable corpus. All passages are in the original score.
SOURCES = {
    49: "push two-step displaced answer",
    57: "push two-step pickup",
    65: "together unison",
    73: "together extra pickups",
    89: "sparse early offbeat",
    93: "sparse single answer",
}
EXAMPLES = {"sparse": 89, "together": 65, "push": 57}
