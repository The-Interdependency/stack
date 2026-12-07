# UCHC grammar gonols

Python’s `def` has an address as the introducer in `function_definition`. Its three ordered glyphs close into a spelling. The closed spelling retains the same language-specific scalar slots that are available before typing. It participates in the grammar production alongside the declared name, parameters and body. The same bytes inside a string have a different source binding.

Stack constructs this inventory from eight pinned Tree-sitter grammars. UCNS owns the scalar and disc geometry. UCHC owns language voids, scoped scalar slots, physical pages, spellings and ordinal closure. These constructors run before a grammar is selected. The upstream projects own their grammars and scanners. The native parsers supply observations about specific input bytes. [Source pins](pins.json) · [Upstream notices](UPSTREAM-LICENSES.txt)

| Grammar | Upstream tag | Productions | Addressed grammar occurrences | External token declarations |
|---|---|---:|---:|---:|
| Python | v0.25.0 | 149 | 1,529 | 12 |
| Rust | v0.24.2 | 182 | 2,329 | 11 |
| C | v0.24.2 | 182 | 2,310 | 0 |
| C++ | v0.23.4 | 303 | 4,048 | 2 |
| Java | v0.23.5 | 168 | 1,876 | 0 |
| Ruby | v0.23.1 | 191 | 1,981 | 30 |
| Fortran | v0.6.0 | 330 | 5,430 | 12 |
| TypeScript | v0.23.2 | 229 | 2,779 | 10 |
| **Total** | | **1,734** | **22,282** | **77** |

An occurrence is one operator at one grammar address. A literal, pattern, named field, symbol reference, sequence, choice or other grammar operator has an interior that can be reopened. The address participates in its closure. This distinguishes the same spelling at different sites. All 3,626 fixed-spelling occurrences retain the ordered slots for their exact spelling. A pattern retains its expression and flags. A source binding of a matching identifier or string retains the slots of the actual source span. A symbol reference names its target in the pinned language. Recursive references keep the grammar finite. The 23,011 index rows also cover document containers and declarations.

## Try Python’s `def`

Run from Stack’s root with Python 3.12. The lookup and index export use only the standard library. They verify the pinned upstream bytes before accepting a download or cached file.

```sh
grammar=integration.uchc.grammar_inventory
python -m "$grammar" lookup python --literal def
```

This finds `python/rules/function_definition/members/1` and `python/reserved/global/21`. The first is the introducer in a definition. The second is its declaration in the global reserved-word set.

Install the geometry owners to close and replay a unit. The construction requirement pins the public wheel by SHA-256. The reader requirements file pins the Linux x86-64 CPython 3.12 wheel. Other platforms need the same Tree-sitter binding version and a working C11 shared-library toolchain for source inspection.

```sh
python -m pip install --no-deps 'ucns @ git+https://github.com/The-Interdependency/ucns.git@1edfa593ae9d8c9ad394b5462638bcc717f99fbd'
python -m pip install --no-deps --require-hashes -r integration/uchc/construction-requirements.txt
python -m pip install --no-deps --only-binary=:all: --require-hashes -r integration/uchc/grammar_inventory/reader-requirements.txt
python -m "$grammar" close python --id python/rules/function_definition/members/1 > def.json
python -m "$grammar" replay python occurrence def.json
python -m "$grammar" close python --production function_definition > definition.json
python -m "$grammar" replay python production definition.json
```

For a file of your own, pass UTF-8 byte offsets. `inspect` reports the concrete parser ancestry, field and local candidates. `bind-source` closes an exact node span with its observed context. Replay checks the original bytes, native parse and pinned grammar. The binding identifies the enclosing production and records whether the parent offers one local candidate, several, or none. It preserves uncertainty where hidden rules and aliases leave the precise reduction unresolved. Whitespace gaps, partial tokens and unsupported bindings receive explicit refusals.

```sh
printf 'def price(total):\n    return "def"\n' > price.py
python -m "$grammar" inspect python price.py 0
python -m "$grammar" bind-source python price.py 0 3 > price-introducer.json
python -m "$grammar" replay-source python price.py price-introducer.json
```

## TypeScript declarations and source spans

TypeScript has a language-specific void for every Unicode scalar. The nine ordered scalar slots of `interface` close into one spelling. Its declaration introducer has the grammar address `typescript/rules/interface_declaration/members/0`. In a template literal, the same spelling binds to a text fragment. Swapping the two grammar sites is refused. This inventory uses the upstream TypeScript grammar for `.ts` source. TSX has a separate upstream grammar.

The two occurrences of `Uint8Array` below also have different readings. The first is a type identifier inside an annotation. The second occupies the constructor field of a `new_expression`. Both retain their physical spans. The exact reductions through the grammar’s hidden type and expression rules remain unresolved.

```sh
printf '%s\n' 'const bytes: Uint8Array = new Uint8Array();' > bytes.ts
python -m "$grammar" lookup typescript --literal interface
python -m "$grammar" bind-source typescript bytes.ts 13 23 > type-use.json
python -m "$grammar" bind-source typescript bytes.ts 30 40 > constructor-use.json
python -m "$grammar" replay-source typescript bytes.ts type-use.json
```

## Before the first keystroke

Each language void offers a lazy, addressable slot for every Unicode scalar (1,112,064 per language). Each slot retains both its language/scalar identity and UCNS’s unit-radius placement about SPACE. An empty page has zero entered occurrences. A nonempty page retains the ordered physical scalars and the actual language-specific slots selected by the keystrokes. In `an a` the third input is an explicit U+0020, and the fourth starts at the next word site. Both occurrences of `a` remain recoverable.

```sh
python -m "$grammar" glyph rust a
python -m "$grammar" glyph python --codepoint U+0000
python -m "$grammar" page python 'an a'
```

## Rebuild and replay the inventories

```sh
cache="$PWD/grammar-cache"
python -m "$grammar.qualification" --cache-dir "$cache" --output qualification.json
python -m "$grammar" --cache-dir "$cache" --offline export inventory.jsonl.gz
python -m "$grammar.atlas" --cache-dir "$cache" --offline build grammar-gonols.zip
python -m "$grammar.atlas" --cache-dir "$cache" --offline verify grammar-gonols.zip
python -m "$grammar.atlas" recover grammar-gonols.zip --language python > recovered-python-grammar.json
```

The archive contains a complete native UCHC occurrence graph per language. Replay verifies ordinal geometry, recovers every production in declaration order and compares the recovered grammar to the pinned source. The JSON Lines index supports inexpensive queries. Its addresses locate the corresponding functional occurrences in the archive.

The fifteen additional source-span probes include prefix and postfix C increment, a multibyte Python name and a case-insensitive Fortran keyword. The fixed contextual witnesses use the same bytes in different roles. In Python, `//` binds two operands for floor division. In Fortran it binds concatenation operands. C, C++, Java, Rust and TypeScript use it to open a line comment. Ruby’s empty regexp contains two ordered slash delimiters. Each language also has a quoted-text contrast. The qualifier challenges the source, grammar entry, operand order, language and geometry. The workflow rebuilds its receipts and archives the native graphs. Checked-in receipts bind the result to the exact inputs. [Complete atlas replay](evidence/eight-language/atlas-replay.json) · [Context qualification](evidence/eight-language/qualification.json) · [Source spans](evidence/eight-language/source-bindings.json) [Qualification workflow](../../../.github/workflows/uchc-grammar-inventory.yml)

**hmmm** — Coverage is measured against the pinned grammar files. Language-standard conformance, every external scanner state, type checking and runtime meaning across all contexts remain open. The earlier four-language executable comparisons qualify their own scorer profiles. Adding another language requires a source pin, coverage and replay of its grammar, plus witnesses for its context-dependent readings.
