"""Outcome-blind features for the Stack isotope experiment.

EPAC assigns identity p[Z] for 1 <= Z <= 118. Here p[N], p[A], their
relationships, particle products and residue coordinates are Stack hypotheses.
Neutral atoms use E = Z. Each row represents a nuclear ground state.
"""

from functools import lru_cache
from hashlib import sha256
from math import cos, gcd, isqrt, log, prod, sin, sqrt, tau

import numpy as np


PROTON_SHELLS = (2, 8, 20, 28, 50, 82)
NEUTRON_SHELLS = (*PROTON_SHELLS, 126)
ASSIGNMENT = (2, 3, 5)
CONTROL_ASSIGNMENT = (5, 3, 2)


@lru_cache(maxsize=None)
def factors(x):
    """Return ascending prime factors with multiplicity; 0 and 1 are special."""
    if x < 0:
        raise ValueError("counts must be nonnegative")
    result = []
    divisor = 2
    while x > 1 and divisor <= isqrt(x):
        while x % divisor == 0:
            result.append(divisor)
            x //= divisor
        divisor += 1
    if x > 1:
        result.append(x)
    return tuple(result)


def prime_table(length):
    """Include an absent ordinal sentinel at index zero."""
    primes = [0]
    candidate = 2
    while len(primes) <= length:
        if factors(candidate) == (candidate,):
            primes.append(candidate)
        candidate += 1
    return primes


def particle_product(electrons, protons, neutrons, assignment=ASSIGNMENT):
    """Exact integer, for nonnegative counts and three distinct prime labels."""
    counts = (electrons, protons, neutrons)
    if any(type(k) is not int or k < 0 for k in counts):
        raise ValueError("particle populations must be nonnegative integers")
    if (len(assignment) != 3 or len(set(assignment)) != 3
            or any(type(p) is not int or p < 2 or factors(p) != (p,) for p in assignment)):
        raise ValueError("three distinct prime labels required")
    return prod(p ** k for p, k in zip(assignment, counts))


@lru_cache(maxsize=None)
def permuted_rank(index):
    """Seeded permutation within blocks of 16 preserves broad count scale."""
    if index == 0:
        return 0
    block_start = 1 + 16 * ((index - 1) // 16)
    ranks = sorted(range(block_start, block_start + 16), key=_rank_key)
    return ranks[index - block_start]


def _rank_key(rank):
    return sha256(f"isotope-ordinal-control/1/{rank}".encode("ascii")).digest()


def residue_coordinates(counts, base):
    coordinates = []
    for count in counts:
        remainder = count % base
        angle = tau * remainder / base
        coordinates.extend((remainder, sin(angle), cos(angle)))
    return coordinates


def ordinal_coordinates(z_prime, n_prime, a_prime):
    return [z_prime, n_prime, a_prime, n_prime - z_prime, a_prime - (z_prime + n_prime)]


def _physics(z, n, a, binding):
    z_odd, n_odd = z % 2, n % 2
    asymmetry = (n-z)/a
    return [
        z, n, a, z_odd, n_odd, (1-z_odd-n_odd)/sqrt(a),
        min(abs(z-m) for m in PROTON_SHELLS),
        min(abs(n-m) for m in NEUTRON_SHELLS),
        n/z, asymmetry, asymmetry**2, a**(-1/3), z*(z-1)/a**(4/3), binding,
    ]


def _factor_coordinates(counts, width):
    # Separate zero, unit, and primes explicitly. Padding is never a factor.
    result = []
    for count in counts:
        fs = factors(count)
        result.extend((count == 0, count == 1, len(fs) == 1, len(fs), len(set(fs))))
        result.extend(fs + (0,) * (width-len(fs)))
    result.append(gcd(counts[0], counts[1]))
    return result


def feature_blocks(frame):
    """Return row-aligned float matrices, with no target fields inspected.

    The sorted factor slots cover even the longest factorization at the largest
    observed A. Nine slots per count suffice for this edition. A future release
    can grow the layout without truncating factors. Fit and test use the same
    design, computed before any fold is selected.
    """
    counts = frame[["Z", "N", "A"]].to_numpy(dtype=float)
    bindings = frame["binding_kev_per_nucleon"].to_numpy(dtype=float)
    if len(counts) == 0 or not np.isfinite(counts).all() or not np.isfinite(bindings).all():
        raise ValueError("nonempty finite counts and binding energies required")
    if not (counts == np.floor(counts)).all():
        raise ValueError("integer counts required")
    triples = [tuple(map(int, row)) for row in counts]
    if any(z < 1 or z > 118 or n < 0 or a != z+n for z,n,a in triples):
        raise ValueError("evaluated atoms require 1 <= Z <= 118, N >= 0 and A = Z+N")

    max_count = max(a for _, _, a in triples)
    width = max(9, max_count.bit_length()-1)
    primes = prime_table(((max_count+15)//16)*16)
    names = ("physics", "factors", "ordinals", "residue27", "residue360", "product",
             "control_ordinals", "control_residue27", "control_residue360", "control_product")
    blocks = {name: [] for name in names}
    for (z, n, a), binding in zip(triples, bindings):
        ns = (z, n, a)
        blocks["physics"].append(_physics(z,n,a,binding))
        blocks["factors"].append(_factor_coordinates(ns,width))
        blocks["ordinals"].append(ordinal_coordinates(*(primes[k] for k in ns)))
        blocks["control_ordinals"].append(ordinal_coordinates(*(primes[permuted_rank(k)] for k in ns)))
        for key, base in (("residue27",27), ("residue360",360), ("control_residue27",26),
                          ("control_residue360",359)):
            blocks[key].append(residue_coordinates(ns,base))
        blocks["product"].append([log(particle_product(z,z,n))])
        blocks["control_product"].append([log(particle_product(z,z,n,CONTROL_ASSIGNMENT))])
    return {name: np.asarray(rows, dtype=float) for name, rows in blocks.items()}
