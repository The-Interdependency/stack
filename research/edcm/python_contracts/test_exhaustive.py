import unittest
from pathlib import Path

from research.edcm.python_contracts.exhaustive import OUTSIDE, VARIANTS, exhaust_octets, _measure
from research.edcm.python_contracts.substrate import Comparison, observations


class _Exact:
    def compare(self, left, right):
        equal = observations(left) == observations(right)
        return Comparison(equal, float(equal))


class ExhaustiveControls(unittest.TestCase):
    def test_missing_or_replaced_variant_cannot_reduce_the_domain(self):
        for labels in (VARIANTS[:-1], ("original", "refactor", "other")):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                exhaust_octets(_Exact(), dict.fromkeys(labels, ""))

    def test_unchanged_implementation_cannot_stand_in_for_an_endian_mutant(self):
        source = (Path(__file__).with_name("fixtures") / "byte_order.py").read_text(encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, r"unexpected qualification verdict: mutant \(0, 1\)"):
            _measure(_Exact(), "mutant", source)

    def test_invalid_controls_cover_both_sides_of_each_parameter_boundary(self):
        self.assertEqual(len(set(OUTSIDE)), len(OUTSIDE))
        for axis in (0, 1):
            for outside in (-1, 256):
                with self.subTest(axis=axis, outside=outside):
                    self.assertEqual({p[1-axis] for p in OUTSIDE if p[axis] == outside
                                      and 0 <= p[1-axis] <= 255}, {0, 255})
