"""Read literal examples from a Python function's own docstring without importing it."""

import ast
import builtins
import doctest
from collections import Counter
from dataclasses import dataclass


class OracleError(ValueError):
    """A visible example falls outside the admitted source-contract profile."""


@dataclass(frozen=True)
class Case:
    function: str
    args: tuple
    expected: object
    exception: str | None
    line: int
    exception_message: str | None = None


def _admitted_literal(value):
    if value is None or type(value) in (bool, int, str):
        return True
    if type(value) in (tuple, list):
        return all(_admitted_literal(item) for item in value)
    if type(value) is dict:
        return all(_admitted_literal(k) and _admitted_literal(v) for k, v in value.items())
    return False


def _literal(node, line):
    try:
        value = ast.literal_eval(node)
    except (SyntaxError, ValueError, TypeError) as error:
        raise OracleError(f"line {line}: expected a literal value") from error
    if not _admitted_literal(value):
        raise OracleError(f"line {line}: unsupported literal type {type(value).__name__}")
    return value


def _case(function, example, line):
    if example.options:
        raise OracleError(f"line {line}: doctest directives are outside this profile")
    try:
        expr = ast.parse(example.source, mode="eval").body
    except SyntaxError as error:
        raise OracleError(f"line {line}: expected a single call expression") from error
    if (not isinstance(expr, ast.Call) or not isinstance(expr.func, ast.Name)
            or expr.func.id != function or expr.keywords):
        raise OracleError(f"line {line}: expected a positional call to {function} itself")
    args = tuple(_literal(arg, line) for arg in expr.args)
    if example.exc_msg is not None:
        text = example.exc_msg.removesuffix("\n")
        name, separator, message = text.partition(": ")
        klass = getattr(builtins, name, None)
        if ("\n" in text or not isinstance(klass, type)
                or not issubclass(klass, Exception)):
            raise OracleError(f"line {line}: expected one named built-in exception")
        return Case(function, args, None, name, line, message if separator else "")
    if not example.want.strip():
        raise OracleError(f"line {line}: a return-value example requires an explicit expectation")
    return Case(function, args, _literal(example.want.strip(), line), None, line)


def collect(source: str) -> list[Case]:
    """Return ordered, line-addressed cases. An empty list means no declared cases.

    Admit direct literal calls owned by a top-level synchronous function.
    Unsupported examples reject collection, including skipped cases. The runner
    compares declared exception types and messages and preserves literal types.
    """
    tree = ast.parse(source)
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    names = Counter(node.name for node in tree.body if isinstance(node, definitions))
    top_level = set(tree.body)
    result = []
    parser = doctest.DocTestParser()
    for owner in ast.walk(tree):
        if not isinstance(owner, (*definitions, ast.Module)):
            continue
        doc = ast.get_docstring(owner, clean=False)
        if not doc or ">>>" not in doc:
            continue
        origin = owner.body[0].lineno
        try:
            examples = parser.get_examples(doc)
        except ValueError as error:
            raise OracleError(f"docstring at line {origin}: {error}") from error
        if not examples:
            continue
        if (not isinstance(owner, ast.FunctionDef) or owner not in top_level
                or names[owner.name] != 1):
            raise OracleError(f"line {origin}: examples need a unique top-level function owner")
        for example in examples:
            line = origin + example.lineno
            if line > owner.body[0].end_lineno or ">>>" not in lines[line - 1]:
                raise OracleError(f"line {origin}: example has no physical source prompt at line {line}")
            result.append(_case(owner.name, example, line))
    return result
