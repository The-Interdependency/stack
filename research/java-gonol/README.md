# Java SE 21 source and integer methods

This forge constructs UTF-8 Java files from native UCNS glyphs, retains Java's UTF-16 translation and can close a small integer method as an ordinal UCHC graph. The source, translated input and selected method semantics are distinct views of the same occurrences. The [base record](BASE.json) identifies the geometry, ordinal constructor and Termux corpus.

## Construct and replay

From Stack's root, with the pinned UCNS checkout beside it:

```sh
python -m pip install --no-deps ../ucns
python -m pip install --no-deps --require-hashes -r integration/uchc/construction-requirements.txt
export PYTHONPATH="$PWD/research/java-gonol:$PWD/research/rust-gonol"
python -m java_gonol build Example.java Example.uchc.json
python -m java_gonol verify Example.uchc.json --original Example.java
python -m java_gonol recover Example.uchc.json recovered.java
```

Use `--source-id` for a portable identity (the input basename is the default). Both output commands require fresh destination paths. The physical constructor accepts any well-formed UTF-8 source. Recovering from its ordered glyph occurrences rechecks the source digest and all derived fields. `replay(record, original=...)` additionally ties the record to independent source bytes.

Each physical scalar indexes its native UCNS glyph, UTF-32BE bytes and exact bearing. Java processes Unicode escapes before recognizing comments and tokens. The translation records each resulting UTF-16 code unit with its half-open physical scalar span and maps CR, LF and CRLF to a single newline. A literal supplementary character has two logical units sharing one scalar span. Two escaped surrogate halves retain two separate source spans. An eligible malformed escape carries a diagnostic while the physical view still replays. The verified `java_gonol.translated_text(record)` API requires a successful translation. [Java SE 21 lexical structure](https://docs.oracle.com/javase/specs/jls/se21/html/jls-3.html).

## Evaluate ordered byte I/O

The Java byte-effect codec lowers nested calls in Java's evaluation order.
`take()` reads one byte from the current position of inherited stdin and
returns zero at EOF. `put(value)` writes one byte to stdout, flushes it and
returns its value. `diff(left, right)` subtracts modulo 256.
The reader checks the entire binary I/O adapter and resolves the program
body's local bindings to earlier instruction results.

```sh
printf 'ABC' | java research/java-gonol/fixtures/effect_order/Packet.java | od -An -tx1
```

The output is `41 42 ff 43`. With both `research/java-gonol` and
`research/rust-gonol` on `PYTHONPATH`, use `java_gonol.effect_order.read`
and `write` with the shared `uchc.effect-order/1` instruction sequence.

A JVM method can contain at most 65,535 bytes of instructions. If a conservative
OpenJDK 21 bytecode estimate exceeds that budget, the writer emits multiple
package-private classes in one Java file. An iterative dispatcher runs the blocks
in order. A block can consume a result stored in any earlier block. The reader
recovers the operations from executable assignments and verifies the slots,
array sizes and successor classes against the complete source. Over-budget
single-method inputs receive an explicit error. Compile with `javac File.java`
and run `java ByteProgram`, or launch the file directly with `java File.java`.
[JVM method size](https://docs.oracle.com/javase/specs/jvms/se21/html/jvms-4.html#jvms-4.7.3)

## Close a method

```java
class Example {
    static int measure() {
        int width = 2147483647;
        { int step = 1; width = width + step; }
        return width;
    }
}
```

Build with `--bindings` and inspect `int_method.return_value` for **−2147483648**. The profile accepts a single class with one static parameterless `int` method, nested blocks, initialized `int` locals, assignments, decimal integer literals, addition and a final return. `public` is optional on the class and method. Reads resolve to the declaration and most recent write, overlapping local declarations are refused, and disjoint blocks may reuse a name. Tokens carry the source spans of their translated spelling. Tokens, statements, blocks, the method and class close through the native ordinal-halving constructor. The profile restricts names to an ASCII identifier subset and refuses unsupported syntax.

## Translate binary stream programs

The Java reader and writer expose one program shape to the shared UCHC
byte-stream construction. A package-private class reads binary stdin, runs an
ordered sequence of whole-array ASCII case conversions or single-byte
substitutions, then writes the resulting bytes to stdout. The original
source and generated Java run independently on Java 21.

```sh
printf 'Hello World\n' | java research/java-gonol/fixtures/stream/Normalize.java
```

The example prints `hello-world`. In Python, call
`java_gonol.byte_stream.read(source)` to obtain the operations and
`java_gonol.byte_stream.write(operations)` to emit Java. The output declares
a package-private `ByteFilter`; `java Output.java` launches it directly.
The reader applies Java Unicode-escape translation before parsing the whole
file. The entry point reads once with `System.in.readAllBytes()`, applies
indexed unsigned-byte loops and static helper calls in statement order, then
calls `System.out.write(buffer)` and `System.out.flush()`. An admitted helper
is a `static void` method with a single `byte[]` parameter, optionally
`public` or `private`. Helpers may precede or follow their callers, mutate the
same array, and call each other repeatedly along an acyclic call graph.
Changing the order in [OrderedHelpers.java](fixtures/stream/OrderedHelpers.java)
changes the output on `ab` from `cc` to `bc`.

The reader validates every helper body and expands each reachable call in
execution order. The default limit is 65,536 expanded operations for files
with helpers. Pass `max_expanded_operations=N` to `read` to change this
allocation bound. The original helper-free path reads flat loops directly.
Equivalence covers successful finite binary I/O with sufficient runtime
resources. The graph carries byte effects only. Input-dependent recursion
and JVM call-stack failures need a frame model. With a 256 KiB Java stack,
[RecursiveFold.java](fixtures/stream/RecursiveFold.java) maps `bab` to `!a!`. One
MiB of `b` triggers `StackOverflowError` before any output.
The native checks include empty input, every byte, repeated input and
order-changing source mutations.

## Qualification

Use the Termux fork commit in `BASE.json` and a Java 21 JDK. From Stack's root with the environment above:

```sh
python -m unittest discover -s research/java-gonol/tests -v
python research/java-gonol/qualify.py /path/to/termux-app > /tmp/java-termux.json
cmp /tmp/java-termux.json research/java-gonol/evidence/termux.json
python research/java-gonol/qualify_termux_behavior.py /path/to/termux-app
```

The full-corpus receipt covers 197 files, 2,035,895 original bytes and 2,035,513 physical scalar occurrences. Its manifest digest binds the path, Git blob, source SHA-256 and construct receipt of every file in Git tree order. The separate JVM witness compiles a fixed recovered Termux class and checks a seeded behavior change. The original Termux `WcWidth` passed 340 width observations and three count checks. Changing the upper bound from `<` to `<=` gave U+00A0 zero width instead of one through both overloads. The other Termux files qualify for source replay only.

One Java compiler edge remains visible. With the physical spelling `\uD800\\u0061`, this profile preserves the isolated high surrogate followed by two literal backslashes and `u0061`, applying JLS §3.3 eligibility. OpenJDK 21.0.13.1's input reader instead produced the high surrogate, a backslash and `a`. UCHC still recovers the original source bytes.

**hmmm** — General Java name resolution, type checking, object execution, JVM bytecode and Android/JNI behavior require further profiles and independent witnesses.
