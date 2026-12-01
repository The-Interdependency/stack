# ratios: loc_comments=131:66 imports_exports=7:14 calls_definitions=48:14
"""Negative witnesses for the UCHC-release comparison boundary.

The expensive source-bearing runs are explicit research captures; this suite
tests the pure decision contract without requiring external release artifacts.
"""
# === CHECKS ===
# id: check_edcm_uchc_release_equal_payloads
#   proves: edcm_uchc_release_equivalence
#   call: self::test_identical_semantic_payload_survives
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_payload_change
#   proves: edcm_uchc_release_equivalence
#   call: self::test_rehashed_changed_candidate_falsifies
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_capture_digest
#   proves: edcm_uchc_release_capture_integrity
#   call: self::test_capture_digest_drift_refuses
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_wrong_release_identity
#   proves: edcm_uchc_release_capture_integrity
#   call: self::test_wrong_release_identity_refuses_even_rehashed
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_historical_gate
#   proves: edcm_uchc_release_identity
#   call: self::test_candidate_admitted_by_historical_gate_falsifies
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_compare_cli
#   proves: edcm_uchc_release_equivalence
#   call: self::test_compare_cli_needs_only_captures
#   mutates: filesystem
#   cleanup: temporarydirectory_teardown
# id: check_edcm_uchc_release_output_existing
#   proves: edcm_uchc_release_evidence_immutable
#   call: self::test_existing_output_refused_unchanged
#   mutates: filesystem
#   cleanup: temporarydirectory_teardown
# id: check_edcm_uchc_release_output_checkout
#   proves: edcm_uchc_release_evidence_immutable
#   call: self::test_output_under_git_checkout_refused
#   mutates: filesystem
#   cleanup: temporarydirectory_teardown
# id: check_edcm_uchc_release_historical_seal
#   proves: edcm_uchc_release_equivalence
#   call: self::test_rehashed_wrong_historical_seal_falsifies
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_fixed_instrument
#   proves: edcm_uchc_release_capture_integrity
#   call: self::test_identically_wrong_instrument_falsifies
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_fixed_runtime
#   proves: edcm_uchc_release_capture_integrity
#   call: self::test_identically_wrong_runtime_falsifies
#   mutates: none
#   cleanup: none
# id: check_edcm_uchc_release_fixed_authority
#   proves: edcm_uchc_release_capture_integrity
#   call: self::test_identically_wrong_geometry_authority_falsifies
#   mutates: none
#   cleanup: none
# === END CHECKS ===
from copy import deepcopy
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest

from research.edcm import uchc_release_qualification as q


def seal(capture):
    capture.pop("capture_sha256", None)
    capture["capture_sha256"] = q.sha(q.canonical(capture))
    return capture


def fixture_capture(role):
    context = q.PROTOCOL["source_context"]
    return seal({
        "schema": "edcm.uchc-release-qualification-capture/1",
        "role": role,
        "protocol_sha256": q.sha(q.PROTOCOL_PATH.read_bytes()),
        "harness_sha256": q.sha(Path(q.__file__).read_bytes()),
        "instrument_sha256": q.HISTORICAL_INSTRUMENT_SHA256,
        "numeric_runtime": {
            **q.PROTOCOL["runtime"], "platform": "Linux", "machine": "x86_64",
        },
        "producer_checks": {
            "edcm": {"source_identity": context["edcm"]},
            "ucns": {"source_identity": context["ucns"]},
            "uchc": {
                "source_identity": deepcopy(context[f"{role}_uchc"]),
                "version": context[f"{role}_uchc"]["version"],
            },
        },
        "geometry_authority": {"commit": context["ucns"]},
        "wheel_package_member_sha256s": {"member.py": "fixture"},
        "historical_producer_gate": "PASS" if role == "baseline" else "REJECTED_AS_REQUIRED",
        "historical_receipt_sha256": q.HISTORICAL_RECEIPT_SHA256 if role == "baseline" else None,
        "historical_seal_comparison": {
            "receipt_sha256": q.HISTORICAL_RECEIPT_SHA256,
            "payload_byte_identical": True,
            "full_receipt_byte_identical": True,
            "identity_fields_changed": [],
        } if role == "baseline" else None,
        "frozen_payload": {"origin": {"placement": [1], "additive": [0]}},
        "probes": [{"source": "e\u0301\r\n", "value": 3}],
    })


def test_identical_semantic_payload_survives():
    result = q.compare(fixture_capture("baseline"), fixture_capture("candidate"))
    assert result["status"] == "SURVIVED"
    assert all(result["checks"].values())


def test_rehashed_changed_candidate_falsifies():
    candidate = fixture_capture("candidate")
    candidate["frozen_payload"]["origin"]["placement"] = [2]
    result = q.compare(fixture_capture("baseline"), seal(candidate))
    assert result["status"] == "FALSIFIED"
    assert result["checks"]["full_payload_byte_identical"] is False


def test_capture_digest_drift_refuses():
    candidate = fixture_capture("candidate")
    candidate["probes"][0]["source"] = "changed"
    with pytest.raises(ValueError, match="capture digest differs"):
        q.compare(fixture_capture("baseline"), candidate)


def test_wrong_release_identity_refuses_even_rehashed():
    candidate = fixture_capture("candidate")
    candidate["producer_checks"]["uchc"]["source_identity"]["sha256"] = "wrong"
    with pytest.raises(ValueError, match="capture UCHC identity differs"):
        q.compare(fixture_capture("baseline"), seal(candidate))


def test_candidate_admitted_by_historical_gate_falsifies():
    candidate = fixture_capture("candidate")
    candidate["historical_producer_gate"] = "PASS"
    result = q.compare(fixture_capture("baseline"), seal(candidate))
    assert result["status"] == "FALSIFIED"
    assert result["checks"]["historical_gate_preserved"] is False



def test_compare_cli_needs_only_captures():
    with TemporaryDirectory() as directory:
        directory = Path(directory)
        baseline = directory / "baseline.json"
        candidate = directory / "candidate.json"
        output = directory / "decision.json"
        baseline.write_bytes(q.canonical(fixture_capture("baseline")))
        candidate.write_bytes(q.canonical(fixture_capture("candidate")))
        with patch("sys.argv", ["qualification", "compare", str(baseline),
                                str(candidate), "--output", str(output)]):
            assert q.main() == 0
        assert b'"status":"SURVIVED"' in output.read_bytes()



def test_existing_output_refused_unchanged():
    with TemporaryDirectory() as directory:
        output = Path(directory) / "historic.json"
        output.write_bytes(b"prior-seal")
        with pytest.raises(ValueError, match="output already exists"):
            q.write_fresh_output(output, b"replacement")
        assert output.read_bytes() == b"prior-seal"


def test_output_under_git_checkout_refused():
    with TemporaryDirectory() as directory:
        subprocess.run(["git", "init", "-q", directory], check=True)
        output = Path(directory) / "new-evidence.json"
        with pytest.raises(ValueError, match="outside Git repositories"):
            q.write_fresh_output(output, b"new")
        assert not output.exists()



def test_rehashed_wrong_historical_seal_falsifies():
    for field in ("payload_byte_identical", "full_receipt_byte_identical"):
        baseline = fixture_capture("baseline")
        baseline["historical_seal_comparison"][field] = False
        result = q.compare(seal(baseline), fixture_capture("candidate"))
        assert result["status"] == "FALSIFIED"
        assert result["checks"]["historical_seal_replayed"] is False
    baseline = fixture_capture("baseline")
    baseline["historical_receipt_sha256"] = "wrong"
    baseline["historical_seal_comparison"]["receipt_sha256"] = "wrong"
    result = q.compare(seal(baseline), fixture_capture("candidate"))
    assert result["status"] == "FALSIFIED"
    assert result["checks"]["historical_seal_replayed"] is False


def test_identically_wrong_instrument_falsifies():
    baseline = fixture_capture("baseline")
    candidate = fixture_capture("candidate")
    baseline["instrument_sha256"] = candidate["instrument_sha256"] = "wrong"
    result = q.compare(seal(baseline), seal(candidate))
    assert result["status"] == "FALSIFIED"
    assert result["checks"]["same_instrument"] is False


def test_identically_wrong_runtime_falsifies():
    baseline = fixture_capture("baseline")
    candidate = fixture_capture("candidate")
    for key in q.PROTOCOL["runtime"]:
        baseline["numeric_runtime"][key] = candidate["numeric_runtime"][key] = "wrong"
        result = q.compare(seal(baseline), seal(candidate))
        assert result["status"] == "FALSIFIED"
        assert result["checks"]["same_runtime"] is False
        baseline["numeric_runtime"][key] = candidate["numeric_runtime"][key] = q.PROTOCOL["runtime"][key]


def test_identically_wrong_geometry_authority_falsifies():
    baseline = fixture_capture("baseline")
    candidate = fixture_capture("candidate")
    baseline["geometry_authority"]["commit"] = candidate["geometry_authority"]["commit"] = "wrong"
    result = q.compare(seal(baseline), seal(candidate))
    assert result["status"] == "FALSIFIED"
    assert result["checks"]["same_native_authority"] is False

# ratios: loc_comments=131:66 imports_exports=7:14 calls_definitions=48:14
