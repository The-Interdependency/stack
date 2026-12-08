# ratios: loc_comments=120:28 imports_exports=10:5 calls_definitions=52:5
"""Separate adversarial signed-scope falsifier on the fixed O survivors."""
# === MODULE_BUILD ===
# id: stack_edcm_coefficient_o_antilength
#   module_name: coefficient_o_antilength
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: tests all fixed O discovery survivors on shortened/equal-length expansions
#   public_surface: aggregate receipt generation/replay
#   internal_surface: sealed primary admission and labelled scope inequalities
#   auth_boundary: none
#   storage_boundary: sealed read-only primary receipt, new explicit output
#   network_boundary: none
#   user_data_boundary: synthetic fixture only
#   admin_only: false
#   tests: research/edcm/tests/test_coefficient_o_antilength.py
#   rollout: Stack-local supplemental falsifier only
#   rollback: retire runner, retain historical evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: coefficient_o_fixed_survivors
#   given: exact sealed primary receipt and fixed candidate family
#   then: evaluate every O discovery survivor, report prior nested subsets, no re-selection
#   class: provenance
# id: coefficient_o_reversed_length
#   given: stipulated strict scope inclusion and equal/shorter surface length
#   then: derive four named scope order differences and reversal residuals; undefined fails, report exact raw values
#   class: correctness
# === END CONTRACTS ===
from __future__ import annotations

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from research.edcm import coefficient_relationship as c
from research.edcm import epicycle_projection as e
from research.edcm.molweni_correction import unique_object

HERE=Path(__file__).resolve().parent
PROTOCOL=HERE/"COEFFICIENT_O_ANTILENGTH_PROTOCOL.json"
PRIMARY=HERE/"evidence"/"coefficient-relationship-v1.json.gz"
STAGES=("discovery_survivors","challenge_survivors","control_robust_survivors")
STATE_NAMES=("expand>stable_small","expand>stable_large","stable_small>contract","stable_large>contract")


def read_primary(protocol,path=PRIMARY):
    compressed=Path(path).read_bytes()
    c.require(sha256(compressed).hexdigest()==protocol["admitted_primary_compressed_sha256"],"primary receipt compressed identity differs")
    report=json.loads(gzip.decompress(compressed),object_pairs_hook=unique_object)
    digest=report.pop("receipt_sha256")
    c.require(digest==protocol["admitted_primary_receipt_sha256"]==e.digest(report),"primary receipt payload differs")
    c.require(report["instrument_sha256"]==protocol["admitted_primary_instrument_sha256"]==sha256(Path(c.__file__).read_bytes()).hexdigest(),
              "primary instrument differs")
    c.require(report["protocol_sha256"]==protocol["source_protocol_sha256"]==sha256(c.PROTOCOL.read_bytes()).hexdigest(),
              "primary protocol differs")
    c.require(report["candidate_grid"]==c.candidate_grid(),"primary candidate family differs")
    stages={stage:report["axis_reports"]["O"][stage] for stage in STAGES}
    for ids in stages.values():
        c.require(ids==sorted(set(ids)) and all(0<=i<len(report["candidate_grid"]) for i in ids),"invalid survivor IDs")
    c.require(set(stages[STAGES[2]])<=set(stages[STAGES[1]])<=set(stages[STAGES[0]]),"primary stage nesting differs")
    c.require(bool(stages[STAGES[0]]),"no fixed discovery survivors")
    return report["candidate_grid"],stages


def validate_fixture(fixture):
    small,large=map(set,fixture["sets"])
    universe=set(fixture["universe"])
    c.require(small and small<large<=universe,"scope states must be strictly nested")
    x,y=fixture["x"],fixture["y"]
    c.require(len(x)==len(y)==2 and all(type(t) is str and bool(t) for t in x+y),"invalid scope texts")
    lengths=[list(map(len,x)),list(map(len,y))]
    policy=fixture["length_policy"]
    if policy=="strictly_shorter_expansion":
        c.require(all(a>b for a,b in lengths),"expansion is not shorter")
    elif policy=="equal_scalar_length":
        c.require(all(a==b for a,b in lengths),"surface lengths differ")
    elif policy=="shorter_or_equal_expansion_each_role; stable wording changed":
        c.require(all(a>=b for a,b in lengths) and x[0]!=y[0] and x[1]!=y[1],"paraphrased stable control differs")
    else:
        raise ValueError("unrecognized length policy")
    return lengths


def evaluate(fixture,grid,ids):
    lengths=validate_fixture(fixture)
    variant={"id":"base","append_x":"","append_y":""}
    row=c.fixture_rows(fixture|{"axis":"O","positive":"signed","partition":"supplemental"},[variant])
    raw=c.feature_array([row])[0,0]
    scores=c.candidate_scores(raw,[grid[i] for i in ids])
    forward,reverse=scores[...,0,:],scores[...,1,:]
    differences=c.constraints(forward,"signed")
    margin=np.min(differences,axis=0)
    reversal=np.max(np.abs(forward+reverse),axis=(0,1))
    results=[]
    for k,candidate in enumerate(ids):
        fail=[name for name,d in zip(STATE_NAMES,differences[:,k],strict=True) if not d>c.TOL]
        if not reversal[k]<=c.TOL: fail.append("antisymmetry")
        results.append({
            "candidate_id":candidate,
            "raw_forward_cell_scores":c.typed(forward[:,:,k]),
            "raw_reverse_cell_scores":c.typed(reverse[:,:,k]),
            "named_order_differences":dict(zip(STATE_NAMES,c.typed(differences[:,k]),strict=True)),
            "margin":c.typed(margin[k]),
            "reversal_error":c.typed(reversal[k]),
            "failed_order_states":fail,
            "strict_order_and_reversal":not fail,
        })
    return {"fixture":row,"scalar_lengths":lengths,"results":results}


def experiment():
    protocol=json.loads(PROTOCOL.read_bytes(),object_pairs_hook=unique_object)
    c.require(protocol["failure_states"]==list(STATE_NAMES) and protocol["tolerance"]==c.TOL,"supplemental comparator differs")
    grid,stages=read_primary(protocol)
    identity,_=c.initialize()
    c.require(identity["work_graph_sha256"]==protocol["producer_work_graph_sha256"],"producer graph differs")
    ids=stages[STAGES[0]]
    tested=[evaluate(f,grid,ids) for f in protocol["fixtures"]]
    continuation={}
    for stage,members in stages.items():
        summary={}
        for fixture in tested:
            accepted=[r["candidate_id"] for r in fixture["results"] if r["candidate_id"] in members and r["strict_order_and_reversal"]]
            summary[fixture["fixture"]["id"]]=accepted
        all_pass=sorted(set.intersection(*(set(v) for v in summary.values())))
        continuation[stage]={
            "prior_members":members,
            "passing_each_fixture":summary,
            "passing_all":all_pass,
        }
    output={
        "schema":"edcm.coefficient-o-antilength-receipt/1",
        "protocol_sha256":sha256(PROTOCOL.read_bytes()).hexdigest(),
        "instrument_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
        "primary_receipt_sha256":protocol["admitted_primary_receipt_sha256"],
        "producer_identity":identity,
        "tested_candidate_ids":ids,
        "tested_candidate_names":{str(i):grid[i]["name"] for i in ids},
        "fixtures":tested,"continuation":continuation,"canon_selection":None,"hmmm":protocol["hmmm"],
    }
    return output|{"receipt_sha256":e.digest(output)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output",type=Path)
    target.add_argument("--verify",type=Path)
    args=parser.parse_args()
    if args.output is not None:
        c.require(not args.output.exists() and not args.output.is_symlink(),"output must be new")
    data=e.canonical(experiment())+b"\n"
    if args.output is not None:
        with args.output.open("xb") as stream: stream.write(data)
    else:
        c.require(args.verify.read_bytes()==data,"independent supplemental replay differs")


if __name__=="__main__":
    main()
# ratios: loc_comments=120:28 imports_exports=10:5 calls_definitions=52:5
