# ratios: loc_comments=153:38 imports_exports=8:9 calls_definitions=54:9
"""Constraint admission, relevance, scope, knowledge and receipt falsifiers."""
# === CHECKS ===
# id: ledger_source_identity
#   proves: ledger_admission
#   call: self::test_source_mutation_and_provenance
#   mutates: filesystem
#   cleanup: pytest_tmp_path
# id: ledger_fixed_pair_relevance
#   proves: ledger_relevance
#   call: self::test_same_visible_pair_context_changes_outcome
#   mutates: none
#   cleanup: none
# id: ledger_scope_knowledge
#   proves: ledger_admission
#   call: self::test_scope_is_not_participant_knowledge
#   mutates: none
#   cleanup: none
# id: ledger_persistence
#   proves: ledger_lifecycle
#   call: self::test_explicit_supersession_and_world_isolation
#   mutates: none
#   cleanup: none
# id: ledger_prior_unknown
#   proves: ledger_history_unknown
#   call: self::test_prior_source_remains_unknown
#   mutates: none
#   cleanup: none
# id: ledger_receipt_replay
#   proves: ledger_sealed_receipt
#   call: self::test_receipt_and_display_are_source_bound
#   mutates: none
#   cleanup: none
# id: ledger_output_guard
#   proves: ledger_sealed_receipt
#   call: self::test_existing_file_refuses
#   mutates: filesystem
#   cleanup: pytest_tmp_path
# === END CHECKS ===
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

import pytest

from research.edcm import constraint_ledger as c


@pytest.fixture(scope="module")
def receipt():
    return c.experiment()


def records(world):
    return world["material_constraints"]+world["background_constraints"]+world["admitted_relevance_unresolved"]+world["unadmitted_constraints"]


def test_source_mutation_and_provenance(tmp_path,receipt):
    protocol=c.load(c.PROTOCOL)
    for spec in protocol["sources"].values():
        dest=tmp_path/spec["file"]
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(c.HERE/spec["file"],dest)
    bad=tmp_path/protocol["sources"]["omitted_state_worlds"]["file"]
    bad.write_bytes(bad.read_bytes()+b" ")
    with pytest.raises(ValueError,match="source identity differs"):
        c.verified_sources(protocol,tmp_path)
    for case in receipt["authored_constraint_cases"]:
        for world in case["worlds"]:
            for row in records(world):
                p=row["provenance"]
                sources=[p] if "file" in p else [p["utterance"],p["declared_interpretation"]]
                for s in sources:
                    path=c.HERE/s["file"]
                    assert sha256(path.read_bytes()).hexdigest()==s["file_sha256"]
                    assert c.pointer(c.load(path),s["json_pointer"])==s["source_value"]
                if row["status"]=="ADMITTED_STATED":
                    assert p["exact_span"] in p["utterance"]["source_value"]


def test_same_visible_pair_context_changes_outcome(receipt):
    expected={
        "C":(["contradiction","not logically contradictory"],4),
        "R":(["matching refusal","alternative refusal"],4),
        "I":(["consistent","inconsistent"],3),
        "O":(["expansion","contraction","incomparable replacement; no sign"],4),
    }
    for case in receipt["authored_constraint_cases"]:
        labels,minimum=expected[case["axis"]]
        assert [w["relation"]["label"] for w in case["worlds"]]==labels
        assert len({w["visible_pair_sha256"] for w in case["worlds"]})==1
        for world in case["worlds"]:
            q=world["quantity"]
            assert q["material_constraint_count"]==minimum
            assert q["inclusion_minimal_sufficient_cardinalities"]==[minimum]
            assert q["actual_total_constraints_count"] is None
            assert q["background_count"]==2 and q["unadmitted_hypothesis_count"]==q["typed_unresolved_count"]==1
            assert q["outcome_relevant_count"]>=1
            assert world["hypothesis_does_not_complete_missing_key"]["relation"]["status"]=="UNRESOLVED_MISSING_ADMITTED_CONSTRAINT"
            for witness in world["relevance_witnesses"]:
                assert witness["removed_visible_pair_sha256"]==world["visible_pair_sha256"]
                assert all(w["visible_pair_sha256"]==world["visible_pair_sha256"] for w in witness["counterfactual_substitutions"])
                if witness["classification"]=="DISTRACTOR_WITNESSED":
                    assert witness["removed_relation"]==world["relation"]
                    assert all(w["relation"]==world["relation"] for w in witness["counterfactual_substitutions"])
                else:
                    assert witness["removed_relation"]["status"]=="UNRESOLVED_MISSING_ADMITTED_CONSTRAINT"


def test_scope_is_not_participant_knowledge(receipt):
    for case in receipt["authored_constraint_cases"]:
        for world in case["worlds"]:
            for row in records(world):
                knowledge=row["participant_knowledge"]
                assert knowledge["shared_knowledge"]=="UNKNOWN_NOT_STIPULATED"
                assert all(p["proven_knowledge"]=="UNKNOWN" for p in knowledge["participants"].values())
                if row["key"]=="display_border":
                    assert row["scope"]["kind"]=="round"
                    assert knowledge["shared_access"]=="STIPULATED_SHARED_ACCESS"
                    assert row["relevance"]=="DISTRACTOR_WITNESSED"
                else:
                    assert knowledge["shared_access"]=="UNKNOWN_NOT_STIPULATED"
                if row["status"]=="ADMITTED_CONTEXT_SOURCE":
                    assert all(k["assumed_scope"]=="UNKNOWN" for k in knowledge["participants"].values())
                    assert all(k["declaration"]=="UNKNOWN" for k in knowledge["participants"].values())
                if row["status"]=="ADMITTED_STATED":
                    participant=row["scope"]["participant_id"]
                    assert knowledge["participants"][participant]["declaration"]=="SOURCE_DECLARED_BY_PARTICIPANT"
                    if case["axis"]=="O":
                        assert knowledge["participants"][participant]["assumed_scope"]=="DECLARED_REFERENCE_ONLY_NO_MEMBERSHIP"


def test_explicit_supersession_and_world_isolation(receipt):
    life=receipt["lifecycle"]
    rows=life["full_record_history"]
    rounds=life["rounds"]
    assert [r["relation"]["label"] for r in rounds]==["contradiction","not logically contradictory","not logically contradictory"]
    response=[r for r in rows if r["key"]=="response_referent"]
    assert len(response)==2 and response[1]["supersedes"]==response[0]["id"]
    assert response[0]["id"] in rounds[0]["active_admitted_ids"]
    assert response[0]["id"] not in rounds[1]["active_admitted_ids"]
    assert response[1]["id"] in rounds[1]["active_admitted_ids"] and response[1]["id"] in rounds[2]["active_admitted_ids"]
    border=[r for r in rows if r["key"]=="display_border"]
    for i,r in enumerate(rounds):
        assert r["active_admitted_ids"].count(border[i]["id"])==1
        assert all(x["id"] not in r["active_admitted_ids"] for j,x in enumerate(border) if i!=j)
    assert c.active_at(rows,life["case_id"],"other-world",life["round_order"],2)==([],[])
    wrong=deepcopy(rows)
    next(r for r in wrong if r["id"]==response[1]["id"])["world_id"]="another-world"
    with pytest.raises(ValueError,match="supersession crosses scope"):
        c.validate_records(wrong,life["round_order"])
    wrong=deepcopy(rows)
    next(r for r in wrong if r["id"]==response[1]["id"])["status"]="HYPOTHESIZED"
    with pytest.raises(ValueError,match="non-admitted supersession"):
        c.validate_records(wrong,life["round_order"])
    wrong=deepcopy(rows)
    stated=next(r for r in wrong if r["status"]=="ADMITTED_STATED")
    stated["validity"]["until_round_index_exclusive"]=3
    with pytest.raises(ValueError,match="stated declaration must expire"):
        c.validate_records(wrong,life["round_order"])
    stale=deepcopy(response[1])
    stale["id"]="stale-duplicate-supersession"
    stale["validity"]["from_round_index"]=2
    with pytest.raises(ValueError,match="stale or duplicate supersession"):
        c.validate_records(rows+[stale],life["round_order"])
    duplicate=deepcopy(response[0]);duplicate["id"]="unrelated-duplicate"
    with pytest.raises(ValueError,match="ambiguous active"):
        c.active_at(rows+[duplicate],life["case_id"],life["world_id"],life["round_order"],0)


def test_prior_source_remains_unknown(receipt):
    assert receipt["existing_source_census"]=={
        "historical_cases":{"cases":9,"rounds":27,"slots":54},
        "authored_cases":{"cases":4,"rounds":8,"slots":17},
    }
    for cases in receipt["existing_source_cases"].values():
        for case in cases:
            assert case["actual_constraint_count"] is None
            assert case["constraint_admission_status"]==c.HISTORICAL_NA
            for rnd in case["rounds"]:
                assert rnd["state_observation_is_admitted_constraint"] is False
                assert rnd["declared_source_state_observation"]["source_value"]["id"]==rnd["round_id"]
                for slot in rnd["slots"]:
                    assert slot["admitted_constraints"]==[]
                    assert slot["participant_knowledge"]=="UNKNOWN"
                    assert slot["participant_assumed_scope"]=="UNKNOWN"
                    assert slot["actual_constraint_count"] is None


def test_receipt_and_display_are_source_bound(receipt):
    sealed=c.load(c.HERE/"evidence/constraint-ledger-v1.json")
    assert sealed==receipt
    assert sealed["receipt_sha256"]==c.digest({k:v for k,v in sealed.items() if k!="receipt_sha256"})
    display=c.load(c.HERE/"evidence/constraint-ledger-v1-display.json")
    assert display==c.display_index(sealed)
    assert display["display_index_sha256"]==c.digest({k:v for k,v in display.items() if k!="display_index_sha256"})
    assert display["authority_boundary"]["ucns_uchc_geometry"]=="UNCHANGED_NO_ENCODING"
    assert display["authority_boundary"]["edcm_ratios"]=="UNCHANGED_NO_CONSTRAINT_COEFFICIENT"
    assert display["authority_boundary"]["canon_selection"] is None


def test_existing_file_refuses(tmp_path,monkeypatch):
    out=tmp_path/"existing.json"
    out.write_bytes(b"original")
    monkeypatch.setattr(sys,"argv",["constraint_ledger","--output",str(out),"--display",str(tmp_path/"new.json")])
    monkeypatch.setattr(c,"experiment",lambda: pytest.fail("should refuse before execution"))
    with pytest.raises(ValueError,match="output must be new"):
        c.main()
    assert out.read_bytes()==b"original"
# ratios: loc_comments=153:38 imports_exports=8:9 calls_definitions=54:9
