# ratios: loc_comments=169:73 imports_exports=8:15 calls_definitions=103:15
"""Executable falsifiers for the numerical coordinate instrument."""
# === CHECKS ===
# id: check_edcm_origin_basis_identifiability
#   proves: edcm_coefficient_basis_identity
#   call: self::test_nonorthogonal_dual_recovers_known_coordinates
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_nullspace
#   proves: edcm_coefficient_basis_identity
#   call: self::test_rank_deficient_nullspace_and_unit_conversion
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_ratio_absence
#   proves: edcm_coefficient_typed_inverse
#   call: self::test_typed_ratios_and_scale_inversion
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_off_support
#   proves: edcm_coefficient_reconstruction
#   call: self::test_off_support_residual_is_not_discarded
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_zero_norm
#   proves: edcm_coefficient_typed_inverse
#   call: self::test_zero_full_field_refuses_normalization
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_scale_rotation
#   proves: edcm_coefficient_transformations
#   call: self::test_common_rotation_and_signed_uniform_scale
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_native_local_scale
#   proves: edcm_coefficient_transformations
#   call: self::test_native_root_scale_is_not_global_recursive_scale
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_receipt_preservation
#   proves: edcm_coefficient_provenance
#   call: self::test_existing_receipt_cannot_be_overwritten
#   mutates: filesystem
#   cleanup: temporary_directory_teardown
# id: check_edcm_origin_output_checkout
#   proves: edcm_coefficient_provenance
#   call: self::test_new_output_inside_checkout_refused
#   mutates: filesystem
#   cleanup: temporary_directory_teardown
# id: check_edcm_origin_native_fixture_receipt
#   proves: edcm_coefficient_basis_identity, edcm_coefficient_reconstruction, edcm_coefficient_transformations
#   call: self::test_frozen_native_coefficient_fixture_census
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_rank_scaling
#   proves: edcm_coefficient_basis_identity
#   call: self::test_raw_column_scale_rank_mismatch
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_off_support_only
#   proves: edcm_coefficient_reconstruction
#   call: self::test_off_support_only_is_defined_but_unrepresented
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_invalid_observation
#   proves: edcm_coefficient_reconstruction
#   call: self::test_invalid_observation_refuses
#   mutates: none
#   cleanup: none
# id: check_edcm_origin_preflight
#   proves: edcm_coefficient_provenance
#   call: self::test_duplicate_or_existing_summary_refuses_before_write
#   mutates: filesystem
#   cleanup: temporary_directory_teardown
# === END CHECKS ===
import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest
from research.edcm import origin_coefficients as q
from research.edcm import epicycle_projection as e


def full_rank_basis():
    support = tuple(((i,), "ray") for i in range(6))
    matrix = np.eye(12, 11)
    matrix[0, 1] = 0.75
    matrix[:, 2] *= 3
    return q.Basis.from_matrix(support, matrix)


def test_nonorthogonal_dual_recovers_known_coordinates():
    b = full_rank_basis()
    c = np.arange(-5., 6.)
    x = b.B @ c
    values = q.operators(b, x)
    assert b.rank == 11
    assert np.allclose(values["dual_signed"]["coefficients"], c, atol=1e-10)
    assert np.allclose(np.asarray(values["dual_raw"]["coefficients"])*b.column_norms, c, atol=1e-10)
    assert not np.allclose(values["direct_signed"]["coefficients"], c)
    assert values["dual_signed"]["full_residual"] < 1e-10
    assert values["direct_signed"]["full_residual"] > 0.1


def test_rank_deficient_nullspace_and_unit_conversion():
    support = (((), "additive"),)
    matrix = np.array([[i+1 for i in range(11)], [1 if i%2==0 else -1 for i in range(11)]], dtype=float)
    b = q.Basis.from_matrix(support, matrix)
    z = b.V[:,-1]
    c = np.arange(-5., 6.)
    assert b.rank == 2
    assert np.linalg.norm(z) > .99
    assert np.allclose(b.B @ (c+z), b.B @ c, atol=1e-10)
    result = q.operators(b,b.B @ c)
    dual = np.asarray(result["dual_signed"]["coefficients"])
    raw = b.column_norms*np.asarray(result["dual_raw"]["coefficients"])
    assert not np.allclose(dual, raw)
    assert np.allclose(b.B @ dual, b.B @ raw)
    assert result["dual_signed"]["unpenalized_coordinate_uniqueness"] == "NA_RANK_DEFICIENT"
    assert b.record()["condition_full_column"] is None


def test_typed_ratios_and_scale_inversion():
    c = np.array([2., -4., 0., 1e-14] + [1.]*7)
    output = q.typed_ratios(c)
    assert output["inverse"][:4] == [.5, -.25, None, None]
    assert output["ratio_matrix"][0][:4] == [1., -.5, None, None]
    assert output["ratio_matrix"][2][0] == 0.
    assert output["denominator_status"][2] == "NA_ZERO_OR_NEAR_ZERO"
    scaled = q.typed_ratios(-2*c)
    assert scaled["ratio_matrix"] == output["ratio_matrix"]
    assert scaled["inverse"][:4] == [-.25, .125, None, None]
    absent = q.typed_ratios(None)
    assert absent["inverse"] == [None]*11
    assert absent["denominator_status"] == ["NA_COEFFICIENT"]*11


def test_off_support_residual_is_not_discarded():
    b = full_rank_basis()
    x = b.B[:,0]
    values = q.operators(b,x,3)
    assert values["dual_signed"]["support_residual"] < 1e-10
    assert values["dual_signed"]["full_residual"] == pytest.approx(3)
    assert values["dual_signed"]["relative_residual"] == pytest.approx(3/math.sqrt(10))
    assert values["dual_relative"]["full_residual"] == pytest.approx(3/math.sqrt(10))


def test_zero_full_field_refuses_normalization():
    b = full_rank_basis()
    outputs = q.operators(b,np.zeros(12))
    assert outputs["direct_cosine"]["coefficients"] == [None]*11
    assert outputs["dual_relative"]["coefficient_status"] == "NA_ZERO_FULL_NORM"
    assert outputs["dual_signed"]["coefficients"] == [0.]*11
    assert outputs["dual_signed"]["ratios"]["inverse"] == [None]*11
    assert outputs["dual_signed"]["relative_residual"] is None
    assert outputs["dual_signed"]["full_residual"] == 0


def test_common_rotation_and_signed_uniform_scale():
    b = full_rank_basis()
    x = b.B @ np.arange(-5.,6.)
    original = q.operators(b,x)
    rotated_basis = q.Basis.from_matrix(b.support,q.common_rotation(b.A,.37))
    changed = q.operators(rotated_basis,q.common_rotation(x,.37))
    scaled = q.operators(b,-3*x)
    for op in q.OPS:
        name=op["id"]
        assert q.close(original[name]["coefficients"],changed[name]["coefficients"])
        factor = -1 if op["target"]=="unit_full_x" else -3
        assert q.close(factor*np.asarray(original[name]["coefficients"]),scaled[name]["coefficients"])


def test_native_root_scale_is_not_global_recursive_scale():
    e.verify_producers()
    specs=e.origin_specs()
    spec=specs["C"]
    source="edcm:metric-origin:"+spec["canonical_id"]
    _,original=e.construct_terms(spec["terms"],source)
    _,scaled=e.construct_terms(spec["terms"],source,radius=2)
    original_field=e.build_views(original)["recursive"]
    scaled_field=e.build_views(scaled)["recursive"]
    expected=q.local_scale_prediction(original_field,2)
    assert scaled_field.keys()==expected.keys()
    assert scaled.endpoint.record()==original.endpoint.scaled(2).record()
    assert scaled.additive_resultant.record()==original.additive_resultant.scaled(2).record()
    assert q.close([v.value for v in scaled_field.values()],[expected[k] for k in scaled_field])
    assert not q.close([v.value for v in scaled_field.values()],[2*original_field[k].value for k in scaled_field])


def test_existing_receipt_cannot_be_overwritten():
    with TemporaryDirectory() as directory:
        path=Path(directory)/"sealed.json"
        path.write_bytes(b"immutable")
        with pytest.raises(FileExistsError):
            q.fresh_output(path,b"replacement")
        assert path.read_bytes()==b"immutable"



def test_new_output_inside_checkout_refused():
    with TemporaryDirectory() as directory:
        subprocess.run(["git","init","-q",directory],check=True)
        path=Path(directory)/"new.json"
        with pytest.raises(ValueError,match="outside Git repositories"):
            q.fresh_output(path,b"candidate")
        assert not path.exists()


def test_frozen_native_coefficient_fixture_census():
    report=q.run()
    assert report["receipt_sha256"]==e.digest({k:v for k,v in report.items() if k!="receipt_sha256"})
    assert report["axis_order"]==list(q.AXES)
    assert len(report["native_fixtures"])==55
    for fixture in report["native_fixtures"]:
        assert e.digest(fixture["native_packet"])==fixture["native_packet_sha256"]
        assert set(fixture["views"])==set(q.p["views"])
        for view in fixture["views"].values():
            assert len(view["operators"])==len(q.OPS)
            for result in view["operators"].values():
                assert len(result["coefficients"])==11
                assert len(result["ratios"]["inverse"])==11
                assert len(result["ratios"]["ratio_matrix"])==11
                assert all(len(row)==11 for row in result["ratios"]["ratio_matrix"])
    assert {v:d["matrix"]["rank"] for v,d in report["views"].items()}=={
        "additive":2,"ordinal":2,"paired":4,"recursive":11}
    assert report["views"]["recursive"]["hypotheses"]["arbitrary_eleven_coordinate_uniqueness"]=="SURVIVED"
    assert all(d["hypotheses"]["direct_identifies_one_hot_coordinates"]=="FALSIFIED"
               for d in report["views"].values())
    assert all(d["native_dual_equivalence"]["all_projections_equal"]
               for d in report["views"].values())
    cancel=next(f for f in report["native_fixtures"] if f["id"]=="additive_zero")
    assert cancel["views"]["additive"]["operators"]["dual_relative"]["coefficient_status"]=="NA_ZERO_FULL_NORM"



def test_raw_column_scale_rank_mismatch():
    matrix=np.eye(12,11)
    matrix[:,-1]*=1e-12
    b=q.Basis.from_matrix(full_rank_basis().support,matrix)
    assert b.rank==11 and b.raw_rank==10
    values=q.operators(b,b.B[:,-1])
    assert values["dual_signed"]["full_residual"]<1e-10
    assert values["dual_raw"]["full_residual"]==pytest.approx(1)
    assert values["dual_raw"]["unpenalized_coordinate_uniqueness"]=="NA_RANK_DEFICIENT"


def test_off_support_only_is_defined_but_unrepresented():
    b=full_rank_basis()
    vals=q.operators(b,np.zeros(12),3)
    assert vals["dual_relative"]["coefficient_status"]=="NUMERIC"
    assert vals["dual_relative"]["coefficients"]==[0.]*11
    assert vals["dual_relative"]["relative_residual"]==pytest.approx(1)
    assert vals["dual_signed"]["full_residual"]==pytest.approx(3)


def test_invalid_observation_refuses():
    b=full_rank_basis()
    for x,outside in ((np.zeros(1),0),(np.full(12,np.nan),0),(np.zeros(12),-1),(np.zeros(12),np.inf)):
        with pytest.raises(ValueError):
            q.evaluate(b,x,outside,q.OP_BY_ID["dual_signed"])


def test_duplicate_or_existing_summary_refuses_before_write():
    with TemporaryDirectory() as directory:
        d=Path(directory)
        output=d/"out.json"
        with pytest.raises(ValueError,match="duplicate output paths"):
            q.output_targets(output,d/"."/"out.json")
        summary=d/"existing.json"
        summary.write_bytes(b"unchanged")
        with pytest.raises(FileExistsError):
            q.output_targets(output,summary)
        assert not output.exists()
        assert summary.read_bytes()==b"unchanged"

# ratios: loc_comments=169:73 imports_exports=8:15 calls_definitions=103:15
