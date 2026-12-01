from miniharness.schemas import RunResult
import re

def contains(result: RunResult, task: dict) -> tuple[bool,str]:
    expected = task["expected"]
    
    if expected in result.answer :
        return True, "found expected text"
    return False, f"expected {expected!r}, got {result.answer!r}"

def number(result: RunResult, task: dict) -> tuple[bool, str]:
    expected = task["expected"]
    text = result.answer.replace(",", "")               # move 1
    found = re.findall(r"-?\d+(?:\.\d+)?", text)        # move 2

    for item in found:                                  # move 3
        if float(item) == expected:
            return True, "found expected number"
    return False, f"expected {expected}, found {found}"

GRADERS = {
    "contains": contains,
    "number": number,
}