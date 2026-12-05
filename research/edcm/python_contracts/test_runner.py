"""Verify the public checking path distinguishes refutations from absent evidence."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from research.edcm.python_contracts.__main__ import main
from research.edcm.python_contracts.runner import _standing


class VerdictTests(unittest.TestCase):
    def test_empty_partial_and_disagreement_standings(self):
        self.assertEqual(_standing([]), "UNRESOLVED")
        self.assertEqual(_standing([{"standing": "PASS"}, {"standing": "UNRESOLVED"}]), "UNRESOLVED")
        self.assertEqual(_standing([{"standing": "UNRESOLVED"}, {"standing": "FAIL"}]), "FAIL")
        self.assertEqual(_standing([{"standing": "EVALUATOR_DIVERGENCE"}]), "EVALUATOR_DIVERGENCE")


@unittest.skipUnless(all(os.environ.get(name.upper() + "_SOURCE_ROOT") for name in ("ucns","uchc","edcm")),
                     "requires the three pinned producers")
class CheckCommandTests(unittest.TestCase):
    def check(self, contract, program):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            owner = root / "owner.py"
            impl = root / "impl.py"
            report = root / "evidence.json"
            owner.write_text(contract, encoding="utf-8")
            impl.write_text(program, encoding="utf-8")
            arguments = ["check", "--contract", str(owner), "--program", str(impl), "--output", str(report)]
            for name in ("uchc", "ucns", "edcm"):
                arguments.extend(["--" + name, os.environ[name.upper() + "_SOURCE_ROOT"]])
            status = main(arguments)
            return status, json.loads(report.read_bytes())

    def test_candidate_cannot_change_its_oracle(self):
        owner = 'def f():\n    """\n    >>> f()\n    True\n    """\n    return True\n'
        status, data = self.check(owner, owner.replace("True", "1"))
        self.assertEqual(status, 1)
        self.assertEqual(data["cases"][0]["expected"]["type"], "bool")
        self.assertEqual(data["cases"][0]["observed"]["type"], "int")
        status, _ = self.check(owner, owner)
        self.assertEqual(status, 0)

    def test_deleted_or_incompatibly_redefined_entry_is_a_counterexample(self):
        owner = 'def f(x):\n    """\n    >>> f(2)\n    2\n    """\n    return x'
        for target, kind in (("def renamed(x): return x", "missing"),
                             ("def f(x, y): return x", "raise")):
            with self.subTest(target=target):
                status, data = self.check(owner, target)
                self.assertEqual(status, 1)
                self.assertEqual(data["cases"][0]["observed"]["kind"], kind)

    def test_check_runs_extended_semantics_and_refuses_an_unsupported_helper(self):
        owner = 'def labels(xs):\n    """\n    >>> labels([" β ", "a", "a"])\n    ["β", "a", "a"]\n    """\n'
        candidate = "def trim(s): return s.strip()\ndef labels(xs): return [trim(s) for s in xs]"
        status, report = self.check(owner, candidate)
        self.assertEqual((status, report["cases"][0]["standing"]), (0, "PASS"))
        status, report = self.check(owner, candidate + "\ndef unused(): return open('file')")
        self.assertEqual((status, report["cases"][0]["standing"]), (2, "UNRESOLVED"))

    def test_partial_owner_coverage_is_visible(self):
        source = 'def f():\n    """\n    >>> f()\n    True\n    """\n    return True\n\ndef g():\n    return 2'
        status, data = self.check(source, source)
        self.assertEqual(status, 2)
        self.assertEqual(data["unwitnessed_public_definitions"], ["g"])
        self.assertEqual(data["cases"][0]["standing"], "PASS")

    def test_one_unrepresentable_case_preserves_other_results(self):
        owner = 'def f(x):\n    """\n    >>> f([])\n    [[], []]\n    >>> f(2)\n    [2, 2]\n    """\n    return [x, x]'
        code, data = self.check(owner, owner)
        self.assertEqual(code, 2)
        self.assertEqual([r["standing"] for r in data["cases"]], ["UNRESOLVED", "PASS"])
