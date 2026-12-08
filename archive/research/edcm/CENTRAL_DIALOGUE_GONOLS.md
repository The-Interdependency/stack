# Central dialogue cylinder: native central round gonols and directed ratios

**Standing:** Stack-local derived dialogue gonol set. Native geometry and
ordered coefficient-ratio evidence remain separately inspectable. No
canonical EDCM metric, UCNS geometry authority, or UCHC producer identity
changes.

## Native central dialogue

The complete central dialogue round disk is formed by **affixiating the
already-closed participant-round disks** in the declared participant order.
It is neither a separate reconstruction from text nor a ratio-valued
replacement for the individual participants. The native root contains
precisely the ordered original participant-round root identities. No speaker
glyph, invented separator, extra scalar, or flattened source is introduced.
The recovered scalar concatenation is grouped by declared participant order;
original interleaved occurrence addresses remain separately recorded rather
than misdescribing that grouping as global utterance chronology.

Every complete central dialogue disk subsequently participates as a closed
whole in chronological native segment affixiation. As in the participant
stacks, exact native placed and additive expressions and ordinal direct
rays remain part of the result, not re-created by a display.

A complete dialogue round requires **at least two declared participants
and every declared participant's aligned round disk**. Fewer than two
participants yields `NA_FEWER_THAN_TWO_DECLARED_PARTICIPANTS`. Any
unavailable declared participant round yields
`NA_INCOMPLETE_PARTICIPANT_ROUND`, preserving the original participant
slot reason. There is no partial central closure, fake zero disk, or
native bridge across the missing round. Each maximal contiguous run of
complete dialogue round disks has its own closed parent; a gapped whole
series has no complete-alignment native root.

The central cylinder display can align native disks by registered round
order. That axial alignment is a presentation of source order, **not an
invented UCNS spatial z-coordinate**.

## Directed ratios

In each aligned round, separately enumerate every ordered distinct
declared participant pair. For participant A's original source-bound
signed coefficient vector `q_A` and B's vector `q_B`, the corresponding
axis ratio is

```text
A/B[k] = q_A[k] / q_B[k]
B/A[k] = q_B[k] / q_A[k]
```

Both directions are calculated independently. The complete eleven-by-eleven
ordered inspection matrix is also retained:

```text
A/B[i,j] = q_A[i] / q_B[j]
```

Rows use the numerator axis; columns use the denominator axis. The
matrix diagonal is the corresponding-axis vector. Off-diagonal values
are inspection evidence, not a selected measurement function or calibrated
comparison between metric semantics.

For each direction the denominator guard is fixed as
`10⁻¹² × max(abs(q_denominator))`. Each denominator axis is admissible
only if its magnitude exceeds that threshold. Negative signs remain;
a zero numerator with an admissible denominator is numeric zero.
Zero or near-zero denominator is typed `NA` with reason
`DENOMINATOR_AT_OR_BELOW_RELATIVE_GUARD`; a nonfinite quotient is typed
`NA`, not silently clipped. Even if one direction is defined, its
reverse may be unavailable. Full cross-axis columns use the same
denominator-axis guard.

An unavailable participant slot gives a distinct pair reason identifying
which ordered side is unavailable. Closed native round disks without
original historical measurements give separate measurement-unavailable
reasons. The underlying operands and any original typed absence remain
visible. A third missing participant may block a complete central native
round, while an otherwise available pair between A and B still has ratio
evidence. Pair scope is independent of complete dialogue geometry.

The `numerator_target` and `denominator_target` preserve the exact original
raw coordinate vector, axis order, source locator, raw observation digest,
original measured utterance graph receipt and original native root/node
receipt. Their enclosing participant round and central dialogue disk
receipts are distinct. The full original historical raw measurement object
is retained verbatim in the corresponding participant reference. Ratios
are not measurements of the newly affixiated central disk; modifying
coefficient metadata does not change the native dialogue construction.

This distinction implements current METAPAT
[domain restraint](https://github.com/The-Interdependency/metapat/blob/0da0efda82ff5220e52f90874918a33c6b5bff1b/DOMAIN_RESTRAINT.md)
and the
[gonol construction discipline](https://github.com/The-Interdependency/skill-lib/blob/b3bcb5f51c19dd9f5e61a38a4d7cb72af178c9cc/gonol-build/SKILL.md).
The released a3 native constructors admit source Unicode or closed native
objects; no declared native admission for an arbitrary signed binary64
EDCM ratio vector exists. Do not invent geometry from the numbers.

## Exact source and result

The [frozen protocol](CENTRAL_DIALOGUE_GONOLS_PROTOCOL.json) binds
[Stack #139](https://github.com/The-Interdependency/stack/pull/139)
head `92a57dcaa657ae484f8356c6c78935cb8a180119`, merged commit
`811a5e6644f0a57ba84846ad78c383c7fdb8fc8e`, exact tree
`eebce231c932945a4842dd6535833f2d0cfdf904`.
It verifies the exact prior participant full receipt
`1ecba3ed05a2298e97b35d9f774b82613a42d2faaff63d13c8b5926ddd610e84`
and display receipt
`eb3001e429dc005c52550caf57e226fe5044e9b68f8318161bd5dec589cb739a`,
including compressed file identities and independent full source replay.
The original measurement source remains trajectory receipt
`4c1422645c5c6ce2596db620e6c5e3285e048aae387f2304c668b0634770d68b`.
The exact historical EDCM/UCNS/UCHC a3 producer work graph remains unchanged.

| Scope | Cases | Aligned rounds | Complete dialogue disks | Gaps | Closed segments |
|---|---:|---:|---:|---:|---:|
| Historical trajectory source | 9 | 27 | 26 | 1 | 10 |
| Additional authored controls | 4 | 8 | 2 | 6 | 2 |
| Total | 13 | 35 | 28 | 7 | 12 |

| Scope | Ordered pair slots | Available raw pairs | Missing participant slot | Closed but unmeasured |
|---|---:|---:|---:|---:|
| Historical | 54 | 52 | 2 | 0 |
| Authored | 24 | 0 | 16 | 8 |

Historical same-axis cells: **572 numeric, 22 typed missing**. Full
ordered cross-axis cells: **6,292 numeric, 242 typed missing**. Historical
available raw pairs happened to contain no guarded denominator cells;
that does not obviate the guard. Artificial numeric controls verify zero
and nearzero numerator and denominator distinctions, all-zero denominator
columns, both ordered directions, reciprocal transpose when both directions
are safe (81 synthetic cross-axis cells), and nonfinite quotient handling.

All 28 native central round roots and 12 segment roots independently
replayed exact ordered direct child identities, grouped source, exact
vectors and all 164 available native display coordinates. Synthetic order
controls reverse participant order using the same closed participant disks,
then reverse the time order of complete central disks. Both change parent
root identity and reverse direct children. Reordering pair enumeration
does not change the ratio record keyed by the same ordered pair. No
historical chronology or measurement target is reassigned by these controls.

## Receipt and display use

- [Full native and ratio receipt](evidence/central-dialogue-gonols-v1.json.gz).
  Payload digest:
  `0cf9bee11ea71927aadf70444bce47fc2b657185b9ad939861c7bec8ba52f4ed`.
- [Display index](evidence/central-dialogue-gonols-v1-display.json).
  Index digest:
  `d831ac18e6a2bdbeb3477b32b7c52c588e58a59b32b9037b6061fe2af24b6272`.

The display index's historical and authored case records are the exact
receipt records with only embedded `native_packet` fields omitted; separate
full order and synthetic arithmetic controls remain in the full receipt.

Use `historical_cases[]` or `authored_cases[]`, then
`case.rounds[]` aligned by `round_id` and `round_index`. Each round carries
`participant_refs[]` in the declared order. When `state == CLOSED`, the
`dialogue_disk` contains exact and numeric root `placed` and `additive`,
native root and graph receipts, and `direct_children[]` with original
participant-round root/graph identities, participant ID, exact radius
fraction, heading and ray expression, and native numeric
`ray.vector_numeric` pair. When unavailable, the disk is null and the
specific participant slots remain visible.

The chronological central lane uses `case.segments[]`. Each segment's
`stack_disk.direct_children[]` directly references the central round
root, round ID and index, and its native local ray. Do not draw a connected
native stack across gaps.

Each `round.ordered_pair_ratios[]` has explicit
`numerator_participant_id`, `denominator_participant_id`,
`numerator_target.raw_coordinates`, `denominator_target.raw_coordinates`,
the bound `axis_order`, `denominator_guard`,
`axis_ratios[]` and `cross_axis_ratios[][]`. Ratio cells are
`{"state":"NUMERIC","value":...}` or
`{"state":"NA","reason":...,"value":null}`. Keep the two raw coefficient
vectors and derived ratio values visually separate from native ray geometry.

## Verification

The finite protocol was frozen before results, including native gap and
pair-availability counts. Review first independently recalculated all
historical ratio cells and verified all native packets and source
attachments. The subsequently hardened public ingress accepts only an
exact sealed case ID, refuses user-supplied forged measurement maps, and
retains missing measurement reasons and pair-key reorder evidence. All
original native central round and segment records, source participant
refs, ratio values/matrices and denominator guards remained byte-identical
between first and final executions.

**128 integrated Stack EDCM tests passed**, including 12 new central
dialogue and ratio witnesses. Independent source receipt and source display
regeneration, then full new receipt and output index replay, were exact.
Both added Python ratio seals passed. Output paths are exclusive files
outside Git repositories; no prior receipt can be replaced.

Replay from the Stack checkout and exact historical a3 EDCM environment
(Python 3.12.14, NumPy 2.2.6, mpmath 1.3.0, Linux x86-64, one OpenBLAS
thread):

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
WORK="$(mktemp -d)"
python -m pytest -q research/edcm/tests
python -m research.edcm.central_dialogue_gonols \
  --output "$WORK/receipt.json" --display-index "$WORK/display.json"
python -m research.edcm.central_dialogue_gonols \
  --verify "$WORK/receipt.json" --display-index "$WORK/display-repeat.json"
cmp "$WORK/display.json" "$WORK/display-repeat.json"
gzip -dc research/edcm/evidence/central-dialogue-gonols-v1.json.gz > "$WORK/frozen.json"
cmp "$WORK/frozen.json" "$WORK/receipt.json"
cmp research/edcm/evidence/central-dialogue-gonols-v1-display.json "$WORK/display.json"
```

The instrument does not rerun coefficient measurements, modify a historical
source pin, or introduce any alternative native geometry.

## hmmm

Native admission of a signed coefficient-ratio gonol would require its own
authorized UCNS/UCHC construction law with exact coefficient units, sign,
typed absence, and full replay. The central dialogue cylinder presently
supplies source-native dialogue affixiation and separately inspectable
directed ratio evidence, without conflating the two.
