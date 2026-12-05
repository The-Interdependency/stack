# ratios: loc_comments=215:63 imports_exports=11:17 calls_definitions=90:17
"""Native dialogue and independently evaluated ordered-ratio witnesses."""
# === CHECKS ===
# id: check_central_dialogue_census
#   proves: central_dialogue_source, central_dialogue_gap
#   call: self::test_scope_and_ratio_census
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_original_targets
#   proves: central_dialogue_source
#   call: self::test_parent_source_refs_and_original_measured_targets
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_native_packets
#   proves: central_dialogue_native_order, central_dialogue_gap
#   call: self::test_every_central_round_and_segment_native_replay
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_typed_gap
#   proves: central_dialogue_gap, central_dialogue_ratio_independent
#   call: self::test_gap_and_single_participant_admission
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_ratio_recompute
#   proves: central_dialogue_ratio
#   call: self::test_every_historical_ratio_from_exact_operands
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_guard
#   proves: central_dialogue_ratio
#   call: self::test_zero_nearzero_and_cross_axis_denominator_guard
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_nonfinite
#   proves: central_dialogue_ratio
#   call: self::test_nonfinite_and_invalid_ratio_inputs_refuse
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_pair_scope
#   proves: central_dialogue_ratio_independent
#   call: self::test_pair_scope_independent_of_third_missing
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_native_order
#   proves: central_dialogue_native_order, central_dialogue_ratio_independent
#   call: self::test_order_reversals_preserve_pair_identity
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_no_ratio_geometry
#   proves: central_dialogue_native_order, central_dialogue_ratio_independent
#   call: self::test_native_dialogue_without_coefficient_arithmetic
#   mutates: python_patch_scope
#   cleanup: context_patch_teardown
# id: check_central_dialogue_public_ingress
#   proves: central_dialogue_source
#   call: self::test_public_ingress_only_accepts_sealed_case_id
#   mutates: none
#   cleanup: none
# id: check_central_dialogue_display_output
#   proves: central_dialogue_source
#   call: self::test_display_exact_projection_and_safe_output
#   mutates: filesystem
#   cleanup: temporary_directory_teardown
# === END CHECKS ===
from copy import deepcopy
from functools import lru_cache
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess

import pytest
from research.edcm import central_dialogue_gonols as q
from research.edcm import epicycle_projection as e


@lru_cache(maxsize=1)
def receipt():
    return q.run()


@lru_cache(maxsize=1)
def source():
    return q.load_source()


def case(name,historical=True):
    return next(x for x in receipt()["historical_cases" if historical else "authored_cases"] if x["case_id"]==name)


def test_scope_and_ratio_census():
    r=receipt()
    assert r["receipt_sha256"]==e.digest({k:v for k,v in r.items() if k!="receipt_sha256"})
    assert r["historical_census"]==q.P["expected_historical_census"]
    assert r["authored_census"]==q.P["expected_authored_census"]
    assert r["historical_ratio_cells"]["corresponding_axis"]=={
        "NUMERIC":572,"NUMERATOR_PARTICIPANT_ROUND_UNAVAILABLE":11,
        "DENOMINATOR_PARTICIPANT_ROUND_UNAVAILABLE":11}
    assert r["historical_ratio_cells"]["cross_axis"]=={
        "NUMERIC":6292,"NUMERATOR_PARTICIPANT_ROUND_UNAVAILABLE":121,
        "DENOMINATOR_PARTICIPANT_ROUND_UNAVAILABLE":121}
    assert r["canon_selection"] is None


def test_parent_source_refs_and_original_measured_targets():
    for key in ("historical_cases","authored_cases"):
        for old,new in zip(source()[key],receipt()[key],strict=True):
            assert old["case_id"]==new["case_id"]
            assert new["source_case_sha256"]==e.digest(old)
            for i,row in enumerate(new["rounds"]):
                slots=[p["slots"][i] for p in old["participants"]]
                assert row["participant_refs"]==[q.source_ref(s) for s in slots]
                refs={r["participant_id"]:r for r in row["participant_refs"]}
                for pair in row["ordered_pair_ratios"]:
                    for side in ("numerator","denominator"):
                        original=refs[pair[side+"_participant_id"]]["measurement_evidence"]
                        target=pair[side+"_target"]
                        assert target["source_locator"]==original.get("source_locator")
                        assert target["raw_sha256"]==original.get("raw_sha256")
                        assert target["raw_coordinates"]==(original["raw"]["coordinates"] if "raw" in original else None)
                        assert target["measured_native_graph_receipt"]==original.get("measured_native_graph_receipt")
                        assert target["measured_native_root_receipt"]==original.get("measured_native_root_receipt")
                        if target["available"]:
                            assert target["measured_native_root_receipt"]!=target["participant_round_disk_receipt"]
                            assert target["measured_native_graph_receipt"]!=target["participant_round_graph_receipt"]
                            if row["dialogue_disk"]:
                                assert target["measured_native_root_receipt"]!=row["dialogue_disk"]["disk_receipt"]


def verify_vector(point,record):
    z=e.display(point)
    assert record["exact"]==point.record()
    assert record["display_state"]=="NATIVE_DISPLAY"
    assert record["numeric"]==[z.real,z.imag]


def verify_disk(disk,text_parts,expected_children):
    packet=disk["native_packet"]
    root=e.validate_record(packet,expected_text="".join(text_parts),expected_terms=text_parts,
                           expected_source=disk["source"],radius=1)
    assert root.receipt==disk["disk_receipt"]
    assert packet["graph"]["receipt"]==disk["graph_receipt"]
    assert e.digest(packet)==disk["packet_sha256"]
    verify_vector(root.endpoint,disk["placed"])
    verify_vector(root.additive_resultant,disk["additive"])
    assert [c["child_receipt"] for c in disk["direct_children"]]==expected_children
    for i,(p,r,c) in enumerate(zip(root.participants,root.rays,disk["direct_children"],strict=True)):
        assert isinstance(p,e.Closed)
        assert p.interior.receipt==c["child_receipt"]
        assert c["ordinal_index"]==i and c["ordinal_depth"]==root.depth(i)
        assert c["ray"]["heading"]==r.heading.record()
        assert c["ray"]["vector_exact"]==r.vector.record()
        assert c["ray"]["radius"]==[r.radius.numerator,r.radius.denominator]
        z=e.display(r.vector)
        assert c["ray"]["vector_numeric"]==[z.real,z.imag]


def test_every_central_round_and_segment_native_replay():
    nround,nseg=0,0
    for c in receipt()["historical_cases"]+receipt()["authored_cases"]:
        by_id={r["round_id"]:r for r in c["rounds"]}
        for r in c["rounds"]:
            if r["state"]!="CLOSED":
                assert r["dialogue_disk"] is None
                continue
            refs=r["participant_refs"]
            assert len(refs)>=2 and all(ref["slot_state"]=="CLOSED" for ref in refs)
            assert [x["participant_id"] for x in r["dialogue_disk"]["direct_children"]]==c["participant_order"]
            verify_disk(r["dialogue_disk"],[x["source_recovered"] for x in refs],[x["round_disk_receipt"] for x in refs])
            nround+=1
        for seg in c["segments"]:
            rows=[by_id[rid] for rid in seg["round_ids"]]
            assert all(r["state"]=="CLOSED" for r in rows)
            assert seg["round_indices"]==list(range(seg["round_indices"][0],seg["round_indices"][-1]+1))
            verify_disk(seg["stack_disk"],[r["source_recovered_grouped"] for r in rows],
                        [r["dialogue_disk"]["disk_receipt"] for r in rows])
            nseg+=1
    assert (nround,nseg)==(28,12)


def test_gap_and_single_participant_admission():
    missing=case("missing-speaker")
    assert [r["state"] for r in missing["rounds"]]==["CLOSED","NA_INCOMPLETE_PARTICIPANT_ROUND","CLOSED"]
    assert [s["round_ids"] for s in missing["segments"]]==[["r0"],["r2"]]
    assert missing["complete_aligned_stack_receipt"]["state"]=="NA"
    mid=missing["rounds"][1]
    assert mid["dialogue_disk"] is None
    assert all(p["state"]=="NA_MISSING_PARTICIPANT_ROUND" for p in mid["ordered_pair_ratios"])
    for name in ("same-flat-left","same-flat-right"):
        c=case(name,False)
        assert not c["segments"]
        assert c["rounds"][0]["state"]=="NA_FEWER_THAN_TWO_DECLARED_PARTICIPANTS"
        assert not c["rounds"][0]["ordered_pair_ratios"]
    trio=case("multiple-and-gap",False)
    assert all(r["dialogue_disk"] is None for r in trio["rounds"])
    empty=case("explicit-empty",False)
    assert empty["rounds"][1]["unavailable_participants"]==[{"participant_id":"A","slot_state":"NA_UNADMITTED_EMPTY_SOURCE"}]
    assert [s["round_ids"] for s in empty["segments"]]==[["r0"],["r2"]]


def test_every_historical_ratio_from_exact_operands():
    valid=0
    for c in receipt()["historical_cases"]:
        for r in c["rounds"]:
            expected=[(a,b) for a in c["participant_order"] for b in c["participant_order"] if a!=b]
            pairs={(p["numerator_participant_id"],p["denominator_participant_id"]):p for p in r["ordered_pair_ratios"]}
            assert list(pairs)==expected
            for key,p in pairs.items():
                if p["state"]!="AVAILABLE_RATIO_EVIDENCE":
                    assert all(x["state"]=="NA" and x["value"] is None for x in p["axis_ratios"])
                    continue
                a,b=p["numerator_target"]["raw_coordinates"],p["denominator_target"]["raw_coordinates"]
                threshold=1e-12*max(abs(x) for x in b)
                assert p["denominator_guard"]["threshold"]==threshold
                other=pairs[key[::-1]]
                for i,n in enumerate(a):
                    assert p["axis_ratios"][i]==p["cross_axis_ratios"][i][i]
                    for j,d in enumerate(b):
                        cell=p["cross_axis_ratios"][i][j]
                        if abs(d)<=threshold:
                            assert cell["state"]=="NA"
                        else:
                            assert cell=={"state":"NUMERIC","value":n/d}
                        rev=other["cross_axis_ratios"][j][i]
                        if cell["state"]==rev["state"]=="NUMERIC":
                            assert math.isclose(cell["value"]*rev["value"],1,rel_tol=1e-12)
                valid+=1
    assert valid==52


def test_zero_nearzero_and_cross_axis_denominator_guard():
    a,b=q.P["numeric_controls"]["A"],q.P["numeric_controls"]["B"]
    ab,ba=q.ratio_vectors(a,b),q.ratio_vectors(b,a)
    assert ab["axis_ratios"][1]==q.numeric(0.0)
    assert ba["axis_ratios"][1]["state"]=="NA"
    assert ab["axis_ratios"][2]["value"]==1e-15
    assert ba["axis_ratios"][2]["state"]=="NA"
    assert ab["axis_ratios"][7]["value"]<0
    for result,den in ((ab,b),(ba,a)):
        bound=1e-12*max(abs(x) for x in den)
        for i,d in enumerate(den):
            assert all(row[i]["state"]==("NUMERIC" if abs(d)>bound else "NA") for row in result["cross_axis_ratios"])
    zero=q.ratio_vectors(a,[0.]*11)
    assert zero["denominator_guard"]["threshold"]==0
    assert all(c["state"]=="NA" for row in zero["cross_axis_ratios"] for c in row)


def test_nonfinite_and_invalid_ratio_inputs_refuse():
    result=q.ratio_vectors([1e308]*11,[1e-308]*11)
    assert all(c==q.na("NONFINITE_RATIO") for c in result["axis_ratios"])
    for bad in ([0.], [math.nan]*11, [True]*11, [10**500]*11):
        with pytest.raises(ValueError,match="invalid ratio operands"):
            q.ratio_vectors(bad,[1.]*11)


def test_pair_scope_independent_of_third_missing():
    pairs=receipt()["numeric_controls"]["three_participant_ordered_pairs"]
    assert [(p["numerator_participant_id"],p["denominator_participant_id"])
            for p in pairs if p["state"]=="AVAILABLE_RATIO_EVIDENCE"]==[("A","B"),("B","A")]
    assert sum(p["state"]=="NA_MISSING_PARTICIPANT_ROUND" for p in pairs)==4
    authored=case("explicit-empty",False)["rounds"][0]
    assert authored["state"]=="CLOSED"
    assert all(p["state"]=="NA_MEASUREMENT_UNAVAILABLE" for p in authored["ordered_pair_ratios"])


def test_order_reversals_preserve_pair_identity():
    controls=receipt()["native_controls"]
    assert all(controls["checks"].values())
    base=case("direct-route")
    old=base["rounds"][0]["dialogue_disk"]["direct_children"]
    reversed=controls["reversed_participant_round"]["direct_children"]
    assert [x["child_receipt"] for x in old][::-1]==[x["child_receipt"] for x in reversed]
    old=base["segments"][0]["stack_disk"]["direct_children"]
    reversed=controls["reversed_dialogue_stack"]["stack_disk"]["direct_children"]
    assert [x["child_receipt"] for x in old][::-1]==[x["child_receipt"] for x in reversed]


def test_native_dialogue_without_coefficient_arithmetic():
    c=next(c for c in source()["historical_cases"] if c["case_id"]=="direct-route")
    original=[p["slots"][0] for p in c["participants"]]
    changed=deepcopy(original)
    changed[0]["measurement_evidence"]["raw"]["coordinates"][0]=999999
    with patch.object(q,"ratio_vectors",side_effect=AssertionError("ratio arithmetic must not build geometry")):
        _,disk1,_=q.close_round(c["case_id"],"r0",original)
        _,disk2,_=q.close_round(c["case_id"],"r0",changed)
    assert disk1==disk2==case("direct-route")["rounds"][0]["dialogue_disk"]


def test_public_ingress_only_accepts_sealed_case_id():
    forged=deepcopy(source()["historical_cases"][0])
    forged["participants"][0]["slots"][0]["measurement_evidence"]["raw"]["coordinates"][0]=9e9
    with pytest.raises(ValueError,match="sealed case ID required"):
        q.derive_case(forged)
    assert q.derive_case("direct-route")==case("direct-route")


def test_display_exact_projection_and_safe_output():
    index=q.display_index(receipt())
    assert index["display_index_sha256"]==e.digest({k:v for k,v in index.items() if k!="display_index_sha256"})
    assert index["source_receipt_sha256"]==receipt()["receipt_sha256"]
    for key in ("historical_cases","authored_cases"):
        assert index[key]==q.pseq.without_packets(receipt()[key])
    assert "native_packet" not in json.dumps(index)
    with TemporaryDirectory() as directory:
        p=Path(directory)/"sealed.json"; p.write_bytes(b"immutable")
        with pytest.raises(FileExistsError):
            q.pseq.output_target(p)
        assert p.read_bytes()==b"immutable"
        repo=Path(directory)/"repo"
        subprocess.run(["git","init","-q",str(repo)],check=True)
        with pytest.raises(ValueError,match="outside Git repositories"):
            q.pseq.output_target(repo/"out.json")

# ratios: loc_comments=215:63 imports_exports=11:17 calls_definitions=90:17
