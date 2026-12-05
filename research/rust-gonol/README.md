# Rust 2021 source, unsigned functions and typed decisions

This forge constructs UTF-8 Rust source with native UCNS glyphs and recovers the precise bytes, including every original line ending. Each physical Unicode scalar indexes its UCNS receipt, UTF-32BE bytes and exact SPACE-relative bearing. The record retains occurrence order and multiplicity. The [base record](BASE.json) identifies the native dependencies and qualification corpus.

## Build and recover

From Stack with the pinned UCNS and UCHC checkouts as siblings:

```sh
export PYTHONPATH="$PWD/research/rust-gonol:$PWD/../ucns/src:$PWD/../uchc/shared"
python -m rust_gonol build sample.rs sample.uchc.json
python -m rust_gonol verify sample.uchc.json --original sample.rs
python -m rust_gonol recover sample.uchc.json recovered.rs
```

The input basename supplies the source identity by default; `--source-id` overrides it. Both output commands require a fresh destination. Verification reconstructs the bytes from glyph diameters, then rederives the complete record. `--original` additionally checks independently supplied bytes.

The translated view strips one leading BOM, folds CRLF in a single pass and recognizes a first-line shebang while preserving inner attributes. Each translated scalar retains its half-open physical scalar span. The record also retains the spans of a removed BOM or shebang. `rust_gonol.translated_text(record)` verifies the record and returns this character stream. General tokenization and syntax checking lie outside the physical profile. [Rust input format](https://doc.rust-lang.org/reference/input-format.html) and [shebang syntax](https://doc.rust-lang.org/reference/shebang.html).

## Close a function

```rust
pub fn value() -> u32 {
    let mut x: u32 = 4294967295;
    { let x: u32 = x.wrapping_add(9); }
    x = x.wrapping_add(2);
    x
}
```

Build with `--bindings`. The result `u32_function.return_value` is **1**. The inner declaration reads the outer value during initialization. The assignment after the block updates the outer binding. Each read records its declaration and reaching write, both addressed by token occurrence. Native ordinal frames close tokens, statements, blocks and the function in order.

The profile accepts one optionally public, parameterless library function returning `u32`. Initialized local declarations require an explicit `: u32` type. `mut` enables reassignment. Names may shadow within the same block or a nested block. Unqualified binding patterns respect the four standard prelude variants. The admitted expression forms are ASCII decimal literals with optional `u32` suffix, local reads and chains of `wrapping_add` on a typed receiver with one atomic argument per call. A final expression supplies the result. Inner blocks have unit value. Names use an ASCII subset. Whitespace and ordinary comments, including nested block comments, can separate tokens. [Rust scopes](https://doc.rust-lang.org/reference/names/scopes.html) and [unsigned wrapping addition](https://doc.rust-lang.org/std/primitive.u32.html#method.wrapping_add).

## Evaluate a typed decision

The [scorer fixture](fixtures/scorer_decision.rs) returns a status and reason given
four counts in order: hypotheses, discovery survivors, validation survivors and
validation cases. From the Stack root, with the dependencies installed as in the
Rust workflow, build a record for a 64-bit target and call it twice:

```sh
python -m rust_gonol build research/rust-gonol/fixtures/scorer_decision.rs /tmp/scorer.json --decision --usize-bits 64
python -m rust_gonol evaluate /tmp/scorer.json 2 1 1 1
python -m rust_gonol evaluate /tmp/scorer.json 2 1 0 1
```

The first call returns `["IDENTIFIED", "One discovery candidate matched all held-out observations."]`.
The second returns `["FALSIFIED", "Validation contradicted every discovery survivor."]`.
Both calls verify the entire saved record before binding their arguments.

The opt-in decision profile admits one Rust 2021 function with named, positional
`usize` parameters and an `if` / `else if` / terminal `else` expression. Each
guard reads one declared parameter, compares it with an unsigned decimal literal
using `==` or `>`, and each arm returns two ordered `&'static str` literals. The
literal profile accepts plain printable ASCII without escapes. The caller declares
the target width (16, 32 or 64 bits). Invalid calls, unsupported syntax anywhere
in the function, undeclared reads and out-of-range literals produce errors.

The physical layer preserves the original bytes. Ordinal frames close tokens,
parameters, signature, guards, tuples, arms and the function. Read edges refer
to token-addressed declarations. The original source, signatures and emitted
result order can therefore be checked independently.

The [native tests](tests/test_decision_witness.py) exercise all six outcomes,
overlapping guards, maximum host-width input, parameter renaming and compiler
agreement on four source defects. The separate
[API tests](tests/test_decision.py) exercise refusal, replay, CLI calls and
compatibility with historical receipts. The fixture's exact bytes have SHA-256
`64da038e275a76be491c74dcfa26ebdb6af0a73fb5b1b3dadd3192e91e40f9d4`.
Its [Python source owner](https://github.com/The-Interdependency/skill-lib/blob/32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf/action-calibration/scripts/identify_rules.py)
defines the six status decisions. This qualification covers the classification
function. Study loading, collection traversal and process effects remain separate
operations in the complete scorer.

The [three-way qualification](qualify_decision.py) compares the exact status and
reason from the original CPython decision, the interpreter, and the recovered
function compiled by Rust. It evaluates each of the four counts from zero through
three, including combinations that never arise in a well-formed study. The
[receipt](evidence/scorer-decision.json) records 256 agreements and six distinct
results. Replay with CPython 3.12.16, rustc 1.85.0 on 64-bit Linux and the pinned
scorer from skill-lib:

```sh
python research/rust-gonol/qualify_decision.py /path/to/identify_rules.py > /tmp/scorer-decision.json
cmp /tmp/scorer-decision.json research/rust-gonol/evidence/scorer-decision.json
```

## Translate ordered scorer filters

The two collection functions consume validated names and cases. One keeps each
hypothesis that matches every supplied observation, in input order. The other
emits every held-out mismatch, ordered by case then candidate, with the case ID,
hypothesis, prediction and observation. The original scorer counts raw discovery
observations and supplies each distinct context once to the discovery trace.

With the pinned Python scorer and the forge dependencies above, run from Stack:

```sh
python -m rust_gonol translate-filters python-to-rust /path/to/identify_rules.py /tmp/filters.rs
python -m rust_gonol translate-filters rust-to-python /tmp/filters.rs /tmp/filters.py
python research/rust-gonol/qualify_filters.py /path/to/identify_rules.py > /tmp/scorer-filters.json
cmp /tmp/scorer-filters.json research/rust-gonol/evidence/scorer-filters.json
```

The forward command extracts the helper and the validation comprehension. The
reverse command parses both Rust functions from the supplied file. Both commands
replay the physical Rust source before writing a fresh output file. The Rust
functions use a caller-provided `Case` with string `id` and `observed` fields and
a prediction map keyed by hypothesis. Names, IDs, observations and predictions
must contain Unicode scalar values. Python can accept a JSON string containing
an escaped lone surrogate even as a surviving hypothesis. Its transfer into
Rust's UTF-8 `String` is refused. The [native witness](fixtures/filter_witness.rs)
supplies this type. The reverse module exports `_survivors` and `failures` for
Python callers with validated dictionaries. Module setup, study validation,
context deduplication, and process I/O remain responsibilities of the caller.

The [qualification receipt](evidence/scorer-filters.json) records 132 matching
studies across the original Python scorer, the compiled replayed Rust, and the
Python functions recovered from Rust. Two Python edits and two Rust edits
exercise the comparison. Transposing the counterexample loops preserves the
counts and every record but changes their order in nine studies.

## Qualification

Run the focused tests in the environment above with a Rust compiler supporting edition 2021:

```sh
rustc --version
python -m unittest discover -s research/rust-gonol/tests -v
python research/rust-gonol/qualify.py /path/to/unicode-width > /tmp/rust-width.json
cmp /tmp/rust-width.json research/rust-gonol/evidence/unicode-width.json
PYTHONPATH="$PWD/research/c-gonol:$PYTHONPATH" python research/rust-gonol/qualify_c_abi.py
```

The fixed compiler witness builds recovered source modules and compares their output with the UCHC evaluator. It checks wraparound with overflow checks enabled, lexical shadowing, reaching writes and constructor-pattern resolution. Independent rejection cases include assigning an immutable binding and reading a name after its block closes. Without a compiler the suite reports this witness as skipped. The physical and negative-control tests also exercise input translation, corrupted geometry, duplicate receipt fields and exact source recovery.

All four Rust files in the pinned `unicode-width` v0.2.0 tree replayed byte-for-byte (1,522,294 bytes). The compiler built the recovered library, and 352 character and string width observations passed in standard and CJK modes. Changing one lookup boundary from `>=` to `>` changed the standard character result for U+00A0 from `Some(1)` to `None`. The [qualification receipt](evidence/unicode-width.json) binds the source and observations.

A Linux C caller also invokes recovered C and Rust functions through the host C ABI. Both native results and both UCHC evaluations give the pair `[0, 0]`. Changing only Rust’s `wrapping_add(1)` to `wrapping_add(2)` changes the pair to `[0, 1]` in each run. The native compiler and linker exercise the Rust `extern "C"` wrapper. UCHC evaluates the enclosed integer functions. [Cross-language witness](qualify_c_abi.py).

**hmmm** — Borrow checking, lifetimes, general type inference, macros, raw identifiers, Cargo dependency resolution, other ABI signatures, targets and Android execution require additional profiles and independent witnesses.
