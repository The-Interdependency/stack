"""Two simultaneous transitions. Replay with python research/zfae/competition.py."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from english_gonol.lexical_grid import spelling
from english_gonol.unicode_construction import CLOCKWISE
from ucns.normal_grid import sequence
from echo import infer, retain
from echo_probe import _source


def pair(x, y):
    return sequence((spelling(x), spelling(y)))


def run():
    source = _source()
    source['competition'] = sha256(Path(__file__).read_bytes()).hexdigest()
    del source['data_sha256']
    states = ((pair('of', 'or'), pair('of', 'it')),
              (pair('am', 'or'), pair('am', 'be')))
    memory = retain(*states)
    rows = []
    counts = {k: Counter() for k in ('seen', 'new')}
    for char in CLOCKWISE:
        for end, answer in (('f', 'it'), ('m', 'be')):
            prefix = char + end
            x = pair(prefix, 'or')
            e = infer(memory, x)
            group = 'seen' if any(x == a for a, _ in states) else 'new'
            gold = pair(prefix, answer)
            options = {p.proposal for p in e.branches if p.reason == 'closed'}
            if options != {pair(prefix, 'it'), pair(prefix, 'be')}:
                raise ValueError('competition requires both proposals')
            row = [prefix, group]
            for mode in ('cold', 'local_only', 'without_local'):
                active = {p.proposal for p in e.branches if p.mask(mode)}
                out = next(iter(active)) if len(active) == 1 else None
                if mode == 'cold' and out != e.output:
                    raise ValueError('joint readout differs')
                outcome = ('absent' if not active else 'ambiguous' if len(active) > 1 else
                           'correct' if out == gold else 'wrong')
                counts[group][mode + '_' + outcome] += 1
                row.append([outcome, *[p.mask(mode) for p in e.branches]])
            rows.append(row)
    return dict(source=source, trials=len(rows), counts=counts,
                rows_sha256=sha256(json.dumps(rows).encode()).hexdigest()), rows


if __name__ == '__main__':
    import sys
    summary, rows = run()
    if len(sys.argv) == 2:
        with Path(sys.argv[1]).open('x', encoding='utf-8') as f:
            for row in rows:
                f.write(json.dumps(row) + '\n')
    print(json.dumps(summary, indent=2, sort_keys=True))
