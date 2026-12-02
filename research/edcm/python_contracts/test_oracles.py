import unittest
from pathlib import Path

from research.edcm.python_contracts.oracles import OracleError, collect


FIXTURES = Path(__file__).parent / "fixtures"


class SourceOracleTests(unittest.TestCase):
    def test_origin_lines_order_and_output_types(self):
        source = (FIXTURES / "receipt.py").read_text()
        for newline in ("\n", "\r\n", "\r"):
            with self.subTest(newline=newline):
                rows = collect(source.replace("\n", newline))
                self.assertEqual([row.function for row in rows], ["needs_refresh"] * 3)
                self.assertEqual([row.args[1] for row in rows],
                                 [{"base": "r1"}, {"base": "r2"}, {"other": "r2"}])
                self.assertEqual([row.expected for row in rows], [True, False, True])
                for row in rows:
                    self.assertIs(type(row.expected), bool)
                    self.assertIn(">>> needs_refresh", source.splitlines()[row.line - 1])

    def test_exception_examples_preserve_type_message_and_position(self):
        rows = collect((FIXTURES / "byte_order.py").read_text())
        self.assertEqual([r.expected for r in rows[:3]], [235, 50091, 65535])
        self.assertEqual([(r.args, r.exception, r.exception_message) for r in rows[3:]],
                         [((-1, 0), "ValueError", "octet out of range"),
                          ((0, 256), "ValueError", "octet out of range")])

    def test_source_is_never_imported(self):
        source = """raise RuntimeError("module must never run")
def example(value):
    '''Return the value.
    >>> example((1, None, False))
    (1, None, False)
    '''
    raise AssertionError("function body must never run")
"""
        result, = collect(source)
        self.assertEqual(result.expected, (1, None, False))
        self.assertEqual(result.line, 4)

    def test_raw_docstring_string_literal_is_decoded_once(self):
        source = r'''def is_newline(text):
    r"""Is the text a newline?
    >>> is_newline('\n')
    True
    """
    return text == '\n'
'''
        row, = collect(source)
        self.assertEqual(row.args, ("\n",))

    def test_no_examples_stays_empty(self):
        self.assertEqual(collect("def f(x):\n    return x\n"), [])

    def test_unsupported_example_never_hides_behind_valid_example(self):
        for expr, want in [
            ("f(2) # doctest: +SKIP", "2"),
            ("f(g())", "2"),
            ("f(x=2)", "2"),
            ("g(2)", "2"),
            ("f(2)", "f(2)"),
            ("f(2)", ""),
            ("f({1, 2})", "1"),
            ("f(2)", "Traceback (most recent call last):\n    ...\n    MyError: local"),
        ]:
            with self.subTest(expr=expr, want=want):
                source = f'def f(x):\n    """\n    >>> f(1)\n    1\n    >>> {expr}\n    {want}\n    """'
                with self.assertRaisesRegex(OracleError, "line 5:"):
                    collect(source)

    def test_shadowed_and_nested_examples_are_visible_errors(self):
        example = 'def f(x):\n    """\n    >>> f(1)\n    1\n    """\n    return x\n'
        for source in [example + "def f(x):\n    return 2\n",
                       "class C:\n" + "\n".join("    " + line for line in example.splitlines())]:
            with self.subTest(source=source), self.assertRaises(OracleError):
                collect(source)

    def test_generated_prompt_has_no_physical_line_identity(self):
        source = r'''def f(x):
    """Example\n>>> f(1)\n1"""
    return x
'''
        with self.assertRaisesRegex(OracleError, "physical source prompt"):
            collect(source)


if __name__ == "__main__":
    unittest.main()
