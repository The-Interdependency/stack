"""Check public program evidence without importing target code or external producers.

The fake substrate supplies only deterministic replay/comparison boundaries;
the actual admitted interpreter and process adapter execute each candidate.
"""
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from research.edcm.python_contracts import program_runner as runner
from research.edcm.python_contracts.program_cases import ProgramCase, check_case
from research.edcm.python_contracts.substrate import UnsupportedObservation, observations


class ExactSubstrate:
    def __init__(self):
        self.replays = []

    def replay(self, raw, name, destination):
        self.replays.append((raw, name, destination))
        return SimpleNamespace(raw=raw, source=raw.decode("utf-8"), receipt=hashlib.sha256(raw).hexdigest())

    def compare(self, actual, expected):
        equal = observations(actual) == observations(expected)
        return SimpleNamespace(equal=equal, similarity=float(equal))


def contract(*, output=b"answer\n", code=0, stdin=b"", effects=None):
    return {
        "schema": runner.CONTRACT_SCHEMA, "version": "1.0.0",
        "obligation_source": "owner:independent-output-contract",
        "cases": [{"id": "output", "requirement": "Emit the owner's exact bytes and successful exit.",
            "environment": {"argv": ["program.py"], "stdin_hex": stdin.hex(), "files": {}, "cwd": "/work"},
            "expected": {"exit_code": code, "stdout_hex": output.hex(), "stderr_hex": "",
                         "effects": ["write:stdout", "flush:stdout", "flush:stderr", "exit"] if effects is None else effects}}],
    }


class PublicProgramRunnerTests(unittest.TestCase):
    def check(self, source, declaration=None, engine=None):
        engine = ExactSubstrate() if engine is None else engine
        declaration = contract() if declaration is None else declaration
        raw = declaration if type(declaration) is bytes else json.dumps(declaration).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            program, owner = root / "candidate.py", root / "contract.json"
            program.write_text(source, encoding="utf-8")
            owner.write_bytes(raw)
            return runner.check_program_sources(engine, owner, program, root / "replay")

    def test_public_path_replays_exact_source_and_never_uses_the_native_lane(self):
        engine = ExactSubstrate()
        source = "import sys\nsys.stdout.buffer.write(b'answer\\n')\n"
        with patch.object(runner, "_native", side_effect=AssertionError("native target execution forbidden")), \
                patch("subprocess.run", side_effect=AssertionError("target subprocess forbidden")):
            result = self.check(source, engine=engine)
        self.assertEqual(result["standing"], "PASS")
        self.assertEqual(len(engine.replays), 1)
        self.assertEqual(engine.replays[0][:2], (source.encode(), "candidate.py"))
        self.assertEqual(result["program_sha256"], hashlib.sha256(source.encode()).hexdigest())
        self.assertEqual(result["program_receipt"], result["program_sha256"])
        observed = result["cases"][0]["observed"]
        self.assertEqual(observed["stdout"], {"type": "bytes", "hex": b"answer\n".hex()})

    def test_candidate_cannot_rewrite_its_independent_expected_output(self):
        source = "'''expected output is changed'''\nimport sys\nsys.stdout.buffer.write(b'changed')"
        result = self.check(source)
        self.assertEqual(result["standing"], "FAIL")
        self.assertIn("stdout_hex", result["cases"][0]["failures"])
        self.assertEqual(result["cases"][0]["expected"]["stdout_hex"], b"answer\n".hex())

    def test_contract_field_order_does_not_change_obligation_meaning(self):
        declaration = contract()
        expected = declaration["cases"][0]["expected"]
        declaration["cases"][0]["expected"] = dict(reversed(list(expected.items())))
        result = self.check("import sys\nsys.stdout.buffer.write(b'answer\\n')", declaration)
        self.assertEqual(result["standing"], "PASS")
        # Reordering the effect sequence remains meaningful even though JSON
        # object field order in the enclosing schema is irrelevant.
        declaration["cases"][0]["expected"]["effects"].reverse()
        reordered = self.check("import sys\nsys.stdout.buffer.write(b'answer\\n')", declaration)
        self.assertEqual(reordered["standing"], "FAIL")
        self.assertIn("effects", reordered["cases"][0]["failures"])

    def test_malformed_or_empty_contract_cannot_create_a_vacuous_pass(self):
        variants = []
        bad = contract(); bad["cases"] = []; variants.append(bad)
        bad = contract(); bad["cases"][0]["expected"]["exit_code"] = True; variants.append(bad)
        bad = contract(); bad["cases"][0]["expected"]["stdout_hex"] = "FF"; variants.append(bad)
        bad = contract(); bad["cases"][0]["expected"]["effects"] = []; variants.append(bad)
        bad = contract(); bad["obligation_source"] = " "; variants.append(bad)
        bad = contract(); bad["cases"].append(deepcopy(bad["cases"][0])); variants.append(bad)
        bad = contract(); bad["cases"][0]["environment"]["host_path"] = "/tmp"; variants.append(bad)
        variants.append(b'{"schema":"first","schema":"second"}')
        for declaration in variants:
            engine = ExactSubstrate()
            with self.subTest(declaration=declaration):
                result = self.check("pass", declaration, engine)
                self.assertEqual(result["standing"], "UNRESOLVED")
                self.assertEqual(result["cases"], [])
                self.assertEqual(engine.replays, [])

    def test_untaken_unsupported_operation_remains_unresolved(self):
        source = "import sys\nsys.stdout.buffer.write(b'answer\\n')\nif False:\n    open('outside')"
        result = self.check(source)
        self.assertEqual(result["standing"], "UNRESOLVED")
        self.assertEqual(result["cases"][0]["standing"], "UNRESOLVED")
        self.assertNotIn("observed", result["cases"][0])

    def test_typed_comparison_rejects_bool_masquerading_as_exit_one(self):
        observed = {"exit_code": True, "stdout": b"", "stderr": b"",
                    "termination": {"kind": "exit", "code": True},
                    "effects": [{"kind": "flush", "stream": "stdout"},
                                {"kind": "flush", "stream": "stderr"}, {"kind": "exit", "code": True}],
                    "provenance": {}}
        declaration = contract(output=b"", code=1, effects=["flush:stdout", "flush:stderr", "exit"])
        with patch.object(runner, "execute_program", return_value=observed):
            result = self.check("raise SystemExit(1)", declaration)
        self.assertEqual(result["standing"], "FAIL")
        self.assertTrue(result["cases"][0]["failures"])
        case = ProgramCase("typed-exit", "Exit one using the process integer type.", exit_code=1,
                           effects=("flush:stdout", "flush:stderr", "exit"))
        self.assertTrue(check_case(case, observed))

    def test_high_similarity_cannot_override_an_exact_behavioral_failure(self):
        class Similar(ExactSubstrate):
            def compare(self, actual, expected):
                return SimpleNamespace(equal=False, similarity=1.0)
        result = self.check("import sys\nsys.stdout.buffer.write(b'incorrect')", engine=Similar())
        self.assertEqual(result["standing"], "FAIL")
        self.assertEqual(result["cases"][0]["observation_jaccard"], 1.0)

    def test_a_later_pass_cannot_erase_an_earlier_failure(self):
        declaration = contract(output=b"wrong", stdin=b"first",
                               effects=["read:stdin", "write:stdout", "flush:stdout", "flush:stderr", "exit"])
        second = deepcopy(declaration["cases"][0])
        second["id"] = "later-pass"
        second["environment"]["stdin_hex"] = b"second".hex()
        second["expected"]["stdout_hex"] = b"second".hex()
        declaration["cases"].append(second)
        result = self.check("import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())", declaration)
        self.assertEqual([row["standing"] for row in result["cases"]], ["FAIL", "PASS"])
        self.assertEqual(result["standing"], "FAIL")

    def test_unobservable_comparison_and_broken_harness_do_not_become_product_failures(self):
        class CannotObserve(ExactSubstrate):
            def compare(self, actual, expected):
                raise UnsupportedObservation("observation domain unavailable")
        result = self.check("import sys\nsys.stdout.buffer.write(b'answer\\n')", engine=CannotObserve())
        self.assertEqual(result["standing"], "UNRESOLVED")
        self.assertNotIn("failures", result["cases"][0])
        with patch.object(runner, "execute_program", side_effect=RuntimeError("instrument broken")):
            with self.assertRaisesRegex(RuntimeError, "instrument broken"):
                self.check("pass")

    def test_missing_replay_evidence_prevents_execution(self):
        class BrokenReplay(ExactSubstrate):
            def replay(self, raw, name, destination):
                raise ValueError("construct receipt differs")
        with patch.object(runner, "execute_program", side_effect=AssertionError("unverified source executed")):
            result = self.check("pass", engine=BrokenReplay())
        self.assertEqual(result["standing"], "UNRESOLVED")
        self.assertEqual(result["cases"], [])


class ProgramEvidenceContinuityTests(unittest.TestCase):
    def test_program_extension_preserves_every_historical_v2_observation(self):
        evidence = Path(__file__).resolve().parents[1] / "evidence"
        historical = gzip.decompress((evidence / "python-contract-evaluation-v2.json.gz").read_bytes())
        self.assertEqual(hashlib.sha256(historical).hexdigest(),
                         "4d9605788be1e277f359612268a29d404e8ce0c5ccc7917338a061c162915ed8")
        current = json.loads(gzip.decompress((evidence / "python-contract-evaluation-v3.json.gz").read_bytes()))
        self.assertIn("program_boundary", current)
        del current["program_boundary"]
        current["instrument_sha256"] = json.loads(historical)["instrument_sha256"]
        self.assertEqual((json.dumps(current, indent=2, allow_nan=False) + "\n").encode(), historical)


if __name__ == "__main__":
    unittest.main()
