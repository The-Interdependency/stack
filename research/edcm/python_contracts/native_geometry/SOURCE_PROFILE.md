# Native source grammar candidate

`construct_program(scorer, native_source_frame)` consumes a direct scalar UCNS
DiskStack. Relative ray headings supply glyph identity; exact ordinal radii
and participants are checked before source admission. Terminal matching uses
native turn patterns, never recovered source text, a host AST or a host text
tokenizer. Its own scanner operates directly on the retained native glyph turns.

The result is a native `program` containing the original source, native module
grammar and native source attachments. Each attachment identifies a source-bearing
expression, statement or body and its half-open scalar-occurrence span. Collection
scaffolding remains under those source-bound nodes; it has no independent span.
Literal content, names,
operator relations and bodies remain native frames. Explicit string escapes
construct their declared native control glyphs. Source mutation requires new
grammar; no scorer-specific function body is selected by a source name or hash.

The executable reference is the complete 6,429-scalar pinned rule scorer. Its
admission produced 11 module statements and 735 source attachments. With source
readout disabled, the six existing scorer mutations all changed native grammar.
These are admission observations; runtime behavior is checked separately.

Supported syntax: ASCII identifiers, decimal integers, plain/triple strings,
bounded string escapes and formatted strings; parenthesized expressions,
attributes, subscriptions, calls and distinct keyword arguments; lists, tuples and
dictionaries; list/dictionary/generator comprehensions with multiple generators
and filters; comparison chains, membership, Boolean operators, selected integer
operators and conditional expressions; assignment and tuple destructuring;
function definitions with distinct parameters, if/elif/else, for,
try/except/else/finally, function-scoped return, raise,
pass and the simple import forms used by the scorer. Physical LF lines, space
indentation, comments and implicit bracket continuations retain their original
source positions. Starred expansion is limited to explicit lists, tuple displays
and positional call arguments. An unparenthesized generator is the sole call
argument. A try-else requires a handler and bare except must be the last handler.
Bare handlers have a dedicated native marker, distinct from an explicit handler
expression such as `None`; runtime type validation applies to every explicit
handler expression.
Capability admission belongs to the native runtime.

Generator expressions are admitted only as the sole immediate argument of a
named `any`, `all`, `tuple`, `list` or `set` call. Stored/returned generators and
nested function declarations and bare raise are refused. Binding `any`, `all`, `tuple`, `list`
or `set` through assignment, parameters, functions, loop/comprehension targets,
handler aliases or imports is refused before execution. The runtime also
validates the resolved generator consumer capability.
The outermost iterable is evaluated in the enclosing scope and retained before
the comprehension's target bindings are installed. Every target is local to the
comprehension, including targets assigned by later generator clauses.

Explicit refusals include classes, lambdas, while/async/with/yield, source
floats, raw/bytes literals, unadmitted escapes, conversion/specifier fstrings,
slices, TAB outside strings, NUL/CR source, the special `__debug__` name,
explicit backslash line continuations, annotations,
decorators, semicolon statements and one-line compound suites. Unsupported
syntax is refused even inside an unreachable body. The profile does not claim
unrestricted Python compatibility.

Source string escapes are exactly `\n`, `\r`, `\t`, `\\`, `\'` and `\"`.
Unicode hexadecimal escapes and literal surrogate glyphs are outside this
source profile; JSON adapter string support is a separate runtime boundary.

`native_values.py` supplies literal construction. `native_program.py` owns
execution, state transitions and source-to-grammar validation before effects.
This source module does not execute the scorer or perform its decision rule.

The v3 operational profile is configurable. Its qualified default keeps 65,536
source scalars separate from native value capacities: 4,096 collection children,
16,384 string/byte occurrences and 134,217,728 cumulative ordinal ray units per
typed-value constructor instance. Source literal construction and runtime source
revalidation use the same supplied value limits. Larger deliberately configured
budgets preserve larger native value admission; they produce a different profile
and do not enlarge the source grammar limit. Runtime heap limits, terminal
availability refusal and exact defaults are documented in `README.md` and
`substrate.PROFILE`. No capacity limit truncates source or values.

The v4 values/reducer profile retains this source grammar. Byte operations use
the retained byte carrier; slices still refuse at source admission. Source
exception arguments remain live native references, and their readout has a
separate configurable `value_observation_depth` capacity of 256 by default.
Exact-type source-error conversion excludes evaluator unavailability, including
subclasses of otherwise admitted language error types.
