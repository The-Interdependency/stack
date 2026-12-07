# ratios: loc_comments=118:187 imports_exports=7:13 calls_definitions=154:25
"""Typed common constructions for admitted ordered Python and Rust programs.

Use validate(program, forward_calls=True) for whole-module function lookup.
semantic_receipt(program) closes the tree with the pinned UCHC constructor. Each function,
statement, binding, value and ordered child tuple survives as a distinct
participant; source spelling is preserved separately by physical replay.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import keyword
import re


SCALARS = frozenset(("str", "int", "bool"))
TYPES = SCALARS | frozenset(f"list[{name}]" for name in SCALARS)
MAX_INTEGER = (1 << 64) - 1
PROFILE = "rust-gonol.ordered-program/1"
_RESERVED = frozenset(keyword.kwlist + getattr(keyword, "softkwlist", []) + """
    len str int bool list std serde serde_json main self super crate as async
    await break const continue dyn else enum extern false fn for if impl in
    let loop match mod move mut pub ref return static struct trait true type
    unsafe use where while abstract become box do final macro override priv
    typeof unsized virtual yield try gen
""".split())


@dataclass(frozen=True)
class Function:
    name: str
    args: tuple
    returns: str
    body: tuple


@dataclass(frozen=True)
class Program:
    functions: tuple

    @property
    def entry(self):
        return self.functions[-1]


def require(test, reason):
    if not test:
        raise ValueError(f"outside ordered program profile: {reason}")


def name_ok(name):
    return (isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_]*", name)
            is not None and name not in _RESERVED)


def element_type(name):
    require(name in TYPES and name not in SCALARS, "expected a list")
    return name[5:-1]


def _literal_type(value):
    if type(value) is bool:
        return "bool"
    if type(value) is int:
        require(0 <= value <= MAX_INTEGER, "integer outside 64-bit unsigned domain")
        return "int"
    require(type(value) is str, "unsupported literal type")
    require(not any(0xD800 <= ord(ch) <= 0xDFFF for ch in value), "lone surrogate literal")
    return "str"


@dataclass(frozen=True)
class _Binding:
    type: str
    role: str
    fresh: bool = False


class _Checker:
    def __init__(self, function, functions, visible):
        self.function = function
        self.functions = functions
        self.visible = visible
        self.seen = set()

    def declare(self, scope, name, typ, role, fresh=False):
        require(name_ok(name) and name not in self.functions and name not in self.seen,
                f"invalid or reused binding {name!r}")
        require(typ in TYPES, f"unknown type {typ!r}")
        scope[name] = _Binding(typ, role, fresh)
        self.seen.add(name)

    def binding(self, scope, name):
        require(name in scope, f"unbound or out-of-scope name {name!r}")
        return scope[name]

    def expression(self, expr, scope, expected=None):
        require(isinstance(expr, tuple) and bool(expr), "invalid expression")
        tag, *args = expr
        if tag == "var" and len(args) == 1:
            typ = self.binding(scope, args[0]).type
        elif tag == "literal" and len(args) == 1:
            typ = _literal_type(args[0])
        elif tag == "list" and len(args) == 1:
            items = args[0]
            require(isinstance(items, tuple), "invalid list items")
            if expected in TYPES - SCALARS:
                item_type = element_type(expected)
            else:
                require(bool(items), "empty list requires a declared list type")
                item_type = self.expression(items[0], scope)
                require(item_type in SCALARS, "nested lists")
            for value in items:
                self.expression(value, scope, item_type)
            typ = f"list[{item_type}]"
        elif tag == "len" and len(args) == 1:
            element_type(self.expression(args[0], scope))
            typ = "int"
        elif tag == "call" and len(args) == 2:
            name, values = args
            require(name in self.functions, f"unknown function {name!r}")
            require(name in self.visible, f"call must bind a previously declared helper: {name!r}")
            helper = self.functions[name]
            require(isinstance(values, tuple) and len(values) == len(helper.args), "call arity")
            for value, (_, typ) in zip(values, helper.args, strict=True):
                self.expression(value, scope, typ)
            typ = helper.returns
        elif tag == "cmp" and len(args) == 3:
            op, left, right = args
            require(op in ("==", "!=", "<", ">", "<=", ">="), "comparison operator")
            left_type = self.expression(left, scope)
            require(right[0] != "list" or bool(right[1]), "empty list comparison requires a typed binding")
            self.expression(right, scope, left_type)
            require(op in ("==", "!=") or left_type == "int", "ordering requires integers")
            typ = "bool"
        elif tag == "not" and len(args) == 1:
            self.expression(args[0], scope, "bool")
            typ = "bool"
        elif tag == "bool" and len(args) == 3:
            op, left, right = args
            require(op in ("and", "or"), "boolean operator")
            self.expression(left, scope, "bool")
            self.expression(right, scope, "bool")
            typ = "bool"
        else:
            raise ValueError(f"outside ordered program profile: unsupported expression {tag!r}")
        require(expected is None or typ == expected,
                f"expected {expected}, got {typ}")
        return typ

    def fresh(self, expr, scope):
        # List-producing helpers must themselves return fresh values. This
        # excludes Python's mutable-alias behavior from a Rust value profile.
        return (expr[0] in ("list", "call") or
                (expr[0] == "var" and self.binding(scope, expr[1]).fresh))

    def block(self, statements, scope, active=(), *, terminal=False):
        require(isinstance(statements, tuple) and bool(statements), "empty or invalid block")
        for index, stmt in enumerate(statements):
            require(isinstance(stmt, tuple) and bool(stmt), "invalid statement")
            tag, *args = stmt
            if tag == "let" and len(args) == 3:
                name, typ, expr = args
                require(typ in TYPES, "unknown local type")
                self.expression(expr, scope, typ)
                if typ not in SCALARS:
                    require(expr[0] in ("list", "call"), "list alias declaration")
                    self.declare(scope, name, typ, "local", fresh=True)
                else:
                    self.declare(scope, name, typ, "local")
            elif tag == "set" and len(args) == 2:
                name, expr = args
                binding = self.binding(scope, name)
                require(binding.role == "local" and binding.type in SCALARS,
                        "only scalar local assignment is supported")
                self.expression(expr, scope, binding.type)
            elif tag == "append" and len(args) == 2:
                name, expr = args
                binding = self.binding(scope, name)
                require(binding.role == "local" and binding.fresh and name not in active,
                        "append requires a fresh local list not being iterated")
                self.expression(expr, scope, element_type(binding.type))
            elif tag == "for" and len(args) == 3:
                name, iterable, body = args
                typ = element_type(self.expression(iterable, scope))
                nested = dict(scope)
                self.declare(nested, name, typ, "loop")
                iterated = active + ((iterable[1],) if iterable[0] == "var" else ())
                self.block(body, nested, iterated)
            elif tag == "if" and len(args) == 3:
                test, body, otherwise = args
                self.expression(test, scope, "bool")
                self.block(body, dict(scope), active)
                if otherwise:
                    self.block(otherwise, dict(scope), active)
            elif tag == "return" and len(args) == 1:
                require(terminal and index == len(statements) - 1, "return must terminate the function")
                self.expression(args[0], scope, self.function.returns)
                if self.function.returns not in SCALARS:
                    require(self.fresh(args[0], scope), "list result must be fresh")
            else:
                raise ValueError(f"outside ordered program profile: unsupported statement {tag!r}")
        if terminal:
            require(statements[-1][0] == "return", "function requires a terminal return")

    def parameters(self):
        scope = {}
        require(isinstance(self.function.args, tuple), "invalid parameter inventory")
        for arg in self.function.args:
            require(isinstance(arg, tuple) and len(arg) == 2, "invalid parameter")
            self.declare(scope, arg[0], arg[1], "parameter")
        return scope


def validate(program, *, forward_calls=False):
    """Type-check signatures first, then resolve calls using the reader's declaration rules."""
    require(isinstance(program, Program) and isinstance(program.functions, tuple)
            and bool(program.functions), "expected a nonempty program")
    require(all(isinstance(f, Function) and name_ok(f.name) and f.returns in TYPES
                for f in program.functions), "invalid function name or return type")
    functions = {fn.name: fn for fn in program.functions}
    require(len(program.functions) == len(functions), "duplicate function name")
    visible = set(functions) if forward_calls else set()
    checkers = [_Checker(fn, functions, visible) for fn in program.functions]
    scopes = [checker.parameters() for checker in checkers]
    for checker, scope in zip(checkers, scopes, strict=True):
        checker.block(checker.function.body, scope, terminal=True)
        visible.add(checker.function.name)
    return program


def semantic_tree(program):
    """Retain the full ordered typed source construction as immutable participants."""
    validate(program, forward_calls=True)
    return (PROFILE, tuple(("function", fn.name, fn.args, fn.returns, fn.body)
                           for fn in program.functions))


def semantic_bytes(program):
    """Canonical typed tree bytes; unlike tuple equality, bool and int differ."""
    return tree_bytes(semantic_tree(program))


def tree_bytes(tree):
    """Serialize the supported typed tree without conflating integers with booleans."""
    return json.dumps(tree, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def semantic_receipt(program):
    """Close the admitted typed tree using the existing geometry producer.

    Empty tuples have an explicit sequence marker. Typed scalar encodings
    prevent conflating bool/int/string. The record preserves actual child order,
    not just a digest; its graph and exact vector readouts are replayed.
    """
    result = close_tree(semantic_tree(program), PROFILE)
    require(semantic_bytes(recover_semantic(result)) == semantic_bytes(program),
            "semantic closure recovery disagreement")
    return result


def close_tree(tree, profile):
    """Close the ordered tuple/scalar participants using the native constructor."""
    from uchc_halving import construct_text, construct_sequence, closed_record

    def close(value, path):
        if isinstance(value, tuple):
            marker = construct_text("tuple", source=path + "/kind")
            parts = (marker,) + tuple(close(child, path + f"/{i}") for i, child in enumerate(value))
            return construct_sequence(parts, source=path)
        _literal_type(value)
        return construct_text(json.dumps(value, ensure_ascii=True, allow_nan=False), source=path)
    frame = close(tree, profile)
    record = closed_record(frame)
    return {"profile": profile, "tree_sha256": sha256(tree_bytes(tree)).hexdigest(),
            "closed_receipt": frame.receipt, "closed": record}


def recover_semantic(receipt):
    """Replay the native graph, then recover and revalidate every typed participant.

    This is the construction boundary used by both target emitters. No retained
    AST, Python source, Rust source, or sidecar IR is needed to recover the
    semantic program. A separate physical source record preserves spellings.
    """
    try:
        tree = recover_tree(receipt, PROFILE)
        require(isinstance(tree, tuple) and len(tree) == 2 and tree[0] == PROFILE
                and isinstance(tree[1], tuple), "semantic root structure")
        functions = []
        for item in tree[1]:
            require(isinstance(item, tuple) and len(item) == 5 and item[0] == "function",
                    "semantic function structure")
            functions.append(Function(*item[1:]))
        return validate(Program(tuple(functions)), forward_calls=True)
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("outside ordered program profile: invalid semantic record") from exc


def recover_tree(receipt, profile):
    """Recover all participants from a verified graph at their occurrence addresses."""
    from uchc_halving import PROFILE as HALVING, replay_closed
    try:
        require(isinstance(receipt, dict) and set(receipt) ==
                {"profile", "tree_sha256", "closed_receipt", "closed"}
                and receipt["profile"] == profile, "semantic receipt format")
        closed = receipt["closed"]
        root = replay_closed(closed)
        require(root.receipt == receipt["closed_receipt"], "semantic root identity")
        graph = closed["graph"]
        nodes = {node["receipt"]: node["construction"] for node in graph["nodes"]}
        require(len(nodes) == len(graph["nodes"]), "duplicate semantic node")
        seen = set()

        def construction(identity, path):
            require(identity not in seen, "semantic participant reused at another occurrence")
            data = nodes[identity]
            require(data["source"] == path and data["radius"] == [1, 1],
                    "semantic occurrence address or radius")
            seen.add(identity)
            return data

        def text(data):
            require(data["relation"] == HALVING + ":text"
                    and all(p["kind"] == "scalar" for p in data["participants"]),
                    "semantic scalar relation")
            return "".join(p["identity"] for p in data["participants"])

        def decode(identity, path):
            data = construction(identity, path)
            if data["relation"] == HALVING + ":text":
                spelling = text(data)
                value = json.loads(spelling)
                _literal_type(value)
                require(spelling == json.dumps(value, ensure_ascii=True, allow_nan=False),
                        "noncanonical typed scalar")
                return value
            require(data["relation"] == HALVING + ":sequence", "semantic sequence relation")
            parts = data["participants"]
            require(bool(parts) and all(p["kind"] == "closed"
                    and p["bearing"] == "root-endpoint-v1" for p in parts),
                    "semantic sequence participants")
            marker = construction(parts[0]["interior"], path + "/kind")
            require(text(marker) == "tuple", "semantic tuple marker")
            return tuple(decode(p["interior"], path + f"/{i}")
                         for i, p in enumerate(parts[1:]))

        tree = decode(graph["root"], profile)
        require(seen == set(nodes), "unconsumed semantic construction")
        require(sha256(tree_bytes(tree)).hexdigest() == receipt["tree_sha256"],
                "semantic tree identity")
        return tree
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("outside ordered program profile: invalid semantic record") from exc
# ratios: loc_comments=118:187 imports_exports=7:13 calls_definitions=154:25
