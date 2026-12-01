# ratios: loc_comments=93:29 imports_exports=7:5 calls_definitions=53:5
"""Formula, native membership, comparison and receipt-provenance witnesses."""
# === CHECKS ===
# id: edcm_coeff_function_formula
#   proves: edcm_coeff_transparent_functions
#   call: self::test_functions_and_typed_absence
#   mutates: none
#   cleanup: none
# id: edcm_coeff_all_pairs_exact
#   proves: edcm_coeff_comparison_counts
#   call: self::test_all_pair_census_matches_bruteforce
#   mutates: none
#   cleanup: none
# id: edcm_coeff_pair_native
#   proves: edcm_coeff_source_bound
#   call: self::test_exact_native_endpoints_and_joint
#   mutates: none
#   cleanup: none
# id: edcm_coeff_immutable_output
#   proves: edcm_coeff_output_guard
#   call: self::test_output_guard
#   mutates: tmp_path
#   cleanup: pytest fixture
# id: edcm_coeff_receipt_identity
#   proves: edcm_coeff_source_bound, edcm_coeff_comparison_counts
#   call: self::test_published_receipt
#   mutates: none
#   cleanup: none
# === END CHECKS ===
from hashlib import sha256
import gzip
import json
from pathlib import Path

import numpy as np
import pytest

from research.edcm import coefficient_functions as c


def test_functions_and_typed_absence():
    values=np.array([[[0,-1],[0,2],[2,4]],[[1,2],[-1,2],[1,0]]],float)
    result=c.axis_functions(values)
    assert result["signed_delta"].tolist()==[[0,3],[-2,0]]
    assert result["absolute_delta"].tolist()==[[0,3],[2,0]]
    assert result["interaction_product"].tolist()==[[0,-2],[-1,4]]
    assert result["joint_minus_mean"].tolist()==[[2,3.5],[1,-2]]
    assert np.isnan(result["bounded_relative_delta"][0,0])
    assert result["bounded_relative_delta"][0,1]==1
    assert result["bounded_relative_delta"][1,0]==-1
    assert np.isnan(c.vector_functions(np.zeros((1,3,2)))["relative_l2_delta"][0])


def test_all_pair_census_matches_bruteforce():
    v=np.array([0,2,2,np.nan,-4,np.nan,2,3],float)
    l=np.array([1,1,0,0,1,1,1,0])
    result=c.comparisons(v,l)
    positive=v[l==1]
    negative=v[l==0]
    pairs=[(p,n) for p in positive for n in negative if np.isfinite(p) and np.isfinite(n)]
    assert result["all_pairs"]==15 and result["observed_pairs"]==len(pairs)
    assert result["absent_pairs"]==15-len(pairs)
    assert result["positive_greater"]==sum(p>n for p,n in pairs)
    assert result["equal"]==sum(p==n for p,n in pairs)
    assert result["positive_less_direction_violation"]==sum(p<n for p,n in pairs)
    assert result["positive_label"]["negative"]==1 and result["positive_label"]["zero"]==1
    assert result["negative_label"]["typed_absence"]==1
    assert result["strict_separation_failures"]==sum(p<=n for p,n in pairs)
    assert c.comparisons(np.array([np.nan,1]),np.array([1,0]))["auc"] is None


def test_exact_native_endpoints_and_joint():
    c.m.initialize()
    task=(3,("A: é"," B\r\n\U0001f600","unused"),[(0,1,1),(1,0,0)])
    values,aux,labels,n,digest=c.task_observations(task)
    assert values.shape==(2,3,3,len(c.e.AXES)) and n==2 and len(digest)==64
    assert labels.tolist()==[1,0]
    assert np.array_equal(values[0,:,0],values[1,:,1])
    assert np.array_equal(values[0,:,1],values[1,:,0])
    assert np.allclose(values[:,1],values[:,0]/aux[:,0,:,None])
    # Reference cosines reproduce original score path, not pseudoinverse coefficients.
    expected=c.c.native_endpoint(task[1][0])[0]
    assert values[0,2,0,c.e.AXES.index("C")]==expected
    assert c.task_observations((3,("A: é"," B\r\n\U0001f600","changed unused"),[(0,1,1),(1,0,0)]))[-1]==digest


def test_output_guard(tmp_path):
    source=tmp_path/"source"
    source.mkdir()
    archive=tmp_path/"archive.zip"
    archive.write_bytes(b"pinned")
    roots={"molweni":source,"stac":archive,"anli":source}
    with pytest.raises(ValueError,match="inside source"):
        c.guard_output(source/"new",roots)
    with pytest.raises(ValueError,match="already exists"):
        c.guard_output(archive,roots)
    output=tmp_path/"report.json"
    assert c.guard_output(output,roots)==output


def test_published_receipt():
    path=c.HERE/"evidence"/"coefficient-functions-v1.json.gz"
    result=json.loads(gzip.decompress(path.read_bytes()))
    assert result["protocol_sha256"]==sha256(c.PROTOCOL_PATH.read_bytes()).hexdigest()
    assert result["instrument_sha256"]==sha256(Path(c.__file__).read_bytes()).hexdigest()
    assert result["canon_selection"] is None
    assert result.pop("receipt_sha256")==c.e.digest(result)
    for name in c.SOURCES:
        assert result["sources"][name]["reference_consistency"]["historical_consistency"]
        assert result["sources"][name]["joint_pair_occurrences"]==result["sources"][name]["positive"]+result["sources"][name]["negative"]


        source=result["sources"][name]
        d=source["descriptive"]
        all_stats=[]
        for family in d["coordinate_groups"].values():
            assert set(family["axes"])==set(c.json.loads(c.PROTOCOL_PATH.read_bytes())["axis_functions"])
            for axes in family["axes"].values():
                assert set(axes)==set(c.e.AXES)
                all_stats.extend(axes.values())
            all_stats.extend(family["whole_vector_coordinate_functions"].values())
        for ref in d["reference_origin_cosine"].values():
            all_stats.extend(ref.values())
        for native in d["native_auxiliary"].values():
            all_stats.extend(native.values())
        for item in all_stats:
            for label,n in (("positive_label",source["positive"]),("negative_label",source["negative"])):
                cls=item[label]
                assert cls["n"]==n
                assert sum(cls[k] for k in ("negative","zero","positive","typed_absence"))==n
                if cls["quantiles"] is not None:
                    assert cls["quantiles"]==sorted(cls["quantiles"])
            assert item["all_pairs"]==source["positive"]*source["negative"]
            assert item["absent_pairs"]+item["observed_pairs"]==item["all_pairs"]
            assert sum(item[k] for k in ("positive_greater","equal","positive_less_direction_violation"))==item["observed_pairs"]
            if item["auc"] is not None:
                assert item["auc"]==(item["positive_greater"]+item["equal"]*.5)/item["observed_pairs"]

# ratios: loc_comments=93:29 imports_exports=7:5 calls_definitions=53:5
