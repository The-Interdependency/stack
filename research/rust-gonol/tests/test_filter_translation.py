# ratios: loc_comments=14:80 imports_exports=3:3 calls_definitions=42:10
"""Behavioral and refusal controls for the two extracted ordered collection operations."""
import textwrap
import unittest

from rust_gonol.filter_translation import python_to_rust, rust_to_python


OWNER = textwrap.dedent('''
    def _survivors(hypotheses, cases):
        return [rule for rule in hypotheses
                if all(row["predictions"][rule] == row["observed"] for row in cases)]

    def identify(study):
        candidates, validation = study
        failures = [{"case": row["id"], "hypothesis": rule,
                     "predicted": row["predictions"][rule], "observed": row["observed"]}
                    for row in validation for rule in candidates
                    if row["predictions"][rule] != row["observed"]]
        return failures
''')

NAMES = ["ζ", "a", "q"]
ROWS = [
    {"id": "later", "predictions": {"a": "up", "q": "down", "ζ": "down"}, "observed": "up"},
    {"id": "earlier", "predictions": {"ζ": "up", "q": "down", "a": "down"}, "observed": "up"},
]


def edited(source, original, replacement):
    if source.count(original) != 1:
        raise AssertionError(f"expected one occurrence of {original!r}")
    return source.replace(original, replacement)


def load_python(rust):
    namespace = {}
    exec(rust_to_python(rust), namespace)
    return namespace["_survivors"], namespace["failures"]


class FilterTranslationTests(unittest.TestCase):
    def test_scoped_binders_empty_all_and_ordered_observations(self):
        survivors, failures = load_python(python_to_rust(OWNER))
        self.assertEqual(survivors(NAMES, []), NAMES)
        self.assertEqual(survivors(NAMES, ROWS), [])
        self.assertEqual(survivors(NAMES, ROWS[1:]), ["ζ"])
        self.assertEqual(failures([], ROWS), [])
        actual = failures(NAMES, ROWS)
        self.assertEqual(actual, [
            {"case": "later", "hypothesis": "ζ", "predicted": "down", "observed": "up"},
            {"case": "later", "hypothesis": "q", "predicted": "down", "observed": "up"},
            {"case": "earlier", "hypothesis": "a", "predicted": "down", "observed": "up"},
            {"case": "earlier", "hypothesis": "q", "predicted": "down", "observed": "up"},
        ])
        self.assertEqual(failures(NAMES, ROWS[:1] * 2), actual[:2] * 2)

    def test_python_edits_change_native_source_and_reverse_behavior(self):
        source = python_to_rust(OWNER)
        mutations = [
            ("if all(", "if any(", ["ζ", "a"], ["ζ", "q", "a", "q"]),
            (" == ", " != ", ["q"], ["ζ", "q", "a", "q"]),
            (" != ", " == ", [], ["a", "ζ"]),
            ("for row in validation for rule in candidates",
             "for rule in candidates for row in validation", [], ["ζ", "a", "q", "q"]),
        ]
        for old, new, kept, failed in mutations:
            with self.subTest(old=old, new=new):
                rust = python_to_rust(edited(OWNER, old, new))
                self.assertNotEqual(rust, source)
                survivors, failures = load_python(rust)
                self.assertEqual(survivors(NAMES, ROWS), kept)
                self.assertEqual([item["hypothesis"] for item in failures(NAMES, ROWS)], failed)

    def test_reverse_reads_operator_from_rust_input(self):
        rust = python_to_rust(OWNER)
        survivors, failures = load_python(edited(rust, "==", "!="))
        self.assertEqual(survivors(NAMES, ROWS), ["q"])
        self.assertEqual(len(failures(NAMES, ROWS)), 4)

    def test_python_refuses_incomplete_ambiguous_or_unsupported_source(self):
        changes = [
            ("if all(", "if sum("),
            ('for row in cases)', 'for row in reversed(cases))'),
            ('row["predictions"][rule] ==', 'row["predictions"][outsider] =='),
            ("def _survivors", "@decorator\ndef _survivors"),
            ("    return [rule", "    observe()\n    return [rule"),
            ('"predicted": row["predictions"][rule]', '"predicted": transform(rule)'),
            ("for row in validation for rule in candidates", "for row in validation for rule in choices"),
            ("return failures", "failures = []\n    return failures"),
        ]
        for old, new in changes:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                python_to_rust(edited(OWNER, old, new))
        for suffix in ("\ndef _survivors(names, cases): return []", "\nall = any",
                       "\n_survivors = lambda names, rows: []",
                       "\nasync def _survivors(names, rows): return []",
                       "\nfrom other import operation as _survivors", "\nfrom other import *"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                python_to_rust(OWNER + suffix)
        for binding in ("cases", "rule"):
            with self.subTest(shadowed=binding), self.assertRaises(ValueError):
                python_to_rust(OWNER.replace(binding, "all"))

    def test_rust_refuses_unconsumed_tokens_and_unsupported_operators(self):
        rust = python_to_rust(OWNER)
        for bad in (rust + "fn extra() {}", rust + "@", edited(rust, "==", ">="),
                    edited(rust, "!=", "== false ||")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rust_to_python(bad)
# ratios: loc_comments=14:80 imports_exports=3:3 calls_definitions=42:10
