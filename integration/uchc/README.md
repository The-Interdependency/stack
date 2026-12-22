# Selected UCHC artifact in Stack

The [language grammar inventory](grammar_inventory/README.md) consumes UCHC’s physical construction package and builds and replays grammar occurrences for eight pinned grammars. Install the [pinned UCHC wheel](construction-requirements.txt) for language voids, glyphs, spellings, pages, ordered trees and typed records. The inventory supplies the native grammar archive, source-role witnesses, and a command for examining a program at a UTF-8 byte offset.

## Current Termux aggregate

The [Termux aggregate consumer](termux_corpus/README.md) binds the exact current
208-file Java/C/C++ tree to separately installed original UCHC `0.2.0a11` wheel
and source archives. Its maintained workflow verifies public download hashes and
runs the frozen-archive qualifier with both fixed native witnesses. The earlier
source-candidate bootstrap receipts remain historical evidence for their exact
archives and verification mode.

## What this establishes

Stack selects the hash-locked UCHC `0.2.0a11` artifact for its English input and
structural readers, ordinal halving, Python and C++ consumers. The [ZFAE input lock](../../research/zfae/UCHC_INPUT.json)
and [AHBG structural lock](../../ahbg/integration/UCHC_STRUCTURAL.json) pin
the same wheel and each corpus's own database and logical receipt.

## Current qualification boundary

The selection binds UCHC source `0aa9c7023fdf78632e09af6c253e26957572fe32`
and wheel SHA-256
`d9ce6dc1593e992d9c4d2a81617bf38754e58acfa12baa6a2a90908dce7f29a6`.
The wheel was retrieved from the successful producer package-completeness
[run](https://github.com/The-Interdependency/uchc/actions/runs/47503681502),
artifact `15926265311`. Public release retrieval and installed-consumer CI remain
separate evidence boundaries. The original wheel and source archive were
published as [uchc-v0.2.0a11](https://github.com/The-Interdependency/uchc/releases/tag/uchc-v0.2.0a11)
and downloaded anonymously with their exact original hashes. The
[public verification record](evidence/a11-public-download.json) binds the release,
publication workflow, both downloads and full frozen-archive qualification.
The named installed-consumer workflows enforce ongoing acceptance on pull
requests and `main`.

Run the same identity check on a supplied candidate or a downloaded release:

```sh
python -I integration/uchc/verify_release.py dist/uchc-0.2.0a11-py3-none-any.whl
python tools/check_stack_consistency.py
```

The verifier checks the active locks and machine projections, the exact wheel,
installed files and actual import origins. Its report leaves complete-corpus
acceptance separate. It reuses the existing ZFAE installed-file verifier.
The Termux contract must select the same source, wheel and original source archive.
The Python and C++ workflows download the same public artifact on both pull
requests and `main`; they no longer rebuild older candidate source pins.
Each installs the verified wheel by its direct local path so pip retains the
archive-origin digest required by the installed verifier. A version-only
`--find-links` install omits that origin and is refused.
The [local compatibility receipt](evidence/a11-local-compatibility.json) records
103 passing tests with no skips, exact installed identity, paired epicycle
replay and an unchanged skill-resolution comparison. It lists the hosted
corpus and publication gates that were not run locally.
The [combined integration receipt](evidence/a11-consumer-integration.json) records
the later prerequisite merge, Termux source-archive drift refusal, installed
identity checks and the new manifest-bound digital-metrics replay. It preserves
the earlier compatibility receipt. Both local records retain their prepublication
scope; the separate public verification record establishes distribution identity.

English input and structural corpus identities stay unchanged and must pass
`uchc-input.yml` and `ahbg-uchc-structural.yml` with their declared Python 3.12.14,
SQLite 3.45.1 and exact corpus sources. The skill pilot retains its catalog,
UCNS geometry and comparison receipt. Python's archived a4 qualification,
C++ corpus receipts, the a3 authority transition and every EDCM experiment keep
their original identities.

**hmmm:** Complete English/Hilbert graduation still needs exact artifact
compatibility, published reconsumption, removal or mechanical disabling of
ordinary forge implementation paths, and a scoped authority-transition receipt.
The finite ZFAE glyph probe and Stack language research remain explicitly owned
research. This release selection neither retires them nor graduates their domains.

## Usage guidance

Download the exact wheel into a clean Python 3.12 environment:

```bash
python3 -m venv .uchc-env
.uchc-env/bin/python -m pip download --no-deps --require-hashes -r integration/uchc/halving-requirements.txt -d dist
.uchc-env/bin/python -m pip install --no-index --no-deps dist/uchc-0.2.0a11-py3-none-any.whl
.uchc-env/bin/python -I research/zfae/uchc_input.py \
  --database /artifacts/construct.db --source-id request:1 \
  --text 'alpha letter alpha'
```

The consumer verifies the installed version, pip archive digest, installed-file
RECORD digests, and actual import location, then opens a private read-only
query snapshot of the verified complete corpus. These are integrity and
reproducibility checks, not authentication of a hostile Python process.

Exit 0 means complete source admission only. Exit 2 means unknown input remains
in its exact dossier, or configuration/artifact verification failed. Neither
exit code means a neural answer was generated. No input frame changes weights,
selects a sense or manufactures coordinates.

## Acceptance

The `uchc-input.yml` workflow installs and verifies the locked release wheel
in an isolated environment, rebuilds the complete
OEWN corpus, and exhausts the reader across all words, definitions, components
and evidence rows through the producer's existing `verify_inference_corpus.py`.
It then runs the ZFAE installed consumer on `alpha letter alpha`.
It also runs Stack's existing consistency gate with full
Git history; absence of that history is an environment error, never a reason
to bypass the gate.

The Stack integration and AHBG installed test suites were retired in
`23411d5c3105e0321c57c35a522a727c8950c176`. Their recorded historical results
remain intact; the current workflow does not claim that deleted coverage.

## Rollback and hmmm

To roll back, restore the preceding input and structural locks and their
matching workflows and graph projections together. The source-owned UCNS
neural-audit prerequisite and PTCNA propagation, learning and readout are
recorded in the ZFAE research workspace.

## 0.1.0 graduation candidate

`candidate-0.1.0.json` records the historical extracted package and its exact
wheel. Select it with `UCHC_INPUT_LOCK` when replaying that candidate. The
released consumer reproduces the pinned v2 corpus using Python 3.12.14 and
SQLite 3.45.1.


## Ordinal radius-halving

UCHC supplies the ordinal disc construction and its full additive resultant.
The [current selection](current-release.json) identifies the verified public wheel.
The [a3 transition receipt](epicycle-release.json) remains immutable historical evidence.
The current artifact's URL and SHA-256 are locked in `halving-requirements.txt`. With its pinned UCNS geometry
installed, run `uchc-halving bull` or `uchc-halving --sequence bull bull`.
Stack keeps its 16 b rad experiment in `research/english-gonol`; its earlier
ordinal evidence stays at its recorded source revisions.

```sh
python -m pip download --no-deps --require-hashes -r integration/uchc/halving-requirements.txt -d dist
python -m pip install --no-deps 'ucns @ git+https://github.com/The-Interdependency/ucns.git@1edfa593ae9d8c9ad394b5462638bcc717f99fbd' dist/uchc-0.2.0a11-py3-none-any.whl
python -I integration/uchc/verify_halving.py dist/uchc-0.2.0a11-py3-none-any.whl /path/to/encoding-ucns
```

The encoding checkout is UCNS `4ac92bc262b0f30eb674df54f24bb26d1d5091a0`,
matching the active Unicode adapter and its complete source-hash closure.
The verifier replays a sentence made of two closed words and checks its
ordinal radii, placed endpoint, and full additive vector. It also verifies
Stack's four-byte ASCII result. To roll back, restore the
[0.2.0a2 consumer revision](https://github.com/The-Interdependency/stack/tree/8ed854544d8f0983d7385adc5ad1cb3f14376145/integration/uchc).

## Skill-library resolver pilot

The [skill resolver](skill_resolver/README.md) uses UCHC 0.2.0a12 to construct
skill records and reads dependency and co-load declarations from a pinned
skill-lib catalog. From the Stack root, install the hash-locked construction wheel:

```sh
python -m pip install --no-deps --require-hashes -r integration/uchc/construction-requirements.txt
```

The pilot guide shows how to compare its UCHC and typed-graph
views in the AHBG harness. The host retains authority over tool execution.

## Python source construction

The Python consumer pins the UCHC 0.2.0a11 wheel by SHA-256 in
`python-requirements.txt`. Download that wheel from the UCHC GitHub release
into `dist`, then install it in a clean environment:

```sh
python -m pip install --no-index --no-deps --require-hashes --find-links dist -r integration/uchc/python-requirements.txt
python -I -m python_gonol example.py --out-dir construct --ucns-source-root /path/to/pinned/ucns
python -I -m python_gonol --verify construct --ucns-source-root /path/to/pinned/ucns
```

The [qualification record](../../docs/python-gonol-qualification.md) identifies the
UCNS producer, the CPython source inventory and the independent source and installed runs.

## Kernel scheduler composition

The [two-architecture kernel experiment](kernel_reboot/README.md) uses UCHC to
select a queue operation from Zephyr and assemble it into the Linux real-time
scheduler. The running guest builds its successor and measures process wake order
on each side of the reboot. A host operator can promote a verified image to the
cold-boot default. A denied kernel handoff leaves PID 1 alive and reporting in
the running guest. The experiment pins its producer revisions.

## Complete native primary source candidate

The structured `english_gonol.complete_run` source profile uses
UCHC `b2dd74060949d9db335762b2e19e04f2cbbdd7bb` with UCNS `f99929699932ede8c1ad93e65811947c190caf6b`. These exact source identities are
recorded in the root work graph. They do not replace the installed a11 selection
or rebind historical, ZFAE, or native source-runtime evidence.

Use the producer-owned [complete inference contract](https://github.com/The-Interdependency/uchc/blob/b2dd74060949d9db335762b2e19e04f2cbbdd7bb/docs/graduation/complete-native-inference.md)
and [geometric field law](https://github.com/The-Interdependency/ucns/blob/f99929699932ede8c1ad93e65811947c190caf6b/docs/native-five-field.md).
At these source pins, the current no-mode swept CLI selects the structured
complete-native profile: six independent temperature-field streams and a
separately named actual source-context result. The dataset API is
`english_gonol.complete_run.experiment`; the older `swept_inference.experiment`
remains a documented compatibility API. The projection module's `select`,
`candidates`, and `combinations` entrypoints use `complete_primary` for one
explicit temperature projection, and do not alone supply the structured result.
Historical signed/coherent and motion modes remain explicit controls with their
original evidence and source identities.
Within each temperature stream it retains the seventeen historical outputs and
appends one static 0/1 support observation, not an angular width, sampled
frequency or confidence score.

The no-mode command dispatches `english_gonol.complete_run`; invoking that
module directly is equivalent. The current structured profile requires actual
EWT and GUM source folders plus a declared record scope. It retains their original
file, line and occurrence addresses. Missing actual source geometry refuses;
aggregated counts do not substitute for those source wholes. Follow the owning
contract's resource preflight and then add `--run` for execution.

```sh
python -m english_gonol.swept_inference DB HEAT --workers 1 --scope owners --job-limit 1 --ewt EWT --gum GUM --records-per-corpus 8 --output OUT
```

This example declares one owner job with its complete proposal pool and the
first eight admitted source records per corpus. `--heat all` is the default;
it means six distinct coordinate streams, not summed heat. Exact outcome
coverage remains the scope recorded by that execution. To select an original
job within the chosen `owners` or `all` scope, replace `--job-limit 1` with
`--job-index INDEX`. These selectors are mutually exclusive; an index retains
the entire selected proposal pool. Selection and its resource preflight occur
before the outcome run.

`--coherent`, `--historical`, `--space`, `--harmonics`,
`--perspective`, `--nested`, `--coupled`, and `--axial` select their explicit
historical controls. Legacy `--layout-seed` or `--aggregate-only` require
`--coherent` or `--historical` rather than silently selecting an old primary.

For an explicit single-coordinate control using the lower-level projection API:

```python
from english_gonol.complete_inference import select, trace
from english_gonol.inheritance import Policy

accepted = select(masked_job, heat_maps, channel=0, policy=Policy(), rule='available')
field = trace(masked_job, heat_maps, 0, channel=0)
print(field.heat_projection)
```

The consumer retains complete contexts and actual candidate SPACE observers.
UCNS constructs the full zero-scale, octave, reciprocal, exact-ray and near-ray
vector packets, their actual attachments, common-SPACE maps and coherent sum
before norms. The structured default evaluates all six temperature coordinates
separately; each keeps its own full fields, masks and support outcomes. The
lower-level projection input can explicitly select the historical sum of six
counts (`channel=None`) or one independent coordinate (`channel=0..5`). A
sum-control receipt is not qualification of the structured default.

The existing source-context shared-occurrence construction separately evaluates
actual source and lexical wholes through exact shared occurrence paths, retaining
every native support outcome and ambiguity. No AND/OR reduction across the six
temperature streams, corpus-label phase, or new joint five-channel/source law is
introduced. Saved JSON/NPZ observations retain exact frames, maps, packet factors
and source paths; only live geometric fields supply decisions. Fourteen native Boolean observations and
all-subset admission remain separate conditions; they are not fourteen waves.

This is source-candidate provenance, not a new hash-locked public wheel
selection or whole-domain graduation. Replaying a historical result keeps its
original source and artifact pins. Any new outcome receipt must identify this
profile, exact producer revisions, separate temperature/source-context outputs,
and admitted scope.

**hmmm:** Complete participation within this static field does not establish
semantic accuracy, a completed motion law, or a unique physical coupling law.
