# ratios: loc_comments=12:0 imports_exports=0:2 calls_definitions=1:2
def any(flag: bool, invert: bool) -> bool:
    current: bool = flag
    if invert:
        current = not current
    else:
        current = flag
    return current


def solve(flags: list[bool], invert: bool) -> list[bool]:
    output: list[bool] = [False]
    for flag in flags:
        output.append(any(flag, invert))
    return output
# ratios: loc_comments=12:0 imports_exports=0:2 calls_definitions=1:2
