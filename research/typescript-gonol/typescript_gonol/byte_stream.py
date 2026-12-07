# ratios: loc_comments=54:81 imports_exports=1:2 calls_definitions=71:12
"""Read and emit complete TypeScript byte filters for Node's CommonJS runtime."""

import re


_SIGNATURE = '''function require(id: "node:fs"): {
    readFileSync(fd: number): Uint8Array;
    writeFileSync(fd: number, data: Uint8Array): void;
};'''
_IO = "export {};\ndeclare " + _SIGNATURE

# Punctuation is tokenized as written. For example, "= =" cannot become "===".
_LEX = re.compile(
    r"""[ \t\r\n\u2028\u2029\ufeff]+|//[^\r\n\u2028\u2029]*|"node:fs"|'node:fs'|"""
    r"[A-Za-z_$][A-Za-z_$0-9]*|[0-9]+|===|=>|>=|<=|&&|[(){};:.,=+?-]"
)
_LINE = re.compile(r"[\r\n\u2028\u2029]")
_NAME = re.compile(r"[a-z][A-Za-z0-9_]*")
# Strict JS identifiers, plus CommonJS wrapper names and the fixed require inlet.
_RESERVED = frozenset("""
arguments await break case catch class const continue debugger default delete
do else enum eval export exports extends false finally for function if
implements import in instanceof interface let module new null package private
protected public require return static super switch this throw true try typeof
var void while with yield
""".split())


def _refuse(reason):
    raise ValueError("outside TypeScript byte-stream profile: " + reason)


def _tokens(source):
    if not isinstance(source, str):
        _refuse("expected source text")
    pos = 0
    line_break = False
    while pos < len(source):
        match = _LEX.match(source, pos)
        if not match:
            _refuse(f"unsupported token at character {pos}")
        token = match[0]
        pos = match.end()
        if token[0] in " \t\r\n\u2028\u2029\ufeff":
            line_break |= bool(_LINE.search(token))
        elif token.startswith("//"):
            if token.startswith("///") or "@" in token:
                _refuse("compiler directive or annotated comment")
        else:
            yield ('"node:fs"' if token == "'node:fs'" else token), line_break
            line_break = False


def _spell(spec):
    return tuple(text for text, _ in _tokens(spec))


class _Reader:
    def __init__(self, source):
        self.tokens = iter(_tokens(source))
        self.advance()

    def advance(self):
        self.token, self.newline = next(self.tokens, (None, False))

    def expect(self, *spellings):
        for text in spellings:
            if self.token != text:
                _refuse(f"expected {text!r}, got {self.token!r}")
            self.advance()

    def name(self):
        value = self.token
        if value is None or not _NAME.fullmatch(value) or value in _RESERVED:
            _refuse("expected an admissible binding name")
        self.advance()
        return value

    def octet(self):
        literal = self.token
        if literal is None or not re.fullmatch(r"0|[1-9][0-9]{0,2}", literal) or int(literal) > 255:
            _refuse("expected a decimal byte literal from 0 through 255")
        self.advance()
        return int(literal)

    def operation(self, data):
        self.expect(data, "=", data, ".", "map", "(", "(")
        item = self.name()
        self.expect(":", "number", ")", ":", "number")
        if self.newline:
            _refuse("line break before arrow")
        self.expect("=>", item)
        if self.token == "===":
            self.advance()
            old = self.octet()
            self.expect("?")
            op = ("replace", old, self.octet())
        else:
            self.expect(">=")
            start = self.octet()
            self.expect("&&", item, "<=")
            end = self.octet()
            self.expect("?", item)
            sign = self.token
            if (start, end, sign) == (65, 90, "+"):
                op = ("lower",)
            elif (start, end, sign) == (97, 122, "-"):
                op = ("upper",)
            else:
                _refuse("expected an ASCII case conversion")
            self.expect(sign, "32")
        self.expect(":", item, ")", ";")
        return op


def read(source):
    """Recover ordered (lower,), (upper,) or (replace, from, to) operations."""
    reader = _Reader(source)
    reader.expect("export", "{", "}", ";", "declare")
    if reader.newline:
        _refuse("line break after declare")
    reader.expect(*_spell(_SIGNATURE))
    reader.expect("const")
    filesystem = reader.name()
    reader.expect("=", "require", "(", '"node:fs"', ")", ";", "let")
    data = reader.name()
    if data == filesystem:
        _refuse("duplicate module binding")
    reader.expect(":", "Uint8Array", "=", filesystem, ".", "readFileSync", "(", "0", ")", ";")
    operations = []
    while reader.token == data:
        operations.append(reader.operation(data))
    reader.expect(filesystem, ".", "writeFileSync", "(", "1", ",", data, ")", ";")
    if reader.token is not None:
        _refuse("extra module contents")
    return tuple(operations)


def write(operations):
    """Emit runnable .ts source, with all Node I/O types declared inside the module."""
    if type(operations) is not tuple:
        _refuse("expected ordered byte-stream operations")
    lines = [_IO, 'const fs = require("node:fs");', 'let data: Uint8Array = fs.readFileSync(0);']
    for op in operations:
        if op == ("lower",):
            expression = "byte >= 65 && byte <= 90 ? byte + 32 : byte"
        elif op == ("upper",):
            expression = "byte >= 97 && byte <= 122 ? byte - 32 : byte"
        elif (type(op) is tuple and len(op) == 3 and op[0] == "replace"
              and all(type(n) is int and 0 <= n <= 255 for n in op[1:])):
            expression = f"byte === {op[1]} ? {op[2]} : byte"
        else:
            _refuse("expected ASCII case conversion or a single-byte replacement")
        lines.append(f"data = data.map((byte: number): number => {expression});")
    lines.append("fs.writeFileSync(1, data);")
    return "\n".join(lines) + "\n"
# ratios: loc_comments=54:81 imports_exports=1:2 calls_definitions=71:12
