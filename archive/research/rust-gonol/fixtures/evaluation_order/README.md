# Native evaluation order

The eight grammar-inventory languages run the same fifteen fixed probes on two inputs. The oracle compares an ordered effect trace **and** a returned integer. The two operands of a call may produce the same return value when evaluated in either order. Each marker writes a single character before returning its argument. For example, `RL:27` means the right operand ran first and the arguments still occupied the left and right slots of `pair(2, 7)`.

| Source rule for these operations | Function arguments | Arithmetic operand calls | Indexed assignment | Built-in Boolean AND / OR |
| --- | --- | --- | --- | --- |
| Python, Rust | Left then right | Left to right | Value then index | Skip the unnecessary right operand |
| Java, TypeScript (ECMAScript), Ruby with built-in integers and arrays | Left then right | Left to right | Index then value | Skip the unnecessary right operand |
| C17 | Either order | No fixed order | Either order | Skip the unnecessary right operand |
| C++23 with built-in operations | Either order, parameter initializations indeterminately sequenced | No fixed order | Value then index | Skip the unnecessary right operand |
| Fortran 2018 | No left-to-right requirement | No fixed order | No fixed order | An unnecessary operand may be evaluated or omitted |

Grouping is tested separately. `a + b * c` and `(a + b) * c` return 30 and 36 for `(2, 7, 4)`, even when both produce the same `ABC` trace. The subtraction probes isolate associativity at the same precedence. On those inputs, `a - b - c` returns −9 and `a - (b - c)` returns −1. Argument positions remain fixed across languages. Fortran's probes keep inputs immutable and emit markers from functions called in ordinary assignments, outside an active I/O statement. In C and C++, only the called function bodies perform marker I/O. The fixtures have no unsequenced modifications to a scalar object.

The `sequenced` probe evaluates each argument into a separate temporary in the required order. The `value_first` probe evaluates the assignment value before its index. The `guarded` probe calls the right operand inside an explicit conditional; one input takes the branch and one skips it. The `swapped` and `eager` controls preserve the integer answer and must fail the left-first and skip-effect requirements, respectively. These are hand-written native reference behaviors for testing a translator.

From the repository root, run with Python 3, GCC, G++, GNU Fortran, a Java 21 JDK, Ruby, rustc, tsc and Node on PATH.

```sh
python3 research/rust-gonol/qualify_evaluation_order.py --output /tmp/evaluation-order.json
```

Use `--language` repeatedly to select a subset. The default requires all eight. The qualifier checks each observed trace against the language-specific permitted set. A different permitted compiler choice can produce a different receipt.

The [recorded run](../../evidence/evaluation-order.json) contains 360 observations in 12 runtime/compiler configurations. GCC and G++ evaluated the right call argument first. GNU Fortran executed the unnecessary right operand of both logical expressions at `-O0` and skipped it at `-O2`. Java, TypeScript and Ruby evaluated the array index before the value. Python, Rust and C++ did the reverse. Explicit value-first assignment yielded the same `VI` trace on every target.

## Language references

- Python 3.12, expressions, §§6.11 and 6.16–17. [Evaluation order](https://docs.python.org/3.12/reference/expressions.html#evaluation-order)
- Rust Reference, operand order, lazy Boolean operators and the value-first rule for assignment. [Expressions](https://doc.rust-lang.org/reference/expressions.html#evaluation-order-of-operands) · [Operators](https://doc.rust-lang.org/reference/expressions/operator-expr.html#assignment-expressions)
- Java SE 21, JLS §§15.7.1–4, 15.23–24 and 15.26.1. [Expressions](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html)
- TypeScript's removable types and ECMAScript's ArgumentListEvaluation, binary expression evaluation, assignment and short-circuit expressions. [TypeScript](https://www.typescriptlang.org/docs/handbook/2/basic-types.html#erased-types) · [ECMA-262](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html)
- Ruby evaluation and precedence, logical operators and indexed assignment as a method call. [WG23 Ruby annex draft, §Ruby.25](https://www.open-std.org/jtc1/sc22/wg23/docs/ISO-IECJTC1-SC22-WG23_N0308-proposed-ruby-annex-jim-johnson-2011-03-11.pdf#page=10) · [Ruby operators](https://docs.ruby-lang.org/en/3.3/syntax/operators_rdoc.html) · [Ruby assignment](https://docs.ruby-lang.org/en/3.3/syntax/assignment_rdoc.html)
- C, §6.5, §6.5.2.2p10, §§6.5.13–14 and §6.5.16p3. [WG14 N2310, revision against C17](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n2310.pdf)
- C++23 working draft N4950, execution order, calls, assignment, built-in logical AND and OR. [Execution](https://timsong-cpp.github.io/cppwp/n4950/intro.execution) · [Calls](https://timsong-cpp.github.io/cppwp/n4950/expr.call) · [Assignment](https://timsong-cpp.github.io/cppwp/n4950/expr.ass) · [AND](https://timsong-cpp.github.io/cppwp/n4950/expr.log.and) · [OR](https://timsong-cpp.github.io/cppwp/n4950/expr.log.or)
- Fortran 2018 interpretation document, §§10.1.4–7 and 10.2.1.3, including restrictions on functions in expressions and operand elision. [J3/18-007r1](https://j3-fortran.org/doc/year/18/18-007r1.pdf) · [GNU Fortran logical evaluation](https://gcc.gnu.org/onlinedocs/gfortran/Evaluation-of-logical-expressions.html)

## hmmm

The witness covers small integers, in-bounds indexing, eager positional calls and Boolean operators on fixed sources. Overloaded operators, overloaded indexing, failure order during exceptional evaluation and concurrent effects need independent probes.
