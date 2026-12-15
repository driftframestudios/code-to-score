"""Listen to the scores or send their individual notes to an editable tape."""

from .chart import SCORES, cells


def perform(slug, emit, *, replies=False):
    """Send the instrumental arrangement to emit(track, wave, start, gain, pan, voice, midi)."""
    from .performance import perform as play

    play(slug, emit, replies=replies)


def render(slug, *, backing=False):
    """Return a stereo array of samples at 48 kHz."""
    from .performance import render as mix

    return mix(slug, backing=backing)


def save_new(path, audio):
    """Write the completed WAV once. A concurrent export keeps its own file."""
    from pathlib import Path
    from tempfile import NamedTemporaryFile

    from score.export import wav

    path = Path(path)
    content = wav(audio)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        staged = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            path.hardlink_to(staged)
        finally:
            staged.unlink(missing_ok=True)


__all__ = ["SCORES", "cells", "perform", "render", "save_new"]
