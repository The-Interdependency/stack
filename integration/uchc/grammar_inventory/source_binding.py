# ratios: loc_comments=131:7 imports_exports=5:2 calls_definitions=61:11
"""Affix an exact UTF-8 source occurrence to its pinned, language-specific grammar."""
from .binding import _typed_json
from .geometry import close_binding, recover_binding
from .inventory import entries
from .sources import PINS, load_grammar
from .witnesses import WitnessError, parse_source


PROFILE = "uchc.source-span/v1"


def _source_span(source, start, end):
    if (not isinstance(source, bytes) or type(start) is not int or type(end) is not int
            or not 0 <= start < end <= len(source)):
        raise WitnessError("expected a nonempty half-open source byte span")
    return source[start:end].decode("utf-8")


def _parts(text):
    # Bound the arity of each source-text group while retaining the complete input.
    if len(text) <= 128:
        return text
    chunks = [text[i:i + 128] for i in range(0, len(text), 128)]
    while len(chunks) > 32:
        chunks = [chunks[i:i + 32] for i in range(0, len(chunks), 32)]
    return chunks


def _node(node, reader):
    return {"kind": node.type, "grammar_name": node.grammar_name,
            "grammar_id": node.grammar_id, "grammar_named": reader.node_kind_is_named(node.grammar_id),
            "named": node.is_named, "extra": node.is_extra, "bytes": [node.start_byte, node.end_byte]}


def _family(node, reader):
    return {**_node(node, reader), "children": [
        {**_node(child, reader), "field": node.field_name_for_child(i)}
        for i, child in enumerate(node.children)
    ]}


def _rule(node, grammar):
    if node and node["grammar_named"] and node["grammar_name"] in grammar["rules"]:
        return node["grammar_name"]
    return None


def _ordered_fields_fit(rows, path, parent):
    """Filter whole-parent SEQ alternatives when every immediate field is observed once."""
    observed = [child["field"] for child in parent.get("children", []) if not child["extra"]]
    if not observed or None in observed or len(set(observed)) != len(observed):
        return True
    wrappers = {"CHOICE", "PREC", "PREC_RIGHT", "PREC_LEFT", "PREC_DYNAMIC"}
    for size in range(2, len(path)):
        prefix = path[:size]
        ancestor = rows.get(prefix)
        if ancestor is None:
            continue
        if ancestor["kind"] in wrappers:
            continue
        if ancestor["kind"] == "SEQ":
            fields = [rows[prefix + tuple(relative)] for relative in ancestor["operands"]]
            if all(row["kind"] == "FIELD" for row in fields):
                names = [row["attributes"]["name"] for row in fields]
                if len(names) == len(observed) and set(names) == set(observed):
                    return names == observed
        break
    return True


def _grammar_bindings(language, grammar, node, parent, field, spelling):
    rows = {tuple(r["path"]): r for r in entries(language, grammar)}
    node_rule = _rule(node, grammar)
    parent_rule = _rule(parent, grammar)
    native_name = node["grammar_name"]

    def matching(row):
        att = row["attributes"]
        if row["kind"] == "SYMBOL":
            return node["grammar_named"] and att["name"] == native_name
        if row["kind"] == "STRING":
            return not node["grammar_named"] and att["value"] == native_name == spelling
        if row["kind"] == "ALIAS":
            return att["value"] == node["kind"] and att["named"] == node["named"]
        return False

    local = []
    external = []
    for path, row in rows.items():
        if not matching(row):
            continue
        if len(path) == 2 and path[0] == "externals" and node["grammar_named"]:
            external.append(row)
        if parent_rule is None or row["production"] != parent_rule or node["extra"]:
            continue
        # A FIELD wraps the child expression. A CST may flatten hidden rules and
        # aliases, so local matches remain candidates even when only one survives.
        owner_field = next((ancestor["attributes"]["name"] for n in range(len(path) - 1, 1, -1)
                            if (ancestor := rows.get(path[:n])) and ancestor["kind"] == "FIELD"), None)
        if owner_field == field and _ordered_fields_fit(rows, path, parent):
            local.append(row)
    if not (node_rule or local or external):
        raise WitnessError("no declared node, external symbol, or local grammar occurrence for this span")
    declared = [rows["rules", rule] for rule in (node_rule, parent_rule) if rule]
    attached = {r["id"]: r for r in (*declared, *local, *external)}
    status = "ambiguous" if len(local) > 1 else ("single-candidate" if local else "unresolved")
    return {"node_rule": node_rule, "parent_rule": parent_rule, "parent_local_status": status,
            "parent_local_candidates": [r["id"] for r in local],
            "external_declarations": [r["id"] for r in external],
            "grammar_entries": list(attached.values())}


def _read_source(language, source, start, end, cache_dir, offline, *, grammar=None):
    if language not in PINS:
        raise WitnessError(f"no pinned grammar for {language!r}")
    spelling = _source_span(source, start, end)
    tree = parse_source(language, source, cache_dir, offline=offline)
    node = tree.root_node.descendant_for_byte_range(start, end)
    if node is None or (node.start_byte, node.end_byte) != (start, end):
        raise WitnessError("span must cover an exact concrete syntax node")
    if grammar is None:
        grammar = load_grammar(language, cache_dir, offline=offline)
    reader = tree.language
    parent = node.parent
    observed = _family(node, reader)
    parent_observed = _family(parent, reader) if parent is not None else None
    ordinal = next((i for i, child in enumerate(parent.children) if child == node), None) if parent else None
    field = parent.field_name_for_child(ordinal) if ordinal is not None else None
    anchors = _grammar_bindings(language, grammar, observed, parent_observed, field, spelling)
    reading = {"profile": PROFILE, "source_parts": _parts(source.decode("utf-8")),
               "span": [start, end], "spelling_parts": _parts(spelling), "node": observed,
               "parent": parent_observed, "field": field, "ordinal_in_parent": ordinal, **anchors}
    return grammar, reading


def bind_source(language, source, start, end, cache_dir, *, offline=False, ucns_source_root=None):
    """Close the deepest concrete node with exactly this nonempty half-open byte range."""
    grammar, reading = _read_source(language, source, start, end, cache_dir, offline)
    return close_binding(language, reading, PINS[language], grammar=grammar,
                         occurrence_paths=[r["path"] for r in reading["grammar_entries"]],
                         ucns_source_root=ucns_source_root)


def replay_source(language, source, record, cache_dir, *, offline=False, ucns_source_root=None):
    """Recover the binding, then rerun the reader and grammar selection on supplied bytes."""
    grammar = load_grammar(language, cache_dir, offline=offline)
    found_language, reading, pin = recover_binding(record, grammar=grammar, ucns_source_root=ucns_source_root)
    if language != found_language or language not in PINS or _typed_json(pin) != _typed_json(PINS[language]):
        raise WitnessError("source binding language or pin differs")
    if reading.get("profile") != PROFILE:
        raise WitnessError("expected a source-span binding")
    span = reading.get("span")
    if not isinstance(span, list) or len(span) != 2:
        raise WitnessError("invalid bound source span")
    spelling = _source_span(source, *span)
    text = source.decode("utf-8")
    if _typed_json(reading.get("source_parts")) != _typed_json(_parts(text)):
        raise WitnessError("supplied source differs from bound input")
    _, expected = _read_source(language, source, *span, cache_dir, offline, grammar=grammar)
    if _typed_json(reading) != _typed_json(expected):
        raise WitnessError("bound reading disagrees with pinned parser or grammar occurrences")
    return {**reading, "language": language, "pin": pin, "source": text, "spelling": spelling}
# ratios: loc_comments=131:7 imports_exports=5:2 calls_definitions=61:11
