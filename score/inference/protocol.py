"""Report bounded causes without sharing provider bodies."""

from enum import StrEnum


class Problem(StrEnum):
    CHANGED = "The model selection changed. Refresh the studio before asking again."
    STORAGE = "Check write access to your local model preferences."
    OFFLINE = "Start the selected local runner or use the recorded preview."
    IDENTITY = "Check the selected model and repeat its soundcheck."
    CAPACITY = "Check the model size, context window and resident models."
    REPLY = "Request one complete answer within the response budget."
    BUSY = "Finish or cancel a pending preview before requesting another."
    DEADLINE = "The local review window ended. Try the recorded preview."
    AUTH = "Check local access and start with OLLAMA_API_KEY unset."
    STALE = "Review access and the current selection before asking again."
    COOLING = "The local runner needs a pause before its next attempt."


class Unavailable(RuntimeError):
    def __init__(self, problem: Problem):
        self.problem = problem
        super().__init__(problem.value)


def unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise Unavailable(Problem.REPLY)
    return fields


def local(row):
    return not (row.get("remote_host") or row.get("remote_model"))
