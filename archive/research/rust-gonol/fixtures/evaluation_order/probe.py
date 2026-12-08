"""Run one fixed evaluation-order expression on three small integers."""
import sys


def mark(label, value):
    print(label, end="")
    return value


def pair(left, right):
    return 10 * left + right


def probe(case, a, b, c):
    if case == "arguments":
        return pair(mark("L", a), mark("R", b))
    if case == "precedence":
        return mark("A", a) + mark("B", b) * mark("C", c)
    if case == "grouped":
        return (mark("A", a) + mark("B", b)) * mark("C", c)
    if case == "subtract":
        return mark("A", a) - mark("B", b) - mark("C", c)
    if case == "subtract_right":
        return mark("A", a) - (mark("B", b) - mark("C", c))
    if case == "and_skip":
        return False and mark("X", c > 0)
    if case == "and_take":
        return True and mark("X", c > 0)
    if case == "or_skip":
        return True or mark("X", c > 0)
    if case == "or_take":
        return False or mark("X", c > 0)
    if case in ("assignment", "value_first"):
        cells = [-1, -1]
        if case == "assignment":
            cells[mark("I", a % 2)] = mark("V", b)
        else:
            value = mark("V", b)
            cells[mark("I", a % 2)] = value
        return cells[a % 2]
    if case == "sequenced":
        left = mark("L", a)
        right = mark("R", b)
        return pair(left, right)
    if case == "guarded":
        value = False
        if a < b:
            value = mark("X", c > 0)
        return value
    if case == "swapped":
        right = mark("R", b)
        left = mark("L", a)
        return pair(left, right)
    if case == "eager":
        value = mark("X", c > 0)
        return False and value
    raise ValueError(case)


print(":" + str(int(probe(sys.argv[1], *map(int, sys.argv[2:])))))
