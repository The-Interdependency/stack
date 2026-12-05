"""Bind the Python constructor and EDCM set readout to the experiment's Git sources."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import io
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import tokenize
from types import ModuleType

from .semantics import MAX_DEPTH, MAX_VALUES


PINS = {
    "uchc": "18d055c690fa4552420ab3732b140486441f907c",
    "ucns": "ee8addc0af36f02b64b42cb355734cb72a126ea5",
    "edcm": "39a8bbe49560291c516dc79ae84984eb80b029c6",
    "skill-lib": "9f96af7e786abea066003518a168f1ea3c1408c3",
}


def verify_checkout(name: str, path: Path, *, revision: str | None = None) -> None:
    """Check the supplied source root and immutable revision before taking evidence."""
    root = Path(path).resolve(strict=True)

    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    if Path(git("rev-parse", "--show-toplevel")).resolve() != root:
        raise ValueError(f"expected {name} repository root, got {root}")
    expected = PINS[name] if revision is None else revision
    if git("rev-parse", "HEAD") != expected:
        raise ValueError(f"{name} requires {expected}")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError(f"{name} requires a clean checkout")


def _load_module(repo: str, root: Path, relative: str) -> ModuleType:
    """These two producer modules use stdlib only. Load their exact committed bytes."""
    filename = root / relative
    source = subprocess.check_output(["git", "-C", str(root), "cat-file", "blob",
                                      f"{PINS[repo]}:{relative}"])
    if filename.read_bytes() != source:
        raise ValueError(f"pinned source mismatch in {repo}/{relative}")
    module = ModuleType(f"_edcm_python_contracts_{repo}_{PINS[repo]}")
    module.__file__ = str(filename)
    sys.modules[module.__name__] = module  # dataclasses resolve annotations through this name
    exec(compile(source, str(filename), "exec"), module.__dict__)
    return module


@dataclass(frozen=True)
class Replay:
    source: str
    raw: bytes
    receipt: str


@dataclass(frozen=True)
class Comparison:
    equal: bool
    similarity: float


class UnsupportedObservation(ValueError):
    """This outcome is outside the typed observation profile."""


def observations(value) -> tuple:
    """Return typed observations at occurrence addresses, including empty containers.

    Sequence position and mapping insertion order are observable in this profile.
    Distinct addresses preserve repeated values when EDCM forms a set. Scalar
    bytes are opaque, strings keep exact code points and floats keep their bits.
    The profile admits value trees and refuses cycles, mutable aliasing and
    unknown object types instead of erasing their possible significance.
    """
    records = []
    active = set()
    mutable = set()

    def visit(item, address):
        if len(records) >= MAX_VALUES or len(active) > MAX_DEPTH:
            raise UnsupportedObservation("observation exceeds admitted tree size or depth")
        kind = type(item)
        if any(kind is t for t in (type(None), bool, int, float, str, bytes)):
            payload = struct.pack(">d", item) if kind is float else item
            records.append((address, kind.__name__, payload))
            return
        if not any(kind is t for t in (tuple, list, dict)):
            name = type.__getattribute__(kind, "__name__")
            raise UnsupportedObservation(f"unsupported observation type: {name}")
        identity = id(item)
        if identity in active or identity in mutable:
            raise UnsupportedObservation("observation must be a value tree without mutable aliases")
        active.add(identity)
        if kind is list or kind is dict:
            mutable.add(identity)
        records.append((address, kind.__name__, len(item)))
        if kind is dict:
            for i, (key, child) in enumerate(item.items()):
                visit(key, address + (i, "key"))
                visit(child, address + (i, "value"))
        else:
            for i, child in enumerate(item):
                visit(child, address + (i,))
        active.remove(identity)

    visit(value, ())
    return tuple(records)


class Substrate:
    def __init__(self, uchc: Path, ucns: Path, edcm: Path):
        uchc, self.ucns, edcm = (Path(p).resolve() for p in (uchc, ucns, edcm))
        for name, root in (("uchc", uchc), ("ucns", self.ucns), ("edcm", edcm)):
            verify_checkout(name, root)
        self._constructor = _load_module("uchc", uchc, "programming/python/python_gonol/construct.py")
        self._metric = _load_module("edcm", edcm, "edcm/measurement/metrics/stats.py").jaccard

    def replay(self, raw: bytes, source_id: str, destination: Path) -> Replay:
        destination = Path(destination)
        result = self._constructor.affixiate_python_bytes(raw, source_id=source_id,
                    state_dir=destination, ucns_source_root=self.ucns)
        receipt = self._constructor.verify_construct(destination, self.ucns)
        if result.receipt_sha256 != receipt:
            raise ValueError(f"replay receipt differs from construction for {source_id}")
        db_url = (destination / "construct.db").resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(db_url, uri=True)) as db:
            glyphs = db.execute("""
                SELECT c.utf32_be FROM occurrences AS o
                JOIN characters AS c ON c.id = o.character_id ORDER BY o.ordinal
            """)
            text = b"".join(glyph for glyph, in glyphs).decode("utf-32-be")
            retained, = db.execute("SELECT data FROM source_bytes WHERE id=1").fetchone()
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        if retained != raw or text != raw.decode(encoding):
            raise ValueError(f"glyph or retained-byte replay differs from input for {source_id}")
        return Replay(text, retained, receipt)

    def compare(self, observed, expected) -> Comparison:
        """Exact witness equality decides the result. Jaccard measures partial agreement."""
        actual = observations(observed)
        wanted = observations(expected)
        return Comparison(actual == wanted, self._metric(actual, wanted))
