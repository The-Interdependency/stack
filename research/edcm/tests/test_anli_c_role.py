# ratios: loc_comments=47:18 imports_exports=3:3 calls_definitions=25:4
"""Synthetic source/accounting and unchanged scorer witnesses."""
# === CHECKS ===
# id: anli_c_inventory_checks
#   proves: anli_c_source_exact
#   call: self::test_source_identity_census_and_clustering
#   mutates: tmp_path
#   cleanup: pytest fixture
# id: anli_c_role_checks
#   proves: anli_c_role_score
#   call: self::test_fixed_scorer_only_uses_exact_endpoints
#   mutates: test double
#   cleanup: pytest fixture
# id: anli_c_immutable_output
#   proves: anli_c_exclusive_output
#   call: self::test_output_guard_refuses_source_checkout_and_existing_evidence
#   mutates: tmp_path
#   cleanup: pytest fixture
# === END CHECKS ===
from hashlib import sha256

import pytest
from research.edcm import anli_c_role as a


def test_source_identity_census_and_clustering(tmp_path):
    path = tmp_path / "source.csv"
    raw = b"context,statement,uid,gold_label,ignored\r\nX,Y,a,c,z\r\nX,Z,b,e,z\r\nQ,W,c,n,z\r\n"
    path.write_bytes(raw)
    source = {"files": {"source.csv": sha256(raw).hexdigest()}, "csv_path": "source.csv",
              "expected_inventory": {"rows":3,"labels":{"c":1,"e":1,"n":1},
                                     "unique_uids":3,"unique_pairs":3,"unique_contexts":2,
                                     "eligible":2,"eligible_context_clusters":1,
                                     "eligible_unique_endpoints":3}}
    rows, inv = a.read_source(tmp_path, source)
    assert rows == [(0, "X", "Y", 1, 0), (1, "X", "Z", 0, 0)]
    assert inv["rows"] == 3 and inv["eligible"] == 2
    path.write_bytes(raw + b"Q,T,d,n,z\r\n")
    with pytest.raises(ValueError, match="source bytes differ"):
        a.read_source(tmp_path, source)
    bad = raw.replace(b",b,e,", b",a,e,")
    path.write_bytes(bad)
    source["files"]["source.csv"] = sha256(bad).hexdigest()
    with pytest.raises(ValueError, match="duplicate UID or pair"):
        a.read_source(tmp_path, source)


def test_fixed_scorer_only_uses_exact_endpoints(monkeypatch):
    calls = []
    identities = {"X": (0.25,0.0,1,"x"), "Y": (0.75,0.5,1,"y"), "Z": (0.125,0.0,1,"z")}
    def endpoint(text):
        calls.append(text)
        return identities[text]
    monkeypatch.setattr(a.c, "native_endpoint", endpoint)
    values, labels, clusters, n, digest = a.score_pairs([(0,"X","Y",1,0),(1,"X","Z",0,0)])
    assert calls == ["X","Y","Z"] and n == 3
    assert values.tolist() == [[0.5,0.75,0.25,-0.5,0.5,1.0],
                               [-0.125,0.125,0.25,0.125,0.0,1.0]]
    assert labels.tolist() == [1,0] and clusters.tolist() == [0,0]
    assert len(digest) == 64


def test_output_guard_refuses_source_checkout_and_existing_evidence(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(ValueError, match="inside licensed source"):
        a.guard_output(source, source / "new.json")
    output = tmp_path / "report.json"
    assert a.guard_output(source, output) == output
    output.write_text("sealed")
    with pytest.raises(ValueError, match="already exists"):
        a.guard_output(source, output)
    assert output.read_text() == "sealed"
# ratios: loc_comments=47:18 imports_exports=3:3 calls_definitions=25:4
