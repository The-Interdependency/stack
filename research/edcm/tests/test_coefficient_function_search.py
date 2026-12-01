# ratios: loc_comments=88:33 imports_exports=4:5 calls_definitions=47:5
"""Exact independent-probe, law-family, alias and output-preservation witnesses."""
# === CHECKS ===
# id: coefficient_probe_independence_witness
#   proves: coefficient_independent_probe
#   call: self::test_independent_probe_and_nonlinear_falsifier
#   mutates: none
#   cleanup: none
# id: coefficient_family_exact_witness
#   proves: coefficient_family_recovery
#   call: self::test_frozen_finite_family_recovery
#   mutates: none
#   cleanup: none
# id: coefficient_alias_witness
#   proves: coefficient_observational_alias
#   call: self::test_frozen_finite_family_recovery
#   mutates: none
#   cleanup: none
# id: coefficient_rref_witness
#   proves: coefficient_family_recovery
#   call: self::test_rref_distinguishes_redundancy_inconsistency_and_unique_solution
#   mutates: none
#   cleanup: none
# id: coefficient_geometry_witness
#   proves: coefficient_geometry_boundary
#   call: self::test_geometry_scale_direction_and_undefined_denominator
#   mutates: none
#   cleanup: none
# id: coefficient_output_protection
#   proves: coefficient_readout_sealed
#   call: self::test_existing_output_and_alias_refused
#   mutates: filesystem
#   cleanup: tempdir_teardown
# === END CHECKS ===
from fractions import Fraction as Q
import sys

import pytest

from research.edcm import coefficient_function_search as c


def test_independent_probe_and_nonlinear_falsifier():
    pair = c.Pair(Q(7,3), Q(5,4), Q(-2,3), Q(1,4))
    values, h1, h2 = c.recover(pair)
    assert values == c.coefficient_vector(h1) == c.coefficient_vector(h2)
    assert len(values) == 11
    result = c.probe_controls(pair)
    assert result["independent_probe_rank"] == 11
    assert result["one_all_ones_direction_rank"] == 1
    assert result["null_alternative"]["first_vector"] != result["null_alternative"]["other_vector"]
    assert sum(result["null_alternative"]["first_vector"]) == sum(result["null_alternative"]["other_vector"])
    assert result["nonlinear_response"]["h_1_2_estimate"][0] - values[0] == Q(1,4)
    assert result["nonlinear_response"]["h_1_7_estimate"][0] - values[0] == Q(1,49)
    with pytest.raises(ValueError, match="zero probe step"):
        c.observe(pair, Q(0))


def test_rref_distinguishes_redundancy_inconsistency_and_unique_solution():
    A = [[Q(1), Q(1)], [Q(2), Q(2)], [Q(3), Q(3)]]
    result = c.eliminate(A, [[Q(2), Q(1)], [Q(4), Q(4)], [Q(6), Q(10)]])
    assert result["rank"] == 1
    assert result["models"][0]["standing"] == "exact_nonunique_on_basis"
    assert result["models"][0]["solution"] == [Q(2), Q(0)]
    assert result["models"][1]["standing"] == "inconsistent"
    assert result["nullspace"] == [[Q(-1), Q(1)]]
    B = [[Q(1), Q(0)], [Q(0), Q(1)], [Q(1), Q(1)]]
    result = c.eliminate(B, [[Q(2)], [Q(3)], [Q(5)]])
    assert result["rank"] == 2
    assert result["models"][0]["standing"] == "exact_unique_on_basis"
    assert result["models"][0]["solution"] == [Q(2), Q(3)]


def test_geometry_scale_direction_and_undefined_denominator():
    p = c.Pair(Q(2), Q(3), Q(1,2), Q(0))
    f = c.features(p)
    scale = c.features(c.Pair(Q(4), Q(6), Q(1,2), Q(2,3)))
    assert f["c"] == scale["c"] == Q(3,5)
    assert f["s"] == scale["s"] == Q(4,5)
    assert scale["raw_dot"] == 4*f["raw_dot"]
    assert scale["raw_wedge"] == 4*f["raw_wedge"]
    swap = c.varied_pairs(p)["swap"]
    assert swap.endpoints() == tuple(reversed(p.endpoints()))
    assert c.features(swap)["s"] == -f["s"]
    assert c.features(swap)["ratio_diff"] == -f["ratio_diff"]
    assert c.features(swap)["s_ratio_diff"] == f["s_ratio_diff"]
    zero = c.features(c.Pair(Q(0), Q(3), Q(1,2), Q(0)))
    assert zero["raw_dot"] == zero["raw_wedge"] == 0
    assert zero["c"] is None and zero["s"] is None
    assert c.quotient(Q(0), Q(3)) == {"standing":"defined", "value":Q(0)}
    assert c.quotient(Q(1), Q(0)) == {"standing":"undefined", "reason":"zero-denominator"}
    with pytest.raises(ValueError, match="positive radii"):
        c.oracle(c.Pair(Q(0), Q(3), Q(0), Q(0)))


def test_frozen_finite_family_recovery():
    report = c.experiment()
    assert report["discovery_points"] == 63
    assert report["validation_points"] == 36
    recovered = report["first_exact_discovery_representatives"]
    assert set(recovered) == set(c.CHANNELS)
    for j in c.CHANNELS[:10]:
        assert recovered[j]["standing"] == "exact_unique_on_basis"
        assert recovered[j]["validation_nonzero_errors"] == 0
    assert recovered["K11"]["standing"] == "outside_all_searched_candidate_families"
    assert report["families"]["mixed"]["rank"] == len(report["families"]["mixed"]["features"])
    for key in ("K04", "K07", "K09"):
        assert report["families"]["magnitude_only"]["channels"][key]["standing"] == "inconsistent"
    assert report["families"]["algebraic_redundancy"]["rank"] < len(report["families"]["algebraic_redundancy"]["features"])
    assert report["families"]["discovery_alias"]["rank"] + 1 == len(report["families"]["discovery_alias"]["features"])
    alias = report["finite_discovery_alias_control"]
    assert alias["training_identical"]
    assert alias["altered_heldout_errors"]["nonzero_count"] == 36
    assert report["algebraic_redundancy_control"]["exact_checks"] == 99
    assert report["controlled_trajectory"]["zero_boundary"]["normalized_direction"]["standing"] == "undefined"
    assert report["controlled_trajectory"]["zero_boundary"]["raw_dot"] == "0"
    assert report["canon_selection"] is None
    digest = report.pop("receipt_sha256")
    assert c.digest(report) == digest


def test_existing_output_and_alias_refused(monkeypatch, tmp_path):
    path = tmp_path / "existing.json"
    path.write_bytes(b"preserve exact historical bytes")
    alias = tmp_path / "alias.json"
    alias.symlink_to(path)
    dangling = tmp_path / "dangling.json"
    dangling.symlink_to(tmp_path / "absent.json")
    for target in (path, alias, dangling):
        monkeypatch.setattr(sys, "argv", ["coefficient_function_search", "--output", str(target)])
        with pytest.raises(FileExistsError):
            c.main()
    assert path.read_bytes() == b"preserve exact historical bytes"
    assert not (tmp_path / "absent.json").exists()

# ratios: loc_comments=88:33 imports_exports=4:5 calls_definitions=47:5
