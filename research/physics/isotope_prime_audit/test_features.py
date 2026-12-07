from math import isclose, log, prod

import numpy as np
import pandas as pd
import unittest
from hashlib import sha256

from features import (
    feature_blocks, factors, particle_product, permuted_rank, prime_table,
    residue_coordinates,
)


def example():
    return pd.DataFrame({"Z": [1, 2, 6, 8, 118], "N": [0, 2, 8, 8, 176],
                         "A": [1, 4, 14, 16, 294],
                         "binding_kev_per_nucleon": [0, 7000, 7100, 7975, 7030]})


class FeaturesTest(unittest.TestCase):
    def test_ordinal_and_lossless_factorization(self):
        primes = prime_table(118)
        assert (primes[1], primes[6], primes[8], primes[118]) == (2,13,19,647)
        # Comma-separated EPAC p_Z table, blob b6a8248dafaca001df9e2283864dbefddef2d154.
        observed = ",".join(map(str,primes[1:])).encode("ascii")
        assert sha256(observed).hexdigest() == "4c88f6185fdf8e3dc68a7ac776c4892f5596ab33fb6fa78222fd8e47fe10a3f7"
        for n in range(1, 320):
            fs = factors(n)
            assert prod(fs) == n and fs == tuple(sorted(fs))
            assert all(all(p % k for k in range(2,p)) for p in fs)
        assert factors(0) == factors(1) == ()
        assert factors(144) == (2,2,2,2,3,3)
        for start in (1, 17, 33):
            ranks = list(range(start, start+16))
            perm = [permuted_rank(i) for i in ranks]
            assert sorted(perm) == ranks and perm != ranks


    def test_product_exact_and_control_symmetry(self):
        encoded = {(e,z,n): particle_product(e,z,n)
                   for e in range(5) for z in range(5) for n in range(5)}
        assert len(set(encoded.values())) == len(encoded)
        z, n = 118, 176
        exact = particle_product(z,z,n)
        assert exact == 6**z * 5**n == particle_product(z,z,n,(3,2,5))
        assert exact != particle_product(z,z,n,(5,3,2))
        assert isclose(log(exact), z*log(6)+n*log(5))
        with self.assertRaises(ValueError):
            particle_product(1,1,1,(2,3,3))


    def test_residues_pairing_and_shells(self):
        for b in (26,27,359,360):
            assert np.allclose(residue_coordinates((0,1,2),b), residue_coordinates((b,b+1,b+2),b))
        blocks = feature_blocks(example())
        assert blocks["physics"][1,5] == 0.5
        assert tuple(blocks["physics"][3,6:8]) == (0,0)
        assert blocks["physics"][3,8] == 1
        assert tuple(blocks["ordinals"][0,:3]) == (2,0,2)
        assert tuple(blocks["residue360"][-1,::3]) == (118,176,294)
        assert tuple(blocks["residue27"][-1,::3]) == (10,14,24)
        assert blocks["factors"][0,14] == 1   # hydrogen's zero neutrons
        for key, matrix in blocks.items():
            assert matrix.shape[0] == 5 and np.isfinite(matrix).all()
            assert np.array_equal(matrix[::-1], feature_blocks(example().iloc[::-1])[key])


    def test_outcome_blind_and_invalid_input(self):
        df = example()
        with_outcomes = df.assign(stable='bogus', decay_mode='?', log10_half_life_s=np.nan)
        for key, matrix in feature_blocks(df).items():
            np.testing.assert_array_equal(matrix, feature_blocks(with_outcomes)[key])
        for field, bad in (("Z",0), ("A",9), ("N",1.5), ("binding_kev_per_nucleon",np.nan)):
            broken = df.astype(float)
            broken.at[0,field] = bad
            with self.assertRaises(ValueError):
                feature_blocks(broken)
