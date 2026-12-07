# ratios: loc_comments=39:2 imports_exports=9:1 calls_definitions=19:3
"""Recover a C++23 byte program and compare its compiled observable output."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from rust_gonol.effect_order import recover_semantic, semantic_receipt


FORGE = Path(__file__).resolve().parents[1]
FIXTURE = FORGE / "fixtures/effect_order/packet.cpp"
# The standalone C++ suite also consumes the sibling C-family runtime.
with patch.object(sys, "path", [*sys.path, str(FORGE.parent / "c-gonol")]):
    from cpp_gonol.effect_order import read, write


class CppEffectOrderTests(unittest.TestCase):
    def test_authored_and_recovered_programs_copy_binary_data(self):
        authored = FIXTURE.read_text(encoding="utf-8")
        ops = (("take",), ("put", 0), ("take",), ("put", 2),
               ("diff", 1, 3), ("put", 4), ("take",), ("put", 6))
        self.assertEqual(read(authored), ops)
        recovered = write(recover_semantic(semantic_receipt(read(authored))))
        self.assertEqual(read(recovered), ops)
        cases = ((b"", bytes(4)), (bytes([255]), bytes([255, 0, 255, 0])),
                 (b"ABCtail", b"AB\xffC"), (b"\x00\x80\xff", b"\x00\x80\x80\xff"))
        with TemporaryDirectory() as directory:
            source = Path(directory) / "packet.cpp"
            binary = Path(directory) / "packet"
            for text in (authored, recovered):
                source.write_text(text, encoding="utf-8")
                subprocess.run([os.environ.get("CXX", "c++"), "-std=c++23", "-O2",
                                "-Wall", "-Wextra", "-Werror", "-pedantic-errors",
                                source, "-o", binary], check=True)
                for incoming, expected in cases:
                    result = subprocess.run([binary], input=incoming, capture_output=True, check=True)
                    self.assertEqual((result.stdout, result.stderr), (expected, b""))

    def test_competing_effects_and_reserved_cpp_names(self):
        source = FIXTURE.read_text(encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unordered operands"):
            read(source.replace("diff(v_left, v_right)", "diff(take(), take())"))
        with self.assertRaisesRegex(ValueError, "invalid or reused"):
            read(source.replace("v_left", "v_left__reserved"))
# ratios: loc_comments=39:2 imports_exports=9:1 calls_definitions=19:3
