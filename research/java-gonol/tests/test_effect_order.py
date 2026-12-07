# ratios: loc_comments=105:5 imports_exports=6:2 calls_definitions=67:7
"""Exercise the java byte-effect codec against an independent program and native process."""
from pathlib import Path
import select
import subprocess
import tempfile
import unittest

from java_gonol import effect_order as codec


FIXTURE = (Path(__file__).resolve().parents[1] / "fixtures/effect_order/Packet.java").read_text("utf-8")
GRAPH = (("take",), ("put", 0), ("take",), ("put", 2), ("diff", 1, 3), ("put", 4),
         ("take",), ("put", 6))


def build(directory, program):
    source = directory / "Main.java"
    source.write_text(program, encoding="utf-8")
    subprocess.run(["javac", source.name], cwd=directory, check=True, capture_output=True, timeout=45)
    return ["java", "-Xss256k", "-cp", str(directory), "ByteProgram"]


class ByteEffects(unittest.TestCase):
    def test_operation_order_eof_and_input_position(self):
        self.assertEqual(codec.read(FIXTURE), GRAPH)
        emitted = codec.write(GRAPH)
        self.assertEqual(codec.read(emitted), GRAPH)
        for program in (FIXTURE, emitted):
            with tempfile.TemporaryDirectory() as temp:
                directory = Path(temp)
                command = build(directory, program)
                for data, expected in ((b"", bytes(4)), (b"\xff", b"\xff\0\xff\0"),
                                       (b"\0\xffXremaining", b"\0\xff\x01X")):
                    path = directory / "input"
                    path.write_bytes(b"prefix" + data)
                    with path.open("rb", buffering=0) as source:
                        source.seek(6)
                        result = subprocess.run(command, stdin=source, capture_output=True,
                                                check=True, timeout=10)
                        self.assertEqual((result.stdout, result.stderr), (expected, b""))
                        self.assertEqual(source.tell(), 6 + min(3, len(data)))
                        self.assertEqual(source.read(), data[3:])

                # The peer withholds its next input until the prior output is visible.
                with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, bufsize=0) as process:
                    try:
                        for incoming, reply in ((b"b", b"b"), (b"a", b"a\x01"), (b"c", b"c")):
                            process.stdin.write(incoming)
                            for byte in reply:
                                ready, _, _ = select.select([process.stdout], [], [], 8)
                                self.assertTrue(ready, "output stalled waiting for the next input")
                                self.assertEqual(process.stdout.read(1), bytes([byte]))
                        process.stdin.close()
                        self.assertEqual(process.wait(timeout=8), 0)
                        self.assertEqual((process.stdout.read(), process.stderr.read()), (b"", b""))
                    finally:
                        if process.poll() is None:
                            process.kill()
                            process.wait()

    def test_every_byte_crosses_the_native_inlet_and_outlet(self):
        instructions = [("literal", 129)]
        for _ in range(256):
            index = len(instructions)
            instructions.extend((("take",), ("diff", index, 0), ("put", index + 1)))
        graph = tuple(instructions)
        emitted = codec.write(graph)
        self.assertEqual(codec.read(emitted), graph)
        with tempfile.TemporaryDirectory() as temp:
            data = bytes(range(256))
            expected = bytes((byte - 129) % 256 for byte in data)
            result = subprocess.run(build(Path(temp), emitted), input=data,
                                    capture_output=True, check=True, timeout=15)
            self.assertEqual((result.stdout, result.stderr), (expected, b""))

    def test_extra_effects_and_changed_primitive_semantics_are_refused(self):
        for changed in (FIXTURE + "put(9);", FIXTURE.replace(" & 255;", " & 254;")):
            self.assertNotEqual(changed, FIXTURE)
            with self.assertRaises(ValueError):
                codec.read(changed)

    def test_large_java_keeps_values_and_effects_across_native_method_boundaries(self):
        size = codec._BLOCK_SIZE
        # The second read occupies the previous block's last slot. Both
        # observations must remain available to the first subtraction and
        # to the final write several classes later.
        graph = ((("take",),) + (("put", 0),) * (size - 2)
                 + (("take",), ("diff", 0, size - 1), ("put", size))
                 + (("put", 0),) * (9000 - size)
                 + (("put", size),))
        program = codec.write(graph)
        self.assertEqual(codec.read(program), graph)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Large.java"
            path.write_text(program, encoding="utf-8")
            subprocess.run(["javac", path.name], cwd=temp, check=True, capture_output=True, timeout=45)
            expected = b"\xf1" * (size - 2) + b"%" + b"\xf1" * (9000 - size) + b"%"
            result = subprocess.run(["java", "-Xss256k", "ByteProgram"], cwd=temp, input=b"\xf1\xcc",
                                    check=True, capture_output=True, timeout=20)
            self.assertEqual((result.stdout, result.stderr), (expected, b""))

        for old, new in (("return new ByteBlock1();", "return null;"),
                         (f"new int[{size}]", "new int[1]"),
                         ("ByteBlock0.values[0]", "ByteBlock9.values[0]")):
            self.assertIn(old, program)
            with self.subTest(mutation=new), self.assertRaises(ValueError):
                codec.read(program.replace(old, new, 1))

    def test_oversized_flat_java_has_no_executable_admission(self):
        declarations = "".join(f"        int out{i} = put(first);\n" for i in range(9000))
        program = codec._START + "        int first = take();\n" + declarations + codec._END
        with self.assertRaisesRegex(ValueError, "single Java main"):
            codec.read(program)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Flat.java"
            path.write_text(program, encoding="utf-8")
            result = subprocess.run(["javac", "-XDrawDiagnostics", path.name], cwd=temp,
                                    capture_output=True, timeout=45)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"compiler.err.limit.code", result.stderr)



if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=105:5 imports_exports=6:2 calls_definitions=67:7
