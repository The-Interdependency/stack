# ratios: loc_comments=208:63 imports_exports=10:16 calls_definitions=98:16
"""Independent native and evidence witnesses for the participant stacks."""
# === CHECKS ===
# id: check_participant_sequential_census
#   proves: participant_sequential_literal_source, participant_sequential_gap
#   call: self::test_historical_and_authored_census
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_native
#   proves: participant_sequential_ordered_rounds, participant_sequential_replay
#   call: self::test_all_native_round_and_segment_packets
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_source
#   proves: participant_sequential_measurement_attachment
#   call: self::test_every_historical_attachment_is_original_raw
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_multiplicity
#   proves: participant_sequential_literal_source, participant_sequential_ordered_rounds
#   call: self::test_duplicate_occurrences_and_unflattened_boundaries
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_gap
#   proves: participant_sequential_gap
#   call: self::test_missing_empty_and_real_whitespace
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_reorder_isolation
#   proves: participant_sequential_ordered_rounds
#   call: self::test_reorder_and_participant_isolation_controls
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_input
#   proves: participant_sequential_literal_source
#   call: self::test_malformed_occurrence_inventory_refuses
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_forgery
#   proves: participant_sequential_measurement_attachment
#   call: self::test_forged_historical_measurements_refuse
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_wrong_source
#   proves: participant_sequential_measurement_attachment
#   call: self::test_changed_historical_source_refuses
#   mutates: none
#   cleanup: none
# id: check_participant_sequential_no_arithmetic
#   proves: participant_sequential_measurement_attachment
#   call: self::test_construct_without_any_coefficient_computation
#   mutates: python_patch_scope
#   cleanup: context_patch_teardown
# id: check_participant_sequential_output
#   proves: participant_sequential_replay
#   call: self::test_receipt_output_preflight
#   mutates: filesystem
#   cleanup: temporary_directory_teardown
# id: check_participant_sequential_display
#   proves: participant_sequential_replay
#   call: self::test_display_index_exact_projection
#   mutates: none
#   cleanup: none
# === END CHECKS ===
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess

import pytest
from research.edcm import participant_sequential_gonols as q
from research.edcm import epicycle_projection as e


@lru_cache(maxsize=1)
def receipt():
    return q.run()


def case(name, historical=True):
    key="historical_cases" if historical else "authored_cases"
    return next(c for c in receipt()[key] if c["case_id"]==name)


def test_historical_and_authored_census():
    r=receipt()
    assert r["historical_census"]==q.P["historical_expected_census"]
    assert r["authored_census"]=={
        "cases":4,"rounds":8,"aligned_slots":17,"observed_disks":12,
        "missing_slots":5,"segments":8}
    assert r["receipt_sha256"]==e.digest({k:v for k,v in r.items() if k!="receipt_sha256"})
    assert r["canon_selection"] is None


def verify_display(point,v):
    assert point.record()==v["exact"]
    assert v["display_state"]=="NATIVE_DISPLAY"
    z=e.display(point)
    assert v["numeric"]==[z.real,z.imag]


def verify_disk(disk,text_parts):
    packet=disk["native_packet"]
    root=e.validate_record(packet,expected_text="".join(text_parts),
                           expected_terms=text_parts,expected_source=disk["source"],radius=1)
    assert root.receipt==disk["disk_receipt"]
    assert packet["graph"]["receipt"]==disk["graph_receipt"]
    assert e.digest(packet)==disk["packet_sha256"]
    verify_display(root.endpoint,disk["placed"])
    verify_display(root.additive_resultant,disk["additive"])
    assert len(root.participants)==len(disk["direct_children"])==len(text_parts)
    for i,(part,ray,child) in enumerate(zip(root.participants,root.rays,disk["direct_children"],strict=True)):
        assert isinstance(part,e.Closed)
        assert part.interior.receipt==child["child_receipt"]
        assert child["ordinal_index"]==i
        assert child["ordinal_depth"]==root.depth(i)
        assert child["ray"]["radius"]==[ray.radius.numerator,ray.radius.denominator]
        assert child["ray"]["heading"]==ray.heading.record()
        assert child["ray"]["vector_exact"]==ray.vector.record()
        z=e.display(ray.vector)
        assert child["ray"]["vector_numeric"]==[z.real,z.imag]


def test_all_native_round_and_segment_packets():
    r=receipt()
    count_round,count_segment=0,0
    for c in r["historical_cases"]+r["authored_cases"]:
        for p in c["participants"]:
            slots={s["round_id"]:s for s in p["slots"]}
            for s in p["slots"]:
                if s["state"]!="CLOSED":
                    assert s["round_disk"] is None
                    continue
                verify_disk(s["round_disk"],[o["source_text"] for o in s["occurrences"]])
                assert [x["occurrence_id"] for x in s["round_disk"]["direct_children"]]==[o["occurrence_id"] for o in s["occurrences"]]
                count_round+=1
            for segment in p["segments"]:
                ids=segment["round_ids"]
                verify_disk(segment["stack_disk"],[slots[k]["source_recovered"] for k in ids])
                assert [x["child_receipt"] for x in segment["stack_disk"]["direct_children"]]==[slots[k]["round_disk"]["disk_receipt"] for k in ids]
                indices=segment["round_indices"]
                assert indices==list(range(indices[0],indices[-1]+1))
                count_segment+=1
    assert (count_round,count_segment)==(65,27)


def test_every_historical_attachment_is_original_raw():
    original=q.load_trajectory()
    raw={ (c["id"],row["source_round_id"],s["id"]):s["raw"]
           for c in original["cases"] for row in c["rounds"] for s in row["speakers"]}
    seen=0
    for c in receipt()["historical_cases"]:
        for p in c["participants"]:
            for slot in p["slots"]:
                evidence=slot["measurement_evidence"]
                locator=evidence["source_locator"]
                key=(locator["case_id"],locator["source_round_id"],locator["participant_id"])
                assert e.canonical(evidence["raw"])==e.canonical(raw[key])
                assert evidence["raw_sha256"]==e.digest(raw[key])
                assert evidence["axis_order"]==list(q.AXES)
                assert locator["receipt_sha256"]==q.IDENTITY["trajectory_receipt_sha256"]
                if slot["state"]=="CLOSED":
                    child=slot["round_disk"]["direct_children"][0]
                    assert evidence["measured_native_graph_receipt"]==raw[key]["native_receipt"]==child["child_graph_receipt"]
                    assert evidence["measured_native_root_receipt"]==child["child_receipt"]
                    assert evidence["measured_native_root_receipt"]!=slot["round_disk"]["disk_receipt"]
                    assert evidence["measured_native_graph_receipt"]!=slot["round_disk"]["graph_receipt"]
                    seen+=1
                else:
                    assert evidence["state"]=="HISTORICAL_RAW_NA"
                    assert len(raw[key]["coordinates"])==11
                    assert all(x["status"]=="NA" for x in raw[key]["coordinates"])
                    assert evidence["measured_native_root_receipt"] is None
    assert seen==53


def test_duplicate_occurrences_and_unflattened_boundaries():
    stable=case("stable")
    for p in stable["participants"]:
        raw=[s["measurement_evidence"]["measured_native_graph_receipt"] for s in p["slots"]]
        roots=[s["round_disk"]["disk_receipt"] for s in p["slots"]]
        assert len(set(raw))==1 and len(set(roots))==3
        assert [x["child_receipt"] for x in p["segments"][0]["stack_disk"]["direct_children"]]==roots
        assert all(len(s["round_disk"]["direct_children"])==1 for s in p["slots"])
    multiple=q.participant(case("multiple-and-gap",False),"A")["slots"][0]
    members=multiple["round_disk"]["direct_children"]
    assert len(members)==2 and members[0]["child_receipt"]==members[1]["child_receipt"]
    assert members[0]["occurrence_id"]!=members[1]["occurrence_id"]
    bounds=[]
    for name in ("same-flat-left","same-flat-right"):
        slot=case(name,False)["participants"][0]["slots"][0]
        assert slot["source_recovered"]=="abc"
        bounds.append([o["source_text"] for o in slot["occurrences"]])
    assert bounds==[["ab","c"],["a","bc"]]


def test_missing_empty_and_real_whitespace():
    missing=q.participant(case("missing-speaker"),"B")
    assert missing["slots"][1]["state"]=="NA_NO_CONTRIBUTION"
    assert missing["slots"][1]["round_disk"] is None
    assert [seg["round_ids"] for seg in missing["segments"]]==[["r0"],["r2"]]
    assert missing["complete_aligned_stack_receipt"]["state"]=="NA"
    multiple=case("multiple-and-gap",False)
    assert not q.participant(multiple,"C")["segments"]
    assert q.participant(multiple,"A")["slots"][1]["source_recovered"]=="x\r\n"
    assert q.participant(multiple,"A")["slots"][2]["source_recovered"]=="  "
    empty=q.participant(case("explicit-empty",False),"A")
    assert empty["slots"][1]["state"]=="NA_UNADMITTED_EMPTY_SOURCE"
    assert [o["source_text"] for o in empty["slots"][1]["occurrences"]]==["valid",""]
    assert empty["slots"][1]["round_disk"] is None
    assert len(empty["segments"])==2


def test_reorder_and_participant_isolation_controls():
    controls=receipt()["controls"]
    for key in ("round_reverse","duplicate_order","participant_isolation","same_flat_different_boundaries","typed_gaps"):
        assert all(v is True for k,v in controls[key].items() if k!="variant")
    base=q.participant(case("multiple-and-gap",False),"A")
    reversed=q.participant(controls["round_reverse"]["variant"],"A")
    assert q.closed_receipts(base)==q.closed_receipts(reversed)
    original_children=[x["child_receipt"] for x in base["segments"][0]["stack_disk"]["direct_children"]]
    reversed_children=[x["child_receipt"] for x in reversed["segments"][0]["stack_disk"]["direct_children"]]
    assert original_children[::-1]==reversed_children


def test_malformed_occurrence_inventory_refuses():
    fixture=q.P["authored_fixtures"][0]
    mutations=[
        lambda x:x["participants"].append(deepcopy(x["participants"][0])),
        lambda x:x["rounds"].append(deepcopy(x["rounds"][0])),
        lambda x:x["rounds"][1]["occurrences"].append(deepcopy(x["rounds"][0]["occurrences"][0])),
        lambda x:x["rounds"][0]["occurrences"][0].update(participant="unknown"),
        lambda x:x["rounds"][0]["occurrences"][0].update(text="\ud800"),
        lambda x:x["rounds"][0]["occurrences"][0].update(source_ordinal=999),
    ]
    for mutate in mutations:
        data=deepcopy(fixture); mutate(data)
        with pytest.raises(ValueError):
            q.build_case(data)


def test_forged_historical_measurements_refuse():
    sealed=q.load_trajectory()
    selected=next(x for x in sealed["cases"] if x["id"]=="missing-speaker")
    inp,refs=q.historical_input(selected,sealed)
    for mutate in (
        lambda x:x[("r0","A")]["raw"]["coordinates"].__setitem__(0,999.0),
        lambda x:x[("r0","A")]["source_locator"].update(speaker_index=1),
        lambda x:x[("r0","A")]["source_locator"].update(source_round_number=999),
        lambda x:x[("r1","B")]["raw"].update(coordinates=[]),
    ):
        changed=deepcopy(refs); mutate(changed)
        with pytest.raises(ValueError,match="historical raw evidence/locator differs"):
            q.build_case(inp,changed)


def test_changed_historical_source_refuses():
    sealed=q.load_trajectory()
    inp,refs=q.historical_input(sealed["cases"][0],sealed)
    changed=deepcopy(inp)
    changed["rounds"][0]["occurrences"][0]["text"]="changed"
    with pytest.raises(ValueError,match="historical source case differs"):
        q.build_case(changed,refs)


def test_construct_without_any_coefficient_computation():
    sealed=q.load_trajectory()
    inp,refs=q.historical_input(sealed["cases"][0],sealed)
    with patch.object(q.t,"native_measure",side_effect=AssertionError("measurement forbidden")), \
         patch.object(q.t,"functions",side_effect=AssertionError("coefficient arithmetic forbidden")), \
         patch.object(q.m,"initialize",side_effect=AssertionError("new basis solve forbidden")), \
         patch.object(q.m.DisplayCache,"measure",side_effect=AssertionError("new measure forbidden")):
        result=q.build_case(inp,refs)
    assert result==case(sealed["cases"][0]["id"])


def test_receipt_output_preflight():
    with TemporaryDirectory() as directory:
        parent=Path(directory)
        existing=parent/"sealed.json"
        existing.write_bytes(b"immutable")
        with pytest.raises(FileExistsError):
            q.output_target(existing)
        assert existing.read_bytes()==b"immutable"
        checkout=parent/"repo"
        subprocess.run(["git","init","-q",str(checkout)],check=True)
        with pytest.raises(ValueError,match="outside Git repositories"):
            q.output_target(checkout/"new.json")
        assert not (checkout/"new.json").exists()


def test_display_index_exact_projection():
    r=receipt()
    index=q.display_index(r)
    assert index["display_index_sha256"]==e.digest({k:v for k,v in index.items() if k!="display_index_sha256"})
    assert index["source_receipt_sha256"]==r["receipt_sha256"]
    assert index["historical_cases"]==q.without_packets(r["historical_cases"])
    assert index["authored_cases"]==q.without_packets(r["authored_cases"])
    assert "native_packet" not in json.dumps(index)
    s=index["historical_cases"][0]["participants"][0]["slots"][0]
    assert len(s["measurement_evidence"]["raw"]["coordinates"])==11
    assert len(s["round_disk"]["direct_children"][0]["ray"]["vector_numeric"])==2

# ratios: loc_comments=208:63 imports_exports=10:16 calls_definitions=98:16
