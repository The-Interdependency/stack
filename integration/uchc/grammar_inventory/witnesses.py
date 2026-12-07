# ratios: loc_comments=289:14 imports_exports=13:7 calls_definitions=116:13
"""Observe fixed source contexts with the independently compiled, pinned parsers."""

import ctypes
import hashlib
import re
import subprocess
import tempfile
from dataclasses import dataclass, replace
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .alignment import AlignmentError, GrammarSites
from .inventory import entries
from .sources import PINS, load_artifact, load_grammar

READER_VERSION = "0.25.2"
_CAPSULE_NAME = b"tree_sitter.Language"


class WitnessError(ValueError):
    """Requested source reading lacks a verified witness."""


class SiteMismatch(WitnessError):
    """A claimed grammar address or physical span differs from the native site."""


class ParseRefusal(WitnessError):
    """The parser recovered from an error or the input encoding is unsupported."""


def _reader_module():
    try:
        import tree_sitter
        actual = version("tree-sitter")
    except (ImportError, PackageNotFoundError) as error:
        raise WitnessError(f"native witnesses require tree-sitter=={READER_VERSION}") from error
    if actual != READER_VERSION:
        raise WitnessError(f"expected tree-sitter=={READER_VERSION}, found {actual}")
    return tree_sitter


@lru_cache(maxsize=16)
def _native_language(language, cache_dir, offline):
    """Compile authenticated sources inside a fresh directory; retain the loaded handle."""
    reader = _reader_module()
    pin = PINS.get(language)
    if pin is None:
        raise WitnessError(f"no pinned native reader for {language!r}")
    modules = [pin["parser"]] + ([pin["scanner"]] if pin["scanner"] else [])
    with tempfile.TemporaryDirectory(prefix="uchc-grammar-reader-") as temp:
        build = Path(temp)
        for artifact in [*modules, *pin["headers"]]:
            name = artifact["path"]
            dest = build / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(load_artifact(language, cache_dir, name, offline=offline))
        output = build / "reader.so"
        include_dir = Path(pin["parser"]["path"]).parent
        command = ["cc", "-std=c11", "-shared", "-fPIC", "-O0", f"-I{include_dir}",
                   *(part["path"] for part in modules), "-o", str(output)]
        try:
            subprocess.run(command, cwd=build, check=True, capture_output=True)
            handle = ctypes.CDLL(str(output))
        except (OSError, subprocess.CalledProcessError) as error:
            detail = getattr(error, "stderr", b"") or b""
            raise WitnessError(f"{language} native reader build/load failed: {error} "
                               f"{detail.decode(errors='replace')[-1000:]}") from error

        # The language and resulting trees reference static storage in this library.
        # Give the capsule a static name per the Python C API.
        function = getattr(handle, f"tree_sitter_{language}")
        function.argtypes = []
        function.restype = ctypes.c_void_p
        capsule = ctypes.pythonapi.PyCapsule_New
        capsule.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p]
        capsule.restype = ctypes.py_object
        return handle, reader.Language(capsule(function(), _CAPSULE_NAME, None))


def parse_source(language, source, cache_dir, *, offline=False):
    """Read UTF-8 bytes; refuse error recovery (including inserted missing tokens)."""
    if not isinstance(source, bytes):
        raise ParseRefusal("source must be bytes")
    try:
        source.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ParseRefusal(f"invalid UTF-8 at byte {error.start}") from error
    _, native = _native_language(language, str(Path(cache_dir).resolve()), offline)
    tree = _reader_module().Parser(native).parse(source)
    if tree.root_node.has_error:
        raise ParseRefusal(f"{language} native reader found an ERROR or MISSING node")
    return tree


@dataclass(frozen=True)
class Anchor:
    """A unique occurrence expected in the pinned grammar DSL."""
    rule: str
    kind: str
    value: str


@dataclass(frozen=True)
class Role:
    label: str
    text: str
    occurrence: int
    node: str
    parent: str
    anchors: tuple
    field: str | None = None
    span: str = "exact"


SOURCES = {
    "python": 'def define():\n    return "def", 9 // 2, "//"\n',
    "rust": 'fn def() { let s = "//"; } // note\n',
    "c": 'const char *s = "//"; // note\n',
    "cpp": 'const char *s = "//"; // note\n',
    "java": 'class A { String s = "//"; } // note\n',
    "typescript": "interface Pixel { width: number }\nconst label = `interface`; const slash = `//`; // note\n",
    "ruby": 'def example\n  ["//", //]\nend\n',
    "fortran": 'program p\nprint *, "a" // "//"\nend program p\n',
}
SYNTAX_ERRORS = {
    "python": "def = 1\n",
    "rust": "fn def( {",
    "c": "int f( {",
    "cpp": "int f( {",
    "java": "class A {",
    "typescript": "interface Pixel { width: }",
    "ruby": "def f\n [",
    "fortran": 'program p\nprint *, "a" //\nend program p\n',
}


def _comment(role):
    return (Anchor(role, "STRING", "//"),)


C_ROLES = (
    Role("comment opener", "//", 1, "comment", "translation_unit", _comment("comment"), span="prefix"),
    Role("quoted content", "//", 0, "string_content", "string_literal",
         (Anchor("string_literal", "ALIAS", "string_content"),)),
)
ROLES = {
    "typescript": (
        Role("interface introducer", "interface", 0, "interface", "interface_declaration",
             (Anchor("interface_declaration", "STRING", "interface"),)),
        Role("template text", "interface", 1, "string_fragment", "template_string",
             (Anchor("template_string", "ALIAS", "string_fragment"),)),
        Role("type annotation introducer", ":", 0, ":", "type_annotation",
             (Anchor("type_annotation", "STRING", ":"),)),
        Role("comment opener", "//", 1, "comment", "program", _comment("comment"), span="prefix"),
        Role("template text", "//", 0, "string_fragment", "template_string",
             (Anchor("template_string", "ALIAS", "string_fragment"),)),
    ),
    "c": C_ROLES,
    "cpp": C_ROLES,
    "java": (
        Role("comment opener", "//", 1, "line_comment", "program", _comment("line_comment"), span="prefix"),
        Role("quoted content", "//", 0, "string_fragment", "string_literal",
             (Anchor("_string_literal", "SYMBOL", "string_fragment"),)),
    ),
    "python": (
        Role("floor division operator", "//", 0, "//", "binary_operator",
             (Anchor("binary_operator", "STRING", "//"),), "operator"),
        Role("quoted content", "//", 1, "string_content", "string",
             (Anchor("string", "SYMBOL", "string_content"),)),
        Role("function introducer", "def", 0, "def", "function_definition",
             (Anchor("function_definition", "STRING", "def"),)),
        Role("prefix of declared name", "def", 1, "identifier", "function_definition",
             (Anchor("function_definition", "SYMBOL", "identifier"),), "name", "prefix"),
        Role("quoted content", "def", 2, "string_content", "string",
             (Anchor("string", "SYMBOL", "string_content"),)),
    ),
    "rust": (
        Role("comment opener", "//", 1, "//", "line_comment", _comment("line_comment")),
        Role("quoted content", "//", 0, "string_content", "string_literal",
             (Anchor("string_literal", "SYMBOL", "string_content"),)),
        Role("declared name", "def", 0, "identifier", "function_item",
             (Anchor("function_item", "SYMBOL", "identifier"),), "name"),
    ),
    "ruby": (
        Role("empty regexp", "//", 1, "regex", "array",
             (Anchor("regex", "SYMBOL", "_regex_start"), Anchor("regex", "SYMBOL", "_string_end"))),
        Role("quoted content", "//", 0, "string_content", "string",
             (Anchor("_literal_contents", "SYMBOL", "string_content"),)),
        Role("method introducer", "def", 0, "def", "method",
             (Anchor("method", "STRING", "def"),)),
    ),
    "fortran": (
        Role("concatenation operator", "//", 0, "//", "concatenation_expression",
             (Anchor("concatenation_expression", "STRING", "//"),), "operator"),
        Role("quoted content", "//", 1, "string_literal", "concatenation_expression",
             (Anchor("string_literal", "SYMBOL", "_string_literal"),), "right", "inside"),
    ),
}


def _anchor_ids(rows, anchors):
    ids = []
    for anchor in anchors:
        key = "name" if anchor.kind == "SYMBOL" else "value"
        hits = [r["id"] for r in rows if r["production"] == anchor.rule
                and r["kind"] == anchor.kind and r["attributes"].get(key) == anchor.value]
        if len(hits) != 1:
            raise WitnessError(f"expected one occurrence for {anchor}, found {len(hits)}")
        ids.append(hits[0])
    return ids


def _observe(tree, source, role, rows):
    target = role.text.encode()
    spans = [m.span() for m in re.finditer(re.escape(target), source)]
    if role.occurrence >= len(spans):
        raise WitnessError(f"missing source occurrence for {role.label}")
    start, end = spans[role.occurrence]
    node = tree.root_node.descendant_for_byte_range(start, end)
    parent = node.parent
    if parent is None:
        raise WitnessError(f"no parent at bytes {start}..{end}")
    index = next(i for i, child in enumerate(parent.children) if child == node)
    actual = node.type, parent.type, parent.field_name_for_child(index)
    expected = role.node, role.parent, role.field
    if actual != expected:
        raise WitnessError(f"bytes {start}..{end}: expected {expected}, observed {actual}")
    span_matches = {
        "exact": (start, end) == (node.start_byte, node.end_byte),
        "prefix": start == node.start_byte and end <= node.end_byte,
        "inside": node.start_byte < start < end < node.end_byte,
    }
    if not span_matches.get(role.span):
        raise SiteMismatch(f"bytes {start}..{end} do not match {role.span} span of {node.type}")
    claimed = _anchor_ids(rows, role.anchors)
    try:
        derived = GrammarSites(rows).observed(node, actual[2], start, end, source)
    except AlignmentError as error:
        raise SiteMismatch(str(error)) from error
    if claimed != derived:
        raise SiteMismatch(f"claimed grammar sites {claimed} differ from native-aligned sites {derived}")
    result = {
        "role": role.label, "spelling": role.text, "bytes": [start, end], "node": node.type,
        "node_bytes": [node.start_byte, node.end_byte], "parent": parent.type,
        "field": actual[2], "grammar_occurrences": derived,
    }
    if role.field == "operator":
        left, right = (parent.child_by_field_name(side) for side in ("left", "right"))
        if left is None or right is None or left.end_byte > start or end > right.start_byte:
            raise WitnessError("operator lacks ordered left and right operands")
        result["operand_bytes"] = [[left.start_byte, left.end_byte], [right.start_byte, right.end_byte]]
    if role.node == "regex":
        delims = [(c.type, c.start_byte, c.end_byte) for c in node.children]
        if delims != [("/", start, start + 1), ("/", start + 1, end)]:
            raise WitnessError("expected two ordered regexp delimiter leaves")
        result["delimiters"] = [list(delimiter) for delimiter in delims]
    return result


# Every substitute addresses an existing rule in the authenticated grammar.
# These controls change only the anchor; the source bytes and CST remain fixed.
WRONG_SITES = {
    "typescript": [
        (0, "introducer_bound_to_template_fragment", ROLES["typescript"][1].anchors),
        (1, "template_fragment_bound_to_declaration", ROLES["typescript"][0].anchors),
    ],
    "python": [
        (2, "unrelated_return_in_same_function", (Anchor("return_statement", "STRING", "return"),)),
        (3, "same_identifier_under_parameter", (Anchor("parameter", "SYMBOL", "identifier"),)),
        (4, "quoted_def_bound_as_keyword", (Anchor("function_definition", "STRING", "def"),)),
    ],
    "rust": [(2, "same_name_in_bodyless_signature", (Anchor("function_signature_item", "SYMBOL", "identifier"),))],
    "c": [(0, "other_delimiter_of_same_comment_rule", (Anchor("comment", "STRING", "/*"),))],
    "cpp": [(0, "other_delimiter_of_same_comment_rule", (Anchor("comment", "STRING", "/*"),))],
    "java": [(1, "fragment_of_multiline_alternative",
              (Anchor("_multiline_string_literal", "ALIAS", "multiline_string_fragment"),))],
    "fortran": [(0, "quoted_slashes_in_same_expression", (Anchor("string_literal", "SYMBOL", "_string_literal"),))],
    "ruby": [(0, "transposed_identically_spelled_delimiters", tuple(reversed(ROLES["ruby"][0].anchors)))],
}


def _wrong_site_controls(language, source, tree, rows, cache_dir, offline):
    controls = {}
    for index, name, substitute in WRONG_SITES[language]:
        real_ids = _anchor_ids(rows, substitute)
        try:
            _observe(tree, source, replace(ROLES[language][index], anchors=substitute), rows)
        except SiteMismatch as error:
            controls[name] = {"authentic_substitute_ids": real_ids, "caught_by": str(error)}
        else:
            raise WitnessError(f"{language}: unrelated grammar site survived: {name}")
    if language == "c":
        alternate = b'const char *s = "//"; // prefix // inside\n'
        parsed = parse_source(language, alternate, cache_dir, offline=offline)
        try:
            _observe(parsed, alternate, replace(ROLES["c"][0], occurrence=2), rows)
        except SiteMismatch as error:
            controls["interior_slashes_as_comment_opener"] = {
                "source": alternate.decode(), "caught_by": str(error),
            }
        else:
            raise WitnessError("interior bytes incorrectly accepted as comment opener")
    return controls


def qualify_witnesses(cache_dir, *, offline=False):
    """Replay native positive/contrast fixtures and falsify one misbinding each."""
    evidence = {}
    for language, source_text in SOURCES.items():
        source = source_text.encode()
        rows = list(entries(language, load_grammar(language, cache_dir, offline=offline)))
        tree = parse_source(language, source, cache_dir, offline=offline)
        roles = ROLES[language]
        observed = [_observe(tree, source, role, rows) for role in roles]
        # Preserve the two bytes and the parser; move the asserted functional role
        # to the quoted occurrence. A spelling-only implementation accepts this.
        defective = replace(roles[0], occurrence=roles[1].occurrence)
        try:
            _observe(tree, source, defective, rows)
        except WitnessError as error:
            misbinding = str(error)
        else:
            raise WitnessError(f"{language} accepted the seeded context misbinding")
        try:
            parse_source(language, SYNTAX_ERRORS[language].encode(), cache_dir, offline=offline)
        except ParseRefusal as error:
            refusal = str(error)
        else:
            raise WitnessError(f"{language} accepted its malformed syntax fixture")
        evidence[language] = {
            "commit": PINS[language]["commit"], "source": source_text,
            "source_sha256": hashlib.sha256(source).hexdigest(), "observed": observed,
            "misbinding_refusal": misbinding, "malformed": SYNTAX_ERRORS[language],
            "malformed_refusal": refusal,
            "misaligned_grammar_sites": _wrong_site_controls(language, source, tree, rows, cache_dir, offline),
        }
    return {"tree_sitter_runtime": READER_VERSION, "languages": evidence}
# ratios: loc_comments=289:14 imports_exports=13:7 calls_definitions=116:13
