# ratios: loc_comments=58:46 imports_exports=5:6 calls_definitions=10:6
"""Use the public UCNS carrier for the seed axis of the local scaffold."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

from ucns.public_gonol import PUBLIC_GONOL_157, public_gonol_function

# === MODULE_BUILD ===
# id: ptcna_ucns_integration
#   module_name: ucns_integration
#   module_kind: adapter
#   summary: read native UCNS seed positions for the local scaffold
#   owner: Erin Spencer
#   public_surface: UCNSIntegrationState, UCNSIntegrationStatus, ucns_integration_status, require_ucns_integration
#   internal_surface: ordered seed positions
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: ptcna/tests/test_ucns_integration.py
#   rollout: exact candidate shape only
#   rollback: restore typed suspension while retaining PTCNA-local composition and fallback
#   requires: ucns_public_gonol_geometry
#   since: unreleased
#   unresolved: continuous seven-fold geometry, representative efficacy, and production privacy
# === END MODULE_BUILD ===

# === CONTRACTS ===
# id: ptcna_ucns_seed_axis
#   given: the exact scaffold shape
#   then: every seed position is obtained from the native public carrier in order
#   class: correctness
# id: ptcna_local_shapes
#   given: any other composition
#   then: retain local construction and suspend UCNS attribution
#   class: safety
# === END CONTRACTS ===

# === BOUNDARIES ===
# id: ptcna_ucns_integration_runtime_boundary
#   summary: read native UCNS seed positions for the local scaffold
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   pii: none
#   secrets: none
#   owner: Erin Spencer
#   since: unreleased
# === END BOUNDARIES ===

UCNS_PRODUCER_COMMIT = "7db3f3c94a131eb3747b7aeb92ee0c76fb97fc48"
UCNS_STATE_SHAPE = (157, 7, 7, 53)


class UCNSIntegrationState(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


@dataclass(frozen=True)
class UCNSIntegrationStatus:
    state: UCNSIntegrationState
    adapter_active: bool
    reason: str
    required_scope: str
    producer_profile: Mapping[str, Any] | None
    rejected_legacy_surfaces: tuple[str, ...]
    state_shape: tuple[int, ...] | None = None
    seed_positions: tuple[int, ...] = ()


class UCNSIntegrationSuspended(RuntimeError):
    def __init__(self, status: UCNSIntegrationStatus) -> None:
        self.status = status
        super().__init__(status.reason)


def ucns_integration_status(
    state_shape: tuple[int, ...] = UCNS_STATE_SHAPE,
) -> UCNSIntegrationStatus:
    """Only the outer axis comes from UCNS. Values and routing belong to PTCNA."""
    shape = tuple(state_shape)
    active = all(type(n) is int for n in shape) and shape == UCNS_STATE_SHAPE
    positions = ()
    if active:
        positions = tuple(public_gonol_function(glyph).index for glyph in PUBLIC_GONOL_157)
        if positions != tuple(range(shape[0])):
            raise ValueError("Public Gonol does not cover the seed axis in order")
    return UCNSIntegrationStatus(
        state=UCNSIntegrationState.ACTIVE if active else UCNSIntegrationState.SUSPENDED,
        adapter_active=active,
        reason="Public Gonol seed axis" if active else f"local shape {shape}",
        required_scope="157x7x7x53 scaffold seed axis only",
        producer_profile={"repository": "The-Interdependency/ucns",
                          "dependency_pin": UCNS_PRODUCER_COMMIT,
                          "scope": "public-gonol-seed-axis"} if active else None,
        rejected_legacy_surfaces=("ucns.a0_safe", "UCNSObject", "factor_search"),
        state_shape=shape if active else None,
        seed_positions=positions,
    )


def require_ucns_integration(
    state_shape: tuple[int, ...] = UCNS_STATE_SHAPE,
) -> UCNSIntegrationStatus:
    """Return the validated status or raise a typed shape suspension."""

    status = ucns_integration_status(state_shape)
    if not status.adapter_active:
        raise UCNSIntegrationSuspended(status)
    return status


__all__ = [
    "UCNS_PRODUCER_COMMIT", "UCNS_STATE_SHAPE", "UCNSIntegrationState",
    "UCNSIntegrationStatus", "UCNSIntegrationSuspended",
    "ucns_integration_status", "require_ucns_integration",
]
# ratios: loc_comments=58:46 imports_exports=5:6 calls_definitions=10:6
