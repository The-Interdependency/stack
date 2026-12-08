# Full native coefficient-function descriptive audit

**Standing:** Stack-local exploratory comparison (noncommercial research).
This is not an EDCM calibration, direction selection, measurement validity
result, or producer migration. All three source annotations and prior public
results were already available. Every formula and every source inclusion was
frozen before this new scoring pass; no model is fitted, no threshold is
selected, no sign is flipped, and no winner is chosen from these corpora.

## Scope and identity

The [protocol](COEFFICIENT_FUNCTIONS_PROTOCOL.json) binds the unchanged a3
producer graph and exact reference instruments and source adapters. The
admitted source cohorts (no pooling across source labels):

| Source | Positive / negative annotation | Counts |
|---|---|---:|
| [Molweni DP](MOLWENI_INCREMENTAL.md) | Correction / Comment | 51 / 1,046 |
| [STAC linguistic GOLD](STAC_CORRECTION.md) | Correction / Comment | 52 / 853 |
| [ANLI R1 dev](ANLI_C_ROLE.md) | contradiction / entailment | 333 / 334 |

All 2,669 eligible ordered relations and their exact source texts are included.
STAC has only five eligible exact-emitter-linked game components; ANLI is
nonconversational. These labels are not the same semantics merely because a
C-origin reference is shown. SwDA's 9,620 prior R/I edges are separately deferred
so the larger joint-construction experiment and its independent replay can finish
with the available shared resources. No coverage of those rows is claimed.

## Coordinates and fixed functions

For each exact source edge `(x, y)`, separately close and replay native geometry
of `x`, `y`, and the ordered sequence `[closed x, literal LF, closed y]` (not
flattened into one raw transcript). The producer returns 11 pseudoinverse
coefficients for each observation. Let the raw endpoint and joint coefficient
vectors be `x`, `y`, and `j` respectively; use the same notation for the separately
normalized family (each observation divided by its full recursive native norm).

The raw coefficients are oblique and poorly conditioned. They can be large,
negative or positive; **they are not probabilities or empirically calibrated
EDCM measurements**. The normalized family retains off-origin norm support
but is still an oblique coefficient representation. The earlier per-axis
origin cosine is shown as a **different** reference projection rather than
silently replaced with a coefficient.

| Function | Fixed formula, on each axis |
|---|---|
| Antecedent and response | `x`, `y` |
| Signed change | `y-x` |
| Absolute change | `abs(y-x)` |
| Bounded relative change | `(y-x)/(abs(x)+abs(y))`; absent when denominator is exactly zero |
| Product | `x*y` |
| Joint | `j` |
| Joint departure | `j-(x+y)/2` (arithmetic reference, not an asserted physical interaction) |

Whole-vector functions include coefficient-space L2 difference, dot product,
bounded relative L2 difference, and L2 joint departure. They are coordinate-space
operations only; the Euclidean norm of coordinates in this nonorthogonal basis
is not the full native geometric norm. Native recursive norm and projected
energy fraction are separately summarized.

The [aggregate receipt](evidence/coefficient-functions-v1.json.gz) records all
11 axes in both families, all fixed functions and prior reference cosine
summaries. Per source, per function and per class there are signed counts,
typed absence counts, mean, population SD, median, and a quantile vector ordered
as 0 / 5 / 25 / 50 / 75 / 95 / 100 percent. There are also raw mean and median
class gaps, exact pair counts (positive greater, tie, less/higher-direction
violation, absent), strict-separation failures, and AUC as a supplementary
normalized rank statistic. For signed change, count both classes' disagreements
with a predeclared zero-threshold directional convention; this is diagnostic,
not an adopted threshold.

Same-axis AUC differences relative to the frozen cosine delta and response
are recorded for all coefficient functions. This does not authorize searching
the receipt for an apparent better metric and declaring validation. There are
no inferential intervals or universal significance claims in this exploratory
audit. A future admissible experiment must specify candidate(s), labels and
acceptance gates before access to a genuinely independent source.

## Results from the frozen run

The complete aggregate receipt digest is `e0dd97120156b83f15c2bff5bdb83fd5e8ad906cee25f638f559b713361c5da3`. The exact
basis has 11 independent columns over 118 numeric
coordinates, but condition number **25,414.0**.
The run reconciled 4,566 endpoint occurrences by source task and 2,669 native
joint relations. All three designated C reference AUCs exactly reproduce the
previous sealed historical source experiments. Independent replay used two
workers rather than the three-worker original execution and reproduced the
canonical JSON bytes exactly. Five focused tests passed, including aggregate
conservation of every class sign/absence count and every pair comparison.
These are independent execution checks, not new independent empirical confirmation.

### Fixed C-origin reference and coefficient functions

Each cell below reports **positive-minus-negative mean gap / tie-aware AUC**.
Raw mean gaps preserve the actual uncalibrated coefficient scales; compare
direction within a defined cohort and function, not units between functions.
The complete receipt includes the corresponding classwise distributions,
exact greater/equal/less/absent counts, and pairwise raw summaries.

| Reference | Molweni | STAC | ANLI |
|---|---:|---:|---:|
| antecedent | -0.0016702 / 0.481 | +0.010531 / 0.511 | -1.7492e-05 / 0.495 |
| response | +0.0030369 / 0.573 | +0.04548 / 0.692 | -0.0012431 / 0.448 |
| signed_delta | +0.0047071 / 0.580 | +0.034949 / 0.632 | -0.0012256 / 0.450 |

**Raw coefficients**

| Fixed C function | Molweni | STAC | ANLI |
|---|---:|---:|---:|
| antecedent | +5.4189 / 0.500 | -51.442 / 0.449 | -2.7209 / 0.507 |
| response | +46.047 / 0.570 | -185.21 / 0.344 | +2.1791 / 0.547 |
| signed_delta | +40.628 / 0.553 | -133.77 / 0.395 | +4.9 / 0.515 |
| absolute_delta | -23.507 / 0.466 | -95.591 / 0.399 | -3.1208 / 0.485 |
| bounded_relative_delta | +0.054894 / 0.555 | -0.1026 / 0.388 | +0.0015921 / 0.527 |
| interaction_product | +24524 / 0.544 | -1.3885e+05 / 0.354 | +1020.8 / 0.534 |
| joint | +9.5923 / 0.522 | +96.781 / 0.686 | -29.785 / 0.474 |
| joint_minus_mean | -16.141 / 0.483 | +215.11 / 0.702 | -29.514 / 0.474 |

**Native-norm-scaled coefficients**

| Fixed C function | Molweni | STAC | ANLI |
|---|---:|---:|---:|
| antecedent | +0.046568 / 0.480 | -18.318 / 0.435 | -0.035647 / 0.467 |
| response | +0.70609 / 0.550 | -50.961 / 0.379 | -0.94089 / 0.418 |
| signed_delta | +0.65952 / 0.559 | -32.643 / 0.418 | -0.90525 / 0.423 |
| absolute_delta | +0.10109 / 0.480 | -37.497 / 0.398 | -0.89933 / 0.420 |
| bounded_relative_delta | +0.066589 / 0.569 | -0.11459 / 0.436 | -0.045426 / 0.434 |
| interaction_product | +4.2977 / 0.560 | -5330.1 / 0.353 | -2.5457 / 0.408 |
| joint | -0.034473 / 0.488 | -0.48851 / 0.543 | -0.13664 / 0.413 |
| joint_minus_mean | -0.4108 / 0.465 | +34.151 / 0.657 | +0.35163 / 0.584 |

### Every axis: signed role change

These tables show the signed `y-x` class means **positive / negative**
(with positive-minus-negative gap) in each family. They retain raw signed
coefficients rather than collapsing them to ranks.


**Raw**

| Axis | Molweni positive / negative (gap) | STAC positive / negative (gap) | ANLI positive / negative (gap) |
|---|---:|---:|---:|
| C | +70.07 / +29.44 (+40.63) | -2.118 / +131.6 (-133.8) | -302.9 / -307.8 (+4.9) |
| R | -23.14 / -9.423 (-13.71) | +8.637 / +1.153 (+7.485) | +268.2 / +271.7 (-3.548) |
| F | +1.54 / +0.4409 (+1.099) | -1.326 / +2.332 (-3.658) | +0.2834 / +0.5814 (-0.298) |
| E | -66.86 / -24.64 (-42.22) | -48.68 / -151.8 (+103.2) | -1442 / -1480 (+37.6) |
| D | +6.478 / +1.496 (+4.981) | -3.258 / -5.389 (+2.131) | -13.76 / -10.75 (-3.01) |
| N | +21.2 / +14.25 (+6.955) | +6.734 / +69.84 (-63.1) | -301.2 / -312.7 (+11.54) |
| I | -47.9 / -16.55 (-31.35) | +26.15 / -47.96 (+74.11) | +663.9 / +677.9 (-13.93) |
| O | -51.61 / -22.06 (-29.55) | -4.342 / -120.5 (+116.1) | +28.45 / +30.02 (-1.566) |
| L | +16.61 / +9.262 (+7.344) | +5.119 / +42.36 (-37.24) | -9.675 / -17.68 (+8.003) |
| P | +57.33 / +18.12 (+39.21) | +0.9133 / +69.92 (-69.01) | +293.1 / +305.2 (-12.03) |
| kappa | +16.17 / +0.7063 (+15.46) | +6.208 / +3.713 (+2.495) | +586.7 / +608 (-21.22) |

**Native-norm-scaled**

| Axis | Molweni positive / negative (gap) | STAC positive / negative (gap) | ANLI positive / negative (gap) |
|---|---:|---:|---:|
| C | +0.8788 / +0.2193 (+0.6595) | +15.44 / +48.08 (-32.64) | +6.428 / +7.333 (-0.9052) |
| R | -0.2139 / -0.02656 (-0.1874) | -3.427 / -8.157 (+4.729) | -2.483 / -2.85 (+0.3672) |
| F | +0.01428 / -0.0003017 (+0.01458) | +0.2226 / +0.8835 (-0.6609) | +0.1553 / +0.1802 (-0.02486) |
| E | -0.3349 / +0.04549 (-0.3804) | -20.32 / -55.57 (+35.25) | -10.15 / -11.41 (+1.268) |
| D | -0.136 / -0.1422 (+0.006249) | +2.874 / +5.508 (-2.634) | +2.324 / +2.662 (-0.3377) |
| N | +0.2695 / +0.1155 (+0.154) | +8.365 / +25.08 (-16.72) | +2.706 / +3.015 (-0.3094) |
| I | -1.011 / -0.3624 (-0.6489) | -1.945 / -12.89 (+10.95) | -0.1307 / -0.2704 (+0.1397) |
| O | -1.003 / -0.4539 (-0.5495) | -7.56 / -30.16 (+22.6) | -1.452 / -1.661 (+0.2091) |
| L | +0.3625 / +0.1997 (+0.1627) | +2.683 / +10.25 (-7.572) | +0.235 / +0.1689 (+0.06611) |
| P | +0.9413 / +0.3189 (+0.6224) | +5.045 / +19.56 (-14.52) | +2.329 / +2.725 (-0.3964) |
| kappa | +0.2384 / +0.0849 (+0.1535) | -1.234 / -2.267 (+1.034) | +0.116 / +0.2048 (-0.0888) |

### Directional violations (not a learned threshold)

For the C signed-delta comparison, a strict lower positive-labelled score
than a negative-labelled score is counted as a direction violation; equality
is separately counted. All-pairs denominator is the Cartesian product of the
two observed classes. A zero threshold is diagnostic only.

| Family / source | Lower positive pairs / all pairs | Ties | Positive nonpositive / positive | Negative positive / negative |
|---|---:|---:|---:|---:|
| raw / molweni | 23,851 / 53,346 | 12 | 21 / 51 | 556 / 1046 |
| raw / stac | 26,823 / 44,356 | 0 | 32 / 52 | 503 / 853 |
| raw / anli | 53,929 / 111,222 | 0 | 329 / 333 | 1 / 334 |
| norm_scaled / molweni | 23,519 / 53,346 | 12 | 18 / 51 | 561 / 1046 |
| norm_scaled / stac | 25,803 / 44,356 | 0 | 23 / 52 | 526 / 853 |
| norm_scaled / anli | 64,209 / 111,222 | 0 | 11 / 333 | 328 / 334 |

All bounded-ratio denominators were nonzero in these cohorts. Synthetic
zero-denominator tests remain necessary: denominator zero is typed absence,
not a fabricated neutral coefficient.

### Cross-source direction census (all 11 axes, no candidate selection)

The following counts classify each fixed per-axis function by whether its
axis-specific AUC is above 0.5 on **all three** sources, below 0.5 on **all
three**, or mixed/equal. These are descriptive signs, not significance tests.
No direction is flipped to manufacture a survivor.

| Family / function | All > 0.5 | All < 0.5 | Mixed or equal |
|---|---:|---:|---:|
| raw / antecedent | 1 | 4 | 6 |
| raw / response | 0 | 0 | 11 |
| raw / signed_delta | 0 | 0 | 11 |
| raw / absolute_delta | 0 | 6 | 5 |
| raw / bounded_relative_delta | 0 | 0 | 11 |
| raw / interaction_product | 1 | 0 | 10 |
| raw / joint | 2 | 1 | 8 |
| raw / joint_minus_mean | 0 | 0 | 11 |
| norm_scaled / antecedent | 3 | 5 | 3 |
| norm_scaled / response | 0 | 0 | 11 |
| norm_scaled / signed_delta | 0 | 0 | 11 |
| norm_scaled / absolute_delta | 0 | 10 | 1 |
| norm_scaled / bounded_relative_delta | 0 | 0 | 11 |
| norm_scaled / interaction_product | 0 | 0 | 11 |
| norm_scaled / joint | 1 | 2 | 8 |
| norm_scaled / joint_minus_mean | 1 | 0 | 10 |

The signed coefficient delta has mixed directions for **every axis** in
both families; raw and norm-scaled C mean gaps even disagree in ANLI.
The ordered joint construction does not repair this generally: the raw C
joint departure is descriptively stronger than the fixed endpoint-delta
reference in STAC but not Molweni or ANLI. This contrast is reported because
joint departure was frozen before the new run, not selected after it.
Nothing here qualifies a transportable sign convention or interaction metric.
The whole-vector functions and native norm/fraction distributions are likewise
retained in the receipt.

## Replay

Obtain each pinned source independently according to its source/attribution and
license boundary, then use the existing a3 producer environment. Do not include
licensed source data in the repository, generated output or logs. A fresh
aggregate file is written exclusively and cannot replace an existing file or
source checkout. The gzip is a compact container for canonical JSON; decompress
for numeric inspection.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests/test_coefficient_functions.py
python -m research.edcm.coefficient_functions \
  --molweni-root /path/Molweni --stac-archive /path/stac-linguistic-2018-05-04.zip \
  --anli-root /path/anli --workers 3 --output /tmp/coefficient-functions.json.gz
python -m research.edcm.coefficient_functions \
  --molweni-root /path/Molweni --stac-archive /path/stac-linguistic-2018-05-04.zip \
  --anli-root /path/anli --workers 3 --verify /tmp/coefficient-functions.json.gz
```

Only aggregate class/function statistics and complete-input/producer/code and
aggregate native evidence-chain hashes are retained. No corpus rows, graph
records, participant handles, source-derived per-record identifiers, or individual
scores are distributed.

## hmmm

The measurement question remains: which derived coefficient constructs preserve
the distinctions required by owned EDCM semantics, including nonseparable
interaction, under an independently held design? This descriptive audit supplies
failure-sensitive candidate evidence, not the answer.
