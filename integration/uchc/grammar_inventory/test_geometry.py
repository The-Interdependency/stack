# ratios: loc_comments=129:1 imports_exports=6:1 calls_definitions=69:13
"""Check contextual identity with identical spellings and valid native mutants."""
from copy import deepcopy
import unittest

import uchc_halving as h

from .geometry import (
    BEARING, GrammarGeometry, binding_occurrences, close_binding, recover_atlas,
    recover_binding, recover_occurrence, recover_production,
)
from .inventory import operator_entry
from uchc_construction import LanguageVoid, spelling_slots


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.pin = {"commit": "python"}
        self.literal = {"type": "STRING", "value": "def"}
        self.grammar = {
            "name": "python",
            "rules": {
                "declaration": {"type": "SEQ", "members": [self.literal, self.literal]},
                "label": self.literal,
            },
            "externals": [],
        }
        self.geometry = GrammarGeometry("python", self.grammar, self.pin)

    def test_every_identical_lexeme_has_its_own_recoverable_native_occurrence(self):
        atlas = self.geometry.close_atlas()
        self.assertEqual(recover_atlas(atlas), ("python", self.grammar, self.pin))
        all_nodes = {node["receipt"] for node in atlas["graph"]["nodes"]}
        identities = set()
        for path in (["rules", "declaration", "members", 0], ["rules", "declaration", "members", 1],
                     ["rules", "label"]):
            record = self.geometry.close_occurrence(path)
            self.assertEqual(recover_occurrence(record), ("python", path, self.literal, self.pin))
            identity = record["graph"]["root"]
            self.assertIn(identity, all_nodes)
            identities.add(identity)
            self.assertTrue(any(node["construction"]["identity"] == "def" for node in record["graph"]["nodes"]))
        self.assertEqual(len(identities), 3)

    def test_valid_native_graph_with_wrong_production_header_cannot_change_role(self):
        root = h.replay_closed(self.geometry.close_production("declaration"))
        operands = [p.interior for p in root.participants]
        operands[3] = h.construct_text("label", source=root.source)
        changed = h.construct_sequence(tuple(operands), source=root.source, bearing=BEARING)
        packet = h.closed_record(changed)
        self.assertEqual(h.replay_closed(packet).receipt, changed.receipt)
        with self.assertRaisesRegex(ValueError, "misplaced occurrence"):
            recover_production(packet)

    def test_native_input_with_unhashable_root_is_a_reportable_refusal(self):
        record = self.geometry.close_production("label")
        record["graph"]["root"] = []
        with self.assertRaisesRegex(ValueError, "malformed native graph"):
            recover_production(record)

    def test_binding_attaches_the_exact_occurrences_and_detects_a_valid_swap(self):
        paths = [["rules", "declaration", "members", n] for n in (0, 1)]
        rows = [operator_entry("python", path, self.literal) for path in paths]
        binding = {"grammar_entries": rows, "source": "def def", "observation": {"bytes": [0, 3]}}
        packet = close_binding("python", binding, self.pin, grammar=self.grammar, occurrence_paths=paths)
        self.assertEqual(recover_binding(packet), ("python", binding, self.pin))
        attached = binding_occurrences(packet)
        for item, path in zip(attached, paths):
            direct = self.geometry.close_occurrence(path)
            self.assertEqual(item, {"id": direct["graph"]["root"], "path": path, "body": self.literal})

        root = h.replay_closed(packet)
        parts = [part.interior for part in root.participants]
        parts[-1], parts[-2] = parts[-2], parts[-1]
        mutant = h.closed_record(h.construct_sequence(tuple(parts), source=root.source, bearing=BEARING))
        with self.assertRaisesRegex(ValueError, "differs from the reading"):
            recover_binding(mutant)

    def test_changed_child_in_a_valid_composite_conflicts_with_the_pinned_native_root(self):
        path = ["rules", "declaration"]
        row = operator_entry("python", path, self.grammar["rules"]["declaration"])
        altered = deepcopy(self.grammar)
        altered["rules"]["declaration"]["members"][1] = {"type": "STRING", "value": "fn"}
        reading = {"grammar_entries": [row], "source": "def def", "observation": {"bytes": [0, 3]}}
        record = close_binding("python", reading, self.pin, grammar=altered, occurrence_paths=[path])
        self.assertEqual(recover_binding(record, grammar=altered), ("python", reading, self.pin))
        with self.assertRaisesRegex(ValueError, "pinned grammar geometry"):
            recover_binding(record, grammar=self.grammar)

    def test_unknown_grammar_operation_refuses_before_geometry(self):
        grammar = deepcopy(self.grammar)
        grammar["rules"]["label"] = {"type": "UNSUPPORTED_CONSTRUCT"}
        with self.assertRaisesRegex(ValueError, "unsupported grammar operator"):
            GrammarGeometry("python", grammar, self.pin)

    def test_literal_and_observed_source_reference_the_same_ordered_void_slots(self):
        path = ["rules", "label"]
        literal = self.geometry.close_occurrence(path)
        root = h.replay_closed(literal)
        frame = root.participants[3].interior
        slots = frame.participants[1].interior
        void = LanguageVoid("python")
        self.assertEqual([part.interior.receipt for part in slots.participants],
                         [void[char].identity.receipt for char in "def"])
        reading = {"grammar_entries": [operator_entry("python", path, self.literal)],
                   "source_parts": "π: def", "span": [4, 7], "spelling_parts": "def"}
        bound = close_binding("python", reading, self.pin, grammar=self.grammar, occurrence_paths=[path])
        copy = h.replay_closed(bound)
        self.assertIs(copy.participants[4].interior, copy.participants[5].interior.participants[3].interior)
        self.assertEqual(copy.participants[4].interior.receipt, frame.receipt)
        self.assertEqual(recover_binding(bound)[1], reading)

    def test_wrong_language_or_order_in_a_native_literal_refuses_geometrically(self):
        root = h.replay_closed(self.geometry.close_occurrence(["rules", "label"]))
        for language, value, reason in (("rust", "def", "FOREIGN_LANGUAGE_SLOT"),
                                        ("python", "fed", "ordered language slots differ")):
            with self.subTest(language=language, value=value):
                parts = [part.interior for part in root.participants]
                parts[3] = self.geometry.builder.frame("spelling", spelling_slots(language, value))
                mutant = h.closed_record(h.construct_sequence(tuple(parts), source=root.source, bearing=BEARING))
                with self.assertRaisesRegex(ValueError, reason):
                    recover_occurrence(mutant)

    def test_an_empty_literal_has_no_slot_and_a_pattern_declares_no_fixed_spelling(self):
        for operator, value, arity in (("STRING", "", 4), ("PATTERN", "[df]+", 3)):
            with self.subTest(operator=operator):
                body = {"type": operator, "value": value}
                grammar = {"name": "python", "rules": {"slot": body}}
                geometry = GrammarGeometry("python", grammar, self.pin)
                record = geometry.close_occurrence(["rules", "slot"])
                root = h.replay_closed(record)
                self.assertEqual(len(root.participants), arity)
                if operator == "STRING":
                    self.assertEqual(len(root.participants[3].interior.participants), 1)
                self.assertEqual(recover_occurrence(record), ("python", ["rules", "slot"], body, self.pin))

    def test_named_precedence_is_a_grammar_label(self):
        grammar = {**self.grammar, "precedences": [[{"type": "STRING", "value": "call"}]]}
        builder = GrammarGeometry("python", grammar, self.pin)
        record = builder.close_occurrence(["precedences", 0, 0])
        self.assertEqual(len(h.replay_closed(record).participants), 3)
        self.assertEqual(recover_atlas(builder.close_atlas())[1], grammar)

    def test_array_addresses_do_not_coerce_booleans_or_negative_indices(self):
        for step in (False, -1, "0"):
            with self.subTest(step=step), self.assertRaisesRegex(ValueError, "unknown array slot"):
                self.geometry.close_occurrence(["rules", "declaration", "members", step])
# ratios: loc_comments=129:1 imports_exports=6:1 calls_definitions=69:13
