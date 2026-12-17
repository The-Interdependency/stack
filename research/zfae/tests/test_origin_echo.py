"""Run python -m unittest discover -s research/zfae/tests with ORIGIN.md's pins."""
# === CHECKS ===
# id: boundary_construction
#   proves: zfae_origin_space
#   call: self::test_nested_origins_and_literal_spaces
#   mutates: none
#   cleanup: none
# id: boundary_decision
#   proves: zfae_origin_paths
#   call: self::test_full_path
#   mutates: none
#   cleanup: none
# === END CHECKS ===
import unittest
from fractions import Fraction as F
from functools import reduce
from operator import and_
from unittest.mock import patch

from english_gonol.lexical_grid import spelling as word, surfaces
from ucns import normal_grid as grid

import origin_echo as z
from competition import pair
from echo import retain


class OriginEchoTest(unittest.TestCase):
    def setUp(self):
        self.state = retain((word('dog'), word('dogs')))

    def test_nested_origins_and_literal_spaces(self):
        raw = pair(' cat ', '  ')
        chart = z._lift(raw, True, True)
        self.assertEqual(len(chart.frame), 3)
        self.assertEqual(chart.frame[0].turn, 0)
        self.assertEqual(chart.frame[0].radius, F(1, 8))
        self.assertEqual(surfaces(chart.frame[1].interior), '  cat ')
        self.assertEqual(surfaces(chart.frame[2].interior), '   ')
        self.assertEqual(surfaces(raw), ' cat   ')
        for p, child in zip(chart.frame[1:], raw, strict=True):
            local = z._lift(child.interior, True, True)
            self.assertEqual(p.interior, local.frame)
            self.assertEqual(p.interior[0].turn, 0)
            self.assertEqual(p.interior[0].radius, F(1, 2**len(p.interior)))
        self.assertNotEqual(chart.own, z._lift(raw, False, True).own)
        for j in range(12):
            extra = sum(p.radius**2 * z._lift(child.interior, True, True).total[j]
                        for p, child in zip(chart.frame[1:], raw, strict=True))
            self.assertEqual(chart.total[j], chart.own[j] + extra)

    def test_origin_changes_walk_without_adding_a_bearing(self):
        raw = word('cat')
        original = z._lift(raw, False, False)
        origin = z._lift(raw, True, False)
        space = z._lift(raw, False, True)
        both = z._lift(raw, True, True)
        self.assertEqual(origin.frame, raw)
        self.assertEqual(space.frame, both.frame)
        self.assertEqual([x.radius for x in both.frame[1:]], [x.radius for x in raw])
        self.assertNotEqual(both.frame[1].vector, raw[0].vector)
        self.assertEqual(original.own[4], 0)
        self.assertEqual(len({x.own[4] for x in (original, origin, space, both)}), 4)
        self.assertGreater(both.own[9], 0)
        self.assertEqual(both.own[5:7], space.own[5:7])

    def test_full_path(self):
        answers, (branch,) = z.evaluate(self.state, word('cat'))
        self.assertEqual(answers['origin_space'], ('closed', word('cats')))
        fields = branch['fields']
        self.assertEqual(len(fields), 5)
        self.assertTrue(all(len(f) == 13 for f in fields))
        for name, column in zip(z.LANES, zip(*fields), strict=True):
            self.assertEqual(reduce(and_, column), branch['paths'][name])
        allowed = reduce(and_, (mask for field in fields for mask in field))
        self.assertEqual(allowed, branch['paths']['origin_space'])
        self.assertTrue(allowed)
        self.assertLess(allowed, 1 << 4)
        # A single dissenting metric can remove paths. No majority fallback.
        actual = z._field
        def no_last_lane(axes, rays):
            return (*actual(axes, rays)[:-1], 0)
        with patch.object(z, '_field', no_last_lane):
            self.assertIsNone(z.infer(self.state, word('cat')).output)

    def test_memory_keeps_raw_text_and_repeats(self):
        self.assertEqual(z.infer(self.state, word(' cat')).output, word(' cats'))
        self.assertIsNone(z.infer(self.state, word('banana')).output)
        first = z.infer(self.state, word('cat'))
        self.assertEqual(first.state, retain((word('dog'), word('dogs')),
                                            (word('cat'), word('cats'))))
        self.assertEqual(z.infer(first.state, word('banana')).output, word('bananas'))
        double = grid.star((self.state[0].interior,)*2)
        _, details = z.evaluate(double, word('cat'))
        self.assertEqual(len(details), 2)
        self.assertEqual(details[0], details[1])

    def test_competing_outputs_and_storage_order(self):
        state = retain((pair('of', 'or'), pair('of', 'it')),
                       (pair('am', 'or'), pair('am', 'be')))
        result = z.infer(state, pair('um', 'or'))
        self.assertEqual(result.status, 'ambiguous')
        self.assertIs(result.state, state)
        self.assertIsNone(result.output)
        query = pair('if', 'or')
        self.assertEqual(z.infer(state[::-1], query[::-1]).output, pair('if', 'it'))
        with self.assertRaises(ValueError):
            z.infer(state, (query[0], query[1]._replace(vector=())))
