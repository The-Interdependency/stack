"""Independent process obligations for the complete, hash-pinned rule scorer.

Set RULE_SCORER_SOURCE to the qualification's pinned skill-lib checkout. Only
that reviewed script and the fixed edits below enter the native subprocess.
Run with unittest discovery alongside the literal program-boundary tests.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from research.edcm.python_contracts.profile import Unsupported
from research.edcm.python_contracts.program_runtime import ProcessEnvironment
from research.edcm.python_contracts.program_semantics import execute_program


SCRIPT = "action-calibration/scripts/identify_rules.py"
SOURCE_SHA256 = "6a160a7a96a0eb4d94b366a7de596468b57d05cda5060d1d1cd449f1af18f4da"
EXAMPLE = "action-calibration/examples/rule-identification.json"
EXAMPLE_SHA256 = "723845e81f83a2eb918896ceed02d369699c5290f817ad261d80bf98935fb77d"

# These controls preserve the full module. Each changes one externally visible
# obligation while leaving enough admitted execution to witness that failure.
EDITS = {
    "equivalent": ("candidates = survivors\n", "candidates = survivors + []\n"),
    "wrong_exit": ('{"IDENTIFIED": 0, "FALSIFIED": 1, "UNRESOLVED": 3}',
                   '{"IDENTIFIED": 3, "FALSIFIED": 1, "UNRESOLVED": 3}'),
    "replacement_decode": ('raw.decode("utf-8")', 'raw.decode("utf-8", errors="replace")'),
    "omitted_duplicate_hook": (", object_pairs_hook=_unique_fields", ""),
    "wrong_stream": ("sys.stdout.buffer.write", "sys.stderr.buffer.write"),
    "missing_newline": ('json.dumps(report, indent=2) + "\\n"', 'json.dumps(report, indent=2) + ""'),
}


def _study():
    """A discriminating discovery followed by an independent held-out match."""
    return {"hypotheses": ["A", "B"], "outcomes": ["yes", "no"], "cases": [
        {"id": "discovery", "split": "discovery", "predictions": {"A": "yes", "B": "no"}, "observed": "yes"},
        {"id": "holdout", "split": "validation", "predictions": {"A": "yes", "B": "no"}, "observed": "yes"},
    ]}


def _expected():
    # These obligations are independent of the candidate and CPython result.
    return {
        "status": "IDENTIFIED", "reason": "One discovery candidate matched all held-out observations.",
        "discovery_trace": [{"case": "discovery", "remaining": 1, "eliminated": ["B"]}],
        "discovery_survivors": ["A"], "validation_survivors": ["A"],
        "validation_failures": [], "discovery_observations": 1,
        "discovery_contexts": 1, "discovery_signatures": 1,
        "validation_contexts": 1, "repeat_invariant": True,
    }


def _raw(study):
    return json.dumps(study, ensure_ascii=False).encode("utf-8")


def _source_root():
    configured = os.environ.get("RULE_SCORER_SOURCE")
    if configured:
        return Path(configured)
    workspace = Path(__file__).resolve().parents[4]
    for candidate in (workspace / "producers/rule-scorer", workspace / "skill-lib"):
        if (candidate / SCRIPT).is_file():
            return candidate
    return None


class CompleteScorerProgramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = _source_root()
        if root is None:
            raise unittest.SkipTest("set RULE_SCORER_SOURCE for the fixed complete-program qualification")
        source = (root / SCRIPT).read_bytes()
        example = (root / EXAMPLE).read_bytes()
        if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
            raise AssertionError("scorer source is not the reviewed qualification input")
        if hashlib.sha256(example).hexdigest() != EXAMPLE_SHA256:
            raise AssertionError("scorer example is not the reviewed qualification input")
        cls.source = source.decode("utf-8")
        cls.example = example
        cls.variants = {"original": cls.source}
        for name, (before, after) in EDITS.items():
            if cls.source.count(before) != 1:
                raise AssertionError(f"ambiguous fixed process control: {name}")
            cls.variants[name] = cls.source.replace(before, after)
        cls.allowed_native = {hashlib.sha256(s.encode()).hexdigest() for s in cls.variants.values()}

    def interpreted(self, raw=b"", *, args=("-",), files=None, variant="original"):
        return execute_program(self.variants[variant], ProcessEnvironment(
            argv=("scorer.py", *args), stdin=raw, files={} if files is None else files))

    def native(self, raw=b"", *, args=("-",), files=None, variant="original", ascii_streams=False):
        source = self.variants[variant].encode("utf-8")
        self.assertIn(hashlib.sha256(source).hexdigest(), self.allowed_native)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "scorer.py").write_bytes(source)
            for name, data in ({} if files is None else files).items():
                # These file names and payloads are fixed test inputs only.
                self.assertEqual(Path(name).name, name)
                (root / name).write_bytes(data)
            flags = ["-S", "-B"] if ascii_streams else ["-I", "-X", "utf8=1", "-S", "-B"]
            environment = {"PATH": os.environ.get("PATH", ""), "LC_ALL": "C"}
            if ascii_streams:
                environment["PYTHONIOENCODING"] = "ascii:strict"
            run = subprocess.run([sys.executable, *flags, "scorer.py", *args],
                                 cwd=root, input=raw, capture_output=True, check=False,
                                 env=environment)
        return run.returncode, run.stdout, run.stderr

    def assert_process(self, actual, code, stdout, stderr):
        self.assertIs(type(actual["exit_code"]), int)
        self.assertIs(type(actual["stdout"]), bytes)
        self.assertIs(type(actual["stderr"]), bytes)
        self.assertIs(type(actual["termination"]["code"]), int)
        self.assertEqual((actual["exit_code"], actual["stdout"], actual["stderr"]),
                         (code, stdout, stderr))

    def assert_native(self, raw=b"", **kwargs):
        actual = self.interpreted(raw, **kwargs)
        self.assert_process(actual, *self.native(raw, **kwargs))
        return actual

    def test_full_unchanged_module_has_complete_expected_output_via_file_and_stdin(self):
        raw = _raw(_study())
        wanted = (json.dumps(_expected(), indent=2) + "\n").encode("ascii")
        for args, stdin, files in ((("-",), raw, {}), (("study.json",), b"unused", {"study.json": raw})):
            with self.subTest(args=args):
                actual = self.assert_native(stdin, args=args, files=files)
                self.assert_process(actual, 0, wanted, b"")

    def test_status_routes_and_failure_rows_are_independent_obligations(self):
        for name, study, code, status in (
            ("identified", _study(), 0, "IDENTIFIED"),
            ("falsified", {**_study(), "cases": [*_study()["cases"][:1],
                {**_study()["cases"][1], "observed": "no"}]}, 1, "FALSIFIED"),
            ("unresolved", {**_study(), "cases": _study()["cases"][:1]}, 3, "UNRESOLVED"),
        ):
            with self.subTest(name=name):
                actual = self.assert_native(_raw(study))
                self.assertEqual(actual["exit_code"], code)
                self.assertEqual(actual["stderr"], b"")
                result = json.loads(actual["stdout"])
                self.assertEqual(result["status"], status)
                if name == "falsified":
                    self.assertEqual(result["validation_failures"], [
                        {"case": "holdout", "hypothesis": "A", "predicted": "yes", "observed": "no"}])
                elif name == "unresolved":
                    self.assertEqual(result["validation_contexts"], 0)

    def test_invalid_inputs_exit_two_without_success_output(self):
        nested = _raw(_study()).replace(b'"A": "yes"', b'"A": "no", "A": "yes"', 1)
        for raw, fragment in (
            (b"\xff", b"utf-8"),
            (b"{", b"Expecting property name"),
            (b'{"hypotheses":["A"],"hypotheses":["B"]}', b"duplicate JSON field: hypotheses"),
            (b'{"\\ud800":1,"\\ud800":2}', b"duplicate JSON field: \\ud800"),
            (nested, b"duplicate JSON field: A"),
            (b"null", b"expected a study object"),
        ):
            with self.subTest(raw=raw):
                actual = self.assert_native(raw)
                self.assertEqual(actual["exit_code"], 2)
                self.assertEqual(actual["stdout"], b"")
                self.assertTrue(actual["stderr"].startswith(b"Invalid study: "))
                self.assertIn(fragment, actual["stderr"])
        missing = self.assert_native(args=("missing.json",))
        self.assertEqual(missing["exit_code"], 2)
        self.assertEqual(missing["stdout"], b"")
        self.assertIn(b"missing.json", missing["stderr"])

    def test_argparse_help_and_errors_precede_input_read(self):
        for args, code, stream in ((("--help",), 0, "stdout"), ((), 2, "stderr"),
                                   (("--unknown",), 2, "stderr")):
            with self.subTest(args=args):
                actual = self.assert_native(b"\xff", args=args)
                self.assertEqual(actual["exit_code"], code)
                self.assertIn(b"usage: scorer.py", actual[stream])
                self.assertNotIn(b"Invalid study:", actual["stderr"])

    def test_unicode_transports_through_ascii_output_without_loss(self):
        for escaped in (False, True):
            study = json.loads(_raw(_study()).decode("utf-8").replace('"A"', '"αë"'))
            raw = json.dumps(study, ensure_ascii=escaped).encode("utf-8")
            with self.subTest(escaped=escaped):
                actual = self.assert_native(raw)
                self.assert_process(actual, *self.native(raw, ascii_streams=True))
                self.assertEqual(actual["exit_code"], 0)
                self.assertTrue(actual["stdout"].isascii())
                self.assertEqual(json.loads(actual["stdout"])["discovery_survivors"], ["αë"])

    def test_behavior_preserving_edit_keeps_the_complete_process_outcome(self):
        for raw in (_raw(_study()), b"\xff", b"{}"):
            with self.subTest(raw=raw):
                original = self.interpreted(raw)
                edited = self.assert_native(raw, variant="equivalent")
                self.assert_process(edited, original["exit_code"], original["stdout"], original["stderr"])

    def test_seeded_process_faults_are_executed_and_violate_named_obligations(self):
        valid = _raw(_study())
        invalid_label = valid.replace(b'"A", "B"', b'"A\xff", "B"').replace(b'"A":', b'"A\xff":')
        duplicate = valid.replace(b'"A": "yes"', b'"A": "no", "A": "yes"', 1)
        cases = (
            ("wrong_exit", valid, lambda r: r["exit_code"] == 0),
            ("replacement_decode", invalid_label, lambda r: r["exit_code"] == 2 and not r["stdout"]),
            ("omitted_duplicate_hook", duplicate, lambda r: r["exit_code"] == 2 and not r["stdout"]),
            ("wrong_stream", valid, lambda r: bool(r["stdout"]) and not r["stderr"]),
            ("missing_newline", valid, lambda r: r["stdout"].endswith(b"\n")),
        )
        for variant, raw, obligation in cases:
            with self.subTest(variant=variant):
                baseline = self.interpreted(raw)
                self.assertTrue(obligation(baseline), "control does not protect the declared baseline")
                changed = self.assert_native(raw, variant=variant)
                self.assertFalse(obligation(changed), "planted process defect escaped its independent obligation")

    def test_program_checking_does_not_delegate_target_execution_to_host_python(self):
        with patch("builtins.exec", side_effect=AssertionError("target exec forbidden")), \
                patch("builtins.eval", side_effect=AssertionError("target eval forbidden")), \
                patch("subprocess.run", side_effect=AssertionError("target subprocess forbidden")):
            actual = self.interpreted(_raw(_study()))
        self.assertEqual(actual["exit_code"], 0)
        self.assertEqual(json.loads(actual["stdout"]), _expected())

    def test_legacy_function_admission_still_refuses_the_intact_script(self):
        from research.edcm.python_contracts.semantics import prepare
        with self.assertRaisesRegex(Unsupported, "module may only declare functions"):
            prepare(self.source, "identify")


if __name__ == "__main__":
    unittest.main()
