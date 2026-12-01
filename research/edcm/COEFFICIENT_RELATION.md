# Relationship-function discovery — finite synthetic search

**Standing:** Stack-local candidate/falsification experiment on the exact
reviewed #137 source (`f8d30093fc966adf7ccb26afe25fc0eb6a6deb93`, tree
`024d7bc7c44772d76952c0ba7af3dd438b6234b5`). No corpus score was used for
selection. No EDCM metric or UCNS/UCHC geometry was changed.

## Frozen experiment

[Protocol](COEFFICIENT_RELATION_PROTOCOL.json) and
[instrument](coefficient_relationship.py) define 22 bounded relationship
features: signed endpoint cosine, magnitude/difference/ratio, scalar and
complex projected products, aligned complex dot/cross terms, origin-weighted
interactions, residual product, distance, difference-field direction,
norm/support movement, ordered joint projection and its antisymmetric part.
The family is exhaustive within its declared grain: 44 signed singleton
and 2,772 signed two-feature mixtures (L1-normalized relative magnitudes
1:1, 1:2, 2:1), **2,816 candidates per axis**. Undefined active features
remain null. No arbitrary nonlinear fit or family expansion occurred.

The 24 new controlled 2×2 pair grids (three discovery and three synthetic
challenge grids per C/R/I/O) use different source texts from #137. Every
endpoint participates in both pairings. Discovery admits only candidates
strictly ordering all three base grids. C contradiction is symmetric and O
signed scope motion antisymmetric under reversal; R request/refusal and I
correction/reported-action reversals are retained as outside-grain diagnostics,
not falsely labelled negatives. Unchanged semantic labels are also challenged
by endpoint whitespace and a neutral unrelated sentence appended separately
to each role. Candidate selection never uses the challenge or control scores.
Synthetic text-only semantics are stipulated, not independently labelled
empirical truth.

The exact producer's `O` carrier is `edcm.behavioral.O_scope` (scope motion/
expansion/contraction); `O_confidence` is distinct and not emitted by
RoundMetrics. "Overconfidence/underconfidence" wording in the frozen
supplement's `hmmm` is legacy shorthand, not authority; the experiment
consumes the exact O_scope origin and maintained scope proxy.

| Axis | Discovery survived | Challenge survived | All surface controls preserve order | Numeric invariance |
| --- | ---: | ---: | ---: | ---: |
| C | 0 | 0 | 0 | 0 |
| R | 0 | 0 | 0 | 0 |
| I | 0 | 0 | 0 | 0 |
| O | 144 | 135 | 118 | 0 |

Before even imposing reversal constraints, every C/R/I candidate passes at
most one of its three discovery grids. Every maintained C/R/I/O marker
proxy has zero base-order margin on all six respective grids. This falsifies
the tested coefficient family for universal strict ordering on these
controlled relations, not all possible constructions. In O, the 118
ordinally surviving functions have nonzero changes under unrelated text or
formatting (smallest maximum absolute shift across these functions is
6.932878121427581e-06), and none has zero score on every unchanged base
scope-state cell. Some surviving features (norm/support delta) directly
track geometric size. O order survival therefore does not identify a
scope-specific coefficient.

The [full compressed receipt](evidence/coefficient-relationship-v1.json.gz)
retains every exact raw synthetic endpoint and parser input, all eleven
unrounded maintained readouts per orientation, native graph identities,
22 unrounded features, 2,816 coefficient vectors and signed margins for
each candidate/fixture/variant; numeric score reconstruction is the stated
weighted sum. It also records both reversal errors and variant shifts.
[Readable aggregate summary](evidence/coefficient-relationship-summary-v1.json)
retains the complete survivor IDs and matrix ranks. Example generic
token-identity direct-cosine margin is 1.6497974097973156e-09; on reordered
`ab`/`ba` it shrinks to 3.0619951019161817e-13, below the fixed
1e-12 tolerance, despite exact additive equality and distinct placement
records. Exact geometry retention is not sufficient numeric discrimination.

| Axis | Complete base feature rows / rank (22 columns) | Complete inequality rows / rank |
| --- | --- | --- |
| C | 22 / 16 | 20 / 12 |
| R | 24 / 18 | 24 / 13 |
| I | 24 / 18 | 24 / 14 |
| O | 20 / 19 | 16 / 12 |

Rank is numeric at fixed relative tolerance 1e-10; missing active features
are never imputed. For O, 144 distinct observable score vectors survive
discovery inequalities. Even one survivor of a finite family would not
establish unique identification: positive rescaling preserves inequalities,
and functions outside the family remain untested.

## Separate signed O anti-length adversary

[Supplemental protocol](COEFFICIENT_O_ANTILENGTH_PROTOCOL.json) was frozen
after observing original size correlation, but before any supplemental
native scores. The [instrument](coefficient_o_antilength.py) admits the exact
primary receipt and tests **all 144** discovery survivors, retaining separate
135/118 nested membership cohorts; it introduces no candidate and
does not flip signs or reselect. The stipulated nested scope states are
independent of surface length. It explicitly validates equal or inverted
length and names all four strict order inequalities for every cell.

| New grid (small → expanded scalar lengths per role) | Original 118 robust candidates passing |
| --- | ---: |
| Offices, 50→12 | 0 |
| Equal-length set, 10→10 | 79 |
| Items, 47→10 | 0 |
| Paraphrased stable states, x 27→23 / y 15→12 | 0 |
| Compact Unicode range, 28→9 | 0 |

In each of the four failing grids, all 118 original control-robust
candidates violate **all four** inequalities: expansion above both stable
cells, both stable cells above contraction. The larger pool also fails:
none of all 144 discovery survivors passes all five additional grids.
A predeclared +norm_delta candidate, for example, produces an offices-grid
forward score matrix with stable zeros, expansion −0.5637785040763632
and contraction +0.5637785040763632: the direction is inverted.
+support_delta yields margin −0.5964912280701754, and +joint_antisym
−0.032262956896446426 on the same grid. Exact cell values, all named
inequality differences, reversal residuals and failed order states for every
candidate are in the [supplemental receipt](evidence/coefficient-o-antilength-v1.json).

**Decision:** no coefficient candidate survives both studies. The targeted
anti-length tests are a transparent adversarial follow-up, not a fresh
unbiased held-out sample. Four additional constructive omitted-state
collisions hold visible x,y exactly fixed while the declared referent,
requested action, active correction, or before/after scope sets differ;
pair-only semantic sufficiency is falsified on those declared worlds
independently of the choice of coefficient. Scope replacement by an
incomparable set is unordered, not signed zero. Explicit context state
and relation ownership are prerequisites, not weights to be guessed.

## Replay

Use the exact a3 producer environment described in [README.md](README.md):
Python 3.12.14, NumPy 2.2.6, one OpenBLAS thread. Source/protocol froze
before scores in local commits `fb560f8454cd7a14ee475d7ddeeca821420b7ec8`
and `3cec088e6b8c9493c1f0293038b7eedbb9204e41`, respectively.
The initial pair preflight measured approximately 0.028 seconds. Original
execution/replay took approximately 30/32 seconds; supplemental
execution/replay about 2/2 seconds. Output paths must be new.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests
python -m research.edcm.coefficient_relationship --verify research/edcm/evidence/coefficient-relationship-v1.json.gz
python -m research.edcm.coefficient_o_antilength --verify research/edcm/evidence/coefficient-o-antilength-v1.json
```

To produce a fresh primary receipt and summary, use `--output /tmp/new.json.gz
--summary /tmp/new-summary.json` instead of verify. The supplement consumes
the sealed primary evidence stored in its owning directory; its independent
`--output /tmp/new-supplement.json` reproduces the published payload.
The primary protocol is fixed; do not edit its declared labels/partitions
and interpret a new hash as the same experiment. The supplement explicitly
validates its stipulated state and length categories.

Both independently executed replays reproduced complete published bytes. All
74 inherited/new EDCM tests pass, including nine focused new tests; all four
changed/new Python strict ratio checks pass. A separate reviewer independently
recomputed every primary candidate's exact margins and survivor IDs.

- Primary canonical payload SHA-256:
  `dd6c535143813caf6bc7c1f904ee5fcf4314484966d7f0b503b479b5d0c45664`.
- Primary compressed file SHA-256:
  `cdbdc6ff1b876e4103c8914bc303e23b783d67100ed4fdf10d5059d545bac4c4`.
- Supplement canonical payload SHA-256:
  `27d22f58629c69490fded2044af0adbd97093c8fc97a964f4ea22b31161f9725`.

## hmmm

No corpus generalization, lawful coefficient uniqueness, metric calibration,
or quality promotion is established. The next construction must carry the
actual participating relation/state explicitly, rather than search more
weights over an insufficient pair-only representation.

GPT generated from context and prompt by Erin Spencer.
