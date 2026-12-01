# EDCM: numerical identification of the eleven origin coefficients

**Standing:** Stack-local geometric coordinate research. Distinguish
coordinate identification, source representation, measurement semantics and
empirical validation. No coefficient operator is canon-selected.

## Direct answer

**A recursive native field supplies an eleven-column numerical coordinate system;
the root additive, ordinal, and paired fields do not.** The recursive system
recovers known coordinate vectors with a dual-basis solve, not by independent
origin dot products. It is strongly ill-conditioned. Reconstruction alone
cannot validate a metric or identify coefficients in a rank-deficient view.

## Exact scope

The [frozen protocol](ORIGIN_COEFFICIENT_PROTOCOL.json) binds the existing
Stack #137 reference tree `f8d30093fc966adf7ccb26afe25fc0eb6a6deb93`, the
historical epicycle instrument SHA-256
`0435305b99b44eba2d37d5eaf24dfa4b67f5bea3b47276992af2523958121458`,
and its exact existing producer graph
`ac4adab9c75b01a0a1a70bd0ea5c64841ff99b65c9fb83980755c0e4b50ef7dd`.
EDCM `acadaae9`, UCNS `1edfa593`, released UCHC 0.2.0a3
(source `e8f57c7b`, wheel SHA-256 `ff5341a8…`) and the frozen historical
pins remain unchanged. A5 release qualification is separate. METAPAT's
[domain restraint](https://github.com/The-Interdependency/metapat/blob/0da0efda82ff5220e52f90874918a33c6b5bff1b/DOMAIN_RESTRAINT.md)
at `0da0efda` is the conceptual boundary: a structure or formula does not
transfer a domain term or evidence standard.

All eleven origin columns use the common sorted support of parent-local
ordinal-depth addresses and roles. Each native complex value contributes
two real coordinates. For each view, `A` is the matrix of source-derived
columns; `D` is their diagonal norm matrix and `B = A D⁻¹` has unit columns.
Observation `x` aligns to this support numerically, preserving its structural
missing addresses and full norm outside that support independently.

Fixed candidates: signed dot products `Bᵀx`; cosine; unit-column dual
`B⁺x`; raw-column dual `A⁺x`; relative dual `B⁺x / ||full_x||`;
ridge filters `s/(s² + λ)` with λ = 10⁻⁶ and 10⁻³; and truncated SVD with
relative cutoff 10⁻³. The unregularized pseudoinverse cutoff is 10⁻¹⁰.

When defined, every record carries eleven signed raw coefficients, basis
units, reciprocal, full pairwise ratio matrix and complete residual. For a
reconstructed support vector `M c`, the reported residual is

```text
sqrt(||target_on_support - M c||² + ||target_off_support||²)
```

Relative residual uses the full target norm. The normalized operators refuse
a zero full field. A coefficient magnitude at or below
`10⁻¹² max(1, maxabs(c))` is an explicitly typed undefined denominator,
not a neutral value. Zero numerators remain numeric; no signed coefficient
is clipped. Ratios are basis-relative; the raw and normalized coefficient
families need not have the same ratios.

## Identification and conditioning

One-hot witnesses test every native unit origin. Error is the maximum
Euclidean coefficient-vector difference from the intended one-hot vector,
using unit-column coordinates.

| View | Dimensions | Rank | Nullity | Retained condition | Direct max error | Dual max error |
|---|---:|---:|---:|---:|---:|---:|
| Additive | 2 | 2 | 9 | 187,889 | 3.162 | 0.9534 |
| Ordinal | 2 | 2 | 9 | 1,087 | 3.162 | 0.9532 |
| Paired | 4 | 4 | 7 | 206,636 | 3.162 | 0.9175 |
| Recursive | 118 | 11 | 0 | 25,414 | 3.134 | 8.74e-14 |

The full eleven-column condition number is typed unavailable for the
deficient views. Each has an explicit unit-norm right-nullspace witness:
different coefficient vectors yield the same field to the frozen numerical
tolerance. Ordinary direct projections are **FALSIFIED as coordinate
inverses** for all four views. Numerical eleven-coordinate identification
**SURVIVED** only in the recursive field at the frozen threshold.

At the recursive rank threshold sweep, rank is 11 for relative cutoffs up to
10⁻⁶; it falls to 9 at 10⁻⁴, 6 at 10⁻³, and 4 at 10⁻². Conditioning is
relative to the declared normalization and cutoff, not a geometry-independent
property. An independent synthetic column-scaling witness confirms that
raw and normalized matrices can even have different numerical rank at the
same relative cutoff.

Raw-column and unit-column least-squares reconstructions match for **all 55
controlled native graphs** in all four views. For full-rank recursive
coordinates, the expected conversion `c_B = D c_A` also matched at the
frozen relative tolerance. For the deficient views, these two minimum-norm
representatives differ, even where residuals are essentially zero. Across
the native fixtures, the maximum unit-coefficient differences are 6,434
(additive), 7.70 (ordinal), and 9,619 (paired), while corresponding
reconstruction differences remain below 4.3e-11. This is a concrete
demonstration that reconstruction is not coordinate identification.

## Perturbations and regularization

A fixed mathematical control constructs observation `x = B v_max`.
Perturb only the direction of the smallest retained left-singular vector,
by relative observation magnitude ε = 10⁻¹², 10⁻¹⁰, 10⁻⁸, and 10⁻⁶.
Predict dual relative coefficient change `ε κ_retained` and compare; the
declared epsilon >= 10⁻¹⁰ predictions survived in every view.

At ε = 10⁻⁶:

| View | Relative coefficient change |
|---|---:|
| Additive, retained subspace | 18.789% |
| Ordinal, retained subspace | 0.1087% |
| Paired, retained subspace | 20.664% |
| Recursive | 2.5414% |

For recursive coordinates, the fixed regularized operators demonstrate the
expected tradeoff, not a winning metric:

| Operator | Amplification (relative change / ε) | Max unit-origin error |
|---|---:|---:|
| Unregularized dual | 25,414 | 8.74e-14 |
| Ridge λ=10⁻⁶ | 419.7 | 0.813 |
| Ridge λ=10⁻³ | 0.427 | 0.916 |
| Truncated SVD 10⁻³ | approximately 0 (discarded direction) | 0.895 |

The frozen receipt retains actual coefficient and residual vectors for the
mixed-sign, baseline and each perturbed signal. Regularization discards or
shrinks weak coordinates; it does not establish that those coordinates
ought to be absent semantically.

## Native radius, orientation, order, and history

All 22 reconstructed native radius variants retained exact source/member order,
scaled the root placed and additive expressions exactly, and matched the
predicted parent-local scale. For the additive, ordinal and paired views,
root radius scaling is a uniform coordinate scale. For recursive native
fields the nested child frames retain their own radii. Treating the whole
recursive field as a globally scaled vector is **FALSIFIED** by all 22
cases: observed absolute field differences from that incorrect global rule
range from 7.94 to 19.35. The corresponding signed dual coefficient errors
range from 505.1 to 1,072.7.

Every uniform *mathematical* coordinate scale (+0.5, +2, −1) obeyed the
declared linear and normalized operator covariance. Simultaneously rotating
observation and basis in every local complex coordinate plane by a turn of
1/7 retained the coefficients within tolerance. These are mathematical
coordinate comparisons, not a new UCNS native graph operation.

Reversing every one of the eleven origin term orders preserves the exact
additive field and all its coefficients. Ordinal, paired, and recursive
fields distinguish all eleven reversals; their signed dual coordinates
also distinguish all eleven. The two existing matched-final-round history
fixtures retain identical final-round coefficients on either side while
full-prefix coefficients differ in all four views. Thus history retention
makes a difference at the coordinate level, without validating the
semantic direction.

## Source reconstruction versus geometric projection

All 55 native fixture packets were constructed and replayed using the exact
released geometry, including 11 origins, 11 reversals, 22 radius variants,
one exact additive-zero cancellation, two Unicode probes, and eight
history/round packets. Cancellation retains a nonzero placed endpoint
despite additive zero; additive normalized coefficients and ratios remain
typed unavailable.

The 118-dimensional recursive field contains much more than the eleven
origin directions. Full signed-dual relative reconstruction residual was
43.5% on one Unicode/CRLF probe, 37.4% on the repeated astral-glyph probe,
and 93.3% on the native cancellation control. Lower-dimensional views can
show nearly zero residual yet have nonunique arbitrary coefficients.
Preserve the full native graph, outside-support field norm, and residual;
do not replace them with the eleven coordinates alone.

## Evidence and verification

- [Complete receipt](evidence/origin-coefficients-v1.json.gz) and
  [compact summary](evidence/origin-coefficients-v1-summary.json).
- Receipt payload digest:
  `b757816d0d937687648adeba7d220587ea8570f71a9014a4624564373b931340`.
- Protocol frozen before first native score computation. Independent review
  strengthened exact protocol-byte binding, rank/units gating, finite input
  validation, all-native projection comparisons and output preflight; all
  original native coefficients, matrix results, scale/reversal controls,
  mathematical witnesses, and hypothesis dispositions stayed byte-identical.
- **79 integrated Stack EDCM tests passed**, including 14 new coefficient
  witnesses. Both new Python ratio seals passed. Complete receipt and
  summary independently replayed byte-identically.
- Independently recomputed all 1,758 defined native operator coefficient
  vectors using least-squares or augmented ridge calculation; two
  normalized-zero records correctly retain typed unavailability. All
  native denominator statuses, ratios, inverses and residuals agreed;
  maximum independent residual difference was 3.64e-12. This checker
  independently inspected the first complete receipt's numerical content,
  which remained unchanged in the final receipt.

## Replay and use

Run in the unchanged historical a3 producer environment described in
[the EDCM research README](README.md). The exact numeric identity is
Python 3.12.14, NumPy 2.2.6, mpmath 1.3.0, Linux x86-64, one OpenBLAS
thread. Resource preflight: 14 GiB free disk, over 8 GiB available memory;
this small deterministic instrument ran without a network or external corpus
once the producer environment was installed.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
WORK="$(mktemp -d)"
python -m pytest -q research/edcm/tests
python -m research.edcm.origin_coefficients --output "$WORK/receipt.json" \
  --summary "$WORK/summary.json"
python -m research.edcm.origin_coefficients --verify "$WORK/receipt.json" \
  --summary "$WORK/summary-repeat.json"
cmp "$WORK/summary.json" "$WORK/summary-repeat.json"
gzip -dc research/edcm/evidence/origin-coefficients-v1.json.gz > "$WORK/frozen.json"
cmp "$WORK/frozen.json" "$WORK/receipt.json"
```

All output destinations must be new files outside Git repositories. The CLI
preflights both output and summary paths and refuses overwriting. Full raw
eleven-coefficient vectors, ratios and reciprocal statuses are available
inside `native_fixtures[].views[view].operators[operator]` of the complete
receipt; axis order is explicitly bound at its root.

## hmmm

This establishes numerical identifiability and its stability limits; the
specific coefficient-to-semantic-metric assignment requires separately
predeclared, role/window-aware, independently labelled empirical contrasts.
Neither smallest geometric residual nor largest numerical rank chooses an
EDCM metric. Preserve signed O, typed absence, historical pinning and the
separate A5 migration boundary.
