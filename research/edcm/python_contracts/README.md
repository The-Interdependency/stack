# Behavioral contracts on reconstructed Python

**Area:** EDCM, Stack-local research. The instrument compares source-owned expectations and observations of Python programs recovered through UCHC. It retains a counterexample's input, expected and observed result, and source location. A passing qualification means the instrument reported the declared failures, survivors, refusals and controls correctly.

## Explicit geometric source lane

`check-program --execution native-geometry` constructs source syntax and executes
the scoped rule-scorer grammar through native UCNS frames, binding maps, heap and
control transitions. It has independent current producer pins and no fallback to
the historical evaluator. [Native scope, dependencies and replay](native_geometry/README.md)
declare the retained library adapters and remaining unsupported language scope.
The historical default API, producer pins and receipts below remain available.

## Historical evaluator and qualifications

- The UCHC producer rebuilds and independently verifies a construct for every program variant and each source of obligations. The instrument recovers text in occurrence order from the native UTF-32BE character records and checks the retained original bytes against the supplied Python source and its declared encoding.
- A separate source reader collects literal function examples, expected returns, and expected exception classes and messages from the original function docstrings. Candidate edits cannot change that reference. The public checking command never imports or executes its supplied programs.
- A restricted evaluator reads the recovered Python text through the host AST, checks the whole module before entry, and evaluates the named function. Its admitted profile includes local binding, branches, scalar defaults, comparisons, short-circuit logic, bounded integer arithmetic, ordered collections, lookup and selected built-ins. The [admission rules](admission.py), [value and work limits](profile.py) and [interpreter](semantics.py) define the profile. It uses the host's primitive operators. CPython executes the fixed trusted qualification programs separately as a differential reference.
- EDCM's maintained Jaccard function measures overlap on typed, address-bearing observations. The exact observations decide pass or fail. Addresses preserve sequence position, mapping insertion order, multiplicity, empty containers and scalar types. Missing evidence and unobservable aliasing remain visible. Read [substrate.py](substrate.py) for the observation contract.
- The native lane runs all seven original catalog witnesses from the pinned skill-lib revision, unchanged, in a fresh CPython process against each reconstructed catalog variant. A failure counts against a specific control only at the named witness and assertion. A separate discovery check compares the registered description to the delivered value, based on the catalog's documented promise in [skill-lib](https://github.com/The-Interdependency/skill-lib/blob/9f96af7e786abea066003518a168f1ea3c1408c3/README.md#L53).

## Results

| Evidence | Observed result |
|---|---|
| Four authored fixtures, 16 declared examples | Originals and refactors passed. Named defects failed on stale receipt, byte significance, inclusive capacity, and sequence ordering. |
| One upstream CPython function, four independently published examples | Original and parenthesized predicate passed. Accepting newline failed the original example at `Lib/difflib.py:1071`. The function and all four examples were recovered from the verified installed file. |
| Every ordered pair of unsigned octets | All 65,536 inputs matched big-endian interpretation on both the original and refactor. Swapping significance failed on 65,280 pairs. Exactly 256 equal-byte pairs stayed green. First counterexample: (0, 1), expected 1, observed 256. Ten invalid boundary inputs per variant were checked separately. |
| Changed implementation and rewritten local expectation | The candidate passed its own edited examples. The separately held original still caught the regression. |
| Hidden sequence defect | All three original examples passed. An additional input exposed the lost contribution. The saved report distinguishes new counterexample evidence from the owner's declarations. |
| Seven real catalog witnesses on seven variants | Original and helper rename passed. Named witnesses caught stale receipts, duplicated roots and omitted co-load relationships. The planted empty-description defect survived this suite. The separate discovery observation detected it. The unrelated runtime-error control remained an error. |

The [original protocol](protocol.json) and [v1 report](../evidence/python-contract-evaluation-v1.json.gz) preserve the #142 experiment. The [v2 report](../evidence/python-contract-evaluation-v2.json.gz) retains the four-function scorer qualification. The [v3 report](../evidence/python-contract-evaluation-v3.json.gz) preserves every v2 observation with the current instrument identity and adds the complete-program boundary below.

## Complete-program qualification

The bounded program profile now interprets the **unchanged, complete** pinned scorer: module initialization, globals, imports, main guard, argument parsing, file or stdin bytes, strict decoding, JSON callbacks, scoring, output and shutdown. Each original or edited source first passes a full UCHC reconstruction. The function-only profile remains available with its existing admission rules.

The [program admission](program_admission.py) checks every helper and branch before effects. The [program interpreter](program_semantics.py) owns target control flow. The [process runtime](program_runtime.py) exposes explicit capabilities for `argparse`, `json`, `Path.read_bytes` and `sys` streams. JSON object-pairs callbacks re-enter the interpreter, including nested duplicate fields. Standard-library parsing and codecs are delegated dependencies whose CPython version and source hashes are retained; they are not independently reimplemented library semantics.

Fifteen independently authored [process obligations](program_cases.py) cover stdin, files, a dash-prefixed filename, all three result statuses, Unicode, invalid UTF-8, malformed JSON, duplicate root and nested fields, invalid study structure, missing files, help and argument errors. Eight complete programs—the original, an equivalent edit and six faults—produce **120 exact matches** against isolated CPython 3.12.16 for stdout bytes, stderr bytes and exit status. Both positive controls meet every obligation. Each defect fails its decisive independent obligation:

| Complete-program defect | Obligation that detects it |
|---|---|
| Report a falsified study as successful | Held-out contradiction exits 1 |
| Omit the JSON duplicate-field hook | Nested duplicate field exits 2 |
| Replace invalid UTF-8 | Strict decoding error and diagnostic |
| Write the report to stderr | Exact stdout and stderr bytes |
| Omit the final newline | Exact output bytes |
| Exit successfully after invalid input | Malformed input exits 2 |

The report also retains the interpreted read/write/flush/termination ledger. Qualification checks event order and addressed streams or files; independent runtime tests check payloads, partial delivery and injected read/write/flush failures. Native subprocess capture witnesses output bytes and exit status, **not** a native syscall trace. An uncaught admitted program exception has a structured type/message observation; native traceback rendering is outside the profile. A failed final flush exits 120. Unknown instrument failures escape target handlers and produce an instrument error.

The declared process is an in-memory POSIX file snapshot with UTF-8 text streams and byte buffers. It cannot open a target-named host file, import a target-named host module, launch a process or use the network. Supplied programs use the historical interpreter or the explicitly selected native-frame source lane. Isolated CPython oracle execution is confined to the exact pinned scorer and registered fixed qualification edits; that trusted oracle is not an isolation service for user programs.

| Bound | Limit |
|---|---:|
| Source characters / AST nodes | 16,384 / 4,096 |
| Execution steps / helper depth | 50,000 / 16 |
| Value occurrences / value depth | 2,048 / 48 |
| Per-stream bytes / declared files / argv entries | 131,072 / 64 / 64 |

Exhausting a bound or requesting an unsupported operation yields `UNRESOLVED`; source exception handlers cannot convert that refusal into success. The [migration record](PROGRAM_BOUNDARY.md) binds scope, ownership, baseline, acceptance and rollback.

## Preserved four-function qualification of skill-lib #160

Stack #142 refused the original scorer. The extended evaluator runs the exact consecutive definitions of `_names`, `_survivors`, `identify` and `_unique_fields` at lines 20–111 of the recovered script. Each variant starts from a complete UCHC replay. The experiment declares the four-function boundary explicitly. The ordinary `check` command still requires whole-module admission. [Pinned scorer](https://github.com/The-Interdependency/skill-lib/blob/32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf/action-calibration/scripts/identify_rules.py#L20-L111)

The nine unmodified upstream tests exercise each complete script under CPython, including file and stdin CLI behavior and Unicode transport. Six of those methods also run with their direct `identify` binding set to the bounded evaluator, making 15 interpreted calls per variant. Their embedded CLI subprocesses still use CPython. [Upstream witnesses](https://github.com/The-Interdependency/skill-lib/blob/32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf/tests/test_identify_rules.py)

Across the original, a behavior-preserving edit and five faults, all **189 of 189** complete returned values or exception types and messages matched CPython 3.12.16. Each variant received 27 probes. Twenty-one translate upstream assertions to callable inputs. Six add independent cases, including a complete, order-sensitive return for distinct JSON fields. EDCM compares the specified fields or exception observations to the frozen expectations. The report retains the full outcome, exact agreement with CPython, and Jaccard similarity to each obligation. [Cases](rule_cases.py) · [Edits and acceptance criteria](rule_scorer.py)

| Seeded scoring error | Upstream assertion | Decisive observation |
|---|---|---|
| Let validation select the discovery winner | Line 88 | 100 repeated observations left two discovery survivors. The fault returned `IDENTIFIED` instead of `UNRESOLVED`. |
| Count repeated observations as one | Line 84 | The fault recorded 1 observation for 100 rows. |
| Discard validation failures | Line 99 | A contradicted held-out prediction yielded an empty failure list. A separate two-by-two comparison checked all four rows in order. |
| Accept a conflicting repeat | Line 129 | Two observations for the same discovery ID produced a report where the owner required `ValueError`. |
| Count context IDs as prediction signatures | Survived all nine tests | IDs `41` and `42` both decode under strict and replacement UTF-8. With `80` added, three contexts yield two signatures. The fault reported three. |

Ordered loops, filtered comprehensions and nonrecursive helper calls implement discovery and holdout ordering. Short-circuit generator folds, string membership sets and tuple signatures implement validation and deduplication. Locally constructed lists and dictionaries support trace accumulation and ordered updates. Updates through caller-owned containers, arbitrary calls, imports, recursion, escaping iterators and unordered set iteration remain outside the profile. Admission inspects every function and untaken branch. Comprehension targets shadow outer names across the private scope. The first iterable uses the enclosing scope. Set difference and subset ordering remain refused. The 100-repeat witness requires 8,684 aggregate text characters, so the aggregate limit is 16,384. Individual strings remain capped at 8,192, trees at 2,048 occurrences and each invocation at 50,000 execution steps.

Two fresh processes with Python hash seeds 71 and 391 produced the same 322,847-byte JSON report. Its uncompressed SHA-256 is `4d9605788be1e277f359612268a29d404e8ce0c5ccc7917338a061c162915ed8`. The historical comparison checks every #142 observation byte for byte after accounting for the new instrument identity.

## Run the qualification

Use CPython 3.12.16, Git and clean checkouts at the following revisions. Execution uses the standard library and the declared producers.

| Checkout | Revision |
|---|---|
| UCHC | `18d055c690fa4552420ab3732b140486441f907c` |
| UCNS | `ee8addc0af36f02b64b42cb355734cb72a126ea5` |
| EDCM | `39a8bbe49560291c516dc79ae84984eb80b029c6` |
| skill-lib for the #142 catalog | `9f96af7e786abea066003518a168f1ea3c1408c3` |
| skill-lib for the #160 scorer | `32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf` |
| CPython upstream holdout | [v3.12.16 difflib.py](https://github.com/python/cpython/blob/2c2462afc5d978d31f3d073001fc202d269917ff/Lib/difflib.py#L1061-L1077) |

The test suite was retired in `23411d5c3105e0321c57c35a522a727c8950c176`,
and the four local fixtures' literal obligations were retired in
`0ea4c2472a146b0c0bb4fc75446023f58425592e`. The v3 report remains historical
evidence for Stack `2dcfc8212592cbfccba175313e3002b1edc29fab`, whose complete
instrument and fixture hashes match that report. Replay the full qualification
from a separate checkout at that commit; do not restore the retired cases to
the active tree or rewrite the historical report.

From that historical Stack checkout, point the variables at the producer
checkouts above. Choose a new output path for each run.

```sh
export UCHC_SOURCE_ROOT=/path/to/uchc UCNS_SOURCE_ROOT=/path/to/ucns
export EDCM_SOURCE_ROOT=/path/to/edcm
SKILL_LIB_SOURCE=/path/to/skill-lib-at-142-pin
export RULE_SCORER_SOURCE=/path/to/skill-lib-at-160-pin
python3.12 -m research.edcm.python_contracts qualify \
  --uchc "$UCHC_SOURCE_ROOT" --ucns "$UCNS_SOURCE_ROOT" --edcm "$EDCM_SOURCE_ROOT" \
  --skill-lib "$SKILL_LIB_SOURCE" --rule-scorer "$RULE_SCORER_SOURCE" --output /tmp/python-contract-report.json
gzip -dc research/edcm/evidence/python-contract-evaluation-v3.json.gz | cmp - /tmp/python-contract-report.json
```

The current checkout retains complete-program qualification:

```sh
python3.12 -m research.edcm.python_contracts qualify-program \
  --uchc "$UCHC_SOURCE_ROOT" --ucns "$UCNS_SOURCE_ROOT" --edcm "$EDCM_SOURCE_ROOT" \
  --rule-scorer "$RULE_SCORER_SOURCE" --output /tmp/python-program-report.json
```

CI repeats both qualifications in fresh processes. It compares the historical
full report byte-for-byte with v3, validates the current report's complete
instrument hash map, and compares every remaining current program field with
v3's `program_boundary`. Cases, variants, results, errors, effects, provenance,
receipts and public controls are all retained in that equality. Both complete
reports keep their own source identities. This checks compatibility of the
historical interpreted lane; the separately recorded native lane has its own
qualification evidence. CI does not claim the retired unit-test coverage.

## Check another function contract

```sh
python3.12 -m research.edcm.python_contracts check \
  --uchc "$UCHC_SOURCE_ROOT" --ucns "$UCNS_SOURCE_ROOT" --edcm "$EDCM_SOURCE_ROOT" \
  --contract path/to/owner_examples.py --program path/to/candidate.py
```

The owner supplies executable-looking literal examples inside the named function's docstring. The reader interprets the declarations statically. This command compares the public functions declared by the owner and reports any unwitnessed public definitions. Exit 0 means all collected cases passed within this scope. Exit 1 carries a contract counterexample. Exit 2 carries unresolved evidence, unavailable inputs, or an instrument error. Ambiguous, skipped or unsupported examples result in visible refusal. Limits on admitted source and values keep the scope of the interpreter explicit.

## Check a complete program

Supply a separate JSON process contract and a candidate source file. The [byte-copy example](fixtures/byte_echo.contract.json) declares empty and binary input cases independently of the [candidate](fixtures/byte_echo.py):

```sh
python3.12 -m research.edcm.python_contracts check-program \
  --uchc "$UCHC_SOURCE_ROOT" --ucns "$UCNS_SOURCE_ROOT" --edcm "$EDCM_SOURCE_ROOT" \
  --contract research/edcm/python_contracts/fixtures/byte_echo.contract.json \
  --program research/edcm/python_contracts/fixtures/byte_echo.py
```

Each contract case names its requirement, argv (including the program name), stdin bytes as lowercase hexadecimal, a virtual file snapshot, cwd, and expected stdout/stderr bytes, exit status and ordered effect signatures. JSON schema field order is immaterial. Every case is required: missing evidence, unsupported source and unavailable typed observations remain unresolved. Exit 0 means all declared cases pass; 1 means an observed counterexample; 2 means unresolved evidence or an instrument error. A high EDCM similarity cannot override exact disagreement. The v3 report exercises this public command path with both the byte-copy program and an incorrect output-stream variant.

Use `qualify-program` with the three producer arguments and `--rule-scorer "$RULE_SCORER_SOURCE"` to run only the complete-program qualification. In the frozen v3 checkout, the full `qualify` command also includes it when `--rule-scorer` is supplied. Reports are deterministic JSON and create new output files rather than overwriting evidence.

**hmmm** — Human intent without an independent observable obligation remains unresolved. The full pinned scorer is now evaluated through its declared process boundary. Arbitrary package execution, unrestricted heap identity, symlinks/devices, concurrent programs, native traceback rendering and empirical calibration of EDCM scores remain outside this profile. CPython differential agreement, interpreted effect obligations and source replay support separate claims.
