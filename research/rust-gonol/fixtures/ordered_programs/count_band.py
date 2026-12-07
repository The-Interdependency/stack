# ratios: loc_comments=10:0 imports_exports=0:3 calls_definitions=3:3
def within(amount: int, lower: int, upper: int) -> bool:
    return amount >= lower and amount <= upper


def select(amounts: list[int], lower: int, upper: int) -> list[int]:
    matches: list[int] = []
    for amount in amounts:
        if within(amount, lower, upper):
            matches.append(amount)
    return matches


def solve(amounts: list[int], lower: int, upper: int) -> int:
    return len(select(amounts, lower, upper))
# ratios: loc_comments=10:0 imports_exports=0:3 calls_definitions=3:3
