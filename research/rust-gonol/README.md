# Translate source files through UCHC

The command takes an existing source file and writes a new source file. The
extensions select the languages. From the extracted `uchc-source-translator`
directory with Python 3.12 installed, try the included stdin/stdout utility:

```sh
python translate.py examples/normalize.py normalize.rs
rustc --edition=2021 normalize.rs -o normalize
printf 'Hello World\n' | ./normalize
python translate.py normalize.rs returned.py
printf 'Hello World\n' | python returned.py
```

Both commands print `hello-world`. The Rust executable runs on its own. The
translator reads the whole source without running it, closes a shared UCHC
semantic construction, recovers it and emits the target. It reads the target
back to check the construction before creating the output file. The printed
digest identifies the construction. Unsupported inputs, ambiguous matches
and existing destinations produce a diagnostic.

| Admitted source | Languages in either direction | Generated file |
| --- | --- | --- |
| Binary stdin/stdout with ordered ASCII case conversion and single-byte replacements | Python, Rust, Java, TypeScript | Executable source |
| Ordered binary reads, writes and byte subtraction with reusable intermediate results | C, C++, Fortran, Java, Python, Ruby, Rust, TypeScript | Executable source |
| Pinned skill-lib rule scorer on its scalar JSON domain | Python, Rust | Executable source, with a locked Cargo manifest for Rust |
| Typed functions, recursive and forward calls, collection iteration and conditionals | Python, Rust, C++ | Callable module with the source function names; C++ supports the unsigned integer and Boolean collection subset |
| One named flat record with fixed-width fields and a scalar predicate or result | Python, Rust, C, C++ | Callable module |

The ZIP includes independently written Java and TypeScript versions of the
normalizer. Each operates on bytes, preserving NUL and non-ASCII bytes through
ASCII case conversion. On Java 21 or with TypeScript 5.9 and Node.js, run:

```sh
python translate.py examples/Normalize.java from-java.ts
tsc --strict --target ES2022 --module commonjs --outDir build from-java.ts
mv build/from-java.js build/from-java.cjs
printf 'Hello World\n' | node build/from-java.cjs
python translate.py examples/normalize.ts FromTypeScript.java
printf 'Hello World\n' | java FromTypeScript.java
```

Both pipes print `hello-world`. The [.java reader](../java-gonol) and
[.ts reader](../typescript-gonol) bind the complete supported program to the
same ordered stream operations used by Python and Rust. TypeScript declarations (including `.d.ts` and `.d.css.ts`) and TSX receive explicit refusals. The
[language inventory](../../integration/uchc/grammar_inventory) records
grammar roles for the language-specific slots constructed by UCHC.

The [source bindings](evidence/stream-bindings.json) connect the second Java
`for` and the second TypeScript arrow `=>` to the same single-byte substitution.
The [behavioral comparison](evidence/stream-matrix.json) compiles and runs all
12 directed translations among Python, Rust, Java and TypeScript. Every process
receives identical binary inputs, including a sample containing every octet.
The comparison also changes the order of Java operations and the replacement
value in TypeScript. Each change must reach the emitted programs and differ
from the unmodified output.

The [qualification workflow](../../.github/workflows/rust-gonol.yml) publishes
the translator ZIP. The [source-file qualification](evidence/source-files.json)
replays separately authored inputs, compiled outputs and seeded edits. The C++
reader and writer are bound to [their producer revision](https://github.com/The-Interdependency/stack/tree/21a07cafac50483d04be9d301d20277a3b94d521/research/cpp-gonol).
Use `--cpp-checkout PATH` to replay that evidence from a separate Stack checkout
when the local C++ source has advanced. To run
from a checkout, set up the pinned dependencies below and use
`python -m rust_gonol translate INPUT OUTPUT`. To build the offline distribution:

```sh
python research/rust-gonol/package_translator.py --ucns ../ucns --uchc ../uchc --output translator.zip
```

## Compare evaluation order

The [native comparison](fixtures/evaluation_order/README.md) runs the same operations in eight languages. It records both a returned value and a trace so an extra, skipped or reordered call is visible. The [observations](evidence/evaluation-order.json) include cases where changing compiler optimization changes the trace within the language's permitted behavior.

For an executable translation, the `effect-order` profile admits the binary adapters in the packet fixtures linked below. Write the program body using `take()` for one input byte (zero at EOF), `put(byte)` for output and `diff(a,b)` for unsigned byte subtraction modulo 256. Each occurrence has its own position. Reusing a previous result preserves the original number of reads and writes. C, C++ and Fortran targets use separate statements where a nested expression would leave effects unordered. A successful read consumes one byte from the inherited descriptor. Every successful write becomes visible before any subsequent read. The [interactive replay](evidence/effect-handshake.json) checks peer replies and the unread suffix of a pipe and a prepositioned file. The Fortran binary adapter targets POSIX descriptors. The typed C++ module writer also sequences sibling function calls and preserves short-circuit branches.

```sh
python translate.py examples/packet.py packet.c
cc -std=c17 packet.c -o packet
printf 'ABC' | ./packet | od -An -tu1
# 65 66 255 67
```

From a configured Stack checkout, run the native language comparison, the [all-pairs translator replay](evidence/translated-effect-order.json), and the interactive pipe test:

```sh
python research/rust-gonol/qualify_evaluation_order.py
python research/rust-gonol/qualify_effect_order.py
python research/rust-gonol/qualify_effect_handshake.py
```

The original packet body is independently written in each language against its fixed binary adapter. The second experiment swaps two Python statements and translates the resulting program through every language pair. For input `0a 03 09`, the original emits `0a 03 07 09` and the reordered version emits `0a 03 09 fa`.

**hmmm** — Operator overloads, exceptions, asynchronous effects and general translation of arbitrary source files remain open. The order comparison also covers indexed writes and short-circuit effects in native programs. The byte profile currently represents straight-line operations and bindings.

The qualification reads independently written packet sources from each owner.
The [C](../c-gonol/fixtures/effect_order/packet.c), [C++](../cpp-gonol/fixtures/effect_order/packet.cpp),
[Java](../java-gonol/fixtures/effect_order/Packet.java), and [TypeScript](../typescript-gonol/fixtures/effect_order/packet.ts)
fixtures exercise their respective readers. The [Python, Rust, Ruby and Fortran fixtures](fixtures/effect_order)
exercise the readers distributed by this forge. The [replay instructions](REPLAY-evaluation-order.md)
include the supported platforms, toolchains and expected receipts.

## Physical source recovery

This forge constructs UTF-8 Rust source with native UCNS glyphs and recovers the precise bytes, including every original line ending. Each physical Unicode scalar indexes its UCNS receipt, UTF-32BE bytes and exact SPACE-relative bearing. The record retains occurrence order and multiplicity. The [base record](BASE.json) identifies the native dependencies and qualification corpus.

## Emit native modules from one saved graph

The `record` profile reads C17, C++23, Python, or Rust 2021. It admits one flat,
named record passed by value, ordered fields and parameters, unsigned 64-bit
integers, booleans, field access, comparisons, and a scalar result.
The `ordered` profile also admits typed collections, mutually recursive helpers, locals,
range loops, and conditionals in C++, Rust, and Python. The C++ surface supports
vectors of uint64 or bool. Ordered Rust modules require a 64-bit `usize`.

From the Stack root, use a sibling UCNS checkout at the commit in
[BASE.json](BASE.json). In an active Python environment, install UCNS and UCHC and
close a source module once. Emit each target from the saved file. Output paths
must be new. The record fixture exposes `solve`. Ordered modules preserve their
declared function names.

```sh
python -m pip install --no-deps ../ucns
python -m pip install --no-deps --require-hashes -r integration/uchc/construction-requirements.txt
export PYTHONPATH="$PWD/research/rust-gonol:$PWD/research/c-gonol:$PWD/research/cpp-gonol:$PWD/research/java-gonol:$PWD/research/typescript-gonol"
out=$(mktemp -d)
python -m rust_gonol close-native record c research/c-gonol/fixtures/native_record/within.c "$out/record.json"
python -m rust_gonol emit-native rust "$out/record.json" "$out/within.rs"
python -m rust_gonol emit-native cpp "$out/record.json" "$out/within.cpp"
```

To build and keep the independent executables, run the qualification. Each
process receives the same decimal arguments, with `0` or `1` for a boolean.

```sh
python research/rust-gonol/qualify_native.py --build-dir "$out/build" > "$out/observed.json"
cmp "$out/observed.json" research/rust-gonol/evidence/native-program-a12.json
"$out/build/record/rust/solve" 3 5 1 5          # 0 (upper limit excluded)
"$out/build/ordered/cpp/solve" 3 1 6 1 3 6 2 4  # [6,3,6,4]
```

The Rust qualification workflow also publishes `native-programs-linux-x86_64`.
Extract the archive and run `record/rust/solve 3 5 1 3` for an inclusive lower
bound witness, or `python3 -I ordered/python/solve.py 3 1 6 1 3 6 2 4`.
The archive includes compiler input for each executable and both saved graphs.

The [earlier receipt](evidence/native-program.json) records the ordinal-halving input at `1033b382`. The a12 replay changes the UCHC commit and relation in `dependencies[1]`. Its programs, generated sources, process observations and seeded faults reproduce the earlier values.

The [a12 receipt](evidence/native-program-a12.json) covers 79 valid and 10 invalid
argument vectors for a C-authored record predicate on all four languages. It
also covers 29 valid and nine invalid vectors for a C++-authored filter on
C++, Python, and Rust. Each corpus includes the independent native original.
Two source mutations change behavior in every translation. Two target-only
mutations disagree with the unmodified peers. Reordering a participant in
either graph refuses emission. The experiment binds outputs to typed semantic
graphs and checks reparsed output against each recovered program.
UCNS owns the geometry and UCHC supplies the ordinal construction. C and C++
source admission stays in their respective Stack forges.

**hmmm** — C collections, nested records, and records containing collections
need separate semantic and executable witnesses. The fixed process drivers
cover only the two qualified entry signatures.

## Build and recover

From Stack with the pinned UCNS checkout as a sibling:

```sh
python -m pip install --no-deps ../ucns
python -m pip install --no-deps --require-hashes -r integration/uchc/construction-requirements.txt
export PYTHONPATH="$PWD/research/rust-gonol"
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

## Translate the scalar JSON scorer program

The `translate-program` profile extends the earlier two filters and typed
decision to the whole scorer process on a declared scalar JSON input domain.
A Rust executable can validate and score a JSON file or standard input without
Python, Stack or UCHC at runtime. The reverse-generated Python can do the same
with only its standard library; neither calls the other implementation.

From the Stack root with the pinned dependencies above and Rust 1.85.0 on a
64-bit target, choose fresh destinations:

```sh
mkdir /tmp/scorer-rust
cp research/rust-gonol/rust_gonol/program-cargo/Cargo.{toml,lock} /tmp/scorer-rust/
python -m rust_gonol translate-program python-to-rust /path/to/identify_rules.py /tmp/scorer-rust/main.rs
cargo build --locked --manifest-path /tmp/scorer-rust/Cargo.toml
/tmp/scorer-rust/target/debug/rust-gonol-scorer study.json
python -m rust_gonol translate-program rust-to-python /tmp/scorer-rust/main.rs /tmp/scorer-reversed.py
python /tmp/scorer-reversed.py study.json
```

For example, either executable can score this study (the sole discovery
survivor passes validation, so the result is IDENTIFIED):

```json
{"hypotheses":["a","b"],"outcomes":["yes","no"],"cases":[{"id":"d","split":"discovery","observed":"yes","predictions":{"a":"yes","b":"no"}},{"id":"v","split":"validation","observed":"yes","predictions":{"a":"yes","b":"no"}}]}
```

Use `-` to read a JSON study from standard input. Both outputs carry the full
11-field scorer report and the original status exit codes (0 identified, 1
falsified, 2 invalid, 3 unresolved). Admission includes distinct names,
declared outcomes, matching prediction keys, required discovery, duplicate JSON
object fields even in ignored fields, and repeat/split consistency. Raw discovery
observations, first-insertion context order, incremental eliminations, prediction
signatures in hypothesis order, and ordered held-out failures remain distinct.
No Unicode normalization occurs.

The scorer readers admit the survivor and failure filters, discovery trace
predicate, final decision, and all 11 ordered report fields into a common
typed construction. Emission reads the recovered graph, including the
operands of each reported count. On a repeated discovery case,
`len(all_discovery)` counts both observations while `len(discovery)` counts
one distinct context. The [file qualification](evidence/source-files.json)
exercises operand edits originating in both languages.

The process adapters and the remaining algorithm skeleton are fixed. The
Python reader checks the surrounding AST against skill-lib's
[pinned MPL-2.0 source](https://github.com/The-Interdependency/skill-lib/blob/32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf/action-calibration/scripts/identify_rules.py),
SHA-256 `6a160a7a96a0eb4d94b366a7de596468b57d05cda5060d1d1cd449f1af18f4da`.
The Rust reader checks its surrounding source against the corresponding
native adapter. Changes outside the admitted regions refuse, including edits
to untaken statements. Stack owns the translation. Skill-lib owns the scorer.
The Rust process uses the supplied locked Cargo manifest for JSON I/O.

**Input boundary:** standard UTF-8 JSON, strings consisting only of Unicode
scalar values, finite representable JSON numbers, no repeated object members,
maximum JSON nesting depth 100, and exactly one path or `-` argument.
Invalid studies within that domain have no report and return 2. Escaped lone
surrogates, nonstandard numbers and out-of-domain input are explicitly refused;
parser diagnostic wording and OS-dependent file/argument errors are not a
byte-equivalence claim. Argparse help/options, extreme numeric lexical
boundaries, other targets, resource-exhaustion behavior and arbitrary source
programs remain `hmmm`.

Replay the independent process qualification on the exact owner:

```sh
python research/rust-gonol/qualify_program.py /path/to/identify_rules.py > /tmp/scorer-program.json
cmp /tmp/scorer-program.json research/rust-gonol/evidence/scorer-program.json
```

The [program receipt](evidence/scorer-program.json) records 137 valid stdin
studies (nine independently specified full reports and 128 combinations), nine
file-mode runs, 20 invalid stdin cases and one missing-file case, and six
out-of-domain inputs accepted by the original owner but refused by both
translations. Every valid observation compares the whole ordered, ASCII JSON
report and exit code, not just counts. Six seeded source edits (three semantic
slots, two source languages) reproduce their altered behavior on native Rust
and reverse Python and differ from the baseline. Four changes to fixed source
regions are explicitly refused. Each variant is physically constructed,
replayed, compiled and independently invoked, and its reverse translation
regenerates the canonical Rust source on retranslation.

## Translate reusable ordered typed programs

The `translate-ordered` profile removes the scorer-specific algorithm
template for a bounded family of explicitly typed functions. Its two complete
source readers construct the same typed ordered tree. The tree is affixiated
with the pinned UCHC ordinal-halving constructor; both emitters recover and
validate the program from the replayed native semantic graph. Neither emitter
requires a per-program template or the other source language at runtime.

For example, this is a complete admitted Python module:

```python
def solve(items: list[str], target: str) -> list[str]:
    selected: list[str] = []
    for item in items:
        if item == target:
            selected.append(item)
    return selected
```

From the Stack root with the pinned UCNS and UCHC dependencies selected as
above, run with fresh output paths:

```sh
mkdir /tmp/ordered-rust
cp research/rust-gonol/rust_gonol/program-cargo/Cargo.{toml,lock} /tmp/ordered-rust/
python -m rust_gonol translate-ordered python-to-rust /path/to/typed_module.py /tmp/ordered-rust/main.rs
cargo build --locked --manifest-path /tmp/ordered-rust/Cargo.toml
printf '%s\n' '[["é","é","é"],"é"]' | /tmp/ordered-rust/target/debug/rust-gonol-scorer -
python -m rust_gonol translate-ordered rust-to-python /tmp/ordered-rust/main.rs /tmp/ordered-reverse.py
printf '%s\n' '[["é","é","é"],"é"]' | python /tmp/ordered-reverse.py -
```

Both programs return `["é","é"]`. The ABI reuses the scorer's locked Cargo
dependencies (hence the executable filename); the actual function bodies and
typed argument conversions are emitted from the recovered program. Pass a
JSON file path instead of `-` for file input. Input is a JSON array of the
entry's ordered arguments, not a hard-coded study schema. Valid input yields
one JSON value and newline with status 0; invalid input yields a diagnostic,
empty stdout and status 2.

### Explicit semantic profile

- A module holds one or more distinctly named functions. Its final function is
  the entry for the optional process driver. Parameters, return types, and
  local declarations are explicit.
  Python and Rust bind all typed module signatures before checking function bodies,
  including forward calls, direct recursion and mutual recursion. C++ requires
  declarations in scope when a call first appears. The
  [native recursion tests](tests/test_recursive_program.py) check all four Boolean
  input pairs, both recursive paths and the changed outputs from a seeded defect.
  The comparison assumes successful executions with sufficient stack space.
- Types are Unicode scalar strings, booleans, 64-bit unsigned integers, and
  ordered homogeneous lists of those scalars. Python `int` is admitted only
  at this target domain. Boolean and integer literals and values are distinct.
- Statements: typed declaration, scalar local assignment, fresh-list append,
  ordered iteration, Boolean `if`/`else`, and terminal function return.
  Expressions include typed literals, bound reads, list construction, list
  length, helper calls, same-type equality, integer comparisons, and Boolean
  short-circuit operations. Variable names are lowercase ASCII non-keywords.
- Lists have value semantics at the transfer boundary. Parameters and loop
  bindings are read-only, a local list must be newly constructed or returned
  from a fresh-list helper, list returns must be fresh, and mutation of a list
  being iterated refuses. Local declarations and loop bindings cannot escape
  their block or be shadowed/reused. Untyped empty lists in comparisons refuse;
  use a typed binding or a length comparison instead.
- Standard UTF-8 JSON only; reject lone surrogate strings, nonintegral numbers,
  negative integer lexemes (including negative zero), numbers outside the
  unsigned 64-bit range and mismatched argument types. Parser and OS error
  wording, arbitrary argument options, performance, and runtime resource
  exhaustion are not equivalence claims.

The independently parsed Rust subset uses explicit `String`, `usize`,
`bool`, `Vec`, typed mutable locals, cloned bound reads, explicit return
statements and grouped expressions. Input may contain functions only or
a complete generated executable; the signature-derived process adapter is
checked in full, not discarded as an unchecked tail. Rust comments, other
syntax, and changes to the generated adapter outside the supported profile
are refused. Canonical emission can normalize the source spelling; physical
replay remains separate and exact.

For direct semantic construction and recovery:

```python
from rust_gonol.ordered_program import read_python
from rust_gonol.ordered_ir import semantic_receipt, recover_semantic, semantic_bytes

program = read_python(open("typed_module.py", encoding="utf-8").read())
receipt = semantic_receipt(program)
assert semantic_bytes(recover_semantic(receipt)) == semantic_bytes(program)
```

The closed graph holds each ordered tuple marker, scalar participant, and
occurrence address. Native graph replay precedes recovery and type/binding
validation. The CLI also constructs and replays the complete generated or
ingressed Rust physical source before publishing a fresh output file.

### Qualification

```sh
python research/rust-gonol/qualify_ordered.py > /tmp/ordered-program.json
cmp /tmp/ordered-program.json research/rust-gonol/evidence/ordered-program-calls.json
```

The fixture corpus is separate from the translator. The original CPython
functions and compiled native programs are independent process witnesses.
The [current receipt](evidence/ordered-program-calls.json) covers three independent typed
Python programs (label routing, integer-band counting, Boolean transforms)
and a separately authored Rust flag-counting module. It records 108 valid
stdin observations (104 Python-origin and four Rust-origin), 15 valid
file-mode observations, 26 invalid stdin cases and three missing-file cases,
four detected seeded source edits (two in each language), 25 explicit source
refusals and two geometry corruption refusals. All eight native variants
compiled; the valid results agreed with their independent obligations and
the re-emitted programs. The Rust-origin module's noncanonical source bytes
are recovered exactly, while its canonical reforward has the same semantic
construction. The optional `--python-only` run reports native execution as
unresolved; it does not satisfy the native qualification gate.

**hmmm** — Reusable typed
records/maps, dictionary iteration, signatures, exceptions, arbitrary integers,
general Rust borrow/lifetime semantics, and broader Python/Rust syntax still
need independent construction and behavioral qualification before replacing
that scorer-specific mapping.

## Flat record values in the shared construction

The record profile declares one named flat record and a pure `solve` function
with scalar or by-value record parameters. Fields retain their names, declared
order and scalar types (Boolean or unsigned 64-bit integer). The result is a
scalar. Field access, comparisons and Boolean expressions survive geometric
recovery. No record memory layout is part of this value contract.

With the Python environment above, a caller can discard the source before
rendering a new module. A saved receipt is sufficient:

```python
import json
from pathlib import Path
from rust_gonol.native_record import emit_rust, recover_semantic, semantic_receipt
from rust_gonol.record_readers import parse_python

source = Path("reading.py").read_text(encoding="utf-8")
Path("reading.json").write_text(json.dumps(semantic_receipt(parse_python(source))))
recovered = recover_semantic(json.loads(Path("reading.json").read_text()))
Path("reading.rs").write_text(emit_rust(recovered), encoding="utf-8")
```

For the other direction, pass Rust source to `parse_rust` and the recovered
record program to `emit_python`. Run the record tests with:

```sh
python -m unittest discover -s research/rust-gonol/tests -p 'test_*record*.py' -v
```

**hmmm** — Nested records, maps, object identity, mutation and memory layout
remain outside this profile. Its exact-width integer domain applies to admitted
Python values as well as native values.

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
