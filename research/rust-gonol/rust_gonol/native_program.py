# ratios: loc_comments=60:10 imports_exports=8:3 calls_definitions=23:4
"""Close source in one language, then generate modules from a verified UCHC graph.

Use close-native to save a graph, then emit-native once for each desired target.
Translation never executes source. Qualification compiles the fixed fixture corpus.
"""
from io import BytesIO
import tokenize

from . import native_record, ordered_ir, record_readers
from .ordered_python import emit_python, parse_python
from .ordered_rust import emit_rust, parse_rust

_PROFILES = {"record": native_record, "ordered": ordered_ir}
LANGUAGES = ("c", "cpp", "python", "rust")
# The established ordered Rust profile represents an integer as usize.
_WIDTH_GUARD = ('#[cfg(not(target_pointer_width = "64"))]\n'
                'compile_error!("ordered modules require 64-bit usize");\n')


def _codec(profile, language):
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
    raise ValueError(f"unsupported semantic profile/language: {profile!r}/{language!r}")


def close(source, *, source_language, profile):
    """Admit a complete source module and retain its ordered typed construction."""
    reader, _ = _codec(profile, source_language)
    if not isinstance(source, str):
        raise ValueError("native source must be text")
    if source_language == "python":
        # The CLI consumes UTF-8. Do not silently reinterpret a file whose
        # declared encoding would give CPython a different program.
        try:
            encoding, _ = tokenize.detect_encoding(BytesIO(source.encode("utf-8")).readline)
        except SyntaxError as exc:
            raise ValueError("invalid Python source encoding") from exc
        if encoding != "utf-8":
            raise ValueError("native translation requires UTF-8 Python source")
    try:
        return _PROFILES[profile].semantic_receipt(reader(source))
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


def translate(source, *, source_language, target_language, profile):
    """Translate using exactly the same detached-graph path as the two CLI steps."""
    return emit(close(source, source_language=source_language, profile=profile),
                target_language=target_language)
# ratios: loc_comments=60:10 imports_exports=8:3 calls_definitions=23:4
