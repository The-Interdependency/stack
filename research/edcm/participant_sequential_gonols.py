# ratios: loc_comments=434:56 imports_exports=15:28 calls_definitions=194:29
"""Construct participant-aligned sequential gonol sets by native affixiation only.

Run from Stack with exact a3 producer environment:
  OPENBLAS_NUM_THREADS=1 python -m research.edcm.participant_sequential_gonols --output /tmp/participant.json --display-index /tmp/participant-display.json
  OPENBLAS_NUM_THREADS=1 python -m research.edcm.participant_sequential_gonols --verify /tmp/participant.json

The original trajectory raw coefficient records are evidence attachments,
never geometry operands or newly calculated coefficients.
"""
# === MODULE_BUILD ===
# id: stack_edcm_participant_sequential_gonols
#   module_name: participant_sequential_gonols
#   module_kind: instrument
#   summary: derives separate participant chronological stacks of closed round disks, preserving literal source, aligned gaps and sealed raw measurements
#   owner: The-Interdependency/stack
#   public_surface: build_case, load_trajectory, run, display_index, main
#   internal_surface: native closed replay, occurrence provenance, chronological contiguous segments, source-bound evidence and exact/native display records
#   auth_boundary: none
#   storage_boundary: exclusive new receipt/display index paths outside Git repositories
#   network_boundary: none
#   user_data_boundary: fixed historical synthetic trajectory and authored fixture source only
#   admin_only: false
#   tests: research/edcm/tests/test_participant_sequential_gonols.py
#   rollout: Stack-local derived candidate only
#   rollback: retire new constructor while retaining all source and historical receipts
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: participant_sequential_literal_source
#   given: ordered exact text contribution occurrences and their participant and round identities
#   then: independently closed round disks recover every occurrence and use only closed contribution members without invented separators or speaker glyphs
#   class: correctness
# id: participant_sequential_ordered_rounds
#   given: consecutive observed participant-round disks
#   then: native parent direct children preserve precisely those ordered disks, source position, multiplicity and participant isolation
#   class: correctness
# id: participant_sequential_gap
#   given: a missing aligned participant slot or explicitly unadmitted empty occurrence
#   then: typed absence persists outside geometry, native segment ends, and no participant-wide root bridges the gap
#   class: correctness
# id: participant_sequential_measurement_attachment
#   given: exact sealed historical raw utterance measurement
#   then: original measured graph/node receipt, source and raw coefficients remain separate and unchanged; coefficient values never become geometry operands
#   class: provenance
# id: participant_sequential_replay
#   given: exact producer, source receipt and frozen construction
#   then: both native exact vector records and ordered graph replay; independent complete receipt and display projection reconcile without replacing source files
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import subprocess

from research.edcm import epicycle_projection as e
from research.edcm import trajectory_coefficients as t
from research.edcm import multiwoz_projection as m
from research.edcm import role_window_controls as w

PROTOCOL = Path(__file__).with_name("PARTICIPANT_SEQUENTIAL_GONOLS_PROTOCOL.json")
PROTOCOL_BYTES = PROTOCOL.read_bytes()
P = json.loads(PROTOCOL_BYTES)
IDENTITY = P["source_identity"]
AXES = tuple(P["axis_order"])
MODES = {"identity","reverse_time","swap_ids","uniform_native_scale","utterance_frame_scale"}


def digest_bytes(data):
    return sha256(data).hexdigest()


def source_hash(text):
    try:
        return digest_bytes(text.encode("utf8"))
    except UnicodeEncodeError as exc:
        raise ValueError("invalid Unicode scalar source") from exc


def text_id(value, name):
    e.require(isinstance(value,str) and bool(value), "invalid "+name)
    source_hash(value)


def source_tag(kind, identity):
    # Source metadata is not a geometric glyph or participating scalar.
    return "edcm:participant-sequential:"+kind+":"+e.digest(identity)


def na(reason):
    return {"state":"NA","reason":reason}


def no_measurement():
    return na("NO_SEALED_HISTORICAL_MEASUREMENT")


def load_trajectory():
    """Verify immutable historical bytes and producer source identities."""
    path = Path(t.__file__).parent / IDENTITY["trajectory_evidence_file"]
    data = path.read_bytes()
    e.require(digest_bytes(data)==IDENTITY["trajectory_file_sha256"],"trajectory file identity differs")
    record = json.loads(data)
    e.require(record["schema"]=="edcm.trajectory-coefficient-receipt/1" and
              record["receipt_sha256"]==IDENTITY["trajectory_receipt_sha256"]==
              e.digest({k:v for k,v in record.items() if k!="receipt_sha256"}),"trajectory receipt identity differs")
    e.require(tuple(record["axis_order"])==AXES==tuple(e.AXES),"coefficient axis order differs")
    for key,path,source_key in (
        ("protocol_sha256",t.PROTOCOL,"trajectory_protocol_sha256"),
        ("instrument_sha256",Path(t.__file__),"trajectory_instrument_sha256"),
        ("native_evaluator_sha256",Path(m.__file__),"native_evaluator_sha256"),
    ):
        e.require(record[key]==digest_bytes(path.read_bytes())==IDENTITY[source_key],"historical source differs: "+key)
    e.require(record["native_full_field_witness_sha256"]==digest_bytes(Path(w.__file__).read_bytes()),
              "historical native witness differs")
    historical = record["producer_identity"]
    e.require(historical["work_graph_sha256"]==IDENTITY["producer_work_graph_sha256"] and
              historical["instrument_sha256"]==IDENTITY["epicycle_instrument_sha256"]==
              digest_bytes(Path(e.__file__).read_bytes()),"historical producer graph differs")
    producers=e.verify_producers()
    e.require(historical["producers"]==producers,"installed historical producer differs")
    for name,key in (("edcm","edcm_commit"),("ucns","ucns_commit"),("uchc","uchc_source_commit")):
        e.require(producers[name]["commit"]==IDENTITY[key],"producer commit differs: "+name)
    e.require(producers["uchc"]["version"]==IDENTITY["uchc_version"] and
              producers["uchc"]["wheel_sha256"]==IDENTITY["uchc_wheel_sha256"],"UCHC wheel differs")
    return record


def historical_input(case, receipt):
    """Retain the sealed source order and locator; missing raw objects stay evidence."""
    e.require(case["transform"] in MODES,"unadmitted historical transform")
    order=case["speaker_order"]
    rounds=[]
    for index,row in enumerate(case["rounds"]):
        speakers=row["speakers"]
        e.require(row["round_number"]==index+1 and [s["id"] for s in speakers]==order,
                  "historical aligned inventory differs")
        round_identity=e.digest([{"id":s["id"],"role":s["role"],"text":s["text"]} for s in speakers])
        e.require(round_identity==row["round_identity"],"historical round identity differs")
        occurrences=[]
        for ordinal,s in enumerate(speakers):
            locator={"receipt_sha256":receipt["receipt_sha256"],"case_id":case["id"],
                     "source_round_id":row["source_round_id"],"source_round_number":row["round_number"],
                     "source_round_identity":row["round_identity"],"participant_id":s["id"],
                     "speaker_index":ordinal}
            if s["text"] is not None:
                oid="trajectory-occurrence:"+e.digest(locator)
                occurrences.append({"id":oid,"participant":s["id"],"role":s["role"],
                                    "text":s["text"],"source_ordinal":ordinal})
        rounds.append({"id":row["source_round_id"],"source_round_identity":row["round_identity"],
                       "source_round_number":row["round_number"],"declared_state":row["declared_state"],
                       "occurrences":occurrences})
    pdesc=[{"id":s["id"],"role":s["role"]} for s in case["rounds"][0]["speakers"]]
    inp={"case_id":case["id"],"participants":pdesc,"rounds":rounds,
         "source_transform":case["transform"],"historical_control_of":case["control_of"]}
    # The map is populated from the same sealed case; it does not use numerical
    # values as participants. A locator is indexed by (round, participant).
    evidence_map={(row["source_round_id"],s["id"]):{
        "source_locator":{"receipt_sha256":receipt["receipt_sha256"],"case_id":case["id"],
                         "source_round_id":row["source_round_id"],
                         "source_round_number":row["round_number"],"source_round_identity":row["round_identity"],
                         "participant_id":s["id"],"speaker_index":i},
        "raw":deepcopy(s["raw"])}
        for row in case["rounds"] for i,s in enumerate(row["speakers"])}
    return inp,evidence_map


def validate_case(case,historical=False):
    e.require(isinstance(case,dict),"invalid case")
    text_id(case["case_id"],"case id")
    e.require(isinstance(case["participants"],list) and bool(case["participants"]),"missing participant inventory")
    ids=[]
    for descriptor in case["participants"]:
        e.require(isinstance(descriptor,dict),"invalid participant descriptor")
        text_id(descriptor["id"],"participant id")
        if descriptor.get("role") is not None:
            text_id(descriptor["role"],"participant role")
        ids.append(descriptor["id"])
    e.require(len(ids)==len(set(ids)),"duplicate participant IDs")
    rounds=case["rounds"]
    e.require(isinstance(rounds,list) and bool(rounds),"missing aligned round inventory")
    round_ids,seen=[],set()
    for row in rounds:
        e.require(isinstance(row,dict) and isinstance(row["occurrences"],list),"invalid source round")
        text_id(row["id"],"round id")
        round_ids.append(row["id"])
        for occurrence in row["occurrences"]:
            e.require(isinstance(occurrence,dict),"invalid source occurrence")
            text_id(occurrence["id"],"occurrence id")
            e.require(occurrence["id"] not in seen,"duplicate occurrence IDs")
            seen.add(occurrence["id"])
            e.require(occurrence["participant"] in ids,"unknown participant")
            text_id(occurrence["role"],"occurrence role")
            e.require(isinstance(occurrence["text"],str),"invalid occurrence source")
            source_hash(occurrence["text"])
            if not historical:
                e.require("source_ordinal" not in occurrence,"authored occurrence ordinal is derived")
    e.require(len(round_ids)==len(set(round_ids)),"duplicate round IDs")
    return ids,round_ids


def vector_record(point):
    exact=point.record()
    try:
        z=e.display(point)
        e.require(math.isfinite(z.real) and math.isfinite(z.imag),"invalid native numeric display")
        return {"exact":exact,"numeric":[z.real,z.imag],"display_state":"NATIVE_DISPLAY"}
    except ArithmeticError as exc:
        return {"exact":exact,"numeric":None,"display_state":"NA_NATIVE_DISPLAY","reason":str(exc)}


def radius_record(radius):
    return [radius.numerator,radius.denominator]


def disk_record(packet,root,children):
    """All exact vectors and parent-local native ray coordinates, in order."""
    e.require(len(root.participants)==len(children),"native direct child count differs")
    rows=[]
    for i,(part,ray,child) in enumerate(zip(root.participants,root.rays,children,strict=True)):
        e.require(isinstance(part,e.Closed) and part.interior.receipt==child["child_receipt"],
                  "native direct member differs")
        v=vector_record(ray.vector)
        rows.append(child|{"ordinal_index":i,"ordinal_depth":root.depth(i),
                           "bearing_policy":part.bearing,
                           "ray":{"radius":radius_record(ray.radius),"heading":ray.heading.record(),
                                  "vector_exact":v["exact"],"vector_numeric":v["numeric"],
                                  "display_state":v["display_state"],"display_reason":v.get("reason")}})
    return {"disk_receipt":root.receipt,"graph_receipt":packet["graph"]["receipt"],
            "packet_sha256":e.digest(packet),"native_packet":packet,"source":root.source,
            "frame_radius":radius_record(root.radius),"relation":root.relation,
            "placed":vector_record(root.endpoint),"additive":vector_record(root.additive_resultant),
            "direct_children":rows}


def close_sequence(nodes, children, text_parts, source):
    """Use native closed participants only; exact recovered bytes contain no inserts."""
    obj=e.geometry.construct_sequence(tuple(nodes),source=source)
    packet=e.geometry.closed_record(obj)
    root=e.validate_record(packet,expected_text="".join(text_parts),expected_terms=text_parts,
                           expected_source=source,radius=1)
    return obj,disk_record(packet,root,children)


def raw_attachment(evidence, text, packet=None, root=None):
    if evidence is None:
        return no_measurement()
    raw=evidence["raw"]
    locator=evidence["source_locator"]
    e.require(locator["receipt_sha256"]==IDENTITY["trajectory_receipt_sha256"],"wrong historical parent receipt")
    if text is None:
        e.require(raw["status"]=="NA","historical missing raw record must be NA")
        e.require(len(raw["coordinates"])==len(AXES) and
                  all(isinstance(x,dict) and x.get("status")=="NA" for x in raw["coordinates"]),
                  "missing historical coefficient became numeric or incomplete")
        measured_root=None
        measured_graph=None
    else:
        e.require(raw["status"]=="OBSERVED" and raw["source_sha256"]==source_hash(text),
                  "historical measurement source differs")
        e.require(len(raw["coordinates"])==len(AXES) and
                  all(type(v) in (int,float) and math.isfinite(v) for v in raw["coordinates"]),
                  "invalid historical raw coefficient vector")
        e.require(packet is not None and root is not None,"historical native target absent")
        measured_graph=packet["graph"]["receipt"]
        measured_root=root.receipt
        e.require(raw["native_receipt"]==measured_graph and
                  raw["native_digest"]==e.digest([measured_root,root.endpoint.record(),root.additive_resultant.record()]),
                  "historical measured native receipt differs")
    return {"state":"HISTORICAL_RAW_OBSERVATION" if text is not None else "HISTORICAL_RAW_NA",
            "axis_order":list(AXES),"source_locator":deepcopy(locator),
            "source_file_sha256":IDENTITY["trajectory_file_sha256"],
            "raw_sha256":e.digest(raw),"raw":deepcopy(raw),
            "measured_native_graph_receipt":measured_graph,"measured_native_root_receipt":measured_root,
            "measurement_scope":"original historical utterance only; not new round or segment geometry"}


def slot_identity(case_id,row_id,pid,occurrences):
    return {"case_id":case_id,"source_round_id":row_id,"participant_id":pid,
            "ordered_occurrences":[{"id":o["occurrence_id"],"role":o["role"],
                                   "source_sha256":o["source_sha256"]} for o in occurrences]}


def build_slot(case,row,index,pid,evidence):
    occurrences=[]
    for pos,o in enumerate(row["occurrences"]):
        if o["participant"]!=pid:
            continue
        occurrences.append({"occurrence_id":o["id"],"participant_id":pid,"role":o["role"],
                            "source_text":o["text"],"source_sha256":source_hash(o["text"]),
                            "source_ordinal":o.get("source_ordinal",pos)})
    identity=slot_identity(case["case_id"],row["id"],pid,occurrences)
    slot={"participant_id":pid,"round_id":row["id"],"round_index":index,
          "source_round_identity":row.get("source_round_identity"),
          "declared_participant_role":next(d.get("role") for d in case["participants"] if d["id"]==pid),
          "occurrence_roles":[o["role"] for o in occurrences],
          "occurrences":occurrences,"slot_identity_sha256":e.digest(identity),
          "measurement_evidence":no_measurement(),"round_disk":None}
    if not occurrences:
        slot.update(state="NA_NO_CONTRIBUTION",measurement_evidence=raw_attachment(evidence,None))
        return slot,None
    if any(o["source_text"]=="" for o in occurrences):
        e.require(evidence is None,"sealed measurement cannot attach to unadmitted empty source")
        slot.update(state="NA_UNADMITTED_EMPTY_SOURCE")
        return slot,None
    nodes, children, texts=[],[],[]
    for o in occurrences:
        text=o["source_text"]
        obj=t.utterance(text,case.get("source_transform","identity"))
        packet=e.geometry.closed_record(obj)
        root=e.validate_record(packet,expected_text=text)
        if evidence is not None:
            e.require(len(occurrences)==1,"historical raw utterance scope differs")
            slot["measurement_evidence"]=raw_attachment(evidence,text,packet,root)
        native={"child_receipt":root.receipt,"child_graph_receipt":packet["graph"]["receipt"],
                "child_packet_sha256":e.digest(packet),"occurrence_id":o["occurrence_id"],"role":o["role"],
                "source_ordinal":o["source_ordinal"]}
        o["contribution_native"]=native
        nodes.append(obj); children.append(native); texts.append(text)
    obj,record=close_sequence(nodes,children,texts,source_tag("round",identity))
    slot.update(state="CLOSED",round_disk=record,source_recovered="".join(texts))
    return slot,obj


def build_segments(case,pid,slots,nodes):
    segments=[]
    current=[]
    def finish():
        if not current:
            return
        children=[{"child_receipt":slot["round_disk"]["disk_receipt"],"round_id":slot["round_id"],
                   "round_index":slot["round_index"],"round_graph_receipt":slot["round_disk"]["graph_receipt"]}
                  for slot,_ in current]
        identity={"case_id":case["case_id"],"participant_id":pid,
                  "ordered_round_ids":[c["round_id"] for c in children],
                  "ordered_round_disk_receipts":[c["child_receipt"] for c in children]}
        _,record=close_sequence([obj for _,obj in current],children,
                                [s["source_recovered"] for s,_ in current],source_tag("segment",identity))
        indices=[c["round_index"] for c in children]
        e.require(indices==list(range(indices[0],indices[-1]+1)),"native segment crossed aligned gap")
        segments.append({"segment_index":len(segments),"round_ids":identity["ordered_round_ids"],
                         "round_indices":indices,"stack_disk":record})
        current.clear()
    for slot,obj in zip(slots,nodes,strict=True):
        if obj is None:
            finish()
        else:
            current.append((slot,obj))
    finish()
    return segments


def verify_historical_input(case,evidence_map):
    # A caller cannot rehash arbitrary finite q under a real source locator.
    # Resolve the full case and each exact raw object against the sealed bytes.
    sealed=load_trajectory()
    matches=[r for r in sealed["cases"] if r["id"]==case["case_id"]]
    e.require(len(matches)==1,"sealed historical case absent")
    expected_case,expected_refs=historical_input(matches[0],sealed)
    e.require(e.canonical(case)==e.canonical(expected_case),"historical source case differs")
    e.require(set(evidence_map)==set(expected_refs),"incomplete historical evidence map")
    for key,expected in expected_refs.items():
        e.require(e.canonical(evidence_map[key])==e.canonical(expected),"historical raw evidence/locator differs")


def build_case(case, evidence_map=None):
    """Build isolated participant sequences. Gaps stay typed outside native geometry."""
    if evidence_map is not None:
        verify_historical_input(case,evidence_map)
    ids,round_ids=validate_case(case,historical=evidence_map is not None)
    mode=case.get("source_transform","identity")
    e.require(mode in MODES and (evidence_map is not None or mode=="identity"),"unadmitted source mode")
    if evidence_map is not None:
        e.require(set(evidence_map)=={(r,p) for r in round_ids for p in ids},"incomplete historical evidence map")
    participants=[]
    for d in case["participants"]:
        pid=d["id"]
        slots,nodes=[],[]
        for i,row in enumerate(case["rounds"]):
            measurement=evidence_map.get((row["id"],pid)) if evidence_map is not None else None
            if measurement is not None:
                locator=measurement["source_locator"]
                e.require(locator["case_id"]==case["case_id"] and locator["source_round_id"]==row["id"] and
                          locator["participant_id"]==pid and locator["source_round_identity"]==row["source_round_identity"],
                          "historical source locator differs")
            slot,obj=build_slot(case,row,i,pid,measurement)
            slots.append(slot); nodes.append(obj)
        segments=build_segments(case,pid,slots,nodes)
        complete=all(x["state"]=="CLOSED" for x in slots)
        if complete:
            e.require(len(segments)==1,"complete alignment segment differs")
            complete_root={"state":"CLOSED","disk_receipt":segments[0]["stack_disk"]["disk_receipt"]}
        else:
            complete_root=na("ALIGNED_GAPS" if segments else "NO_CLOSED_ROUND")
        participants.append({"participant_id":pid,"declared_role":d.get("role"),"slots":slots,"segments":segments,
                             "complete_aligned_stack_receipt":complete_root})
    return {"case_id":case["case_id"],"source_transform":mode,
            "historical_control_of":case.get("historical_control_of"),
            "source_input_sha256":e.digest(case),"participant_order":ids,"round_order":round_ids,
            "round_metadata":[{k:v for k,v in r.items() if k!="occurrences"} for r in case["rounds"]],
            "participants":participants}


def participant(case,pid):
    return next(p for p in case["participants"] if p["participant_id"]==pid)


def closed_receipts(p):
    return {s["round_id"]:s["round_disk"]["disk_receipt"] for s in p["slots"] if s["state"]=="CLOSED"}


def control_cases(authored, historical):
    base_input=deepcopy(P["authored_fixtures"][0])
    base=authored[0]
    reversal=deepcopy(base_input)
    reversal["rounds"].reverse()
    reversed_case=build_case(reversal)
    base_a,rev_a=participant(base,"A"),participant(reversed_case,"A")
    b_gap=participant(reversed_case,"B")
    a_keys=closed_receipts(base_a)
    controls={"round_reverse":{"round_receipts_unchanged":a_keys==closed_receipts(rev_a),
                               "child_round_order_reversed":base_a["segments"][0]["round_ids"][::-1]==rev_a["segments"][0]["round_ids"],
                               "root_changed":base_a["segments"][0]["stack_disk"]["disk_receipt"]!=rev_a["segments"][0]["stack_disk"]["disk_receipt"],
                               "missing_still_breaks":len(b_gap["segments"])==2 and b_gap["complete_aligned_stack_receipt"]["state"]=="NA",
                               "variant":reversed_case}}
    duplicate=deepcopy(base_input)
    duplicate["rounds"][0]["occurrences"][0],duplicate["rounds"][0]["occurrences"][2]=duplicate["rounds"][0]["occurrences"][2],duplicate["rounds"][0]["occurrences"][0]
    duplicate_case=build_case(duplicate)
    a0=base_a["slots"][0]; swapped0=participant(duplicate_case,"A")["slots"][0]
    controls["duplicate_order"]={"same_text":a0["source_recovered"]==swapped0["source_recovered"],
        "two_equal_child_receipts":len(a0["round_disk"]["direct_children"])==2 and
        a0["round_disk"]["direct_children"][0]["child_receipt"]==a0["round_disk"]["direct_children"][1]["child_receipt"],
        "occurrence_order_reversed":[o["occurrence_id"] for o in a0["occurrences"]][::-1]==[o["occurrence_id"] for o in swapped0["occurrences"]],
        "round_provenance_changed":a0["round_disk"]["disk_receipt"]!=swapped0["round_disk"]["disk_receipt"],
        "variant":duplicate_case}
    changed=deepcopy(base_input)
    changed["rounds"][0]["occurrences"][1]["text"]="B changed"
    changed_case=build_case(changed)
    controls["participant_isolation"]={"A_unchanged":participant(base,"A")==participant(changed_case,"A"),
        "C_unchanged":participant(base,"C")==participant(changed_case,"C"),
        "B_changed":closed_receipts(participant(base,"B"))!=closed_receipts(participant(changed_case,"B")),
        "variant":changed_case}
    left,right=participant(authored[1],"A")["slots"][0],participant(authored[2],"A")["slots"][0]
    controls["same_flat_different_boundaries"]={"same_recovered_text":left["source_recovered"]==right["source_recovered"]=="abc",
        "different_closed_children":[x["child_receipt"] for x in left["round_disk"]["direct_children"]]!=[x["child_receipt"] for x in right["round_disk"]["direct_children"]],
        "different_round_disk":left["round_disk"]["disk_receipt"]!=right["round_disk"]["disk_receipt"]}
    stable=next(c for c in historical if c["case_id"]=="stable")
    controls["stable_occurrences"]={}
    for pid in stable["participant_order"]:
        p=participant(stable,pid)
        raw=[s["measurement_evidence"]["measured_native_graph_receipt"] for s in p["slots"]]
        rounds=list(closed_receipts(p).values())
        direct=[c["child_receipt"] for c in p["segments"][0]["stack_disk"]["direct_children"]]
        controls["stable_occurrences"][pid]={"repeated_raw_receipt":len(set(raw))==1,
            "distinct_round_disks":len(set(rounds))==3,"ordered_children":direct==rounds}
    historical_gap=participant(next(c for c in historical if c["case_id"]=="missing-speaker"),"B")
    empty=participant(authored[3],"A")
    controls["typed_gaps"]={"historical_missing_no_bridge":len(historical_gap["segments"])==2 and historical_gap["slots"][1]["round_disk"] is None,
        "all_missing_no_stack":not participant(base,"C")["segments"] and participant(base,"C")["complete_aligned_stack_receipt"]["state"]=="NA",
        "explicit_empty_no_partial_round":empty["slots"][1]["state"]=="NA_UNADMITTED_EMPTY_SOURCE" and empty["slots"][1]["round_disk"] is None and len(empty["slots"][1]["occurrences"])==2 and len(empty["segments"])==2,
        "whitespace_is_observed":base_a["slots"][2]["state"]=="CLOSED" and base_a["slots"][2]["source_recovered"]=="  "}
    for name,record in controls.items():
        evidence={k:v for k,v in record.items() if k!="variant"}
        passed=all(all(x.values()) if isinstance(x,dict) else x for x in evidence.values())
        e.require(passed,"frozen control failed: "+name)
    return controls


def census(cases):
    slots=[s for case in cases for p in case["participants"] for s in p["slots"]]
    return {"cases":len(cases),"rounds":sum(len(c["round_order"]) for c in cases),
            "aligned_slots":len(slots),"observed_disks":sum(s["state"]=="CLOSED" for s in slots),
            "missing_slots":sum(s["state"]!="CLOSED" for s in slots),
            "segments":sum(len(p["segments"]) for c in cases for p in c["participants"])}


def run():
    runtime={"python":platform.python_version(),"numpy":metadata.version("numpy"),"mpmath":metadata.version("mpmath"),
             "platform":platform.system(),"machine":platform.machine(),"openblas_num_threads":os.environ.get("OPENBLAS_NUM_THREADS")}
    e.require(runtime==P["runtime"],"numeric runtime differs")
    sealed=load_trajectory()
    historical=[]
    for case in sealed["cases"]:
        inp,refs=historical_input(case,sealed)
        historical.append(build_case(inp,refs))
    e.require(census(historical)==P["historical_expected_census"],"historical aligned census differs")
    authored=[build_case(case) for case in P["authored_fixtures"]]
    controls=control_cases(authored,historical)
    report={"schema":"edcm.participant-sequential-gonols-receipt/1","standing":P["standing"],
        "protocol_sha256":digest_bytes(PROTOCOL_BYTES),"instrument_sha256":digest_bytes(Path(__file__).read_bytes()),
        "source_identity":IDENTITY,"producer_identity":sealed["producer_identity"],
        "runtime":runtime,"axis_order":list(AXES),"historical_census":census(historical),
        "authored_census":census(authored),"historical_cases":historical,"authored_cases":authored,
        "controls":controls,"hmmm":P["hmmm"],"canon_selection":None}
    return report|{"receipt_sha256":e.digest(report)}


def without_packets(value):
    if isinstance(value,dict):
        return {k:without_packets(v) for k,v in value.items() if k!="native_packet"}
    if isinstance(value,list):
        return [without_packets(v) for v in value]
    return value


def display_index(report):
    result={"schema":"edcm.participant-sequential-gonols-display-index/1",
            "source_receipt_sha256":report["receipt_sha256"],"axis_order":report["axis_order"],
            "historical_census":report["historical_census"],"authored_census":report["authored_census"],
            "historical_cases":without_packets(report["historical_cases"]),
            "authored_cases":without_packets(report["authored_cases"]),
            "hmmm":report["hmmm"]}
    return result|{"display_index_sha256":e.digest(result)}


def output_target(path):
    parent=path.parent.resolve(strict=True)
    git=subprocess.run(["git","-C",str(parent),"rev-parse","--git-dir"],capture_output=True,check=False)
    e.require(git.returncode!=0,"output must remain outside Git repositories")
    target=parent/path.name
    if target.exists() or target.is_symlink():
        raise FileExistsError("output already exists: "+str(target))
    return target


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output",type=Path)
    target.add_argument("--verify",type=Path)
    parser.add_argument("--display-index",type=Path)
    args=parser.parse_args()
    targets=[output_target(x) for x in (args.output,args.display_index) if x is not None]
    e.require(len(set(targets))==len(targets),"duplicate output paths")
    report=run()
    data=e.canonical(report)+b"\n"
    if args.output:
        with output_target(args.output).open("xb") as stream: stream.write(data)
    else:
        e.require(args.verify.read_bytes()==data,"independent participant sequential receipt differs")
    if args.display_index:
        with output_target(args.display_index).open("xb") as stream:
            stream.write(e.canonical(display_index(report))+b"\n")


if __name__=="__main__":
    main()

# ratios: loc_comments=434:56 imports_exports=15:28 calls_definitions=194:29
