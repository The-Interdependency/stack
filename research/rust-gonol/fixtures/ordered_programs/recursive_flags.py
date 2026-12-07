# ratios: loc_comments=15:0 imports_exports=0:4 calls_definitions=4:4
def settle(step: bool, value: bool) -> bool:
    result: bool = value
    if step:
        result = not settle(False, value)
    return result


def first(step: bool, value: bool) -> bool:
    result: bool = value
    if step:
        result = second(value)
    return result


def second(value: bool) -> bool:
    return not first(False, value)


def solve(step: bool, value: bool) -> list[bool]:
    both: list[bool] = [settle(step, value), first(step, value)]
    return both
# ratios: loc_comments=15:0 imports_exports=0:4 calls_definitions=4:4
