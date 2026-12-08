"""Independent process obligations for the pinned, unchanged rule scorer.

Expected reports below follow the scorer's declared discovery/validation rule
and original owner assertions. They are never computed by candidate code.
Use cases(example) from the qualification runner; report each failed obligation.
"""

from copy import deepcopy
from dataclasses import dataclass, field
import json


# === CONTRACTS ===
# id: program_independent_obligations
#   given: the pinned owner's study and declared process requirements
#   then: fixed expected reports, status and stream obligations remain independent of candidate execution
# id: program_effect_sequence
#   given: an interpreted process observation
#   then: event order and addressed streams or files are checked separately from bytes and termination
# === END CONTRACTS ===


@dataclass(frozen=True)
class ProgramCase:
    name: str
    requirement: str
    argv: tuple = ("identify_rules.py", "-")
    stdin: bytes = b""
    files: dict = field(default_factory=dict)
    exit_code: int = 0
    stdout: bytes | None = b""
    stderr: bytes | None = b""
    stdout_contains: tuple = ()
    stderr_contains: tuple = ()
    effects: tuple = ()


def encoded(value):
    return (json.dumps(value, indent=2) + "\n").encode("ascii")


def expected_report():
    """Literal expected result of the original independently measured decoder study."""
    return {
        "status": "IDENTIFIED",
        "reason": "One discovery candidate matched all held-out observations.",
        "discovery_trace": [
            {"case": "41", "remaining": 2, "eliminated": []},
            {"case": "80", "remaining": 1, "eliminated": ["replace-invalid"]},
        ],
        "discovery_survivors": ["strict-utf8"],
        "validation_survivors": ["strict-utf8"],
        "validation_failures": [],
        "discovery_observations": 2,
        "discovery_contexts": 2,
        "discovery_signatures": 2,
        "validation_contexts": 1,
        "repeat_invariant": True,
    }


END = ("flush:stdout", "flush:stderr", "exit")
STDIN_SUCCESS = ("read:stdin", "write:stdout", *END)
STDIN_ERROR = ("read:stdin", "write:stderr", *END)


def cases(example):
    """Exercise each externally declared input/error/status boundary, in fixed order."""
    raw = encoded(example)
    report = expected_report()
    yield ProgramCase("stdin-identified", "Read stdin exactly and preserve the complete identified report.",
                      stdin=raw, stdout=encoded(report), effects=STDIN_SUCCESS)
    yield ProgramCase("file-identified", "Select the named file rather than unrelated stdin.",
                      argv=("identify_rules.py", "study.json"), stdin=b"not JSON", files={"study.json": raw},
                      stdout=encoded(report), effects=("read:/work/study.json", "write:stdout", *END))
    yield ProgramCase("dash-filename", "The '--' delimiter admits a filename beginning with a dash.",
                      argv=("identify_rules.py", "--", "-study.json"), files={"-study.json": raw},
                      stdout=encoded(report), effects=("read:/work/-study.json", "write:stdout", *END))

    contradicted = deepcopy(example)
    contradicted["cases"][-1]["observed"] = "decoded"
    failed = {**report, "status": "FALSIFIED",
              "reason": "Validation contradicted every discovery survivor.",
              "validation_survivors": [], "validation_failures": [
                  {"case": "e282", "hypothesis": "strict-utf8", "predicted": "refused", "observed": "decoded"}]}
    yield ProgramCase("falsified-status", "A contradicted holdout retains its counterexample and exits one.",
                      stdin=encoded(contradicted), exit_code=1, stdout=encoded(failed), effects=STDIN_SUCCESS)

    missing = {**example, "cases": example["cases"][:2]}
    unresolved = {**report, "status": "UNRESOLVED", "reason": "No held-out observations were supplied.",
                  "validation_contexts": 0}
    yield ProgramCase("unresolved-status", "Missing holdout remains unresolved and exits three.",
                      stdin=encoded(missing), exit_code=3, stdout=encoded(unresolved), effects=STDIN_SUCCESS)

    # Rename one declared hypothesis consistently without changing the experiment.
    unicode_study = json.loads(json.dumps(example).replace("strict-utf8", "α"))
    unicode_report = json.loads(json.dumps(report).replace("strict-utf8", "α"))
    yield ProgramCase("unicode-transport", "Literal UTF-8 labels survive ASCII-escaped JSON output.",
                      stdin=json.dumps(unicode_study, ensure_ascii=False).encode("utf-8"),
                      stdout=encoded(unicode_report), effects=STDIN_SUCCESS)

    errors = (
        ("invalid-utf8", b"\xff", "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"),
        ("malformed-json", b"{", "Expecting property name enclosed in double quotes: line 1 column 2 (char 1)"),
        ("duplicate-root", b'{"hypotheses":["x"],"hypotheses":["y"]}', "duplicate JSON field: hypotheses"),
        ("duplicate-nested", b'{"outer":{"id":"first","id":"second"}}', "duplicate JSON field: id"),
        ("invalid-study", b"[]", "expected a study object"),
    )
    for name, data, message in errors:
        yield ProgramCase(name, "Invalid input exits two, reports its cause on stderr, and emits no report.",
                          stdin=data, exit_code=2, stderr=("Invalid study: " + message + "\n").encode("ascii"),
                          effects=STDIN_ERROR)

    yield ProgramCase("missing-file", "A missing input file is an input error, not an empty study.",
                      argv=("identify_rules.py", "absent.json"), exit_code=2,
                      stderr=b"Invalid study: [Errno 2] No such file or directory: 'absent.json'\n",
                      effects=("read_error:/work/absent.json", "write:stderr", *END))
    yield ProgramCase("help", "Help succeeds without reading input and documents the positional study.",
                      argv=("identify_rules.py", "--help"), stdin=b"invalid", stdout=None,
                      stdout_contains=(b"usage: identify_rules.py [-h] study", b"JSON study path, or '-' for stdin"),
                      effects=("write:stdout", *END))
    yield ProgramCase("missing-argument", "Missing required arguments fail before reading input.",
                      argv=("identify_rules.py",), exit_code=2, stderr=None,
                      stderr_contains=(b"usage: identify_rules.py", b"the following arguments are required: study"),
                      effects=("write:stderr", "write:stderr", *END))
    yield ProgramCase("extra-argument", "Unexpected arguments fail before reading input.",
                      argv=("identify_rules.py", "-", "extra"), stdin=raw, exit_code=2, stderr=None,
                      stderr_contains=(b"unrecognized arguments: extra",),
                      effects=("write:stderr", "write:stderr", *END))


def effect_signatures(observation):
    result = []
    for event in observation["effects"]:
        suffix = event.get("stream", event.get("path"))
        result.append(event["kind"] + (":" + suffix if suffix is not None else ""))
    return result


def check_case(case, observation):
    """Return separate, named failures; an unrelated match cannot erase a failure."""
    failures = []
    if type(observation["exit_code"]) is not int or observation["exit_code"] != case.exit_code:
        failures.append("exit_code")
    if (type(observation["termination"].get("code")) is not int or
            observation["termination"] != {"kind": "exit", "code": case.exit_code}):
        failures.append("termination")
    for stream in ("stdout", "stderr"):
        expected = getattr(case, stream)
        if type(observation[stream]) is not bytes or expected is not None and observation[stream] != expected:
            failures.append(stream)
        for part in getattr(case, stream + "_contains"):
            if part not in observation[stream]:
                failures.append(stream + "_contains:" + part.decode("ascii"))
    if effect_signatures(observation) != list(case.effects):
        failures.append("effect_order_and_addresses")
    return failures
