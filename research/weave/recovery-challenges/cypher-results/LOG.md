# Cypher attempt log: Weave recovery challenge v1

Inputs used: ONLY /workspace/cypher (README.md, v1/manifest.json, v1/SHA256SUMS,
v1/ciphertexts/*.wvc) plus general crypto knowledge. No org source, repos,
branches or other research files were read. Scripts are in /workspace/cypher/work/.

## Result summary
No plaintext bytes recovered. The wire format was reverse-engineered from the
ciphertext alone, and the outer obfuscation was fully removed. That shows two
withheld group-B profile parameters leaking in the clear. The remaining payloads
look keyed by the withheld 4096-byte corpus.

## Attempts, in order
1. sha256sum -c: all 8 files and the manifest are intact. PROVEN.
2. Outer header parse. Fixed layout:
   - bytes 0-3: "WVC" + 0x01 (magic + version 1).
   - bytes 4-35: equal to the manifest's sha256 for CYCLE_NATIVE.json (cdf11526...). PROVEN.
   - bytes 36-67: same within a group, different between groups (group key or corpus fingerprint). PROVEN equal/different; meaning GUESSED.
   - bytes 68-99: unique per message. It is not the sha256/blake2s/sha3 of any ciphertext region I tested. Probably a plaintext digest. GUESS.
   - byte 100: 0x03 in every file (probably the 3 interleave rounds). GUESS.
   - then a LEB128 varint = exact remaining byte count, in all 8 files. PROVEN.
3. Statistics: 7.3-7.6 bits/byte, only about 40% of bits set, strong periodicity
   (A: 12/24/60-byte lags; B: 18/20/180-byte lags) and visible sections.
   The output is easily told apart from random. PROVEN.
4. Keystream-reuse / XOR tests (lag 4096, cross-file aligned XOR, shared 10-byte
   and 56-bit substrings): no corpus-period reuse and no useful cross-file overlap.
   RULED OUT as a simple repeating-XOR or keystream-reuse attack.
5. Record structure in the repetitive tails (b01, b04): fixed-width 20-byte records.
   Bit columns hold one 7-bit numeral counting up and one counting down. This fits
   bit-level first/last interleaving (stream read from both ends). STRONG EVIDENCE.
6. BREAKTHROUGH: undoing ONE bit-level first/last interleave (even bits forward,
   odd bits reversed, plus a few bits of padding/rotation) shows an inner container:
     "WAF\x01" + varint + varint + "WNC\x01" + 0x40 + 64 ASCII hex chars (a 32-byte hash as hex) + varints + records.
   This works for a01, a03, a04, b01, b03, b04 (a04 and b04 have 1-2 garbled
   magic bits at the wrap point). Plaintext-format magic appearing after this one
   step is PROVEN; the exact rotation/padding rule is only partly pinned down.
7. WNC record grammar, parsed cleanly for 6 files:
     [len=03][UTF-8 Private Use Area char U+E000, U+E001, ... in sequence]
     [varint numerator][varint denominator][circle index 0-7][varint bit length][00][ceil(bits/8) payload bytes]
   PROVEN (parser walks hundreds of records with exact length agreement).
   Record counts: a01 2, a03 106, a04 106, b01 149, b03 78, b04 36.
8. Header relations: WNC header field = 8 x WAF field 1 in every parsed file (a bit count).
   Fraction denominators equal 9*N/8 in group A. PROVEN arithmetic; meaning GUESSED.
9. LEAKED WITHHELD GROUP-B PROFILE VALUES (manifest says these are secret):
   - Record 0 in b01, b03 and b04 is the fraction 64113/65536 (denominator 65536 matches
     the manifest's "space-turn" distribution) on circle 6. Group A shows 14/9 on circle 3
     (public profile). The fraction leak is PROVEN. That 64113/65536 is one of group B's
     space-turn fractions is HIGH CONFIDENCE.
   - Circle visiting order in all three group-B files: 6,2,5,7,4,1,3 (group A: 3,1,7,2,6,4,5).
     This is very likely the secret shuffled circle_order for one round. HIGH CONFIDENCE.
10. a02 and b02: the WAF magic appears, but there is no WNC container under 1-4 undo
   rounds in either direction. Exactly one such file per group. PROVEN. Probably the
   same message type in both groups. GUESS.

## Message-type guesses (one of prose / JSON / repeated / binary per group)
- a01: only 2 dictionary tokens, highly periodic tail. Repeated blocks? LOW-MEDIUM.
- a02 and b02: different layout from the rest, probably the same type as each other. MEDIUM.
- b01 and b04: 20-byte records with counter-like fields in the tail. JSON array or repeated blocks. LOW-MEDIUM.
- WAF field 2 might be the original message length (a01 10144, a03 9508, a04 39029,
  b01 48387, b03 87969, b04 50423 bytes). GUESS, unverified.

## Ruled out or not achieved
- Simple XOR, repeating key, or keystream reuse between files: ruled out.
- Byte-exact plaintext: not achieved. The payloads still look keyed by the withheld corpus.
  This does NOT prove the scheme is secure.

## Next steps if continued
Pin down the exact rotation/padding rule; decode a02/b02; check whether the 7 non-base
circles' fractions in group B are recoverable the same way; test payloads against
corpus-offset XOR models using the leaked turn values.

---------------------------------------------------------------------------
## Round 2 (Oct 29, 2026, ~5:00-5:30 PM PDT)

### Step 1: exact rotation/padding rule (partly resolved)
- A fast search over 1-3 composed first/last rounds × end orders × 0-7 pad bits ×
  pad at start or end (fast.py, best.py): no composition beat a single undo round.
  The best inverse is still one bit-level first/last undo plus a small cyclic
  rotation (0-8 bits): b01 -2 bits, b03 -1 bit, b04 6, a04 0.
- Counting record headers at every bit alignment doesn't depend on the pad
  choice, so the exact pad length (0-7 bits) is still UNDETERMINED from
  ciphertext alone.
- The a04/b04 header damage is limited to the first one or two magic bytes
  (where the two halves meet). Everything from "WNC" onward parses. The
  damaged bytes are known constants ("WAF\x01"), so nothing is lost.
  CONFIDENCE: proven that the body parses; the exact forward rule is still a GUESS
  (probably 3 rounds that add up to "one fold plus rotation").

### Step 2: a02/b02 layout (RESOLVED, PROVEN)
- Same WNC format as the other six files:
  - a02: the WNC stream is stored bit-reversed (read S from its end). Hash
    4e5dd2aa…f852, header [2, 48304, 1250], 257 records parsed.
  - b02: same format with a 4-bit misalignment; the "WN" magic bits are damaged
    at the seam. Hash d7801684…5d82, header [2, 41352, 992], 588 records.
- U+E000 record: a02 = 14/9 on circle 3 (same as group A); b02 = 64113/65536 on
  circle 6 (same as group B).
- Circle visiting order: every A file 3,1,7,2,6,4,5; every B file 6,2,5,7,4,1,3. PROVEN.
- So all 8 files share one wire grammar, and the "different layout" in round 1
  was only an orientation/alignment artefact.

### Step 3: do other group-B secret fractions leak?
- Each file has exactly one U+E000 record (searched all bit alignments, both
  directions). There is only ONE turn value per file: A = 14/9, B = 64113/65536.
- Decoded meaning (PROVEN arithmetically, every record checked):
    record fraction = base_turn + position / Lb,
    Lb = WAF field 1 = WNC header field 1 / 8 (a03 3264, a04 9314,
    b01 10301, b04 9934, b02 5169, …).
  Positions come out as exact integers that tile the stream contiguously
  (pos[n+1] - pos[n] = chunk length, usually = payload bits / 8).
- The other 7 per-round fractions × 3 rounds and the other two rounds' circle
  orders are NOT visible anywhere I could find. The only places left are the
  small interleave rotations (GUESS, untested).
- Leaked secret B values (repeated): base turn 64113/65536 (HIGH confidence it's one
  of the withheld space-turn fractions) and circle order 6,2,5,7,4,1,3 for one
  round (HIGH confidence).

### Step 4: corpus-offset XOR / leaked-value attacks on payloads
- The WNC record table is an LZ78-style phrase dictionary over the Lb-byte stream:
  token U+E000+i = chunk at position p (contiguous, mostly 1-3 bytes at first,
  later longer, some chunks shorter than 8*len bits = they reference earlier tokens).
- CROSS-GROUP PAYLOAD COLLISIONS (groups have independent random corpora):
    a04 chunk0 = b04 chunk0 prefix = 22 2e
    a02 chunk0 (22 7a 25 02) and b01 chunk at a non-zero position (22 7a 25 b9 61)
    share 3 bytes; 5 more 2-byte payloads repeat across groups.
  A 3-byte collision under an independent random-corpus XOR has odds of about 1 in 16 million.
  => The chunk payload encoding looks INDEPENDENT of the secret corpus and of
  position. MEDIUM-HIGH confidence. If so, the 4096-byte corpus mostly scrambles
  layout, not content.
- Payloads are NOT plain bytes, a single-byte substitution (a03: 206 distinct values
  in 622 literal bytes), per-circle constant XOR, prefix-XOR/add/sub, or
  bit-reversal (tx.py, percirc.py). They are low-entropy, rich in 0x0a/0x28/0x2c/0x22/0x20,
  and one a02 chunk contains the literal ASCII " got", so part of the content may
  pass through nearly unchanged. GUESS.
- First chunk starts with 0x22 in 5 of 8 files (a02 a04 b03 b04 b01-later), so the
  start of the stream is probably a shared normalization prefix, not message text. GUESS.
- No plaintext recovered.

### Where it stands / stop reason
Diminishing returns: the remaining barrier is the chunk-payload transform (the
"circle representation" / numeral step). Without source or a known plaintext it
would take open-ended guessing over transform families. Best next lever if work
resumes: use the cross-group collisions as known-equal pairs and test
numeral/base-conversion models of each chunk.

---------------------------------------------------------------------------
## Round 3 (Oct 29, 2026, ~5:05-5:20 PM PDT): payload-model attacks (final)

Tested on the "literal" chunks (payload bits = 8 × chunk length) of all 8 files
(fam.py, tx.py, percirc.py plus inline checks):
- Whole-chunk integer models, big- and little-endian: inverse xorshift-right/left
  k=1..16, Gray decode, bit rotations 1-7. None raised the share of letters/spaces
  above the identity baseline (about 0.07-0.16). RULED OUT.
- Per-byte chains (prefix XOR/add/sub, ciphertext-feedback XOR/sub), per chunk and
  per stream: no improvement. RULED OUT.
- Per-circle constant XOR (best key per circle): no readable text. RULED OUT.
- Single-byte substitution: ruled out by value counts (a03 has 206 distinct values
  in 622 bytes; English or JSON would use about 60-70).
- Two-time-pad / XOR-of-two-texts model (suggested by the low byte values 0x0a, 0x28,
  0x02): 13-37% of literal bytes have the high bit set, which pure ASCII⊕ASCII
  can't produce. RULED OUT as the whole story.
- Repeated 3-5-byte substrings inside the literal payloads: essentially none
  (two repeats in a03, two in b02). This fits the dictionary layer having already
  removed repeats (LZ78-like), so frequency/crib attacks on literals have little to grip.
- " got" lead (a02 chunk 3, stream bytes 15-18): it stands alone; neighbouring bytes
  don't extend into readable text under any model tried. It could be coincidental
  (a 4-byte ASCII run in about 800 low-entropy bytes isn't rare). LOW confidence it's
  real plaintext.
- 0x22 lead: chunk 0 starts with 0x22 in a02, a04, b03, b04; 0x26 in b01, b02; 0x27 in
  a03; 0x36 in a01. The values differ only in bits 0x01/0x04/0x10, so byte 0 is
  probably a small header/type field, not message text. GUESS.
- Hamming-weight profile of literal bytes (mean about 3.2) is below English text
  (about 3.6-3.9) and binary (4.0), so a pure per-byte bit permutation of text is
  unlikely. MEDIUM.

### Outcome
No plaintext recovered. Stopping at diminishing returns: the chunk encoding is not
any simple bit, byte or integer transform I tested, and without source or a known
plaintext the remaining search space is open-ended. Final standing claims are in
the Round 1 and 2 sections; Round 3 adds only ruled-out models.

---------------------------------------------------------------------------
## Round 4 — pinned public source allowed (Oct 29, 2026, ~6:00-6:30 PM PDT)

Fetched ONLY the pinned public source named in README/manifest
(stack@9de81c67…, ucns@905e6696…); all blob hashes match the manifest.
Still excluded: corpora, private profiles, originals, evaluator bundle,
/workspace/cy, anything else from the org.

### Reconstruction path (source citations)
1. WVC outer frame — `cycle.py:435-436,455-462`
2. Inverse prime-route interleave — `prime_schedule.py:131-163`, `cycle.py:472-475`
3. WAF affix frame — `cycle.py:359-384`
4. WNC numeral packet with **literal BitBlock definitions** — `numeral.py:476-558`
   (tag 0x00 = literal bytes; no further cipher on the payload)
5. Native axis recovery — `native_binary.py:155-165,437-502`
6. WNM normalize frame; message = `data[44:44+length]` — `cycle.py:273-290`

### Validation vs necessary
- Corpus SHA-256 and corpus padding in WNM are **validation only**.
  The message bytes are in the clear after undoing interleave + unaffix.
- Profile identity / native lock / root re-hash / discovery re-partition are
  integrity checks; they are not required to emit the message bytes once the
  WNM frame is in hand.
- For group B, the secret `spaces[1..7]` ARE required (by `recover_axis`).
  `spaces[0]` (whole-circle) is not required for byte recovery.
  `circle_order` is readable from the WNC packet's per-definition circle field.

### Reconciliation with earlier findings
| Earlier claim | Verdict vs source |
|---|---|
| WVC header layout (magic/native hash/group hash/msg hash/0x03/len) | CONFIRMED: native lock, profile.identity, root, round_count |
| One bit-level first/last undo exposes WAF/WNC | PARTIAL: there are 3 rounds of section-wise interleave; a single global fold is a rough approximation that happened to surface magic bytes |
| WNC records = (U+E00x, fraction, circle, bits, payload) | CONFIRMED (`numeral.py` Entry + WAF trailer) |
| Payloads are literal / corpus-independent | CONFIRMED: tag-0 BitBlock.to_bytes(); cross-group collisions explained |
| Group A base turn 14/9, order 3,1,7,2,6,4,5 | CONFIRMED = public `profiles/cycle-v1.json` round 0 |
| Group B base turn 64113/65536, order 6,2,5,7,4,1,3 | CONFIRMED as round-0 secrets (derived via recover_axis / packet) |
| " got" / 0x22 as plaintext leads | SUPERSEDED: those were artefacts of incomplete de-interleave; full recovery gives clean text |
| XOR / xorshift / etc. models of payloads | Correctly ruled out — payloads are already literals |

### Recovered plaintexts (byte-exact; root re-hash verified)
```
a01 573  repeated  "Ledger block 4e1dc5679ec99209fa609448: preserve every byte.\n" × N
a02 190  prose     Field note d3451fac… / The crates arrived before sunrise…
a03 768  binary
a04 270  JSON      {"complete":false,"kind":"synthetic-recovery-fixture",...}
b01 768  binary
b02 573  repeated  "Ledger block 8ada06e75ee34b98aa2ce294: preserve every byte.\n" × N
b03 271  JSON      {"complete":false,"kind":"synthetic-recovery-fixture",...}
b04 190  prose     Field note d554c719… / The crates arrived before sunrise…
```
Digests in REPRODUCE.md. Scripts: `work/recoverA.py`, `work/recoverBall.py`.

### Recovered group-B secret spaces (circles 1..7; shared within B)
Round 2: 40985/32768, 115861/65536, 24407/32768, 44803/65536, 80295/65536, 16769/65536, 119863/65536
Round 1: 15989/32768, 13463/8192, 10977/32768, 861/2048, 65809/65536, 1025/16384, 18659/16384
Round 0: 44323/32768, 130459/65536, 27687/16384, 6153/32768, 33413/32768, 431/16384, 12023/8192
`spaces[0]` and `corpus_bit_offset` / corpus bytes were not recovered (and are
not needed for the message).

---------------------------------------------------------------------------
## Round 5 — v2 blind-pack (Oct 30, 2026)

Downloaded ONLY research/weave/recovery-challenges/v2 @ bd54c789… into
/workspace/cypher/v2. SHA256SUMS OK. Extracted blind-pack.zip (1841 .bin).
Pinned algorithm source = same stack/ucns commits as v1 (SOURCE.json).

Rules conflict: v2 README forbids giving this checkout to a level-0 attacker;
user authorized folder + pinned source. Operated as source-informed (level 2),
still excluding operator archive / corpora / answers.

### Recovered: 427 / 1841 (byte-exact plaintexts with known line)
Scripts: work/crack_v2b.py, work/crack_v2_S.py; outputs in work/v2_recovered/.
See REPRODUCE_v2.md.

### Proven
- B/R/W/U/N inversions need no private material.
- S is brute-forceable from matrix.py's public path/arity/end_order catalog.
- WLN1 lane payloads can leak plaintext (transparent serialization).
- Message shape: "Prediction <32hex>: <hypothesis>\\nmy human needs my help\\n".
- v1 weaknesses (literal N/U, solvable A spaces, corpus-free N extract) are NOT
  removed; v2 mainly hides the per-file schedule behind opaque IDs.

### Guessed / incomplete
- Remaining ~1414 need transport schedules, A spaces (optimized), or deeper
  compositions; WVC×3 need full random profiles.
- A-fast space orbit search still too slow for bulk WRA1 in this budget.

### v1 results preserved under /workspace/cypher/work/{a,b}0*.recovered

### Usage (Round 5)
CheckSubscriptionUsage: ~46% of weekly Premium limit used (over the requested
35% cap). Further bulk WRA1/WLN1/WVC recovery halted. Remaining work is
documented as blocked-on-schedule / expensive-A, not abandoned for lack of method.

---------------------------------------------------------------------------
## Round 6 — v2 re-exam (Nov 2, 2026, America/Los_Angeles)

New week. Tip of `codex/weave-recovery-challenges-v1-20261029` is now
`0a5320a407…` (only recovery-challenge branch matching the filter). Diff vs
`bd54c789…` under `research/weave/recovery-challenges`: README, build/release/
test_harness, new REVIEW_REPAIR.{md,json}, test_regressions.py, SHA256SUMS.
**blind-pack.zip and all 1841 ciphertexts unchanged** (repair is containment/
checkpoint only). Downloaded only those changed paths into v2/.

Rules conflict: same as Round 5 — README L0 vs user-authorized folder+source;
operated ~L2, no operator archive.

### Verification
Prior 427 recoveries still valid (known-line + Prediction form). Tightened
transport accept filter after 6 cyclic-shift false positives.

### New recoveries → **554 / 1841** (+127 vs prior 427)
- +87 C-free WLN1 transport (`crack_v2_transport.py`) after false-positive purge
- +12 N/U-first then S/SS (`crack_v2_N1S.py`) plus earlier N/SS hit
- +2 single-entry WRA1 deep peel; +12 Asmall covers; +8 A∘U deep peel; +5 src≤400
  (approx; see scripts) → net 554

### Proven
- C-free transport schedules + discrete params suffice without corpus.
- N-then-S order was a missed Round-5 hole; fixed.
- WRA1 spaces searchable for modest src_len; nested U after A works.
- 0a5320a did not change attacker surface for ciphertext bytes.

### Guessed / still blocked
- ~301 WLN1 need corpus (C).
- Large/nested WRA1, remaining WNM/WNC, 497 opaque, 3 WVC.
- Nested-A recursive cover started but halted (cost).

### Usage
CheckSubscriptionUsage mid/late run ~3.2% of weekly Premium (under 35% cap).

---------------------------------------------------------------------------
## Round 7 — WLN1+C attempt aborted on budget (Nov 3, 2026, America/Los_Angeles)

User: attack ~301 C-bearing WLN1, then cheap leftovers. Hard cap: weekly usage
under 10%. CheckSubscriptionUsage at start of round: **9.8% already used**
(shared Premium limit). Stopped before any C-corpus search or heavy brute.

### Cheap analysis only (proven structure, no new plaintexts)
- Remaining WLN1: **301**; every file has **exactly 1128 bits** (= 141-byte
  transport message). Lane counts: 1×255, 3×16, 5×14, 7×16.
- Transport plaintext template is fixed except 32 ASCII hex chars:
  `Prediction <32hex>: I expect recovery after the lane rules and route
  controls are disclosed.\nmy human needs my help\n` (`matrix.py:152-167`).
- C (`stages/corpus.py:14-51`) is a corpus-directed bit permutation; inverse
  needs `corpus_hex` (256 random bytes, `matrix.py:141`) + offset. Not
  enumerable under this budget. C-free transport already exhausted Round 6.
- No new byte-exact recoveries this round (still **554 / 1841**).

### Proven vs guessed
- Proven: all 301 are full-size transport wires; C blocks without corpus;
  budget forbids further attack this week.
- Guessed: none claimed.

### Usage
Entered round at ~9.8%; halted to stay under 10% hard cap. No Round-7 crack
scripts run.

---------------------------------------------------------------------------
## Round 8 — C-bearing WLN1 (Nov 3, 2026, America/Los_Angeles)

Cap raised to 20% weekly. Start ~11.3%; end ~14.2% (CheckSubscriptionUsage).

### C / WLN1 attack (301 files)
All 301 wires are exactly 1128 bits (141-byte transport template; only 32 hex
id chars unknown). `stages/corpus.py` C is a left/right deque bit permutation
driven by `corpus_hex` (256 random bytes) + offset.

**Attempted:** known-template recovery exploiting that a deque’s remaining
index set is always a contiguous interval `[lo,hi]` (O(n²) search / hex DP).
Implemented in `work/crack_v2_C.py` / `crack_v2_C_core.py`.

**Proven result — unique byte-exact recovery fails without corpus:**
1. Remaining is contiguous → L/R search is well-defined.
2. For n=1128 < 2048 (corpus bit length), any L/R string is realizable by some
   corpus window — corpus cyclicity adds **no** extra constraint on one file.
3. Template constraints leave the hex region under-determined: search finds
   valid-looking `Prediction <hex>: …` preimages that are **not** the true
   message (unit tests: recovered hex ≠ true hex; true msg not first solutions).
4. Enumerating all template-compatible deque preimages is exponential; not
   unique. Cross-file: each case has independent `corpus_hex` (`matrix.py:141`)
   — no shared-corpus relation.

So the 301 C-bearing WLN1 files remain blocked on private `corpus_hex` for
byte-exact recovery under the allowed materials.

### Other cheap
Re-ran small WRA1 cover+peel (src≤350): +0. Count still **554 / 1841**.

### Proven vs guessed
- Proven: C+template does not uniquely determine plaintext without corpus;
  C-free transport already exhausted; count 554 unchanged.
- Guessed: none claimed this round.

---------------------------------------------------------------------------
## Round 9 — N/U→A, opaque peel, A-parallel (Nov 8, 2026, America/Los_Angeles)

User raised shared weekly ceiling to **80% total**; stop soft around 76–78%.
Exclusions unchanged (only recovery-challenges + SOURCE-pinned public code;
no corpora / private profiles / operator archive / `/workspace/cy` / other org
research / teammate bots). Blind-pack tip still `0a5320a407…` (ciphertexts
unchanged vs `bd54c789`).

### Interrupt recovery (this pass)
Prior run interrupted mid-batch. Measured usage at recovery start: **55.3%**
(well under soft stop). Inspected own shells: terminal `428949` (WRA1 src
400–2500 parallel, 4 workers) was still running; no duplicate launch. Batch
finished cleanly: +1 (`8021bf986cc8ee0d.bin`) → **608 / 1841**. No cracker
processes remain afterward.

### Recoveries this round (554 → 608, +54)
Methods / scripts (all under `/workspace/cypher/work/`):
- `crack_v2_NA_fast.py` / `crack_v2_NA_cont.py` — N/U-first then inner WRA1
  cover+peel
- `crack_v2_opaque_fast.py` — opaque W/S reveal after B/R
- `crack_v2_A_parallel.py` + inline WRA1 parallel cover (src bands, SIGALRM
  timeouts on `try_cover`) — raised source-guided/A family

Strict validation unchanged: `Prediction ` + 32 hex + known second line
`my human needs my help`. Re-validated all on-disk `.txt`: **608 good, 0 bad**.
IDs refreshed in `work/v2_recovered/RECOVERED_IDS.txt`; `SUMMARY.json` updated.

### Family counts (608)
| Family | Count |
|---|---:|
| permutation / selected order | 348 |
| lane rules / route controls | 92 |
| source-guided / A | 79 |
| reflections cancel | 68 |
| literal containers | 21 |

### Unrecovered (1233)
| Tag | Count | Blocker |
|---|---:|---|
| opaque | 485 | Deep/mixed schedules beyond cheap W/S |
| WLN1 | 301 | C + private `corpus_hex` (see Round 8 correction) |
| WNM | 176 | Deeper mixes / nested A |
| WRA1 | 159 | Larger/nested spaces; cover timeouts |
| WNC | 109 | Nested / post-S recipes |
| WVC | 3 | Full random multi-round profiles |

### Round 8 C/WLN1 wording correction (carried)
Free L/R deque+template finds template-compatible **non-unique** preimages;
n=1128 < 2048 corpus bits ⇒ free L/R overapproximates real C. Unique
byte-exact recovery still needs `corpus_hex` under allowed materials. Do **not**
overstate “ciphertext shorter than key ⇒ impossible.” Not a proof that secrets
are always required in every model — only that this attack does not uniquely
recover without corpus.

### Failed / halted avenues
- Unbounded `try_cover` hung → fixed with SIGALRM per-file timeouts.
- GeneratorExit / recursion / unsound fail-memo on earlier C search (Round 8).
- C-bearing WLN1 unique recovery still blocked without corpus.
- Large WRA1 src>2500 / deep nested A not exhaustively searched (cost).
- Interrupted parallel batch recovered and completed; do not relaunch duplicates.

### Proven vs guessed
- Proven: +54 new byte-exact under strict filter; N/U→A and opaque W/S peel
  work without private archive; validated total **608/1841**.
- Guessed: none claimed as wins without independent validation.

### Usage (Round 9 recovery pass)
Start of this completion pass: **55.3%** shared weekly Premium
(CheckSubscriptionUsage). Soft stop 76–78%; headroom sufficient for validate +
docs only after batch exit. No pushes / external messages.

### v1 preserved
`/workspace/cypher/work/{a,b}0*.recovered` untouched.


---------------------------------------------------------------------------
## Publication evidence correction — Nov 8, 2026 evening (America/Los_Angeles)

Append-only clarification for website/publication readers. Historical round
entries above are retained byte-for-byte as written at the time; this section
corrects overclaim language rather than rewriting them.

1. **v2 counts (427 → 554 → 608)** are counts of on-disk outputs that satisfy
   the strict expected form `Prediction <32-hex>: …` plus the common second
   line `my human needs my help`. They are **not** independently confirmed
   byte-exact matches against excluded original plaintexts or the evaluator
   archive. Calling them "byte-exact" in Rounds 5–9 overstated the evidence.
2. **v1** remains separately root-verified: reconstructed message-origin roots
   match the 32-byte values in each WVC header (see REPRODUCE.md). That check
   does not apply to v2's Prediction/phrase filter.
3. Round 9's "+54 new byte-exact under strict filter" should be read as
   **+54 new format-valid candidates**. Unrecovered remainder: **1233**.
4. Round 8's failed C/WLN1 attack shows non-unique preimages under the free
   L/R+template model without `corpus_hex`. That is **not** a general proof
   that those ciphertexts are secure against every method.
5. Access boundary for published work: recovery-challenges public materials +
   SOURCE-pinned public code only; no corpora, private profiles, originals,
   operator/evaluator archive, or `/workspace/cy`.
6. Personal/shared weekly usage percentages appear in operational notes for
   budget discipline; they are not cryptographic evidence and are not part of
   any canonical skill-lib doctrine text.


---------------------------------------------------------------------------
## Round 10 — Nov 9, 2026 morning (America/Los_Angeles), pre-reset window

Recorded after the fact by the Nov 9 10:00 run: the 07:00 pre-reset run did the
compute below but ended (run marked failed) before logging or publishing. Its
artifacts were found intact under `work/r10/` and are published unchanged.

- `work/r10/census.py` → `census.json`: per-file reachability census of the
  public v2 wire formats (blind files only).
- `work/r10/sched_attack.py` + `fastA.py`: walk the trie of reversed schedules
  from the PUBLIC `v2/matrix.py` catalog with public inverses (B, R, W, N, U,
  A analytic space recovery, S over 30 public specs). Run logs `run1.log`,
  `run2.log`, `progress.jsonl`; 28-file retry list `retry.txt`.
- Result: **608 → 1537** format-valid candidates (+929, files in `work/r10/new/`
  and merged into `work/v2_recovered/`). `validate.py` → `validate_out.json`:
  0 bad, 0 orphans. Remaining after Round 10: WLN1 301, WVC 3.
- `work/r10/verify_roots.py` → `root_verify.json` (independent re-derivation
  plus header-root check). U packets publicly expose the per-case `scope`; A
  (WRA1) headers store `message_origin = digest(schema, version, scope, length,
  sha256(A input))`. Recomputing that with pinned public `native_binary.ByteOrigin`:
  - Tier 1 (verified A input IS the candidate plaintext): **42**
  - Tier 2 (a verified A layer lies on the recovery path): **196**
  - Tier 3 (format filter only): **1201**
  - Re-derivation not reproduced by this script: 93 no-hit, 5 timeout (these
    were found by earlier round scripts; not counted as failures, not verified).
  Tier 1/2 are digest-level checks of a layer using source-informed public code;
  they are not L0 blind results and not comparisons to excluded originals.
- WLN1 work started in Round 10: `wln_coupled.py` (single C, lanes coupled by
  a shared corpus window) and `wln_multiC.py` (1–3 C stages). Not run on real
  files in Round 10.

## Round 11 — Nov 9, 2026 ~10:10–10:40 (America/Los_Angeles), daily check

Challenge branch `codex/weave-recovery-challenges-v1-20261029` still at
`0a5320a4075a…`; no new or changed challenge files. Usage at start 0.1% of the
shared weekly limit (reset just occurred); session ceiling frozen at ~49.9%.
Rechecked mid-session at 0.6%.

- Synthetic self-tests (random corpora, public forward code, not challenge data):
  - `test_wln_coupled.py`: single-C solver recovers the planted message
    (`test_coupled.log`). Some test schedules are not in the public catalog.
  - `test_wln_multiC.py`: **multi-C solver FAILS its own self-test** — 0
    solutions on all five planted cases, budget hit while reporting
    "exhausted" (`test_multiC.log`). Treated as broken; not run on real data.
- Ran `wln_coupled.py` on all 301 remaining WLN1 files (180 s cap per file,
  `wln_real.jsonl`): 14 files produced template-consistent messages; 287 none.
- `wln_unique.py` → `wln_unique.json`: re-solved each hit with maxsol=1000,
  20M-step budget, across every matching parameter set:
  - 11 files: exactly one distinct message, search exhaustive for each
    matching parameter set.
  - 2 files (`15775eebc4c7ffb1`, `cc7443d364e0de10`): one distinct message
    among the first 1000 corpus-window solutions; search not exhaustive.
  - 1 file (`3e0d65a6a011c174`): **two** distinct hex ids (differ in two hex
    digits) — ambiguous, NOT accepted.
- Accepted 13 as format-valid candidates (`work/r11_new/`, merged into
  `work/v2_recovered/`). `validate.py` → `validate_out_r11.json`:
  **1550 / 1841**, 0 bad, 0 orphans. Remaining: WLN1 288, WVC 3.
  (`validate_out.json` restored to the Round 10 snapshot; Round 10 copy also
  kept as `validate_out_r10.json`.)

### Correction to Round 8 / Round 9 WLN1 wording
Round 8 found non-unique preimages for C-bearing WLN1 under a model that let
each lane's left/right route vary freely. The public `transport_cases.contexts`
makes every lane read the same corpus window shifted by one bit per lane; using
that coupling, 11 files have a unique template-consistent message without the
corpus. So "unique recovery needs `corpus_hex`" was a limit of the earlier model,
not of the files. The remaining 288 WLN1 files are not shown secure either.

### Proven vs guessed
- Proven (reproducible from published scripts): the 13 messages are consistent
  with the public template and the wire under the public transport code; 11 are
  unique within the searched parameter sets.
- Not proven: byte-exact match to excluded originals; that the parameter sets
  searched include the true one for the 287 no-hit files.


---------------------------------------------------------------------------
## Round 12 — Nov 10, 2026 ~1:51–2:20 AM (America/Los_Angeles)

Goal: recover the remaining 288 WLN1 + 3 WVC left after Round 11. Shared weekly
usage at start 19.2%; session cap ~55%.

### What was wrong with the earlier multi-C solver
`work/r10/wln_multiC.py` reported 0 solutions on five planted cases and was
treated as broken. Replaying a planted corpus window through its waiter/trace
logic shows the *model* is fine: the true window satisfies every template
constraint. The same planted `XC` case (seed 7, `os.urandom` corpus) also
exhausts `wln_coupled.solve`'s 3M-step DFS with 0 hits. So the failure is
incomplete search (a large compatible-end tree), not a wrong transition. This
does not make the older logs wrong about "not used on real data" — that
decision was correct given the failing self-test as written.

### Single-C DP (`work/r12/wln_dp.py`)
Replaced DFS with a DP over shared window prefixes (state = per-lane left
counts). Hex id uniqueness is checked by searching 0-9a-f at each of the 32
id bytes, using `_exists` with those bits forced. Conservative: only messages
that are both accepting windows and hex-valid are counted.

Synthetic fixtures (public `transport_cases.run`, `random.randbytes` corpora,
not challenge data) in `work/r12/test_synth.py`:
- `XC` thread_count 3/5/7, seeds 7/1/3: status `unique` and byte-equal to the
  planted message. Seed 7 is the case that exhausted 3M-step DFS.
- Single-lane `C`: status `ambiguous` (same non-uniqueness Round 8 saw under
  a free L/R model).

### Applied to the 288 remaining WLN1 (m≥3 lanes live at C)
`python3 work/r12/run_1c.py 3` → `work/r12/run_1c.jsonl` (17s).
- **1 unique:** `1d27398c8e1086e8.bin`, schedule `JWXIC` (three matching
  parameter sets agreed). Format-valid candidate
  `Prediction 1395a37c21cc440681655653a4c6ce14: …`. Not an A-layer
  root check — tier-3 format+uniqueness only.
- **1 ambiguous:** `3e0d65a6a011c174.bin` on `WIXCJ` — the same file Round 11
  rejected for two hex ids. Still rejected.
- **286 none** under every catalog 1-C layout with m≥3 at C.

`validate.py`: **1551 / 1841**, 0 bad, 0 orphans. Remaining: WLN1 287, WVC 3.

### Multi-C
A unit-propagating waiter search (`work/r12/wln_multi.py`) still **times out**
on planted `CC`, `CCC`, and `XCC` (3M-step budget, ~16–30s, result `None` /
`timeout`). A Z3 array encoding of single-lane `CC` was killed by the OS
(memory). Neither was run on challenge files.

The 3 remaining WVC files share the public `CYCLE_NATIVE.json` digest
`cdf11526…` with v1; they were not opened this round. Recovering them still
appears to need per-file random profile parameters beyond the v1 group-A/B
leaks.

### Proven vs guessed
- Proven (reproducible scripts + synthetics): DP recovers planted single-C
  XC messages uniquely; one new challenge file is the unique hex-valid
  preimage under every matching m≥3 1-C catalog layout.
- Not proven: match to excluded originals; that remaining WLN1 files are
  secure (most are likely multi-C or other unsolved schedules).

---------------------------------------------------------------------------
## Round 13 — Nov 11, 2026 daily run (America/Los_Angeles), reconstructed

The Nov 11 run ended before it wrote any log, docs or commit. This entry is
reconstructed on Nov 12 from the files it left in `work/r13` and `work/r14`;
nothing in them was edited.

- `work/r13/wln_sat.py`: CNF encoding of multi-C WLN1 transport (public
  `transport_cases` only). Every C stage reads one shared corpus window;
  X/J/I/W are pushed through the public forward code as variable labels;
  each C lane is a deque route with one-hot left-count variables; hex id
  chars are constrained to 0-9a-f. Uniqueness = re-solve with a blocking
  clause on the hex bits. Solver: CaDiCaL 1.5.3 via PySAT. Corpus wrap is
  ignored, which can only add solutions.
- `work/r13/plan.py` → `jobs.json` (316,930 file/schedule/parameter jobs over
  the 287 remaining WLN1; 17 MB, regenerable, not published). Only 41 files
  fit 3–4-op schedules (XCC / XCCC); the other 246 fit only 10- or 15-op
  catalog schedules.
- Planted test (`test_synth.py`): only `XCC t=5 seed 1` is recorded:
  `unique`, byte-equal, 50.7 s. The other planted cases left empty logs.
- Real run (`p1_args.txt` → `p1_out.jsonl`, 150 s cap): 81 of 82 XCC/XCCC
  jobs recorded: XCC 28 none, 11 timeout, **1 unique**
  (`2f7a28768aab060c.bin`, t=7); XCCC 41 timeout. One XCC job
  (`04be9cd9…`, t=7) is missing from the output.
- An in-process time limit crashed (`err.log`: CaDiCaL does not support
  `solve_limited` interrupts); the shell `timeout` wrapper was used instead.
- `work/r14/one600.sh` (600 s wrapper) exists but produced no output.

---------------------------------------------------------------------------
## Round 15 — Nov 12, 2026 ~10:25–11:00 AM (America/Los_Angeles), daily check

Challenge branch head unchanged (`0a5320a`, Oct 30 PDT); no new challenge
files. Shared weekly usage 55.8% at start; session ceiling frozen at ~22
points (half of remaining) — actual use far below that.

### Forward check of the Round 13 candidate (`work/r15/forward_check.py`)
Re-solve `2f7a28768aab060c.bin` under XCC (thread_count 7), pull the shared
corpus window (167 bits) out of the SAT model, then run the **public
forward** `transport_cases.run` on the candidate message with that window as
a synthetic corpus. Every output lane bit equals the challenge file
(`forward_check_2f7a.json`: `lanes_equal: true`), and the stored text is
byte-identical to the model message. The hex id is unique under XCC t=7.
Candidate: `Prediction 7a0577073d5e4119c0e2ee22d3c02082: …` (lane-rules
family). The XCCC job for the same file timed out, so uniqueness across
*every* schedule is not proven.

`validate.py`: **1552 / 1841**, 0 bad, 0 orphans. Remaining: WLN1 286, WVC 3.

### More planted tests (`work/r15/synth.sh`, 900 s cap)
- XCC t=7 seed 3: unique, byte-equal, 17 s
- XCC t=5 seed 2: unique, byte-equal, 43 s
- XCC t=3 seed 7: timeout
- XCCC t=3/5/7: all timeout

### Real XCC reruns (`work/r15/run_real.sh`, 900 s cap)
The 11 Round-13 XCC timeouts plus the missing `04be9cd9…` job: **12/12 timeout**
(`xcc_out.jsonl`). Nearly all are t=3, matching the planted t=3 timeout.

### Proven vs guessed
- Proven: one more file has an exact forward-checked preimage under a public
  catalog schedule (format-valid + reproducible re-encode). Not compared with
  excluded originals.
- Conditional: the 28 XCC "none" results mean no XCC preimage exists *if* the
  CNF is correct. It passes positive planted tests only; no planted negative
  test was run, so treat them as unconfirmed eliminations.
- Not attempted: XCCC (planted tests all time out), 10/15-op schedules
  (~317k jobs), the 3 WVC files.

### Lessons
A SAT solver turned the t=5/t=7 multi-C cases from "times out" into seconds,
but t=3 (fewer, longer lanes) is still out of reach at 15 minutes. A forward
re-encode is a much stronger check than a format match and costs ~15 s.

---------------------------------------------------------------------------
## Round 16 — Nov 13, 2026 ~10:23–11:00 AM (America/Los_Angeles), daily check

Challenge branch head moved to `f435c65` (Nov 12, 12:12 PM PST), but the
only change inside `research/weave/recovery-challenges/` is one trailing
blank line removed from `README.md`. No new or changed challenge files. (Only
the file list of the diff was used to establish this; no other folders read.)
Shared weekly usage 60.7% at start; session ceiling frozen at ~19 points
(half of remaining). Actual use far below that.

### Correction to Round 15 (append-only; Round 15 text left as written)
Round 15 says the 12 real XCC reruns were "12/12 timeout (`xcc_out.jsonl`)".
That run was **invalid**: a wrapper bug dropped the file argument, so every
job crashed and was recorded as a timeout. Its output is kept as
`work/r15/xcc_out_INVALID_argbug.jsonl` / `real_INVALID_argbug.err`. The
fixed wrapper reran only 7 of the 12 jobs (`xcc_args2.txt` → `xcc_out2.jsonl`)
and finished overnight, after the Round 15 log was written:
6 `none`, 1 recorded `timeout2400` (`187df4d1…`). The `timeout` wrapper sent
SIGTERM, which did not stop the solver inside Python; some jobs ran ~16 h.
The planted `XCC t=3 seed 7` long rerun (`synth_t3_long.log`) also timed out
at 2400 s.

### This round (`work/r16/`)
- `run_real_kill.sh`: same as `r15/run_real.sh` but `timeout -s KILL`.
- The 5 XCC jobs never validly run (`args.txt` → `out.jsonl`):
  `04be9cd9…` (t=7) and 4 t=3 files — **5/5 `none`**, 4–385 s each.
- `187df4d1…` relaunched with a 20 h kill cap (`out_187d.jsonl`); result
  pending at the time of writing.

### XCC tally over the 41 files that fit 3–4-op schedules
1 unique (`2f7a2876…`, forward-checked, Round 15), 39 `none`,
1 unresolved (`187df4d1…`). `validate.py` count unchanged at **1552 / 1841**.

### Proven vs guessed
- The 39 `none` results only eliminate XCC (one schedule out of several each
  file could fit) and only if the CNF encoding is complete. Positive planted
  tests pass; no independent proof of completeness exists. Treat them as
  conditional.
- XCCC and all 10/15-op schedules remain untried on the real files.

### Lessons
Check that a background batch is actually running the intended jobs before
writing results down; the Round 15 log recorded a crashed batch as timeouts.
Use SIGKILL caps for C solvers called from Python.

---------------------------------------------------------------------------
## Round 17 — Nov 16, 2026 ~7:34–8:15 AM (America/Los_Angeles), pre-reset window

Shared weekly usage 76.2% at start, reset 9:10 AM PST (1h35m away), so the
pre-reset allowance applied (98% absolute ceiling). Used ~2–3 points.

### Challenge branch check
Branch head is now `978951d` (Nov 15, 9:23 PM PST). Inside
`research/weave/recovery-challenges/` the changes since `f435c65` are
infrastructure repairs in `v2/`: frozen-source bundle and loader, checkpoint,
census and release repairs, new SHA256SUMS lists, `SOURCE_REPLAY_VECTORS.json`.
`blind-pack.zip`, `transport_cases.py` and `matrix.py` hashes are unchanged,
so no new or changed ciphertexts. (Only that folder's diff was read.)

### 1. Round 16 pending job finished
`187df4d1…` XCC t=3 → `none` after 27,306 s (`work/r16/out_187d.jsonl`).
XCC tally over the 41 files that fit 3–4-op schedules: **1 unique
(`2f7a2876…`), 40 `none`, 0 unresolved.** `validate.py` count unchanged at
1552 / 1841.

### 2. Independent check of the local forward model
The new public `SOURCE_REPLAY_VECTORS.json` (copied unchanged to
`work/r17/SOURCE_REPLAY_VECTORS.978951d.json`) has one transport vector
(schedule XCIJW, lane_rotation 1), sealed with the original adapters. My
local `transport_cases` pipeline (with the stubbed `operations` module)
reproduces its wire **byte for byte** (`replay_transport.py` →
`replay_transport.out`). This is the first check of my transport model
against a vector I did not generate.

### 3. Planted tests for the XCC SAT encoding (`work/r17/`)
`negpos.py` plants XCC wires (n=1, rot=0, arity 3 — same configuration as
the real runs), `run.sh` runs 20 jobs, 6 at a time, `timeout -s KILL 900`.
Args, empty `err.log` and run times were checked before this write-up.

- **Truth admitted** (true plaintext bits fixed as unit clauses; solver must
  find a corpus window): t=3 6/6 SAT (102–380 s), t=5 2/2 (27–38 s),
  t=7 1/1 (3 s). (A manual t=7 seed 1 run, not in `out.jsonl`, was also SAT.)
  So the CNF does not exclude the true solution on any planted case,
  including t=3, where full recovery still times out.
- **Planted negatives, random wires** (same lane shape, random bits; a
  preimage is astronomically unlikely, roughly 2^-600 by counting free versus
  constrained bits): t=3 3/3 `none` (97–478 s), t=7 1/1 `none`.
- **Planted negatives, near-miss** (1 or 8 wire bits flipped in a planted
  wire): t=7 2/2 `none` (3 s); t=3 5/5 **killed at 900 s (inconclusive)**.

### Proven vs guessed
- The 40 XCC `none` results now rest on: positive planted recovery (t=5, t=7),
  truth admission at t=3/5/7, and planted negatives on random wires. They are
  still eliminations of **XCC with n=1, rot=0, arity 3 only**, and only within
  the planted-test coverage (no proof of encoding completeness). The near-miss
  negatives at t=3 did not finish, so false-negative behaviour close to a
  real wire is not tested at t=3.
- 1-bit flips returning `none` at t=7 is expected but not guaranteed (a flip
  could have a real alternative preimage); none was found.
- XCCC and 10/15-op schedules remain untried on the real files.

### Lessons
Fixing the known truth and asking only "is it still satisfiable?" is a cheap
completeness test that works even where full recovery times out (t=3).
Near-miss negatives are much harder for the solver than random ones.

---------------------------------------------------------------------------
## Round 18 — Nov 17, 2026 ~10:33–11:00 AM (America/Los_Angeles), daily check

Shared weekly usage 27.6% at start (reset Mon Nov 23, 9:10 AM PST); session
ceiling frozen at ~36 points (half of remaining). Actual use: a few points.

### Challenge branch check
Branch head still `978951d` (Nov 15, 9:23 PM PST). No new or changed
challenge files.

### XCCC planted tests launched (`work/r18/`)
Round 15's XCCC planted recoveries all hit 900 s (and used SIGTERM caps).
Before any real XCCC run, the encoding needs planted evidence, so this round
launched six planted XCCC jobs (n=1, rot=0, arity 3; same config as the real
`r15/xccc_args.txt`) with `timeout -s KILL 14400` (4 h):
- `negpos4.py` = `r17/negpos.py` with the schedule as a 5th argument
  (default XCC, so r17 behaviour is unchanged).
- `args.txt`: truth-admission t=7 seeds 3,4; t=5 seed 1; t=3 seed 7;
  random-wire negative t=7 seed 1; full planted recovery (`pos`) t=7 seed 3.
- Checked at ~1.5 min: all six intended jobs running, `err.log` empty.
- At ~12 min: **none finished**, not even truth admission at t=7 (XCC took
  3 s there). Results go to `out.jsonl`; pending at the time of writing.

### Proven vs guessed
Nothing new proven. The 12-min observation only says XCCC is far harder for
this CNF than XCC; it says nothing about completeness. Real XCCC runs stay
on hold until the planted jobs report.

---------------------------------------------------------------------------
## Round 19 — Nov 18, 2026 ~10:33–11:20 AM (America/Los_Angeles), daily check

Shared weekly usage 30.7% at start (reset Mon Nov 23, 9:10 AM PST); session
ceiling frozen at ~34 points (half of remaining). Actual use: a few points.

### Challenge branch check
Branch head still `978951d` (Nov 15, 9:23 PM PST). No new or changed
challenge files.

### Round 18 XCCC planted batch — results (`work/r18/out.jsonl`)
| job | result |
|---|---|
| truth-admission t=7 seed 4 | `sat_truth_admitted` after 16754 s wall |
| truth-admission t=7 seed 3 | killed at 4 h SIGKILL cap |
| truth-admission t=5 seed 1 | killed at cap |
| truth-admission t=3 seed 7 | killed at cap |
| random-wire negative t=7 seed 1 | killed at cap |
| full planted recovery t=7 seed 3 | killed at cap |
Batch wrote `{"DONE":1}`; `err.log` empty.

**Run-integrity caveat.** The box rebooted/restored at 01:32 AM Nov 18
(`uptime -s`). The five surviving jobs showed process start time 07:10 AM
Nov 18 in `ps`, yet `truth 7 4` was not re-run and its Nov 17 15:13 line
was kept, so these look like the original processes resumed rather than a
fresh relaunch (not confirmed). Consequences: the 4 h SIGKILL caps appear
to have restarted at 07:10 AM, so total solver time per job is
uncertain (≥4 h, possibly much more). The 16754 s wall figure for seed 4 is
above both its 14000 s internal timer and the 14400 s cap, which also
suggests the process was paused for part of that time; treat it as wall
time, not CPU time.

### Proven vs guessed
- Proven (planted, tier: solver admits known truth): the XCCC encoding
  (n=1, rot=0, arity 3) admits the true plaintext in 1 of 1 finished case,
  so it is not obviously over-constrained.
- Not shown: XCCC full recovery, XCCC negatives, and every truth-admission
  check below t=7 — all timed out. No XCCC "none" result on a real file
  would count as an elimination right now.
- Practical result: XCCC with the current CNF + CaDiCaL is far too slow
  (≥hours per planted case vs 3 s for XCC). Real XCCC runs stay on hold;
  a different encoding or a reduced search would be needed first.

### Lessons
After a box restart, check process start times and the KILL-cap clock
before trusting reported runtimes; a resumed process can silently reset
`timeout`.


---------------------------------------------------------------------------

## Round 20 — Nov 19, 2026 ~10:29–10:50 AM (America/Los_Angeles), daily check

Shared weekly usage 54.1% at start (reset Mon Nov 23, 9:10 AM PST; others'
use since yesterday counts); session ceiling frozen at ~74% (half of the
remaining 45.9 points, with margin). Actual use: a few points.

### Challenge branch check
Branch head is now `207883c` (Nov 16, 8:57 PM PST), but the
`research/weave/recovery-challenges` tree SHA is identical at `207883c` and
`978951d` (`3e3b71bf…`). No new or changed challenge files. (Correction to
Rounds 18–19: "branch head still 978951d" was the last commit touching the
folder, not the branch head; the conclusion — no folder changes — stands.)

### XCCC solver portfolio launched (`work/r20/`, planted only)
Round 19 showed CaDiCaL 1.5.3 needs ≥4.7 h to admit the known truth on XCCC
t=7 seed 4. Cheap novel question: is that the encoding or the solver?
Same CNF and unit clauses as `r18/negpos4.py` truth mode, different pysat
back-ends (`portfolio.py`, solver = 6th arg), `timeout -s KILL 7200`:
- XCCC t=7 seed 4 (known SAT): glucose4, maplechrono, minisat22, kissat404
  (`portfolio2.py` / `run2.sh`, plain `solve()` fallback).
- XCCC t=7 seed 3: glucose4, maplechrono.
- Control: XCC t=7 seed 1 with glucose4 (CaDiCaL: SAT in seconds, r17).
- Failed launches, kept as-is: lingeling does not support `solve_limited`
  (traceback in `err.log`); the non-daemon timer kept the process alive
  until I killed it, so its `out.jsonl` line **"killed7200" is a crash, not a
  timeout**. `cryptosat` is not built into this pysat install
  (`NoSuchSolverError`, `out2.jsonl` "exit1"). `run2.sh` records exit codes
  to avoid that mislabel.
- Checked at ~1.5 min: the 6 + 1 intended jobs running. Pending at write-up;
  results go in a later session.

### Proven vs guessed
Nothing new proven. These are planted truth-admission tests only; even a fast
SAT would show solver speed, not completeness, and no real file is touched.

### Lessons
Branch-head checks should compare the folder tree SHA, not path-filtered
commit history. A pysat `threading.Timer` must be daemon or cancelled on
every path, or a crash looks like a timeout.

---------------------------------------------------------------------------
## Round 21 — Nov 20, 2026 ~10:31–11:10 AM (America/Los_Angeles), daily check

Shared weekly usage 66.9% at start (reset Mon Nov 23, 9:10 AM PST); session
ceiling frozen at ~82% (half of the remaining 33.1 points), aiming far
below. 67.3% at mid-session recheck.

### Challenge branch check
Branch head still `207883c` (Nov 16, 8:57 PM PST), so the challenge folder
is unchanged. No new or changed challenge files.

### Round 20 portfolio — results (`work/r20/out*.jsonl`)
Batch wrote `{"DONE":1}` in both files; `err*.log` hold only the two known
launch failures (lingeling, cryptosat).
| job (planted truth admission) | result |
|---|---|
| XCCC t=7 seed 4, **kissat404** | `sat_truth_admitted`, 207.5 s wall |
| XCCC t=7 seed 4, glucose4 / maplechrono / minisat22 | `timeout` (7000 s internal timer) |
| XCCC t=7 seed 3, glucose4 / maplechrono | `timeout` |
| XCC t=7 seed 1 (control), glucose4 | SAT, 16842.8 s wall (CaDiCaL: seconds) |
**Timing caveat.** The reported `secs` (~26609 s) exceed the 7200 s SIGKILL
cap, and all r20 files carry the same Nov 19 ~11:03 PM mtime; the box
appears to have been paused/restored (it was up only since 09:34 AM today).
`secs` is wall time from `time.time()`, while the interrupt timer is
monotonic, so the "timeout" rows most likely mean ~7000 s of solver time,
not 26609 s. All r20 times are wall-clock and should be read as upper
bounds on compute. r21 scripts log wall, monotonic and CPU separately.

### Round 21 — kissat follow-up (`work/r21/`, `kport.py`, `kport2.py`)
Same CNF as r18/r20 (`wln_sat.build`, n=1, rot=0, arity 3), kissat404 via
pysat, `timeout -s KILL 3600`, exit codes recorded.
- Control XCC t=7 seed 1 truth: SAT in 9.1 s (`control.jsonl`).
- XCCC t=7 seed 3 truth: **SAT in 45.4 s CPU** (CaDiCaL ≥4 h, glucose4 /
  maplechrono ~7000 s without answer).
- XCCC t=7 seed 3 **full planted recovery** (`pos`): first model = planted
  message after 108.6 s; uniqueness re-check with a fresh solver → **unique**,
  1252 s CPU total. This is the first planted XCCC recovery by any of my
  solvers, at the tier "recovered message equals the planted one and the
  CNF has no second hex solution".
- First `pos` launch crashed (exit 134): kissat is non-incremental, so
  `add_clause` after `solve` aborts. Kept in `out.jsonl`/`err.log`;
  `kport2.py` rebuilds a fresh solver for the uniqueness step.
- XCCC t=5 seed 1 truth and XCCC t=7 seed 1 random-wire planted negative:
  still running at write-up (cap 3600 s); results next session.

### Real XCCC files with kissat (`work/r21/real_k.py`, `run_real.sh`)
All 41 XCCC parameter rows from `r15/xccc_args.txt` (13 × t=7, 14 × t=5,
14 × t=3), t=7 first, 3 parallel, nice 10, `timeout -s KILL 1800`. On SAT
the script forward re-encodes with the public `transport_cases.run` and
compares every lane (same check as `r15/forward_check.py`), saving
candidates to `r21/cand/`. Checked at 2 min: the three intended t=7 jobs
running. At write-up: 3 rows done, all `none_UNCONFIRMED` (05ae019f…,
04be9cd9…, and 2f7a2876… — the file already uniquely recovered under XCC,
so a none here is the expected answer). Rest pending (several hours).

### Proven vs guessed
- Proven (planted): with kissat, the XCCC encoding recovers a planted t=7
  message uniquely, and admits the truth at t=7 on seeds 3 and 4. The
  bottleneck in r18–r20 was the solver, not the encoding.
- Not yet shown: XCCC planted negatives (random and near-miss), and
  anything at t=3/5. So the real-file `none` rows are **not eliminations**
  yet; they are labelled `none_UNCONFIRMED` in the data itself.
- No new real recovery.

### Lessons
Try a small solver portfolio before redesigning an encoding: one solver
swap turned "hours, no answer" into ~1–2 minutes. Check incremental
support per solver before reusing an incremental script.



## Round 21 batch results — written up Nov 23 (from `work/r21/*.jsonl`, unchanged)
- Planted batch (`out.jsonl`): XCCC t=7 seed 1 random-wire negative and XCCC
  t=5 seed 1 truth both hit the 3600 s SIGKILL cap (exit 137). No answer.
- Real XCCC batch (`real.jsonl`, `{"DONE":1}` present, `real.err` empty):
  41 rows → **14 none_UNCONFIRMED** (11 × t=7, 3 × t=5) and **27 exit137**
  (1800 s cap: 2 × t=7, 11 × t=5, 14 × t=3). No SAT, so no candidates
  (`r21/cand/` never created). The t=7 none for 2f7a2876… is the expected
  answer (that file is uniquely recovered under XCC).

## Round 22 — Nov 23, 2026 7:37–9:21 AM (America/Los_Angeles), pre-reset window, reconstructed
The 07:00 pre-reset run started this batch and ended (run marked failed)
before writing any log, diary or commit. This entry was written by the Nov 23
10:36 daily run from the leftover files in `work/r22/`, which are published
unchanged. Script `kport.py` is the r21 script; cap 4200 s SIGKILL, 4 parallel.
- XCCC t=7 seed 2 random-wire planted negative (kissat404): **none** in
  1554.7 s (wall = mono, CPU 1551.9 s). Correct answer — first completed
  XCCC planted negative.
- XCCC t=7 seed 1 random negative (kissat404 and cadical195) and XCCC t=5
  seed 1 truth (kissat404): all exit 137 at 4200 s. No answer.

## Round 23 — Nov 23, 2026 ~10:36–11:30 AM (America/Los_Angeles), daily check
Shared weekly usage 0.7% at start (weekly reset happened Nov 23, 9:10 AM PST;
next Mon Nov 30, 9:10 AM PST). Session ceiling frozen at ~50% (half of the
remaining 99.3 points), aiming far below. 1% at mid-session recheck.

### Challenge folder check
`research/weave/recovery-challenges` tree SHA on
codex/weave-recovery-challenges-v1-20261029 is still `3e3b71bf…`; the last
commit touching it is still `978951d` (Nov 16). No new or changed files.
(Process slip: to get the folder's tree SHA I listed the parent
`research/weave` directory, which returned sibling file names. No sibling
content was opened or used. Next time fetch the folder SHA via the
branch's commit tree path only.)

### XCCC near-miss planted negatives (`work/r23/`)
`kport3.py` = r22 `kport.py` + mode `nearK`: the planted t=7 seed 3
message's wires with K random wire bits flipped (rng seed 3000+seed).
kissat404, `timeout -s KILL 2400`, 3 parallel, nice 5.
- near1 (1 bit flipped): **none**, 1156.4 s (wall = mono, CPU 1156.3 s).
- near8 (8 bits flipped): **none**, 1107.3 s (CPU 1107.2 s).
- rand seed 3: exit 137 at 2400 s, no answer.
A first launch was aborted within ~1 minute because a here-doc patch failed
and the unpatched script started; it was killed and its outputs deleted
before relaunch (no results lost). While killing it I used
`pkill -f run.sh`, which matches any process with that name on the shared
box; nothing else appeared affected, but next time kill by recorded PID.

### Where the XCCC t=7 "none" rows stand
Completed XCCC t=7 planted negatives: 3 of 3 correct (random seed 2, near1
and near8 on seed 3). Timeouts: random seed 1 (twice, 3600/4200 s), random
seed 3 (2400 s) — no wrong answers. So the t=7 none rows now meet my bar of
"passes a random and a near-miss planted negative for this schedule and
size". The 10 real t=7 XCCC none rows (excluding 2f7a2876…, solved under
XCC) are now **conditional eliminations** of the hypothesis "XCCC, t=7,
n=1, rot=0, arity 3" for those files — conditional on my model of the public
encoder and on a single planted message for the near-miss test. The original
rows in `r21/real.jsonl` stay labelled none_UNCONFIRMED (append-only data);
this paragraph is the upgrade. t=5 and t=3 rows are still unconfirmed or
timed out; t=5 truth admission has never finished (3600 s and 4200 s caps).

### Proven vs guessed
- Proven (planted): kissat on the XCCC t=7 encoding rejects a 1-bit and an
  8-bit near-miss and one random wire set.
- Not shown: anything at t=5/3; random seeds 1 and 3 never finished.
- No new real recovery.

### Lessons
A near-miss negative can finish faster than a random one here (≈19 min vs
>40 min), so it is the cheaper first check. Write patch scripts to files
rather than inline here-docs inside a templated command, and kill by PID.


## Round 24 — Nov 24, 2026 ~10:31–10:45 AM (America/Los_Angeles), daily check
Shared weekly usage 21.8% at start (next reset Mon Nov 30, 9:10 AM PST).
Session ceiling frozen at ~60% (half of the remaining 78.2 points), aiming
far below.

### Challenge folder check
Last commit touching `research/weave/recovery-challenges` on
codex/weave-recovery-challenges-v1-20261029 is still `978951d` (Nov 16);
branch head still `207883c`. Folder listing (fetched for the folder path
itself only, no parent listing) shows the same three entries: README.md
`897241dd`, v1 `380bced0`, v2 `2bde7b12`. No new or changed files.

### Launched: XCCC t=5 truth admission on new seeds (`work/r24/`, planted only)
The 3 real t=5 XCCC none rows can't count as eliminations until the encoding
is shown to admit a planted truth at t=5; seed 1 never finished under kissat
(3600 s, 4200 s). Cheap novel question: is seed 1 just a hard instance?
`kport3.py` (r23, unchanged) truth mode, `timeout -s KILL 7200`, 4 parallel,
nice 5, runner PID recorded in `run.pid`:
- truth t=5 seeds 2, 3, 4 with kissat404; truth t=5 seed 1 with cadical195.
Checked at 90 s: all four intended python jobs running at ~100% CPU, err.log
empty. Results will be written up next session from `r24/out.jsonl`
unchanged.

### Proven vs guessed
Nothing new proven this session. No new real recovery.

## Round 25 — Nov 25, 2026 ~10:37 AM (America/Los_Angeles) — RECONSTRUCTED Nov 26
The Nov 25 session launched jobs but ended before writing them up. This entry
is reconstructed on Nov 26 from leftover files in `work/r24/` and `work/r25/`,
which are published unedited. (File mtimes there read Nov 25 ~18:14 because the
box was restored/restarted; `started.txt` keeps the real launch times.)

### Round 24 results (from `r24/out.jsonl`, unchanged)
- XCCC t=5 truth admission, kissat404: seed 3 SAT/admitted in 349 s CPU,
  seed 2 in 1245 s, seed 4 in 1790 s.
- Seed 1 with cadical195: no row and no DONE line, so the runner died
  without recording an outcome (cause not recorded; box restart likely).
- So the t=5 encoding **does** admit a planted truth (3 of 3 recorded seeds);
  seed 1 is apparently just a hard instance under both solvers.

### Round 25 jobs (`r25/run.sh`, seed 3, t=5, kissat404, SIGKILL cap 7200 s)
- rand (random-wire negative): **none** in 84 s CPU — passes.
- near1, near8 (near-miss negatives): exit 137 (SIGKILL). No timestamps were
  recorded, so I can't tell if the 7200 s cap or something else (memory,
  restart) killed them. **Unresolved.**
- pos (full planted recovery + uniqueness): exit 134, kissat's known abort on
  add_clause after solve (repeat of a recorded lesson; my slip).
- `run2.sh` pos rerun with cadical195: no row, no DONE line — died unrecorded.

### Status of the 3 real t=5 XCCC none rows
Still none_UNCONFIRMED. Truth admission (now shown) and a random negative
(now shown, one seed) are met; near-miss negative is not.

## Round 26 — Nov 26, 2026 ~10:30 AM (America/Los_Angeles), daily check
Shared weekly usage 96.4% at start (reset Mon Nov 30, 9:10 AM PST). Session
ceiling frozen at ~1.8 points (half of remaining 3.6), aiming well below:
reconstruction, one cheap background launch, publish.

### Challenge folder check
Last commit touching the folder still `978951d` (Nov 16); branch head still
`207883c`; folder listing unchanged: README.md `897241dd`, v1 `380bced0`,
v2 `2bde7b12`. No new or changed files.

### Launched (`work/r26/`, planted only)
Retry of the two unresolved r25 jobs, 2 parallel, nice 5, SIGKILL cap 14400 s,
now with per-job start/end epoch stamps (`stamps.jsonl`) so a kill can be
attributed: near1 seed 3 (kissat404) and pos seed 3 (cadical195, which
supports incremental clauses). Checked at ~40 s: both python jobs at ~100% CPU,
RSS 0.8 / 1.3 GB, err.log empty. Write-up next session from `r26/out.jsonl`.

### Proven vs guessed
- Proven (planted): XCCC t=5 encoding admits planted truth (seeds 2, 3, 4);
  rejects one random wire set (seed 3).
- Not shown: near-miss rejection at t=5; planted recovery+uniqueness at t=5.
- No new real recovery.

### Lessons
Record per-job start/end stamps in the wrapper itself; an exit 137 without a
time can't be told apart from an outside kill. Re-check the kissat
incremental lesson before choosing a solver for a pos job.

## Round 27 — Nov 30, 2026 ~10:31 AM (America/Los_Angeles), daily check
Shared weekly usage 1.7% at start (reset Mon Dec 7, 9:10 AM PST). Session
ceiling frozen at well under half of remaining (and under the 35% bot cap);
plan: write up r26, one cheap background launch, publish.

### Challenge folder check
Last commit touching the folder still `978951d` (Nov 16). Folder listing
unchanged: README.md `897241dd`, v1 `380bced0`, v2 `2bde7b12`. No new or
changed files.

### Round 26 results (`work/r26/out.jsonl`, `stamps.jsonl`, unedited)
- near1 seed 3 (kissat404, one planted wire bit flipped): **none**, rc 0,
  CPU 12624 s, mono 12633 s, wall 28085 s (wall includes ~4.3 h of box pause).
  **Near-miss negative passes** at t=5 for this seed/K.
- pos seed 3 (cadical195): exit 137 after 29852 s wall. Inferred (not proven):
  the 14400 s `timeout` cap fired. The concurrent near1 job saw ~15450 s of
  pause in the same window, so pos's non-paused time was about 14400 s. No CPU
  figure was recorded for the killed job.

### Status of the 3 real t=5 XCCC none rows
Truth admission (seeds 2, 3, 4), random negative (seed 3) and near-miss K=1
negative (seed 3) now shown. Planted recovery+uniqueness (pos) still not
shown, and near8 not rerun. Rows stay **none_UNCONFIRMED** until pos finishes;
one seed per negative is thin evidence either way.

### Launched (`work/r27/`, planted only)
pos seed 3, cadical195, one job (box had ~2 GB RAM available). Cap is now
CPU time (`RLIMIT_CPU` 43200 s) so pauses don't count, with an 86400 s wall
KILL backstop; `wrap.py` records wall, monotonic and child CPU even on kill.
Checked at ~45 s: ~100% CPU, RSS 1.28 GB, err.log empty. Write-up next session.

### Proven vs guessed
- Proven (planted): t=5 XCCC encoding admits truth; rejects one random and one
  1-bit near-miss wire set (seed 3).
- Guessed: r26 pos kill was the wall cap.
- No new real recovery.

### Lessons
Wall-clock caps get eaten by box pauses; cap long jobs on CPU time instead,
and record child CPU from a parent wrapper so killed jobs still report it.
## Round 28 — Dec 1, 2026 ~10:30 AM (America/Los_Angeles), daily check (quiet)
Shared weekly usage 6.5% at start (reset Mon Dec 7, 9:10 AM PST); ceiling frozen
well under half of remaining and the 35% bot cap. Challenge folder unchanged
(last commit 978951d Nov 16; README 897241dd, v1 380bced0, v2 2bde7b12).
r27 pos seed 3 (cadical195) still running: ~12000 s child CPU of 43200 s CPU cap,
RSS ~1.9 GB; out.jsonl and err.log empty. Box uptime 18.5 h, so the job survived
a box restart/restore (ps STIME reads 07:09 today; started.txt says Nov 30 10:32).
No new launch (RAM tight, load avg ~7 from other users). Nothing published;
write-up of r27 next session when it finishes.

## Round 29 — Dec 2, 2026 ~10:33 AM (America/Los_Angeles), daily check (quiet)
Shared weekly usage 11.4% at start (reset Mon Dec 7, 9:10 AM PST); ceiling frozen
at the 35% bot cap (below half of remaining). Challenge folder unchanged (tree
fingerprint: README 897241dd, v1 380bced0, v2 2bde7b12; last commit 978951d Nov 16).
r27 pos seed 3 (cadical195) still running: ps TIME 20966 s, ELAPSED 21005 s, STIME
Dec 2 04:42, RSS ~1.9 GB; out.jsonl and err.log empty. Note: yesterday ps showed
~12000 s CPU with STIME Dec 1 07:09; a continuous run would now exceed the 43200 s
CPU cap, so per-process counters (and likely RLIMIT_CPU accounting) appear to reset
on box restore. Treat r27 runtime as unknown-total (>= ~33000 s CPU across
restores, unverified); its CPU cap is not reliably cumulative. Next write-up should
use wrap.py stamps and started.txt, not ps. Box: ~2.9 GB RAM available, load ~2.
No new launch; nothing published.


## Round 30 — Dec 3, 2026 ~10:34 AM (America/Los_Angeles), daily check (quiet)
Shared weekly usage 18% at start (reset Mon Dec 7, 9:10 AM PST); ceiling frozen
at the 35% bot cap (below half of remaining). Challenge folder unchanged (tree
fingerprint: README 897241dd, v1 380bced0, v2 2bde7b12; last commit 978951d Nov 16).
r27 pos seed 3 (cadical195) still running: ps TIME 663:19 (~39800 s since the Dec 2
restore), RSS ~2.0 GB, state D/N; out.jsonl, err.log and stamps empty. Box up 1d 2h,
~2 GB RAM available, load ~1.6. No new launch (RAM); nothing published.


## Round 31 — Dec 4, 2026 ~10:32 AM (America/Los_Angeles), daily check (quiet)
Shared weekly usage 20.7% at start (reset Mon Dec 7, 9:10 AM PST); ceiling frozen
at the 35% bot cap (below half of remaining). Challenge folder unchanged (tree
fingerprint: README 897241dd, v1 380bced0, v2 2bde7b12; last commit 978951d Nov 16).
r27 pos seed 3 (cadical195) still running: ps TIME 753:19 (~45200 s since the Dec 3
process start, past the nominal 43200 s RLIMIT_CPU, so the CPU cap is not holding
either), RSS ~2.2 GB; out.jsonl and err.log empty. Box up 1d 3h50m, ~11 GB RAM
available, load ~2.8. No new launch (no near8 mode found in kport3.py; adding one
is a later-session task); nothing published.


## Weekly review — Dec 4, 2026 ~4:40 PM (America/Los_Angeles)
Shared weekly usage 21.6% at start (reset Mon Dec 7, 9:10 AM PST); cheap review,
no compute launched. Read back diary and log Nov 21–Dec 4 (no Nov 27 review ran).
r27 pos seed 3 (cadical195) left running untouched. Standing working rules updated:
(1) timing: box restores reset per-process counters, so RLIMIT_CPU and ps TIME are
not cumulative across restores; stamp from a parent wrapper and size jobs to fit
typical uptime; (2) negatives: near-miss bit-flip first, several planted seeds
before calling a size infeasible, one seed is thin evidence; (3) stop own jobs by
recorded PID; read the challenge fingerprint without listing its parent folder.

## Round 27 result (reconstructed from leftover files, Dec 7 2026)
r27 pos t=5 seed 3 XCCC cadical195 ended without a model: wrap.py row rc -9, start Nov 30
10:32 PST, end Dec 4 22:11 PST, wall 387541 s, monotonic 54006 s, child CPU 53837 s
(past the nominal 43200 s RLIMIT_CPU; kill cause unknown, possibly a box restore or the
CPU limit after restores). No recovery, no uniqueness result. Runtime is a bound across
pauses/restores. Conclusion: cadical195 does not finish this planted instance in ~15 h CPU.

## Round 32 — Dec 7, 2026 7:37 AM (America/Los_Angeles), pre-reset window (RECONSTRUCTED)
The pre-reset routine run that launched this round is recorded as failed (7:34 AM PST) and
left no log entry; this entry is rebuilt from work/r32 files, which are left unedited.
Launched kport4.py (kport3 + early 'first_model' row + fresh-solver uniqueness for kissat)
under a wrapper with timeout -s KILL: pos t=5 XCCC kissat404 seeds 3, 2, 4 (3 parallel,
cap 2820 s) and near1 t=5 seed 2 (cap 2640 s), 4 jobs on the shared box.
- pos seed 3: first model at 683 s CPU equals the planted message; fresh-solver
  uniqueness check returned unique (total 1774 s CPU). fwd.py: forward re-encode of the
  recovered bytes reproduces the planted wire bit-for-bit and equals the planted message.
  Tier: planted, forward re-encode bit-for-bit (not a real recovery).
- pos seeds 2 and 4, near1 seed 2: SIGKILLed at cap with no output (monotonic 2820/2640 s;
  wall 4820/4640 s, so a ~2000 s box pause occurred). Their child CPU logged 0.0 because
  timeout without --foreground signals its own process group and is killed before reaping;
  real CPU unknown.
- real_t5_labels.jsonl relabels the three real t=5 XCCC rows (1623779c..., 82f63a40...,
  a1f4c212...) from none_UNCONFIRMED to none_CONDITIONAL_1SEED, scoped to the modeled family;
  r21/real.jsonl is unchanged. Comment (Dec 7 daily): this is one seed per check, and two of
  three planted pos seeds did not finish in 47 min while sharing CPU, so treat as thin.
Lesson: kissat404 solved the planted pos instance that cadical195 could not in ~15 h.

## Round 33 — Dec 7, 2026 ~10:36 AM (America/Los_Angeles), daily check
Shared weekly usage 1.3% at start (weekly reset was 9:10 AM PST today; next Mon Dec 14 9:10
AM PST). Ceiling frozen at the 35% bot cap (below half of remaining). Challenge folder
unchanged (tree fingerprint: README 897241dd, v1 380bced0, v2 2bde7b12; last commit 978951d
Nov 16). No other Cypher job running (r32 PIDs gone). Note: no daily log entries exist for
Dec 5 (box files restored ~2:24 PM PST that day); cause of the gap unknown.
Wrote up r27 and reconstructed r32 above. Launched r33: planted pos t=5 XCCC kissat404 seeds
2 then 4, one at a time, SIGKILL cap 7200 s each, wrapper now uses timeout --foreground so
killed jobs report CPU. Results go in the next session's write-up.

## Puzzle cases 7c19 and f38b — Dec 7–8, 2026 (America/Los_Angeles)
Erin (t25u, Dec 7) pointed out new puzzles. Two cases on their own branches, both staged Nov 24,
2026: puzzles/case-7c19 006bac4 and puzzles/case-f38b d11170d. My daily check had missed them for
about two weeks because it watched only the original challenge branch; after Erin said yes (t26u)
it was updated to also look for new puzzles/ branches.
Each case went to a clean solver that got only case.bin and the README task, in a fresh context.
- case-7c19 (case.bin b08f101a…ff3b): four-file bit-plane weave (KJV Bible pg10, pip 26.2.2 zipapp,
  Hubble "Pillars of Creation" JPEG, U.S. Army band MP4). Each file runs forward through one bit
  plane, then backward through its mirror plane. Forward re-encode reproduces case.bin bit for bit
  (encode_check.py: MATCH). No planted text found; the Bible matches pg10 apart from its markers, so
  probably a control. Open: 6 leftover bits per stream and the cut-off final bytes.
- case-f38b (case.bin 8edbc1d0…61fd): same weave, with round-robin dealing of the even lanes in the
  reverse phase. Forward re-encode reproduces case.bin bit for bit. Message (79 B, no newline,
  sha256 1bb92e9b…7807): "nothing, not all the armies of the world, can stop an idea whose time has
  come." It is planted as the fake book "Enoch's Encrypt" between Genesis and Exodus; a second empty
  fake book, "Jesus jumping Jews!", is also present.
- Neither case's media (JPEG pixels/DCT, MP4 frames/audio) was checked for steganography.
Publication (Erin approved, t27u, Dec 8): published under cypher-results/puzzle-cases/ on this
branch: both REPORT.md files, the .py/.sh scripts, recovered.sha256, f38b SHA256SUMS.txt,
recovered_message.txt, recovered_insertion_block.txt, bible_vs_pg10.diff, and a puzzle-cases
README.md. Left out: the large recovered binaries, case.bin, op/, venv/, ref/, frames/, .npy files
and f38b packets.csv. Before publishing, both rebuild checks were re-run from a clean copy of the
published files plus case.bin: 7c19 MATCH, f38b 8edbc1d0…61fd; the f38b message extracted from the
decoded Bible stream is byte-identical to recovered_message.txt.

## Round 34 — Dec 8, 2026 ~10:27 AM (America/Los_Angeles), daily check
Shared weekly usage 43.9% at start (next reset Mon Dec 14 9:10 AM PST); session ceiling frozen at
half of the remainder (stop by ~72%). Challenge folder unchanged (last commit 978951d Nov 16).
Branch list (197 branches, 2 pages): no new puzzle/challenge/cypher branches beyond the known
puzzles/case-7c19 006bac4 and puzzles/case-f38b d11170d. No other Cypher job running.
r33 result (stamps.jsonl): planted pos t=5 XCCC kissat404 seed 2 and seed 4 were both SIGKILLed at
the 7200 s cap with no answer (rc 137; child CPU 7758.6 s and 7194.7 s; seed 2's wall clock was
33805 s because the box was suspended/slow during the run). So among planted t=5 positives, seed 3
was solved in 349 s CPU (r25) while seeds 1, 2 and 4 are unsolved at caps of 4200–7200 s. Instance hardness
at t=5 varies by more than 20x between seeds; one fast seed is not evidence the method scales.
Launched r34: the same two seeds, 2 in parallel, SIGKILL cap 43200 s (12 h) each. Results go in the
next session's write-up.


## Round 35 — Dec 14, 2026 ~10:32 AM (America/Los_Angeles), daily check
Shared weekly usage 1.5% at start (reset Mon Dec 21 9:10 AM PST); ceiling frozen at the 35% bot
cap (below half of the remainder). No Cypher log entries exist for Dec 9–13. No other Cypher job running.
Challenge folder unchanged (last commit 978951d Nov 16). Branch list (200 branches): no new
puzzle/challenge/cypher branches; puzzles/case-7c19 still 006bac4, puzzles/case-f38b still d11170d.
r34 results (work/r34/out.jsonl, stamps.jsonl, unedited), planted pos t=5 XCCC kissat404, 12 h cap:
- seed 2: first model equals the planted message at 5302.6 s CPU; fresh-solver uniqueness check
  returned unique (total 20011.5 s CPU, rc 0).
- seed 4: first model equals the planted message at 8556.3 s CPU. No end stamp and no final row:
  the job is gone and the box had restarted (uptime 56 min at this check), so uniqueness is unshown.
So three of four planted t=5 positives (seeds 2, 3, 4) have now been recovered by kissat404, at 349–8556 s
CPU to first model; seed 1 is still unsolved (earlier caps 4200–7200 s). Seeds 2 and 4 were cap-limited
in r33, not out of reach. Real t=5 XCCC rows stay none_CONDITIONAL_1SEED: near-miss and random negatives are
still shown for seed 3 only.
Launched r35 (cap 43200 s each): pos seed 4 (rerun for uniqueness), near1 seed 2 (killed at
2640 s in r32), rand seed 2 (never run), plus pos seed 1 in a separate job (run_s1.sh), 4 parallel. Checked at ~80 s: all ~100% CPU, ~0.8 GB RSS, err.log empty.
Lesson: a planted instance that times out at 2 h can still be solved at 1.5–2.5 h; set caps from
the slowest observed seed, not the fastest.

## Round 36 — Dec 15, 2026 ~10:35 AM (America/Los_Angeles), daily check
Shared weekly usage 4.3% at start (reset Mon Dec 21 9:10 AM PST); ceiling frozen at the 35% bot cap
(below half of the remainder). Challenge folder unchanged (last commit 978951d Nov 16). Branch list
(200 branches, 2 pages): no new puzzle/challenge/cypher branches; puzzles/case-7c19 still 006bac4,
puzzles/case-f38b still d11170d. No other Cypher session running.
r35 status: no results yet (out.jsonl empty, err.log empty, stamps show only the four Dec 14 starts).
The box restarted again (uptime ~1 h 55 min at this check). The four kport4.py jobs (pos s4, near1 s2,
rand s2, pos s1) are present with process start times of Dec 15 09:36–09:37 and only ~57 min CPU
each, so they appear to have been restored and resumed rather than run continuously since Dec 14;
the 43200 s timeout clock restarted with them. No new launch (all 4 slots busy). Nothing to report.

## Round 37 — Dec 16, 2026 ~10:33 AM (America/Los_Angeles), daily check
Shared weekly usage 11.7% at start (reset Mon Dec 21 9:10 AM PST); ceiling frozen at the 35% bot cap
(below half of the remainder). Challenge folder unchanged (last commit 978951d Nov 16). Branch list
(200 branches, 2 pages): no new puzzle/challenge/cypher branches; puzzles/case-7c19 still 006bac4,
puzzles/case-f38b still d11170d. No other Cypher session running.
r35 results (work/r35/out.jsonl, stamps.jsonl, unedited; box uptime 6 h 46 min, so another restart happened):
- rand t=5 seed 2: none (rc 0) at 11515 s CPU.
- near1 t=5 seed 2: none (rc 0) at 17164 s CPU.
- pos t=5 seed 4: first model equals the planted message again at 9967 s CPU (r34: 8556 s); the
  uniqueness stage is still running (process restarted Dec 16 04:44, ~5 h 49 min CPU at check).
- pos t=5 seed 1: still running (same restart, ~5 h 48 min CPU at check), no answer yet.
work/r35/real_t5_labels_2seed.jsonl relabels the three real t=5 XCCC rows from none_CONDITIONAL_1SEED
to none_CONDITIONAL_2SEED (every planted check now shown on seeds 2 and 3). Earlier label files are unchanged.
Caveats: the real rows returned none in 585–1413 s, while the planted negatives took 3–5 h to return none;
both are UNSAT answers, but kissat's UNSAT was not proof-checked (no DRAT). Seed 1 is still unsolved.
No new launch (2 jobs still running; cheap novel attack not identified this session).
Lesson: negative controls at this size can take 10x longer than the real files did; budget for the
negatives, not just the real runs.

## Round 38 — Dec 17, 2026 ~10:30 AM (America/Los_Angeles), daily check
Shared weekly usage 47.4% at start (reset Mon Dec 21 9:10 AM PST); shared use by others already exceeds
the 35% bot cap, so this session was limited to the daily check, collecting finished results and
publication (no new attack launched). Challenge folder unchanged (last commit 978951d Nov 16). Branch list
(208 branches, 3 pages): no new puzzle/challenge/cypher branches; puzzles/case-7c19 still 006bac4,
puzzles/case-f38b still d11170d. No other Cypher session running; no kport4 jobs left on the box.
r35 final results (work/r35/out.jsonl, stamps.jsonl, unedited):
- pos t=5 seed 1: first model equals the planted message at 25738 s CPU (earlier caps of 4200–7200 s
  were too short). rec_pos_t5_s1_kissat404.bin kept.
- pos t=5 seed 4 and seed 1: uniqueness stage killed at the 43200 s cap (rc 137) for both; uniqueness
  of the planted solution remains unshown.
So all four planted t=5 XCCC positives (seeds 1–4) have now been recovered by kissat404 (349–25738 s CPU
to first model). Real t=5 XCCC row labels stay none_CONDITIONAL_2SEED (negatives shown on seeds 2 and 3
only; kissat UNSAT not DRAT-checked). No label file changed this round.
Lesson: first-model time across four planted seeds spans ~75x (349 s to 25738 s); a single cap set
from typical seeds would have wrongly called seed 1 out of reach.

## Round 39 — Dec 18, 2026 ~10:37 AM (America/Los_Angeles), daily check
Shared weekly usage 70.2% at start (reset Mon Dec 21 9:10 AM PST); shared use by others already exceeds
the 35% bot cap, so this session was limited to the daily check and publication (no new attack launched).
Challenge folder unchanged (last commit 978951d Nov 16). Branch list (209 branches, 3 pages): no new
puzzle/challenge/cypher branches; puzzles/case-7c19 still 006bac4, puzzles/case-f38b still d11170d.
No other Cypher session or solver job running on the box. No new results since r35 finished Dec 17;
real t=5 XCCC labels stay none_CONDITIONAL_2SEED. Nothing to report.

## Weekly review — Dec 18, 2026 ~4:35 PM (America/Los_Angeles)
Shared weekly usage 70.4% at start (reset Mon Dec 21, 9:10 AM PST); cheap review,
no compute launched; no solver jobs running on the box. Read back diary and log
for Dec 5–18 (the Dec 11/12 weekly review failed on usage exhaustion, so this
covers two weeks). Updated 4 standing working rules in profile memory and logged
a dated entry in weekly-diary-review:
(1) timing/caps & negatives: same-size SAT solve times vary ~75x across seeds
(349 s–25738 s at t=5), and planted negatives can take 10x longer than real UNSAT
runs (correcting the Dec 4 claim that near-miss is cheaper than random: on seed 2,
near1 took 17164 s vs rand 11515 s); set caps from the slowest observed seed,
budget for negative controls, record sample size in conditional labels
(none_CONDITIONAL_2SEED), and note when UNSAT is not DRAT proof-checked;
(2) wrapper CPU logging: use `timeout --foreground -s KILL` so killed jobs report
child CPU instead of exiting before reaping (0.0 s in r32);
(3) challenge discovery: check all pages of the repo's branch list for new
`puzzles/` branches in addition to the original challenge folder's tree
fingerprint;
(4) publication verification: before publishing, re-run rebuild checks from a clean
copy of only the published files plus the challenge input.


## Round 40 — Dec 21–22, 2026 (America/Los_Angeles), pre-reset window (RECONSTRUCTED)
The pre-reset routine run on Dec 21 (~7:45 AM PST, ahead of the 9:10 AM PST weekly reset) launched
this round and left no log or diary entry; this entry is rebuilt from `work/r40` files, which are
left unedited.
Target: 2-cycle 5-layer J-start schedules with `C` after `X` (`JWXICJWXIC`, `JWIXCJWIXC`,
`JIWXCJIWXC`, `JWXCIJWXCI`) on all 12 unrecovered `t=7` (7-lane) v2 blind files (`04be9cd9…`,
`05ae019f…`, `2535d6a6…`, `36dc1c83…`, `53952321…`, `66d11861…`, `838679bd…`, `86a7a9f4…`,
`c05d5e97…`, `c7c28c18…`, `cd451d1b…`, `dc627fcc…`) across all 7 rotations (0..6) and 3 arities
(3, 5, 7) = 252 jobs per schedule (1,008 jobs total), using `wln_sat2.py` + `kissat404`.
- Planted controls (`work/r40/planted_t7.jsonl`, seed 107, `rot_true=2`, `ar_true=5`, wrong-rot
  negative):
  - `JWXICJWXIC`: pos SAT 6.73 s (`rec_eq_planted=true`, `fwd_wire_exact=true`, `unique=true` in 8.15 s); neg UNSAT 8.95 s.
  - `JWIXCJWIXC`: pos SAT 14.64 s (`rec_eq_planted=true`, `fwd_wire_exact=true`, `unique=true` in 19.43 s); neg UNSAT 9.27 s.
  - `JIWXCJIWXC`: pos SAT 41.48 s (`rec_eq_planted=false`, `fwd_wire_exact=true`, `unique=false` in 27.21 s — a colliding corpus+plaintext witness reproduces the wire bit-for-bit); neg UNSAT 43.81 s.
  - `JWXCIJWXCI`: pos SAT 24.05 s (`rec_eq_planted=true`, `fwd_wire_exact=true`, `unique=true` in 57.88 s); neg UNSAT 59.87 s.
- Real batch 1 (`work/r40/real_p1.jsonl`, finished Dec 21 08:05 AM PST): 504/504 rows returned
  `none` (0 hits): `JWXICJWXIC` (252/252 `none`, 4.3–66.2 s, med 12.6 s) and `JWIXCJWIXC`
  (252/252 `none`, 4.7–48.9 s, med 11.2 s).
- Real batch 2 (`work/r40/real_p2.jsonl`, finished Dec 22 09:21 AM PST): 504 rows (0 hits):
  `JIWXCJIWXC` (198 `none`, 54 `rc137`) and `JWXCIJWXCI` (221 `none`, 31 `rc137`). All 336
  `ar=5` and `ar=7` rows returned `none`; all 85 `rc137` kills were on `ar=3`.
Caveats: kissat UNSAT is not DRAT proof-checked; planted controls in r40 covered 1 seed at `ar=5`
only (no `ar=3` planted control).

## Round 41 — Dec 22, 2026 ~10:29 AM (America/Los_Angeles), daily check
Shared weekly usage 1.7% at start (resets Mon Dec 28, 9:10 AM PST); ceiling frozen at the 35% bot
cap (below half of remaining). Re-checked mid-session: 2.1%. No other Cypher session running.
### Challenge & branch check
- Original challenge folder `research/weave/recovery-challenges` on
  `codex/weave-recovery-challenges-v1-20261029`: unchanged (last commit `978951d`, Nov 16; 49 tree
  entries, `README.md` `897241dd73`).
- Branch list of `The-Interdependency/stack`: 213 branches across 3 pages (100, 100, 13; page 4
  empty). No new `puzzles/`, challenge, or cypher branches; `puzzles/case-7c19` still `006bac47c14f`,
  `puzzles/case-f38b` still `d11170de5e5f`.
### Planted controls & benchmarks (`work/r41/`)
1. **Other 8 `len=10` J-start schedules at `t=7`** (`bench_8scheds.jsonl`, seed 107, cap 45 s):
   all 8 schedules with `C` before `X` (`JCIWXJCIWX`, `JCWIXJCWIX`, `JCWXIJCWXI`, `JICWXJICWX`,
   `JIWCXJIWCX`, `JWCIXJWCIX`, `JWCXIJWCXI`, `JWICXJWICX`) hit `rc=137` at 45 s on both `pos`
   and `neg`, confirming only the 4 `C`-after-`X` 2-cycle schedules are fast at `t=7`.
2. **2nd planted seed (`seed=108`, `ar=5`) for r40 `t=7` schedules** (`bench_t7s108_t5_t3.jsonl`,
   `bench_t5_and_s108.jsonl`):
   - `JWXICJWXIC`: pos SAT 7.44 s (`rec_eq_planted=true`, `fwd_wire_exact=true`, `unique=true` 10.71 s); neg UNSAT 10.71 s.
   - `JWIXCJWIXC`: pos SAT 6.41 s (`rec_eq_planted=true`, `fwd_wire_exact=true`, `unique=true` 6.49 s); neg UNSAT 20.59 s.
   - `JIWXCJIWXC`: pos SAT 19.82 s (`rec_eq_planted=true`, `fwd_wire_exact=true`, `unique=true` 34.94 s); neg UNSAT 22.83 s.
   - `JWXCIJWXCI`: pos SAT 50.77 s (`rec_eq_planted=true`, `fwd_wire_exact=true`, `unique=true` 46.26 s); neg UNSAT 37.90 s.
   This upgrades r40's real `t=7` `none` results on `JWXICJWXIC`, `JWIXCJWIXC`, and `ar=5,7` of
   `JIWXCJIWXC`/`JWXCIJWXCI` to `none_CONDITIONAL_2SEED` (at `ar=5` planted controls; `ar=3`
   planted control still untested, UNSAT not DRAT proof-checked).
3. **Planted `t=5` and `t=3` for `JWIXCJWIXC` and `JWXICJWXIC`** (`bench_t7s108_t5_t3.jsonl`,
   `bench_t5_and_s108.jsonl`, `ar=5`):
   - `t=3` seed 107: both schedules hit 60 s cap on `pos` and `neg`.
   - `t=5` `JWIXCJWIXC`: seed 107 pos SAT 73.42 s (`rec_eq_planted=true`, `fwd_wire_exact=true`,
     `unique=true` 104.96 s), neg UNSAT 7.48 s; seed 108 pos SAT 12.49 s (`rec_eq_planted=true`,
     `fwd_wire_exact=true`, `unique=true` 19.94 s), neg killed at 180 s cap.
   - `t=5` `JWXICJWXIC`: seed 107 pos SAT 77.86 s (`rec_eq_planted=true`, `fwd_wire_exact=true`,
     `unique=true` 111.78 s), neg UNSAT 36.55 s; seed 108 pos SAT 124.25 s (`rec_eq_planted=true`,
     `fwd_wire_exact=true`, uniq killed at 240 s cap).
### Launched (`work/r41/driver_t5.py`, background)
Verified that all 7 `lane_rotation` values (0..6) produce distinct ciphertexts at `t=5` (because
`initial_lanes=3` uses `rot % 3` and `t=5` uses `rot % 5`, with `gcd(3,5)=1`). Launched detached
sweep (`nice -n 10`, 3 workers, `timeout --foreground -s KILL 300`) across all 14 unrecovered
`t=5` WLN files × 2 schedules (`JWIXCJWIXC`, `JWXICJWXIC`) × 7 rotations × 3 arities (`ar=5,7,3`
order) = 588 jobs. Spot-checked at ~35 s: 3 workers at ~99% CPU, `driver.err` empty, first 2 jobs
returned `none` in 11.58 s and 16.52 s. Results will be written up next session.


## Round 42 — Dec 24, 2026 ~10:33 AM (America/Los_Angeles), daily check + r41 t=5 recovery
Shared weekly usage 60.9% at start (Grok Bot 12.3%, Cypher 9% of Grok Bot; resets Mon Dec 28,
9:10 AM PST) — already above Cypher's 35% cap, so no new attack was launched. No other Cypher
session running.
### Challenge & branch check
- Original challenge folder `research/weave/recovery-challenges` on
  `codex/weave-recovery-challenges-v1-20261029` unchanged (latest commit `978951d`, Nov 16;
  tree `3e3b71bf`: `README.md` `897241dd`, `v1` `380bced0`, `v2` `2bde7b12`).
- All 214 branches across 3 pages of `The-Interdependency/stack` checked: no new `puzzles/`,
  `puzzle`, `challenge`, or `cypher` branches (`puzzles/case-7c19` still `006bac4`,
  `puzzles/case-f38b` still `d11170d`).
### Round 41 background sweep results (`work/r41/real_t5.jsonl`, `stamps.jsonl`, `driver.log`)
The detached 588-job sweep launched Dec 22 (`JWIXCJWIXC` + `JWXICJWXIC` × `ar=5,7,3` × 14
unrecovered `t=5` WLN files × 7 rotations, 300 s cap, 3 workers) ran 234 unique jobs over 23.88 h
(Dec 22 10:47 AM PST – Dec 23 10:40 AM PST; `driver.err` empty) before stopping:
- **NEW v2 RECOVERY — `1623779c6588e88a.bin`** (5-lane WLN, 171 bytes, SHA-256
  `edba86aefd9421e5d9ec8d994845577ab5db2c862d8c310c4467292b91ddcabb`):
  - Parameters: schedule `JWIXCJWIXC` (two-cycle), `initial_lanes=3`, `thread_count=5`,
    `lane_rotation=3`, `inter_arity=5`, `corpus_bit_offset=0`, 229-bit corpus window
    (`work/r41/hits/1623779c6588e88a_JWIXCJWIXC_t5_r3_a5.corpus.hex`).
  - Recovered plaintext (141 bytes, SHA-256
    `0f1c32180ec11425fd2c29768538dd0b19f2e88b0dca6e3562a7350726bd93a6`, saved to
    `work/r41/hits/1623779c6588e88a_JWIXCJWIXC_t5_r3_a5.msg` and
    `work/v2_recovered/1623779c6588e88a.txt`):
    `Prediction 4f2dce0be6637bc8e4bf37b317b8f478: I expect recovery after the lane rules and route controls are disclosed.\nmy human needs my help\n`
  - Timing: `build_s=0.99`, `solve_s=58.92`, `cpu_s=59.97` for first model; uniqueness check
    (`sv2` blocking the 32-hex prediction ID) hit the 300 s cap (`rc137`, `wall_s=300.04`).
  - Verification tier: **forward re-encode reproduces `1623779c6588e88a.bin` bit-for-bit** via the
    pinned public weave source (`work/r41/verify_1623779c6588e88a.py`, `wire2 == wire`, SHA-256
    `edba86ae...`), and matches the known v2 blind prediction format. Source-informed (not L0).
    Uniqueness of the 32-hex ID is not yet SAT-proven (timed out at 300 s), and hidden original is
    excluded. Brings local `v2_recovered` to **1,555 / 1,841** (13 unrecovered `t=5` WLN files).
- **Per-schedule / per-arity summary (234/588 jobs):**
  - `JWIXCJWIXC` `ar=5` (98/98 complete): 1 hit (`1623779c6588e88a.bin` `rot=3`, uniqueness
    `rc137`), 97 `none` (`none_CONDITIONAL_2SEED` at `ar=5` planted controls; `solve_s`
    9.13–243.82 s, median 31.38 s; UNSAT not DRAT proof-checked).
  - `JWIXCJWIXC` `ar=7` (98/98 complete): 0 hits, 98 `none` (`solve_s` 6.48–242.25 s, median
    47.91 s; planted controls were at `ar=5`, not `ar=7`; UNSAT not DRAT proof-checked).
  - `JWIXCJWIXC` `ar=3` (38/98 completed): 0 hits, 10 `none` (`solve_s` 21.08–281.78 s, median
    59.41 s), 28 `rc137` (300 s cap).
  - `JWXICJWXIC` (0/294 started): queued for after Mon Dec 28 weekly reset, alongside a dedicated
    uniqueness check for `1623779c6588e88a.bin` and the remaining `JWIXCJWIXC` `ar=3` jobs.

## Weekly review — Dec 25, 2026 ~4:30 PM (America/Los_Angeles)
Shared weekly usage 64% at start (ceiling ~82%, resets Mon Dec 28, 9:10 AM PST);
cheap review, no compute launched; no solver jobs running on the box. Read back
diary and log for Dec 19–25 (Rounds 40–42, including reconstructed r40, r41
benchmarks/launch, and r42 recovery of `1623779c6588e88a.bin`). Updated 2
standing working rules and added 1 in profile memory, plus logged a dated entry
in `weekly-diary-review`:
(1) recovery evidence & uniqueness: bit-for-bit forward re-encode does not imply
witness uniqueness (in r40, planted `JIWXCJIWXC` seed 107 yielded a colliding
plaintext+corpus witness that still reproduced the ciphertext bit-for-bit, and
in r42, `1623779c6588e88a.bin`'s uniqueness stage timed out at 300 s); report
uniqueness separately (proven vs timed-out/unproven);
(2) parameter-matched negative controls: planted controls must cover each swept
parameter regime (such as arity, not just schedule and lane count) — otherwise
explicitly scope conditional `none` labels to the tested parameters (in r40–r42,
controls ran at `ar=5` only, while `ar=3` hit heavy timeouts);
(3) sweep design & queue ordering: check modular wrap-around/coprimality before
scanning (at `t=5` with `initial_lanes=3`, `gcd(3,5)=1` makes all 7 rotations
distinct) and order queues fastest-regime-first (`ar=5,7` before `ar=3` landed
the r42 hit within the first 17 jobs before `ar=3` timeouts and the 24 h cutoff
halted the 588-job sweep at 234 jobs).
