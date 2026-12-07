# ratios: loc_comments=80:2 imports_exports=7:2 calls_definitions=50:6
"""Exercise the typescript byte-effect codec against an independent program and native process."""
import os
from pathlib import Path
import select
import subprocess
import tempfile
import unittest

from typescript_gonol import effect_order as codec


FIXTURE = (Path(__file__).resolve().parents[1] / "fixtures/effect_order/packet.ts").read_text("utf-8")
GRAPH = (("take",), ("put", 0), ("take",), ("put", 2), ("diff", 1, 3), ("put", 4),
         ("take",), ("put", 6))


def build(directory, program):
    source = directory / "packet.ts"
    source.write_text(program, encoding="utf-8")
    tsc = os.environ.get("TSC", "tsc")
    subprocess.run([tsc, "--strict", "--noEmitOnError", "--target", "ES2022", "--module", "commonjs",
                    source.name], cwd=directory, check=True, capture_output=True, timeout=45)
    script = (directory / "packet.js").rename(directory / "packet.cjs")
    return [os.environ.get("NODE", "node"), str(script)]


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

    def test_typescript_bindings_and_statement_terminators(self):
        for body in ("const eval = take(); put(eval);", "const a = 1\nput(a);",
                     "const v: string = 2; put(v);", "put(01);", "const seen = take(); put(missing);"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                codec.read(codec._START + body + "\n" + codec._END)


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=80:2 imports_exports=7:2 calls_definitions=50:6
