# ratios: loc_comments=4:2 imports_exports=1:2 calls_definitions=1:1
"""C++23 programs in the shared C-family binary take/put/diff profile."""
from c_gonol.effect_order import read_c_family, write

__all__ = ("read", "write")


def read(source):
    """Validate the full C++ program, including C++'s reserved identifiers."""
    return read_c_family(source, cpp=True)
# ratios: loc_comments=4:2 imports_exports=1:2 calls_definitions=1:1
