# EDCM epicycle measurement research

**Area:** EDCM (third in the Stack delivery sequence).
**Standing:** Stack-local candidate measurement research.

The installed UCHC `0.2.0a3` release closes the eleven EDCM metric origins and retains ordinal placement and the exact additive resultant at every closed epicycle. The instrument below consumes those two load-bearing results, all nested occurrences, and the maintained independent EDCM transcript readouts. Canonical EDCM remains in its owning repository; the imported view in `../../libs/edcm/` is unchanged.

The [Python contract evaluation experiment](python_contracts/README.md) independently checks source-owned obligations against UCHC-recovered programs and records witnessed failures, surviving defects and unresolved cases.

## Decision and evidence

The frozen [projection protocol](EPICYCLE_PROTOCOL.json) tests the largest shared decision available after UCHC graduation: determine which geometric fields preserve the distinctions required by the existing measurements, and test the proposed origin axes and proximity rules. [BASE](BASE.json) and the [work graph](EPICYCLE_WORK_GRAPH.json) pin the exact EDCM, UCHC, UCNS, METAPAT, and doctrine identities. The pass/failure conditions are the protocol's acceptance rules. A native record must admit exact source recovery and both vector results before any comparison; a counterexample falsifies the specified candidate at its declared grain. All eleven targeted baseline readout changes occurred.

The comparison retains native graphs and extracts four fields: additive resultant, ordinal endpoint, their pair, and the recursive field of both vectors plus every parent-local ray at each occurrence. The recursive coordinates compare equal parent-local ordinal-depth addresses and roles. Zero-extension for comparisons records differing supports separately. Numeric values use UCNS's native display; exact expressions remain the retained evidence.

## Results

| Geometric field | Origin dimensions | Numeric rank | Same-round changed readouts distinguished | Full-prefix changed readouts distinguished |
|---|---:|---:|---:|---:|
| Additive | 2 | 2 | 0/11 | 5/11 |
| Ordinal | 2 | 2 | 6/11 | 11/11 |
| Paired | 4 | 4 | 6/11 | 11/11 |
| Recursive | 118 | 11 | 6/11 | 11/11 |

- All eleven origin records close and replay. All eleven order reversals preserve the exact additive result and change the placed endpoint. A doubled outer frame scales both results exactly. The cancellation control has zero additive resultant and a nonzero placed endpoint.
- All 55 distinct origin pairs have nonzero numeric cosine in each field. The recursive field has eleven independent numerical directions at the frozen rank tolerance, but those axes are not mutually orthogonal.
- Five order-only contrasts exercise C, R, E, O, I, and N. Exact additive equality falsifies additive-only sufficiency for those six baseline readout changes.
- The same terminal round paired with different histories changes F, D, L, P, and κ. All four terminal-round fields are exactly equal. Full-prefix retention distinguishes all five.
- The formatting control changes the geometry while leaving every baseline readout equal. Distinction alone is not measurement calibration.
- Every tested uniform monotonic hypothesis (smaller distance, larger signed projection, or larger cosine for a larger unsigned readout) has counterexamples. Even the full-prefix recursive signed projection agrees with only six out of the ten unsigned contrasts. The signed O direction is unresolved.

The [summary](evidence/epicycle-projection-v1-summary.json) and [complete compressed receipt](evidence/epicycle-projection-v1.json.gz) retain all eight fixture pairs, eleven origin analyses, controls, raw readouts, native graphs, and unrounded numeric comparisons. Receipt digest: `7777f5f30bff69778053dccffddd27ae3b6a45def57f2f929c7b8bb6a7e5602d`. The two-second local generation and independent replay used Python 3.12.14, NumPy 2.2.6, Linux x86-64, and one OpenBLAS thread. Sixteen focused tests and 38 existing digital-metrics tests passed. The shared digital-metrics receipt was replayed against the changed root manifest; its only evidence-input change is the manifest-source digest. Prior receipts retain their historical identities.

## Run and reuse

The local UCHC requirement preserves the exact released producer in the frozen
protocol. Current Stack consumers select their release separately.

From the Stack root, use a fresh Python 3.12.14 environment:

```sh
python3.12 -m venv /tmp/edcm-epicycle
. /tmp/edcm-epicycle/bin/activate
python -m pip download --no-deps --require-hashes \
  -r research/edcm/uchc-requirements.txt -d /tmp/edcm-wheel
python -m pip install --no-deps -r research/edcm/requirements.txt /tmp/edcm-wheel/*.whl
python -m pip install pytest==8.3.5
python -m pip check
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests
python -m research.edcm.epicycle_projection \
  --output /tmp/epicycle-receipt.json --summary /tmp/epicycle-summary.json
python -m research.edcm.epicycle_projection --verify /tmp/epicycle-receipt.json
```

For new observations, give `--rounds` a JSON array of consecutive exact raw round strings (one EDCM parser cycle per string):

```sh
python -m research.edcm.epicycle_projection \
  --rounds /tmp/rounds.json --output /tmp/observation.json
python -m research.edcm.epicycle_projection \
  --rounds /tmp/rounds.json --verify /tmp/observation.json
```

Python consumers can call `observe_rounds(raw_rounds)` to receive the same bound native graphs, field records, all eleven origin comparisons, independent baseline vectors, and receipt digest. The CI workflow generates and replays a current complete receipt. To replay the committed historical receipt, decompress it with `gzip -dc`, then use `--verify` with its recorded source and numeric runtime; binary64 comparisons do not promise byte identity across different numeric runtimes.


## MultiWOZ 2.1 full-corpus projection

The [frozen corpus protocol](MULTIWOZ_PROJECTION_PROTOCOL.json) exercises the same native recursive origin directions jointly, rather than treating overlapping axes as independent proximity scores. It consumes the previously [admitted Cambridge archive](https://www.repository.cam.ac.uk/items/74e8d468-9442-424a-bb3b-1bb88dcb8673/full) (DOI `10.17863/CAM.41572`, CC BY 4.0). The [aggregate receipt](evidence/multiwoz-epicycle-projection-v1.json) binds exact Stack, EDCM, UCHC and UCNS sources, the admitted archive, the coordinate rule and a chain of all dialogue results. Raw corpus text and per-dialogue checkpoints remain outside Git.

### Corpus result

All 10,438 dialogue graphs replayed; all 143,048 source turns (including 1,607 containing CR/LF) and 71,524 complete rounds reconciled. Every round and full-prefix state has all eleven joint coefficients and the independent maintained readout. Every unambiguous pre-response booking event was measured: 5,214 development, 656 validation and 661 test; the 19 ambiguous development annotations remain counted exclusions.

The fixed, eleven-column recursive origin matrix has numerical rank 11 but condition number **25,414**. The median test-prefix field energy projected onto the origin span is 85.2%. Yet the median absolute per-axis Spearman association with the maintained test readouts is only 0.084 (round-only 0.038; prefix differences 0.071). Test-prefix associations include E +0.452, F −0.363, P +0.247 and L +0.229. The test partition barely exercises several maintained readouts: C is nonzero in 1/7,372 rounds, I in 6, κ in 17, O in 40, and R in 52. This corpus cannot by itself settle all eleven intended measurement semantics.

### External outcome comparison

Each score uses only the exact preceding turns; the labelled system response is withheld. Calibration uses development, threshold selection uses validation, and test evaluation follows both freezes. The maintained progress point estimate exactly reproduces the previous EDCM booking test; no score improves on it here.

| Fixed score | Test balanced accuracy | 95% dialogue-cluster interval |
|---|---:|---:|
| Maintained P | 52.1% | 46.6–57.5% |
| Joint geometric P | 48.9% | 45.1–52.7% |
| Joint geometric ΔP | 48.8% | 47.5–50.2% |
| Context length control | 48.4% | 45.4–51.6% |

**Disposition:** native full-corpus construction and replay SURVIVED. The proposed geometric progress scores do not establish above-chance discrimination; the point estimates are below chance. The high origin condition number and weak correspondence with the maintained measurements identify a poorly separated candidate coordinate system, not a failure of native source construction. This experiment does not establish a causal explanation for the weak discrimination.

### Replay

Use the released-producer environment above. Obtain the exact source archive using EDCM's existing admission record. The runner independently verifies archive bytes, every logical member, the partition inventory and all source-native outcome counts before execution.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests
python -m research.edcm.multiwoz_projection   --archive /path/to/MULTIWOZ2.1.zip   --checkpoint /tmp/multiwoz-epicycle-checkpoint.jsonl   --output /tmp/multiwoz-epicycle-report.json --workers 8
```

Use the same command and source-bound checkpoint to resume. The native numerical evaluator caches exact Point evaluation and child endpoint units; focused tests compare it to the released native display, including exact endpoint records, full recursive norms, Unicode and future-response exclusion. The local resource preflight estimated 0.113 s/dialogue on one worker, and eight workers completed the corpus in approximately five minutes. All 21 focused and inherited tests passed. A separate full source-to-checkpoint reconciliation confirmed every dialogue, turn, round and eligible event; re-aggregating the verified checkpoint produced a byte-identical report (without repeating the native execution). The aggregate receipt SHA-256 is `7e896f6062eabc08d8cc5c68e46caf7e25042dddf987e201da6ab67dc41197e0`.

## Molweni DP — a bounded role-local correction comparison

The [frozen protocol](MOLWENI_CORRECTION_PROTOCOL.json) tests a single C-origin
candidate against an independent source-native annotation in the original
[Molweni discourse-parsing release](https://github.com/HIT-SCIR/Molweni/tree/2eb681d7e610ee3fda4ab3b4cc364554bd17ee67/DP).
Li et al., [COLING 2020](https://aclanthology.org/2020.coling-main.238/), supply
the discourse labels, not EDCM measurement truth. The repository's Apache-2.0
notice and exact README are bound by hash. Ubuntu chat may carry personal or
sensitive content: only aggregate evidence is committed, never source turns,
speaker handles, source dialogue IDs or row-level predictions. No upstream
corpus redistribution occurs here.

The adapter verifies all three files and reconciles 9,000/500/500 dialogues,
88,303 utterances and all 78,245 relation occurrences. It uses every uniquely
labelled forward, cross-speaker `Correction` or `Comment` edge in the test
partition. All other relation occurrences remain accounted for. The 1,097
eligible edges contain 51 corrections and 1,046 comments in 402 dialogue
resampling clusters. Independence is assumed at that grain, not established
for repeated participants or adjacent source segments. There are 1,756 participating endpoint
occurrences. Train/dev topology is read for inventory only: no score fitting,
threshold selection or calibration. The test partition was not independently
blinded; the protocol and instrument were frozen before scoring it.

For each source-supplied ordered edge `x → y`, independently construct and
replay the exact raw utterances. Align the recursive native coordinates at
parent-local ordinal depth, then subtract the antecedent's cosine against
C's origin from the response's cosine. No unrelated utterance, speaker
spelling, or label enters the score. This measures an already observed
relation conditional on the supplied edge. It does not predict a future
response or independently identify the dialogue link.

| Frozen score | Test ROC AUC | 95% dialogue-cluster bootstrap interval |
|---|---:|---:|
| Response minus antecedent C cosine (primary) | 0.58046 | 0.51482–0.64924 |
| Response C cosine | 0.57275 | 0.50200–0.64756 |
| Antecedent C cosine | 0.48088 | 0.40600–0.55532 |
| Reversed role difference | 0.41954 | 0.35076–0.48518 |
| Maintained response-local C marker proxy | 0.50000 | 0.50000–0.50000 |
| Response scalar length | 0.51753 | 0.44979–0.58744 |

Under the frozen primary criterion, this bounded candidate
**SURVIVED_LOCALLY**: the interval excludes 0.5 in the declared direction.
The response-only score also has a positive descriptive interval; these
results do **not** establish an incremental benefit of role subtraction over
response-only scoring. The antecedent-only and length intervals span 0.5;
reversing the roles inverts the score exactly, and the maintained C marker
proxy has chance-level discrimination on this contrast. All 2,000 bootstrap
resamples were defined. This is not C calibration, general correction
recognition, EDCM validity, or independently replicated evidence. In
particular, `Correction` cannot be silently redefined as constraint strain.
No train/dev native geometry or other labels were evaluated; this is not a
full-corpus measurement seal or broad Molweni admission into EDCM.

### Run and independently replay

Obtain the pinned public source outside this repository. Use the same exact
released-producer environment described above, with Python 3.12.14, NumPy
2.2.6, and one OpenBLAS thread:

```sh
git clone https://github.com/HIT-SCIR/Molweni.git /tmp/molweni-source
git -C /tmp/molweni-source checkout 2eb681d7e610ee3fda4ab3b4cc364554bd17ee67
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests
python -m research.edcm.molweni_correction --source-root /tmp/molweni-source --output /tmp/molweni-report.json
python -m research.edcm.molweni_correction --source-root /tmp/molweni-source --verify /tmp/molweni-report.json
```

The protocol and code were frozen before empirical measurement in local
commit `899eb61358ca1e530d3cf51aef335a1b8ceb99e7`. The
[aggregate receipt](evidence/molweni-correction-window-v1.json) binds the
frozen instrument and protocol hashes, native evaluator, source identities,
producer work graph, numeric runtime, complete source inventory and an
aggregate chain of source-position-bound edge measurements. Receipt digest:
`d4740c6e55c7a096cf7c0790e8bcab7cbb864fe4c1c067194adf525e1e46f401`.
An independently repeated native run reproduced all report bytes. All 25
EDCM tests and root Stack consistency passed. Test fixtures separately
verify directed role isolation and native cosine equivalence, source drift
and invalid-link rejection, tie handling and whole-dialogue resampling. The
frozen protocol's interpretation intentionally confines the result to this
external-label contrast; this experiment does not retune the failed
MultiWOZ booking test. METAPAT domain restraint is separately bound to
`0da0efda82ff5220e52f90874918a33c6b5bff1b` in the protocol. A useful next
experiment must predeclare another independently labelled role/window
contrast or independently replicate this one, not tune Molweni test scores.

## Molweni independent replay and paired advantage

The original native execution was independently repeated with the exact public
source and a3 producer environment. The original full report reproduced
byte-for-byte. A separate paired whole-dialogue bootstrap compared the published
role-delta and response-only scores on the same test edges: ΔAUC **+0.0077044**,
95% interval **−0.0557657 to +0.0745643**. The incremental direction and a
provisional +0.02 AUC benefit margin remain UNRESOLVED. This same-source
reanalysis is retrospective; it is not a fresh empirical replication. See the
[full protocol, replay instructions and receipt](MOLWENI_INCREMENTAL.md).

## Independent STAC correction comparison

The exact official STAC archive provides a separate source of Correction
versus Comment discourse annotations. Of 265 GOLD subdocuments across 41
available games, 52 Correction and 853 Comment directed cross-speaker
links were eligible under the frozen relation scope. The unchanged C-origin
role delta achieved AUC 0.63243, versus 0.69162 for response-only. Paired
delta **−0.05919**, game-cluster conditional 95% interval
**−0.10970 to −0.01207**. Resampling the five eligible recurring-emitter
components gave a sensitivity interval −0.12852 to −0.01565. The incremental
gain direction failed on this fixed corpus. Role-vs-chance discrimination
survived under game clustering but not under the coarser component sensitivity
(interval 0.49263–0.66139). Public custody, repeat participants and sparse
components limit independent generalization. This is a separate fixed-source
comparison, not a blind empirical validation or a new definition of C. See
[STAC source, protocol and replay](STAC_CORRECTION.md).

## Switchboard external refusal and integration-related contrasts

A separate fixed public corpus census covered 1,155 dialogues and 223,606
source segments. Two predeclared native endpoint-delta contrasts compare
source-native acts with R and I respectively, not EDCM semantic identities.

| Contrast | Eligible positive / negative | Role delta AUC | Adjusted 97.5% interval | Disposition |
|---|---:|---:|---:|---|
| R: reject versus agree/accept | 199 / 8,038 | 0.62495 | 0.58070–0.67241 | SURVIVED_LOCALLY |
| I: signal non-understanding versus response acknowledgement | 220 / 1,163 | 0.31034 | 0.26499–0.35653 | FALSIFIED_DIRECTION |

The R response-only AUC was 0.63964; the paired role-delta advantage was
−0.01469 (95% interval −0.04499 to +0.01429). I's opposite direction is
evidence against the frozen sign, not permission to reverse it after
inspection. No raw dialogue text, individual scores or speaker identifiers are
published. Neither source act label constitutes canonical refusal or
integration failure. Details: [source, protocol and replay](SWDA_ROLE.md).

## ANLI direct contradiction contrast

The source-pinned public ANLI R1 development annotation table supplies a
separate, nonconversational premise/hypothesis contrast: contradiction versus
entailment. The unchanged C role-delta candidate was tested prospectively
against the fixed 667 eligible records (333 contradictions, 334 entailments),
with 618 exact-context clusters. Its AUC was 0.44995 (95% interval
0.40796–0.49329): **FALSIFIED_DIRECTION**. Hypothesis-only AUC was 0.44791,
maintained local C marker proxy 0.50000, and the scalar-length control
0.58880. The result defeats transfer of the tested positive direction to
this bounded independent source contrast. It neither invalidates all C
measurement nor establishes that the source annotation is EDCM C. Public
development labels were not independently blinded; no training, score
selection or retuning used them. See [source and replay](ANLI_C_ROLE.md).

## Directed role/window controls (synthetic)

The [frozen protocol](ROLE_WINDOW_CONTROLS_PROTOCOL.json) makes the role relation
itself load-bearing. Each complete 2×2 grid uses exactly the same two antecedents
and two responses in different pairings. C, R, and I use balanced checkerboard
labels (contradictory proposition, refusal directed at the requested action, and
reported integration failure). O uses nested declared scopes and a signed
expansion/stability/contraction ordering. These synthetic labels are not
empirical annotations.

For any score of the form `s(x,y) = f(y) - g(x)`, comparing both positive cells
with both negative cells yields four comparisons in two complementary pairs.
Ties count one-half. Hence AUC is exactly 0.5 for either balanced checkerboard
labelling, regardless of which scalar functions are used. This is a structural
falsifier of universal endpoint-separable relation discrimination, not a
refutation of the earlier bounded Molweni association.

With unchanged a3 producers, all 48 ordered pair constructions replayed.
Across the nine binary grids, endpoint subtraction had AUC 0.5 in all nine;
neither the closed joint-field-to-origin cosine nor the direct endpoint cosine
strictly separated any complete grid under their frozen directions. For signed
O, endpoint subtraction recovered the intended ordering in one of three grids;
joint cosine recovered none. The simple joint comparator is not a remedy simply
because it is nonseparable. No score was fitted, reversed or adjusted after
observing the controls.

The [receipt](evidence/role-window-controls-v1.json) binds exact protocol,
instrument, source identities and native pair receipts. Independent full
generation reproduced its bytes. Four focused tests include an exhaustive
625-function-value checkerboard witness, signed order, native full-coordinate
self-cosine and sealed-output preservation.

Run from the same released-producer environment:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests/test_role_window_controls.py
python -m research.edcm.role_window_controls --output /tmp/role-window.json
python -m research.edcm.role_window_controls --verify /tmp/role-window.json
```

A future candidate must consume an explicitly role-bound relation, not merely
subtract scalar endpoint distances. It must first survive controlled
interaction counterexamples, then a separately admitted external holdout. The
origin and projection remain owned by their respective upstream projects;
there is no canonical EDCM measurement change.

## UCHC release qualification

Official UCHC a5 (`0.2.0a5`) was independently compared against a3
(`0.2.0a3`) using the same exact EDCM and UCNS producers and frozen instrument.
All eleven origin records, eight frozen fixture pairs, controls, recursive
geometry and numeric projection payloads are byte-identical after excluding
only the release-dependent identity and self-digest. Four additional Unicode
probes also match. The complete original a3 receipt replayed exactly. The
a3-only admission gate correctly rejects a5.

This bounded compatibility qualification SURVIVED. It preserves the original
a3 pin and its evidence. The candidate a5 identity lives in a distinct
comparison protocol rather than a silent repin. Any prospective consumer
switch must update its own exact graph. See [qualification and full captures](UCHC_RELEASE_QUALIFICATION.md).

## Promotion decision

[November 30 research and promotion decision](PROMOTION_DECISION_2026-11-30.md) records the relation-specific falsifiers, separate release qualification and next acceptance gate.

## Coefficient-function discovery program

The [maximal coefficient-function experiment](COEFFICIENT_FUNCTION_PROGRAM.md)
records five distinct source-bound strands: origin inversion and scale
sensitivity; finite relation candidate search; per-speaker state trajectories;
external raw coefficient contrasts; and synthetic exact-law recovery.
No canonical coefficient is selected. The program retains full signed
readouts, ratio/reciprocal absence, reconstruction error and experimental
falsifiers. In particular, all 2,816 searched combinations per C/R/I axis
fail the frozen discovery contrasts; every remaining O_scope candidate
fails numerical invariance and the separate anti-length extension.
Native radius scaling and algebraic coordinate scaling are separate
experiments. Follow the individual documents for replay and evidence.

## Participant-sequential tensor gonol set

The [derived sequential set](PARTICIPANT_SEQUENTIAL_GONOLS.md) is a separate
Stack-local construction, not the legacy per-metric cylinder readout.
Affixiate already-closed contribution objects into one independently closed
round disk per participant, then affixiate the ordered closed round disks in
that participant's contiguous observed lane. Retain every source occurrence,
even repeated identical text. An unavailable aligned slot is a typed gap,
not a zero disk, not an invented separator, and not a native bridge between
two observed segments.

The existing signed coefficient readouts stay verbatim evidence linked to
their original measured native contribution. They neither resize nor
reconstruct the new round disk; the new round and stack geometry are separate,
unmeasured objects. Native local ray geometry and coefficient annotations
therefore have distinct display and authority boundaries. See the frozen
protocol for exact admission, lineage, controls, and replay.

## Central dialogue cylinder and contextual constraints

The [central dialogue set](CENTRAL_DIALOGUE_GONOLS.md) affixiates the
already-closed participant-round disks at each complete aligned round, then
affixiates complete dialogue disks into contiguous chronological segments.
The signed directed coefficient ratios (each participant over each other
participant, both directions) are source-bound readout evidence, not native
geometry. Preserve the original measured targets, same-axis ratios and full
cross-axis matrices. Unavailable participant slots, unmeasured operands and
unsafe denominators remain distinct typed absences; a central geometry gap
does not justify inventing a disk.

The [constraint ledger](CONSTRAINT_LEDGER.md) is a separate, source-bound
contextual evidence set. Admit exact stated and source-supported/explicitly
stipulated constraints with participant/world/round and temporal scope.
Unknown or merely hypothesized conditions remain unresolved; silence is
not evidence of absence or of a participant's knowledge. Omitted-state
collision witnesses test whether a contextual change alters the stipulated
relation while preserving the same utterances. Retain relevant constraints
rather than treating all background context or undisclosed intent as known.

## hmmm

The next measurement question is how to compare role-aligned and window-local structures against a particular metric origin, rather than simply resolve eleven nearly collinear directions over entire histories. Freeze that relation and its falsifier using development evidence, then test it on separately admitted source-native labels. EDCM's existing corpus queue after MultiWOZ lists Molweni, PRISM, ICSI, AMI, WildChat-1M, and LMSYS-Chat-1M; these each still require admission and adapters. Prioritize adequate representation of contradiction, refusal, integration and scope before claiming broader metric validity. Do not tune the MultiWOZ test partition or transfer its task-success labels to other semantics.

GPT generated from context and prompt by Erin Spencer.
