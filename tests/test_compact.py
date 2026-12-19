"""Protect the stereo image and the boundary between published and local files."""

import base64
import doctest
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

from score import compact, identity, reading, rice, routes


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(compact))
    suite.addTests(doctest.DocTestSuite(routes))
    suite.addTests(doctest.DocTestSuite(rice))
    return suite


class PortableStudio(unittest.TestCase):
    def test_one_edit_changes_only_its_immutable_url(self):
        def publish(note, *, stale=False, prepare_worker=None):
            site = Path(self.enterContext(tempfile.TemporaryDirectory()))
            def script(name, data=b"fixed"):
                (site / name).write_bytes(data)
                return routes.asset_url(name, data)
            worker = script("tapes-worker.js")
            tape = script("wind-demo.js", note)
            family = {"url": script("voice.js")}
            desk = {"voiceBanks": {"Glass": family}, "tapes": [
                {"bankUrl": tape, "workerUrl": worker}, {"bankUrl": tape, "workerUrl": worker}
            ]}
            if stale:
                (site / "wind-demo.js").write_bytes(b"replaced")
            compact.address_companions(
                site, desk, {"cloudUrl": script("patchbay-cloud.js")},
                prepare_worker=prepare_worker,
            )
            url = desk["tapes"][0]["bankUrl"]
            self.assertEqual((site / url).read_bytes(), note)
            self.assertEqual(desk["tapes"][0], desk["tapes"][1])
            worker_url = desk["tapes"][0]["workerUrl"]
            data = (site / worker_url).read_bytes()
            self.assertEqual(worker_url.split("/")[1], hashlib.sha256(data).hexdigest()[:24])
            return url, family["url"], worker_url

        a = publish(b"lead")
        b = publish(b"bass")
        self.assertNotEqual(a[0], b[0])
        self.assertEqual(a[1:], b[1:])
        c = publish(b"bass", prepare_worker=lambda path: path.write_bytes(b"compact"))
        self.assertEqual(b[:2], c[:2])
        self.assertNotEqual(b[2], c[2])
        with self.assertRaises(KeyError):
            publish(b"bass", stale=True)

    def test_public_pages_remain_discoverable(self):
        site = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (site / "index.html").write_text("<title>Studio</title>", encoding="utf8")
        identity.install_identity(site)
        policy = RobotFileParser()
        policy.parse((site / "robots.txt").read_text(encoding="utf8").splitlines())
        origin = "https://studio.example"
        for path in ("/", "/developer", "/planning/local-reply", "/freeplay"):
            self.assertTrue(policy.can_fetch("ExampleBot", origin + path), path)
        self.assertFalse(policy.can_fetch("ExampleBot", origin + "/api/compose"))

    @unittest.skipUnless(shutil.which("node"), "Node verifies the hosting archive")
    def test_node_checks_the_runtime_and_public_discovery_files(self):
        from score.delivery import archive

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        site = root / "site"
        site.mkdir()
        (site / "index.html").write_text("<title>Studio</title>", encoding="utf8")
        (site / "release.json").write_text("{}", encoding="utf8")
        identity.install_identity(site)
        (site / reading.AGENT_INDEX).write_bytes(reading.approved(reading.AGENT_INDEX))
        bundle = root / "studio.zip"
        archive(site, bundle, node=True)
        with ZipFile(bundle) as studio:
            self.assertNotIn("site/identity/social.png", studio.namelist())
            self.assertIn("site/robots.txt", studio.namelist())
            self.assertIn(f"site/{reading.AGENT_INDEX}", studio.namelist())
            studio.extractall(root / "host")
        subprocess.run(
            ["node", "index.js", "--verify"], cwd=root / "host", check=True, timeout=10
        )

        # Exercise the shipped entry point on the installed Node with simulated versions.
        probe = (
            "Object.defineProperty(process.versions, 'node', {value: process.argv[1]});"
            "require('./index.js');"
        )
        for version, allowed in (
            ("22.23.5", True), ("24.0.0", True), ("26.0.0", False),
            ("26.15.0", False), ("26.15.1", True), ("26.16.0", True),
            ("27.0.0-alpha.0.3.0", False),
        ):
            with self.subTest(version=version):
                result = subprocess.run(
                    ["node", "-e", probe, version, "--verify"], cwd=root / "host",
                    capture_output=True, text=True, timeout=10, check=False,
                )
                if allowed:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("Packaged files match", result.stdout)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    reason = "prerelease" if "-" in version else "CVE-2026-143945"
                    self.assertIn(reason, result.stderr)
                    self.assertNotIn("Packaged files match", result.stdout)

    def test_shared_rooms_have_distinct_crawler_cards_before_scripts_run(self):
        from score.home import ROOMS

        site = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in ("index", *ROOMS, "tour"):
            (site / f"{name}.html").write_text("<title>Studio</title>", encoding="utf8")
        origin = "https://studio.example"
        identity.install_identity(site, origin, rooms=ROOMS)
        for name in (*ROOMS, "tour"):
            html = (site / f"{name}.html").read_text(encoding="utf8")
            self.assertIn(f'property="og:url" content="{origin}/{name}.html"', html)
            original = (identity.WEB / f"identity/cards/{name}.png").read_bytes()
            digest = hashlib.sha256(original).hexdigest()[:12]
            path = f"identity/cards/{name}-{digest}.png"
            self.assertEqual(html.count(f"{origin}/{path}"), 3)
            self.assertIn('href="identity/apple-touch-icon.png?v=', html)
            png = (site / path).read_bytes()
            self.assertEqual(png, original)
            self.assertEqual(png[16:24], (1200).to_bytes(4) + (630).to_bytes(4))

    def test_only_the_public_edition_carries_web_previews_and_crawler_files(self):
        from score.delivery import archive

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        site = root / "site"
        site.mkdir()
        for name in ("index", "freeplay", "tour"):
            (site / f"{name}.html").write_text("<title>Studio</title>", encoding="utf8")
        origin = "https://studio.example"
        rooms = {"freeplay": ("Free Play", "Write a loop.")}
        cover = identity.install_identity(site, origin, rooms=rooms)
        reading.guides(site)
        identity.guide_previews(site, origin, cover)
        offline, hosted = root / "offline.zip", root / "hosted.zip"
        archive(site, offline, node=False, origin=origin)
        archive(site, hosted, node=True, origin=origin)
        with ZipFile(offline) as player, ZipFile(hosted) as server:
            previews = [p for p in server.namelist() if identity.public_preview(p.removeprefix("site/"))]
            self.assertEqual(len(previews), 3)
            self.assertFalse(any(map(identity.public_preview, player.namelist())))
            for path in ("robots.txt", reading.AGENT_INDEX, f"identity/{cover}"):
                self.assertNotIn(path, player.namelist())
                self.assertIn("site/" + path, server.namelist())
            for page in ("index.html", "freeplay.html", "tour.html"):
                self.assertNotIn(origin.encode(), player.read(page))
                self.assertIn(b'property="og:image"', server.read("site/" + page))
            original = (identity.WEB / "identity/social.png").read_bytes()
            self.assertEqual(server.read(f"site/identity/{cover}"), original)
            key = hashlib.sha256(original).hexdigest()[:12]
            for path in ("developer", "planning/song-guide", "planning/ai-systems-service-blueprint", "score/tools"):
                page = path + (".md.html" if path.startswith("score/") else ".html")
                head = server.read("site/" + page).decode().split("<style>", 1)[0]
                self.assertIn(f'property="og:url" content="{origin}/{path}"', head)
                self.assertEqual(head.count(f'{origin}/identity/social-{key}.png'), 3)
                prefix = "../" if "/" in path else ""
                self.assertIn(f'href="{prefix}identity/apple-touch-icon.png?v=', head)
                self.assertNotIn(b'property="og:image"', player.read(page))
            icon = "identity/favicon.svg"
            self.assertEqual(player.read(icon), server.read("site/" + icon))

        identity.previous_covers(site)
        for name in ("social", "cards/freeplay", "cards/tour"):
            relative = f"identity/{name}.png"
            self.assertEqual((site / relative).read_bytes(), (identity.WEB / relative).read_bytes())

    def test_the_tour_and_mono_instruments_keep_different_channel_histories(self):
        clip = "AQAJAAIACAA="
        take = {"audio": clip}
        rooms = {
            "tour": {"scenes": [{"takes": [take]}]},
            "keys": {"bank": {"lead": clip}},
            "pluck": {"bank": {"reply": clip}},
        }
        groups = compact.group(rooms)
        self.assertEqual(rooms["keys"]["bank"]["lead"], rooms["pluck"]["bank"]["reply"])
        self.assertNotEqual(take["audio"], rooms["keys"]["bank"]["lead"])
        for readers, expected in (
            (("keys", "pluck"), [1, 6, 234, 28, 0, 0, 255, 0]),
            (("tour",), [1, 9, 255, 237, 0, 0, 255, 255]),
        ):
            script = compact.legacy_bundle(groups[readers])
            _, body = json.loads(script.split(b"'")[1])
            self.assertEqual(zlib.decompress(base64.b64decode(body)), bytes(expected))

    def test_developer_worker_guide_is_included_in_portable_readings(self):
        site = Path(self.enterContext(tempfile.TemporaryDirectory()))
        reading.guides(site)
        developer = (site / "developer.html").read_text(encoding="utf8")
        self.assertIn('href="runbooks/isolation.md.html#recover-a-stopped-run"', developer)
        recovery = (site / "runbooks/isolation.md.html").read_text(encoding="utf8")
        self.assertIn('<span id="recover-a-stopped-run">## Recover a stopped run</span>', recovery)
        self.assertIn("### Confirm worker removal", recovery)

    def test_a_draft_beside_a_guide_stays_in_the_checkout(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            site = root / "site"
            for name in (
                reading.AGENT_INDEX,
                "score/web/developer.html",
                "score/reference/LICENSE",
                "LICENSE",
                "planning/ai-systems-service-blueprint.html",
                reading.SONG_GUIDE,
                reading.SONG_SCHEMA,
                "score/draft.md",
                "score/guide.md",
            ):
                source = root / name
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text(name, encoding="utf8")
            (root / reading.SONG_EXAMPLE).write_text('{"name":"</script>"}')
            (root / reading.SONG_GUIDE).write_text("<!-- example-song -->")
            with (
                patch.object(reading, "ROOT", root),
                patch.object(reading, "READINGS", {"score": ["guide"]}),
            ):
                reading.guides(site)
            self.assertEqual((site / reading.AGENT_INDEX).read_text(), reading.AGENT_INDEX)
            guide = (site / reading.SONG_GUIDE).read_text()
            self.assertEqual(guide.count("</script>"), 1)
            self.assertIn(r"\u003c/script>", guide)
            page = (site / "score/guide.md.html").read_text()
            self.assertIn("<main><h1>Guide</h1>", page)
            self.assertIn("<pre>score/guide.md</pre></main>", page)
            self.assertIn(
                'href="https://github.com/driftframestudios/code-to-score/blob/main/score/guide.md"',
                page,
            )
            for output in site.rglob("*"):
                if output.is_file():
                    self.assertNotIn(b"score/draft.md", output.read_bytes())
