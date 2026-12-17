"""Directed mechanical falsifiers. See ECHO.md for the replay environment."""
# === CHECKS ===
# id: check_joint_echo
#   proves: zfae_joint_echo
#   call: self::test_same_ray
#   mutates: none
#   cleanup: none
# id: check_echo_history
#   proves: zfae_feedback
#   call: self::test_feedback
#   mutates: none
#   cleanup: none
# === END CHECKS ===
import unittest
from unittest.mock import patch

from english_gonol.lexical_grid import spelling as word
from ucns import normal_grid as grid

from competition import pair
from echo import infer, retain
from echo_probe import evaluate


def competition():
    return retain((pair('of', 'or'), pair('of', 'it')),
                  (pair('am', 'or'), pair('am', 'be')))


class EchoTest(unittest.TestCase):
    def test_same_ray(self):
        memory = retain((word('Cairo'), word('Egypt')))
        e = infer(memory, word('Hanoi'))
        p, = e.branches
        self.assertTrue(p.mask('local_only'))
        self.assertTrue(p.mask('without_local'))
        self.assertFalse(p.mask('local_only') & p.mask('without_local'))
        self.assertEqual(p.mask(), 0)
        self.assertIsNone(e.output)
        self.assertIs(e.state, memory)

    def test_nested_competition(self):
        e = infer(competition(), pair('if', 'or'))
        self.assertEqual(e.output, pair('if', 'it'))
        self.assertEqual({p.proposal for p in e.branches},
                         {pair('if', 'it'), pair('if', 'be')})
        self.assertTrue(all(p.mask('local_only') for p in e.branches))
        self.assertEqual(sorted(p.mask() for p in e.branches), [0, 2])
        for p in e.branches:
            self.assertEqual(len(p.joints), 6)
            self.assertEqual(p.mask(), p.mask('local_only') & p.mask('without_local'))

    def test_ambiguity(self):
        memory = competition()
        e = infer(memory[::-1], pair('um', 'or'))
        self.assertEqual(e.status, 'ambiguous')
        self.assertIsNone(e.output)
        self.assertEqual(e.state, memory[::-1])

    def test_feedback(self):
        memory = retain((word('dog'), word('dogs')))
        e = infer(memory, word('cat'))
        self.assertEqual(e.output, word('cats'))
        self.assertEqual(len(e.state), 2)
        self.assertEqual(grid.separate(e.field), (word('cat'), memory))
        self.assertEqual(e.branches[0].mask('without_center'), 0)
        self.assertIsNone(infer(memory, word('hat')).output)
        self.assertEqual(infer(e.state, word('hat')).output, word('hats'))
        again = infer(e.state, e.output)
        self.assertEqual(grid.separate(again.field)[0], e.output)
        self.assertEqual(again.status, 'closed')

    def test_signed_normals(self):
        answers, reasons, _ = evaluate(('bank', 'pink', 'tree'))
        self.assertEqual(reasons, ['displacement'])
        self.assertEqual(answers['planar'][0], 'closed')
        self.assertEqual(answers['joint'][0], 'absent')

    def test_no_language_readout_in_operator(self):
        with patch('english_gonol.lexical_grid.surfaces', side_effect=AssertionError):
            memory = retain((word('men'), word('man')))
            event = infer(memory, word('pen'))
            self.assertEqual(event.output, word('pan'))
            self.assertNotEqual(infer(retain((word('man'), word('men'))),
                                      word('pen')).output, event.output)

    def test_order_support_and_multiplicity(self):
        x = pair('of', 'or')
        y = pair('of', 'it')
        query = pair('if', 'or')
        scrambled = tuple(s._replace(interior=s.interior[::-1]) for s in y[::-1])
        e = infer(retain((x, scrambled), (x, y)), query[::-1])
        self.assertEqual(len(e.branches), 2)
        self.assertEqual(e.branches[0], e.branches[1])
        self.assertEqual(e.output, infer(retain((x, y), (x, y)), query).output)
        self.assertEqual(len(grid.separate(e.field)[1]), 2)
        self.assertNotEqual(infer(competition(), pair('or', 'if')).output, pair('if', 'it'))
        with self.assertRaises(ValueError):
            infer(competition(), (query[0], query[1]._replace(vector=())))

    def test_nested_embedding_preserves_interiors(self):
        a = grid.sequence([word('ab')])
        b = pair('ab', 'cd')
        c = grid.sequence([word('xy')])
        reversed_storage = (b[0]._replace(interior=b[0].interior[::-1]), b[1])
        for frame in (b, reversed_storage):
            e = infer(retain((a, frame)), c)
            self.assertEqual(e.branches[0].proposal, pair('xy', 'cd'))

    def test_same_exit_does_not_erase_structure(self):
        a, b = word('ab'), word('ba')
        self.assertEqual(a[-1].turn, b[-1].turn)
        self.assertNotEqual(a[-1].vector, b[-1].vector)
        self.assertEqual(infer(retain((a, word('ba!'))), word('xy')).status, 'absent')
        e = infer(retain((a, b)), pair('a', 'b'))
        self.assertEqual(e.branches[0].reason, 'nesting')
        with self.assertRaises(ValueError):
            infer(grid.star((a,)), word('abc'))
