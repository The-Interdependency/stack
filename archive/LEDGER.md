# Archive ledger — files kept in archive and why

One line per file (or per unit, where the line says so). Status: FALSIFIED, BLOCKED (waits on a dependency or a ruling), UNCLEAR (spec unclear, question to Erin), DEPRECATED. Ledger row IDs (S-, A-, U-, W-) refer to Recovery's ledger, /workspace/recovery/ledger.md (stack 31d45a7).

## Batch 1 (2026-12-08)

- `ahbg/grok/ahbg/keep.py`: BLOCKED. A-6 replay survived Recovery's probe, but `replay()` rebuilds a `Field` from `patch.py`, which needs `libs/ucns`. No check can run at the original path until `patch.py` is restored.
- `ahbg/grok/ahbg/patch.py`: BLOCKED. A-1 survived with a caveat. It imports `ucns.mobius_seed` from `libs/ucns/src`, and `libs/ucns` is not restored (S-1 views ruling; U-1/U-3/U-5..U-7 falsified). The UCNS relation table is index arithmetic that equals the hex rule (W7), so a check has to show the UCNS table driving adjacency, not just matching it. The restart-canon question is still open.
- `ahbg/grok/ahbg/round.py`: BLOCKED. It builds on `patch.Field` (see `patch.py`).
- `ahbg/grok/ahbg/__init__.py`: BLOCKED. It imports `keep.py` and `patch.py`.
- `ahbg/grok/ahbg/pulse.py`: UNCLEAR. Nothing in stack calls it. Its README purpose ("captures randomness for War, prompt-injection rolls, and DM events", `ahbg/README.md:188`) is not wired, so no declared function is performed.
- `libs/ucns/src/ucns/direct_mobius.py`: BLOCKED. It is byte-identical to ucns c28141a. A spec check (360°/720° law, inverse, composition, exactness) passes and rejects 4 substitutes. It is held pending Erin's rulings: whether `libs/*` views come back file by file or as whole upstream pins (S-1), and whether restart canon 0980887 is Erin's. The U-8 caveat applies: the law is encoded, and a mod-2 counter is isomorphic.
- `research/epac/docs/hopf-fibration-external-note.md`: UNCLEAR. Erin wrote it (wayseer00, 37e493d). It states that it claims no construction or transfer, so a substitution check has nothing to bite on. Waiting on Erin's rule for declaration-only docs.
- `research/ucns/docs/piccirillo-conway-trace-transfer-v0.md`: UNCLEAR. Erin wrote it (wayseer00, 77f57c1). It says "No mapping is claimed". Same question as the Hopf note.
- `tools/check_stack_consistency.py`: FALSIFIED (S-1). It checks only `libs/ucns/src/ucns` against its producer tree, while the manifest calls every `libs/*` and `skill-lib/` an exact view, and those differ from their pins.
- `tools/qualify_python_gonols.py`: FALSIFIED. Its receipts qualify the Python Gonol profile, whose construction is falsified (S-5/UC-1: reconstruction is the literal scalar column). Its `check-tests` mode reads the deleted test XML.
- `tools/qualify_english_gonols.py`: FALSIFIED. It compares English constructions that rest on UCHC English roles (UC-6/UC-9 falsified), and its `check-tests` mode accepts old test outcomes as evidence.
- `research/python-gonol/python_gonol/construct.py`: FALSIFIED (S-5). It is byte-identical to UCHC 6e7b9bf `programming/python/python_gonol/construct.py`. Operators evaluate `root.identity`, admission is carrier ∪ source, and destroying the geometry leaves reconstruction unchanged.
- `research/c-gonol/c_gonol/bindings.py`: FALSIFIED (S-4). It is byte-identical to UCHC 6e7b9bf. A regex lexer, parser and host `int` arithmetic do the evaluation, and stubbing the UCNS geometry leaves the values unchanged.
- `research/cpp-gonol/cpp_gonol/bindings.py`: FALSIFIED (S-4). Byte-identical to UCHC 6e7b9bf; same substitution as the C file.
- `research/java-gonol/java_gonol/bindings.py`: FALSIFIED (S-4). Byte-identical to UCHC 6e7b9bf; same substitution.
- `research/rust-gonol/rust_gonol/bindings.py`: FALSIFIED (S-4). Byte-identical to UCHC 6e7b9bf; same substitution.
- `research/edcm/python_contracts/substrate.py`: FALSIFIED (S-2, S-3). `replay()` gives the same verdicts when UCHC is replaced by `bytes.decode`, and the verdicts are unchanged when EDCM's jaccard is a constant. Host `ast`/`==` decide the result.
- Unit `.github/workflows/` (40 files): BLOCKED. 35 of the 40 run the deleted old tests. The other 5 (`ahbg-android`, `ahbg-phone-acceptance`, `epac`, `uchc-kernel-reboot`, `urpcs-frame-comparison`) are not reviewed yet. Restoring CI is Erin's call.
- Unit `research/urpcs/` (22 files): DEPRECATED (S-7). This is the retired GPT-produced substituted codec. Nothing outside the folder imports it.
- Unit `research/weave/` (119 files): BLOCKED. Skipped this batch; weave goes last. The encrypted material is Cypher's (W-6), and W-1/W-2/W-4 are falsified.
