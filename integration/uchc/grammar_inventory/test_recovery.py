# ratios: loc_comments=44:3 imports_exports=3:1 calls_definitions=18:6
"""Refuse altered inventory structure independently of the pinned grammar comparison."""
from copy import deepcopy
import unittest

from .inventory import InventoryError, entries, recover


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        # Deliberately exercise JSON Pointer escaping, duplicate literal operands and
        # the grammar's significant start-rule order.
        self.grammar = {
            "name": "fixture",
            "rules": {
                "z": {"type": "SEQ", "members": [
                    {"type": "SYMBOL", "name": "a/~"},
                    {"type": "SYMBOL", "name": "a/~"},
                ]},
                "a/~": {"type": "PREC", "value": 1, "content": {"type": "STRING", "value": "z"}},
            },
        }
        self.rows = list(entries("fixture", self.grammar))

    def test_pointer_escaping_order_and_multiplicity(self):
        self.assertIn("fixture/rules/a~1~0/content", [row["id"] for row in self.rows])
        grammar = recover("fixture", reversed(self.rows))
        self.assertEqual(list(grammar["rules"]), ["z", "a/~"])
        self.assertEqual(grammar, self.grammar)

    def test_repeated_object_operand_refused_before_revisiting_subtree(self):
        root = self.rows[0]
        root["operands"].extend([["rules"], ["rules"]])
        with self.assertRaisesRegex(InventoryError, "multiple incoming operands"):
            recover("fixture", self.rows)

    def test_bool_is_neither_an_ordinal_nor_a_precedence_integer(self):
        for position, key, replacement in (
            (["rules", "z"], "operands", [["members", False], ["members", True]]),
            (["rules", "a/~"], "attributes", {"value": True}),
        ):
            with self.subTest(key=key):
                rows = deepcopy(self.rows)
                next(row for row in rows if row["path"] == position)[key] = replacement
                with self.assertRaises(InventoryError):
                    recover("fixture", rows)

    def test_ignored_attribute_or_orphan_cannot_disappear_during_replay(self):
        rows = deepcopy(self.rows)
        rows[0]["attributes"]["role"] = "injected"
        with self.assertRaises(InventoryError):
            recover("fixture", rows)
        orphan = {**self.rows[-1], "id": "fixture/orphan", "path": ["orphan"]}
        with self.assertRaisesRegex(InventoryError, "unreachable"):
            recover("fixture", [*self.rows, orphan])
# ratios: loc_comments=44:3 imports_exports=3:1 calls_definitions=18:6
