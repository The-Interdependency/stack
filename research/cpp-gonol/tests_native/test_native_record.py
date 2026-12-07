# ratios: loc_comments=15:30 imports_exports=4:1 calls_definitions=16:5
"""C++23 aggregate and scalar solve admission using an independently spelled source."""
import unittest

from compiler_witness import run_fixed_witness
from cpp_gonol.native_record import emit_cpp, parse_cpp
from rust_gonol.native_record import RecordProgram, recover_semantic, semantic_bytes, semantic_receipt


_CPP = """# include<cstdint>
struct Ticket { std :: uint64_t low; bool active; };
bool solve(Ticket a, std::uint64_t n) {
    return a.active && (n >= a.low);
}
"""


class NativeRecordTests(unittest.TestCase):
    def test_independent_source(self):
        expected = RecordProgram("Ticket", (("low", "int"), ("active", "bool")),
                                 (("a", "Ticket"), ("n", "int")), "bool",
                                 ("bool", "and", ("field", "a", "active"),
                                  ("cmp", ">=", ("var", "n"), ("field", "a", "low"))))
        self.assertEqual(semantic_bytes(parse_cpp(_CPP)), semantic_bytes(expected))
        self.assertEqual(semantic_bytes(parse_cpp(emit_cpp(expected))), semantic_bytes(expected))

    def test_original_and_recovered_aggregates_execute(self):
        program = recover_semantic(semantic_receipt(parse_cpp(_CPP)))
        for source in (_CPP, emit_cpp(program)):
            with self.subTest(source=source):
                run_fixed_witness(source, """
int main() {
    Ticket first{42, true};
    Ticket last{18446744073709551615ULL, true};
    return solve(first, 41) || !solve(first, 42) || !solve(last, last.low) ||
           solve(Ticket{0, false}, last.low);
}
""")

    def test_max_uint64_literal(self):
        source = _CPP.replace("a.low)", "18446744073709551615ULL)")
        self.assertEqual(parse_cpp(source).expression[-1][-1], ("literal", 2**64 - 1))

    def test_refusals(self):
        for old, new in (("<cstdint>", "<stdint.h>"), ("struct", "#define n 5\nstruct"),
                         ("Ticket a", "Ticket& a"), ("Ticket a", "Ticket *a"),
                         ("bool active", "volatile bool active"), ("low;", "low: 8;"),
                         ("n >= a.low", "a.low >= -1"), ("n >= a.low", "n >= 010ULL"),
                         ("n >= a.low", "n >= 18446744073709551616ULL"),
                         ("n >= a.low", "n >= a.nonexistent"),
                         ("return ", "return int(n) && "), ("}", "} int extra"),
                         ("a.active &&", "a.active &")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                parse_cpp(_CPP.replace(old, new))
# ratios: loc_comments=15:30 imports_exports=4:1 calls_definitions=16:5
