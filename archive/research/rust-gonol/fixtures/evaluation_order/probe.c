/* The same source is compiled in C17 and C++23 modes. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int mark(char label, int value) {
    putchar(label);
    return value;
}

static int pair(int left, int right) {
    return 10 * left + right;
}

static int probe(const char *name, int a, int b, int c) {
    if (strcmp(name, "arguments") == 0)
        return pair(mark('L', a), mark('R', b));
    if (strcmp(name, "precedence") == 0)
        return mark('A', a) + mark('B', b) * mark('C', c);
    if (strcmp(name, "grouped") == 0)
        return (mark('A', a) + mark('B', b)) * mark('C', c);
    if (strcmp(name, "subtract") == 0)
        return mark('A', a) - mark('B', b) - mark('C', c);
    if (strcmp(name, "subtract_right") == 0)
        return mark('A', a) - (mark('B', b) - mark('C', c));
    if (strcmp(name, "and_skip") == 0) return 0 && mark('X', c > 0);
    if (strcmp(name, "and_take") == 0) return 1 && mark('X', c > 0);
    if (strcmp(name, "or_skip") == 0) return 1 || mark('X', c > 0);
    if (strcmp(name, "or_take") == 0) return 0 || mark('X', c > 0);
    if (strcmp(name, "assignment") == 0 || strcmp(name, "value_first") == 0) {
        int cells[2] = {-1, -1};
        if (strcmp(name, "assignment") == 0) {
            cells[mark('I', a % 2)] = mark('V', b);
        } else {
            int value = mark('V', b);
            cells[mark('I', a % 2)] = value;
        }
        return cells[a % 2];
    }
    if (strcmp(name, "sequenced") == 0) {
        int left = mark('L', a);
        int right = mark('R', b);
        return pair(left, right);
    }
    if (strcmp(name, "guarded") == 0) {
        int value = 0;
        if (a < b) value = mark('X', c > 0);
        return value;
    }
    if (strcmp(name, "swapped") == 0) {
        int right = mark('R', b);
        int left = mark('L', a);
        return pair(left, right);
    }
    if (strcmp(name, "eager") == 0) {
        int value = mark('X', c > 0);
        return 0 && value;
    }
    exit(2);
}

int main(int argc, char **argv) {
    if (argc != 5) return 2;
    int value = probe(argv[1], atoi(argv[2]), atoi(argv[3]), atoi(argv[4]));
    printf(":%d\n", value);
    return 0;
}
