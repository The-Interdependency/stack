# ratios: loc_comments=61:2 imports_exports=4:3 calls_definitions=23:7
"""Typed participants in the executable skill-lib scorer's shared construction."""
from dataclasses import dataclass

from . import scorer_report
from .filter_translation import _Filters, _Predicate, _PYTHON
from .ordered_ir import MAX_INTEGER


PROFILE = "uchc.scalar-json-rule-scorer/1"
COUNTS = ("hypotheses", "candidates", "remaining", "validation")
STATUSES = ("IDENTIFIED", "FALSIFIED", "UNRESOLVED")


def require(condition, reason):
    if not condition:
        raise ValueError(f"outside scorer program profile: {reason}")


def _predicate(tree):
    match tree:
        case (left, operator, right) if left in _PYTHON and right in _PYTHON and operator in ("==", "!="):
            return _Predicate(left, operator, right)
        case _:
            raise ValueError("outside scorer program profile: invalid comparison participants")


def _predicate_tree(expr):
    return expr.left, expr.operator, expr.right


def _check_decision(branches):
    require(isinstance(branches, tuple) and len(branches) >= 2, "ordered decision branches required")
    for index, branch in enumerate(branches):
        match branch:
            case (guard, (status, reason)) if status in STATUSES:
                require(type(reason) is str and all(" " <= c <= "~" and c not in '"\\' for c in reason),
                        "decision reason must be printable unescaped ASCII")
            case _:
                raise ValueError("outside scorer program profile: invalid decision result")
        if index == len(branches) - 1:
            require(guard == (), "terminal else required")
        else:
            match guard:
                case (name, operator, literal) if name in COUNTS and operator in ("==", ">"):
                    require(type(literal) is int and 0 <= literal <= MAX_INTEGER, "invalid decision bound")
                case _:
                    raise ValueError("outside scorer program profile: invalid decision guard")


@dataclass(frozen=True)
class ScorerProgram:
    filters: _Filters
    trace: _Predicate
    decision: tuple
    report: tuple

    def tree(self, boundary):
        return (PROFILE, boundary,
                ("survivors", self.filters.quantifier, _predicate_tree(self.filters.survivor)),
                ("failures", self.filters.order, _predicate_tree(self.filters.failure), self.filters.columns),
                ("trace", _predicate_tree(self.trace)), ("decision", self.decision), ("report", self.report))


def read_tree(tree, boundary):
    """Read every participant, validating the typed operands before source generation."""
    match tree:
        case (profile, fixed, ("survivors", quantifier, survivor),
              ("failures", order, failure, columns), ("trace", trace), ("decision", branches),
              ("report", report)) if profile == PROFILE and fixed == boundary:
            require(quantifier in ("all", "any"), "invalid survivor quantifier")
            require(order in (("case", "name"), ("name", "case")), "invalid failure iteration")
            require(type(columns) is tuple and len(columns) == 4 and all(c in _PYTHON for c in columns),
                    "invalid failure record projections")
            _check_decision(branches)
            scorer_report.validate(report)
            filters = _Filters(quantifier, _predicate(survivor), order, _predicate(failure), columns)
            return ScorerProgram(filters, _predicate(trace), branches, report)
        case _:
            raise ValueError("outside scorer program profile: incompatible program or fixed process boundary")
# ratios: loc_comments=61:2 imports_exports=4:3 calls_definitions=23:7
