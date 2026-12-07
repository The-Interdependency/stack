# ratios: loc_comments=66:124 imports_exports=5:5 calls_definitions=78:8
"""Whole executable readers and writers for the byte effect-order profile.

The fixed adapters define the three native I/O/arithmetic primitives. The body
is source-defined. A C or C++ writer gives each instruction a full expression
so even nested, effectful arguments retain their source sequence.
"""
import ast
import re

from .effect_order import instruction_expression, read_expression, require, validate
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

_C = """#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#if CHAR_BIT != 8
#error byte effect-order programs require eight-bit bytes
#endif
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#else
#include <unistd.h>
#endif

static inline int take(void) {
    unsigned char byte;
    int count;
    do {
#ifdef _WIN32
        count = _read(_fileno(stdin), &byte, 1);
#else
        count = (int)read(STDIN_FILENO, &byte, 1);
#endif
    } while (count < 0 && errno == EINTR);
    if (count < 0) exit(1);
    return count == 0 ? 0 : byte;
}

static inline int put(int value) {
    if (putchar(value) == EOF || fflush(stdout) == EOF) exit(1);
    return value;
}

static inline int diff(int left, int right) {
    return (left - right + 256) % 256;
}

int main(void) {
#ifdef _WIN32
    if (_setmode(_fileno(stdin), _O_BINARY) == -1 ||
        _setmode(_fileno(stdout), _O_BINARY) == -1) return 1;
#endif
"""
_C_END = "    return fflush(stdout) == 0 ? 0 : 1;\n}\n"

# C standard headers can define macros. Use a distinct local naming surface
# in C and C++ so a source name cannot expand into different executable code.
_C_LOCAL = r"v(?:[0-9]+|_[a-z][a-z0-9_]*)"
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


def _native(source, language):
    rust = language == "rust"
    start, finish = (_RUST, "}\n") if rust else (_C, _C_END)
    require(source.startswith(start) and source.endswith(finish), "expected complete native binary adapter")
    body = source[len(start):-len(finish)].strip(" \t\n")
    require(body.endswith(";"), "missing statement terminator")
    declaration = (r"let[ \t]+([a-z][a-z0-9_]*)[ \t]*:[ \t]*u8" if rust
                   else rf"const[ \t]+int[ \t]+({_C_LOCAL})")
    ops, bindings = [], {}
    for source_statement in body[:-1].split(";"):
        # A restricted token surface excludes preprocessor lines, macros,
        # comments, C line splices and Rust attributes in the executable body.
        statement = source_statement.strip(" \t\n")
        require(statement and "\n" not in statement, "expected one complete expression per line")
        binding = re.fullmatch(rf"{declaration}[ \t]*=[ \t]*(.+)", statement, flags=re.ASCII)
        if binding:
            text = binding[2]
        elif rust and statement.startswith("let _: u8 = "):
            text = statement[len("let _: u8 = "):]
        elif not rust and statement.startswith("(void)"):
            text = statement[len("(void)"):]
        else:
            text = statement
        index = read_expression(text, ops, bindings, ordered=rust)
        if binding:
            require(name_ok(binding[1]) and binding[1] not in _PROTECTED and binding[1] not in bindings
                    and (language != "cpp" or "__" not in binding[1]),
                    "invalid or reused result binding")
            bindings[binding[1]] = index
    return validate(tuple(ops))


def read_program(source, language):
    require(isinstance(source, str), "expected source text")
    if language == "python":
        return _python(source)
    require(language in ("rust", "c", "cpp"), "no byte-effect source reader")
    return _native(source.replace("\r\n", "\n"), language)


def write_program(ops, language):
    names = [f"v{i}" for i in range(len(ops))]
    used = {ref for op in ops if op[0] != "literal" for ref in op[1:]}
    if language == "python":
        start, binding, discard, finish = _PYTHON + "\n", "{} = {}\n", "{}\n", ""
    elif language == "rust":
        start, binding = _RUST, "    let {}: u8 = {};\n"
        discard, finish = "    let _: u8 = {};\n", "}\n"
    else:
        require(language in ("c", "cpp"), "no byte-effect target writer")
        start, binding = _C, "    const int {} = {};\n"
        discard, finish = "    (void)({});\n", _C_END
    lines = [start]
    for index, op in enumerate(ops):
        expr = instruction_expression(op, names)
        lines.append(binding.format(names[index], expr) if index in used else discard.format(expr))
    return "".join(lines) + finish
# ratios: loc_comments=66:124 imports_exports=5:5 calls_definitions=78:8
