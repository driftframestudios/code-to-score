"""Report bounded causes without sharing provider bodies."""

from enum import Enum, StrEnum, unique


class Problem(StrEnum):
    CHANGED = "The model selection changed. Refresh the studio before asking again."
    STORAGE = "Check write access to your local model preferences."
    OFFLINE = "Start the selected local runner or use the recorded preview."
    IDENTITY = "Check the selected model and repeat its soundcheck."
    CAPACITY = "Check the model size, context window and resident models."
    REPLY = "Request one complete answer within the response budget."
    BUSY = "Finish or cancel a pending preview before requesting another."
    EXHAUSTED = "The model already had its turn. Keep the current take or choose another."
    DEADLINE = "The local review window ended. Try the recorded preview."
    AUTH = "Check local access and start with OLLAMA_API_KEY unset."
    STALE = "Review access and the current selection before asking again."
    CLEANUP = "Verify worker removal and restart the studio before another request."
    COOLING = "The local runner needs a pause before its next attempt."


@unique
class Refusal(Enum):
    """Each reason has a stable identifier and a recovery step safe to display."""

    INCOMPLETE = Problem.REPLY, "Request a complete reply."
    TOO_LARGE = Problem.REPLY, "Request a shorter reply."
    MALFORMED = Problem.REPLY, "Request a single JSON object."
    DUPLICATE = Problem.REPLY, "Choose one value for each parameter."
    BAR = Problem.REPLY, "Use a whole bar number."
    FIELDS = Problem.REPLY, "Choose one value for each requested field."
    CHOICE = Problem.REPLY, "Choose from the available musical options."
    SOUND = (
        Problem.REPLY,
        "Check the source bar, level and attack against the allowed values.",
    )
    SOURCE = Problem.REPLY, "Choose a source in the current selection."
    RHYTHM = Problem.STALE, "The rhythm changed. Review the example before playing it."
    SELECTION = Problem.STALE, "Choose an indexed arrangement."

    def error(self) -> "ReplyError":
        """Create a fresh exception so each failure owns its traceback."""
        return ReplyError(self)


class ReplyError(ValueError):
    def __init__(self, refusal: Refusal):
        self.refusal = refusal
        self.problem, message = refusal.value
        self.code = self.problem.name.lower()
        self.reason = refusal.name.lower()
        super().__init__(message)


class Unavailable(RuntimeError):
    def __init__(self, problem: Problem | Refusal):
        self.reason = None
        if isinstance(problem, Refusal):
            self.reason = problem.name.lower()
            problem = problem.value[0]
        self.problem = problem
        self.code = problem.name.lower()
        super().__init__(problem.value)


def local(row):
    return not (row.get("remote_host") or row.get("remote_model"))
