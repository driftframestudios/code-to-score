"""Local model choices are operator preferences. They never travel with a score."""

import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from ..compose import distinct

# The browser can choose a known runner, never a destination or request headers.
RUNTIMES = {
    "Ollama": 11434,
    "LM Studio": 1234,
    "llama.cpp": 8080,
    "MLX": 8081,
    "vLLM": 8000,
}
# Maximum reported file size and resident bytes, in GiB.
PROFILES = {"Compact": (3, 4), "Standard": (6, 8), "Large": (16, 24), "Studio": (40, 48)}
MAX_PRESETS = 12


def suggested_profile():
    """Leave a quarter of reported physical RAM for the system. The user can override."""
    try:
        total = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, OSError, ValueError):
        return "Standard"
    return next(
        (
            name
            for name, (_, resident) in reversed(PROFILES.items())
            if resident << 30 <= total * 0.75
        ),
        "Compact",
    )


@dataclass(frozen=True, slots=True)
class Model:
    name: str = "qwen3:8b"
    digest: str = "500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41"
    provider: str = "Ollama"
    profile: str = "Standard"

    def __post_init__(self):
        parts = r"[A-Za-z0-9_][A-Za-z0-9_.+-]*"
        pattern = rf"{parts}(?:/{parts})*"
        tag = rf":{parts}"
        if self.provider != "Ollama":
            tag = f"(?:{tag})?"
        if (
            any(
                type(v) is not str
                for v in (self.provider, self.name, self.digest, self.profile)
            )
            or self.provider not in RUNTIMES
            or self.profile not in PROFILES
            or len(self.name) > 160
            or not re.fullmatch(pattern + tag, self.name)
            or "cloud" in self.name.lower()
            or not re.fullmatch("[a-f0-9]{64}", self.digest)
        ):
            raise ValueError("Choose an installed local model and check its identity.")

    @property
    def key(self):
        # Changing the memory ceiling keeps the same preset slot.
        return hashlib.sha256(f"{self.provider}/{self.name}".encode()).hexdigest()

    @property
    def label(self):
        return f"{self.provider} · {self.name}"

    def allows(self, size, resident=False):
        return type(size) is int and 0 < size <= PROFILES[self.profile][resident] << 30


@dataclass(frozen=True)
class Presets:
    active: str = ""
    saved: tuple[Model, ...] = ()

    def find(self, key):
        for model in self.saved:
            if model.key == key:
                return model
        raise ValueError("Soundcheck this model in Free Play first.")

    def select(self, model):
        """Retest one tag after an update. Its old identity leaves the ensemble.

        >>> a = Model()
        >>> b = Model("keys:3b", "b"*64)
        >>> picks = Presets().select(a).select(b).select(Model(a.name, "c"*64))
        >>> [(m.name, m.digest[0]) for m in picks.saved]
        [('qwen3:8b', 'c'), ('keys:3b', 'b')]
        """
        others = (m for m in self.saved if m.key != model.key)
        return Presets(model.key, (model, *others)[:MAX_PRESETS])


def location():
    return Path.home() / ".code-to-score" / "models.json"


def load(path=None):
    path = path or location()
    try:
        with path.open("rb") as stream:
            raw = stream.read(32769)
    except FileNotFoundError:
        return Presets()
    try:
        data = json.loads(raw, object_pairs_hook=distinct)
        if (
            len(raw) > 32768
            or set(data) != {"version", "active", "saved"}
            or type(data["version"]) is not int
            or data["version"] != 1
            or type(data["saved"]) is not list
            or len(data["saved"]) > MAX_PRESETS
            or any(
                set(m) != {"name", "digest", "provider", "profile"} for m in data["saved"]
            )
        ):
            raise ValueError
        result = Presets(data["active"], tuple(Model(**m) for m in data["saved"]))
        if len({m.key for m in result.saved}) != len(result.saved):
            raise ValueError
        result.find(result.active)
        return result
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError(
            "Check ~/.code-to-score/models.json or move it aside and restart."
        ) from exc


def save(presets, path=None):
    path = path or location()
    path.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    payload = {"version": 1, **asdict(presets)}
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = Path(temp.name)
    try:
        name.write_text(json.dumps(payload, indent=2), encoding="utf8")
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def configured() -> Model:
    """Resolve the saved model or the default for a first run."""
    presets = load()
    return presets.find(presets.active) if presets.active else Model()


def selected():
    try:
        return configured()
    except (OSError, ValueError):
        raise SystemExit(
            "Check ~/.code-to-score/models.json before asking a local model."
        ) from None
