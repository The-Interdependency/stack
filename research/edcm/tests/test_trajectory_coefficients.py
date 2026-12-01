# ratios: loc_comments=87:31 imports_exports=4:6 calls_definitions=49:7
"""Exercise typed unavailable operands, causal arithmetic and native scale."""
# === CHECKS ===
# id: trajectory_ratio_and_gap_check
#   proves: trajectory_missing_and_ratio
#   call: self::test_zero_ratios_and_gap_reset
#   mutates: none
#   cleanup: none
# id: trajectory_native_scale_check
#   proves: trajectory_native_scale
#   call: self::test_native_uniform_radius_preserves_source_but_fails_uniform_field_scale
#   mutates: none
#   cleanup: none
# id: trajectory_reversal_check
#   proves: trajectory_causal_direction
#   call: self::test_causal_recurrence_and_signed_reversal
#   mutates: none
#   cleanup: none
# id: trajectory_order_three_round_check
#   proves: trajectory_causal_direction
#   call: self::test_three_round_state_preserves_order_at_same_observation
#   mutates: none
#   cleanup: none
# id: trajectory_receipt_identity_check
#   proves: trajectory_receipt_identity
#   call: self::test_sealed_receipt_identity_and_falsifiers
#   mutates: none
#   cleanup: none
# === END CHECKS ===
from hashlib import sha256
import json
from pathlib import Path

from research.edcm import trajectory_coefficients as t


def vec(x):
    return [float(x)]*t.N


def test_zero_ratios_and_gap_reset():
    q=vec(2)
    q[0]=0.0
    prior=vec(-1)
    prior[1]=0.0
    row,state=t.functions(q,vec(3),{"q":prior,"recurrent":prior},"prior_speaker_absent")
    assert row["inverse_coordinate"][0]==t.na("denominator_at_or_below_relative_guard")
    assert row["ratio"][1]==t.na("denominator_at_or_below_relative_guard")
    assert row["ratio"][2]==-2 and row["inverse_ratio"][2]==-.5
    assert row["delta"][:2]==[1.0,2.0]
    missing,reset=t.functions(None,vec(3),state,"prior_speaker_absent")
    assert not reset and missing["static"]==t.absent("speaker_absent")
    assert missing["previous_coordinate"]==q
    reentered,_=t.functions(q,vec(3),reset,"prior_speaker_absent")
    assert reentered["delta"]==t.absent("prior_speaker_absent")
    assert reentered["recurrent_half"]==q
    assert reentered["role_recurrent_half"]==reentered["role_contrast"]


def test_causal_recurrence_and_signed_reversal():
    first,s0=t.functions(vec(2),vec(-1),{},"no_prior_round")
    second,s1=t.functions(vec(-4),vec(3),s0,"prior_speaker_absent")
    _,reverse0=t.functions(vec(-4),vec(3),{},"no_prior_round")
    reverse,_=t.functions(vec(2),vec(-1),reverse0,"prior_speaker_absent")
    assert first["recurrent_half"]==vec(2)
    assert second["recurrent_half"]==vec(-1)
    assert reverse["recurrent_half"]==vec(-1)
    assert t.vector_same(reverse["delta"],second["delta"],-1)
    assert t.vector_same(reverse["normalized_delta"],second["normalized_delta"],-1)
    assert reverse["ratio"]==second["inverse_ratio"]
    assert reverse["inverse_ratio"]==second["ratio"]
    assert t.vector_same(reverse["role_contrast_delta"],second["role_contrast_delta"],-1)
    other,_=t.functions(vec(3),vec(-4),{},"no_prior_round")
    assert t.vector_same(second["role_contrast"],other["role_contrast"],-1)


def test_native_uniform_radius_preserves_source_but_fails_uniform_field_scale():
    t.m.initialize()
    text="Exact é́ plus SPACE\nrepeat."
    normal=t.native_measure(t.utterance(text,"identity"),text)
    scaled=t.native_measure(t.utterance(text,"uniform_native_scale"),text)
    assert normal["source_sha256"]==scaled["source_sha256"]
    assert normal["native_receipt"]!=scaled["native_receipt"]
    # The independent Unicode probe falsified uniform *field* scaling following
    # all-depth native parameter doubling. Preserve the failure as a witness.
    assert not t.vector_same(scaled["coordinates"],normal["coordinates"],2)
    assert not t.same(scaled["recursive_norm_squared"],normal["recursive_norm_squared"],4)
    a,_=t.m.replay(t.utterance(text,"identity"),text)
    b,_=t.m.replay(t.utterance(text,"uniform_native_scale"),text)
    assert a.additive_resultant.scaled(4).record()==b.additive_resultant.record()
    coords,_=t.m.DisplayCache().addressed(a,verify=True)
    assert t.vector_same((t.m.INVERSE@(coords*2)).tolist(),(t.m.INVERSE@coords).tolist(),2)


def test_three_round_state_preserves_order_at_same_observation():
    def trajectory(values):
        state={}
        rows=[]
        for value in values:
            row,state=t.functions(vec(value),vec(0),state,"no_prior_round")
            rows.append(row)
        return rows
    forward=trajectory([2,-4,6])
    reverse=trajectory([6,-4,2])
    # Same source observation q=2, but now it follows two prior rounds.
    assert forward[0]["static"]==reverse[-1]["static"]
    assert forward[0]["recurrent_half"]==vec(2)
    assert reverse[-1]["recurrent_half"]==vec(1.5)
    assert reverse[-1]["role_recurrent_half"]==vec(1.5)


def test_sealed_receipt_identity_and_falsifiers():
    receipt_path=t.PROTOCOL.parent/"evidence"/"trajectory-coefficients-v1.json"
    report=json.loads(receipt_path.read_bytes())
    for key,path in (("protocol_sha256",t.PROTOCOL),
                     ("instrument_sha256",Path(t.__file__)),
                     ("native_evaluator_sha256",Path(t.m.__file__)),
                     ("native_full_field_witness_sha256",Path(t.w.__file__))):
        assert report[key]==sha256(path.read_bytes()).hexdigest()
    identity=report.pop("receipt_sha256")
    assert identity==t.e.digest(report)
    assert report["axis_order"]==list(t.AXES)
    checks=report["falsifiers"]
    early=checks["history_early_detour_same_final_and_previous"]
    assert early["B"]["delta"]=="COLLIDES"
    assert early["B"]["recurrent_half"]=="DISTINGUISHES"
    assert early["A"]["recurrent_half"]=="COLLIDES"
    assert early["A"]["role_recurrent_half"]=="DISTINGUISHES"
    assert not checks["uniform_native_scale2"]["raw.coordinates"]["matches_all_depth_2x_law"]
    assert checks["uniform_native_scale2"]["role_contrast_delta"]["numeric_checked"]==4
    assert all(check["matches_algebraic_2x_law"] for check in checks["algebraic_coordinate_scale2"].values())
    assert all(checks["missing_speaker"].values())
# ratios: loc_comments=87:31 imports_exports=4:6 calls_definitions=49:7
