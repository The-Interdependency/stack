# ratios: loc_comments=199:18 imports_exports=4:2 calls_definitions=104:14
# === CONTRACTS ===
# id: java_ordered_byte_stream
#   given: a whole Java SE 21 byte-stream program using the admitted operations
#   then: the source yields its ordered operations, and regenerated Java agrees on successful binary stdin/stdout
# === END CONTRACTS ===
"""Read and write complete Java source for the ordered binary stream profile.

read(java_source) exposes the operations in source order. write(operations)
emits a Java 21 program runnable via java AnyName.java.
"""
from graphlib import CycleError, TopologicalSorter
import re

from .bindings import _EXCLUDED
from .translation import require_units, translate


_TOKEN = re.compile(
    r"[ \t\n\f]+|//[^\n]*|/\*.*?\*/|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|"
    r"\+\+|<=|>=|==|&&|[{}()\[\];,.=<+&-]", re.DOTALL,
)
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
_RESERVED = _EXCLUDED | {"String", "System", "java"}
_CASES = {
    "lower": (65, 90, "+"),
    "upper": (97, 122, "-"),
}


def _require(condition, reason):
    if not condition:
        raise ValueError("outside Java byte-stream profile: " + reason)


def _tokens(source):
    _require(isinstance(source, str), "expected Java source text")
    _require(not any(0xd800 <= ord(ch) <= 0xdfff for ch in source), "invalid UTF-8 scalar")
    units = require_units(translate(source))
    # The Java physical forge records an OpenJDK/JLS eligibility difference
    # after an escaped isolated surrogate. Keep that case outside execution.
    _require(not any(0xd800 <= unit <= 0xdfff and source[start] == "\\"
                     for unit, start, _ in units), "escaped surrogate code unit")
    logical = "".join(chr(unit) for unit, _, _ in units)
    index = 0
    while index < len(logical):
        match = _TOKEN.match(logical, index)
        _require(match is not None, f"unrecognized token at physical scalar {units[index][1]}")
        token = match[0]
        index = match.end()
        if not token.isspace() and not token.startswith(("//", "/*")):
            yield token


class _Reader:
    def __init__(self, source):
        self.tokens = iter(_tokens(source))
        self.current = next(self.tokens, None)

    def take(self, expected):
        _require(self.current == expected, f"expected {expected!r}, found {self.current!r}")
        self.current = next(self.tokens, None)

    def expect(self, sequence):
        for token in sequence.split():
            self.take(token)

    def name(self, active=()):
        token = self.current
        _require(token and _IDENTIFIER.fullmatch(token)
                 and token not in _RESERVED and token not in active,
                 f"invalid or shadowed binding {token!r}")
        self.take(token)
        return token

    def byte(self):
        token = self.current
        _require(token and re.fullmatch(r"0|[1-9][0-9]{0,2}", token) and int(token) <= 255,
                 "expected a decimal byte in 0..255")
        self.take(token)
        return int(token)

    def operation(self, buffer, active):
        self.expect("for ( int")
        index = self.name((*active, buffer))
        self.expect(f"= 0 ; {index} < {buffer} . length ; {index} ++ ) {{ int")
        value = self.name((*active, buffer, index))
        self.expect(f"= {buffer} [ {index} ] & 255 ; if ( {value}")
        target = f") {{ {buffer} [ {index} ] = ( byte )"
        if self.current == "==":
            self.take("==")
            old = self.byte()
            self.expect(target)
            operation = ("replace", old, self.byte())
        else:
            self.take(">=")
            low = self.byte()
            self.expect(f"&& {value} <=")
            high = self.byte()
            self.expect(target + f" ( {value}")
            sign = self.current
            case = next((op for op, spec in _CASES.items() if spec == (low, high, sign)), None)
            _require(case is not None, "expected an ASCII case conversion range and direction")
            self.take(sign)
            self.expect("32 )")
            operation = (case,)
        self.expect("; } }")
        return operation

    def method(self):
        visibility = self.current
        if visibility in ("public", "private"):
            self.take(visibility)
        self.expect("static void")
        name = self.name()
        self.take("(")
        if name == "main":
            _require(visibility == "public", "expected public entry point")
            self.expect("String [ ]")
            argument = self.name()
            self.expect(") throws java . io . IOException { byte [ ]")
            buffer = self.name((argument,))
            self.expect("= System . in . readAllBytes ( ) ;")
            actions = self.actions(buffer, (argument,), "System")
            self.expect(f"System . out . write ( {buffer} ) ; System . out . flush ( ) ;")
        else:
            self.expect("byte [ ]")
            buffer = self.name()
            self.expect(") {")
            actions = self.actions(buffer, (), "}")
        self.take("}")
        return name, actions

    def actions(self, buffer, active, terminator):
        actions = []
        while self.current != terminator:
            if self.current == "for":
                actions.append(self.operation(buffer, active))
            else:
                callee = self.name()
                self.expect(f"( {buffer}")
                _require(self.current != ",", "indexed or multi-argument helper call requires a call-frame model")
                self.expect(") ;")
                actions.append(("call", callee))
        return tuple(actions)


def _inline_helpers(methods, limit):
    dependencies = {name: tuple(dict.fromkeys(op[1] for op in body if op[0] == "call"))
                    for name, body in methods.items()}
    for callees in dependencies.values():
        for callee in callees:
            _require(callee in methods and callee != "main", f"unresolved byte-array helper {callee!r}")
    try:
        order = tuple(TopologicalSorter(dependencies).static_order())
    except CycleError as exc:
        raise ValueError("outside Java byte-stream profile: recursive helper requires call-frame semantics") from exc

    # Retain shared fragments until the output size is known. Remove empty
    # branches and collapse unary chains once, even if many calls reuse them.
    fragments, sizes = {}, {}
    for name in order:
        parts = []
        size = 0
        for op in methods[name]:
            if op[0] == "call":
                callee = op[1]
                if sizes[callee]:
                    parts.append(fragments[callee])
                    size += sizes[callee]
            else:
                parts.append(op)
                size += 1
        fragments[name] = parts[0] if len(parts) == 1 else parts
        sizes[name] = min(size, limit + 1)
    _require(sizes["main"] <= limit, f"helper expansion exceeds {limit} operations")
    pending = [fragments["main"]]
    operations = []
    while pending:
        fragment = pending.pop()
        if isinstance(fragment, tuple):
            operations.append(fragment)
        else:
            pending.extend(reversed(fragment))
    return tuple(operations)


def read(source, *, max_expanded_operations=65536):
    """Read ordered mutations, resolving acyclic calls on the same byte array.

    max_expanded_operations bounds helper inlining. Files containing only main
    retain the original unrestricted linear path.
    """
    _require(type(max_expanded_operations) is int and max_expanded_operations >= 0,
             "expected a nonnegative helper expansion limit")
    reader = _Reader(source)
    if reader.current == "final":
        reader.take("final")
    reader.take("class")
    reader.name()
    reader.take("{")
    methods = {}
    while reader.current != "}":
        name, actions = reader.method()
        _require(name not in methods, f"duplicate method {name!r}")
        methods[name] = actions
    reader.take("}")
    _require(reader.current is None, "trailing compilation-unit contents")
    _require("main" in methods, "missing main entry point")
    if len(methods) == 1 and all(op[0] != "call" for op in methods["main"]):
        return methods["main"]
    return _inline_helpers(methods, max_expanded_operations)


def write(operations):
    """Emit Java source with no dependencies outside java.base."""
    _require(isinstance(operations, tuple), "expected an ordered operation tuple")
    lines = [
        "class ByteFilter {",
        "    public static void main(String[] args) throws java.io.IOException {",
        "        byte[] data = System.in.readAllBytes();",
    ]
    for op in operations:
        if op in (("lower",), ("upper",)):
            low, high, sign = _CASES[op[0]]
            condition = f"value >= {low} && value <= {high}"
            result = f"(value {sign} 32)"
        else:
            _require(isinstance(op, tuple) and len(op) == 3 and op[0] == "replace"
                     and all(type(n) is int and 0 <= n <= 255 for n in op[1:]),
                     "expected case conversion or single-byte substitution")
            condition = f"value == {op[1]}"
            result = str(op[2])
        lines.extend([
            "        for (int i = 0; i < data.length; i++) {",
            "            int value = data[i] & 255;",
            f"            if ({condition}) {{",
            f"                data[i] = (byte) {result};",
            "            }",
            "        }",
        ])
    lines.extend(["        System.out.write(data);", "        System.out.flush();", "    }", "}"])
    return "\n".join(lines) + "\n"
# ratios: loc_comments=199:18 imports_exports=4:2 calls_definitions=104:14
