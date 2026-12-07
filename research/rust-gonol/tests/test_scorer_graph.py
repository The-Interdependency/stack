# ratios: loc_comments=73:4 imports_exports=6:1 calls_definitions=37:7
"""Boundary tests for the detachable UCHC construction of the scalar JSON scorer."""
from hashlib import sha256
import json
import re
import unittest

from rust_gonol import program_translation as scorer
from rust_gonol.ordered_ir import close_tree, recover_tree


class ScorerGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner = (scorer.ROOT / "program.py.template").read_text(encoding="utf-8")
        cls.receipt = scorer.close(cls.owner, source_language="python")

    def test_detached_recovery_reproduces_both_qualified_executables(self):
        evidence = json.loads((scorer.ROOT.parent / "evidence/scorer-program.json").read_text())
        qualified = evidence["translated_sources"]
        receipt = json.loads(json.dumps(self.receipt))
        for language, key in (("rust", "rust_source_sha256"), ("python", "reverse_python_sha256")):
            with self.subTest(language=language):
                source = scorer.emit(receipt, target_language=language)
                self.assertEqual(sha256(source.encode()).hexdigest(), qualified[key])
                rebuilt = scorer.close(source, source_language=language)
                self.assertEqual(receipt["closed_receipt"], rebuilt["closed_receipt"])

    def test_literal_slot_spelling_and_report_operand_survive_geometry(self):
        reason = "{{REPORT}} + {{FILTERS}} = {{REPORT_ORDER}}"
        variant = self.owner.replace("No candidate fits discovery.", reason)
        variant = variant.replace('"discovery_observations": len(all_discovery)',
                                  '"discovery_observations": len(discovery)')
        changed = scorer.close(variant, source_language="python")
        self.assertNotEqual(self.receipt["closed_receipt"], changed["closed_receipt"])
        rust = scorer.emit(changed, target_language="rust")
        self.assertIn(reason, rust)
        self.assertIn('"discovery_observations": discovery.len()', rust)
        recovered = scorer.close(rust, source_language="rust")
        self.assertEqual(changed["closed_receipt"], recovered["closed_receipt"])
        python = scorer.emit(recovered, target_language="python")
        self.assertIn(reason, python)
        self.assertIn("'discovery_observations': len(discovery)", python)

    def test_rust_patterns_resolve_in_the_complete_scorer_module(self):
        source = scorer.emit(self.receipt, target_language="rust")
        def rename(slot, old, new):
            start = source.index("// BEGIN " + slot)
            end = source.index("// END " + slot, start)
            body = re.sub(r"\b" + old + r"\b", new, source[start:end])
            return source[:start] + body + source[end:]

        # The same conflict affects parameters, both closures, the accumulator,
        # both loop variables, and the positional decision parameters.
        for slot, variable, new in (
            ("FILTERS", "output", "REPORT_FIELDS"), ("FILTERS", "candidates", "Unique"),
            ("FILTERS", "name", "UniqueVisitor"), ("FILTERS", "case", "Ordered"),
            ("DECISION", "candidates", "REPORT_FIELDS"), ("DECISION", "validation", "Unique"),
            ("FILTERS", "output", "_"), ("FILTERS", "output", "await"),
            ("DECISION", "remaining", "Err"),
        ):
            with self.subTest(slot=slot, variable=variable, new=new), self.assertRaises(ValueError):
                scorer.rust_to_python(rename(slot, variable, new))

        # Named-field structs and type-only names remain valid pattern bindings.
        for name in ("Case", "String"):
            with self.subTest(name=name):
                model = scorer.read(rename("FILTERS", "output", name), source_language="rust")
                self.assertEqual(model, scorer.recover_semantic(self.receipt))

    def test_legacy_ingress_checks_python_encoding(self):
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            scorer.python_to_rust("# coding: unicode_escape\n" + self.owner)

    def test_native_closure_cannot_authorize_unbound_or_ill_typed_operations(self):
        tree = recover_tree(self.receipt, scorer.PROFILE)
        branches = tree[5][1]
        guard, (status, _) = branches[0]
        for index, part in (
            (1, ("fixed-process", "different owner")),
            (4, ("trace", ("unknown", "==", "name"))),
            (5, ("decision", (((guard[0], guard[1], False), branches[0][1]),) + branches[1:])),
            (5, ("decision", ((guard, (status, 'bad " literal')),) + branches[1:])),
            (6, ("report", (("status", "value", "reason"),) + tree[6][1][1:])),
        ):
            forged = close_tree(tree[:index] + (part,) + tree[index + 1:], scorer.PROFILE)
            with self.subTest(part=part[0]), self.assertRaises(ValueError):
                scorer.emit(forged, target_language="rust")
# ratios: loc_comments=73:4 imports_exports=6:1 calls_definitions=37:7
