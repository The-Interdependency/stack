# Transparent coefficient functions over native speaker trajectories

This Stack-local experiment consumes the existing eleven-origin native
projection without fitting a maintained EDCM metric, choosing canon, or
inferring author intent from geometric sign. The [protocol](TRAJECTORY_COEFFICIENT_PROTOCOL.json)
freezes five controlled authored synthetic dialogue fixtures with explicit
synthetic task states (not proxy labels), and four derived controls. Its
[receipt](evidence/trajectory-coefficients-v1.json) preserves 9 cases, 27
aligned rounds, 53 observed speaker slots, and one explicitly absent speaker.

## Fields and candidate functions

Axis order in all arrays is **C, R, F, E, D, N, I, O, L, P, κ** (serialized
`kappa`). Each speaker's exact raw utterance closes through the released
native scalar/run/sequence construction and independently recovers its source
before recursive field projection. Raw signed coordinates are the simultaneous
unregularized eleven-origin solve, not eleven independent origin cosines.
Each receipt round preserves ordered source speaker identities, supplied
roles, explicit authored state, native graph receipts, raw coordinates
`q`, `abs(q)`, `sign(q)`, and projection energy fraction.
The joint-round geometry closes observed utterances in source order with
literal LF separators; roles and IDs remain separate data.

Every operation below is coordinate-wise, for each of the eleven axes.

| Candidate | Function / boundary |
|---|---|
| Static | `q_t` |
| Previous coordinate | `q_(t-1)`, immediately previous aligned observation |
| Change | `q_t - q_(t-1)` |
| Signed ratio and inverse ratio | `q_t/q_(t-1)` and `q_(t-1)/q_t` |
| Inverse coordinate | `1/q_t` |
| Normalized change | `(q_t-q_(t-1))/(abs(q_t)+abs(q_(t-1)))` |
| Previous recurrent state | `r_(t-1)` |
| Recurrent half | `r_t=(q_t+r_(t-1))/2`, seeded by the first observed coordinate |
| Role contrast | `d_t=q_(speaker,t)-q_(counterpart,t)` |
| Contrast change | `d_t-d_(t-1)` |
| Role recurrent half | `u_t=(d_t+u_(t-1))/2`, seeded by the first paired contrast |
| Native prefix | Reconstruct the exact contiguous ordered speaker-history geometry and project its field at that scale |

The half-weight is frozen, transparent, and unoptimized. A role-coupled state
is not an inferred conversational relationship or a remedy for the prior
balanced-checkerboard separability counterexample. Division uses a declared
relative denominator guard at 1e-12 of the largest absolute divisor
coordinate and emits a typed `{status:"NA",reason:...}` for an unavailable
operand, not a fabricated zero. The returned signed ratio does not inspect
language proxy labels. An absent speaker does not equal refusal or silence.
Speaker-specific recurrence and prefix restart after an unobserved aligned
round; paired contrast/state separately restarts after an unobserved counterpart.
An independently observed speaker can retain its own contiguous history.

## Falsification evidence

### History and state

The direct route and two detours reach identical terminal utterances and the
same explicitly authored outcome. The early detour has the same immediately
preceding round as the direct route; the late detour differs immediately before
the terminal round.

| Distinction at identical terminal observation | Early detour | Late detour |
|---|---|---|
| Responder static coordinate or inverse | Collides | Collides |
| Responder first difference, ratios, normalized difference | Collides | Distinguishes |
| Responder own recurrent half | Distinguishes | Distinguishes |
| Responder native prefix | Distinguishes | Distinguishes |
| Current role contrast | Collides | Collides |
| Role-contrast change, both perspectives | Collides | Distinguishes |
| Role recurrent half, both perspectives | Distinguishes | Distinguishes |

In both controlled paths the requester utterances are unchanged. Its own
static, one-step, recurrent and native-prefix data correctly remain unchanged;
only the role-coupled history is influenced by the changed counterpart.
These are bounded information-preservation distinctions, not evidence that
the direction or magnitude of any coefficient reflects the declared marker
state, or that half-weight optimizes such a relationship.

On three identical repeated rounds, both individual and role recurrent
coefficients remain stable, differences are zero, and all defined signed ratios
equal one (22 quotient entries per speaker). The accumulating native prefix
changes for both speakers despite stable current coordinates. Native prefix
therefore preserves additional structure but fails the proposed
constant-state coefficient invariance.

Speaker-ID renaming preserves all candidate values under the matching
permutation; paired contrast and its recurrence are antisymmetric. Reversing
natural round order preserves each aligned current observation and current
contrast, negates adjacent difference/normalized difference/contrast change,
and exchanges forward and inverse ratios. Individual and paired recurrences
and full native prefixes remain order-sensitive for both speakers. Every
missing-speaker boundary survives: typed unavailable fields, known previous
value at the missing slot, absent adjacent transition when the speaker
returns, restart of its own prefix/state, and restart of paired state
without resetting the continuously observed counterpart's own history.

### Native scale counterexample

It is essential to distinguish *algebraic scaling of measured coordinates*
from *native scaling of every construction radius*. Multiplying a complete
displayed recursive vector by 2 doubles its linear coefficient projection.
All twelve arithmetic coefficient functions survive the appropriate
homogeneity rule on the direct route (degree +1, 0, or -1 according to the
function). This proves arithmetic behavior, not a law of native construction.

By contrast, actually doubling the UCHC placement radius at every native
text and sequence closure preserves exact source recovery but does NOT
double the complete recursive coordinate vector. All six observed raw
coefficient vectors falsify the proposed 2× law, as do joint-round and native
prefix vectors; the raw projection fractions and expected 4× full squared
norm law also fail at all six utterances.

An independent Unicode probe first exposed this before scoring the authored
fixtures; its exact root additive resultant scales 4×. A diagnostic added
before the authored fixture run then witnesses the same split at all six
direct-route utterances: the six root additive coordinates scale 4×,
while the other 284 addressed planar coordinate occurrences scale 2×.
This is a mixed-degree native field, not a uniform vector multiplication.
Consequently coordinate ratios, normalization, recurrence and most other
naive scale laws fail under native radius rebuild. Root-only utterance-frame
scaling also fails the full-field 2× law. Sign preservation under all-depth
doubling and the local role-contrast change scaling in four *defined*
transitions survive these particular fixtures; neither implies general
invariance. Matching typed absences are counted separately from numeric
comparisons in the receipt.

This is a native geometric falsifier, not a bug to repair by silently rescaling
or using absolute coordinates. Any future coefficient normalization must
declare its scale-bearing roles and native recursive degree behavior first.

## Reproduction and current standing

From Stack, with the unchanged released-producer a3 environment:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests/test_trajectory_coefficients.py
python -m research.edcm.trajectory_coefficients --output /tmp/trajectory.json
python -m research.edcm.trajectory_coefficients --verify /tmp/trajectory.json
```

Use a new explicit output path; existing evidence is not overwritten.
Five focused tests pass, including a three-round order witness and sealed-receipt hash reconciliation. Complete generation and separate replay
reproduce byte-identical receipts in approximately two seconds each.
The protocol and authored fixtures were committed locally before evaluation
(`7d4d509`). The independent Unicode scale witness failed the stated
uniform-native-scale hypothesis; the retained post-probe scale diagnostic
(`5bb248e`) did not modify the authored fixtures, candidates, or hypotheses.
A later report-only count refinement (`576b364`) separately counts defined
numeric scale comparisons and matched typed absences; full case records
and protocol remain byte-equivalent. Independent review added only scope
clarification for the post-probe native diagnostic and additional receipt/order
witnesses; all scientific data are unchanged. Final replayed receipt identity:
`4c1422645c5c6ce2596db620e6c5e3285e048aae387f2304c668b0634770d68b`.

**hmmm:** Raw native coordinate preservation and transparent trajectory
state functions are useful candidate primitives. The existing eleven-origin
basis remains highly ill-conditioned (≈25,414), and a scale-aware native
measurement remains unresolved. No empirical scalar semantics, optimized
half-weight, normalization, or universal recurrence law is established.
Fresh independently held source-native labels and interaction-sensitive
falsifiers remain required before measurement promotion.
