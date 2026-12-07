# ratios: loc_comments=92:82 imports_exports=12:2 calls_definitions=124:13
"""Observable and refusal tests for the reusable typed-program boundary."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qualify_ordered import (
    MAX_UINT, PROGRAMS, PYTHON_EDITS, RUST_EDITS, goldens, invalid_inputs,
    matrix, observe, refusal_sources, replace_once, rust_origin_cases, rust_origin_source,
    semantic_corruptions, source, wire,
)
from rust_gonol import construct, replay
from rust_gonol.__main__ import main
from rust_gonol.ordered_ir import recover_semantic, semantic_bytes, semantic_receipt
from rust_gonol.ordered_program import python_to_rust, read_python, read_rust, rust_to_python


class OrderedProgramTests(unittest.TestCase):
    def test_golden_inventory_checks_distinct_functions_and_bounds(self):
        self.assertEqual(set(PROGRAMS), {"route_labels", "count_band", "toggle_flags"})
        for name in PROGRAMS:
            cases = goldens(name)
            self.assertTrue(cases)
            self.assertTrue(list(matrix(name)))
            self.assertTrue(invalid_inputs(name))
            self.assertEqual(len({key for key, _, _ in cases}), len(cases))
        self.assertIn(MAX_UINT, goldens("count_band")[3][1][0])
        self.assertNotEqual(wire(True), wire(1))

    def test_native_source_replays_and_reverse_reforwards(self):
        for name in PROGRAMS:
            with self.subTest(name=name):
                rust = python_to_rust(source(name))
                raw = rust.encode("utf-8")
                record = construct(raw, source_id=f"{name}.rs")
                self.assertEqual(replay(record, original=raw), raw)
                reverse = rust_to_python(raw.decode("utf-8"))
                self.assertEqual(python_to_rust(reverse), rust)
                from_python = read_python(source(name))
                from_rust = read_rust(rust)
                self.assertEqual(semantic_bytes(from_python), semantic_bytes(from_rust))
                self.assertEqual(semantic_bytes(from_rust), semantic_bytes(read_python(reverse)))

    def test_reverse_runs_in_isolation_on_every_hand_derived_case(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in PROGRAMS:
                rust = python_to_rust(source(name))
                output = directory / "reverse.py"
                output.write_text(rust_to_python(rust), encoding="utf-8")
                for key, args, value in goldens(name):
                    with self.subTest(name=name, case=key):
                        result = observe([sys.executable, "-I", str(output)], directory, wire(args))
                        self.assertEqual(wire(result), wire({"exit": 0, "value": value}))
                for key, raw in invalid_inputs(name):
                    with self.subTest(name=name, invalid=key):
                        result = observe([sys.executable, "-I", str(output)], directory, raw)
                        self.assertEqual(result, {"exit": 2, "diagnostic": True})

    def test_source_refusals_are_explicit(self):
        for key, text in refusal_sources().items():
            with self.subTest(key=key):
                with self.assertRaises(ValueError) as error:
                    python_to_rust(text)
                self.assertTrue(str(error.exception))
        rust = python_to_rust(source("route_labels"))
        with self.assertRaises(ValueError):
            rust_to_python(rust + "\nfn extra() {}\n")
        invalid = replace_once(rust, "(value.clone() == first.clone())",
                               "(value.clone() + first.clone())")
        with self.assertRaises(ValueError):
            rust_to_python(invalid)
        with self.assertRaises(ValueError):
            rust_to_python(replace_once(rust, "std::process::exit(2)", "std::process::exit(3)"))
        reverse = rust_to_python(rust)
        with self.assertRaises(ValueError):
            python_to_rust(replace_once(reverse, "_builtins.SystemExit(2)", "_builtins.SystemExit(3)"))

    def test_semantic_edits_at_both_boundaries_are_read(self):
        for name, python_edit in PYTHON_EDITS.items():
            original = source(name)
            rust = python_to_rust(original)
            changed_python = replace_once(original, *python_edit)
            changed_rust = replace_once(rust, *RUST_EDITS[name])
            with self.subTest(name=name):
                self.assertNotEqual(rust, changed_rust)
                self.assertEqual(python_to_rust(changed_python), changed_rust)
                self.assertEqual(python_to_rust(rust_to_python(changed_rust)), changed_rust)

    def test_new_function_names_and_body_are_not_fixture_matched(self):
        novel = """def classify(item: str, target: str) -> bool:
    return item != target

def solve(items: list[str], target: str) -> list[bool]:
    result: list[bool] = []
    for item in items:
        result.append(classify(item, target))
    return result
"""
        rust = python_to_rust(novel)
        self.assertEqual(python_to_rust(rust_to_python(rust)), rust)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            output = directory / "new.py"
            output.write_text(rust_to_python(rust), encoding="utf-8")
            report = observe([sys.executable, "-I", str(output)], directory, wire([["a", "b", "a"], "a"]))
        self.assertEqual(wire(report["value"]), wire([False, True, False]))

    def test_scalar_string_source_literals_replay_without_loss(self):
        literal = '☃\n\0"\\\t'
        novel = f"def solve() -> str:\n    return {literal!r}\n"
        rust = python_to_rust(novel)
        reverse = rust_to_python(rust)
        self.assertEqual(read_python(novel), read_rust(rust))
        self.assertEqual(python_to_rust(reverse), rust)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            output = directory / "new.py"
            output.write_text(reverse, encoding="utf-8")
            report = observe([sys.executable, "-I", str(output)], directory, wire([]))
        self.assertEqual(report["value"], literal)

    def test_semantic_closure_distinguishes_order_and_operator_edits(self):
        original = read_python("def solve(x: str, y: str) -> bool:\n    return x == y\n")
        rust = python_to_rust("def solve(x: str, y: str) -> bool:\n    return x == y\n")
        self.assertEqual(semantic_receipt(original), semantic_receipt(read_rust(rust)))
        changed = read_python("def solve(x: str, y: str) -> bool:\n    return y != x\n")
        self.assertNotEqual(semantic_receipt(original)["closed_receipt"], semantic_receipt(changed)["closed_receipt"])
        booleans = read_python("def solve() -> bool:\n    return True == True\n")
        integers = read_python("def solve() -> bool:\n    return 1 == 1\n")
        self.assertNotEqual(semantic_bytes(booleans), semantic_bytes(integers))
        self.assertNotEqual(semantic_receipt(booleans)["closed_receipt"],
                            semantic_receipt(integers)["closed_receipt"])

    def test_recovers_typed_program_from_geometry_and_rejects_corruption(self):
        program = read_python(source("route_labels"))
        record = semantic_receipt(program)
        encoded = json.dumps(record)
        recovered = recover_semantic(json.loads(encoded))
        self.assertEqual(semantic_bytes(recovered), semantic_bytes(program))
        for key, malformed in semantic_corruptions(record).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                recover_semantic(malformed)

    def test_independent_rust_function_source_reverses_without_canonical_spelling(self):
        native = rust_origin_source()
        reverse = rust_to_python(native)
        canonical = python_to_rust(reverse)
        self.assertNotEqual(native, canonical)
        self.assertEqual(semantic_bytes(read_rust(native)), semantic_bytes(read_rust(canonical)))
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            output = directory / "reversed.py"
            output.write_text(reverse, encoding="utf-8")
            for key, args, expected in rust_origin_cases():
                with self.subTest(key=key):
                    report = observe([sys.executable, "-I", str(output)], directory, wire(args))
                    self.assertEqual(wire(report["value"]), wire(expected))

    def test_cli_fresh_output_and_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            src = directory / "input.py"
            rust = directory / "output.rs"
            rev = directory / "reverse.py"
            src.write_text(source("count_band"), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                main(["translate-ordered", "python-to-rust", str(src), str(rust)])
                main(["translate-ordered", "rust-to-python", str(rust), str(rev)])
                original = rust.read_bytes()
                with self.assertRaises(SystemExit) as failed:
                    main(["translate-ordered", "python-to-rust", str(src), str(rust)])
                self.assertEqual(failed.exception.code, 1)
                self.assertEqual(rust.read_bytes(), original)
                bad = directory / "invalid.py"
                bad.write_text(refusal_sources()["alias-mutation"], encoding="utf-8")
                absent = directory / "absent.rs"
                with self.assertRaises(SystemExit) as refused:
                    main(["translate-ordered", "python-to-rust", str(bad), str(absent)])
                self.assertEqual(refused.exception.code, 1)
                self.assertFalse(absent.exists())
            self.assertEqual(python_to_rust(rev.read_text()), rust.read_text())


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=92:82 imports_exports=12:2 calls_definitions=124:13
