# SwDA role-local R/I external-label contrasts

**Standing:** bounded Stack-local research. No EDCM canon change, measurement
calibration, independent empirical replication, or general corpus admission.

## Decision and frozen evidence

The independently annotated [Switchboard Dialog Act merged distribution](https://github.com/cgpotts/swda/tree/3baa1fe49ebfa0fdb340eb6f69ee770836901cd9)
contains independently annotated turn/utterance act labels. The [source tag reference](https://groups.inf.ed.ac.uk/switchboard/datags.html)
distinguishes `ar` Reject from `aa` Agree/Accept and `br` Signal
non-understanding from `bk` Response acknowledgement. The protocol uses these
source-native labels exactly, never equating them with EDCM definitions.
Citations to the annotation manual and corpus literature are retained in
[SWDA_ROLE_PROTOCOL.json](SWDA_ROLE_PROTOCOL.json). The corpus repository has a
GPL-2.0 notice; redistribution rights over underlying speech transcripts are
not established here. Only aggregate statistics are retained: no source text,
dialogue identities, participant information or record-level scores.

The adapter verified the exact source revision and three file hashes,
including the archive, enumerating **1,155 conversations and 223,606
utterance rows**. Missing optional syntax-parse fields are counted and
unused. The instrument freezes each independent sequential comparison:
take every exactly labelled source row with a nonempty immediately preceding
row from the other speaker; score the difference of independently constructed
current and preceding recursive cosines against the declared EDCM origin.
The sequence itself is observed, not a gold discourse-relation link, and the
source transcript markup survives as part of each exact CSV-decoded text
field without cleaning. The instrument discards no eligible rows and
includes no labels, speaker information or other context in the geometry.

No fit, test tuning, sign reversal, threshold selection or alternative
origin selection was performed. The protocol and instrument were frozen
before native corpus score inspection at local commit
`fac417ec3e3be3a156044bc940315c146422ea2f` on Stack
`c8c60bb6bbd3dc12c80a93f39293bc339cd9c751`.
All native endpoint constructions independently replayed exact source
text. R and I share endpoint computation where their source positions
overlap; 19,191 unique endpoint occurrences were constructed. Each analysis
uses 2,000 full-dialogue cluster bootstrap resamples, all defined. A larger
role delta was the predicted direction for both primary tests. The
Bonferroni familywise 95% criterion uses 97.5% marginal intervals for the
two planned primary comparisons (both percentile bootstrap intervals).

| Metric-origin contrast | Positive / negative | Dialogue clusters | Primary AUC | Adjusted interval | Standing |
| --- | ---: | ---: | ---: | --- | --- |
| R, Reject vs Agree/Accept | 199 / 8,038 | 1,112 | 0.62495 | 0.58070–0.67241 | SURVIVED_LOCALLY |
| I, Signal non-understanding vs Response acknowledgement | 220 / 1,163 | 612 | 0.31034 | 0.26499–0.35653 | FALSIFIED_DIRECTION |

The source contained 303 Reject and 10,136 Agree/Accept occurrences;
2,202 were excluded for same-caller preceding rows. It contained 237
Signal non-understanding and 1,254 Response acknowledgement occurrences;
105 were excluded for same caller, three for first-row position.
All remaining source act labels are counted separately.

| Descriptive control | R AUC [95% interval] | I AUC [95% interval] |
| --- | --- | --- |
| Response-only cosine | 0.63964 [0.59877, 0.68071] | 0.30376 [0.26642, 0.34169] |
| Preceding-only cosine | 0.47071 [0.42677, 0.51517] | 0.51398 [0.47620, 0.55483] |
| Reversed role delta | 0.37505 [0.33512, 0.41450] | 0.68966 [0.64924, 0.72891] |
| Maintained response-local marker proxy | 0.50177 [0.49890, 0.50742] | 0.50000 [0.50000, 0.50000] |
| Response scalar length | 0.56278 [0.50755, 0.61810] | 0.56014 [0.51651, 0.60381] |

Role subtraction's incremental value was not established: paired AUC
difference over response-only was −0.01469 for R (descriptive 95% interval
−0.04499–0.01429) and +0.00658 for I (−0.01636–0.02970). The higher
reversed I AUC is the predeclared polarity control, not a promoted candidate.
The negative I direction falsifies only the stated directional hypothesis;
it does not falsify integration-failure measurement generally. In both
contrasts response length has positive descriptive intervals, so even the
R association does not settle specificity or rule out format/length
confounds. Different source markup and repeated participants remain
unqualified. Reject can be disagreement without speaker-owned refusal;
non-understanding can begin successful integration repair. No independent
signed O scope/overconfidence label occurs in this planned test; no
independent contradiction label is tested here.

## Replay

Use the same hash-locked v0.2.0a3 UCHC release and pinned UCHC/UCNS/EDCM
environment described in [the epicycle research README](README.md).
On the original execution, Python 3.12.14, NumPy 2.2.6, Linux x86-64,
one OpenBLAS thread, and four worker processes completed the full native
measurement in approximately 43 seconds. A fresh original-instrument replay with
three workers reproduced all original receipt bytes in 58 seconds.

```sh
git clone https://github.com/cgpotts/swda.git /tmp/swda-source
git -C /tmp/swda-source checkout 3baa1fe49ebfa0fdb340eb6f69ee770836901cd9
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests
# Choose a new output path outside the read-only source checkout.
python -m research.edcm.swda_role --source-root /tmp/swda-source --output /tmp/swda-role.json --workers 4
python -m research.edcm.swda_role --source-root /tmp/swda-source --verify /tmp/swda-role.json --workers 3
```

[Aggregate receipt](evidence/swda-role-window-v1.json) binds the source
file hashes, producer graph, exact software versions, instrument and
protocol hashes, all source inventory and aggregate score chains.
Canonical guarded payload SHA-256:
`f21ae9eeaf2eaedf28a553f0f85a17d5229099e9e1fa7ed9d4310f2fec306c44`.
An independent reviewer found a containment gap in output-path handling
after the original freeze/run. The repaired CLI refuses all existing output
paths and source-contained destinations (including symbolic-link aliases);
exclusive file creation prevents overwriting an existing file. No scientific
score, eligibility rule, source, protocol, bootstrap or evidence-generation
logic changed. The [original independently replayed receipt](evidence/swda-role-window-v1-pre-output-guard.json)
retains its frozen payload `16727420f7eef20535311a7144c4bdab6af72fb04ea05eb93f04519979fb36d8`
and original instrument SHA-256 `7e222fe625f5712209f37c6998a2a1bb9d2297b6ba371d1426edbd03dac133d1`.
The guarded instrument SHA-256 is
`cbbd31d63cd15b2f15729cf8f3e112d82d9cc18f4a881d77055f8b1490bc978b`.
A full guarded rerun completed in 45 seconds; a fresh three-worker
verification completed in 56 seconds and reproduced every guarded receipt
byte. All scientific payload
fields (including score chains, inventory, exact source identities, and
all statistics) match the original; only the instrument and self-receipt
digests differ.
All 31 inherited/new Stack EDCM research tests passed, including six falsifiers for
source identity, schema/accounting, native cosine equivalence and isolation,
tie-aware cluster statistics, output containment and frozen-receipt identity.
Both new Python source files pass strict ratio checks. An independent reviewer
also verified the exact source archive hashes and an unequal-dialogue
pairwise bootstrap oracle, reproducing the statistical calculation.

## hmmm

No source-label semantic identity transfer or measurement calibration.
Replicate these exact tests in an independently annotated distribution
or freeze a new relational representation distinguishing pair-dependent
events from endpoint-only polarity; do not flip I on this corpus.
Domain restraint: source act tags may expose an observable distinction,
but never redefine EDCM or METAPAT.

GPT generated from context and prompt by Erin Spencer.
