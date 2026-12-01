# ratios: loc_comments=148:33 imports_exports=11:8 calls_definitions=82:8
"""Falsifiers for the exact source and role-local SwDA comparison."""
# === CHECKS ===
# id: swda_census
#   proves: swda_exact_source
#   call: self::test_source_schema_and_role_census
#   mutates: none
#   cleanup: none
# id: swda_source_identity
#   proves: swda_exact_source
#   call: self::test_source_identity_and_complete_archive
#   mutates: filesystem
#   cleanup: pytest_tmp_path
# id: swda_output_guard
#   proves: swda_source_readonly
#   call: self::test_output_guard
#   mutates: filesystem
#   cleanup: pytest_tmp_path
# id: swda_published_evidence
#   proves: swda_exact_source
#   call: self::test_guarded_receipt_identity_and_scientific_invariance
#   mutates: none
#   cleanup: none
# id: swda_native_isolation
#   proves: swda_role_isolation
#   call: self::test_native_cosine_and_label_isolation
#   mutates: none
#   cleanup: none
# id: swda_tie_cluster
#   proves: swda_cluster_analysis
#   call: self::test_ties_and_cluster_analysis
#   mutates: none
#   cleanup: none
# === END CHECKS ===
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import zipfile

import pytest

from research.edcm import epicycle_projection as e
from research.edcm import swda_role as s
from research.edcm import multiwoz_projection as m


def row(i, caller, act, text="text"):
    values = dict.fromkeys(s.FIELDS, "")
    values.update(
        conversation_no="77", transcript_index=str(i), caller=caller,
        act_tag=act, text=text,
    )
    return values


def fixture_rows():
    return [
        row(0,"A","br"),
        row(1,"B","ar"),
        row(2,"B","aa"),
        row(3,"A","br"),
        row(4,"B","bk"),
        row(5,"A","aa",""),
        row(6,"B","sd"),
        row(7,"A","aa"),
    ]


def test_source_schema_and_role_census():
    rows = fixture_rows()
    selected, labels, excluded, all_labels, callers = s.eligible(rows)
    assert selected == {"R":[(0,1,1),(6,7,0)],"I":[(2,3,1),(3,4,0)]}
    assert excluded == {"R":{"same_speaker":1,"empty":1},"I":{"first":1}}
    assert sum(all_labels.values()) == sum(callers.values()) == 8
    for axis in s.AXES:
        assert sum(labels[axis].values()) == len(selected[axis])+sum(excluded[axis].values())
    rows[-1]["transcript_index"] = "9"
    with pytest.raises(ValueError,match="noncontiguous"):
        s.eligible(rows)
    rows[-1] = row(7,"Z","aa")
    with pytest.raises(ValueError,match="invalid caller"):
        s.eligible(rows)
    rows[-1] = row(7,"A","aa")
    rows[-1]["text"] = None
    with pytest.raises(ValueError,match="invalid row"):
        s.eligible(rows)


def test_source_identity_and_complete_archive(tmp_path):
    source = tmp_path
    subprocess.run(["git","init",str(source)],check=True,capture_output=True)
    (source/"README.md").write_text("Synthetic source")
    (source/"LICENSE").write_text("Synthetic notice")
    rows = fixture_rows()
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf,fieldnames=s.FIELDS)
    writer.writeheader();writer.writerows(rows)
    with zipfile.ZipFile(source/"swda.zip","w") as archive:
        archive.writestr("swda/sw00utt/sw_0001_0077.utt.csv",buf.getvalue())
    subprocess.run(["git","-C",str(source),"add","."],check=True,capture_output=True)
    subprocess.run(["git","-C",str(source),"-c","user.name=Test","-c","user.email=test@example.invalid","commit","-m","fixture"],check=True,capture_output=True)
    commit = subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()
    files = {name:sha256((source/name).read_bytes()).hexdigest() for name in ("README.md","LICENSE","swda.zip")}
    spec = {
        "source":{"commit":commit,"files":files,"expected_dialogues":1,"expected_rows":8,
                  "expected_callers":{"A":4,"B":4},"expected_missing_optional":{}},
        "candidate_tests":{
            "R":{"label_inventory":{"ar":1,"aa":3},"excluded":{"same_speaker":1,"empty":1},
                 "eligible":{"ar":1,"aa":1},"clusters":1,"endpoint_occurrences":4},
            "I":{"label_inventory":{"br":2,"bk":1},"excluded":{"first":1},
                 "eligible":{"br":1,"bk":1},"clusters":1,"endpoint_occurrences":3},
        },
    }
    tasks,inventory = s.source_dialogues(source,spec)
    assert inventory["rows"]==8 and len(tasks)==1
    spec["source"]["expected_rows"]=9
    with pytest.raises(ValueError,match="census mismatch"):
        s.source_dialogues(source,spec)
    (source/"swda.zip").write_bytes(b"corrupt")
    with pytest.raises(ValueError,match="source hash mismatch"):
        s.source_dialogues(source,spec)


def test_native_cosine_and_label_isolation():
    m.initialize()
    _,_,_,_,fields=e.prepared_origins()
    a,b="Café.\n A","I won’t."
    x,y=s.native_endpoint(a),s.native_endpoint(b)
    for text,endpoint in ((a,x),(b,y)):
        native,_=m.replay(m.close_round(text),text)
        public=e.validate_record(e.geometry.closed_record(native),expected_text=text)
        for i,axis in enumerate(s.AXES):
            direct=e.compare_fields(e.build_views(public)["recursive"],fields[axis]["recursive"])
            assert endpoint[0][i]==pytest.approx(direct["cosine"],abs=1e-12)
    for axis in s.AXES:
        forward=s.score_pair(x,y,axis); reverse=s.score_pair(y,x,axis)
        assert forward[0] == -reverse[0] == forward[1]-forward[2]
    _,left,_=s.score_dialogue((0,("unrelated",a,b,"later"),{"R":[(1,2,0)],"I":[(1,2,1)]}))
    _,right,_=s.score_dialogue((0,("changed unrelated",a,b,"changed later"),{"R":[(1,2,1)],"I":[(1,2,0)]}))
    for axis in s.AXES:
        assert left[axis][0][2]!=right[axis][0][2]
        assert left[axis][0][3:]==right[axis][0][3:]


def test_ties_and_cluster_analysis():
    values=[
        (0.0,0.0,0.0,-0.0,0.0,2),
        (0.0,0.0,0.0,-0.0,0.0,2),
        (1.0,1.0,0.0,-1.0,0.0,3),
        (0.5,0.5,0.0,-0.5,0.0,2),
    ]
    labels=[1,0,1,0];clusters=[0,0,1,1]
    result=s.summary(values,labels,clusters,272730,repetitions=50)
    assert result["scores"]["role_delta"]["auc"]==pytest.approx(.625)
    assert result["scores"]["reversed_roles"]["auc"]==pytest.approx(.375)
    assert result["scores"]["maintained_response_proxy"]["auc"]==.5
    assert result["paired_auc_role_delta_minus_response_only"]["descriptive_interval_95"]==[0.,0.]
    assert result["bootstrap_defined"]==50
    assert result==s.summary(values,labels,clusters,272730,repetitions=50)


def test_output_guard(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive = source / "swda.zip"
    archive.write_bytes(b"immutable")
    with pytest.raises(ValueError, match="outside source"):
        s.validate_output_path(source, source / "new.json")
    with pytest.raises(ValueError, match="outside source"):
        s.validate_output_path(source, archive)
    link = tmp_path / "source-alias"
    link.symlink_to(source, target_is_directory=True)
    with pytest.raises(ValueError, match="outside source"):
        s.validate_output_path(source, link / "new.json")
    hardlink = tmp_path / "hardlink"
    hardlink.hardlink_to(archive)
    with pytest.raises(ValueError, match="already exists"):
        s.validate_output_path(source, hardlink)
    assert archive.read_bytes() == b"immutable"
    good = tmp_path / "report.json"
    assert s.validate_output_path(source, good) == good
    assert not good.exists()


def test_guarded_receipt_identity_and_scientific_invariance():
    evidence = Path(s.__file__).with_name("evidence")
    original = json.loads((evidence/"swda-role-window-v1-pre-output-guard.json").read_bytes())
    guarded = json.loads((evidence/"swda-role-window-v1.json").read_bytes())
    assert guarded["instrument_sha256"] == sha256(Path(s.__file__).read_bytes()).hexdigest()
    assert guarded["protocol_sha256"] == sha256(s.PROTOCOL_PATH.read_bytes()).hexdigest()
    assert original["instrument_sha256"] != guarded["instrument_sha256"]
    for result in (original, guarded):
        stored = result.pop("receipt_sha256")
        assert stored == e.digest(result)
        assert set(result["comparison"]) == {"R","I"}
        result.pop("instrument_sha256")
    assert original == guarded
# ratios: loc_comments=148:33 imports_exports=11:8 calls_definitions=82:8
