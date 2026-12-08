"""Admit a complete program before effects, retaining the old function-only profile.

Use ``admit_program(source)`` through ``execute_program``. Imports bind only the
program runtime's declared capabilities. Every branch and helper is inspected;
unknown attributes, calls, imports, recursion and unsupported syntax refuse.
This is a bounded module profile, not general Python import or object semantics.
"""

import ast
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter

from .admission import Admission, Function, _default, _names, without_doc
from .profile import (ERRORS, INSTANCE_TYPES, MAX_DEPTH, MAX_SOURCE, RESERVED,
                      Unsupported)


# === CONTRACTS ===
# id: program_admission_before_effects
#   given: a complete candidate module, including uncalled functions and untaken branches
#   then: only the declared module, control and capability syntax is admitted before runtime effects
# id: program_static_binding_boundaries
#   given: flat functions, module assignments, declared imports and callbacks
#   then: name scopes and nonrecursive helper dependencies remain explicit; unsupported shadowing refuses
# === END CONTRACTS ===

EXCEPTIONS = {
    **ERRORS, "OSError": OSError, "RuntimeError": RuntimeError,
    "LookupError": LookupError, "KeyError": KeyError, "IndexError": IndexError,
    "ArithmeticError": ArithmeticError, "ZeroDivisionError": ZeroDivisionError,
    "NameError": NameError, "UnboundLocalError": UnboundLocalError,
    "AttributeError": AttributeError, "UnicodeError": UnicodeError,
    "UnicodeDecodeError": UnicodeDecodeError, "UnicodeEncodeError": UnicodeEncodeError,
    "Exception": Exception, "BaseException": BaseException, "SystemExit": SystemExit,
}
PRIMITIVES = {"len", "isinstance", "set", "any", "all", "tuple", "str"}
PROGRAM_RESERVED = RESERVED | PRIMITIVES | set(EXCEPTIONS) | set(INSTANCE_TYPES) | {"__builtins__"}
# The complete scorer adds its module and CLI to the 1024-node function profile.
MAX_PROGRAM_AST = 4096
_MODULE_MEMBERS = {
    "module:argparse": {"ArgumentParser": "call:parser", "RawDescriptionHelpFormatter": "formatter"},
    "module:json": {"loads": "call:loads", "dumps": "call:dumps"},
    "module:sys": {"argv": "value", "stdin": "stream", "stdout": "stream", "stderr": "stream"},
}
_METHODS = {
    "parser": {"add_argument": "call:add_argument", "parse_args": "call:parse_args", "exit": "call:exit"},
    "stream": {"buffer": "binary_stream", "write": "call:write", "flush": "call:flush"},
    "binary_stream": {"read": "call:read", "write": "call:write", "flush": "call:flush"},
    "path": {"read_bytes": "call:read_bytes"},
    "bytes": {"decode": "call:decode"},
    "str": {"encode": "call:encode"},
    "value": {"encode": "call:encode", "decode": "call:decode"},
}
_CALL_RESULTS = {
    "call:parser": "parser", "call:path": "path", "call:parse_args": "namespace",
    "call:loads": "value", "call:dumps": "str", "call:read": "bytes",
    "call:read_bytes": "bytes", "call:decode": "str", "call:encode": "bytes",
    "call:write": "value", "call:flush": "value", "call:exit": "value", "call:add_argument": "value",
}
_KEYWORDS = {
    "call:parser": {"description", "formatter_class", "prog", "add_help"},
    "call:add_argument": {"help", "nargs", "default", "action"},
    "call:loads": {"object_pairs_hook"},
    "call:dumps": {"indent", "ensure_ascii", "sort_keys", "separators", "allow_nan"},
    "call:encode": {"encoding", "errors"}, "call:decode": {"encoding", "errors"},
    "call:exit": {"status", "message"},
}


@dataclass
class Program:
    body: list
    functions: dict
    locals: dict
    imports: dict
    doc: str | None


def _walk_statements(body):
    for stmt in body:
        yield stmt
        if isinstance(stmt, (ast.If, ast.For)):
            yield from _walk_statements(stmt.body)
            yield from _walk_statements(stmt.orelse)
        elif isinstance(stmt, ast.Try):
            for part in (stmt.body, stmt.orelse, stmt.finalbody):
                yield from _walk_statements(part)
            for handler in stmt.handlers:
                yield from _walk_statements(handler.body)


def _bindings(body):
    names, accumulators = set(), set()
    for stmt in _walk_statements(body):
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if not isinstance(target, ast.Subscript):
                    names.update(_names(target))
                    if isinstance(target, ast.Name) and isinstance(stmt.value, (ast.List, ast.Dict)):
                        accumulators.add((target.id, type(stmt.value)))
        elif isinstance(stmt, ast.For):
            names.update(_names(stmt.target))
        elif isinstance(stmt, ast.Try):
            names.update(h.name for h in stmt.handlers if h.name)
    return names, accumulators


class ProgramAdmission(Admission):
    def __init__(self, functions, accumulators, globals_, roles, *, module=False):
        super().__init__(functions, accumulators)
        self.globals = globals_
        self.roles = dict(roles)
        self.module = module

    def comprehension(self, node, outer):
        targets = {g.target.id for g in node.generators if isinstance(g.target, ast.Name)}
        if targets & (PROGRAM_RESERVED | self.globals):
            raise Unsupported("shadowed global or primitive in comprehension")
        return super().comprehension(node, outer)

    def role(self, node, scope):
        if isinstance(node, ast.Name):
            return self.roles.get(node.id, "value")
        if isinstance(node, ast.Constant):
            return "str" if type(node.value) is str else "bytes" if type(node.value) is bytes else "value"
        if isinstance(node, ast.JoinedStr):
            return "str"
        if isinstance(node, ast.IfExp):
            left, right = self.role(node.body, scope), self.role(node.orelse, scope)
            return left if left == right else "value"
        if isinstance(node, ast.BinOp):
            left, right = self.role(node.left, scope), self.role(node.right, scope)
            return left if left == right and left in ("str", "bytes") else "value"
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "str":
                return "str"
            return _CALL_RESULTS.get(self.role(node.func, scope), "value")
        if isinstance(node, ast.Attribute):
            parent = self.role(node.value, scope)
            if parent == "namespace" and not node.attr.startswith("_"):
                return "value"
            return {**_MODULE_MEMBERS.get(parent, {}), **_METHODS.get(parent, {})}.get(node.attr, "value")
        return "value"

    def infer(self, body, scope):
        # Refuse ambiguous capability rebinding rather than guessing the runtime type.
        assignments = [s for s in _walk_statements(body) if isinstance(s, ast.Assign)
                       and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)]
        for _ in range(len(assignments) + 1):
            values = {}
            for stmt in assignments:
                values.setdefault(stmt.targets[0].id, set()).add(self.role(stmt.value, scope))
            updated = {name: next(iter(kinds)) if len(kinds) == 1 else "value" for name, kinds in values.items()}
            if all(self.roles.get(name) == kind for name, kind in updated.items()):
                break
            self.roles.update(updated)

    def _attribute(self, node, scope):
        self.expression(node.value, scope)
        parent = self.role(node.value, scope)
        if node.attr.startswith("_"):
            raise Unsupported("private attributes outside program profile")
        allowed = {**_MODULE_MEMBERS.get(parent, {}), **_METHODS.get(parent, {})}
        if node.attr in allowed or parent == "namespace":
            return
        raise Unsupported(f"attribute outside program profile: {node.attr}")

    def expression(self, node, scope):
        if isinstance(node, ast.Name):
            if node.id in scope:
                return
            if node.id in self.globals or node.id in EXCEPTIONS or node.id in INSTANCE_TYPES:
                if node.id in self.functions:
                    self.calls.add(node.id)
                return
        if isinstance(node, ast.Constant) and type(node.value) is bytes:
            if len(node.value) > 131072:
                raise Unsupported("byte literal exceeds program profile")
            return
        if isinstance(node, ast.Attribute):
            self._attribute(node, scope)
            return
        if isinstance(node, ast.Call):
            if any(isinstance(arg, ast.Starred) for arg in node.args) or any(k.arg is None for k in node.keywords):
                raise Unsupported("expanded calls outside program profile")
            if len({k.arg for k in node.keywords}) != len(node.keywords):
                raise Unsupported("duplicate call keyword")
            if isinstance(node.func, ast.Name) and node.func.id in EXCEPTIONS:
                if node.func.id in scope or node.keywords or len(node.args) > 1:
                    raise Unsupported("exception construction outside program profile")
                for arg in node.args:
                    self.expression(arg, scope)
                return
            if isinstance(node.func, ast.Name) and node.func.id == "str" and node.func.id not in scope:
                if len(node.args) != 1 or node.keywords:
                    raise Unsupported("str requires one admitted value")
                self.expression(node.args[0], scope)
                return
            # Existing data methods remain exact-type runtime operations.
            if isinstance(node.func, ast.Attribute) and node.func.attr in ("get", "strip", "values"):
                if node.keywords:
                    raise Unsupported("data method keywords outside profile")
                return super().expression(node, scope)
            kind = self.role(node.func, scope)
            if kind.startswith("call:"):
                self.expression(node.func, scope)
                if any(k.arg not in _KEYWORDS.get(kind, set()) for k in node.keywords):
                    raise Unsupported("keyword outside declared capability")
                for arg in (*node.args, *(k.value for k in node.keywords)):
                    self.expression(arg, scope)
                return
        if isinstance(node, ast.JoinedStr):
            for part in node.values:
                if isinstance(part, ast.Constant) and type(part.value) is str:
                    self.expression(part, scope)
                elif isinstance(part, ast.FormattedValue) and part.conversion == -1 and part.format_spec is None:
                    self.expression(part.value, scope)
                else:
                    raise Unsupported("formatting outside program profile")
            return
        return super().expression(node, scope)

    def _handler(self, node, scope):
        targets = node.elts if isinstance(node, ast.Tuple) else (node,)
        if not targets or any(not isinstance(n, ast.Name) or n.id not in EXCEPTIONS or n.id in scope for n in targets):
            raise Unsupported("handler requires declared exception classes")

    def body(self, body, scope):
        for stmt in body:
            if isinstance(stmt, ast.Try):
                self.body(stmt.body, scope)
                for handler in stmt.handlers:
                    if handler.type is None:
                        raise Unsupported("bare handler outside program profile")
                    self._handler(handler.type, scope)
                    self.body(handler.body, scope)
                self.body(stmt.orelse, scope)
                self.body(stmt.finalbody, scope)
            elif isinstance(stmt, ast.Raise):
                if stmt.cause is not None:
                    raise Unsupported("explicit exception causes outside program profile")
                if stmt.exc is not None:
                    self.expression(stmt.exc, scope)
            elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                if isinstance(stmt.value.func, ast.Attribute) and stmt.value.func.attr == "append":
                    super().body([stmt], scope)
                else:
                    self.expression(stmt.value, scope)
            elif isinstance(stmt, ast.Return) and self.module:
                raise Unsupported("module return outside program profile")
            else:
                super().body([stmt], scope)


def admit_program(source):
    """Validate all module code and return its inert execution plan."""
    if type(source) is not str or len(source) > MAX_SOURCE:
        raise Unsupported("source exceeds program profile")
    try:
        tree = ast.parse(source, mode="exec", feature_version=(3, 12))
    except (ValueError, SyntaxError, RecursionError, OverflowError) as exc:
        raise Unsupported("program could not be parsed") from exc
    pending, count = [(tree, 0)], 0
    while pending:
        node, depth = pending.pop()
        count += 1
        if count > MAX_PROGRAM_AST or depth > MAX_DEPTH:
            raise Unsupported("program syntax tree exceeds profile")
        pending.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
    body = without_doc(tree.body)
    imports, functions, locals_ = {}, {}, {}
    roles = {"__name__": "str", "__doc__": "str"}
    for stmt in body:
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                if alias.name not in ("argparse", "json", "sys"):
                    raise Unsupported(f"import outside program profile: {alias.name}")
                name = alias.asname or alias.name
                if name in imports or name in functions or name in PROGRAM_RESERVED or name.startswith("__"):
                    raise Unsupported("duplicate or shadowed import binding")
                imports[name] = (alias.name, None)
                roles[name] = "module:" + alias.name
        elif isinstance(stmt, ast.ImportFrom):
            if stmt.level or stmt.module != "pathlib" or any(a.name != "Path" for a in stmt.names):
                raise Unsupported("from-import outside program profile")
            for alias in stmt.names:
                name = alias.asname or alias.name
                if name in imports or name in functions or name in PROGRAM_RESERVED or name.startswith("__"):
                    raise Unsupported("duplicate or shadowed import binding")
                imports[name] = ("pathlib", "Path")
                roles[name] = "call:path"
        elif isinstance(stmt, ast.FunctionDef):
            args = stmt.args
            params = tuple(arg.arg for arg in args.args)
            if (stmt.name in imports or stmt.name in functions or stmt.name in PROGRAM_RESERVED or stmt.name.startswith("__")
                    or stmt.decorator_list or stmt.returns or getattr(stmt, "type_params", ())
                    or args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg
                    or any(arg.annotation for arg in args.args) or len(set(params)) != len(params)):
                raise Unsupported("function declaration outside program profile")
            fn_body = without_doc(stmt.body)
            functions[stmt.name] = Function(params, tuple(_default(n) for n in args.defaults), fn_body)
            locals_[stmt.name] = _bindings(fn_body)[0] | set(params)
            roles[stmt.name] = "function"
    executable = [s for s in body if not isinstance(s, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
    module_names, module_accumulators = _bindings(executable)
    declared_names = set(imports) | set(functions) | {"__doc__", "__name__"}
    if module_names & (PROGRAM_RESERVED | declared_names):
        raise Unsupported("shadowed module authority")
    global_names = declared_names | module_names
    forbidden = PROGRAM_RESERVED | global_names
    graph = {}
    for name, fn in functions.items():
        local_names, accumulators = _bindings(fn.body)
        scope = local_names | set(fn.params)
        if scope & forbidden:
            raise Unsupported("shadowed global or primitive in function")
        checker = ProgramAdmission(set(functions), accumulators, global_names, roles)
        checker.infer(fn.body, scope)
        checker.body(fn.body, scope)
        graph[name] = checker.calls
    checker = ProgramAdmission(set(functions), module_accumulators, global_names, roles, module=True)
    checker.infer(executable, module_names)
    checker.body(executable, module_names)
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        raise Unsupported("recursive helper calls outside program profile") from exc
    return Program(body, functions, locals_, imports, ast.get_docstring(tree, clean=False))
