# ANLI R1 C-origin direction: bounded cross-domain falsifier

The [frozen protocol](ANLI_C_ROLE_PROTOCOL.json) asks whether the unchanged
Molweni C-origin score direction transfers from dialogue correction/comment to
independently authored premise/hypothesis contradiction/entailment labels.
This is *nonconversational* annotation evidence, not a second Molweni
replication or a direct measure of EDCM constraint strain.

The ANLI annotation release at
[facebookresearch/anli@b5ce27af](https://github.com/facebookresearch/anli/tree/b5ce27af54a53bd495af7260fdc485000eed15f8/anlizinganli)
provides one exact R1 development CSV of 1,000 pair occurrences. Every row
is accounted for: 333 contradiction, 334 entailment and 333 neutral.
The 667 eligible contradiction/entailment pairs occupy 618 exact-context
bootstrap clusters and 1,285 distinct endpoint texts. Neutral is inventoried
but excluded from the frozen binary contrast. There is no separate held-out
test or independent label blinding; no fitting, calibration, threshold
selection, or direction reversal is permitted on these rows.

## Results

| Frozen score (higher = contradiction) | AUC | 95% context-cluster percentile interval |
|---|---:|---:|
| C hypothesis minus premise cosine (primary) | 0.449947 | [0.407961, 0.493293] |
| Hypothesis-only C cosine | 0.447906 | [0.406245, 0.491179] |
| Premise-only C cosine | 0.495464 | [0.454769, 0.534443] |
| Role-reversed C difference | 0.550053 | [0.506707, 0.592039] |
| Maintained hypothesis marker proxy | 0.500000 | [0.500000, 0.500000] |
| Hypothesis scalar length | 0.588800 | [0.545440, 0.628858] |

**FALSIFIED_DIRECTION.** The primary direction's interval lies entirely
below chance. The opposite sign and hypothesis length show descriptive
associations only; no change to the frozen primary score is made. In
particular, length has a stronger descriptive AUC than the reversed
geometry, so the opposite sign would not establish a useful independent
C measurement even if proposed. Exact-context resampling accounts for
shared identical contexts, not dependence among different passages or
annotators (all 2,000 draws defined). This falsifies positive-direction
transport for the tested contrast, not every possible C construction.

The [sealed receipt](evidence/anli-c-role-v1.json) binds protocol, instrument,
the imported native evaluator, the fixed Molweni scorer and the unchanged
a3 producer graph. All endpoint strings recover exactly through native
replay; only aggregate scores, inventory, complete-input file hashes and
one aggregate evidence-chain hash are emitted. The protocol and instrument
were committed before scoring in local freeze commit `bf2e501`. The
first receipt SHA-256 identity was
`bae063d33a05131c0fed3aaee6d78e1dfa4c93ed7482c3adac4f536c5ea5de50`,
reproduced by a full independent run. Output-only hardening in local commit
`a91e2ae` guards the source checkout and creates aggregate files exclusively.
The regenerated receipt identity is
`42b7bd453b0fe9d8a9182c06c20f1b4aa6592233a9d8c2e71651036c6b659f65`;
only the instrument and receipt hashes changed, and the evidence-chain
digest and all statistics remained identical. A full independent rerun of
the guarded instrument reproduced the final receipt bytes exactly.

## Usage and source boundary

For noncommercial research only, obtain the pinned ANLI source independently,
and follow its CC BY-NC 4.0 license. The source is attributed to [Nie et al.,
Adversarial NLI](https://arxiv.org/abs/1910.14599) and
[Williams et al., ANLIzing the ANLI Dataset](https://arxiv.org/abs/2010.12729).
No ANLI row, excerpt, instance identifier, row-level label or score is copied
into Stack. Run from the same released-producer environment as the original
EDCM epicycle projection:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests/test_anli_c_role.py
python -m research.edcm.anli_c_role --source-root /path/anli --output /tmp/anli.json
python -m research.edcm.anli_c_role --source-root /path/anli --verify /tmp/anli.json
```

Use a new output path outside the source checkout; existing evidence cannot
be overwritten. The complete initial run took approximately 109 seconds
with one BLAS thread,
Python 3.12.14, NumPy 2.2.6, and the exact UCNS/EDCM/UCHC-a3 producers.
No EDCM canon, C readout, producer pin or corpus admission is changed.

**hmmm:** whether a directed interaction instrument that survives synthetic
checkerboard counterexamples can outperform length and other controls on a
fresh, independently admitted and labelled conversational corpus remains open.
