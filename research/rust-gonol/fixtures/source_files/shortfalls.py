# ratios: loc_comments=8:0 imports_exports=0:2 calls_definitions=3:2
def below_target(reading: int, target: int) -> bool:
    return reading < target


def count_shortfalls(readings: list[int], target: int) -> int:
    missed: list[int] = []
    for reading in readings:
        if below_target(reading, target):
            missed.append(reading)
    return len(missed)
# ratios: loc_comments=8:0 imports_exports=0:2 calls_definitions=3:2
