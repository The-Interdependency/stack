# Complete current Termux qualification

This installed-package consumer replaces the partial Java/C corpus gate with one
explicit inventory at Termux commit
`b5d95474d3feca4e0649c4b5ea88b1b58e45c620`, tree
`9fd5749a0c4ab6415ddfd29d62913005c81efdfe`.

| Language | Files | Source and recovered bytes | Physical Unicode scalars |
| --- | ---: | ---: | ---: |
| Java | 205 | 2,168,386 | 2,167,998 |
| C | 2 | 7,918 | 7,918 |
| C++ | 1 | 23,983 | 23,983 |
| **Total** | **208** | **2,200,287** | **2,199,899** |

The 207-file result belonged to the earlier tested Termux tree
`2bf211f5623d05b83d64fbeb126a7fbe66b3c9fb`. The current tree adds
`app/src/test/java/com/termux/terminal/TerminalSessionInputTest.java`.
The old maintained language-specific fixtures pinned `3df69d1...` and checked
197 Java files and 2 C files. Those historical receipts retain their original
meaning. This aggregate also covers
`termux-shared/src/main/cpp/local-socket.cpp`, which those two gates omitted.

## Contract and ownership

`contract.json` freezes every selected path, regular-file mode, Git blob, byte
length, scalar count and SHA-256. Selection includes `.java`, `.c`, and the
explicit C++ implementation/header suffixes in the contract. The entire Git-tree
inventory must agree before the first constructor runs; there is no ignore list
or successful result that silently drops a refused file. Missing Git objects,
invalid UTF-8, extra source paths, mismatched identities and unequal recovered
bytes fail the run.

UCHC `0.2.0a11` owns the installed Java, C and C++ construction/replay APIs. The
consumer verifies all 88 UCHC runtime files and all 57 UCNS runtime files against
their producer manifests, package RECORD digests, interpreter prefix and actual
import locations. UCNS is pinned to
`1edfa593ae9d8c9ad394b5462638bcc717f99fbd`. No forge directory is placed on
`PYTHONPATH`; Python's isolated mode is required. Archive SHA-256 and pip's
installed archive-origin hash must agree.

| UCHC archive | Exact SHA-256 |
| --- | --- |
| `uchc-0.2.0a11-py3-none-any.whl` | `d9ce6dc1593e992d9c4d2a81617bf38754e58acfa12baa6a2a90908dce7f29a6` |
| `uchc-0.2.0a11.tar.gz` | `ddd72f559e9b0a2251330dab2918e57140397677592770b24d7f223f3bff0eb5` |

These exact archives originated in UCHC CI run `47503681502` at
source commit `0aa9c7023fdf78632e09af6c253e26957572fe32`, artifact
`15926265311`. The contract preserves that producer identity, its ZIP digest and
source manifest digest. Local frozen-mode receipts use those original archives.
The [public verification record](../evidence/a11-public-download.json) separately
records publication and anonymous retrieval of both original archives from the
`uchc-v0.2.0a11` GitHub release.

The maintained Stack workflow downloads both original archives from the public
`uchc-v0.2.0a11` release, checks their SHA-256 values, installs them separately,
and requires frozen-mode qualification with both native witnesses. The common
[release selection](../current-release.json) and this contract must agree on
the source commit, version and both archive identities. Public download failure
or a different archive digest stops the workflow before installation.

The prepublication bootstrap built fresh wheel/source archives from exact source
`0aa9c702...`, required its complete runtime manifest to equal the frozen a11
manifest, and used explicit source-candidate mode. Those archive hashes and
receipts retain their recorded meaning. Original-archive verification belongs to
the release gate; the maintained consumer requires the durable public artifacts.
The consumer uses no cross-repository Actions artifact credentials or expiring
artifact download.

Stack owns the aggregate consumer. The Java/C research owners retain their
unchanged native witness helpers; the consumer hashes those exact helpers before
loading them and supplies current-pin recovered bytes. The versioned work graph
preserves authority and proof/measurement boundaries. No semantic, theorem,
certification, empirical-validity or security status transfers between projects.

## Fixed native witnesses

Full mode requires both existing independent witnesses:

- **Java width:** the unchanged `WcWidth.java` hash, 170 fixed code points through
  two width overloads, and three count ranges. The original has no disagreements;
  the planted `<` to `<=` defect must disagree at U+00A0 with output `0 0`.
- **C/JNI bootstrap:** the unchanged `termux-bootstrap.c` hash and seven prefixes
  of `00017f80feff`. The original returns the expected byte arrays; the planted
  one-byte copy shift must produce the fixed shifted arrays and six nonempty
  disagreements. The extra sentinel keeps the mutant in bounds. Both original
  and mutated source bytes pass through the installed constructor/replay APIs.

Only these fixed files are compiled. The C++ file receives exact physical-source
qualification; no native C++ behavior or Android application build is claimed.

## Usage guidance

Use CPython 3.12, a Linux JDK 21 with the `jdk.compiler` module and JNI headers,
and a host C compiler. Check out Termux and UCNS at the full commits above.
Download the two locked public archives into `/artifacts/uchc`; the dedicated
workflow records their URLs and checked hashes. Install each archive separately:

```sh
python3.12 -m venv /tmp/termux-wheel-env
python3.12 -m venv /tmp/termux-sdist-env
/tmp/termux-wheel-env/bin/python -m pip install --no-deps /path/to/pinned-ucns /artifacts/uchc/uchc-0.2.0a11-py3-none-any.whl
/tmp/termux-sdist-env/bin/python -m pip install --no-deps /path/to/pinned-ucns /artifacts/uchc/uchc-0.2.0a11.tar.gz
/tmp/termux-wheel-env/bin/python -I -m unittest discover -s integration/uchc/termux_corpus/tests -v
/tmp/termux-sdist-env/bin/python -I -m unittest discover -s integration/uchc/termux_corpus/tests -v
export UCHC_JNI_INCLUDE="$JAVA_HOME/include"
/tmp/termux-wheel-env/bin/python -I integration/uchc/termux_corpus/qualify.py /path/to/termux --artifact /artifacts/uchc/uchc-0.2.0a11-py3-none-any.whl --native-witnesses --out /tmp/termux-wheel.json
/tmp/termux-sdist-env/bin/python -I integration/uchc/termux_corpus/qualify.py /path/to/termux --artifact /artifacts/uchc/uchc-0.2.0a11.tar.gz --native-witnesses --out /tmp/termux-sdist.json --compare /tmp/termux-wheel.json
```

Exit 0 means the explicitly selected scope passed. `--native-witnesses` is
mandatory for the maintained full gate. Without it, the receipt says
`physical-source` and `native_witnesses.status=not_requested`.
`--java-witness-only` is a diagnostic mode whose receipt explicitly leaves C/JNI
unqualified. An exception in any required lane exits 1 without writing a new
receipt. Callers must check the exit status and must not reuse an older output
file after a failed run.

The two receipt files have different archive provenance. `--compare` requires
one locked wheel and one locked source archive, recomputes both payload hashes,
and compares the **complete qualification payload**, including every file receipt
and native observation. It does not compare only totals or count missing inputs
as successful files. These checks establish reproducibility and integrity within
the declared Python process, not authentication of a hostile execution host.

### Explicit source candidates

UCHC's maintained package-completeness workflow builds each current source
candidate, whose archives need not have the frozen a11 digests. Supply all three
candidate arguments together:

```sh
python /path/to/uchc/tools/verify_installed_package.py /tmp/source-manifest.json --source /path/to/uchc
/tmp/candidate-env/bin/python -I integration/uchc/termux_corpus/qualify.py /path/to/termux --artifact /tmp/candidate-dist/uchc-0.2.0a11-py3-none-any.whl --candidate-manifest /tmp/source-manifest.json --candidate-source /path/to/uchc --candidate-commit 0aa9c7023fdf78632e09af6c253e26957572fe32 --native-witnesses --out /tmp/candidate-wheel.json
```

Use the actual full source commit and generated archive name. The runner checks
the manifest's version and complete Python/JSON runtime inventory against Git
objects under the producer's `pyproject.toml` package mapping. It then verifies
the installed files, imports, RECORD hashes and original archive hash. A partial
manifest, dirty runtime source substituted for the declared commit, wrong
installation, or mismatched archive origin fails. Candidate mode cannot change
the Termux inventory, UCNS runtime, language profiles or native witness locks.

The integration test suite includes frozen-a11 installation assertions and is
run against this exact bootstrap source. A newer UCHC producer uses its own
source-package tests plus the explicit candidate qualifier; it must not interpret
the frozen-install test suite as a version-independent candidate test.

`qualification.package_verification.mode` is `frozen-a11` or `source-candidate`.
Candidate receipts also carry their exact source commit/tree, source-manifest
hash and derived work graph. `qualification_sha256` covers the full payload and
must match across a candidate's wheel and source archive. `observations_sha256`
covers that same payload after removing exactly `package_verification`,
`packages`, and `work_graph_sha256`; all file records, source identities, native
observations, contract identity, scope, status and totals remain. This permits a
separate source-candidate/original-archive observation comparison without claiming
the archives or verification modes are identical.

## Evidence and rollout

`evidence/` preserves bounded local receipts, compressed with deterministic gzip
(`mtime=0`). Decode a receipt with `gzip -dc evidence/NAME.json.gz`. The local
Java diagnostic runs include physical recovery of the exact 208-file source tree.
Full C/JNI evidence is separate and requires the dedicated
`.github/workflows/uchc-termux.yml` run with complete JDK headers.

The hosted source-candidate gate passed at Stack head
`fbfa3ae35b61b10bae1cce24093c09a362a3fafd`, run `47524050073`, attempt 1.
`evidence/ci-candidate-wheel.json` retains its complete 208-file and both native
witness results. `evidence/ci-provenance.json` binds the exact run, job, artifact,
ZIP and both archive/receipt identities, and records complete wheel/source-archive
payload equality. The accepted observation digest is
`c2059035fb72d80e47fbed85d275d23300e278630ae01c6a901201fcece0ceb7`.
The rebuilt wheel matches the original wheel hash; the rebuilt source archive
has its own hash. The receipt remains explicitly source-candidate evidence.

The release gate subsequently qualified both original archives in frozen mode,
with all 208 files and both native witnesses. Its complete wheel/source-archive
payloads agree at
`f3a0af01c9fcf6b341bee2b36f41389049a36eeaf9a5c81802abf1f99d15541f`;
the observation digest agrees with the source-candidate result above. The public
verification record links the two published frozen receipts and their exact
hashes. The maintained consumer repeats this scope on the public downloads.

The bootstrap gate precedes UCHC's adoption of an exact merged Stack qualifier.
Publication verifies the original archives, and the maintained Stack consumer
requires those public archives. Java/C historical forge receipts remain tied to
their original fixtures. The public consumer requires the full aggregate, both
fixed native controls, and complete wheel/source-archive payload equality.

To roll back, revert this directory, its integration README link and dedicated
workflow together, then restore downstream gate pins coherently. Preserve
receipts as evidence of the source identities they actually measured.

## hmmm

The local JDK omits `include/jni.h` and `include/linux/jni_md.h`; its unchanged
diagnostic receipts retain that limitation. The hosted full-JDK source-candidate
gate has passed both native witnesses. Original-archive full native verification
and exact public download are enforced by the release and maintained consumer
gates; neither is inferred from a rebuilt source candidate. Consult the current
release selection for publication evidence and required consumer workflows.
Exact recovery is not whole-program execution, a measured
compression advantage, arbitrary-language semantic interpretation, or encryption.
