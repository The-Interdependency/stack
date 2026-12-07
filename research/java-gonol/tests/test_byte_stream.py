# ratios: loc_comments=120:11 imports_exports=5:1 calls_definitions=78:8
# === CHECKS ===
# id: java_byte_stream_execution
#   proves: java_ordered_byte_stream
#   call: self::JavaStreamTests.test_independent_source_emission_and_defect
#   requires: Python 3.12, pinned forge inputs and Java SE 21
# === END CHECKS ===
"""Compile only the fixed Java byte-stream programs and compare process output."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from java_gonol.byte_stream import read, write


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/stream"
EXAMPLE = (FIXTURES / "Normalize.java").read_text("utf-8")
HELPERS = (FIXTURES / "OrderedHelpers.java").read_text("utf-8")
OPERATIONS = (("lower",), ("replace", 32, 45))
INPUTS = (b"", b" HELLO Java!  \r\n", bytes(range(256)), b"\x00\xff\n A" * 2049)


class JavaStreamTests(unittest.TestCase):
    def test_independent_source_emission_and_defect(self):
        # Execute each source in its own directory. Original and mutant share a
        # class name, so an older class file must never stand in for a new build.
        emitted = write(read(EXAMPLE))
        self.assertEqual(read(EXAMPLE), OPERATIONS)
        self.assertEqual(read(emitted), OPERATIONS)
        edited = EXAMPLE.replace("(byte) 45", "(byte) 255")
        self.assertEqual(read(edited), (("lower",), ("replace", 32, 255)))
        for source, name, replacement in ((EXAMPLE, "Normalize", b"-"), (emitted, "ByteFilter", b"-"),
                                          (edited, "Normalize", b"\xff"),
                                          (write(read(edited)), "ByteFilter", b"\xff")):
            with self.subTest(name=name, replacement=replacement), TemporaryDirectory() as directory:
                path = Path(directory) / "DifferentFilename.java"
                path.write_text(source, encoding="utf-8")
                subprocess.run(["java", "--module", "jdk.compiler/com.sun.tools.javac.Main", "-source", "21", "-target", "21",
                                "-encoding", "UTF-8", "-proc:none", str(path)], check=True, timeout=30)
                for raw in INPUTS:
                    result = subprocess.run(["java", "-cp", directory, name], input=raw, capture_output=True,
                                            check=True, timeout=10)
                    self.assertEqual((result.stdout, result.stderr), (raw.lower().replace(b" ", replacement), b""))

    def test_identity_case_composition_and_byte_domain(self):
        programs = (
            ((), bytes(range(256))),
            ((("replace", 255, 65), ("lower",), ("replace", 97, 98), ("upper",)),
             bytes(range(256)).replace(b"\xff", b"A").lower().replace(b"a", b"b").upper()),
        )
        with TemporaryDirectory() as directory:
            path = Path(directory) / "Arbitrary.java"
            for ops, expected in programs:
                source = write(ops)
                self.assertEqual(read(source), ops)
                path.write_text(source, encoding="utf-8")
                result = subprocess.run(["java", str(path)], input=bytes(range(256)), capture_output=True,
                                        check=True, timeout=30)
                self.assertEqual((result.stdout, result.stderr), (expected, b""))

    def test_nested_helpers_bind_and_mutate_in_call_order(self):
        reversed_calls = HELPERS.replace("first(source);\n        second(source);",
                                         "second(source);\n        first(source);")
        for source, effects, observed in ((HELPERS, ((97, 98), (98, 99)), b"cc"),
                                          (reversed_calls, ((98, 99), (97, 98)), b"bc")):
            original = bytes(range(256)) + b"ab" * 100
            expected = original.translate(bytes.maketrans(b"ab", observed))
            ops = read(source)
            self.assertEqual(ops, tuple(("replace", before, after) for before, after in effects))
            with TemporaryDirectory() as directory:
                for text in (source, write(ops)):
                    path = Path(directory) / "Check.java"
                    path.write_text(text, encoding="utf-8")
                    result = subprocess.run(["java", str(path)], input=original, capture_output=True,
                                            check=True, timeout=30)
                    self.assertEqual((result.stdout, result.stderr), (expected, b""))

    def test_helper_multiplicity_scope_and_expansion(self):
        repeated = HELPERS.replace("remap(input);", "remap(input); remap(input);")
        self.assertEqual(read(repeated), read(HELPERS) * 2)
        self.assertEqual(read(HELPERS.replace("first", "mix").replace("second", "fold")), read(HELPERS))
        with self.assertRaisesRegex(ValueError, "helper expansion exceeds"):
            read(repeated, max_expanded_operations=3)
        self.assertEqual(read(repeated, max_expanded_operations=4), read(HELPERS) * 2)
        self.assertEqual(read(EXAMPLE, max_expanded_operations=0), OPERATIONS)
        for old, new, reason in (
            ("first(source);", "remap(source);", "recursive helper"),
            ("first(source);", "unknown(source);", "unresolved byte-array helper"),
            ("first(source);", "main(source);", "unresolved byte-array helper"),
            ("remap(input);", "remap(args);", "expected 'input'"),
            ("void second(byte[]", "void first(byte[]", "duplicate method"),
            ("second(source);", "System.out.flush();", "invalid or shadowed binding"),
            ("first(source);", "first(source); first(source, 0);", "call-frame model"),
        ):
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, reason):
                read(HELPERS.replace(old, new))

    def test_large_shared_call_graphs_are_bounded_before_expansion(self):
        method = "static void layer0(byte[] d) { BODY }"
        for depth in range(1, 80):
            calls = f"layer{depth - 1}(d); " * 2
            method += f"\nstatic void layer{depth}(byte[] d) {{ {calls} }}"
        source = HELPERS.replace("remap(input);", "layer79(input);").replace(
            "private static void remap", method + "\nprivate static void remap")
        self.assertEqual(read(source.replace("BODY", ""), max_expanded_operations=0), ())
        with self.assertRaisesRegex(ValueError, "helper expansion exceeds"):
            read(source.replace("BODY", "remap(d);"))

    def test_recursive_frames_have_a_native_failure_before_stdout(self):
        # Inlining this input-dependent traversal as a flat byte loop would
        # produce stdout even when the source JVM exhausts its call stack.
        path = FIXTURES / "RecursiveFold.java"
        with self.assertRaisesRegex(ValueError, "indexed or multi-argument helper"):
            read(path.read_text(encoding="utf-8"))
        command = ["java", "-Xss256k", str(path)]
        small = subprocess.run(command, input=b"bab", capture_output=True, check=True, timeout=30)
        self.assertEqual((small.stdout, small.stderr), (b"!a!", b""))
        large = subprocess.run(command, input=b"b" * 1024**2, capture_output=True, timeout=30)
        self.assertNotEqual(large.returncode, 0)
        self.assertEqual(large.stdout, b"")
        self.assertIn(b"java.lang.StackOverflowError", large.stderr)

    def test_java_escape_translation_and_whole_file_refusals(self):
        source = EXAMPLE.replace("main", r"ma\u0069n").replace("System.out.flush();",
                                                              r"// 😀 escaped newline \u000a System.out.flush();")
        self.assertEqual(read(source), OPERATIONS)
        for old, new in (
            ("Normalize", "String"), ("arguments", "System"), ("int at =", "int arguments ="),
            ("octet == 32", "octet == 032"), ("octet == 32", "octet == 256"),
            ("at++", "at+ +"), (" & 255", " & 127"), (" <= 90", " < 90"), (" + 32", " - 32"),
            ("System.out.flush();", r"// \u000a System.exit(1);"),
            ("// Lowercase", r"// \uD800 Lowercase"), ("// Lowercase", r"// \u12XX Lowercase"),
            ("// Lowercase", "// \ud800 Lowercase"), ("class Normalize", "public class Normalize"),
            ("System.out.write(payload)", "System.out.println(payload)"),
        ):
            with self.subTest(new=repr(new)), self.assertRaises(ValueError):
                read(EXAMPLE.replace(old, new))
        with self.assertRaises(ValueError):
            read(EXAMPLE + "class Extra {}")
        for invalid in ((("replace", True, 1),), (("replace", -1, 3),), (("replace", 0, 256),), (("sort",),)):
            with self.assertRaises(ValueError):
                write(invalid)
# ratios: loc_comments=120:11 imports_exports=5:1 calls_definitions=78:8
