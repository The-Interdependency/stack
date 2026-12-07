# ratios: loc_comments=126:13 imports_exports=3:2 calls_definitions=65:11
# === CONTRACTS ===
# id: java_ordered_byte_stream
#   given: a whole Java SE 21 byte-stream program using the admitted operations
#   then: the source yields its ordered operations, and regenerated Java agrees on successful binary stdin/stdout
# === END CONTRACTS ===
"""Read and write complete Java source for the ordered binary stream profile.

read(java_source) exposes the operations in source order. write(operations)
emits a Java 21 program runnable via java AnyName.java.
"""
import re

from .bindings import _EXCLUDED
from .translation import require_units, translate


_TOKEN = re.compile(
    r"[ \t\n\f]+|//[^\n]*|/\*.*?\*/|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|"
    r"\+\+|<=|>=|==|&&|[{}()\[\];.=<+&-]", re.DOTALL,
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

    def operation(self, buffer, argument):
        self.expect("for ( int")
        index = self.name((argument, buffer))
        self.expect(f"= 0 ; {index} < {buffer} . length ; {index} ++ ) {{ int")
        value = self.name((argument, buffer, index))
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


def read(source):
    """Read stdin, apply zero or more ordered whole-buffer loops, and write stdout."""
    reader = _Reader(source)
    if reader.current == "final":
        reader.take("final")
    reader.take("class")
    reader.name()
    reader.expect("{ public static void main ( String [ ]")
    argument = reader.name()
    reader.expect(") throws java . io . IOException { byte [ ]")
    buffer = reader.name((argument,))
    reader.expect("= System . in . readAllBytes ( ) ;")
    operations = []
    while reader.current == "for":
        operations.append(reader.operation(buffer, argument))
    reader.expect(f"System . out . write ( {buffer} ) ;")
    reader.expect("System . out . flush ( ) ; } }")
    _require(reader.current is None, "trailing compilation-unit contents")
    return tuple(operations)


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
# ratios: loc_comments=126:13 imports_exports=3:2 calls_definitions=65:11
