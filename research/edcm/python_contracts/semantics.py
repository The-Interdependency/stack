"""Bounded interpreter for the Stack Python contract experiment.

Input is a flat module of ordinary, undecorated functions. The interpreter
admits the whole module before calling one named function. Its values are
exact built-in None/bool/int/str/list/tuple/dict, with string dictionary keys. Dictionary displays require literal string keys.
Branches, short-circuit operators and chained comparisons follow Python order.
Unsupported syntax or resource bounds raise Unsupported. Real exceptions
raised by the admitted operations propagate to the contract comparator.

AST parsing and built-in scalar operations come from the host Python. This
route neither compiles a target to executable bytecode nor calls its functions.
"""

import ast
import operator


class Unsupported(Exception):
    """The program, inputs or an intermediate value exceed this profile."""


class MissingEntry(LookupError):
    """An admitted module does not define the requested function."""


MAX_SOURCE = 16_384
MAX_AST = 1024
MAX_DEPTH = 48
MAX_VALUES = 2048
MAX_TEXT = 8192
MAX_BITS = 256
BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
          ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
UNARY = {ast.Not: operator.not_, ast.UAdd: operator.pos, ast.USub: operator.neg}
COMPARE = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
           ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
           ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}
ERRORS = {"ValueError": ValueError, "TypeError": TypeError}
RESERVED = {"len", "__debug__", *ERRORS}
SEQUENCES = (str, list, tuple)


def _value(value):
    """Bound expanded trees, including aliases/cycles, before built-in dispatch."""
    left = MAX_VALUES
    chars = MAX_TEXT
    pending = [(value, 0)]
    while pending:
        item, depth = pending.pop()
        left -= 1
        if left < 0 or depth > MAX_DEPTH:
            raise Unsupported("value tree exceeds profile")
        kind = type(item)
        if kind is str:
            chars -= len(item)
            if chars < 0:
                raise Unsupported("text exceeds profile")
        elif kind is int:
            if item.bit_length() > MAX_BITS:
                raise Unsupported("integer exceeds profile")
        elif kind is tuple or kind is list or kind is dict:
            size = len(item) * (2 if kind is dict else 1)
            if size + len(pending) > left:
                raise Unsupported("collection exceeds profile")
            if kind is dict:
                if any(type(key) is not str for key in item):
                    raise Unsupported("dictionary keys must be strings")
                children = (value for pair in item.items() for value in pair)
            else:
                children = item
            pending.extend((child, depth + 1) for child in children)
        elif kind is not bool and item is not None:
            raise Unsupported("value type outside profile")
    return value


def _is_doc(node):
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and type(node.value.value) is str


def _without_doc(body):
    return body[1:] if body and _is_doc(body[0]) else body


def _admit_expression(node, locals_):
    match node:
        case ast.Name(id=name) if name in locals_:
            return
        case ast.Constant(value=value):
            _value(value)
            return
        case ast.List(elts=items) | ast.Tuple(elts=items):
            children = items
        case ast.Dict(keys=keys, values=values) if all(
                isinstance(key, ast.Constant) and type(key.value) is str for key in keys):
            children = [*keys, *values]
        case ast.BinOp(op=op, left=a, right=b) if type(op) in BINARY:
            children = (a, b)
        case ast.UnaryOp(op=op, operand=a) if type(op) in UNARY:
            children = (a,)
        case ast.BoolOp(op=ast.And() | ast.Or(), values=children):
            pass
        case ast.IfExp(test=test, body=a, orelse=b):
            children = (test, a, b)
        case ast.Compare(left=first, ops=ops, comparators=rest) if all(type(op) in COMPARE for op in ops):
            children = (first, *rest)
        case ast.Subscript(value=obj, slice=index):
            children = (obj, index)
        case ast.Call(func=ast.Name(id="len"), args=[arg], keywords=[]):
            children = (arg,)
        case ast.Call(func=ast.Attribute(value=obj, attr="get"), args=args, keywords=[]) if len(args) in (1, 2):
            children = (obj, *args)
        case _:
            raise Unsupported(f"expression outside profile: {type(node).__name__}")
    for child in children:
        _admit_expression(child, locals_)


def _admit_body(body, locals_):
    for stmt in body:
        match stmt:
            case ast.Assign(targets=[ast.Name()], value=expr) | ast.Return(value=expr) if expr is not None:
                _admit_expression(expr, locals_)
            case ast.Return(value=None) | ast.Pass():
                pass
            case ast.If(test=test, body=yes, orelse=no):
                _admit_expression(test, locals_)
                _admit_body(yes, locals_)
                _admit_body(no, locals_)
            case ast.Raise(exc=ast.Call(func=ast.Name(id=name), args=args, keywords=[]), cause=None) if name in ERRORS and len(args) <= 1:
                for arg in args:
                    _admit_expression(arg, locals_)
            case _:
                raise Unsupported(f"statement outside profile: {type(stmt).__name__}")


def _default(node):
    match node:
        case ast.Constant(value=value) if value is None or type(value) in (bool, int, str):
            return _value(value)
        case ast.UnaryOp(op=ast.USub() | ast.UAdd() as op, operand=ast.Constant(value=n)) if type(n) is int:
            return _value(UNARY[type(op)](n))
        case _:
            raise Unsupported("default must be an immutable scalar literal")


def _admit(source):
    if type(source) is not str or len(source) > MAX_SOURCE:
        raise Unsupported("source exceeds profile")
    try:
        tree = ast.parse(source, mode="exec", feature_version=(3, 12))
    except (ValueError, SyntaxError, RecursionError, OverflowError) as exc:
        raise Unsupported("source could not be parsed") from exc
    pending = [(tree, 0)]
    count = 0
    while pending:
        node, depth = pending.pop()
        count += 1
        if depth > MAX_DEPTH or count > MAX_AST:
            raise Unsupported("syntax tree exceeds profile")
        pending.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
    functions = {}
    for fn in _without_doc(tree.body):
        if not isinstance(fn, ast.FunctionDef):
            raise Unsupported("module may only declare functions")
        a = fn.args
        params = [arg.arg for arg in a.args]
        if (fn.decorator_list or fn.returns or getattr(fn, "type_params", ()) or
                a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or
                any(arg.annotation for arg in a.args) or len(set(params)) != len(params)):
            raise Unsupported("function declaration outside profile")
        locals_ = set(params) | {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        if fn.name == "__builtins__":
            raise Unsupported("module-level __builtins__ rebinding alters later function lookup")
        if fn.name in RESERVED or fn.name in functions or locals_ & RESERVED:
            raise Unsupported("duplicate declaration or shadowed primitive")
        _admit_body(_without_doc(fn.body), locals_)
        functions[fn.name] = (fn, tuple(_default(node) for node in a.defaults))
    return functions


def _binary(op, a, b):
    if isinstance(op, ast.Mod) and type(a) is str:
        raise Unsupported("percent string formatting outside profile")
    if isinstance(op, ast.Mult):
        seq, times = (a, b) if type(a) in SEQUENCES else (b, a)
        if type(seq) in SEQUENCES and type(times) in (bool, int):
            limit = MAX_TEXT if type(seq) is str else MAX_VALUES
            if abs(times) > MAX_TEXT or len(seq) * max(times, 0) > limit:
                raise Unsupported("sequence repetition exceeds profile")
    return _value(BINARY[type(op)](a, b))


def _expression(node, env):
    def read(n):
        return _expression(n, env)

    match node:
        case ast.Name(id=name):
            if name not in env:
                raise UnboundLocalError(f"cannot access local variable '{name}' where it is not associated with a value")
            return env[name]
        case ast.Constant(value=value):
            return value
        case ast.List(elts=items):
            return _value([read(n) for n in items])
        case ast.Tuple(elts=items):
            return _value(tuple(read(n) for n in items))
        case ast.Dict(keys=keys, values=values):
            return _value({read(k): read(v) for k, v in zip(keys, values)})
        case ast.BinOp(left=a, op=op, right=b):
            return _binary(op, read(a), read(b))
        case ast.UnaryOp(op=op, operand=a):
            return _value(UNARY[type(op)](read(a)))
        case ast.BoolOp(op=op, values=values):
            for child in values:
                value = read(child)
                if bool(value) == isinstance(op, ast.Or):
                    break
            return value
        case ast.IfExp(test=test, body=a, orelse=b):
            return read(a) if read(test) else read(b)
        case ast.Compare(left=first, ops=ops, comparators=rest):
            lhs = read(first)
            for op, node in zip(ops, rest):
                rhs = read(node)
                if not COMPARE[type(op)](lhs, rhs):
                    return False
                lhs = rhs
            return True
        case ast.Subscript(value=obj, slice=index):
            return read(obj)[read(index)]
        case ast.Call(func=ast.Name(id="len"), args=[arg]):
            return len(read(arg))
        case ast.Call(func=ast.Attribute(value=obj, attr="get"), args=args):
            # Lookup precedes argument evaluation in Python.
            method = read(obj).get
            return method(*(read(arg) for arg in args))
    raise Unsupported("unhandled expression")


_FALLTHROUGH = object()


def _body(body, env):
    for stmt in body:
        match stmt:
            case ast.Assign(targets=[ast.Name(id=name)], value=expr):
                env[name] = _expression(expr, env)
            case ast.Return(value=expr):
                return None if expr is None else _expression(expr, env)
            case ast.If(test=test, body=yes, orelse=no):
                result = _body(yes if _expression(test, env) else no, env)
                if result is not _FALLTHROUGH:
                    return result
            case ast.Raise(exc=ast.Call(func=ast.Name(id=name), args=args)):
                raise ERRORS[name](*(_expression(arg, env) for arg in args))
    return _FALLTHROUGH


def _check_arity(function, params, required, given):
    maximum = len(params)
    if given < required:
        names = [repr(name) for name in params[given:required]]
        count = len(names)
        if count == 1:
            detail = names[0]
        elif count == 2:
            detail = " and ".join(names)
        else:
            detail = ", ".join(names[:-1]) + ", and " + names[-1]
        noun = "argument" if count == 1 else "arguments"
        raise TypeError(f"{function}() missing {count} required positional {noun}: {detail}")
    if given > maximum:
        expected = str(maximum) if required == maximum else f"from {required} to {maximum}"
        noun = "argument" if required == maximum == 1 else "arguments"
        verb = "was" if given == 1 else "were"
        raise TypeError(f"{function}() takes {expected} positional {noun} but {given} {verb} given")


def prepare(source: str, function: str):
    """Admit a whole module once; return a callable taking a positional-argument tuple."""
    functions = _admit(source)
    if type(function) is not str:
        raise Unsupported("entry point name must be a string")
    if function not in functions:
        raise MissingEntry(function)
    fn, defaults = functions[function]
    params = tuple(arg.arg for arg in fn.args.args)
    required = len(params) - len(defaults)
    body = _without_doc(fn.body)

    def invoke(args: tuple):
        if type(args) is not tuple:
            raise Unsupported("supply positional arguments as a tuple")
        _check_arity(function, params, required, len(args))
        values = _value(args + defaults[len(args) - required:])
        value = _body(body, dict(zip(params, values)))
        return None if value is _FALLTHROUGH else value

    return invoke


def evaluate(source: str, function: str, args: tuple):
    """Admit and invoke a function once; use prepare for repeated inputs."""
    return prepare(source, function)(args)
