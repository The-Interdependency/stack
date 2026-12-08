"""Static, whole-module admission. A dead branch cannot hide an unsupported operation."""

import ast
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter

from .profile import (BINARY, COMPARE, ERRORS, INSTANCE_TYPES, MAX_AST, MAX_DEPTH,
                      MAX_SOURCE, RESERVED, UNARY, Unsupported, value_tree)


def without_doc(body):
    first = body[0] if body else None
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and type(first.value.value) is str:
        return body[1:]
    return body


@dataclass
class Function:
    params: tuple
    defaults: tuple
    body: list


def _names(target):
    if isinstance(target, ast.Name):
        return (target.id,)
    if isinstance(target, ast.Tuple) and len(target.elts) == 2 and all(isinstance(n, ast.Name) for n in target.elts):
        return tuple(n.id for n in target.elts)
    raise Unsupported("binding requires a name or a pair of names")


def _bindings(body, locals_, accumulators):
    # Comprehension targets have a separate scope. Only statement bindings live here.
    for stmt in body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if not isinstance(target, ast.Subscript):
                    locals_.update(_names(target))
                    if isinstance(target, ast.Name) and isinstance(stmt.value, (ast.List, ast.Dict)):
                        accumulators.add((target.id, type(stmt.value)))
        if isinstance(stmt, ast.For):
            locals_.update(_names(stmt.target))
        if isinstance(stmt, (ast.If, ast.For)):
            _bindings(stmt.body, locals_, accumulators)
            _bindings(stmt.orelse, locals_, accumulators)


class Admission:
    def __init__(self, functions, accumulators):
        self.functions = functions
        self.accumulators = accumulators
        self.calls = set()

    def comprehension(self, node, outer):
        targets = set()
        for generator in node.generators:
            if generator.is_async or not isinstance(generator.target, ast.Name):
                raise Unsupported("comprehension requires a synchronous name binding")
            targets.add(generator.target.id)
        if targets & RESERVED:
            raise Unsupported("shadowed primitive in comprehension")
        # Even a later target shadows an outer binding throughout the private scope.
        # Python evaluates only the first iterable in the enclosing scope.
        scope = outer | targets
        for index, generator in enumerate(node.generators):
            self.expression(generator.iter, scope if index else outer)
            for predicate in generator.ifs:
                self.expression(predicate, scope)
        for element in ((node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,)):
            self.expression(element, scope)

    def expression(self, node, scope):
        match node:
            case ast.Name(id=name) if name in scope:
                return
            case ast.Constant(value=value):
                value_tree(value)
                return
            case ast.List(elts=items):
                children = [n.value if isinstance(n, ast.Starred) else n for n in items]
            case ast.Tuple(elts=children):
                pass
            case ast.Dict(keys=keys, values=children) if all(
                    isinstance(key, ast.Constant) and type(key.value) is str for key in keys):
                for key in keys:
                    value_tree(key.value)
            case ast.ListComp() | ast.DictComp():
                self.comprehension(node, scope)
                return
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
            case ast.JoinedStr(values=parts):
                for part in parts:
                    if isinstance(part, ast.Constant) and type(part.value) is str:
                        value_tree(part.value)
                    elif (isinstance(part, ast.FormattedValue) and part.conversion == -1
                          and part.format_spec is None and isinstance(part.value, ast.Name)):
                        self.expression(part.value, scope)
                    else:
                        raise Unsupported("formatting requires a plain string name")
                return
            case ast.Call(func=ast.Name(id=name), args=args, keywords=[]) if name not in scope:
                if name in self.functions:
                    self.calls.add(name)
                    children = args
                elif name in ("any", "all", "tuple") and len(args) == 1 and isinstance(args[0], ast.GeneratorExp):
                    self.comprehension(args[0], scope)
                    return
                elif name in ("set", "len") and len(args) == 1:
                    children = args
                elif (name == "isinstance" and len(args) == 2 and isinstance(args[1], ast.Name)
                      and args[1].id in INSTANCE_TYPES and args[1].id not in (scope | self.functions)):
                    children = args[:1]
                else:
                    raise Unsupported(f"call outside profile: {name}")
            case ast.Call(func=ast.Attribute(value=obj, attr=attr), args=args, keywords=[]) if (
                    attr == "get" and len(args) in (1, 2) or attr in ("strip", "values") and not args):
                children = (obj, *args)
            case _:
                raise Unsupported(f"expression outside profile: {type(node).__name__}")
        for child in children:
            self.expression(child, scope)

    def body(self, body, scope):
        for stmt in body:
            match stmt:
                case ast.Assign(targets=[target], value=expr):
                    self.expression(expr, scope)
                    if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name):
                        if (target.value.id, ast.Dict) not in self.accumulators:
                            raise Unsupported("dictionary write requires a local dictionary display")
                        self.expression(target, scope)
                    else:
                        _names(target)
                case ast.Expr(value=ast.Call(func=ast.Attribute(value=ast.Name() as obj, attr="append"),
                                             args=[arg], keywords=[])):
                    if (obj.id, ast.List) not in self.accumulators:
                        raise Unsupported("append requires a local list display")
                    self.expression(obj, scope)
                    self.expression(arg, scope)
                case ast.Return(value=expr) if expr is not None:
                    self.expression(expr, scope)
                case ast.Return(value=None) | ast.Pass():
                    pass
                case ast.If(test=test, body=yes, orelse=no):
                    self.expression(test, scope)
                    self.body(yes, scope)
                    self.body(no, scope)
                case ast.For(target=target, iter=items, body=statements, orelse=[]):
                    _names(target)
                    self.expression(items, scope)
                    self.body(statements, scope)
                case ast.Raise(exc=ast.Call(func=ast.Name(id=name), args=args, keywords=[]), cause=None) if (
                        name in ERRORS and len(args) <= 1):
                    for arg in args:
                        self.expression(arg, scope)
                case _:
                    raise Unsupported(f"statement outside profile: {type(stmt).__name__}")


def _default(node):
    match node:
        case ast.Constant(value=value) if value is None or type(value) in (bool, int, str):
            return value_tree(value)
        case ast.UnaryOp(op=ast.USub() | ast.UAdd() as op, operand=ast.Constant(value=n)) if type(n) is int:
            return value_tree(UNARY[type(op)](n))
        case _:
            raise Unsupported("default must be an immutable scalar literal")


def admit(source):
    if type(source) is not str or len(source) > MAX_SOURCE:
        raise Unsupported("source exceeds profile")
    try:
        tree = ast.parse(source, mode="exec", feature_version=(3, 12))
    except (ValueError, SyntaxError, RecursionError, OverflowError) as exc:
        raise Unsupported("source could not be parsed") from exc
    definitions = without_doc(tree.body)
    if any(not isinstance(fn, ast.FunctionDef) for fn in definitions):
        raise Unsupported("module may only declare functions")
    pending = [(tree, 0)]
    count = 0
    while pending:
        node, depth = pending.pop()
        count += 1
        if depth > MAX_DEPTH or count > MAX_AST:
            raise Unsupported("syntax tree exceeds profile")
        pending.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
    functions = {}
    for fn in definitions:
        a = fn.args
        params = tuple(arg.arg for arg in a.args)
        if (fn.decorator_list or fn.returns or getattr(fn, "type_params", ()) or
                a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or
                any(arg.annotation for arg in a.args) or len(set(params)) != len(params)):
            raise Unsupported("function declaration outside profile")
        if fn.name in RESERVED or fn.name == "__builtins__" or fn.name in functions:
            raise Unsupported("duplicate declaration or shadowed primitive")
        functions[fn.name] = Function(params, tuple(_default(n) for n in a.defaults), without_doc(fn.body))
    graph = {}
    for name, fn in functions.items():
        scope, accumulators = set(fn.params), set()
        _bindings(fn.body, scope, accumulators)
        if scope & RESERVED:
            raise Unsupported("shadowed primitive")
        checker = Admission(set(functions), accumulators)
        checker.body(fn.body, scope)
        graph[name] = checker.calls
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        raise Unsupported("recursive helper calls outside profile") from exc
    return functions
