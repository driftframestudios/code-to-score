"""Map zero-based picture positions to stereo sample positions."""


def sample_at_frame(frame: int, fps: int, rate: int) -> int:
    """Return the first sample in a frame for an integral samples-per-frame rate.

    >>> sample_at_frame(600, fps=30, rate=48_000)
    960000
    """
    if frame < 0 or fps <= 0 or rate <= 0 or rate % fps:
        raise ValueError(
            "Use a nonnegative frame and a positive whole number of samples per frame"
        )
    return frame * (rate // fps)
