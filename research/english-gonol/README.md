# English Gonol Construction

The native English frame readers use the paired runtime revisions below.
Run from this directory with the local package on PYTHONPATH.

```sh
python -m pip install --no-deps git+https://github.com/The-Interdependency/ucns.git@71bd38aec68d705d8f7b7edfaa3104c5c0191e45 git+https://github.com/The-Interdependency/uchc.git@e78780739e81a371b9c2c4d30a51403d25032c9c
python -m english_gonol.attachment_construction compound rain bow
```

Unicode corpus v3 loads the verified sources of UCNS 4ac92bc from the explicit
checkout. Use the historical 87025797 Stack checkout for the sealed admission
input. Rebuild the Unicode database to migrate from v2. Current words recover
from the ordered character geometry. The admission manifest identifies the
corpus input separately.


## English punctuation

The [English punctuation parser](docs/punctuation.md) attaches definition-backed
roles to source spans. Run `python -m english_gonol.punctuation "Let’s eat, Grandma!"`
to inspect the addressee and its relation to the request.

## Ordinal radius-halving in UCHC

Use the [released UCHC consumer](../../integration/uchc/README.md#ordinal-radius-halving)
for ordinal affixiation of glyphs into words and closed words into sentences.
Its wheel supplies the disc-stack operation and full additive resultant on
each closed epicycle. Stack keeps the
encoding experiment and its complete corpus replay below.

## Stack Unicode research — 16 b rad, big-endian

The Stack fixed-width profile uses
[`english_gonol.unicode_construction`](docs/unicode-bit-radius.md). Every Unicode
glyph has **16-bit radius and 32-bit diameter**, represented by four big-endian
bytes. ASCII has three leading zero bytes. UCNS owns the native representation;
exact scalar identity, UTF-8 anatomy, order and multiplicity remain recoverable.
This width is independent of geometric placement radius. `construct_sequence`
accepts complete text frames and its own completed objects; `closed_record` and
`replay_closed` retain the complete graph. Completed objects add their actual
geometric results without a new bearing; `resultant` exposes the exact vector.
Zero sums retain their operands and participate again. The
[complete English corpus](docs/unicode-corpus.md) uses the same addition for
queries, source records and inherited definitions. Explicit bearings select
the historical declared-placement operation.

## Historical ordinal and recursive candidates

The historical [recursive attachment profile](docs/recursive-stack.md) consumes
native UCNS stacks, closed compound joins and reversible origin views.
Sentences stack closed words through the same operation that stacks glyphs.
The [ordinal v1 profile](docs/ordinal-geometry.md) remains historical replay.

## Historical structural profile v1

The operator-ratified [structural profile](docs/structural-profile-v1.md) replaced
non-whitespace runs in that corpus candidate. It builds the complete pinned
corpus, keeps punctuation outside word identity, preserves ordered shared
participations, and exposes read-only query/replay through
`english_gonol.structural_query.StructuralField`. Start with the commands in
that document and the [exact input graph](docs/structural-profile-work-graph.json).
The v2 results below remain historical and are not receipts for the new profile.
Stack owns the implementation; UCHC carries the extracted candidate. Geometry,
compound lexical origins and graduation retain their explicit hmmm boundaries.


Stack-local research component for English lexical/gonol construction.

## Authority

```text
METAPAT  -> affixiation semantics
UCNS     -> gonol / Public Gonol geometry
English  -> text admission and linguistic/semantic construction
EDCM     -> measurement/evaluation only
```

English construction consumes UCNS geometry; it does not invent geometry or
move English semantics into UCNS.

## Historical v2 invariants

```text
every admitted character is a gonol
one exact scalar  -> one shared character identity
one exact surface -> one shared word identity

glyph axes
  -> ordered glyph-axis tensor
  -> closed word
  -> word axis
```

Once closed, a gonol is atomic at an admissible consuming scale. Reuse preserves
identity while order, multiplicity, relation, source position, and provenance
remain recoverable.

The Stack-forged Hilbert inference candidate treats those already-declared axes
as mathematical basis directions rather than inserting Cartesian coordinates.
A word's ordered glyph-axis construction is preserved when the closed word
becomes its own higher-scale axis. Exact construct identity travels with every
basis axis. See [Hilbert inference candidate](docs/hilbert-inference.md).

This mathematical use of vector is domain-qualified as `HilbertStateVector`.
It is not METAPAT `Vector` and not a UCNS displacement vector. The canonical
scalar field, cross-origin inner products, amplitudes/phases and inference
operators remain unresolved.

Corpus occurrences, sense ids, and synset ids are evidence/provenance, not
independent gonols. Definitions are word-anchored constructions: each retains
the shared word origin, exact ordered constituent word/whitespace-character
identities, source ordinal, direct binding, and chain predecessor.

## Full construct v2 — sealed historical profile

`english_gonol.full_construct_run` builds the complete pinned OEWN 2025 corpus
without promoting bookkeeping into geometry.

```text
word origin -> D1 -> D2 -> ... -> Dn     # chain topology
word origin -> D1, D2, ... Dn            # direct topology

ordinal evidence
+ semantic evidence
+ exact sentence-context evidence
-> preponderance relative to the rest of the sentence in which the word appears
-> hmmm until UCNS derives the displacement geometry
```

Definitions preserve their source exactly: every maximal non-whitespace run
reuses one shared word identity and every whitespace scalar reuses one shared
character identity. No normalization is applied.

The builder does not create sentence/sense/synset/n-gram singleton objects,
occurrence-object ledgers, closure graphs, synthetic relation circles,
tangencies, attention frames, or duplicate JSON copies of the database. It does
not synthesize weights, displacement vectors, Cartesian coordinates, centers,
radii, motion, or tangency. The separate Hilbert candidate constructs
mathematical state vectors from axes already declared by this construction; it
does not supply a displacement law.

### Verified full-corpus result

Evidence is committed in `experiments/full-construct-v2/`.

- 118 shared character identities
- 164,864 shared word identities
- 1,739,949 ordered word-character references
- 185,155 word-anchored definitions
- 3,535,375 exact ordered definition components
- 866,183 resolved semantic evidence rows
- 0 unresolved semantic evidence rows
- SQLite integrity: `ok`
- logical receipt: `12277b4959c0c72b7af12097b8a77bf91866bbf669e7f4ac07b6a5f1426ebb57`
- generated database: 306,331,648 bytes
- build wall time: 1:34.79
- peak RSS: 286,692 KiB

The database itself remains generated state; the compact manifest, integrity
receipt, and resource receipt are committed.

## Run historical v2

```bash
python -m english_gonol.full_construct_run \
  --source-root /path/to/oewn-2025/src/yaml \
  --ucns-source-root /path/to/ucns \
  --out-dir experiments/full-construct-v2
```

Tests:

```bash
python -m pytest -q tests
```

See [`docs/full-construct-v2.md`](docs/full-construct-v2.md).

## Four-view full-corpus audit

The [historical four-view report](docs/hyperspace-views-full-v1.md) records the
previous experiment. The current word view measures shared constituents between
definitions. Its corpus summary counts distinct overlap records.


## Historical research

The orthogonal-carrier sweep and earlier definition-affixiation run remain
separate experiments and supply no placement law to v2. The falsified
`full_singleton_run.py` architecture and its UCNS singleton-axis support were
deleted rather than retained as an active precedent.

## Migration standing

The current lifecycle record is [`MIGRATION.json`](MIGRATION.json). UCHC is
extracted and has a clean-installed immutable candidate verified in Stack, but
stable publication, released-artifact reconsumption, severance of the local
implementation path and a scoped authority-transition receipt remain incomplete.
Stack therefore remains the implementation forge for this new candidate.

## hmmm

The exact UCNS law mapping ordinal + semantic + sentence-context evidence to
geometric displacement remains unresolved. No English-layer rule may fill that
boundary with invented weights, directions, distances, displacement vectors,
Cartesian coordinates, centers, radii, tangencies, or motion.

For the Hilbert candidate, the canonical scalar field (`R` or `C`),
cross-origin inner products/angles, amplitudes/phases, learned inference
operators, sense selection, sentence-axis promotion and completed UCHC
graduation remain unresolved.
