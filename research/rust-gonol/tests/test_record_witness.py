# ratios: loc_comments=25:24 imports_exports=9:3 calls_definitions=19:4
"""Compile and execute a fixed by-value record recovered from its UCHC graph."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from rust_gonol import native_record as record
from rust_gonol.record_readers import parse_python, parse_rust


SOURCE = """from dataclasses import dataclass

@dataclass(frozen=True)
class Bounds:
    lower: int
    active: bool

def solve(bounds: Bounds, point: int) -> bool:
    return bounds.active and bounds.lower <= point
"""

RUST_RUNNER = """
fn main() {
    for (lower, active, point) in [(0, true, 0), (u64::MAX, true, u64::MAX),
                                    (u64::MAX, true, u64::MAX - 1), (0, false, 0)] {
        println!("{}", solve(Bounds { lower, active }, point));
    }
}
"""


class RecordWitnessTests(unittest.TestCase):
    def test_python_to_native_and_back_observe_uint64_boundaries(self):
        original = parse_python(SOURCE)
        saved = json.dumps(record.semantic_receipt(original))
        rust = record.emit_rust(record.recover_semantic(json.loads(saved)))
        reverse = parse_rust(rust)
        self.assertEqual(record.semantic_bytes(original), record.semantic_bytes(reverse))
        python = record.emit_python(record.recover_semantic(record.semantic_receipt(reverse)))
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "bounds.rs").write_text(rust + RUST_RUNNER, encoding="utf-8")
            subprocess.run([os.environ.get("RUSTC", "rustc"), "--edition=2021", "bounds.rs",
                            "-o", "bounds"], cwd=work, capture_output=True, check=True)
            native = subprocess.check_output([str(work / "bounds")], cwd=work, text=True)
            self.assertEqual(native.splitlines(), ["true", "true", "false", "false"])
            driver = """
for lower, active, point in [(0, True, 0), (2**64-1, True, 2**64-1),
                             (2**64-1, True, 2**64-2), (0, False, 0)]:
    print(solve(Bounds(lower, active), point))
"""
            (work / "bounds.py").write_text(python + driver, encoding="utf-8")
            output = subprocess.check_output([sys.executable, "-I", "bounds.py"], cwd=work, text=True)
            self.assertEqual(output.splitlines(), ["True", "True", "False", "False"])
# ratios: loc_comments=25:24 imports_exports=9:3 calls_definitions=19:4
