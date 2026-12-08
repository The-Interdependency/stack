# ratios: loc_comments=234:43 imports_exports=19:9 calls_definitions=128:11
"""Fixed external SwDA sequential role contrast, aggregate-only.

Run from Stack: python -m research.edcm.swda_role --source-root /path/swda --output /tmp/swda.json --workers 4
Independent replay: replace --output with --verify. No source data redistribution.
"""
# === MODULE_BUILD ===
# id: stack_edcm_swda_role
#   module_name: swda_role
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: external source-native R/I role-local cosine comparison with fixed uncertainty
#   public_surface: CLI aggregate-only generation and replay
#   internal_surface: exact archive census, bounded endpoint scoring, dialogue-cluster analysis
#   auth_boundary: none
#   storage_boundary: source checkout read-only; explicit aggregate output
#   network_boundary: none
#   user_data_boundary: no corpus text, participant metadata, or row-level predictions in outputs
#   admin_only: false
#   tests: research/edcm/tests/test_swda_role.py
#   rollout: explicitly invoked Stack-local candidate
#   rollback: retire this runner without erasing sealed evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: swda_exact_source
#   given: exact source revision and distribution hashes
#   then: every dialogue, row, tag and eligible or excluded occurrence reconciles before scoring
#   class: provenance
# id: swda_source_readonly
#   given: explicit output path
#   then: source-contained paths and all existing output files refuse before measurement
#   class: containment
# id: swda_role_isolation
#   given: exact preceding/current different-caller text fields
#   then: native response/antecedent comparison uses only those fields; reversed roles negate the delta
#   class: correctness
# id: swda_cluster_analysis
#   given: labelled edges with tied scores and complete dialogue memberships
#   then: the weighted AUC honors ties and resamples full clusters; each primary interval implements the fixed familywise rule
#   class: correctness
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import sha256
import io
import json
import math
import multiprocessing as mp
from pathlib import Path
import re
import subprocess
import zipfile

import numpy as np
from edcm.measurement.metrics.compute import _compute_I, _compute_R
from research.edcm import epicycle_projection as e
from research.edcm import multiwoz_projection as m
from research.edcm.molweni_correction import auc, require, unique_object

PROTOCOL_PATH = Path(__file__).with_name("SWDA_ROLE_PROTOCOL.json")
PATTERN = re.compile(r"swda/sw[0-9]+utt/sw_[0-9]+_[0-9]+[.]utt[.]csv")
FIELDS = ('swda_filename','ptb_basename','conversation_no','transcript_index','act_tag','caller','utterance_index','subutterance_index','text','pos','trees','ptb_treenumbers')
AXES = ('R', 'I')
TARGETS = {'R': {'ar': 1, 'aa': 0}, 'I': {'br': 1, 'bk': 0}}
SCORES = ('role_delta','response_only','antecedent_only','reversed_roles','maintained_response_proxy','length_response')
MARKERS = (_compute_R, _compute_I)


def eligible(rows):
    require(type(rows) is list and bool(rows), 'empty dialogue')
    require(all(
        tuple(row.keys()) == FIELDS
        and all(type(v) is str or (k in ('trees','ptb_treenumbers') and v is None)
                for k,v in row.items()) for row in rows), 'invalid row schema')
    require(len({row['conversation_no'] for row in rows}) == 1, 'mixed conversations')
    order = [int(row['transcript_index']) for row in rows]
    require(order == list(range(order[0], order[0] + len(rows))), 'noncontiguous transcript order')
    require(all(row['caller'] in ('A','B') and row['act_tag'] for row in rows), 'invalid caller or act tag')
    out = {axis: [] for axis in AXES}
    inventories = {axis: Counter() for axis in AXES}
    exclusions = {axis: Counter() for axis in AXES}
    labels = Counter()
    callers = Counter()
    for i, y in enumerate(rows):
        y['text'].encode('utf-8', errors='strict')
        labels[y['act_tag']] += 1
        callers[y['caller']] += 1
        for axis in AXES:
            tag = y['act_tag']
            if tag not in TARGETS[axis]:
                continue
            inventories[axis][tag] += 1
            if i == 0:
                exclusions[axis]['first'] += 1
            elif y['caller'] == rows[i-1]['caller']:
                exclusions[axis]['same_speaker'] += 1
            elif not y['text'] or not rows[i-1]['text']:
                exclusions[axis]['empty'] += 1
            else:
                out[axis].append((i-1,i,TARGETS[axis][tag]))
    return out, inventories, exclusions, labels, callers


def source_dialogues(source_root, protocol):
    root = Path(source_root)
    source = protocol['source']
    actual_commit = subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'], text=True).strip()
    require(actual_commit == source['commit'], 'source commit mismatch')
    payloads = {}
    for file, expected in source['files'].items():
        data = (root/file).read_bytes()
        require(sha256(data).hexdigest() == expected, 'source hash mismatch: '+file)
        payloads[file] = data
    tasks, labels, callers, conversations = [], Counter(), Counter(), set()
    missing_optional = Counter()
    inventory = {axis: {'label_inventory':Counter(),'excluded':Counter(),'eligible':Counter(),'clusters':0,'endpoint_occurrences':0} for axis in AXES}
    with zipfile.ZipFile(io.BytesIO(payloads['swda.zip'])) as archive:
        names = sorted(n for n in archive.namelist() if PATTERN.fullmatch(n))
        require(len(names) == len(set(names)) == source['expected_dialogues'], 'dialogue census mismatch')
        for ordinal, name in enumerate(names):
            with io.TextIOWrapper(archive.open(name), encoding='utf-8', newline='') as stream:
                reader = csv.DictReader(stream, strict=True)
                require(tuple(reader.fieldnames or ()) == FIELDS, 'source CSV header mismatch')
                rows = list(reader)
            selected, counts, excluded, label_counts, caller_counts = eligible(rows)
            missing_optional.update(k for row in rows for k in ('trees','ptb_treenumbers') if row[k] is None)
            conversation = rows[0]['conversation_no']
            require(conversation not in conversations, 'duplicate conversation identity')
            conversations.add(conversation)
            labels.update(label_counts)
            callers.update(caller_counts)
            for axis in AXES:
                target = inventory[axis]
                target['label_inventory'].update(counts[axis])
                target['excluded'].update(excluded[axis])
                by_label = {v:k for k,v in TARGETS[axis].items()}
                target['eligible'].update(by_label[label] for _,_,label in selected[axis])
                if selected[axis]:
                    target['clusters'] += 1
                    target['endpoint_occurrences'] += len({j for x,y,_ in selected[axis] for j in (x,y)})
            if any(selected.values()):
                tasks.append((ordinal, tuple(row['text'] for row in rows), selected))
    require(sum(labels.values()) == source['expected_rows'] and dict(callers) == source['expected_callers'], 'row/caller census mismatch')
    require(dict(missing_optional) == source['expected_missing_optional'], 'missing optional parse fields differ')
    for axis in AXES:
        current, frozen = inventory[axis], protocol['candidate_tests'][axis]
        for key, val in current.items():
            require(val == frozen[key], 'eligibility mismatch: '+axis+'/'+key)
        require(sum(current['eligible'].values())+sum(current['excluded'].values()) == sum(current['label_inventory'].values()), 'target accounting mismatch')
    return tasks, {'dialogues':len(conversations),'rows':sum(labels.values()),'labels':dict(labels),'callers':dict(callers),'missing_optional_parse_fields':dict(missing_optional),'contrasts':inventory}


def native_endpoint(text):
    root, digest = m.replay(m.close_round(text), text)
    cache = m.DisplayCache()
    coords, support = cache.addressed(root)
    norm = math.sqrt(cache.norm_squared(root))
    require(norm > 0 and support > 0, 'undefined native endpoint')
    cosines = tuple(float(coords @ m.BASIS[:,e.AXES.index(axis)]/norm) for axis in AXES)
    require(all(math.isfinite(v) and abs(v) <= 1+1e-10 for v in cosines), 'invalid cosine')
    markers = tuple(fn(text,m.CANON) for fn in MARKERS)
    return cosines, markers, len(text), digest


def score_pair(x, y, axis):
    i = AXES.index(axis)
    delta = y[0][i] - x[0][i]
    return delta, y[0][i], x[0][i], -delta, y[1][i], y[2]


def score_dialogue(task):
    ordinal, texts, selected = task
    used = sorted({j for rows in selected.values() for x,y,_ in rows for j in (x,y)})
    endpoints = {i:native_endpoint(texts[i]) for i in used}
    return ordinal, {
        axis:[(x,y,label,score_pair(endpoints[x],endpoints[y],axis),endpoints[x][3],endpoints[y][3]) for x,y,label in selected[axis]]
        for axis in AXES
    }, len(used)


def summary(values, labels, clusters, seed, repetitions=2000):
    values, labels, clusters = np.array(values), np.array(labels), np.array(clusters)
    require(len(values) == len(labels) == len(clusters) and bool(len(labels)), 'malformed scores')
    require(np.all(np.isfinite(values)) and set(labels) == {0,1}, 'incomplete classes')
    n = len(np.unique(clusters))
    require(set(clusters) == set(range(n)), 'noncontiguous cluster ordinals')
    # Freeze tied-score bins once; each bootstrap weights entire dialogue clusters.
    indices = [np.unique(col, return_inverse=True)[1] for col in values.T]
    def row_auc(weights):
        row = []
        for bins in indices:
            pos = np.bincount(bins,weights=weights*labels)
            neg = np.bincount(bins,weights=weights*(1-labels))
            if not pos.sum() or not neg.sum():
                return None
            row.append(float(pos @ (np.cumsum(neg)-0.5*neg)/(pos.sum()*neg.sum())))
        return row
    point = row_auc(np.ones(len(labels), dtype=np.int64))
    require(point is not None, 'undefined point AUC')
    require(all(abs(auc(values[:,i],labels)-v)<1e-12 for i,v in enumerate(point)), 'AUC cross-check differs')
    rng = np.random.default_rng(seed)
    samples, undefined = [], 0
    for _ in range(repetitions):
        weights = np.bincount(rng.integers(0,n,size=n),minlength=n)[clusters]
        row = row_auc(weights)
        if row is None:
            undefined += 1
        else:
            samples.append(row)
    require(bool(samples), 'all resamples undefined')
    samples = np.array(samples)
    intervals = np.quantile(samples,[.025,.975],axis=0)
    primary = np.quantile(samples[:,0],[.0125,.9875]).tolist()
    incremental = np.quantile(samples[:,0]-samples[:,1],[.025,.975]).tolist()
    standing = 'SURVIVED_LOCALLY' if primary[0]>.5 else 'FALSIFIED_DIRECTION' if primary[1]<.5 else 'UNRESOLVED'
    return {'positive':int(labels.sum()),'negative':int(len(labels)-labels.sum()),'clusters':n,
            'scores':{name:{'auc':v,'descriptive_interval_95':intervals[:,i].tolist()} for i,(name,v) in enumerate(zip(SCORES,point))},
            'primary_bonferroni_interval_97_5':primary,'primary_standing':standing,
            'paired_auc_role_delta_minus_response_only':{'difference':point[0]-point[1],'descriptive_interval_95':incremental},
            'bootstrap_defined':len(samples),'bootstrap_undefined':undefined}


def experiment(source_root, workers):
    protocol = json.loads(PROTOCOL_PATH.read_bytes(), object_pairs_hook=unique_object)
    tasks, inventory = source_dialogues(source_root, protocol)
    identity,_ = m.initialize()
    require(identity['work_graph_sha256'] == protocol['producer_work_graph_sha256'],'producer graph mismatch')
    aggregate = {axis:{'values':[],'labels':[],'clusters':[],'chain':sha256(),'nclusters':0} for axis in AXES}
    used = 0
    def consume(results):
        nonlocal used
        for ordinal, selected, n in results:
            used += n
            for axis in AXES:
                rows, dest = selected[axis], aggregate[axis]
                if not rows:
                    continue
                cluster = dest['nclusters']
                dest['nclusters'] += 1
                for x,y,label,score,xdig,ydig in rows:
                    dest['values'].append(score)
                    dest['labels'].append(label)
                    dest['clusters'].append(cluster)
                    dest['chain'].update(e.canonical([ordinal,x,y,label,score,xdig,ydig]))
    if workers == 1:
        consume(map(score_dialogue,tasks))
    else:
        # Linux fork inherits exact initialized, read-only producer objects;
        # ordered map makes evidence chain independent of scheduling.
        with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
            consume(pool.map(score_dialogue,tasks,chunksize=4))
    comparison = {}
    for axis in AXES:
        dest, spec = aggregate[axis], protocol['candidate_tests'][axis]
        result = summary(dest['values'],dest['labels'],dest['clusters'],spec['seed'])
        require(result['positive']==spec['eligible'][spec['positive']] and result['negative']==spec['eligible'][spec['negative']] and result['clusters']==spec['clusters'],'scored census mismatch')
        result['edge_chain_sha256'] = dest['chain'].hexdigest()
        comparison[axis] = result
    report = {'schema':'edcm.swda-role-window-report/1','protocol_sha256':sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),
        'instrument_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),
        'native_evaluator_sha256':sha256(Path(m.__file__).read_bytes()).hexdigest(),
        'statistics_reference_sha256':sha256(Path(__file__).with_name('molweni_correction.py').read_bytes()).hexdigest(),
        'source':protocol['source'],'producer_identity':identity,'source_inventory':inventory,
        'scored_union_endpoint_occurrences':used,'comparison':comparison,'hmmm':protocol['hmmm']}
    report['receipt_sha256'] = e.digest(report)
    return report


def validate_output_path(source_root, output):
    """Refuse source-contained paths and any pre-existing destination."""
    source = Path(source_root).resolve(strict=True)
    destination = Path(output)
    resolved = destination.resolve()
    require(not resolved.is_relative_to(source), 'output must remain outside source checkout')
    require(not destination.exists() and not destination.is_symlink(), 'output already exists')
    require(resolved.parent.is_dir(), 'output directory does not exist')
    return destination


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--workers',type=int,choices=range(1,9),default=1)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output',type=Path)
    mode.add_argument('--verify',type=Path)
    args=parser.parse_args()
    out = validate_output_path(args.source_root, args.output) if args.output is not None else None
    raw=e.canonical(experiment(args.source_root,args.workers))+b'\n'
    if out is not None:
        with out.open('xb') as stream:
            stream.write(raw)
    else:
        require(args.verify.read_bytes()==raw,'independent report replay differs')

if __name__=='__main__':
    main()
# ratios: loc_comments=234:43 imports_exports=19:9 calls_definitions=128:11
