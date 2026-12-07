# ratios: loc_comments=25:14 imports_exports=2:2 calls_definitions=18:2
"""TypeScript strict CommonJS byte I/O with ECMAScript call evaluation order."""
import re

from rust_gonol import effect_source as common


_START = """export {};
declare function require(name: "node:fs"): {
    readSync(fd: number, data: Uint8Array, offset: number, length: number, pos: null): number;
    writeSync(fd: number, data: Uint8Array, offset: number, length: number): number;
};
const fs = require("node:fs");
function take(): number {
    const data = new Uint8Array(1);
    return fs.readSync(0, data, 0, 1, null) === 0 ? 0 : data[0];
}
function put(value: number): number {
    if (fs.writeSync(1, Uint8Array.of(value), 0, 1) !== 1) throw new Error("byte write");
    return value;
}
function diff(left: number, right: number): number {
    return (left - right) & 255;
}
function run(): void {
"""
_END = """}
run();
"""
_ASSIGN = re.compile(rf"const\s+({common.NAME})\s*(?::\s*number\s*)?=\s*(.+)", re.DOTALL)
_RESERVED = frozenset("""
arguments await break case catch class const continue debugger default delete do
else enum eval export extends false finally for function if implements import in
instanceof interface let new null package private protected public return static
super switch this throw true try typeof var void while with yield
""".split())


def read(source):
    body = common.body_between(source, _START, _END)
    return common.read_statements(common.semicolon_statements(body), _ASSIGN, _RESERVED)


def write(model):
    lines = (f"    const {name}: number = {expression};\n"
             for name, expression in common.indexed_expressions(model))
    return _START + "".join(lines) + _END
# ratios: loc_comments=25:14 imports_exports=2:2 calls_definitions=18:2
