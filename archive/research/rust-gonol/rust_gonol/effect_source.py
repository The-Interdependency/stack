# ratios: loc_comments=53:6 imports_exports=2:6 calls_definitions=24:6
"""Shared source boundaries for the binary take/put/diff instruction codecs."""

import re

from .effect_order import instruction_expression, read_expression, validate


# Each admitted name can be used without escaping in the target-independent
# expression parser. Individual readers also reserve their helper and ABI names.
NAME = r"[a-z][a-z0-9_]*"
HELPERS = frozenset(("take", "put", "diff"))
CALL_STATEMENT = re.compile(r"(?:take|put|diff)\s*\(.*\)\Z", re.DOTALL)


def require(condition, message):
    if not condition:
        raise ValueError("outside effect-order source profile: " + message)


def body_between(source, before, after):
    """Admit the complete runtime adapter, including the executed entry point."""
    require(isinstance(source, str), "expected source text")
    source = source.replace("\r\n", "\n")
    require(source.startswith(before) and source.endswith(after), "unrecognized program adapter")
    body = source[len(before):len(source) - len(after)]
    require(body.isascii() and all(c >= " " or c in "\t\n" for c in body),
            "unsupported body character")
    return body


def semicolon_statements(body):
    pieces = body.split(";")
    require(not pieces.pop().strip(), "missing statement terminator")
    return pieces


def check_name(name, reserved):
    require(re.fullmatch(NAME, name) and name not in HELPERS and name not in reserved,
            f"invalid or reserved local name {name!r}")


def read_statements(statements, assignment, reserved, *, ordered=True, declared=None,
                    ruby_calls=False):
    """Resolve immutable bindings before accepting their use by later statements."""
    ops, bindings = [], {}
    for statement in statements:
        statement = statement.strip()
        if not statement:
            continue
        match = assignment.fullmatch(statement)
        if match:
            name, expression = match.groups()
            check_name(name, reserved)
            require(name not in bindings, f"local name {name!r} assigned twice")
            require(declared is None or name in declared, f"undeclared local {name!r}")
        else:
            require(declared is None and CALL_STATEMENT.fullmatch(statement),
                    "expected a declaration or call statement")
            name, expression = None, statement
        if ruby_calls:
            require(not re.search(r"\b(?:take|put|diff)\s+\(", expression),
                    "Ruby calls require parentheses adjacent to the method name")
        ref = read_expression(expression, ops, bindings, ordered=ordered)
        if name is not None:
            bindings[name] = ref
    return validate(tuple(ops))


def indexed_expressions(model):
    """Emit each instruction once, recording references in source order."""
    names = []
    for index, op in enumerate(validate(model)):
        name = f"v{index}"
        yield name, instruction_expression(op, names)
        names.append(name)
# ratios: loc_comments=53:6 imports_exports=2:6 calls_definitions=24:6
