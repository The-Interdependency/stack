"""Explicit, in-memory process and versioned standard-library capabilities.

Use ``ProcessEnvironment(argv=("identify_rules.py", "-"), stdin=raw)`` with
``execute_program``.  No capability opens an input-named host path, imports an
input-named host module, or executes target Python.  The JSON and argument-parser
adapters delegate their documented operations to the recorded CPython library;
callbacks re-enter the interpreter through ``FunctionRef``.

The process model has a POSIX path snapshot, UTF-8 text streams, byte buffers
and deterministic 80-column help by default. Text stdout uses surrogateescape;
text stderr uses backslashreplace, as in CPython's UTF-8 mode. Explicit stream
faults persist through finalization; write events record accepted bytes while
the output observation records delivered bytes after flush. They are virtual
fault injections, not a claim to reproduce every OS buffering arrangement.
Uncaught exceptions are structured observations; native traceback formatting is
outside the profile.  A failed final flush changes termination to exit 120.

Planning, rollout and rollback are owned by PROGRAM_BOUNDARY.md.
"""

from dataclasses import dataclass, field
from copy import deepcopy
import argparse
import errno as errno_module
import hashlib
import json
import json.decoder
import json.encoder
import json.scanner
from pathlib import Path as HostPath, PurePosixPath
import posixpath
import sys
from types import MappingProxyType

from .profile import (MAX_BITS, MAX_DEPTH, MAX_TEXT, MAX_TREE_TEXT, MAX_VALUES,
                      Unsupported)


# === CONTRACTS ===
# id: program_virtual_process_effects
#   given: a declared process environment and admitted capability operations
#   then: only declared virtual streams and files are read; every read, write, flush and termination is observable
# id: program_json_interpreted_hook
#   given: bounded JSON and an interpreted object_pairs_hook
#   then: ordered duplicate object members reach the interpreted callback bottom-up before dictionary collapse
# id: program_adapter_refusals
#   given: an unknown operation or exhausted value/stream capacity
#   then: Unsupported escapes without becoming a program ValueError or OSError
# === END CONTRACTS ===

ADAPTER_VERSION = "edcm.program-adapters/1"
MAX_STREAM_BYTES = 131_072
MAX_PROGRAM_TEXT = 65_536
MAX_FILES = 64
MAX_ARGV = 64

MODULE_ATTRIBUTES = {
    "argparse": frozenset(("ArgumentParser", "RawDescriptionHelpFormatter")),
    "json": frozenset(("loads", "dumps")),
    "sys": frozenset(("argv", "stdin", "stdout", "stderr")),
    "pathlib": frozenset(("Path",)),
}
ALLOWED_IMPORTS = frozenset(MODULE_ATTRIBUTES)
METHOD_NAMES = frozenset(("buffer", "read", "write", "flush", "read_bytes",
                          "add_argument", "parse_args", "exit", "encode", "decode"))


@dataclass(frozen=True, slots=True)
class FunctionRef:
    """A name resolved by the interpreter, never a host callable."""

    name: str


@dataclass(frozen=True, slots=True)
class Capability:
    """An opaque adapter handle; attributes are resolved only by ProgramRuntime."""

    kind: str
    value: object = None


@dataclass(frozen=True, slots=True)
class InputFailure:
    """A declared virtual read failure, optionally overriding its errno wording."""

    errno: int = errno_module.EIO
    message: str | None = None


@dataclass(frozen=True, slots=True)
class StreamFailure:
    """Fail a write or flush after the named cumulative delivered-byte count."""

    errno: int = errno_module.EIO
    message: str | None = None
    operation: str = "write"
    after_bytes: int = 0


@dataclass(frozen=True)
class ProcessEnvironment:
    """Caller-declared inputs. ``argv`` includes the program name at index zero.

    Files are bytes or InputFailure values, relative to ``cwd`` unless absolute.
    ``read_errors`` overrides a named file's bytes.  Missing files produce the
    normal POSIX error.  Snapshots contain no symlinks or special device files.
    Every ProgramRuntime snapshots these inputs and owns fresh stream positions.
    """

    argv: tuple[str, ...] = ("identify_rules.py",)
    stdin: bytes = b""
    files: dict = field(default_factory=dict)
    cwd: str = "/work"
    read_errors: dict = field(default_factory=dict)
    stdin_failure: InputFailure | None = None
    stdout_failure: StreamFailure | None = None
    stderr_failure: StreamFailure | None = None
    terminal_columns: int = 80


class ProgramExit(BaseException):
    """SystemExit-like process control, outside source Exception handlers."""

    def __init__(self, *args):
        self.code = None if not args else args[0] if len(args) == 1 else args
        super().__init__(*args)


# Exact identities distinguish admitted source/library errors from failures of
# the evaluator itself. A host AssertionError or unknown subclass must escape;
# source ``except BaseException`` cannot turn it into a successful observation.
PROGRAM_EXCEPTION_TYPES = (
    ValueError, TypeError, OSError, FileNotFoundError, PermissionError,
    IsADirectoryError, NotADirectoryError, BrokenPipeError, BlockingIOError,
    ChildProcessError, ProcessLookupError, InterruptedError, TimeoutError,
    ConnectionError, ConnectionAbortedError, ConnectionRefusedError, ConnectionResetError,
    RuntimeError, LookupError, KeyError, IndexError, ArithmeticError, ZeroDivisionError,
    NameError, UnboundLocalError, AttributeError, UnicodeError, UnicodeDecodeError,
    UnicodeEncodeError, Exception, BaseException, SystemExit, ProgramExit,
    json.JSONDecodeError, argparse.ArgumentError, argparse.ArgumentTypeError,
)


def _failure(value, kind):
    if type(value) is not kind or type(value.errno) is not int or not 1 <= value.errno <= 4095:
        raise Unsupported("invalid declared I/O failure")
    if value.message is not None and (type(value.message) is not str or len(value.message) > MAX_TEXT):
        raise Unsupported("invalid declared I/O error message")
    if kind is StreamFailure and (type(value.operation) is not str or
                                 value.operation not in ("write", "flush") or
                                 type(value.after_bytes) is not int or
                                 not 0 <= value.after_bytes <= MAX_STREAM_BYTES):
        raise Unsupported("invalid declared stream failure")
    return value


def _os_error(failure, filename=None):
    # strerror is a fixed errno lookup; no process environment or filesystem read.
    import os
    message = failure.message if failure.message is not None else os.strerror(failure.errno)
    return OSError(failure.errno, message, filename) if filename is not None else OSError(failure.errno, message)


def _data_tree(value, *, boundary_text=False):
    """Check expanded occurrences, including nested aliases, without host methods."""
    remaining, chars = MAX_VALUES, MAX_TREE_TEXT
    pending = [(value, 0)]
    while pending:
        item, depth = pending.pop()
        remaining -= 1
        if remaining < 0 or depth > MAX_DEPTH:
            raise Unsupported("program value tree exceeds profile")
        kind = type(item)
        if kind is str:
            limit = MAX_PROGRAM_TEXT if boundary_text and depth == 0 else MAX_TEXT
            if len(item) > limit:
                raise Unsupported("program text exceeds profile")
            if not (boundary_text and depth == 0):
                chars -= len(item)
                if chars < 0:
                    raise Unsupported("program tree text exceeds profile")
        elif kind is bytes:
            if len(item) > MAX_STREAM_BYTES:
                raise Unsupported("program bytes exceed profile")
        elif kind is int:
            if item.bit_length() > MAX_BITS:
                raise Unsupported("integer exceeds profile")
        elif kind in (float, bool) or item is None:
            pass
        elif kind is dict:
            if 2 * len(item) + len(pending) > remaining:
                raise Unsupported("program collection exceeds profile")
            for key, child in item.items():
                if type(key) not in (str, tuple):
                    raise Unsupported("program dictionary key outside profile")
                pending.extend(((key, depth + 1), (child, depth + 1)))
        elif kind in (list, tuple, set, type({}.values())):
            if len(item) + len(pending) > remaining:
                raise Unsupported("program collection exceeds profile")
            pending.extend((child, depth + 1) for child in item)
        else:
            raise Unsupported("program value type outside profile")
    return value


def _json_tree(value):
    _data_tree(value)
    pending = [value]
    while pending:
        item = pending.pop()
        if type(item) is dict:
            if any(type(k) is not str for k in item):
                raise Unsupported("JSON dictionary keys must be strings")
            pending.extend(item.values())
        elif type(item) in (list, tuple):
            pending.extend(item)
        elif type(item) not in (str, int, float, bool, type(None)):
            raise Unsupported("JSON value outside adapter profile")
    return value


def _bound_call(args, kwargs, names, defaults=(), *, required=None):
    """Bind a fixed adapter signature before dispatch; reject undeclared options."""
    if type(args) is not tuple or type(kwargs) is not dict or any(type(k) is not str for k in kwargs):
        raise Unsupported("adapter arguments require tuple and string-key dictionary")
    if len(args) > len(names) or any(key not in names for key in kwargs):
        raise Unsupported("adapter call outside declared signature")
    result = dict(zip(names, args))
    for key, value in kwargs.items():
        if key in result:
            raise TypeError(f"multiple values for argument '{key}'")
        result[key] = value
    required = len(names) - len(defaults) if required is None else required
    for index, name in enumerate(names):
        if name not in result:
            if index < required:
                raise TypeError(f"missing required argument: '{name}'")
            result[name] = defaults[index - (len(names) - len(defaults))]
    return result


class _Parser(argparse.ArgumentParser):
    """The trusted native parser routes output/exit through the virtual process."""

    def __init__(self, runtime, **kwargs):
        self._runtime = runtime
        super().__init__(**kwargs)

    def _get_formatter(self):
        return self.formatter_class(prog=self.prog, width=self._runtime.columns - 2)

    def _print_message(self, message, file=None):
        if message:
            self._runtime._write_text("stderr" if file is sys.stderr else "stdout", message)

    def exit(self, status=0, message=None):
        if message:
            self._runtime._write_text("stderr", message)
        raise ProgramExit(status)


def adapter_provenance():
    """Bind delegated standard-library source and runtime, separately from the target."""
    modules = (argparse, json, json.decoder, json.encoder, json.scanner, posixpath)
    sources = {}
    for module in modules:
        file = module.__file__
        sources[module.__name__] = {"sha256": hashlib.sha256(HostPath(file).read_bytes()).hexdigest()}
    return {
        "profile": ADAPTER_VERSION,
        "python": sys.version.split()[0],
        "implementation": sys.implementation.name,
        "stdlib_sources": sources,
        "delegated": ["argparse", "json.loads", "json.dumps", "str.encode", "bytes.decode"],
        "filesystem": "in-memory POSIX snapshot; no host path reads",
        "streams": "virtual byte streams; explicit write/flush fault injection",
        "limits": {"stream_bytes": MAX_STREAM_BYTES, "boundary_text": MAX_PROGRAM_TEXT,
                   "value_occurrences": MAX_VALUES, "value_depth": MAX_DEPTH,
                   "integer_bits": MAX_BITS},
    }


# Trusted dependency identities are read once while loading this adapter, before
# any submitted program begins. Execution itself has no host file read path.
_ADAPTER_PROVENANCE = adapter_provenance()


class ProgramRuntime:
    """Own one process's explicit capabilities, stream state and effect evidence."""

    def __init__(self, environment, invoke_callback=None):
        if type(environment) is not ProcessEnvironment:
            raise Unsupported("program requires ProcessEnvironment")
        if type(environment.argv) is not tuple or not environment.argv or len(environment.argv) > MAX_ARGV:
            raise Unsupported("argv must include a program name and fit the profile")
        if any(type(arg) is not str or len(arg) > MAX_TEXT or "\0" in arg for arg in environment.argv):
            raise Unsupported("argv entry outside profile")
        if type(environment.stdin) is not bytes or len(environment.stdin) > MAX_STREAM_BYTES:
            raise Unsupported("stdin bytes exceed profile")
        if type(environment.cwd) is not str or not environment.cwd.startswith("/") or "\0" in environment.cwd:
            raise Unsupported("cwd must be an absolute virtual POSIX path")
        if len(environment.cwd) > MAX_TEXT or type(environment.terminal_columns) is not int or not 40 <= environment.terminal_columns <= 240:
            raise Unsupported("process path or terminal width outside profile")
        self.cwd = posixpath.normpath(environment.cwd)
        self.argv = tuple(environment.argv)
        self.columns = environment.terminal_columns
        self.stdin = environment.stdin
        self.stdin_position = 0
        self.stdin_failure = None if environment.stdin_failure is None else _failure(environment.stdin_failure, InputFailure)
        self._files = {}
        if type(environment.files) is not dict or type(environment.read_errors) is not dict:
            raise Unsupported("virtual files and read errors must be dictionaries")
        if len(environment.files) + len(environment.read_errors) > MAX_FILES:
            raise Unsupported("virtual file inventory exceeds profile")
        total = 0
        for spelling, value in environment.files.items():
            path = self._path_key(spelling)
            if path in self._files:
                raise Unsupported("duplicate normalized virtual file")
            if type(value) is bytes:
                total += len(value)
                if len(value) > MAX_STREAM_BYTES or total > MAX_STREAM_BYTES * 4:
                    raise Unsupported("virtual file bytes exceed profile")
            else:
                _failure(value, InputFailure)
            self._files[path] = value
        for spelling, error in environment.read_errors.items():
            self._files[self._path_key(spelling)] = _failure(error, InputFailure)
        for name in (self.cwd, *self._files):
            parent = posixpath.dirname(name)
            while parent != "/":
                if parent in self._files:
                    raise Unsupported("virtual file inventory also uses a file as a directory")
                parent = posixpath.dirname(parent)
        if self.cwd in self._files or "/" in self._files:
            raise Unsupported("virtual directory cannot also be a file")
        self._files = MappingProxyType(self._files)
        self._faults = {}
        for channel in ("stdout", "stderr"):
            fault = getattr(environment, channel + "_failure")
            self._faults[channel] = None if fault is None else _failure(fault, StreamFailure)
        self._output = {"stdout": bytearray(), "stderr": bytearray()}
        self._flushed = {"stdout": 0, "stderr": 0}
        self.effects = []
        self.invoke_callback = invoke_callback
        self._capabilities = {}
        self._finished = None
        self.provenance = deepcopy(_ADAPTER_PROVENANCE)

    def _cap(self, kind, value=None):
        cap = Capability(kind, value)
        self._capabilities[id(cap)] = cap
        return cap

    def _owns(self, value):
        return type(value) is Capability and self._capabilities.get(id(value)) is value

    def is_value(self, value):
        return self._owns(value) or type(value) is FunctionRef

    def checked_value(self, value):
        if self.is_value(value):
            return value
        if type(value) in PROGRAM_EXCEPTION_TYPES:
            _data_tree(value.args)
            return value
        return _data_tree(value, boundary_text=True)

    def import_module(self, name):
        if name not in ALLOWED_IMPORTS:
            raise Unsupported("module outside program adapter profile")
        return self._cap("module", name)

    def import_from(self, module, name):
        if module != "pathlib" or name != "Path":
            raise Unsupported("from-import outside program adapter profile")
        return self._cap("path_class")

    def attribute(self, value, attr):
        if type(attr) is not str or attr.startswith("_"):
            raise Unsupported("attribute outside program adapter profile")
        if self._owns(value):
            kind, payload = value.kind, value.value
            if kind == "module":
                if attr not in MODULE_ATTRIBUTES[payload]:
                    raise Unsupported("module attribute outside adapter profile")
                if payload == "argparse":
                    return self._cap("parser_class" if attr == "ArgumentParser" else "formatter")
                if payload == "json":
                    return self._cap("json_" + attr)
                if payload == "pathlib":
                    return self._cap("path_class")
                return list(self.argv) if attr == "argv" else self._cap("text_stream", attr)
            if kind == "text_stream" and attr == "buffer":
                return self._cap("binary_stream", payload)
            if kind in ("text_stream", "binary_stream") and attr in ("read", "write", "flush"):
                if attr == "read" and payload != "stdin" or attr == "write" and payload == "stdin":
                    raise Unsupported("stream direction outside profile")
                return self._cap("stream_" + attr, (payload, kind))
            if kind == "path" and attr == "read_bytes":
                return self._cap("path_read", payload)
            if kind == "parser" and attr in ("add_argument", "parse_args", "exit"):
                return self._cap("parser_" + attr, payload)
            if kind == "namespace":
                if attr not in payload:
                    raise AttributeError(f"'Namespace' object has no attribute '{attr}'")
                return self.checked_value(payload[attr])
            raise Unsupported("capability attribute outside profile")
        if type(value) is bytes and attr == "decode":
            return self._cap("decode", value)
        if type(value) is str and attr == "encode":
            return self._cap("encode", value)
        raise Unsupported("attribute receiver outside adapter profile")

    resolve_attribute = attribute

    def call(self, capability, args=(), kwargs=None):
        kwargs = {} if kwargs is None else kwargs
        if not self._owns(capability):
            raise Unsupported("unowned or unknown capability")
        if type(args) is not tuple or type(kwargs) is not dict:
            raise Unsupported("adapter call requires explicit argument collections")
        kind, value = capability.kind, capability.value
        if kind == "path_class":
            bound = _bound_call(args, kwargs, ("path",))
            path = bound["path"]
            if type(path) is not str or len(path) > MAX_TEXT:
                raise Unsupported("Path requires a bounded string")
            return self._cap("path", str(PurePosixPath(path)))
        if kind == "path_read":
            _bound_call(args, kwargs, ())
            return self._read_path(value)
        if kind in ("decode", "encode"):
            return self._codec(kind, value, args, kwargs)
        if kind.startswith("stream_"):
            return self._stream_call(kind, value, args, kwargs)
        if kind.startswith("parser_"):
            return self._parser_call(kind, value, args, kwargs)
        if kind == "json_loads":
            return self._loads(args, kwargs)
        if kind == "json_dumps":
            return self._dumps(args, kwargs)
        raise Unsupported("capability is not callable in this profile")

    call_capability = call

    def _path_key(self, path):
        if type(path) is not str or len(path) > MAX_TEXT or "\0" in path:
            raise Unsupported("virtual file path outside profile")
        return posixpath.normpath(path if path.startswith("/") else posixpath.join(self.cwd, path))

    def _read_path(self, requested):
        if "\0" in requested:
            raise ValueError("embedded null byte")
        path = self._path_key(requested)
        # A real pathname must traverse each parent. Normalizing missing/../x
        # before checking the missing component would invent a successful read.
        directories = {"/", self.cwd}
        for name in (self.cwd, *self._files):
            parent = posixpath.dirname(name)
            while parent not in directories:
                directories.add(parent)
                parent = posixpath.dirname(parent)
        parts = [part for part in requested.split("/") if part not in ("", ".")]
        current = "/" if requested.startswith("/") else self.cwd
        value = None
        for index, part in enumerate(parts):
            if part == "..":
                current = posixpath.dirname(current)
            else:
                current = posixpath.join(current, part)
            if index < len(parts) - 1 and current not in directories:
                value = InputFailure(errno_module.ENOTDIR if current in self._files else errno_module.ENOENT)
                break
        if value is None:
            value = self._files.get(path)
        if value is None:
            if path in directories:
                value = InputFailure(errno_module.EISDIR)
            else:
                parent = posixpath.dirname(path)
                value = InputFailure(errno_module.ENOENT)
                while parent != "/":
                    if parent in self._files:
                        value = InputFailure(errno_module.ENOTDIR)
                        break
                    parent = posixpath.dirname(parent)
        if type(value) is InputFailure:
            error = _os_error(value, requested)
            self._error_effect("read_error", error, path=path, requested=requested)
            raise error
        self.effects.append({"kind": "read", "path": path, "requested": requested, "data": value})
        return value

    def _error_effect(self, kind, error, **fields):
        self.effects.append({"kind": kind, **fields, "type": type(error).__name__,
                             "errno": error.errno, "message": str(error)})

    def _read_stdin(self, size=-1):
        if type(size) is not int or size < -1 or size > MAX_STREAM_BYTES:
            raise Unsupported("stdin read size outside profile")
        if self.stdin_failure is not None:
            error = _os_error(self.stdin_failure)
            self._error_effect("read_error", error, stream="stdin")
            raise error
        end = len(self.stdin) if size == -1 else min(len(self.stdin), self.stdin_position + size)
        data = self.stdin[self.stdin_position:end]
        self.stdin_position = end
        self.effects.append({"kind": "read", "stream": "stdin", "size": len(data),
                             "requested_size": size, "data": data})
        return data

    def _write(self, stream, data):
        if type(data) is not bytes:
            raise TypeError("a bytes-like object is required, not '" + type(data).__name__ + "'")
        output = self._output[stream]
        if len(output) + len(data) > MAX_STREAM_BYTES:
            raise Unsupported("output byte capacity exceeded")
        fault = self._faults[stream]
        if data and fault is not None and fault.operation == "write" and len(output) + len(data) > fault.after_bytes:
            accepted = data[:max(0, fault.after_bytes - len(output))]
            output.extend(accepted)
            error = _os_error(fault)
            self._error_effect("write_error", error, stream=stream, accepted=accepted)
            raise error
        output.extend(data)
        self.effects.append({"kind": "write", "stream": stream, "data": data})
        return len(data)

    def _write_text(self, stream, text):
        errors = "backslashreplace" if stream == "stderr" else "surrogateescape"
        self._write(stream, text.encode("utf-8", errors))
        return len(text)

    def _flush(self, stream):
        fault = self._faults[stream]
        if fault is not None and fault.operation == "flush":
            output = self._output[stream]
            delivered = max(self._flushed[stream], min(len(output), fault.after_bytes))
            discarded = len(output) - delivered
            del output[delivered:]
            error = _os_error(fault)
            self._error_effect("flush_error", error, stream=stream, discarded_bytes=discarded)
            raise error
        self._flushed[stream] = len(self._output[stream])
        self.effects.append({"kind": "flush", "stream": stream})

    def _stream_call(self, kind, value, args, kwargs):
        stream, mode = value
        if kind == "stream_read":
            bound = _bound_call(args, kwargs, ("size",), (-1,))
            if mode == "text_stream":
                raise Unsupported("text stdin reads are outside the byte transport profile")
            return self._read_stdin(bound["size"])
        if kind == "stream_write":
            bound = _bound_call(args, kwargs, ("data",))
            data = bound["data"]
            if mode == "text_stream":
                if type(data) is not str:
                    raise TypeError("write() argument must be str, not " + type(data).__name__)
                return self._write_text(stream, data)
            return self._write(stream, data)
        _bound_call(args, kwargs, ())
        if stream == "stdin":
            self.effects.append({"kind": "flush", "stream": "stdin"})
            return None
        return self._flush(stream)

    def _codec(self, kind, value, args, kwargs):
        bound = _bound_call(args, kwargs, ("encoding", "errors"), ("utf-8", "strict"))
        encoding, errors = bound["encoding"], bound["errors"]
        if type(encoding) is not str or type(errors) is not str:
            raise TypeError("encoding and errors must be strings")
        if encoding.lower().replace("_", "-") not in ("utf-8", "utf8", "ascii", "us-ascii") or errors not in ("strict", "replace", "ignore"):
            raise Unsupported("codec or error handler outside program adapter profile")
        self.checked_value(value)
        result = value.decode(encoding, errors) if kind == "decode" else value.encode(encoding, errors)
        return self.checked_value(result)

    def _parser_call(self, kind, parser, args, kwargs):
        if kind == "parser_class":
            if args or any(key not in ("description", "formatter_class", "prog", "add_help") for key in kwargs):
                raise Unsupported("ArgumentParser options outside profile")
            options = dict(kwargs)
            for name in ("description", "prog"):
                if name in options and options[name] is not None and (type(options[name]) is not str or len(options[name]) > MAX_PROGRAM_TEXT):
                    raise Unsupported("ArgumentParser text outside profile")
            formatter = options.get("formatter_class")
            if formatter is not None:
                if not self._owns(formatter) or formatter.kind != "formatter":
                    raise Unsupported("formatter_class must be an admitted formatter")
                options["formatter_class"] = argparse.RawDescriptionHelpFormatter
            if "add_help" in options and type(options["add_help"]) is not bool:
                raise Unsupported("add_help must be boolean")
            options.setdefault("prog", posixpath.basename(self.argv[0]))
            return self._cap("parser", _Parser(self, **options))
        if kind == "parser_add_argument":
            if not args or len(args) > 4 or any(type(x) is not str or len(x) > MAX_TEXT for x in args):
                raise Unsupported("argument names outside profile")
            allowed = {"help", "nargs", "default", "action", "dest", "required", "metavar"}
            if any(key not in allowed for key in kwargs):
                raise Unsupported("add_argument option outside profile")
            options = dict(kwargs)
            for name in ("help", "dest", "metavar"):
                if name in options and (type(options[name]) is not str or len(options[name]) > MAX_TEXT):
                    raise Unsupported("argument text outside profile")
            if "action" in options and options["action"] not in ("store", "store_true", "store_false"):
                raise Unsupported("argparse action outside profile")
            if "nargs" in options and options["nargs"] not in (None, "?", "*", "+", 1):
                raise Unsupported("argparse nargs outside profile")
            if "required" in options and type(options["required"]) is not bool:
                raise Unsupported("argument required flag outside profile")
            if "default" in options:
                _data_tree(options["default"])
            if len(parser._actions) >= MAX_ARGV:
                raise Unsupported("argument parser size exceeds profile")
            # The native result is an Action object. It is deliberately opaque;
            # replacing it with None would admit a different program result.
            return self._cap("argument_action", parser.add_argument(*args, **options))
        if kind == "parser_parse_args":
            bound = _bound_call(args, kwargs, ("args",), (None,))
            tokens = list(self.argv[1:]) if bound["args"] is None else bound["args"]
            if type(tokens) not in (list, tuple) or len(tokens) > MAX_ARGV or any(type(x) is not str or len(x) > MAX_TEXT for x in tokens):
                raise Unsupported("parse_args tokens outside profile")
            return self._cap("namespace", vars(parser.parse_args(list(tokens))))
        if kind == "parser_exit":
            bound = _bound_call(args, kwargs, ("status", "message"), (0, None))
            if type(bound["status"]) is not int or not 0 <= bound["status"] <= 255:
                raise Unsupported("parser exit status outside profile")
            if bound["message"] is not None and (type(bound["message"]) is not str or len(bound["message"]) > MAX_PROGRAM_TEXT):
                raise Unsupported("parser exit message outside profile")
            return parser.exit(bound["status"], bound["message"])
        raise Unsupported("parser operation outside profile")

    def _loads(self, args, kwargs):
        if len(args) > 1:
            raise TypeError(f"loads() takes 1 positional argument but {len(args)} were given")
        bound = _bound_call(args, kwargs, ("s", "object_pairs_hook"), (None,))
        text, hook = bound["s"], bound["object_pairs_hook"]
        if type(text) not in (str, bytes):
            raise TypeError("the JSON object must be str, bytes or bytearray, not " + type(text).__name__)
        if len(text) > (MAX_PROGRAM_TEXT if type(text) is str else MAX_STREAM_BYTES):
            raise Unsupported("JSON input exceeds profile")
        if hook is not None and (type(hook) is not FunctionRef or self.invoke_callback is None):
            raise Unsupported("JSON callback must be an interpreted function")
        # Protect the native decoder stack before invoking it; string escaping is
        # accounted for, while syntax validity remains the JSON decoder's concern.
        scan = text if type(text) is str else text.decode(json.detect_encoding(text), "surrogatepass")
        depth, quoted, escape = 0, False, False
        for ch in scan:
            if quoted:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    quoted = False
            elif ch == '"':
                quoted = True
            elif ch in "[{":
                depth += 1
                if depth > MAX_DEPTH:
                    raise Unsupported("JSON nesting exceeds profile")
            elif ch in "]}":
                depth -= 1

        def integer(value):
            if len(value.lstrip("-")) > 78:
                raise Unsupported("JSON integer exceeds profile")
            return _data_tree(int(value))

        def pairs(value):
            _data_tree(value)
            result = dict(value) if hook is None else self.invoke_callback(hook, (value,))
            return _json_tree(result)

        try:
            result = json.loads(text, object_pairs_hook=pairs, parse_int=integer)
        except RecursionError as exc:
            raise Unsupported("JSON nesting exceeds adapter stack") from exc
        return _json_tree(result)

    def _dumps(self, args, kwargs):
        if len(args) > 1:
            raise TypeError(f"dumps() takes 1 positional argument but {len(args)} were given")
        bound = _bound_call(args, kwargs, ("obj", "indent", "ensure_ascii", "sort_keys", "separators", "allow_nan"),
                            (None, True, False, None, True))
        value = _json_tree(bound.pop("obj"))
        indent = bound["indent"]
        if indent is not None and (type(indent) is not int or not 0 <= indent <= 16):
            raise Unsupported("JSON indent outside profile")
        for name in ("ensure_ascii", "sort_keys", "allow_nan"):
            if type(bound[name]) is not bool:
                raise Unsupported("JSON option requires boolean")
        separators = bound["separators"]
        if separators is not None and (type(separators) not in (tuple, list) or len(separators) != 2 or any(type(x) is not str or len(x) > 8 for x in separators)):
            raise Unsupported("JSON separators outside profile")
        result = json.dumps(value, **bound)
        return self.checked_value(result)

    def observation(self, exit_code=0, exception=None):
        """Finalize streams once, then return a repeatable byte-exact observation."""
        if self._finished is not None:
            return self._finished
        if exception is not None:
            if isinstance(exception, Unsupported):
                raise exception
            termination = {"kind": "exception", "type": type(exception).__name__,
                           "message": str(exception), "code": 1}
            code = 1
        else:
            if exit_code is None:
                exit_code = 0
            if type(exit_code) is bool:
                exit_code = int(exit_code)
            if type(exit_code) is int:
                if exit_code.bit_length() > MAX_BITS:
                    raise Unsupported("SystemExit integer exceeds profile")
                code = exit_code % 256
            else:
                _data_tree(exit_code, boundary_text=True)
                try:
                    self._write("stderr", (str(exit_code) + "\n").encode("utf-8", "backslashreplace"))
                except OSError:
                    # CPython attempts the diagnostic but retains status 1 when
                    # SystemExit's noninteger payload cannot be written.
                    pass
                code = 1
            termination = {"kind": "exit", "code": code}
        flush_errors = []
        for stream in ("stdout", "stderr"):
            try:
                self._flush(stream)
            except OSError as error:
                flush_errors.append({"stream": stream, "type": type(error).__name__, "message": str(error)})
        if flush_errors:
            code = 120
            termination = {"kind": "exit", "code": code, "flush_errors": flush_errors}
        self.effects.append(dict(termination))
        self._finished = {"stdout": bytes(self._output["stdout"]), "stderr": bytes(self._output["stderr"]),
                          "exit_code": code, "termination": termination,
                          "effects": list(self.effects), "provenance": self.provenance}
        return self._finished
