# TypeScript byte-stream source

The first executable profile reads a complete TypeScript stdin/stdout filter into
the ordered operations of UCHC’s `uchc.byte-stream/1` model and emits runnable
TypeScript from those operations. The TypeScript reader and writer live here.
UCNS supplies glyph geometry, UCHC owns ordinal closure, and the shared file
translator recovers the semantic construction before target emission.

Try the independently written filter from this directory with TypeScript 5.9.3
and Node 24.22.3. The included source declares the Node I/O types it uses.

```sh
npm ci --ignore-scripts
./node_modules/.bin/tsc --strict --noEmitOnError --target ES2022 --module commonjs --outDir build fixtures/stream/normalize.ts
printf 'Hello World\n' | node build/normalize.js
```

The output is `hello-world`. Within a project's CommonJS package scope,
TypeScript compiles to an ordinary `.js` file that runs with Node alone.

The profile reads a binary file descriptor once into a `Uint8Array`, maps its
bytes zero or more times, then writes them to stdout. A typed numeric callback
admits ASCII lowercase, ASCII uppercase or exact single-byte replacement. The
reader checks original bindings, types, byte values, operator order, and all
module statements. The fixed local declaration for `require("node:fs")`
describes the synchronous binary I/O adapter. Unknown operations receive a
refusal. Translation does not execute the source.

Run the qualification with a strict compiler and the Node runtime on `PATH`:

```sh
PATH="$PWD/node_modules/.bin:$PATH" PYTHONPATH="$PWD" python -m unittest discover -s tests -v
```

The tests execute the independent original and generated filters on empty
input, all 256 byte values, and a stream larger than a typical pipe buffer.
Changing a comparison operand and reordering the resulting two operations
give different observed results on uppercase A.

**hmmm** The executable profile covers finite byte streams with successful I/O.
General TypeScript modules, async effects, Unicode text casing, and arbitrary
JavaScript callbacks require further semantic construction.
