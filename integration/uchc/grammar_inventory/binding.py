# ratios: loc_comments=118:6 imports_exports=7:4 calls_definitions=53:11
"""Close and check concrete source occurrences in the seven fixed witness programs."""

import json
from copy import deepcopy
from dataclasses import dataclass

from .geometry import binding_occurrences, close_binding, recover_binding
from .inventory import entries
from .sources import PINS, load_grammar
from .witnesses import ROLES, SOURCES, WitnessError, _observe, parse_source


def _receipt(value):
    # Exact JSON types matter: Python compares true, 1 and 1.0 as equal.
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _children(node):
    return [
        {"node": child.type, "field": node.field_name_for_child(i),
         "bytes": [child.start_byte, child.end_byte]}
        for i, child in enumerate(node.children)
    ]


@dataclass
class WitnessProgram:
    source: bytes
    rows: dict
    tree: object
    grammar: dict


def _witness_program(language, cache_dir, offline):
    if language not in ROLES:
        raise WitnessError(f"no source-binding fixtures for {language!r}")
    grammar = load_grammar(language, cache_dir, offline=offline)
    rows = {row["id"]: row for row in entries(language, grammar)}
    source = SOURCES[language].encode()
    return WitnessProgram(source, rows, parse_source(language, source, cache_dir, offline=offline), grammar)


def _require_occurrence(language, index):
    if language not in ROLES:
        raise WitnessError(f"no source-binding fixtures for {language!r}")
    if type(index) is not int or not 0 <= index < len(ROLES[language]):
        raise WitnessError(f"{language}: unknown fixed occurrence index {index!r}")


def _reading(language, index, program):
    _require_occurrence(language, index)
    source, rows, tree = program.source, program.rows, program.tree
    observation = _observe(tree, source, ROLES[language][index], rows.values())
    node = tree.root_node.descendant_for_byte_range(*observation["bytes"])
    parent = node.parent
    return {
        "source": source.decode(), "index": index, "observation": observation,
        "concrete_node": {"text": node.text.decode(), "children": _children(node)},
        "concrete_parent": {"bytes": [parent.start_byte, parent.end_byte], "children": _children(parent)},
        "grammar_entries": [rows[identity] for identity in observation["grammar_occurrences"]],
    }


def _close(language, reading, program, native):
    return close_binding(language, reading, PINS[language], grammar=program.grammar,
                         occurrence_paths=[row["path"] for row in reading["grammar_entries"]],
                         ucns_source_root=native)


def close_occurrence(language, role_index, cache_dir, *, offline=False, ucns_source_root=None):
    """Bind exact source, byte span, typed role, grammar rows and local CST relations."""
    _require_occurrence(language, role_index)
    program = _witness_program(language, cache_dir, offline)
    return _close(language, _reading(language, role_index, program), program, ucns_source_root)


def _authenticate(language, recovered, pin, program):
    if language not in PINS or _receipt(pin) != _receipt(PINS[language]):
        raise WitnessError(f"{language}: source binding has a different upstream pin")
    expected = _reading(language, recovered.get("index"), program)
    if _receipt(recovered) != _receipt(expected):
        raise WitnessError(f"{language}: source binding differs from authenticated parser and inventory")
    return recovered


def recover_occurrence(record, cache_dir, *, offline=False, ucns_source_root=None):
    """Reconstruct the bound source reading and challenge it against the pinned reader."""
    language, reading, pin = recover_binding(record, ucns_source_root=ucns_source_root)
    program = _witness_program(language, cache_dir, offline)
    verified = _authenticate(language, reading, pin, program)
    attached = binding_occurrences(record, grammar=program.grammar, ucns_source_root=ucns_source_root)
    return {"language": language, "pin": pin, "grammar_roots": [part["id"] for part in attached], **verified}


def qualify_bindings(cache_dir, *, offline=False, ucns_source_root=None):
    results = {}
    for language, roles in ROLES.items():
        program = _witness_program(language, cache_dir, offline)
        receipts = []
        for index in range(len(roles)):
            reading = _reading(language, index, program)
            record = _close(language, reading, program, ucns_source_root)
            recovered_language, recovered, pin = recover_binding(record, ucns_source_root=ucns_source_root)
            if recovered_language != language:
                raise WitnessError("language changed in source-binding replay")
            _authenticate(language, recovered, pin, program)
            attached = binding_occurrences(record, grammar=program.grammar, ucns_source_root=ucns_source_root)
            observed = recovered["observation"]
            receipts.append({
                "index": index, "role": observed["role"], "bytes": observed["bytes"],
                "grammar_occurrences": observed["grammar_occurrences"], "root": record["graph"]["root"],
                "grammar_roots": [part["id"] for part in attached],
            })
        results[language] = {"occurrences": receipts}

    # Each alternate is a valid geometry. Authenticate the bytes, function and
    # actual attached grammar participant against the original source reading.
    program = _witness_program("python", cache_dir, offline)
    original = _reading("python", 2, program)  # 'def' introducing a function
    defects = {}
    for name in ("wrong_role", "wrong_source", "reserved_def_as_function_introducer"):
        altered = deepcopy(original)
        if name == "wrong_role":
            altered["observation"]["role"] = "quoted content"
        elif name == "wrong_source":
            altered["source"] = altered["source"].replace("define()", "refine()")
        else:
            candidates = [r for r in program.rows.values() if r["path"][0:2] == ["reserved", "global"]
                          and r["kind"] == "STRING" and r["attributes"]["value"] == "def"]
            if len(candidates) != 1:
                raise WitnessError("expected one reserved def entry")
            altered["grammar_entries"] = candidates
            altered["observation"]["grammar_occurrences"] = [candidates[0]["id"]]
        record = _close("python", altered, program, ucns_source_root)
        language, recovered, pin = recover_binding(record, ucns_source_root=ucns_source_root)
        if _receipt(recovered) != _receipt(altered):
            raise WitnessError("seeded alternate geometry failed its own replay")
        try:
            _authenticate(language, recovered, pin, program)
        except WitnessError as error:
            attachments = binding_occurrences(record, grammar=program.grammar, ucns_source_root=ucns_source_root)
            roots = [item["id"] for item in attachments]
            if (name == "reserved_def_as_function_introducer" and
                    roots == results["python"]["occurrences"][2]["grammar_roots"]):
                raise WitnessError("reserved def and function introducer share a grammar root")
            defects[name] = {"root": record["graph"]["root"], "grammar_roots": roots, "caught_by": str(error)}
        else:
            raise WitnessError(f"wrong binding accepted: {name}")
    return {"languages": results, "seeded_binding_defects": defects}
# ratios: loc_comments=118:6 imports_exports=7:4 calls_definitions=53:11
