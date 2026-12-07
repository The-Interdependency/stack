# ratios: loc_comments=79:1 imports_exports=5:1 calls_definitions=30:8
"""Check record declarations, graph-only recovery and by-value module semantics."""
from dataclasses import replace
import json
import unittest

from rust_gonol import native_record as record
from rust_gonol.ordered_ir import close_tree, MAX_INTEGER


class NativeRecordTests(unittest.TestCase):
    base = record.RecordProgram(
        "Reading", (("low", "int"), ("high", "int"), ("enabled", "bool")),
        (("sample", "Reading"), ("probe", "int")), "bool",
        ("bool", "and", ("field", "sample", "enabled"),
         ("cmp", ">=", ("var", "probe"), ("field", "sample", "low"))))

    def test_json_graph_alone_reconstructs_declarations_and_behavior(self):
        receipt = record.semantic_receipt(self.base)
        recovered = record.recover_semantic(json.loads(json.dumps(receipt)))
        self.assertEqual(record.semantic_bytes(recovered), record.semantic_bytes(self.base))
        scope = {}
        exec(record.emit_python(recovered), scope)
        cases = [(0, True, 0, True), (MAX_INTEGER, True, MAX_INTEGER, True),
                 (1, True, 0, False), (0, False, MAX_INTEGER, False)]
        for low, enabled, probe, expected in cases:
            with self.subTest(low=low, enabled=enabled, probe=probe):
                self.assertIs(scope["solve"](scope["Reading"](low, MAX_INTEGER, enabled), probe), expected)

    def test_ordered_field_and_argument_bindings_have_distinct_roots(self):
        variants = (
            self.base, replace(self.base, fields=tuple(reversed(self.base.fields))),
            replace(self.base, args=tuple(reversed(self.base.args))),
            replace(self.base, expression=("cmp", ">=", ("var", "probe"), ("field", "sample", "high"))),
            replace(self.base, expression=("cmp", ">", ("var", "probe"), ("field", "sample", "high"))),
        )
        roots = {record.semantic_receipt(v)["closed_receipt"] for v in variants}
        self.assertEqual(len(roots), len(variants))

    def test_corrupt_tree_digest_or_root_participants_refuse(self):
        receipt = record.semantic_receipt(self.base)
        with self.assertRaises(ValueError):
            record.recover_semantic({**receipt, "tree_sha256": "f" * 64})
        graph = receipt["closed"]["graph"]
        root = next(n for n in graph["nodes"] if n["receipt"] == graph["root"])
        parts = root["construction"]["participants"]
        parts[1], parts[2] = parts[2], parts[1]
        with self.assertRaises(ValueError):
            record.recover_semantic(receipt)

    def test_graph_constructor_refuses_leaves_it_cannot_recover(self):
        for value in (None, -1, MAX_INTEGER + 1, [], {}, 1.5, "\udfff"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                close_tree((record.PROFILE, value), record.PROFILE)

    def test_valid_graph_with_invalid_field_use_refuses(self):
        tree = (record.PROFILE, ("record", "Reading", self.base.fields),
                ("function", "solve", self.base.args, "bool", ("field", "sample", "absent")))
        receipt = close_tree(tree, record.PROFILE)
        with self.assertRaisesRegex(ValueError, "unknown field"):
            record.recover_semantic(receipt)

    def test_scalar_return_and_repeated_record_arguments(self):
        program = replace(self.base, args=(("first", "Reading"), ("second", "Reading")),
                          returns="int", expression=("field", "second", "high"))
        recovered = record.recover_semantic(record.semantic_receipt(program))
        scope = {}
        exec(record.emit_python(recovered), scope)
        self.assertEqual(scope["solve"](scope["Reading"](1, 2, True),
                                        scope["Reading"](3, MAX_INTEGER, True)), MAX_INTEGER)

    def test_type_binding_and_operation_refusals(self):
        bad = (
            {"record_name": "Self"}, {"record_name": "None"},
            {"fields": (("mro", "int"),)}, {"fields": (("switch", "int"),)},
            {"args": (("this", "Reading"),)},
            {"fields": (("low", "int"), ("low", "bool"))},
            {"fields": (("children", "Reading"),)}, {"args": (("probe", "int"),)},
            {"args": (("sample", "Reading"), ("sample", "int"))},
            {"returns": "Reading"}, {"expression": ("var", "sample")},
            {"expression": ("field", "probe", "low")}, {"expression": ("var", "missing")},
            {"expression": ("not", ("var", "probe"))},
            {"expression": ("cmp", "==", ("field", "sample", "enabled"), ("literal", 1))},
            {"expression": ("cmp", "<", ("literal", True), ("literal", False))},
            {"expression": ("literal", MAX_INTEGER + 1)}, {"expression": ("literal", -1)},
            {"expression": ("literal", 3.5)}, {"expression": ("call", "other", ())},
            {"expression": ("bool", "xor", ("literal", True), ("literal", True))},
        )
        for change in bad:
            with self.subTest(change=change), self.assertRaises(ValueError):
                record.validate(replace(self.base, **change))
# ratios: loc_comments=79:1 imports_exports=5:1 calls_definitions=30:8
