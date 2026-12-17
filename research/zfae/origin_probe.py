"""Run origin_probe.py questions-words.txt --workers 7 --rows results.jsonl.gz.

The workers get observed inputs only. See ORIGIN_PLAN.md for the frozen design.
"""
# === MODULE_BUILD ===
# id: zfae_origin_probe
# module_kind: experiment
# public_surface: run
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: zfae_origin_replay
#   given: pinned attention sources and every public and competing query
#   then: replay all modes blind, verify the original scores and bind every row
# === END CONTRACTS ===
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

import numpy as np
from english_gonol.lexical_grid import spelling

import competition
import echo
import echo_probe
import origin_echo


HERE = Path(__file__).resolve().parent
PUBLIC = HERE / 'receipts/joint-echo-v2.json'
COMPETING = HERE / 'receipts/competition-v2.json'


def _source(data):
    source = echo_probe._source()
    if source != json.loads(PUBLIC.read_bytes())['source']:
        raise ValueError('baseline dependencies differ from the joint experiment')
    if echo_probe._sha(data) != echo_probe.DATA:
        raise ValueError('analogy source drift')
    for module in (competition, echo, echo_probe, origin_echo):
        if Path(module.__file__).resolve().parent != HERE:
            raise ValueError('mixed Stack source directories')
    files = (Path(__file__), Path(origin_echo.__file__), Path(competition.__file__),
             HERE / 'ORIGIN_PLAN.md', PUBLIC, COMPETING)
    source['files'].update({p.name: echo_probe._sha(p) for p in files})
    return source


def _literal(a, b, c):
    # Independent scoring control, never passed to an inference worker.
    copies = {b[:i] + c + b[i+len(a):] for i in range(len(b)-len(a)+1)
              if b.startswith(a, i)}
    if len(copies) == 1:
        return 'closed', copies.pop()
    return ('ambiguous' if copies else 'absent'), None


def _public(inputs):
    a, b, c = map(spelling, inputs)
    results, details = origin_echo.evaluate(echo.retain((a, b)), c)
    answers = {k: echo_probe._resolve([value]) if status == 'closed' else (status, None)
               for k, (status, value) in results.items()}
    return answers, details


def _competition(inputs):
    pair = competition.pair
    memory = echo.retain((pair('of', 'or'), pair('of', 'it')),
                         (pair('am', 'or'), pair('am', 'be')))
    query = pair(*inputs)
    results, details = origin_echo.evaluate(memory, query)
    if len(details) != 2 or any(d['reason'] != 'closed' for d in details):
        raise ValueError('competition requires both closed proposals')
    # Verify the entire nested output, including the intact prefix.
    decode = {pair(inputs[0], suffix): suffix for suffix in ('it', 'be')}
    proposals = {branch.proposal for satellite in memory
                 for branch in echo._branch(*(p.interior for p in satellite.interior), query)
                 if branch.reason == 'closed'}
    if proposals != set(decode):
        raise ValueError('competition proposal set drift')
    answers = {k: (status, decode[value] if status == 'closed' else None)
               for k, (status, value) in results.items()}
    return answers, details


def _public_rows(raw):
    if sha256(raw).hexdigest() != echo_probe.DATA:
        raise ValueError('analogy source drift')
    for line in raw.decode('utf-8').splitlines():
        if line.startswith(': '):
            group = line[2:]
        else:
            a, b, c, target = line.split()
            yield group, (a, b, c), target


def _competitions():
    for first in competition.CLOCKWISE:
        for last, target in (('f', 'it'), ('m', 'be')):
            prefix = first + last
            group = 'seen' if prefix in ('of', 'am') else 'new'
            yield group, (prefix, 'or'), target


def _score(answer, gold):
    status, word = answer
    return ('correct' if word == gold else 'wrong') if status == 'closed' else status


def _sweep(pool, dataset, records, predict, stream, digest):
    counts = defaultdict(lambda: defaultdict(Counter))
    paired = defaultdict(Counter)
    required = {'baseline', 'origin_space', 'origin_only', 'space_only', 'neither',
                'geometry', 'local_only', 'without_local', 'without_inner',
                'without_center', 'without_siblings', *origin_echo.METRICS}
    modes = None
    eligible = novel = 0
    predictions = pool.map(predict, (inputs for _, inputs, _ in records), chunksize=16)
    for index, (record, result) in enumerate(zip(records, predictions, strict=True)):
        group, inputs, gold = record
        answers, details = result
        if modes is None:
            modes = set(answers)
        if (not required <= modes or modes != set(answers)
                or any(set(d['paths']) != modes for d in details)):
            raise ValueError('incomplete inference lanes')
        for d in details:
            if len(d['fields']) != 5 or any(len(field) != 13 for field in d['fields']):
                raise ValueError('missing chart or measurement')
        eligible += bool(details)
        if dataset == 'public':
            answers['literal'] = _literal(*inputs)
            novel += (answers['origin_space'] == ('closed', gold) and
                      answers['literal'] != ('closed', gold))
        baseline = answers['baseline']
        old = _score(baseline, gold)
        for mode, answer in answers.items():
            label = _score(answer, gold)
            for key in ('all', group):
                counts[key][mode][label] += 1
            diff = paired[mode]
            diff['changed'] += answer != baseline
            if mode != 'literal':
                diff['changed_paths'] += any(
                    d['paths'][mode] != d['paths']['baseline'] for d in details)
            if label != old:
                diff[old + '_to_' + label] += 1
        row = dict(dataset=dataset, index=index, group=group, inputs=inputs,
                   gold=gold, answers=answers, details=details)
        line = (json.dumps(row, sort_keys=True, allow_nan=False, separators=(',', ':')) + '\n').encode()
        digest.update(line)
        stream.write(line)
        if (index+1) % 2000 == 0 or index+1 == len(records):
            print(dataset, index+1, file=sys.stderr, flush=True)
    summary = dict(trials=len(records), eligible=eligible, counts=counts, paired=paired)
    if dataset == 'public':
        summary['correct_outside_literal'] = novel
    return summary


def _verify(public, competing):
    for group, ref in json.loads(PUBLIC.read_bytes())['counts'].items():
        actual = public['counts'][group]
        if actual['baseline'] != ref['joint'] or actual['literal'] != ref['literal']:
            raise ValueError(f'public baseline drift in {group}')
    for group, ref in json.loads(COMPETING.read_bytes())['counts'].items():
        expected = {k[5:]: v for k, v in ref.items() if k.startswith('cold_')}
        if competing['counts'][group]['baseline'] != expected:
            raise ValueError(f'competition baseline drift in {group}')


def run(data, workers, rows):
    source = _source(data)
    questions = list(_public_rows(data.read_bytes()))
    nested = list(_competitions())
    if len(questions) != 19544 or len(nested) != 470:
        raise ValueError('question count drift')
    digest = sha256()
    with ProcessPoolExecutor(workers) as pool, rows.open('xb') as file, gzip.GzipFile(
            filename='', mode='wb', fileobj=file, mtime=0) as stream:
        public = _sweep(pool, 'public', questions, _public, stream, digest)
        competing = _sweep(pool, 'competition', nested, _competition, stream, digest)
    if _source(data) != source:
        raise ValueError('inputs changed during replay')
    _verify(public, competing)
    return dict(source=source, runtime=dict(python=platform.python_version(), numpy=np.__version__),
                public=public, competition=competing, rows_sha256=digest.hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--rows', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.workers, args.rows), sort_keys=True, indent=2))
