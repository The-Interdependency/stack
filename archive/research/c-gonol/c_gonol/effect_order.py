# ratios: loc_comments=32:29 imports_exports=2:3 calls_definitions=16:3
"""Read and emit sequenced C17 binary byte operations.

Both C and C++ use this byte ABI. A native expression that performs I/O in two
unordered sibling operands requires explicit sequencing before source admission.
"""
from rust_gonol.effect_order_codecs import read_linear_body, write_linear_body
from rust_gonol.effect_source import body_between


_START = """#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#if CHAR_BIT != 8
#error byte effect-order programs require eight-bit bytes
#endif
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#else
#include <unistd.h>
#endif

static inline int take(void) {
    unsigned char byte;
    int count;
    do {
#ifdef _WIN32
        count = _read(_fileno(stdin), &byte, 1);
#else
        count = (int)read(STDIN_FILENO, &byte, 1);
#endif
    } while (count < 0 && errno == EINTR);
    if (count < 0) exit(1);
    return count == 0 ? 0 : byte;
}

static inline int put(int value) {
    if (putchar(value) == EOF || fflush(stdout) == EOF) exit(1);
    return value;
}

static inline int diff(int left, int right) {
    return (left - right + 256) % 256;
}

int main(void) {
#ifdef _WIN32
    if (_setmode(_fileno(stdin), _O_BINARY) == -1 ||
        _setmode(_fileno(stdout), _O_BINARY) == -1) return 1;
#endif
"""
_END = "    return fflush(stdout) == 0 ? 0 : 1;\n}\n"

# These local names cannot expand into macros supplied by the adapter headers.
_DECLARATION = r"const[ \t]+int[ \t]+(v(?:[0-9]+|_[a-z][a-z0-9_]*))"


def read_c_family(source, *, cpp=False):
    """Read the common C-family surface, accounting for C++ reserved names."""
    body = body_between(source, _START, _END)
    return read_linear_body(body, _DECLARATION, discard_prefix="(void)",
                            name_allowed=lambda name: not cpp or "__" not in name,
                            ordered=False)


def read(source):
    """Recover the ordered byte operations from the complete C17 program."""
    return read_c_family(source)


def write(ops):
    """Emit a C17 program, giving each operation a separate full expression."""
    body = write_linear_body(ops, binding="    const int {} = {};\n", discard="    (void)({});\n")
    return _START + body + _END
# ratios: loc_comments=32:29 imports_exports=2:3 calls_definitions=16:3
