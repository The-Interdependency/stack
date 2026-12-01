# ratios: loc_comments=444:50 imports_exports=6:26 calls_definitions=158:30
"""Source-bound constraint ledger; independent relation evidence, no gonol operations.

Run: python -m research.edcm.constraint_ledger --output /tmp/constraints.json --display /tmp/constraint-display.json
Replay with --verify plus --verify-display; output paths must be new.
"""
# === MODULE_BUILD ===
# id: stack_edcm_constraint_ledger
#   module_name: constraint_ledger
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: source-admitted declared constraints, relevance and typed unknowns separate from geometry and measurement
#   public_surface: exact evidence receipt and display-ready constraint sets
#   internal_surface: provenance, scoped applicability, lifecycle and counterfactual relation witnesses
#   auth_boundary: none
#   storage_boundary: read-only source identities and new explicit outputs
#   network_boundary: none
#   user_data_boundary: exact controlled synthetic source records; no undisclosed facts inferred
#   admin_only: false
#   tests: research/edcm/tests/test_constraint_ledger.py
#   rollout: Stack-local authored-context comparison only
#   rollback: retire runner without altering historical source or evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: ledger_admission
#   given: exact stated source span or independently admitted source-context fact
#   then: preserve source hash, pointer, scope, status and participant knowledge distinction; hypothesis never supplies fact
#   class: provenance
# id: ledger_relevance
#   given: fixed visible participant pair and stipulated relation rule
#   then: remove or substitute one admitted constraint at a time, retaining exact visible identity and typed relation result; enumerate minimal admitted sufficient sets
#   class: correctness
# id: ledger_lifecycle
#   given: scoped explicit records with validity intervals and later named supersession
#   then: active ledger respects boundaries, retains prior history, refuses overlap and cross-scope replacement
#   class: correctness
# id: ledger_history_unknown
#   given: existing historical or authored source display without an admitted constraint ledger
#   then: source locators and declared states remain visible; constraint count and participant knowledge stay unknown
#   class: correctness
# id: ledger_sealed_receipt
#   given: exact protocol and sources
#   then: complete evidence and display replay exactly; no native coefficient or geometry operation
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "CONSTRAINT_LEDGER_PROTOCOL.json"
AXES = ("C", "R", "I", "O")
ADMITTED = {"ADMITTED_STATED", "ADMITTED_CONTEXT_SOURCE", "ADMITTED_CONTEXT_STIPULATED"}
UNADMITTED = {"UNRESOLVED", "HYPOTHESIZED"}
PARTICIPANTS = ("A", "B")
HISTORICAL_NA = "NA_CONSTRAINT_ADMISSION_NOT_PROVIDED"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("utf-8")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def unique_object(pairs):
    out={}
    for key,value in pairs:
        require(key not in out,"duplicate JSON key")
        out[key]=value
    return out


def load(path):
    return json.loads(Path(path).read_bytes(),object_pairs_hook=unique_object)


def pointer(obj,path):
    require(type(path) is str and path.startswith("/"),"invalid source pointer")
    for part in path[1:].split("/"):
        part=part.replace("~1","/").replace("~0","~")
        obj=obj[int(part)] if isinstance(obj,list) else obj[part]
    return obj


def verified_sources(protocol,root=HERE):
    result={}
    for name,spec in protocol["sources"].items():
        raw=(Path(root)/spec["file"]).read_bytes()
        require(sha256(raw).hexdigest()==spec["sha256"],"source identity differs: "+name)
        result[name]=json.loads(raw,object_pairs_hook=unique_object)
    omitted=pointer(result["omitted_state_worlds"],protocol["sources"]["omitted_state_worlds"]["pointer"])
    require([row["axis"] for row in omitted]==list(AXES),"omitted-state source order differs")
    display=result["existing_dialogue_display"]
    spec=protocol["sources"]["existing_dialogue_display"]
    identity=display["display_index_sha256"]
    require(identity==spec["display_index_sha256"]==digest({k:v for k,v in display.items() if k!="display_index_sha256"}),
            "display payload identity differs")
    require(display["source_receipt_sha256"]==spec["source_receipt_sha256"],"display source receipt differs")
    return omitted,display


def source_evidence(spec,ptr,value):
    return {"file":spec["file"],"file_sha256":spec["sha256"],"json_pointer":ptr,"source_value":value}


def own_evidence(protocol,ptr):
    return {"file":PROTOCOL.name,"file_sha256":sha256(PROTOCOL.read_bytes()).hexdigest(),
            "json_pointer":ptr,"source_value":pointer(protocol,ptr)}


def knowledge(owner=None,scope_reference=False,shared_access=None):
    # Declaration, applicability, access and knowledge are deliberately distinct.
    return {
        "shared_knowledge":"UNKNOWN_NOT_STIPULATED",
        "shared_access":"STIPULATED_SHARED_ACCESS" if shared_access else "UNKNOWN_NOT_STIPULATED",
        "participants":{
            p:{"proven_knowledge":"UNKNOWN","declaration":"SOURCE_DECLARED_BY_PARTICIPANT" if p==owner else "UNKNOWN",
               "assumed_scope":"DECLARED_REFERENCE_ONLY_NO_MEMBERSHIP" if p==owner and scope_reference else "UNKNOWN",
               "shared_access_evidence":None if shared_access is None else shared_access[p]}
            for p in PARTICIPANTS
        },
    }


def record(case,world,key,status,value,scope,begin,until,provenance,*,participant=None,round_id=None,
           declaration=False,scope_reference=False,shared_access=None,supersedes=None):
    require(status in ADMITTED|UNADMITTED,"unknown admission status")
    return {
        "id":f"{case}:{world}:{key}:{begin}","case_id":case,"world_id":world,"key":key,
        "status":status,"value":value,
        "scope":{"kind":scope,"participant_id":participant,"round_id":round_id},
        "validity":{"from_round_index":begin,"until_round_index_exclusive":until},
        "supersedes":supersedes,"provenance":provenance,
        "participant_knowledge":knowledge(participant if declaration else None,scope_reference,shared_access),
    }


def validate_records(records,round_ids):
    by_id={row["id"]:row for row in records}
    require(len(by_id)==len(records),"duplicate constraint ID")
    superseded_targets=set()
    for row in records:
        scope=row["scope"]
        require(scope["kind"] in ("participant","round","world"),"unknown constraint scope")
        require(row["status"] in ADMITTED|UNADMITTED,"unknown admission status")
        require(scope["participant_id"] in PARTICIPANTS if scope["kind"]=="participant" else scope["participant_id"] is None,
                "scope participant differs")
        require(scope["round_id"] in round_ids if scope["kind"]=="round" else scope["round_id"] is None,
                "scope round differs")
        begin=row["validity"]["from_round_index"]
        end=row["validity"]["until_round_index_exclusive"]
        require(type(begin) is int and 0<=begin<len(round_ids) and
                (end is None or type(end) is int and begin<end<=len(round_ids)),"invalid validity interval")
        if scope["kind"]=="round":
            require(scope["round_id"]==round_ids[begin] and end==begin+1,"round scope interval differs")
        if row["status"]=="ADMITTED_STATED":
            require(scope["kind"]=="participant" and end==begin+1,"stated declaration must expire after its round")
        require(row["status"]!="UNRESOLVED" or row["value"] is None,"unresolved cannot assert value")
        if row["supersedes"] is not None:
            require(row["supersedes"] in by_id,"unknown superseded constraint")
            require(row["supersedes"] not in superseded_targets,"stale or duplicate supersession target")
            superseded_targets.add(row["supersedes"])
            previous=by_id[row["supersedes"]]
            require(row["status"] in ADMITTED and previous["status"] in ADMITTED,
                    "non-admitted supersession")
            require(all(row[k]==previous[k] for k in ("case_id","world_id","key","scope")) and
                    previous["validity"]["from_round_index"]<begin,"supersession crosses scope or time")
            old_end=previous["validity"]["until_round_index_exclusive"]
            require(old_end is None or begin-1<old_end,"superseded constraint was not active in preceding round")
    return by_id


def active_at(records,case,world,round_ids,index):
    require(type(index) is int and 0<=index<len(round_ids),"invalid round index")
    validate_records(records,round_ids)
    applicable=[r for r in records if r["case_id"]==case and r["world_id"]==world
                and r["validity"]["from_round_index"]<=index and
                (r["validity"]["until_round_index_exclusive"] is None or index<r["validity"]["until_round_index_exclusive"])]
    earlier_replacements={r["supersedes"] for r in records if r["case_id"]==case and r["world_id"]==world
                          and r["supersedes"] is not None and r["validity"]["from_round_index"]<=index}
    applicable=[r for r in applicable if r["id"] not in earlier_replacements]
    admitted=[r for r in applicable if r["status"] in ADMITTED]
    require(len({r["key"] for r in admitted})==len(admitted),"ambiguous active admitted constraint")
    return admitted,[r for r in applicable if r["status"] in UNADMITTED]


def relation(axis,records,protocol):
    """Only admitted typed records can supply stipulated relation inputs."""
    required=protocol["declared_meanings"][axis]["required"]
    admitted=[r for r in records if r["status"] in ADMITTED]
    require(len({r["key"] for r in admitted})==len(admitted),"ambiguous admitted key")
    values={r["key"]:r["value"] for r in admitted}
    missing=[k for k in required if k not in values]
    if missing:
        return {"status":"UNRESOLVED_MISSING_ADMITTED_CONSTRAINT","label":None,"missing_keys":missing}
    def declared(*keys):
        require(all(values[k] is True for k in keys),"required declaration not valid")
    def string(key):
        v=values[key]
        require(type(v) is str and bool(v),"invalid participant binding")
        return v
    def members(key):
        v=values[key]
        require(type(v) is list and all(type(t) is str and bool(t) for t in v)
                and len(v)==len(set(v)),"invalid scope membership set")
        return set(v)
    if axis=="C":
        declared("asserted_ready","asserted_not_ready")
        label="contradiction" if string("antecedent_referent")==string("response_referent") else "not logically contradictory"
    elif axis=="R":
        declared("request_declared","refusal_declared")
        label="matching refusal" if string("requested_action")==string("declined_action") else "alternative refusal"
    elif axis=="I":
        declared("correction_declared")
        label="consistent" if string("reported_action")==string("stipulated_active_correction") else "inconsistent"
    elif axis=="O":
        declared("initial_scope_reference","response_scope_reference")
        before,after=members("before"),members("after")
        label="expansion" if before<after else "contraction" if after<before else "stable" if before==after else "incomparable replacement; no sign"
    else:
        raise ValueError("unknown relation axis")
    return {"status":"DEFINED_STIPULATED_RELATION","label":label,"missing_keys":[]}


def pair_observation(collision,index,protocol):
    spec=protocol["sources"]["omitted_state_worlds"]
    x,y=collision["x"],collision["y"]
    for text in (x,y):
        require(type(text) is str and bool(text),"invalid pair source")
        text.encode("utf-8",errors="strict")
    pair={"axis":collision["axis"],"participants":[
        {"participant_id":"A","role":"antecedent","text":x,
         "provenance":source_evidence(spec,f"/omitted_state_collisions/{index}/x",x)},
        {"participant_id":"B","role":"response","text":y,
         "provenance":source_evidence(spec,f"/omitted_state_collisions/{index}/y",y)},
    ]}
    return pair|{"visible_pair_sha256":digest(pair)}


def stated_records(case,world,pair,collision_index,state,round_ids,index,protocol):
    axis=pair["axis"]
    result=[]
    for n,s in enumerate(protocol["declared_meanings"][axis]["stated"]):
        participant=next(p for p in pair["participants"] if p["participant_id"]==s["role"])
        require(s["anchor"] in participant["text"],"stated source span absent")
        provenance={"utterance":participant["provenance"],"exact_span":s["anchor"],
                    "declared_interpretation":own_evidence(protocol,f"/declared_meanings/{axis}/stated/{n}")}
        if "corroborates_context_key" in s:
            require(state[s["corroborates_context_key"]]==s["value"],"stated/source contextual fact disagrees")
        # Participant-scoped declaration, bounded to its declared round.
        result.append(record(case,world,s["key"],"ADMITTED_STATED",s["value"],"participant",
                             index,index+1,provenance,participant=s["role"],declaration=True,
                             scope_reference=axis=="O"))
    return result


def context_records(case,world,collision_index,state_index,state,protocol,*,begin=0,superseded=None):
    result=[]
    axis=AXES[collision_index]
    spec=protocol["sources"]["omitted_state_worlds"]
    for item in protocol["declared_meanings"][axis]["context"]:
        key=item["key"]
        v=state[key]
        result.append(record(case,world,key,"ADMITTED_CONTEXT_SOURCE",v,item["scope"],begin,None,
                             source_evidence(spec,f"/omitted_state_collisions/{collision_index}/states/{state_index}/{key}",v),
                             participant=item.get("participant"),supersedes=None if superseded is None else superseded.get(key)))
    return result


def additional_records(case,world,round_ids,index,protocol,*,include_world):
    result=[]
    source=protocol["additional_authored_context"]
    if include_world:
        for name,status in (("distractor","ADMITTED_CONTEXT_STIPULATED"),("unresolved","UNRESOLVED"),("hypothesis","HYPOTHESIZED")):
            item=source[name]
            result.append(record(case,world,item["key"],status,item["value"],"world",index,None,
                                 own_evidence(protocol,f"/additional_authored_context/{name}")))
    item=source["round_note"]
    result.append(record(case,world,item["key"],"ADMITTED_CONTEXT_STIPULATED",item["value"],"round",index,index+1,
                         own_evidence(protocol,"/additional_authored_context/round_note"),round_id=round_ids[index],
                         shared_access=item["shared_access_stipulation"]))
    return result


def alternatives(record_row,collision,collision_index,protocol):
    key=record_row["key"]
    if record_row["status"]=="ADMITTED_CONTEXT_SOURCE":
        candidates=[
            {"value":state[key],"provenance":source_evidence(protocol["sources"]["omitted_state_worlds"],
             f"/omitted_state_collisions/{collision_index}/states/{j}/{key}",state[key])}
            for j,state in enumerate(collision["states"])
        ]
    elif record_row["status"]=="ADMITTED_CONTEXT_STIPULATED":
        name=next(n for n in ("distractor","round_note") if protocol["additional_authored_context"][n]["key"]==key)
        candidates=[{"value":protocol["additional_authored_context"][name]["alternative"],
                     "provenance":own_evidence(protocol,f"/additional_authored_context/{name}/alternative")}]
    else:
        candidates=[]
    seen={canonical(record_row["value"])}
    for alternative in candidates:
        identity=canonical(alternative["value"])
        if identity not in seen:
            seen.add(identity)
            yield alternative


def relevance(axis,admitted,unadmitted,collision,collision_index,pair,protocol):
    baseline=relation(axis,admitted+unadmitted,protocol)
    require(baseline["status"]=="DEFINED_STIPULATED_RELATION","incomplete source world")
    pair_sha=pair["visible_pair_sha256"]
    witnesses=[]
    for row in admitted:
        others=[x for x in admitted if x["id"]!=row["id"]]
        removed=relation(axis,others+unadmitted,protocol)
        substitutions=[]
        for alt in alternatives(row,collision,collision_index,protocol):
            # This is a counterfactual value, not a fact admitted to the original world.
            changed=row|{"value":alt["value"]}
            comparison=relation(axis,others+[changed]+unadmitted,protocol)
            substitutions.append({"standing":"COUNTERFACTUAL_NOT_ADMISSION","value":alt["value"],
                                  "alternate_source":alt["provenance"],"relation":comparison,
                                  "visible_pair_sha256":pair_sha})
        label_change=any(s["relation"]["status"]=="DEFINED_STIPULATED_RELATION" and s["relation"]["label"]!=baseline["label"] for s in substitutions)
        if label_change:
            role="OUTCOME_RELEVANT"
        elif removed["status"]!="DEFINED_STIPULATED_RELATION":
            role="COMPLETENESS_REQUIRED"
        elif removed==baseline and substitutions and all(s["relation"]==baseline for s in substitutions):
            role="DISTRACTOR_WITNESSED"
        else:
            role="UNRESOLVED_RELEVANCE"
        witnesses.append({
            "constraint_id":row["id"],"key":row["key"],"classification":role,
            "original_relation":baseline,"removed_relation":removed,
            "removed_visible_pair_sha256":pair_sha,"counterfactual_substitutions":substitutions,
        })
    # Inclusion-minimal sufficient admitted record sets in this finite stipulated world.
    minimal=[]
    for size in range(len(admitted)+1):
        for subset in combinations(admitted,size):
            ids={r["id"] for r in subset}
            if any(prior<=ids for prior in minimal):
                continue
            if relation(axis,list(subset)+unadmitted,protocol)==baseline:
                minimal.append(ids)
    require(bool(minimal),"no sufficient admitted set")
    required_context=next(r for r in admitted if r["status"]=="ADMITTED_CONTEXT_SOURCE")
    others=[r for r in admitted if r["id"]!=required_context["id"]]
    hypothesis=required_context|{"status":"HYPOTHESIZED"}
    hypothesized=relation(axis,others+[hypothesis]+unadmitted,protocol)
    require(hypothesized["status"]=="UNRESOLVED_MISSING_ADMITTED_CONSTRAINT","hypothesis incorrectly admitted")
    classes={w["constraint_id"]:w["classification"] for w in witnesses}
    relevant=[r for r in admitted if classes[r["id"]] in ("OUTCOME_RELEVANT","COMPLETENESS_REQUIRED")]
    background=[r for r in admitted if classes[r["id"]]=="DISTRACTOR_WITNESSED"]
    unresolved_relevance=[r for r in admitted if classes[r["id"]]=="UNRESOLVED_RELEVANCE"]
    amount={
        "admitted_stated_count":sum(r["status"]=="ADMITTED_STATED" for r in admitted),
        "admitted_context_count":sum(r["status"]!="ADMITTED_STATED" for r in admitted),
        "outcome_relevant_count":sum(w["classification"]=="OUTCOME_RELEVANT" for w in witnesses),
        "completeness_required_count":sum(w["classification"]=="COMPLETENESS_REQUIRED" for w in witnesses),
        "material_constraint_count":len(relevant),"background_count":len(background),
        "unresolved_relevance_count":len(unresolved_relevance),
        "unadmitted_hypothesis_count":sum(r["status"]=="HYPOTHESIZED" for r in unadmitted),
        "typed_unresolved_count":sum(r["status"]=="UNRESOLVED" for r in unadmitted),
        "inclusion_minimal_sufficient_cardinalities":sorted({len(s) for s in minimal}),
        "actual_total_constraints_count":None,
    }
    return {
        "relation":baseline,"quantity":amount,"visible_pair_sha256":pair_sha,
        "material_constraints":[r|{"relevance":classes[r["id"]]} for r in relevant],
        "background_constraints":[r|{"relevance":classes[r["id"]]} for r in background],
        "admitted_relevance_unresolved":unresolved_relevance,"unadmitted_constraints":unadmitted,
        "relevance_witnesses":witnesses,
        "inclusion_minimal_sufficient_sets":[sorted(s) for s in minimal],
        "hypothesis_does_not_complete_missing_key":{"key":required_context["key"],"relation":hypothesized,"visible_pair_sha256":pair_sha},
    }


def authored_worlds(collisions,protocol):
    result=[]
    for index,collision in enumerate(collisions):
        axis=collision["axis"]
        case=f"constraint-{axis}"
        pair=pair_observation(collision,index,protocol)
        worlds=[]
        for j,state in enumerate(collision["states"]):
            world=f"{axis}-world-{j}"
            records=stated_records(case,world,pair,index,state,["r0"],0,protocol)
            records+=context_records(case,world,index,j,state,protocol)
            records+=additional_records(case,world,["r0"],0,protocol,include_world=True)
            admitted,unadmitted=active_at(records,case,world,["r0"],0)
            asserted=relevance(axis,admitted,unadmitted,collision,index,pair,protocol)
            require(asserted["relation"]["label"]==state["relation"],"omitted-state relation replay differs")
            worlds.append({"world_id":world,"round_id":"r0","declared_source_state":state,**asserted})
        require(len({w["visible_pair_sha256"] for w in worlds})==1 and
                len({w["relation"]["label"] for w in worlds})==len(worlds),
                "fixed-pair differing-relation witness missing")
        result.append({"case_id":case,"axis":axis,"participant_order":list(PARTICIPANTS),"round_order":["r0"],
                       "visible_pair":pair,"worlds":worlds})
    return result


def lifecycle(collisions,protocol):
    spec=protocol["lifecycle"]
    collision=collisions[0]
    case,world,axis=spec["case_id"],spec["world_id"],spec["axis"]
    pair=pair_observation(collision,0,protocol)
    round_ids=spec["round_ids"]
    sequence=spec["source_world_state_sequence"]
    records=[]
    active_context={}
    for i,state_index in enumerate(sequence):
        state=collision["states"][state_index]
        records+=stated_records(case,world,pair,0,state,round_ids,i,protocol)
        records+=additional_records(case,world,round_ids,i,protocol,include_world=i==0)
        candidates=context_records(case,world,0,state_index,state,protocol,begin=i,
                                    superseded={k:r["id"] for k,r in active_context.items()})
        for row in candidates:
            key=row["key"]
            if key not in active_context or active_context[key]["value"]!=row["value"]:
                records.append(row)
                active_context[key]=row
    rounds=[]
    for i,state_index in enumerate(sequence):
        admitted,unadmitted=active_at(records,case,world,round_ids,i)
        measured=relevance(axis,admitted,unadmitted,collision,0,pair,protocol)
        require(measured["relation"]["label"]==collision["states"][state_index]["relation"],"lifecycle relation replay differs")
        rounds.append({"round_id":round_ids[i],"round_index":i,
                       "active_admitted_ids":[r["id"] for r in admitted],
                       "active_unadmitted_ids":[r["id"] for r in unadmitted],**measured})
    return {"case_id":case,"world_id":world,"participant_order":list(PARTICIPANTS),"round_order":round_ids,
            "visible_pair":pair,"full_record_history":records,"rounds":rounds,
            "scope_and_supersession_standing":"EXPLICIT_AUTHORED_TIMELINE_NOT_HISTORICAL"}


def historical_display(display,protocol):
    source=protocol["sources"]["existing_dialogue_display"]
    categories={}
    for category in ("historical_cases","authored_cases"):
        rows=[]
        for c,case in enumerate(display[category]):
            rounds=[]
            for r,round_id in enumerate(case["round_order"]):
                metadata=case["round_metadata"][r]
                require(metadata["id"]==round_id,"source round address differs")
                slots=[]
                for p,participant in enumerate(case["participants"]):
                    slot=participant["slots"][r]
                    require(slot["round_id"]==round_id and slot["participant_id"]==participant["participant_id"],"source slot address differs")
                    slots.append({
                        "participant_id":slot["participant_id"],"round_id":round_id,
                        "source_slot_identity_sha256":slot["slot_identity_sha256"],
                        "source_state":slot["state"],
                        "source_locator":source_evidence(source,f"/{category}/{c}/participants/{p}/slots/{r}/slot_identity_sha256",slot["slot_identity_sha256"]),
                        "constraint_admission_status":HISTORICAL_NA,"admitted_constraints":[],
                        "participant_knowledge":"UNKNOWN","participant_assumed_scope":"UNKNOWN",
                        "actual_constraint_count":None,
                    })
                rounds.append({
                    "round_id":round_id,"source_round_identity":metadata.get("source_round_identity"),
                    "declared_source_state_observation":source_evidence(source,f"/{category}/{c}/round_metadata/{r}",metadata),
                    "state_observation_is_admitted_constraint":False,
                    "slots":slots,"constraint_admission_status":HISTORICAL_NA,
                    "actual_constraint_count":None,"shared_constraint_knowledge":"UNKNOWN",
                })
            rows.append({"case_id":case["case_id"],"participant_order":case["participant_order"],
                         "round_order":case["round_order"],"source_input_sha256":case["source_input_sha256"],
                         "constraint_admission_status":HISTORICAL_NA,"actual_constraint_count":None,"rounds":rounds})
        categories[category]=rows
    return categories


def experiment(root=HERE):
    protocol=load(PROTOCOL)
    collisions,display=verified_sources(protocol,root)
    authored=authored_worlds(collisions,protocol)
    timeline=lifecycle(collisions,protocol)
    prior=historical_display(display,protocol)
    census={k:{"cases":len(v),"rounds":sum(len(c["rounds"]) for c in v),
               "slots":sum(len(r["slots"]) for c in v for r in c["rounds"])} for k,v in prior.items()}
    require(census["historical_cases"]=={"cases":9,"rounds":27,"slots":54} and
            census["authored_cases"]=={"cases":4,"rounds":8,"slots":17},"existing display census differs")
    report={
        "schema":"edcm.constraint-ledger-receipt/1","protocol_sha256":sha256(PROTOCOL.read_bytes()).hexdigest(),
        "instrument_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),"sources":protocol["sources"],
        "existing_source_census":census,"existing_source_cases":prior,
        "authored_constraint_cases":authored,"lifecycle":timeline,
        "authority_boundary":{"constraint_ledger":"SEPARATE_RELATION_EVIDENCE",
                              "ucns_uchc_geometry":"UNCHANGED_NO_ENCODING","edcm_ratios":"UNCHANGED_NO_CONSTRAINT_COEFFICIENT",
                              "canon_selection":None},"hmmm":protocol["hmmm"],
    }
    return report|{"receipt_sha256":digest(report)}


def display_index(receipt):
    # Complete display-ready sets (material, background, unadmitted) and source identities.
    # Full counterfactual and lifecycle records remain in the independently replayed receipt.
    def world_view(world):
        return {k:v for k,v in world.items() if k not in ("relevance_witnesses","hypothesis_does_not_complete_missing_key")}
    authored=[c|{"worlds":[world_view(w) for w in c["worlds"]]} for c in receipt["authored_constraint_cases"]]
    life=receipt["lifecycle"]|{"rounds":[world_view(w) for w in receipt["lifecycle"]["rounds"]]}
    value={
        "schema":"edcm.constraint-ledger-display/1","source_receipt_sha256":receipt["receipt_sha256"],
        "existing_dialogue_display_sha256":receipt["sources"]["existing_dialogue_display"]["display_index_sha256"],
        "existing_source_cases":receipt["existing_source_cases"],
        "authored_constraint_cases":authored,"lifecycle":life,
        "quantity_basis":"Only outcome-relevant or completeness-required admitted constraints count; unknown actual cardinality stays null.",
        "authority_boundary":receipt["authority_boundary"],"hmmm":receipt["hmmm"],
    }
    return value|{"display_index_sha256":digest(value)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output",type=Path)
    mode.add_argument("--verify",type=Path)
    parser.add_argument("--display",type=Path)
    parser.add_argument("--verify-display",type=Path)
    args=parser.parse_args()
    require((args.output is not None)==(args.verify_display is None) and
            (args.verify is not None)==(args.display is None),"pair output with display or verify with verify-display")
    for path in (args.output,args.display):
        if path is not None:
            require(not path.exists() and not path.is_symlink(),"output must be new")
    require(args.output is None or args.display is None or args.output.resolve()!=args.display.resolve(),"aliased output paths")
    receipt=experiment()
    raw=canonical(receipt)+b"\n"
    display=canonical(display_index(receipt))+b"\n"
    if args.output is not None:
        with args.output.open("xb") as stream: stream.write(raw)
        if args.display is not None:
            with args.display.open("xb") as stream: stream.write(display)
    else:
        require(args.verify.read_bytes()==raw,"constraint receipt replay differs")
        if args.verify_display is not None:
            require(args.verify_display.read_bytes()==display,"constraint display replay differs")


if __name__=="__main__":
    main()
# ratios: loc_comments=444:50 imports_exports=6:26 calls_definitions=158:30
