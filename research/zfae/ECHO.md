# ZFAE joint geometric echo

**Stack research result.** The operator constructed unseen frames, abstained
when distinct proposals survived and used a prior output in a later event.
The proposed advantage over literal substitution failed on the public word
analogies. No learned inference, semantic equivalence, conscious event or
PTCNA replacement follows.

## Use the operator

Run with the source paths below. Inputs are ordered UCNS sequences. The
state is a simultaneous star of ordered transitions.

```python
from english_gonol.lexical_grid import spelling as w, surfaces
from echo import retain, infer

state = retain((w("dog"), w("dogs")))
first = infer(state, w("cat"))
assert first.output == w("cats")
assert infer(state, w("hat")).output is None
second = infer(first.state, w("hat"))
assert surfaces(second.output) == "hats"
```

Read `event.status` before using the result. Absent and ambiguous events
preserve state. `event.field` retains the complete centered input, including
duplicate episodes. Each branch carries its proposal or refusal, geometric
trace and UCHC masks. A proposal can fail admission. For language use,
verify the inverse and spelling round trip before adopting a new state.
The geometry may generate nonlexical turns. Even a valid spelling can be
wrong. Feeding the first result back as the next input yields `catss`.

## What performs the inference

Stack chooses the following testable placement and propagation law.
UCNS constructs the frames and their comparisons. UCHC supplies the English
235-bearing profile, Unicode fallback and joint evaluator.

1. Center retained transitions on the present C. For each A to B, construct
   proposals without the answer, its coordinates, a candidate list or a
   relation label. Every branch reads the same pre-event state.
2. For matching ordered shapes, UCNS measures B relative to A. Transfer the
   terminal rotation to C. At each radius use the transported offset of the
   joint relative to its enclosing orientation. With exit E, propose heading
   `(E + offset(C) + offset(B) - offset(A)) mod 1`. The increment becomes
   the next child's exit. Close the sequence and compare the B/A and D/C
   comparison gonols. Require the full directed turn and signed normal
   displacement at every radial path. The planar offset alone reduces to
   joint minus exit and cannot establish inter-scale influence.
3. For a wider B, reclose every consecutive span of A's arity from its
   transported rays. Require UCNS contact at every radius including intact
   interiors. Place C at each complete coincidence and reclose the whole.
   This construction is equivalent to substring substitution on plain
   spelling frames. There is no shrinking rule or arbitrary alignment.
4. Present D inside the ordered contour A,B,D,C. The local comparison
   nests B and C opposite D. The window is B,D,C. The whole is A,B,D,C.
   The outer star is centered on C and retains every previous episode.
   UCHC calls UCNS `Surround.trace` on this one placement. One and the same
   constituent bit must survive the local comparison, window, whole and
   surround. Separate nonempty masks do not suffice. The cold lane adds
   no external corpus counts. Multiplicity comes from actual occurrences.
5. Exactly one distinct surviving gonol appends C to D as a new transition.
   Repeated occurrences remain in state. No frequency vote, lookup,
   semantic comparator, learned weights, external similarity, or text
   matching supplies the decision. The separate literal control and answer
   scoring run outside the operator.

The direction A to B is supplied by the question. The contour, support
rules and exact readout are hypotheses. Discovering a relation from
unstructured observations is outside this experiment. The PTCNA neural
audit and the published UCHC input lock remain unchanged.

## Measurements

All 19,544 rows of [questions-words.txt](https://github.com/tmikolov/word2vec/blob/20c129af10659f7c50e86e3be406df663beff438/questions-words.txt)
were scored case-sensitively. Only questions were used from that repository.
No pretrained vectors entered the run.

| Mode | Correct | Wrong | Absent |
| --- | ---: | ---: | ---: |
| Joint | 1,436 | 852 | 17,256 |
| Local only | 4,291 | 2,898 | 12,355 |
| Enclosing only | 2,269 | 1,455 | 15,820 |
| Without inner comparison | 1,702 | 965 | 16,877 |
| Without center | 1,290 | 623 | 17,631 |
| Without siblings | 1,225 | 691 | 17,628 |
| Before attention | 4,593 | 3,104 | 11,847 |
| Literal substitution | 4,593 | 2,978 | 11,973 |

**SURVIVED for these cases.** Enclosing attention changed 4,901 local-only
decisions. In 1,252 cases the local and enclosing masks were both positive
but disjoint. For Cairo, Egypt and Hanoi those masks were 17 and 6.
Their intersection was zero. The operator abstained.

**FALSIFIED for this benchmark.** Joint attention removed 2,855 correct and
2,046 wrong local answers. All 1,436 correct outputs were also literal
successes. Wider embeddings supplied those successes and 818 errors.
Equal-shape displacement supplied 34 errors and zero correct answers.
There were zero correct answers across capitals, cities, currencies and
family questions. Neither ambiguity nor nonlexical output occurred here.

**Competing transitions.** On 468 new nested inputs, two distinct proposals
were available before attention. The operator returned 25 correct, 25 wrong,
10 ambiguous and 408 absent. Both seen inputs yielded no answer. The two
partial controls and the ordered row digest are in the
[competition results](receipts/competition-v2.json). This directed probe
refutes universal recovery. It does not estimate natural-language accuracy.

The [first plan](ECHO_PLAN.md) tested exact point landings. Those changed
zero predictions. See the [first results](receipts/point-landing-v1.json)
and the [original code](https://github.com/The-Interdependency/stack/tree/c1d3dbc87369ff6ffd5098a3296fa05b39e7092c/research/zfae).
The [second plan](JOINT_PLAN.md) switches to same-ray attention after that
failure. It reuses the public data. [Full group results](receipts/joint-echo-v2.json)
record all controls and a digest of the ordered trial log.

## Reproduce from Stack

Use Python 3.12 with NumPy 2.2.6. Check out clean sibling repositories
at these research commits. The release and canonical library pins are separate.

```sh
git -C ../ucns checkout --detach 0a7a1134258eaacc70290b3f94545074dfeea502
git -C ../uchc checkout --detach c8de816ddf3f9815b517080ea503454ed9e30e9f
git -C ../word2vec checkout --detach 20c129af10659f7c50e86e3be406df663beff438
export PYTHONPATH="$PWD/research/zfae:$PWD/../ucns/src:$PWD/../uchc/human/english:$PWD/../uchc/shared"
export OPENBLAS_NUM_THREADS=1
python tools/check_stack_consistency.py
python -W error::ResourceWarning -m unittest discover -s research/zfae/tests -v
out=$(mktemp -d)
python research/zfae/echo_probe.py ../word2vec/questions-words.txt --workers 5 \
  --rows "$out/words.jsonl" > "$out/words.json"
python research/zfae/competition.py "$out/nested.jsonl" > "$out/nested.json"
cmp "$out/words.json" research/zfae/receipts/joint-echo-v2.json
cmp "$out/nested.json" research/zfae/receipts/competition-v2.json
```

Each word log row records the zero-based question index, outputs by mode,
proposal reasons and masks in joint, local, enclosing order. Each nested log
row records the prefix, split and each mode's outcome with its two masks.
The comparison code checks source and data identity. These checks support
replay. They cannot decide inference.

## hmmm

The first unsupported assumption is that preservation of one ray through
this contour identifies the intended transformation. The missing test is
whether independently collected context can discriminate competing
transformations at identical spelling and matched exposure on unseen pairs.
