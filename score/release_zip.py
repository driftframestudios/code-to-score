"""Use the same deterministic ZIP entries for the build and its independent replay."""

import hashlib
import stat
from pathlib import Path
from tempfile import TemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

MAX_MEMBER = 32 << 20
MAX_PACKAGE = 256 << 20


def write_member(bundle: ZipFile, name: str, data: bytes | str):
    # The host may run the server under a different account after extraction.
    entry = ZipInfo(name)
    entry.external_attr = 0o100644 << 16
    bundle.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=6)


def read_archive(path: Path):
    # A ZIP reader can silently ignore bytes in a local header or outside the
    # member list. Replaying the writer also checks those bytes and the trailer.
    if not path.is_file() or path.stat().st_size > MAX_PACKAGE:
        raise ValueError("Check the release ZIP and its size.")
    total = 0
    with path.open("rb") as source, TemporaryFile() as replay:
        with ZipFile(source) as archive, ZipFile(replay, "w") as copy:
            for info in archive.infolist():
                total += info.file_size
                if (
                    info.orig_filename != info.filename
                    or info.is_dir()
                    or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)
                    or info.compress_type != ZIP_DEFLATED
                    or info.compress_size > MAX_MEMBER
                    or info.file_size > MAX_MEMBER
                    or total > MAX_PACKAGE
                ):
                    raise ValueError("Check ZIP metadata and size limits.")
                with archive.open(info) as member:
                    data = member.read(info.file_size + 1)
                if len(data) != info.file_size:
                    raise ValueError("Check ZIP member lengths.")
                yield info.filename, data
                write_member(copy, info.filename, data)
        source.seek(0)
        replay.seek(0)
        if (
            hashlib.file_digest(source, "sha256").digest()
            != hashlib.file_digest(replay, "sha256").digest()
        ):
            raise ValueError("Use the original studio ZIP and its build environment.")
