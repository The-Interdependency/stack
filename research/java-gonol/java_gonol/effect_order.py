# ratios: loc_comments=28:101 imports_exports=3:2 calls_definitions=60:7
"""Java SE 21 source for binary byte I/O with ordered nested calls."""
import re

from rust_gonol import effect_source as common
from rust_gonol.effect_order import validate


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

# JVMS 4.7.3 requires each method's Code attribute to hold fewer than 65,536
# code bytes. An int load/store takes at most four bytes (wide), and an
# invocation or byte-domain integer constant takes at most three. Reserve 32
# bytes for the fixed trailing output check, exception construction and return.
_CODE_LIMIT = (1 << 16) - 1
_MAIN_TAIL_BYTES = 32
_TOKENS = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|[0-9]+")

# Each block has its own class file, constant pool and bounded array. Even a
# two-source assignment takes under 32 code bytes (array and int loads, two
# ialoads, invokestatic and iastore). Dispatch uses a loop, not nested calls.
_BLOCK_SIZE = (_CODE_LIMIT - 32) // 32
_BLOCK_MAIN = """        ByteStep step = new ByteBlock0();
        while (step != null) step = step.run();
"""
_STEP = """interface ByteStep {
    ByteStep run() throws java.io.IOException;
}
"""
_OPERATION = re.compile(r"        values\[[0-9]+\] = ([^;]+);")
_CALL = re.compile(r"ByteProgram\.(take|put|diff)\((.*)\)")
_REF = re.compile(r"ByteBlock([0-9]+)\.values\[([0-9]+)\]")


def _flat_cost(statement):
    assignment = _ASSIGN.fullmatch(statement)
    expression = assignment[2] if assignment else statement
    # Native statements store or pop a result, including graph-neutral aliases.
    cost = 4 if assignment else 1
    for word in _TOKENS.findall(expression):
        cost += 3 if word in common.HELPERS or word.isdecimal() else 4
    return cost


def _source_ref(index):
    block, slot = divmod(index, _BLOCK_SIZE)
    return f"ByteBlock{block}.values[{slot}]"


def _blocked_source(ops):
    lines = [_START, _BLOCK_MAIN, _END, _STEP]
    for start in range(0, len(ops), _BLOCK_SIZE):
        block = start // _BLOCK_SIZE
        chunk = ops[start:start + _BLOCK_SIZE]
        lines.extend((f"final class ByteBlock{block} implements ByteStep {{\n",
                      f"    static final int[] values = new int[{len(chunk)}];\n",
                      "    public ByteStep run() throws java.io.IOException {\n"))
        for slot, (name, *args) in enumerate(chunk):
            if name == "literal":
                expression = str(args[0])
            else:
                refs = ", ".join(_source_ref(arg) for arg in args)
                expression = f"ByteProgram.{name}({refs})"
            lines.append(f"        values[{slot}] = {expression};\n")
        following = f"new ByteBlock{block + 1}()" if start + len(chunk) < len(ops) else "null"
        lines.extend((f"        return {following};\n", "    }\n", "}\n"))
    return "".join(lines)


def _block_operand(text):
    match = _REF.fullmatch(text)
    common.require(match, "expected Java block and result slot")
    return int(match[1]) * _BLOCK_SIZE + int(match[2])


def _read_blocks(source):
    ops = []
    for line in source.split("\n"):
        operation = _OPERATION.fullmatch(line)
        if operation is None:
            continue
        expression = operation[1]
        if re.fullmatch(r"[0-9]{1,3}", expression):
            ops.append(("literal", int(expression)))
        else:
            call = _CALL.fullmatch(expression)
            common.require(call, "invalid Java block expression")
            operands = call[2].split(", ") if call[2] else ()
            ops.append((call[1], *(_block_operand(item) for item in operands)))
    model = validate(tuple(ops))
    # Derive operations from the executable assignments. Validate the complete
    # remaining source, including every subscript, extent and successor edge.
    common.require(_blocked_source(model) == source, "invalid Java block layout or dispatch")
    return model


def read(source):
    if isinstance(source, str):
        source = source.replace("\r\n", "\n")
        if source.startswith(_START + _BLOCK_MAIN):
            return _read_blocks(source)
    body = common.body_between(source, _START, _END)
    statements = common.semicolon_statements(body)
    ops = common.read_statements(statements, _ASSIGN, _RESERVED)
    cost = _MAIN_TAIL_BYTES + sum(_flat_cost(item.strip()) for item in statements if item.strip())
    common.require(cost <= _CODE_LIMIT, "single Java main exceeds the verified JVM bytecode budget; "
                                        "use the block form")
    return ops


def write(model):
    ops = validate(model)
    # Compiler budget for the emitted flat form: one store, one opcode, and a
    # load for every operand reference. Literal values are embedded constants.
    cost = _MAIN_TAIL_BYTES
    for name, *args in ops:
        cost += 7 if name == "literal" else 7 + 4 * len(args)
        if cost > _CODE_LIMIT:
            return _blocked_source(ops)
    lines = (f"        int {name} = {expression};\n"
             for name, expression in common.indexed_expressions(ops))
    return _START + "".join(lines) + _END

# ratios: loc_comments=28:101 imports_exports=3:2 calls_definitions=60:7
