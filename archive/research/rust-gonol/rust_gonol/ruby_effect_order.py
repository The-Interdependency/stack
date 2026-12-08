# ratios: loc_comments=22:13 imports_exports=2:6 calls_definitions=9:6
"""Ruby byte I/O with eager left-to-right method arguments and binary streams."""
import re

from . import effect_source as common


_START = """STDIN.binmode
STDOUT.binmode
def take()
  STDIN.sysread(1).getbyte(0)
rescue EOFError
  0
end
def put(value)
  STDOUT.write([value].pack("C"))
  STDOUT.flush
  value
end
def diff(left, right)
  (left - right) & 255
end
def run()
"""
_END = """end
run()
"""
_ASSIGN = re.compile(rf"({common.NAME})\s*=\s*(.+)")
_RESERVED = frozenset("""
alias and begin break case class def defined do else elsif end ensure false for
if in module next nil not or redo rescue retry return self super then true undef
unless until when while yield
""".split())


def read(source):
    body = common.body_between(source, _START, _END)
    return common.read_statements(body.splitlines(), _ASSIGN, _RESERVED, ruby_calls=True)


def write(model):
    lines = (f"  {name} = {expression}\n" for name, expression in common.indexed_expressions(model))
    return _START + "".join(lines) + _END
# ratios: loc_comments=22:13 imports_exports=2:6 calls_definitions=9:6
