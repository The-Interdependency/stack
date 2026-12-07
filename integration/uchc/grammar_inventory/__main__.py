# ratios: loc_comments=223:3 imports_exports=18:10 calls_definitions=122:11
"""Query a pinned grammar, inspect source, or close and replay a functional unit."""

import argparse
import gzip
import json
import os
import sys
import tempfile
from pathlib import Path

from .sources import PINS, load_grammar


def emit(value, stream=None):
    print(json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False),
          file=stream or sys.stdout)


def codepoint(value):
    import re
    if not re.fullmatch(r"U\+[0-9A-Fa-f]{4,6}", value):
        raise argparse.ArgumentTypeError("expected U+ followed by four to six hex digits")
    ordinal = int(value[2:], 16)
    if ordinal > 0x10FFFF or 0xD800 <= ordinal <= 0xDFFF:
        raise argparse.ArgumentTypeError("expected a Unicode scalar")
    return chr(ordinal)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path,
                        default=Path.home() / ".cache" / "uchc-grammar")
    parser.add_argument("--offline", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("pins", help="show exact upstream inputs")

    def language_command(name, help_text, *, choices=PINS):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("language", choices=choices)
        return sub

    lookup = language_command("lookup", "find exact grammar spellings, patterns and symbols")
    filters = lookup.add_mutually_exclusive_group(required=True)
    for kind in ("literal", "symbol", "pattern", "production"):
        filters.add_argument("--" + kind)
    inspect = language_command("inspect", "show the parser observation at a UTF-8 byte offset")
    inspect.add_argument("source", type=Path)
    inspect.add_argument("offset", type=int)

    close = language_command("close", "emit the UCHC closure of an entire production or inventory entry")
    unit = close.add_mutually_exclusive_group(required=True)
    unit.add_argument("--production")
    unit.add_argument("--id", help="address of a DSL occurrence inside the complete grammar atlas")
    unit.add_argument("--row", help="inventory row, including metadata or declarations")
    replay = language_command("replay", "recover a closure and compare with its pinned grammar")
    replay.add_argument("kind", choices=("production", "occurrence", "entry"))
    replay.add_argument("record", type=Path)
    source_unit = language_command("bind-source", "close an exact source span in its observed grammar context")
    source_unit.add_argument("source", type=Path)
    source_unit.add_argument("start", type=int, help="inclusive UTF-8 byte offset")
    source_unit.add_argument("end", type=int, help="exclusive UTF-8 byte offset")
    source_replay = language_command("replay-source", "check a recovered source unit against original bytes")
    source_replay.add_argument("source", type=Path)
    source_replay.add_argument("record", type=Path)
    bind = language_command("bind-example", "close a recorded source occurrence at its witnessed role")
    bind.add_argument("index", type=int, help="zero-based role index in the language's qualified examples")
    bound = language_command("replay-example", "verify an occurrence against its source and grammar")
    bound.add_argument("record", type=Path)
    glyph = language_command("glyph", "look up a scalar in the language's pre-input inventory", choices=None)
    scalar = glyph.add_mutually_exclusive_group(required=True)
    scalar.add_argument("character", nargs="?")
    scalar.add_argument("--codepoint", type=codepoint, help="Unicode scalar, such as U+0000")
    page = language_command("page", "record an ordered sequence of keystrokes", choices=None)
    page.add_argument("text")
    export = commands.add_parser("export", help="export the complete pinned-language index as gzipped JSON Lines")
    export.add_argument("output", type=Path)
    return parser.parse_args()


def records(language, grammar):
    from .inventory import entries
    return entries(language, grammar)


def lookup(args, grammar):
    if args.production is not None and args.production not in grammar["rules"]:
        raise ValueError("unknown production: " + args.production)
    selectors = (("STRING", "value", args.literal), ("PATTERN", "value", args.pattern),
                 ("SYMBOL", "name", args.symbol))
    count = 0
    for row in records(args.language, grammar):
        match = any(term is not None and row["kind"] == kind and row["attributes"].get(key) == term
                    for kind, key, term in selectors)
        if match or (args.production is not None and row["production"] == args.production):
            emit(row)
            count += 1
    if not count:
        raise ValueError("no exact inventory entry for this query")


def export_index(args):
    # Publish only a complete index. A failed fetch or refused grammar leaves the prior file intact.
    with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as staged:
        path = Path(staged.name)
    try:
        with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as out:
            for language in sorted(PINS):
                grammar = load_grammar(language, args.cache_dir, offline=args.offline)
                for row in records(language, grammar):
                    out.write((json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii"))
        os.replace(path, args.output)
    finally:
        path.unlink(missing_ok=True)


def inspect_source(args, grammar):
    from .witnesses import parse_source
    source = args.source.read_bytes()
    if not 0 <= args.offset < len(source):
        raise ValueError("offset outside source")
    tree = parse_source(args.language, source, args.cache_dir, offline=args.offline)
    node = tree.root_node.descendant_for_byte_range(args.offset, args.offset + 1)
    leaf = node
    if leaf is None or leaf.child_count or not leaf.start_byte <= args.offset < leaf.end_byte:
        raise ValueError("offset lies between concrete tokens")
    ancestors = []
    while node is not None:
        parent = node.parent
        field = None
        if parent is not None:
            field = next((parent.field_name_for_child(i) for i, child in enumerate(parent.children)
                          if child == node), None)
        ancestors.append({"node": node.type, "start": node.start_byte, "end": node.end_byte, "field": field})
        node = parent
    spelling = source[leaf.start_byte:leaf.end_byte].decode("utf-8")
    # The CST can inline hidden rules and aliases. Return evidence, never guess an expansion.
    nearest = next((item["node"] for item in ancestors[1:] if item["node"] in grammar["rules"]), None)
    ids = [r["id"] for r in records(args.language, grammar)
           if nearest is not None and r["production"] == nearest and (
               (r["kind"] == "STRING" and r["attributes"].get("value") == spelling)
               or (r["kind"] == "SYMBOL" and r["attributes"].get("name") == leaf.type))]
    emit({"language": args.language, "commit": PINS[args.language]["commit"], "spelling": spelling,
          "leaf_to_root": ancestors, "nearest_parent_production": nearest,
          "candidate_entries_in_parent": ids})


def select_entry(language, grammar, identity):
    for record in records(language, grammar):
        if record["id"] == identity:
            return record
    raise ValueError("unknown inventory entry: " + str(identity))


def run(args):
    if args.command == "pins":
        emit(PINS)
        return
    if args.command == "export":
        export_index(args)
        return
    if args.command in ("bind-source", "replay-source"):
        from .source_binding import bind_source, replay_source
        source = args.source.read_bytes()
        if args.command == "bind-source":
            emit(bind_source(args.language, source, args.start, args.end, args.cache_dir, offline=args.offline))
        else:
            record = json.loads(args.record.read_bytes())
            emit(replay_source(args.language, source, record, args.cache_dir, offline=args.offline))
        return
    if args.command == "bind-example":
        from .binding import close_occurrence
        emit(close_occurrence(args.language, args.index, args.cache_dir, offline=args.offline))
        return
    if args.command == "replay-example":
        from .binding import recover_occurrence
        recovered = recover_occurrence(json.loads(args.record.read_bytes()), args.cache_dir, offline=args.offline)
        if recovered["language"] != args.language:
            raise ValueError("recovered source occurrence belongs to a different language")
        emit(recovered)
        return
    if args.command in ("glyph", "page"):
        from uchc_construction import LanguageVoid
        void = LanguageVoid(args.language)
        if args.command == "glyph":
            emit(void.describe(args.character if args.codepoint is None else args.codepoint))
        else:
            emit(void.page(args.text).record())
        return
    language = args.language
    grammar = load_grammar(language, args.cache_dir, offline=args.offline)
    pin = PINS[language]
    if args.command == "lookup":
        lookup(args, grammar)
    elif args.command == "inspect":
        inspect_source(args, grammar)
    elif args.command == "close":
        from .geometry import GrammarGeometry, close_entry, close_production
        if args.id is not None:
            row = select_entry(language, grammar, args.id)
            if row["kind"].startswith("$"):
                raise ValueError("declaration row: use --row for this address")
            emit(GrammarGeometry(language, grammar, pin).close_occurrence(row["path"]))
        elif args.row is not None:
            emit(close_entry(select_entry(language, grammar, args.row), pin))
        elif args.production in grammar["rules"]:
            emit(close_production(language, grammar, args.production, pin))
        else:
            raise ValueError("unknown production: " + args.production)
    elif args.command == "replay":
        from .geometry import (GrammarGeometry, close_entry, recover_entry, recover_occurrence,
                               recover_production)
        record = json.loads(args.record.read_bytes())
        if args.kind == "entry":
            row, actual_pin = recover_entry(record)
            reference = select_entry(language, grammar, row.get("id"))
            recovered = row
            canonical = close_entry(reference, pin)
        elif args.kind == "occurrence":
            from .inventory import entry_id
            actual_language, path, recovered, actual_pin = recover_occurrence(record)
            if actual_language != language:
                raise ValueError("recovered occurrence belongs to a different language")
            row = select_entry(language, grammar, entry_id(language, path))
            if json.dumps(path) != json.dumps(row["path"]) or row["kind"].startswith("$"):
                raise ValueError("recovered path differs from the pinned occurrence")
            canonical = GrammarGeometry(language, grammar, pin).close_occurrence(row["path"])
            reference = grammar
            for step in row["path"]:
                reference = reference[step]
        else:
            actual_language, name, recovered, actual_pin = recover_production(record)
            if actual_language != language or name not in grammar["rules"]:
                raise ValueError("recovered production has a different language or name")
            reference = grammar["rules"][name]
            canonical = GrammarGeometry(language, grammar, pin).close_production(name)
        if record["graph"]["root"] != canonical["graph"]["root"]:
            raise ValueError("recovered root differs from the pinned construction")
        if actual_pin != pin or json.dumps(recovered, sort_keys=True) != json.dumps(reference, sort_keys=True):
            raise ValueError("recovered unit differs from the pinned grammar")
        emit(recovered)


def main():
    try:
        run(parse_args())
    except (ValueError, OSError, ImportError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
# ratios: loc_comments=223:3 imports_exports=18:10 calls_definitions=122:11
