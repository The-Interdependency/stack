# C++23 source construction

The physical profile constructs UTF-8 C++ source using native UCNS Unicode
glyphs. Its phase-2 map retains physical scalar ranges for the initial BOM,
newline spellings, splices and synthesized final newline. The original file is
recovered from the ordered glyph diameters. Under the optional binding profile
each declaration, assignment and return closes over native token frames. Blocks
and the complete function retain their child frames, ordinal radii, endpoint and
additive resultant. Each name read identifies its declaration and reaching write.

The implementation and acceptance suite originate in this Stack workspace.
The selected UCHC artifact supplies the running consumer. Public retrieval and
installed acceptance are tracked in [the current selection](../../integration/uchc/current-release.json). Exact dependencies,
language revision, corpus and wheel identity are in [BASE.json](BASE.json).
[The UCHC guide](https://github.com/The-Interdependency/uchc/blob/0aa9c7023fdf78632e09af6c253e26957572fe32/programming/cpp/README.md)
specifies the admitted integer grammar and shows how to inspect its return value.

## Run a clean consumer

From Stack's root, use Python 3.12+ with the UCNS repository at
`1edfa593ae9d8c9ad394b5462638bcc717f99fbd` in a sibling directory named
`ucns`. The compiler cases require a C++23 compiler available as `c++` or `CXX`.

```sh
python -m venv /tmp/cpp-uchc
p=/tmp/cpp-uchc/bin/python
"$p" -m pip install --no-deps ../ucns
mkdir -p /tmp/cpp-dist
curl -fsSL -o /tmp/cpp-dist/uchc-0.2.0a11-py3-none-any.whl \
  https://github.com/The-Interdependency/uchc/releases/download/uchc-v0.2.0a11/uchc-0.2.0a11-py3-none-any.whl
"$p" -m pip install --no-deps --require-hashes --find-links /tmp/cpp-dist --no-index -r integration/uchc/cpp-requirements.txt
"$p" -I -m cpp_gonol build example.cpp binding.json --bindings
"$p" -I -m cpp_gonol verify binding.json --original example.cpp
"$p" -I -m unittest discover -s research/cpp-gonol/tests -v
```

## Reproduce the evidence

The corpus includes every tracked blob with one of the declared C++ source or
header suffixes in fmt 11.2.0, including its tests and bundled sources. The
qualifier reads the exact Git objects. Its per-file rows bind the path, Git
blob, original SHA-256, occurrence count and construct receipt. It does not
execute corpus inputs. A separate sweep checks every valid Unicode scalar,
including exact bytes, SPACE-relative turn and optional Public Gonol position.

```sh
git clone --depth=1 --branch 11.2.0 https://github.com/fmtlib/fmt.git /tmp/cpp-fmt
"$p" -I research/cpp-gonol/qualify.py corpus /tmp/cpp-fmt > /tmp/cpp-fmt.json
cmp /tmp/cpp-fmt.json research/cpp-gonol/evidence/fmt-11.2.0.json
"$p" -I research/cpp-gonol/qualify.py unicode > /tmp/cpp-unicode.json
cmp /tmp/cpp-unicode.json research/cpp-gonol/evidence/unicode.json
```

To exercise the forge source, use the same UCNS installation and the released
UCHC ordinal-halving API, then place `research/cpp-gonol` on `PYTHONPATH` and
omit `-I`. The compiler is an independent witness on eight fixed integer
programs. Unsupported programs retain their physical source. Binding mode
rejects inputs outside its grammar.

**hmmm** — Macro expansion, templates, overloads and general C++ execution
require their own construction and replay evidence.

## Shared value programs

The Stack source forge also reads C++ into the common typed construction in
`research/rust-gonol`. The C++ ordered profile admits `std::uint64_t`, `bool`,
and homogeneous vectors of either type. Functions take values, call functions
in scope, branch, iterate, append to fresh local vectors, and return a value.
Definitions live in `ordered_functions`. A forward declaration brings a later
definition into scope.
Call the entry as `ordered_functions::solve(...)`. The reader also accepts a
trailing `using ordered_functions::solve;`. Both spellings close to the same
typed graph. Emitted `solve` modules include that declaration for existing callers.
The separate fixed-record profile admits a flat record passed by value and a
scalar result. Each emitter consumes the typed program recovered from the UCHC
graph. Unsupported types, operations and source forms raise `ValueError`.

When two or more operands contain calls, their order is observable even if
the result is unchanged. The C++ writer places call arguments and comparison
operands in a braced `std::tuple` and invokes the operation with `std::apply`.
The initializer clauses run left to right. The generated module adds the
`<functional>` and `<tuple>` headers for this form. Native `&&` and `||`
retain their conditional right operand. On C++ input, ordinary arguments or
comparison operands containing competing calls have unspecified call order
and cannot establish the left-to-right graph. [List initialization](https://timsong-cpp.github.io/cppwp/n4950/dcl.init.list) · [Function calls](https://timsong-cpp.github.io/cppwp/n4950/expr.call)

To replay both profiles from Stack's root, install UCNS at the commit above
and provide a C++23 compiler.

```sh
python -m pip install --no-deps --require-hashes -r integration/uchc/construction-requirements.txt
export PYTHONPATH="$PWD/research/cpp-gonol:$PWD/research/c-gonol:$PWD/research/rust-gonol"
python -m unittest discover -s research/cpp-gonol/tests_native -v
```

The independent collection module is [select_values.cpp](fixtures/ordered/select_values.cpp).
The following writes a callable C++ translation unit recovered from its geometry.

```sh
python - <<'PY' > /tmp/select_values.cpp
from pathlib import Path
from cpp_gonol.ordered import emit_cpp, parse_cpp
from rust_gonol.ordered_ir import recover_semantic, semantic_receipt
source = Path("research/cpp-gonol/fixtures/ordered/select_values.cpp").read_text()
print(emit_cpp(recover_semantic(semantic_receipt(parse_cpp(source)))), end="")
PY
c++ -std=c++23 -c /tmp/select_values.cpp -o /tmp/select_values.o
```

**hmmm** — References, pointer operations, custom allocators, arbitrary standard
library calls and general C++ templates are outside these two value profiles.

## Ordered binary I/O

`cpp_gonol.effect_order.read(source)` reads the body of the verified native adapter
as a sequence of byte operations. `write(ops)` emits a standalone C++23 program using the
C forge's binary stream adapter. Each `take()` consumes one byte and yields
zero at EOF. Each `put(byte)` flushes its byte before execution continues.
`diff(a, b)` subtracts modulo 256. When two operands both perform I/O, the source must give their calls an
explicit execution order. The C++ reader checks local identifiers against
C++'s double-underscore reservation. The [packet example](fixtures/effect_order/packet.cpp)
compiles with a C++23 compiler.

```sh
c++ -std=c++23 -O2 research/cpp-gonol/fixtures/effect_order/packet.cpp -o /tmp/cpp-packet
printf ABC | /tmp/cpp-packet | od -An -tu1
```

The expected bytes are 65 66 255 67. Include `research/c-gonol`,
`research/cpp-gonol` and `research/rust-gonol` on `PYTHONPATH` to use the
reader and writer from a Stack checkout.
