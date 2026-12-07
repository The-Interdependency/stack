# ratios: loc_comments=190:17 imports_exports=1:5 calls_definitions=95:15
"""Addressable occurrences in a Tree-sitter grammar, including declarations.

Rule references remain references. Expanding recursive productions would lose their
finite definition. A SEQ operand is an ordered member, a CHOICE operand is an
alternative, and a FIELD's name qualifies its content at this occurrence.
"""

import re


class InventoryError(ValueError):
    """The supplied grammar or inventory cannot be replayed under this schema."""


# The order here also matches the upstream grammar.json writer. List/dict mark
# grammar children. Other types are scalar attributes of the current occurrence.
_OPERATORS = {
    "ALIAS": {"content": dict, "named": bool, "value": str},
    "BLANK": {},
    "CHOICE": {"members": list},
    "FIELD": {"name": str, "content": dict},
    "IMMEDIATE_TOKEN": {"content": dict},
    "PATTERN": {"value": str, "flags": str},
    "PREC": {"value": (str, int), "content": dict},
    "PREC_DYNAMIC": {"value": int, "content": dict},
    "PREC_LEFT": {"value": (str, int), "content": dict},
    "PREC_RIGHT": {"value": (str, int), "content": dict},
    "REPEAT": {"content": dict},
    "REPEAT1": {"content": dict},
    "RESERVED": {"context_name": str, "content": dict},
    "SEQ": {"members": list},
    "STRING": {"value": str},
    "SYMBOL": {"name": str},
    "TOKEN": {"content": dict},
}
_HEADERS = {
    "$schema": str, "name": str, "inherits": str, "word": str, "rules": dict,
    "extras": list, "externals": list, "conflicts": list, "precedences": list,
    "inline": list, "supertypes": list, "reserved": dict,
}
_COLUMNS = {"id", "language", "production", "path", "kind", "attributes", "operands"}


def entry_id(language, path):
    """Language-qualified RFC 6901 pointer to one occurrence (root has no suffix)."""
    return language + "".join("/" + str(part).replace("~", "~0").replace("/", "~1")
                              for part in path)


def _schema(value, required, fields, location):
    if not isinstance(value, dict) or not required <= value.keys() <= fields.keys():
        raise InventoryError(f"unsupported or missing properties at {location}")
    for name, prop in value.items():
        allowed = fields[name]
        types = allowed if isinstance(allowed, tuple) else (allowed,)
        if type(prop) not in types:
            raise InventoryError(f"invalid {name!r} at {location}")


def _check_language(language):
    if not isinstance(language, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", language):
        raise InventoryError("invalid language identifier")


def _symbols(language, grammar):
    _check_language(language)
    _schema(grammar, {"name", "rules"}, _HEADERS, language)
    if grammar["name"] != language or not grammar["rules"]:
        raise InventoryError(f"language name mismatch or empty rules for {language}")
    names = set(grammar["rules"])
    names.update(node["name"] for node in grammar.get("externals", [])
                 if isinstance(node, dict) and node.get("type") == "SYMBOL"
                 and isinstance(node.get("name"), str))
    if any(not isinstance(name, str) or not name for name in names):
        raise InventoryError(f"invalid symbol name in {language}")
    for group in grammar.get("conflicts", []):
        if not isinstance(group, list):
            raise InventoryError(f"invalid conflict group in {language}")
    groups = [*grammar.get("conflicts", []), grammar.get("inline", []),
              grammar.get("supertypes", [])]
    if "word" in grammar:
        groups.append([grammar["word"]])
    for group in groups:
        for name in group:
            if not isinstance(name, str) or name not in names:
                raise InventoryError(f"unresolved symbol {name!r} in {language}")
    for group in [*grammar.get("precedences", []), *grammar.get("reserved", {}).values()]:
        if not isinstance(group, list):
            raise InventoryError(f"invalid precedence or reserved-word group in {language}")
    return names


def _operator_path(path):
    if not path:
        return False
    if path[0] in ("rules", "extras", "externals"):
        return len(path) >= 2
    return path[0] in ("precedences", "reserved") and len(path) >= 3


def _describe(language, path, value, symbols, reserved):
    if _operator_path(path):
        kind = value.get("type") if isinstance(value, dict) else None
        if not isinstance(kind, str) or kind not in _OPERATORS:
            raise InventoryError(f"unsupported grammar operator {kind!r} at {entry_id(language, path)}")
        fields = {"type": str, **_OPERATORS[kind]}
        required = fields.keys() - ({"flags"} if kind == "PATTERN" else set())
        _schema(value, required, fields, entry_id(language, path))
        if kind == "SYMBOL" and symbols is not None and value["name"] not in symbols:
            raise InventoryError(f"unresolved symbol {value['name']!r} at {entry_id(language, path)}")
        if kind == "RESERVED" and reserved is not None and value["context_name"] not in reserved:
            raise InventoryError(f"unresolved reserved context at {entry_id(language, path)}")
        if path[0] == "precedences" and kind not in ("STRING", "SYMBOL"):
            raise InventoryError(f"invalid precedence entry at {entry_id(language, path)}")
        attributes = {key: item for key, item in value.items()
                      if key not in ("type", "content", "members")}
        if "members" in fields:
            children = [(["members", i], child) for i, child in enumerate(value["members"])]
        elif "content" in fields:
            children = [(["content"], value["content"])]
        else:
            children = []
        return kind, attributes, children
    if isinstance(value, dict):
        if any(type(k) is not str for k in value):
            raise InventoryError(f"invalid declaration key at {entry_id(language, path)}")
        return "$object", {}, [([k], v) for k, v in value.items()]
    if isinstance(value, list):
        return "$array", {}, [([i], v) for i, v in enumerate(value)]
    if isinstance(value, str):
        return "$scalar", {"value": value}, []
    raise InventoryError(f"invalid declaration at {entry_id(language, path)}")


def _row(language, path, kind, attributes, children):
    production = path[1] if len(path) >= 2 and path[0] == "rules" else None
    return {"id": entry_id(language, path), "language": language, "production": production,
            "path": path, "kind": kind, "attributes": attributes,
            "operands": [relative for relative, _ in children]}


def operator_entry(language, path, body):
    """Read one addressed DSL operator. Whole-grammar indexing resolves symbol references."""
    _check_language(language)
    if not _path_parts(path) or not _operator_path(path):
        raise InventoryError("expected a grammar operator path")
    return _row(language, path, *_describe(language, path, body, None, None))


def entries(language, grammar):
    """Yield the grammar, rule roots, constituents and declarations in source order."""
    symbols = _symbols(language, grammar)
    reserved = grammar.get("reserved", {})

    def visit(path, value):
        kind, attributes, children = _describe(language, path, value, symbols, reserved)
        yield _row(language, path, kind, attributes, children)
        for relative, child in children:
            yield from visit(path + relative, child)

    yield from visit([], grammar)


def _path_parts(path):
    return isinstance(path, list) and all(
        type(part) is str or (type(part) is int and part >= 0) for part in path
    )


def _compose(row, children):
    kind = row["kind"]
    relative = row["operands"]
    attributes = row["attributes"]
    if kind == "$object":
        if any(len(edge) != 1 or type(edge[0]) is not str for edge in relative):
            raise InventoryError(f"invalid object key at {row['id']}")
        return {edge[0]: value for edge, value in zip(relative, children)}
    if kind == "$array":
        if relative != [[i] for i in range(len(children))]:
            raise InventoryError(f"invalid array order at {row['id']}")
        return children
    if kind == "$scalar":
        if "value" not in attributes:
            raise InventoryError(f"missing scalar at {row['id']}")
        return attributes["value"]
    if kind not in _OPERATORS:
        raise InventoryError(f"unsupported grammar operator {kind!r} at {row['id']}")
    result = {"type": kind}
    for key in _OPERATORS[kind]:
        if key == "members":
            if relative != [["members", i] for i in range(len(children))]:
                raise InventoryError(f"invalid member order at {row['id']}")
            result[key] = children
        elif key == "content":
            if relative != [["content"]]:
                raise InventoryError(f"invalid content at {row['id']}")
            result[key] = children[0]
        elif key in attributes:
            result[key] = attributes[key]
    return result


def recover(language, records):
    """Rebuild and validate one complete inventory, independent of record stream order.

    A well-formed alternative grammar can also round-trip. Compare with the verified
    pinned source to authenticate its content.
    """
    _check_language(language)
    by_path = {}
    for row in records:
        if not isinstance(row, dict) or row.keys() != _COLUMNS or not _path_parts(row["path"]):
            raise InventoryError("malformed inventory record")
        path = tuple(row["path"])
        if row["language"] != language or row["id"] != entry_id(language, path) or path in by_path:
            raise InventoryError(f"duplicate or mismatched record at {row['id']}")
        if (not isinstance(row["kind"], str) or not isinstance(row["attributes"], dict)
                or not isinstance(row["operands"], list)
                or any(not _path_parts(edge) or not edge for edge in row["operands"])):
            raise InventoryError(f"malformed constructor at {row['id']}")
        by_path[path] = row

    visited = set()

    def assemble(path):
        if path in visited:
            raise InventoryError(f"multiple incoming operands at {entry_id(language, path)}")
        visited.add(path)
        if path not in by_path:
            raise InventoryError(f"missing record at {entry_id(language, path)}")
        row = by_path[path]
        children = [assemble(path + tuple(relative)) for relative in row["operands"]]
        return _compose(row, children)

    grammar = assemble(())
    # Re-derive every label, attribute and operand from the reconstructed grammar.
    # This also rejects ignored attributes, duplicate edges, or spliced role labels.
    for expected in entries(language, grammar):
        if expected != by_path.pop(tuple(expected["path"]), None):
            raise InventoryError(f"record disagrees with grammar at {expected['id']}")
    if by_path:
        raise InventoryError("unreachable inventory record")
    return grammar
# ratios: loc_comments=190:17 imports_exports=1:5 calls_definitions=95:15
