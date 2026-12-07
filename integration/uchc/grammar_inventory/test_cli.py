# ratios: loc_comments=60:1 imports_exports=12:1 calls_definitions=32:5
"""Regression tests for public queries and source offsets."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import __main__ as cli


class QueryTests(unittest.TestCase):
    def test_lookup_distinguishes_reserved_declaration_and_introducer(self):
        grammar = {"name": "python", "rules": {"function": {"type": "STRING", "value": "def"}},
                   "reserved": {"global": [{"type": "STRING", "value": "def"}]}}
        args = argparse.Namespace(language="python", literal="def", production=None, pattern=None, symbol=None)
        with redirect_stdout(StringIO()) as output:
            cli.lookup(args, grammar)
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in rows], ["python/rules/function", "python/reserved/global/0"])

    def test_export_preserves_previous_file_on_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp, "all.jsonl.gz")
            dest.write_bytes(b"prior complete index")
            args = argparse.Namespace(output=dest, cache_dir=tmp, offline=True)
            with self.assertRaisesRegex(ValueError, "missing offline"):
                cli.export_index(args)
            self.assertEqual(dest.read_bytes(), b"prior complete index")
            self.assertEqual(list(Path(tmp).iterdir()), [dest])

    def test_zero_width_native_root_cannot_cover_typed_space(self):
        class EmptyRoot:
            start_byte = end_byte = 1
            child_count = 0

            def descendant_for_byte_range(self, start, end):
                return self

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp, "empty.py")
            source.write_bytes(b" ")
            args = argparse.Namespace(language="python", source=source, offset=0, cache_dir=tmp, offline=True)
            tree = argparse.Namespace(root_node=EmptyRoot())
            with patch(__package__ + ".witnesses.parse_source", return_value=tree):
                with self.assertRaisesRegex(ValueError, "between concrete tokens"):
                    cli.inspect_source(args, {})

    def test_occurrence_replay_rejects_string_key_impersonating_array_index(self):
        from .geometry import GrammarGeometry
        from .sources import PINS
        literal = {"type": "STRING", "value": "def"}
        grammar = {"name": "python", "rules": {"declaration": {"type": "SEQ", "members": [literal]}}}
        import uchc_halving
        geometry = GrammarGeometry("python", grammar, PINS["python"])
        address = geometry.rules_address
        for step in ("declaration", "members", "0"):
            address = geometry.builder.step(address, step)
        record = uchc_halving.closed_record(geometry.builder.encode(literal, address))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "wrong.json")
            path.write_text(json.dumps(record))
            args = argparse.Namespace(command="replay", language="python", cache_dir=tmp, offline=True,
                                      kind="occurrence", record=path)
            with patch.object(cli, "load_grammar", return_value=grammar):
                with self.assertRaisesRegex(ValueError, "pinned occurrence"):
                    cli.run(args)
# ratios: loc_comments=60:1 imports_exports=12:1 calls_definitions=32:5
