# ratios: loc_comments=60:3 imports_exports=3:2 calls_definitions=34:4
"""Admit and render C++23 by-value fixed records using the shared typed construction."""
import re

from rust_gonol.native_record import RecordProgram, validate
from rust_gonol.record_readers import RecordTokens


_HEADER = re.compile(r"[ \t\r\n]*#[ \t]*include[ \t]*<cstdint>[ \t]*\r?\n")


def _type(tokens, record_name=None):
    token = tokens.identifier()
    if token == "std":
        tokens.expect("::", "uint64_t")
        return "int"
    if token == "bool" or token == record_name:
        return token
    raise ValueError(f"outside fixed-record C++ profile: unknown type {token!r}")


def parse_cpp(source: str) -> RecordProgram:
    """Read one standard header, aggregate definition and by-value solve function."""
    header = _HEADER.match(source) if isinstance(source, str) else None
    if header is None:
        raise ValueError("outside fixed-record C++ profile: expected <cstdint> header")
    tokens = RecordTokens(source[header.end():], "ULL")
    tokens.expect("struct")
    name = tokens.identifier()
    tokens.expect("{")
    fields = []
    while not tokens.accept("}"):
        typ = _type(tokens)
        fields.append((tokens.identifier(), typ))
        tokens.expect(";")
    tokens.expect(";")
    returns = _type(tokens)
    tokens.expect("solve", "(")
    args = []
    while True:
        typ = _type(tokens, name)
        args.append((tokens.identifier(), typ))
        if not tokens.accept(","):
            break
    tokens.expect(")", "{", "return")
    expression = tokens.expression()
    tokens.expect(";", "}")
    tokens.end()
    return validate(RecordProgram(name, tuple(fields), tuple(args), returns, expression))


def _expression(expr):
    match expr:
        case ("literal", value):
            return str(value).lower() if type(value) is bool else f"{value}ULL"
        case ("var", name):
            return name
        case ("field", arg, field):
            return f"{arg}.{field}"
        case ("not", inner):
            return f"(!{_expression(inner)})"
        case (_, op, left, right):
            operator = {"and": "&&", "or": "||"}.get(op, op)
            return f"({_expression(left)} {operator} {_expression(right)})"


def emit_cpp(program: RecordProgram) -> str:
    """Emit an aggregate and ordinary function for a validated record program."""
    validate(program)
    types = {"int": "std::uint64_t", "bool": "bool", program.record_name: program.record_name}
    fields = "\n".join(f"    {types[typ]} {field};" for field, typ in program.fields)
    args = ", ".join(f"{types[typ]} {name}" for name, typ in program.args)
    return (f"#include <cstdint>\n\nstruct {program.record_name} {{\n{fields}\n}};\n\n"
            f"{types[program.returns]} solve({args}) {{\n"
            f"    return {_expression(program.expression)};\n}}\n")
# ratios: loc_comments=60:3 imports_exports=3:2 calls_definitions=34:4
