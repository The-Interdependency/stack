# ratios: loc_comments=355:53 imports_exports=14:23 calls_definitions=144:23
"""Bounded synthetic relationship-function search; no corpus tuning.

Run: python -m research.edcm.coefficient_relationship --output /tmp/coefficient-relationship.json.gz
Replay with --verify. Gzip is deterministic (mtime zero); output must be new.
"""
# === MODULE_BUILD ===
# id: stack_edcm_coefficient_relationship
#   module_name: coefficient_relationship
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: predeclared relationship features and finite signed coefficient discovery on independent controlled pair grids
#   public_surface: complete compressed receipt, readable summary, independent replay
#   internal_surface: exact native paired geometry, feature grid, staged margins and identifiability witnesses
#   auth_boundary: none
#   storage_boundary: new explicit aggregate receipt/summary paths; no corpus inputs
#   network_boundary: none
#   user_data_boundary: synthetic fixture text only
#   admin_only: false
#   tests: research/edcm/tests/test_coefficient_relationship.py
#   rollout: explicitly invoked Stack-local research only
#   rollback: retire runner while preserving frozen evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: coefficient_complete_family
#   given: fixed feature order and signed one/two-coordinate weights
#   then: every distinct predeclared L1-normalized coefficient vector appears once; undefined active features remain null
#   class: correctness
# id: coefficient_native_pair
#   given: exact ordered endpoint texts
#   then: full recursive normalized fields and ordered native graph replay yield bounded signed/magnitude interaction features with explicit reversal
#   class: correctness
# id: coefficient_stage_separation
#   given: fixed discovery and challenge grids and transformed controls
#   then: selection consumes discovery base only; challenge never tunes, inequalities and invariance failures remain visible
#   class: correctness
# id: coefficient_context_collision
#   given: identical visible ordered endpoints with different declared referential states
#   then: every pair-only candidate has equal input while relation labels differ
#   class: correctness
# id: coefficient_receipt_seal
#   given: frozen protocol/source and exact producer environment
#   then: receipt reproduces all fixture features, maintained readouts, margins and dispositions; output refuses existing path
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from functools import lru_cache
import gzip
from hashlib import sha256
from itertools import combinations, product
import json
import math
from pathlib import Path

import numpy as np

from research.edcm import epicycle_projection as e
from research.edcm import multiwoz_projection as m
from research.edcm import role_window_controls as r
from research.edcm.molweni_correction import unique_object

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "COEFFICIENT_RELATION_PROTOCOL.json"
AXES = ("C", "R", "I", "O")
FEATURES = (
    "x_origin", "y_origin", "delta", "magnitude_delta", "relative_delta",
    "magnitude_gap", "scalar_product", "direct_cosine", "direct_cross",
    "direct_distance", "residual_product", "origin_weighted_dot",
    "origin_weighted_cross", "projected_complex_dot", "projected_complex_cross",
    "interaction_delta", "difference_origin", "norm_delta", "support_delta",
    "support_jaccard", "joint_origin", "joint_antisym",
)
TOL = 1e-12
RANK_TOL = 1e-10
ORIGINS = {}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def candidate_grid():
    """Return every distinct predeclared sparse coefficient vector."""
    rows = []
    for i, name in enumerate(FEATURES):
        for sign in (-1, 1):
            rows.append({"terms": [[i, sign]], "name": f"{sign:+d}*{name}"})
    for i, j in combinations(range(len(FEATURES)), 2):
        for a, b in ((1, 1), (1, 2), (2, 1)):
            for si, sj in product((-1, 1), repeat=2):
                rows.append({
                    "terms": [[i, si*a/(a+b)], [j, sj*b/(a+b)]],
                    "name": f"{si*a:+d}:{sj*b:+d}*({FEATURES[i]},{FEATURES[j]})",
                })
    require(len({tuple(tuple(t) for t in row["terms"]) for row in rows}) == len(rows),
            "duplicate candidate coefficient vector")
    return rows


def native_dot(a, b):
    products = [a[key].conjugate()*b[key] for key in sorted(a.keys() & b.keys())]
    return complex(math.fsum(z.real for z in products), math.fsum(z.imag for z in products))


def field_norm(a):
    return math.sqrt(math.fsum(abs(v)**2 for v in a.values()))


def normalize(a):
    n = field_norm(a)
    require(n > 0, "undefined native field norm")
    return {k:v/n for k,v in a.items()}, n


def initialize():
    global ORIGINS
    identity, matrix = m.initialize()
    r.endpoint.cache_clear()
    normalized_endpoint.cache_clear()
    joint_direction.cache_clear()
    _, _, _, _, origins = e.prepared_origins()
    ORIGINS = {axis: normalize({k:v.value for k,v in origins[axis]["recursive"].items()})[0]
               for axis in AXES}
    return identity, matrix


@lru_cache(maxsize=512)
def normalized_endpoint(text):
    obj, receipt, cosine, fields = r.endpoint(text)
    unit, norm = normalize(fields)
    return obj, receipt, cosine, unit, norm


@lru_cache(maxsize=2048)
def joint_direction(x, y, axis):
    # Native sequence and exact independent graph/source replay.
    return r.joint(x, y, e.AXES.index(axis))


def relationship_features(x, y, axis):
    """Full normalized recursive complex-field comparisons; undefined stays None."""
    ox, xreceipt, old_cx, a, nx = normalized_endpoint(x)
    oy, yreceipt, old_cy, b, ny = normalized_endpoint(y)
    origin = ORIGINS[axis]
    zx, zy = native_dot(origin, a), native_dot(origin, b)
    cx, cy = zx.real, zy.real
    idx = e.AXES.index(axis)
    require(abs(cx-old_cx[idx]) <= TOL and abs(cy-old_cy[idx]) <= TOL,
            "origin normalization disagrees with existing native comparator")
    direct = native_dot(a, b)
    weight = {
        k: a[k].conjugate()*b[k]*abs(origin[k])
        for k in sorted(a.keys() & b.keys() & origin.keys())
    }
    weighted = complex(math.fsum(z.real for z in weight.values()),
                       math.fsum(z.imag for z in weight.values()))
    projected = zx.conjugate()*zy
    difference = {k:b.get(k,0j)-a.get(k,0j) for k in sorted(a.keys() | b.keys())}
    nd = field_norm(difference)
    delta = (cy-cx)/2
    j, joint = joint_direction(x,y,axis)
    rev, reverse_joint = joint_direction(y,x,axis)
    denom = abs(cx)+abs(cy)
    values = [
        cx, cy, delta, abs(cy)-abs(cx), (cy-cx)/denom if denom else None,
        abs(delta), cx*cy, direct.real, direct.imag,
        math.sqrt(max(0.0,(1.0-direct.real)/2.0)), direct.real-cx*cy,
        weighted.real, weighted.imag, projected.real, projected.imag,
        direct.real*delta, native_dot(origin,difference).real/nd if nd else None,
        (ny-nx)/(ny+nx), (len(b)-len(a))/(len(a)+len(b)),
        len(a.keys() & b.keys())/len(a.keys() | b.keys()), j, (j-rev)/2,
    ]
    require(len(values)==len(FEATURES) and all(v is None or (math.isfinite(v) and abs(v)<=1+1e-10) for v in values),
            "unbounded/nonfinite relationship feature")
    return {
        "features":values,
        "receipts":{"x":xreceipt,"y":yreceipt,"pair":joint,"reversed_pair":reverse_joint},
        "norms":[nx,ny],
        "support":{"x":len(a),"y":len(b),"shared":len(a.keys() & b.keys())},
        "complex_origin_projection":[[zx.real,zx.imag],[zy.real,zy.imag]],
    }


def maintained_readouts(x,y):
    raw = f"A: {x}\nB: {y}"
    parsed = e.measurement.parse_transcript(raw)
    require(parsed.source_text==raw and len(parsed.rounds)==1, "synthetic pair is not a parser cycle")
    measured = e.measurement.compute_transcript(parsed)[0]
    return {
        "raw_round":raw, "retained_turn_text":[[t.speaker,t.text] for t in parsed.rounds[0].turns],
        "values": e.vector(measured), "token_count":measured.token_count,
    }


def observe(x,y,axis):
    return {
        "x":x,"y":y,
        "forward":relationship_features(x,y,axis),
        "reverse":relationship_features(y,x,axis),
        "maintained_forward":maintained_readouts(x,y),
        "maintained_reverse":maintained_readouts(y,x),
    }


def fixture_rows(fixture,variants):
    """Keep declared pair positions, raw strings, native digests and raw values."""
    result = []
    for variant in variants:
        cells=[]
        for i,x in enumerate(fixture["x"]):
            for j,y in enumerate(fixture["y"]):
                pair=observe(x+variant["append_x"],y+variant["append_y"],fixture["axis"])
                cells.append({"i":i,"j":j,**pair})
        result.append({"id":variant["id"],"cells":cells})
    return {k:v for k,v in fixture.items()} | {"variants":result}


def feature_array(rows):
    return np.array([
        [
            [[pair[direction]["features"] for direction in ("forward","reverse")]
             for pair in v["cells"]]
            for v in row["variants"]
        ]
        for row in rows
    ],dtype=float).reshape(len(rows),len(rows[0]["variants"]),2,2,2,len(FEATURES))


def candidate_scores(features,grid):
    """Do not propagate inactive NaN; preserve missing active features."""
    output=np.empty(features.shape[:-1]+(len(grid),), dtype=float)
    for i,row in enumerate(grid):
        terms=row["terms"]
        values=features[...,terms[0][0]]*terms[0][1]
        for j,w in terms[1:]:
            values=values+features[...,j]*w
        output[...,i]=values
    return output


def constraints(cells,positive):
    """Four ordered differences per label grid; last dimension is a channel."""
    if positive=="signed":
        stable_a,stable_b = cells[...,0,0,:], cells[...,1,1,:]
        expansion,contraction = cells[...,0,1,:], cells[...,1,0,:]
        pairs=((expansion,stable_a),(expansion,stable_b),(stable_a,contraction),(stable_b,contraction))
    else:
        diag=(cells[...,0,0,:],cells[...,1,1,:])
        off=(cells[...,0,1,:],cells[...,1,0,:])
        pos,neg=(diag,off) if positive=="diagonal" else (off,diag)
        pairs=tuple(product(pos,neg))
    return np.stack([a-b for a,b in pairs],axis=-2)


def typed(values):
    arr=np.asarray(values)
    return np.where(np.isfinite(arr),arr,None).tolist()


def rank_summary(rows):
    matrix=np.asarray(rows,dtype=float).reshape(-1,len(FEATURES))
    admitted=matrix[np.all(np.isfinite(matrix),axis=1)]
    singular=np.linalg.svd(admitted,compute_uv=False) if len(admitted) else np.array([])
    return {
        "rows":len(matrix),"complete_rows":len(admitted),
        "nonfinite_counts_per_feature":np.sum(~np.isfinite(matrix),axis=0).tolist(),
        "rank":int(np.sum(singular>singular[0]*RANK_TOL)) if len(singular) and singular[0]>0 else 0,
        "singular_values":singular.tolist(),
    }


def sign_counts(samples):
    """Count observed inequality sign signatures, not semantic equivalence."""
    signatures=np.where(np.isnan(samples),2,np.where(samples>TOL,1,np.where(samples<-TOL,-1,0))).astype(np.int8)
    unique,counts=np.unique(signatures.reshape(-1,signatures.shape[-1]).T,axis=0,return_counts=True)
    return {"distinct":len(unique),"largest_equivalent_sign_class":int(max(counts)) if len(counts) else 0}


def analyze_axis(rows,grid):
    features=feature_array(rows)
    scores=candidate_scores(features,grid)
    forward,reverse=scores[...,0,:],scores[...,1,:]
    axis=rows[0]["axis"]
    positive=rows[0]["positive"]
    require(all(r["axis"]==axis and r["positive"]==positive for r in rows),"mixed axis rows")
    dev=np.array([r["partition"]=="discovery" for r in rows])
    hold=~dev
    require(dev.sum()==hold.sum()==3,"partition count mismatch")
    comparisons=constraints(forward,positive) # fixture,variant,inequality,candidate
    margins=np.min(comparisons,axis=-2)
    symmetric=np.max(np.abs(forward-reverse),axis=(2,3))
    antisymmetric=np.max(np.abs(forward+reverse),axis=(2,3))
    reversal=symmetric if axis=="C" else antisymmetric if axis=="O" else np.zeros_like(margins)
    good=(margins>TOL)&(reversal<=TOL)
    discovered=np.all(good[dev,0,:],axis=0)
    challenged=discovered&np.all(good[hold,0,:],axis=0)
    robust=challenged&np.all(good,axis=(0,1))
    shifts=np.max(np.abs(forward[:,1:]-forward[:,0:1]),axis=(0,2,3))
    invariant=robust&np.all(shifts<=TOL,axis=0)
    maintained=np.array([[[pair["maintained_forward"]["values"][axis] for pair in v["cells"]] for v in row["variants"]] for row in rows],dtype=float).reshape(len(rows),len(rows[0]["variants"]),2,2,1)
    maintained_margins=np.min(constraints(maintained,positive),axis=-2)[...,0]
    maintained_shift=np.max(np.abs(maintained[:,1:]-maintained[:,0:1]),axis=(0,2,3))[...,0]
    base_constraints=comparisons[:,0,:,:]
    feature_constraints=constraints(features[:,0,:,:,0,:],positive)
    dev_ids=np.flatnonzero(discovered)
    hold_ids=np.flatnonzero(challenged)
    robust_ids=np.flatnonzero(robust)
    # Full signs and per-stage witnesses. Do not select a winner from challenge.
    report={
        "axis":axis,"fixture_order":[r["id"] for r in rows],
        "variant_order":[v["id"] for v in rows[0]["variants"]],
        "candidate_count":len(grid),
        "discovery_survivors":dev_ids.tolist(),
        "challenge_survivors":hold_ids.tolist(),
        "control_robust_survivors":robust_ids.tolist(),
        "numeric_invariant_survivors":np.flatnonzero(invariant).tolist(),
        "minimum_margin_by_fixture_variant_candidate":typed(margins),
        "max_symmetric_reversal_error_by_fixture_variant_candidate":typed(symmetric),
        "max_antisymmetric_reversal_error_by_fixture_variant_candidate":typed(antisymmetric),
        "max_variant_numeric_shift_by_variant_candidate":typed(shifts),
        "maintained_marker_baseline_margins":typed(maintained_margins),
        "maintained_marker_baseline_variant_max_shift":typed(maintained_shift),
        "reversal_required":"symmetric" if axis=="C" else "antisymmetric" if axis=="O" else "outside-grain",
        "observed_sign_signatures_discovery":sign_counts(base_constraints[dev]),
        "observed_sign_signatures_challenge":sign_counts(base_constraints[hold]),
        "base_feature_rank":rank_summary(features[:,0,:,:,0,:]),
        "base_inequality_feature_rank":rank_summary(feature_constraints),
        "scope_stability_max_abs_by_candidate":typed(np.max(np.abs(np.stack([forward[:,0,0,0,:],forward[:,0,1,1,:]],axis=1)),axis=(0,1))) if axis=="O" else None,
        "failure_witnesses":{
            "first_base_margin_failure_by_candidate":[
                next((rows[i]["id"] for i in range(len(rows)) if not margins[i,0,k]>TOL),None)
                for k in range(len(grid))
            ],
            "first_failed_control_among_challenge_survivors":[
                {"candidate":int(k),"fixture":rows[i]["id"],"variant":rows[i]["variants"][v]["id"]}
                for k in hold_ids
                for bad in [next(((i,v) for i in range(len(rows)) for v in range(1,len(rows[i]["variants"]))
                                   if not good[i,v,k]),None)]
                if bad is not None for i,v in [bad]
            ],
        },
        "candidate_weight_identification":"UNRESOLVED; finite inequalities, untested functions and positive-rescaling freedom prevent unique identification.",
    }
    if len(dev_ids):
        report["discovery_survivor_challenge_sign_signatures"]=sign_counts(base_constraints[hold][...,dev_ids])
        vectors=forward[:,0,:,:,:][...,dev_ids].reshape(-1,len(dev_ids)).T
        report["distinct_observed_base_score_vectors_of_discovery_survivors"]=len({e.digest(typed(v)) for v in vectors})
    else:
        report["discovery_survivor_challenge_sign_signatures"]={"distinct":0,"largest_equivalent_sign_class":0}
        report["distinct_observed_base_score_vectors_of_discovery_survivors"]=0
    return report


def structural_controls(protocol,grid):
    generic=[]
    base=[protocol["variants"][0]]
    for fixture in protocol["generic_structures"]:
        for axis in AXES:
            row=fixture_rows(fixture|{"axis":axis,"partition":"diagnostic"},base)
            features=feature_array([row])
            v=candidate_scores(features,grid)[...,0,:]
            margins=np.min(constraints(v,fixture["positive"]),axis=-2)
            generic.append({"fixture":row,"margin_by_candidate":typed(margins)})
    # Exact additive equality for rearranged scalar occurrences, but native order differs.
    endpoints=[]
    for text in ("ab","ba"):
        obj,*_=normalized_endpoint(text)
        root,_=m.replay(obj,text)
        endpoints.append({"additive":root.additive_resultant.record(),"placed":root.endpoint.record()})
    require(endpoints[0]["additive"]==endpoints[1]["additive"] and endpoints[0]["placed"]!=endpoints[1]["placed"],
            "generic order witness not admitted")
    # Context is not a function argument. Equal input proves equality of all pair-only functions.
    collisions=[]
    for fixture in protocol["omitted_state_collisions"]:
        pair=observe(fixture["x"],fixture["y"],fixture["axis"])
        digest=e.digest(pair)
        require(len({s["relation"] for s in fixture["states"]})==len(fixture["states"]),
                "omitted-state relation labels not distinct")
        witnesses=[{"state":state,"selected_pair_observation_sha256":digest} for state in fixture["states"]]
        collisions.append({"axis":fixture["axis"],"pair":pair,"witnesses":witnesses,
                           "pair_only_semantic_sufficiency":"FALSIFIED_FOR_DECLARED_STATES"})
    outside=protocol["external_window_control"]
    sample=protocol["fixtures"][0]
    observations=[observe(sample["x"][0],sample["y"][0],sample["axis"]) for _ in outside["contexts"]]
    require(observations[0]==observations[1],"outside-window input changed score")
    return {"generic":generic,"additive_order_witness":endpoints,
            "omitted_state_collisions":collisions,
            "outside_window_isolation":{"contexts":outside["contexts"],"observation_sha256":e.digest(observations[0]),"exact_equal":True}}


def experiment():
    protocol=json.loads(PROTOCOL.read_bytes(),object_pairs_hook=unique_object)
    require(tuple(v["id"] for v in protocol["features"])==FEATURES,"feature order differs")
    require(protocol["candidate_grid"]["relative_weights"]==[[1,1],[1,2],[2,1]]
            and protocol["candidate_grid"]["singles"]==protocol["candidate_grid"]["pair_signs"]==[-1,1],
            "coefficient grid differs")
    identity,matrix=initialize()
    require(identity["work_graph_sha256"]==protocol["producer_work_graph_sha256"],"producer work graph differs")
    grid=candidate_grid()
    rows=[fixture_rows(fixture,protocol["variants"]) for fixture in protocol["fixtures"]]
    reports={axis:analyze_axis([r for r in rows if r["axis"]==axis],grid) for axis in AXES}
    controls=structural_controls(protocol,grid)
    report={
        "schema":"edcm.coefficient-relationship-function-receipt/1",
        "protocol_sha256":sha256(PROTOCOL.read_bytes()).hexdigest(),
        "instrument_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
        "native_role_reader_sha256":sha256(Path(r.__file__).read_bytes()).hexdigest(),
        "native_evaluator_sha256":sha256(Path(m.__file__).read_bytes()).hexdigest(),
        "producer_identity":identity,"origin_matrix":matrix,
        "candidate_grid":grid,"rows":rows,"axis_reports":reports,"structural_controls":controls,
        "canon_selection":None,"hmmm":protocol["hmmm"],
    }
    return report|{"receipt_sha256":e.digest(report)}


def summarize(report):
    grid=report["candidate_grid"]
    result={}
    for axis,stats in report["axis_reports"].items():
        result[axis]={
            k:stats[k] for k in ("candidate_count","base_feature_rank","base_inequality_feature_rank","reversal_required",
                                 "observed_sign_signatures_discovery","observed_sign_signatures_challenge",
                                 "distinct_observed_base_score_vectors_of_discovery_survivors")
        }
        for stage in ("discovery_survivors","challenge_survivors","control_robust_survivors","numeric_invariant_survivors"):
            ids=stats[stage]
            result[axis][stage]={"count":len(ids),"candidate_ids":ids,
                                 "example_names":[grid[i]["name"] for i in ids[:10]]}
        result[axis]["conclusion"]="No coefficient promotion; synthetic scope only."
    return {"schema":"edcm.coefficient-relationship-function-summary/1","receipt_sha256":report["receipt_sha256"],
            "candidate_count":len(grid),"axes":result,"omitted_state_collision_count":len(report["structural_controls"]["omitted_state_collisions"]),
            "canon_selection":None}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output",type=Path)
    target.add_argument("--verify",type=Path)
    parser.add_argument("--summary",type=Path)
    args=parser.parse_args()
    require(args.verify is None or args.summary is None,"verification writes nothing")
    for path in (args.output,args.summary):
        if path is not None:
            require(not path.exists() and not path.is_symlink(),"output must be new")
    require(args.output is None or args.summary is None or args.output.resolve()!=args.summary.resolve(),"output aliases summary")
    report=experiment()
    raw=e.canonical(report)+b"\n"
    packed=gzip.compress(raw,compresslevel=6,mtime=0)
    if args.output is not None:
        with args.output.open("xb") as stream: stream.write(packed)
        if args.summary is not None:
            with args.summary.open("xb") as stream: stream.write(e.canonical(summarize(report))+b"\n")
    else:
        require(args.verify.read_bytes()==packed,"independent compressed receipt replay differs")


if __name__=="__main__":
    main()
# ratios: loc_comments=355:53 imports_exports=14:23 calls_definitions=144:23
