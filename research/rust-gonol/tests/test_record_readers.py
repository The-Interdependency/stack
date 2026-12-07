# ratios: loc_comments=13:32 imports_exports=3:3 calls_definitions=15:6
"""Independent fixed-record Python/Rust module readers and fail-closed boundaries."""
import unittest

from rust_gonol.native_record import RecordProgram, emit_python, emit_rust, semantic_bytes
from rust_gonol.record_readers import parse_python, parse_rust


_PYTHON = """from dataclasses import dataclass
@dataclass(frozen=True)
class Limit:
    high: int
    active: bool
def solve(cap: Limit, n: int) -> bool:
    return not cap.active or n <= cap.high
"""
_RUST = """pub struct Limit {pub high: u64, pub active: bool}
pub fn solve(cap: Limit, n: u64) -> bool {
    return !cap.active || (n <= cap.high);
}
"""
_EXPECTED = RecordProgram("Limit", (("high", "int"), ("active", "bool")),
                          (("cap", "Limit"), ("n", "int")), "bool",
                          ("bool", "or", ("not", ("field", "cap", "active")),
                           ("cmp", "<=", ("var", "n"), ("field", "cap", "high"))))


class RecordReaderTests(unittest.TestCase):
    def test_independent_readers_and_emitted_modules(self):
        for parse, source in ((parse_python, _PYTHON), (parse_rust, _RUST),
                              (parse_python, emit_python(_EXPECTED)),
                              (parse_rust, emit_rust(_EXPECTED))):
            with self.subTest(source=source):
                self.assertEqual(semantic_bytes(parse(source)), semantic_bytes(_EXPECTED))

    def test_python_refusals(self):
        for old, new in (("frozen=True", "frozen=False"), ("class Limit:", "class Limit(object):"),
                         ("high: int", "high: int = 1"), ("n: int)", "n: int = 1)"),
                         ("cap.high", "cap.low"), ("n <= cap.high", "0 < n <= cap.high"),
                         ("n <= cap.high", "n.__index__()"), ("not cap.active", "not cap.high"),
                         ("dataclasses import", ".dataclasses import"), ("def solve", "@staticmethod\ndef solve"),
                         ("def solve", "print(1)\ndef solve"), ("-> bool", "-> int")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                parse_python(_PYTHON.replace(old, new))

    def test_rust_refusals(self):
        for old, new in (("pub high: u64", "pub high: usize"), ("cap: Limit", "cap: &Limit"),
                         ("pub struct", "#[repr(C)] pub struct"), ("cap.high", "cap.unknown"),
                         ("cap.high", "18446744073709551616u64"), ("cap.high", "12i64"),
                         ("pub fn", "pub unsafe fn"), ("return", "loop {} return"),
                         ("n <= cap.high", "n as u64 <= cap.high"), (";", "; n;")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                parse_rust(_RUST.replace(old, new))
# ratios: loc_comments=13:32 imports_exports=3:3 calls_definitions=15:6
