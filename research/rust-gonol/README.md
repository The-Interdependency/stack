# Rust 2021 source and unsigned functions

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
