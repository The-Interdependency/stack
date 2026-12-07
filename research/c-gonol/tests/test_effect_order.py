# ratios: loc_comments=70:1 imports_exports=7:2 calls_definitions=45:5
"""Run ordered C byte effects and reject input with unordered sibling I/O."""
from pathlib import Path
import select
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile
import unittest

from c_gonol.effect_order import read, write
from rust_gonol.effect_order import recover_semantic, semantic_receipt


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/effect_order/packet.c"
PACKET = (("take",), ("put", 0), ("take",), ("put", 2),
          ("diff", 1, 3), ("put", 4), ("take",), ("put", 6))


def build(source, directory):
    path = directory / "packet.c"
    path.write_text(source, encoding="utf-8")
    binary = directory / "packet"
    subprocess.run(["cc", "-std=c17", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                    "-O2", path, "-o", binary], check=True, capture_output=True, timeout=30)
    return binary


class EffectOrderTests(unittest.TestCase):
    def test_recover_and_execute_packet(self):
        source = FIXTURE.read_text(encoding="utf-8")
        self.assertEqual(read(source), PACKET)
        emitted = write(recover_semantic(semantic_receipt(read(source))))
        self.assertEqual(read(emitted), PACKET)
        for text in (source, emitted):
            with self.subTest(authored=text == source), TemporaryDirectory() as temp:
                binary = build(text, Path(temp))
                for data in (b"", bytes((128,)), bytes((10, 3, 9)), bytes(range(255, -1, -1))):
                    left, right, last = (data + bytes(3))[:3]
                    wanted = bytes((left, right, (left - right) % 256, last))
                    result = subprocess.run([binary], input=data, capture_output=True, check=True, timeout=10)
                    self.assertEqual((result.stdout, result.stderr), (wanted, b""))

    def test_write_visibility_and_consumption(self):
        with TemporaryDirectory() as temp:
            binary = build(write(PACKET), Path(temp))
            with subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, bufsize=0) as proc:
                try:
                    for sent, reply in ((b"A", b"A"), (b"B", b"B\xff"), (b"C", b"C")):
                        proc.stdin.write(sent)
                        for expected in reply:
                            self.assertTrue(select.select([proc.stdout], [], [], 10)[0], "reply timed out")
                            self.assertEqual(proc.stdout.read(1), bytes((expected,)))
                    self.assertEqual(proc.communicate(timeout=10), (b"", b""))
                    self.assertEqual(proc.returncode, 0)
                finally:
                    if proc.poll() is None:
                        proc.kill()
            with TemporaryFile(buffering=0) as file:
                file.write(b"prefixABCtail")
                file.seek(6)
                reply = subprocess.run([binary], stdin=file, capture_output=True, check=True, timeout=10)
                self.assertEqual((reply.stdout, reply.stderr), (b"AB\xffC", b""))
                self.assertEqual(file.tell(), 9)
                self.assertEqual(file.read(), b"tail")

    def test_reordering_and_ambiguous_input(self):
        source = FIXTURE.read_text(encoding="utf-8")
        reordered = source.replace("diff(v_left, v_right)", "diff(v_right, v_left)")
        self.assertNotEqual(semantic_receipt(read(source))["closed_receipt"],
                            semantic_receipt(read(reordered))["closed_receipt"])
        with TemporaryDirectory() as temp:
            binary = build(write(read(reordered)), Path(temp))
            reply = subprocess.run([binary], input=b"ABC", capture_output=True, check=True, timeout=10)
            self.assertEqual(reply.stdout, b"AB\x01C")
        for mutation in (source.replace("diff(v_left, v_right)", "diff(take(), take())"),
                         source.replace("diff(v_left, v_right)", "diff(put(v_right), put(v_left))"),
                         source.replace("v_right", "undefined_binding", 1),
                         source.replace("fflush(stdout) == EOF", "0"),
                         source + "/* extra input */"):
            with self.subTest(mutation=mutation[-100:]), self.assertRaises(ValueError):
                read(mutation)
# ratios: loc_comments=70:1 imports_exports=7:2 calls_definitions=45:5
