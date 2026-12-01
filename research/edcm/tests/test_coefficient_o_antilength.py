# ratios: loc_comments=46:18 imports_exports=6:3 calls_definitions=23:3
"""Scope inclusion and survivor-admission witnesses for the independent O falsifier."""
# === CHECKS ===
# id: coefficient_o_exact_primary
#   proves: coefficient_o_fixed_survivors
#   call: self::test_read_primary_exact_and_mutation_refusal
#   mutates: filesystem
#   cleanup: pytest_tmp_path
# id: coefficient_o_length_refusal
#   proves: coefficient_o_reversed_length
#   call: self::test_fixture_scope_and_length_validation
#   mutates: none
#   cleanup: none
# id: coefficient_o_receipt_complete
#   proves: coefficient_o_fixed_survivors, coefficient_o_reversed_length
#   call: self::test_supplement_receipt_complete
#   mutates: none
#   cleanup: none
# === END CHECKS ===
from hashlib import sha256
import json
from pathlib import Path

import pytest

from research.edcm import coefficient_o_antilength as a
from research.edcm import epicycle_projection as e


def test_read_primary_exact_and_mutation_refusal(tmp_path):
    protocol=json.loads(a.PROTOCOL.read_bytes())
    grid,stages=a.read_primary(protocol)
    assert len(grid)==2816
    assert len(stages[a.STAGES[0]])==144
    broken=tmp_path/"different.json.gz"
    broken.write_bytes(a.PRIMARY.read_bytes()+b"x")
    with pytest.raises(ValueError,match="compressed identity differs"):
        a.read_primary(protocol,broken)


def test_fixture_scope_and_length_validation():
    fixture={"universe":["a","b"],"sets":[["a"],["a","b"]],
             "x":["The long small value.","ALL."],"y":["Long small value.","All."],
             "length_policy":"strictly_shorter_expansion"}
    assert a.validate_fixture(fixture)==[[21,4],[17,4]]
    with pytest.raises(ValueError,match="strictly nested"):
        a.validate_fixture(fixture|{"sets":[["a"],["b"]]})
    with pytest.raises(ValueError,match="surface lengths differ"):
        a.validate_fixture(fixture|{"length_policy":"equal_scalar_length"})
    with pytest.raises(ValueError,match="unrecognized length policy"):
        a.validate_fixture(fixture|{"length_policy":"wrong"})


def test_supplement_receipt_complete():
    path=Path(a.__file__).with_name("evidence")/"coefficient-o-antilength-v1.json"
    receipt=json.loads(path.read_bytes())
    stored=receipt.pop("receipt_sha256")
    assert stored==e.digest(receipt)
    assert receipt["instrument_sha256"]==sha256(Path(a.__file__).read_bytes()).hexdigest()
    assert receipt["protocol_sha256"]==sha256(a.PROTOCOL.read_bytes()).hexdigest()
    _,stages=a.read_primary(json.loads(a.PROTOCOL.read_bytes()))
    assert receipt["tested_candidate_ids"]==stages[a.STAGES[0]]
    assert len(receipt["fixtures"])==5
    for fixture in receipt["fixtures"]:
        assert [r["candidate_id"] for r in fixture["results"]]==stages[a.STAGES[0]]
        for row in fixture["results"]:
            values=row["named_order_differences"]
            failed=[state for state in a.STATE_NAMES if values[state] is None or values[state]<=1e-12]
            if row["reversal_error"] is None or row["reversal_error"]>1e-12:
                failed.append("antisymmetry")
            assert row["failed_order_states"]==failed
            assert row["strict_order_and_reversal"]== (not failed)
    assert receipt["canon_selection"] is None
# ratios: loc_comments=46:18 imports_exports=6:3 calls_definitions=23:3
