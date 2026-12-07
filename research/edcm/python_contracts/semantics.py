"""Evaluate admitted, flat Python function modules over bounded trees of built-in values.

Each invocation has fresh frames and a shared work budget. Imported modules,
I/O, dynamic calls and recursive helper graphs have no execution path here.
The qualification's CPython reference runs separately.
"""

import ast
from itertools import islice

from .admission import admit
from .profile import (BINARY, COMPARE, DICT_VALUES, ERRORS, INSTANCE_TYPES, MAX_BITS,
                      MAX_CALL_DEPTH, MAX_DEPTH, MAX_SOURCE, MAX_STEPS, MAX_TEXT,
                      MAX_VALUES, SEQUENCES, UNARY, MissingEntry, Unsupported, checked, value_tree)


def _binary(op, a, b):
    if type(a) is set or type(b) is set:
        raise Unsupported("set arithmetic outside profile")
    if isinstance(op, ast.Mod) and type(a) is str:
        raise Unsupported("percent string formatting outside profile")
    if isinstance(op, ast.Mult):
        seq, times = (a, b) if type(a) in SEQUENCES else (b, a)
        if type(seq) in SEQUENCES and type(times) in (bool, int):
            limit = MAX_TEXT if type(seq) is str else MAX_VALUES
            if abs(times) > MAX_TEXT or len(seq) * max(times, 0) > limit:
                raise Unsupported("sequence repetition exceeds profile")
    return checked(BINARY[type(op)](a, b))


def _orders_set(value):
    # Sequence ordering can invoke the subset comparison on nested set elements.
    if type(value) in (list, tuple):
        return any(_orders_set(item) for item in value)
    return type(value) is set


def _iterate(obj):
    # Sets are admitted for membership, length and equality. Their iteration order
    # cannot be a deterministic observation. dict_values retains live insertion order.
    if type(obj) not in (*SEQUENCES, dict, DICT_VALUES):
        raise Unsupported("iteration requires an ordered built-in collection")
    try:
        yield from obj
    except RuntimeError as exc:
        raise Unsupported("collection changed during iteration") from exc


def _signature_key(key):
    """Signatures consist of strings or nested tuples of strings."""
    if type(key) is tuple:
        return all(_signature_key(part) for part in key)
    return type(key) is str


def _collect(items):
    result = list(islice(items, MAX_VALUES + 1))
    return checked(result)


_FALLTHROUGH = object()


class Frame:
    def __init__(self, values, *, comprehension=False):
        self.values = values
        self.comprehension = comprehension
        self.writable = set()

    def bind(self, target, value, *, fresh=False):
        if isinstance(target, ast.Name):
            self.values[target.id] = value
            if fresh:
                self.writable.add(target.id)
            else:
                self.writable.discard(target.id)
            return
        # Delegate Python's pair-unpacking order and exception wording for exact built-ins.
        first, second = _iterate(value)
        self.bind(target.elts[0], first)
        self.bind(target.elts[1], second)

    def accumulator(self, name, kind):
        if name not in self.writable or type(self.values[name]) is not kind:
            raise Unsupported("updates require a locally constructed list or dictionary")
        return self.values[name]


class Execution:
    def __init__(self, functions):
        self.functions = functions
        self.steps = MAX_STEPS
        self.depth = 0

    def step(self):
        self.steps -= 1
        if self.steps < 0:
            raise Unsupported("execution step budget exhausted")

    def call(self, name, args, *, entry=False):
        fn = self.functions[name]
        required = len(fn.params) - len(fn.defaults)
        _check_arity(name, fn.params, required, len(args))
        if self.depth >= MAX_CALL_DEPTH:
            raise Unsupported("helper depth exceeds profile")
        self.depth += 1
        try:
            check = value_tree if entry else checked
            values = check(args + fn.defaults[len(args) - required:])
            frame = Frame(dict(zip(fn.params, values)))
            result = self.body(fn.body, frame)
            return None if result is _FALLTHROUGH else checked(result)
        finally:
            self.depth -= 1

    def rows(self, node, outer):
        generators = node.generators
        # Python evaluates the first iterable in the enclosing scope. Subsequent
        # iterables, filters and the element share the private target bindings.
        first = _iterate(self.expression(generators[0].iter, outer))
        scope = Frame(outer.values.copy(), comprehension=True)
        for gen in generators:
            scope.values.pop(gen.target.id, None)

        def walk(index, items):
            gen = generators[index]
            for item in items:
                self.step()
                scope.bind(gen.target, item)
                if all(self.expression(test, scope) for test in gen.ifs):
                    if index + 1 == len(generators):
                        yield scope
                    else:
                        child = generators[index + 1]
                        yield from walk(index + 1, _iterate(self.expression(child.iter, scope)))
        yield from walk(0, first)

    def expression(self, node, frame):
        self.step()

        def read(n):
            return self.expression(n, frame)

        match node:
            case ast.Name(id=name):
                if name not in frame.values:
                    if frame.comprehension:
                        raise Unsupported("unbound comprehension variable outside profile")
                    raise UnboundLocalError(f"cannot access local variable '{name}' where it is not associated with a value")
                return checked(frame.values[name])
            case ast.Constant(value=value):
                return value
            case ast.List(elts=items):
                def elements():
                    for item in items:
                        if isinstance(item, ast.Starred):
                            yield from _iterate(read(item.value))
                        else:
                            yield read(item)
                return _collect(elements())
            case ast.Tuple(elts=items):
                return checked(tuple(read(n) for n in items))
            case ast.Dict(keys=keys, values=values):
                return checked({key.value: read(v) for key, v in zip(keys, values)})
            case ast.ListComp(elt=element):
                return _collect(self.expression(element, scope) for scope in self.rows(node, frame))
            case ast.DictComp(key=key, value=value):
                result = {}
                for scope in self.rows(node, frame):
                    k = self.expression(key, scope)
                    v = self.expression(value, scope)
                    if not _signature_key(k):
                        raise Unsupported("dictionary comprehension requires a string signature")
                    result[k] = v
                    if len(result) > MAX_VALUES:
                        raise Unsupported("collection exceeds profile")
                return checked(result)
            case ast.JoinedStr(values=parts):
                pieces = []
                for part in parts:
                    piece = part.value if isinstance(part, ast.Constant) else read(part.value)
                    if type(piece) is not str:
                        raise Unsupported("interpolation requires a string")
                    pieces.append(piece)
                return checked("".join(pieces))
            case ast.BinOp(left=a, op=op, right=b):
                return _binary(op, read(a), read(b))
            case ast.UnaryOp(op=op, operand=a):
                return checked(UNARY[type(op)](read(a)))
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
                for op, other in zip(ops, rest):
                    rhs = read(other)
                    if isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) and (_orders_set(lhs) or _orders_set(rhs)):
                        raise Unsupported("set ordering outside profile")
                    if not COMPARE[type(op)](lhs, rhs):
                        return False
                    lhs = rhs
                return True
            case ast.Subscript(value=obj, slice=index):
                return read(obj)[read(index)]
            case ast.Call(func=ast.Name(id=name), args=args) if name in self.functions:
                return self.call(name, tuple(read(arg) for arg in args))
            case ast.Call(func=ast.Name(id="len"), args=[arg]):
                return len(read(arg))
            case ast.Call(func=ast.Name(id="isinstance"), args=[arg, cls]):
                return isinstance(read(arg), INSTANCE_TYPES[cls.id])
            case ast.Call(func=ast.Name(id="set"), args=[arg]):
                items = _iterate(read(arg))
                result = set()
                for item in items:
                    self.step()
                    if type(item) is not str:
                        raise Unsupported("set construction requires strings")
                    result.add(item)
                return checked(result)
            case ast.Call(func=ast.Name(id=name), args=[ast.GeneratorExp() as gen]):
                items = (self.expression(gen.elt, scope) for scope in self.rows(gen, frame))
                if name == "any":
                    return any(items)
                if name == "all":
                    return all(items)
                if name == "tuple":
                    return tuple(_collect(items))
                raise Unsupported("unhandled generator consumer")
            case ast.Call(func=ast.Attribute(value=obj, attr=attr), args=args):
                # Static admission whitelists the three methods. Lookup precedes arguments.
                method = getattr(read(obj), attr)
                return checked(method(*(read(arg) for arg in args)))
        raise Unsupported("unhandled expression")

    def body(self, body, frame):
        def read(node):
            return self.expression(node, frame)

        for stmt in body:
            self.step()
            match stmt:
                case ast.Assign(targets=[ast.Subscript(value=ast.Name(id=name), slice=key)], value=expr):
                    value = read(expr)
                    target = frame.accumulator(name, dict)
                    k = read(key)
                    if type(k) is not str:
                        raise Unsupported("dictionary updates require a string key")
                    target[k] = value
                    checked(target)
                case ast.Assign(targets=[target], value=expr):
                    frame.bind(target, read(expr), fresh=isinstance(expr, (ast.List, ast.Dict)))
                case ast.Expr(value=ast.Call(func=ast.Attribute(value=ast.Name(id=name), attr="append"), args=[arg])):
                    target = frame.accumulator(name, list)
                    target.append(read(arg))
                    checked(target)
                case ast.Return(value=expr):
                    return None if expr is None else read(expr)
                case ast.If(test=test, body=yes, orelse=no):
                    result = self.body(yes if read(test) else no, frame)
                    if result is not _FALLTHROUGH:
                        return result
                case ast.For(target=target, iter=items, body=statements):
                    for item in _iterate(read(items)):
                        self.step()
                        frame.bind(target, item)
                        result = self.body(statements, frame)
                        if result is not _FALLTHROUGH:
                            return result
                case ast.Raise(exc=ast.Call(func=ast.Name(id=name), args=args)):
                    raise ERRORS[name](*(value_tree(read(arg)) for arg in args))
                case ast.Pass():
                    pass
                case _:
                    raise Unsupported("unhandled statement")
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
    """Admit a whole module once; each invocation receives new frames and a fresh budget."""
    functions = admit(source)
    if type(function) is not str:
        raise Unsupported("entry point name must be a string")
    if function not in functions:
        raise MissingEntry(function)

    def invoke(args: tuple):
        if type(args) is not tuple:
            raise Unsupported("supply positional arguments as a tuple")
        try:
            return value_tree(Execution(functions).call(function, args, entry=True))
        except RecursionError as exc:
            raise Unsupported("evaluation nesting exceeds profile") from exc

    return invoke


def evaluate(source: str, function: str, args: tuple):
    return prepare(source, function)(args)
