"""A stale consumer must fail the common release check before corpus work."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("verify_uchc_release", ROOT / "integration/uchc/verify_release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseSelectionTests(unittest.TestCase):
    def test_current_selection_is_coherent_without_claiming_graduation(self):
        selected = release.projections(ROOT)
        self.assertFalse(selected["authority_transfer"])
        self.assertTrue(selected["hmmm"])

    def test_every_active_lock_rejects_an_independent_stale_identity(self):
        changes = {
            "research/zfae/UCHC_INPUT.json": lambda d: d.update(wheel_sha256="0" * 64),
            "ahbg/integration/UCHC_STRUCTURAL.json": lambda d: d.update(package_version="0.2.0a3"),
            "research/zfae/BASE.json": lambda d: d["input_release"].update(source_commit="0" * 40),
            "research/english-gonol/BASE.json": lambda d: d["ordinal_halving_consumer"].update(wheel_url="old"),
            "research/english-gonol/MIGRATION.json": lambda d: d.update(state="graduated"),
            "research/python-gonol/BASE.json": lambda d: d["package_consumer"].update(wheel_sha256="0" * 64),
            "research/cpp-gonol/BASE.json": lambda d: d["artifact"].update(sha256="0" * 64),
            "integration/uchc/skill_resolver/source.json": lambda d: d["uchc"].update(version="0.2.0a3"),
            "integration/uchc/termux_corpus/contract.json": lambda d: next(r for r in d["packages"]["uchc"]["artifacts"] if r["kind"] == "sdist").update(sha256="0" * 64),
            "ahbg/integration/work-graph.json": lambda d: next(r for r in d["participants"] if r["repository"] == "The-Interdependency/uchc").update(artifact_source_commit="0" * 40),
            "stack-manifest.json": lambda d: next(r for r in d["research_participants"] if r["participant_id"] == "python-uchc-package").update(authority_transfer=True),
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in release.PROJECTIONS:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, target)
            for path, mutate in changes.items():
                with self.subTest(path=path):
                    target = root / path
                    before = target.read_bytes()
                    record = json.loads(before)
                    mutate(record)
                    target.write_text(json.dumps(record))
                    with self.assertRaises(ValueError):
                        release.projections(root)
                    target.write_bytes(before)
            for name in ("halving", "python", "cpp", "construction"):
                target = root / f"integration/uchc/{name}-requirements.txt"
                before = target.read_bytes()
                target.write_text("uchc==0.2.0a3\n")
                with self.subTest(requirements=name), self.assertRaises(ValueError):
                    release.projections(root)
                target.write_bytes(before)
            release.projections(root)


if __name__ == "__main__":
    unittest.main()
