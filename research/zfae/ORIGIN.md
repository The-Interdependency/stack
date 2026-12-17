# ZFAE • Local origin and SPACE in recursive attention

Stack experiment 3 keeps the directed proposals from [joint echo](ECHO.md).
It changes how attention admits an answer. The original experiment remains
replayable. This is a research option. It failed the improvement criterion.

## Try two questions

Use the Python path from the replay below. Only native ordered UCNS frames
enter the operator. Literal spaces remain part of the original input.

```python
from english_gonol.lexical_grid import spelling as w
from echo import retain
from origin_echo import infer, evaluate

memory = retain((w("work"), w("works")))
result = infer(memory, w("say"))
assert result.output == w("says")
outcomes, branches = evaluate(memory, w("say"))
assert outcomes["origin_space"][1] == result.output
assert branches[0]["paths"]["origin_space"] == 8  # final s, not initial s

state = retain((w("dog"), w("dogs")))
assert infer(state, w("banana")).output is None
first = infer(state, w("cat"))
assert first.output == w("cats")
assert infer(first.state, w("banana")).output == w("bananas")
```

The second example illustrates feedback. It was selected after trying several
words. Neither example establishes accuracy on unseen data. An absent or
ambiguous decision preserves memory. A unique answer appends the original
input and proposal once, with no synthetic boundary in the stored episode.
For text, check the round trip and language validity before adopting a result.

## What participates

The boundary belongs to the attention chart, leaving lexical identity and
proposal generation unchanged. Each ordered measurement starts at Cartesian
zero, then one local SPACE at UCHC bearing zero, then the original constituents.
A measured child is rebuilt before placement in its parent. In “cat”, SPACE
has radius 1/16, followed by 1/8, 1/4 and 1/2. The first letter now contributes
a normal coordinate. The two unsigned dihedrals are approximately 93.52° and
130.55°. A real leading space would add another occurrence. Even a repeated
space with an undefined angle retains its slot.

Origin is a point for the walk and cloud. A direction or slope at zero is
undefined. Angular order and sectors use the positive-radius tips. Each
window and whole has its own local boundary. Overlays compare complete
charts. The unordered receiving star has its framed center and a local
SPACE satellite alongside the framed proposal contour and intact history.
No order is imposed on siblings. UCHC supplies the spelling geometry and
SPACE. Stack calls the pinned UCNS shape routines and native half-disk
fields. No relation label, answer bank, extra corpus exposure, similarity
ranking or learned model enters inference.

[The frozen rule](ORIGIN_PLAN.md) specifies all twelve measurements. Each
travels up the tree through squared radial scaling. An original occurrence
must survive the two local checks, window, whole and surround in the geometry
lane and all twelve augmented lanes. There are 65 tests per occurrence.
The output is the entire surviving proposal. Relative to the earlier
window-only and whole-only measurement trial, the new local and star terms
also change the experiment. Compare the four matched boundary variants
below to isolate boundary placement.

## Observations

| Public analogies | Correct | Wrong | Absent |
|---|---:|---:|---:|
| Original joint echo | 1,436 | 852 | 17,256 |
| Twelve measures, neither boundary added | 974 | 520 | 18,050 |
| Twelve, origin only | 979 | 514 | 18,051 |
| Twelve, SPACE only | 1,005 | 560 | 17,979 |
| Twelve, origin and SPACE | 1,141 | 658 | 17,745 |
| Both boundaries, geometry alone | 1,418 | 844 | 17,282 |
| Both, twist lane alone | 1,447 | 824 | 17,273 |
| Both, local intersection alone | 3,714 | 2,429 | 13,401 |
| Independent literal control | 4,593 | 2,978 | 11,973 |

**Survived on this replay.** Of 19,544 questions, 7,697 had an eligible
proposal. Relative to the twelve-measure rule with neither boundary, both
boundaries changed 369 decisions. The full rule differed from origin alone
on 358, SPACE alone on 256, and framed geometry alone on 463. For “work →
works” applied to “say”, only the joint boundary condition among the four
admits “says”. The original also abstains.

**Falsified on this replay.** Compared with original joint echo, 571 decisions
changed. The new condition returned 22 previously absent correct answers
and 19 new errors. It withheld 317 previously correct answers and 213 errors.
All 1,141 correct answers also followed from literal substitution. Requiring
agreement reduced correct answers and errors. The twist lane alone gave
11 more correct and 28 fewer errors than the original. This observation is
exploratory across multiple conditions on a known dataset.

The 470 two-branch competitions kept both proposals eligible. The original
and full rules gave identical final answers. Among 468 new questions,
25 were correct, 25 wrong, 408 absent and 10 ambiguous. Both seen questions
were absent. Retaining only one boundary changed outcomes even here.

## Replay and inspect

Use Python 3.12 with NumPy (run here with 2.3.5) and clean sibling checkouts
of [UCNS](https://github.com/The-Interdependency/ucns/tree/0a7a1134258eaacc70290b3f94545074dfeea502)
and [UCHC](https://github.com/The-Interdependency/uchc/tree/c8de816ddf3f9815b517080ea503454ed9e30e9f)
at the Stack attention pins. Put the [public questions](https://github.com/tmikolov/word2vec/blob/20c129af10659f7c50e86e3be406df663beff438/questions-words.txt)
beside Stack. The file's delimiters separate the four benchmark columns.
Only A, B and C are supplied to the predictor. Each measurement chart constructs
its local SPACE independently of file formatting. The fourth column and the
literal control are used exclusively in scoring. From the Stack root run

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$PWD/research/zfae:$PWD/../ucns/src:$PWD/../uchc/human/english:$PWD/../uchc/shared"
python -m unittest discover -s research/zfae/tests -v
out=$(mktemp -d)
python research/zfae/origin_probe.py ../questions-words.txt --workers 7 \
  --rows "$out/rows.jsonl.gz" > "$out/summary.json"
gzip -dc "$out/rows.jsonl.gz" | sha256sum
python - "$out/summary.json" <<'PY'
import json, sys
from pathlib import Path
saved = json.loads(Path('research/zfae/receipts/origin-space-v3.json').read_bytes())
actual = json.loads(Path(sys.argv[1]).read_bytes())
print('Recorded and replayed runtime', saved.pop('runtime'), actual.pop('runtime'))
assert saved == actual
PY
```

The [summary](receipts/origin-space-v3.json) includes source identities and
the digest of all uncompressed rows in order. Each row records original
operands, expected answer, predictions and branch masks. Bit zero denotes
the first original occurrence. The five lists in fields are inner, overlay,
window, whole and surround. Each starts with geometry followed by METRICS
in source order. Compare the first differing row on drift. The measurements
use floating coordinates before exact rational sign tests. Near-degenerate
angles and simplex contents can vary across numerical environments.

**hmmm** — The common scale factor and unanimous intersection remain assumed.
An independent test could fix the twist rule before scoring new competing
transformations with longer inputs. The present task does not establish
semantic discovery, a production language model or a PTCNA replacement.
