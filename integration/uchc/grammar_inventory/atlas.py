# ratios: loc_comments=113:10 imports_exports=11:4 calls_definitions=60:7
"""Build or replay a portable atlas of native UCHC grammar constructions."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

from .geometry import GrammarGeometry, recover_atlas, _native_root
from .inventory import entries
from .sources import PINS, load_grammar


NOTICE = Path(__file__).with_name("UPSTREAM-LICENSES.txt")


def _bytes(value):
    # Object order preserves the source's choice of start rule.
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def _source_bytes(grammar, pin):
    # The locked grammar writers use the same JSON indentation. Releases differ
    # on the trailing newline. The upstream byte digest determines which one.
    pretty = json.dumps(grammar, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
    for candidate in (pretty, pretty + b"\n"):
        if sha256(candidate).hexdigest() == pin["sha256"]:
            return candidate
    raise ValueError("geometry does not recover the pinned grammar bytes")


def _member(archive, name, data):
    # A fixed timestamp and file mode give a reproducible zip on one toolchain.
    info = ZipInfo(name)
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    archive.writestr(info, data)


def build(path, cache_dir, *, offline=False, ucns_source_root=None):
    """Publish atomically, after every saved closure has passed independent replay."""
    path = Path(path)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / "atlas.zip"
        with ZipFile(staged, "w") as archive:
            _member(archive, NOTICE.name, NOTICE.read_bytes())
            for language, pin in sorted(PINS.items()):
                grammar = load_grammar(language, cache_dir, offline=offline)
                geometry = GrammarGeometry(language, grammar, pin, ucns_source_root=ucns_source_root)
                _member(archive, language + ".json", _bytes(geometry.close_atlas()))
        report = verify(staged, cache_dir, offline=offline, ucns_source_root=ucns_source_root)
        os.replace(staged, path)
        return report


def verify(path, cache_dir, *, offline=False, ucns_source_root=None):
    """Reopen the archive, replay native geometry, and compare every grammar field."""
    result = {}
    with ZipFile(path) as archive:
        expected = [NOTICE.name, *(lang + ".json" for lang in PINS)]
        if sorted(archive.namelist()) != sorted(expected):
            raise ValueError("incomplete or unexpected atlas members")
        if archive.read(NOTICE.name) != NOTICE.read_bytes():
            raise ValueError("atlas upstream license notices differ")
        for language, pin in sorted(PINS.items()):
            grammar = load_grammar(language, cache_dir, offline=offline)
            record = json.loads(archive.read(language + ".json"))
            actual_language, actual_grammar, actual_pin = recover_atlas(record, ucns_source_root=ucns_source_root)
            if actual_language != language or _bytes(actual_pin) != _bytes(pin) or _bytes(actual_grammar) != _bytes(grammar):
                raise ValueError(f"{language}: restored grammar differs from its pinned source")
            _source_bytes(actual_grammar, pin)
            # Independently traverse the pinned grammar. Each DSL operator has
            # a unique, recoverable native occurrence carrying its own address.
            operators = [row for row in entries(language, grammar) if not row["kind"].startswith("$")]
            literals = [row["attributes"]["value"] for row in operators
                        if row["kind"] == "STRING" and row["path"][0] != "precedences"]
            count = len(operators)
            seen, occurrences = set(), []
            pending = [_native_root(record, ucns_source_root)]
            while pending:
                frame = pending.pop()
                if id(frame) in seen:
                    continue
                seen.add(id(frame))
                children = [part.interior for part in frame.participants if hasattr(part, "interior")]
                if children and children[0].identity == "occurrence":
                    occurrences.append(frame)
                pending.extend(children)
            attached_spellings = sum(len(node.participants) == 4 for node in occurrences)
            if len(occurrences) != count or attached_spellings != len(literals):
                raise ValueError(f"{language}: native occurrence count differs from its source")
            result[language] = {
                "commit": pin["commit"], "grammar_sha256": pin["sha256"],
                "productions": len(grammar["rules"]), "grammar_occurrences": count,
                "literal_occurrences": len(literals), "literal_scalar_occurrences": sum(map(len, literals)),
                "native_graph_nodes": len(seen),
            }
    return result


def recover(path, language, *, production=None, ucns_source_root=None):
    """Recover the exact upstream grammar bytes from the atlas alone."""
    if language not in PINS:
        raise ValueError(f"unrecognized grammar language {language!r}")
    with ZipFile(path) as archive:
        name = language + ".json"
        if archive.namelist().count(name) != 1:
            raise ValueError(f"missing or ambiguous atlas member {name}")
        record = json.loads(archive.read(name))
    actual_language, grammar, pin = recover_atlas(record, ucns_source_root=ucns_source_root)
    if actual_language != language or _bytes(pin) != _bytes(PINS[language]):
        raise ValueError("atlas language or pin differs")
    data = _source_bytes(grammar, pin)
    if production is None:
        return data
    if production not in grammar["rules"]:
        raise ValueError(f"unknown production {production!r}")
    return _bytes(grammar["rules"][production]) + b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, default=Path.home() / ".cache" / "uchc-grammar")
    parser.add_argument("--offline", action="store_true")
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("build", "verify", "recover"):
        command = actions.add_parser(action)
        command.add_argument("archive", type=Path)
        if action == "recover":
            command.add_argument("--language", choices=PINS, required=True)
            command.add_argument("--production")
    args = parser.parse_args()
    try:
        if args.action == "recover":
            sys.stdout.buffer.write(recover(args.archive, args.language, production=args.production))
            return 0
        operation = build if args.action == "build" else verify
        print(json.dumps(operation(args.archive, args.cache_dir, offline=args.offline), indent=2))
    except (BadZipFile, ValueError, OSError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
# ratios: loc_comments=113:10 imports_exports=11:4 calls_definitions=60:7
