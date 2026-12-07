# ratios: loc_comments=80:1 imports_exports=9:1 calls_definitions=36:9
"""Regression tests for source integrity and the qualification comparator."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import sources
from .inventory import entries, recover
from .qualification import QualificationError, verify_defects, verify_inventory
from .sources import PINS, SourceError, load_grammar


GRAMMAR = {
    "name": "sample",
    "rules": {
        "text": {
            "type": "SEQ",
            "members": [
                {"type": "STRING", "value": "="},
                {"type": "FIELD", "name": "left", "content": {"type": "SYMBOL", "name": "word"}},
                {"type": "FIELD", "name": "right", "content": {"type": "SYMBOL", "name": "word"}},
            ],
        },
        "word": {"type": "PATTERN", "value": "[a-z]+"},
    },
    "extras": [],
    "externals": [],
}


class InventoryTests(unittest.TestCase):
    def test_replay_uses_operand_positions_even_when_records_arrive_in_reverse(self):
        rows = list(entries("sample", GRAMMAR))
        result = verify_inventory("sample", GRAMMAR, list(reversed(rows)))
        self.assertEqual(result["entry_rule"], "text")
        self.assertEqual(result["grammar_operators"], 7)
        self.assertEqual(result["operators_by_kind"]["SYMBOL"], 2)

    def test_valid_mutant_grammars_fail_against_original(self):
        rows = list(entries("sample", GRAMMAR))
        detections = verify_defects("sample", GRAMMAR, rows)
        self.assertEqual(
            {d["defect"] for d in detections},
            {"renamed_field", "changed_spelling", "swapped_fields", "substituted_language"},
        )

    def test_lost_production_order_fails_even_if_json_objects_compare_equal(self):
        changed = {**GRAMMAR, "rules": dict(reversed(GRAMMAR["rules"].items()))}
        self.assertEqual(changed, GRAMMAR)
        with self.assertRaisesRegex(QualificationError, "rule order"):
            verify_inventory("sample", GRAMMAR, list(entries("sample", changed)))

    def test_dangling_and_duplicate_records_fail(self):
        rows = list(entries("sample", GRAMMAR))
        for broken in (rows[:-1], [*rows, rows[-1]]):
            with self.subTest(length=len(broken)), self.assertRaises(ValueError):
                recover("sample", broken)

    def test_new_grammar_operators_are_visible_refusals(self):
        unknown = deepcopy(GRAMMAR)
        unknown["rules"]["word"]["type"] = "FUTURE_OPERATOR"
        with self.assertRaises(ValueError):
            list(entries("sample", unknown))

    def test_corrupt_cached_grammar_is_refused_before_download(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / f"java-{PINS['java']['commit']}" / "grammar.json"
            path.parent.mkdir()
            path.write_bytes(b"{}")
            with patch.object(sources, "urlopen") as fetch:
                with self.assertRaisesRegex(SourceError, "SHA-256"):
                    load_grammar("java", temp)
                fetch.assert_not_called()

    def test_typescript_nested_reader_sources_are_digest_checked(self):
        pin = PINS["typescript"]
        with TemporaryDirectory() as temp:
            snapshot = Path(temp) / f"typescript-{pin['commit']}"
            for relative in ("typescript/src/parser.c", "typescript/src/scanner.c",
                             "common/scanner.h", "typescript/src/tree_sitter/parser.h"):
                cached = snapshot / relative
                cached.parent.mkdir(parents=True, exist_ok=True)
                cached.write_bytes(b"modified source")
                with self.subTest(path=relative), self.assertRaisesRegex(SourceError, "SHA-256"):
                    sources.load_artifact("typescript", temp, relative, offline=True)

    def test_missing_offline_source_cannot_qualify(self):
        with TemporaryDirectory() as temp:
            with self.assertRaisesRegex(SourceError, "missing offline"):
                load_grammar("java", temp, offline=True)


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=80:1 imports_exports=9:1 calls_definitions=36:9
