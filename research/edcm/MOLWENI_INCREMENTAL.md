# Molweni role subtraction: independent native replay and paired comparison

**Standing:** retrospective, Stack-local candidate evaluation; no new
measurement validity claim, independent empirical replication, or canon selection.

## Work packet

- Area: EDCM; independently replay the frozen original Molweni native experiment.
- Source identities: see [the original protocol](MOLWENI_CORRECTION_PROTOCOL.json)
  and [derived comparison protocol](MOLWENI_INCREMENTAL_PROTOCOL.json); the
  observed Stack checkout was `c8c60bb6bbd3dc12c80a93f39293bc339cd9c751`.
  Original instrument, native evaluator, producer graph and protocol hashes were
  checked against the sealed receipt; the released UCHC wheel, EDCM and UCNS pins
  remain unchanged.
- Acceptance: exact native report-byte reproduction; class, endpoint and
  eligible-cluster counts reconciled; a separately implemented tie-aware AUC
  witness agrees with the original score readouts; shared whole-dialogue
  bootstrap weights for the comparison.
- Failure: any historical report mismatch, undefined eligible score, inventory
  discrepancy or rank mismatch blocks the derived receipt. On new independently
  held evidence, the paired interval must exclude zero in the expected
  direction to support an incremental interpretation. The +0.02 practical
  margin is provisional and requires acceptance before fresh testing.
- Blocker: the original outcomes were public; independence across dialogues
  and speakers was not established. No fresh independently held labelled source
  or custodian has been qualified.

## Replay

The [original report](evidence/molweni-correction-window-v1.json) was regenerated
from the exact original Molweni source checkout, producer pins, UCHC release
wheel and numeric runtime. The complete report matched **byte-for-byte**:
file SHA-256 `d109a14ed253502bcee79318f1778299448b14bb8aa789480dd979e060f098cb`;
internal receipt SHA-256
`d4740c6e55c7a096cf7c0790e8bcab7cbb864fe4c1c067194adf525e1e46f401`.
This demonstrates independent computational reproduction, not a fresh study.

## Retrospective paired comparison

The original point estimates were publicly known before the comparison design.
The comparison protocol was frozen before new native scoring on 2026-12-01
04:08:36 UTC (SHA-256
`c62bd9c340674e291101b81a0a912f15e7c60fd4ca68921b3010e322d8ed235e`).
The published instrument packages the same estimator with exact report-byte
reconstruction and verification. No threshold or score was tuned.
The [aggregate receipt](evidence/molweni-role-subtraction-incremental-v1.json)
binds the original report, exact source/producer identities, protocol hash,
published instrument hash and paired statistics. Its internal receipt digest is
`564b454ff1f7b17fffeacb7eb2205a36b42e4083a74490e0cd6b1685209fd12e`. A complete independent rerun reproduced
all aggregate bytes. All 33 Stack EDCM tests passed, including the eight new
replay, paired-cluster ranking, missing-evidence and immutability witnesses.

PR #137 review required exclusive aggregate creation. The previous candidate
receipt `d01c5a4727f0916e310d60d81df09902b4f4109427009d4ab810afc2bccc4646`
and exact source are retained at commit `f8d30093fc966adf7ccb26afe25fc0eb6a6deb93`.
Only the output preflight/creation path changed; every scientific and replay
function is AST-identical. Fresh output and independent replay preserved the
comparison and original historical receipt byte-for-byte; only the candidate
instrument and receipt digests changed.

The paired contrast subtracts the two AUCs within each resample of the same 402
eligible dialogue clusters, instead of comparing the two marginal AUC intervals.
Resampling uses NumPy PCG64 seed 272729; all 2,000 replicates were defined.
The positive-negative pairwise ranking kernel is independently implemented:
larger contributes one, ties one-half, lower zero. Every sampled dialogue
contributes its complete eligible edge cluster at its sampled multiplicity.

| Quantity | Result |
|---|---:|
| Eligible dialogues | 402 |
| Correction / Comment edges | 51 / 1,046 |
| Native scored endpoint occurrences | 1,756 |
| Role-subtraction AUC | 0.580455892 |
| Response-only AUC | 0.572751472 |
| AUC difference (role minus response) | +0.007704420 |
| 95% paired dialogue-cluster interval | -0.055765743 to +0.074564260 |

The original role-vs-chance result remains **SURVIVED_LOCALLY**, and the
paired increment remains **UNRESOLVED**, both for positive direction and the
provisional +0.02 AUC practical benefit. The diagnostic interval is not an
independently confirmed result. It neither establishes that subtraction
improves response-only scoring nor that it can never improve. Molweni's
source-native `Correction` annotation is not EDCM C validity or external truth.

## Usage

Use the exact released-producer environment in [README](README.md), with
Python 3.12.14, NumPy 2.2.6 and one OpenBLAS thread. From the Stack root,
obtain the exact public source *outside Git*:

```sh
git clone https://github.com/HIT-SCIR/Molweni.git /tmp/molweni-source
git -C /tmp/molweni-source checkout 2eb681d7e610ee3fda4ab3b4cc364554bd17ee67
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests
python -m research.edcm.molweni_correction --source-root /tmp/molweni-source --verify research/edcm/evidence/molweni-correction-window-v1.json
python -m research.edcm.molweni_incremental --source-root /tmp/molweni-source --output /tmp/molweni-incremental.json
python -m research.edcm.molweni_incremental --source-root /tmp/molweni-source --verify /tmp/molweni-incremental.json
cmp /tmp/molweni-incremental.json research/edcm/evidence/molweni-role-subtraction-incremental-v1.json
```

The paired command itself fully reconstructs and compares the original report
bytes before emitting a separate aggregate. Supply a new output path; any
existing destination or alias is refused, and exclusive creation protects files
that exist by write time. Never commit raw source data,
speaker handles, row-level scores or source-derived identifiers.

## hmmm

Fresh empirical replication remains open. Independently authored compatible
labels and source custody, disjoint source-dialogue/speaker membership where
identifiable, adjudication, sampling and stopping plan, higher-level
resampling unit when required, and an accepted effect threshold must be
frozen before any fresh outcome is examined. No retuning on this public test.

GPT generated from context and prompt by Erin Spencer.
