#include <errno.h>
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
    const int v_left = put(take());
    const int v_right = put(take());
    const int v_delta = diff(v_left, v_right);
    put(v_delta);
    put(take());
    return fflush(stdout) == 0 ? 0 : 1;
}
