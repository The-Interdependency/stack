# ratios: loc_comments=14:40 imports_exports=8:2 calls_definitions=25:5
"""Use named functions from another file and check adapter-local name collisions."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from rust_gonol import native_program
from rust_gonol.ordered_ir import semantic_bytes
from rust_gonol.ordered_program import read_python, read_rust, rust_to_python


_PYTHON = """def permitted(value: int, limit: int) -> bool:
    return value <= limit

def allowed(value: int, limit: int) -> bool:
    return permitted(value, limit)
"""

_RUST = """fn result(value: usize, other: usize) -> bool {
    return (value.clone() > other.clone());
}
"""


class NamedModuleTests(unittest.TestCase):
    def test_source_with_named_entry_links_to_native_callers(self):
        receipt = native_program.close(_PYTHON, source_language="python", profile="ordered")
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for language, filename, compiler, standard, driver in (
                ("rust", "policy.rs", "rustc", "--edition=2021",
                 'include!("policy.rs");\nfn main() { assert!(allowed(5, 5)); assert!(!allowed(6, 5)); }'),
                ("cpp", "policy.cpp", "g++", "-std=c++23",
                 '#include "policy.cpp"\nint main() { return !ordered_functions::allowed(5, 5) || '
                 'ordered_functions::allowed(6, 5); }'),
            ):
                with self.subTest(language=language):
                    module = native_program.emit(receipt, target_language=language)
                    (directory / filename).write_text(module, encoding="utf-8")
                    main = directory / ("driver" + Path(filename).suffix)
                    main.write_text(driver, encoding="utf-8")
                    binary = directory / "policy"
                    subprocess.run([compiler, standard, str(main), "-o", str(binary)],
                                   check=True, capture_output=True)
                    subprocess.run([str(binary)], check=True, capture_output=True)
                    reopened = native_program.close(module, source_language=language, profile="ordered")
                    self.assertEqual(receipt["closed_receipt"], reopened["closed_receipt"])

    def test_named_rust_entry_can_shadow_python_adapter_local(self):
        generated = rust_to_python(_RUST)
        self.assertEqual(semantic_bytes(read_python(generated)), semantic_bytes(read_rust(_RUST)))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "policy.py"
            path.write_text(generated, encoding="utf-8")
            for arguments, expected in ((b"[2,1]", b"true\n"), (b"[1,1]", b"false\n")):
                proc = subprocess.run([sys.executable, "-I", str(path), "-"], input=arguments,
                                      check=True, capture_output=True)
                self.assertEqual(proc.stdout, expected)

    def test_duplicate_user_entry_is_refused(self):
        with self.assertRaisesRegex(ValueError, "duplicate function name"):
            native_program.close(_PYTHON + _PYTHON, source_language="python", profile="ordered")
# ratios: loc_comments=14:40 imports_exports=8:2 calls_definitions=25:5
