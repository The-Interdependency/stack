# ratios: loc_comments=106:2 imports_exports=14:2 calls_definitions=69:10
"""Independent qualification obligations and process observation controls."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

# Qualifier is a Stack-local research entry point, not a runtime dependency.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qualify_program import (FIELDS, STATUS, agrees, digest, golden_studies,
                             invalid_studies, observe, out_of_profile_studies,
                             rejected, replace_once, wire)


class ProgramQualificationTests(unittest.TestCase):
    def test_complete_independent_reports_cover_all_six_decisions(self):
        studies = list(golden_studies())
        self.assertEqual(len({name for name, _, _ in studies}), len(studies))
        self.assertEqual(len({(r["status"], r["reason"]) for _, _, r in studies}), 6)
        for _, data, report in studies:
            self.assertEqual(tuple(report), FIELDS)
            self.assertIn(report["status"], STATUS)
            self.assertEqual(json.loads(wire(data)), data)

    def test_observation_comparison_preserves_key_order_array_order_and_types(self):
        model = {"case": "first", "remaining": 2, "eliminated": ["a", "b"]}
        reordered = {"remaining": 2, "case": "first", "eliminated": ["a", "b"]}
        self.assertEqual(model, reordered)
        self.assertFalse(agrees(model, reordered))
        self.assertNotEqual(digest(model), digest(reordered))
        self.assertFalse(agrees(model, dict(model, eliminated=["b", "a"])))
        self.assertFalse(agrees({"value": True}, {"value": 1}))

    def test_invalid_obligation_and_refusal_inventories(self):
        invalid = list(invalid_studies())
        self.assertEqual(len({name for name, _, _ in invalid}), len(invalid))
        self.assertGreaterEqual(len(invalid), 20)
        self.assertEqual(len(list(out_of_profile_studies())), 6)
        observation = {"exit": 2, "report": None, "stderr": "Invalid study: invalid\n"}
        self.assertTrue(rejected(observation, "invalid"))
        self.assertFalse(rejected(observation, "other"))
        self.assertFalse(rejected(dict(observation, exit=1), "invalid"))
        self.assertFalse(rejected(dict(observation, report={}), "invalid"))

    def test_process_observer_checks_exit_status_and_effects(self):
        report = list(golden_studies())[0][2]
        output = json.dumps(report, indent=2)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            def command(code):
                return [sys.executable, "-I", "-c", code]
            result = observe(command(f"print({output!r}); raise SystemExit(1)"), path, b"")
            self.assertEqual(result, {"exit": 1, "report": report, "stderr": ""})
            with self.assertRaises(ValueError):
                observe(command(f"print({output!r})"), path, b"")
            with self.assertRaises(ValueError):
                observe(command("raise SystemExit(2)"), path, b"")
            with self.assertRaises(ValueError):
                observe(command("import sys; print('error', file=sys.stderr)"), path, b"")
        self.assertEqual(replace_once("only one", "one", "two"), "only two")
        for text in ("zero", "one one"):
            with self.assertRaises(ValueError):
                replace_once(text, "one", "two")


class ProgramTranslationTests(unittest.TestCase):
    def setUp(self):
        from rust_gonol.program_translation import OWNER_SHA256, ROOT
        from hashlib import sha256
        self.source = (ROOT / "program.py.template").read_bytes()
        self.assertEqual(sha256(self.source).hexdigest(), OWNER_SHA256)
        self.source = self.source.decode("utf-8")

    def test_complete_roundtrip_and_slot_edits(self):
        from rust_gonol.program_translation import python_to_rust, rust_to_python
        from qualify_program import PYTHON_EDITS, RUST_EDITS
        rust = python_to_rust(self.source)
        reverse = rust_to_python(rust)
        self.assertEqual(python_to_rust(reverse), rust)
        for slot, change in PYTHON_EDITS.items():
            with self.subTest(slot=slot):
                altered_rust = replace_once(rust, *RUST_EDITS[slot])
                self.assertEqual(python_to_rust(replace_once(self.source, *change)), altered_rust)
                self.assertEqual(python_to_rust(rust_to_python(altered_rust)), altered_rust)

    def test_admission_and_fixed_report_edits_refuse(self):
        from rust_gonol.program_translation import python_to_rust, rust_to_python
        rust = python_to_rust(self.source)
        for translate, content in ((python_to_rust, self.source), (rust_to_python, rust)):
            for old, new in (("at least one discovery case is required", "rewritten admission"),
                             ('"discovery_observations":', '"lost_observations":')):
                with self.subTest(source=translate.__name__, field=old):
                    modified = replace_once(content, old, new)
                    with self.assertRaisesRegex(ValueError, "source differs outside admitted slots"):
                        translate(modified)
        with self.assertRaises(ValueError):
            rust_to_python(rust + "\nfn extra() {}")

    def test_cli_writes_fresh_outputs_and_replays_native_source(self):
        from rust_gonol import construct, replay
        from rust_gonol.__main__ import main
        from rust_gonol.program_translation import python_to_rust
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            owner, rust, reverse = (root / name for name in ("input.py", "native.rs", "reverse.py"))
            owner.write_text(self.source, encoding="utf-8")
            main(["translate-program", "python-to-rust", str(owner), str(rust)])
            raw = rust.read_bytes()
            self.assertEqual(raw, python_to_rust(self.source).encode("utf-8"))
            self.assertEqual(replay(construct(raw, source_id=rust.name), original=raw), raw)
            main(["translate-program", "rust-to-python", str(rust), str(reverse)])
            self.assertEqual(python_to_rust(reverse.read_text()), raw.decode("utf-8"))
            before = reverse.read_bytes()
            with self.assertRaises(SystemExit) as context:
                main(["translate-program", "rust-to-python", str(rust), str(reverse)])
            self.assertEqual(context.exception.code, 1)
            self.assertEqual(reverse.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=106:2 imports_exports=14:2 calls_definitions=69:10
