# ratios: loc_comments=104:13 imports_exports=2:5 calls_definitions=49:7
"""Read and emit the pinned scorer's ordered JSON report.

A field retains its label, operation and bound source variable. Rust's JSON
map is sorted internally. Its serializer table, rather than macro argument
order, determines the order observed by the caller.
"""
import ast
import re


# The status feeds the process exit map, so it must retain the status enum.
# The trace and failure arrays have different nested object schemas.
_VALUE_OPERANDS = {
    "status": {"status"},
    "reason": {"reason", "status"},
    "discovery_trace": {"trace"},
    "discovery_survivors": {"candidates", "remaining", "hypotheses"},
    "validation_survivors": {"candidates", "remaining", "hypotheses"},
    "validation_failures": {"failures"},
    "repeat_invariant": {"repeat_invariant"},
}
_LENGTH_FIELDS = {
    "discovery_observations", "discovery_contexts", "discovery_signatures", "validation_contexts",
}
_FIELDS = _VALUE_OPERANDS.keys() | _LENGTH_FIELDS
# The Rust algorithm consumes the validated cases vector; the borrowed input
# rows still retain exactly one element per Python case. Other names agree.
_LENGTH_OPERANDS = {
    "all_discovery", "discovery", "validation", "signatures", "hypotheses",
    "candidates", "remaining", "outcomes", "cases", "unique", "trace", "failures",
}
_SPACE = r"[ \t\r\n]*"
_KEY = re.compile(r'"([a-z_]+)"')
_MEMBER = re.compile(
    _KEY.pattern + _SPACE + ":" + _SPACE + "([a-z_]+)"
    + "(" + _SPACE + r"\." + _SPACE + "len" + _SPACE + r"\(" + _SPACE + r"\))?"
)


def _field_set(keys, language):
    if len(keys) != len(_FIELDS) or set(keys) != _FIELDS:
        # Retain the established fixed interface/refusal for missing, unknown
        # or duplicated keys in either source language.
        raise ValueError(f"outside scorer program profile: {language} source differs outside admitted slots")


def validate(rows, *, language="report"):
    if type(rows) is not tuple or not all(
        type(row) is tuple and len(row) == 3 and all(type(item) is str for item in row) for row in rows
    ):
        raise ValueError("invalid ordered report fields")
    _field_set([row[0] for row in rows], language)
    for key, operation, operand in rows:
        expected_operation = "length" if key in _LENGTH_FIELDS else "value"
        operands = _LENGTH_OPERANDS if key in _LENGTH_FIELDS else _VALUE_OPERANDS[key]
        if operation != expected_operation or operand not in operands:
            raise ValueError(f"unsupported report expression for {key!r}: {operation} {operand}")
    return rows


def read_python(node):
    if not isinstance(node, ast.Dict):
        raise ValueError("expected a returned report dictionary")
    rows = []
    for key, expr in zip(node.keys, node.values, strict=True):
        if not isinstance(key, ast.Constant) or type(key.value) is not str:
            raise ValueError("report field names must be string literals")
        operation = "value"
        if isinstance(expr, ast.Call):
            if (not isinstance(expr.func, ast.Name) or expr.func.id != "len"
                    or len(expr.args) != 1 or expr.keywords):
                raise ValueError("only len(collection) calls are admitted in report fields")
            operation, expr = "length", expr.args[0]
        if not isinstance(expr, ast.Name):
            raise ValueError("report operands must be declared bindings")
        rows.append((key.value, operation, expr.id))
    return validate(tuple(rows), language="Python")


def read_rust(body, order):
    members = body.strip(" \t\r\n").removesuffix(",").split(",")
    values = []
    for member in members:
        match = _MEMBER.fullmatch(member.strip(" \t\r\n"))
        if not match:
            raise ValueError("unsupported Rust report expression")
        key, name, length = match.groups()
        if length and name == "cases":
            raise ValueError("Rust cases binding was consumed before report construction")
        operand = "cases" if length and name == "rows" else name
        values.append((key, "length" if length else "value", operand))
    validate(tuple(values), language="Rust")
    ordered = []
    for item in order.split(","):
        match = _KEY.fullmatch(item.strip(" \t\r\n"))
        if not match:
            raise ValueError("unsupported Rust report serializer key")
        ordered.append(match[1])
    _field_set(ordered, "Rust")
    by_key = {row[0]: row for row in values}
    return tuple(by_key[key] for key in ordered)


def emit_python(rows):
    keys, values = [], []
    for key, operation, operand in validate(rows):
        value = ast.Name(operand, ast.Load())
        if operation == "length":
            value = ast.Call(ast.Name("len", ast.Load()), [value], [])
        keys.append(ast.Constant(key))
        values.append(value)
    return ast.Dict(keys, values)


def _lines(items, widths, indent):
    # Keep the source layout of previously issued programs. Group widths only
    # select line breaks and never impose order on the field names.
    groups = []
    start = 0
    for width in widths:
        groups.append(", ".join(items[start:start + width]))
        start += width
    return (",\n" + indent).join(groups)


def emit_rust(rows):
    members, keys = [], []
    for key, operation, operand in validate(rows):
        value = operand
        if operation == "length":
            value = ("rows" if operand == "cases" else operand) + ".len()"
        keys.append(f'"{key}"')
        members.append(f'"{key}": {value}')
    return _lines(members, (3, 2, 2, 2, 2), "        "), _lines(keys, (5, 4, 2), "    ")
# ratios: loc_comments=104:13 imports_exports=2:5 calls_definitions=49:7
