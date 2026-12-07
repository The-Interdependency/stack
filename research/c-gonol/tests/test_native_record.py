# ratios: loc_comments=16:58 imports_exports=6:1 calls_definitions=38:5
"""Native C17 witnesses and refusal cases for shared by-value record semantics."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from c_gonol.native_record import emit_c, parse_c
from rust_gonol.native_record import recover_semantic, semantic_bytes, semantic_receipt


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/native_record/within.c"
BODY = b"reading.enabled && reading.low <= probe && probe < reading.high"
DRIVER = b"""
int main(void) {
    struct Reading band = {UINT64_C(8), UINT64_MAX, true};
    if (!solve(band, UINT64_C(8)) || solve(band, UINT64_C(7))) return 1;
    if (solve(band, UINT64_MAX) || !solve(band, UINT64_MAX - 1)) return 2;
    band.enabled = false;
    return solve(band, UINT64_C(8)) ? 3 : 0;
}
"""


class NativeRecordTests(unittest.TestCase):
    def test_original_and_geometric_output_execute(self):
        source = FIXTURE.read_bytes()
        program = parse_c(source)
        self.assertEqual(program.fields, (("low", "int"), ("high", "int"), ("enabled", "bool")))
        emitted = emit_c(recover_semantic(semantic_receipt(program)))
        self.assertEqual(semantic_bytes(parse_c(emitted)), semantic_bytes(program))
        self.assertNotEqual(source, emitted)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.c"
            binary = path.with_suffix("")
            for unit in (source, emitted):
                path.write_bytes(unit + DRIVER)
                subprocess.run(["cc", "-std=c17", "-pedantic-errors", "-Wall", "-Wextra",
                                "-Werror", str(path), "-o", str(binary)], check=True)
                subprocess.run([str(binary)], check=True)

    def test_precedence_values_and_scalar_projection(self):
        source = FIXTURE.read_bytes()
        value = ("field", "reading", "enabled")
        left = ("cmp", "<", ("var", "probe"), ("literal", 18446744073709551615))
        result = parse_c(source.replace(BODY,
            b"!reading.enabled || true && probe < UINT64_C(18446744073709551615)"))
        self.assertEqual(result.expression,
                         ("bool", "or", ("not", value), ("bool", "and", ("literal", True), left)))
        self.assertEqual(parse_c(emit_c(result)), result)
        projection = parse_c(source.replace(b"bool solve", b"uint64_t solve")
                             .replace(BODY, b"reading.high"))
        self.assertEqual(projection.expression, ("field", "reading", "high"))
        self.assertEqual(parse_c(emit_c(projection)), projection)

    def test_constraints_and_complete_consumption(self):
        source = FIXTURE.read_bytes()
        for old, new in (
            (b"uint64_t high;", b"int high;"),
            (b"uint64_t high;", b"bool low;"),
            (b"uint64_t low;", b"uint64_t low[2];"),
            (b"Reading reading", b"Reading *reading"),
            (b"#include <stdint.h>", b"#define uint64_t unsigned"),
            (b"uint64_t probe", b"uint64_t *probe"),
            (b"reading.high;", b"reading.missing;"),
            (BODY, b"probe && reading.enabled"),
            (BODY, b"probe + UINT64_C(1) < reading.high"),
            (BODY, b"probe == UINT64_C(010)"),
            (BODY, b"probe == UINT64_C(18446744073709551616)"),
            (b"return ", b"reading.low = probe; return "),
            (b"#include <stdbool.h>", b"#include <stdbool.h>\n#define probe 1"),
            (b"struct Reading", b"union Reading"),
            (b"}\n", b"}\nint extra;\n"),
        ):
            with self.subTest(replacement=new), self.assertRaises(ValueError):
                parse_c(source.replace(old, new))

    def test_c_translation_phases_precede_admission(self):
        source = FIXTURE.read_bytes()
        physical = source.replace(b"return", b"ret??/\r\nurn")
        self.assertEqual(parse_c(physical), parse_c(source))
        with self.assertRaises(ValueError):
            parse_c(source.rstrip(b"\n"))
# ratios: loc_comments=16:58 imports_exports=6:1 calls_definitions=38:5
