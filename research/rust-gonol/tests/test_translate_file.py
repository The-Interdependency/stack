# ratios: loc_comments=115:3 imports_exports=9:1 calls_definitions=56:13
"""Exercise source selection, cross-language file output and publication refusals."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

from rust_gonol import native_program
from rust_gonol.__main__ import main


RESEARCH = Path(__file__).resolve().parents[2]
C_RECORD = RESEARCH / "c-gonol/fixtures/native_record/within.c"
ORDERED = RESEARCH / "rust-gonol/fixtures/ordered_programs/count_band.py"


class FileTranslationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def translate(self, source, target):
        with redirect_stdout(StringIO()) as console:
            main(["translate", str(source), str(target)])
        return console.getvalue().strip()

    def refusal(self, source, target, message):
        with self.assertRaises(SystemExit) as stopped, redirect_stderr(StringIO()) as diagnostic:
            self.translate(source, target)
        self.assertNotEqual(stopped.exception.code, 0)
        self.assertIn(message, diagnostic.getvalue())

    def test_python_rust_python_files_retain_behavior_and_semantic_root(self):
        rust, recovered = self.directory / "band.rs", self.directory / "back.py"
        root = self.translate(ORDERED, rust)
        self.assertIn("fn solve(", rust.read_text())
        self.assertEqual(self.translate(rust, recovered), root)
        solve = runpy.run_path(str(recovered))["solve"]
        self.assertEqual(solve([1, 2, 4, 8], 2, 4), 2)

    def test_record_source_traverses_cpp_extensions_and_rust_back_to_c(self):
        src = C_RECORD
        root = native_program.close(src.read_text(), source_language="c", profile="record")["closed_receipt"]
        for name in ("first.C", "second.rs", "third.cc", "fourth.py", "fifth.cxx", "back.c"):
            dest = self.directory / name
            self.assertEqual(self.translate(src, dest), root)
            src = dest
        self.assertIn("struct Reading", src.read_text())

    def test_detached_stream_graph_reopens_through_java_and_typescript(self):
        stream = RESEARCH / "rust-gonol/fixtures/source_files/normalize.py"
        expected = native_program.close(stream.read_text(), source_language="python")
        graph = self.directory / "stream.json"
        with redirect_stdout(StringIO()):
            main(["close-native", "stream", "python", str(stream), str(graph)])
        for language, suffix in (("java", ".java"), ("typescript", ".ts")):
            with self.subTest(language=language):
                target = self.directory / ("Normalize" + suffix)
                with redirect_stdout(StringIO()):
                    main(["emit-native", language, str(graph), str(target)])
                self.assertEqual(native_program.close(target.read_text(), source_language=language), expected)
                self.assertEqual(self.translate(target, self.directory / (language + ".py")),
                                 expected["closed_receipt"])

    def test_declaration_filenames_refuse_at_file_and_detached_entry_points(self):
        stream = RESEARCH / "rust-gonol/fixtures/source_files/normalize.py"
        source = self.directory / "input.ts"
        self.translate(stream, source)
        declaration = self.directory / "input.d.css.ts"
        source.rename(declaration)
        graph = self.directory / "valid.json"
        with redirect_stdout(StringIO()):
            main(["close-native", "stream", "python", str(stream), str(graph)])
        for action, output in (
            (["translate", declaration], self.directory / "result.java"),
            (["close-native", "stream", "typescript", declaration], self.directory / "result.json"),
            (["emit-native", "typescript", graph], self.directory / "output.d.ts"),
            (["emit-native", "typescript", graph], self.directory / "output.d.mts"),
            (["emit-native", "typescript", graph], self.directory / "output.d.cts"),
        ):
            with self.subTest(action=action):
                with self.assertRaises(SystemExit), redirect_stderr(StringIO()) as diagnostic:
                    main(list(map(str, [*action, output])))
                self.assertIn("TypeScript declaration files", diagnostic.getvalue())
                self.assertFalse(output.exists())

    def test_no_overwrite_and_same_language_preserve_existing_bytes(self):
        dest = self.directory / "already.rs"
        dest.write_bytes(b"existing source\n")
        self.refusal(ORDERED, dest, "File exists")
        self.assertEqual(dest.read_bytes(), b"existing source\n")
        self.refusal(dest, dest, "same language")
        self.assertEqual(dest.read_bytes(), b"existing source\n")

    def test_explicit_missing_codec_and_unsupported_extension(self):
        for source, suffix, message in ((ORDERED, ".c", "unsupported semantic profile/language"),
                                        (ORDERED, ".java", "unsupported semantic profile/language"),
                                        (ORDERED, ".ts", "unsupported semantic profile/language"),
                                        (ORDERED, ".tsx", "unsupported source-file extension"),
                                        (ORDERED, ".d.ts", "TypeScript declaration files"),
                                        (ORDERED, ".d.css.ts", "TypeScript declaration files"),
                                        (self.directory / "module.h", ".rs", "unsupported source-file extension")):
            with self.subTest(suffix=suffix):
                if source != ORDERED:
                    source.write_text("int value;")
                dest = self.directory / ("out" + suffix)
                self.refusal(source, dest, message)
                self.assertFalse(dest.exists())

    def test_unsupported_source_reports_admission_error_and_leaves_no_file(self):
        source, dest = self.directory / "effect.py", self.directory / "out.rs"
        side_effect = self.directory / "source_was_executed"
        source.write_text(f"open({str(side_effect)!r}, 'w').write('ran')\n")
        self.refusal(source, dest, "no admitted python source profile")
        self.assertFalse(side_effect.exists())
        self.assertFalse(dest.exists())

    def test_ambiguous_source_is_refused_before_using_a_target_to_disambiguate(self):
        # Simulate a future profile also recognizing an existing source file.
        # Both parsers accept it; choosing by available targets would silently change meaning.
        with patch.object(native_program, "_codec", return_value=(str, None)):
            with self.assertRaisesRegex(ValueError, "ambiguous source profiles"):
                native_program.close("shared spelling", source_language="rust")

    def test_invalid_utf8_and_conflicting_python_encoding_refuse(self):
        source, dest = self.directory / "encoded.py", self.directory / "out.rs"
        for raw, error in ((b"# \xff\n", "utf-8"), (b"# coding: latin-1\n", "UTF-8")):
            with self.subTest(raw=raw):
                source.write_bytes(raw)
                self.refusal(source, dest, error)
                self.assertFalse(dest.exists())
# ratios: loc_comments=115:3 imports_exports=9:1 calls_definitions=56:13
