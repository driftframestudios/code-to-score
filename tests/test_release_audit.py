"""Check the exact bytes sent to the release scanner and the handoff on failure."""

import base64
import doctest
import hashlib
import json
import secrets
import struct
import sys
import unittest
import zlib
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from score import compact, delivery
from score import release_audit as audit
from score.release_zip import write_member
from score.rice import BLOCK, COPY, MAGIC, RAW


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(audit))
    return suite


def sample(channels, raw):
    key = hashlib.sha256(bytes([channels]) + raw).hexdigest()
    return key, channels, raw


def bank(raw=b"\x01\x00\x09\x00\x02\x00\x08\x00"):
    return compact.bundle([sample(2, raw)])


def address(data):
    return "sounds/" + hashlib.sha256(data).hexdigest()[:24] + ".js"


class ReleaseAudit(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.package = self.root / "studio.zip"

    def test_both_encodings_verify_exact_pcm_including_shared_blocks_and_padding(self):
        noise = hashlib.shake_256(b"wide noise").digest(2 * BLOCK)
        ramp = struct.pack("<256h", *range(256))
        # The first block repeats in another sample and a second time in stereo.
        stereo = b"".join(word * 2 for (word,) in struct.iter_unpack("<2s", noise))
        notes = [
            sample(1, noise),
            sample(1, noise + ramp + ramp + b"\xff\x7f"),
            sample(2, stereo + struct.pack("<hh", -32768, 32767)),
        ]
        for encode in (compact.bundle, compact.legacy_bundle):
            script = encode(notes)
            envelope, payload = audit._verify_bank(script)
            self.assertEqual(envelope, script.replace(payload, b""))
            if encode is compact.bundle:
                coded = base64.b64decode(payload)
                first = MAGIC + bytes([RAW]) + noise + struct.pack("<BI", COPY, 0)
                self.assertTrue(coded.startswith(first))
            else:
                extra = base64.b64encode(base64.b64decode(payload) + b"extra")
                with self.assertRaisesRegex(ValueError, "complete sound stream"):
                    audit._verify_bank(script.replace(payload, extra))

    def test_declared_size_and_checksum_are_checked_before_allocating_blocks(self):
        valid = bank()
        payload = json.loads(valid.split(b"'")[1])[1].encode()
        stream = bytearray(base64.b64decode(payload))
        stream[-1] ^= 1
        with patch.object(audit.np, "empty") as allocate:
            for bad in (
                valid.replace(b",2,8]", f",2,{audit.MAX_PCM + 4}]".encode()),
                valid.replace(b",2,8]", f",2,{audit.MAX_PCM}]".encode()),
                valid.replace(payload, base64.b64encode(stream)),
            ):
                with self.assertRaises(ValueError):
                    audit._verify_bank(bad)
            allocate.assert_not_called()

    def test_valid_checksum_does_not_excuse_invalid_or_noncanonical_blocks(self):
        valid = compact.bundle([sample(1, bytes(2 * BLOCK))])
        payload = json.loads(valid.split(b"'")[1])[1].encode()
        zero = b"\x00\x20\x00" + b"\xff" * 32
        overflow = ((2**BLOCK - 1) << 4).to_bytes(33, "little")
        for block, reason in (
            (struct.pack("<BI", COPY, 0), "previously decoded"),
            (bytes([RAW]) + bytes(511), "Truncated"),
            (b"\x50" + zero[1:], "header"),
            (b"\x00\x1f\x00" + zero[3:], "header"),
            (zero[:-1] + b"\x7f", "quotient"),
            (b"\x00\x21\x00" + zero[3:] + b"\x00", "padding"),
            (b"\x0e\x21\x00" + overflow + bytes(32 * 14), "16-bit"),
            (b"\x01" + zero[1:] + bytes(31), "Truncated"),
            (zero + b"extra", "last Rice block"),
            # A literal block of silence has the right hash but is not canonical.
            (bytes([RAW]) + bytes(512), "encoding"),
        ):
            body = MAGIC + block
            stream = body + struct.pack("<I", zlib.adler32(body))
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                audit._verify_bank(valid.replace(payload, base64.b64encode(stream)))

    def test_only_the_verified_stream_leaves_the_scanned_files(self):
        data = bank()
        index, audio = json.loads(data.split(b"'")[1])
        script = "site/" + address(data)
        lookalike = "verified-pcm/" + "a" * 64 + ".b64"
        marker = secrets.token_hex(16).encode()
        with ZipFile(self.package, "x") as archive:
            write_member(archive, script, data)
            write_member(archive, lookalike, marker)
            write_member(archive, "site/sounds/version/wind-demo.js", marker)
        original = self.package.read_bytes()

        def inspect(args, *, cwd, **options):
            scan = Path(cwd) / "scan"
            package = scan / "package/0"
            self.assertEqual((package / lookalike).read_bytes(), marker)
            self.assertEqual(
                (package / "site/sounds/version/wind-demo.js").read_bytes(), marker
            )
            self.assertEqual(
                (package / script).read_bytes(), data.replace(audio.encode(), b"")
            )
            self.assertIn(index[0][0].encode(), (package / script).read_bytes())
            (isolated,) = (scan / "verified-pcm").iterdir()
            self.assertEqual(isolated.read_text(), audio)
            self.assertIn(lookalike, (scan / "package/0-paths.txt").read_text())
            return CompletedProcess(args, 0)

        with patch.object(audit.subprocess, "run", side_effect=inspect):
            audit.audit_release(self.package)
        self.assertEqual(self.package.read_bytes(), original)

    def test_unverified_scripts_reach_the_scanner_intact_and_block_release(self):
        valid = bank()
        index, text = json.loads(valid.split(b"'")[1])
        key = index[0][0].encode()
        payload = text.encode()
        extra = base64.b64encode(base64.b64decode(payload) + b"extra")
        marker = secrets.token_hex(16).encode()
        folder = self.root / "site"
        (folder / "sounds").mkdir(parents=True)
        cases = [
            valid.replace(key, b"0" * 64),
            valid.replace(key, marker),
            valid.replace(b",2,8]", b",true,8]"),
            valid.replace(b",2,8]", b",2,4]"),
            valid.replace(payload, extra),
            valid + b"// " + marker,
            bank(b"RIFF" + bytes(40) + b"LIST"),
        ]
        for script in cases:
            (folder / address(script)).write_bytes(script)

        def inspect(args, *, cwd, **options):
            scan = Path(cwd) / "scan"
            self.assertEqual(list((scan / "verified-pcm").iterdir()), [])
            for script in cases:
                copy = scan / "package/0/site" / address(script)
                self.assertEqual(copy.read_bytes(), script)
            return CompletedProcess(args, 0)

        with patch.object(audit.subprocess, "run", side_effect=inspect) as check:
            with self.assertRaisesRegex(ValueError, "audio verification"):
                audit.audit_release(self.root)
            check.assert_called_once()

    def test_zip_trailer_and_unexpected_banks_stop_the_handoff(self):
        data = bank()
        with ZipFile(self.package, "x") as archive:
            write_member(archive, address(data), data)
        with patch.object(audit.subprocess, "run", return_value=CompletedProcess([], 0)):
            with self.assertRaisesRegex(ValueError, "audio verification"):
                audit.audit_release(self.package, expected={"0" * 64})
            with self.package.open("ab") as stream:
                stream.write(b"unreviewed trailer")
            with self.assertRaisesRegex(ValueError, "original studio ZIP"):
                audit.audit_release(self.package)

    def test_finding_and_scanner_failure_leave_the_destination_empty(self):
        output = self.root / "destination"

        def build(site, *args, **kwargs):
            data = bank()
            (site / "sounds").mkdir(parents=True)
            (site / address(data)).write_bytes(data)
            return {hashlib.sha256(data).hexdigest()}

        with (
            patch.object(delivery, "review_revision", return_value="test"),
            patch.object(delivery, "build", side_effect=build),
            patch.object(delivery, "previous_players"),
            patch.object(audit.subprocess, "run") as run,
            patch.object(
                sys,
                "argv",
                ["delivery", "--static-only", "--release", "--output", str(output)],
            ),
        ):
            for status, note in [(42, "flagged"), (1, "scan failed")]:
                run.return_value = CompletedProcess([], status, stderr=b"private detail")
                with self.assertRaisesRegex(ValueError, note) as caught:
                    delivery.main()
                self.assertNotIn("private detail", str(caught.exception))
                self.assertEqual(list(output.iterdir()), [])
