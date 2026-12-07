# ratios: loc_comments=27:63 imports_exports=6:1 calls_definitions=40:6
"""Exercise the source-only C++ reader and emitter against independent functions."""
from pathlib import Path
import unittest

from compiler_witness import run_fixed_witness
from cpp_gonol.ordered import emit_cpp, parse_cpp
from rust_gonol.ordered_ir import recover_semantic, semantic_bytes, semantic_receipt
from rust_gonol.ordered_python import parse_python


HERE = Path(__file__).resolve().parents[1]
FIXTURE = HERE / "fixtures" / "ordered" / "select_values.cpp"
PY_FIXTURES = HERE.parent / "rust-gonol" / "fixtures" / "ordered_programs"


class CppOrderedTests(unittest.TestCase):
    def test_recovered_cpp_program_runs_and_preserves_order(self):
        source = FIXTURE.read_text()
        program = parse_cpp(source)
        recovered = recover_semantic(semantic_receipt(program))
        emitted = emit_cpp(recovered)
        self.assertNotEqual(source, emitted)
        self.assertEqual(semantic_bytes(parse_cpp(emitted)), semantic_bytes(program))
        driver = """
int main() {
    std::vector<std::uint64_t> values{7, 5, 7, 2, 18446744073709551615ULL};
    std::vector<std::uint64_t> expected{7, 5, 7, 18446744073709551615ULL};
    return solve(values, 5, true) != expected || !solve(values, 0, false).empty();
}
"""
        run_fixed_witness(source, driver)
        run_fixed_witness(emitted, driver)

    def test_namespace_only_source_matches_legacy_entry_and_runs(self):
        legacy = FIXTURE.read_text()
        alias = "using ordered_functions::solve;\n"
        self.assertTrue(legacy.endswith(alias))
        source = legacy.removesuffix(alias)
        receipt = semantic_receipt(parse_cpp(source))
        self.assertEqual(receipt, semantic_receipt(parse_cpp(legacy)))
        emitted = emit_cpp(recover_semantic(receipt))
        self.assertTrue(emitted.endswith(alias))
        driver = """
int main() {
    auto result = ordered_functions::solve({0, 3, 1, 3}, 2, true);
    return result != std::vector<std::uint64_t>{3, 3};
}
"""
        run_fixed_witness(source, driver)
        run_fixed_witness(emitted, driver)

    def test_independent_typed_inputs(self):
        cases = [
            ("count_band.py", "return solve({0,4,6,4,7}, 4, 6) != 3;"),
            ("toggle_flags.py", "return solve({true,false}, true) != std::vector<bool>{false,false,true};"),
        ]
        for name, check in cases:
            with self.subTest(name=name):
                program = parse_python((PY_FIXTURES / name).read_text())
                source = emit_cpp(program)
                self.assertEqual(semantic_bytes(parse_cpp(source)), semantic_bytes(program))
                run_fixed_witness(source, "int main() {" + check + "}")

    def test_rejects_unsupported_source(self):
        source = FIXTURE.read_text()
        mutations = [
            ("#include <vector>", "#include <list>"),
            ("namespace ordered_functions", "#define enabled true\nnamespace ordered_functions"),
            ("ordered_functions::keep(", "keep("),
            ("auto value", "auto &value"),
            ("return selected;", "return values;"),
            ("value >= minimum", "value + minimum"),
            ("value >= minimum", "value >= 077ULL"),
            ("value >= minimum", "value >= 18446744073709551616ULL"),
            ("selected.push_back(value)", "selected.emplace_back(value)"),
            ("selected.push_back(value)", "values.push_back(value)"),
            ("selected", "mutable"),
            ("keep(", "offsetof("),
            ("using ordered_functions::solve;", "using namespace ordered_functions;"),
            ("using ordered_functions::solve;", "using ordered_functions::keep;"),
            ("using ordered_functions::solve;", "using other::solve;"),
            ("using ordered_functions::solve;", "using ordered_functions::solve; int extra;"),
            ("// The result", "// continuation\\\n// The result"),
        ]
        for old, new in mutations:
            with self.subTest(new=new):
                self.assertIn(old, source)
                with self.assertRaises(ValueError):
                    parse_cpp(source.replace(old, new))

    def test_refuse_unsupported_target_before_emission(self):
        programs = [
            "def solve(text: str) -> str:\n    return text\n",
            "def solve() -> list[int]:\n    return [1]\n",
            "def solve(mutable: bool) -> bool:\n    return mutable\n",
        ]
        for source in programs:
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "C\\+\\+"):
                emit_cpp(parse_python(source))
# ratios: loc_comments=27:63 imports_exports=6:1 calls_definitions=40:6
