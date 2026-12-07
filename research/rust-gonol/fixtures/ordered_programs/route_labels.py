# ratios: loc_comments=8:0 imports_exports=0:2 calls_definitions=2:2
def json(value: str, first: str, second: str) -> bool:
    return (value == first or value == second) and value != "blocked" and value != "☃\n"


def solve(values: list[str], first: str, second: str, enabled: bool) -> list[str]:
    output: list[str] = []
    for value in values:
        if enabled and json(value, first, second):
            output.append(value)
    return output
# ratios: loc_comments=8:0 imports_exports=0:2 calls_definitions=2:2
