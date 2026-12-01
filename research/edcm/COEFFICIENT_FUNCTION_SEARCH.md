# Exact synthetic coefficient-function discovery

**Standing:** mathematical synthetic witness for Stack-local EDCM research, not a
measurement calibration or semantic definition of an EDCM metric.

This experiment asks a prior question to choosing a distance score: can an
instrument recover coefficients from independent variations, then recognize the
function producing those coefficients? It deliberately gives the instrument
known response laws over eleven abstract channels K01–K11. These names are not
the eleven EDCM metric-origin axes.

The [frozen protocol](COEFFICIENT_FUNCTION_SEARCH_PROTOCOL.json) and
[instrument](coefficient_function_search.py) bind the operator family, rational
discovery and held-out grids, controls and exact recovery rule. The frozen
local commit `ff74f13` preceded all coefficient outcomes. The protocol SHA-256
is `8c3799b897d63d04f0699758e82d3c782221f135b2e383294f11e5fef8a6e051`;
instrument SHA-256
`d10be195ccf277d447f6026923d168e6593523eddf9e9c641c8599316f5c58d8`.
Python 3.12.14, exact standard-library Fraction arithmetic, no native producer
or corpus labels. The Stack reference tree is PR #137's
`024d7bc7c44772d76952c0ba7af3dd438b6234b5`; current skill-lib and METAPAT
domain-restraint source identities are in the protocol. No authority transfers.

## 1. Independent interventions versus fitting a score

Let the synthetic state be the exact directed endpoint pair with radii
`ra, rb`, relative orientation `(c,s)`, and a known probe-coordinate vector
`u`. The deliberately supplied response is

```
Y(state,u) = B(state) + sum_i beta_i(state) * u_i
beta_i(state) = [Y(state,+h*e_i) - Y(state,-h*e_i)] / (2*h)
```

Both rational step sizes 1/2 and 1/7 recover all eleven coefficients at every
one of 63 discovery and 36 disjoint held-out states exactly. In total 4,356
scalar response evaluations produce 2,178 coefficient estimates across both
step sizes, before additional control trajectories. Every plus/minus reading
and coefficient estimate is retained in the receipt.

This first step assumes a controllable response and independent probe axes.
A single all-ones probe has rank one, not eleven. In the exact control,
changing K01 from 3/2 to 5/2 and K02 from 1 to 0 leaves the same aggregate
coefficient sum, -1009/420. Those are distinct coefficient vectors that
cannot be distinguished by that probe.

Adding a hidden cubic term in the first probe coordinate causes the centered
estimate of K01 to become 7/4 at h=1/2 and 149/98 at h=1/7, although the
synthetic linear reference is 3/2. Step invariance fails, which should be an
observable failure condition of any proposed linear measurement scheme.

## 2. Search the functions, not weights against existing metric scores

The observer calculates the Cartesian dot and signed wedge and derives
normalizations from exact radius-product T=ra*rb. The simulator supplies its
reference functions via an independent rational relative-angle parameter; it
does not call the search feature extractor.

The instrument searches the fixed family sequence using exact rational
equality, not optimization. Each family is an admitted set of functions
(including nonlinear functions of geometric variables), within which it solves
for a representation of the observed per-state coefficient. A fitted
representation is not a law outside the declared family. Inconsistent
equations produce explicit failure rather than approximate coefficients.

| Function family | Feature rank / columns | Exact coefficient rules on discovery | Held-out exact rules |
|---|---:|---:|---:|
| Constant | 1/1 | 1/11 | 1/11 |
| Endpoint radial | 3/3 | 2/11 | 2/11 |
| Raw bilinear (dot/wedge) | 5/5 | 4/11 | 4/11 |
| Normalized angular | 7/7 | 6/11 | 6/11 |
| Normalized scale | 9/9 | 7/11 | 7/11 |
| Mixed angular/scale | 15/15 | 10/11 | 10/11 |
| Magnitude-only negative control | 9/9 | 4/11 | 4/11 |
| Algebraically redundant | 16/18 | 10/11 | 10/11 (nonunique representation) |
| Discovery-null alias | 15/16 | 10/11 | 10/11 for zero-free-variable representatives only |

The first exact candidate-family representative for each channel is listed
below. Held-out error is zero at every held-out point for each recovered
representative. These are exact mathematical recoveries of the intentionally
declared synthetic laws, not empirical linguistic discoveries.

| Channel | Recovered coefficient-generating rule |
|---|---|
| K01 | 3/2 |
| K02 | (ra+rb)/2 |
| K03 | c |
| K04 | s |
| K05 | (ra/rb-rb/ra)/2 |
| K06 | T*c |
| K07 | T*s |
| K08 | c*(ra/rb+rb/ra) |
| K09 | s*(ra/rb-rb/ra) |
| K10 | c*ra+c*rb+s*ra-s*rb |
| K11 | No exact member of searched families, including diagnostic extensions |

K11's disclosed synthetic reference is
`1/(2+c^2+(ra/rb)^2)`. It genuinely lies outside the admitted candidate
library in this evaluation; no approximate fit or semantic claim substitutes
for the missing family. Magnitude-only processing cannot recover K04, K07 or
K09's sign-sensitive rules.

## 3. Actual raw coefficient trajectories

The base fixture is ra=2, rb=3, relative unit direction (3/5,4/5). Values
below are exact, not rounded or aggregated. The full receipt retains every
channel in every state, every signed change, inverse, ratio to base, and
all 121 ordered inter-channel ratios for the nine deliberate transformations.

| Variation | K02 | K03 | K04 | K05 | K06 | K07 | K08 | K09 | K10 | K11 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | 5/2 | 3/5 | 4/5 | -5/12 | 18/5 | 24/5 | 13/10 | -2/3 | 11/5 | 225/631 |
| Both radii x2 | 5 | 3/5 | 4/5 | -5/12 | 72/5 | 96/5 | 13/10 | -2/3 | 22/5 | 225/631 |
| Radius a x2 only | 7/2 | 3/5 | 4/5 | 7/24 | 36/5 | 48/5 | 5/4 | 7/15 | 5 | 225/931 |
| Endpoint swap | 5/2 | 3/5 | -4/5 | 5/12 | 18/5 | -24/5 | 13/10 | -2/3 | 11/5 | 100/461 |
| Reflection | 5/2 | 3/5 | -4/5 | -5/12 | 18/5 | -24/5 | 13/10 | 2/3 | 19/5 | 225/631 |
| Same direction | 5/2 | 1 | 0 | -5/12 | 6 | 0 | 13/6 | 0 | 5 | 9/31 |

K01 is constantly 3/2 in every variation. Common scaling leaves K03/K04
unchanged but multiplies K06/K07 quadratically. K04 and K07 change sign
under both endpoint swap and reflection; K05 changes sign under swap only.
K09 is a product of two swap-odd terms and is therefore swap-even, while
reflection alone reverses its sign. This demonstrates why a relationship
can require distinct covariance and invariance rules rather than a universal
magnitude or sign choice. The full vector is globally rotation-invariant
in this declared synthetic system.

For example, K07/K04 = 6 at base and 24 under common radius doubling. K04's
inverse is 5/4 at base and -5/4 at endpoint swap; at same direction K04
is exactly zero, so its inverse is **undefined**, not zero. The zero-radius
boundary separately has a measured raw dot/wedge of 0 but undefined normalized
direction and two-radius ratios; no coefficient vector is fabricated.

## 4. Identifiability is not goodness of fit

Two exact nullspace mechanisms were observed:

- **Algebraic redundancy:** c^2+s^2=1 and c_via_raw=c give two globally
  redundant columns. Their null combinations cannot be separately identified
  from any positive-radius pair, even though predictions can remain identical.
- **Finite-observation alias:** adding the feature
  `(ra-1)*(ra-2)*(ra-3)` produces zero on all 63 discovery points. A
  function K03=c and another K03=c+that feature predict identical discovery
  values, yet the second gives nonzero exact errors on all 36 held-out points,
  with maximum absolute error 24. Additional sampling can reject that alias
  but cannot establish uniqueness among unrestricted functions.

Thus a full-rank declared family supports identification **within that family**;
a discovery-null function can extend it. A genuine EDCM measurement program
must freeze its admissible candidate functions and interventions, then expose
raw readouts, rank, invariances, errors and counterexamples. It must not
retrospectively reinterpret a score fit as discovery of the structure being
measured.

## Evidence and replay

The [compressed complete receipt](evidence/synthetic-coefficient-function-search-v1.json.gz)
contains all raw scalar probe values and exact coefficients, every family
solution or inconsistency, held-out signed residuals and predictions, nullspace
vectors, typed absences and raw trajectories. Internal receipt SHA-256:
`a1f681023c58d9c160a7b25ef00ff9064b32bca4b27b9fa2107abdd10a54fe2e`.

From Stack root:

```sh
python -m pytest -q research/edcm/tests/test_coefficient_function_search.py
WORK="$(mktemp -d)"
python -m research.edcm.coefficient_function_search --output "$WORK/new.json"
python -m research.edcm.coefficient_function_search --verify "$WORK/new.json"
gzip -dc research/edcm/evidence/synthetic-coefficient-function-search-v1.json.gz > "$WORK/sealed.json"
cmp "$WORK/new.json" "$WORK/sealed.json"
python -m research.edcm.coefficient_function_search --verify "$WORK/sealed.json"
```

Five focused tests passed. Initial generation took approximately 0.42 seconds
and separate complete replay 0.44 seconds. The receipt records no floating
tolerance, corpus-derived score, or canon selection.

**hmmm:** real EDCM coefficients have not been measured by these synthetic
interventions. The unknown is how to independently intervene on an
appropriately declared relationship, then measure its genuine coefficient
response. Actual native construction, representational invariants and
source-authored semantic measurements must qualify that boundary separately.

GPT generated from context and prompt by Erin Spencer.
