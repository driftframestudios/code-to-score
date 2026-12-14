"""Write a checked stereo movie beside the accepted output."""

from array import array
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import av
from PIL import Image

from movie_clock import sample_at_frame


@dataclass(frozen=True)
class Profile:
    title: str
    video_rate: int
    audio_rate: int
    comment: str = ""
    size: tuple[int, int] = (1920, 1080)
    fps: int = 30
    sample_rate: int = 48_000


def pcm(left: array, right: array, start: int, samples: int) -> bytes:
    interleaved = array("h")
    for index in range(start, start + samples):
        for channel in (left, right):
            interleaved.append(round(max(-1.0, min(1.0, channel[index])) * 32767))
    return interleaved.tobytes()


def encode(
    container,
    profile: Profile,
    count: int,
    picture: Callable[[int], Image.Image],
    left: array,
    right: array,
    samples: int,
) -> None:
    container.metadata.update(title=profile.title, artist="Driftframe Studios")
    if profile.comment:
        container.metadata["comment"] = profile.comment
    video = container.add_stream("libx264", rate=profile.fps)
    video.codec_context.width, video.codec_context.height = profile.size
    video.codec_context.pix_fmt = "yuv420p"
    video.codec_context.bit_rate = profile.video_rate
    video.codec_context.options = {"crf": "18", "preset": "medium"}
    audio = container.add_stream("aac", rate=profile.sample_rate)
    audio.codec_context.bit_rate = profile.audio_rate
    audio.codec_context.layout = "stereo"

    for index in range(count):
        image = picture(index)
        if image.size != profile.size:
            raise ValueError(f"Frame {index} must be {profile.size}")
        frame = av.VideoFrame.from_image(image)
        frame.pts = index
        frame.time_base = Fraction(1, profile.fps)
        for packet in video.encode(frame):
            container.mux(packet)

        start = index * samples
        sound = av.AudioFrame(format="s16", layout="stereo", samples=samples)
        sound.sample_rate = profile.sample_rate
        sound.pts = start
        sound.time_base = Fraction(1, profile.sample_rate)
        sound.planes[0].update(pcm(left, right, start, samples))
        for packet in audio.encode(sound):
            container.mux(packet)

    for stream in (video, audio):
        for packet in stream.encode():
            container.mux(packet)


def write_movie(
    output: Path,
    profile: Profile,
    count: int,
    picture: Callable[[int], Image.Image],
    left: array,
    right: array,
) -> None:
    samples = sample_at_frame(1, profile.fps, profile.sample_rate)
    if count <= 0 or len(left) != len(right) or len(left) != count * samples:
        raise ValueError("Match both audio channels to the full picture duration")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".movie-") as folder:
        stage = Path(folder) / output.name
        writer = av.open(str(stage), "w", format="mp4")
        try:
            encode(writer, profile, count, picture, left, right, samples)
        except BaseException as problem:
            try:
                writer.close()
            except (OSError, av.FFmpegError, ValueError) as cleanup:
                problem.add_note(f"Closing the unfinished movie also failed: {cleanup}")
            raise
        writer.close()
        with av.open(str(stage)) as result:
            (video,) = result.streams.video
            (audio,) = result.streams.audio
            duration = Fraction(count, profile.fps)
            if (
                video.frames != count
                or (video.codec_context.width, video.codec_context.height)
                != profile.size
                or video.duration is None
                or video.duration * video.time_base != duration
                or audio.duration is None
                or audio.codec_context.rate != profile.sample_rate
                or audio.codec_context.channels != 2
                or abs(audio.duration * audio.time_base - duration)
                > Fraction(1, profile.fps)
            ):
                raise ValueError(
                    "Check the encoded movie length, picture size and stereo sample rate"
                )
        stage.replace(output)
    print(f"Wrote {output}")
