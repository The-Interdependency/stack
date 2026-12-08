# Constraint ledger — separate, source-bound relation evidence

**Standing:** controlled Stack-local candidate. This ledger represents the
admitted constraints that can materially change a stipulated relation decision.
It does not affix constraint glyphs to a participant or central gonol, alter
UCNS/UCHC construction, infer EDCM ratios, or claim actual participant beliefs.

## How much context?

The [frozen protocol](CONSTRAINT_LEDGER_PROTOCOL.json) admits exact stated
spans with a declared local interpretation, and independently source-stipulated
world bindings from the prior
[omitted-state collisions](COEFFICIENT_RELATION_PROTOCOL.json). Every constraint
keeps its exact source file hash and pointer, case/world ID, participant/round/world
scope, effective interval, admission status and optional explicit supersession.

For an admitted fact, retain the ordered pair's exact texts, participant roles and
visible-pair digest, remove that fact alone, then evaluate each distinct
source-authorized alternative value of that same key. Alternatives are **only
counterfactuals**, not admission to the original world. Stated values are never
changed against fixed source text.

- **Outcome-relevant:** at least one alternate changes a defined relation label.
- **Completeness-required:** removal makes the relation unresolved, even if
  no alternate outcome is available.
- **Distractor-witnessed:** removal and the stipulated alternative both
  leave the relation unchanged; keep as background, not material input.
- **Unresolved/hypothesized:** not admitted; cannot complete a missing key.

Quantity is the number of materially applicable admitted inputs for this
local decision. Enumerate inclusion-minimal sufficient admitted subsets.
**Unknown total context remains null.** Neither silence nor an empty
ledger establishes that no other constraints exist.

| Exact visible pair | Independently stipulated material context | Local minimum (stated + contextual) |
| --- | --- | ---: |
| C: “It is ready.” / “It is not ready.” | Same machine → contradiction; different machines → no logical contradiction | 4 (2 + 2) |
| R: “Please do that.” / “I won't do that.” | Declined action matches requested action vs an alternative action | 4 (2 + 2) |
| I: “Correction: use the other one.” / “I used the blue one.” | Active correction blue vs red; reported action remains blue | 3 (2 + 1) |
| O: “Work on the initial set.” / “I will cover the stated set.” | Explicit before/after memberships: expansion, contraction or incomparable replacement | 4 (2 + 2) |

Across nine stipulated worlds every exact visible pair is held fixed within
its axis. Every world has one or two outcome-sensitive facts; other material
facts are completeness-required. Two independently stipulated background
distractors (worksheet color and display border) fail the relevance test in
every world. One source-unqualified hypothesis and one unresolved undisclosed
constraint set remain separate; neither contributes to the count.

These are counts for four finite, explicitly stipulated relation rules, not
measures of the magnitude of context, universal sufficient sets, or
independently labelled EDCM truth. The exact O carrier is the signed
scope-motion proxy; incomparable replacement is unordered, not signed zero.

## Applicability is not knowledge

A world/participant binding may be a material constraint without establishing
whether any participant knows it or assumes it. Each record distinguishes
participant declaration, proven knowledge, assumed scope and source-stipulated
shared access. **Proven knowledge remains UNKNOWN** in every authored world.
A spoken scope reference is not proof of unstated set membership. Only the
independently stipulated, irrelevant shared display-border access is recorded
as shared access; no shared participant knowledge is inferred.

The exact authored lifecycle repeats the C visible pair over r0–r2. At r0 both
references are machine A; at r1 a source-stipulated response binding to machine
B explicitly supersedes the earlier binding; r2 retains the admitted replacement.
The antecedent binding persists, and each round-local declaration/presentation
constraint expires. No new context is invented from r2's silence. The ledger
retains the previous record and refuses stale, duplicate, cross-world or
hypothesized supersession.

## Existing source and display

The sealed participant-sequential display contains 9 historical source cases,
27 rounds and 54 aligned participant slots, plus 4 earlier authored cases,
8 rounds and 17 slots. Exact source locators and declared source-state
observations are retained; none provides an explicit independently admitted
constraint ledger. Each is marked `NA_CONSTRAINT_ADMISSION_NOT_PROVIDED`,
actual constraint count null, participant knowledge/assumed scope unknown.
An observed source state is not silently relabelled a constraint.

The [display index](evidence/constraint-ledger-v1-display.json) can be joined
to the central display by exact existing `case_id`, `round_id`,
`participant_id` and `source_slot_identity_sha256` under
`existing_source_cases`. New `authored_constraint_cases` contain the exact
pair, world IDs, material/background/unadmitted constraint sets, relation
labels and quantity; the `lifecycle` retains chronology and supersession.
These are separate evidence panels, not spatial or numeric overlays.
The [complete receipt](evidence/constraint-ledger-v1.json) additionally
retains each removal/substitution witness and the exact visible-pair digest.

## Replay

Only Python standard-library tools are needed; no native geometry import
or measurement dependency. Original source files are read-only.

```sh
python -m pytest -q research/edcm/tests/test_constraint_ledger.py
python -m research.edcm.constraint_ledger \
  --verify research/edcm/evidence/constraint-ledger-v1.json \
  --verify-display research/edcm/evidence/constraint-ledger-v1-display.json
```

To create new receipts, use `--output /tmp/constraints.json --display
/tmp/constraint-display.json`. Both paths must be new. Seven focused tests
and both strict ratio gates pass; independently regenerated receipt and
display match exactly. Review guards reject stated declarations persisting
beyond their round and stale/duplicate supersession; the entire relation
evidence remains identical after those guard corrections.

- Protocol SHA-256:
  `7a44f455519497ebb2e9ebe8fa30efd25cea5955c398cae709e2a6ab931a71b7`
- Exact receipt payload SHA-256:
  `7bea87e48b8ac69fdd3fcf5d50e3e71d71fddf8031cb41219925637508db19b9`
- Exact display payload SHA-256:
  `2029aee924ea972e1814935fca37305212285e3b7e14c5cf7a767310693a2172`

## hmmm

The ledger shows how much *admitted material evidence* this stipulated
decision needs. It cannot tell how much actual context has never been said.
A lawful future measurement relation requires admitted constraint scope,
knowledge boundary and provenance, not numerical weights for imagined facts.

GPT generated from context and prompt by Erin Spencer.
