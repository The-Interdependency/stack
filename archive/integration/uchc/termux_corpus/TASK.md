# Current Termux package qualification

## Declared task

- **Area:** UCHC integration, priority 2 after its UCNS prerequisite.
- **Result:** one installed-package gate recovers the complete current Termux
  Java/C/C++ corpus and retains the two independently fixed native witnesses.
- **Sources:** Stack baseline `b9c33bad997f0a9cbff762dc07ff044d7faae33b` (advanced
  from `85aeba0770a5ae3ab92f4b9229a49a88c9b76ee3` after EDCM merged);
  Termux `b5d95474d3feca4e0649c4b5ea88b1b58e45c620`;
  UCHC `0aa9c7023fdf78632e09af6c253e26957572fe32`, version `0.2.0a11`;
  UCNS `1edfa593ae9d8c9ad394b5462638bcc717f99fbd`.
- **Pass condition:** both immutable UCHC archives, installed separately without
  forge imports, reproduce all 208 source files (205 Java, 2 C, 1 C++) and the
  same deterministic qualification payload; the original and planted-defect
  Java-width and C/JNI observations meet their fixed expectations.
- **Failure condition:** absent/extra/refused source, Git identity or hash drift,
  recovery mismatch, shadowed/mutated installation, missing native prerequisites,
  unexpected native output, or unequal wheel/sdist qualification fails the gate.
- **Blocker at start:** this local JDK lacks `include/jni.h` and
  `include/linux/jni_md.h`; the dedicated CI uses a full Temurin 21 JDK.
- **Next action:** freeze the complete inventory, implement the installed consumer,
  exercise refusal tests, replay both archives, and collect native evidence.

## Ownership and plan

This consumer belongs under `integration/uchc`. It imports the installed language
constructors and reuses the unchanged, hash-bound fixed witness helpers owned by
`research/java-gonol` and `research/c-gonol`. Their historical corpus pins and
receipts remain historical. This does not create another language constructor,
move research authority, or qualify the Android application as a whole. The
existing Stack participant pins remain valid for their historical fixtures. Five
scoped participant rows in both global projections bind the current aggregate,
its package/geometry inputs, fixed witness baseline and build doctrine separately.

The initial Stack consistency gate passed: 7 repositories and 106 research
participant identities. The work graph in `contract.json` binds this result's
sources and non-transfer boundaries. Acceptance uses exact Git objects, installed
public APIs, explicit source inventories, byte comparisons, and fixed negative
controls. Native C++ behavior remains outside this bounded result.

## Rollback

Revert this integration directory, its README link, and its dedicated workflow
together. A downstream UCHC workflow adopts this gate only at a reviewed, merged
Stack commit. Do not alter old receipts to make a rollback or forward migration
appear to have measured a different source tree.

## Actual result and replay

Both original hash-locked a11 archives, installed independently, recovered all
208 current source files and 2,200,287 bytes. Their complete frozen-mode Java
diagnostic payloads match SHA-256
`3d378df0649c7c0d8575a3e8525a7a3c24f4142ab00fdc08ce3ceeaf5619ef9e`.
The original WcWidth witness passed all fixed observations; the planted boundary
defect was detected. Explicit candidate verification against exact `0aa9c702...`
Git objects also passed in both original archive installations, with matching
candidate payloads and the same full source/native observation digest. These
local candidate-mode runs are not claims about freshly rebuilt archive hashes.

The original-wheel full native command exited 1 at the missing JNI headers and
wrote no receipt. Dedicated Stack CI builds explicit source candidates at the
same exact UCHC source, first checks their runtime manifest against the frozen
a11 manifest, and requires both fixed native witnesses. UCHC then uses the merged
gate on its original archives before publication; Stack finally consumes durable
public release assets. No cross-repository CI artifact credential is introduced.

The dedicated hosted source-candidate gate subsequently passed in run
`47524050073`, attempt 1, at reviewed head
`fbfa3ae35b61b10bae1cce24093c09a362a3fafd`. Its complete native candidate receipt
and artifact provenance are retained in `evidence/ci-candidate-wheel.json` and
`evidence/ci-provenance.json`. Both rebuilt distributions reproduced all 208 files
and both fixed native witnesses with identical complete qualification payloads.
Original locked archive verification in frozen mode remains a release gate.

Adding the five participant rows changes the root manifest source identity used
by the unchanged digital-metrics instrument. Its fresh generated and replayed
receipt is `native-mobius-v0-stack-802dfd4f.json`; only the manifest input hash and
derived receipt hash differ from the preceding active receipt. Historical
receipts remain intact. No metric instrument or language implementation changed.

Replay the README's two isolated commands with `--java-witness-only` for the
preserved local scope, or `--native-witnesses` for the required full gate. Local
compressed receipts and their identities are in `evidence/local-summary.json`.
The aggregate refusal suite has 35 tests, with no skips, in each installed
environment. The final Stack graph has 111 participant identities; consistency
passes with work-graph digest
`802dfd4f2a65a89deaf5c3b2e7f34c6ed665a239fc8e9986328e1840ac3c7a2c`.

## hmmm

Hosted source-candidate C/JNI evidence has passed; original locked archive full
native verification and public release consumption remain ordered prerequisites.
Physical recovery and two small native witnesses cannot establish whole-app
behavior, arbitrary Java/C/C++ semantics, compression advantage, or cryptographic
security.
