# ratios: loc_comments=77:64 imports_exports=4:7 calls_definitions=56:12
"""Shared typed construction for one by-value flat record and scalar solve result.

Close a validated RecordProgram with semantic_receipt, then use recover_semantic
to recover the declarations, ordered parameters and result expression from its
UCHC graph before rendering a language module. `int` means uint64 throughout.
"""
from dataclasses import dataclass
import keyword
import re

from .ordered_ir import MAX_INTEGER, close_tree, name_ok, recover_tree, tree_bytes


PROFILE = "uchc.native-value-record/1"
SCALARS = ("int", "bool")
_C_WORDS = frozenset("""
    alignas alignof and_eq asm atomic_cancel atomic_commit atomic_noexcept
    auto bitand bitor case catch char char8_t char16_t char32_t class
    compl concept const_cast consteval constexpr constinit co_await co_return
    co_yield decltype default delete do double dynamic_cast explicit export
    float friend goto inline long mutable namespace new noexcept not_eq nullptr
    operator or_eq private protected public register reinterpret_cast requires
    restrict short signed sizeof static_assert static_cast switch synchronized
    template this thread_local throw try typedef typeid typename union unsigned
    using virtual void volatile wchar_t xor xor_eq
""".split())


@dataclass(frozen=True)
class RecordProgram:
    record_name: str
    fields: tuple
    args: tuple
    returns: str
    expression: tuple


def _require(condition, message):
    if not condition:
        raise ValueError(f"outside fixed-record profile: {message}")


def _declarations(pairs, types):
    _require(type(pairs) is tuple and pairs, "expected nonempty declarations")
    result = {}
    for pair in pairs:
        _require(type(pair) is tuple and len(pair) == 2, "malformed declaration")
        name, typ = pair
        _require(name_ok(name) and name not in _C_WORDS and "__" not in name
                 and name != "mro" and not name.endswith("_t"), f"unsupported portable name {name!r}")
        _require(name not in result, f"duplicate declaration {name!r}")
        _require(typ in types, f"unsupported declared type {typ!r}")
        result[name] = typ
    return result


def _result_type(expr, args, record_name, fields):
    _require(type(expr) is tuple and expr, "expected typed expression")
    match expr:
        case ("literal", value):
            if type(value) is bool:
                return "bool"
            _require(type(value) is int and 0 <= value <= MAX_INTEGER, "expected uint64 literal")
            return "int"
        case ("var", str(arg)):
            _require(args.get(arg) in SCALARS, f"expected scalar parameter {arg!r}")
            return args[arg]
        case ("field", str(arg), str(field)):
            _require(args.get(arg) == record_name, f"expected record parameter {arg!r}")
            _require(field in fields, f"unknown field {field!r}")
            return fields[field]
        case ("not", inner):
            _require(_result_type(inner, args, record_name, fields) == "bool", "not requires bool")
            return "bool"
        case (tag, op, left, right):
            left_type = _result_type(left, args, record_name, fields)
            right_type = _result_type(right, args, record_name, fields)
            _require(left_type == right_type, "mixed operand types")
            if tag == "bool":
                _require(op in ("and", "or") and left_type == "bool", "invalid boolean operation")
            else:
                _require(tag == "cmp" and (op in ("==", "!=") or
                         (op in ("<", "<=", ">", ">=") and left_type == "int")),
                         "invalid comparison")
            return "bool"
        case _:
            raise ValueError(f"outside fixed-record profile: unsupported expression {expr[0]!r}")


def validate(program):
    """Check declarations, field bindings and scalar expression semantics."""
    _require(isinstance(program, RecordProgram), "expected RecordProgram")
    name = program.record_name
    _require(isinstance(name, str) and re.fullmatch(r"[A-Z][a-z][A-Za-z0-9]*", name)
             and not keyword.iskeyword(name) and name != "Self", "invalid portable record type")
    fields = _declarations(program.fields, SCALARS)
    args = _declarations(program.args, (*SCALARS, name))
    _require(name in args.values(), "expected at least one by-value record parameter")
    _require(program.returns in SCALARS, "solve must return a scalar")
    _require(_result_type(program.expression, args, name, fields) == program.returns,
             "solve result type mismatch")
    return program


def _tree(program):
    validate(program)
    return (PROFILE, ("record", program.record_name, program.fields),
            ("function", "solve", program.args, program.returns, program.expression))


def semantic_bytes(program):
    return tree_bytes(_tree(program))


def semantic_receipt(program):
    receipt = close_tree(_tree(program), PROFILE)
    _require(semantic_bytes(recover_semantic(receipt)) == semantic_bytes(program),
             "typed recovery disagreement")
    return receipt


def recover_semantic(receipt):
    """Rebuild using the replayed graph alone, then recheck field bindings."""
    tree = recover_tree(receipt, PROFILE)
    match tree:
        case (profile, ("record", name, fields), ("function", "solve", args, returns, expression)) if profile == PROFILE:
            return validate(RecordProgram(name, fields, args, returns, expression))
        case _:
            raise ValueError("outside fixed-record profile: malformed record program")


def _expression(expr, rust):
    match expr:
        case ("literal", value):
            if type(value) is bool:
                return str(value).lower() if rust else str(value)
            return f"{value}u64" if rust else str(value)
        case ("field", arg, field):
            return f"{arg}.{field}"
        case ("var", arg):
            return arg
        case ("not", inner):
            op = "!" if rust else "not "
            return f"({op}{_expression(inner, rust)})"
        case (_, op, left, right):
            operator = {"and": "&&", "or": "||"}.get(op, op) if rust else op
            return f"({_expression(left, rust)} {operator} {_expression(right, rust)})"


def emit_python(program):
    """Emit the immutable record and typed function as an importable Python module."""
    validate(program)
    fields = "\n".join(f"    {field}: {typ}" for field, typ in program.fields)
    args = ", ".join(f"{arg}: {typ}" for arg, typ in program.args)
    return ("from dataclasses import dataclass\n\n@dataclass(frozen=True)\n"
            f"class {program.record_name}:\n{fields}\n\n"
            f"def solve({args}) -> {program.returns}:\n"
            f"    return {_expression(program.expression, rust=False)}\n")


def emit_rust(program):
    """Emit a public Rust record by value and the scalar solve function."""
    validate(program)
    types = {"int": "u64", "bool": "bool", program.record_name: program.record_name}
    fields = "\n".join(f"    pub {field}: {types[typ]}," for field, typ in program.fields)
    args = ", ".join(f"{arg}: {types[typ]}" for arg, typ in program.args)
    return (f"pub struct {program.record_name} {{\n{fields}\n}}\n\n"
            f"pub fn solve({args}) -> {types[program.returns]} {{\n"
            f"    return {_expression(program.expression, rust=True)};\n}}\n")
# ratios: loc_comments=77:64 imports_exports=4:7 calls_definitions=56:12
