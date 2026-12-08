# ratios: loc_comments=43:129 imports_exports=3:2 calls_definitions=99:15
"""Admit and emit one C17 by-value record predicate or scalar projection."""
import re

from rust_gonol.native_record import RecordProgram, validate

from .translation import project, require_phase2, segments


_HEADERS = frozenset({"stdint.h", "stdbool.h"})
_INCLUDE = re.compile(r"[ \t\n]*#[ \t]*include[ \t]*<(stdint\.h|stdbool\.h)>[ \t]*\n")
_LEXEME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|[0-9][A-Za-z_0-9]*|"
                     r"&&|\|\||<=|>=|==|!=|[^\s]", re.ASCII)
_TYPES = {"uint64_t": "int", "bool": "bool"}
_C_TYPES = {value: key for key, value in _TYPES.items()}
_RESERVED = frozenset("""
    auto break case char const continue default do double else enum extern float
    for goto if inline int long register restrict return short signed sizeof
    static struct switch typedef union unsigned void volatile while bool true
    false uint64_t
""".split())
_PRECEDENCE = {"||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, ">": 4, "<=": 4, ">=": 4}


def _refuse(detail):
    raise ValueError(f"outside C17 value-record profile: {detail}")


def _tokens(data):
    if not isinstance(data, bytes):
        _refuse("expected C source bytes")
    text = data.decode("utf-8")
    spans, diagnostics = segments(text)
    require_phase2({"diagnostics": diagnostics})
    logical, _ = project(text, spans)
    headers = set()
    at = 0
    while match := _INCLUDE.match(logical, at):
        if match[1] in headers:
            _refuse("duplicate standard include")
        headers.add(match[1])
        at = match.end()
    if headers != _HEADERS:
        _refuse("expected stdbool.h and stdint.h followed by the record")
    return _LEXEME.findall(logical[at:])


def _check_names(program):
    # Restrict the tag spelling to avoid macro names from the admitted headers.
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", program.record_name):
        _refuse("record tag must be uppercase-leading alphanumeric")
    for name, _ in (*program.fields, *program.args):
        if name in _RESERVED:
            _refuse(f"reserved field or parameter name {name!r}")


class _Reader:
    def __init__(self, data):
        self.tokens = _tokens(data)
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, expected):
        if self.peek() != expected:
            _refuse(f"expected {expected!r} at token {self.pos}, got {self.peek()!r}")
        self.pos += 1

    def name(self):
        name = self.peek() or ""
        if not re.fullmatch(r"[A-Za-z][A-Za-z_0-9]*", name) or name in _RESERVED:
            _refuse(f"expected admitted identifier at token {self.pos}, got {name!r}")
        self.take(name)
        return name

    def scalar(self):
        token = self.peek()
        if token not in _TYPES:
            _refuse(f"expected uint64_t or bool at token {self.pos}")
        self.take(token)
        return _TYPES[token]

    def primary(self):
        token = self.peek()
        if token == "!":
            self.take("!")
            return ("not", self.primary())
        if token == "(":
            self.take("(")
            expr = self.expression()
            self.take(")")
            return expr
        if token in ("true", "false"):
            self.take(token)
            return ("literal", token == "true")
        if token == "UINT64_C":
            self.take("UINT64_C")
            self.take("(")
            decimal = self.peek() or ""
            if not re.fullmatch(r"0|[1-9][0-9]{0,19}", decimal):
                _refuse("expected decimal uint64 constant")
            self.take(decimal)
            self.take(")")
            return ("literal", int(decimal))
        name = self.name()
        if self.peek() == ".":
            self.take(".")
            return ("field", name, self.name())
        return ("var", name)

    def expression(self, floor=1):
        left = self.primary()
        while (precedence := _PRECEDENCE.get(self.peek(), 0)) >= floor:
            op = self.peek()
            self.take(op)
            right = self.expression(precedence + 1)
            if op in ("&&", "||"):
                left = ("bool", "and" if op == "&&" else "or", left, right)
            else:
                left = ("cmp", op, left, right)
        return left

    def program(self):
        self.take("struct")
        record = self.name()
        self.take("{")
        fields = []
        while self.peek() != "}":
            typ = self.scalar()
            fields.append((self.name(), typ))
            self.take(";")
        self.take("}")
        self.take(";")
        returns = self.scalar()
        self.take("solve")
        self.take("(")
        args = []
        while True:
            if self.peek() == "struct":
                self.take("struct")
                self.take(record)
                typ = record
            else:
                typ = self.scalar()
            args.append((self.name(), typ))
            if self.peek() != ",":
                break
            self.take(",")
        self.take(")")
        self.take("{")
        self.take("return")
        expression = self.expression()
        self.take(";")
        self.take("}")
        if self.peek() is not None:
            _refuse("trailing source")
        program = RecordProgram(record, tuple(fields), tuple(args), returns, expression)
        _check_names(program)
        return validate(program)


def parse_c(data: bytes) -> RecordProgram:
    """Read the entire C translation unit, including declared field order and types."""
    return _Reader(data).program()


def _render(expr):
    tag, *args = expr
    if tag == "field":
        return f"{args[0]}.{args[1]}"
    if tag == "var":
        return args[0]
    if tag == "literal":
        value = args[0]
        if type(value) is bool:
            return "true" if value else "false"
        return f"UINT64_C({value})"
    if tag == "not":
        return f"(!{_render(args[0])})"
    op, left, right = args
    if tag == "bool":
        op = {"and": "&&", "or": "||"}[op]
    return f"({_render(left)} {op} {_render(right)})"


def emit_c(program: RecordProgram) -> bytes:
    """Render the checked value program using C17 standard exact-width types."""
    validate(program)
    _check_names(program)
    record = f"struct {program.record_name}"
    lines = ["#include <stdbool.h>", "#include <stdint.h>", "", f"{record} {{"]
    lines.extend(f"    {_C_TYPES[typ]} {name};" for name, typ in program.fields)
    params = ", ".join(f"{record if typ == program.record_name else _C_TYPES[typ]} {name}"
                       for name, typ in program.args)
    lines.extend(["};", "", f"{_C_TYPES[program.returns]} solve({params}) {{",
                  f"    return {_render(program.expression)};", "}", ""])
    return "\n".join(lines).encode("ascii")
# ratios: loc_comments=43:129 imports_exports=3:2 calls_definitions=99:15
