# ratios: loc_comments=136:3 imports_exports=9:1 calls_definitions=87:5
"""Translate source files through UCHC, or construct and replay Rust source records."""
import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import construct, evaluate_decision, native_program, replay
from .filter_translation import python_to_rust, rust_to_python


_EXTENSIONS = {".py": "python", ".rs": "rust", ".c": "c",
               ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".C": "cpp", ".c++": "cpp",
               ".java": "java", ".ts": "typescript", ".rb": "ruby", ".f90": "fortran"}


def _check_source_filename(language, path):
    # TypeScript also treats e.g. styles.d.css.ts as a declaration file.
    declaration = (path.suffix == ".ts" and ".d." in path.name) or path.name.endswith((".d.mts", ".d.cts"))
    if language == "typescript" and declaration:
        raise ValueError("TypeScript declaration files cannot contain an executable byte-stream program")


def _language(path):
    if path.suffix not in _EXTENSIONS:
        raise ValueError(f"unsupported source-file extension for {path.name!r}: "
                         f"expected one of {', '.join(_EXTENSIONS)}")
    language = _EXTENSIONS[path.suffix]
    _check_source_filename(language, path)
    return language


def _unique_members(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate JSON member in Rust construct")
    return record


def _write_new(path, data):
    """Publish complete bytes atomically and never overwrite an existing target."""
    staged = NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(staged.name)
    try:
        with staged:
            staged.write(data)
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    translate = commands.add_parser("translate", help="translate a source file into the language of the output filename")
    translate.add_argument("input", type=Path)
    translate.add_argument("output", type=Path)
    build = commands.add_parser("build", help="construct one UTF-8 source file")
    build.add_argument("input", type=Path)
    build.add_argument("output", type=Path)
    build.add_argument("--source-id", help="portable source identity (default: input basename)")
    profiles = build.add_mutually_exclusive_group()
    profiles.add_argument("--bindings", action="store_true", help="require the u32 function profile")
    profiles.add_argument("--decision", action="store_true", help="require the typed decision profile")
    build.add_argument("--usize-bits", type=int, choices=(16, 32, 64), help="target pointer width")
    evaluate = commands.add_parser("evaluate", help="evaluate a verified decision at positional arguments")
    evaluate.add_argument("input", type=Path)
    evaluate.add_argument("arguments", type=int, nargs="*")
    verify = commands.add_parser("verify", help="check all recorded geometry and provenance")
    verify.add_argument("input", type=Path)
    verify.add_argument("--original", type=Path, help="also compare against independent source bytes")
    recover = commands.add_parser("recover", help="write verified source bytes")
    recover.add_argument("input", type=Path)
    recover.add_argument("output", type=Path)
    filters = commands.add_parser("translate-filters", help="translate the scorer's two ordered collection functions")
    filters.add_argument("direction", choices=("python-to-rust", "rust-to-python"))
    filters.add_argument("input", type=Path)
    filters.add_argument("output", type=Path)
    program = commands.add_parser("translate-program", help="translate a complete scalar JSON scorer profile")
    program.add_argument("direction", choices=("python-to-rust", "rust-to-python"))
    program.add_argument("input", type=Path)
    program.add_argument("output", type=Path)
    ordered = commands.add_parser("translate-ordered", help="translate typed ordered functions into an executable")
    ordered.add_argument("direction", choices=("python-to-rust", "rust-to-python"))
    ordered.add_argument("input", type=Path)
    ordered.add_argument("output", type=Path)
    close_native = commands.add_parser("close-native", help="close a typed source module to a UCHC graph")
    close_native.add_argument("profile", choices=("record", "ordered", "scorer", "stream", "effect-order"))
    close_native.add_argument("language", choices=native_program.LANGUAGES)
    close_native.add_argument("input", type=Path)
    close_native.add_argument("output", type=Path)
    emit_native = commands.add_parser("emit-native", help="generate a target module from a saved UCHC graph")
    emit_native.add_argument("language", choices=native_program.LANGUAGES)
    emit_native.add_argument("input", type=Path)
    emit_native.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    try:
        data = args.input.read_bytes()
        if args.action in ("translate", "close-native", "emit-native"):
            if args.action == "translate":
                source_language = _language(args.input)
                target_language = _language(args.output)
                if source_language == target_language:
                    raise ValueError("source and target filenames select the same language")
                receipt = native_program.close(data.decode("utf-8"), source_language=source_language)
                output = native_program.emit(receipt, target_language=target_language)
            elif args.action == "close-native":
                _check_source_filename(args.language, args.input)
                receipt = native_program.close(data.decode("utf-8"), source_language=args.language,
                                               profile=args.profile)
                output = json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n"
            else:
                _check_source_filename(args.language, args.output)
                receipt = json.loads(data, object_pairs_hook=_unique_members)
                output = native_program.emit(receipt, target_language=args.language)
            _write_new(args.output, output.encode("utf-8"))
            print(receipt["closed_receipt"])
            return
        if args.action in ("translate-filters", "translate-program", "translate-ordered"):
            if args.action == "translate-ordered":
                from .ordered_program import python_to_rust as forward_translation, rust_to_python as reverse_translation
            elif args.action == "translate-program":
                from .program_translation import python_to_rust as forward_translation, rust_to_python as reverse_translation
            else:
                forward_translation, reverse_translation = python_to_rust, rust_to_python
            forward = args.direction == "python-to-rust"
            raw = forward_translation(data.decode("utf-8")).encode("utf-8") if forward else data
            source = args.output if forward else args.input
            record = construct(raw, source_id=source.name)
            recovered = replay(record, original=raw)
            result = recovered if forward else reverse_translation(recovered.decode("utf-8")).encode("utf-8")
            _write_new(args.output, result)
        elif args.action == "build":
            identity = args.input.name if args.source_id is None else args.source_id
            record = construct(data, source_id=identity, bindings=args.bindings,
                               decision=args.decision, usize_bits=args.usize_bits)
            payload = json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            _write_new(args.output, (payload + "\n").encode("ascii"))
        else:
            record = json.loads(data, object_pairs_hook=_unique_members)
            if args.action == "evaluate":
                print(json.dumps(evaluate_decision(record, args.arguments), ensure_ascii=False))
                return
            original = args.original.read_bytes() if args.action == "verify" and args.original else None
            recovered = replay(record, original=original)
            if args.action == "recover":
                _write_new(args.output, recovered)
        print(record["receipt"])
    except (OSError, ValueError, ImportError, RecursionError) as exc:
        parser.exit(1, f"rust_gonol: {exc}\n")


if __name__ == "__main__":
    main()
# ratios: loc_comments=136:3 imports_exports=9:1 calls_definitions=87:5
