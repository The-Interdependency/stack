# ratios: loc_comments=65:1 imports_exports=8:1 calls_definitions=40:7
"""Exercise detached closure, target emission, and CLI refusal boundaries."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from rust_gonol.__main__ import main
from rust_gonol import native_program

RESEARCH = Path(__file__).resolve().parents[2]
C_FIXTURE = RESEARCH / "c-gonol/fixtures/native_record/within.c"
CPP_FIXTURE = RESEARCH / "cpp-gonol/fixtures/ordered/select_values.cpp"


class NativeTranslationTests(unittest.TestCase):
    def run_cli(self, *args):
        with redirect_stdout(StringIO()) as output, redirect_stderr(StringIO()):
            main(list(map(str, args)))
            return output.getvalue().strip()

    def test_detached_record_graph_has_four_equivalent_source_readers(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source, graph = directory / "source.c", directory / "graph.json"
            source.write_bytes(C_FIXTURE.read_bytes())
            root = self.run_cli("close-native", "record", "c", source, graph)
            source.unlink()
            for language in ("c", "cpp", "python", "rust"):
                with self.subTest(language=language):
                    module = directory / language
                    self.assertEqual(self.run_cli("emit-native", language, graph, module), root)
                    closed = native_program.close(module.read_text(), source_language=language,
                                                  profile="record")
                    self.assertEqual(closed["closed_receipt"], root)

    def test_corrupt_and_duplicate_receipts_cannot_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph, target = Path(tmp) / "graph", Path(tmp) / "target"
            self.run_cli("close-native", "record", "c", C_FIXTURE, graph)
            receipt = json.loads(graph.read_text())
            receipt["closed_receipt"] = "0" * 64
            for bad in (json.dumps(receipt), '{"profile":1,"profile":2}'):
                graph.write_text(bad)
                with self.assertRaises(SystemExit):
                    self.run_cli("emit-native", "rust", graph, target)
                self.assertFalse(target.exists())

    def test_conflicting_python_file_encoding_is_refused(self):
        source = "# coding: latin-1\ndef solve(x: int) -> int:\n    return x\n"
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            native_program.close(source, source_language="python", profile="ordered")

    def test_no_overwrite_or_unsupported_collection_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph, target = Path(tmp) / "graph", Path(tmp) / "target"
            self.run_cli("close-native", "ordered", "cpp", CPP_FIXTURE, graph)
            with self.assertRaises(SystemExit):
                self.run_cli("emit-native", "c", graph, target)
            self.assertFalse(target.exists())
            target.write_bytes(b"owned")
            with self.assertRaises(SystemExit):
                self.run_cli("emit-native", "cpp", graph, target)
            self.assertEqual(target.read_bytes(), b"owned")

    def test_generated_ordered_rust_declares_its_machine_width(self):
        module = native_program.translate(CPP_FIXTURE.read_text(), source_language="cpp",
                                          target_language="rust", profile="ordered")
        self.assertIn('target_pointer_width = "64"', module)
        with self.assertRaises(ValueError):
            native_program.close(module.replace('"64"', '"32"'),
                                 source_language="rust", profile="ordered")


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=65:1 imports_exports=8:1 calls_definitions=40:7
