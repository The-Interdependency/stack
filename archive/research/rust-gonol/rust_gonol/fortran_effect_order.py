# ratios: loc_comments=48:49 imports_exports=5:2 calls_definitions=54:4
"""Fortran 2018 on POSIX with eight-bit two's-complement char and ssize_t matching C long."""
import re

from . import effect_source as common


_START = """program byte_program
  use iso_c_binding, only: c_int, c_long, c_signed_char, c_size_t, c_ptr, c_null_ptr
  implicit none
  interface
    function read_one(fd, byte, count) bind(c, name="read") result(nread)
      import c_int, c_long, c_signed_char, c_size_t
      integer(c_int), value :: fd
      integer(c_signed_char) :: byte
      integer(c_size_t), value :: count
      integer(c_long) :: nread
    end function
    function putchar(byte) bind(c, name="putchar") result(value)
      import c_int
      integer(c_int), value :: byte
      integer(c_int) :: value
    end function
    function fflush(stream) bind(c, name="fflush") result(status)
      import c_int, c_ptr
      type(c_ptr), value :: stream
      integer(c_int) :: status
    end function
  end interface
"""
_END = """contains
  function take() result(value)
    integer(c_int) :: value
    integer(c_signed_char) :: byte
    integer(c_long) :: nread
    nread = read_one(0_c_int, byte, 1_c_size_t)
    if (nread < 0_c_long) error stop 1
    value = 0_c_int
    if (nread == 1_c_long) value = iand(int(byte, c_int), 255_c_int)
  end function
  function put(byte) result(value)
    integer(c_int), intent(in) :: byte
    integer(c_int) :: value
    value = putchar(byte)
    if (value < 0_c_int) error stop 1
    if (fflush(c_null_ptr) /= 0_c_int) error stop 1
  end function
  pure function diff(left, right) result(value)
    integer(c_int), intent(in) :: left, right
    integer(c_int) :: value
    value = modulo(left - right, 256_c_int)
  end function
end program
"""
_DECL = re.compile(r"integer\s*\(\s*c_int\s*\)\s*::\s*(.+)")
_ASSIGN = re.compile(rf"({common.NAME})\s*=\s*(.+)")
_LITERAL = re.compile(r"\b([0-9]+)(_c_int)?\b")
_CALL = re.compile(r"\b(?:take|put|diff)\s*\(")
_RESERVED = frozenset("""
c_int c_long c_ptr c_null_ptr c_signed_char c_size_t read_one putchar fflush
byte_program modulo int iand
""".split())


def _byte_literals(statement):
    # A literal assignment converts to c_int. A literal actual argument must
    # already have that kind even if the compiler's default integer is wider.
    call = _CALL.search(statement)

    def normalize(match):
        common.require(not call or match[2], "Fortran literal call arguments require _c_int")
        return match[1].lstrip("0") or "0"

    return _LITERAL.sub(normalize, statement)


def read(source):
    body = common.body_between(source, _START, _END)
    declared, statements = set(), []
    for raw in body.splitlines():
        common.require(len(raw) <= 132 and "\t" not in raw, "unsupported free-form line width/tab")
        line = raw.strip().lower()
        if not line:
            continue
        declaration = _DECL.fullmatch(line)
        if declaration:
            common.require(not statements, "declaration follows executable code")
            for item in declaration[1].split(","):
                name = item.strip()
                common.check_name(name, _RESERVED)
                common.require(len(name) <= 63 and name not in declared, "invalid or duplicate declaration")
                declared.add(name)
        else:
            statements.append(_byte_literals(line))
    # Fortran may omit even the only impure call within an expression when
    # its value is unnecessary. Commit each observable read/write as a separate
    # assignment and only allow already-sequenced data in call arguments.
    for line in statements:
        common.require(len(re.findall(r"\b(?:take|put)\s*\(", line)) <= 1 and
                       not re.search(r"\b(?:diff|put)\s*\([^\n]*\b(?:take|put)\s*\(", line),
                       "sequence I/O calls in separate statements")
    return common.read_statements(statements, _ASSIGN, _RESERVED, ordered=False, declared=declared)


def write(model):
    expressions = list(common.indexed_expressions(model))
    declarations = "".join(f"  integer(c_int) :: {name}\n" for name, _ in expressions)
    statements = "".join(f"  {name} = {expression}\n" for name, expression in expressions)
    return _START + declarations + statements + _END
# ratios: loc_comments=48:49 imports_exports=5:2 calls_definitions=54:4
