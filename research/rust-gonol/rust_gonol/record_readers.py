# ratios: loc_comments=173:8 imports_exports=3:3 calls_definitions=108:16
"""Read a complete frozen Python dataclass or Rust by-value record function."""
import ast
import re

from .native_record import RecordProgram, validate


def _require(condition, message):
    if not condition:
        raise ValueError(f"outside fixed-record source profile: {message}")


def _name(node):
    _require(isinstance(node, ast.Name), "expected a simple name")
    return node.id


def _python_expression(node):
    if isinstance(node, ast.Name):
        return ("var", node.id)
    if isinstance(node, ast.Attribute):
        return ("field", _name(node.value), node.attr)
    if isinstance(node, ast.Constant) and type(node.value) in (int, bool):
        return ("literal", node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return ("not", _python_expression(node.operand))
    if isinstance(node, ast.BoolOp):
        op = "and" if isinstance(node.op, ast.And) else "or"
        expr = _python_expression(node.values[0])
        for value in node.values[1:]:
            expr = ("bool", op, expr, _python_expression(value))
        return expr
    if isinstance(node, ast.Compare):
        operators = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.Gt: ">",
                     ast.LtE: "<=", ast.GtE: ">="}
        _require(len(node.ops) == 1 and type(node.ops[0]) in operators,
                 "unsupported or chained comparison")
        return ("cmp", operators[type(node.ops[0])],
                _python_expression(node.left), _python_expression(node.comparators[0]))
    raise ValueError(f"outside fixed-record source profile: Python {type(node).__name__}")


def parse_python(source: str) -> RecordProgram:
    """Read the import, frozen record declaration and one typed solve function."""
    _require(isinstance(source, str) and source.isascii(), "expected ASCII Python source")
    cookie = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)")
    _require(not any(cookie.match(line) for line in source.splitlines()[:2]),
             "explicit source encoding")
    try:
        # Compile for Python context checks without executing the module.
        module = ast.parse(source, type_comments=True)
        compile(module, "<record-source>", "exec")
    except (SyntaxError, ValueError, UnicodeError) as exc:
        raise ValueError(f"outside fixed-record source profile: invalid Python: {exc}") from exc
    _require(not module.type_ignores and len(module.body) == 3, "expected exactly three declarations")
    imp, record, solve = module.body
    _require(isinstance(imp, ast.ImportFrom) and imp.level == 0 and imp.module == "dataclasses"
             and len(imp.names) == 1 and imp.names[0].name == "dataclass"
             and imp.names[0].asname is None, "expected dataclass import")
    _require(isinstance(record, ast.ClassDef) and not (record.bases or record.keywords
             or getattr(record, "type_params", ())) and len(record.decorator_list) == 1,
             "expected a frozen dataclass")
    decorator = record.decorator_list[0]
    _require(isinstance(decorator, ast.Call) and _name(decorator.func) == "dataclass"
             and not decorator.args and len(decorator.keywords) == 1
             and decorator.keywords[0].arg == "frozen"
             and isinstance(decorator.keywords[0].value, ast.Constant)
             and decorator.keywords[0].value.value is True, "expected dataclass(frozen=True)")
    fields = []
    for item in record.body:
        _require(isinstance(item, ast.AnnAssign) and item.simple == 1 and item.value is None,
                 "expected a typed field without a default")
        fields.append((_name(item.target), _name(item.annotation)))
    _require(isinstance(solve, ast.FunctionDef) and solve.name == "solve"
             and not (solve.decorator_list or solve.type_comment or getattr(solve, "type_params", ()))
             and len(solve.body) == 1 and isinstance(solve.body[0], ast.Return),
             "expected solve with a single return")
    args = solve.args
    _require(not (args.posonlyargs or args.kwonlyargs or args.kwarg or args.vararg
             or args.defaults or args.kw_defaults) and all(a.type_comment is None for a in args.args),
             "expected typed positional parameters")
    params = tuple((a.arg, _name(a.annotation)) for a in args.args)
    return validate(RecordProgram(record.name, tuple(fields), params, _name(solve.returns),
                                  _python_expression(solve.body[0].value)))


# Both native grammars use identifiers, grouped comparisons, boolean operators,
# and by-value member access. Reject punctuation and numeric spellings outside
# this inventory before lowering anything into the shared construction.
_TOKEN = re.compile(r"[ \t\r\n]+|[A-Za-z_][A-Za-z0-9_]*|[0-9]+[A-Za-z0-9_]*"
                    r"|->|::|==|!=|<=|>=|&&|\|\||[{}(),;:.!<>]")
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_COMPARISONS = {"==", "!=", "<", ">", "<=", ">="}


class RecordTokens:
    """Bounded token and expression grammar for fixed-record function readers."""

    def __init__(self, source, literal_suffix):
        _require(isinstance(source, str), "expected text")
        self.tokens = []
        self.index = 0
        self.literal_suffix = literal_suffix
        pos = 0
        while pos < len(source):
            token = _TOKEN.match(source, pos)
            _require(token is not None, f"unsupported token at character {pos}")
            if not token.group().isspace():
                self.tokens.append(token.group())
            pos = token.end()

    def peek(self):
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def take(self):
        token = self.peek()
        _require(token is not None, "unexpected end of source")
        self.index += 1
        return token

    def accept(self, token):
        if self.peek() != token:
            return False
        self.take()
        return True

    def expect(self, *tokens):
        for token in tokens:
            _require(self.accept(token), f"expected {token!r}")

    def identifier(self):
        name = self.take()
        _require(_IDENTIFIER.fullmatch(name), "expected an ASCII identifier")
        return name

    def end(self):
        _require(self.peek() is None, "trailing source after solve")

    def atom(self):
        if self.accept("("):
            value = self.expression()
            self.expect(")")
            return value
        if self.accept("!"):
            return ("not", self.atom())
        token = self.peek()
        if token in ("true", "false"):
            return ("literal", self.take() == "true")
        if token and token[0].isdigit():
            self.take()
            match = re.fullmatch(r"(0|[1-9][0-9]{0,19})" + self.literal_suffix, token)
            _require(match is not None, "expected a decimal fixed-width unsigned literal")
            return ("literal", int(match[1]))
        name = self.identifier()
        if self.accept("."):
            return ("field", name, self.identifier())
        return ("var", name)

    def expression(self):
        left = self.atom()
        op = self.peek()
        if op in _COMPARISONS:
            self.take()
            return ("cmp", op, left, self.atom())
        if op in ("&&", "||"):
            self.take()
            return ("bool", "and" if op == "&&" else "or", left, self.atom())
        return left


def _rust_type(tokens, record_name=None):
    typ = tokens.identifier()
    _require(typ in ("bool", "u64") or typ == record_name, "unknown Rust type")
    return "int" if typ == "u64" else typ


def parse_rust(source: str) -> RecordProgram:
    """Admit public Rust value records, typed parameters and a grouped expression."""
    tokens = RecordTokens(source, "u64")
    tokens.expect("pub", "struct")
    name = tokens.identifier()
    tokens.expect("{")
    fields = []
    while not tokens.accept("}"):
        tokens.expect("pub")
        field = tokens.identifier()
        tokens.expect(":")
        fields.append((field, _rust_type(tokens)))
        if not tokens.accept(","):
            tokens.expect("}")
            break
    tokens.expect("pub", "fn", "solve", "(")
    args = []
    while not tokens.accept(")"):
        arg = tokens.identifier()
        tokens.expect(":")
        args.append((arg, _rust_type(tokens, name)))
        if not tokens.accept(","):
            tokens.expect(")")
            break
    tokens.expect("->")
    returns = _rust_type(tokens)
    tokens.expect("{", "return")
    expression = tokens.expression()
    tokens.expect(";", "}")
    tokens.end()
    return validate(RecordProgram(name, tuple(fields), tuple(args), returns, expression))
# ratios: loc_comments=173:8 imports_exports=3:3 calls_definitions=108:16
