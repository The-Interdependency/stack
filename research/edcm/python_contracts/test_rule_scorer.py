"""A reference disagreement, a missing observation and a refusal have different meanings."""
import gzip
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from research.edcm.python_contracts.rule_cases import Probe
from research.edcm.python_contracts.rule_scorer import _run_probes, core_span
from research.edcm.python_contracts.semantics import Unsupported
from research.edcm.python_contracts.substrate import observations


class Exact:
    def compare(self, a, b):
        same = observations(a) == observations(b)
        return SimpleNamespace(equal=same, similarity=float(same))


class ScorerQualificationTests(unittest.TestCase):
    def test_reference_agreement_can_still_fail_an_independent_field(self):
        source = "def identify(x): return {}\ndef _unique_fields(p): return {}"
        case = Probe("field", None, (0,), fields={"missing": None})
        result = _run_probes(Exact(), source, lambda x: {}, None, [case])["field"]
        self.assertTrue(result["cpython_exact"])
        self.assertEqual(result["standing"], "FAIL")

    def test_whole_hook_obligation_catches_reordering_and_extra_fields(self):
        case = Probe("ordered-fields", None, ([("z", 1), ("a", 2)],), {"z": 1, "a": 2},
                     function="_unique_fields", whole_return=True)
        for incorrect in ({"a": 2, "z": 1}, {"z": 1, "a": 2, "extra": 3}):
            with self.subTest(incorrect=incorrect):
                source = f"def identify(x): return {{}}\ndef _unique_fields(p): return {incorrect!r}"
                row = _run_probes(Exact(), source, None, lambda p: incorrect, [case])[case.name]
                self.assertTrue(row["cpython_exact"])
                self.assertEqual(row["standing"], "FAIL")

    def test_differential_compares_unasserted_return_fields_and_exception_messages(self):
        source = "def identify(x): return {'id': 1, 'extra': True}\ndef _unique_fields(p): return {}"
        case = Probe("extra", None, (0,), fields={"id": 1})
        with self.assertRaisesRegex(ValueError, "differs from CPython"):
            _run_probes(Exact(), source, lambda x: {"id": 1, "extra": 1}, None, [case])
        source = "def identify(x): raise ValueError('first')\ndef _unique_fields(p): return {}"
        def reference(x):
            raise ValueError("second")
        with self.assertRaisesRegex(ValueError, "differs from CPython"):
            _run_probes(Exact(), source, reference, None, [Probe("exception", None, (0,))])

    def test_refusal_cannot_be_scored_as_a_failed_or_passing_obligation(self):
        source = "def identify(x): return {}\ndef _unique_fields(p): return open(p)"
        with self.assertRaises(Unsupported):
            _run_probes(Exact(), source, lambda x: {}, None, [Probe("hidden", None, (0,), {})])

    def test_every_historical_observation_survives_the_new_instrument(self):
        evidence = Path(__file__).resolve().parents[1] / "evidence"
        historical = gzip.decompress((evidence / "python-contract-evaluation-v1.json.gz").read_bytes())
        self.assertEqual(hashlib.sha256(historical).hexdigest(),
                         "f67e0f37b8853a6990c7e108b883f217942f87690156c10f2c9db41d46873c1b")
        current = json.loads(gzip.decompress((evidence / "python-contract-evaluation-v2.json.gz").read_bytes()))
        del current["rule_scorer"]
        current["instrument_sha256"] = json.loads(historical)["instrument_sha256"]
        self.assertEqual((json.dumps(current, indent=2, allow_nan=False) + "\n").encode(), historical)

    def test_projection_rejects_extra_module_statements_between_core_definitions(self):
        source = "\n".join("def " + name + "(): pass" for name in ("_names", "_survivors", "identify", "_unique_fields"))
        self.assertEqual(core_span("import json\n" + source), (source, [2, 5]))
        for broken in (source.replace("def identify", "import json\ndef identify"),
                       source.replace("def identify", "@decorator\ndef identify"), source.replace("_names", "renamed")):
            with self.subTest(source=broken), self.assertRaisesRegex(ValueError, "boundary"):
                core_span(broken)
