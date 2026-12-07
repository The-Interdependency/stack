"""Execute an admitted module in a declared, effect-observable process environment.

``execute_program(source, ProcessEnvironment(...))`` interprets the recovered
source; it never compiles or executes target Python in the host. Explicit
versioned runtime capabilities supply library and process operations. The
existing function-only evaluator and its admission rules remain unchanged.
"""

import ast
from itertools import islice

from .program_admission import EXCEPTIONS, admit_program
from .program_runtime import (Capability, FunctionRef, ProcessEnvironment, ProgramExit,
                              ProgramRuntime, PROGRAM_EXCEPTION_TYPES)
from .profile import (BINARY, COMPARE, INSTANCE_TYPES, MAX_CALL_DEPTH, MAX_TEXT,
                      MAX_VALUES, UNARY, Unsupported)
from .semantics import (Execution, Frame, _FALLTHROUGH, _check_arity, _iterate,
                        _orders_set, _signature_key)


# === CONTRACTS ===
# id: program_ordered_initialization
#   given: an admitted module and declared process environment
#   then: globals, imports and function definitions become available only in execution order
# id: program_control_and_effects
#   given: admitted calls, errors, handlers, cleanup and process termination
#   then: interpreted control determines typed observable effects and preserves exception binding lifetime
# id: program_refusal_noninterference
#   given: an exhausted profile or unsupported operation
#   then: Unsupported escapes the program rather than becoming a catchable error or successful exit
# === END CONTRACTS ===

class ProgramFrame(Frame):
    def __init__(self, values, *, local_names=(), module=False, comprehension=False):
        super().__init__(values, comprehension=comprehension)
        self.local_names = set(local_names)
        self.module = module


class ProgramExecution(Execution):
    def __init__(self, plan, runtime):
        super().__init__(plan.functions)
        self.plan = plan
        self.runtime = runtime
        self.globals = {"__name__": "__main__", "__doc__": plan.doc}
        self.active_exceptions = []

    def checked(self, value):
        if type(value) in (*EXCEPTIONS.values(), ProgramExit):
            self.runtime.checked_value(value.args)
            return value
        return self.runtime.checked_value(value)

    def resolve_name(self, name, frame):
        if name in frame.values:
            return self.checked(frame.values[name])
        if name in frame.local_names and (frame.comprehension or not frame.module):
            if frame.comprehension:
                raise Unsupported("unbound comprehension variable outside program profile")
            raise UnboundLocalError(f"cannot access local variable '{name}' where it is not associated with a value")
        if name in self.globals:
            return self.checked(self.globals[name])
        if name in EXCEPTIONS:
            return EXCEPTIONS[name]
        if name in INSTANCE_TYPES:
            return INSTANCE_TYPES[name]
        raise NameError(f"name '{name}' is not defined")

    def call(self, name, args, *, entry=False):
        if name not in self.globals or type(self.globals[name]) is not FunctionRef:
            raise NameError(f"name '{name}' is not defined")
        fn = self.functions[name]
        required = len(fn.params) - len(fn.defaults)
        _check_arity(name, fn.params, required, len(args))
        if self.depth >= MAX_CALL_DEPTH:
            raise Unsupported("helper depth exceeds profile")
        self.depth += 1
        try:
            values = self.checked(args + fn.defaults[len(args) - required:])
            frame = ProgramFrame(dict(zip(fn.params, values)), local_names=self.plan.locals[name])
            result = self.body(fn.body, frame)
            return None if result is _FALLTHROUGH else self.checked(result)
        finally:
            self.depth -= 1

    def callback(self, reference, args):
        if type(reference) is not FunctionRef or reference.name not in self.functions:
            raise Unsupported("undeclared interpreted callback")
        return self.call(reference.name, args)

    def rows(self, node, outer):
        generators = node.generators
        first = _iterate(self.expression(generators[0].iter, outer))
        scope = ProgramFrame(outer.values.copy(), local_names=outer.local_names,
                             module=outer.module, comprehension=True)
        for gen in generators:
            scope.values.pop(gen.target.id, None)
            scope.local_names.add(gen.target.id)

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

    def collect(self, items):
        return self.checked(list(islice(items, MAX_VALUES + 1)))

    def _primitive_method(self, obj, attr, args):
        # Exact built-in receivers only: no user-defined attribute or method dispatch.
        if attr == "get" and type(obj) is dict:
            return self.checked(dict.get(obj, *args))
        if attr == "values" and type(obj) is dict:
            return self.checked(dict.values(obj, *args))
        if attr == "strip" and type(obj) is str:
            return self.checked(str.strip(obj, *args))
        raise Unsupported("data method receiver outside program profile")

    def _format(self, value):
        if type(value) in (str, bytes, bool, int, float, type(None)) or isinstance(value, BaseException):
            self.checked(value)
            return str(value)
        raise Unsupported("formatting requires a scalar or program exception")

    def expression(self, node, frame):
        self.step()

        def read(child):
            return self.expression(child, frame)

        match node:
            case ast.Name(id=name):
                return self.resolve_name(name, frame)
            case ast.Constant(value=value):
                return self.checked(value)
            case ast.Attribute(value=obj, attr=attr):
                return self.checked(self.runtime.attribute(read(obj), attr))
            case ast.List(elts=items):
                def elements():
                    for item in items:
                        if isinstance(item, ast.Starred):
                            yield from _iterate(read(item.value))
                        else:
                            yield read(item)
                return self.collect(elements())
            case ast.Tuple(elts=items):
                return self.checked(tuple(read(item) for item in items))
            case ast.Dict(keys=keys, values=values):
                return self.checked({key.value: read(value) for key, value in zip(keys, values)})
            case ast.ListComp(elt=element):
                return self.collect(self.expression(element, scope) for scope in self.rows(node, frame))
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
                return self.checked(result)
            case ast.JoinedStr(values=parts):
                return self.checked("".join(part.value if isinstance(part, ast.Constant)
                                             else self._format(read(part.value)) for part in parts))
            case ast.BinOp(left=a, op=op, right=b):
                left, right = read(a), read(b)
                if type(left) is set or type(right) is set:
                    raise Unsupported("set arithmetic outside profile")
                if type(left) in (Capability, FunctionRef) or type(right) in (Capability, FunctionRef):
                    raise Unsupported("capability arithmetic outside profile")
                if isinstance(op, ast.Mod) and type(left) in (str, bytes):
                    raise Unsupported("percent formatting outside profile")
                if isinstance(op, ast.Mult):
                    seq, times = (left, right) if type(left) in (str, bytes, list, tuple) else (right, left)
                    if type(seq) in (str, bytes, list, tuple) and type(times) in (bool, int):
                        limit = 131072 if type(seq) is bytes else MAX_TEXT if type(seq) is str else MAX_VALUES
                        if abs(times) > limit or len(seq) * max(times, 0) > limit:
                            raise Unsupported("sequence repetition exceeds profile")
                return self.checked(BINARY[type(op)](left, right))
            case ast.UnaryOp(op=op, operand=value):
                result = read(value)
                if type(result) in (Capability, FunctionRef):
                    raise Unsupported("capability unary operation outside profile")
                return self.checked(UNARY[type(op)](result))
            case ast.BoolOp(op=op, values=values):
                for value in values:
                    result = read(value)
                    if bool(result) == isinstance(op, ast.Or):
                        break
                return result
            case ast.IfExp(test=test, body=yes, orelse=no):
                return read(yes) if read(test) else read(no)
            case ast.Compare(left=first, ops=ops, comparators=rest):
                left = read(first)
                for op, other in zip(ops, rest):
                    right = read(other)
                    if type(left) in (Capability, FunctionRef) or type(right) in (Capability, FunctionRef):
                        raise Unsupported("capability comparison outside profile")
                    if isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) and (_orders_set(left) or _orders_set(right)):
                        raise Unsupported("set ordering outside profile")
                    if not COMPARE[type(op)](left, right):
                        return False
                    left = right
                return True
            case ast.Subscript(value=obj, slice=index):
                target, key = read(obj), read(index)
                if type(target) not in (str, bytes, list, tuple, dict):
                    raise Unsupported("subscript receiver outside profile")
                return self.checked(target[key])
            case ast.Call(func=ast.Name(id=name), args=args) if name in self.functions:
                reference = self.resolve_name(name, frame)
                if type(reference) is not FunctionRef:
                    raise Unsupported("shadowed function outside program profile")
                return self.call(reference.name, tuple(read(arg) for arg in args))
            case ast.Call(func=ast.Name(id=name), args=args) if name in EXCEPTIONS:
                values = self.checked(tuple(read(arg) for arg in args))
                if name == "SystemExit":
                    return ProgramExit(*values)
                return EXCEPTIONS[name](*values)
            case ast.Call(func=ast.Name(id="len"), args=[arg]):
                value = read(arg)
                if type(value) in (Capability, FunctionRef):
                    raise Unsupported("capability length outside profile")
                return len(value)
            case ast.Call(func=ast.Name(id="str"), args=[arg]):
                return self.checked(self._format(read(arg)))
            case ast.Call(func=ast.Name(id="isinstance"), args=[arg, cls]):
                return isinstance(read(arg), INSTANCE_TYPES[cls.id])
            case ast.Call(func=ast.Name(id="set"), args=[arg]):
                result = set()
                for item in _iterate(read(arg)):
                    self.step()
                    if type(item) is not str:
                        raise Unsupported("set construction requires strings")
                    result.add(item)
                return self.checked(result)
            case ast.Call(func=ast.Name(id=name), args=[ast.GeneratorExp() as gen]):
                items = (self.expression(gen.elt, scope) for scope in self.rows(gen, frame))
                if name == "any":
                    return any(items)
                if name == "all":
                    return all(items)
                if name == "tuple":
                    return self.checked(tuple(self.collect(items)))
                raise Unsupported("generator consumer outside profile")
            case ast.Call(func=ast.Attribute(value=obj, attr=attr), args=args, keywords=[]) if attr in ("get", "strip", "values"):
                receiver = read(obj)
                # Validate lookup before argument evaluation, matching Python's order.
                if (attr in ("get", "values") and type(receiver) is not dict
                        or attr == "strip" and type(receiver) is not str):
                    raise Unsupported("data method receiver outside program profile")
                return self._primitive_method(receiver, attr, tuple(read(arg) for arg in args))
            case ast.Call(func=target, args=args, keywords=keywords):
                capability = read(target)
                if type(capability) is not Capability:
                    raise Unsupported("dynamic callable outside program profile")
                positional = tuple(read(arg) for arg in args)
                named = {keyword.arg: read(keyword.value) for keyword in keywords}
                return self.checked(self.runtime.call(capability, positional, named))
        raise Unsupported("expression outside program profile")

    def _handler_matches(self, handler, error):
        nodes = handler.type.elts if isinstance(handler.type, ast.Tuple) else (handler.type,)
        for node in nodes:
            kind = EXCEPTIONS[node.id]
            if isinstance(error, ProgramExit):
                if kind in (SystemExit, BaseException):
                    return True
            elif isinstance(error, kind):
                return True
        return False

    def _try(self, stmt, frame):
        result, error = _FALLTHROUGH, None
        try:
            result = self.body(stmt.body, frame)
        except Unsupported:
            raise
        except BaseException as caught:
            if type(caught) not in PROGRAM_EXCEPTION_TYPES:
                raise
            error = caught
            for handler in stmt.handlers:
                if self._handler_matches(handler, caught):
                    if handler.name:
                        frame.bind(ast.Name(id=handler.name), caught)
                    self.active_exceptions.append(caught)
                    try:
                        result = self.body(handler.body, frame)
                        error = None
                    except Unsupported:
                        raise
                    except BaseException as replacement:
                        if type(replacement) not in PROGRAM_EXCEPTION_TYPES:
                            raise
                        error = replacement
                    finally:
                        self.active_exceptions.pop()
                        if handler.name:
                            frame.values.pop(handler.name, None)
                            frame.writable.discard(handler.name)
                    break
        else:
            if result is _FALLTHROUGH:
                try:
                    result = self.body(stmt.orelse, frame)
                except Unsupported:
                    raise
                except BaseException as caught:
                    if type(caught) not in PROGRAM_EXCEPTION_TYPES:
                        raise
                    error = caught
        # Runtime/refusal failures never enter this phase; no further effects are
        # allowed once the interpreter's resource or admission contract is broken.
        if error is not None:
            self.active_exceptions.append(error)
        try:
            cleanup = self.body(stmt.finalbody, frame)
        finally:
            if error is not None:
                self.active_exceptions.pop()
        if cleanup is not _FALLTHROUGH:
            return cleanup
        if error is not None:
            raise error
        return result

    def body(self, body, frame):
        def read(node):
            return self.expression(node, frame)

        for stmt in body:
            self.step()
            match stmt:
                case ast.Import(names=aliases):
                    for alias in aliases:
                        frame.bind(ast.Name(id=alias.asname or alias.name), self.runtime.import_module(alias.name))
                case ast.ImportFrom(module=module, names=aliases):
                    for alias in aliases:
                        frame.bind(ast.Name(id=alias.asname or alias.name), self.runtime.import_from(module, alias.name))
                case ast.FunctionDef(name=name):
                    frame.bind(ast.Name(id=name), FunctionRef(name))
                case ast.Assign(targets=[ast.Subscript(value=ast.Name(id=name), slice=key)], value=value):
                    assigned = read(value)
                    target = frame.accumulator(name, dict)
                    k = read(key)
                    if type(k) is not str:
                        raise Unsupported("dictionary updates require a string key")
                    target[k] = assigned
                    self.checked(target)
                case ast.Assign(targets=[target], value=value):
                    frame.bind(target, read(value), fresh=isinstance(value, (ast.List, ast.Dict)))
                case ast.Expr(value=ast.Call(func=ast.Attribute(value=ast.Name(id=name), attr="append"), args=[arg])):
                    target = frame.accumulator(name, list)
                    target.append(read(arg))
                    self.checked(target)
                case ast.Expr(value=value):
                    read(value)
                case ast.Return(value=value):
                    return None if value is None else read(value)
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
                case ast.Try():
                    result = self._try(stmt, frame)
                    if result is not _FALLTHROUGH:
                        return result
                case ast.Raise(exc=None):
                    if not self.active_exceptions:
                        raise RuntimeError("No active exception to reraise")
                    raise self.active_exceptions[-1]
                case ast.Raise(exc=exc):
                    value = read(exc)
                    if isinstance(value, BaseException):
                        raise value
                    if value is SystemExit:
                        raise ProgramExit()
                    if value in EXCEPTIONS.values():
                        raise value()
                    raise TypeError("exceptions must derive from BaseException")
                case ast.Pass():
                    pass
                case _:
                    raise Unsupported("statement outside program profile")
        return _FALLTHROUGH

    def run(self):
        frame = ProgramFrame(self.globals, module=True)
        return self.body(self.plan.body, frame)


def execute_program(source: str, environment: ProcessEnvironment):
    """Interpret admitted source and return its exact byte and effect observations.

    ``Unsupported`` escapes as an instrument refusal. Program exits and uncaught
    program exceptions are observations; neither can masquerade as a pass.
    """
    plan = admit_program(source)
    runtime = ProgramRuntime(environment, lambda reference, args: execution.callback(reference, args))
    execution = ProgramExecution(plan, runtime)
    try:
        execution.run()
    except Unsupported:
        raise
    except RecursionError as exc:
        raise Unsupported("program evaluation nesting exceeds profile") from exc
    except ProgramExit as exc:
        return runtime.observation(exit_code=exc.code)
    except BaseException as exc:
        if type(exc) not in PROGRAM_EXCEPTION_TYPES:
            raise
        return runtime.observation(exception=exc)
    return runtime.observation(exit_code=0)
