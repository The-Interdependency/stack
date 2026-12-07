"""Replay the EPAC topology collision on separate checkouts (Python 3.12+).

    python -I epac_probe.py /path/to/epac /path/to/ucns

Both repositories must contain the commits below. The working trees are unused.
"""

import argparse
from collections import Counter
from dataclasses import replace
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace


EPAC = "39a1014394e9e1c413d66abebdc785011f5e7f18"
UCNS = "6eea1828a34ed8ec99879f8090ea5d48352d8c2d"


def export(repo, commit, paths, destination):
    """Only import from this pinned, freshly exported source."""
    content = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(repo), "archive", commit, "--", *paths]
    )
    with tarfile.open(fileobj=io.BytesIO(content)) as archive:
        archive.extractall(destination, filter="data")


def probe():
    from epac_atomic import atomic_number_ordinal_prime, atomic_record
    from epac_dimensional_arity import degree_relations
    from epac_join_term import construct_epac_join_tree, join_isomorphic, legacy_bag_projection
    from epac_periodic import _declared_nuclear_space
    from epac_subatomic.nuclear_harmonic_candidates import CANDIDATES, recurrence_test

    try:
        atomic_record(43)
    except ValueError as exc:
        tc_refusal = str(exc)
    else:
        raise AssertionError("Review the upstream atomic admission boundary")

    def graph(neutrons, spin_parity, excitation_kev):
        # Same symbol and occurrence for both levels, so names cannot leak the result.
        # The native lower-level helper accepts this synthetic record outside the table.
        row = SimpleNamespace(symbol="Tc", A=43 + neutrons, Z=43, proton_count=43,
                              neutron_count=neutrons, spin_parity=spin_parity,
                              excitation_kev=excitation_kev)
        return _declared_nuclear_space(row, atom_occurrence=0)

    ground = graph(56, "9/2+", 0)
    isomer = graph(56, "1/2-", 142.6836)
    other_isotope = graph(55, None, None)
    degrees = Counter(r.degree for r in degree_relations(ground))
    assert ground == isomer and ground != other_isotope
    assert len(ground.couplings) == 43 * 56 and degrees == {56: 43, 43: 56}

    candidate = next(c for c in CANDIDATES if c.candidate_id == "ground_state_spin_parity_symmetry")
    admitted = recurrence_test(candidate)
    assert admitted["He-4"] and not admitted["Li-7"]
    for state in ("Tc-99", "Tc-99m"):
        try:
            recurrence_test(replace(candidate, participants=(state,)))
        except KeyError as exc:
            assert exc.args == (state,)
        else:
            raise AssertionError(f"Review changed recurrence domain for {state}")

    base = construct_epac_join_tree()
    renamed = construct_epac_join_tree(identity_namespace="renamed")
    reseated = construct_epac_join_tree(s2_seating_order=("guest", "core", "vacancy"))
    assert join_isomorphic(base, renamed) and not join_isomorphic(base, reseated)
    assert legacy_bag_projection(base) == legacy_bag_projection(reseated)

    return dict(epac_commit=EPAC, ucns_commit=UCNS, element_ordinal=atomic_number_ordinal_prime(43),
                native_atomic_record_refusal=tc_refusal, oriented_edges=len(ground.couplings),
                degree_counts=dict(degrees), same_graph_for_two_levels=ground == isomer,
                same_graph_for_neutron_control=ground == other_isotope,
                tc_states_in_harmonic_table=False, id_rename_isomorphic=True,
                supplied_reseating_isomorphic=False, supplied_reseating_same_bag=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epac", type=Path)
    parser.add_argument("ucns", type=Path)
    args = parser.parse_args()
    if not sys.flags.isolated or not __debug__:
        parser.error("use python -I without -O")
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        export(args.epac, EPAC, ["*.py"], directory)
        export(args.ucns, UCNS, ["src/ucns"], directory)
        # Apply the two import-package directory mappings used by EPAC itself.
        (directory / "subatomic").rename(directory / "epac_subatomic")
        (directory / "data").rename(directory / "epac_data")
        sys.path[:0] = [str(directory), str(directory / "src")]
        print(json.dumps(probe(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
