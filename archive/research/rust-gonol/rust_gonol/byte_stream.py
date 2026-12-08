# ratios: loc_comments=161:4 imports_exports=3:5 calls_definitions=91:17
"""Read and emit standalone binary stdin/stdout filters through one UCHC model.

The process reads its input once, performs the ordered byte operations, and
writes every output byte once. Qualification uses successful I/O on byte streams.
"""
import ast
import re

from .ordered_ir import close_tree, name_ok, recover_tree, tree_bytes

PROFILE = "uchc.byte-stream/1"
_CASE = {"lower": "make_ascii_lowercase", "upper": "make_ascii_uppercase"}


def _require(value, reason):
    if not value:
        raise ValueError("outside byte-stream profile: " + reason)


def _validate(ops):
    _require(isinstance(ops, tuple), "expected ordered operations")
    for op in ops:
        if op in (("lower",), ("upper",)):
            continue
        _require(isinstance(op, tuple) and len(op) == 3 and op[0] == "replace"
                 and all(type(x) is int and 0 <= x <= 255 for x in op[1:]),
                 "expected an ASCII case conversion or a one-byte substitution")
    return ops


def _is_ast(node, expression):
    return ast.dump(node) == ast.dump(ast.parse(expression, mode="eval").body)


def _python(source):
    try:
        tree = ast.parse(source)
        compile(tree, "<byte stream>", "exec")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("outside byte-stream profile: invalid Python") from exc
    body = tree.body
    if ast.get_docstring(tree, clean=False) is not None:
        body = body[1:]
    _require(len(body) >= 3 and ast.dump(body[0]) == ast.dump(ast.parse("import sys").body[0]),
             "expected import sys and a binary stdin/stdout program")
    start = body[1]
    _require(isinstance(start, ast.Assign) and len(start.targets) == 1
             and isinstance(start.targets[0], ast.Name)
             and _is_ast(start.value, "sys.stdin.buffer.read()"), "expected a complete binary stdin read")
    name = start.targets[0].id
    _require(name != "sys", "input shadows the sys module")
    end = body[-1]
    write = end.value if isinstance(end, ast.Expr) else None
    _require(isinstance(write, ast.Call) and _is_ast(write.func, "sys.stdout.buffer.write")
             and not write.keywords and len(write.args) == 1
             and isinstance(write.args[0], ast.Name) and write.args[0].id == name,
             "expected a write of the transformed buffer")
    ops = []
    for stmt in body[2:-1]:
        _require(isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                 and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id == name,
                 "expected buffer reassignment")
        call = stmt.value
        _require(isinstance(call, ast.Call) and not call.keywords and isinstance(call.func, ast.Attribute)
                 and isinstance(call.func.value, ast.Name) and call.func.value.id == name,
                 "expected an operation on the current buffer")
        method = call.func.attr
        if method in _CASE and not call.args:
            ops.append((method,))
        else:
            _require(method == "replace" and len(call.args) == 2
                     and all(isinstance(a, ast.Constant) and type(a.value) is bytes and
                             len(a.value) == 1 for a in call.args), "expected two single-byte literals")
            ops.append(("replace", *(a.value[0] for a in call.args)))
    return tuple(ops)


_TOKEN = re.compile(r"[ \t\r\n]+|//[^\n]*|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|::|==|[.{}(),;=&*]")
_TEXT_FLOW = re.compile(r"[\u202a-\u202e\u2066-\u2069]")


class _Rust:
    def __init__(self, source):
        self.tokens = []
        offset = 0
        for match in _TOKEN.finditer(source):
            _require(match.start() == offset, "unrecognized Rust syntax")
            offset = match.end()
            token = match[0]
            if token.startswith("//"):
                _require(not token.startswith("//!") and
                         (not token.startswith("///") or token.startswith("////")),
                         "Rust documentation attributes")
                _require(not _TEXT_FLOW.search(token), "text direction control in Rust comment")
            elif not token.isspace():
                self.tokens.append(token)
        _require(offset == len(source), "unrecognized trailing Rust syntax")
        self.pos = 0

    def accept(self, spec):
        pattern = spec.split()
        if self.tokens[self.pos:self.pos + len(pattern)] != pattern:
            return False
        self.pos += len(pattern)
        return True

    def expect(self, spec):
        _require(self.accept(spec), f"expected Rust {spec}")

    def take(self):
        _require(self.pos < len(self.tokens), "incomplete Rust statement")
        value = self.tokens[self.pos]
        self.pos += 1
        return value

    def byte(self):
        value = self.take()
        _require(value.isascii() and value.isdecimal(), "expected decimal byte")
        number = int(value)
        _require(number <= 255, "byte literal out of range")
        return number


def _rust(source):
    r = _Rust(source)
    r.expect("use std :: io :: { self , Read , Write } ; fn main ( ) { let mut")
    name = r.take()
    _require(name_ok(name), "invalid input binding")
    r.expect(f"= Vec :: new ( ) ; io :: stdin ( ) . read_to_end ( & mut {name} ) . unwrap ( ) ;")
    ops = []
    while not r.accept("io :: stdout ( )"):
        if r.accept(f"{name} ."):
            method = r.take()
            op = next((key for key, value in _CASE.items() if value == method), None)
            _require(op is not None, "unsupported byte operation")
            r.expect("( ) ;")
            ops.append((op,))
        else:
            r.expect("for")
            item = r.take()
            _require(name_ok(item), "invalid byte binding")
            r.expect(f"in & mut {name} {{ if * {item} ==")
            before = r.byte()
            r.expect(f"{{ * {item} =")
            after = r.byte()
            r.expect("; } }")
            ops.append(("replace", before, after))
    r.expect(f". write_all ( & {name} ) . unwrap ( ) ; }}")
    _require(r.pos == len(r.tokens), "extra Rust module contents")
    return tuple(ops)


def read(source, *, source_language):
    _require(source_language in ("python", "rust"), "source language requires a byte-stream reader")
    return _validate((_python if source_language == "python" else _rust)(source))


def write(model, *, target_language):
    ops = _validate(model)
    if target_language == "python":
        lines = ["import sys", "", "data = sys.stdin.buffer.read()"]
        for op in ops:
            if op[0] == "replace":
                lines.append(f"data = data.replace({bytes([op[1]])!r}, {bytes([op[2]])!r})")
            else:
                lines.append(f"data = data.{op[0]}()")
        lines.append("sys.stdout.buffer.write(data)")
    else:
        _require(target_language == "rust", "target language requires a byte-stream writer")
        lines = ["use std::io::{self, Read, Write};", "", "fn main() {", "    let mut data = Vec::new();",
                 "    io::stdin().read_to_end(&mut data).unwrap();"]
        for op in ops:
            if op[0] == "replace":
                lines.extend(["    for byte in &mut data {",
                              f"        if *byte == {op[1]} {{ *byte = {op[2]}; }}", "    }"])
            else:
                lines.append(f"    data.{_CASE[op[0]]}();")
        lines.extend(["    io::stdout().write_all(&data).unwrap();", "}"])
    return "\n".join(lines) + "\n"


def _tree(ops):
    return (PROFILE, "read-stdin-bytes", _validate(ops), "write-stdout-bytes")


def semantic_bytes(model):
    return tree_bytes(_tree(model))


def semantic_receipt(model):
    return close_tree(_tree(model), PROFILE)


def recover_semantic(receipt):
    tree = recover_tree(receipt, PROFILE)
    _require(isinstance(tree, tuple) and len(tree) == 4 and tree == _tree(tree[2]),
             "inconsistent byte stream construction")
    return tree[2]
# ratios: loc_comments=161:4 imports_exports=3:5 calls_definitions=91:17
