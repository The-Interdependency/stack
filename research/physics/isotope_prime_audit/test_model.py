import unittest
import numpy as np

from model import (TAIL, classification_loss, equal_chain_losses, held_out_elements,
                   matching_shuffle, paired_interval, verdict)


class ModelChecks(unittest.TestCase):
    def test_exclusive_element_reservation(self):
        reserved = held_out_elements()
        self.assertEqual(len(set(reserved)), 30)
        for i, z in enumerate(reserved):
            self.assertLessEqual(4 * i + 1, z)
            self.assertLessEqual(z, min(4 * i + 4, 118))

    def test_test_only_class(self):
        np.testing.assert_allclose(classification_loss("decay_mode", np.array(["a"]),
            np.ones((2, 1)), np.array(["a", "b"])), [0, 2])
        np.testing.assert_allclose(classification_loss("stable", np.array([0]),
            np.ones((2, 1)), np.array([0, 1])), [0, 1])

    def test_joint_control_cannot_cross_split(self):
        x = np.arange(48).reshape(12, 4)
        train = np.arange(12) % 2 == 0
        shuffled = matching_shuffle(x, train)
        self.assertFalse(np.array_equal(shuffled, x))
        for mask in [train, ~train]:
            self.assertEqual({tuple(r) for r in shuffled[mask]}, {tuple(r) for r in x[mask]})

    def test_element_weight_and_paired_sign(self):
        means = equal_chain_losses(np.array([0, 0, 0, 4]), np.array([2, 2, 2, 3]))
        self.assertEqual(means.mean(), 2)
        interval = paired_interval(means + 1, means, np.array([[0, 0], [0, 1], [1, 1]]))
        self.assertEqual(interval, {"gain": 1, "lower": 1, "upper": 1})

    def test_bootstrap_quantile_uses_paired_draws(self):
        draws = np.array([[0, 0], [0, 1], [1, 1]])
        interval = paired_interval(np.array([3, 4]), np.array([4, 1]), draws)
        self.assertAlmostEqual(interval["gain"], 1)
        self.assertAlmostEqual(interval["lower"], -1 + 4 * TAIL)
        self.assertAlmostEqual(interval["upper"], 3 - 4 * TAIL)

    def test_decision_gates(self):
        pos = {"lower": 0.06, "upper": 0.08, "gain": 0.07}
        self.assertEqual(verdict(pos, pos, 0.05, 30, 0), "SURVIVED")
        self.assertEqual(verdict(pos, pos, 0.09, 30, 0), "FALSIFIED")
        self.assertEqual(verdict(pos, pos, 0.05, 30, 0.08), "UNRESOLVED")
        self.assertEqual(verdict(pos, pos, 0.05, 9, 0), "UNRESOLVED")
