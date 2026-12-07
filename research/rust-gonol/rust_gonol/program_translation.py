# ratios: loc_comments=48:243 imports_exports=13:16 calls_definitions=147:30
# === CONTRACTS ===
# id: scorer_program_profile_admission
#   given: a complete supported Python or Rust scorer source
#   then: parsed variable regions produce an executable and unsupported source is refused
# === END CONTRACTS ===
"""Bidirectional translation for the closed skill-lib rule-scorer program profile.

Use python -m rust_gonol translate-program DIRECTION INPUT OUTPUT.
The pinned owner snapshot supplies the fixed Python skeleton. A separately
implemented Rust skeleton supplies the corresponding process boundary. Both
readers place ordered filters, decisions, trace predicates and report expressions
in the same replayable UCHC graph. Digests identify the fixed process adapters.
Emitted executables run independently of the forge and the source language.
"""
import ast
from hashlib import sha256
from pathlib import Path
import re
from copy import deepcopy

from . import construct, replay
from . import filter_translation as filters
from . import scorer_report
from .filter_translation import _Rust, _predicate, _PYTHON, _RUST
from .ordered_ir import close_tree, recover_tree, tree_bytes
from .scorer_ir import COUNTS, PROFILE, STATUSES, ScorerProgram, read_tree, require

ROOT = Path(__file__).resolve().parent
OWNER_SHA256 = "6a160a7a96a0eb4d94b366a7de596468b57d05cda5060d1d1cd449f1af18f4da"
OWNER_COMMIT = "32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf"
MARKERS = ("FILTERS", "DECISION", "TRACE_PREDICATE", "REPORT", "REPORT_ORDER")
# The fixed module introduces these items in the value namespace. Rust resolves
# them as constants or tuple constructors in an otherwise plain binding pattern.
_RUST_PATTERN_ITEMS = frozenset(("REPORT_FIELDS", "Unique", "UniqueVisitor", "Ordered"))
_MARKER = re.compile(r"\{\{(" + "|".join(MARKERS) + r")\}\}")

# The reverse program has the same input domain as Rust String. Do not execute
# a Python program over a value that has no corresponding native input.
SCALAR_LOADER = '''
def _scalar_load(raw):
    import math

    def constant(name):
        raise ValueError("outside scalar JSON profile: nonstandard number")

    def check(value, depth=0):
        if depth > 100:
            raise ValueError("outside scalar JSON profile: nesting")
        if isinstance(value, str):
            if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
                raise ValueError("outside scalar JSON profile: lone surrogate")
        elif isinstance(value, dict):
            for key, item in value.items():
                check(key, depth + 1)
                check(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                check(item, depth + 1)
        elif isinstance(value, (int, float)):
            try:
                finite = math.isfinite(value)
            except OverflowError:
                finite = False
            if not finite:
                raise ValueError("outside scalar JSON profile: number out of range")
        return value

    try:
        return check(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields,
                                parse_constant=constant))
    except RecursionError as exc:
        raise ValueError("outside scalar JSON profile: nesting") from exc
'''


def parse(source):
    require(isinstance(source, str), "source must be text")
    try:
        module = ast.parse(source)
        compile(module, "<scorer-program>", "exec")
    except (SyntaxError, ValueError) as exc:
        raise ValueError("outside scorer program profile: invalid Python") from exc
    return module


def function(module, name):
    items = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(items) == 1, f"expected one {name} function")
    return items[0]


def assignment(body, name):
    items = [node for node in body if isinstance(node, ast.Assign) and len(node.targets) == 1
             and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name]
    require(len(items) == 1, f"expected a direct {name} assignment")
    return items[0]


def slots(module):
    """Locate admitted components at their original owning scopes."""
    owner = function(module, "identify")
    helper = function(module, "_survivors")
    failures = assignment(owner.body, "failures")
    require(len(owner.body) >= 2 and isinstance(owner.body[-2], ast.If), "decision before report")
    decision = owner.body[-2]
    traces = [node for node in owner.body if isinstance(node, ast.For)
              and isinstance(node.iter, ast.Name) and node.iter.id == "discovery"]
    require(len(traces) == 1, "discovery trace loop")
    loops = [node for node in traces[0].body if isinstance(node, ast.For)]
    require(len(loops) == 1 and len(loops[0].body) == 1 and isinstance(loops[0].body[0], ast.If),
            "discovery trace partition")
    require(isinstance(owner.body[-1], ast.Return), "expected final report return")
    return owner, helper, failures, decision, loops[0].body[0], owner.body[-1]


def skeleton(module):
    """Erase only admitted slots, leaving even untaken/fixed statements checked."""
    module = deepcopy(module)
    owner, helper, failures, decision, trace, report = slots(module)
    module.body[module.body.index(helper)] = ast.Expr(ast.Constant("FILTER_HELPER"))
    failures.value = ast.Constant("FAILURE_EXPRESSION")
    owner.body[owner.body.index(decision)] = ast.Expr(ast.Constant("DECISION"))
    trace.test = ast.Constant("TRACE_PREDICATE")
    report.value = ast.Constant("REPORT")
    return ast.dump(module, include_attributes=False)


def reference():
    raw = (ROOT / "program.py.template").read_bytes()
    require(sha256(raw).hexdigest() == OWNER_SHA256, "pinned Python template identity")
    return parse(raw.decode("utf-8"))


def strict_reference():
    """Build the scalar-only Python process adapter around the fixed owner body."""
    module = reference()
    main = function(module, "main")
    calls = [node for node in ast.walk(main) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute)
             and isinstance(node.func.value, ast.Name)
             and node.func.value.id == "json" and node.func.attr == "loads"]
    require(len(calls) == 1, "expected fixed JSON load")
    calls[0].func = ast.Name("_scalar_load", ast.Load())
    calls[0].args = [ast.Name("raw", ast.Load())]
    calls[0].keywords = []
    module.body.insert(module.body.index(main), ast.parse(SCALAR_LOADER).body[0])
    return module


def _len_role(node):
    require(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "len" and len(node.args) == 1 and not node.keywords
            and isinstance(node.args[0], ast.Name) and node.args[0].id in COUNTS,
            "decision must compare a declared collection length")
    return node.args[0].id


def _guard(test):
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        require(isinstance(test.operand, ast.Name) and test.operand.id in COUNTS,
                "decision truth value")
        return test.operand.id, "==", 0
    require(isinstance(test, ast.Compare) and len(test.ops) == 1, "decision comparison")
    operator = {ast.Eq: "==", ast.Gt: ">"}.get(type(test.ops[0]))
    right = test.comparators[0]
    require(operator is not None and isinstance(right, ast.Constant)
            and type(right.value) is int and 0 <= right.value < (1 << 64), "decision literal")
    return _len_role(test.left), operator, right.value


def _result(body):
    require(len(body) == 1 and isinstance(body[0], ast.Assign)
            and len(body[0].targets) == 1, "decision result assignment")
    target, value = body[0].targets[0], body[0].value
    require(isinstance(target, ast.Tuple) and all(isinstance(n, ast.Name) for n in target.elts)
            and [n.id for n in target.elts] == ["status", "reason"]
            and isinstance(value, ast.Tuple) and len(value.elts) == 2
            and all(isinstance(n, ast.Constant) and isinstance(n.value, str) for n in value.elts),
            "ordered decision pair")
    status, reason = [n.value for n in value.elts]
    require(status in STATUSES and all(" " <= c <= "~" and c not in '"\\' for c in reason),
            "known status and printable unescaped ASCII reason")
    return status, reason


def _read_decision(branch):
    rows = []
    while True:
        rows.append((_guard(branch.test), _result(branch.body)))
        require(bool(branch.orelse), "decision requires a terminal else")
        if len(branch.orelse) == 1 and isinstance(branch.orelse[0], ast.If):
            branch = branch.orelse[0]
        else:
            rows.append(((), _result(branch.orelse)))
            return tuple(rows)


def _rust_decision(rows):
    lines = ["pub fn decide(hypotheses: usize, candidates: usize, remaining: usize, validation: usize) -> (&'static str, &'static str) {"]
    for index, (guard, pair) in enumerate(rows):
        status, reason = pair
        if not guard:
            head = "else"
        else:
            role, op, number = guard
            head = f"{'else if' if index else 'if'} {role} {op} {number}"
        lines.append(f'    {head} {{ ("{status}", "{reason}") }}')
    return "\n".join(lines + ["}"])


def _read_rust_decision(source):
    """Read Rust's typed positional guards via the existing UCHC decision profile."""
    raw = source.encode("utf-8")
    record = construct(raw, source_id="scorer-program-decision.rs", decision=True, usize_bits=64)
    replay(record, original=raw)
    profile = record["decision_function"]
    require(profile["name"] == "decide" and len(profile["parameters"]) == len(COUNTS),
            "decision signature")
    require(all(param["name"] not in _RUST_PATTERN_ITEMS for param in profile["parameters"]),
            "Rust decision parameter conflicts with a module pattern item")
    rows = []
    for branch in profile["branches"]:
        guard = branch["guard"]
        expression = ()
        if guard is not None:
            expression = (COUNTS[guard["parameter"]], guard["operator"], guard["literal"])
        rows.append((expression, tuple(branch["result"])))
    return tuple(rows)


def _python_decision(rows):
    lines = []
    for index, (guard, (status, reason)) in enumerate(rows):
        if guard:
            role, operator, literal = guard
            head = f"{'elif' if index else 'if'} len({role}) {operator} {literal}"
        else:
            head = "else"
        lines.extend([head + ":", f"    status, reason = {status!r}, {reason!r}"])
    return ast.parse("\n".join(lines)).body[0]


def _template():
    return (ROOT / "program.rs.template").read_text(encoding="utf-8")


def _fill(template, values):
    require(sorted(_MARKER.findall(template)) == sorted(MARKERS), "unique Rust program slots")
    return _MARKER.sub(lambda match: values[match[1]], template)


def _unfill(source):
    # Every byte outside the admitted regions must match the fixed Rust program.
    parts = _MARKER.split(_template())
    pattern = "".join(f"(?P<{part}>.*?)" if index % 2 else re.escape(part)
                      for index, part in enumerate(parts))
    match = re.fullmatch(pattern, source, flags=re.DOTALL)
    require(match is not None, "Rust source differs outside admitted slots")
    return match.groupdict()


def _boundary():
    # Include identities of the fixed owner body, stricter Python scalar loader,
    # and Rust process skeleton so detached recovery checks exactly what it uses.
    return ("fixed-process", OWNER_COMMIT, OWNER_SHA256,
            sha256(SCALAR_LOADER.encode()).hexdigest(), sha256(_template().encode()).hexdigest())


def read(source, *, source_language):
    require(isinstance(source, str), "source must be text")
    if source_language == "python":
        from .native_program import require_python_utf8
        require_python_utf8(source)
        module = parse(source)
        require(skeleton(module) in (skeleton(reference()), skeleton(strict_reference())),
                "Python source differs outside admitted slots")
        _, _, _, decision, trace, report = slots(module)
        program = ScorerProgram(filters._read_python(source), _predicate(trace.test, "name", "case"),
                                _read_decision(decision), scorer_report.read_python(report.value))
    elif source_language == "rust":
        values = _unfill(source)
        rust = _Rust(values["TRACE_PREDICATE"])
        predicate = rust.predicate("name", "case")
        require(rust.pos == len(rust.tokens), "trailing trace expression")
        parsed_filters = filters._read_rust(values["FILTERS"], pattern_items=_RUST_PATTERN_ITEMS)
        program = ScorerProgram(parsed_filters, predicate, _read_rust_decision(values["DECISION"]),
                                scorer_report.read_rust(values["REPORT"], values["REPORT_ORDER"]))
    else:
        raise ValueError(f"unsupported scorer source language: {source_language!r}")
    boundary = _boundary()
    return read_tree(program.tree(boundary), boundary)


def semantic_bytes(program):
    return tree_bytes(program.tree(_boundary()))


def semantic_receipt(program):
    boundary = _boundary()
    tree = program.tree(boundary)
    read_tree(tree, boundary)
    receipt = close_tree(tree, PROFILE)
    require(tree_bytes(recover_tree(receipt, PROFILE)) == tree_bytes(tree),
            "semantic closure recovery disagreement")
    return receipt


def recover_semantic(receipt):
    return read_tree(recover_tree(receipt, PROFILE), _boundary())


def close(source, *, source_language):
    return semantic_receipt(read(source, source_language=source_language))


def write(program, *, target_language):
    """Emit both executable algorithms from recovered, validated operations."""
    if target_language == "rust":
        report, order = scorer_report.emit_rust(program.report)
        return _fill(_template(), {
            "FILTERS": filters._emit_rust(program.filters).rstrip("\n"),
            "TRACE_PREDICATE": program.trace.render(_RUST, ".as_str()"),
            "DECISION": _rust_decision(program.decision), "REPORT": report, "REPORT_ORDER": order,
        })
    require(target_language == "python", f"unsupported scorer target language: {target_language!r}")
    filter_module = parse(filters._emit_python(program.filters))
    module = strict_reference()
    owner, helper, failures, decision, trace, report = slots(module)
    module.body[module.body.index(helper)] = function(filter_module, "_survivors")
    failures.value = function(filter_module, "failures").body[0].value
    trace.test = ast.parse(program.trace.render(_PYTHON), mode="eval").body
    owner.body[owner.body.index(decision)] = _python_decision(program.decision)
    report.value = scorer_report.emit_python(program.report)
    return ("# SPDX-License-Identifier: MPL-2.0\n"
            "# Derived from The-Interdependency/skill-lib@" + OWNER_COMMIT + "\n"
            + ast.unparse(ast.fix_missing_locations(module)) + "\n")


def emit(receipt, *, target_language):
    program = recover_semantic(receipt)
    source = write(program, target_language=target_language)
    checked = read(source, source_language=target_language)
    require(semantic_bytes(program) == semantic_bytes(checked), "target changed recovered scorer operations")
    return source


def python_to_rust(source: str) -> str:
    return emit(close(source, source_language="python"), target_language="rust")


def rust_to_python(source: str) -> str:
    return emit(close(source, source_language="rust"), target_language="python")
# ratios: loc_comments=48:243 imports_exports=13:16 calls_definitions=147:30
