# ratios: loc_comments=113:12 imports_exports=11:5 calls_definitions=39:7
"""Close source in one language, then generate modules from a verified UCHC graph.

Use close-native to save a graph, then emit-native once for each desired target.
Translation never executes source. Qualification compiles the fixed fixture corpus.
"""
from importlib import import_module
from io import BytesIO
import tokenize

from . import byte_stream, effect_order, native_record, ordered_ir, program_translation, record_readers
from .ordered_python import emit_python, parse_python
from .ordered_rust import emit_rust, parse_rust

_PROFILES = {"record": native_record, "ordered": ordered_ir,
             "scorer": program_translation, "stream": byte_stream, "effect-order": effect_order}
LANGUAGES = ("c", "cpp", "fortran", "java", "python", "ruby", "rust", "typescript")
_EFFECT_CODECS = {"java": "java_gonol.effect_order", "typescript": "typescript_gonol.effect_order",
                  "ruby": "rust_gonol.ruby_effect_order", "fortran": "rust_gonol.fortran_effect_order"}
# The established ordered Rust profile represents an integer as usize.
_WIDTH_GUARD = ('#[cfg(not(target_pointer_width = "64"))]\n'
                'compile_error!("ordered modules require 64-bit usize");\n')


class UnsupportedCodec(ValueError):
    """The requested profile has no reader or writer for this language."""


def _codec(profile, language):
    if profile == "effect-order" and language in LANGUAGES:
        if language in ("c", "cpp", "python", "rust"):
            return (lambda source: effect_order.read(source, source_language=language),
                    lambda program: effect_order.write(program, target_language=language))
        module = _EFFECT_CODECS[language]
        try:
            codec = import_module(module)
        except ModuleNotFoundError as exc:
            # Historical stream replays select older Java/TypeScript packages.
            if language in ("java", "typescript") and exc.name == module:
                raise UnsupportedCodec(f"{language} checkout lacks {profile} support") from exc
            raise
        return codec.read, codec.write
    if profile in ("scorer", "stream") and language in ("python", "rust"):
        model = _PROFILES[profile]
        return (lambda source: model.read(source, source_language=language),
                lambda program: model.write(program, target_language=language))

    if profile == "stream":
        if language == "java":
            from java_gonol.byte_stream import read, write
            return read, write
        if language == "typescript":
            from typescript_gonol.byte_stream import read, write
            return read, write

    if profile == "ordered":
        if language == "cpp":
            from cpp_gonol.ordered import parse_cpp, emit_cpp
            return parse_cpp, emit_cpp
        if language == "python":
            return parse_python, emit_python
        if language == "rust":
            return (lambda source: parse_rust(source.removeprefix(_WIDTH_GUARD)),
                    lambda program: _WIDTH_GUARD + emit_rust(program))
    if profile == "record":
        if language == "c":
            from c_gonol.native_record import parse_c, emit_c
            return (lambda source: parse_c(source.encode("utf-8")),
                    lambda program: emit_c(program).decode("utf-8"))
        if language == "cpp":
            from cpp_gonol.native_record import parse_cpp, emit_cpp
            return parse_cpp, emit_cpp
        if language == "python":
            return record_readers.parse_python, native_record.emit_python
        if language == "rust":
            return record_readers.parse_rust, native_record.emit_rust
    raise UnsupportedCodec(f"unsupported semantic profile/language: {profile!r}/{language!r}")


def _select_profile(source, language):
    """Select by full source admission, before constructing or choosing a target."""
    matches = []
    refusals = []
    for profile in _PROFILES:
        try:
            reader, _ = _codec(profile, language)
        except UnsupportedCodec:
            continue
        try:
            program = reader(source)
        except ValueError as exc:
            refusals.append(f"{profile}: {exc}")
        else:
            matches.append((profile, program))
    if not matches:
        raise ValueError(f"no admitted {language} source profile; " + "; ".join(refusals))
    if len(matches) != 1:
        raise ValueError("ambiguous source profiles: " + ", ".join(name for name, _ in matches))
    return matches[0]


def require_python_utf8(source):
    """Require CPython's encoding declaration to agree with the UTF-8 source inlet."""
    try:
        encoding, _ = tokenize.detect_encoding(BytesIO(source.encode("utf-8")).readline)
    except SyntaxError as exc:
        raise ValueError("invalid Python source encoding") from exc
    if encoding != "utf-8":
        raise ValueError("native translation requires UTF-8 Python source")


def close(source, *, source_language, profile=None):
    """Admit a complete source file and construct its uniquely selected or explicit profile."""
    if not isinstance(source, str):
        raise ValueError("native source must be text")
    if source_language == "python":
        require_python_utf8(source)
    try:
        if profile is None:
            profile, program = _select_profile(source, source_language)
        else:
            reader, _ = _codec(profile, source_language)
            program = reader(source)
        return _PROFILES[profile].semantic_receipt(program)
    except RecursionError as exc:
        raise ValueError("native source exceeds supported nesting") from exc


def emit(receipt, *, target_language):
    """Recover from the graph alone and independently reparse the emitted module."""
    for profile, model in _PROFILES.items():
        if isinstance(receipt, dict) and receipt.get("profile") == model.PROFILE:
            reader, writer = _codec(profile, target_language)
            recovered = model.recover_semantic(receipt)
            result = writer(recovered)
            if model.semantic_bytes(reader(result)) != model.semantic_bytes(recovered):
                raise ValueError("emission changed the recovered semantic program")
            return result
    raise ValueError("unrecognized semantic receipt profile")


def translate(source, *, source_language, target_language, profile=None):
    """Translate using exactly the same detached-graph path as the two CLI steps."""
    return emit(close(source, source_language=source_language, profile=profile),
                target_language=target_language)
# ratios: loc_comments=113:12 imports_exports=11:5 calls_definitions=39:7
