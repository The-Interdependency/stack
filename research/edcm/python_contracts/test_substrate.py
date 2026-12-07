"""Regression controls for exact observations and pinned native replay."""
import codecs
import os
from pathlib import Path
import tempfile
import unittest

from research.edcm.python_contracts.substrate import Substrate, UnsupportedObservation, observations


class ObservationsTest(unittest.TestCase):
    def test_different_contract_outcomes_remain_distinguishable(self):
        for left, right in [
            (True, 1), (b"a", "a"), ([1], (1,)), ([], {}), (0.0, -0.0),
            (("raise", "ValueError"), ("return", "ValueError")),
            (["a", "a", "b"], ["a", "b", "b"]),
            ([1, 2], [2, 1]), ({"a": 1, "b": 2}, {"b": 2, "a": 1}),
            ("ë", "e\u0308"), ({True: "x"}, {1: "x"}),
        ]:
            with self.subTest(left=left, right=right):
                self.assertNotEqual(set(observations(left)), set(observations(right)))

    def test_an_empty_value_is_observed(self):
        self.assertTrue(observations([]))
        self.assertEqual(observations([{"x": []}]), observations([{"x": []}]))

    def test_cycles_aliases_and_unknown_values_refuse(self):
        cycle = []
        cycle.append(cycle)
        shared = [1]
        for value in (cycle, [shared, shared], object(), {1, 2}):
            with self.subTest(value=type(value).__name__), self.assertRaises(UnsupportedObservation):
                observations(value)

    def test_refusal_requires_no_user_defined_type_comparison(self):
        class EqualAnything(type):
            def __eq__(self, other):
                raise AssertionError("comparison invoked unadmitted type")
        class Unexpected(metaclass=EqualAnything):
            pass

        with self.assertRaises(UnsupportedObservation):
            observations(Unexpected())

    def test_excessive_observations_refuse_explicitly(self):
        value = 1
        for _ in range(100):
            value = (value,)
        for item in (value, [1] * 3000):
            with self.assertRaises(UnsupportedObservation):
                observations(item)


class ProducerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        variables = ("UCHC_SOURCE_ROOT", "UCNS_SOURCE_ROOT", "EDCM_SOURCE_ROOT")
        if not all(os.environ.get(name) for name in variables):
            raise unittest.SkipTest("native replay controls require " + ", ".join(variables))
        cls.substrate = Substrate(*(Path(os.environ[name]) for name in variables))

    def test_native_uchc_glyphs_and_retained_bytes_replay_both_source_encodings(self):
        for raw, decoded in [
            (b"# coding: latin-1\r\nvalue = '\xeb'\r\n", "# coding: latin-1\r\nvalue = 'ë'\r\n"),
            (codecs.BOM_UTF8 + "value = '🐍e\u0308'\r\n".encode(), "value = '🐍e\u0308'\r\n"),
        ]:
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as tmp:
                result = self.substrate.replay(raw, "fixture.py", Path(tmp) / "construct")
                second = self.substrate.replay(raw, "fixture.py", Path(tmp) / "replay")
                self.assertEqual((raw, decoded), (result.raw, result.source))
                self.assertEqual(result.receipt, second.receipt)

    def test_bad_source_encoding_refuses(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            self.substrate.replay(b"# coding: ascii\nx = '\xff'", "bad.py", Path(tmp) / "construct")

    def test_similar_observations_can_fail_the_exact_contract(self):
        expected = ("return", [1, 1, 2])
        comparison = self.substrate.compare(("return", [1, 2, 1]), expected)
        self.assertFalse(comparison.equal)
        self.assertGreater(comparison.similarity, 0.0)
        self.assertLess(comparison.similarity, 1.0)
        same = self.substrate.compare(expected, expected)
        self.assertTrue(same.equal)
        self.assertEqual(same.similarity, 1.0)
