# ratios: loc_comments=92:51 imports_exports=6:7 calls_definitions=67:9
"""Whole executable readers and writers for the byte effect-order profile.

The fixed adapters define the three native I/O/arithmetic primitives. The body
is source-defined. Emitters retain the sequence of primitive operations and
separately preserve which earlier result supplies each operand.
"""
import ast
import re

from .effect_order import instruction_expression, read_expression, require, validate
from .effect_source import body_between
from .ordered_ir import name_ok


_PYTHON = """import os
import sys


def take():
    return (os.read(0, 1) or b"\\x00")[0]


def put(value):
    sys.stdout.buffer.write(bytes((value,)))
    sys.stdout.buffer.flush()
    return value


def diff(left, right):
    return (left - right) % 256
"""

_RUST = """#![allow(dead_code)]
use std::io::{self, Read, Write};

fn take() -> u8 {
    static INPUT: std::sync::OnceLock<std::fs::File> = std::sync::OnceLock::new();
    let mut input = INPUT.get_or_init(|| {
        let stdin = io::stdin();
        #[cfg(unix)]
        let handle = {
            use std::os::fd::AsFd;
            stdin.as_fd().try_clone_to_owned().unwrap()
        };
        #[cfg(windows)]
        let handle = {
            use std::os::windows::io::AsHandle;
            stdin.as_handle().try_clone_to_owned().unwrap()
        };
        std::fs::File::from(handle)
    });
    let mut byte = [0_u8];
    match input.read_exact(&mut byte) {
        Ok(()) => byte[0],
        Err(error) if error.kind() == io::ErrorKind::UnexpectedEof => 0,
        Err(error) => panic!("{}", error),
    }
}

fn put(value: u8) -> u8 {
    let mut output = io::stdout().lock();
    output.write_all(&[value]).unwrap();
    output.flush().unwrap();
    value
}

fn diff(left: u8, right: u8) -> u8 {
    left.wrapping_sub(right)
}

fn main() {
"""

_PROTECTED = frozenset(("take", "put", "diff", "os", "sys", "bytes"))
_PY_ADAPTER = ast.parse(_PYTHON).body


def _python_expression(expr, ops, bindings):
    if isinstance(expr, ast.Name):
        require(expr.id in bindings, "unknown result binding")
        return bindings[expr.id]
    if isinstance(expr, ast.Constant) and type(expr.value) is int and 0 <= expr.value <= 255:
        op = ("literal", expr.value)
    else:
        require(isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name)
                and not expr.keywords and expr.func.id in ("take", "put", "diff"),
                "unsupported Python byte expression")
        op = (expr.func.id, *(_python_expression(arg, ops, bindings) for arg in expr.args))
    ops.append(op)
    return len(ops) - 1


def _python(source):
    try:
        tree = ast.parse(source)
        compile(tree, "<effect-order>", "exec")
    except (ValueError, SyntaxError, RecursionError) as exc:
        raise ValueError("outside byte effect-order profile: invalid Python") from exc
    parsed = tree.body
    require(len(parsed) > len(_PY_ADAPTER) and all(
        ast.dump(a) == ast.dump(b) for a, b in zip(_PY_ADAPTER, parsed)
    ), "expected verified binary Python operations")
    ops, bindings = [], {}
    for stmt in parsed[len(_PY_ADAPTER):]:
        target = None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            target = stmt.targets[0].id
        else:
            require(isinstance(stmt, ast.Expr), "expected an expression or result binding")
        index = _python_expression(stmt.value, ops, bindings)
        if target is not None:
            require(name_ok(target) and target not in _PROTECTED and target not in bindings,
                    "invalid or reused result binding")
            bindings[target] = index
    return validate(tuple(ops))


def read_linear_body(body, declaration, *, discard_prefix, name_allowed, ordered):
    """Read native full-expression statements under the owning language's order rules."""
    body = body.strip(" \t\n")
    require(body.endswith(";"), "missing statement terminator")
    ops, bindings = [], {}
    for source_statement in body[:-1].split(";"):
        statement = source_statement.strip(" \t\n")
        require(statement and "\n" not in statement, "expected one complete expression per line")
        binding = re.fullmatch(rf"{declaration}[ \t]*=[ \t]*(.+)", statement, flags=re.ASCII)
        if binding:
            text = binding[2]
        elif statement.startswith(discard_prefix):
            text = statement[len(discard_prefix):]
        else:
            text = statement
        index = read_expression(text, ops, bindings, ordered=ordered)
        if binding:
            require(name_allowed(binding[1]) and binding[1] not in bindings,
                    "invalid or reused result binding")
            bindings[binding[1]] = index
    return validate(tuple(ops))


def write_linear_body(ops, *, binding, discard):
    """Emit each result once, choosing a named local when a later operation consumes it."""
    ops = validate(ops)
    names = [f"v{i}" for i in range(len(ops))]
    used = {ref for op in ops if op[0] != "literal" for ref in op[1:]}
    lines = []
    for index, op in enumerate(ops):
        expr = instruction_expression(op, names)
        lines.append(binding.format(names[index], expr) if index in used else discard.format(expr))
    return "".join(lines)


def read_program(source, language):
    require(isinstance(source, str), "expected source text")
    if language == "python":
        return _python(source)
    require(language == "rust", "no byte-effect source reader")
    return read_linear_body(body_between(source, _RUST, "}\n"),
                            r"let[ \t]+([a-z][a-z0-9_]*)[ \t]*:[ \t]*u8",
                            discard_prefix="let _: u8 = ",
                            name_allowed=lambda n: name_ok(n) and n not in _PROTECTED,
                            ordered=True)


def write_program(ops, language):
    if language == "python":
        body = write_linear_body(ops, binding="{} = {}\n", discard="{}\n")
        return _PYTHON + "\n" + body
    require(language == "rust", "no byte-effect target writer")
    body = write_linear_body(ops, binding="    let {}: u8 = {};\n", discard="    let _: u8 = {};\n")
    return _RUST + body + "}\n"
# ratios: loc_comments=92:51 imports_exports=6:7 calls_definitions=67:9
