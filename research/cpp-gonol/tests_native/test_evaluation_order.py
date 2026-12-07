# ratios: loc_comments=39:61 imports_exports=6:5 calls_definitions=46:8
"""Compare native call traces, including calls skipped by Boolean operators."""
import sys
import unittest

from compiler_witness import run_fixed_witness
from cpp_gonol.ordered import emit_cpp, parse_cpp
from rust_gonol import native_program
from rust_gonol.ordered_python import parse_python


SOURCE = """def left() -> bool:
    return True

def right() -> bool:
    return True

def both(a: bool, b: bool) -> bool:
    return a and b

def fallback() -> bool:
    return False

def solve(enabled: bool) -> bool:
    return enabled and both(both(left(), right()), left() == right()) or fallback()
"""

# The observer is outside the delivered C++ module. GCC and Clang instrument
# native function entries, including calls made by the unmodified emitted code.
DRIVER = """
#include <cstring>
static char events[32];
static unsigned count;
extern "C" __attribute__((no_instrument_function))
void __cyg_profile_func_enter(void* address, void*) {
    using namespace ordered_functions;
    char event = 0;
    if (address == reinterpret_cast<void*>(&left)) event = 'L';
    if (address == reinterpret_cast<void*>(&right)) event = 'R';
    if (address == reinterpret_cast<void*>(&both)) event = 'B';
    if (address == reinterpret_cast<void*>(&fallback)) event = 'F';
    if (event && count < sizeof(events) - 1) events[count++] = event;
}
extern "C" __attribute__((no_instrument_function))
void __cyg_profile_func_exit(void*, void*) {}
int main() {
    const bool when_disabled = solve(false);
    events[count] = 0;
    if (when_disabled || std::strcmp(events, "F")) return 1;
    count = 0;
    const bool when_enabled = solve(true);
    events[count] = 0;
    return !when_enabled || std::strcmp(events, "EXPECTED");
}
"""
CALLS = "ordered_functions::left(), ordered_functions::right()"
NESTED = f"std::apply(ordered_functions::both, std::tuple{{{CALLS}}})"
COMPARISON = f"std::apply(std::equal_to<>{{}}, std::tuple{{{CALLS}}})"


class CppEvaluationOrderTests(unittest.TestCase):
    def test_python_and_compiled_cpp_agree_on_events(self):
        env = {}
        exec(SOURCE, env)
        symbols = {"left": "L", "right": "R", "both": "B", "fallback": "F"}
        def observe(frame, event, arg):
            if event == "call" and frame.f_globals is env and frame.f_code.co_name in symbols:
                calls.append(symbols[frame.f_code.co_name])
        for enabled, expected in ((False, "F"), (True, "LRBLRB")):
            calls = []
            profile = sys.getprofile()
            try:
                sys.setprofile(observe)
                result = env["solve"](enabled)
            finally:
                sys.setprofile(profile)
            self.assertIs(result, enabled)
            self.assertEqual("".join(calls), expected)

        # Use the same graph recovery and C++ reparse as the filename CLI.
        cpp = native_program.translate(SOURCE, source_language="python", target_language="cpp")
        self.assertEqual(parse_cpp(cpp), parse_python(SOURCE))
        run_fixed_witness(cpp, DRIVER.replace("EXPECTED", "LRBLRB"), "-finstrument-functions")

        # Both helpers return true. Swapping them changes just the trace.
        self.assertEqual(cpp.count(NESTED), 1)
        swapped = NESTED.replace(CALLS, "ordered_functions::right(), ordered_functions::left()")
        mutant = cpp.replace(NESTED, swapped)
        self.assertNotEqual(parse_cpp(mutant), parse_cpp(cpp))
        run_fixed_witness(mutant, DRIVER.replace("EXPECTED", "RLBLRB"), "-finstrument-functions")

    def test_unordered_cpp_origins_refuse_while_short_circuit_is_native(self):
        cpp = emit_cpp(parse_python(SOURCE))
        mutations = (
            (NESTED, f"ordered_functions::both({CALLS})", "argument call order unspecified"),
            (COMPARISON, "(ordered_functions::left() == ordered_functions::right())",
             "comparison operand call order unspecified"),
            ("#include <functional>\n#include <tuple>\n", "", "require functional and tuple headers"),
        )
        for before, after, refusal in mutations:
            with self.subTest(refusal=refusal):
                self.assertIn(before, cpp)
                with self.assertRaisesRegex(ValueError, refusal):
                    parse_cpp(cpp.replace(before, after))
        self.assertIn("&& std::apply", cpp)
        self.assertIn("|| ordered_functions::fallback()", cpp)

    def test_all_six_integer_comparisons_round_trip_and_run(self):
        for comparison in ("==", "!=", "<", ">", "<=", ">="):
            with self.subTest(comparison=comparison):
                source = ("def item(v: int) -> int:\n    return v\n\n"
                          f"def solve(a: int, b: int) -> bool:\n    return item(a) {comparison} item(b)\n")
                cpp = emit_cpp(parse_python(source))
                self.assertEqual(parse_cpp(cpp), parse_python(source))
                run_fixed_witness(cpp, f"int main() {{ return solve(2, 3) != (2 {comparison} 3); }}")
# ratios: loc_comments=39:61 imports_exports=6:5 calls_definitions=46:8
