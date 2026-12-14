"""Share unchanged Python files across the pinned Audible Patterns soundtracks."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

BANK = Path(__file__).resolve().parents[1] / "film-sources"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def restore(revision, dest, bank=BANK):
    """Rebuild just this revision, including its original guitar or bass."""
    manifest = json.loads((bank / "pins.json").read_text(encoding="utf-8"))
    if revision not in manifest:
        raise ValueError("Refresh the film sources for the new revision.")
    for name, expected in manifest[revision].items():
        if name != "LICENSE" and not name.endswith(".py"):
            raise ValueError(f"Unexpected film input {name}")
        target = (dest / name).resolve()
        if not target.is_relative_to(dest.resolve()):
            raise ValueError(f"Invalid film path {name}")
        variant = bank / "earlier" / revision / name
        file = variant if variant.exists() else bank / name
        if not file.resolve().is_relative_to(bank.resolve()) or not file.is_file():
            raise ValueError(f"Restore {name} from the film sources.")
        data = file.read_bytes()
        if digest(data) != expected:
            raise ValueError(f"Check {name} against the pinned film source {revision}.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def collect(repo, bank):
    """Maintainers build a fresh bank from reviewed Git objects before updating a pin."""
    from .catalog import PAIRING, TAPES
    from .tape_references import cuts, extract

    bank.mkdir(parents=True, exist_ok=False)
    pins = {cut.revision for key in TAPES for cut in cuts(key)}
    manifest = {}
    for rev in (PAIRING, *sorted(pins - {PAIRING})):
        files = {}
        with TemporaryDirectory() as work:
            root = Path(work)
            extract(repo, rev, root)
            for src in sorted(root.rglob("*")):
                if not src.is_file() or src.name.startswith("test_"):
                    continue
                name = src.relative_to(root).as_posix()
                data = src.read_bytes()
                files[name] = digest(data)
                target = bank / name
                if target.exists():
                    if target.read_bytes() == data:
                        continue
                    target = bank / "earlier" / rev / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        manifest[rev] = files
    (bank / "pins.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    collect(args.repository, args.destination)
