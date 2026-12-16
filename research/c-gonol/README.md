# C17 source and unsigned integer functions

The C profile constructs one native UCNS glyph for each distinct Unicode scalar and retains every physical occurrence in source order. It recovers the original UTF-8 bytes and traces the first two C translation phases back to physical source spans. An optional function profile closes the translated tokens, statements, blocks and function using UCHC ordinal halving. The [base record](BASE.json) identifies the source of the geometry, ordinal constructor and independent qualification corpus.

## Construct and recover

From the Stack root, with the pinned UCNS checkout beside it:

```sh
python -m pip install --no-deps ../ucns
python -m pip install --no-deps git+https://github.com/The-Interdependency/uchc.git@e78780739e81a371b9c2c4d30a51403d25032c9c
export PYTHONPATH="$PWD/research/c-gonol:$PWD/research/rust-gonol"
python -m c_gonol build example.c example.uchc.json
python -m c_gonol verify example.uchc.json --original example.c
python -m c_gonol recover example.uchc.json recovered.c
```

`--source-id` sets the portable source identity, which otherwise defaults to the input basename. The output path for build and recover must be fresh. Replaying a record reconstructs source bytes from native UTF-32BE glyph diameters and verifies the complete record against a new construction. Supplying an original also detects a self-consistent record made from different source bytes.

## Translation

The selected UTF-8 source convention consumes an initial UTF-8 BOM and recognizes LF, CR and CRLF line endings. C17 replaces all nine trigraphs before removing a backslash immediately followed by a newline. For example, the physical bytes `ret??/` followed by a newline and `urn` spell the single token `return`. A backslash followed by a space and then a newline remains in the logical spelling. Each segment in `phase2.segments` names the operation and its half-open physical scalar span. Splicing also retains the span of the discarded spelling. Universal character names, macros and included files remain at their phase-2 spelling. [C17, §§5.1.1.2 and 5.2.1.1](https://www.iso.org/standard/74528.html).

Physical construction accepts any valid UTF-8 bytes. A nonempty source lacking its terminating newline, or ending in a backslash-newline splice, carries a diagnostic and still replays exactly. The verified `phase2_text(record)` API and function construction require the C final-line constraints to hold.

## Evaluate a function

```c
unsigned int packet_count(void) {
    unsigned int count = 4294967295U;
    { unsigned int step = 1U; count = count + step; }
    return count;
}
```

Build with `--bindings` to get `uint_function.return_value`, zero for this example. The target has `UINT_MAX == 4294967295`. The profile admits a single freestanding function, no parameters, initialized `unsigned int` locals, assignments, lexical shadowing, decimal constants with `U` or `u`, addition and one terminal return. Each local read identifies its declaration and most recent write. A declaration takes effect before its initializer, so a shadowing initializer cannot read an uninitialized local of the same name. Function and local names use a letter-leading ASCII subset. The function profile evaluates in isolation from an external symbol environment.

## Shared by-value record translation

The C17 reader admits one flat struct of `uint64_t` and `bool` fields and a
scalar-returning `solve` function. It reads ordered declarations, by-value
parameters, field access, decimal `UINT64_C` literals, boolean logic and
comparisons from the entire translation unit. It requires both standard
headers. Extra directives, pointers, implicit truth conversions, arithmetic
and unsupported statements fail admission. The independently authored
[range predicate](fixtures/native_record/within.c) includes its lower bound and
excludes its upper bound.

From Stack's root, add `research/rust-gonol` to the Python path shown above.
To emit a standalone C module from the recovered semantic graph:

```python
from pathlib import Path
from c_gonol.native_record import emit_c, parse_c
from rust_gonol.native_record import recover_semantic, semantic_receipt

source = Path("research/c-gonol/fixtures/native_record/within.c").read_bytes()
graph = semantic_receipt(parse_c(source))
Path("recovered.c").write_bytes(emit_c(recover_semantic(graph)))
```

The shared record construction binds field order and types and the result
expression. The C emitter uses no foreign runtime. The compiler witness runs
both the input and emitted module at inclusive and exclusive uint64 boundaries.

## Ordered byte I/O

The [packet](fixtures/effect_order/packet.c) reads three binary bytes, echoes
the first two, emits their difference modulo 256, then echoes the third.
Input exhaustion supplies zero. Each output becomes visible before the next
operation. On input `ABC` the output bytes are `41 42 ff 43` in hexadecimal.

`c_gonol.effect_order.read` recovers each input, output and subtraction
in its execution order. Multiple I/O-producing arguments in one C call require
explicit sequencing. `write` emits one operation per full expression and reuses
earlier result slots.

## Qualification

Qualification uses a C17 compiler available as `cc`. The Termux corpus qualification also uses a Linux JDK with `java` and JNI headers. Run:

```sh
python research/c-gonol/qualify.py /path/to/termux-app > /tmp/c-termux.json
```

The compiler witness checks preprocessing order, unsigned wrap, lexical shadowing, full-width return values and a seeded arithmetic change. Both Termux C files replayed byte-for-byte (7,918 bytes). The recovered `getZip` implementation returned seven expected byte prefixes through JNI on the host JVM. Shifting its source pointer by one byte changed all six nonempty results. The [historical Termux run](evidence/termux-observations.json) binds these observations to the source files.

**hmmm** — UCHC semantics for preprocessing directives, pointers, object representation and cross-unit linkage remain open. The host JNI witness has yet to be repeated on Android ART.

The observations file projects only source identities and behavior from the
[original JNI run](https://github.com/The-Interdependency/stack/blob/b3e91e9b2f029e0f991ea8efb89dce2f3ec67656/research/c-gonol/evidence/termux.json).
It makes no claim about a new run. The C workflow compares current output to
that projection. The Rust ABI job requires the isolated interpreter support
from [#203](https://github.com/The-Interdependency/stack/pull/203/commits/925058a50d91149daf2529a681e10eb46bf2bf6a).
