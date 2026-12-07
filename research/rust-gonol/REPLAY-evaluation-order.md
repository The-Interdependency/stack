# Replay evaluation order and source translation

The [Ubuntu 24.04 workflow](../../.github/workflows/rust-gonol.yml) builds the translator, exercises each owner reader and runs the native probes. It selects CPython 3.12.16, Rust 1.85.0, Java 21, TypeScript 5.9.3 and Node 24, plus a C17 compiler, a C++23 compiler, Ruby and GNU Fortran. The native comparison exercises C, C++, Fortran and Rust at optimization levels zero and two. The pipe handshake and inherited file-position test run on POSIX. The Fortran adapter uses POSIX descriptors.

The [historical producer identities](evidence/evaluation-order-producers.json) identify the nine owning PR heads and their selected files. The [construction migration](evidence/ordered-tree-migration.json) binds that frozen manifest to the replacement Stack adapter and the public UCHC ordered-tree producer. Both the all-pairs replay and the ZIP builder check the source bytes for this transition. The all-pairs output preserves its original manifest identity for byte-for-byte behavioral comparison. The ZIP includes both manifests and their hashes alongside the selected UCHC revision. The native probe and translated-route receipts record their fixture hashes.

## Set up the checkout

Run the following in a Stack checkout. Supply Git checkouts at the UCNS and UCHC revisions in [BASE.json](BASE.json). With these checkouts in the workflow's usual locations, install UCNS and the hash-locked UCHC construction wheel in the active Python environment and expose the language owners on the module path.

```sh
python -m pip install --no-deps ./_ucns
python -m pip install --no-deps --require-hashes -r integration/uchc/construction-requirements.txt
export PYTHONPATH="$PWD:$PWD/research/rust-gonol:$PWD/research/c-gonol:$PWD/research/cpp-gonol:$PWD/research/java-gonol:$PWD/research/typescript-gonol"
forge=research/rust-gonol
results="$(mktemp -d)"
```

## Check the language rules

```sh
python -m unittest discover -s "$forge/tests" -p test_evaluation_receipt.py -v
python "$forge/qualify_evaluation_order.py" --output "$results/evaluation-order.json"
```

The 360 observations cover argument evaluation, precedence, grouping, short-circuiting, indexed assignment and explicit sequencing. The checker compares each trace and numeric result against the language's allowed outcomes, then tests whether the oracle detects swapped or eager calls. The reference test verifies the recorded qualifier and source digests, complete input and toolchain-mode inventory, and all saved values and traces against the permitted results. Each replay also records the compiler versions and observed traces. Where the language permits multiple orders, other builds can produce a different valid receipt. [Probe sources and specification references](fixtures/evaluation_order/README.md)

## Translate and run every directed pair

```sh
python "$forge/qualify_effect_order.py" --build-dir "$results/packets" > "$results/routes.json"
cmp "$results/routes.json" "$forge/evidence/translated-effect-order.json"
python "$forge/qualify_effect_handshake.py" --build-dir "$results/pipes" > "$results/pipes.json"
cmp "$results/pipes.json" "$forge/evidence/effect-handshake.json"
```

For the original packet, all eight independently authored sources resolve to one graph. A second packet swaps two statements, producing a different graph. Each packet goes through the filename translator for all 56 directed pairs. Seven inputs per pair run the actual target, for 784 comparisons with independently computed output bytes. The handshake withholds input until an earlier write becomes visible, checks the remaining pipe bytes and file offset, and includes deliberate read-ahead and missing-flush errors.

## Replay graph and recursive-call checks

```sh
python -m unittest discover -s "$forge/tests" -p test_effect_order.py -v
python -m unittest discover -s "$forge/tests" -p test_recursive_program.py -v
python "$forge/qualify_ordered.py" > "$results/typed.json"
cmp "$results/typed.json" "$forge/evidence/ordered-program-calls.json"
```

The graph check independently parses each owner's source, recovers the ordered operations and operand references, emits each language, and reopens the emitted source. The recursion check executes direct and mutual calls through Python, compiled Rust and compiled C++. It exercises every input to a two-Boolean function. A seeded change alters two results.

## Exercise the standalone ZIP

```sh
python "$forge/package_translator.py" --ucns _ucns --uchc _uchc --output "$results/translator.zip"
```

The packager reads the exact Git objects, builds the UCNS dependency, extracts the ZIP in a temporary directory, and runs the bundled translator with isolated Python. The archive includes the independently authored sources and its build provenance.
