# === MODULE_BUILD ===
# id: ucns_axis_circle_position_candidate
#   module_name: axis_circle
#   module_kind: candidate
#   summary: binds one axis of an explicitly identified finite origin to its exact normalized-circle position so object identity survives label changes
#   owner: Erin Spencer
#   public_surface: SCHEMA, VERSION, AxisCircleError, AxisCirclePosition, build_axis_circle_position, replay_axis_circle_position
#   internal_surface: exact ordinal-to-turn mapping, native point and unit ray recovery
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests.test_axis_circle
#   rollout: candidate geometric identity attachment; labels and language semantics remain external
#   rollback: remove this module, facade exports, tests, documentation, and candidate canon entry
#   requires: ucns_attachment_stack
#   since: 2026-10-05
#   unresolved: whether every UCNS object class ultimately uses this finite-origin circle identity
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: axis_circle_position_is_exact
#   given: a native origin and an exact unit ray on a finite carrier
#   then: the ordinal is the local turn multiplied by carrier size
# === END CONTRACTS ===
"""Exact finite axes on a unit circle centered at a native point."""
from dataclasses import dataclass
from fractions import Fraction

from .attachment_stack import Direction, Point, Ray

SCHEMA = "ucns.axis-circle-position-candidate"
VERSION = "0.2.0"


class AxisCircleError(ValueError):
    """An origin, finite carrier or local direction is invalid."""


def _width(count):
    if type(count) is not int or count < 1:
        raise AxisCircleError("axis_count must be a positive integer")
    return count


@dataclass(frozen=True, slots=True)
class AxisCirclePosition:
    origin: Point
    axis_count: int
    ray: Ray

    def __post_init__(self):
        if not isinstance(self.origin, Point):
            raise AxisCircleError("native origin point required")
        if not isinstance(self.ray, Ray) or self.ray.radius != 1 or self.ray.heading.endpoints:
            raise AxisCircleError("a unit ray at a rational turn is required")
        if (self.turn * _width(self.axis_count)).denominator != 1:
            raise AxisCircleError("direction lies between axes")

    @property
    def turn(self):
        return self.ray.heading.turn

    @property
    def axis_ordinal(self):
        return (self.turn * self.axis_count).numerator

    @property
    def endpoint(self):
        return self.origin + self.ray.vector


def build_axis_circle_position(*, origin: Point, axis_count: int, axis_ordinal: int):
    if type(axis_ordinal) is not int or not 0 <= axis_ordinal < _width(axis_count):
        raise AxisCircleError("axis_ordinal must be an integer in [0, axis_count)")
    return AxisCirclePosition(origin, axis_count, Ray(1, Direction(Fraction(axis_ordinal, axis_count))))


def replay_axis_circle_position(*, origin: Point, axis_count: int, endpoint: Point):
    """Recover the exact local ray by subtracting the origin in the native point algebra."""
    if not isinstance(origin, Point) or not isinstance(endpoint, Point):
        raise AxisCircleError("native points required")
    terms = (endpoint - origin).terms
    if len(terms) != 1 or abs(terms[0][1]) != 1:
        raise AxisCircleError("expected a single unit displacement")
    direction, coefficient = terms[0]
    if coefficient < 0:
        direction = direction.compose(Direction(Fraction(1, 2)))
    return AxisCirclePosition(origin, axis_count, Ray(1, direction))


__all__ = ("SCHEMA", "VERSION", "AxisCircleError", "AxisCirclePosition",
           "build_axis_circle_position", "replay_axis_circle_position")
