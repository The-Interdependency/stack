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
python -I -m unittest discover -s integration/uchc/tests -p test_release_selection.py -v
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

The `uchc-input.yml` workflow installs the locked release wheel, tests the
consumer in an isolated environment, rebuilds the complete
OEWN corpus, and exhausts the reader across all words, definitions, components
and evidence rows. It also runs Stack's existing consistency gate with full
Git history; absence of that history is an environment error, never a reason
to bypass the gate. The two integration tests explicitly check artifact
mismatch refusal and native input recovery. Unit fixtures do not substitute
for exhaustive corpus acceptance.

For a local integration run after installing pytest:

```bash
UCHC_INPUT_DATABASE=/artifacts/construct.db \
  .uchc-env/bin/python -I -m pytest -q integration/uchc/tests/test_input.py
```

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

The encoding checkout is UCNS `300877066436a03d046b8951772c1e2aed2c5166`.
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
