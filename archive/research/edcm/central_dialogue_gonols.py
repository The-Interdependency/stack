# ratios: loc_comments=371:54 imports_exports=13:21 calls_definitions=142:28
"""Derive central dialogue gonol disks and separately attached ordered ratios.

Run in the exact historical Stack a3 environment:
  OPENBLAS_NUM_THREADS=1 python -m research.edcm.central_dialogue_gonols --output /tmp/dialogue.json --display-index /tmp/dialogue-display.json
  OPENBLAS_NUM_THREADS=1 python -m research.edcm.central_dialogue_gonols --verify /tmp/dialogue.json

Native geometry affixiates verified already-closed participant disks. Ratio
readouts consume only original measured q vectors, never native geometry.
"""
# === MODULE_BUILD ===
# id: stack_edcm_central_dialogue_gonols
#   module_name: central_dialogue_gonols
#   module_kind: instrument
#   summary: derives complete central round/sequence disks and source-bound directed same-axis and cross-axis participant ratios
#   owner: The-Interdependency/stack
#   public_surface: load_source, derive_case, ratio_vectors, run, display_index, main
#   internal_surface: exact parent receipt replay, native closed affixiation, aligned gaps, directed pair ratio availability and relative denominator guard
#   auth_boundary: none
#   storage_boundary: exclusive new native receipt and display files outside Git repositories
#   network_boundary: none
#   user_data_boundary: sealed synthetic historical trajectory and authored controls only
#   admin_only: false
#   tests: research/edcm/tests/test_central_dialogue_gonols.py
#   rollout: Stack-local derived candidate only
#   rollback: retire candidate preserving prior source and new sealed evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: central_dialogue_source
#   given: exact sealed participant-sequential source and producer identities
#   then: complete source and display replay before derivation, and every original measured target and raw q remain unchanged
#   class: provenance
# id: central_dialogue_native_order
#   given: at least two declared participants all with closed round disks
#   then: native central round directly affixiates those exact closed roots in declared order, and chronological complete segments directly retain central round roots
#   class: correctness
# id: central_dialogue_gap
#   given: fewer than two declared participants or any unavailable declared participant round
#   then: no central round disk, partial bridge or synthetic zero geometry; aligned gap stays typed outside geometry
#   class: correctness
# id: central_dialogue_ratio
#   given: two ordered available original signed q vectors for an aligned round
#   then: compute corresponding and cross-axis ordered ratios independently with denominator-relative guard, preserving sign, numeric zeros and typed unavailable denominators
#   class: correctness
# id: central_dialogue_ratio_independent
#   given: a declared ordered pair of distinct participants
#   then: missing source slots and closed but unmeasured observations remain typed separately, and complete dialogue geometry never controls otherwise available pair evidence
#   class: correctness
# === END CONTRACTS ===
from __future__ import annotations
import argparse
from copy import deepcopy
import gzip
from hashlib import sha256
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform

from research.edcm import epicycle_projection as e
from research.edcm import participant_sequential_gonols as pseq

PROTOCOL = Path(__file__).with_name("CENTRAL_DIALOGUE_GONOLS_PROTOCOL.json")
PROTOCOL_BYTES = PROTOCOL.read_bytes()
P = json.loads(PROTOCOL_BYTES)
ID = P["identity"]
AXES = tuple(P["axis_order"])
EPS = P["ratio_measurement"]["denominator_guard"]["epsilon"]


def sha(data):
    return sha256(data).hexdigest()


def load_source():
    """Admit only the exact immutable parent source and its independent replay."""
    parent=Path(pseq.__file__).parent
    e.require(sha(Path(pseq.__file__).read_bytes())==ID["participant_instrument_sha256"] and
              sha(pseq.PROTOCOL.read_bytes())==ID["participant_protocol_sha256"],"participant source differs")
    compressed=(parent/ID["participant_receipt_path"]).read_bytes()
    e.require(sha(compressed)==ID["participant_receipt_file_sha256"],"participant compressed seal differs")
    raw=gzip.decompress(compressed)
    e.require(sha(raw)==ID["participant_receipt_decompressed_sha256"],"participant receipt bytes differ")
    source=json.loads(raw)
    e.require(source["schema"]=="edcm.participant-sequential-gonols-receipt/1" and
              source["receipt_sha256"]==ID["participant_receipt_sha256"]==
              e.digest({k:v for k,v in source.items() if k!="receipt_sha256"}),"participant receipt identity differs")
    e.require(source["protocol_sha256"]==ID["participant_protocol_sha256"] and
              source["instrument_sha256"]==ID["participant_instrument_sha256"] and
              tuple(source["axis_order"])==AXES==tuple(e.AXES),"participant protocol/axes differ")
    e.require(source["source_identity"]["trajectory_receipt_sha256"]==ID["trajectory_source_receipt_sha256"],
              "ancestral measurement seal differs")
    parent_identity=source["producer_identity"]
    e.require(parent_identity["work_graph_sha256"]==ID["producer_work_graph_sha256"],"producer graph differs")
    for name,key in (("edcm","edcm_commit"),("ucns","ucns_commit"),("uchc","uchc_source_commit")):
        e.require(parent_identity["producers"][name]["commit"]==ID[key],"producer differs: "+name)
    e.require(parent_identity["producers"]["uchc"]["version"]==ID["uchc_version"] and
              parent_identity["producers"]["uchc"]["wheel_sha256"]==ID["uchc_wheel_sha256"],"UCHC release differs")
    display_raw=(parent/ID["participant_display_path"]).read_bytes()
    e.require(sha(display_raw)==ID["participant_display_file_sha256"],"parent display file differs")
    display=json.loads(display_raw)
    e.require(display["display_index_sha256"]==ID["participant_display_sha256"]==
              e.digest({k:v for k,v in display.items() if k!="display_index_sha256"}),"parent display digest differs")
    # Independent native replay, including sealed raw source ingress and all
    # participant round/segment identities; no old measurement arithmetic.
    replay=pseq.run()
    e.require(e.canonical(replay)+b"\n"==raw,"independent participant source replay differs")
    e.require(e.canonical(pseq.display_index(replay))+b"\n"==display_raw,"parent display replay differs")
    return source


def na(reason):
    return {"state":"NA","reason":reason,"value":None}


def numeric(value):
    return {"state":"NUMERIC","value":value}


def valid_vector(q):
    if not isinstance(q,list) or len(q)!=len(AXES):
        return False
    try:
        return all(type(x) in (float,int) and math.isfinite(x) for x in q)
    except OverflowError:
        return False


def ratio_vectors(numerator,denominator):
    """Finite signed coordinate ratios; denominator guards are column-specific."""
    e.require(valid_vector(numerator) and valid_vector(denominator),"invalid ratio operands")
    maximum=max(abs(v) for v in denominator)
    threshold=EPS*maximum
    defined=[abs(v)>threshold for v in denominator]
    def cell(n,d,safe):
        if not safe:
            return na("DENOMINATOR_AT_OR_BELOW_RELATIVE_GUARD")
        try:
            value=n/d
        except OverflowError:
            return na("NONFINITE_RATIO")
        return numeric(value) if math.isfinite(value) else na("NONFINITE_RATIO")
    matrix=[[cell(n,d,safe) for d,safe in zip(denominator,defined,strict=True)] for n in numerator]
    return {"denominator_guard":{"epsilon":EPS,"denominator_max_abs":maximum,"threshold":threshold,
                                  "denominator_axis_states":["NUMERIC" if ok else "NA_DENOMINATOR" for ok in defined]},
            "axis_ratios":[deepcopy(matrix[i][i]) for i in range(len(AXES))],
            "cross_axis_ratios":matrix}


def _target(ref,synthetic=False):
    """Keep original measured utterance target distinct from participant round disk."""
    evidence=ref["measurement_evidence"]
    raw=evidence.get("raw")
    values=deepcopy(raw["coordinates"]) if raw is not None else None
    observed=evidence["state"]==("SYNTHETIC_NUMERIC_CONTROL" if synthetic else "HISTORICAL_RAW_OBSERVATION")
    if observed:
        e.require(valid_vector(values),"available original raw vector invalid")
        if not synthetic:
            e.require(tuple(evidence["axis_order"])==AXES and raw["status"]=="OBSERVED" and
                      e.digest(raw)==evidence["raw_sha256"] and
                      evidence["measured_native_graph_receipt"]==raw["native_receipt"],"original measured target differs")
    return {"participant_id":ref["participant_id"],"slot_state":ref["slot_state"],
            "participant_round_disk_receipt":ref.get("round_disk_receipt"),
            "participant_round_graph_receipt":ref.get("round_graph_receipt"),
            "measurement_state":evidence["state"],"measurement_reason":evidence.get("reason"),
            "measurement_scope":evidence.get("measurement_scope"),
            "source_locator":deepcopy(evidence.get("source_locator")),
            "source_file_sha256":evidence.get("source_file_sha256"),
            "raw_sha256":evidence.get("raw_sha256"),"raw_coordinates":values,
            "measured_native_graph_receipt":evidence.get("measured_native_graph_receipt"),
            "measured_native_root_receipt":evidence.get("measured_native_root_receipt"),
            "available":observed}


def unavailable_cells(reason):
    return {"denominator_guard":None,
            "axis_ratios":[na(reason) for _ in AXES],
            "cross_axis_ratios":[[na(reason) for _ in AXES] for _ in AXES]}


def _pair_record(numerator,denominator,synthetic=False):
    e.require(numerator["participant_id"]!=denominator["participant_id"],"self-pair not admitted")
    a,b=_target(numerator,synthetic),_target(denominator,synthetic)
    result={"numerator_participant_id":a["participant_id"],"denominator_participant_id":b["participant_id"],
            "standing":"synthetic arithmetic control" if synthetic else "source-bound ordered ratio candidate when historical measurements are present",
            "axis_order":list(AXES),"cross_axis_rows":"numerator","cross_axis_columns":"denominator",
            "numerator_target":a,"denominator_target":b}
    missing=[side for side,v in (("NUMERATOR",a),("DENOMINATOR",b)) if v["slot_state"]!="CLOSED"]
    if missing:
        reason=("_AND_".join(missing))+"_PARTICIPANT_ROUND_UNAVAILABLE"
        return result|{"state":"NA_MISSING_PARTICIPANT_ROUND","reason":reason}|unavailable_cells(reason)
    unmeasured=[side for side,v in (("NUMERATOR",a),("DENOMINATOR",b)) if not v["available"]]
    if unmeasured:
        reason=("_AND_".join(unmeasured))+"_MEASUREMENT_UNAVAILABLE"
        return result|{"state":"NA_MEASUREMENT_UNAVAILABLE","reason":reason}|unavailable_cells(reason)
    return result|{"state":"AVAILABLE_RATIO_EVIDENCE"}|ratio_vectors(a["raw_coordinates"],b["raw_coordinates"])


def _ordered_pairs(refs,synthetic=False):
    return [_pair_record(a,b,synthetic) for a in refs for b in refs if a["participant_id"]!=b["participant_id"]]


def source_ref(slot):
    disk=slot["round_disk"]
    return {"participant_id":slot["participant_id"],"slot_state":slot["state"],
            "source_round_identity":slot["source_round_identity"],
            "slot_identity_sha256":slot["slot_identity_sha256"],
            "declared_participant_role":slot["declared_participant_role"],
            "occurrence_roles":deepcopy(slot["occurrence_roles"]),
            "occurrences":deepcopy(slot["occurrences"]),
            "source_recovered":slot.get("source_recovered"),
            "round_disk_receipt":disk["disk_receipt"] if disk else None,
            "round_graph_receipt":disk["graph_receipt"] if disk else None,
            "round_packet_sha256":disk["packet_sha256"] if disk else None,
            "measurement_evidence":deepcopy(slot["measurement_evidence"])}


def replay_disk(disk,text_parts):
    """Reconsume an already-closed native root; never reconstruct flattened text."""
    packet=disk["native_packet"]
    obj=e.geometry.replay_closed(packet)
    e.require(e.geometry.closed_record(obj)==packet,"native source graph replay differs")
    root=e.validate_record(packet,expected_text="".join(text_parts),expected_terms=text_parts,
                           expected_source=disk["source"],radius=1)
    e.require(root.receipt==disk["disk_receipt"] and packet["graph"]["receipt"]==disk["graph_receipt"] and
              e.digest(packet)==disk["packet_sha256"],"native root/graph identity differs")
    return obj


def source_tag(kind,identity):
    return "edcm:central-dialogue:"+kind+":"+e.digest(identity)


def close_round(case_id,round_id,ordered_slots):
    nodes,children,texts=[],[],[]
    for slot in ordered_slots:
        disk=slot["round_disk"]
        e.require(slot["state"]=="CLOSED" and disk is not None,"central member unavailable")
        node=replay_disk(disk,[o["source_text"] for o in slot["occurrences"]])
        nodes.append(node)
        texts.append(slot["source_recovered"])
        children.append({"participant_id":slot["participant_id"],"round_id":slot["round_id"],
                         "child_receipt":disk["disk_receipt"],"child_graph_receipt":disk["graph_receipt"],
                         "child_packet_sha256":disk["packet_sha256"],"slot_identity_sha256":slot["slot_identity_sha256"]})
    e.require(len(nodes)>=2,"central dialogue requires two declared participants")
    identity={"case_id":case_id,"source_round_id":round_id,
              "ordered_participants":[x["participant_id"] for x in children],
              "ordered_participant_round_receipts":[x["child_receipt"] for x in children]}
    obj,disk=pseq.close_sequence(nodes,children,texts,source_tag("round",identity))
    return obj,disk,"".join(texts)


def close_segment(case_id,rounds,nodes):
    children=[{"round_id":r["round_id"],"round_index":r["round_index"],
               "child_receipt":r["dialogue_disk"]["disk_receipt"],
               "child_graph_receipt":r["dialogue_disk"]["graph_receipt"],
               "child_packet_sha256":r["dialogue_disk"]["packet_sha256"]} for r in rounds]
    indices=[r["round_index"] for r in rounds]
    e.require(indices==list(range(indices[0],indices[-1]+1)),"central native segment crossed aligned gap")
    identity={"case_id":case_id,"ordered_round_ids":[r["round_id"] for r in rounds],
              "ordered_dialogue_round_receipts":[c["child_receipt"] for c in children]}
    _,disk=pseq.close_sequence(nodes,children,[r["source_recovered_grouped"] for r in rounds],source_tag("segment",identity))
    return {"round_ids":identity["ordered_round_ids"],"round_indices":indices,"stack_disk":disk}


def segments(case_id,rounds,nodes):
    result,run,node_run=[],[],[]
    def finish():
        if run:
            result.append({"segment_index":len(result)}|close_segment(case_id,run,node_run))
            run.clear(); node_run.clear()
    for r,obj in zip(rounds,nodes,strict=True):
        if obj is None:
            finish()
        else:
            run.append(r); node_run.append(obj)
    finish()
    return result


def _derive_case(case):
    """Internal composition of a verified source case; never user ingress."""
    order=case["participant_order"]
    rounds_order=case["round_order"]
    participants=case["participants"]
    e.require(bool(rounds_order) and bool(order) and len(set(order))==len(order) and
              [p["participant_id"] for p in participants]==order,"participant order differs")
    e.require(len(set(rounds_order))==len(rounds_order),"round order differs")
    for participant in participants:
        e.require([s["round_id"] for s in participant["slots"]]==rounds_order and
                  [s["round_index"] for s in participant["slots"]]==list(range(len(rounds_order))) and
                  all(s["participant_id"]==participant["participant_id"] for s in participant["slots"]),
                  "source participant aligned slots differ")
    rounds,nodes=[],[]
    for index,rid in enumerate(rounds_order):
        slots=[participant["slots"][index] for participant in participants]
        refs=[source_ref(slot) for slot in slots]
        unavailable=[{"participant_id":slot["participant_id"],"slot_state":slot["state"]}
                     for slot in slots if slot["state"]!="CLOSED"]
        record={"round_id":rid,"round_index":index,
                "source_round_metadata":deepcopy(case["round_metadata"][index]),
                "participant_refs":refs,"unavailable_participants":unavailable,
                "dialogue_disk":None,"source_recovered_grouped":None,
                "ordered_pair_ratios":_ordered_pairs(refs)}
        if len(order)<2:
            record["state"]="NA_FEWER_THAN_TWO_DECLARED_PARTICIPANTS"
            obj=None
        elif unavailable:
            record["state"]="NA_INCOMPLETE_PARTICIPANT_ROUND"
            obj=None
        else:
            obj,disk,text=close_round(case["case_id"],rid,slots)
            record.update(state="CLOSED",dialogue_disk=disk,source_recovered_grouped=text)
        rounds.append(record); nodes.append(obj)
    closed_segments=segments(case["case_id"],rounds,nodes)
    complete=all(r["state"]=="CLOSED" for r in rounds)
    if complete:
        e.require(len(closed_segments)==1,"complete central stack segment differs")
        root={"state":"CLOSED","disk_receipt":closed_segments[0]["stack_disk"]["disk_receipt"]}
    else:
        root={"state":"NA","reason":"ALIGNED_GAPS" if closed_segments else "NO_COMPLETE_DIALOGUE_ROUND"}
    return {"case_id":case["case_id"],"source_transform":case["source_transform"],
            "source_case_sha256":e.digest(case),"participant_order":order,"round_order":rounds_order,
            "rounds":rounds,"segments":closed_segments,"complete_aligned_stack_receipt":root}


def derive_case(case_id):
    """Public ingress accepts an exact sealed source case ID, never arbitrary q."""
    e.require(isinstance(case_id,str) and bool(case_id),"sealed case ID required")
    source=load_source()
    matched=[c for c in source["historical_cases"]+source["authored_cases"] if c["case_id"]==case_id]
    e.require(len(matched)==1,"sealed source case absent")
    return _derive_case(matched[0])


def ratio_controls():
    a,b=P["numeric_controls"]["A"],P["numeric_controls"]["B"]
    ab,ba=ratio_vectors(a,b),ratio_vectors(b,a)
    zeros=ratio_vectors(a,[0.0]*len(AXES))
    checks={"zero_numerator_numeric":ab["axis_ratios"][1]==numeric(0.0),
            "inverse_zero_denominator_typed":ba["axis_ratios"][1]["state"]=="NA",
            "nearzero_numerator_numeric":ab["axis_ratios"][2]["state"]=="NUMERIC",
            "inverse_nearzero_denominator_typed":ba["axis_ratios"][2]["state"]=="NA",
            "all_zero_denominator_typed":all(c["state"]=="NA" for c in zeros["axis_ratios"]),
            "cross_axis_diagonals_equal":all(r["axis_ratios"][i]==r["cross_axis_ratios"][i][i]
                                             for r in (ab,ba) for i in range(len(AXES)))}
    pairs=0
    for i in range(len(AXES)):
        for j in range(len(AXES)):
            x,y=ab["cross_axis_ratios"][i][j],ba["cross_axis_ratios"][j][i]
            if x["state"]==y["state"]=="NUMERIC":
                e.require(math.isclose(x["value"]*y["value"],1,rel_tol=1e-12,abs_tol=1e-12),
                          "ordered cross-axis reciprocal control differs")
                pairs+=1
    synthetic=[{"participant_id":sid,"slot_state":"CLOSED",
                "measurement_evidence":{"state":"SYNTHETIC_NUMERIC_CONTROL","raw":{"coordinates":values}}}
               for sid,values in (("A",a),("B",b))]
    synthetic.append({"participant_id":"C","slot_state":"NA_NO_CONTRIBUTION","measurement_evidence":{"state":"NA"}})
    observed=_ordered_pairs(synthetic,synthetic=True)
    checks["pair_independent_of_third_missing"]= [r["state"] for r in observed].count("AVAILABLE_RATIO_EVIDENCE")==2 and [
        r["state"] for r in observed].count("NA_MISSING_PARTICIPANT_ROUND")==4
    e.require(all(checks.values()),"frozen numeric ratio control failed")
    return {"standing":P["numeric_controls"]["standing"],"checks":checks,"safe_reciprocal_transpose_cells":pairs,
            "A_over_B":ab,"B_over_A":ba,"zero_denominator":zeros,"three_participant_ordered_pairs":observed}


def native_controls(source,historical,authored):
    base=next(c for c in source["historical_cases"] if c["case_id"]=="direct-route")
    derived=next(c for c in historical if c["case_id"]=="direct-route")
    original=derived["rounds"][0]
    original_pairs=original["ordered_pair_ratios"]
    reversed_pairs=_ordered_pairs(original["participant_refs"][::-1])
    pair_key=lambda pair:(pair["numerator_participant_id"],pair["denominator_participant_id"])
    slots=[participant["slots"][0] for participant in base["participants"]]
    _,reverse_disk,_=close_round(base["case_id"],original["round_id"],slots[::-1])
    old_children=[x["child_receipt"] for x in original["dialogue_disk"]["direct_children"]]
    new_children=[x["child_receipt"] for x in reverse_disk["direct_children"]]
    reversed_rounds=deepcopy(derived["rounds"][::-1])
    native=[]
    for i,r in enumerate(reversed_rounds):
        r["round_index"]=i
        native.append(replay_disk(r["dialogue_disk"],[p["source_recovered"] for p in r["participant_refs"]]))
    reversed_stack=close_segment(base["case_id"],reversed_rounds,native)
    prior_stack=derived["segments"][0]["stack_disk"]
    reversed_children=[x["child_receipt"] for x in reversed_stack["stack_disk"]["direct_children"]]
    prior_children=[x["child_receipt"] for x in prior_stack["direct_children"]]
    missing=next(c for c in historical if c["case_id"]=="missing-speaker")
    singleton=[c for c in authored if len(c["participant_order"])==1]
    checks={"participant_direct_order_reversed":old_children[::-1]==new_children,
            "ordered_pair_enumeration_reversed":[pair_key(pair) for pair in original_pairs][::-1]==[pair_key(pair) for pair in reversed_pairs],
            "pair_values_unchanged_by_enumeration":{pair_key(pair):pair for pair in original_pairs}=={pair_key(pair):pair for pair in reversed_pairs},
            "participant_reorder_parent_changed":original["dialogue_disk"]["disk_receipt"]!=reverse_disk["disk_receipt"],
            "chronological_direct_order_reversed":prior_children[::-1]==reversed_children,
            "chronological_reorder_parent_changed":prior_stack["disk_receipt"]!=reversed_stack["stack_disk"]["disk_receipt"],
            "historical_gap_not_bridged":[s["round_ids"] for s in missing["segments"]]==[["r0"],["r2"]],
            "singleton_not_dialogue":all(not c["segments"] and all(r["state"]=="NA_FEWER_THAN_TWO_DECLARED_PARTICIPANTS" for r in c["rounds"]) for c in singleton)}
    e.require(all(checks.values()),"frozen native control failed")
    return {"checks":checks,"reversed_participant_round":reverse_disk,"reversed_dialogue_stack":reversed_stack}


def census(cases):
    rounds=[r for case in cases for r in case["rounds"]]
    pairs=[p for r in rounds for p in r["ordered_pair_ratios"]]
    result={"cases":len(cases),"aligned_rounds":len(rounds),"complete_dialogue_disks":sum(r["state"]=="CLOSED" for r in rounds),
            "gaps":sum(r["state"]!="CLOSED" for r in rounds),"segments":sum(len(c["segments"]) for c in cases),
            "ordered_pair_slots":len(pairs),"available_pairs":sum(p["state"]=="AVAILABLE_RATIO_EVIDENCE" for p in pairs),
            "missing_pair_slots":sum(p["state"]=="NA_MISSING_PARTICIPANT_ROUND" for p in pairs),
            "unmeasured_pair_slots":sum(p["state"]=="NA_MEASUREMENT_UNAVAILABLE" for p in pairs)}
    return result


def ratio_cell_census(cases):
    pairs=[p for c in cases for r in c["rounds"] for p in r["ordered_pair_ratios"]]
    axis=[cell for pair in pairs for cell in pair["axis_ratios"]]
    cross=[cell for pair in pairs for row in pair["cross_axis_ratios"] for cell in row]
    def summarize(values):
        counts={}
        for cell in values:
            key=cell["state"] if cell["state"]=="NUMERIC" else cell["reason"]
            counts[key]=counts.get(key,0)+1
        return counts
    return {"corresponding_axis":summarize(axis),"cross_axis":summarize(cross)}


def run():
    runtime={"python":platform.python_version(),"numpy":metadata.version("numpy"),"mpmath":metadata.version("mpmath"),
             "platform":platform.system(),"machine":platform.machine(),"openblas_num_threads":os.environ.get("OPENBLAS_NUM_THREADS")}
    e.require(runtime==P["runtime"],"numeric runtime differs")
    source=load_source()
    historical=[_derive_case(c) for c in source["historical_cases"]]
    authored=[_derive_case(c) for c in source["authored_cases"]]
    hc,ac=census(historical),census(authored)
    e.require(hc==P["expected_historical_census"] and
              all(ac[k]==v for k,v in P["expected_authored_census"].items()),"frozen central scope differs")
    report={"schema":"edcm.central-dialogue-gonols-receipt/1","standing":P["standing"],
            "protocol_sha256":sha(PROTOCOL_BYTES),"instrument_sha256":sha(Path(__file__).read_bytes()),
            "source_identity":ID,"producer_identity":source["producer_identity"],"runtime":runtime,
            "axis_order":list(AXES),"historical_cases":historical,"authored_cases":authored,
            "historical_census":hc,"authored_census":ac,
            "historical_ratio_cells":ratio_cell_census(historical),"authored_ratio_cells":ratio_cell_census(authored),
            "native_controls":native_controls(source,historical,authored),"numeric_controls":ratio_controls(),
            "hmmm":P["hmmm"],"canon_selection":None}
    return report|{"receipt_sha256":e.digest(report)}


def display_index(report):
    result={"schema":"edcm.central-dialogue-gonols-display-index/1",
            "source_receipt_sha256":report["receipt_sha256"],
            "parent_participant_receipt_sha256":ID["participant_receipt_sha256"],
            "axis_order":report["axis_order"],"historical_census":report["historical_census"],
            "authored_census":report["authored_census"],"historical_ratio_cells":report["historical_ratio_cells"],
            "authored_ratio_cells":report["authored_ratio_cells"],
            "historical_cases":pseq.without_packets(report["historical_cases"]),
            "authored_cases":pseq.without_packets(report["authored_cases"]),
            "hmmm":report["hmmm"]}
    return result|{"display_index_sha256":e.digest(result)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output",type=Path)
    target.add_argument("--verify",type=Path)
    parser.add_argument("--display-index",type=Path)
    args=parser.parse_args()
    targets=[pseq.output_target(x) for x in (args.output,args.display_index) if x is not None]
    e.require(len(set(targets))==len(targets),"duplicate output paths")
    report=run()
    data=e.canonical(report)+b"\n"
    if args.output:
        with pseq.output_target(args.output).open("xb") as stream: stream.write(data)
    else:
        e.require(args.verify.read_bytes()==data,"independent central dialogue receipt differs")
    if args.display_index:
        with pseq.output_target(args.display_index).open("xb") as stream:
            stream.write(e.canonical(display_index(report))+b"\n")


if __name__=="__main__":
    main()

# ratios: loc_comments=371:54 imports_exports=13:21 calls_definitions=142:28
