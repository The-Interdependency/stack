# ratios: loc_comments=8:25 imports_exports=4:2 calls_definitions=19:4
"""Resolve each C++ call only when a matching declaration is visible in source."""
import unittest

from compiler_witness import run_fixed_witness

from cpp_gonol.ordered import emit_cpp, parse_cpp
from rust_gonol.ordered_python import parse_python


PYTHON = """def first(value: bool) -> bool:
    return second(value)

def second(item: bool) -> bool:
    return item
"""


class DeclarationTests(unittest.TestCase):
    def test_prototypes_preserve_the_value_program(self):
        program = parse_python(PYTHON)
        cpp = emit_cpp(program)
        proto = "bool second(bool item);"
        self.assertIn(proto, cpp)
        self.assertEqual(parse_cpp(cpp), program)
        self.assertEqual(parse_cpp(cpp.replace(proto, "bool second(bool ignored);")), program)
        self.assertNotIn("bool first(bool value);", cpp)
        run_fixed_witness(cpp, "int main() { return !ordered_functions::first(true) || ordered_functions::first(false); }")
        for edit, reason in (
            ("", "before declaration"),
            ("bool second(std::uint64_t item);", "conflicting declaration"),
            (proto + "\nbool missing(bool arg);", "without definition"),
        ):
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, reason):
                parse_cpp(cpp.replace(proto, edit))

    def test_self_call_does_not_need_a_forward_declaration(self):
        program = parse_python("def recur(x: bool) -> bool:\n    return x and recur(False)\n")
        cpp = emit_cpp(program)
        self.assertNotIn("bool recur(bool x);", cpp)
        run_fixed_witness(cpp, "int main() { return ordered_functions::recur(true) || ordered_functions::recur(false); }")
        self.assertEqual(parse_cpp(cpp), program)
# ratios: loc_comments=8:25 imports_exports=4:2 calls_definitions=19:4
