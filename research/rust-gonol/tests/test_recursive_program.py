# ratios: loc_comments=27:44 imports_exports=9:1 calls_definitions=29:4
"""Compile the public translator's self and mutual calls and perturb their base case."""
from itertools import product
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from rust_gonol.ordered_ir import validate
from rust_gonol.ordered_python import parse_python


SOURCE = Path(__file__).resolve().parents[1] / "fixtures/ordered_programs/recursive_flags.py"
RUST_DRIVER = """include!("values.rs");
fn main() {
    for step in [false, true] {
        for value in [false, true] {
            let result = solve(step, value);
            println!("{}{}", u8::from(result[0]), u8::from(result[1]));
        }
    }
}
"""
CPP_DRIVER = """#include "values.cpp"
#include <iostream>
int main() {
    for (bool step : {false, true}) {
        for (bool value : {false, true}) {
            const auto result = solve(step, value);
            std::cout << result.at(0) << result.at(1) << '\\n';
        }
    }
}
"""


class RecursiveProgramTests(unittest.TestCase):
    def test_definition_order_remains_the_default_for_other_readers(self):
        program = parse_python(SOURCE.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "previously declared helper"):
            validate(program)
        self.assertEqual(validate(program, forward_calls=True), program)

    def check_program(self, directory, source, expected):
        module = directory / "values.py"
        module.write_text(source, encoding="utf-8")
        roots = []
        for src, dst in (("values.py", "values.rs"), ("values.rs", "from_rust.py"),
                         ("values.rs", "values.cpp"),
                         ("values.cpp", "recovered.py")):
            out = subprocess.check_output([sys.executable, "-m", "rust_gonol", "translate",
                                           module.with_name(src), module.with_name(dst)], text=True)
            roots.append(out.strip())
        self.assertEqual(len(set(roots)), 1)
        for name in ("values.py", "from_rust.py", "recovered.py"):
            solve = runpy.run_path(str(module.with_name(name)))["solve"]
            result = [solve(*args) for args in product((False, True), repeat=2)]
            self.assertEqual(result, [[c == "1" for c in row] for row in expected])
        for ext, driver, cc, standard in (("rs", RUST_DRIVER, "rustc", "--edition=2021"),
                                           ("cpp", CPP_DRIVER, "g++", "-std=c++23")):
            main = directory / f"driver.{ext}"
            main.write_text(driver, encoding="utf-8")
            exe = directory / f"native_{ext}"
            subprocess.run([cc, standard, main, "-o", exe], capture_output=True, check=True)
            actual = subprocess.check_output([exe], text=True, timeout=10).splitlines()
            self.assertEqual(actual, expected)
        return roots[0]

    def test_all_boolean_inputs_and_mutation(self):
        # Each output position inverts value iff step is true. A mutation
        # removes the inversion from the direct recursion only.
        original = SOURCE.read_text(encoding="utf-8")
        changed = original.replace("not settle(False, value)", "settle(False, value)")
        with TemporaryDirectory() as plain, TemporaryDirectory() as mutated:
            root = self.check_program(Path(plain), original, ["00", "11", "11", "00"])
            new = self.check_program(Path(mutated), changed, ["00", "11", "01", "10"])
            self.assertNotEqual(root, new)
# ratios: loc_comments=27:44 imports_exports=9:1 calls_definitions=29:4
