# ratios: loc_comments=272:54 imports_exports=2:2 calls_definitions=180:25
"""Read and emit C++23 value functions in the shared ordered program construction.

The module surface uses uint64_t, bool and vectors of either scalar.
Functions take values; a range loop copies its element.
List literals are confined to typed local initializers.
"""
import re

from rust_gonol.ordered_ir import Function, Program, name_ok, validate


_HEADERS = "#include <cstdint>\n#include <vector>\n"
_ORDER_HEADERS = "#include <functional>\n#include <tuple>\n"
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
_COMPARATORS = {"==": "equal_to", "!=": "not_equal_to", "<": "less",
                ">": "greater", "<=": "less_equal", ">=": "greater_equal"}
_COMPARISON_BY_NAME = {name: op for op, name in _COMPARATORS.items()}


def _contains_call(expr):
    if expr[0] == "call":
        return True
    if expr[0] == "list":
        return any(map(_contains_call, expr[1]))
    return any(_contains_call(item) for item in expr[1:] if isinstance(item, tuple))


def _order_matters(operands):
    # Parameters are immutable values and locals are private to each call.
    # Distinct calls, including calls below Boolean operators, can be observed
    # in either order in a plain C++ argument list or comparison.
    return sum(map(_contains_call, operands)) >= 2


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
    if source.startswith(_ORDER_HEADERS, pos):
        yield _ORDER_HEADERS
        pos += len(_ORDER_HEADERS)
    while pos < len(source):
        match = _TOKEN.match(source, pos)
        _require(match is not None, f"unsupported token at offset {pos}")
        token = match.group()
        if not token.isspace() and not token.startswith(("//", "/*")):
            yield token
        pos = match.end()


def _called_names(node):
    """Visit call sites without expanding the called body, including back edges."""
    if isinstance(node, tuple):
        if node and node[0] == "call":
            yield node[1]
        for child in node:
            yield from _called_names(child)


class _Reader:
    def __init__(self, source):
        self.tokens = iter(_tokens(source))
        self.token = next(self.tokens, None)
        self.has_order_headers = self.accept(_ORDER_HEADERS)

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

    def sequenced(self):
        _require(self.has_order_headers, "sequenced operands require functional and tuple headers")
        self.expect("::", "apply", "(")
        if self.accept(_NAMESPACE):
            self.expect("::")
            name = _name(self.take())
            comparison = False
        else:
            self.expect("std", "::")
            name = self.take()
            _require(name in _COMPARISON_BY_NAME, "unsupported comparison function")
            self.expect("<", ">", "{", "}")
            comparison = True
        self.expect(",", "std", "::", "tuple", "{")
        operands = self.series("}", self.expression)
        self.expect(")")
        if comparison:
            _require(len(operands) == 2, "comparison requires two operands")
            return "cmp", _COMPARISON_BY_NAME[name], *operands
        return "call", name, operands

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
        elif self.accept("std"):
            value = self.sequenced()
        elif self.accept(_NAMESPACE):
            self.expect("::")
            name = _name(self.take())
            self.expect("(")
            operands = self.series(")", self.expression)
            _require(not _order_matters(operands), "argument call order unspecified; use a braced tuple")
            value = ("call", name, operands)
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
                _require(not _order_matters((left, right)),
                         "comparison operand call order unspecified; use a braced tuple")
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
        declarations = {}
        self.expect("namespace", _NAMESPACE, "{")
        while not self.accept("}"):
            result = self.kind()
            name = _name(self.take())
            self.expect("(")
            args = self.series(")", self.argument)
            _require(len({arg for arg, _ in args}) == len(args), "duplicate parameter name")
            signature = (result, tuple(kind for _, kind in args))
            _require(declarations.setdefault(name, signature) == signature,
                     f"conflicting declaration for {name!r}")
            if self.accept(";"):
                continue
            body = self.block()
            for callee in _called_names(body):
                _require(callee in declarations, f"call before declaration of {callee!r}")
            functions.append(Function(name, args, result, body))
        _require(set(declarations) == {fn.name for fn in functions}, "declaration without definition")
        program = validate(Program(tuple(functions)), forward_calls=True)
        if self.accept("using"):
            _require(program.entry.name == "solve", "only the solve entry can have a global using declaration")
            self.expect(_NAMESPACE, "::", "solve", ";")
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
        callee = f"{_NAMESPACE}::{_name(expr[1])}"
        operands = expr[2]
        arguments = ", ".join(map(_expression, operands))
        if _order_matters(operands):
            return f"std::apply({callee}, std::tuple{{{arguments}}})"
        return f"{callee}({arguments})"
    if tag == "len":
        return f"({_expression(expr[1])}).size()"
    if tag == "not":
        return f"(!{_expression(expr[1])})"
    _require(tag in ("cmp", "bool"), "vector literals require a typed local initializer")
    op = {"and": "&&", "or": "||"}.get(expr[1], expr[1])
    left, right = _expression(expr[2]), _expression(expr[3])
    if tag == "cmp" and _order_matters(expr[2:]):
        return f"std::apply(std::{_COMPARATORS[op]}<>{{}}, std::tuple{{{left}, {right}}})"
    return f"({left} {op} {right})"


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
    validate(program, forward_calls=True)
    functions = []
    declarations = []
    forward = set()
    visible = set()
    for fn in program.functions:
        visible.add(fn.name)
        forward.update(name for name in _called_names(fn.body) if name not in visible)
    for fn in program.functions:
        args = ", ".join(f"{_type(kind)} {_name(name)}" for name, kind in fn.args)
        signature = f"{_type(fn.returns)} {_name(fn.name)}({args})"
        if fn.name in forward:
            declarations.append(signature + ";")
        functions.append("\n".join((signature + " {", *_body(fn.body, 1), "}")))
    definition = "\n\n".join(functions)
    if declarations:
        definition = "\n".join(declarations) + "\n\n" + definition
    alias = f"using {_NAMESPACE}::solve;\n" if program.entry.name == "solve" else ""
    headers = _HEADERS + (_ORDER_HEADERS if "std::apply(" in definition else "")
    return f"{headers}\nnamespace {_NAMESPACE} {{\n{definition}\n}}\n{alias}"
# ratios: loc_comments=272:54 imports_exports=2:2 calls_definitions=180:25
