# ratios: loc_comments=34:23 imports_exports=5:4 calls_definitions=17:4
"""Witness the lost pair relation under endpoint-separable scoring."""
# === CHECKS ===
# id: role_checkerboard_complete
#   proves: edcm_checkerboard_separability
#   call: self::test_checkerboard_cannot_be_separated_by_endpoint_subtraction
#   mutates: none
#   cleanup: none
# id: role_scope_strict_witness
#   proves: edcm_role_scope_order
#   call: self::test_nonseparable_witness_and_scope_sign_order
#   mutates: none
#   cleanup: none
# id: role_native_full_coordinates
#   proves: edcm_role_native_field
#   call: self::test_native_full_field_self_cosine
#   mutates: none
#   cleanup: none
# id: role_control_exclusive_output
#   proves: edcm_role_sealed_output
#   call: self::test_existing_receipt_is_not_overwritten
#   mutates: filesystem
#   cleanup: tempdir_teardown
# === END CHECKS ===
import itertools
import math
import sys

import pytest

from research.edcm import role_window_controls as c


def test_checkerboard_cannot_be_separated_by_endpoint_subtraction():
    for a, b, x, y in itertools.product(range(-2, 3), repeat=4):
        cells = [[x-a, y-a], [x-b, y-b]]
        for labels in ("diagonal", "off-diagonal"):
            found = c.cells_auc(cells, labels)
            assert found["auc"] == 0.5
            assert not found["strict_separation"]
            assert found["margin"] <= 0


def test_nonseparable_witness_and_scope_sign_order():
    assert c.cells_auc([[1, -1], [-1, 1]], "diagonal") == {
        "auc": 1.0, "strict_separation": True, "margin": 2
    }
    assert c.scope_order([[0, 1], [-1, 0]])["strict_order"]
    assert not c.scope_order([[0, -1], [1, 0]])["strict_order"]
    assert math.isclose(c.auc([0], [1e-13]), 0.5)


def test_native_full_field_self_cosine():
    c.m.initialize()
    _, _, _, field = c.endpoint("A: exact é́.\nB: yes.")
    assert math.isclose(c.direct_cosine(field, field), 1.0)
    _, _, _, other = c.endpoint("A: exact é́.\nB: no.")
    assert c.direct_cosine(field, other) < 1.0

def test_existing_receipt_is_not_overwritten(monkeypatch, tmp_path):
    target = tmp_path / "sealed.json"
    target.write_bytes(b"historical")
    monkeypatch.setattr(c, "run", lambda: {"synthetic": "result"})
    monkeypatch.setattr(sys, "argv", ["role_window_controls", "--output", str(target)])
    with pytest.raises(FileExistsError):
        c.main()
    assert target.read_bytes() == b"historical"

# ratios: loc_comments=34:23 imports_exports=5:4 calls_definitions=17:4
