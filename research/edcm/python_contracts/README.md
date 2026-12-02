# Behavioral contracts on reconstructed Python

**Area:** EDCM, Stack-local research. The instrument compares source-owned expectations and observations of Python programs recovered through UCHC. It retains a counterexample's input, expected and observed result, and source location. A passing qualification means the instrument reported the declared failures, survivors, refusals and controls correctly.

## What ran

- The UCHC producer rebuilds and independently verifies a construct for every program variant and each source of obligations. The instrument recovers text in occurrence order from the native UTF-32BE character records and checks the retained original bytes against the supplied Python source and its declared encoding.
- A separate source reader collects literal function examples, expected returns, and expected exception classes and messages from the original function docstrings. Candidate edits cannot change that reference. The public checking command never imports or executes its supplied programs.
- A restricted evaluator reads the recovered Python text through the host AST, checks the whole module before entry, and evaluates the named function. Its admitted profile includes local binding, branches, scalar defaults, comparisons, short-circuit logic, bounded integer arithmetic, ordered collections, lookup and selected built-ins. Its operational limits and exact grammar live in [semantics.py](semantics.py). It uses the host's primitive operators. CPython executes the fixed trusted qualification programs separately as a differential reference.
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

The fixtures and control expectations live in [protocol.json](protocol.json). The [sealed report](../evidence/python-contract-evaluation-v1.json.gz) contains source and instrument identities, full per-case outcomes, the surviving examples and exhaustive-domain counts. The repository's independent historical EDCM epicycle experiments retain their original BASE and evidence.

## Run the qualification

Use CPython 3.12.16, Git and clean checkouts at the following revisions. Execution uses the standard library and the declared producers.

| Checkout | Revision |
|---|---|
| UCHC | `18d055c690fa4552420ab3732b140486441f907c` |
| UCNS | `ee8addc0af36f02b64b42cb355734cb72a126ea5` |
| EDCM | `39a8bbe49560291c516dc79ae84984eb80b029c6` |
| skill-lib | `9f96af7e786abea066003518a168f1ea3c1408c3` |
| CPython upstream holdout | [v3.12.16 difflib.py](https://github.com/python/cpython/blob/2c2462afc5d978d31f3d073001fc202d269917ff/Lib/difflib.py#L1061-L1077) |

From the Stack root, point the variables at those local checkouts. Choose a new output path for each run.

```sh
export UCHC_SOURCE_ROOT=/path/to/uchc UCNS_SOURCE_ROOT=/path/to/ucns
export EDCM_SOURCE_ROOT=/path/to/edcm
SKILL_LIB_SOURCE=/path/to/skill-lib
python3.12 -m unittest discover -s research/edcm/python_contracts -p 'test_*.py'
python3.12 -m research.edcm.python_contracts qualify \
  --uchc "$UCHC_SOURCE_ROOT" --ucns "$UCNS_SOURCE_ROOT" --edcm "$EDCM_SOURCE_ROOT" \
  --skill-lib "$SKILL_LIB_SOURCE" --output /tmp/python-contract-report.json
gzip -dc research/edcm/evidence/python-contract-evaluation-v1.json.gz | cmp - /tmp/python-contract-report.json
```

## Check another program

```sh
python3.12 -m research.edcm.python_contracts check \
  --uchc "$UCHC_SOURCE_ROOT" --ucns "$UCNS_SOURCE_ROOT" --edcm "$EDCM_SOURCE_ROOT" \
  --contract path/to/owner_examples.py --program path/to/candidate.py
```

The owner supplies executable-looking literal examples inside the named function's docstring. The reader interprets the declarations statically. This command compares the public functions declared by the owner and reports any unwitnessed public definitions. Exit 0 means all collected cases passed within this scope. Exit 1 carries a contract counterexample. Exit 2 carries unresolved evidence, unavailable inputs, or an instrument error. Ambiguous, skipped or unsupported examples result in visible refusal. Limits on admitted source and values keep the scope of the interpreter explicit.

**hmmm** — Human intent that has no independent observable obligation remains unresolved. This program admits a subset of Python functions, plus a separately identified native catalog suite. Stateful I/O, arbitrary package execution, heap identity and empirical calibration of EDCM scores remain outside the general checking path. CPython differential agreement and source replay each support their own claims.
