# Full native packet interference candidate

This explicitly specified Stack experiment repairs the loss of child fields,
normal directions, signed geometry and nonempty zero-moment support in the
earlier scalar and polar phase experiments. It consumes UCNS's explicit
`native_observables.child_placement` candidate, whose full affine map lands
the child's exit on the actual parent endpoint. The map is anisotropic and
is not claimed to be an isometry or a uniquely implied physical law.

## Frozen construction and readout

`packet_phase.py` preserves the native directed proposal operation from
`echo.py`. Each ordered measurement chart retains Cartesian origin,
structural SPACE, its complete native frame and all child charts. The root
receiving star retains the original framed center, whole, structural SPACE
and every historical episode with multiplicity. No sibling order is invented.

There is one geometry packet for each positive-radius occurrence **at each
recursive chart**. Its lane-zero coefficient is one; all other coefficients
are zero. A distinct own-measurement packet at that chart's existing exit
has lane-zero coefficient zero and twelve shape coefficients. Each child
packet is carried exactly once through the full native affine placement.
Consequently base geometry is never duplicated across the thirteen lanes.
Occurrences at different recursive scales remain separate occurrences even
when their endpoints coincide; their native address and scale are retained.
UCNS's existing full-ray coincidence operation supplies shared comparison
segments once per operand pair at each comparison node.

Own measurements follow `ORIGIN_PLAN.md`, with three explicit signed
extensions: projected area keeps its orientation, winding keeps its sign,
and left/right handedness imbalance keeps its sign. Length, perimeter,
bend, unsigned dihedral, forward turn, centroid norm, spread, simplex content
and normal-step magnitude retain their declared definitions. No arbitrary
sign is invented for a high-dimensional dihedral. The complete native
coordinates still participate independently of those scalar measures.

Every packet retains its full native origin, tip, signed lane coefficients
and occurrence address. Let its actual transported displacement be `d_p`,
and its lane coefficient be `q_pj`. The total mass is

`M = sum(p,j) abs(q_pj) * ||d_p||²`.

The amplitude vector is

`A_pj = sign(q_pj) * sqrt(abs(q_pj)/M) * d_p`.

The two existing polar coordinates are represented by `x + i*y`; each
native normal coordinate remains a separate real component of the same
complex vector. This identification preserves the Euclidean norm and
real inner product. It does not project the normal components away or
assign a guessed phase to them. Each lane's aggregate complex direction
arises from its actual contributing native displacements and signs.

Each field transports the examined occurrence's complete axis and origin
through the same native maps as its enclosing geometry. A packet's front
or back membership is the full-coordinate dot product of that axis with
the packet tip relative to the observer origin. Values within
`1e-12 * ||axis|| * ||relative tip||` are treated as numerically perpendicular.
All packet/lane amplitudes in each half are added **before** squared norm:

`support margin = ||sum_front A||² - ||sum_back A||²`.

A margin must exceed `1e-12`. The same original occurrence must survive
inner, overlay, window, whole and surround. Only a unique full proposal
is returned. Unique feedback appends one original input/output pair;
absence or ambiguity preserves the old state. Answers and relation labels
never enter the predictor. These are declared experimental coefficients,
normalization, precision and readout rules, not discovered physical laws.

## The zero-moment repair

No step normalizes an entire chart's first circular moment into a unit phase.
All directional packets survive to the observer. A nonempty symmetric field
can have zero total amplitude by actual destructive interference while
retaining nonzero front and back amplitudes. For three equal unit rays at
turns zero, one-third and two-thirds, tested around the negative x axis,
both half-field energies are one-third. The resulting tie is a measured
cancellation, rather than deletion of thirteen nonempty lanes.

## Preservation and verification

The public entry point accepts native frames and retained native state:

```python
from english_gonol.lexical_grid import spelling
from echo import retain
from packet_phase import infer

result = infer(retain((spelling('new'), spelling('newer'))), spelling('warm'))
# result.status, result.output, result.state and retained result.branches
```

With the declared UCNS and UCHC checkouts on `PYTHONPATH`, replay with:

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
python research/zfae/packet_probe.py ../questions-words.txt \
  --previous /path/to/frozen/phase.jsonl.gz --workers 4 \
  --rows /new/output/packet-rows.jsonl.gz --summary /new/output/packet-summary.json
```

The previous file is the exact independent-phase archive identified in the
run's summary. It supplies comparison observations only; no archived answers
or labels enter workers. The runner recomputes both historical controls from
the current source and requires every output and all seventeen field masks
to match before accepting a row. Checkpoints are complete gzip members every
500 rows, accompanied by an atomic progress record. A partial prefix is
incomplete evidence, never a full-replay result.

The scalar/polar experimental operators and their frozen results remain
available as separately named controls. This candidate neither rewrites
their scores nor pretends their successful outputs were produced by the
new readout. The strict polar helper `recursive_phase.py` separately retains
the later scratch inherited-phase operation on its defined domain and
reports undefined nonempty moments explicitly.

Direct checks cover the threefold-symmetric field, a full-normal-coordinate
support counterexample, signed reinforcement/cancellation, exact base-packet
counts, retained child identity, child exit landing, a changed nested
geometry with the same polar exit, and common planar rotation. Full replay
must freeze this source and the complete producer/input identities before
reading outcome comparisons. Previously known examples are retrospective
checks, never held-out evidence.

## Completed comparative replay

The [portable replay record](receipts/packet-phase-v1.json) binds the exact
input, executed source snapshot, publication source equivalences and complete
output digest. All 20,014 rows completed in 360.26 seconds with four workers.
An independent recount matched every aggregate and the uncompressed row
digest. Recomputed historical controls matched every answer and every one
of their seventeen lane masks in all five fields of every admitted branch.

| 19,544 public questions | Correct | Wrong | Absent |
|---|---:|---:|---:|
| Full native packets | 2,487 | 1,554 | 15,503 |
| Independent polar phase | 1,349 | 760 | 17,435 |
| Original twist lane | 1,447 | 824 | 17,273 |

The packet candidate produced 1,138 more correct answers **and 794 more
errors** than independent polar phase. Relative to twist it produced 1,040
more correct answers and 730 more errors. It does not meet the earlier
criterion of more correct answers without more errors. No algorithm or
coefficient was selected or changed after observing these results.

| 470 nested competitions | Correct | Wrong | Absent | Ambiguous |
|---|---:|---:|---:|---:|
| Full native packets | 54 | 54 | 228 | 134 |
| Independent phase / twist | 25 | 25 | 410 | 10 |

The frozen runtime used the native-observable source later published in
UCNS `f0d9dd4e111b6e15943e65019d084a353bbb8711`, except an unused affine-distance
routine subsequently gained numerical guards. An unused local-measurement
entry point was also added. Every executed geometry symbol and module-level
AST stayed identical; eight public and nested representative cases replayed
byte-identically against the published source. The three new Stack modules
subsequently gained metadata comments only; exact executable AST equivalence
and both byte identities are recorded rather than labeling them byte-identical.

The receipt separately binds UCHC publication
`fbeefb61b353d6d314e4084fe976862880e16b1a` while preserving the executed
`4ee267034168303d77df6fc27bbcf3151ead897d` source identities. The only changed
imported function and its new helper are outside the packet/control call
paths. All observed UCHC calls and module-level ASTs are unchanged. The same
eight complete representative outputs, fields, margins and historical
controls are byte-identical with both final dependency publications together.

## hmmm

The construction checks and complete replay establish this executable
geometric readout within their observed scope. Semantic advantage, universality,
numerical certification near the support boundary, and canonical adoption
remain separate claims. A common proper rotation is an invariant of the
readout; arbitrary reflections change signed measurements by design.
