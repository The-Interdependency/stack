"""Allowed spins for five identical valence protons in p1/2 and g9/2.

The even Z=38 reference core and the 56 neutrons contribute total J=0 and
positive parity by assumption. All magnetic substates are retained; no
interaction energies, level ordering or transition matrix elements are inputs.
Angular momenta are encoded as twice their physical value to keep integers exact.
"""
import json
from collections import Counter
from itertools import combinations
from math import comb


def magnetic_counts(two_j, population):
    """Count antisymmetric orbital states at each doubled magnetic projection."""
    if not 0 <= population <= two_j + 1:
        raise ValueError("population outside orbital capacity")
    substates = range(-two_j, two_j + 1, 2)
    return Counter(sum(occupied) for occupied in combinations(substates, population))


def allowed_spins(p_population):
    """Map doubled total J to its multiplicity for p^k g^(5-k)."""
    p_counts = magnetic_counts(1, p_population)
    g_counts = magnetic_counts(9, 5 - p_population)
    counts = Counter()
    for p_projection, p_count in p_counts.items():
        for g_projection, g_count in g_counts.items():
            counts[p_projection + g_projection] += p_count * g_count
    # Each spin-J multiplet contributes once to every M from -J through +J.
    return {m: counts[m] - counts[m + 2] for m in range(1, max(counts) + 1, 2)
            if counts[m] > counts[m + 2]}


def valence_space():
    entries = []
    for k in range(3):
        spins = allowed_spins(k)
        entries.append({"p1_2": k, "g9_2": 5-k, "parity": "-" if k % 2 else "+",
                        "dimension": comb(2, k) * comb(10, 5-k),
                        "two_J_multiplicities": spins})
    return entries


def photon_multipoles(two_ji, pi, two_jf, pf):
    """Allowed E/M photon multipoles by angular momentum and parity."""
    if pi not in ("+", "-") or pf not in ("+", "-"):
        raise ValueError("parity must be + or -")
    if any(type(spin) is not int or spin < 0 for spin in (two_ji, two_jf)):
        raise ValueError("doubled spin must be a nonnegative integer")
    if (two_ji - two_jf) % 2:
        return []
    first = max(1, abs(two_ji-two_jf)//2)
    last = (two_ji+two_jf)//2
    return [("E" if (pi == pf) == (order % 2 == 0) else "M") + str(order)
            for order in range(first, last+1)]


if __name__ == "__main__":
    print(json.dumps(valence_space(), indent=2, sort_keys=True))
