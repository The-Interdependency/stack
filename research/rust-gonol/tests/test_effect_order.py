# ratios: loc_comments=104:1 imports_exports=5:2 calls_definitions=64:9
"""Cross-check event order, operand identity and the input reader's refusal boundary."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from rust_gonol import effect_order as model, native_program


PACKET = Path(__file__).resolve().parents[1] / "fixtures/effect_order/packet.py"
BODY = "put(diff(put(take()), put(take())))\nput(take())\n"
PACKET_OPS = (("take",), ("put", 0), ("take",), ("put", 2),
              ("diff", 1, 3), ("put", 4), ("take",), ("put", 6))
LANGUAGES = ("python", "rust", "c", "cpp")


def source_with(body):
    source = PACKET.read_text(encoding="utf-8")
    assert source.endswith(BODY)
    return source.removesuffix(BODY) + body


class ByteEffectOrderTests(unittest.TestCase):
    def test_graph_retains_each_effect_and_its_operands(self):
        receipt = native_program.close(PACKET.read_text(encoding="utf-8"), source_language="python")
        self.assertEqual(receipt["profile"], model.PROFILE)
        self.assertEqual(model.recover_semantic(receipt), PACKET_OPS)
        for language in LANGUAGES:
            with self.subTest(language=language):
                output = native_program.emit(receipt, target_language=language)
                reopened = native_program.close(output, source_language=language)
                self.assertEqual(reopened["closed_receipt"], receipt["closed_receipt"])

    def test_distinguishes_two_reads_from_using_one_result_twice(self):
        once = source_with("first = take()\nput(diff(first, first))\n")
        twice = source_with("put(diff(take(), take()))\n")
        self.assertEqual(model.read(once, source_language="python"),
                         (("take",), ("diff", 0, 0), ("put", 1)))
        self.assertEqual(model.read(twice, source_language="python"),
                         (("take",), ("take",), ("diff", 0, 1), ("put", 2)))

    def test_source_order_rules_apply_inside_nested_calls(self):
        for language in ("c", "cpp", "rust"):
            with self.subTest(language=language):
                shell = model.write((("take",), ("put", 0)), target_language=language)
                start = shell.index("    let v0:" if language == "rust" else "    const int v0")
                tail = shell[shell.rindex("\n}", start):] if language == "rust" else shell[shell.index("    return fflush", start):]
                nested = shell[:start] + "    put(diff(put(take()), put(take())));\n" + tail
                if language == "rust":
                    self.assertEqual(model.read(nested, source_language=language), PACKET_OPS[:-2])
                else:
                    with self.assertRaisesRegex(ValueError, "multiple unordered operands"):
                        model.read(nested, source_language=language)
                    ordered = nested.replace("put(diff(put(take()), put(take())))", "put(diff(put(take()), 7))")
                    self.assertEqual(model.read(ordered, source_language=language),
                                     (("take",), ("put", 0), ("literal", 7), ("diff", 1, 2), ("put", 3)))

    def test_reordering_two_full_expressions_changes_native_results(self):
        source = source_with("put(diff(take(), take()))\n")
        original = native_program.translate(source, source_language="python", target_language="c")
        lines = original.splitlines(keepends=True)
        first, second = [i for i, line in enumerate(lines) if " = take();" in line]
        lines[first], lines[second] = lines[second], lines[first]
        reversed_reads = "".join(lines)
        outputs = []
        for program in (original, reversed_reads):
            with tempfile.TemporaryDirectory() as temp:
                directory = Path(temp)
                src, exe = directory / "delta.c", directory / "delta"
                src.write_text(program, encoding="utf-8")
                subprocess.run(["cc", "-std=c17", "-O2", "-Werror", "-Wall", "-Wextra",
                                "-pedantic", str(src), "-o", str(exe)], check=True)
                output = subprocess.run([exe], input=bytes([1, 255]), capture_output=True, check=True)
                outputs.append(output.stdout)
        self.assertEqual(outputs, [b"\x02", b"\xfe"])
        self.assertNotEqual(model.read(original, source_language="c"), model.read(reversed_reads, source_language="c"))

    def test_rejects_prefetching_adapters_and_reserved_cpp_names(self):
        input_reads = {
            "python": ("os.read(0, 1)", "sys.stdin.buffer.read(1)"),
            "rust": ("input.read_exact(&mut byte)", "io::stdin().read_exact(&mut byte)"),
            "c": ("read(STDIN_FILENO, &byte, 1)", "fread(&byte, 1, 1, stdin)"),
            "cpp": ("read(STDIN_FILENO, &byte, 1)", "fread(&byte, 1, 1, stdin)"),
        }
        for language, (exact, buffered) in input_reads.items():
            with self.subTest(language=language):
                source = model.write((("take",), ("put", 0)), target_language=language)
                self.assertIn(exact, source)
                with self.assertRaises(ValueError):
                    model.read(source.replace(exact, buffered), source_language=language)
        cpp = model.write((("take",), ("put", 0)), target_language="cpp")
        with self.assertRaises(ValueError):
            model.read(cpp.replace("v0", "v_a__b"), source_language="cpp")

    def test_refuses_native_adapters_that_buffer_writes_past_the_next_read(self):
        flushes = {"python": "    sys.stdout.buffer.flush()\n",
                   "rust": "    output.flush().unwrap();\n",
                   "c": " || fflush(stdout) == EOF",
                   "cpp": " || fflush(stdout) == EOF"}
        ops = (("literal", 65), ("put", 0), ("take",), ("put", 2))
        for language, flush in flushes.items():
            with self.subTest(language=language):
                output = model.write(ops, target_language=language)
                self.assertEqual(output.count(flush), 1)
                self.assertEqual(model.read(output, source_language=language), ops)
                with self.assertRaises(ValueError):
                    model.read(output.replace(flush, ""), source_language=language)

    def test_rejects_added_effects_unknown_calls_and_invalid_references(self):
        for program in (source_with("put(take())\nprint(1)\n"),
                        source_with("put(256)\n"), source_with("put(take(1))\n"),
                        source_with("put(take())\nbytes = take()\n"),
                        PACKET.read_text(encoding="utf-8").replace("left - right", "left + right")):
            with self.subTest(program=program), self.assertRaises(ValueError):
                model.read(program, source_language="python")
        for program in ((("put", 0),), (("take",), ("put", True)), (("literal", -1), ("put", 0))):
            with self.subTest(program=program), self.assertRaises(ValueError):
                model.semantic_receipt(program)
# ratios: loc_comments=104:1 imports_exports=5:2 calls_definitions=64:9
