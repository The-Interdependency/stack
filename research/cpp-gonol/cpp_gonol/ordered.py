# ratios: loc_comments=73:172 imports_exports=2:2 calls_definitions=132:21
"""Read and emit C++23 value functions in the shared ordered program construction.

The module surface uses the two standard headers, uint64_t, bool and vectors
of either scalar. Functions take values; a range loop copies its element.
List literals are confined to typed local initializers.
"""
import re

from rust_gonol.ordered_ir import Function, Program, name_ok, validate


_HEADERS = "#include <cstdint>\n#include <vector>\n"
_NAMESPACE = "ordered_functions"
_TYPES = {"int": "std::uint64_t", "bool": "bool", "list[int]": "std::vector<std::uint64_t>",
          "list[bool]": "std::vector<bool>"}
_CPP_RESERVED = frozenset("""
    alignas alignof and and_eq asm auto bitand bitor bool break case catch char
    char8_t char16_t char32_t class compl concept const consteval constexpr
    constinit const_cast continue co_await co_return co_yield decltype default
    delete do double dynamic_cast else enum explicit export extern false float
    for friend goto if inline int long mutable namespace new noexcept not not_eq
    nullptr offsetof operator or or_eq private protected public register reinterpret_cast
    requires return short signed sizeof static static_assert static_cast struct
    switch template this thread_local throw true try typedef typeid typename
    union unsigned using virtual void volatile wchar_t while xor xor_eq
""".split())
_TOKEN = re.compile(r"[ \t\n]+|//[^\n]*|/\*.*?\*/|[a-zA-Z_][a-zA-Z_0-9]*|"
                    r"[0-9]+(?:ULL)?|::|&&|\|\||==|!=|<=|>=|[{}()<>,;:=.!]", re.DOTALL)
_LEVEL = {"||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, ">": 4, "<=": 4, ">=": 4}


def _require(test, message):
    if not test:
        raise ValueError(f"outside ordered C++ profile: {message}")


def _name(name):
    _require(name_ok(name) and name not in _CPP_RESERVED and "__" not in name
             and name != _NAMESPACE,
             f"unsupported C++ name {name!r}")
    return name


def _type(kind):
    _require(kind in _TYPES, f"unsupported C++ value type {kind!r}")
    return _TYPES[kind]


def _tokens(source):
    _require(isinstance(source, str) and source.isascii(), "expected ASCII source")
    _require("\\" not in source and "\x00" not in source, "line splices, escapes and NUL")
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    _require(source.startswith(_HEADERS), "expected the cstdint and vector headers")
    pos = len(_HEADERS)
    while pos < len(source):
        match = _TOKEN.match(source, pos)
        _require(match is not None, f"unsupported token at offset {pos}")
        token = match.group()
        if not token.isspace() and not token.startswith(("//", "/*")):
            yield token
        pos = match.end()


class _Reader:
    def __init__(self, source):
        self.tokens = iter(_tokens(source))
        self.token = next(self.tokens, None)

    def take(self):
        token = self.token
        _require(token is not None, "unexpected end of module")
        self.token = next(self.tokens, None)
        return token

    def accept(self, token):
        if self.token != token:
            return False
        self.take()
        return True

    def expect(self, *tokens):
        for token in tokens:
            _require(self.accept(token), f"expected {token!r}, got {self.token!r}")

    def kind(self):
        if self.accept("bool"):
            return "bool"
        self.expect("std", "::")
        if self.accept("uint64_t"):
            return "int"
        self.expect("vector", "<")
        scalar = self.kind()
        _require(scalar in ("int", "bool"), "nested vector")
        self.expect(">")
        return f"list[{scalar}]"

    def series(self, end, read):
        if self.accept(end):
            return ()
        result = [read()]
        while self.accept(","):
            result.append(read())
        self.expect(end)
        return tuple(result)

    def atom(self):
        if self.accept("!"):
            return "not", self.atom()
        if self.accept("("):
            value = self.expression()
            self.expect(")")
        elif self.token in ("true", "false"):
            value = ("literal", self.take() == "true")
        elif self.token and self.token[0].isdigit():
            token = self.take()
            digits = token.removesuffix("ULL")
            _require(len(digits) == 1 or not digits.startswith("0"), "octal literal")
            _require(len(digits) <= 20, "integer exceeds uint64_t")
            number = int(digits)
            _require(token.endswith("ULL") or number <= 32767, "use ULL for large literals")
            value = ("literal", number)
        elif self.accept(_NAMESPACE):
            self.expect("::")
            name = _name(self.take())
            self.expect("(")
            value = ("call", name, self.series(")", self.expression))
        else:
            value = ("var", _name(self.take()))
        if self.accept("."):
            self.expect("size", "(", ")")
            value = ("len", value)
        return value

    def expression(self, minimum=1):
        left = self.atom()
        while self.token in _LEVEL and _LEVEL[self.token] >= minimum:
            op = self.take()
            right = self.expression(_LEVEL[op] + 1)
            if op in ("&&", "||"):
                left = ("bool", "and" if op == "&&" else "or", left, right)
            else:
                left = ("cmp", op, left, right)
        return left

    def block(self):
        self.expect("{")
        statements = []
        while not self.accept("}"):
            statements.append(self.statement())
        _require(bool(statements), "empty block")
        return tuple(statements)

    def statement(self):
        if self.accept("for"):
            self.expect("(", "auto")
            name = _name(self.take())
            self.expect(":")
            values = self.expression()
            self.expect(")")
            return "for", name, values, self.block()
        if self.accept("if"):
            self.expect("(")
            condition = self.expression()
            self.expect(")")
            yes = self.block()
            no = self.block() if self.accept("else") else ()
            return "if", condition, yes, no
        if self.accept("return"):
            result = ("return", self.expression())
        elif self.token in ("bool", "std"):
            kind = self.kind()
            name = _name(self.take())
            self.expect("=")
            if self.accept("{"):
                _require(kind.startswith("list["), "brace initializer requires a vector")
                value = ("list", self.series("}", self.expression))
            else:
                value = self.expression()
            result = ("let", name, kind, value)
        else:
            name = _name(self.take())
            if self.accept("="):
                result = ("set", name, self.expression())
            else:
                self.expect(".", "push_back", "(")
                result = ("append", name, self.expression())
                self.expect(")")
        self.expect(";")
        return result

    def argument(self):
        kind = self.kind()
        return _name(self.take()), kind

    def program(self):
        functions = []
        self.expect("namespace", _NAMESPACE, "{")
        while not self.accept("}"):
            result = self.kind()
            name = _name(self.take())
            self.expect("(")
            args = self.series(")", self.argument)
            functions.append(Function(name, args, result, self.block()))
        program = validate(Program(tuple(functions)))
        if program.entry.name == "solve":
            self.expect("using", _NAMESPACE, "::", "solve", ";")
        _require(self.token is None, "unexpected trailing declarations")
        return program


def parse_cpp(source: str) -> Program:
    """Consume the entire admitted C++ module and type-check its ordered tree."""
    try:
        return _Reader(source).program()
    except RecursionError as exc:
        raise ValueError("outside ordered C++ profile: nesting exceeds parser capacity") from exc


def _expression(expr):
    tag = expr[0]
    if tag == "var":
        return _name(expr[1])
    if tag == "literal":
        value = expr[1]
        _require(type(value) in (int, bool), "string literal")
        return str(value).lower() if type(value) is bool else f"{value}ULL"
    if tag == "call":
        return f"{_NAMESPACE}::{_name(expr[1])}({', '.join(map(_expression, expr[2]))})"
    if tag == "len":
        return f"({_expression(expr[1])}).size()"
    if tag == "not":
        return f"(!{_expression(expr[1])})"
    _require(tag in ("cmp", "bool"), "vector literals require a typed local initializer")
    op = {"and": "&&", "or": "||"}.get(expr[1], expr[1])
    return f"({_expression(expr[2])} {op} {_expression(expr[3])})"


def _body(statements, indent):
    pad = "    " * indent
    for stmt in statements:
        tag = stmt[0]
        if tag == "let":
            _, name, kind, expr = stmt
            value = ("{" + ", ".join(map(_expression, expr[1])) + "}"
                     if expr[0] == "list" else _expression(expr))
            yield f"{pad}{_type(kind)} {_name(name)} = {value};"
        elif tag == "set":
            yield f"{pad}{_name(stmt[1])} = {_expression(stmt[2])};"
        elif tag == "append":
            yield f"{pad}{_name(stmt[1])}.push_back({_expression(stmt[2])});"
        elif tag == "return":
            yield f"{pad}return {_expression(stmt[1])};"
        elif tag == "for":
            yield f"{pad}for (auto {_name(stmt[1])} : {_expression(stmt[2])}) {{"
            yield from _body(stmt[3], indent + 1)
            yield pad + "}"
        elif tag == "if":
            yield f"{pad}if ({_expression(stmt[1])}) {{"
            yield from _body(stmt[2], indent + 1)
            if stmt[3]:
                yield pad + "} else {"
                yield from _body(stmt[3], indent + 1)
            yield pad + "}"


def emit_cpp(program: Program) -> str:
    """Write an independent C++23 source module for a validated, admitted program."""
    validate(program)
    functions = []
    for fn in program.functions:
        args = ", ".join(f"{_type(kind)} {_name(name)}" for name, kind in fn.args)
        header = f"{_type(fn.returns)} {_name(fn.name)}({args}) {{"
        functions.append("\n".join((header, *_body(fn.body, 1), "}")))
    definition = "\n\n".join(functions)
    # Existing solve modules export their global alias. Keep other names in
    # the module namespace, where they cannot clash with standard headers.
    alias = f"using {_NAMESPACE}::solve;\n" if program.entry.name == "solve" else ""
    return f"{_HEADERS}\nnamespace {_NAMESPACE} {{\n{definition}\n}}\n{alias}"
# ratios: loc_comments=73:172 imports_exports=2:2 calls_definitions=132:21
