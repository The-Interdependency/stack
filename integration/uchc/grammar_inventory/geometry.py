# ratios: loc_comments=331:27 imports_exports=6:10 calls_definitions=196:38
"""Close grammar occurrences and whole productions in the pinned UCHC ordinal geometry.

Literal and pattern spellings enter intact as scalar disc stacks. Ordered arrays,
named fields and grammar operators enter as closed participants. A production
retains its own language, source pin, name and complete body. SYMBOL references
stay finite and resolve against the separately closed productions of that grammar.
"""
from functools import lru_cache
import json
import re

import uchc_halving as h

from .inventory import entries, operator_entry
from uchc_construction import SPELLING_SOURCE, recover_spelling_slots, spelling_slots


PROFILE = "stack.uchc.grammar-inventory/1"
BEARING = "exit-heading-v1"


def _require(condition, message):
    if not condition:
        raise ValueError("GRAMMAR_GEOMETRY: " + message)


def _source(language):
    _require(isinstance(language, str) and re.fullmatch(r"[a-z][a-z0-9_-]*", language),
             "invalid language identity")
    return PROFILE + "/" + language


class _Constructor:
    def __init__(self, language, native):
        self.language = language
        self.source = _source(language)
        self.native = native
        # Intern actual interiors within one build. Repeated scalar/child use
        # still has a separate ordinal slot in its parent construction.
        self.text = lru_cache(maxsize=4096)(self._text)
        self._stack = lru_cache(maxsize=4096)(self._sequence)

    def _text(self, text):
        return h.construct_text(text, source=self.source, ucns_source_root=self.native)

    def _sequence(self, parts):
        return h.construct_sequence(parts, source=self.source, bearing=BEARING,
                                    ucns_source_root=self.native)

    def frame(self, tag, *parts):
        return self._stack((self.text(tag), *parts))

    def spelling(self, text):
        slots = spelling_slots(self.language, text, ucns_source_root=self.native)
        return self.frame("spelling", slots) if slots is not None else self.frame("spelling")

    def step(self, address, component):
        return self.frame("at", address, self.encode(component))

    def encode(self, value, address=None, *, precedence_names=False):
        def child(component, item):
            location = (self.step(address, component)
                        if address is not None and isinstance(item, (dict, list)) else None)
            return self.encode(item, location, precedence_names=precedence_names)

        if isinstance(value, str):
            return self.text(value) if value else self.frame("empty-string")
        if value is None:
            return self.frame("null")
        if type(value) is bool:
            return self.frame("true" if value else "false")
        if type(value) is int:
            return self.frame("integer", self.text(str(value)))
        if isinstance(value, list):
            return self.frame("array", *(child(i, item) for i, item in enumerate(value)))
        if isinstance(value, dict):
            fields = []
            for key, item in value.items():
                _require(isinstance(key, str), "object key must be text")
                fields.extend((self.encode(key), child(key, item)))
            body = self.frame("object", *fields)
            if address is not None and isinstance(value.get("type"), str):
                if value["type"] == "STRING" and not precedence_names:
                    return self.frame("occurrence", address, body, self.spelling(value["value"]))
                return self.frame("occurrence", address, body)
            return body
        raise ValueError(f"GRAMMAR_GEOMETRY: unsupported {type(value).__name__}")


class GrammarGeometry:
    """Share native interiors across all production closures of one language."""

    def __init__(self, language, grammar, pin, *, ucns_source_root=None):
        # Validate the complete source, including operators and finite symbol
        # references, before constructing any individual unit under its pin.
        for _ in entries(language, grammar):
            pass
        _require(isinstance(pin, dict), "source pin required")
        self.language = language
        self.grammar = grammar
        self.native = ucns_source_root
        self.builder = _Constructor(language, self.native)
        self.context = (self.builder.text(language), self.builder.encode(pin))
        self.origin = self.builder.frame("address", *self.context)
        self.rules_address = self.builder.step(self.origin, "rules")

    def _production(self, name):
        _require(name in self.grammar["rules"], "unknown production")
        return self.builder.frame("production", *self.context, self.builder.text(name),
                                  self.builder.encode(self.grammar["rules"][name],
                                                      self.builder.step(self.rules_address, name)))

    def _occurrence(self, path):
        node = self.grammar
        address = self.origin
        for step in path:
            if isinstance(node, list):
                _require(type(step) is int and 0 <= step < len(node), "unknown array slot")
            else:
                _require(isinstance(node, dict) and type(step) is str and step in node,
                         "unknown grammar field")
            address = self.builder.step(address, step)
            node = node[step]
        _require(isinstance(node, dict) and isinstance(node.get("type"), str),
                 "address does not name a grammar operator")
        return self.builder.encode(node, address, precedence_names=path[0] == "precedences")

    def close_occurrence(self, path):
        """Export exactly the native occurrence embedded at this grammar address."""
        return h.closed_record(self._occurrence(path), ucns_source_root=self.native)

    def close_production(self, name):
        return h.closed_record(self._production(name), ucns_source_root=self.native)

    def close_atlas(self):
        """Materialize every complete production root and all top-level settings."""
        fields = []
        for name, value in self.grammar.items():
            if name == "rules":
                children = (self._production(key) for key in value)
                child = self.builder.frame("productions", *children)
            else:
                child = self.builder.encode(value, self.builder.step(self.origin, name),
                                            precedence_names=name == "precedences")
            fields.extend((self.builder.text(name), child))
        root = self.builder.frame("grammar", *self.context, *fields)
        return h.closed_record(root, ucns_source_root=self.native)


def close_entry(entry, pin, *, ucns_source_root=None):
    """Close an inventory row, including its actual operand addresses and spelling."""
    _require(isinstance(entry, dict) and isinstance(pin, dict), "entry and pin required")
    builder = _Constructor(entry.get("language"), ucns_source_root)
    root = builder.frame("entry", builder.text(entry["language"]), builder.encode(pin),
                         builder.encode(entry))
    return h.closed_record(root, ucns_source_root=ucns_source_root)


def _joined(parts):
    if isinstance(parts, str):
        return parts
    _require(isinstance(parts, list), "expected source text or ordered text chunks")
    return "".join(_joined(part) for part in parts)


def _bound_spelling(binding):
    """Read the selected bytes from a fixed witness or user-supplied source reading."""
    if "source_parts" in binding:
        source = _joined(binding["source_parts"])
        span = binding.get("span")
    else:
        source = binding.get("source")
        observation = binding.get("observation")
        span = observation.get("bytes") if isinstance(observation, dict) else None
    _require(isinstance(source, str) and isinstance(span, list) and len(span) == 2
             and all(type(i) is int for i in span), "source bytes and span required")
    data = source.encode("utf-8")
    start, end = span
    _require(0 <= start < end <= len(data), "invalid bound source span")
    text = data[start:end].decode("utf-8")
    if "source_parts" in binding:
        _require(text == _joined(binding.get("spelling_parts")), "bound spelling differs from source bytes")
    return text


def close_binding(language, binding, pin, *, grammar, occurrence_paths, ucns_source_root=None):
    """Close the observed reading together with its actual ordered grammar occurrences."""
    _require(isinstance(binding, dict) and isinstance(pin, dict), "binding and pin required")
    geometry = GrammarGeometry(language, grammar, pin, ucns_source_root=ucns_source_root)
    occurrences = (geometry._occurrence(path) for path in occurrence_paths)
    root = geometry.builder.frame("source-binding", *geometry.context,
                                  geometry.builder.encode(binding), geometry.builder.spelling(_bound_spelling(binding)),
                                  *occurrences)
    record = h.closed_record(root, ucns_source_root=ucns_source_root)
    recover_binding(record, ucns_source_root=ucns_source_root)
    return record


def close_production(language, grammar, name, pin, *, ucns_source_root=None):
    """Close an entire grammar production, including its ordered child contents."""
    geometry = GrammarGeometry(language, grammar, pin, ucns_source_root=ucns_source_root)
    return geometry.close_production(name)


def _word(node):
    _require(node.relation == h.PROFILE + ":text", "scalar spelling required")
    return "".join(p.identity for p in node.participants)


def _parts(node):
    _require(node.relation == h.PROFILE + ":sequence", "ordered frame required")
    return [part.interior for part in node.participants]


def _address(node, path, context):
    for component in reversed(path):
        parts = _parts(node)
        _require(len(parts) == 3 and _word(parts[0]) == "at", "incomplete occurrence address")
        actual = _decode(parts[2])
        _require(type(actual) is type(component) and actual == component, "misplaced occurrence")
        node = parts[1]
    root = _parts(node)
    _require(len(root) == 3 and _word(root[0]) == "address" and root[1:] == context,
             "foreign occurrence origin")


def _verify_spelling(node, language, text, native):
    marker, *parts = _parts(node)
    _require(_word(marker) == "spelling" and len(parts) == int(bool(text)),
             "missing or unexpected language spelling slots")
    selected = recover_spelling_slots(language, parts[0] if parts else None, ucns_source_root=native)
    _require(selected.encode("utf-32-be") == text.encode("utf-32-be"),
             "ordered language slots differ from the literal or source spelling")


def _decode(node, context=None, path=(), *, located=False, native=None):
    if node.relation == h.PROFILE + ":text":
        return _word(node)
    marker, *children = _parts(node)
    tag = _word(marker)
    if tag == "occurrence":
        _require(context is not None and not located and len(children) in (2, 3),
                 "unexpected occurrence")
        _address(children[0], path, context)
        value = _decode(children[1], context, path, located=True, native=native)
        _require(isinstance(value, dict) and isinstance(value.get("type"), str),
                 "a grammar occurrence requires an operator")
        language = _word(context[0])
        operator_entry(language, list(path), value)
        if value["type"] == "STRING" and path[0] != "precedences":
            _require(len(children) == 3, "literal missing its language spelling")
            _verify_spelling(children[2], language, value["value"], native)
        else:
            _require(len(children) == 2, "only a literal declares fixed spelling slots")
        return value
    constants = {"empty-string": "", "null": None, "false": False, "true": True}
    if tag in constants:
        _require(not children, "unexpected scalar operands")
        return constants[tag]
    if tag == "integer":
        _require(len(children) == 1, "integer requires a spelling")
        digits = _word(children[0])
        _require(re.fullmatch(r"0|-?[1-9][0-9]*", digits), "invalid integer spelling")
        return int(digits)
    if tag == "array":
        return [_decode(child, context, (*path, i), native=native) for i, child in enumerate(children)]
    _require(tag == "object" and len(children) % 2 == 0, "invalid object frame")
    value = {}
    for key, child in zip(children[::2], children[1::2]):
        name = _decode(key)
        _require(isinstance(name, str) and name not in value, "invalid or duplicate field")
        value[name] = _decode(child, context, (*path, name), native=native)
    if context is not None and isinstance(value.get("type"), str):
        _require(located, "operator missing its occurrence address")
    return value


def _native_root(record, native):
    _require(isinstance(record, dict) and record.get("record_version") == 2,
             "native v2 geometry required")
    try:
        root = h.replay_closed(record, ucns_source_root=native)
    except (AttributeError, IndexError, KeyError, TypeError) as exc:
        raise ValueError("GRAMMAR_GEOMETRY: malformed native graph") from exc
    # Validate the Stack profile in addition to UCHC's verification of vector
    # values, graph integrity, scalar bearings and each ordinal placement.
    nodes = {row["receipt"]: row["construction"] for row in record["graph"]["nodes"]}
    for node in nodes.values():
        if node["source"] != root.source:
            # Reachable foreign interiors enter only via the spelling boundary
            # below. The void owner validates their entire construction there.
            continue
        _require(node["radius"] == [1, 1], "foreign frame radius")
        if node["relation"] == h.PROFILE + ":sequence":
            parts = node["participants"]
            _require(all(part.get("bearing") == BEARING and part["kind"] == "closed" for part in parts),
                     "foreign participant or bearing")
            children = [nodes[part["interior"]] for part in parts]
            for i, child in enumerate(children):
                if child["source"] != root.source:
                    _require(i == 1 and len(parts) == 2 and children[0]["identity"] == "spelling"
                             and child["source"] == SPELLING_SOURCE, "foreign interior outside a spelling")
    return root


def _open(record, tag, native):
    root = _native_root(record, native)
    parts = _parts(root)
    _require(len(parts) >= 3 and _word(parts[0]) == tag, f"expected {tag} closure")
    language = _word(parts[1])
    _require(root.source == _source(language), "language context mismatch")
    pin = _decode(parts[2])
    _require(isinstance(pin, dict), "source pin required")
    return language, pin, parts


def recover_entry(record, *, ucns_source_root=None):
    """Rebuild the addressed row from the verified native graph alone."""
    language, pin, parts = _open(record, "entry", ucns_source_root)
    _require(len(parts) == 4, "invalid entry frame")
    entry = _decode(parts[3])
    _require(isinstance(entry, dict) and entry.get("language") == language,
             "entry language mismatch")
    return entry, pin


def _binding(record, native, grammar):
    language, pin, parts = _open(record, "source-binding", native)
    _require(len(parts) >= 6, "source binding requires a grammar occurrence")
    binding = _decode(parts[3])
    _require(isinstance(binding, dict), "source binding fields required")
    _verify_spelling(parts[4], language, _bound_spelling(binding), native)
    rows = binding.get("grammar_entries")
    _require(isinstance(rows, list) and len(rows) == len(parts) - 5,
             "grammar attachment count differs from the reading")
    _require(grammar is None or grammar.get("name") == language, "source binding language mismatch")
    reference = (GrammarGeometry(language, grammar, pin, ucns_source_root=native)
                 if grammar is not None else None)
    attached = []
    for row, node in zip(rows, parts[5:]):
        actual_language, path, body, actual_pin = _occurrence(node, native)
        _require(actual_language == language and json.dumps(actual_pin) == json.dumps(pin),
                 "foreign grammar occurrence in source binding")
        if reference is not None:
            _require(reference._occurrence(path).receipt == node.receipt,
                     "attachment differs from the pinned grammar geometry")
        expected = operator_entry(language, path, body)
        # JSON retains bool/int distinctions that Python map equality erases.
        _require(json.dumps(expected, sort_keys=True) == json.dumps(row, sort_keys=True),
                 "bound grammar occurrence differs from the reading")
        attached.append({"id": node.receipt, "path": path, "body": body})
    return language, binding, pin, attached


def recover_binding(record, *, grammar=None, ucns_source_root=None):
    """Recover the reading and verify all claimed rows against their actual closures."""
    language, binding, pin, _ = _binding(record, ucns_source_root, grammar)
    return language, binding, pin


def binding_occurrences(record, *, grammar=None, ucns_source_root=None):
    """Return each verified attached occurrence's native identity, path and subtree."""
    return _binding(record, ucns_source_root, grammar)[3]


def _rule(parts, native):
    _require(len(parts) == 5 and _word(parts[0]) == "production", "invalid production")
    name = _word(parts[3])
    return name, _decode(parts[4], parts[1:3], ("rules", name), native=native)


def recover_production(record, *, ucns_source_root=None):
    language, pin, parts = _open(record, "production", ucns_source_root)
    name, body = _rule(parts, ucns_source_root)
    return language, name, body, pin


def _occurrence(node, native):
    parts = _parts(node)
    _require(len(parts) in (3, 4) and _word(parts[0]) == "occurrence", "expected grammar occurrence")
    address = _parts(parts[1])
    steps = []
    while len(address) == 3 and _word(address[0]) == "at":
        step = _decode(address[2])
        _require(type(step) is str or (type(step) is int and step >= 0), "invalid address")
        steps.append(step)
        address = _parts(address[1])
    _require(len(address) == 3 and _word(address[0]) == "address", "invalid language origin")
    language = _word(address[1])
    _require(node.source == _source(language), "occurrence language mismatch")
    pin = _decode(address[2])
    _require(isinstance(pin, dict), "source pin required")
    path = list(reversed(steps))
    return language, path, _decode(node, address[1:], tuple(path), native=native), pin


def recover_occurrence(record, *, ucns_source_root=None):
    """Recover an isolated grammar operator, its complete subtree and language address."""
    return _occurrence(_native_root(record, ucns_source_root), ucns_source_root)


def recover_atlas(record, *, ucns_source_root=None):
    """Reconstruct every rule in declaration order, preserving the start rule."""
    language, pin, parts = _open(record, "grammar", ucns_source_root)
    fields = parts[3:]
    _require(len(fields) % 2 == 0, "incomplete grammar fields")
    grammar = {}
    for key, value in zip(fields[::2], fields[1::2]):
        name = _word(key)
        _require(name not in grammar, "duplicate grammar field")
        if name != "rules":
            grammar[name] = _decode(value, parts[1:3], (name,), native=ucns_source_root)
            continue
        marker, *children = _parts(value)
        _require(_word(marker) == "productions" and children, "missing productions")
        rules = {}
        for child in children:
            rule_parts = _parts(child)
            rule, body = _rule(rule_parts, ucns_source_root)
            _require(rule_parts[1] is parts[1] and rule_parts[2] is parts[2],
                     "foreign production context")
            _require(rule not in rules, "duplicate production name")
            rules[rule] = body
        grammar["rules"] = rules
    _require(grammar.get("name") == language and "rules" in grammar, "incomplete grammar")
    return language, grammar, pin
# ratios: loc_comments=331:27 imports_exports=6:10 calls_definitions=196:38
