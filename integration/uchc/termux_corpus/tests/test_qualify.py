"""Independent fail-closed witnesses for the installed Termux aggregate consumer.

Run through isolated installed Python with unittest discover; no source-package
path is injected. Tiny Git repositories expose inventory and recovery failures.
"""
from copy import deepcopy
from hashlib import sha256
import importlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


PATH = Path(__file__).resolve().parents[1] / "qualify.py"
SPEC = importlib.util.spec_from_file_location("termux_qualify_under_test", PATH)
Q = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(Q)


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.call("init", "-q")
        self.inputs = {"A.java": b"class A { String s = \"\xc3\xa9\"; }\n",
                       "a.c": b"int f(void) { return 1; }\n",
                       "a.cpp": b"int main() { return 0; }\n"}
        for path, data in self.inputs.items():
            (self.repo / path).write_bytes(data)
        self.commit()
        self.contract = deepcopy(Q.load_contract())
        self.contract["source"]["commit"] = self.call("rev-parse", "HEAD").decode().strip()
        self.contract["source"]["tree"] = self.call("rev-parse", "HEAD^{tree}").decode().strip()
        rows = []
        for path, language in (("A.java", "java"), ("a.c", "c"), ("a.cpp", "cpp")):
            data = self.inputs[path]
            rows.append({"path": path, "language": language, "mode": "100644",
                         "git_blob": self.call("rev-parse", "HEAD:" + path).decode().strip(),
                         "source_sha256": sha256(data).hexdigest(), "bytes": len(data),
                         "physical_scalars": len(data.decode("utf-8"))})
        self.contract["source"].update(files=rows, file_count=3,
            language_counts={"java": 1, "c": 1, "cpp": 1},
            source_bytes=sum(map(len, self.inputs.values())), files_sha256=Q.digest(Q.wire(rows)))
        self.calls = []
        self.apis = {name: self.api(name) for name in ("java", "c", "cpp")}

    def call(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE)

    def commit(self):
        self.call("add", ".")
        self.call("-c", "user.name=Corpus Test", "-c", "user.email=corpus@example.invalid",
                  "commit", "-qm", "fixed corpus")

    def api(self, language):
        def construct(data, *, source_id):
            self.calls.append(source_id)
            return {"profile": self.contract["profiles"][language],
                    "ucns_commit": self.contract["packages"]["ucns"]["commit"],
                    "source_id": source_id, "input_bytes": len(data),
                    "source_sha256": sha256(data).hexdigest(), "receipt": "a" * 64,
                    "translation": {"status": "ok"}, "fixture_bytes": data}

        def replay(record):  # No original argument exists: recovery cannot copy it.
            return record["fixture_bytes"]

        return SimpleNamespace(construct=construct, replay=replay)

    def test_every_language_and_nonascii_byte_count_is_retained(self):
        result = Q.qualify(self.repo, self.contract, self.apis)
        self.assertEqual(result["file_count"], 3)
        self.assertEqual(result["source_bytes"], sum(map(len, self.inputs.values())))
        self.assertEqual(result["recovered_bytes"], result["source_bytes"])
        self.assertEqual(self.calls, ["A.java", "a.c", "a.cpp"])
        self.assertEqual(result["languages"]["java"]["source_bytes"] -
                         result["languages"]["java"]["physical_scalars"], 1)
        self.assertEqual(result["native_witnesses"]["status"], "not_requested")
        self.assertEqual(result["scope"], "physical-source")

    def test_working_files_never_replace_pinned_git_objects(self):
        (self.repo / "A.java").unlink()
        (self.repo / "a.cpp").write_bytes(b"host working tree corruption")
        result = Q.qualify(self.repo, self.contract, self.apis)
        self.assertEqual([row["recovered_sha256"] for row in result["files"]],
                         [sha256(data).hexdigest() for data in self.inputs.values()])

    def test_missing_inventory_file_refuses_before_construction(self):
        self.contract["source"]["files"].pop()
        with self.assertRaisesRegex(Q.QualificationError, "inventory differs"):
            Q.qualify(self.repo, self.contract, self.apis)
        self.assertEqual(self.calls, [])

    def test_extra_git_source_refuses_before_construction(self):
        (self.repo / "extra.java").write_bytes(b"class Extra {}\n")
        self.commit()
        self.contract["source"]["commit"] = self.call("rev-parse", "HEAD").decode().strip()
        self.contract["source"]["tree"] = self.call("rev-parse", "HEAD^{tree}").decode().strip()
        with self.assertRaisesRegex(Q.QualificationError, "inventory differs"):
            Q.qualify(self.repo, self.contract, self.apis)
        self.assertEqual(self.calls, [])

    def test_nonregular_source_refuses(self):
        (self.repo / "linked.java").symlink_to("A.java")
        self.commit()
        self.contract["source"]["commit"] = self.call("rev-parse", "HEAD").decode().strip()
        self.contract["source"]["tree"] = self.call("rev-parse", "HEAD^{tree}").decode().strip()
        with self.assertRaisesRegex(Q.QualificationError, "nonregular source"):
            Q.qualify(self.repo, self.contract, self.apis)

    def test_missing_git_blob_refuses(self):
        blob = self.contract["source"]["files"][0]["git_blob"]
        (self.repo / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        with self.assertRaises(subprocess.CalledProcessError):
            Q.qualify(self.repo, self.contract, self.apis)

    def test_wrong_tree_identity_refuses(self):
        self.contract["source"]["tree"] = "0" * 40
        with self.assertRaisesRegex(Q.QualificationError, "source tree differs"):
            Q.qualify(self.repo, self.contract, self.apis)

    def test_wrong_source_digest_refuses(self):
        self.contract["source"]["files"][0]["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(Q.QualificationError, "source bytes differ"):
            Q.qualify(self.repo, self.contract, self.apis)

    def test_one_refused_file_fails_entire_corpus(self):
        def refuse(*args, **kwargs):
            raise ValueError("unadmitted fixture")
        self.apis["c"].construct = refuse
        with self.assertRaisesRegex(Q.QualificationError, "refused a.c"):
            Q.qualify(self.repo, self.contract, self.apis)
        self.assertNotIn("a.cpp", self.calls)

    def test_corrupt_recovered_bytes_fail(self):
        self.apis["java"].replay = lambda record: b"different"
        with self.assertRaisesRegex(Q.QualificationError, "recovered source differs"):
            Q.qualify(self.repo, self.contract, self.apis)

    def test_translation_refusal_is_not_silently_counted(self):
        original = self.apis["java"].construct
        def refused_translation(*args, **kwargs):
            result = original(*args, **kwargs)
            result["translation"]["status"] = "refused"
            return result
        self.apis["java"].construct = refused_translation
        with self.assertRaisesRegex(Q.QualificationError, "translation refused"):
            Q.qualify(self.repo, self.contract, self.apis)


class ContractAndInstallTests(unittest.TestCase):
    def test_current_contract_binds_208_files_and_current_tree(self):
        contract = Q.load_contract()
        self.assertEqual(contract["source"]["file_count"], 208)
        self.assertEqual(contract["source"]["language_counts"], {"java": 205, "c": 2, "cpp": 1})
        self.assertEqual(contract["source"]["source_bytes"], 2_200_287)
        self.assertEqual(contract["source"]["tree"], "9fd5749a0c4ab6415ddfd29d62913005c81efdfe")

    def test_global_participant_identities_match_the_scoped_contract(self):
        contract = Q.load_contract()
        manifest = json.loads((Q.STACK / "stack-manifest.json").read_text())
        actual = {(row["repository"], row["commit"]) for row in manifest["research_participants"]
                  if row["workspace"] == "integration/uchc/termux_corpus/"}
        expected = {(row["repository"], row["commit"]) for row in contract["work_graph"]["repositories"]}
        self.assertEqual(actual, expected)

    def test_empty_inventory_fails_even_with_new_inventory_hash(self):
        contract = Q.load_contract()
        contract["source"]["files"] = []
        contract["source"]["files_sha256"] = Q.digest(Q.wire([]))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "contract.json"
            path.write_text(json.dumps(contract))
            with self.assertRaisesRegex(Q.QualificationError, "empty or incomplete"):
                Q.load_contract(path)

    def test_changed_graph_is_not_accepted_as_original_identity(self):
        contract = Q.load_contract()
        contract["work_graph"]["repositories"][0]["commit"] = "0" * 40
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "contract.json"
            path.write_text(json.dumps(contract))
            with self.assertRaisesRegex(Q.QualificationError, "work graph digest"):
                Q.load_contract(path)

    def test_locked_installed_runtime_and_public_apis(self):
        contract = Q.load_contract()
        for name in ("ucns", "uchc"):
            Q.verify_distribution(name, contract["packages"][name])
        for language, name in Q.MODULES.items():
            data = b"// retained \xc3\xa9\r\n"
            row, recovered = Q.recover_file(data, {"path": "fixture." + language, "language": language},
                                           importlib.import_module(name), contract)
            self.assertEqual(recovered, data)
            self.assertEqual(row["recovered_bytes"], 16)
            self.assertEqual(row["recovered_sha256"], sha256(data).hexdigest())

    def test_installed_module_shadow_is_refused(self):
        contract = Q.load_contract()
        module = importlib.import_module("java_gonol")
        with patch.object(module, "__file__", "/untrusted/java_gonol/__init__.py"):
            with self.assertRaisesRegex(Q.QualificationError, "shadowed"):
                Q.verify_distribution("uchc", contract["packages"]["uchc"])

    def test_modified_installed_file_manifest_refuses(self):
        spec = deepcopy(Q.load_contract()["packages"]["uchc"])
        spec["runtime_files"]["java_gonol/source.py"] = "0" * 64
        with self.assertRaisesRegex(Q.QualificationError, "installed file digest differs"):
            Q.verify_distribution("uchc", spec)

    def test_modified_installed_runtime_bytes_are_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            name = "java_gonol/__init__.py"
            path = root / name
            path.parent.mkdir()
            path.write_bytes(b"tampered installed bytes")
            expected = sha256(b"source-owned bytes").digest()
            entry = Q.importlib.metadata.PackagePath(name)
            entry.hash = Q.importlib.metadata.FileHash(
                "sha256=" + Q.base64.urlsafe_b64encode(expected).rstrip(b"=").decode())
            distribution = SimpleNamespace(version="fixture", files=[entry], locate_file=lambda item: root / str(item))
            spec = {"version": "fixture", "runtime_files": {name: expected.hex()}, "public_modules": []}
            with patch.object(Q.importlib.metadata, "distribution", return_value=distribution), patch.object(Q.sys, "prefix", temp):
                with self.assertRaisesRegex(Q.QualificationError, "installed file digest differs"):
                    Q.verify_distribution("uchc", spec)

    def test_wrong_archive_refuses_before_package_import(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "uchc-0.2.0a11-py3-none-any.whl"
            archive.write_bytes(b"not the published archive")
            with patch.object(Q, "verify_distribution") as verify:
                with self.assertRaisesRegex(Q.QualificationError, "not the locked"):
                    Q.installed_apis(Q.load_contract(), archive)
                verify.assert_not_called()

    def receipts(self):
        contract = Q.load_contract()
        payload = {"files": [{"path": "retained.java", "receipt": "a" * 64}], "scope": "test-only",
                   "package_verification": {"mode": "frozen-a11"}}
        return [{"schema": "uchc.termux-corpus-receipt/1", "archive": archive,
                 "qualification": deepcopy(payload), "qualification_sha256": Q.digest(Q.wire(payload)),
                 "observations_sha256": Q.digest(Q.wire(Q.observations(payload)))}
                for archive in contract["packages"]["uchc"]["artifacts"]]

    def test_archive_comparison_checks_every_file_receipt(self):
        first, second = self.receipts()
        Q.compare(first, second)
        second["qualification"]["files"][0]["receipt"] = "b" * 64
        second["qualification_sha256"] = Q.digest(Q.wire(second["qualification"]))
        second["observations_sha256"] = Q.digest(Q.wire(Q.observations(second["qualification"])))
        with self.assertRaisesRegex(Q.QualificationError, "qualification differs"):
            Q.compare(first, second)

    def test_same_archive_is_not_cross_archive_evidence(self):
        first, _ = self.receipts()
        with self.assertRaisesRegex(Q.QualificationError, "one wheel and one"):
            Q.compare(first, deepcopy(first))

    def test_unknown_comparison_archive_is_refused(self):
        first, second = self.receipts()
        second["archive"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(Q.QualificationError, "archive is not locked"):
            Q.compare(first, second)

    def test_native_helper_hash_drift_refuses_before_import(self):
        spec = deepcopy(Q.load_contract()["native_witnesses"]["java"])
        spec["helper_sha256"] = "0" * 64
        with self.assertRaisesRegex(Q.QualificationError, "native helper drift"):
            Q.witness_helper(spec, "java")


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.contract = Q.load_contract()
        self.manifest = {"version": "0.2.0a12", "files": {}}
        for name in ("java_gonol", "c_gonol", "cpp_gonol"):
            path = self.repo / "programming" / name / "__init__.py"
            path.parent.mkdir(parents=True)
            data = b"# source-owned candidate fixture\n"
            path.write_bytes(data)
            self.manifest["files"][name + "/__init__.py"] = sha256(data).hexdigest()
        (self.repo / "pyproject.toml").write_text(
            '[project]\nname="uchc"\nversion="0.2.0a12"\n[tool.setuptools.package-dir]\n' +
            ''.join(f'{name}="programming/{name}"\n' for name in ("java_gonol", "c_gonol", "cpp_gonol")))
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Candidate Test", "-c", "user.email=candidate@example.invalid",
                 "commit", "-qm", "candidate source fixture")
        self.commit = self.git("rev-parse", "HEAD").decode().strip()
        self.manifest_path = self.repo / "manifest.json"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE)

    def check(self):
        self.manifest_path.write_text(json.dumps(self.manifest))
        return Q.candidate_package(self.contract, self.manifest_path, self.repo, self.commit)

    def test_complete_candidate_manifest_binds_git_commit_and_tree(self):
        spec, verification = self.check()
        self.assertEqual(spec["version"], "0.2.0a12")
        self.assertEqual(spec["runtime_files"], self.manifest["files"])
        self.assertEqual(verification["mode"], "source-candidate")
        self.assertEqual(verification["commit"], self.commit)
        self.assertEqual(verification["tree"], self.git("rev-parse", "HEAD^{tree}").decode().strip())
        self.assertEqual(self.contract["source"]["file_count"], 208)
        self.assertEqual(self.contract["packages"]["uchc"]["version"], "0.2.0a11")

    def test_partial_candidate_manifest_is_refused(self):
        del self.manifest["files"]["c_gonol/__init__.py"]
        with self.assertRaisesRegex(Q.QualificationError, "complete source Git inventory"):
            self.check()

    def test_wrong_candidate_source_bytes_are_refused(self):
        self.manifest["files"]["c_gonol/__init__.py"] = "0" * 64
        with self.assertRaisesRegex(Q.QualificationError, "complete source Git inventory"):
            self.check()

    def test_wrong_candidate_version_is_refused(self):
        self.manifest["version"] = "0.2.0a11"
        with self.assertRaisesRegex(Q.QualificationError, "complete source Git inventory"):
            self.check()

    def test_candidate_manifest_cannot_substitute_working_tree_bytes(self):
        (self.repo / "programming/c_gonol/__init__.py").write_bytes(b"uncommitted change")
        spec, _ = self.check()
        self.assertEqual(spec["runtime_files"]["c_gonol/__init__.py"],
                         sha256(b"# source-owned candidate fixture\n").hexdigest())

    def test_candidate_requires_full_commit(self):
        self.manifest_path.write_text(json.dumps(self.manifest))
        with self.assertRaisesRegex(Q.QualificationError, "full source commit"):
            Q.candidate_package(self.contract, self.manifest_path, self.repo, "HEAD")

    def test_partial_candidate_cli_arguments_refuse_before_install(self):
        result = subprocess.run([Q.sys.executable, "-I", str(PATH), str(self.repo),
                                 "--artifact", str(self.repo / "absent.whl"),
                                 "--out", str(self.repo / "out.json"),
                                 "--candidate-commit", self.commit], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("requires manifest, source checkout and full commit together", result.stderr)
        self.assertFalse((self.repo / "out.json").exists())

    def test_candidate_archive_must_match_real_installed_origin(self):
        # Runtime files are the real verified install; the supplied archive is different.
        archive = self.repo / "uchc-0.2.0a11-py3-none-any.whl"
        archive.write_bytes(b"different candidate archive")
        candidate = (self.contract["packages"]["uchc"], {"mode": "source-candidate"})
        with self.assertRaisesRegex(Q.QualificationError, "archive origin differs"):
            Q.installed_apis(self.contract, archive, candidate)

    def test_candidate_install_cannot_omit_source_owned_runtime(self):
        spec, _ = self.check()
        # The fixture manifest describes only its three files. This real 88-file
        # installation is a different complete inventory and must be refused.
        with self.assertRaisesRegex(Q.QualificationError, "version differs|runtime inventory differs"):
            Q.verify_distribution("uchc", spec)

    def test_candidate_and_frozen_receipts_cannot_compare_equal(self):
        first, second = ContractAndInstallTests().receipts()
        second["qualification"]["package_verification"] = {"mode": "source-candidate"}
        second["qualification_sha256"] = Q.digest(Q.wire(second["qualification"]))
        with self.assertRaisesRegex(Q.QualificationError, "qualification differs"):
            Q.compare(first, second)

    def test_mode_independent_observations_retain_every_file_and_native_result(self):
        first, second = ContractAndInstallTests().receipts()
        second["qualification"]["package_verification"] = {"mode": "source-candidate"}
        self.assertEqual(Q.observations(first["qualification"]), Q.observations(second["qualification"]))
        second["qualification"]["files"][0]["receipt"] = "b" * 64
        self.assertNotEqual(Q.observations(first["qualification"]), Q.observations(second["qualification"]))


if __name__ == "__main__":
    unittest.main()
