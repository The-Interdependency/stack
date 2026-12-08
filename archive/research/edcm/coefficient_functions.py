# ratios: loc_comments=236:40 imports_exports=16:16 calls_definitions=122:16
"""Descriptive full native coefficient functions on three frozen public contrasts.

Run from Stack in the exact a3 producer environment:
python -m research.edcm.coefficient_functions --molweni-root /path/Molweni --stac-archive /path/stac.zip --anli-root /path/anli --output /tmp/coeffs.json
Repeat with --verify /tmp/coeffs.json. No per-record source data or scores emitted.
"""
# === MODULE_BUILD ===
# id: edcm_coefficient_functions
#   module_name: coefficient_functions
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: reports signed aggregate native coordinate function comparisons over exact fixed public-label contrasts
#   public_surface: aggregate-only experiment and independent replay CLI
#   internal_surface: source-complete tasks, native endpoint and pair replay, coefficient functions and descriptive comparison counts
#   auth_boundary: none
#   storage_boundary: read-only source archive/checkouts; exclusive aggregate output
#   network_boundary: none
#   user_data_boundary: no raw source texts, source IDs, record-level scores, or graphs emitted
#   admin_only: false
#   tests: research/edcm/tests/test_coefficient_functions.py
#   rollout: Stack-local noncommercial exploratory measurement research only
#   rollback: retire runner while preserving sealed evidence and source protocol
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: edcm_coeff_source_bound
#   given: exact admitted source adapters, source bytes and pinned producer graph
#   then: every frozen eligible occurrence replays its exact endpoints and ordered joint source; class census reconciles
#   class: provenance
# id: edcm_coeff_transparent_functions
#   given: finite raw and norm-scaled native 11-axis endpoint and joint coordinates
#   then: all predeclared function outputs derive solely from those values; zero-denominator ratios remain typed absent
#   class: correctness
# id: edcm_coeff_comparison_counts
#   given: source labels and numeric scores with explicitly typed absence
#   then: classwise signed distributions and all-pair dominance, ties, violations and absent counts reconcile exactly
#   class: correctness
# id: edcm_coeff_output_guard
#   given: requested exclusive aggregate destination
#   then: refuse existing paths and source checkout paths
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import gzip
import math
import multiprocessing as mp
from pathlib import Path

import numpy as np

from research.edcm import anli_c_role as a
from research.edcm import epicycle_projection as e
from research.edcm import molweni_correction as c
from research.edcm import multiwoz_projection as m
from research.edcm import stac_correction as s

HERE = Path(__file__).resolve().parent
PROTOCOL_PATH = HERE / "COEFFICIENT_FUNCTIONS_PROTOCOL.json"
SOURCES = ("molweni", "stac", "anli")
QUANTILES = (0, .05, .25, .5, .75, .95, 1)


def identity_and_tasks(protocol, roots):
    for name, digest in protocol["reference_sha256"].items():
        e.require(sha256((HERE/name).read_bytes()).hexdigest() == digest, "reference changed: "+name)
    work_identity, matrix = m.initialize()
    e.require(work_identity["work_graph_sha256"] == protocol["producer_work_graph_sha256"], "producer graph differs")
    mol = json.loads(c.PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
    docs, inventory_m = c.read_source(roots["molweni"], mol["source"])
    mol_tasks = [(k, texts, links) for k, (texts, links) in enumerate(docs)]
    stac = json.loads(s.PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
    docs_stac, _, inventory_s = s.read_source(roots["stac"], stac)
    stac_tasks = []
    for ordinal, _, selected, endpoints in docs_stac:
        keys = sorted(endpoints)
        positions = {uid: index for index, uid in enumerate(keys)}
        stac_tasks.append((ordinal, tuple(endpoints[uid][0] for uid in keys),
                           [(positions[x], positions[y], label) for x,y,label in selected]))
    anli = json.loads(a.PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
    rows, inventory_a = a.read_source(roots["anli"], anli["source"])
    by_cluster = defaultdict(list)
    for _, x,y,label,cluster in rows:
        by_cluster[cluster].append((x,y,label))
    anli_tasks = []
    for cluster, pairs in sorted(by_cluster.items()):
        texts = tuple(dict.fromkeys(text for x,y,_ in pairs for text in (x,y)))
        index = {text:k for k,text in enumerate(texts)}
        anli_tasks.append((cluster,texts,[(index[x],index[y],label) for x,y,label in pairs]))
    return work_identity, matrix, {
        "molweni": (mol_tasks, inventory_m),
        "stac": (stac_tasks, inventory_s),
        "anli": (anli_tasks, inventory_a),
    }


def observation(obj, text):
    root, graph = m.replay(obj, text)
    cache = m.DisplayCache()
    measured = cache.measure(root)
    coefficients = np.array(measured["coordinates"], dtype=float)
    fields, support = cache.addressed(root)
    norm = math.sqrt(cache.norm_squared(root))
    e.require(norm > 0 and support > 0, "undefined native direction")
    cosines = np.array([float(fields @ m.BASIS[:,k]/norm) for k in range(len(e.AXES))])
    e.require(coefficients.shape == (len(e.AXES),) and np.all(np.isfinite(coefficients)), "invalid coefficients")
    e.require(np.isfinite(cosines).all() and np.max(np.abs(cosines)) <= 1+1e-10, "invalid origin cosine")
    e.require(measured["energy_fraction"] is not None, "undefined projection fraction")
    return coefficients, coefficients/norm, cosines, norm, measured["energy_fraction"], graph, measured["native_digest"]


def task_observations(task):
    ordinal, texts, links = task
    used = sorted({i for x,y,_ in links for i in (x,y)})
    endpoints = {i: (m.close_round(texts[i]), None) for i in used}
    endpoints = {i:(obj, observation(obj,texts[i])) for i,(obj,_) in endpoints.items()}
    output, auxiliary, labels = [], [], []
    chain = sha256()
    pairs = {}
    for x,y,label in links:
        first, second = endpoints[x][1], endpoints[y][1]
        if (x,y) not in pairs:
            pairs[x,y] = observation(m.close_prefix([endpoints[x][0],m.SEPARATOR,endpoints[y][0]]), texts[x]+"\n"+texts[y])
        joint = pairs[x,y]
        output.append([[v[k] for v in (first,second,joint)] for k in range(3)])
        auxiliary.append([[v[k] for v in (first,second,joint)] for k in (3,4)])
        labels.append(label)
        chain.update(e.canonical([ordinal,x,y,label,*[[v[5],v[6]] for v in (first,second,joint)],
                                  np.asarray(output[-1]).tolist(),auxiliary[-1]]))
    return np.array(output),np.array(auxiliary),np.array(labels),len(used),chain.hexdigest()


def safe_ratio(numerator, denominator):
    numerator, denominator = np.asarray(numerator,float),np.asarray(denominator,float)
    return np.divide(numerator, denominator, out=np.full_like(numerator,np.nan), where=denominator!=0)


def axis_functions(triples):
    x,y,j = (triples[:,k,:] for k in range(3))
    delta = y-x
    return {"antecedent":x, "response":y, "signed_delta":delta,
            "absolute_delta":np.abs(delta), "bounded_relative_delta":safe_ratio(delta,np.abs(x)+np.abs(y)),
            "interaction_product":x*y, "joint":j, "joint_minus_mean":j-(x+y)/2}


def vector_functions(triples):
    x,y,j = (triples[:,k,:] for k in range(3))
    length = lambda z: np.linalg.norm(z,axis=1)
    delta=length(y-x)
    return {"l2_delta":delta, "dot":np.sum(x*y,axis=1),
            "relative_l2_delta":safe_ratio(delta,length(x)+length(y)), "joint_minus_mean_l2":length(j-(x+y)/2)}


def distribution(values):
    values=np.asarray(values,float)
    e.require(not np.isinf(values).any(),"infinite readout")
    valid=values[~np.isnan(values)]
    result={"n":len(values),"typed_absence":len(values)-len(valid),
            "negative":int(np.sum(valid<0)),"zero":int(np.sum(valid==0)),"positive":int(np.sum(valid>0)),
            "mean":None,"median":None,"population_sd":None,"quantiles":None}
    if len(valid):
        quantile=np.quantile(valid,QUANTILES)
        result.update(mean=float(np.mean(valid)),median=float(quantile[3]),
                      population_sd=float(np.std(valid)),quantiles=quantile.tolist())
    return result


def comparisons(values,labels):
    v=np.asarray(values,float)
    labels=np.asarray(labels,int)
    e.require(v.ndim==labels.ndim==1 and len(v)==len(labels) and set(labels)=={0,1},"invalid labelled score shape")
    p,n=v[labels==1],v[labels==0]
    ps,ns=distribution(p),distribution(n)
    p=p[~np.isnan(p)]
    n=np.sort(n[~np.isnan(n)])
    below=np.searchsorted(n,p,side="left")
    through=np.searchsorted(n,p,side="right")
    greater=int(below.sum());equal=int((through-below).sum());less=int((len(n)-through).sum())
    observed=len(p)*len(n)
    possible=ps["n"]*ns["n"]
    e.require(greater+equal+less==observed,"comparison census differs")
    gap=lambda key: ps[key]-ns[key] if ps[key] is not None and ns[key] is not None else None
    return {"positive_label":ps,"negative_label":ns,"positive_minus_negative_mean":gap("mean"),
            "positive_minus_negative_median":gap("median"),"all_pairs":possible,"observed_pairs":observed,
            "absent_pairs":possible-observed,"positive_greater":greater,"equal":equal,
            "positive_less_direction_violation":less,"strict_separation_failures":less+equal,
            "auc":(greater+0.5*equal)/observed if observed else None}


def sign_diagnostics(item, values, labels):
    p,n=values[labels==1],values[labels==0]
    item["zero_threshold_diagnostic"]={"positive_label_nonpositive":int(np.sum(p<=0)),
                                      "negative_label_positive":int(np.sum(n>0))}
    return item


def summarize(values, auxiliary, labels):
    e.require(values.shape==(len(labels),3,3,len(e.AXES)), "unexpected native coefficient matrix")
    reference={}
    for k,axis in enumerate(e.AXES):
        x,y=values[:,2,0,k],values[:,2,1,k]
        reference[axis]={"antecedent":comparisons(x,labels),"response":comparisons(y,labels),
                         "signed_delta":sign_diagnostics(comparisons(y-x,labels),y-x,labels)}
    groups={}
    for family_index,family in enumerate(("raw","norm_scaled")):
        matrix=values[:,family_index,:,:]
        scored={}
        for fn,features in axis_functions(matrix).items():
            scored[fn]={}
            for k,axis in enumerate(e.AXES):
                result=comparisons(features[:,k],labels)
                if fn=="signed_delta":
                    sign_diagnostics(result,features[:,k],labels)
                for baseline in ("response","signed_delta"):
                    baseline_auc=reference[axis][baseline]["auc"]
                    result["auc_minus_reference_"+baseline]=None if result["auc"] is None or baseline_auc is None else result["auc"]-baseline_auc
                scored[fn][axis]=result
        groups[family]={"axes":scored,"whole_vector_coordinate_functions":
                        {k:comparisons(v,labels) for k,v in vector_functions(matrix).items()}}
    extras={name:{role:comparisons(auxiliary[:,i,j],labels) for j,role in enumerate(("antecedent","response","joint"))}
            for i,name in enumerate(("native_recursive_norm","projected_energy_fraction"))}
    return {"coordinate_groups":groups,"reference_origin_cosine":reference,"native_auxiliary":extras}


def run_source(tasks, workers):
    if workers==1:
        scored=map(task_observations,tasks)
        return collect(scored)
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("fork")) as pool:
        return collect(pool.map(task_observations,tasks,chunksize=4))


def collect(scored):
    data=[];aux=[];labels=[];endpoint_count=0
    chain=sha256()
    for raw,extra,lab,n,receipt in scored:
        data.append(raw);aux.append(extra);labels.append(lab);endpoint_count+=n
        chain.update(bytes.fromhex(receipt))
    return np.concatenate(data),np.concatenate(aux),np.concatenate(labels),endpoint_count,chain.hexdigest()


def compare_prior(prior, summary):
    reference = summary["reference_origin_cosine"]["C"]
    for current, historical in (("response", "response_only"), ("signed_delta", "role_delta")):
        got = reference[current]["auc"]
        expected = prior["scores"][historical]["auc"]
        e.require(got is not None and abs(got - expected) < 1e-14, "historical reference AUC differs")
    return {"response_auc":reference["response"]["auc"],"role_delta_auc":reference["signed_delta"]["auc"],
            "historical_consistency":True}


def experiment(roots,workers):
    protocol=json.loads(PROTOCOL_PATH.read_bytes(),object_pairs_hook=c.unique_object)
    identity,matrix,tasks=identity_and_tasks(protocol,roots)
    observations={}
    for source_name in SOURCES:
        source_tasks, inventory=tasks[source_name]
        values,aux,labels,n,digest=run_source(source_tasks,workers)
        expected=protocol["scope"][source_name]
        e.require(int(labels.sum())==expected["positive_count"] and int(np.sum(labels==0))==expected["negative_count"],"eligible label census differs")
        if "eligible_endpoint_occurrences" in expected:
            e.require(n==expected["eligible_endpoint_occurrences"],"scored endpoint census differs")
        summary=summarize(values,aux,labels)
        reference=protocol["historical_reference"][source_name]
        prior=json.loads((HERE/reference["file"]).read_bytes())
        if reference["summary_key"]:
            prior=prior[reference["summary_key"]]
        replay_reference=compare_prior(prior,summary)
        observations[source_name]={"source_inventory":inventory,"positive":int(labels.sum()),"negative":int(np.sum(labels==0)),
                                  "tasks":len(source_tasks),"scored_endpoint_occurrences_by_task":n,
                                  "joint_pair_occurrences":len(labels),"aggregate_native_chain_sha256":digest,
                                  "reference_consistency":replay_reference,"descriptive":summary}
    result={"schema":"edcm.coefficient-functions-receipt/1","protocol_sha256":sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),
            "instrument_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),"producer_identity":identity,
            "basis":matrix,"axis_order":list(e.AXES),"quantiles":list(QUANTILES),
            "reference_sha256":protocol["reference_sha256"],"scope":protocol["scope"],
            "sources":observations,"standing":protocol["standing"],"hmmm":protocol["hmmm"],"canon_selection":None}
    return result|{"receipt_sha256":e.digest(result)}


def guard_output(output,roots):
    output=Path(output)
    e.require(not output.exists() and not output.is_symlink(),"output already exists")
    e.require(not any(output.resolve().is_relative_to(Path(p).resolve()) for key,p in roots.items() if key!="stac"),"output inside source checkout")
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--molweni-root",type=Path,required=True)
    parser.add_argument("--stac-archive",type=Path,required=True)
    parser.add_argument("--anli-root",type=Path,required=True)
    parser.add_argument("--workers",type=int,choices=(1,2,3),default=3)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output",type=Path)
    mode.add_argument("--verify",type=Path)
    args=parser.parse_args()
    roots={"molweni":args.molweni_root,"stac":args.stac_archive,"anli":args.anli_root}
    output=guard_output(args.output,roots) if args.output else None
    data=e.canonical(experiment(roots,args.workers))+b"\n"
    if output:
        guard_output(output,roots)
        with output.open("xb") as stream:
            stream.write(gzip.compress(data,mtime=0) if output.suffix==".gz" else data)
    else:
        stored=args.verify.read_bytes()
        e.require((gzip.decompress(stored) if args.verify.suffix==".gz" else stored)==data,"independent replay differs")


if __name__=="__main__":
    main()

# ratios: loc_comments=236:40 imports_exports=16:16 calls_definitions=122:16
