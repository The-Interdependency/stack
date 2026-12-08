# ratios: loc_comments=408:43 imports_exports=12:30 calls_definitions=158:30
"""Observe and falsify transparent history-dependent coefficient candidates.

Run: python -m research.edcm.trajectory_coefficients --output /tmp/trajectory.json
Repeat: python -m research.edcm.trajectory_coefficients --verify /tmp/trajectory.json
Only frozen synthetic dialogue text enters this research instrument.
"""
# === MODULE_BUILD ===
# id: stack_edcm_trajectory_coefficients
#   module_name: trajectory_coefficients
#   module_kind: instrument
#   summary: compares controlled native speaker trajectories, transparent coefficient functions and history falsifiers
#   owner: The-Interdependency/stack
#   public_surface: exact synthetic trajectory receipt and replay CLI
#   internal_surface: simultaneous native projection, causal recurrence, ratio guards and declared controls
#   auth_boundary: none
#   storage_boundary: exclusive explicit aggregate receipt path
#   network_boundary: none
#   user_data_boundary: synthetic dialogue fixtures only
#   admin_only: false
#   tests: research/edcm/tests/test_trajectory_coefficients.py
#   rollout: Stack-local candidate only, no operational metric semantics
#   rollback: retire instrument while retaining sealed evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: trajectory_missing_and_ratio
#   given: absent speaker, previous aligned round or numerically unavailable denominator
#   then: typed absence is preserved rather than invented zero; recurrence reseeds at first observation
#   class: correctness
# id: trajectory_native_scale
#   given: exact native text and uniform doubled radius at every closure
#   then: source replay and full linear coefficient scale are independently checked
#   class: correctness
# id: trajectory_causal_direction
#   given: controlled complete pair and ordered adjacent states
#   then: contrasts are antisymmetric, adjacent delta reverses sign, ratio inverse remains signed
#   class: correctness
# id: trajectory_receipt_identity
#   given: a sealed trajectory receipt and exact local source files
#   then: canonical receipt and protocol/instrument/imported evaluator hashes reconcile
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import re

from research.edcm import epicycle_projection as e
from research.edcm import multiwoz_projection as m
from research.edcm import role_window_controls as w

PROTOCOL = Path(__file__).with_name("TRAJECTORY_COEFFICIENT_PROTOCOL.json")
AXES = tuple(e.AXES)
N = len(AXES)
EPS = 1e-12
RTOL, ATOL = 1e-9, 1e-8
CURRENT = ("static", "previous_coordinate", "delta", "ratio", "inverse_ratio",
           "inverse_coordinate", "normalized_delta", "previous_recurrent",
           "recurrent_half", "role_contrast", "role_contrast_delta",
           "role_recurrent_half")
DIMENSIONLESS = {"ratio", "inverse_ratio", "normalized_delta"}
HISTORY_FIELDS = ("static", "delta", "ratio", "inverse_ratio", "inverse_coordinate",
                  "normalized_delta", "recurrent_half", "role_contrast",
                  "role_contrast_delta", "role_recurrent_half", "native_prefix")


def na(reason):
    return {"status": "NA", "reason": reason}


def absent(reason):
    return [na(reason) for _ in AXES]


def is_number(v):
    return isinstance(v, (float, int)) and not isinstance(v, bool)


def difference(a, b):
    return [x-y for x, y in zip(a, b, strict=True)]


def mean(a, b):
    return [(x+y)*0.5 for x, y in zip(a, b, strict=True)]


def divide(numerator, denominator):
    bound = EPS * max(abs(x) for x in denominator)
    result = []
    for n, d in zip(numerator, denominator, strict=True):
        if abs(d) <= bound:
            result.append(na("denominator_at_or_below_relative_guard"))
        else:
            value = n / d
            e.require(math.isfinite(value), "coefficient quotient not finite")
            result.append(value)
    return result


def functions(q, other, previous, prior_reason):
    """Return observed functions and internal state (None means typed unavailable)."""
    prev_q = previous.get("q")
    prev_r = previous.get("recurrent")
    prev_d = previous.get("contrast")
    prev_u = previous.get("role_recurrent")
    values = {name: absent("speaker_absent") for name in CURRENT}
    values["previous_coordinate"] = prev_q if prev_q is not None else absent(prior_reason)
    values["previous_recurrent"] = prev_r if prev_r is not None else absent(prior_reason)
    if q is None:
        return values, {}
    values["static"] = q
    values["inverse_coordinate"] = divide([1.0]*N, q)
    recurrent = mean(q, prev_r) if prev_r is not None else q
    values["recurrent_half"] = recurrent
    if prev_q is None:
        for name in ("delta", "ratio", "inverse_ratio", "normalized_delta"):
            values[name] = absent(prior_reason)
    else:
        delta = difference(q, prev_q)
        values["delta"] = delta
        values["ratio"] = divide(q, prev_q)
        values["inverse_ratio"] = divide(prev_q, q)
        values["normalized_delta"] = divide(delta, [abs(x)+abs(y) for x,y in zip(q,prev_q,strict=True)])
    state = {"q": q, "recurrent": recurrent}
    if other is None:
        for name in ("role_contrast", "role_contrast_delta", "role_recurrent_half"):
            values[name] = absent("counterpart_absent")
    else:
        contrast = difference(q, other)
        role_r = mean(contrast, prev_u) if prev_u is not None else contrast
        values["role_contrast"] = contrast
        values["role_contrast_delta"] = (difference(contrast, prev_d) if prev_d is not None
                                         else absent("no_prior_paired_observation"))
        values["role_recurrent_half"] = role_r
        state.update(contrast=contrast, role_recurrent=role_r)
    return values, state


@lru_cache(maxsize=256)
def token(part, radius):
    return e.geometry.construct_text(part, source="edcm:observation-member", placement_radius=radius)


@lru_cache(maxsize=256)
def utterance(text, mode):
    token_radius = 2 if mode == "uniform_native_scale" else 1
    outer_radius = 2 if mode in {"uniform_native_scale","utterance_frame_scale"} else 1
    return e.geometry.construct_sequence(
        tuple(token(part, token_radius) for part in re.findall(r"\s+|\S+", text)),
        source="edcm:observation-round", placement_radius=outer_radius)


def group(nodes, mode):
    if len(nodes) == 1:
        return nodes[0]
    radius = 2 if mode == "uniform_native_scale" else 1
    separator = e.geometry.construct_text("\n", source="edcm:observation-separator",
                                         placement_radius=radius)
    parts = tuple(p for i, node in enumerate(nodes)
                  for p in ((node,) if i == 0 else (separator,node)))
    return e.geometry.construct_sequence(parts, source="edcm:observation-prefix",
                                         placement_radius=radius)


def native_measure(obj, exact_text):
    root, receipt = m.replay(obj, exact_text)
    cache = m.DisplayCache()
    cache.addressed(root, verify=True)
    measured = cache.measure(root)
    q = measured["coordinates"]
    e.require(len(q) == N and all(math.isfinite(v) for v in q), "missing or nonfinite native coordinates")
    return measured | {
        "status":"OBSERVED",
        "source_sha256":sha256(exact_text.encode("utf8")).hexdigest(),
        "native_receipt":receipt,
        "frame_radius":str(root.radius),
        "recursive_norm_squared":cache.norm_squared(root),
        "magnitude":[abs(x) for x in q],
        "sign":[int(x>0)-int(x<0) for x in q],
    }


def absent_raw():
    return {"status":"NA","reason":"speaker_absent","coordinates":absent("speaker_absent"),
            "magnitude":absent("speaker_absent"),"sign":absent("speaker_absent"),
            "energy_fraction":na("speaker_absent"),"native_receipt":na("speaker_absent"),
            "native_digest":na("speaker_absent"),"origin_support_present":na("speaker_absent"),
            "frame_radius":na("speaker_absent"),"source_sha256":na("speaker_absent"),
            "recursive_norm_squared":na("speaker_absent")}


def cases(protocol):
    output = []
    for fixture in protocol["authored_fixtures"]:
        output.append(deepcopy(fixture) | {"speakers": deepcopy(protocol["speakers"]),
                      "transform":"identity","control_of":None})
    by_id = {case["id"]:case for case in output}
    for control in protocol["derived_controls"]:
        base = deepcopy(by_id[control["of"]])
        base.update(id=control["id"], transform=control["transform"], control_of=control["of"])
        if control["transform"] == "reverse_time":
            base["rounds"] = list(reversed(base["rounds"]))
        elif control["transform"] == "swap_ids":
            exchange = {"A":"B","B":"A"}
            for speaker in base["speakers"]:
                speaker["id"] = exchange[speaker["id"]]
            for row in base["rounds"]:
                row["utterances"] = {exchange[key]:value for key,value in row["utterances"].items()}
        if "factor" in control:
            e.require(control["factor"] == 2,"unsupported native scale control")
            base["scale_factor"] = control["factor"]
        output.append(base)
    return output


def observe(case):
    descriptors = case["speakers"]
    ids = [v["id"] for v in descriptors]
    e.require(len(ids)==2 and len(set(ids))==2,"fixture must declare two distinct speakers")
    mode = case["transform"]
    previous, segments, rounds = {}, {sid:[] for sid in ids}, []
    for index, row in enumerate(case["rounds"]):
        utterances = row["utterances"]
        e.require(set(utterances)==set(ids),"aligned speaker inventory differs")
        nodes, observed = {}, {}
        for sid in ids:
            text = utterances[sid]
            if text is not None:
                nodes[sid] = utterance(text, mode)
                observed[sid] = native_measure(nodes[sid], text)
                segments[sid].append((nodes[sid],text))
            else:
                observed[sid] = absent_raw()
                segments[sid].clear()
        e.require(bool(nodes),"empty authored round")
        participants, next_state = [], {}
        for speaker in descriptors:
            sid = speaker["id"]
            counterpart = ids[1-ids.index(sid)]
            raw = observed[sid]
            q = raw["coordinates"] if sid in nodes else None
            other = observed[counterpart]["coordinates"] if counterpart in nodes else None
            prior_reason = "no_prior_round" if index==0 else "prior_speaker_absent"
            trajectory, state = functions(q, other, previous.get(sid,{}), prior_reason)
            if sid in nodes:
                prefix_nodes,prefix_texts = zip(*segments[sid],strict=True)
                prefix = native_measure(group(prefix_nodes,mode),"\n".join(prefix_texts))
            else:
                prefix = absent_raw()
            trajectory["native_prefix"] = prefix["coordinates"]
            participants.append(speaker | {
                "text":utterances[sid],"raw":raw,"trajectory":trajectory,
                "native_prefix_measurement":prefix,"contiguous_observed_rounds":len(segments[sid])})
            next_state[sid] = state
        present = [sid for sid in ids if sid in nodes]
        joint = native_measure(group([nodes[i] for i in present],mode),
                               "\n".join(utterances[i] for i in present))
        identity = e.digest([{"id":item["id"],"role":item["role"],"text":utterances[item["id"]]}
                             for item in descriptors])
        rounds.append({"round_number":index+1,"source_round_id":row["id"],
                       "round_identity":identity,"declared_state":row["declared_state"],
                       "speakers":participants,"joint_round_measurement":joint})
        previous = next_state
    return {"id":case["id"],"transform":mode,"control_of":case["control_of"],
            "speaker_order":ids,"scale_factor":case.get("scale_factor",1),"rounds":rounds}


def same(a,b,factor=1.0):
    if is_number(a) and is_number(b):
        return math.isclose(a,b*factor,rel_tol=RTOL,abs_tol=ATOL)
    return a==b and not is_number(a) and not is_number(b)


def vector_same(a,b,factor=1.0):
    return all(same(x,y,factor) for x,y in zip(a,b,strict=True))


def speaker_at(case,index,sid):
    return next(s for s in case["rounds"][index]["speakers"] if s["id"]==sid)


def trajectories(case,index,sid):
    return speaker_at(case,index,sid)["trajectory"]


def history_result(base,test):
    result={}
    for sid in ("A","B"):
        a,b=trajectories(base,-1,sid),trajectories(test,-1,sid)
        result[sid]={name:("COLLIDES" if vector_same(a[name],b[name]) else "DISTINGUISHES")
                     for name in HISTORY_FIELDS}
    return result


def stable_result(case):
    checks=[]
    for sid in ("A","B"):
        a,b,c=[trajectories(case,i,sid) for i in range(3)]
        checks.append({
            "speaker":sid,
            "static_stable":vector_same(a["static"],b["static"]) and vector_same(a["static"],c["static"]),
            "recurrence_stable":vector_same(c["recurrent_half"],a["static"]),
            "paired_recurrence_stable":vector_same(c["role_recurrent_half"],a["role_contrast"]),
            "delta_zero":vector_same(b["delta"],[0.0]*N) and vector_same(c["delta"],[0.0]*N),
            "defined_ratios":sum(is_number(v) for k in ("ratio","inverse_ratio") for v in c[k]),
            "defined_ratios_one":all(same(v,1.0) for k in ("ratio","inverse_ratio") for v in c[k] if is_number(v)),
            "defined_normalized_delta_zero":all(same(v,0.0) for v in c["normalized_delta"] if is_number(v)),
            "role_contrast_delta_zero":vector_same(c["role_contrast_delta"],[0.0]*N),
            "native_prefix_stable":vector_same(c["native_prefix"],a["native_prefix"]),
        })
    return checks


def compare_vector_row(new,old,factor=1):
    return vector_same(new,old,factor), any(is_number(v) for v in old)


def summarize_scale(checks, law):
    return {k:{law:all(match for match,_ in v),"checked":len(v),
               "matched":sum(match for match,_ in v),
               "numeric_checked":sum(defined for _,defined in v),
               "numeric_matched":sum(match and defined for match,defined in v)}
            for k,v in checks.items()}


def scale_result(base,scaled):
    outputs={name:[] for name in (*CURRENT,"native_prefix","raw.coordinates","raw.magnitude","raw.sign",
                                  "raw.energy_fraction","raw.recursive_norm_squared","joint.coordinates")}
    for i in range(len(base["rounds"])):
        row, scaled_row = base["rounds"][i], scaled["rounds"][i]
        outputs["joint.coordinates"].append(compare_vector_row(scaled_row["joint_round_measurement"]["coordinates"],
                                                        row["joint_round_measurement"]["coordinates"],2))
        for sid in ("A","B"):
            a,b=speaker_at(base,i,sid),speaker_at(scaled,i,sid)
            for name in (*CURRENT,"native_prefix"):
                factor = 1 if name in DIMENSIONLESS else .5 if name=="inverse_coordinate" else 2
                outputs[name].append(compare_vector_row(b["trajectory"][name],a["trajectory"][name],factor))
            for field,factor in (("coordinates",2),("magnitude",2),("sign",1)):
                outputs["raw."+field].append(compare_vector_row(b["raw"][field],a["raw"][field],factor))
            outputs["raw.energy_fraction"].append((same(b["raw"]["energy_fraction"],a["raw"]["energy_fraction"]),True))
            outputs["raw.recursive_norm_squared"].append((same(b["raw"]["recursive_norm_squared"],
                                                               a["raw"]["recursive_norm_squared"],4),True))
    return summarize_scale(outputs,"matches_all_depth_2x_law")



def algebraic_scale_result(base):
    """Homogeneity on coordinate values, distinct from native radius rebuilding."""
    prev = {}
    checks={name:[] for name in CURRENT}
    for i,row in enumerate(base["rounds"]):
        next_state={}
        for sid,other in (("A","B"),("B","A")):
            original=trajectories(base,i,sid)
            q=[2*v for v in original["static"]]
            counterpart=[2*v for v in trajectories(base,i,other)["static"]]
            observed,state=functions(q,counterpart,prev.get(sid,{}),
                                     "no_prior_round" if i==0 else "prior_speaker_absent")
            for name in CURRENT:
                factor=1 if name in DIMENSIONLESS else .5 if name=="inverse_coordinate" else 2
                checks[name].append(compare_vector_row(observed[name],original[name],factor))
            next_state[sid]=state
        prev=next_state
    return summarize_scale(checks,"matches_algebraic_2x_law")


def field_scale_profile(base):
    """Post-probe diagnostic: inspect actual addressed geometric factors."""
    groups={}
    linear=[]
    for row in base["rounds"]:
        for sid in ("A","B"):
            text=next(s["text"] for s in row["speakers"] if s["id"]==sid)
            original,_=m.replay(utterance(text,"identity"),text)
            doubled,_=m.replay(utterance(text,"uniform_native_scale"),text)
            ca,cb=m.DisplayCache(),m.DisplayCache()
            full_a,full_b=w.full_field(original,ca),w.full_field(doubled,cb)
            e.require(full_a.keys()==full_b.keys(),"native radial rebuild changed topology")
            coords,_=ca.addressed(original,verify=True)
            q0,q2=m.INVERSE@coords,m.INVERSE@(coords*2)
            linear.append(vector_same(q2.tolist(),q0.tolist(),2))
            for path,role in sorted(full_a):
                a,b=full_a[path,role],full_b[path,role]
                key=f"{role}@depth-{len(path)}"
                group_=groups.setdefault(key,{"total":0,"zero_both":0,"factor2":0,"factor4":0,"other":0})
                group_["total"]+=1
                if a==0j and b==0j:
                    label="zero_both"
                elif same(b.real,a.real,2) and same(b.imag,a.imag,2):
                    label="factor2"
                elif same(b.real,a.real,4) and same(b.imag,a.imag,4):
                    label="factor4"
                else:
                    label="other"
                group_[label]+=1
    return {"standing":"post-probe diagnostic on six authored direct-route utterances; motivated by separate Unicode witness, not a replacement for frozen scale falsifier",
            "basis_operator_scales_uniform_display_vectors":all(linear),"checked_utterances":len(linear),
            "native_radius_rebuild_addressed_factors":groups}


def swap_result(base,swapped):
    checks={name:[] for name in (*CURRENT,"native_prefix")}
    antisym=[]
    for i in range(len(base["rounds"])):
        a,b=(trajectories(base,i,sid) for sid in ("A","B"))
        for name in ("role_contrast","role_recurrent_half"):
            antisym.append(vector_same(a[name],b[name],-1))
        for sid,other in (("A","B"),("B","A")):
            old,new=trajectories(base,i,sid),trajectories(swapped,i,other)
            for k in checks:
                checks[k].append(vector_same(new[k],old[k]))
    return {"renaming_equivariant":{k:all(v) for k,v in checks.items()},
            "paired_antisymmetry":all(antisym),"pair_checks":len(antisym)}


def reverse_result(base,reverse):
    current={k:[] for k in ("static","inverse_coordinate","role_contrast")}
    transition={k:[] for k in ("delta","normalized_delta","role_contrast_delta","ratio","inverse_ratio")}
    histories={}
    count=len(base["rounds"])
    for sid in ("A","B"):
        for i in range(count):
            forward,back=trajectories(base,i,sid),trajectories(reverse,count-1-i,sid)
            for k in current:
                current[k].append(vector_same(forward[k],back[k]))
            if i>0:
                back_transition=trajectories(reverse,count-i,sid)
                for k in ("delta","normalized_delta","role_contrast_delta"):
                    transition[k].append(vector_same(back_transition[k],forward[k],-1))
                transition["ratio"].append(vector_same(back_transition["ratio"],forward["inverse_ratio"]))
                transition["inverse_ratio"].append(vector_same(back_transition["inverse_ratio"],forward["ratio"]))
        histories[sid]={
            "recurrent_depends_on_order_at_same_source_round":any(
                not vector_same(trajectories(base,i,sid)["recurrent_half"],
                                trajectories(reverse,count-1-i,sid)["recurrent_half"]) for i in range(count)),
            "role_recurrent_depends_on_order_at_same_source_round":any(
                not vector_same(trajectories(base,i,sid)["role_recurrent_half"],
                                trajectories(reverse,count-1-i,sid)["role_recurrent_half"]) for i in range(count)),
            "full_native_prefix_distinguishes_order":not vector_same(trajectories(base,-1,sid)["native_prefix"],
                                                                   trajectories(reverse,-1,sid)["native_prefix"])}
    return {"aligned_current":{k:all(v) for k,v in current.items()},
            "aligned_transition_reversal":{k:all(v) for k,v in transition.items()},"history":histories}


def missing_result(case):
    a,b=trajectories(case,1,"A"),trajectories(case,1,"B")
    later=trajectories(case,2,"B")
    a_later=trajectories(case,2,"A")
    return {"missing_raw":speaker_at(case,1,"B")["raw"]["status"]=="NA",
            "missing_static":b["static"]==absent("speaker_absent"),
            "known_prior_retained":all(is_number(x) for x in b["previous_coordinate"]),
            "observed_counterpart_absence":a["role_contrast"]==absent("counterpart_absent"),
            "prior_not_crossed":later["delta"]==absent("prior_speaker_absent")
                                and later["ratio"]==absent("prior_speaker_absent"),
            "speaker_reseed":vector_same(later["recurrent_half"],later["static"]),
            "pair_reseed":vector_same(later["role_recurrent_half"],later["role_contrast"])
                          and vector_same(a_later["role_recurrent_half"],a_later["role_contrast"]),
            "prefix_reseed":speaker_at(case,2,"B")["contiguous_observed_rounds"]==1
                            and vector_same(later["native_prefix"],later["static"]),
            "observed_own_history_continues":speaker_at(case,2,"A")["contiguous_observed_rounds"]==3}


def experiment():
    protocol=json.loads(PROTOCOL.read_bytes())
    e.require(protocol["axis_order"]==list(AXES),"axis order differs")
    e.require(protocol["numeric_policy"]["denominator_relative_tolerance"]==EPS
              and protocol["numeric_policy"]["comparison_rtol"]==RTOL
              and protocol["numeric_policy"]["comparison_atol"]==ATOL,"numeric policy differs")
    identity,basis=m.initialize()
    e.require(identity["work_graph_sha256"]==protocol["producer_work_graph_sha256"],"producer graph differs")
    records=[observe(c) for c in cases(protocol)]
    by_id={c["id"]:c for c in records}
    direct=by_id["direct-route"]
    checks={
        "history_early_detour_same_final_and_previous":history_result(direct,by_id["early-detour"]),
        "history_late_detour_same_final":history_result(direct,by_id["late-detour"]),
        "constant_state":stable_result(by_id["stable"]),
        "uniform_native_scale2":scale_result(direct,by_id["direct-uniform-scale2"]),
        "algebraic_coordinate_scale2":algebraic_scale_result(direct),
        "native_scale_address_diagnostic":field_scale_profile(direct),
        "utterance_frame_only_scale2":scale_result(direct,by_id["direct-utterance-frame-scale2"]),
        "speaker_rename":swap_result(direct,by_id["direct-renamed-speakers"]),
        "time_reversal":reverse_result(direct,by_id["direct-reversed-time"]),
        "missing_speaker":missing_result(by_id["missing-speaker"]),
    }
    report={"schema":"edcm.trajectory-coefficient-receipt/1",
            "protocol_sha256":sha256(PROTOCOL.read_bytes()).hexdigest(),
            "instrument_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
            "native_evaluator_sha256":sha256(Path(m.__file__).read_bytes()).hexdigest(),
            "native_full_field_witness_sha256":sha256(Path(w.__file__).read_bytes()).hexdigest(),
            "axis_order":list(AXES),"producer_identity":identity,"basis":basis,
            "cases":records,"falsifiers":checks,"hmmm":protocol["hmmm"],"canon_selection":None}
    return report|{"receipt_sha256":e.digest(report)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group_=parser.add_mutually_exclusive_group(required=True)
    group_.add_argument("--output",type=Path)
    group_.add_argument("--verify",type=Path)
    args=parser.parse_args()
    if args.output is not None:
        e.require(not args.output.exists() and not args.output.is_symlink(),"output already exists")
    raw=e.canonical(experiment())+b"\n"
    if args.output is not None:
        with args.output.open("xb") as stream:
            stream.write(raw)
    else:
        e.require(args.verify.read_bytes()==raw,"independent trajectory receipt replay differs")


if __name__=="__main__":
    main()
# ratios: loc_comments=408:43 imports_exports=12:30 calls_definitions=158:30
