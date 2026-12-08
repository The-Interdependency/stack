"""Verify the active UCHC selection and its installed, digest-locked wheel.

Usage: python -I integration/uchc/verify_release.py [WHEEL]
Without WHEEL, check projections only. Neither mode establishes publication or
replaces complete-corpus acceptance. Historical experiment pins are not inputs.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib
from importlib.metadata import distribution
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
SELECTION = "integration/uchc/current-release.json"
PROJECTIONS = (
    SELECTION,
    "integration/uchc/halving-requirements.txt",
    "integration/uchc/python-requirements.txt",
    "integration/uchc/cpp-requirements.txt",
    "integration/uchc/construction-requirements.txt",
    "integration/uchc/skill_resolver/source.json",
    "integration/uchc/termux_corpus/contract.json",
    "research/zfae/UCHC_INPUT.json",
    "research/zfae/BASE.json",
    "ahbg/integration/UCHC_STRUCTURAL.json",
    "ahbg/integration/work-graph.json",
    "research/english-gonol/BASE.json",
    "research/english-gonol/MIGRATION.json",
    "research/python-gonol/BASE.json",
    "research/cpp-gonol/BASE.json",
    "stack-manifest.json",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def projections(root: Path = ROOT) -> dict:
    """Refuse split release identities without rewriting older evidence."""
    def read(path):
        return json.loads((root / path).read_bytes())

    selected = read(SELECTION)
    require(selected.get("schema") == "stack.uchc.release-consumption"
            and selected.get("version") == "1.0.0", "unsupported release selection")
    version, digest, source = (selected[k] for k in
                               ("package_version", "wheel_sha256", "source_commit"))
    require(re.fullmatch(r"0\.2\.0a[0-9]+", version) is not None,
            "invalid selected package version")
    require(re.fullmatch(r"[0-9a-f]{64}", digest) is not None
            and re.fullmatch(r"[0-9a-f]{40}", source) is not None,
            "immutable source and wheel identities required")
    require(selected["package"] == "uchc"
            and selected["source_repository"] == "The-Interdependency/uchc"
            and selected["authority_transfer"] is False, "release authority differs")
    wheel = f"uchc-{version}-py3-none-any.whl"
    tag_url = f"https://github.com/The-Interdependency/uchc/releases/tag/uchc-v{version}"
    wheel_url = tag_url.replace("/tag/", "/download/") + "/" + wheel
    require(selected["wheel"] == wheel and selected["wheel_url"] == wheel_url
            and selected["release_url"] == tag_url, "selected artifact URL differs")
    sdist = f"uchc-{version}.tar.gz"
    require(selected["sdist"] == sdist
            and re.fullmatch(r"[0-9a-f]{64}", selected["sdist_sha256"]) is not None
            and selected["sdist_url"] == tag_url.replace("/tag/", "/download/") + "/" + sdist,
            "selected source archive differs")
    require(selected.get("hmmm"), "release boundaries must remain visible")

    for name in ("halving", "python", "cpp"):
        path = f"integration/uchc/{name}-requirements.txt"
        requirement = "uchc @ " + wheel_url if name == "halving" else "uchc==" + version
        require((root / path).read_text().strip() == requirement + " --hash=sha256:" + digest,
                path + ": selected wheel differs")

    def same(record, fields, name):
        require(all(record.get(k) == selected[k] for k in fields), name + ": release drift")

    for path in ("research/zfae/UCHC_INPUT.json", "ahbg/integration/UCHC_STRUCTURAL.json"):
        lock = read(path)
        same(lock, ("package_version", "source_commit", "wheel", "wheel_sha256", "release_url"), path)
        require(lock["authority_transfer"] is False, path + ": authority transfer refused")
        require(lock["release_selection"] == SELECTION, path + ": missing selection link")
    same(read("research/zfae/BASE.json")["input_release"],
         ("source_commit", "wheel_sha256"), "ZFAE BASE")
    same(read("research/english-gonol/BASE.json")["ordinal_halving_consumer"],
         ("source_commit", "wheel_url", "wheel_sha256"), "English BASE")
    migration = read("research/english-gonol/MIGRATION.json")
    same(migration["active_consumer_release"],
         ("source_commit", "package_version", "wheel_sha256"), "English migration")
    require(migration["state"] == "extracted"
            and migration["active_consumer_release"]["authority_transfer"] is False,
            "artifact selection must not graduate English")
    same(read("research/python-gonol/BASE.json")["package_consumer"],
         ("source_commit", "package_version", "wheel", "wheel_sha256"), "Python BASE")
    cpp = read("research/cpp-gonol/BASE.json")
    require(cpp["artifact"] == {"name": wheel, "sha256": digest}, "C++ artifact drift")
    # The C++ value forge and skill resolver also consume the construction package.
    # Its independent archive has its own source and digest in the work graph.
    rows = read("stack-manifest.json")["research_participants"]

    def construction_identity(part, field, pattern):
        matches = [r for r in rows if r["workspace"] == "integration/uchc/"
                   and r["participant_id"] == "language-construction-" + part]
        require(len(matches) == 1 and matches[0]["repository"] == selected["source_repository"]
                and matches[0]["authority_transfer"] is False
                and re.fullmatch(pattern, matches[0].get(field, "")),
                "invalid construction " + part + " identity")
        return matches[0][field]

    construction_source = construction_identity("source", "commit", r"[0-9a-f]{40}")
    construction_hash = construction_identity("wheel", "artifact_sha256", r"[0-9a-f]{64}")
    construction_version = read("integration/uchc/skill_resolver/source.json")["uchc"]["version"]
    require(re.fullmatch(r"0\.2\.0a[0-9]+", construction_version), "invalid skill resolver version")
    construction_url = (f"https://github.com/{selected['source_repository']}/releases/download/"
                        f"uchc-v{construction_version}/uchc-{construction_version}-py3-none-any.whl")
    requirement = (root / "integration/uchc/construction-requirements.txt").read_text().strip()
    require(requirement == f"uchc @ {construction_url} --hash=sha256:{construction_hash}",
            "skill resolver construction release drift")
    cpp_inputs = [r for r in cpp["inputs"] if r["repository"] == selected["source_repository"]]
    require(len(cpp_inputs) == 3 and
            sorted(r["commit"] for r in cpp_inputs) == sorted((source, source, construction_source)),
            "C++ source selection drift")
    termux = read("integration/uchc/termux_corpus/contract.json")["packages"]["uchc"]
    archives = {row["kind"]: (row["filename"], row["sha256"]) for row in termux["artifacts"]}
    require(termux["repository"] == selected["source_repository"]
            and termux["commit"] == source and termux["version"] == version
            and len(termux["artifacts"]) == 2
            and archives == {"wheel": (wheel, digest), "sdist": (sdist, selected["sdist_sha256"])},
            "Termux frozen archive selection drift")
    ahbg = [r for r in read("ahbg/integration/work-graph.json")["participants"]
            if r["repository"] == "The-Interdependency/uchc"]
    require(len(ahbg) == 1 and ahbg[0]["artifact_source_commit"] == source
            and ahbg[0]["structural_artifact_source_commit"] == source, "AHBG source projection drift")
    expected = {
        ("research/python-gonol/", "python-uchc-package"): ("commit", source),
        ("research/cpp-gonol/", "cpp-uchc-package"): ("commit", source),
        ("research/cpp-gonol/", "cpp-uchc-halving"): ("commit", source),
        ("research/zfae/", "uchc-input-release"): ("commit", source),
        ("integration/uchc/", "ordinal-halving-language"): ("commit", source),
        ("integration/uchc/", "ordinal-halving-wheel"): ("artifact_sha256", digest),
        ("integration/uchc/termux_corpus/", "termux-uchc-candidate"): ("commit", source),
    }
    for key, (field, value) in expected.items():
        matches = [r for r in rows if (r["workspace"], r["participant_id"]) == key]
        require(len(matches) == 1 and matches[0].get(field) == value
                and matches[0]["authority_transfer"] is False, "Stack release projection drift: " + str(key))
    return selected


def installed(wheel: Path, root: Path = ROOT) -> dict:
    """Reuse Stack's installed-file verifier and independently compare wheel bytes."""
    selected = projections(root)
    require(wheel.name == selected["wheel"]
            and sha256(wheel.read_bytes()).hexdigest() == selected["wheel_sha256"],
            "selected wheel bytes differ")
    path = root / "research/zfae/uchc_input.py"
    spec = spec_from_file_location("stack_uchc_input_verifier", path)
    verifier = module_from_spec(spec)
    spec.loader.exec_module(verifier)
    lock = json.loads((root / "research/zfae/UCHC_INPUT.json").read_bytes())
    identity = verifier.verify_install(lock)
    dist = distribution("uchc")
    payloads = 0
    with ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.endswith("/") or ".dist-info/" in name:
                continue
            require(Path(dist.locate_file(name)).read_bytes() == archive.read(name),
                    "installed wheel payload differs: " + name)
            payloads += 1
    imports = {}
    for name in ("uchc_halving", "python_gonol", "cpp_gonol",
                 "english_gonol.inference_input", "english_gonol.structural_query"):
        module = importlib.import_module(name)
        file = name.replace(".", "/") + ("/__init__.py" if hasattr(module, "__path__") else ".py")
        require(Path(module.__file__).resolve() == Path(dist.locate_file(file)).resolve(),
                "source-shadowed consumer import: " + name)
        imports[name] = sha256(Path(module.__file__).read_bytes()).hexdigest()
    return {"scope": "active selection, installed wheel identity and import origins",
            "source_commit": selected["source_commit"], **identity,
            "verified_payloads": payloads, "imports": imports,
            "public_retrieval": "not established by local archive verification",
            "complete_corpus_acceptance": "separate required gates",
            "authority_transfer": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, nargs="?")
    args = parser.parse_args()
    result = installed(args.wheel) if args.wheel else {
        "scope": "active release projections", "package_version": projections()["package_version"]}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
