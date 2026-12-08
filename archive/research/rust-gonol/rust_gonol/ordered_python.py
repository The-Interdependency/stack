# ratios: loc_comments=164:10 imports_exports=4:2 calls_definitions=86:11
"""Admit and emit Python for the reusable ordered, explicitly typed profile.

The Python AST is inspected, never executed by this translator. Expressions
and statements without an admitted IR representation are rejected rather than
silently omitted. The shared validator owns type and binding rules.
"""
import ast
import io
import tokenize

from .ordered_ir import Function, Program, validate


_VALUE_TYPES = {"str", "int", "bool"}
_COMPARISONS = {
    ast.Eq: "==",
    ast.NotEq: "!=",
    ast.Lt: "<",
    ast.Gt: ">",
    ast.LtE: "<=",
    ast.GtE: ">=",
}


def _require(condition, reason):
    if not condition:
        raise ValueError(f"outside ordered Python profile: {reason}")


def _name(node):
    _require(isinstance(node, ast.Name), "expected a simple name")
    return node.id


def _annotation(node):
    if isinstance(node, ast.Name):
        _require(node.id in _VALUE_TYPES, "unsupported scalar annotation")
        return node.id
    _require(isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
             and node.value.id == "list" and isinstance(node.slice, ast.Name)
             and node.slice.id in _VALUE_TYPES, "expected an exact scalar or list annotation")
    return f"list[{node.slice.id}]"


def _expression(node):
    if isinstance(node, ast.Name):
        return ("var", node.id)
    if isinstance(node, ast.Constant):
        _require(type(node.value) in (str, int, bool), "unsupported literal")
        return ("literal", node.value)
    if isinstance(node, ast.List):
        return ("list", tuple(_expression(item) for item in node.elts))
    if isinstance(node, ast.Call):
        name = _name(node.func)
        _require(not node.keywords, "keyword arguments")
        args = tuple(_expression(arg) for arg in node.args)
        if name == "len":
            _require(len(args) == 1, "len requires one argument")
            return ("len", args[0])
        return ("call", name, args)
    if isinstance(node, ast.Compare):
        _require(len(node.ops) == len(node.comparators) == 1, "chained comparison")
        operator = _COMPARISONS.get(type(node.ops[0]))
        _require(operator is not None, "unsupported comparison operator")
        return ("cmp", operator, _expression(node.left), _expression(node.comparators[0]))
    if isinstance(node, ast.UnaryOp):
        _require(isinstance(node.op, ast.Not), "unsupported unary operation")
        return ("not", _expression(node.operand))
    if isinstance(node, ast.BoolOp):
        operator = {ast.And: "and", ast.Or: "or"}.get(type(node.op))
        _require(operator is not None and len(node.values) >= 2, "unsupported boolean operation")
        left = _expression(node.values[0])
        # Left fold keeps evaluation order and short circuiting for typed bools.
        for right in node.values[1:]:
            left = ("bool", operator, left, _expression(right))
        return left
    raise ValueError(f"outside ordered Python profile: unsupported expression {type(node).__name__}")


def _block(nodes):
    return tuple(_statement(node) for node in nodes)


def _statement(node):
    if isinstance(node, ast.AnnAssign):
        _require(node.simple == 1 and node.value is not None, "typed declaration must have an initializer")
        return ("let", _name(node.target), _annotation(node.annotation), _expression(node.value))
    if isinstance(node, ast.Assign):
        _require(len(node.targets) == 1 and node.type_comment is None, "expected one assignment target")
        return ("set", _name(node.targets[0]), _expression(node.value))
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        call = node.value
        _require(isinstance(call.func, ast.Attribute) and call.func.attr == "append"
                 and len(call.args) == 1 and not call.keywords, "only list append is a statement call")
        return ("append", _name(call.func.value), _expression(call.args[0]))
    if isinstance(node, ast.For):
        _require(not node.orelse and node.type_comment is None, "unsupported for-loop clause")
        return ("for", _name(node.target), _expression(node.iter), _block(node.body))
    if isinstance(node, ast.If):
        return ("if", _expression(node.test), _block(node.body), _block(node.orelse))
    if isinstance(node, ast.Return):
        _require(node.value is not None, "return requires an expression")
        return ("return", _expression(node.value))
    raise ValueError(f"outside ordered Python profile: unsupported statement {type(node).__name__}")


def _function(node):
    _require(isinstance(node, ast.FunctionDef), "module must contain only functions")
    args = node.args
    _require(not (node.decorator_list or getattr(node, "type_params", ())
                  or node.type_comment or args.posonlyargs or args.kwonlyargs or args.vararg
                  or args.kwarg or args.defaults or args.kw_defaults), "unsupported function interface")
    _require(all(arg.type_comment is None for arg in args.args), "parameter type comments")
    params = tuple((arg.arg, _annotation(arg.annotation)) for arg in args.args)
    return Function(name=node.name, args=params, returns=_annotation(node.returns), body=_block(node.body))


def parse_python(source: str) -> Program:
    """Translate the whole admitted function-only module into validated IR."""
    _require(isinstance(source, str), "source must be text")
    try:
        _require(all(token.string.isascii() for token in tokenize.generate_tokens(io.StringIO(source).readline)
                     if token.type == tokenize.NAME), "non-ASCII identifier spelling")
        module = ast.parse(source, type_comments=True)
        # CPython's compiler checks syntactic context such as duplicate argument
        # names; no resulting object is executed.
        compile(module, "<ordered-python>", "exec")
    except (SyntaxError, ValueError, tokenize.TokenError) as exc:
        raise ValueError(f"outside ordered Python profile: invalid source: {exc}") from exc
    _require(not module.type_ignores, "type-ignore directives")
    program = Program(functions=tuple(_function(node) for node in module.body))
    validate(program, forward_calls=True)
    return program


def _emit_expression(expr):
    kind, *fields = expr
    if kind == "var":
        return fields[0]
    if kind == "literal":
        return repr(fields[0])
    if kind == "list":
        return "[" + ", ".join(_emit_expression(item) for item in fields[0]) + "]"
    if kind == "len":
        return f"len({_emit_expression(fields[0])})"
    if kind == "call":
        name, args = fields
        return f"{name}({', '.join(_emit_expression(arg) for arg in args)})"
    if kind == "cmp":
        operator, left, right = fields
        return f"({_emit_expression(left)} {operator} {_emit_expression(right)})"
    if kind == "not":
        return f"(not {_emit_expression(fields[0])})"
    if kind == "bool":
        operator, left, right = fields
        return f"({_emit_expression(left)} {operator} {_emit_expression(right)})"
    raise ValueError(f"outside ordered Python profile: unsupported IR expression {kind}")


def _emit_block(body, level):
    pad = "    " * level
    lines = []
    for stmt in body:
        kind, *fields = stmt
        if kind == "let":
            name, annotation, expr = fields
            lines.append(f"{pad}{name}: {annotation} = {_emit_expression(expr)}")
        elif kind == "set":
            name, expr = fields
            lines.append(f"{pad}{name} = {_emit_expression(expr)}")
        elif kind == "append":
            name, expr = fields
            lines.append(f"{pad}{name}.append({_emit_expression(expr)})")
        elif kind == "for":
            name, expr, nested = fields
            lines.append(f"{pad}for {name} in {_emit_expression(expr)}:")
            lines.extend(_emit_block(nested, level + 1))
        elif kind == "if":
            test, yes, no = fields
            lines.append(f"{pad}if {_emit_expression(test)}:")
            lines.extend(_emit_block(yes, level + 1))
            if no:
                lines.append(f"{pad}else:")
                lines.extend(_emit_block(no, level + 1))
        elif kind == "return":
            lines.append(f"{pad}return {_emit_expression(fields[0])}")
        else:
            raise ValueError(f"outside ordered Python profile: unsupported IR statement {kind}")
    return lines


def emit_python(program: Program) -> str:
    """Emit ordinary typed Python functions; validate before producing source."""
    validate(program, forward_calls=True)
    functions = []
    for fn in program.functions:
        args = ", ".join(f"{name}: {typ}" for name, typ in fn.args)
        head = f"def {fn.name}({args}) -> {fn.returns}:"
        functions.append("\n".join([head, *_emit_block(fn.body, 1)]))
    return "\n\n\n".join(functions) + "\n"
# ratios: loc_comments=164:10 imports_exports=4:2 calls_definitions=86:11
