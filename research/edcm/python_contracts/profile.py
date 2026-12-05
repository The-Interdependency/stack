"""Value types, primitive operators and resource limits for admitted Python."""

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


# The owner witness with 100 repeated observations contains 8,684 text characters
# across 1,327 occurrences. Keep the original individual string and tree limits.
MAX_TREE_TEXT = 16_384
MAX_STEPS = 50_000
MAX_CALL_DEPTH = 16
DICT_VALUES = type({}.values())
INSTANCE_TYPES = {"str": str, "list": list, "dict": dict}


def value_tree(value, *, internal=False):
    """Check expanded occurrences before host dispatch, including aliases and cycles."""
    left = MAX_VALUES
    chars = MAX_TREE_TEXT
    pending = [(value, 0)]
    while pending:
        item, depth = pending.pop()
        left -= 1
        if left < 0 or depth > MAX_DEPTH:
            raise Unsupported("value tree exceeds profile")
        kind = type(item)
        if kind is str:
            chars -= len(item)
            if len(item) > MAX_TEXT or chars < 0:
                raise Unsupported("text exceeds profile")
        elif kind is int:
            if item.bit_length() > MAX_BITS:
                raise Unsupported("integer exceeds profile")
        elif kind is dict:
            if len(item) * 2 + len(pending) > left:
                raise Unsupported("collection exceeds profile")
            for key, child in item.items():
                if type(key) is not str and not (internal and type(key) is tuple):
                    raise Unsupported("dictionary keys outside profile")
                pending.extend(((key, depth + 1), (child, depth + 1)))
        elif (kind is tuple or kind is list or
              (internal and (kind is set or kind is DICT_VALUES))):
            if len(item) + len(pending) > left:
                raise Unsupported("collection exceeds profile")
            pending.extend((child, depth + 1) for child in item)
        elif kind is not bool and item is not None:
            raise Unsupported("value type outside profile")
    return value


def checked(value):
    return value_tree(value, internal=True)
