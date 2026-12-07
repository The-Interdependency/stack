"""Direct behavioral controls for operations introduced by the rule scorer."""

from copy import deepcopy
import unittest
from unittest.mock import patch

from research.edcm.python_contracts import semantics
from research.edcm.python_contracts.semantics import Unsupported, evaluate, prepare


class RuleSemanticsTests(unittest.TestCase):
    def agrees(self, source, args, expected):
        # Only literal programs in this test module enter CPython.
        namespace = {}
        exec(source, namespace)
        native = namespace["f"](*deepcopy(args))
        actual = evaluate(source, "f", args)
        self.assertIs(type(actual), type(native))
        self.assertEqual(actual, expected)
        self.assertEqual(actual, native)

    def test_nested_iteration_preserves_order_filter_arity_and_scope(self):
        source = """def f(xs):
    x = 'outside'
    rows = [(x, y) for x in xs for y in x if y != 'b']
    return rows, x, [x for x in x if x == 'e']
"""
        self.agrees(source, (["ca", "ba"],), ([("ca", "c"), ("ca", "a"), ("ba", "a")], "outside", ["e"]))
        self.agrees("def f(xs): return [(x, x) for x in xs for x in x]", (["ab"],), [("a", "a"), ("b", "b")])
        self.agrees("def f(xs):\n for x in xs:\n  if x: return x\n return 'empty'", ([0, 7, 9],), 7)

    def test_comprehension_targets_shadow_helpers_and_types_throughout_the_private_scope(self):
        examples = (
            "[x for x in [1] if h() for h in [0]]",
            "{'key': x for x in [1] for y in h() for h in [0]}",
            "any(x for x in [1] if isinstance(x, str) for str in [0])",
        )
        for expr in examples:
            source = "def h(): return [1]\ndef f(): return " + expr
            with self.subTest(expr=expr):
                namespace = {}
                exec(source, namespace)
                with self.assertRaises(UnboundLocalError):
                    namespace["f"]()
                with self.assertRaises(Unsupported):
                    prepare(source, "f")
        # The first iterable alone can call an outer helper of the same name.
        self.agrees("def h(): return [2]\ndef f(): return [h for h in h()]", (), [2])

    def test_generator_folds_short_circuit_and_keep_vacuous_truth(self):
        self.agrees("def f(xs): return all(1 // x for x in xs)", ([2, 0],), False)
        self.agrees("def f(xs): return any(1 // x for x in xs)", ([1, 0],), True)
        self.agrees("def f(xs): return all(x for x in xs), any(x for x in xs)", ([],), (True, False))
        source = "def f(xs): return tuple(x for x in xs if x)"
        self.agrees(source, ([0, 2, 2, 3],), (2, 2, 3))

    def test_ordered_mapping_updates_views_and_aliases(self):
        source = """def f(rows):
    table = {}
    view = table.values()
    kept = []
    alias = kept
    for key, value in rows:
        table[key] = value
        kept.append(key)
    return [*view], alias
"""
        self.agrees(source, ([("b", 0), ("a", 3), ("b", 9)],), ([9, 3], ["b", "a", "b"]))
        self.agrees("def f(xs): return len({(tuple(s for s in row), 'x'): row for row in xs})",
                    ([["a", "b"], ["a", "b"], ["b", "a"]],), 2)

    def test_internal_sets_support_scorer_observations_and_refuse_algebra_and_order(self):
        source = "def f(xs): return len(set(xs)), 'a' in set(xs), set(xs) == set(['a', 'b'])"
        self.agrees(source, (["b", "a", "a"],), (2, True, True))
        for expr in ("len(set(['a', 'b']) - set(['a']))", "set(['a']) < set(['a', 'b'])",
                     "set(['a', 'b']) >= set(['a'])", "[(set(['a']),)] < [(set(['a', 'b']),)]"):
            with self.subTest(expr=expr), self.assertRaises(Unsupported):
                evaluate("def f(): return " + expr, "f", ())

    def test_forward_helpers_get_fresh_bindings_and_real_exceptions(self):
        source = """def f(xs):
    return [label(x) for x in xs]
def label(x, suffix='!'):
    if not isinstance(x, str):
        raise ValueError('label must be a string')
    x = x.strip()
    return f'{x}{suffix}'
"""
        self.agrees(source, ([" α ", "ë"],), ["α!", "ë!"])
        with self.assertRaisesRegex(ValueError, "^label must be a string$"):
            evaluate(source, "f", (["ok", 1],))
        self.agrees("def f(): return h(3)\ndef h(x): return x + 1", (), 4)
        self.agrees("def f(str): return str", (8,), 8)
        self.agrees("def f(x): return any(x)\ndef any(x): return x+1", (3,), 4)

    def test_unreachable_or_unused_unsupported_operations_refuse_during_admission(self):
        sources = [
            "import sys\ndef f(): return 1",
            "def f(): return 1\ndef unused(): return open('outside')",
            "def f(): return False and [x.bad() for x in []]",
            "def f(h): return h(1)\ndef h(x): return x",
            "def f(): return 1\ndef h(): return j()\ndef j(): return h()",
            "def f(xs): return (x for x in xs)",
            "def f(xs): return any(x for x in xs if unknown())",
            "def f(xs): return [x for x in xs]\ndef unused():\n while False: pass",
            "def f(xs):\n if False: xs.append(1)\n return 1",
            "def f(d):\n if False: d['k'] = 4\n return d",
            "def f(s): return f'{s!r}'",
            "def f(xs): return sorted(xs)",
            "def f(xs): return xs.items()",
        ]
        for source in sources:
            with self.subTest(source=source), self.assertRaises(Unsupported):
                prepare(source, "f")

    def test_input_writes_internal_values_and_cycles_refuse(self):
        for source, args in (
            ("def f(x):\n store = []\n store = x\n store.append(1)\n return store", ([7],)),
            ("def f(x):\n d = {}\n d = x\n d['a'] = 9\n return d", ({"a": 1},)),
            ("def f(x):\n d = {}\n d['a'] = d\n return 1", (0,)),
            ("def f():\n xs = []\n xs.append(xs)\n return 1", ()),
            ("def f(xs): return [x for x in set(xs)]", (["x"],)),
            ("def f(xs): return set(xs)", (["x"],)),
            ("def f(d): return d.values()", ({"a": 1},)),
            ("def f(xs): return {tuple(x for x in xs): 1}", (["x"],)),
            ("def f(xs): return {tuple(x for x in row): 1 for row in xs}", ([["x"]],)),
            ("def f(xs): return len({(x,): 1 for x in xs})", ([3],)),
            ("def f():\n d = {'k': 1}\n for k in d: d['new'] = 1\n return d", ()),
            ("def f(x): return f'{x}'", (7,)),
        ):
            before = deepcopy(args)
            with self.subTest(source=source), self.assertRaises(Unsupported):
                evaluate(source, "f", args)
            self.assertEqual(args, before)

    def test_budget_is_shared_by_filtered_iterations_and_helpers_and_resets(self):
        source = """def f(xs):
    return [h(y) for x in xs for y in xs if y]
def h(x):
    return x+1
"""
        invoke = prepare(source, "f")
        with patch.object(semantics, "MAX_STEPS", 40):
            for xs in ([0] * 6, [1] * 3):
                with self.subTest(xs=xs), self.assertRaisesRegex(Unsupported, "budget"):
                    invoke((xs,))
                self.assertEqual(invoke(([1],)), [2])
        nested = "\n".join(f"def h{i}(): return h{i + 1}()" for i in range(17)) + "\ndef h17(): return 1"
        with self.assertRaisesRegex(Unsupported, "depth"):
            evaluate(nested, "h0", ())

    def test_user_objects_cannot_dispatch_new_primitives(self):
        class Never:
            def __iter__(self):
                raise AssertionError("input was iterated")
            def strip(self):
                raise AssertionError("input was dispatched")
        for source in ("def f(x): return x.strip()", "def f(x): return tuple(y for y in x)"):
            with self.subTest(source=source), self.assertRaises(Unsupported):
                evaluate(source, "f", (Never(),))
