# ratios: loc_comments=56:5 imports_exports=4:1 calls_definitions=38:6
"""Exercise the two report readers against the actual bound scorer variables."""
import ast
from pathlib import Path
import unittest

from rust_gonol import scorer_report as report


class ReportTranslationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(report.__file__).with_name("program.py.template").read_text(encoding="utf-8")
        owner = next(fn for fn in ast.parse(source).body if getattr(fn, "name", None) == "identify")
        cls.rows = report.read_python(owner.body[-1].value)
        cls.body, cls.order = report.emit_rust(cls.rows)

    def test_repeated_case_counts_the_selected_operand_in_each_language(self):
        changed = tuple((k, op, "discovery" if k == "discovery_observations" else arg)
                        for k, op, arg in self.rows)
        for rows, expected in ((self.rows, 2), (changed, 1)):
            with self.subTest(expected=expected):
                body, order = report.emit_rust(rows)
                self.assertEqual(report.read_rust(body, order), rows)
                node = report.emit_python(rows)
                self.assertEqual(report.read_python(node), rows)
                # All non-count bindings here are inert. Repeated discovery
                # contexts have two raw observations but one distinct case.
                namespace = dict.fromkeys((r[2] for r in rows), ())
                namespace.update(discovery=[1], all_discovery=[1, 1])
                code = compile(ast.fix_missing_locations(ast.Expression(node)), "report", "eval")
                self.assertEqual(eval(code, {"__builtins__": {"len": len}}, namespace)
                                 ["discovery_observations"], expected)

    def test_consumed_rust_cases_and_still_available_input_rows(self):
        selected = self.body.replace("all_discovery.len()", "rows.len()")
        rows = report.read_rust(selected, self.order)
        self.assertIn(("discovery_observations", "length", "cases"), rows)
        self.assertIn('len(cases)', ast.unparse(report.emit_python(rows)))
        self.assertEqual(report.emit_rust(rows), (selected, self.order))
        with self.assertRaisesRegex(ValueError, "consumed"):
            report.read_rust(self.body.replace("all_discovery.len()", "cases.len()"), self.order)

    def test_order_is_derived_from_each_language_serializer(self):
        reversed_rows = tuple(reversed(self.rows))
        _, reverse_order = report.emit_rust(reversed_rows)
        # The map macro populates a serde_json::Map, while the separate order
        # table controls the actual serialized bytes. Either can be reordered.
        self.assertEqual(report.read_rust(self.body, reverse_order), reversed_rows)
        reverse_body, _ = report.emit_rust(reversed_rows)
        self.assertEqual(report.read_rust(reverse_body, self.order), self.rows)
        self.assertEqual(report.read_python(report.emit_python(reversed_rows)), reversed_rows)

    def test_report_schema_type_order_and_operation_refusals(self):
        for before, after in (
            ("all_discovery.len()", "discovery.len() + 1"),
            ("all_discovery.len()", "command()"),
            ('"reason": reason', '"status": status'),
            ('"status": status', '"status": reason'),
        ):
            with self.subTest(after=after), self.assertRaises(ValueError):
                report.read_rust(self.body.replace(before, after), self.order)
        with self.assertRaises(ValueError):
            report.read_rust(self.body, self.order.replace('"discovery_trace"', '"reason"'))
        for expression in ("foo(discovery)", "len(unknown)", "len(*discovery)", "len(x=discovery)"):
            node = report.emit_python(self.rows)
            node.values[6] = ast.parse(expression, mode="eval").body
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                report.read_python(node)
# ratios: loc_comments=56:5 imports_exports=4:1 calls_definitions=38:6
