# ratios: loc_comments=203:7 imports_exports=11:10 calls_definitions=77:10
"""Replay and independently census the pinned grammars."""

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .inventory import entries, recover
from .sources import PINS, load_grammar


# Fixed prior to the replay. Each production combines several grammar operators.
PRODUCTIONS = {
    "python": "function_definition",
    "rust": "function_item",
    "c": "return_statement",
    "cpp": "return_statement",
    "java": "return_statement",
    "typescript": "interface_declaration",
    "ruby": "method",
    "fortran": "function_statement",
}


class QualificationError(ValueError):
    """An observation contradicts the pinned source or a fixed witness."""


def require(condition, reason):
    if not condition:
        raise QualificationError(reason)


def json_bytes(value):
    # JSON type distinctions (true versus 1, for example) survive this encoding.
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def walk_json(value, path=()):
    yield path, value
    if isinstance(value, (dict, list)):
        children = value.items() if isinstance(value, dict) else enumerate(value)
        for key, child in children:
            yield from walk_json(child, (*path, key))


def verify_inventory(language, grammar, rows):
    """Compare every operator at its source location before verifying full replay."""
    operators = {
        path: value["type"]
        for path, value in walk_json(grammar)
        if isinstance(value, dict) and isinstance(value.get("type"), str)
    }
    indexed = {
        tuple(row["path"]): row["kind"] for row in rows
        if not row["kind"].startswith("$")
    }
    require(indexed == operators, f"{language}: operator census differs from source")
    for row in rows:
        path = row["path"]
        production = path[1] if len(path) >= 2 and path[0] == "rules" else None
        require(row["production"] == production, f"{language}: incorrect enclosing production")
        require(row["language"] == language, f"{language}: language identity mismatch")
    restored = recover(language, rows)
    require(json_bytes(restored) == json_bytes(grammar), f"{language}: grammar replay differs")
    require(list(restored["rules"]) == list(grammar["rules"]), f"{language}: rule order differs")
    return {
        "productions": len(grammar["rules"]),
        "grammar_operators": len(operators),
        "operators_by_kind": dict(sorted(Counter(operators.values()).items())),
        "inventory_rows": len(rows),
        "external_token_declarations": len(grammar.get("externals", ())),
        "entry_rule": next(iter(grammar["rules"])),
        "replayed_grammar_sha256": hashlib.sha256(json_bytes(restored)).hexdigest(),
    }


def seed_defects(language, grammar):
    """Change valid source structures so grammar syntax validation alone cannot catch them."""
    mutations = {}
    for path, value in walk_json(grammar["rules"]):
        if not isinstance(value, dict):
            continue
        kind = value.get("type")
        if kind == "FIELD" and "renamed_field" not in mutations:
            mutations["renamed_field"] = (path, {**value, "name": value["name"] + "_changed"})
        elif kind == "STRING" and value["value"] and "changed_spelling" not in mutations:
            mutations["changed_spelling"] = (path, {**value, "value": value["value"] + "x"})
        elif kind == "SEQ" and "swapped_fields" not in mutations:
            members = value["members"]
            field_indices = [i for i, m in enumerate(members) if m.get("type") == "FIELD"]
            if field_indices:
                first = field_indices[0]
                first_name = members[first]["name"]
                second = next((i for i in field_indices if members[i]["name"] != first_name), None)
                if second is not None:
                    swapped = list(members)
                    swapped[first], swapped[second] = swapped[second], swapped[first]
                    mutations["swapped_fields"] = (path, {**value, "members": swapped})
        if len(mutations) == 3:
            break
    require(len(mutations) == 3, f"{language}: seed fixtures missing")
    for name, (path, new_value) in mutations.items():
        altered = deepcopy(grammar)
        parent = altered["rules"]
        for step in path[:-1]:
            parent = parent[step]
        parent[path[-1]] = new_value
        yield name, ["rules", *path], altered


def verify_defects(language, grammar, original_rows):
    defects = []
    for name, path, mutant in seed_defects(language, grammar):
        altered_rows = list(entries(language, mutant))
        # Verify this is a genuine alternative replay before challenging the original.
        verify_inventory(language, mutant, altered_rows)
        try:
            verify_inventory(language, grammar, altered_rows)
        except QualificationError as error:
            defects.append({"defect": name, "location": path, "caught_by": str(error)})
        else:
            raise QualificationError(f"{language}: {name} escaped independent comparison")

    i = next(i for i, row in enumerate(original_rows) if row["kind"] == "STRING")
    changed = list(original_rows)
    changed[i] = {**changed[i], "language": "other-language"}
    try:
        recover(language, changed)
    except ValueError as error:
        defects.append({
            "defect": "substituted_language", "location": changed[i]["path"], "caught_by": str(error),
        })
    else:
        raise QualificationError(f"{language}: mixed-language replay succeeded")
    return defects


def verify_production(language, grammar, name, pin, ucns_source_root):
    from .geometry import close_production, recover_production

    closed = close_production(language, grammar, name, pin, ucns_source_root=ucns_source_root)
    found_language, found_name, body, found_pin = recover_production(
        closed, ucns_source_root=ucns_source_root,
    )
    require(found_language == language and found_name == name, f"{language}: geometric identity differs")
    require(found_pin == pin, f"{language}: geometric pin differs")
    require(
        json_bytes(body) == json_bytes(grammar["rules"][name]),
        f"{language}: geometric production differs",
    )
    replay = {
        "production": name,
        "body_sha256": hashlib.sha256(json_bytes(body)).hexdigest(),
        "graph_root": closed["graph"]["root"],
    }
    coefficient = closed["vectors"]["placement_endpoint"][0]["coefficient"]
    coefficient[0] += coefficient[1]
    try:
        recover_production(closed, ucns_source_root=ucns_source_root)
    except ValueError as error:
        defect = {
            "defect": "altered_placement_coefficient",
            "location": ["vectors", "placement_endpoint", 0, "coefficient"],
            "caught_by": str(error),
        }
    else:
        raise QualificationError(f"{language}: altered placement vector survived geometric replay")
    return replay, defect


def qualify(cache_dir, *, ucns_source_root=None, offline=False):
    from .binding import qualify_bindings
    from .witnesses import qualify_witnesses

    require(PRODUCTIONS.keys() == PINS.keys(), "a grammar pin or fixed qualification witness is missing")
    receipt = {
        "schema": "uchc-grammar-inventory-qualification/v1",
        "languages": {},
        "hmmm": [
            "Whole-grammar replay covers the pinned Tree-sitter syntax and its declared externals.",
            "Geometric replays and parser examples below qualify their recorded productions and inputs. "
            "External scanner behavior, full language semantics and general translation remain open.",
        ],
    }
    for language, name in PRODUCTIONS.items():
        grammar = load_grammar(language, cache_dir, offline=offline)
        pin = PINS[language]
        rows = list(entries(language, grammar))
        result = verify_inventory(language, grammar, rows)
        result["commit"] = pin["commit"]
        result["source_sha256"] = pin["sha256"]
        result["seeded_defects"] = verify_defects(language, grammar, rows)
        replay, defect = verify_production(language, grammar, name, pin, ucns_source_root)
        result["geometric_replay"] = replay
        result["seeded_defects"].append(defect)
        receipt["languages"][language] = result
    witnesses = qualify_witnesses(cache_dir, offline=offline)
    require(witnesses["languages"].keys() == PINS.keys(), "a language has no parser witness")
    for language, observed in witnesses["languages"].items():
        require(observed["commit"] == PINS[language]["commit"], f"{language}: parser and inventory pins differ")
        require(bool(observed["observed"]), f"{language}: empty parser observation")
    receipt["parser_witnesses"] = witnesses
    bindings = qualify_bindings(cache_dir, offline=offline, ucns_source_root=ucns_source_root)
    require(bindings["languages"].keys() == PINS.keys(), "a language has no geometric source binding")
    for language, group in bindings["languages"].items():
        bound = group["occurrences"]
        observed = witnesses["languages"][language]["observed"]
        require(len(bound) == len(observed), f"{language}: source binding coverage differs")
        for index, (occurrence, parsed) in enumerate(zip(bound, observed)):
            require(occurrence["index"] == index, f"{language}: source binding order differs")
            for key in ("role", "bytes", "grammar_occurrences"):
                require(occurrence[key] == parsed[key], f"{language}: source binding {key} differs")
    receipt["source_bindings"] = bindings
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--ucns-source-root", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = qualify(args.cache_dir, ucns_source_root=args.ucns_source_root, offline=args.offline)
    except (OSError, ValueError) as error:
        parser.exit(1, f"qualification failed: {error}\n")
    output = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
# ratios: loc_comments=203:7 imports_exports=11:10 calls_definitions=77:10
