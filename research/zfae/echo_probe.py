"""Replay every analogy. Usage from Stack is in ECHO.md. No external model."""
# === MODULE_BUILD ===
# id: zfae_echo_probe
# module_kind: experiment
# public_surface: evaluate, run
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: zfae_blind_query
#   given: frozen questions in file order
#   then: only the three observed operands enter inference, every row is scored
# === END CONTRACTS ===
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import subprocess
from pathlib import Path

from english_gonol.lexical_grid import spelling, surfaces
from english_gonol.unicode_construction import PROFILE
from ucns import attention, inter_scale, normal_grid, joint_attention, shape
from english_gonol import lexical_grid, unicode_construction, joint_inference
import echo

HERE = Path(__file__).resolve().parent
DATA = '8c29b3332afc46f3fb8be04cb5297bf96f39aa7131272dff57869b4485b22a36'


def _decode(frame):
    try:
        text = surfaces(frame)
    except ValueError:
        return None
    return text if spelling(text) == frame else None


def _resolve(frames):
    choices = set(frames)
    if len(choices) != 1:
        return ('ambiguous' if choices else 'absent', None)
    word = _decode(choices.pop())
    return ('nonlexical', None) if word is None else ('closed', word)


def evaluate(observed):
    """Return predictions before the scorer receives them. No labels or gold."""
    a, b, c = map(spelling, observed)
    event = echo.infer(echo.retain((a, b)), c)
    joint = _resolve([event.output]) if event.output else (event.status, None)
    proposals = [p for p in event.branches if p.proposal is not None]
    admitted = [p for p in proposals if p.reason in ('closed', 'embedded')]
    controls = {m: _resolve(p.proposal for p in admitted if p.mask(m))
                for m in ('local_only', 'without_local', 'without_inner',
                          'without_center', 'without_siblings')}
    controls['ungated'] = _resolve(p.proposal for p in admitted)
    controls['planar'] = _resolve(p.proposal for p in proposals)
    # Independent spelling control. No part of this calculation enters echo.
    x, y, z = observed
    literal = {y[:i] + z + y[i+len(x):] for i in range(len(y)-len(x)+1)
               if y.startswith(x, i)}
    copy = ('closed', literal.pop()) if len(literal) == 1 else (
        'ambiguous' if literal else 'absent', None)
    return (dict(joint=joint, literal=copy, **controls),
            [p.reason for p in event.branches],
            [(p.mask(), p.mask('local_only'), p.mask('without_local')) for p in admitted])


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _source():
    manifest = json.loads((HERE.parents[1] / 'stack-manifest.json').read_text())
    pins = {p['participant_id']: p['commit'] for p in manifest['research_participants']
            if p['workspace'] == 'research/zfae/' and p['participant_id'].endswith('-attention')}
    for dep, root in [('ucns', Path(attention.__file__).resolve().parents[2]),
                      ('uchc', Path(lexical_grid.__file__).resolve().parents[3])]:
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
        if head != pins[dep + '-attention'] or subprocess.check_output(
                ['git', 'status', '--porcelain'], cwd=root):
            raise ValueError(f'{dep} must be a clean checkout at the research pin')
    modules = (echo, attention, inter_scale, normal_grid, lexical_grid, unicode_construction,
               joint_inference, joint_attention, shape)
    for peers in ((attention, inter_scale, normal_grid, joint_attention, shape),
                  (lexical_grid, unicode_construction, joint_inference)):
        if len({Path(m.__file__).resolve().parent for m in peers}) != 1:
            raise ValueError('mixed producer modules')
    return dict(pins=pins, profile=PROFILE, data_sha256=DATA,
                files={**{m.__name__: _sha(m.__file__) for m in modules},
                       'probe': _sha(__file__), 'plan': _sha(HERE / 'JOINT_PLAN.md')})


def run(data, workers, log):
    raw = data.read_bytes()
    if sha256(raw).hexdigest() != DATA:
        raise ValueError('analogy source drift')
    records = []
    for line in raw.decode('utf-8').splitlines():
        if line.startswith(': '):
            group = line[2:]
        else:
            a, b, c, d = line.split()
            records.append((group, (a, b, c), d))
    if len(records) != 19544:
        raise ValueError('question count drift')
    counts = defaultdict(lambda: defaultdict(Counter))
    reasons = Counter()
    source = _source()
    positive = changed = novel = split = 0
    digest = sha256()
    with ProcessPoolExecutor(workers) as pool:
        rows = pool.map(evaluate, (obs for _, obs, _ in records), chunksize=32)
        for idx, ((group, obs, gold), (answers, why, hit)) in enumerate(zip(records, rows, strict=True)):
            reasons.update(why)
            positive += any(both for both, _, _ in hit)
            split += any(local and outer and not both for both, local, outer in hit)
            changed += answers['joint'] != answers['local_only']
            novel += answers['joint'] == ('closed', gold) and gold not in obs
            for mode, (status, word) in answers.items():
                outcome = ('correct' if word == gold else 'wrong') if status == 'closed' else status
                for subset in ('all', group):
                    counts[subset][mode][outcome] += 1
            row = json.dumps([idx, answers, why, hit], sort_keys=True) + '\n'
            digest.update(row.encode())
            if log:
                log.write(row)
    return dict(source=source, trials=len(records), counts=counts, branches=reasons,
                positive_paths=positive, changed_from_local=changed, disjoint_masks=split,
                correct_outside_inputs=novel, rows_sha256=digest.hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--rows', type=Path)
    args = parser.parse_args()
    if args.rows:
        with args.rows.open('x', encoding='utf-8') as stream:
            result = run(args.data, args.workers, stream)
    else:
        result = run(args.data, args.workers, None)
    print(json.dumps(result, sort_keys=True, indent=2))
