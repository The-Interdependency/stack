import unittest
from math import comb

from valence import allowed_spins, magnetic_counts, photon_multipoles, valence_space


class TestValence(unittest.TestCase):
    def test_one_particle_and_closed_shell(self):
        self.assertEqual(magnetic_counts(1, 2), {0: 1})
        self.assertEqual(magnetic_counts(9, 1), dict.fromkeys(range(-9, 10, 2), 1))
        with self.assertRaises(ValueError):
            allowed_spins(3)

    def test_full_space(self):
        configurations = valence_space()
        self.assertEqual([case["dimension"] for case in configurations], [252, 420, 120])
        for case in configurations:
            multiplets = case["two_J_multiplicities"]
            self.assertEqual(sum((j2+1)*v for j2,v in multiplets.items()),
                             case["dimension"])
        self.assertEqual(sum(case["dimension"] for case in configurations), comb(12, 5))

    def test_candidate_states_and_same_occupancy_collision(self):
        g5, p1g4, p2g3 = valence_space()
        self.assertEqual([case["parity"] for case in (g5,p1g4,p2g3)], ["+", "-", "+"])
        self.assertIn(1, p1g4["two_J_multiplicities"])
        self.assertIn(7, p2g3["two_J_multiplicities"])
        self.assertIn(9, p2g3["two_J_multiplicities"])
        self.assertGreater(len(p1g4["two_J_multiplicities"]), 1)

    def test_ensdf_edges_minimum_and_parity_controls(self):
        # Use adopted level spins and parities; the evaluation uses some
        # of these transitions to assign the 7/2+ intermediate level.
        self.assertEqual(photon_multipoles(1, "-", 7, "+"), ["E3", "M4"])
        self.assertEqual(photon_multipoles(1, "-", 9, "+"), ["M4", "E5"])
        self.assertEqual(photon_multipoles(7, "+", 9, "+")[:2], ["M1", "E2"])
        self.assertEqual(photon_multipoles(1, "+", 7, "+")[0], "M3")
        self.assertEqual(photon_multipoles(1, "+", 9, "+")[0], "E4")
        self.assertEqual(photon_multipoles(0, "+", 0, "+"), [])
        self.assertEqual(photon_multipoles(1, "+", 2, "+"), [])
