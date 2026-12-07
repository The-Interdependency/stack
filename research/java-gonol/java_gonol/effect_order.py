# ratios: loc_comments=24:14 imports_exports=2:2 calls_definitions=16:2
"""Java SE 21 source for binary byte I/O with ordered nested calls."""
import re

from rust_gonol import effect_source as common


_START = """final class ByteProgram {
    private static final java.io.FileInputStream INPUT = new java.io.FileInputStream(java.io.FileDescriptor.in);
    static int take() throws java.io.IOException {
        return Math.max(0, INPUT.read());
    }
    static int put(int value) throws java.io.IOException {
        System.out.write(value);
        System.out.flush();
        if (System.out.checkError()) throw new java.io.IOException();
        return value;
    }
    static int diff(int left, int right) {
        return (left - right) & 255;
    }
    public static void main(String[] args) throws java.io.IOException {
"""
_END = """        if (System.out.checkError()) throw new java.io.IOException();
    }
}
"""
_ASSIGN = re.compile(rf"(?:final\s+)?int\s+({common.NAME})\s*=\s*(.+)", re.DOTALL)
_RESERVED = frozenset("""
abstract assert boolean break byte case catch char class const continue default
do double else enum extends final finally float for goto if implements import
instanceof int interface long native new package private protected public return
short static strictfp super switch synchronized this throw throws transient try
void volatile while true false null args
""".split())


def read(source):
    body = common.body_between(source, _START, _END)
    return common.read_statements(common.semicolon_statements(body), _ASSIGN, _RESERVED)


def write(model):
    lines = (f"        int {name} = {expression};\n"
             for name, expression in common.indexed_expressions(model))
    return _START + "".join(lines) + _END
# ratios: loc_comments=24:14 imports_exports=2:2 calls_definitions=16:2
