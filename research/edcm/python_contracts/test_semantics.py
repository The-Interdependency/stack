"""Check the bounded reader against literal examples and native CPython behavior."""

from itertools import product
import unittest

from research.edcm.python_contracts.semantics import MAX_BITS, MAX_SOURCE, MAX_TEXT, MissingEntry, Unsupported, evaluate, prepare


def execute(source, args):
    # The comparison interpreter only receives fixed test sources in this file.
    namespace = {}
    exec(source, namespace)
    return namespace["f"](*args)


def outcome(call):
    try:
        result = call()
    except Exception as exc:
        return ("raised", type(exc), str(exc))
    return ("returned", type(result), result)


class SemanticsTests(unittest.TestCase):
    def test_admitted_values_match_independent_expectation_and_cpython(self):
        cases = [
            ("def f(a, b):\n x = a - b\n return x // b, x % b", (3, -2), (-3, -1)),
            ("def f(a, b): return a + b", (["a", "b"], ["a"]), ["a", "b", "a"]),
            ("def f(a, b): return a + b", ("ë", "e"), "ëe"),
            ("def f(a, b): return a * b", ("ab", 3), "ababab"),
            ("def f(a, b): return [a<b, a==b, a>b]", (("a",), ("b",)), [True, False, False]),
            ("def f(a): return [a[-1],len(a)]", ("ë🐍",), ["🐍", 2]),
            ("def f(a): return {'held': a.get('held', 'miss')} ", ({},), {"held": "miss"}),
            ("def f(a): return a['key'][0]", ({"key": [17]},), 17),
            ("def f(a): return not a, +a, -a", (True,), (False, 1, -1)),
            ("def f(a): return a or 3 // 0", ("kept",), "kept"),
            ("def f(a): return a and 3 // 0", ([],), []),
            ("def f(a): return 3 < a < 1 // 0", (0,), False),
            ("def f(a, b): return a in b, a not in b", ("e", "é"), (False, True)),
            ("def f(a): return a if a else 1 // 0", (7,), 7),
            ("def f(a, b=-7): return b - a", (3,), -10),
            ("def f(a, ws=' \\t'): return a in ws", ("\t",), True),
            ("def f(a, b=2, c=3): return [a,b,c]", (1, 9), [1, 9, 3]),
            ("def f(a):\n if a:\n  return\n a = 17", (False,), None),
            ("def f(a):\n if a:\n  return\n return 'after'", (True,), None),
        ]
        for source, args, expected in cases:
            with self.subTest(source=source):
                value = evaluate(source, "f", args)
                self.assertIs(type(value), type(expected))
                self.assertEqual(value, expected)
                self.assertEqual(outcome(lambda: value), outcome(lambda: execute(source, args)))

    def test_operator_grid_matches_cpython_or_declared_refusal(self):
        values = (None, False, True, -5, 0, 2, "", "x", [], ["x"], (), ("x",), {}, {"x": 2})
        operations = ("+", "-", "*", "//", "%", "==", "!=", "<", "<=", ">", ">=", "in", "not in", "and", "or")
        for op, a, b in product(operations, values, values):
            source = f"def f(a, b): return a {op} b"
            with self.subTest(op=op, a=a, b=b):
                measured = outcome(lambda: evaluate(source, "f", (a, b)))
                if op == "%" and type(a) is str:
                    self.assertEqual(measured[:2], ("raised", Unsupported))
                else:
                    self.assertEqual(measured, outcome(lambda: execute(source, (a, b))))

    def test_prepared_matches_direct_and_resets_locals_on_each_call(self):
        source = "def f(a, b=-3):\n if a: x = b\n return x"
        invoke = prepare(source, "f")
        for args in ((True,), (False, 9), (True, 2), (False,)):
            with self.subTest(args=args):
                self.assertEqual(outcome(lambda: invoke(args)), outcome(lambda: evaluate(source, "f", args)))
                self.assertEqual(outcome(lambda: invoke(args)), outcome(lambda: execute(source, args)))
        with self.assertRaises(Unsupported):
            prepare("def f(): return True or unrecognized()", "f")
        with self.assertRaises(Unsupported):
            invoke(["outside the tuple API"])

    def test_missing_entry_distinguishes_deleted_and_renamed_from_unsupported(self):
        for source in ("", "def renamed(a): return a", "def other(): return 4"):
            with self.subTest(source=source), self.assertRaises(MissingEntry) as failure:
                prepare(source, "f")
            self.assertEqual(failure.exception.args, ("f",))
        with self.assertRaises(Unsupported):
            prepare("import missing_profile", "f")
        with self.assertRaises(Unsupported):
            prepare("def f(): return 1", None)

    def test_positional_arity_and_defaults_match_cpython_exact_exceptions(self):
        signatures = ("", "a", "a,b", "a,b,c,d", "a=1", "a,b=2", "a=1,b=2", "a,b,c=3,d=4")
        for params in signatures:
            source = f"def f({params}): return 'called'"
            target = prepare(source, "f")
            for count in range(6):
                args = tuple(range(count))
                with self.subTest(signature=params, count=count):
                    self.assertEqual(outcome(lambda: target(args)), outcome(lambda: execute(source, args)))
        with self.assertRaises(Unsupported):
            prepare("def f(): return 1", "f")([])

    def test_domain_exceptions_preserve_cpython_type_and_message(self):
        cases = [
            ("def f(a): return 7 // a", (0,), ZeroDivisionError),
            ("def f(a): return a['a']", ({},), KeyError),
            ("def f(a): return a[5]", ([],), IndexError),
            ("def f(a): return a + 'a'", (2,), TypeError),
            ("def f(a): return a.get(1 // 0)", (None,), AttributeError),
            ("def f(a):\n if a: x = 2\n return x", (False,), UnboundLocalError),
            ("def f(a):\n if a: raise ValueError('octet out of range')\n return 0", (True,), ValueError),
            ("def f(a): raise TypeError(a)", ("A",), TypeError),
        ]
        for source, args, error in cases:
            with self.subTest(source=source):
                result = outcome(lambda: evaluate(source, "f", args))
                self.assertEqual(result[:2], ("raised", error))
                self.assertEqual(result, outcome(lambda: execute(source, args)))

    def test_module_builtins_rebinding_is_refused_and_local_binding_is_allowed(self):
        source = "def __builtins__(): return 0\ndef f(x): return len(x)"
        with self.assertRaises(TypeError):
            execute(source, ([1],))
        with self.assertRaises(Unsupported):
            prepare(source, "f")
        local = "def f(__builtins__): return len(__builtins__)"
        self.assertEqual(evaluate(local, "f", ([1],)), execute(local, ([1],)))

    def test_whole_module_rejects_unsupported_semantics(self):
        cases = [
            "def f():\n if True: return 1\n return unknown()",
            "def f(): return True or open('ignored')",
            "def f(): return 1\ndef g(): return missing",
            "global_value = 3\ndef f(): return global_value",
            "def f(): return 1\nimport os",
            "def f(x=open('ignored')): return x",
            "def f(x=[]): return x",
            "def f(x: int): return x",
            "@no_decorators\ndef f(): return 1",
            "def f(len): return len('x')",
            "def f(): return True\ndef len(x): return 0",
            "def f(): return 1\ndef f(): return 2",
            "def f(): return 42.0",
            "def f(): return {[]: 1, 'x': 1 // 0}",
            "def f(x): return True or {x: 1}",
            "def f(): return 1 << 20",
            "def f(): return [1,2][0:1]",
            "def f(): return {'x':1}.pop('x')",
            "def f():\n while True: return 3",
        ]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaises(Unsupported):
                    evaluate(source, "f", ())

    def test_limits_before_dispatch_and_on_intermediates(self):
        class Special:
            def __bool__(self):
                raise AssertionError("a custom value dispatched")

        cyclic = []
        cyclic.append(cyclic)
        for value in (Special(), cyclic, 1 << MAX_BITS, "x" * (MAX_TEXT + 1), {42: "str keys only"}):
            with self.assertRaises(Unsupported):
                evaluate("def f(a): return not a", "f", (value,))
        with self.assertRaises(Unsupported):
            evaluate("#" * MAX_SOURCE + "\ndef f(): return 1", "f", ())
        for expr in ('"a" * (10 ** 18)', '"a" * 99999999999', '[None] * 99999999999',
                     'x * x', '"%100000000s" % x'):
            with self.assertRaises(Unsupported):
                evaluate("def f(x): return " + expr, "f", (1 << (MAX_BITS - 1),))
