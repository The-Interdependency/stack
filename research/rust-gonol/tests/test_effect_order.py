# ratios: loc_comments=113:1 imports_exports=8:2 calls_definitions=78:9
"""Cross-check event order, operand identity and the input reader's refusal boundary."""
from pathlib import Path
import selectors
import subprocess
import sys
import tempfile
import unittest

from qualify_effect_order import EXTENSIONS, OWNER_FIXTURES
from rust_gonol import effect_order as model, native_program


PACKET = Path(__file__).resolve().parents[1] / "fixtures/effect_order/packet.py"
BODY = "put(diff(put(take()), put(take())))\nput(take())\n"
PACKET_OPS = (("take",), ("put", 0), ("take",), ("put", 2),
              ("diff", 1, 3), ("put", 4), ("take",), ("put", 6))


def source_with(body):
    source = PACKET.read_text(encoding="utf-8")
    assert source.endswith(BODY)
    return source.removesuffix(BODY) + body


class ByteEffectOrderTests(unittest.TestCase):
    def test_graph_retains_each_effect_and_its_operands(self):
        receipt = native_program.close(PACKET.read_text(encoding="utf-8"), source_language="python")
        self.assertEqual(receipt["profile"], model.PROFILE)
        self.assertEqual(model.recover_semantic(receipt), PACKET_OPS)
        for language, suffix in EXTENSIONS.items():
            with self.subTest(language=language):
                source = OWNER_FIXTURES.get(language, PACKET.with_suffix(suffix)).read_text(encoding="utf-8")
                authored = native_program.close(source, source_language=language)
                self.assertEqual(authored["closed_receipt"], receipt["closed_receipt"])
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

    def test_native_read_order_and_an_independent_wrong_order(self):
        source = source_with("put(diff(take(), take()))\n")
        original = native_program.translate(source, source_language="python", target_language="rust")
        lines = original.splitlines(keepends=True)
        first, second = [i for i, line in enumerate(lines) if " = take();" in line]
        lines[first], lines[second] = lines[second], lines[first]
        reversed_reads = "".join(lines)
        outputs = []
        for program in (original, reversed_reads):
            with tempfile.TemporaryDirectory() as temp:
                src, exe = Path(temp) / "delta.rs", Path(temp) / "delta"
                src.write_text(program, encoding="utf-8")
                subprocess.run(["rustc", "--edition=2021", "-Dwarnings", src, "-o", exe], check=True)
                with tempfile.TemporaryFile() as data:
                    data.write(bytes([42, 1, 255, 33]))
                    data.seek(1)
                    output = subprocess.run([exe], stdin=data, capture_output=True, check=True)
                    self.assertEqual(data.tell(), 3)
                    self.assertEqual(data.read(), bytes([33]))
                outputs.append(output.stdout)
        self.assertEqual(outputs, [b"\x02", b"\xfe"])
        self.assertNotEqual(model.read(original, source_language="rust"),
                            model.read(reversed_reads, source_language="rust"))

    def test_both_native_programs_emit_before_waiting_for_next_input(self):
        source = source_with("put(65)\nput(take())\n")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            python, rust, exe = directory / "ack.py", directory / "ack.rs", directory / "ack"
            rust.write_text(native_program.translate(source, source_language="python", target_language="rust"),
                            encoding="utf-8")
            python.write_text(native_program.translate(rust.read_text(), source_language="rust",
                                                       target_language="python"), encoding="utf-8")
            subprocess.run(["rustc", "--edition=2021", "-Dwarnings", rust, "-o", exe], check=True)
            for command in ([sys.executable, "-I", python], [exe]):
                with self.subTest(command=command), subprocess.Popen(
                    command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0
                ) as proc, selectors.DefaultSelector() as selector:
                    try:
                        selector.register(proc.stdout, selectors.EVENT_READ)
                        self.assertTrue(selector.select(5), "missing acknowledgement before input")
                        self.assertEqual(proc.stdout.read(1), b"A")
                        proc.stdin.write(b"\x80")
                        stdout, stderr = proc.communicate(timeout=5)
                        self.assertEqual((proc.returncode, stdout, stderr), (0, b"\x80", b""))
                    finally:
                        if proc.poll() is None:
                            proc.kill()

    def test_rejects_prefetching_input_adapters(self):
        replacements = {"python": ("os.read(0, 1)", "sys.stdin.buffer.read(1)"),
                        "rust": ("input.read_exact(&mut byte)", "io::stdin().read_exact(&mut byte)")}
        for language, (exact, buffered) in replacements.items():
            with self.subTest(language=language):
                source = model.write((("take",), ("put", 0)), target_language=language)
                self.assertIn(exact, source)
                with self.assertRaises(ValueError):
                    model.read(source.replace(exact, buffered), source_language=language)

    def test_refuses_native_adapters_that_buffer_writes_past_the_next_read(self):
        flushes = {"python": "    sys.stdout.buffer.flush()\n",
                   "rust": "    output.flush().unwrap();\n"}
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
# ratios: loc_comments=113:1 imports_exports=8:2 calls_definitions=78:9
