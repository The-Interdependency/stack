# ratios: loc_comments=104:37 imports_exports=10:7 calls_definitions=50:7
"""Falsifiers for complete coefficient search, native relations and staged discovery."""
# === CHECKS ===
# id: coefficient_grid_complete
#   proves: coefficient_complete_family
#   call: self::test_complete_candidate_grid_and_nulls
#   mutates: none
#   cleanup: none
# id: coefficient_native_reversal
#   proves: coefficient_native_pair
#   call: self::test_native_feature_reversal_and_readouts
#   mutates: none
#   cleanup: none
# id: coefficient_separate_partitions
#   proves: coefficient_stage_separation
#   call: self::test_partition_and_control_gates_do_not_reselect
#   mutates: none
#   cleanup: none
# id: coefficient_context_sufficiency
#   proves: coefficient_context_collision
#   call: self::test_context_excluded_same_pair_input
#   mutates: none
#   cleanup: none
# id: coefficient_sealed_evidence
#   proves: coefficient_receipt_seal
#   call: self::test_sealed_receipt_contains_all_candidates
#   mutates: none
#   cleanup: none
# id: coefficient_no_replacement
#   proves: coefficient_receipt_seal
#   call: self::test_cli_output_refuses_existing_files
#   mutates: filesystem
#   cleanup: pytest_tmp_path
# === END CHECKS ===
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np
import pytest

from research.edcm import coefficient_relationship as c
from research.edcm import epicycle_projection as e


def test_complete_candidate_grid_and_nulls():
    grid=c.candidate_grid()
    n=len(c.FEATURES)
    assert len(grid)==2*n+math.comb(n,2)*3*4==2816
    assert len({tuple(tuple(v) for v in row["terms"]) for row in grid})==len(grid)
    for row in grid:
        assert len(row["terms"]) in (1,2)
        assert sum(abs(w) for _,w in row["terms"])==pytest.approx(1)
    features=np.array([0.4,np.nan]+[0.]*(n-2))
    selected=[{"terms":[[0,1]]},{"terms":[[0,.5],[1,.5]]}]
    scores=c.candidate_scores(features,selected)
    assert scores[0]==.4 and np.isnan(scores[1])


def test_native_feature_reversal_and_readouts():
    c.initialize()
    x,y="Independent example café.","Other independent example."
    xy=c.observe(x,y,"C")
    a=dict(zip(c.FEATURES,xy["forward"]["features"],strict=True))
    b=dict(zip(c.FEATURES,xy["reverse"]["features"],strict=True))
    symmetric=("magnitude_gap","scalar_product","direct_cosine","direct_distance",
               "residual_product","origin_weighted_dot","projected_complex_dot","support_jaccard")
    antisym=("delta","magnitude_delta","relative_delta","direct_cross",
             "origin_weighted_cross","projected_complex_cross","interaction_delta",
             "difference_origin","norm_delta","support_delta","joint_antisym")
    for key in symmetric:
        assert a[key]==pytest.approx(b[key],abs=1e-12)
    for key in antisym:
        assert a[key]==pytest.approx(-b[key],abs=1e-12)
    assert a["x_origin"]==pytest.approx(b["y_origin"],abs=1e-12)
    assert xy["forward"]["receipts"]["pair"]==xy["reverse"]["receipts"]["reversed_pair"]
    assert xy["maintained_forward"]["raw_round"]==f"A: {x}\nB: {y}"
    assert set(xy["maintained_forward"]["values"])==set(e.AXES)
    own=dict(zip(c.FEATURES,c.relationship_features(x,x,"C")["features"],strict=True))
    assert own["direct_cosine"]==pytest.approx(1.)
    assert own["difference_origin"] is None
    assert own["joint_antisym"]==0.


def synthetic_rows():
    # c0 strict on all discovery but fails held-out; c1 survives both base
    # partitions but loses one semantically unchanged formatting control.
    # c2 fails discovery despite perfect challenge. No real source labels used.
    rows=[]
    for i in range(6):
        variants=[]
        for v in ("base","format","unrelated_x","unrelated_y"):
            cells=[]
            for x in range(2):
                for y in range(2):
                    sign=1 if x!=y else -1
                    values=[sign*(1 if i<3 else -1),
                            sign*(-1 if i==4 and v=="format" else 1),
                            sign*(-1 if i<3 else 1)]+[0.]*(len(c.FEATURES)-3)
                    cells.append({"forward":{"features":values},"reverse":{"features":values},
                                  "maintained_forward":{"values":{"C":0.}}})
            variants.append({"id":v,"cells":cells})
        rows.append({"id":f"dummy-{i}","axis":"C","positive":"off-diagonal",
                     "partition":"discovery" if i<3 else "challenge","variants":variants})
    return rows


def test_partition_and_control_gates_do_not_reselect():
    grid=[{"terms":[[i,1]],"name":str(i)} for i in range(3)]
    stats=c.analyze_axis(synthetic_rows(),grid)
    assert stats["discovery_survivors"]==[0,1]
    assert stats["challenge_survivors"]==[1]
    assert stats["control_robust_survivors"]==[]
    assert stats["numeric_invariant_survivors"]==[]
    assert stats["failure_witnesses"]["first_failed_control_among_challenge_survivors"]==[
        {"candidate":1,"fixture":"dummy-4","variant":"format"}]
    assert stats["minimum_margin_by_fixture_variant_candidate"][0][0]==[2.,2.,-2.]
    assert stats["minimum_margin_by_fixture_variant_candidate"][4][1]==[-2.,-2.,2.]


def test_context_excluded_same_pair_input():
    c.initialize()
    # Distinct omitted referent assignments are not score arguments.
    states=[{"object":"A","positive":True},{"object":"B","positive":False}]
    observed=[c.observe("This is one example.","Another example.","I") for _ in states]
    assert states[0]["positive"]!=states[1]["positive"]
    assert e.digest(observed[0])==e.digest(observed[1])


def test_sealed_receipt_contains_all_candidates():
    sealed=Path(c.__file__).with_name("evidence")/"coefficient-relationship-v1.json.gz"
    receipt=json.loads(gzip.decompress(sealed.read_bytes()))
    stored=receipt.pop("receipt_sha256")
    assert stored==e.digest(receipt)
    assert receipt["protocol_sha256"]==sha256(c.PROTOCOL.read_bytes()).hexdigest()
    assert receipt["instrument_sha256"]==sha256(Path(c.__file__).read_bytes()).hexdigest()
    assert receipt["candidate_grid"]==c.candidate_grid()
    assert len(receipt["rows"])==24
    for axis,record in receipt["axis_reports"].items():
        assert axis in c.AXES
        assert len(record["minimum_margin_by_fixture_variant_candidate"])==6
        assert len(record["minimum_margin_by_fixture_variant_candidate"][0][0])==2816
        assert np.all(np.isin(record["challenge_survivors"],record["discovery_survivors"]))
    assert len(receipt["structural_controls"]["omitted_state_collisions"])==4
    assert receipt["canon_selection"] is None


def test_cli_output_refuses_existing_files(tmp_path,monkeypatch):
    out=tmp_path/"existing.json.gz"
    out.write_bytes(b"retain")
    monkeypatch.setattr(sys,"argv",["coefficient_relationship","--output",str(out)])
    monkeypatch.setattr(c,"experiment",lambda: pytest.fail("experiment ran despite existing output"))
    with pytest.raises(ValueError,match="output must be new"):
        c.main()
    assert out.read_bytes()==b"retain"
# ratios: loc_comments=104:37 imports_exports=10:7 calls_definitions=50:7
