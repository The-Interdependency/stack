# ratios: loc_comments=90:7 imports_exports=4:9 calls_definitions=44:12
"""Ordered byte I/O on successful blocking binary streams with a single consumer.

Each instruction has an occurrence index and yields one byte. Earlier result
indices name the arguments in operand order. A take consumes exactly one byte
from the inherited input position, or returns zero at EOF. It never reads ahead.
Every put flushes its byte before a later operation can read or write.
"""
import re

from .ordered_ir import close_tree, recover_tree, tree_bytes


PROFILE = "uchc.effect-order/1"
_ARITY = {"take": 0, "put": 1, "diff": 2}
_TOKEN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[(),]|[ \t]+", re.ASCII)


def require(condition, reason):
    if not condition:
        raise ValueError(f"outside byte effect-order profile: {reason}")


def validate(ops):
    require(isinstance(ops, tuple) and ops, "expected a nonempty instruction sequence")
    for index, op in enumerate(ops):
        require(isinstance(op, tuple) and op and type(op[0]) is str, "invalid instruction")
        name, *args = op
        if name == "literal":
            require(len(args) == 1 and type(args[0]) is int and 0 <= args[0] <= 255,
                    "literal outside byte domain")
        else:
            require(name in _ARITY and len(args) == _ARITY[name], "operation or arity")
            require(all(type(ref) is int and 0 <= ref < index for ref in args),
                    "operand must reference an earlier byte result")
    require(any(op[0] == "put" for op in ops), "program has no byte output")
    return ops


def read_expression(text, ops, bindings, *, ordered=True):
    """Lower one complete expression; fail if two unsequenced operands perform I/O."""
    tokens = []
    end = 0
    for match in _TOKEN.finditer(text):
        require(match.start() == end, "unexpected expression token")
        end = match.end()
        if not match[0].isspace():
            tokens.append(match[0])
    require(end == len(text), "unexpected trailing character")
    pos = 0

    def accept(token):
        nonlocal pos
        if pos < len(tokens) and tokens[pos] == token:
            pos += 1
            return True
        return False

    def append(operation, effects):
        ops.append(operation)
        return len(ops) - 1, effects

    def expression():
        nonlocal pos
        if accept("("):
            value = expression()
            require(accept(")"), "unterminated expression")
            return value
        require(pos < len(tokens), "missing operand")
        name = tokens[pos]
        pos += 1
        if not accept("("):
            if name in bindings:
                return bindings[name], False
            require(re.fullmatch(r"0|[1-9][0-9]{0,2}", name) and int(name) <= 255,
                    "expected a byte literal or a bound result")
            return append(("literal", int(name)), False)
        require(name in _ARITY, f"unrecognized operation {name!r}")
        args = []
        effectful_args = 0
        for position in range(_ARITY[name]):
            if position:
                require(accept(","), f"missing argument to {name}")
            result, effect = expression()
            args.append(result)
            effectful_args += effect
        require(accept(")"), f"invalid arguments to {name}")
        require(ordered or effectful_args < 2,
                "observable effects in multiple unordered operands; sequence them explicitly")
        return append((name, *args), bool(effectful_args) or name in ("take", "put"))

    result, _ = expression()
    require(pos == len(tokens), "trailing expression tokens")
    return result


def instruction_expression(op, names):
    if op[0] == "literal":
        return str(op[1])
    return f"{op[0]}({', '.join(names[index] for index in op[1:])})"


def semantic_bytes(ops):
    return tree_bytes((PROFILE, validate(ops)))


def semantic_receipt(ops):
    return close_tree((PROFILE, validate(ops)), PROFILE)


def recover_semantic(receipt):
    tree = recover_tree(receipt, PROFILE)
    require(isinstance(tree, tuple) and len(tree) == 2 and tree[0] == PROFILE, "invalid effect program")
    return validate(tree[1])


def read(source, *, source_language):
    from .effect_order_codecs import read_program
    return read_program(source, source_language)


def write(ops, *, target_language):
    from .effect_order_codecs import write_program
    return write_program(validate(ops), target_language)
# ratios: loc_comments=90:7 imports_exports=4:9 calls_definitions=44:12
