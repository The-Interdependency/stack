# ratios: loc_comments=262:9 imports_exports=2:2 calls_definitions=148:23
"""Read and emit the ordered, typed function subset of Rust 2021.

The Rust reader consumes the entire source with a lexer and recursive grammar.
It admits explicit moves by cloning, typed local declarations, value loops and
fully grouped operations. Types, control flow and ownership are checked by the
shared IR validator. External crates, arbitrary Rust expressions and process
adapters are deliberately outside this function-source profile.
"""
import re

from .ordered_ir import Program, Function, validate


_TYPES = {"str": "String", "int": "usize", "bool": "bool"}
_COMPARISONS = ("==", "!=", "<", ">", "<=", ">=")
_BOOLEAN = {"and": "&&", "or": "||"}
_STRING = r'"(?:[^"\\\r\n]|\\(?:["\\nrt0]|u\{[0-9a-fA-F]{1,6}\}))*"'
_LEX = re.compile(
    r"[ \t\r\n]+|" + _STRING +
    r"|[0-9]+usize|[a-zA-Z_][a-zA-Z_0-9]*|->|::|==|!=|<=|>=|&&|\|\||"
    r"[<>(){}\[\],;.:=!]")

_UNESCAPE = {'"': '"', "\\": "\\", "n": "\n", "r": "\r", "t": "\t", "0": "\0"}
_ESCAPE = {char: escape for escape, char in _UNESCAPE.items()}
_IDENT = re.compile(r"[a-z_][a-z_0-9]*")


def _require(condition, message):
    if not condition:
        raise ValueError(f"outside ordered Rust profile: {message}")


def _type_source(kind):
    if kind in _TYPES:
        return _TYPES[kind]
    return f"Vec<{_TYPES[kind[5:-1]]}>"


def _string_source(value):
    pieces = []
    for char in value:
        if char in _ESCAPE:
            pieces.append("\\" + _ESCAPE[char])
        elif not char.isprintable():
            pieces.append(f"\\u{{{ord(char):x}}}")
        else:
            pieces.append(char)
    return '"' + "".join(pieces) + '"'


def _string_value(token):
    _require(re.fullmatch(_STRING, token) is not None, "expected a Rust string")
    pieces = []
    i = 1
    while i < len(token) - 1:
        char = token[i]
        if char != "\\":
            _require(char.isprintable(), "unescaped nonprintable string character")
            pieces.append(char)
            i += 1
        elif token[i + 1] == "u":
            end = token.index("}", i + 3)
            value = int(token[i + 3:end], 16)
            _require(value <= 0x10FFFF and not 0xD800 <= value <= 0xDFFF, "non-scalar Rust string")
            pieces.append(chr(value))
            i = end + 1
        else:
            pieces.append(_UNESCAPE[token[i + 1]])
            i += 2
    return "".join(pieces)


def _expr_source(expr):
    tag = expr[0]
    if tag == "var":
        return f"{expr[1]}.clone()"
    if tag == "literal":
        value = expr[1]
        if type(value) is str:
            return f"String::from({_string_source(value)})"
        if type(value) is bool:
            return str(value).lower()
        return f"{value}usize"
    if tag == "list":
        return "vec![" + ", ".join(map(_expr_source, expr[1])) + "]"
    if tag == "len":
        return f"({_expr_source(expr[1])}).len()"
    if tag == "call":
        return f"{expr[1]}(" + ", ".join(map(_expr_source, expr[2])) + ")"
    if tag == "not":
        return f"(!{_expr_source(expr[1])})"
    op = expr[1] if tag == "cmp" else _BOOLEAN[expr[1]]
    return f"({_expr_source(expr[2])} {op} {_expr_source(expr[3])})"


def _body_source(body, level):
    lines = []
    pad = "    " * level
    for stmt in body:
        tag = stmt[0]
        if tag == "let":
            lines.append(f"{pad}let mut {stmt[1]}: {_type_source(stmt[2])} = {_expr_source(stmt[3])};")
        elif tag == "set":
            lines.append(f"{pad}{stmt[1]} = {_expr_source(stmt[2])};")
        elif tag == "append":
            lines.append(f"{pad}{stmt[1]}.push({_expr_source(stmt[2])});")
        elif tag == "return":
            lines.append(f"{pad}return {_expr_source(stmt[1])};")
        elif tag == "for":
            lines.append(f"{pad}for {stmt[1]} in {_expr_source(stmt[2])} {{")
            lines.extend(_body_source(stmt[3], level + 1))
            lines.append(f"{pad}}}")
        elif tag == "if":
            lines.append(f"{pad}if {_expr_source(stmt[1])} {{")
            lines.extend(_body_source(stmt[2], level + 1))
            if stmt[3]:
                lines.append(f"{pad}}} else {{")
                lines.extend(_body_source(stmt[3], level + 1))
            lines.append(f"{pad}}}")
    return lines


def emit_rust(program: Program) -> str:
    """Emit conventional Rust source for every function in a validated IR."""
    validate(program, forward_calls=True)
    functions = []
    for fn in program.functions:
        args = ", ".join(f"{name}: {_type_source(kind)}" for name, kind in fn.args)
        lines = [f"fn {fn.name}({args}) -> {_type_source(fn.returns)} {{"]
        lines.extend(_body_source(fn.body, 1))
        functions.append("\n".join(lines + ["}"]))
    return "\n\n".join(functions) + "\n"


class _Parser:
    def __init__(self, source):
        self.tokens = []
        pos = 0
        while pos < len(source):
            match = _LEX.match(source, pos)
            _require(match is not None, f"unrecognized token at character {pos}")
            token = match.group()
            if token[0] not in " \t\r\n":
                self.tokens.append(token)
            pos = match.end()
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self):
        token = self.peek()
        _require(token is not None, "unexpected end of source")
        self.pos += 1
        return token

    def accept(self, token):
        if self.peek() == token:
            self.take()
            return True
        return False

    def expect(self, *tokens):
        for token in tokens:
            _require(self.take() == token, f"expected {token!r}")

    def ident(self):
        name = self.take()
        _require(_IDENT.fullmatch(name) is not None, "expected a lowercase ASCII identifier")
        return name

    def kind(self):
        reverse = {value: key for key, value in _TYPES.items()}
        token = self.take()
        if token == "Vec":
            self.expect("<")
            scalar = self.take()
            _require(scalar in reverse, "list element type")
            self.expect(">")
            return f"list[{reverse[scalar]}]"
        _require(token in reverse, "unsupported Rust type")
        return reverse[token]

    def sequence(self, end, item):
        result = []
        if self.accept(end):
            return ()
        while True:
            result.append(item())
            if self.accept(end):
                return tuple(result)
            self.expect(",")
            if self.accept(end):
                return tuple(result)

    def expr(self):
        token = self.peek()
        if token == "(":
            self.take()
            if self.accept("!"):
                result = ("not", self.expr())
            else:
                left = self.expr()
                op = self.peek()
                if op in _COMPARISONS:
                    self.take()
                    result = ("cmp", op, left, self.expr())
                elif op in ("&&", "||"):
                    self.take()
                    result = ("bool", "and" if op == "&&" else "or", left, self.expr())
                else:
                    result = left
            self.expect(")")
            if self.accept("."):
                self.expect("len", "(", ")")
                return "len", result
            return result
        if token == "String":
            self.expect("String", "::", "from", "(")
            value = _string_value(self.take())
            self.expect(")")
            return "literal", value
        if token == "vec" and self.tokens[self.pos + 1:self.pos + 2] == ["!"]:
            self.expect("vec", "!", "[")
            return "list", self.sequence("]", self.expr)
        if token in ("true", "false"):
            self.take()
            return "literal", token == "true"
        if token is not None and re.fullmatch(r"[0-9]+usize", token):
            self.take()
            return "literal", int(token[:-5])
        name = self.ident()
        if self.accept("."):
            self.expect("clone", "(", ")")
            return "var", name
        self.expect("(")
        return "call", name, self.sequence(")", self.expr)

    def block(self):
        self.expect("{")
        statements = []
        while not self.accept("}"):
            statements.append(self.statement())
        return tuple(statements)

    def statement(self):
        if self.accept("let"):
            self.expect("mut")
            name = self.ident()
            self.expect(":")
            kind = self.kind()
            self.expect("=")
            value = self.expr()
            self.expect(";")
            return "let", name, kind, value
        if self.accept("for"):
            name = self.ident()
            self.expect("in")
            return "for", name, self.expr(), self.block()
        if self.accept("if"):
            test = self.expr()
            body = self.block()
            alternative = self.block() if self.accept("else") else ()
            return "if", test, body, alternative
        if self.accept("return"):
            value = self.expr()
            self.expect(";")
            return "return", value
        name = self.ident()
        if self.accept("="):
            value = self.expr()
            self.expect(";")
            return "set", name, value
        self.expect(".", "push", "(")
        value = self.expr()
        self.expect(")", ";")
        return "append", name, value

    def argument(self):
        name = self.ident()
        self.expect(":")
        return name, self.kind()

    def function(self):
        self.expect("fn")
        name = self.ident()
        self.expect("(")
        args = self.sequence(")", self.argument)
        self.expect("->")
        return Function(name, args, self.kind(), self.block())

    def program(self):
        result = []
        while self.peek() is not None:
            result.append(self.function())
        return Program(tuple(result))


def parse_rust(source: str) -> Program:
    """Parse and validate every token of a complete in-profile Rust module."""
    _require(isinstance(source, str), "source must be text")
    try:
        result = _Parser(source).program()
        validate(result, forward_calls=True)
    except RecursionError as exc:
        raise ValueError("outside ordered Rust profile: nesting exceeds parser capacity") from exc
    return result
# ratios: loc_comments=262:9 imports_exports=2:2 calls_definitions=148:23
