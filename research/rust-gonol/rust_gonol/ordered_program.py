# ratios: loc_comments=87:47 imports_exports=6:4 calls_definitions=61:11
"""Reusable ordered-program translation and a typed scalar JSON process ABI.

Usage: python -m rust_gonol translate-ordered DIRECTION INPUT OUTPUT.
The algorithm is derived from complete typed functions in either language;
only the signature-derived JSON adapter is fixed. The emitted programs have
no runtime dependency on this translator, on UCHC, or on the other language.
"""
from .ordered_ir import recover_semantic, require, semantic_bytes, semantic_receipt
from .ordered_python import parse_python, emit_python
from .ordered_rust import parse_rust, emit_rust

_PY_MARKER = "\n# -- ordered-program JSON adapter --\n"
_RS_MARKER = "\n// -- ordered-program JSON adapter --\n"
_NATIVE = {"str": "String", "int": "usize", "bool": "bool",
           "list[str]": "Vec<String>", "list[int]": "Vec<usize>", "list[bool]": "Vec<bool>"}


def _python_adapter(entry):
    # Keep the original solve adapter byte-for-byte. A user-selected entry
    # can share a name with an adapter local (for example args or result).
    target = "solve" if entry.name == "solve" else f"_builtins.globals()[{entry.name!r}]"
    types = repr(tuple(typ for _, typ in entry.args))
    args = ", ".join(f"_values[{i}]" for i in range(len(entry.args)))
    return f'''import builtins as _builtins
import json as _json
import sys as _sys
from pathlib import Path as _Path

def _integer(text):
    if text.startswith("-") or _builtins.len(text) > 20 or _builtins.int(text) > 18446744073709551615:
        raise _builtins.ValueError("integer outside unsigned 64-bit domain")
    return _builtins.int(text)

def _noninteger(text):
    raise _builtins.ValueError("noninteger JSON number")

def _value_matches(value, kind):
    if kind == "str":
        return _builtins.type(value) is _builtins.str and not _builtins.any(0xD800 <= _builtins.ord(ch) <= 0xDFFF for ch in value)
    if kind == "bool":
        return _builtins.type(value) is _builtins.bool
    if kind == "int":
        return _builtins.type(value) is _builtins.int and 0 <= value <= 18446744073709551615
    return _builtins.type(value) is _builtins.list and _builtins.all(_value_matches(item, kind[5:-1]) for item in value)

def _ordered_main():
    args = _sys.argv[1:]
    if args and args[0] == "--":
        args = args[1:]
    if _builtins.len(args) != 1:
        raise _builtins.ValueError("expected one JSON path or '-'")
    raw = _sys.stdin.buffer.read() if args[0] == "-" else _Path(args[0]).read_bytes()
    _values = _json.loads(raw.decode("utf-8"), parse_int=_integer,
                         parse_float=_noninteger, parse_constant=_noninteger)
    types = {types}
    if _builtins.type(_values) is not _builtins.list or _builtins.len(_values) != _builtins.len(types):
        raise _builtins.ValueError("argument array arity")
    if not _builtins.all(_value_matches(value, kind) for value, kind in _builtins.zip(_values, types, strict=True)):
        raise _builtins.ValueError("argument type")
    result = {target}({args})
    _sys.stdout.buffer.write((_json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\\n").encode("utf-8"))

if __name__ == "__main__":
    try:
        _ordered_main()
    except (_builtins.OSError, _builtins.ValueError, _builtins.RecursionError) as exc:
        _sys.stderr.write(f"Invalid ordered input: {{exc}}\\n")
        raise _builtins.SystemExit(2)
'''


def _rust_adapter(entry):
    target = "solve" if entry.name == "solve" else f"crate::{entry.name}"
    declarations = "\n".join(f"    let arg{i}: {_NATIVE[typ]} = serde_json::from_value(values[{i}].clone())?;"
                             for i, (_, typ) in enumerate(entry.args))
    args = ", ".join(f"arg{i}" for i in range(len(entry.args)))
    return f'''#[cfg(not(target_pointer_width = "64"))]
compile_error!("outside ordered program profile: 64-bit target required");

fn _ordered_run() -> Result<(), Box<dyn std::error::Error>> {{
    let mut args = std::env::args_os().skip(1);
    let first = args.next().ok_or("expected one JSON path or '-'")?;
    let path = if first == "--" {{
        args.next().ok_or("expected one JSON path or '-'")?
    }} else {{
        first
    }};
    if args.next().is_some() {{
        return Err("expected one JSON path or '-'".into());
    }}
    let mut raw = Vec::new();
    if path == "-" {{
        std::io::Read::read_to_end(&mut std::io::stdin().lock(), &mut raw)?;
    }} else {{
        raw = std::fs::read(path)?;
    }}
    let value: serde_json::Value = serde_json::from_slice(&raw)?;
    let values = value.as_array().ok_or("expected an argument array")?;
    if values.len() != {len(entry.args)} {{
        return Err("argument array arity".into());
    }}
{declarations}
    let result = {target}({args});
    let mut output = serde_json::to_vec(&result)?;
    output.push(b'\\n');
    std::io::Write::write_all(&mut std::io::stdout().lock(), &output)?;
    Ok(())
}}

fn main() {{
    if let Err(error) = _ordered_run() {{
        eprintln!("Invalid ordered input: {{}}", error);
        std::process::exit(2);
    }}
}}
'''


def _read(source, marker, parser, adapter):
    require(isinstance(source, str), "source must be text")
    # The optional generated process ABI is admitted as a complete fixed
    # surface tied to the parsed entry signature, not an ignored tail.
    if marker in source:
        body, sep, tail = source.rpartition(marker)
        require(bool(sep), "missing adapter boundary")
        program = parser(body)
        require(tail == adapter(program.entry), "process adapter differs from declared entry ABI")
        return program
    return parser(source)


def read_python(source):
    """Admit function-only Python or a complete generated Python executable."""
    return _read(source, _PY_MARKER, parse_python, _python_adapter)


def read_rust(source):
    """Admit function-only Rust or a complete generated Rust executable."""
    return _read(source, _RS_MARKER, parse_rust, _rust_adapter)


def python_to_rust(source):
    """Build Rust from the typed common construction, including its entry ABI."""
    program = recover_semantic(semantic_receipt(read_python(source)))
    output = emit_rust(program) + _RS_MARKER + _rust_adapter(program.entry)
    require(semantic_bytes(read_rust(output)) == semantic_bytes(program),
            "emitted Rust changes the typed construction")
    return output


def rust_to_python(source):
    """Build Python from independently parsed Rust, including its entry ABI."""
    program = recover_semantic(semantic_receipt(read_rust(source)))
    output = emit_python(program) + _PY_MARKER + _python_adapter(program.entry)
    require(semantic_bytes(read_python(output)) == semantic_bytes(program),
            "emitted Python changes the typed construction")
    return output
# ratios: loc_comments=87:47 imports_exports=6:4 calls_definitions=61:11
